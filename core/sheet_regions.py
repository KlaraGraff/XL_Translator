"""Excel 工作表切表：一个工作表里有好几张表时，先切开，再各认各的表头。

细则 docs/TRANSLATION_UPGRADE_DESIGN_2026-12-02.md 4.5（工作包 2s）和 6.3。

给它一个工作表，它还回一组表格区（``SheetRegion``），每个带：范围、种类、表头在哪
几行（或哪几列）、表名在哪一格、把握程度（高 / 中 / 低）。它只读结构和样式，不调模型，
不改任何翻译行为；之后 2a 用它分块，3a 用它附表格上下文。

原则只有一句：**宁可说「不知道」，不可把别的表的表头安到这一格头上。** 所以凡是切过、
并过、有任何说不通的地方，把握都降一档；拿不准就不切。

六步：
1. 定义过的「表格」、自动筛选范围，直接是一个表格区，把握高。
2. 有内容的格子（合并格盖住的格子也算）上下、左右、斜着挨着的连成一片。不找「整行空」。
3. 片里再切：中间冒出新表头、横跨整片的合并标题、占用列范围变了；左右方向看重复的
   表头（一份清单折成几栏）、贯穿的粗边框、左右行数和表头样式都不一样。
4. 该并的并回去：夹了空行或空列的同一张表；表名挂到表上；表下的「注：」单列出来。
5. 认种类：普通表、横放的表、交叉表、表单、成段的文字、零散。
6. 定把握程度。

标了【初始值】的数字是细则给的起步值，验收结果写回细则 4.5。
"""
from __future__ import annotations

import itertools
import logging
import zipfile
from bisect import bisect_left, bisect_right
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, time
from pathlib import Path, PurePosixPath

from lxml import etree  # pyright: ignore[reportAttributeAccessIssue]

logger = logging.getLogger(__name__)

HIGH = "high"
MEDIUM = "medium"
LOW = "low"

KIND_TABLE = "table"  # 普通表，表头在上
KIND_TRANSPOSED = "transposed"  # 横放的表，表头在左
KIND_CROSSTAB = "crosstab"  # 交叉表，上边和左边都有表头
KIND_FORM = "form"  # 表单：标签格和内容格交替
KIND_PROSE = "prose"  # 成段的文字
KIND_SCATTERED = "scattered"  # 零散（含表下的「注」、落款）

ROLE_TITLE = "title"
ROLE_HEADER = "header"
ROLE_DATA = "data"
ROLE_LABEL = "label"
ROLE_VALUE = "value"
ROLE_TEXT = "text"
ROLE_OTHER = "other"

SOURCE_TABLE = "defined_table"
SOURCE_AUTOFILTER = "autofilter"
SOURCE_INFERRED = "inferred"

# ---- 【初始值】 ----
TITLE_GAP_ROWS = 2  # 表名在表格区正上方几行以内
JOIN_GAP_ROWS = 2  # 同一张表中间夹的空行最多几行
JOIN_GAP_COLS = 1  # 同一张表中间夹的空列最多几列
SPAN_CHANGE_MIN_ROWS = 3  # 占用列范围变了，新范围要连续保持几行才切
MAX_REGIONS = 300  # 超过就是排版用的版面，整个工作表按零散处理
MAX_HEADER_ROWS = 3  # 表头最多几行
MIN_DATA_ROWS_HIGH = 3  # 把握高至少几行数据
HEADER_TEXT_MAX = 20.0  # 表头格的文字上限（折算字数）
LABEL_TEXT_MAX = 12.0  # 表单标签的文字上限（折算字数）
PROSE_TEXT_MIN = 20.0  # 成段文字：一格至少多少折算字
TITLE_TEXT_MAX = 60.0  # 表名的文字上限（折算字数）
LONG_TEXT_RATIO = 2.0  # 数据文字比表头长几倍算「明显更长」
MIN_DENSITY = 0.5  # 片里有内容的格子比例，低于它就是「低」
MAX_SPLIT_DEPTH = 6

THICK_BORDERS = frozenset(
    {"medium", "thick", "double", "mediumDashed", "mediumDashDot", "mediumDashDotDot", "slantDashDot"}
)
NOTE_PREFIXES = ("注", "备注：", "备注:", "说明：", "说明:", "附注", "note", "notes", "remark", "*", "※")

Coord = tuple[int, int]
Box = tuple[int, int, int, int]  # min_row, min_col, max_row, max_col（含两端，1 起）


def weighted_length(text: str) -> float:
    """折算字数：汉字、假名、韩文每个算 1，其他字符每 3 个算 1（细则 0.2）。"""
    wide = 0
    other = 0
    for ch in text:
        code = ord(ch)
        if (
            0x3040 <= code <= 0x30FF  # 假名
            or 0x3400 <= code <= 0x9FFF  # 汉字
            or 0xAC00 <= code <= 0xD7AF  # 韩文
            or 0xF900 <= code <= 0xFAFF
            or 0x20000 <= code <= 0x2FA1F
        ):
            wide += 1
        elif not ch.isspace():
            other += 1
    return wide + other / 3.0


@dataclass(frozen=True)
class CellInfo:
    """切表用到的一格信息。``text`` 只在模块内部比较用，从不写进日志。"""

    kind: str  # "text" | "number" | "date" | "bool" | "empty"（只有边框的空格）
    text: str = ""
    bold: bool = False
    fill: str | None = None
    border_left: str | None = None
    border_right: str | None = None
    border_top: str | None = None
    border_bottom: str | None = None

    @property
    def has_content(self) -> bool:
        return self.kind != "empty"

    @property
    def styled(self) -> bool:
        return self.bold or self.fill is not None

    @property
    def style_sig(self) -> tuple[bool, str | None]:
        return (self.bold, self.fill)


@dataclass(frozen=True)
class ExplicitTable:
    """Excel 里定义过的「表格」。"""

    box: Box
    header_rows: int = 1


@dataclass
class SheetGrid:
    """一个工作表里切表要用的全部信息。"""

    cells: dict[Coord, CellInfo] = field(default_factory=dict)
    merges: list[Box] = field(default_factory=list)
    tables: list[ExplicitTable] = field(default_factory=list)
    autofilter: Box | None = None
    freeze_rows: int = 0  # 冻结线以上有几行
    freeze_cols: int = 0
    print_title_rows: tuple[int, int] | None = None
    print_title_cols: tuple[int, int] | None = None


@dataclass(frozen=True)
class SheetRegion:
    """切出来的一张表（表格区）。"""

    index: int
    box: Box
    kind: str
    confidence: str
    source: str = SOURCE_INFERRED
    header_rows: tuple[int, ...] = ()
    header_cols: tuple[int, ...] = ()
    title_cell: Coord | None = None
    bands: tuple[tuple[int, int], ...] = ()  # 一份清单折成几栏：每栏的列范围
    split: bool = False  # 经过了第 3 步的切
    joined: bool = False  # 经过了第 4 步的并
    attached_to: int | None = None  # 表下的「注」：挂在哪个表格区后面
    reasons: tuple[str, ...] = ()  # 迹象和降档原因，排查用，不含文字内容

    @property
    def min_row(self) -> int:
        return self.box[0]

    @property
    def min_col(self) -> int:
        return self.box[1]

    @property
    def max_row(self) -> int:
        return self.box[2]

    @property
    def max_col(self) -> int:
        return self.box[3]


@dataclass(frozen=True)
class CellContext:
    """一格在表里的位置。表头、标签都用坐标给出，用的人再去取文字。

    - ``column_header``：这一列的表头（多级表头从上到下，合并格给左上角坐标）。
    - ``row_header``：横放的表、交叉表左边的表头。
    - ``row_title``：普通表这一行最左边的文字格（不叫表头，只作参考）。
    - ``column_top``：这一列最上面的文字格（认不出表头时的参考）。
    - ``label``：表单里紧挨在左边（左边没有就上边）的标签。
    """

    region_index: int | None
    confidence: str
    kind: str
    role: str
    column_header: tuple[Coord, ...] = ()
    row_header: Coord | None = None
    row_title: Coord | None = None
    column_top: Coord | None = None
    label: Coord | None = None


# ---------------------------------------------------------------------------
# 内部：整理格子
# ---------------------------------------------------------------------------


class _Sheet:
    def __init__(self, grid: SheetGrid):
        self.grid = grid
        self.cells = grid.cells
        self.anchor_of: dict[Coord, Coord] = {}
        self.merge_of: dict[Coord, Box] = {}
        for box in grid.merges:
            r1, c1, r2, c2 = box
            anchor = (r1, c1)
            info = self.cells.get(anchor)
            if info is None or not info.has_content:
                continue
            self.merge_of[anchor] = box
            for r in range(r1, r2 + 1):
                for c in range(c1, c2 + 1):
                    self.anchor_of[(r, c)] = anchor
        occupied: set[Coord] = {xy for xy, info in self.cells.items() if info.has_content}
        occupied.update(self.anchor_of)
        self.occupied = occupied
        # 按行建索引：大表逐行取格子时不用逐格查字典
        self._row_content: dict[int, tuple[list[int], list[CellInfo]]] = {}
        for (r, c), info in sorted(self.cells.items()):
            if info.has_content:
                cols, infos = self._row_content.setdefault(r, ([], []))
                cols.append(c)
                infos.append(info)
        self._row_occ: dict[int, list[int]] = _rows_map(occupied)

    def content(self, r: int, c: int) -> CellInfo | None:
        info = self.cells.get((r, c))
        if info is None or not info.has_content:
            return None
        return info

    def row_cells(self, r: int, c1: int, c2: int) -> list[tuple[int, CellInfo]]:
        entry = self._row_content.get(r)
        if entry is None:
            return []
        cols, infos = entry
        a = bisect_left(cols, c1)
        b = bisect_right(cols, c2)
        return list(zip(cols[a:b], infos[a:b]))

    def row_occupied(self, r: int, c1: int, c2: int) -> list[int]:
        cols = self._row_occ.get(r)
        if not cols:
            return []
        return cols[bisect_left(cols, c1) : bisect_right(cols, c2)]

    def header_anchor(self, r: int, c: int) -> Coord | None:
        anchor = self.anchor_of.get((r, c))
        if anchor is not None:
            return anchor
        if self.content(r, c) is not None:
            return (r, c)
        return None

    def border(self, r: int, c: int, side: str) -> str | None:
        info = self.cells.get((r, c))
        if info is None:
            return None
        return getattr(info, f"border_{side}")


def _rows_map(coords: set[Coord] | list[Coord]) -> dict[int, list[int]]:
    rows: dict[int, list[int]] = {}
    for r, c in coords:
        rows.setdefault(r, []).append(c)
    for cols in rows.values():
        cols.sort()
    return rows


def _components(rows: dict[int, list[int]]) -> list[Box]:
    """上下左右斜着挨着的格子连成片，取外框；外框重叠的并成一片。

    按「每行里连续的一段」来算，耗时和格子数成正比。"""
    runs: list[tuple[int, int, int]] = []
    row_runs: dict[int, list[int]] = {}
    for r in sorted(rows):
        cols = rows[r]
        start = prev = cols[0]
        for c in cols[1:]:
            if c == prev + 1:
                prev = c
                continue
            row_runs.setdefault(r, []).append(len(runs))
            runs.append((r, start, prev))
            start = prev = c
        row_runs.setdefault(r, []).append(len(runs))
        runs.append((r, start, prev))

    parent = list(range(len(runs)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for r, cur in row_runs.items():
        prev_runs = row_runs.get(r - 1)
        if not prev_runs:
            continue
        j = 0
        for idx in cur:
            _r, s, e = runs[idx]
            while j < len(prev_runs) and runs[prev_runs[j]][2] < s - 1:
                j += 1
            k = j
            while k < len(prev_runs) and runs[prev_runs[k]][1] <= e + 1:
                a, b = find(idx), find(prev_runs[k])
                if a != b:
                    parent[a] = b
                k += 1

    boxes: dict[int, list[int]] = {}
    for idx, (r, s, e) in enumerate(runs):
        root = find(idx)
        b = boxes.get(root)
        if b is None:
            boxes[root] = [r, s, r, e]
        else:
            b[0] = min(b[0], r)
            b[1] = min(b[1], s)
            b[2] = max(b[2], r)
            b[3] = max(b[3], e)
    return _merge_overlapping([tuple(b) for b in boxes.values()])  # type: ignore[misc]


def _overlap(a: Box, b: Box) -> bool:
    return not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1])


def _merge_overlapping(boxes: list[Box]) -> list[Box]:
    """外框重叠的并成一片。按上边排序后只和还没「过去」的框比，散格多的工作表也快。"""
    items = sorted(boxes)
    while True:
        out: list[list[int]] = []
        active: list[int] = []  # out 里下边还没过当前行的
        merged_any = False
        for box in items:
            active = [i for i in active if out[i][2] >= box[0]]
            hit = None
            for i in active:
                o = out[i]
                if not (o[3] < box[1] or box[3] < o[1]):
                    hit = i
                    break
            if hit is None:
                active.append(len(out))
                out.append(list(box))
            else:
                o = out[hit]
                o[0] = min(o[0], box[0])
                o[1] = min(o[1], box[1])
                o[2] = max(o[2], box[2])
                o[3] = max(o[3], box[3])
                merged_any = True
        items = sorted(tuple(o) for o in out)  # type: ignore[misc]
        if not merged_any:
            return items  # type: ignore[return-value]


def _in_box(xy: Coord, box: Box) -> bool:
    return box[0] <= xy[0] <= box[2] and box[1] <= xy[1] <= box[3]


# ---------------------------------------------------------------------------
# 内部：一行的样子
# ---------------------------------------------------------------------------


def _is_text_row(cells: list[tuple[int, CellInfo]]) -> bool:
    return bool(cells) and all(info.kind == "text" for _c, info in cells)


def _has_value(cells: list[tuple[int, CellInfo]]) -> bool:
    return any(info.kind in ("number", "date") for _c, info in cells)


def _row_styled(cells: list[tuple[int, CellInfo]]) -> bool:
    if not cells:
        return False
    styled = sum(1 for _c, info in cells if info.styled)
    return styled >= 0.8 * len(cells)


def _row_sig(cells: list[tuple[int, CellInfo]]) -> tuple[bool, str | None]:
    if not cells:
        return (False, None)
    bold = sum(1 for _c, i in cells if i.bold) * 2 >= len(cells)
    fills = Counter(i.fill for _c, i in cells)
    fill = fills.most_common(1)[0][0]
    return (bold, fill)


def _short_text_row(cells: list[tuple[int, CellInfo]], limit: float = HEADER_TEXT_MAX) -> bool:
    return _is_text_row(cells) and all(weighted_length(i.text) <= limit for _c, i in cells)


def _is_note_text(text: str) -> bool:
    t = text.strip().lower()
    return any(t.startswith(p) for p in NOTE_PREFIXES)


# ---------------------------------------------------------------------------
# 第 3 步：片里再切
# ---------------------------------------------------------------------------


@dataclass
class _Piece:
    box: Box
    split: bool = False
    joined: bool = False
    source: str = SOURCE_INFERRED
    header_count: int | None = None  # 明确表头的行数（定义过的表格、筛选）
    title_cell: Coord | None = None
    bands: tuple[tuple[int, int], ...] = ()
    attached_to: int | None = None
    is_note: bool = False
    reasons: list[str] = field(default_factory=list)


class _Splitter:
    def __init__(self, sheet: _Sheet, free: set[Coord]):
        self.sheet = sheet
        self.free = free  # 不属于定义过的表格 / 筛选范围的有内容格

    def cells_in(self, box: Box) -> list[Coord]:
        r1, c1, r2, c2 = box
        area = (r2 - r1 + 1) * (c2 - c1 + 1)
        if area <= 4 * len(self.free) or area < 4096:
            return [
                (r, c)
                for r in range(r1, r2 + 1)
                for c in range(c1, c2 + 1)
                if (r, c) in self.free
            ]
        return [xy for xy in self.free if _in_box(xy, box)]

    def split(self, box: Box, depth: int = 0, was_split: bool = False) -> list[_Piece]:
        coords = self.cells_in(box)
        if not coords:
            return []
        comps = _components(_rows_map(coords))
        if len(comps) > 1:
            out: list[_Piece] = []
            for comp in comps:
                out.extend(self.split(comp, depth + 1, was_split))
            return out
        comp = comps[0]
        if depth >= MAX_SPLIT_DEPTH:
            return [_Piece(comp, split=was_split)]
        cuts = self._vertical_cuts(comp)
        if cuts:
            out = []
            bounds = [comp[0], *cuts, comp[2] + 1]
            for a, b in itertools.pairwise(bounds):
                out.extend(self.split((a, comp[1], b - 1, comp[3]), depth + 1, True))
            return out
        col = self._horizontal_cut(comp)
        if col is not None:
            left = (comp[0], comp[1], comp[2], col - 1)
            right = (comp[0], col, comp[2], comp[3])
            return self.split(left, depth + 1, True) + self.split(right, depth + 1, True)
        return [_Piece(comp, split=was_split)]

    # -- 上下紧挨 --
    def _vertical_cuts(self, box: Box) -> list[int]:
        sheet = self.sheet
        r1, c1, r2, c2 = box
        width = c2 - c1 + 1
        cuts: list[int] = []
        seg_start = r1
        header_sig: tuple[bool, str | None] | None = None
        in_header = True  # 还在这一段开头的表头 / 标题行里
        seen_data = False
        value_cols: set[int] = set()
        spans: list[tuple[int, int, int]] = []  # (row, first col, last col)，本段
        prev_cells: list[tuple[int, CellInfo]] = []
        for r in range(r1, r2 + 1):
            cells = sheet.row_cells(r, c1, c2)
            occ = sheet.row_occupied(r, c1, c2)
            if not cells:
                continue
            cut = False
            if r > seg_start and seen_data:
                if self._full_merge_title(r, cells, box):
                    cut = True
                elif len(cells) == 1 and cells[0][1].kind == "text" and _is_note_text(cells[0][1].text):
                    cut = True  # 表下紧贴着的「注：……」
                elif _short_text_row(cells) and len(cells) >= 2:
                    sig = _row_sig(cells)
                    if _row_styled(cells) and (
                        (header_sig is not None and sig == header_sig)
                        or (header_sig is None and sig[0] and not _row_styled(prev_cells))
                    ) and _row_sig(prev_cells) != sig:
                        cut = True
                    elif (
                        not _row_styled(cells)
                        and value_cols
                        and sum(1 for c, _i in cells if c in value_cols) >= max(2, 0.6 * len(cells))
                        and self._next_row_has_values(r, box)
                    ):
                        # 没有样式的新表头：数字列里突然整行都是字，下一行又是数字
                        cut = True
                if not cut and occ:
                    cut = self._span_change(r, box, spans)
            if cut:
                cuts.append(r)
                seg_start = r
                header_sig = None
                in_header = True
                seen_data = False
                value_cols = set()
                spans = []
            if in_header and _short_text_row(cells) and not seen_data:
                if _row_styled(cells) and len(cells) >= 2:
                    header_sig = _row_sig(cells)
            else:
                in_header = False
                seen_data = True
                value_cols.update(c for c, i in cells if i.kind in ("number", "date"))
            if occ:
                spans.append((r, occ[0], occ[-1]))
            prev_cells = cells
        if width <= 1:
            return []
        return cuts

    def _next_row_has_values(self, r: int, box: Box) -> bool:
        for rr in range(r + 1, min(r + 3, box[2]) + 1):
            cells = self.sheet.row_cells(rr, box[1], box[3])
            if cells:
                return _has_value(cells)
        return False

    def _full_merge_title(self, r: int, cells: list[tuple[int, CellInfo]], box: Box) -> bool:
        if len(cells) != 1:
            return False
        c, info = cells[0]
        if info.kind != "text":
            return False
        merge = self.sheet.merge_of.get((r, c))
        if merge is None:
            return False
        width = box[3] - box[1] + 1
        mw = merge[3] - merge[1] + 1
        return mw >= 2 and mw >= 0.6 * width

    def _span_change(self, r: int, box: Box, spans: list[tuple[int, int, int]]) -> bool:
        if len(spans) < 2:
            return False
        s1 = spans[-1][1:]
        if spans[-2][1:] != s1:
            return False
        new: list[tuple[int, int]] = []
        for rr in range(r, min(r + SPAN_CHANGE_MIN_ROWS - 1, box[2]) + 1):
            occ = self.sheet.row_occupied(rr, box[1], box[3])
            if not occ:
                return False
            new.append((occ[0], occ[-1]))
        if len(new) < SPAN_CHANGE_MIN_ROWS or len(set(new)) != 1:
            return False
        s2 = new[0]
        if s2 == s1:
            return False
        return abs(s1[0] - s2[0]) + abs(s1[1] - s2[1]) >= 2

    # -- 左右紧挨 --
    def _horizontal_cut(self, box: Box) -> int | None:
        r1, c1, r2, c2 = box
        if c2 <= c1 or r2 - r1 + 1 < 3:
            return None
        sheet = self.sheet
        # 贯穿整片的粗边框或双线
        for col in range(c1 + 1, c2 + 1):
            ok = True
            for r in range(r1, r2 + 1):
                if (sheet.border(r, col - 1, "right") in THICK_BORDERS) or (
                    sheet.border(r, col, "left") in THICK_BORDERS
                ):
                    continue
                ok = False
                break
            if ok and not self._merge_crosses(box, col):
                return col
        # 左右两部分行数明显不同，表头样式也不一样
        for col in range(c1 + 1, c2 + 1):
            if self._merge_crosses(box, col):
                continue
            left = [r for r in range(r1, r2 + 1) if sheet.row_occupied(r, c1, col - 1)]
            right = [r for r in range(r1, r2 + 1) if sheet.row_occupied(r, col, c2)]
            if not left or not right:
                continue
            if abs(len(left) - len(right)) < 2 and abs(left[-1] - right[-1]) < 2:
                continue
            lt = sheet.row_cells(left[0], c1, col - 1)
            rt = sheet.row_cells(right[0], col, c2)
            if not (_short_text_row(lt) and _short_text_row(rt)):
                continue
            if not (_row_styled(lt) or _row_styled(rt)):
                continue
            if _row_sig(lt) != _row_sig(rt):
                return col
        return None

    def _merge_crosses(self, box: Box, col: int) -> bool:
        for m in self.sheet.merge_of.values():
            if _overlap(m, box) and m[1] < col <= m[3]:
                return True
        return False


# ---------------------------------------------------------------------------
# 第 4 步：表名、并回去、表下的注
# ---------------------------------------------------------------------------


def _single_text_cell(sheet: _Sheet, box: Box) -> Coord | None:
    coords = [
        (r, c)
        for r in range(box[0], box[2] + 1)
        for c in range(box[1], box[3] + 1)
        if sheet.content(r, c) is not None
    ]
    if len(coords) != 1:
        return None
    info = sheet.content(*coords[0])
    if info is None or info.kind != "text":
        return None
    return coords[0]


def _cols_overlap(a: Box, b: Box) -> bool:
    return not (a[3] < b[1] or b[3] < a[1])


def _attach_titles_and_notes(sheet: _Sheet, pieces: list[_Piece]) -> list[_Piece]:
    singles = {i: _single_text_cell(sheet, p.box) for i, p in enumerate(pieces)}
    drop: set[int] = set()
    for i, p in enumerate(pieces):
        if p.source != SOURCE_INFERRED:
            continue
        # 表下的「注：」（可能连着落款，所以只看第一行）
        if _note_head(sheet, p.box):
            p.is_note = True
            above = [
                (j, q)
                for j, q in enumerate(pieces)
                if j != i and j not in drop and singles.get(j) is None and not _note_head(sheet, q.box)
                and 0 <= p.box[0] - q.box[2] - 1 <= TITLE_GAP_ROWS and _cols_overlap(p.box, q.box)
            ]
            if above:
                p.attached_to = above[0][0]
            continue
        cell = singles[i]
        if cell is None:
            continue
        info = sheet.content(*cell)
        assert info is not None
        text = info.text
        if weighted_length(text) > TITLE_TEXT_MAX:
            continue
        below = [
            (j, q)
            for j, q in enumerate(pieces)
            if j != i and j not in drop and singles.get(j) is None and q.title_cell is None
            and 0 <= q.box[0] - p.box[2] - 1 <= TITLE_GAP_ROWS
            and q.box[1] <= cell[1] <= q.box[3]
        ]
        if below:
            below.sort(key=lambda jq: jq[1].box[0])
            below[0][1].title_cell = cell
            drop.add(i)
    kept = [p for i, p in enumerate(pieces) if i not in drop]
    # 序号变了，把「挂在谁后面」改成对象引用再换回来
    index_map = {id(p): n for n, p in enumerate(kept)}
    for p in kept:
        if p.attached_to is not None:
            target = pieces[p.attached_to]
            p.attached_to = index_map.get(id(target))
    return kept


def _note_head(sheet: _Sheet, box: Box) -> bool:
    first = _first_content_row(sheet, box)
    if first is None:
        return False
    cells = sheet.row_cells(first, box[1], box[3])
    return len(cells) == 1 and cells[0][1].kind == "text" and _is_note_text(cells[0][1].text)


def _header_like_row(sheet: _Sheet, box: Box, r: int) -> bool:
    cells = sheet.row_cells(r, box[1], box[3])
    if not _short_text_row(cells):
        return False
    if _row_styled(cells):
        return True
    for rr in range(r + 1, min(r + 3, box[2]) + 1):
        nxt = sheet.row_cells(rr, box[1], box[3])
        if nxt:
            return _has_value(nxt)
    return False


def _first_content_row(sheet: _Sheet, box: Box) -> int | None:
    for r in range(box[0], box[2] + 1):
        if sheet.row_cells(r, box[1], box[3]):
            return r
    return None


def _join_pieces(sheet: _Sheet, pieces: list[_Piece]) -> list[_Piece]:
    changed = True
    while changed:
        changed = False
        for i, a in enumerate(pieces):
            if a.source != SOURCE_INFERRED or a.is_note:
                continue
            for j, b in enumerate(pieces):
                if i == j or b.source != SOURCE_INFERRED or b.is_note or b.title_cell is not None:
                    continue
                if _can_join_below(sheet, a, b) or _can_join_right(sheet, a, b):
                    a.box = (
                        min(a.box[0], b.box[0]),
                        min(a.box[1], b.box[1]),
                        max(a.box[2], b.box[2]),
                        max(a.box[3], b.box[3]),
                    )
                    a.joined = True
                    a.split = a.split or b.split
                    for p in pieces:
                        if p.attached_to is not None and p.attached_to == j:
                            p.attached_to = i
                    del pieces[j]
                    for p in pieces:
                        if p.attached_to is not None and p.attached_to > j:
                            p.attached_to -= 1
                    changed = True
                    break
            if changed:
                break
    return pieces


def _can_join_below(sheet: _Sheet, a: _Piece, b: _Piece) -> bool:
    gap = b.box[0] - a.box[2] - 1
    if not (1 <= gap <= JOIN_GAP_ROWS):
        return False
    if (a.box[1], a.box[3]) != (b.box[1], b.box[3]) or a.box[3] == a.box[1]:
        return False
    first = _first_content_row(sheet, b.box)
    if first is None:
        return False
    cells = sheet.row_cells(first, b.box[1], b.box[3])
    if len(cells) < 2 or _header_like_row(sheet, b.box, first):
        return False
    # 下面那片开头两行里，有一行和上面那片开头两行之一一模一样：是又一张同样的表，不是续表
    def head_texts(box: Box) -> list[list[tuple[int, str]]]:
        out = []
        for r in range(box[0], box[2] + 1):
            row = sheet.row_cells(r, box[1], box[3])
            if row:
                out.append([(c, i.text) for c, i in row])
                if len(out) == 2:
                    break
        return out

    a_head = head_texts(a.box)
    return not any(row in a_head for row in head_texts(b.box))


def _can_join_right(sheet: _Sheet, a: _Piece, b: _Piece) -> bool:
    gap = b.box[1] - a.box[3] - 1
    if not (1 <= gap <= JOIN_GAP_COLS):
        return False
    if (a.box[0], a.box[2]) != (b.box[0], b.box[2]):
        return False
    top = _first_content_row(sheet, a.box)
    if top is None:
        return False
    lt = sheet.row_cells(top, a.box[1], a.box[3])
    rt = sheet.row_cells(top, b.box[1], b.box[3])
    if not (_short_text_row(lt) and _short_text_row(rt)):
        return False
    return _row_sig(lt) == _row_sig(rt)


# ---------------------------------------------------------------------------
# 第 5、6 步：认种类、认表头、定把握
# ---------------------------------------------------------------------------


def _find_bands(sheet: _Sheet, box: Box, r: int) -> tuple[tuple[int, int], ...]:
    """表头行里同一串表头重复出现：一份清单折成了并排的几栏。"""
    c1, c2 = box[1], box[3]
    texts = []
    for c in range(c1, c2 + 1):
        info = sheet.content(r, c)
        texts.append(info.text.strip() if info is not None and info.kind == "text" else "")
    width = len(texts)
    for period in range(2, width // 2 + 1):
        for gap in (0, 1):
            step = period + gap
            if (width + gap) % step:
                continue
            k = (width + gap) // step
            if k < 2:
                continue
            first = texts[:period]
            if sum(1 for t in first if t) < 2 or len({t for t in first if t}) < 2:
                continue
            ok = True
            for n in range(1, k):
                s = n * step
                if texts[s : s + period] != first:
                    ok = False
                    break
                if gap and texts[s - 1]:
                    ok = False
                    break
            if ok:
                return tuple((c1 + n * step, c1 + n * step + period - 1) for n in range(k))
    return ()


def _is_label_cell(info: CellInfo) -> bool:
    if info.kind != "text":
        return False
    t = info.text.strip()
    if weighted_length(t) > LABEL_TEXT_MAX:
        return False
    return info.styled or t.endswith((":", "："))


@dataclass
class _Analysis:
    kind: str
    confidence: str
    header_rows: tuple[int, ...] = ()
    header_cols: tuple[int, ...] = ()
    title_cell: Coord | None = None
    bands: tuple[tuple[int, int], ...] = ()
    reasons: list[str] = field(default_factory=list)


def _content_rows(sheet: _Sheet, box: Box) -> list[tuple[int, list[tuple[int, CellInfo]]]]:
    out = []
    for r in range(box[0], box[2] + 1):
        cells = sheet.row_cells(r, box[1], box[3])
        if cells:
            out.append((r, cells))
    return out


def _density(sheet: _Sheet, box: Box) -> float:
    area = (box[2] - box[0] + 1) * (box[3] - box[1] + 1)
    occ = sum(len(sheet.row_occupied(r, box[1], box[3])) for r in range(box[0], box[2] + 1))
    return occ / area if area else 0.0


def _analyze(sheet: _Sheet, piece: _Piece) -> _Analysis:
    box = piece.box
    rows = _content_rows(sheet, box)
    reasons = list(piece.reasons)
    title = piece.title_cell

    if piece.is_note:
        return _Analysis(KIND_SCATTERED, LOW, title_cell=title, reasons=reasons + ["note"])

    # 明确的：定义过的表格、自动筛选
    if piece.source != SOURCE_INFERRED:
        n = piece.header_count or 0
        hdr = tuple(r for r, _c in rows[:n]) if n else ()
        return _Analysis(KIND_TABLE, HIGH, header_rows=hdr, title_cell=title, reasons=reasons + [piece.source])

    total_cells = sum(len(c) for _r, c in rows)
    if total_cells <= 1 or len(rows) <= 1:
        return _Analysis(KIND_SCATTERED, LOW, title_cell=title, reasons=reasons + ["tiny"])

    # 表名在片的第一行：只有一格有字，下面一行有好几格
    while len(rows) >= 3:
        r0, cells0 = rows[0]
        nxt = rows[1][1]
        if len(cells0) == 1 and cells0[0][1].kind == "text" and len(nxt) >= 2:
            c0 = cells0[0][0]
            merged = sheet.merge_of.get((r0, c0))
            wide = merged is not None and (merged[3] - merged[1] + 1) >= 2
            if wide or (c0 == box[1] and weighted_length(cells0[0][1].text) <= TITLE_TEXT_MAX):
                if title is None:
                    title = (r0, c0)
                else:
                    reasons.append("extra_caption")
                rows = rows[1:]
                continue
        break
    if len(rows) <= 1:
        return _Analysis(KIND_SCATTERED, LOW, title_cell=title, reasons=reasons + ["tiny"])

    inner: Box = (rows[0][0], box[1], rows[-1][0], box[3])
    density = _density(sheet, inner)
    all_cells = [info for _r, cells in rows for _c, info in cells]
    width_used = len({c for _r, cells in rows for c, _i in cells})

    # 成段的文字
    long_cells = sum(1 for i in all_cells if i.kind == "text" and weighted_length(i.text) >= PROSE_TEXT_MIN)
    if width_used <= 2 and long_cells >= 0.6 * len(all_cells):
        return _Analysis(KIND_PROSE, LOW, title_cell=title, reasons=reasons + ["prose"])

    # 表单 / 横放的表：按列看标签
    form = _form_or_transposed(sheet, box, rows)
    if form is not None:
        form.title_cell = title
        form.reasons = reasons + form.reasons
        if density < MIN_DENSITY:
            form.confidence = LOW
            form.reasons.append("sparse")
        return form

    analysis = _table_header(sheet, piece, box, rows, title, reasons)
    if density < MIN_DENSITY and analysis.confidence != LOW:
        analysis.confidence = LOW
        analysis.reasons.append("sparse")
    return analysis


def _form_or_transposed(
    sheet: _Sheet, box: Box, rows: list[tuple[int, list[tuple[int, CellInfo]]]]
) -> _Analysis | None:
    top_cells = rows[0][1]
    top_is_header = _short_text_row(top_cells) and len(top_cells) >= 2 and _row_styled(top_cells)
    col_label: Counter = Counter()
    col_count: Counter = Counter()
    pair_rows = 0
    for _r, cells in rows:
        pairs = 0
        for n, (c, info) in enumerate(cells):
            col_count[c] += 1
            if _is_label_cell(info):
                col_label[c] += 1
                if n + 1 < len(cells) and not _is_label_cell(cells[n + 1][1]):
                    pairs += 1
        if pairs:
            pair_rows += 1
    label_cols = sorted(c for c in col_count if col_label[c] >= 0.6 * len(rows) and col_count[c] >= 0.6 * len(rows))
    if not label_cols or pair_rows < 0.6 * len(rows):
        return None
    if top_is_header and box[1] in label_cols:
        return None  # 上边和左边都像表头：交给交叉表
    width = box[3] - box[1] + 1
    if label_cols == [box[1]] and width >= 3:
        # 横放的表：第一列是表头，右边各列是值
        value_cells = [
            info for _r, cells in rows for c, info in cells if c != box[1]
        ]
        signs = ["left_style"]
        plain = value_cells and sum(1 for i in value_cells if i.styled) <= 0.2 * len(value_cells)
        valued = sum(1 for i in value_cells if i.kind in ("number", "date")) >= 0.5 * len(value_cells)
        if plain and valued:
            signs.append("left_type")
        conf = HIGH if len(signs) >= 2 and len(rows) >= MIN_DATA_ROWS_HIGH else MEDIUM
        return _Analysis(KIND_TRANSPOSED, conf, header_cols=(box[1],), reasons=signs)
    return _Analysis(KIND_FORM, MEDIUM, reasons=["form"])


def _table_header(
    sheet: _Sheet,
    piece: _Piece,
    box: Box,
    rows: list[tuple[int, list[tuple[int, CellInfo]]]],
    title: Coord | None,
    reasons: list[str],
) -> _Analysis:
    grid = sheet.grid
    top = rows[0][0]

    # 迹象一：样式。顶上几行是加粗 / 底色的短文字，下面的行样式不同
    style_n = 0
    for _r, cells in rows:
        if _short_text_row(cells) and _row_styled(cells) and (len(cells) >= 2 or box[1] == box[3] or style_n):
            style_n += 1
            if style_n > MAX_HEADER_ROWS:
                break
        else:
            break
    if style_n > MAX_HEADER_ROWS or style_n >= len(rows):
        style_n = 0
    if style_n:
        hsig = _row_sig(rows[style_n - 1][1])
        data = rows[style_n:]
        same = sum(1 for _r, cells in data if _row_styled(cells) and _row_sig(cells) == hsig)
        if same > 0.2 * len(data):
            style_n = 0

    # 迹象二：内容。顶上几行全是短文字，下面有数字、日期，或者文字明显更长
    type_n = 0
    for _r, cells in rows:
        if _short_text_row(cells) and not _has_value(cells):
            type_n += 1
            if type_n > MAX_HEADER_ROWS:
                break
        else:
            break
    if type_n > MAX_HEADER_ROWS or type_n >= len(rows):
        type_n = 0
    if type_n:
        data = rows[type_n:]
        with_values = sum(1 for _r, cells in data if _has_value(cells))
        if with_values < 0.6 * len(data):
            type_n = 0
    long_n = 0
    if not type_n:
        n = style_n or 1
        if n < len(rows) and all(_short_text_row(cells) for _r, cells in rows[:n]):
            head = [weighted_length(i.text) for _r, cells in rows[:n] for _c, i in cells]
            body = [
                weighted_length(i.text) for _r, cells in rows[n:] for _c, i in cells if i.kind == "text"
            ]
            if head and body:
                ha = sum(head) / len(head)
                ba = sum(body) / len(body)
                if ba >= 6 and ba >= LONG_TEXT_RATIO * ha:
                    long_n = n
    content_n = type_n or long_n

    # 冻结窗格、打印标题行：只对紧挨在冻结线下方的表格区有效
    fixed_n = 0
    fixed_rows = None
    if grid.freeze_rows and top <= grid.freeze_rows < rows[-1][0]:
        fixed_rows = (top, grid.freeze_rows)
    elif grid.print_title_rows and grid.print_title_rows[0] == top and grid.print_title_rows[1] < rows[-1][0]:
        fixed_rows = (top, grid.print_title_rows[1])
    if fixed_rows is not None:
        fixed_n = sum(1 for r, _c in rows if fixed_rows[0] <= r <= fixed_rows[1])
        if not (1 <= fixed_n <= MAX_HEADER_ROWS):
            fixed_n = 0

    signs = {"style": style_n, "content": content_n, "frozen": fixed_n}
    present = {k: v for k, v in signs.items() if v}
    if not present:
        return _Analysis(KIND_TABLE, LOW, title_cell=title, reasons=reasons + ["no_sign"])
    n = style_n or fixed_n or content_n
    agree = [k for k, v in present.items() if v == n]
    conflict = len(agree) < len(present)
    reasons = reasons + [f"sign_{k}" for k in sorted(agree)]
    if conflict:
        reasons.append("signs_disagree")

    header_rows = tuple(r for r, _c in rows[:n])
    data = rows[n:]
    analysis = _Analysis(KIND_TABLE, MEDIUM, header_rows=header_rows, title_cell=title, reasons=reasons)

    hdr_cells = rows[n - 1][1]
    analysis.bands = _find_bands(sheet, box, header_rows[0]) if len(hdr_cells) >= 4 else ()
    if analysis.bands:
        analysis.reasons.append("folded")

    # 交叉表：左边一列（表头以下）也是加粗 / 底色的文字，其余数据格不是
    left = [sheet.content(r, box[1]) for r, _c in data]
    left_ok = [i for i in left if i is not None]
    others = [i for _r, cells in data for c, i in cells if c != box[1]]
    if (
        left_ok
        and len(left_ok) == len(data)
        and all(i.kind == "text" and i.styled for i in left_ok)
        and others
        and sum(1 for i in others if i.styled) <= 0.2 * len(others)
    ):
        analysis.kind = KIND_CROSSTAB
        analysis.header_cols = (box[1],)

    anomalies = _anomalies(sheet, box, rows[n - 1], data, analysis)
    analysis.reasons.extend(anomalies)
    if "hidden_header" in anomalies:
        analysis.confidence = LOW
        return analysis
    if (
        len(agree) >= 2
        and not conflict
        and len(data) >= MIN_DATA_ROWS_HIGH
        and not piece.split
        and not piece.joined
        and not analysis.bands
        and not anomalies
    ):
        analysis.confidence = HIGH
    return analysis


def _anomalies(
    sheet: _Sheet,
    box: Box,
    header: tuple[int, list[tuple[int, CellInfo]]],
    data: list[tuple[int, list[tuple[int, CellInfo]]]],
    analysis: _Analysis,
) -> list[str]:
    """把握「高」之前的体检：数据里有任何说不通的地方，就不给「高」。"""
    out: list[str] = []
    _hrow, hcells = header
    hsig = _row_sig(hcells)
    header_cols: set[int] = set()
    for r in analysis.header_rows:
        for c in range(box[1], box[3] + 1):
            if sheet.header_anchor(r, c) is not None:
                header_cols.add(c)
    numeric_cols: Counter = Counter()
    col_total: Counter = Counter()
    for _r, cells in data:
        for c, i in cells:
            col_total[c] += 1
            if i.kind in ("number", "date"):
                numeric_cols[c] += 1
    mostly_numeric = {c for c in col_total if col_total[c] >= 2 and numeric_cols[c] >= 0.8 * col_total[c]}
    width = box[3] - box[1] + 1
    hidden = 0
    for r, cells in data:
        if _short_text_row(cells) and _row_styled(cells) and _row_sig(cells) == hsig and len(cells) >= 2:
            hidden += 1
            continue
        if _is_text_row(cells) and sum(1 for c, _i in cells if c in mostly_numeric) >= 2:
            hidden += 1
            continue
        if len(cells) == 1:
            c, _i = cells[0]
            merge = sheet.merge_of.get((r, c))
            if merge is not None and (merge[3] - merge[1] + 1) >= max(2, 0.6 * width):
                out.append("section_row")
        row_label_col = box[1] if analysis.kind == KIND_CROSSTAB else None
        headerless = any(c not in header_cols and c != row_label_col for c, _i in cells)
        if headerless and "headerless_column" not in out:
            out.append("headerless_column")
    if hidden:
        out.append("hidden_header")
    # 某一格加粗 / 底色，而这一列别的数据格都没有：可能是贴上来的另一张表（比如横放的表）
    col_styled: Counter = Counter()
    for _r, cells in data:
        for c, i in cells:
            if i.styled:
                col_styled[c] += 1
    for n, (_r, cells) in enumerate(data):
        if n == len(data) - 1 and len(data) >= 2:
            break  # 最后一行常是加粗的合计行
        sigs = {i.style_sig for _c, i in cells}
        if len(cells) >= 2 and len(sigs) == 1 and sigs != {(False, None)}:
            continue  # 整行同一个样式：斑马纹、标亮的一行
        if any(i.styled != (col_styled[c] * 2 > col_total[c]) for c, i in cells):
            out.append("style_break")
            break
    # 末尾一行只剩零星一格，而别的行都是满的：可能是贴在表下的落款、单位
    counts = sorted(len(cells) for _r, cells in data)
    tail = data[-1][1] if data else []
    if len(data) >= 2 and counts[len(counts) // 2] >= 3 and len(tail) == 1 and tail[0][0] != box[1]:
        out.append("stray_tail")
    hspan = sorted(c for c, _i in hcells)
    if hspan and (hspan[0] > box[1] + (1 if analysis.kind == KIND_CROSSTAB else 0) or hspan[-1] < box[3]):
        # 表头比数据窄：可能是别的东西贴在旁边
        merged_wide = any(
            (m := sheet.merge_of.get((r, c))) is not None and m[3] >= box[3]
            for r in analysis.header_rows
            for c in range(box[1], box[3] + 1)
        )
        if not merged_wide and "headerless_column" not in out:
            out.append("narrow_header")
    return out


# ---------------------------------------------------------------------------
# 对外
# ---------------------------------------------------------------------------


@dataclass
class SheetLayout:
    """一个工作表切出来的结果。"""

    regions: list[SheetRegion]
    cell_region: dict[Coord, int]
    sheet: _Sheet
    flattened: bool = False  # 超过 MAX_REGIONS，整个工作表按零散处理

    def region_at(self, row: int, col: int) -> SheetRegion | None:
        idx = self.cell_region.get((row, col))
        return None if idx is None else self.regions[idx]

    def context_for(self, row: int, col: int) -> CellContext:
        region = self.region_at(row, col)
        if region is None:
            return CellContext(None, LOW, KIND_SCATTERED, ROLE_OTHER)
        sheet = self.sheet
        xy = (row, col)
        base = {"region_index": region.index, "confidence": region.confidence, "kind": region.kind}
        if xy == region.title_cell:
            return CellContext(role=ROLE_TITLE, **base)
        if region.kind in (KIND_SCATTERED, KIND_PROSE):
            return CellContext(role=ROLE_TEXT if region.kind == KIND_PROSE else ROLE_OTHER, **base)
        if region.kind == KIND_FORM:
            info = sheet.content(row, col)
            if info is not None and _is_label_cell(info):
                return CellContext(role=ROLE_LABEL, **base)
            return CellContext(role=ROLE_VALUE, label=self._form_label(region, row, col), **base)
        if row in region.header_rows or col in region.header_cols:
            return CellContext(role=ROLE_HEADER, **base)
        if row < (region.header_rows[0] if region.header_rows else region.min_row):
            return CellContext(role=ROLE_OTHER, **base)
        column_header = tuple(
            dict.fromkeys(
                a for a in (sheet.header_anchor(r, col) for r in region.header_rows) if a is not None
            )
        )
        row_header = None
        for c in region.header_cols:
            row_header = sheet.header_anchor(row, c)
        row_title = None
        if region.kind == KIND_TABLE:
            for c in range(region.min_col, col):
                info = sheet.content(row, c)
                if info is not None and info.kind == "text":
                    row_title = (row, c)
                    break
        column_top = None
        start = region.header_rows[0] if region.header_rows else region.min_row
        for r in range(start, row):
            info = sheet.content(r, col)
            if info is not None and info.kind == "text":
                column_top = (r, col)
                break
        return CellContext(
            role=ROLE_DATA,
            column_header=column_header,
            row_header=row_header,
            row_title=row_title,
            column_top=column_top,
            **base,
        )

    def _form_label(self, region: SheetRegion, row: int, col: int) -> Coord | None:
        sheet = self.sheet
        for c in range(col - 1, region.min_col - 1, -1):
            info = sheet.content(row, c)
            if info is not None:
                return (row, c) if _is_label_cell(info) else None
        for r in range(row - 1, region.min_row - 1, -1):
            info = sheet.content(r, col)
            if info is not None:
                return (r, col) if _is_label_cell(info) else None
        return None

    def ordered_cells(self, region_index: int) -> list[Coord]:
        """表格区里有内容的格子，按建议的先后：表名先；折栏的按栏从上到下；其余按行。"""
        region = self.regions[region_index]
        sheet = self.sheet
        out: list[Coord] = []
        if region.title_cell is not None:
            out.append(region.title_cell)
        r1, c1, r2, c2 = region.box
        if region.bands:
            bands = list(region.bands)
            covered = {c for a, b in bands for c in range(a, b + 1)}
            for a, b in bands:
                for r in range(r1, r2 + 1):
                    for c in range(a, b + 1):
                        if sheet.content(r, c) is not None and (r, c) != region.title_cell:
                            out.append((r, c))
            for r in range(r1, r2 + 1):
                for c in range(c1, c2 + 1):
                    if c not in covered and sheet.content(r, c) is not None and (r, c) != region.title_cell:
                        out.append((r, c))
            return out
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                if sheet.content(r, c) is not None and (r, c) != region.title_cell:
                    out.append((r, c))
        return out

    def summary(self) -> dict:
        """过程记录用：切出几个表格区，各是什么种类，各档把握各几个。不含任何文字。"""
        return {
            "regions": len(self.regions),
            "flattened": self.flattened,
            "kinds": dict(Counter(r.kind for r in self.regions)),
            "confidence": dict(Counter(r.confidence for r in self.regions)),
        }


def detect_regions(grid: SheetGrid) -> SheetLayout:
    """把一个工作表切成表格区。"""
    sheet = _Sheet(grid)
    pieces: list[_Piece] = []
    taken: set[Coord] = set()

    # 第 1 步：明确的先定
    for table in grid.tables:
        pieces.append(_Piece(table.box, source=SOURCE_TABLE, header_count=table.header_rows))
    if grid.autofilter is not None and not any(_overlap(grid.autofilter, t.box) for t in grid.tables):
        pieces.append(_Piece(grid.autofilter, source=SOURCE_AUTOFILTER, header_count=1))
    for p in pieces:
        taken.update(xy for xy in sheet.occupied if _in_box(xy, p.box))

    # 第 2、3 步：连成片，片里再切
    free = sheet.occupied - taken
    splitter = _Splitter(sheet, free)
    comps = _components(_rows_map(free)) if free else []
    if len(comps) > MAX_REGIONS:
        # 排版用的版面（套打的单据之类）：不再细切，整个工作表按零散处理
        pieces.extend(_Piece(comp) for comp in comps)
    else:
        for comp in comps:
            pieces.extend(splitter.split(comp))
    for p in pieces:
        if p.split:
            p.reasons.append("split")

    # 第 4 步
    if len(pieces) <= MAX_REGIONS:
        pieces = _attach_titles_and_notes(sheet, pieces)
        pieces = _join_pieces(sheet, pieces)
    for p in pieces:
        if p.joined:
            p.reasons.append("joined")

    flattened = len(pieces) > MAX_REGIONS
    regions: list[SheetRegion] = []
    for idx, p in enumerate(pieces):
        if flattened:
            a = _Analysis(KIND_SCATTERED, LOW, title_cell=p.title_cell, reasons=["too_many_regions"])
        else:
            a = _analyze(sheet, p)
        regions.append(
            SheetRegion(
                index=idx,
                box=p.box,
                kind=a.kind,
                confidence=a.confidence,
                source=p.source,
                header_rows=a.header_rows,
                header_cols=a.header_cols,
                title_cell=a.title_cell,
                bands=a.bands,
                split=p.split,
                joined=p.joined,
                attached_to=p.attached_to if p.is_note else None,
                reasons=tuple(dict.fromkeys(a.reasons)),
            )
        )

    cell_region: dict[Coord, int] = {}
    for region in regions:
        if region.title_cell is not None:
            cell_region[region.title_cell] = region.index
    for region in sorted(regions, key=lambda reg: reg.source == SOURCE_INFERRED):
        r1, c1, r2, c2 = region.box
        for r in range(r1, r2 + 1):
            for c, _info in sheet.row_cells(r, c1, c2):
                cell_region.setdefault((r, c), region.index)
    return SheetLayout(regions=regions, cell_region=cell_region, sheet=sheet, flattened=flattened)


def log_summary(layout: SheetLayout, sheet_label: str) -> None:
    """过程记录：每个工作表一行，只记数量。``sheet_label`` 用序号，不用表名。"""
    s = layout.summary()
    logger.info(
        "切表 %s：%d 个表格区，种类 %s，把握 %s%s",
        sheet_label,
        s["regions"],
        s["kinds"],
        s["confidence"],
        "（超过上限，整表按零散）" if s["flattened"] else "",
    )


# ---------------------------------------------------------------------------
# 从 xlsx 读
# ---------------------------------------------------------------------------

_NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_NS_PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"


def _parse_ref(ref: str) -> Box | None:
    from openpyxl.utils.cell import range_boundaries

    try:
        min_col, min_row, max_col, max_row = range_boundaries(ref.replace("$", ""))
    except (ValueError, TypeError) as exc:
        logger.debug(f"切表：范围写法认不出 {ref!r}：{exc!r}")
        return None
    if None in (min_col, min_row, max_col, max_row):
        return None
    return (int(min_row), int(min_col), int(max_row), int(max_col))  # type: ignore[arg-type]


def _resolve_target(base: str, target: str) -> str:
    if target.startswith("/"):
        return target.lstrip("/")
    parts: list[str] = []
    for part in (PurePosixPath(base).parent / target).parts:
        if part == "..":
            if parts:
                parts.pop()
        elif part != ".":
            parts.append(part)
    return "/".join(parts)


def _rels(archive: zipfile.ZipFile, part: str) -> dict[str, str]:
    p = PurePosixPath(part)
    rels_name = str(p.parent / "_rels" / (p.name + ".rels"))
    try:
        data = archive.read(rels_name)
    except KeyError:
        return {}
    root = etree.fromstring(data, parser=etree.XMLParser(resolve_entities=False, huge_tree=True))
    out = {}
    for rel in root.iter(f"{{{_NS_PKG_REL}}}Relationship"):
        if rel.get("TargetMode") == "External":
            continue
        out[rel.get("Id", "")] = _resolve_target(part, rel.get("Target", ""))
    return out


def _print_titles(text: str) -> tuple[tuple[int, int] | None, tuple[int, int] | None]:
    rows = cols = None
    for piece in text.split(","):
        ref = piece.split("!")[-1].replace("$", "").strip()
        if ":" not in ref:
            continue
        a, b = ref.split(":", 1)
        if a.isdigit() and b.isdigit():
            rows = (int(a), int(b))
        elif a.isalpha() and b.isalpha():
            from openpyxl.utils.cell import column_index_from_string

            try:
                cols = (column_index_from_string(a.upper()), column_index_from_string(b.upper()))
            except ValueError as exc:
                logger.debug(f"切表：打印标题列认不出 {ref!r}：{exc!r}")
    return rows, cols


def read_sheet_meta(path: str | Path, *, sheets_wanted: set[str] | None = None) -> dict[str, SheetGrid]:
    """只读合并范围、冻结线、筛选范围、定义过的表格、打印标题行（只读方式读不到的那几项）。
    ``sheets_wanted``：只读这几个工作表，不给就全读。

    读不到（文件坏了一部分）就当没有，返回空的或部分结果，切表走推断。"""
    out: dict[str, SheetGrid] = {}
    parser = etree.XMLParser(resolve_entities=False, huge_tree=True)
    try:
        archive = zipfile.ZipFile(str(path))
    except (OSError, zipfile.BadZipFile) as exc:
        logger.debug(f"切表：打不开工作簿包 {exc!r}")
        return out
    with archive:
        try:
            wb_root = etree.fromstring(archive.read("xl/workbook.xml"), parser=parser)
        except (KeyError, etree.XMLSyntaxError) as exc:
            logger.debug(f"切表：读不了 workbook.xml {exc!r}")
            return out
        wb_rels = _rels(archive, "xl/workbook.xml")
        sheets: list[tuple[str, str]] = []
        for el in wb_root.iter(f"{{{_NS_MAIN}}}sheet"):
            target = wb_rels.get(el.get(f"{{{_NS_REL}}}id", ""))
            if target:
                sheets.append((el.get("name", ""), target))
        titles: dict[int, str] = {}
        for dn in wb_root.iter(f"{{{_NS_MAIN}}}definedName"):
            if dn.get("name") == "_xlnm.Print_Titles" and dn.get("localSheetId") is not None:
                try:
                    titles[int(dn.get("localSheetId", ""))] = dn.text or ""
                except ValueError as exc:
                    logger.debug(f"切表：打印标题的工作表序号认不出 {exc!r}")
        for idx, (name, part) in enumerate(sheets):
            if sheets_wanted is not None and name not in sheets_wanted:
                continue
            grid = SheetGrid()
            out[name] = grid
            if idx in titles:
                grid.print_title_rows, grid.print_title_cols = _print_titles(titles[idx])
            try:
                _read_one_sheet_meta(archive, part, grid, parser)
            except (KeyError, etree.XMLSyntaxError, ValueError) as exc:
                logger.debug(f"切表：第 {idx + 1} 个工作表的结构信息读取中断 {exc!r}")
    return out


def _read_one_sheet_meta(archive: zipfile.ZipFile, part: str, grid: SheetGrid, parser) -> None:
    rels = _rels(archive, part)
    table_ids: list[str] = []
    with archive.open(part) as stream:
        for _event, el in etree.iterparse(stream, events=("end",), resolve_entities=False, huge_tree=True):
            tag = etree.QName(el).localname
            if tag == "row":
                el.clear()
                continue
            if tag == "pane":
                if el.get("state") in ("frozen", "frozenSplit"):
                    try:
                        grid.freeze_rows = int(float(el.get("ySplit", "0")))
                        grid.freeze_cols = int(float(el.get("xSplit", "0")))
                    except ValueError as exc:
                        logger.debug(f"切表：冻结线认不出 {exc!r}")
            elif tag == "mergeCell":
                box = _parse_ref(el.get("ref", ""))
                if box is not None:
                    grid.merges.append(box)
            elif tag == "autoFilter":
                parent = el.getparent()
                if parent is not None and etree.QName(parent).localname == "worksheet":
                    grid.autofilter = _parse_ref(el.get("ref", ""))
            elif tag == "tablePart":
                table_ids.append(el.get(f"{{{_NS_REL}}}id", ""))
    for rid in table_ids:
        target = rels.get(rid)
        if not target:
            continue
        try:
            root = etree.fromstring(archive.read(target), parser=parser)
        except (KeyError, etree.XMLSyntaxError) as exc:
            logger.debug(f"切表：读不了表格定义 {exc!r}")
            continue
        box = _parse_ref(root.get("ref", ""))
        if box is None:
            continue
        try:
            header_rows = int(root.get("headerRowCount", "1"))
        except ValueError:
            header_rows = 1
        grid.tables.append(ExplicitTable(box, header_rows=max(0, header_rows)))


def _fill_key(fill) -> str | None:
    if fill is None or getattr(fill, "fill_type", None) in (None, "none"):
        return None
    color = getattr(fill, "fgColor", None)
    if color is None:
        return "fill"
    rgb = getattr(color, "rgb", None)
    if isinstance(rgb, str):
        return rgb
    theme = getattr(color, "theme", None)
    if theme is not None:
        return f"theme{theme}:{getattr(color, 'tint', 0)}"
    return "fill"


def cell_info_from_openpyxl(cell) -> CellInfo | None:
    """openpyxl（含只读方式）的一格 → CellInfo；完全空白、没有边框的返回 None。"""
    value = getattr(cell, "value", None)
    if isinstance(value, str):
        kind = "text" if value.strip() else "empty"
    elif isinstance(value, bool):
        kind = "bool"
    elif isinstance(value, (datetime, date, time)):
        kind = "date"
    elif isinstance(value, (int, float)):
        kind = "date" if getattr(cell, "is_date", False) else "number"
    elif value is None:
        kind = "empty"
    else:
        kind = "text"
    if not getattr(cell, "has_style", False):
        if kind == "empty":
            return None
        return CellInfo(kind, value.strip() if isinstance(value, str) else "")
    try:
        font = cell.font
        border = cell.border
        bold = bool(getattr(font, "b", False))
        fill = _fill_key(cell.fill)
        sides = {
            side: getattr(getattr(border, side, None), "style", None)
            for side in ("left", "right", "top", "bottom")
        }
    except (AttributeError, IndexError, KeyError) as exc:
        logger.debug(f"切表：读不了格子样式 {exc!r}")
        bold, fill, sides = False, None, {}
    if kind == "empty" and not any(sides.values()):
        return None
    return CellInfo(
        kind,
        value.strip() if isinstance(value, str) else "",
        bold=bold if kind != "empty" else False,
        fill=fill if kind != "empty" else None,
        border_left=sides.get("left"),
        border_right=sides.get("right"),
        border_top=sides.get("top"),
        border_bottom=sides.get("bottom"),
    )


def read_workbook_grids(path: str | Path, *, sheets: set[str] | None = None) -> list[tuple[str, SheetGrid]]:
    """读一个 xlsx 的全部工作表：格子用只读方式，结构信息从工作表 XML 里只读那几个节点。

    ``sheets``：只读这几个工作表（复核表位置只看有复核项的表）；不给就全读。"""
    from core.openpyxl_compat import load_workbook

    meta = read_sheet_meta(path, sheets_wanted=sheets)
    out: list[tuple[str, SheetGrid]] = []
    wb = load_workbook(str(path), read_only=True, data_only=True)
    try:
        for ws in wb.worksheets:
            if sheets is not None and ws.title not in sheets:
                continue
            grid = meta.get(ws.title) or SheetGrid()
            cells: dict[Coord, CellInfo] = {}
            for row in ws.iter_rows():
                for cell in row:
                    r = getattr(cell, "row", None)
                    c = getattr(cell, "column", None)
                    if r is None or c is None:
                        continue
                    info = cell_info_from_openpyxl(cell)
                    if info is not None:
                        cells[(r, c)] = info
            grid.cells = cells
            out.append((ws.title, grid))
    finally:
        wb.close()
    return out


def detect_workbook_regions(path: str | Path) -> list[tuple[str, SheetLayout]]:
    """读一个 xlsx 并逐个工作表切表，每个工作表记一行过程记录。"""
    out = []
    for n, (name, grid) in enumerate(read_workbook_grids(path), start=1):
        layout = detect_regions(grid)
        log_summary(layout, f"第 {n} 个工作表")
        out.append((name, layout))
    return out
