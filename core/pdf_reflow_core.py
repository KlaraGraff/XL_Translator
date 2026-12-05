"""段落重排（BabelDOC）的页接进统一翻译核心（开关 ``pdf_reflow_core``，报告第 1 条，2026-12-05）。

以前 BabelDOC 自己拼提示词、直接问模型（core/pdf_babeldoc_pages.py 的 ``_babeldoc_translate_fn``），只带了
补充要求、「始终采用」词条和照抄规则；我的规则、记忆库整句复用、统一用词、前后文复查、残留修复、
排印规则、关键信息核对、存记忆库都没有。现在分三步：

1. **取段**：BabelDOC 跑到「翻译段落」这一步为止，整批要译文时我们不问模型，只从提示词末尾取出段落表
   一段一段交来（``plain_only``，core/babeldoc_component.py ``batch_items``；不改用 BabelDOC 的逐段翻译，
   那条路给的原文丢了段内样式，上标编号会排成正文大小），我们原样还回去、记下每段原文，这一步走完它就停（``collect_only``），不排版、不写 PDF、不问模型。
2. **翻译**：这些段落当成一个「文件」，走和 PPT、文本、字幕同一条「按文件」的统一核心
   （``core.translation_core.pipeline.CoreFlow``）。BabelDOC 的占位符：公式 ``{v1}`` 当受保护片段，
   段内样式 ``<style id='1'>…</style>`` 换成段内格式标记 ``<g1>…</g1>``，翻完再换回去。
3. **排版**：BabelDOC 再跑一遍，一段一段要译文时直接从定稿表里查（不再问模型），排回原 PDF。
   两遍取出的段落万一对不上，那一段照旧按以前的写法直接问模型（``fallback``），日志里记数。

核心和 BabelDOC 之间只交换文字；页面检查、退到转 Word 都还在 core/pdf_babeldoc_pages.py。
"""
from __future__ import annotations

import json
import re
import threading
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from loguru import logger

from core.language_preflight import AUTO_SOURCE_LANG
from core.request_progress import BATCH_EVENT_DONE
from translator_adapter import MODE_TRANSLATION_ONLY, STATUS_UNTRANSLATED, OutputFile, TextUnit

#: 日志、工序单里这条路的名字。
LABEL = "PDF 段落重排"

_FORMULA_RE = re.compile(r"\{\s*v\s*\d+\s*\}")
_STYLE_OPEN_RE = re.compile(r"<\s*style\s+id\s*=\s*'\s*(\d+)\s*'\s*>")
_STYLE_CLOSE_RE = re.compile(r"<\s*/\s*style\s*>")
_STYLE_ANY_RE = re.compile(f"{_STYLE_OPEN_RE.pattern}|{_STYLE_CLOSE_RE.pattern}")
_MARK_OPEN_RE = re.compile(r"<g(\d+)>")
_MARK_CLOSE_RE = re.compile(r"</g(\d+)>")


# ── 段落 ↔ 翻译单元 ───────────────────────────────────────────────────────────


def _styles_to_marks(text: str) -> str:
    """``<style id='1'>…</style>`` → ``<g1>…</g1>``；配不成对（嵌套、少一半）时返回空串（不带标记）。"""
    out: list[str] = []
    open_id: str | None = None
    pos = 0
    for match in _STYLE_ANY_RE.finditer(text):
        out.append(text[pos:match.start()])
        pos = match.end()
        if match.group(1) is not None:
            if open_id is not None:
                return ""
            open_id = match.group(1)
            out.append(f"<g{open_id}>")
        else:
            if open_id is None:
                return ""
            out.append(f"</g{open_id}>")
            open_id = None
    if open_id is not None:
        return ""
    out.append(text[pos:])
    return "".join(out)


def _marks_to_styles(text: str) -> str:
    return _MARK_CLOSE_RE.sub("</style>", _MARK_OPEN_RE.sub(lambda m: f"<style id='{m.group(1)}'>", text))


def _strip_styles(text: str) -> str:
    return _STYLE_CLOSE_RE.sub("", _STYLE_OPEN_RE.sub("", text))


def paragraph_unit(index: int, paragraph: str, page: int = 0) -> TextUnit:
    """BabelDOC 的一段 → 翻译单元：公式占位符受保护，样式占位符换成段内格式标记。"""
    marked = _styles_to_marks(paragraph) if _STYLE_OPEN_RE.search(paragraph) else ""
    text = _strip_styles(paragraph) if marked else paragraph
    # 配不成对的样式占位符换不成标记：原样当受保护片段，模型动不了它们。
    styles = [] if marked else [match.group(0) for match in _STYLE_ANY_RE.finditer(text)]
    where = f"第 {page} 页第 {index + 1} 段" if page else f"第 {index + 1} 段"
    return TextUnit(
        id=f"p{index}",
        text=text,
        context=where,
        kind="paragraph",
        protected=list(dict.fromkeys([*_FORMULA_RE.findall(text), *styles])),
        marked=marked if marked and marked != text else "",
        block=f"page-{page}" if page else "",
    )


def babeldoc_answer(unit: TextUnit, written: Any) -> str:
    """定稿 → 交给 BabelDOC 的写法：段内格式标记换回它的样式占位符；标记没完整回来时不带样式。"""
    marked = str(getattr(written, "marked_translation", "") or "")
    if unit.marked and marked:
        return _marks_to_styles(marked)
    return str(written.translation)


def _plain(text: str) -> str:
    text = _strip_styles(_FORMULA_RE.sub(" ", text))
    text = unicodedata.normalize("NFKC", text)
    return re.sub(r"\s+", "", text)


def locate_pages(source: Path, pages: list[int], paragraphs: list[str]) -> list[int]:
    """每段在第几页（从 1 数）：拿段落开头一截在这几页的文字里找；找不到记 0（只影响复核表里写的位置）。"""
    try:
        from core.pdf_component import require_fitz

        fitz = require_fitz()
        with fitz.open(str(source)) as doc:
            texts = {number: _plain(doc[number - 1].get_text()) for number in pages if 0 < number <= doc.page_count}
    except Exception as exc:  # noqa: BLE001 - the position is a convenience
        logger.debug(f"[{LABEL}] 读不了原文页的文字，复核表里不写页码：{exc!r}")
        return [0] * len(paragraphs)
    found: list[int] = []
    last = pages[0] if pages else 0
    order = sorted(texts)
    for paragraph in paragraphs:
        # 取不带公式、样式占位符的最长一截：公式在页面文字里是别的字形，跨着它就对不上。
        pieces = _STYLE_ANY_RE.sub("\0", _FORMULA_RE.sub("\0", paragraph)).split("\0")
        key = max((_plain(piece) for piece in pieces), key=len, default="")[:24]
        page = 0
        if key:
            # 先从上一段的页往后找，段落大体按页序来
            for number in [*[n for n in order if n >= last], *[n for n in order if n < last]]:
                if key in texts[number]:
                    page = number
                    break
        if page:
            last = page
        found.append(page)
    return found


# ── 统一核心眼里的「文件」和执行器 ──────────────────────────────────────────


class _ReflowHost:
    """格式插件的样子：取文字给出 BabelDOC 的段落；写回只把定稿记下来（真正排版是 BabelDOC 第二遍）。"""

    def __init__(self, units: list[TextUnit]) -> None:
        self.units = units
        self.written: list[Any] = []
        self._output: Path | None = None

    def extract(self, path: Path, options: dict[str, Any]) -> list[TextUnit]:
        if self._output is not None and Path(path) == self._output:
            # 成品体检（R5.15）重新读「写好的文件」：就是刚写下的定稿。
            return [TextUnit(id=unit.id, text=unit.translation) for unit in self.written]
        return list(self.units)

    def write(self, path: Path, written: list[Any], mode: str, out_path: Path, options: dict[str, Any]) -> OutputFile:
        self.written = list(written)
        self._output = Path(out_path)
        # 定稿另存一份在过程文件夹里，查问题用。
        rows = [{"id": unit.id, "source": unit.text, "translation": unit.translation, "status": unit.status}
                for unit in written]
        Path(out_path).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        return OutputFile(path=str(out_path))


class _ReflowService:
    """文本翻译服务原样转过去，只在提示词后面加上段落重排一直带的照抄规则（数字、日期、代码……）。"""

    def __init__(self, service: Any, extra_rules: str, document_profile: str | None = None) -> None:
        self._service = service
        self._extra = extra_rules
        self._profile = document_profile

    def document_profile(self, texts: list[str], **kwargs: Any) -> str:
        """任务开始时已经为整份 PDF 写过文档说明、这些页就是整份文件时直接用，不再请模型读一遍。"""
        if self._profile is not None:
            return self._profile
        return self._service.document_profile(texts, **kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._service, name)

    def system_prompt(self, *args: Any, **kwargs: Any) -> str:
        base = str(self._service.system_prompt(*args, **kwargs) or "")
        return f"{base}\n{self._extra}" if self._extra else base


@dataclass
class ReflowOutcome:
    """一份文件交给核心翻完的结果。"""

    #: BabelDOC 给的段落原文 → 交还给它的译文（带它的占位符）。
    answers: dict[str, str] = field(default_factory=dict)
    #: 需复核：(第几页, 位置, 原文, 原因)。
    review: list[tuple[int, str, str, str]] = field(default_factory=list)
    tm_hits: int = 0
    stopped: bool = False


class _Shell:
    """``core.translation_core.job.TaskShell``：日志、进度、计数接到 PDF 任务上。"""

    def __init__(self, *, service: Any, host: _ReflowHost, term_memory: Any, target_lang: str, source_lang: str,
                 stop_event: threading.Event, log: Callable[[str, str], None],
                 progress: Callable[[float], None], wait_if_paused: Callable[[], Any],
                 add_api_calls: Callable[[int], None], outcome: ReflowOutcome, pages: dict[str, int]) -> None:
        self.service = service
        self.host = host
        self.term_memory = term_memory
        self.target_lang = target_lang
        self.source_lang = source_lang or AUTO_SOURCE_LANG
        self.mode = MODE_TRANSLATION_ONLY
        self.options: dict[str, Any] = {}
        self.stop_event = stop_event
        self.label = LABEL
        self.languages: dict[str, list[str]] = {}
        self._log = log
        self._progress = progress
        self._wait = wait_if_paused
        self._add_api_calls = add_api_calls
        self._outcome = outcome
        self._pages = pages

    def log(self, level: str, message: str) -> None:
        self._log(level, message)

    def progress(self, index: int, fraction: float, stage: str, activity: str) -> None:
        self._progress(max(0.0, min(1.0, float(fraction))))

    def file_progress(self, path: Path, status: str, phase: str, **extra: Any) -> None:
        return None

    def wait_if_paused(self) -> None:
        self._wait()

    def add_api_calls(self, count: int) -> None:
        self._add_api_calls(count)

    def count_request(self, event: Any) -> None:
        if getattr(event, "kind", "") == BATCH_EVENT_DONE:
            self._add_api_calls(1)

    def add_tm_hits(self, count: int) -> None:
        self._outcome.tm_hits += count

    def add_review(self, path: Path, where: str, source: str, reason: str, *, kept_source: bool) -> None:
        self._outcome.review.append((self._pages.get(where, 0), where, source, reason))

    def add_review_accepted(self, path: Path, where: str, source: str, reason: str) -> None:
        return None

    def forget_review(self, path: Path) -> None:
        self._outcome.review = []

    def translation_metadata(self, path: Path) -> dict[str, Any]:
        return {}


def translate_paragraphs(
    paragraphs: list[str],
    *,
    name: str,
    source_path: Path,
    work_dir: Path,
    service: Any,
    term_memory: Any,
    target_lang: str,
    source_lang: str,
    extra_rules: str,
    stop_event: threading.Event,
    log: Callable[[str, str], None],
    progress: Callable[[float], None],
    wait_if_paused: Callable[[], Any],
    add_api_calls: Callable[[int], None],
    page_numbers: list[int] | None = None,
    document_profile: str | None = None,
) -> ReflowOutcome:
    """BabelDOC 取出的段落走一遍统一核心，返回每段交还给 BabelDOC 的译文。

    ``document_profile``：已经写好的文档说明（None 时「自动识别场景」照常请模型读这些段落写一段）。
    失败（读不了、整份请求都失败）抛 ``core.translation_core.pipeline.Failure``；停止时 ``stopped``。"""
    from core.translation_core.pipeline import CoreFlow, Stopped

    pages = page_numbers or [0] * len(paragraphs)
    units = [paragraph_unit(index, text, pages[index]) for index, text in enumerate(paragraphs)]
    host = _ReflowHost(units)
    outcome = ReflowOutcome()
    shell = _Shell(
        service=_ReflowService(service, extra_rules, document_profile), host=host, term_memory=term_memory, target_lang=target_lang,
        source_lang=source_lang, stop_event=stop_event, log=log, progress=progress, wait_if_paused=wait_if_paused,
        add_api_calls=add_api_calls, outcome=outcome, pages={unit.context: pages[i] for i, unit in enumerate(units)},
    )
    item = type("ReflowItem", (), {"path": source_path})()
    work_dir.mkdir(parents=True, exist_ok=True)
    try:
        # 文件名用源文件的：日志、记忆库「出自哪个文件」都写它。
        CoreFlow(shell).process_file(0, item, work_dir / f"{Path(name).stem}_paragraphs.json")
    except Stopped:
        outcome.stopped = True
        return outcome
    by_id = {unit.id: unit for unit in units}
    for written in host.written:
        if written.status == STATUS_UNTRANSLATED:
            # 核心没拿到译文（请求失败、复查没过、停止）：不交原文，排版时这段照旧直接问模型。
            continue
        unit = by_id[written.id]
        paragraph = paragraphs[int(unit.id[1:])]
        outcome.answers.setdefault(paragraph, babeldoc_answer(unit, written))
    return outcome


# ── 和 BabelDOC 之间的两个回调 ────────────────────────────────────────────────


class ParagraphCollector:
    """第一遍：BabelDOC 每要一段译文就记下原文、原样还回去（不问模型）。"""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.paragraphs: list[str] = []

    def __call__(self, kind: str, text: str) -> str:
        if kind != "plain":
            return text  # 取不出段落表的整批提示词（core/babeldoc_component.py batch_items）：不是段落
        with self._lock:
            self.paragraphs.append(text)
        return text


class AnswerLookup:
    """第二遍：从定稿表里查；查不到的交给 ``fallback``（以前直接问模型的写法），并记数。"""

    def __init__(self, answers: dict[str, str], fallback: Callable[[str, str], str]) -> None:
        self._answers = answers
        self._fallback = fallback
        self._lock = threading.Lock()
        self.missed = 0

    def __call__(self, kind: str, text: str) -> str:
        if kind != "plain":
            return self._fallback(kind, text)  # 取不出段落表的整批提示词：照以前问模型
        answer = self._answers.get(text)
        if answer is not None:
            return answer
        with self._lock:
            self.missed += 1
        return self._fallback(kind, text)
