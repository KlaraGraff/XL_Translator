"""译出的页和原文页比，版面上丢了什么（core/pdf_babeldoc_check.py 调用，三种方式共用）。

段落重排、转 Word、原位替换各有各的毛病，以前只有段落重排过检查，转 Word 的页转回 PDF 就照单全收。
2026-11-29 用讲义（#28）104 页在 Mac 上真模型跑出的两份结果（#365 段落重排、#367 整本转 Word）逐页
量过，下面几条在好的页上都不出，在坏的页上都出：

- 上下标：原文里比紧挨着的字小、又抬高或压低的字（a₁、bⁿ、x²）。转 Word 有 50 多页排成了正文大小
  （{x₁, x₂} 成了 {x1, x2}，aₙbⁿ 成了 anbn），段落重排只有第 104 页；原文这样的字 6 个以上、译文
  剩下不到一半就算。
- 图和框线：去掉字以后页面上剩下的墨（线、框、图、照片，按 2×2 磅的格子数）。转 Word 第 51、104 页
  整个「Summary」框没了，第 42、90、96 页算法框、例题框的线没了，第 26 页真值表的线少了一半多；段落
  重排、原位替换每页都和原文差不到两成，ICAO 132 页只转换不翻译也没有一页低于六成。原文有一定量的图
  或线、译文剩下不到六成就算。
- 两条清单挤到一行：原文分别在两行开头的两个清单标记（(i)、(ii)、•、1.），译文出现在同一行里
  （讲义第 21 页 (i)(ii) 两两并成一行，少的不到 3 个，以前的「列表少了 3 个」拦不住）。
- 某几行字缩得太小：原文某一行所在的地方，译文的字比原文这一行小三成以上，有 3 行及以上（段落重排
  第 27–33 页证明表右栏的「∧Elim 1」缩到 5.5–7 磅，正文 11 磅，旁边的「假设」照常大小）。只看在原来
  位置排字的方式（段落重排、原位替换）；转 Word 字会整体挪位，这条不看。

只判断，不改文件。页面用「PDF 处理组件」里的 PyMuPDF 读。
"""
from __future__ import annotations

import collections
import re
import statistics

from loguru import logger

# ── 上下标 ───────────────────────────────────────────────────────────────

#: 比紧挨着的字小到这个比例以下，基线又上下错开了它字号的这么多，算上下标。
_SCRIPT_SIZE = 0.85
_SCRIPT_SHIFT = 0.12
#: 「紧挨着」：左右间隔不超过这么多磅。
_SCRIPT_TOUCH = 2.5
#: 原文这样的字至少有这么多个，译文剩下不到这个比例，算压平了。
SCRIPTS_MIN = 6
SCRIPTS_KEEP = 0.5

# ── 图和框线 ─────────────────────────────────────────────────────────────

#: 灰度小于这个值的像素算墨（白底和很浅的底色不算；0.24 磅的浅灰表格线也要算上）。
_INK_DARK = 240
#: 渲染分辨率：每磅这么多像素；页面长边超过 _INK_MAX_PIXELS 时按比例降。
_INK_ZOOM = 2.0
_INK_MAX_PIXELS = 1800
#: 数墨按格子数：每 4×4 个像素一格，格子里有墨就算（线粗一点细一点都一样：ICAO 原文的表格线
#: 0.24 磅、转 Word 后 0.1 磅，按面积算少了一半，按格子算差不多）。
_INK_CELL_SHRINK = 2  # 2² = 4
#: 原文去掉字后至少有这么多格墨才看（页眉页脚两条横线约 500 格，不算图），译文剩下不到这个比例算丢了。
INK_MIN_CELLS = 800
INK_KEEP = 0.6
_INK_TABLE = bytes(0 if value < _INK_DARK else 255 for value in range(256))

# ── 清单 ─────────────────────────────────────────────────────────────────

#: 清单标记：(i)…(x)、(a)…(h)、(1)…、•、1. 2.；前面不紧贴数字（「2(1)」「3.1.」不算），后面是空白、
#: 行尾或非拉丁文字（「(ii)对称的」）。
_MARKER = re.compile(r"(?:(?<![0-9])\((?:[ivx]{1,4}|[a-h]|\d{1,2})\)|[•▪◦●]|(?<![A-Za-z0-9.,])\d{1,2}[.)])"
                     r"(?=\s|$|[^\x00-\x7f])")
_ROMAN = ["i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x"]
#: 两行中心的高度差在这么多磅以内，算同一行。
_SAME_ROW = 3.0


def _previous_marker(marker: str) -> str:
    """清单里排在它前面的标记（(ii) 前面是 (i)，2. 前面是 1.，• 前面还是 •）；它是第一个时返回空串。"""
    if marker in "•▪◦●":
        return marker
    if marker.startswith("("):
        label = marker[1:-1]
        if label in _ROMAN:
            index = _ROMAN.index(label)
            return f"({_ROMAN[index - 1]})" if index else ""
        if label.isdigit():
            return f"({int(label) - 1})" if int(label) > 1 else ""
        return f"({chr(ord(label) - 1)})" if label > "a" else ""
    number = int(marker[:-1])
    return f"{number - 1}{marker[-1]}" if number > 1 else ""


def _markers(lines: list[tuple[str, tuple]]) -> tuple[collections.Counter, collections.Counter]:
    """（在一行最左边开头的标记数, 出现在行中间的标记数）。同一高度左边还有别的字的，算行中间。"""
    starts: collections.Counter = collections.Counter()
    inside: collections.Counter = collections.Counter()
    for text, rect in lines:
        middle = (rect[1] + rect[3]) / 2
        leftmost = not any(other[2] <= rect[0] + 1 and abs((other[1] + other[3]) / 2 - middle) <= _SAME_ROW
                           for other_text, other in lines if other is not rect and other_text.strip())
        for found in _MARKER.finditer(text):
            if leftmost and not text[:found.start()].strip():
                starts[found.group(0)] += 1
            else:
                inside[found.group(0)] += 1
    return starts, inside


# ── 某几行字缩小 ─────────────────────────────────────────────────────────

SHRINK_FACTOR = 0.7
SHRINK_LINES = 3
#: 原文一行至少这么多个字母，译文落在这一行范围里的字至少这么多个，才比。
_SHRINK_LETTERS = 4
_SHRINK_GLYPHS = 3

_CJK = re.compile(r"[぀-ヿ㐀-䶿一-鿿가-힯豈-﫿]")


def _spans(page) -> list[dict]:
    """每个有字的 span：字、字号、基线、外框、每个字的（左, 右, 基线）。"""
    out = []
    for block in page.get_text("rawdict").get("blocks", []):
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                chars = [char for char in span.get("chars", []) if str(char.get("c") or "").strip()]
                if not chars:
                    continue
                out.append({
                    "text": "".join(str(char["c"]) for char in chars),
                    "size": float(span.get("size") or 0.0),
                    "baseline": float((span.get("origin") or (0, 0))[1]),
                    "bbox": tuple(float(value) for value in span.get("bbox") or (0, 0, 0, 0)),
                    "chars": [(float(char["bbox"][0]), float(char["bbox"][2]), float(char["origin"][1]))
                              for char in chars],
                })
    return out


def script_glyphs(page) -> int:
    """这一页的上下标有几个字：比左右紧挨着的字小、基线又错开的 span 里的字（中日韩文字不算）。"""
    spans = _spans(page)
    count = 0
    for span in spans:
        if not span["size"] or _CJK.search(span["text"]):
            continue
        x0, y0, x1, y1 = span["bbox"]
        for other in spans:
            if other is span or span["size"] > _SCRIPT_SIZE * other["size"]:
                continue
            ox0, oy0, ox1, oy1 = other["bbox"]
            if abs(ox1 - x0) > _SCRIPT_TOUCH and abs(x1 - ox0) > _SCRIPT_TOUCH:
                continue
            if min(y1, oy1) <= max(y0, oy0):
                continue
            if abs(span["baseline"] - other["baseline"]) > _SCRIPT_SHIFT * other["size"]:
                count += len(span["chars"])
                break
    return count


def graphics_ink(page) -> int | None:
    """去掉字以后页面上有墨的格子数（线、框、图、照片）；这一版 PyMuPDF 去不掉字时返回 None。

    把这一页拷进一份临时文件，用整页涂黑（只删字、不碰图和线、不涂色）去掉字，再渲染数墨。"""
    from core.pdf_component import require_fitz

    fitz = require_fitz()
    copy = fitz.open()
    try:
        copy.insert_pdf(page.parent, from_page=page.number, to_page=page.number)
        bare = copy[0]
        bare.add_redact_annot(bare.rect, fill=False)
        try:
            bare.apply_redactions(images=getattr(fitz, "PDF_REDACT_IMAGE_NONE", 0),
                                  graphics=getattr(fitz, "PDF_REDACT_LINE_ART_NONE", 0),
                                  text=getattr(fitz, "PDF_REDACT_TEXT_REMOVE", 0))
        except TypeError as exc:  # PyMuPDF 1.24 之前没有 text 参数：删字时会连图一起删，不比
            logger.debug(f"[PDF] 这一版 PyMuPDF 不能只删字，不比图和框线：{exc}")
            return None
        zoom = min(_INK_ZOOM, _INK_MAX_PIXELS / max(1.0, bare.rect.width, bare.rect.height))
        pix = bare.get_pixmap(matrix=fitz.Matrix(zoom, zoom), colorspace=fitz.csGRAY, alpha=False)
        # 先按 _INK_DARK 分成黑白，再每 4×4 像素取平均：格子里有一点墨就不是纯白
        ink = fitz.Pixmap(fitz.csGRAY, pix.width, pix.height, pix.samples.translate(_INK_TABLE), 0)
        ink.shrink(_INK_CELL_SHRINK)
        return sum(count for value, count in ink.color_count(colors=True).items() if value[0] < 250)
    finally:
        copy.close()


def figures_lost(source_page, output_page) -> tuple[int, int] | None:
    """图或框线丢了：返回（原文有墨的格子数, 译文的）；没丢（或比不了）返回 None。"""
    source = graphics_ink(source_page)
    if source is None or source < INK_MIN_CELLS:
        return None
    output = graphics_ink(output_page)
    return (source, output) if output is not None and output < INK_KEEP * source else None


def joined_list_items(source_lines: list[tuple[str, tuple]], output_lines: list[tuple[str, tuple]]) -> list[str]:
    """清单的一项接到了上一项那一行里：返回这些标记。

    原文里这个标记在行首、它前一个标记（(ii) 的 (i)）也在行首；译文里它在行首的少了、在行中间的多了
    （讲义第 21 页「(i) A ∧B 且 B ∧」下一行「A.(ii) A ∨B…」）。只出现在行中间的引用（「在 (iii) 中」）
    原文里前一个标记不在行首，不算；第一项 (i) 前面没有标记，也不算。

    ``*_lines``：[(这一行的字, (x0, y0, x1, y1))]。"""
    source_starts, source_inside = _markers(source_lines)
    output_starts, output_inside = _markers(output_lines)
    joined = []
    for marker, count in source_starts.items():
        previous = _previous_marker(marker)
        if not previous or not source_starts.get(previous) or (previous == marker and count < 2):
            continue
        if output_starts.get(marker, 0) < count and output_inside.get(marker, 0) > source_inside.get(marker, 0):
            joined.append(marker)
    return joined


def shrunk_lines(source_lines: list[tuple[str, tuple, float]], output_page) -> list[str]:
    """原文一行所在的地方，译文的字比原文这一行小三成以上：返回这些行（开头一段、原字号、译文字号）。

    ``source_lines``：[(这一行的字, (x0, y0, x1, y1), 这一行主要的字号)]。"""
    glyphs = [((left + right) / 2, span["baseline"] - 0.3 * span["size"], span["size"])
              for span in _spans(output_page) for left, right, _baseline in span["chars"]]
    shrunk = []
    for text, (x0, y0, x1, y1), size in source_lines:
        if sum(1 for char in text if char.isalpha()) < _SHRINK_LETTERS or not size:
            continue
        inside = [glyph_size for x, y, glyph_size in glyphs if x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1]
        if len(inside) < _SHRINK_GLYPHS:
            continue
        typical = statistics.median(inside)
        if typical < SHRINK_FACTOR * size:
            shrunk.append(f"{text.strip()[:16]!r} {size:.1f}->{typical:.1f}pt")
    return shrunk
