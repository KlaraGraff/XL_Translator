"""只看文字本身的规则（细则 10.6 第一类）：所有格式通用，条件不带标签。

每个函数收一个 :class:`~core.translation_core.job.FileJob`，读写它的字段。阈值、词表、
提示语在各自的共用模块里（``core.translation_filter``、``core.mixed_language``、
``core.typography_rules`` …），这里只是把它们接到接入点上。
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable
from typing import Any

from core.aligned_quality_steps import ServiceQualitySteps, residual_reason
from core.document_profile import is_context_sensitive
from core.language_preflight import AUTO_SOURCE_LANG
from core.mixed_language import (
    DEFAULT_MIXED_MAX_BATCH_CHARS,
    MIXED_ACTION_EXISTING_BILINGUAL,
    MIXED_ACTION_FOREIGN_NOISE,
    MIXED_ACTION_TRANSLATE,
    MIXED_ACTION_UNCERTAIN,
    MixedLanguageResult,
    MixedLanguageRunStats,
    collapse_echoed_repeat,
    split_mixed_language_sources,
    translate_mixed_language_texts,
)
from core.residual_pipeline import run_residual_pass
from core.review_context import neighbour_contexts
from core.translation_core.job import FileJob
from core.translation_core.rules_units import same_text
from core.translation_core.wording import (
    REASON_KEY_INFO,
    REASON_MIXED_KEPT,
    REASON_MIXED_LEFTOVER,
    REASON_MIXED_NOISE,
    REASON_MIXED_UNCERTAIN,
    REASON_RESIDUAL,
    REASON_TERM,
)
from core.translation_coverage import looks_like_source_text
from core.translation_filter import is_standalone_literal
from core.typography_rules import normalize_typography
from engines.base_engine import engine_supports_chat
from translator_adapter import MODE_TRANSLATION_ONLY, TextUnit


def lang_base(code: str) -> str:
    return re.split(r"[-_]", str(code or "").strip().lower(), maxsplit=1)[0]


# ── ① 翻不翻 ───────────────────────────────────────────────────────────────


def skip_literal(job: FileJob, unit: TextUnit) -> bool:
    """R1.1：整段只是型号代码、标准号、网址路径的，原样写回，不送翻译。"""
    shell = job.shell
    if is_standalone_literal(unit.text, shell.target_lang, shell.source_lang):
        job.skipped[unit.id] = "literal"
        return True
    return False


def route_mixed(job: FileJob) -> None:
    """R1.4：仅译文模式下，原文是中文、已经夹着外文的内容分出来单独翻，不用记忆库。

    判据与 Excel、Word 相同（``split_mixed_language_sources``，只认原文为中文）；原文语言为
    「自动识别」时看这个文件的预检结果里有没有中文。引擎不能按结构化 JSON 回答时不分流。
    """
    shell = job.shell
    if shell.mode != MODE_TRANSLATION_ONLY or not job.texts:
        return
    if shell.source_lang != AUTO_SOURCE_LANG:
        candidates = [shell.source_lang]
    else:
        candidates = shell.languages.get(job.name) or []
    if not any(lang_base(lang) == "zh" for lang in candidates):
        return
    if not engine_supports_chat(shell.service.engine()):
        return
    _normal, mixed = split_mixed_language_sources(job.texts, target_lang=shell.target_lang, source_lang="zh")
    job.mixed = list(mixed)
    if job.mixed:
        shell.log("INFO", f"有 {len(job.mixed)} 处内容夹杂多种语言，会单独翻译，不使用记忆库。")


def translate_mixed(
    job: FileJob,
    *,
    prompt: str,
    progress: Any,
    on_error: Any,
    retranslate: Callable[[list[str]], Any],
) -> None:
    """R1.4 的专门通道，带 R6.6（原文重复一遍的折叠掉）和 R6.7（「已有双语」的整体再翻一遍）。"""
    shell = job.shell
    service = shell.service
    stop = shell.stop_event
    stats = MixedLanguageRunStats()
    outcomes: dict[str, MixedLanguageResult] = translate_mixed_language_texts(
        job.mixed,
        engine=service.engine(),
        target_lang=shell.target_lang,
        system_prompt=prompt,
        source_lang="zh",
        concurrency=service.rate.concurrency,
        max_items_per_batch=service.rate.batch_items,
        max_chars_per_batch=max(DEFAULT_MIXED_MAX_BATCH_CHARS, service.rate.batch_chars),
        retry_attempts=service.rate.item_retry,
        progress_callback=progress,
        error_callback=on_error,
        should_stop=stop.is_set,
        api_scheduler=service.api_scheduler,
        stats=stats,
        translation_only=True,
    )
    shell.add_api_calls(stats.mixed_batch_count + stats.retry_count)
    stopped = stop.is_set()
    kept_bilingual: list[str] = []
    leftover = 0
    for text in job.mixed:
        outcome = outcomes.get(text)
        if outcome is None or (stopped and outcome.note in ("stopped", "missing_result")):
            continue  # 停止时没发出去：不算复核，计入「停止时尚未翻译」
        if outcome.action == MIXED_ACTION_EXISTING_BILINGUAL:
            kept_bilingual.append(text)
        elif outcome.action in (MIXED_ACTION_TRANSLATE, MIXED_ACTION_FOREIGN_NOISE) and outcome.translation.strip():
            job.translations[text] = outcome.translation.strip()
            job.origins[text] = "model"
            if outcome.action == MIXED_ACTION_FOREIGN_NOISE:
                job.reasons[text] = REASON_MIXED_NOISE
            elif outcome.leftover:
                job.reasons[text] = REASON_MIXED_LEFTOVER
                leftover += 1
        else:
            job.reasons[text] = REASON_MIXED_UNCERTAIN
    if leftover:
        shell.log("WARN", f"仅输出译文：{leftover} 处译文中仍夹带未翻译的外文，已标记需复核。")
    if kept_bilingual and not stop.is_set():
        # 输出只留译文时，原样保留「中文 + 外文」，用户看到的就是没翻（反馈 FB-20261013-UVW95F）：
        # 整段当普通内容再翻一遍。
        shell.log("INFO", f"仅输出译文：{len(kept_bilingual)} 处已含两种语言的内容改为整体翻成目标语言。")
        again = retranslate(kept_bilingual)
        for text in kept_bilingual:
            value = collapse_echoed_repeat(str(again.get(text) or "").strip(), text)
            if value and not same_text(value, text):
                job.translations[text] = value
                job.origins[text] = "model"
            elif value or not stop.is_set():
                job.reasons[text] = REASON_MIXED_KEPT
    shell.log(
        "INFO",
        f"夹杂多种语言的内容 {stats.input_count} 处："
        f"已有双语 {stats.action_counts.get(MIXED_ACTION_EXISTING_BILINGUAL, 0)} 处，"
        f"原文疑似有误 {stats.action_counts.get(MIXED_ACTION_FOREIGN_NOISE, 0)} 处，"
        f"待人工确认 {stats.action_counts.get(MIXED_ACTION_UNCERTAIN, 0)} 处，"
        f"复查后采用 {stats.semantic_accepted_count} 处",
    )


# ── ③ 上下文 ───────────────────────────────────────────────────────────────


def review_neighbours(job: FileJob) -> None:
    """R3.2：复查时带前后各 3 条原文（与 Word 同一个取法），按文件里的先后取。"""
    job.review_contexts = neighbour_contexts(job.texts)


# ── ⑤ 收下模型译文前 ───────────────────────────────────────────────────────


def _echo_source_langs(job: FileJob) -> list[str]:
    """按哪种源语言判断：选了就是它；自动识别时用这个文件的预检结果，没有结果按原文语言未知判断。

    与目标语言相同的不算（英译英表里的英文本来就不用翻）。
    """
    shell = job.shell
    if shell.source_lang != AUTO_SOURCE_LANG:
        candidates = [shell.source_lang]
    else:
        candidates = shell.languages.get(job.name) or [AUTO_SOURCE_LANG]
    target = lang_base(shell.target_lang)
    return [lang for lang in candidates if lang_base(lang) != target]


def reject_echoes(job: FileJob) -> None:
    """R5.8：模型原样还回了原文，原文又确实是要翻的源语言文字：不算译文，保留原文、计入需复核。

    判据与 Excel、Word 的「未译源文」相同（``looks_like_source_text``）。中译英文档里夹的英文行
    原样回来是对的，不算。复查后采用的不看。
    """
    shell = job.shell
    langs: list[str] | None = None
    for text, value in list(job.received.items()):
        if text in job.accepted or not same_text(text, value):
            continue
        if langs is None:
            langs = _echo_source_langs(job)
        if any(looks_like_source_text(text, source_lang=lang, target_lang=shell.target_lang) for lang in langs):
            job.echoed.add(text)
            del job.received[text]
    if job.echoed:
        shell.log("WARN", f"{job.name}：{len(job.echoed)} 段模型返回的译文与原文相同，已保留原文并标记需复核")


# ── ⑥ 修复 ─────────────────────────────────────────────────────────────────


def repair_residuals(job: FileJob) -> None:
    """R6.2 残留修复阶梯（含 R5.13 体检、R6.1 确定性修复）：修好的直接改，修不好的保留译文、计入需复核。

    只留了「万」「亿」的（12万 m²）Excel、Word 记一条提示放行；这里没有那份报告，一并计入需复核。
    """
    shell = job.shell
    translations, reasons = job.translations, job.reasons
    repaired = ServiceQualitySteps(shell.service).repair_residuals(
        # 复查几轮仍没通过的最后一版已经标了需复核，不再补译。
        [(text, translations[text]) for text in job.texts if text in translations and text not in job.review_drafts],
        target_lang=shell.target_lang,
        document_note=job.profile,
        should_stop=shell.stop_event.is_set,
        log=shell.log,
        label=job.name,
    )
    if repaired.requests:
        shell.add_api_calls(repaired.requests)
    translations.update(repaired.fixes)
    job.convention = repaired.convention
    for source, spans in repaired.remaining.items():
        reasons.setdefault(source, residual_reason(spans, REASON_RESIDUAL))
    for report_item in repaired.released:
        reasons.setdefault(report_item.source_text, REASON_RESIDUAL)


def residual_pass(job: FileJob) -> None:
    """R5.13 + R6.1（残留修复阶梯关着时）：序号前缀之类能确定修好的直接改，改不了的保留译文、计入需复核。"""
    shell = job.shell
    translations = job.translations
    residual = run_residual_pass(
        [(text, translations[text]) for text in job.texts if text in translations],
        target_lang=shell.target_lang,
    )
    translations.update(residual.fixes)
    for report_item in (*residual.needs_review, *residual.released_notes):
        job.reasons.setdefault(report_item.source_text, REASON_RESIDUAL)
    if residual.auto_fixed:
        shell.log("INFO", f"{job.name}：残留序号已自动修复 {len(residual.auto_fixed)} 段")


def typography(job: FileJob) -> None:
    """Q7 排印规则（按目标语言，``core.typography_rules``）：定稿前把标点和空格归一，不调模型。

    排在残留修复之后、数字和关键信息核对之前。模型带回的段内格式版本同样归一，免得两边对不上
    又去请模型补标记；归一后仍对不上的照旧补标记。
    """
    shell = job.shell
    target = shell.target_lang
    changed = 0
    for text, value in list(job.translations.items()):
        result = normalize_typography(value, target, source_text=text)
        if result.changed:
            job.translations[text] = result.text
            changed += 1
    engine = job.mark_engine
    if engine is not None and changed:
        for sent, (marked_sent, marked_value) in list(engine.marked_translations.items()):
            result = normalize_typography(marked_value, target, source_text=marked_sent)
            if result.changed:
                engine.marked_translations[sent] = (marked_sent, result.text)
    if changed:
        shell.log("INFO", f"{job.name}：{changed} 段译文按目标语言的标点和空格习惯做了归一")


# ── ⑤ 定稿后的检查 ─────────────────────────────────────────────────────────


def terms_not_applied(job: FileJob) -> None:
    """R5.11：「始终采用」的词条没采用（已重译仍不符）：保留译文、计入需复核。"""
    session = job.session
    if session is None:
        return
    for text in session.not_applied_texts():
        if text in job.translations:
            detail = str(session.not_applied_detail(text) or "").strip()
            job.add_reason(text, f"{REASON_TERM}：{detail}" if detail else REASON_TERM)


def key_info(job: FileJob) -> None:
    """R5.12：证件号、日期、人名与原文对不上的：保留译文、计入需复核，不改、不重译。"""
    session = job.session
    if session is None:
        return
    final = {text: job.translations[text] for text in job.texts if text in job.translations}
    for text in session.check_key_info(final, source_lang=job.shell.source_lang):
        job.add_reason(text, f"{REASON_KEY_INFO}：{session.key_info_detail(text)}")


# ── ⑨ 进不进记忆库 ─────────────────────────────────────────────────────────


def store_sentences(job: FileJob) -> None:
    """R9.1、R9.2：整句最终译文存进记忆库（与 Excel、Word 相同），下次翻同一句直接复用。

    不存：需复核的（含未采用设定译法、关键信息对不上、仍有残留）、复查后才采用的、写最后一版的、
    夹杂多种语言的（不在 ``remaining`` 里）、带受保护片段标记的、「自动识别场景」下离开上下文会
    译错的短词（它们另存成带备注的词条）。
    """
    shell, session = job.shell, job.session
    if session is None:
        return
    translations = job.translations
    smart = bool(getattr(shell.service, "smart_mode", False))
    pairs = {
        text: translations[text]
        for text in job.remaining
        if text in translations
        and job.origins.get(text) == "model"
        and text not in job.reasons
        and text not in job.review_accepted
        and text not in job.review_drafts
        and "⟦" not in text
        and not (smart and is_context_sensitive(text))
    }
    if not pairs:
        return
    ServiceQualitySteps(shell.service).store_sentences(
        pairs,
        pair_for_text=shell.term_memory.pair_for(session),
        target_lang=shell.target_lang,
        convention=job.convention,
        log=lambda level, message: shell.log(level, f"{job.name}：{message}"),
    )


def close_memory_session(job: FileJob) -> None:
    """R9.3、R9.5：收尾记忆库会话。「自动识别场景」下模型新译的短词自动保存成带备注的词条；
    复查后才采用的、写最后一版的这次可以用，但不当作以后复用的标准译法。夹杂多种语言的不交。
    """
    session = job.session
    if session is None:
        return
    mixed = set(job.mixed)
    job.shell.term_memory.close(
        session,
        {
            text: job.translations[text]
            for text in job.remaining
            if text in job.translations and text not in job.review_accepted and text not in job.review_drafts
        },
        counts=Counter(text for text in job.sent.values() if text not in mixed),
    )
