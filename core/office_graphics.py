"""Word、Excel 里的图表和 SmartArt：在文件里找到它们，取字，写回。

取字和写回本身和 PPT 是同一份代码（``core/pptx_charts.py``、``core/pptx_smartart.py``），这里只管
「在哪」：Excel 在每张工作表（含图表工作表）的绘图部件里，Word 在正文部件里，都是一个
``a:graphicData``，里面 ``c:chart`` 指向图表部件、``dgm:relIds`` 指向 SmartArt 的内容部件，
关系 id 在宿主部件（绘图部件、正文部件）的关系文件里。

Excel、Word 的翻译流程按原文去重（同一句只翻一次），所以这里给出的是每段文字和它的位置，
写回时按原文查译文。图表标题这类富文本按整段写（段内不同格式的片段合成一个）。

Office 2016 起的新式图表（瀑布图、旭日图、直方图……，``cx:chart``）结构不同，不翻，只数个数，
和 PPT 一样报给用户。

在内部开关 ``office_charts`` 后面（默认关，等批测）。
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field

from lxml.etree import XMLSyntaxError
from loguru import logger

from core.opc_package import OpcPackage, OpcParts
from core.pptx_charts import C_CHART, ChartText, chart_text
from core.pptx_smartart import DGM_REL_IDS, diagram_text
from core.pptx_text import GraphicText, GraphicWrite, PptxUnit, ReviewItem, Translation, _Context, _is_cjk, lang_tag
from core.translation_coverage import looks_like_target_text, split_existing_bilingual_text

NS_CX = "http://schemas.microsoft.com/office/drawing/2014/chartex"
CX_CHART = f"{{{NS_CX}}}chart"
_MC_FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"
#: 图表标题在「位置」里最多显示几个字。
_TITLE_LIMIT = 30

KIND_CHART = "chart"
KIND_SMARTART = "smartart"


@dataclass
class FoundGraphic:
    """宿主里的一个图表或 SmartArt。"""

    kind: str
    #: 「图表「销售额」」「SmartArt 1」：单元位置的开头。
    label: str
    graphic: GraphicText
    #: 同类里的第几个（从 1 数）和图表标题（没有为空串）：任务详情按界面语言重拼名字用。
    number: int = 0
    title: str = ""


@dataclass
class GraphicScan:
    graphics: list[FoundGraphic] = field(default_factory=list)
    #: 认不出、不翻的新式图表个数。
    new_charts: int = 0
    #: 新式图表在文件里的名字（「图表 3」；没有名字的为空串），和个数一一对应。
    new_chart_names: list[str] = field(default_factory=list)


#: 任务详情里「这几个图表没翻」的每一项（界面按界面语言拼成「图表「销售额」」「SmartArt 1」「新式图表「图表 3」」）。
LEFT_CHART = "chart"
LEFT_SMARTART = "smartart"
LEFT_NEW_CHART = "new_chart"


def left_item(found: FoundGraphic, *, sheet: str = "") -> dict[str, object]:
    """一个没翻的图表或 SmartArt，写成任务记录里的一项。"""
    kind = LEFT_CHART if found.kind == KIND_CHART else LEFT_SMARTART
    return {"kind": kind, "title": found.title, "number": found.number, "sheet": sheet}


def left_untranslated(scan: GraphicScan, *, translating: bool, sheet: str = "") -> list[dict[str, object]]:
    """这个文件里没翻的图表和 SmartArt：开关关着时是所有带字的，开着时只剩新式图表。"""
    items: list[dict[str, object]] = []
    if not translating:
        items.extend(left_item(found, sheet=sheet) for found in scan.graphics if found.graphic.units())
    for number, name in enumerate(scan.new_chart_names, start=1):
        items.append({"kind": LEFT_NEW_CHART, "title": name, "number": number, "sheet": sheet})
    return items


def _frame_name(element) -> str:
    """图形框在文件里的名字：Excel 的 ``xdr:cNvPr``、Word 的 ``wp:docPr``，往上找几层。"""
    node = element.getparent()
    for _level in range(8):
        if node is None:
            break
        for item in node.iter():
            if isinstance(item.tag, str) and item.tag.rsplit("}", 1)[-1] in ("cNvPr", "docPr") and item.get("name"):
                return str(item.get("name"))
        node = node.getparent()
    return ""


def _in_fallback(element) -> bool:
    node = element.getparent()
    while node is not None:
        if node.tag == _MC_FALLBACK:
            return True
        node = node.getparent()
    return False


def _clip(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= _TITLE_LIMIT else f"{text[: _TITLE_LIMIT - 1]}…"


def find_graphics(
    parts: OpcParts,
    owner_part: str,
    root,
    *,
    app: str,
    seen: set[str],
    scan: GraphicScan,
    prefix: str = "",
) -> None:
    """``root``（``owner_part`` 解析好的根）里的图表和 SmartArt，按出现顺序加进 ``scan``。

    同一个部件只取一次（``seen`` 记部件名）；``mc:Fallback`` 里的是给旧版软件看的副本，不取。
    ``prefix``：位置前面再加的一段（Excel 的工作表名不放这里，复核表另有一列）。
    """
    for element in root.iter(C_CHART, DGM_REL_IDS, CX_CHART):
        if _in_fallback(element):
            continue
        frame = element.getparent()
        if frame is None:
            continue
        if element.tag == CX_CHART:
            scan.new_charts += 1
            scan.new_chart_names.append(_clip(_frame_name(element)))
            continue
        if element.tag == C_CHART:
            number = sum(1 for item in scan.graphics if item.kind == KIND_CHART) + 1
            label = f"{prefix}图表 {number}"
            found = chart_text(parts, owner_part, frame, label, app=app)
            if found is None or found.part in seen:
                continue
            title = _clip(found.title())
            if title:
                label = f"{prefix}图表「{title}」"
                found = ChartText(parts, found.part, found.root, label, app=app)
            seen.add(found.part)
            scan.graphics.append(FoundGraphic(KIND_CHART, label, found, number, title))
            continue
        number = sum(1 for item in scan.graphics if item.kind == KIND_SMARTART) + 1
        label = f"{prefix}SmartArt {number}"
        diagram = diagram_text(parts, owner_part, frame, label, app=app)
        if diagram is None or diagram.part in seen:
            continue
        seen.add(diagram.part)
        scan.graphics.append(FoundGraphic(KIND_SMARTART, label, diagram, number))


def unit_source(unit: PptxUnit) -> str:
    """单元送去翻译的原文（和 Excel、Word 去重表的键一致：去掉首尾空白）。"""
    return unit.text.strip()


def looks_translated(graphic: GraphicText, *, source_lang: str, target_lang: str) -> bool:
    """补译时用：这个图表或 SmartArt 里已经有译文（双语写法或目标语言的文字），整个跳过。"""
    for unit in graphic.units():
        text = unit_source(unit)
        if not text:
            continue
        if split_existing_bilingual_text(text, source_lang=source_lang, target_lang=target_lang):
            return True
        if looks_like_target_text(text, source_lang=source_lang, target_lang=target_lang):
            return True
    return False


def write_context(*, target_lang: str, bilingual: bool) -> _Context:
    return _Context(
        lang=lang_tag(target_lang),
        western=bool(target_lang) and not _is_cjk(target_lang),
        bilingual=bilingual,
    )


@dataclass
class GraphicOutcome:
    """一个图表或 SmartArt 写回的结果。"""

    found: FoundGraphic
    #: 写进去的单元（原文、位置）。
    written: list[PptxUnit] = field(default_factory=list)
    review: list[ReviewItem] = field(default_factory=list)
    #: 写完核对没通过、整个没改的原因；空串表示改好了（或者没什么要改）。
    problem: str = ""


def write_graphics(
    package: OpcPackage,
    graphics: Iterable[FoundGraphic],
    lookup: Callable[[str], str],
    context: _Context,
    *,
    cell_text: Callable[[tuple[str, int, int]], str | None] | None = None,
) -> list[GraphicOutcome]:
    """按原文查译文（``lookup``：原文 → 译文，没有为空串）写回，改过的部件写进 ``package``。

    每个图表、SmartArt 写完先按 PPT 的同一套规则核对（数值、引用、节点、形状位置不变、
    段落结构正常、没有残留标记），不通过的那一个整个不改，别的照写。
    """
    outcomes: list[GraphicOutcome] = []
    for found in graphics:
        outcome = GraphicOutcome(found)
        outcomes.append(outcome)
        units = found.graphic.units()
        translations: dict[str, Translation] = {}
        for unit in units:
            text = lookup(unit_source(unit))
            if text:
                translations[unit.id] = Translation(text)
        if not translations and cell_text is None:
            continue
        written = GraphicWrite()
        try:
            if isinstance(found.graphic, ChartText):
                written = found.graphic.write(translations, context, cell_text=cell_text)
            else:
                written = found.graphic.write(translations, context)
            problem = _check(package, written)
        except (XMLSyntaxError, ValueError, KeyError) as exc:
            problem = f"{found.label} 写回出错：{exc}"
        if problem:
            logger.warning(f"[图表] {found.label} 核对未通过，保持原文：{problem}")
            outcome.problem = problem
            continue
        for name, data in written.parts.items():
            package.write(name, data)
        outcome.review = list(written.review)
        if written.parts:
            outcome.written = [unit for unit in units if unit.id in translations]
    return outcomes


def _check(package: OpcPackage, written: GraphicWrite) -> str:
    for name, data in written.parts.items():
        verify = written.checks.get(name)
        before = package.read(name)
        if verify is None or before is None:
            continue
        problem = verify(before, data)
        if problem:
            return problem
    return ""


def translations_lookup(translations: Mapping[str, str], clean: Callable[[str, str], str]) -> Callable[[str], str]:
    """原文 → 译文：去重表里查，``clean(原文, 译文)`` 收拾一下（去协议外壳、非法字符）；和原文一样的不写。"""

    def lookup(source: str) -> str:
        if not source:
            return ""
        value = translations.get(source)
        if not value:
            return ""
        text = clean(source, str(value))
        return "" if not text or text == source else text

    return lookup


__all__ = [
    "LEFT_CHART",
    "LEFT_NEW_CHART",
    "LEFT_SMARTART",
    "left_item",
    "left_untranslated",
    "KIND_CHART",
    "KIND_SMARTART",
    "FoundGraphic",
    "GraphicOutcome",
    "GraphicScan",
    "find_graphics",
    "looks_translated",
    "translations_lookup",
    "unit_source",
    "write_context",
    "write_graphics",
]
