"""页眉页脚段落接上译文后，会不会压到同一段里的浮动图片（左右两个 logo 这类）。

页眉页脚的译文一般接在原文同一行后面（「原文 / 译文」）：页眉高度由节边距定着，另起一行
会把正文往下挤。但原文本来排在两个 logo 中间时，接长的一行会压到 logo 上（法文合同第 2 页
页眉，Mac 真 Word 2026-12-01）。这里按页面尺寸、段落对齐和字宽估一下：原文不碰、接上译文
后才碰到的，就该另起一行（maple 2026-12-01 选的做法）。

只看锚在这一段里的图片：页眉里其他段落的图片上下位置难以估准，宁可不管。估不出来
（页面尺寸缺失、表格里的段落等）一律当作不会碰，照旧接在同一行。
"""

from __future__ import annotations

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.section import Section
from docx.text.paragraph import Paragraph
from loguru import logger

from core.text_box_fit import ParagraphMetrics, widest_line

_WP = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
_EMU_PER_PT = 12700


def _column(paragraph: Paragraph) -> tuple[float, float, float] | None:
    """(版心左, 版心右, 页宽)，单位磅；读不到返回 None。"""
    sect_pr = getattr(paragraph._parent, "_sectPr", None)
    document_part = getattr(paragraph._parent, "_document_part", None)
    if sect_pr is None or document_part is None:
        return None
    section = Section(sect_pr, document_part)
    if section.page_width is None or section.left_margin is None or section.right_margin is None:
        return None
    page = section.page_width.pt
    left = section.left_margin.pt
    right = page - section.right_margin.pt
    return left, right, page


def _image_spans(paragraph: Paragraph, left: float, right: float, page: float) -> list[tuple[float, float]]:
    spans: list[tuple[float, float]] = []
    for anchor in paragraph._p.iter(f"{{{_WP}}}anchor"):
        extent = anchor.find(f"{{{_WP}}}extent")
        position = anchor.find(f"{{{_WP}}}positionH")
        if extent is None or position is None:
            continue
        width = int(extent.get("cx") or 0) / _EMU_PER_PT
        relative = position.get("relativeFrom")
        if relative == "page":
            start, end = 0.0, page
        elif relative in ("margin", "column"):
            start, end = left, right
        else:
            continue
        offset = position.find(f"{{{_WP}}}posOffset")
        align = position.find(f"{{{_WP}}}align")
        if offset is not None and (offset.text or "").strip().lstrip("-").isdigit():
            x = start + int(offset.text) / _EMU_PER_PT
        elif align is not None and align.text in ("left", "right", "center"):
            x = {"left": start, "right": end - width, "center": (start + end - width) / 2}[align.text]
        else:
            continue
        spans.append((x, x + width))
    return spans


def _text_span(width: float, left: float, right: float, alignment) -> tuple[float, float]:
    width = min(width, right - left)  # 超过版心就折行，第一行占满版心
    if alignment == WD_ALIGN_PARAGRAPH.CENTER:
        middle = (left + right) / 2
        return middle - width / 2, middle + width / 2
    if alignment == WD_ALIGN_PARAGRAPH.RIGHT:
        return right - width, right
    return left, left + width


def _overlaps(a: tuple[float, float], b: tuple[float, float]) -> bool:
    return a[0] < b[1] and b[0] < a[1]


def addition_hits_paragraph_images(paragraph: Paragraph, source: str, joined: str, size_pt: float) -> bool:
    """原文这一行不碰这段里的浮动图片、接上译文后的 ``joined`` 会碰到时返回 True。"""
    try:
        column = _column(paragraph)
        if column is None:
            return False
        left, right, page = column
        fmt = paragraph.paragraph_format
        if fmt.left_indent is not None:
            left += fmt.left_indent.pt
        if fmt.right_indent is not None:
            right -= fmt.right_indent.pt
        images = _image_spans(paragraph, column[0], column[1], page)
        if not images or right <= left:
            return False
        alignment = fmt.alignment
        if alignment is None and paragraph.style is not None:
            alignment = paragraph.style.paragraph_format.alignment
        before = _text_span(widest_line([ParagraphMetrics(source, size_pt)]), left, right, alignment)
        after = _text_span(widest_line([ParagraphMetrics(joined, size_pt)]), left, right, alignment)
        return any(_overlaps(after, image) and not _overlaps(before, image) for image in images)
    except Exception as exc:  # noqa: BLE001 - 估不出来就照旧接在同一行
        logger.debug(f"估算页眉译文是否压到图片失败，已忽略：{exc!r}")
        return False
