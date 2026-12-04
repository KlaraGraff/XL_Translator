"""每张图纸去重的走法里登记的规则（工作包 5.5，CAD）。

每个函数收一个 :class:`~core.translation_core.drawing_job.DrawingJob`。实现就是图纸执行器
（``core.cad_translation.CadTranslationPipeline``）上原来那几段，原样抽成方法（``tests/test_drawing_core_cad.py``）。
和另外三种走法同编号的工序是各自的写法（清单里的 ◐），拉齐会改译文，要单独开关、尺子量过（细则 10.6）。

几道和记忆库有关的（R5.11、R9.3、R9.1）在这张图纸没开记忆库会话时什么都不做，这个条件只有开工后才
知道，写在方法里，不写成登记表的条件。
"""

from __future__ import annotations

from core.document_profile import is_context_sensitive
from core.internal_switches import ALIGN_CAD_KEY_INFO, ALIGN_STORE_SENTENCES, is_enabled
from core.key_info_check import REVIEW_PROBLEM as KEY_INFO_PROBLEM
from core.key_info_check import find_key_info_issues, review_detail
from core.review_context import neighbour_contexts
from core.translation_core.drawing_job import DrawingJob
from core.translation_core.rules_memory import final_for_session

# ── ③ 上下文 ──


def review_neighbours(job: DrawingJob) -> None:
    """R3.2：复查时带前后各 3 条文字（按图纸里文字实体的先后取）。

    取法和按文件走、Word 是同一份（``core.review_context``）；图纸不分块，整张图一块。
    """
    job.shell._review_contexts = neighbour_contexts(job.texts)


# ── ⑤ 收下模型译文 ──


def receive(job: DrawingJob) -> None:
    """R5.9：逐条收下，数字对不上、有乱码的不用；复查看过的只查硬伤。"""
    job.shell._drawing_receive(job)


def confirm_language(job: DrawingJob) -> None:
    """R5.6：拿不准语种的请模型翻并回报语种，回报的就是目标语言时保留原文、不标复核。"""
    job.shell._drawing_confirm_language(job)


# ── ⑥ 修复 ──


def repair_residuals(job: DrawingJob) -> None:
    """R6.2：译文里还夹着原文的，带着残留片段请模型补译。"""
    job.shell._drawing_repair_residuals(job)


def typography(job: DrawingJob) -> None:
    """Q7：按目标语言把标点和空格归一，只动这次模型译的；SHX 字体用普通空格。"""
    job.shell._drawing_typography(job)


# ── ⑤ 定稿后的检查 ──


def key_info(job: DrawingJob) -> None:
    """R5.12：证件号、日期、人名与原文对不上的标需复核（内部开关 align_cad_key_info）。

    判断和另外几种走法是同一份（``key_info_check.find_key_info_issues``）。有记忆库会话时经会话核对，
    记忆库里设定过译法的人名以用户的写法为准（与 Excel、Word 相同）。
    """
    shell = job.shell
    if not is_enabled(ALIGN_CAD_KEY_INFO) or shell.trust_translations:
        return
    translations, found, options = job.translations, job.quality_review, job.options
    final = {text: translations[text] for text in job.checked_texts if text in translations and text not in found}
    session = shell._term_session
    if session is not None:
        issues = session.check_key_info(final, source_lang=options.source_lang)
    else:
        issues = find_key_info_issues(final, source_lang=options.source_lang, target_lang=options.target_lang)
        if issues:
            shell._emit(
                "translate", 1, 1,
                f"有 {len(issues)} 处译文中的证件号、日期或人名与原文对不上，已在译文对照表中标记需复核",
                fraction=1.0, level="WARN",
            )
    for text, items in issues.items():
        found[text] = ("key_info", f"{KEY_INFO_PROBLEM}：{review_detail(items)}")


def terms_not_applied(job: DrawingJob) -> None:
    """R5.11：「始终采用」的词条重译后仍没采用：照常写进图纸、在对照表里标需复核。

    判断和另外几种走法是同一份（记忆库会话的 ``not_applied_texts`` / ``not_applied_detail``）。
    """
    session = job.shell._term_session
    if session is None:
        return
    for text in sorted(session.not_applied_texts()):
        if text in job.translations:
            job.term_review[text] = session.not_applied_detail(text)
    job.stats.term_not_applied = len(job.term_review)


# ── ⑨ 进不进记忆库 ──


def close_memory(job: DrawingJob) -> None:
    """R9.3：收尾记忆库会话，模型新译的短词在「自动识别场景」下自动保存（R9.5）。

    交给会话的译文和按文件走的是同一个挑法（:func:`rules_memory.final_for_session`）；
    次数按图纸里每段文字（MTEXT 按格式分开的每一截）出现几次数。
    """
    shell = job.shell
    session = shell._term_session
    if session is None:
        return
    shell._term_stage = "translate"
    occurrences: dict[str, int] = {}
    for unit in job.candidates:
        for text in [run.text for run in unit.runs] if unit.runs else [unit.plain_text]:
            occurrences[text] = occurrences.get(text, 0) + 1
    shell.term_memory.close(session, final_for_session(job), counts=occurrences)


def store_sentences(job: DrawingJob) -> None:
    """R9.1：整句最终译文存进记忆库（内部开关 align_store_sentences），下次翻同一张图直接复用。

    存法和按文件走是同一份（``aligned_quality_steps.store_final_sentences``，R9.2 入库口照样拦）。
    不存：复查后才采用的、写最后一版的、术语没照用的、有质量问题的、保留原文的、与原文相同的，
    以及「自动识别场景」下离开上下文会译错的短词（它们另存成带备注的词条）。
    """
    shell = job.shell
    session = shell._term_session
    if session is None or shell.quality_steps is None or shell.term_memory is None:
        return
    if not is_enabled(ALIGN_STORE_SENTENCES):
        return
    smart = bool(getattr(shell.term_memory, "smart_mode", False))
    kept = {
        text: value
        for text, value in final_for_session(job).items()
        if text not in job.term_review
        and text not in job.quality_review
        and text not in job.kept_texts
        and value
        and value.strip() != text.strip()
        and not (smart and is_context_sensitive(text))
    }
    if kept:
        shell.quality_steps.store_sentences(
            kept,
            pair_for_text=shell.term_memory.pair_for(session),
            target_lang=job.options.target_lang,
            log=shell._term_log,
        )
