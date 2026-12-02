"""切表模块（细则 4.5，工作包 2s）。假表全是程序拼的，不用任何真实数据，不调模型。"""
from __future__ import annotations

import json
import random
from datetime import datetime

import pytest

from core.sheet_regions import (
    HIGH,
    KIND_CROSSTAB,
    KIND_FORM,
    KIND_SCATTERED,
    KIND_TABLE,
    KIND_TRANSPOSED,
    LOW,
    MAX_REGIONS,
    MEDIUM,
    ROLE_DATA,
    ROLE_HEADER,
    ROLE_TITLE,
    ROLE_VALUE,
    CellInfo,
    SheetGrid,
    detect_regions,
    detect_workbook_regions,
    read_workbook_grids,
    weighted_length,
)
from tests.sheet_region_fakes import LAYOUTS, Score, evaluate

H = {"bold": True, "fill": "FFD9E1F2"}


def _t(text, **kw):
    return CellInfo("text", text, **kw)


def _n(v="1", **kw):
    return CellInfo("number", v, **kw)


def fig11_grid() -> SheetGrid:
    """细则图 11：值班表、参数表、表单、注和落款挤在一个工作表里。"""
    g = SheetGrid()
    c = g.cells
    c[(1, 1)] = _t("值班表", bold=True)
    g.merges.append((1, 1, 1, 4))
    for col, h in enumerate(["日期", "姓名", "班次", "备注"], start=1):
        c[(2, col)] = _t(h, **H)
    names = ["高峰", "白雪", "石磊"]
    for i in range(6):
        r = 3 + i
        c[(r, 1)] = CellInfo("date", f"2026-12-0{i + 1}")
        c[(r, 2)] = _t(names[i % 3])
        c[(r, 3)] = _t("白班" if i % 2 == 0 else "夜班")
        if i in (1, 5):
            c[(r, 4)] = _t("代班")
    for col, h in enumerate(["参数", "数值", "单位"], start=6):
        c[(1, col)] = _t(h, **H)
    for i, (p, v, u) in enumerate([("张力", "350", "N"), ("转速", "1200", "r/min"), ("行程", "80", "mm")]):
        c[(2 + i, 6)] = _t(p)
        c[(2 + i, 7)] = _n(v)
        c[(2 + i, 8)] = _t(u)
    label = {"fill": "FFFCE4D6"}
    c[(6, 6)] = _t("负责人", **label)
    c[(6, 7)] = _t("王工")
    c[(6, 8)] = _t("电话", **label)
    c[(6, 9)] = _n("8021")
    c[(7, 6)] = _t("班组", **label)
    c[(7, 7)] = _t("二班")
    c[(7, 8)] = _t("日期", **label)
    c[(7, 9)] = CellInfo("date", "2026-12-02")
    c[(10, 1)] = _t("注：夜班 20:00 交接")
    c[(11, 2)] = _t("制表")
    c[(11, 4)] = _t("审核")
    return g


def test_fig11_each_table_gets_its_own_header():
    layout = detect_regions(fig11_grid())
    duty = layout.region_at(3, 2)
    params = layout.region_at(2, 6)
    form = layout.region_at(6, 7)
    assert duty is not None and params is not None and form is not None
    assert len({duty.index, params.index, form.index}) == 3
    assert duty.kind == KIND_TABLE and duty.confidence == HIGH
    assert duty.header_rows == (2,) and duty.title_cell == (1, 1)
    assert params.kind == KIND_TABLE and params.confidence == HIGH
    assert form.kind == KIND_FORM and form.confidence == MEDIUM

    # 表 2 的「张力」在「参数」列下，不会被安上表 1 的「姓名」
    ctx = layout.context_for(2, 6)
    assert ctx.role == ROLE_DATA and ctx.column_header == ((1, 6),)
    # 表 1 的「高峰」在「姓名」列下
    ctx = layout.context_for(3, 2)
    assert ctx.column_header == ((2, 2),) and ctx.confidence == HIGH
    # 表单的内容格带左边紧挨的标签
    ctx = layout.context_for(6, 9)
    assert ctx.role == ROLE_VALUE and ctx.label == (6, 8)
    assert layout.context_for(1, 1).role == ROLE_TITLE
    # 注和落款是零散，不带表格信息
    note = layout.region_at(10, 1)
    assert note is not None and note.kind == KIND_SCATTERED and note.confidence == LOW
    assert note.attached_to == duty.index
    assert layout.context_for(11, 2).confidence == LOW


def test_row_wise_blank_scan_would_fail_but_components_split():
    """第 5 行右边空、左边不空：整行找空行切不开，连片切得开（图 11 的说明）。"""
    layout = detect_regions(fig11_grid())
    assert layout.region_at(4, 6) != layout.region_at(6, 6)


def test_acceptance_numbers_on_fake_sheets():
    """细则 4.5 验收第 2 条：标「高」的格子表头认对 ≥ 99%，错的表头还标「高」≤ 0.5%。"""
    assert len(LAYOUTS) >= 40
    total = Score()
    for n, make in enumerate(LAYOUTS):
        for k in range(8):
            sheet = make(random.Random(4242 + n * 100 + k))
            total.add(evaluate(sheet, detect_regions(sheet.grid)))
    assert total.high > 0.5 * total.cells, "「高」不能收紧到几乎没有"
    assert total.high_accuracy >= 0.99, total.examples[:5]
    assert total.wrong_high_rate <= 0.005, total.examples[:5]


def test_side_by_side_tables_are_separate():
    g = SheetGrid()
    for col, h in enumerate(["名称", "数量"], start=1):
        g.cells[(1, col)] = _t(h, **H)
    for col, h in enumerate(["Item", "Qty", "Unit"], start=4):
        g.cells[(1, col)] = _t(h, **H)
    for r in range(2, 7):
        g.cells[(r, 1)] = _t("阀门")
        g.cells[(r, 2)] = _n()
    for r in range(2, 5):
        g.cells[(r, 4)] = _t("Pump")
        g.cells[(r, 5)] = _n()
        g.cells[(r, 6)] = _t("pcs")
    layout = detect_regions(g)
    assert len(layout.regions) == 2
    assert all(r.confidence == HIGH for r in layout.regions)
    assert layout.context_for(3, 5).column_header == ((1, 5),)


def test_same_height_tables_one_column_apart_join_but_lose_high():
    """细则 4.5 第 4 步：行范围相同、只隔 1 列、表头同一行同样式，当成同一张表（中间夹了空列）。

    两张真的不同的表也会被并起来，但表头是按列取的，各列的表头不会安错；只是把握降到「中」。"""
    g = SheetGrid()
    for col, h in enumerate(["名称", "数量", "", "Item", "Qty"], start=1):
        if h:
            g.cells[(1, col)] = _t(h, **H)
    for r in range(2, 7):
        g.cells[(r, 1)] = _t("阀门")
        g.cells[(r, 2)] = _n()
        g.cells[(r, 4)] = _t("Pump")
        g.cells[(r, 5)] = _n()
    layout = detect_regions(g)
    assert len(layout.regions) == 1
    region = layout.regions[0]
    assert region.joined and region.confidence == MEDIUM
    assert layout.context_for(3, 5).column_header == ((1, 5),)


def test_stacked_touching_tables_split_and_drop_to_medium():
    g = SheetGrid()
    for block, top in ((("名称", "数量", "单价"), 1), (("型号", "重量", "长度"), 6)):
        for col, h in enumerate(block, start=1):
            g.cells[(top, col)] = _t(h, **H)
        for r in range(top + 1, top + 5):
            g.cells[(r, 1)] = _t("钢管")
            g.cells[(r, 2)] = _n()
            g.cells[(r, 3)] = _n()
    layout = detect_regions(g)
    lower = layout.region_at(8, 2)
    upper = layout.region_at(3, 2)
    assert lower is not None and upper is not None and lower.index != upper.index
    assert lower.split and lower.confidence == MEDIUM
    assert layout.context_for(8, 2).column_header == ((6, 2),)


def test_folded_list_keeps_one_header_and_orders_by_band():
    g = SheetGrid()
    for band in (0, 3):
        for k, h in enumerate(["序号", "姓名", "工号"]):
            g.cells[(1, 1 + band + k)] = _t(h, **H)
    for i in range(6):
        for band, base in ((0, 0), (3, 6)):
            g.cells[(2 + i, 1 + band)] = _n(str(base + i + 1))
            g.cells[(2 + i, 2 + band)] = _t("张伟")
            g.cells[(2 + i, 3 + band)] = _t(f"A{base + i:03d}")
    layout = detect_regions(g)
    assert len(layout.regions) == 1
    region = layout.regions[0]
    assert region.bands == ((1, 3), (4, 6))
    assert region.confidence == MEDIUM
    order = layout.ordered_cells(0)
    # 第一栏从上到下读完，才轮到第二栏
    assert order.index((7, 3)) < order.index((2, 4))


def test_transposed_and_crosstab():
    g = SheetGrid()
    for i, h in enumerate(["功率", "电压", "频率", "重量"]):
        g.cells[(1 + i, 1)] = _t(h, **H)
        for k in range(3):
            g.cells[(1 + i, 2 + k)] = _n()
    layout = detect_regions(g)
    region = layout.regions[0]
    assert region.kind == KIND_TRANSPOSED and region.header_cols == (1,)
    assert layout.context_for(2, 3).row_header == (2, 1)

    g = SheetGrid()
    g.cells[(1, 1)] = _t("项目", **H)
    for k, m in enumerate(["一月", "二月", "三月"]):
        g.cells[(1, 2 + k)] = _t(m, **H)
    for i, name in enumerate(["土建", "安装", "调试", "其他"]):
        g.cells[(2 + i, 1)] = _t(name, **H)
        for k in range(3):
            g.cells[(2 + i, 2 + k)] = _n()
    layout = detect_regions(g)
    region = layout.regions[0]
    assert region.kind == KIND_CROSSTAB and region.confidence == HIGH
    ctx = layout.context_for(3, 3)
    assert ctx.column_header == ((1, 3),) and ctx.row_header == (3, 1)


def test_unstyled_all_text_table_is_low_not_guessed():
    g = SheetGrid()
    for r in range(1, 6):
        for c in range(1, 4):
            g.cells[(r, c)] = _t("文字")
    layout = detect_regions(g)
    assert layout.regions[0].confidence == LOW
    assert layout.context_for(3, 2).column_header == ()


def test_multilevel_header_paths():
    g = SheetGrid()
    g.cells[(1, 1)] = _t("序号", **H)
    g.merges.append((1, 1, 2, 1))
    g.cells[(1, 2)] = _t("验收", **H)
    g.merges.append((1, 2, 1, 3))
    g.cells[(2, 2)] = _t("结果", **H)
    g.cells[(2, 3)] = _t("备注", **H)
    for r in range(3, 8):
        g.cells[(r, 1)] = _n()
        g.cells[(r, 2)] = _t("合格")
        g.cells[(r, 3)] = _t("无")
    layout = detect_regions(g)
    region = layout.regions[0]
    assert region.header_rows == (1, 2) and region.confidence == HIGH
    assert layout.context_for(4, 3).column_header == ((1, 2), (2, 3))
    assert layout.context_for(4, 1).column_header == ((1, 1),)


def test_too_many_regions_flatten_to_scattered():
    g = SheetGrid()
    rng = random.Random(1)
    for k in range(MAX_REGIONS + 50):
        g.cells[(k * 2 + 1, rng.randint(0, 20) * 2 + 1)] = _t("x")
    layout = detect_regions(g)
    assert layout.flattened
    assert {r.kind for r in layout.regions} == {KIND_SCATTERED}
    assert {r.confidence for r in layout.regions} == {LOW}


def test_summary_has_counts_only():
    layout = detect_regions(fig11_grid())
    text = json.dumps(layout.summary(), ensure_ascii=False)
    for secret in ("值班表", "高峰", "张力", "王工", "夜班"):
        assert secret not in text
    assert layout.summary()["regions"] == len(layout.regions)


def test_empty_sheet():
    layout = detect_regions(SheetGrid())
    assert layout.regions == []
    assert layout.context_for(1, 1).confidence == LOW


def test_weighted_length():
    assert weighted_length("设备清单") == 4
    assert weighted_length("abc") == 1
    assert weighted_length("") == 0


def test_large_sheet_is_linear_enough():
    g = SheetGrid()
    for c, h in enumerate(["编号", "名称", "数量", "日期", "备注"], start=1):
        g.cells[(1, c)] = _t(h, **H)
    for r in range(2, 20002):
        g.cells[(r, 1)] = _n(str(r))
        g.cells[(r, 2)] = _t("阀门")
        g.cells[(r, 3)] = _n()
        g.cells[(r, 4)] = CellInfo("date", "2026-01-01")
        g.cells[(r, 5)] = _t("无")
    layout = detect_regions(g)
    assert len(layout.regions) == 1 and layout.regions[0].confidence == HIGH


# ---- 从真的 xlsx 读：只读方式读格子，结构信息从 XML 里读 ----


@pytest.fixture
def workbook_path(tmp_path):
    from openpyxl import Workbook
    from openpyxl.styles import Border, Font, PatternFill, Side
    from openpyxl.worksheet.table import Table

    wb = Workbook()
    ws = wb.active
    ws.title = "设备"
    bold = Font(bold=True)
    fill = PatternFill("solid", fgColor="FFD9E1F2")
    ws["A1"] = "设备清单"
    ws.merge_cells("A1:C1")
    for col, h in enumerate(["名称", "数量", "到货"], start=1):
        cell = ws.cell(row=2, column=col, value=h)
        cell.font = bold
        cell.fill = fill
    for r in range(3, 8):
        ws.cell(row=r, column=1, value="离心泵")
        ws.cell(row=r, column=2, value=r * 3)
        ws.cell(row=r, column=3, value=datetime(2026, 12, r))
    ws.freeze_panes = "A3"
    ws.print_title_rows = "2:2"
    # 右边一张定义过的「表格」，没有样式
    for col, h in enumerate(["Item", "Qty"], start=5):
        ws.cell(row=2, column=col, value=h)
    for r in range(3, 6):
        ws.cell(row=r, column=5, value="Bolt")
        ws.cell(row=r, column=6, value=r)
    ws.add_table(Table(displayName="Parts", ref="E2:F5"))
    ws.cell(row=10, column=1, value="注：数量以实测为准")
    ws.cell(row=10, column=1).border = Border(left=Side(style="thin"))

    ws2 = wb.create_sheet("筛选")
    for col, h in enumerate(["编号", "状态"], start=1):
        ws2.cell(row=1, column=col, value=h)
    for r in range(2, 6):
        ws2.cell(row=r, column=1, value=f"P-{r}")
        ws2.cell(row=r, column=2, value="正常")
    ws2.auto_filter.ref = "A1:B5"
    ws2["D1"] = "边框"
    ws2["D1"].border = Border(left=Side(style="double"))
    path = tmp_path / "样表.xlsx"
    wb.save(path)
    return path


def test_read_workbook_grids(workbook_path):
    grids = dict(read_workbook_grids(workbook_path))
    g = grids["设备"]
    assert (1, 1, 1, 3) in g.merges
    assert g.freeze_rows == 2
    assert g.print_title_rows == (2, 2)
    assert len(g.tables) == 1 and g.tables[0].box == (2, 5, 5, 6)
    assert g.cells[(2, 1)].bold and g.cells[(2, 1)].fill == "FFD9E1F2"
    assert g.cells[(3, 2)].kind == "number"
    assert g.cells[(3, 3)].kind == "date"
    assert g.cells[(10, 1)].border_left == "thin"
    g2 = grids["筛选"]
    assert g2.autofilter == (1, 1, 5, 2)
    assert g2.cells[(1, 4)].border_left == "double"


def test_detect_workbook_regions(workbook_path):
    layouts = dict(detect_workbook_regions(workbook_path))
    lay = layouts["设备"]
    equip = lay.region_at(4, 1)
    parts = lay.region_at(4, 5)
    assert equip is not None and parts is not None and equip.index != parts.index
    assert equip.header_rows == (2,) and equip.title_cell == (1, 1) and equip.confidence == HIGH
    assert parts.source == "defined_table" and parts.confidence == HIGH
    assert lay.context_for(4, 6).column_header == ((2, 6),)
    assert lay.context_for(2, 1).role == ROLE_HEADER
    lay2 = layouts["筛选"]
    region = lay2.region_at(3, 2)
    assert region is not None and region.source == "autofilter" and region.confidence == HIGH


def test_broken_package_falls_back(tmp_path):
    from core.sheet_regions import read_sheet_meta

    bad = tmp_path / "坏.xlsx"
    bad.write_bytes(b"not a zip")
    assert read_sheet_meta(bad) == {}
