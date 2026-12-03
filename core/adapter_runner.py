"""格式适配器的通用执行器（扩展性阶段 D）。

所有格式适配器共用这一个执行器：适配器只负责「取字」和「写回」（``core/format_adapter.py``
的 ``AdapterHost``），其余与 CAD、PDF 原位替换同一套零件——

1. ``host.extract`` 取出单元；``locked`` 的、没有文字的原样写回，其余登记进台账
   （``core/unit_ledger.py``）；
2. 源语言为「自动识别」时，每个文件一次语言预检（``core/language_preflight.py``），定下
   记忆库按哪些语言对查；
3. 「自动识别场景」时先通读写一段文档说明；记忆库会话（``DocumentTermMemory``）整段复用，
   其余经 ``TextTranslationService`` 分批翻译（速率与重试、提示词、逐批日志、句中词条核对）；
4. 残留体检（``run_residual_pass``）；
5. ``host.write`` 按「双语对照」开关写出；
6. 需复核的单元汇总成一份「需复核清单.txt」放在输出目录里。

复核口径与 CAD、PDF 原位替换一致：没拿到译文的单元保留原文、记「未获得译文」、计入需复核；
有译文但体检发现仍有原文、或未采用设定译法的，保留译文并计入需复核。模型原样还回原文（或质量
校验把译文退回原文）也算没拿到译文——原文确实是要翻的源语言文字时（与 Excel、Word 的「未译源文」
同一个判据），不算已翻译、不进记忆库。

``TextUnit.protected`` 里的片段（行内代码、链接地址）翻译前换成 ``⟦1⟧`` 这样的标记，
翻译后换回；标记没有原样回来的单元保留原文并计入需复核，保证这些片段一个字符不变。

段内格式（``TextUnit.marked``，``<g1>…</g1>``）与 Word 共用 ``core/word_inline_marks.py``：
``InlineMarkEngine`` 包住引擎，把带标记的原文发出去、收回带标记的译文；记忆库命中的、
仅译文模式下另走一路翻的、标记没完整回来的、体检改过的，定稿后用 ``place_marks`` 让模型只补
标记。补不上的 ``marked_translation`` 留空，适配器按整段写法写回。校验、记忆库和复核只看纯文本。

仅译文模式下，原文是中文时，已经夹着外文的内容（「土石方工程合计 Total of Earthworks」）
与 Excel、Word 同一套规则单独翻（``core/mixed_language.py``）：整体翻成目标语言、不用记忆库；
模型认为原文已有双语的再整体翻一遍，仍翻不出的保留原文、计入需复核；译文里仍夹着没翻的外文的
保留译文、计入需复核。双语对照模式不分流，照常翻译。

执行器不认识任何具体格式；暂停在文件之间和两批请求之间生效，停止时已拿到的译文照常写出。
"""

from __future__ import annotations

import re
import threading
import time
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from loguru import logger

from core.source_layout import SourceLayout
from core.bilingual_writer import bilingual_output_name
from core.output_metadata import build_translation_metadata, write_translation_metadata
from core.post_write_check import PROBLEM_UNIT, STATUS_TEXT, missing_translations
from core.aligned_quality_steps import ServiceQualitySteps, residual_reason
from core.document_profile import append_profile, is_context_sensitive
from core.document_terms import make_term_picker
from core.internal_switches import (
    ALIGN_DOCUMENT_TERMS,
    ALIGN_POST_WRITE_CHECK,
    ALIGN_RESIDUAL_REPAIR,
    ALIGN_REVIEW_CONTEXT,
    ALIGN_SKIP_LITERALS,
    ALIGN_STORE_SENTENCES,
    UNIFIED_CORE_EXTENSIONS,
    UNIFIED_CORE_PPTX,
    UNIFIED_CORE_SUBTITLE,
    UNIFIED_CORE_TEXT,
    is_enabled,
)
from core.file_progress import FileProgressReporter, file_progress_id
from core.format_adapter import TARGET_LANG_OPTION_KEY, AdapterError, AdapterHost
from core.language_preflight import AUTO_SOURCE_LANG, preflight_file_source_languages
from core.language_registry import get_source_lang_display, get_target_lang_display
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
from core.nothing_translated import NothingTranslatedError
from core.request_log import BatchRequestLog
from core.request_progress import BATCH_EVENT_DONE
from core.residual_pipeline import run_residual_pass
from core.review_context import contexts_by_block, sent_blocks
from core.runner_base import BaseTaskRunner
from core.user_facing_errors import user_facing_reason
from core.task_runner_messages import DoneMsg, ErrorMsg, LogMsg, ProgressMsg, StoppedMsg
from core.translation_coverage import looks_like_source_text
from core.translation_filter import is_standalone_literal
from core.unit_ledger import (
    STATE_CLEAN,
    STATE_NEEDS_REVIEW,
    STATE_SKIPPED,
    UnitLedger,
)
from core.word_inline_marks import PLACE_MARKS_BATCH, InlineMarkEngine, place_marks, strip_marks
from engines.base_engine import engine_supports_chat
from translator_adapter import (
    MODE_BILINGUAL,
    MODE_TRANSLATION_ONLY,
    STATUS_LOCKED,
    STATUS_MEMORY,
    STATUS_NEEDS_REVIEW,
    STATUS_TRANSLATED,
    STATUS_UNTRANSLATED,
    OutputFile,
    TextUnit,
    TranslatedUnit,
)

from core.translation_core.wording import (  # noqa: E402 - 新旧两条流程同一份文字
    EXTRACT_SHARE as _EXTRACT_SHARE,
    PROGRESS_SCALE as _PROGRESS_SCALE,
    PROTECT_HINT as _PROTECT_HINT,
    REASON_CHECK_FAILED,
    REASON_KEY_INFO,
    REASON_MIXED_KEPT,
    REASON_MIXED_LEFTOVER,
    REASON_MIXED_NOISE,
    REASON_MIXED_UNCERTAIN,
    REASON_PROTECTED,
    REASON_RESIDUAL,
    REASON_REVIEW_DRAFT,
    REASON_TERM,
    REASON_UNTRANSLATED,
    REVIEW_ACCEPTED_TYPE,
    REVIEW_ITEMS_IN_RESULT,
    REVIEW_LIST_NAME,
    STAGE_READ as _STAGE_READ,
    STAGE_TRANSLATE as _STAGE_TRANSLATE,
    STAGE_WRITE as _STAGE_WRITE,
    TRANSLATE_SHARE as _TRANSLATE_SHARE,
)
from core.translation_core.rules_units import mask_protected, unmask_protected  # noqa: E402

#: 统一翻译核心（工作包 5.1）按格式的切换开关（细则 10.3：哪种格式的新流程出问题，就把哪种切回旧流程）。
#: 内置的三种各一个，别人做的扩展格式共用一个。
UNIFIED_CORE_SWITCHES = {
    "pptx": UNIFIED_CORE_PPTX,
    "text": UNIFIED_CORE_TEXT,
    "subtitle": UNIFIED_CORE_SUBTITLE,
}


def unified_core_switch(surface_key: str) -> str:
    return UNIFIED_CORE_SWITCHES.get(str(surface_key or ""), UNIFIED_CORE_EXTENSIONS)


# ── 执行器 ──────────────────────────────────────────────────────────────────


@dataclass
class _Plan:
    """一个文件的单元，以及每个要翻译的单元送去翻译的文字。"""

    units: list[TextUnit]
    #: 单元 id → 送去翻译的文字（受保护片段已换成标记）；不在这里的单元原样写回。
    sent: dict[str, str] = field(default_factory=dict)
    #: 单元 id → 第 i 个标记对应的原片段。
    masks: dict[str, list[str]] = field(default_factory=dict)
    #: 单元 id → 带段内格式标记、送去翻译的原文（受保护片段同样换成了 ``⟦i⟧``）。
    marked: dict[str, str] = field(default_factory=dict)
    #: 送去翻译的纯文本 → 带标记的版本（``InlineMarkEngine`` 按它换）；同一句话格式不同时取第一个。
    mark_sources: dict[str, str] = field(default_factory=dict)
    #: 整段只是型号代码、标准号、网址路径的单元 id：原样写回，不送翻译（R1.1）。
    literals: set[str] = field(default_factory=set)


@dataclass
class _Translated:
    """一个文件的翻译结果，都按送去翻译的文字记。"""

    #: → 译文（定稿，不带格式标记）。
    translations: dict[str, str] = field(default_factory=dict)
    #: → 来源：memory / model。
    origins: dict[str, str] = field(default_factory=dict)
    #: → 复核原因（有译文的保留译文，没有的保留原文）。
    reasons: dict[str, str] = field(default_factory=dict)
    #: 停止时还没翻的。
    unfinished: set[str] = field(default_factory=set)
    #: 规则没过、模型复查判意思一致而采用的 → 模型的理由（不标复核，不存记忆库）。
    review_accepted: dict[str, str] = field(default_factory=dict)
    #: 复查几轮仍没通过、写入最后一版译文的 → 复查意见（标需复核，不存记忆库）。
    review_drafts: dict[str, str] = field(default_factory=dict)
    #: 包了段内格式标记的引擎（这个文件有带标记的单元时）；``marked_translations`` 是模型带回的标记。
    mark_engine: InlineMarkEngine | None = None
    #: 残留体检投出的序号写法（存记忆库时按它统一，与 Excel、Word 相同）。
    convention: str = ""


@dataclass
class _ReviewEntry:
    file: str
    unit: str
    source: str
    reason: str
    #: True when the output keeps the source text here, False when it keeps the translation.
    kept_source: bool = True


def _has_text(value: str) -> bool:
    return any(char.isalpha() for char in value)


def _same_text(left: str, right: str) -> bool:
    return " ".join(left.split()).casefold() == " ".join(right.split()).casefold()


def _lang_base(code: str) -> str:
    return re.split(r"[-_]", str(code or "").strip().lower(), maxsplit=1)[0]


class AdapterTaskRunner(BaseTaskRunner):
    """按文件逐个处理：取字 → 识别语言 → 记忆库 + 模型翻译 → 体检 → 写回。"""

    _thread_name = "adapter-translation"

    def __init__(
        self,
        files: list[Any],
        *,
        host: AdapterHost,
        service: Any,
        source_root: Path,
        output_dir: Path,
        target_lang: str,
        source_lang: str = AUTO_SOURCE_LANG,
        bilingual: bool = False,
        options: Mapping[str, Any] | None = None,
        key_overrides: dict[str, str] | None = None,
        label: str = "",
        translation_parameters: Mapping[str, Any] | None = None,
        output_mode: str = "task_folder",
        fallback_used: str = "",
        surface_key: str = "extension",
    ) -> None:
        self._init_runner_shell()
        self._files = list(files)
        self._host = host
        self._service = service
        self._source_root = Path(source_root)
        self._layout: SourceLayout | None = None
        self._output_dir = Path(output_dir)
        self._target_lang = target_lang
        self._source_lang = str(source_lang or AUTO_SOURCE_LANG)
        self._mode = MODE_BILINGUAL if bilingual else MODE_TRANSLATION_ONLY
        # 交给适配器的开关值，带上目标语言（写回时改语言属性、断行规则用）。
        self._options = {**dict(options or {}), TARGET_LANG_OPTION_KEY: target_lang}
        self._key_overrides = dict(key_overrides or {})
        self._label = label
        self._translation_parameters = dict(translation_parameters or {})
        self._output_mode = str(output_mode or "task_folder")
        self._fallback_used = str(fallback_used or "")
        self._surface_key = str(surface_key or "extension")
        self._pause_event = threading.Event()
        self._file_progress = FileProgressReporter(self._queue, self._files, self._source_root)
        weights = [1.0 + self._size_kb(item) / 50 for item in self._files] or [1.0]
        total = sum(weights)
        self._file_shares = [weight / total for weight in weights]
        self._file_offsets = [sum(self._file_shares[:index]) for index in range(len(weights))]
        self._term_memory: Any = None
        self._api_calls = 0
        self._api_calls_lock = threading.Lock()
        self._tm_hits = 0
        self._review: list[_ReviewEntry] = []
        # 规则没过、复查判意思一致而采用的：不算需复核，结果报告里单列一行。
        self._review_accepted: list[_ReviewEntry] = []
        self._languages: dict[str, list[str]] = {}
        self._core: Any = None

    # ── 暂停 ─────────────────────────────────────────────────────────────

    def _before_start(self) -> None:
        self._pause_event.clear()

    def pause(self) -> None:
        self._pause_event.set()

    def resume(self) -> None:
        self._pause_event.clear()

    def _wait_if_paused(self) -> None:
        """暂停时在这里等：文件之间，或两批请求之间（批次回调里，不再发出新的一批）。"""
        while self._pause_event.is_set() and not self._stop_event.is_set():
            time.sleep(0.05)

    # ── 进度 ─────────────────────────────────────────────────────────────

    @staticmethod
    def _size_kb(item: Any) -> float:
        size = getattr(item, "size_kb", None)
        if isinstance(size, (int, float)):
            return float(size)
        try:
            return Path(item.path).stat().st_size / 1024
        except OSError:
            return 0.0

    def _progress(self, index: int, fraction: float, stage: str, activity: str) -> None:
        """整批进度：前面的文件 + 当前文件的 ``fraction``（phase_total = 0，界面直接用比例）。"""
        share = self._file_offsets[index] + self._file_shares[index] * max(0.0, min(1.0, fraction))
        total = len(self._files)
        detail = f"{activity}：第 {index + 1} / {total} 个文件" if total > 1 else activity
        self._queue.put(
            ProgressMsg(
                0,
                0,
                f"{stage} · {detail}",
                int(round(min(1.0, share) * _PROGRESS_SCALE)),
                _PROGRESS_SCALE,
            )
        )

    def _term_picker_option(self) -> dict[str, Any]:
        """「自动识别场景」：每个文件里反复出现的词先定统一译法，随批附上（R7.1，与 Excel、Word、CAD 相同）。"""
        service = self._service
        settings = getattr(service, "settings", None)
        if not is_enabled(ALIGN_DOCUMENT_TERMS) or not getattr(service, "smart_mode", False) or settings is None:
            return {}
        engine = service.engine()
        if not engine_supports_chat(engine):
            return {}
        return {"term_picker": make_term_picker(settings, engine, target_lang=self._target_lang, log=self._log)}

    def _count_requests(self, event: Any) -> None:
        if getattr(event, "kind", "") == BATCH_EVENT_DONE:
            with self._api_calls_lock:
                self._api_calls += 1

    # ── 主流程 ───────────────────────────────────────────────────────────

    def _run(self) -> None:
        started = time.monotonic()
        results: list[dict[str, Any]] = []
        try:
            self._output_dir.mkdir(parents=True, exist_ok=True)
            self._file_progress.emit_many("waiting", "extract")
            self._term_memory = self._service.term_memory(log=self._log, **self._term_picker_option())
            for index, item in enumerate(self._files):
                self._wait_if_paused()
                if self._stop_event.is_set():
                    self._stopped(results, index)
                    return
                results.append(self._process_file(index, item))
                if self._stop_event.is_set():
                    self._stopped(results, index + 1)
                    return
        except Exception as exc:  # noqa: BLE001 - a crash ends the task with a sentence
            logger.opt(exception=exc).error(f"[{self._label or '扩展'}] 任务出错：{exc!r}")
            message = user_facing_reason(exc, fallback="出现意外问题，任务未能完成。")
            self._log("ERROR", message)
            self._queue.put(
                ErrorMsg(
                    message=message,
                    output_dir=str(self._output_dir),
                    files=results,
                    review=self._review_summary(),
                    terms=self._finish_terms(),
                )
            )
            return
        review = self._review_summary()
        if results and not any(result.get("success") for result in results):
            self._queue.put(
                ErrorMsg(
                    message=str(results[0].get("error") or "所有文件均未能生成。"),
                    output_dir=str(self._output_dir),
                    files=results,
                    review=review,
                    terms=self._finish_terms(),
                )
            )
            return
        self._queue.put(
            DoneMsg(
                output_dir=str(self._output_dir),
                file_results=results,
                elapsed_sec=round(time.monotonic() - started, 2),
                tm_hit_count=self._tm_hits,
                api_call_count=self._api_calls,
                files=results,
                review=review,
                terms=self._finish_terms(),
                language={"detected": dict(self._languages)} if self._languages else {},
            )
        )

    def _stopped(self, results: list[dict[str, Any]], next_index: int) -> None:
        for item in self._files[next_index:]:
            results.append(self._file_result(item, status="unstarted", success=False))
        self._file_progress.emit_many("unstarted", "not_started")
        self._log("WARN", "任务已停止")
        self._queue.put(
            StoppedMsg(
                message="已停止",
                output_dir=str(self._output_dir),
                files=results,
                review=self._review_summary(),
                terms=self._finish_terms(),
            )
        )

    def _file_result(self, item: Any, *, status: str, success: bool, **extra: Any) -> dict[str, Any]:
        path = Path(item.path)
        return {
            "name": path.name,
            "file_id": file_progress_id(path),
            "output_path": "",
            "success": success,
            "status": status,
            "review_count": 0,
            **extra,
        }

    def _relative(self, path: Path) -> Path:
        # 根外同名的文件各放进来源文件夹名的子文件夹，不互相覆盖（#288）。
        if self._layout is None:
            self._layout = SourceLayout([item.path for item in self._files], self._source_root)
        return self._layout.relative(path)

    def _output_path(self, path: Path) -> Path:
        relative = self._relative(path)
        name = bilingual_output_name(
            path.name,
            get_target_lang_display(self._target_lang) or self._target_lang,
            translation_only=self._mode == MODE_TRANSLATION_ONLY,
        )
        return self._output_dir / relative.parent / name

    # ── 一个文件 ─────────────────────────────────────────────────────────

    def _process_file(self, index: int, item: Any) -> dict[str, Any]:
        if is_enabled(unified_core_switch(self._surface_key)):
            return self._process_file_core(index, item)
        return self._process_file_legacy(index, item)

    def _process_file_core(self, index: int, item: Any) -> dict[str, Any]:
        """统一翻译核心（``core.translation_core``）跑一个文件；这里只把结果交回任务。"""
        from core.translation_core.pipeline import CoreFlow, Failure, Stopped

        path = Path(item.path)
        if self._core is None:
            self._core = CoreFlow(_RunnerShell(self))
        try:
            outcome = self._core.process_file(index, item, self._output_path(path))
        except Failure as failure:
            return self._failed(item, failure.cause, fallback=failure.fallback)
        except Stopped:
            self._file_progress.emit(path, "stopped", "not_started", force=True)
            return self._file_result(item, status="stopped", success=False)
        job, ledger, review_count = outcome.job, outcome.ledger, outcome.review_count
        return self._file_done(index, item, job.output, job.units, job.written, ledger, review_count)

    def _file_done(
        self,
        index: int,
        item: Any,
        output: OutputFile,
        units: list[TextUnit],
        written: list[TranslatedUnit],
        ledger: UnitLedger,
        review_count: int,
    ) -> dict[str, Any]:
        path = Path(item.path)
        name = path.name
        unfinished_count = sum(1 for record in ledger.records() if record.skip_reason == "stopped")
        result = self._file_result(
            item,
            status="needs_review" if review_count else "completed",
            success=True,
            output_path=str(output.path),
            review_count=review_count,
            unit_count=len(units),
            translated_count=sum(1 for unit in written if unit.status == STATUS_TRANSLATED),
            memory_count=sum(1 for unit in written if unit.status == STATUS_MEMORY),
            unfinished_text_count=unfinished_count,
            ledger=ledger.counts(),
        )
        self._file_progress.emit(path, "generated", "done", result=result)
        self._progress(index, 1.0, _STAGE_WRITE, "已写出")
        if review_count:
            self._log("WARN", f"{name}：已写出，{review_count} 段需复核")
        elif unfinished_count:
            self._log("WARN", f"{name}：已写出已翻译的部分，{unfinished_count} 段停止时尚未翻译，保留原文")
        else:
            self._log("OK", f"{name}：已写出")
        return result

    def _translation_metadata(self, path: Path) -> dict[str, Any]:
        return build_translation_metadata(
            surface=self._surface_key,
            source_path=path,
            target_lang=self._target_lang,
            source_lang=self._source_lang,
            parameters=self._translation_parameters,
            output_mode=self._output_mode,
            fallback_used=self._fallback_used,
        )

    def _process_file_legacy(self, index: int, item: Any) -> dict[str, Any]:
        """旧流程，统一核心的开关关着时用；某种格式在新流程上一个完整的内部周期没出问题后删（工作包 5.6）。"""
        path = Path(item.path)
        name = path.name
        self._file_progress.emit(path, "active", "extract")
        self._progress(index, 0.0, _STAGE_READ, "正在读取")
        try:
            units = self._host.extract(path, self._options)
        except AdapterError as exc:
            return self._failed(item, exc, fallback="无法读取此文件。")
        plan = self._plan(units)
        self._log("INFO", f"{name}：共 {len(units)} 段，需要翻译 {len(plan.sent)} 段")
        if plan.literals:
            self._log("INFO", f"{name}：{len(plan.literals)} 段只是型号代码、标准号或网址路径，原样保留")
        self._progress(index, _EXTRACT_SHARE, _STAGE_READ, "读取完成")

        try:
            translated = self._translate(index, item, plan)
        except NothingTranslatedError as exc:
            return self._failed(item, exc, fallback=str(exc))
        translations, origins, reasons, unfinished = (
            translated.translations,
            translated.origins,
            translated.reasons,
            translated.unfinished,
        )

        ledger = UnitLedger()
        written: list[TranslatedUnit] = []
        review_count = 0
        for unit in units:
            ledger.register(unit.id, source_text=unit.text, source_anchor=unit.context or unit.id)
            sent = plan.sent.get(unit.id)
            if sent is None:
                skip_reason = "locked" if unit.locked else "literal" if unit.id in plan.literals else "no_text"
                ledger.set_state(unit.id, STATE_SKIPPED, skip_reason=skip_reason)
                written.append(TranslatedUnit(unit.id, unit.text, unit.text, STATUS_LOCKED))
                continue
            value = translations.get(sent)
            if value is not None and plan.masks.get(unit.id):
                value = unmask_protected(value, plan.masks[unit.id])
                if value is None:
                    reasons[sent] = REASON_PROTECTED
            elif value is not None and unit.protected and not plan.masks.get(unit.id):
                # 原文里有 ⟦ ⟧ 没法换标记：事后核对片段是否都在。
                if any(fragment not in value for fragment in unit.protected):
                    value = None
                    reasons[sent] = REASON_PROTECTED
            if value is None:
                if sent in unfinished:
                    ledger.set_state(unit.id, STATE_SKIPPED, skip_reason="stopped")
                    written.append(TranslatedUnit(unit.id, unit.text, unit.text, STATUS_UNTRANSLATED))
                    continue
                reason = reasons.get(sent) or REASON_UNTRANSLATED
                ledger.set_state(unit.id, STATE_NEEDS_REVIEW, evidence=reason)
                written.append(TranslatedUnit(unit.id, unit.text, unit.text, STATUS_UNTRANSLATED))
                self._review.append(_ReviewEntry(str(self._relative(path)), self._unit_label(unit), unit.text, reason))
                review_count += 1
                continue
            reason = reasons.get(sent)
            if reason:
                ledger.set_state(unit.id, STATE_NEEDS_REVIEW, evidence=reason)
                written.append(TranslatedUnit(unit.id, unit.text, value, STATUS_NEEDS_REVIEW))
                self._review.append(
                    _ReviewEntry(str(self._relative(path)), self._unit_label(unit), unit.text, reason, kept_source=False)
                )
                review_count += 1
                continue
            if sent in translated.review_accepted:
                self._review_accepted.append(
                    _ReviewEntry(
                        str(self._relative(path)), self._unit_label(unit), unit.text,
                        translated.review_accepted[sent], kept_source=False,
                    )
                )
            ledger.set_state(unit.id, STATE_CLEAN, evidence=origins.get(sent, ""))
            status = STATUS_MEMORY if origins.get(sent) == "memory" else STATUS_TRANSLATED
            written.append(TranslatedUnit(unit.id, unit.text, value, status))
        assert not ledger.unresolved(), "every unit must have a final state"
        self._attach_marks(plan, written, translated)

        if self._stop_event.is_set() and not any(unit.changed for unit in written):
            # 一处译文都没拿到就停了：不写一份和原文一样的文件。
            self._forget_review(path)
            self._file_progress.emit(path, "stopped", "not_started", force=True)
            return self._file_result(item, status="stopped", success=False)

        self._file_progress.emit(path, "active", "generate")
        self._progress(index, _EXTRACT_SHARE + _TRANSLATE_SHARE, _STAGE_WRITE, "正在写出")
        out_path = self._output_path(path)
        try:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            output = self._host.write(path, written, self._mode, out_path, self._options)
            if not write_translation_metadata(output.path, self._translation_metadata(path)):
                logger.debug("扩展输出不支持写入 XL_Translator 文件属性：%s", output.path)
        except (AdapterError, OSError) as exc:
            self._forget_review(path)
            return self._failed(item, exc, fallback="无法写出此文件。")
        review_count += self._adapter_review(path, units, output)
        if is_enabled(ALIGN_POST_WRITE_CHECK):
            review_count += self._post_write_check(path, units, written, output)
        return self._file_done(index, item, output, units, written, ledger, review_count)

    def _adapter_review(self, path: Path, units: list[TextUnit], output: OutputFile) -> int:
        """``write`` 自己报的需复核：逐条进需复核清单（写进去的是译文）；返回条数。

        只给了 ``review_count`` 的旧适配器照旧只计数；两样都给时取大的。
        """
        by_id = {unit.id: unit for unit in units}
        for item in output.review_items:
            unit = by_id.get(item.id)
            where = item.context or (self._unit_label(unit) if unit is not None else "")
            self._review.append(
                _ReviewEntry(
                    str(self._relative(path)),
                    where,
                    unit.text if unit is not None else "",
                    item.reason,
                    kept_source=False,
                )
            )
        return max(0, int(output.review_count), len(output.review_items))

    def _post_write_check(
        self, path: Path, units: list[TextUnit], written: list[TranslatedUnit], output: OutputFile
    ) -> int:
        """成品体检（R5.15）：重新取出写好的文件里的文字，拿到了译文却在文件里找不到的，计入需复核。

        需复核的、保留原文的已经在清单里，不再重复报。读不了成品只记一行日志，不影响交付。
        """
        candidates = [
            (unit.id, unit.translation)
            for unit in written
            if unit.status in (STATUS_TRANSLATED, STATUS_MEMORY) and not _same_text(unit.translation, unit.text)
        ]
        if not candidates:
            return 0
        try:
            output_units = self._host.extract(Path(output.path), self._options)
        except (AdapterError, OSError) as exc:
            logger.warning(f"[{self._label or '扩展'}] 成品体检读不了 {Path(output.path).name}：{exc!r}")
            self._log("WARN", f"{path.name}：未能重新读取写好的文件做体检，请打开文件核对译文是否完整")
            return 0
        missing = set(missing_translations((unit.text for unit in output_units), candidates))
        if not missing:
            return 0
        by_id = {unit.id: unit for unit in units}
        for unit in written:
            if unit.id in missing:
                source = by_id[unit.id]
                self._review.append(
                    _ReviewEntry(
                        str(self._relative(path)),
                        self._unit_label(source),
                        source.text,
                        f"{PROBLEM_UNIT}：{STATUS_TEXT}",
                        kept_source=True,
                    )
                )
        self._log("WARN", f"{path.name}：写出后的文件里有 {len(missing)} 段找不到译文，已列入需复核清单")
        return len(missing)

    def _forget_review(self, path: Path) -> None:
        relative = str(self._relative(path))
        self._review = [entry for entry in self._review if entry.file != relative]
        self._review_accepted = [entry for entry in self._review_accepted if entry.file != relative]

    def _failed(self, item: Any, exc: BaseException, *, fallback: str) -> dict[str, Any]:
        path = Path(item.path)
        # 适配器的原始报错（可能是英文、带路径）只进日志文件；界面上是一句人话。
        logger.warning(f"[{self._label or '扩展'}] {path.name}：{exc!r}")
        message = user_facing_reason(exc, fallback=fallback)
        self._log("ERROR", f"{path.name}：{message}")
        result = self._file_result(item, status="failed", success=False, error=message)
        self._file_progress.emit(path, "failed", "done", result=result, force=True)
        return result

    def _attach_marks(self, plan: _Plan, written: list[TranslatedUnit], translated: _Translated) -> None:
        """给带段内格式的单元填 ``marked_translation``。

        模型带回、去掉标记与定稿一字不差的直接用；其余（记忆库命中、另走一路翻的、标记没完整
        回来的、体检改过的）让模型只补标记（``place_marks``，与 Word 同一个），补不上的留空。
        保留原文的单元就是带标记的原文。
        """
        if not plan.marked:
            return
        by_id = {unit.id: unit for unit in plan.units}
        known = translated.mark_engine.marked_translations if translated.mark_engine is not None else {}
        missing: list[tuple[str, str, str]] = []
        for unit in written:
            marked_sent = plan.marked.get(unit.id)
            if marked_sent is None:
                continue
            source = by_id[unit.id]
            if unit.translation == unit.text:
                unit.marked_translation = source.marked
                continue
            entry = known.get(plan.sent[unit.id])
            candidate = None
            if entry is not None and entry[0] == marked_sent:
                masks = plan.masks.get(unit.id)
                candidate = unmask_protected(entry[1], masks) if masks else entry[1]
            if candidate is not None and strip_marks(candidate).strip() == unit.translation:
                unit.marked_translation = candidate.strip()
            else:
                missing.append((unit.id, source.marked, unit.translation))
        if not missing or self._stop_event.is_set():
            return
        engine = self._service.engine()
        if engine_supports_chat(engine):
            with self._api_calls_lock:
                self._api_calls += -(-len(missing) // PLACE_MARKS_BATCH)
        placed = place_marks(
            engine,
            missing,
            should_stop=self._stop_event.is_set,
            log=lambda message: logger.info(f"[{self._label or '扩展'}] {message}"),
        )
        for unit in written:
            if unit.id in placed:
                unit.marked_translation = placed[unit.id][1]
        logger.info(f"[{self._label or '扩展'}] 段内格式：补标记 {len(placed)}/{len(missing)} 处")

    @staticmethod
    def _unit_label(unit: TextUnit) -> str:
        # context 是适配器写给人看的位置（「第 3 行」）；没写才退回内部 id。
        return unit.context or unit.id

    def _plan(self, units: list[TextUnit]) -> _Plan:
        plan = _Plan(units=units)
        skip_literals = is_enabled(ALIGN_SKIP_LITERALS)
        for unit in units:
            if unit.locked or not _has_text(unit.text):
                continue
            if skip_literals and is_standalone_literal(unit.text, self._target_lang, self._source_lang):
                # 与 Word、Excel 同一个判据（should_translate）再收紧一档，见 is_standalone_literal。
                plan.literals.add(unit.id)
                continue
            masked, found = mask_protected(unit.text, unit.protected)
            plan.sent[unit.id] = masked
            if found:
                plan.masks[unit.id] = found
            if unit.marked and strip_marks(unit.marked) == unit.text:
                # 受保护片段跨在格式标记两边时换不成同样的 ⟦i⟧，这一段就不带标记。
                marked, marked_found = mask_protected(unit.marked, unit.protected)
                if marked_found == found and strip_marks(marked) == masked:
                    plan.marked[unit.id] = marked
                    plan.mark_sources.setdefault(masked, marked)
        return plan

    def _lang_pairs(self, index: int, item: Any, texts: list[str]) -> list[str] | None:
        """源语言为自动识别时：这个文件一次语言预检，返回记忆库要查的语言对。"""
        if self._source_lang != AUTO_SOURCE_LANG or not texts:
            return None
        engine = self._service.engine()
        if not engine_supports_chat(engine):
            return None
        path = Path(item.path)
        self._file_progress.emit(path, "active", "detect")
        self._progress(index, _EXTRACT_SHARE, _STAGE_TRANSLATE, "正在识别原文语言")
        result = preflight_file_source_languages(
            texts, target_lang=self._target_lang, request=lambda system, user: engine.chat(system, user)
        )
        if result.requested:
            with self._api_calls_lock:
                self._api_calls += 1
        if result.source_langs:
            self._languages[path.name] = list(result.source_langs)
            self._log(
                "INFO",
                f"{path.name}：已识别原文语言：" + "、".join(get_source_lang_display(code) for code in result.source_langs),
            )
            pairs = list(result.tm_lang_pairs(self._target_lang))
            return pairs or None
        if result.error:
            self._log("WARN", f"{path.name}：未能识别原文语言，记忆库按常见原文语言查找")
        return None

    def _translate(self, index: int, item: Any, plan: _Plan) -> _Translated:
        """记忆库 + 模型翻译 + 体检，结果按送去翻译的文字记。"""
        path = Path(item.path)
        texts = list(dict.fromkeys(plan.sent.values()))
        result = _Translated()
        translations, origins, reasons = result.translations, result.origins, result.reasons
        if not texts:
            return result
        service = self._service
        lang_pairs = self._lang_pairs(index, item, texts)

        profile = ""
        if service.smart_mode and not self._stop_event.is_set():
            self._progress(index, _EXTRACT_SHARE, _STAGE_TRANSLATE, "正在通读文档，概括文档说明")
            profile = str(service.document_profile(texts, log=self._log) or "").strip()
            with self._api_calls_lock:
                self._api_calls += 1

        # 仅译文模式下夹杂多种语言的内容单独翻，不用记忆库（与 Excel、Word 相同）。
        mixed = self._mixed_texts(path, texts)
        if mixed:
            self._log("INFO", f"有 {len(mixed)} 处内容夹杂多种语言，会单独翻译，不使用记忆库。")
        mixed_set = set(mixed)
        normal_texts = [text for text in texts if text not in mixed_set]

        self._file_progress.emit(path, "active", "translate", completed=0, total=len(texts))
        session = None
        if self._term_memory is not None:
            session = self._term_memory.open(
                normal_texts,
                profile=profile,
                file_path=path,
                location=path.name,
                lang_pairs=lang_pairs,
                log=self._log,
            )
            for text, value in session.hits.items():
                if value and text in normal_texts:
                    translations[text] = value
                    origins[text] = "memory"
        if translations:
            self._tm_hits += len(translations)
            self._log("INFO", f"{path.name}：记忆库已有译文 {len(translations)} 段")

        remaining = [text for text in normal_texts if text not in translations]
        already = len(translations)
        echoed: set[str] = set()

        def report_from(offset: int):
            def report(done: int, total: int) -> None:
                completed = min(len(texts), already + offset + done)
                self._file_progress.emit(path, "active", "translate", completed=completed, total=len(texts))
                fraction = completed / max(1, len(texts))
                self._progress(index, _EXTRACT_SHARE + _TRANSLATE_SHARE * fraction, _STAGE_TRANSLATE, "正在翻译")
                # 批次回调跑在提交批次的线程里：在这里等着就不会再发出新的一批请求。
                self._wait_if_paused()

            return report

        def on_error(message: str) -> None:
            self._log("ERROR" if "未能翻译" in message else "WARN", f"{path.name}：{message}")

        # 带段内格式的原文换成带标记的版本发出；没有这样的单元时不包。
        if plan.mark_sources:
            result.mark_engine = InlineMarkEngine(service.engine(), plan.mark_sources)
        prompt = service.system_prompt()
        if plan.masks:
            prompt = f"{prompt}\n{_PROTECT_HINT}"
        request_log = BatchRequestLog(self._log, unit="段", subject="内容", thread_name="adapter-translate-wait-log")

        def on_request(event: Any) -> None:
            request_log.on_event(event)
            self._count_requests(event)

        # 复查时带前后各 3 条原文（R3.2，与 Word 同一个取法）：按文件里的先后取，格式给了块时只在同一块里取。
        review_contexts = (
            contexts_by_block(texts, sent_blocks(plan.units, plan.sent)) if is_enabled(ALIGN_REVIEW_CONTEXT) else None
        )

        def model_translate(batch: list[str], offset: int, *, fail_if_nothing_translated: bool = False) -> dict[str, str]:
            return service.translate(
                batch,
                prompt=prompt,
                context=profile,
                term_session=session,
                progress=report_from(offset),
                should_stop=self._stop_event.is_set,
                error_callback=on_error,
                request_callback=on_request,
                engine=result.mark_engine,
                fail_if_nothing_translated=fail_if_nothing_translated,
                review_contexts=review_contexts,
            )

        with request_log:
            if remaining and not self._stop_event.is_set():
                # 记忆库没命中、也没有夹杂多种语言的内容：这一轮就是这个文件唯一的翻译请求，
                # 每一条都因为请求失败没拿到译文时这个文件算失败（core/nothing_translated）。
                model = model_translate(remaining, 0, fail_if_nothing_translated=not translations and not mixed)
                accepted = dict(getattr(model, "review_accepted", {}) or {})
                for text, why in (getattr(model, "rejected", {}) or {}).items():
                    # 以前退回的译文按「译文 = 原文」交回，这里误报成「模型原样返回」。
                    reasons[text] = f"{REASON_CHECK_FAILED}：{why}" if why else REASON_CHECK_FAILED
                drafts = dict(getattr(model, "drafts", {}) or {})
                for text, why in drafts.items():
                    # 写入最后一版译文、计入需复核，意见带着修改建议进报告；不存记忆库
                    reasons[text] = f"{REASON_REVIEW_DRAFT}：{why}" if why else REASON_REVIEW_DRAFT
                result.review_drafts.update(drafts)
                if accepted:
                    result.review_accepted.update(accepted)
                    self._log(
                        "INFO",
                        f"{path.name}：{len(accepted)} 段未通过自动检查，经复查意思一致，已采用",
                    )
                for text in remaining:
                    value = str(model.get(text) or "").strip()
                    if not value:
                        continue
                    if text not in accepted and self._echoes_source(path, text, value):
                        echoed.add(text)
                        continue
                    translations[text] = value
                    origins[text] = "model"
                if echoed:
                    self._log("WARN", f"{path.name}：{len(echoed)} 段模型返回的译文与原文相同，已保留原文并标记需复核")
            if mixed and not self._stop_event.is_set():
                self._translate_mixed(
                    mixed,
                    result,
                    prompt=append_profile(prompt, profile),
                    progress=report_from(len(remaining)),
                    on_error=on_error,
                    retranslate=lambda batch: model_translate(batch, len(remaining)),
                )
        unfinished = (
            {
                text
                for text in [*remaining, *mixed]
                if text not in translations and text not in echoed and text not in reasons
            }
            if self._stop_event.is_set()
            else set()
        )
        result.unfinished = unfinished

        # 残留修复阶梯（R6.2）打开时先修，关键信息核对和存记忆库看的是修完的最终译文（与 Excel 相同）。
        repair_first = is_enabled(ALIGN_RESIDUAL_REPAIR)
        if repair_first:
            self._repair_residuals(path, texts, result, profile=profile)

        # 记忆库：未采用「始终采用」词条设定译法的（已重译仍不符）保留译文、计入需复核；
        # 「自动识别场景」下模型新译的短词自动保存。夹杂多种语言的不存。
        if session is not None:
            for text in session.not_applied_texts():
                if text in translations:
                    detail = str(session.not_applied_detail(text) or "").strip()
                    note = f"{REASON_TERM}：{detail}" if detail else REASON_TERM
                    reasons[text] = f"{reasons[text]}；{note}" if text in reasons else note
            # 证件号、日期、人名与原文对不上的：保留译文、计入需复核，不改、不重译。
            final = {text: translations[text] for text in texts if text in translations}
            for text in session.check_key_info(final, source_lang=self._source_lang):
                note = f"{REASON_KEY_INFO}：{session.key_info_detail(text)}"
                reasons[text] = f"{reasons[text]}；{note}" if text in reasons else note
            self._term_memory.close(
                session,
                # 复查后采用的这次可以用，但不当作以后复用的标准译法。
                {
                    text: translations[text]
                    for text in remaining
                    if text in translations and text not in result.review_accepted
                    and text not in result.review_drafts
                },
                counts=Counter(text for text in plan.sent.values() if text not in mixed_set),
            )

        if not repair_first:
            # 残留体检：序号前缀之类能确定修好的直接改，改不了的保留译文、计入需复核。
            # 只留了「万」「亿」的（12万 m²）Excel、Word 记一条提示放行；这里没有那份报告，
            # 一并计入需复核，免得译文里的中文无人知道。
            residual = run_residual_pass(
                [(text, translations[text]) for text in texts if text in translations],
                target_lang=self._target_lang,
            )
            translations.update(residual.fixes)
            for report_item in (*residual.needs_review, *residual.released_notes):
                reasons.setdefault(report_item.source_text, REASON_RESIDUAL)
            if residual.auto_fixed:
                self._log("INFO", f"{path.name}：残留序号已自动修复 {len(residual.auto_fixed)} 段")

        if session is not None and is_enabled(ALIGN_STORE_SENTENCES):
            self._store_sentences(path, remaining, result, session)
        return result

    def _repair_residuals(self, path: Path, texts: list[str], result: _Translated, *, profile: str) -> None:
        """残留体检 + 修复阶梯（R6.2，与 Excel、Word 同一套）：修好的直接改，修不好的保留译文、计入需复核。

        只留了「万」「亿」的（12万 m²）Excel、Word 记一条提示放行；这里没有那份报告，一并计入需复核。
        """
        translations, reasons = result.translations, result.reasons
        repaired = ServiceQualitySteps(self._service).repair_residuals(
            # 复查几轮仍没通过的最后一版已经标了需复核，不再补译。
            [
                (text, translations[text])
                for text in texts
                if text in translations and text not in result.review_drafts
            ],
            target_lang=self._target_lang,
            document_note=profile,
            should_stop=self._stop_event.is_set,
            log=self._log,
            label=path.name,
        )
        if repaired.requests:
            with self._api_calls_lock:
                self._api_calls += repaired.requests
        translations.update(repaired.fixes)
        result.convention = repaired.convention
        for source, spans in repaired.remaining.items():
            reasons.setdefault(source, residual_reason(spans, REASON_RESIDUAL))
        for report_item in repaired.released:
            reasons.setdefault(report_item.source_text, REASON_RESIDUAL)

    def _store_sentences(self, path: Path, remaining: list[str], result: _Translated, session: Any) -> None:
        """整句最终译文存进记忆库（R9.1、R9.2，与 Excel、Word 相同），下次翻同一句直接复用。

        不存：需复核的（含未采用设定译法、关键信息对不上、仍有残留）、复查后才采用的、写最后一版的、
        夹杂多种语言的（不在 ``remaining`` 里）、带受保护片段标记的、「自动识别场景」下离开上下文会
        译错的短词（它们另存成带备注的词条）。
        """
        translations = result.translations
        smart = bool(getattr(self._service, "smart_mode", False))
        pairs = {
            text: translations[text]
            for text in remaining
            if text in translations
            and result.origins.get(text) == "model"
            and text not in result.reasons
            and text not in result.review_accepted
            and text not in result.review_drafts
            and "⟦" not in text
            and not (smart and is_context_sensitive(text))
        }
        if not pairs:
            return
        ServiceQualitySteps(self._service).store_sentences(
            pairs,
            pair_for_text=self._term_memory.pair_for(session),
            target_lang=self._target_lang,
            convention=result.convention,
            log=lambda level, message: self._log(level, f"{path.name}：{message}"),
        )

    # ── 仅译文：夹杂多种语言的内容 ─────────────────────────────────────────

    def _mixed_texts(self, path: Path, texts: list[str]) -> list[str]:
        """仅译文模式下要单独翻的「中文 + 外文」内容。

        判据与 Excel、Word 相同（``split_mixed_language_sources``，只认原文为中文）；原文语言为
        「自动识别」时看这个文件的预检结果里有没有中文。双语对照模式、引擎不能按结构化 JSON
        回答时不分流。
        """
        if self._mode != MODE_TRANSLATION_ONLY or not texts:
            return []
        if self._source_lang != AUTO_SOURCE_LANG:
            candidates = [self._source_lang]
        else:
            candidates = self._languages.get(path.name) or []
        if not any(_lang_base(lang) == "zh" for lang in candidates):
            return []
        if not engine_supports_chat(self._service.engine()):
            return []
        _normal, mixed = split_mixed_language_sources(texts, target_lang=self._target_lang, source_lang="zh")
        return mixed

    def _translate_mixed(
        self,
        mixed: list[str],
        result: _Translated,
        *,
        prompt: str,
        progress: Any,
        on_error: Any,
        retranslate: Any,
    ) -> None:
        service = self._service
        stats = MixedLanguageRunStats()
        outcomes: dict[str, MixedLanguageResult] = translate_mixed_language_texts(
            mixed,
            engine=service.engine(),
            target_lang=self._target_lang,
            system_prompt=prompt,
            source_lang="zh",
            concurrency=service.rate.concurrency,
            max_items_per_batch=service.rate.batch_items,
            max_chars_per_batch=max(DEFAULT_MIXED_MAX_BATCH_CHARS, service.rate.batch_chars),
            retry_attempts=service.rate.item_retry,
            progress_callback=progress,
            error_callback=on_error,
            should_stop=self._stop_event.is_set,
            api_scheduler=service.api_scheduler,
            stats=stats,
            translation_only=True,
        )
        with self._api_calls_lock:
            self._api_calls += stats.mixed_batch_count + stats.retry_count
        stopped = self._stop_event.is_set()
        kept_bilingual: list[str] = []
        leftover = 0
        for text in mixed:
            outcome = outcomes.get(text)
            if outcome is None or (stopped and outcome.note in ("stopped", "missing_result")):
                continue  # 停止时没发出去：不算复核，计入「停止时尚未翻译」
            if outcome.action == MIXED_ACTION_EXISTING_BILINGUAL:
                kept_bilingual.append(text)
            elif outcome.action in (MIXED_ACTION_TRANSLATE, MIXED_ACTION_FOREIGN_NOISE) and outcome.translation.strip():
                result.translations[text] = outcome.translation.strip()
                result.origins[text] = "model"
                if outcome.action == MIXED_ACTION_FOREIGN_NOISE:
                    result.reasons[text] = REASON_MIXED_NOISE
                elif outcome.leftover:
                    result.reasons[text] = REASON_MIXED_LEFTOVER
                    leftover += 1
            else:
                result.reasons[text] = REASON_MIXED_UNCERTAIN
        if leftover:
            self._log("WARN", f"仅输出译文：{leftover} 处译文中仍夹带未翻译的外文，已标记需复核。")
        if kept_bilingual and not self._stop_event.is_set():
            # 输出只留译文时，原样保留「中文 + 外文」，用户看到的就是没翻（反馈 FB-20261013-UVW95F）：
            # 整段当普通内容再翻一遍。
            self._log("INFO", f"仅输出译文：{len(kept_bilingual)} 处已含两种语言的内容改为整体翻成目标语言。")
            again = retranslate(kept_bilingual)
            for text in kept_bilingual:
                value = collapse_echoed_repeat(str(again.get(text) or "").strip(), text)
                if value and not _same_text(value, text):
                    result.translations[text] = value
                    result.origins[text] = "model"
                elif value or not self._stop_event.is_set():
                    result.reasons[text] = REASON_MIXED_KEPT
        self._log(
            "INFO",
            f"夹杂多种语言的内容 {stats.input_count} 处："
            f"已有双语 {stats.action_counts.get(MIXED_ACTION_EXISTING_BILINGUAL, 0)} 处，"
            f"原文疑似有误 {stats.action_counts.get(MIXED_ACTION_FOREIGN_NOISE, 0)} 处，"
            f"待人工确认 {stats.action_counts.get(MIXED_ACTION_UNCERTAIN, 0)} 处，"
            f"复查后采用 {stats.semantic_accepted_count} 处",
        )

    def _echoes_source(self, path: Path, text: str, value: str) -> bool:
        """模型原样还回了原文（质量校验把译文退回原文时也是这样）：原文是要翻的源语言文字就不算译文。

        判据与 Excel、Word 的「未译源文」相同（``looks_like_source_text``）。中译英文档里夹的英文行
        原样回来是对的，不算。
        """
        if not _same_text(text, value):
            return False
        return any(
            looks_like_source_text(text, source_lang=lang, target_lang=self._target_lang)
            for lang in self._echo_source_langs(path)
        )

    def _echo_source_langs(self, path: Path) -> list[str]:
        """按哪种源语言判断：选了就是它；自动识别时用这个文件的预检结果，没有结果按原文语言未知（auto）判断。

        与目标语言相同的不算（英译英表里的英文本来就不用翻）。
        """
        if self._source_lang != AUTO_SOURCE_LANG:
            candidates = [self._source_lang]
        else:
            candidates = self._languages.get(path.name) or [AUTO_SOURCE_LANG]
        target = _lang_base(self._target_lang)
        return [lang for lang in candidates if _lang_base(lang) != target]

    # ── 需复核清单 ───────────────────────────────────────────────────────

    def _review_summary(self) -> dict[str, object]:
        accepted = [
            {
                "file": entry.file,
                "location": entry.unit,
                "excerpt": entry.source,
                "issue": REVIEW_ACCEPTED_TYPE,
                "action": entry.reason or "经复查意思一致，已采用译文",
                "severity": "resolved",
            }
            for entry in self._review_accepted[:REVIEW_ITEMS_IN_RESULT]
        ]
        if not self._review:
            summary_empty: dict[str, object] = {"total_count": 0}
            if accepted:
                summary_empty["items"] = accepted
                summary_empty["review_accepted_count"] = len(self._review_accepted)
            return summary_empty
        path = self._write_review_list()
        summary: dict[str, object] = {
            "total_count": len(self._review),
            # 任务中心「结果定位」表读这些键（ui/src/views/tasks.ts toReviewRow）；
            # 全部条目都在清单文件里，这里只带前一部分，任务记录不至于过大。
            "items": [
                {
                    "file": entry.file,
                    "location": entry.unit,
                    "excerpt": entry.source,
                    "issue": entry.reason,
                    "action": "已保留原文" if entry.kept_source else "已保留译文",
                    "severity": "warning",
                }
                for entry in self._review[:REVIEW_ITEMS_IN_RESULT]
            ]
            + accepted,
        }
        if accepted:
            summary["review_accepted_count"] = len(self._review_accepted)
        if path is not None:
            # report_path 是任务记录脱敏时保留的产物路径键（api/task_manager.py）。
            summary["report_path"] = str(path)
        return summary

    def _write_review_list(self) -> Path | None:
        def cell(value: str) -> str:
            return " ".join(str(value).split())

        lines = [
            "需复核清单",
            f"{self._label or '翻译任务'} · 生成时间 {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            f"共 {len(self._review)} 处需复核。各列以制表符分隔：文件、单元、原文、原因。",
            "",
            "文件\t单元\t原文\t原因",
        ]
        lines.extend(
            "\t".join((cell(entry.file), cell(entry.unit), cell(entry.source), cell(entry.reason)))
            for entry in self._review
        )
        path = self._output_dir / REVIEW_LIST_NAME
        try:
            self._output_dir.mkdir(parents=True, exist_ok=True)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
        except OSError as exc:
            self._log("WARN", f"无法写出需复核清单：{exc}")
            return None
        self._queue.put(LogMsg(level="INFO", message=f"需复核的 {len(self._review)} 处已列入「{REVIEW_LIST_NAME}」"))
        return path


class _RunnerShell:
    """统一核心眼里的执行器（``core.translation_core.job.TaskShell``）：任务级的设置、日志、进度、清单。"""

    def __init__(self, runner: AdapterTaskRunner) -> None:
        self._runner = runner
        self.service = runner._service
        self.host = runner._host
        self.target_lang = runner._target_lang
        self.source_lang = runner._source_lang
        self.mode = runner._mode
        self.options = runner._options
        self.stop_event = runner._stop_event
        self.label = runner._label
        self.languages = runner._languages

    @property
    def term_memory(self) -> Any:
        return self._runner._term_memory

    def log(self, level: str, message: str) -> None:
        self._runner._log(level, message)

    def progress(self, index: int, fraction: float, stage: str, activity: str) -> None:
        self._runner._progress(index, fraction, stage, activity)

    def file_progress(self, path: Path, status: str, phase: str, **extra: Any) -> None:
        self._runner._file_progress.emit(path, status, phase, **extra)

    def wait_if_paused(self) -> None:
        self._runner._wait_if_paused()

    def add_api_calls(self, count: int) -> None:
        with self._runner._api_calls_lock:
            self._runner._api_calls += count

    def count_request(self, event: Any) -> None:
        self._runner._count_requests(event)

    def add_tm_hits(self, count: int) -> None:
        self._runner._tm_hits += count

    def add_review(self, path: Path, where: str, source: str, reason: str, *, kept_source: bool) -> None:
        runner = self._runner
        runner._review.append(_ReviewEntry(str(runner._relative(path)), where, source, reason, kept_source=kept_source))

    def add_review_accepted(self, path: Path, where: str, source: str, reason: str) -> None:
        runner = self._runner
        runner._review_accepted.append(
            _ReviewEntry(str(runner._relative(path)), where, source, reason, kept_source=False)
        )

    def forget_review(self, path: Path) -> None:
        self._runner._forget_review(path)

    def translation_metadata(self, path: Path) -> dict[str, Any]:
        return self._runner._translation_metadata(path)


__all__ = [
    "REASON_KEY_INFO",
    "REASON_PROTECTED",
    "REASON_RESIDUAL",
    "REASON_TERM",
    "REASON_UNTRANSLATED",
    "REVIEW_LIST_NAME",
    "AdapterTaskRunner",
    "mask_protected",
    "unmask_protected",
]
