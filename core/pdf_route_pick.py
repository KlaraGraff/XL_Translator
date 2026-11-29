"""PDF「按页自动选择」：几种方式都没通过检查的页，挑毛病最轻的那一份。

文字页先用段落重排，没过检查转 Word，再没过用原位替换（见 PdfImageTranslationRunner._decide_page_route）。
原位替换是文字页的最后一道，以前译完就用、不再检查。讲义（#28）整本在 Mac 上跑（装全插件、真模型、
真 Word）：18 页段落重排、转 Word 都没过，改用原位替换后有的比前两份还差。第 28、30、32 页段落重排只是
证明表右栏缩小、转 Word 只是上下标压平，原位替换两样都有（右栏约 6 磅、上下标压平）；第 14 页
「½|V|」的分数被拆成两行。

所以原位替换译完也用同一套检查（core/pdf_babeldoc_check.check_pages）查一遍；没过时，和这一页段落
重排、转 Word 没过的那两份比，用毛病最轻的。毛病按轻重算分：漏翻、数字不对、混进别的文字这类译文本身
错了的最重；图和框线丢了、字缩得太小、公式横线错开这类看不清、意思会变的其次；上下标压平、清单并到
一行、框只剩标题条（字都在）最轻。分数一样按原来的先后（段落重排、转 Word、原位替换）。

另两份在各自检查没过时就另存成单页 PDF（PdfBabelDocPagesMixin._keep_checked_pages、
PdfWordSegmentsMixin._run_word_segments），这里只挑、改页面记录，装配照常按记录拼。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from loguru import logger

from core.pdf_babeldoc_check import (
    REASON_COLUMNS,
    REASON_FIGURES,
    REASON_FRAMES,
    REASON_LIST,
    REASON_MARKUP,
    REASON_MISSING_PAGE,
    REASON_NUMBERS,
    REASON_OVERLAP,
    REASON_RULES,
    REASON_SCRIPT,
    REASON_SHORT,
    REASON_SUBSCRIPTS,
    REASON_TINY,
    REASON_UNTRANSLATED,
)
from core.pdf_models import PdfFileRecord
from core.pdf_word_guard import REASON_PAGE_SPLIT

#: 每条毛病的分量：3 译文本身错了 / 读不了，2 看不清、公式意思会变，1 版式走样但意思还在
REASON_COST = {
    REASON_MISSING_PAGE: 3,
    REASON_UNTRANSLATED: 3,
    REASON_SHORT: 3,
    REASON_NUMBERS: 3,
    REASON_SCRIPT: 3,
    REASON_MARKUP: 3,
    REASON_OVERLAP: 3,
    REASON_PAGE_SPLIT: 3,
    REASON_FIGURES: 2,
    REASON_TINY: 2,
    REASON_RULES: 2,
    REASON_COLUMNS: 2,
    REASON_SUBSCRIPTS: 1,
    REASON_FRAMES: 1,
    REASON_LIST: 1,
}
#: 不认识的原因按中间算
_UNKNOWN_COST = 2

ROUTE_REFLOW = "reflow"
ROUTE_WORD = "word"
ROUTE_INPLACE = "inplace"
#: 写进页面说明的叫法
ROUTE_NAMES = {ROUTE_REFLOW: "段落重排", ROUTE_WORD: "经 Word 重新排版", ROUTE_INPLACE: "原位替换"}
#: 分数一样时的先后
_ORDER = (ROUTE_REFLOW, ROUTE_WORD, ROUTE_INPLACE)


def problem_cost(reasons: list[str]) -> int:
    return sum(REASON_COST.get(reason, _UNKNOWN_COST) for reason in reasons)


def least_bad(candidates: dict[str, list[str]]) -> str:
    """{方式: 没通过检查的原因} → 毛病最轻的方式；一样轻按段落重排、转 Word、原位替换的先后。"""
    return min(candidates, key=lambda route: (problem_cost(candidates[route]), _ORDER.index(route)))


class PdfRoutePickMixin:
    # PdfImageTranslationRunner 提供（这里只写给类型检查看）
    _settings: Any
    _babeldoc_pages: dict[tuple[str, int], dict[str, Any]]
    _word_candidates: dict[tuple[str, int], dict[str, Any]]
    _log: Any

    def _pick_least_bad_pages(self, prepared_files: list[Any]) -> None:
        """原位替换译好的、段落重排或转 Word 没通过检查才退过来的页：查原位替换的结果，没过就挑毛病最轻的一份。"""
        for prepared in prepared_files:
            record: PdfFileRecord = prepared.record
            key = str(prepared.item.path)
            # 页面循环可能再走一轮（原位替换失败的页重新排队），查过的页不再查
            picked: set[tuple[str, int]] = self.__dict__.setdefault("_picked_fallback_pages", set())
            pages = [page for page in record.pages
                     if page.inplace_requested and page.inplace_status == "done" and page.inplace_pdf_path
                     and (key, page.page_number) not in picked and self._fallback_candidates(key, page.page_number)]
            if not pages:
                continue
            picked.update((key, page.page_number) for page in pages)
            try:
                verdicts = _check_single_pages(Path(record.source_copy_path),
                                               {page.page_number: Path(page.inplace_pdf_path) for page in pages},
                                               str(self._settings.pdf.target_lang or "zh"))
            except Exception:  # noqa: BLE001 - in-place pages stay as they are (logger.exception keeps the traceback)
                logger.exception("[PDF] 原位替换的逐页检查出错")
                continue
            for page in pages:
                verdict = verdicts.get(page.page_number)
                if verdict is None or verdict.ok:
                    continue
                candidates = self._fallback_candidates(key, page.page_number)
                options = {route: list(entry["reasons"]) for route, entry in candidates.items()}
                options[ROUTE_INPLACE] = list(verdict.reasons)
                choice = least_bad(options)
                logger.info(f"[PDF] [{record.name}] 第 {page.page_number} 页几种方式都没通过检查："
                            + "；".join(f"{ROUTE_NAMES[route]} {problem_cost(reasons)} 分（{'、'.join(reasons)}）"
                                       for route, reasons in options.items())
                            + f"；用{ROUTE_NAMES[choice]}。原位替换：{'; '.join(verdict.details)}")
                note = (f"{page.route_note.removesuffix('，改用原位替换')}；原位替换也没通过检查"
                        f"（{'、'.join(verdict.reasons)}）")
                if choice == ROUTE_INPLACE:
                    page.route_note = f"{note}，用了问题最少的原位替换"
                    continue
                self._use_candidate(record, key, page, choice, candidates[choice])
                page.route_note = f"{note}，用了问题最少的{ROUTE_NAMES[choice]}结果"
                self._log("WARN", f"[{record.name}] 第 {page.page_number} 页几种方式都没通过检查，"
                          f"用问题最少的{ROUTE_NAMES[choice]}结果。")

    def _fallback_candidates(self, key: str, page_number: int) -> dict[str, dict[str, Any]]:
        """这一页段落重排、转 Word 没通过检查时另存的那一份（单页 PDF 还在的）：{方式: {pdf_path, reasons, …}}。"""
        found: dict[str, dict[str, Any]] = {}
        reflow = (self._babeldoc_pages.get((key, page_number)) or {}).get("candidate")
        if reflow and Path(str(reflow.get("pdf_path") or "")).is_file():
            found[ROUTE_REFLOW] = reflow
        word = self._word_candidates.get((key, page_number))
        if word and Path(str(word.get("pdf_path") or "")).is_file():
            found[ROUTE_WORD] = word
        return found

    def _use_candidate(self, record: PdfFileRecord, key: str, page: Any, route: str, entry: dict[str, Any]) -> None:
        """这一页改用另存的那一份：改页面记录，装配时照段落重排页、转 Word 段一样拼入。"""
        page.inplace_requested = False
        page.inplace_status = ""
        page.inplace_pdf_path = ""
        if route == ROUTE_REFLOW:
            page.babeldoc_status = "done"
            page.babeldoc_pdf_path = str(entry["pdf_path"])
            return
        index = max((int(item.get("segment", 0)) for item in record.word_segments), default=0) + 1
        record.word_segments.append({"segment": index, "first_page": page.page_number,
                                     "last_page": page.page_number, "docx_path": str(entry.get("docx_path", "")),
                                     "pdf_path": str(entry["pdf_path"]), "status": "done", "message": "",
                                     "issue_count": 0, "engine": str(entry.get("engine", "")), "answered": True})
        page.word_requested = True
        page.word_status = "done"
        page.word_segment = index


def _check_single_pages(source: Path, outputs: dict[int, Path], target_lang: str) -> dict[int, Any]:
    """每页一份单页 PDF 的译文，各自和原文那一页比（按原位排版的方式查，全部几条）。"""
    from core.pdf_babeldoc_check import check_pages

    verdicts: dict[int, Any] = {}
    for number, output in outputs.items():
        verdicts.update(check_pages(source, output, [number], target_lang=target_lang, output_pages={number: 1}))
    return verdicts
