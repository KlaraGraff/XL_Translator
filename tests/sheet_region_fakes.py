"""切表验收用的假表（细则 4.5 验收第 1 条）。

按参数拼出假的工作表，哪片是哪张表、每格的表头是哪几格都是已知的。不调模型，
不用任何真实数据。``LAYOUTS`` 里每种版式是一个函数，给一个随机数发生器，还回
``FakeSheet``（工作表 + 标准答案）。``evaluate`` 量细则要的三个数。
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from core.sheet_regions import (
    HIGH,
    LOW,
    ROLE_DATA,
    ROLE_HEADER,
    ROLE_LABEL,
    ROLE_OTHER,
    ROLE_TEXT,
    ROLE_TITLE,
    ROLE_VALUE,
    CellInfo,
    ExplicitTable,
    SheetGrid,
    SheetLayout,
)

Coord = tuple[int, int]

HEADER_STYLE = (True, "FFD9E1F2")
FILLS = ["FFD9E1F2", "FFFCE4D6", "FFE2EFDA", "FFFFF2CC", "FFDDEBF7"]

ZH_HEADERS = [
    "序号", "名称", "规格", "型号", "数量", "单位", "单价", "金额", "日期", "备注", "状态", "负责人",
    "部门", "地点", "编号", "类别", "供应商", "品牌", "材质", "重量", "长度", "检验结果", "到货日期",
    "合同号", "姓名", "班次", "工号", "电话", "参数", "数值", "频率", "压力", "温度", "功率",
]
EN_HEADERS = [
    "No.", "Item", "Description", "Qty", "Unit", "Price", "Amount", "Date", "Remarks", "Status",
    "Owner", "Dept", "Location", "Code", "Category", "Vendor", "Brand", "Material", "Weight",
    "Length", "Result", "Due", "Contract", "Name", "Shift",
]
ZH_WORDS = ["离心泵", "换热器", "阀门", "电缆", "钢管", "法兰", "螺栓", "变压器", "开关柜", "水泵", "风机", "仪表"]
ZH_NAMES = ["张伟", "王芳", "李娜", "刘洋", "陈静", "杨磊", "赵敏", "黄强", "周杰", "吴霞"]
STATUS = ["正常", "待检", "合格", "不合格", "已到货", "在途", "停用", "Open", "Closed"]
REMARKS = [
    "需要在安装前复核尺寸并提交监理确认",
    "供应商已确认交期，请跟进运输安排",
    "Check the flange rating against the design pressure before installation",
    "现场条件变化，待设计院出具变更单后再施工",
    "Spare parts to be delivered with the main equipment",
    "按合同第三条执行，验收合格后支付尾款",
]
PROSE = [
    "本工程施工范围包括主厂房土建、设备基础及室外管网，施工单位应在开工前提交施工组织设计并经监理审批后方可实施。",
    "All materials delivered to site shall be inspected by the QA/QC team and recorded in the material receiving log before use.",
    "如遇设计变更，施工单位应在收到变更通知后三个工作日内提交费用和工期影响分析，逾期视为无影响。",
    "The contractor shall keep the work area clean and dispose of construction waste according to local regulations at all times.",
]
NOTES = ["注：以上数量以现场实测为准", "注：单价含税", "备注：本表一式三份", "Note: all dimensions in mm", "* 以最终结算为准"]
SIGNS = ["制表", "审核", "批准", "日期：", "Prepared by", "Checked by"]
TITLES = ["设备清单", "材料汇总表", "值班表", "参数表", "Material List", "Inspection Record", "进度统计", "人员名单"]
LABELS = ["项目名称", "合同编号", "负责人", "电话", "日期", "地点", "班组", "Project", "Client", "Date"]


@dataclass(frozen=True)
class Truth:
    role: str
    column_header: tuple[Coord, ...] = ()
    row_header: Coord | None = None
    table: int = -1


@dataclass
class FakeSheet:
    name: str
    grid: SheetGrid = field(default_factory=SheetGrid)
    truth: dict[Coord, Truth] = field(default_factory=dict)
    next_table: int = 0

    def put(self, r: int, c: int, kind: str, text: str = "", *, bold=False, fill=None, truth: Truth, **borders):
        self.grid.cells[(r, c)] = CellInfo(kind, text, bold=bold, fill=fill, **borders)
        self.truth[(r, c)] = truth

    def border_only(self, r: int, c: int):
        self.grid.cells[(r, c)] = CellInfo("empty", border_left="thin", border_right="thin", border_top="thin", border_bottom="thin")

    def new_table(self) -> int:
        self.next_table += 1
        return self.next_table


# ---------------------------------------------------------------------------
# 积木
# ---------------------------------------------------------------------------

COL_TYPES = ["id", "name", "qty", "date", "remark", "status", "code", "price", "person"]


def _value(rng: random.Random, ctype: str, i: int):
    if ctype == "id":
        return "number", str(i + 1)
    if ctype == "qty":
        return "number", str(rng.randint(1, 500))
    if ctype == "price":
        return "number", f"{rng.uniform(1, 9999):.2f}"
    if ctype == "date":
        return "date", (datetime(2026, 1, 1) + timedelta(days=rng.randint(0, 300))).date().isoformat()
    if ctype == "name":
        return "text", rng.choice(ZH_WORDS)
    if ctype == "person":
        return "text", rng.choice(ZH_NAMES)
    if ctype == "status":
        return "text", rng.choice(STATUS)
    if ctype == "code":
        return "text", f"{rng.choice('PEVKT')}-{rng.randint(100, 999)}"
    return "text", rng.choice(REMARKS)


def _header_words(rng: random.Random, n: int) -> list[str]:
    pool = ZH_HEADERS if rng.random() < 0.6 else EN_HEADERS
    return rng.sample(pool, n)


def _style(rng: random.Random, styled: bool | str) -> tuple[bool, str | None]:
    if not styled:
        return (False, None)
    if styled == "bold":
        return (True, None)
    if styled == "fill":
        return (False, rng.choice(FILLS))
    return (True, rng.choice(FILLS))


def table(
    sh: FakeSheet,
    rng: random.Random,
    r0: int,
    c0: int,
    *,
    ncols: int | None = None,
    nrows: int | None = None,
    styled: bool | str = True,
    header_style: tuple[bool, str | None] | None = None,
    levels: int = 1,
    text_only: bool = False,
    sparse: float = 0.0,
    title: str | None = None,
    title_gap: int = 1,
    title_merged: bool = True,
    zebra: bool = False,
    headers: list[str] | None = None,
    ctypes: list[str] | None = None,
    total_row: bool = False,
    defined: bool = False,
    autofilter: bool = False,
    border_right: str | None = None,
    border_left: str | None = None,
) -> tuple[int, int, int, int]:
    """普通表（表头在上）。返回外框（含表名）。"""
    ncols = ncols or rng.randint(3, 7)
    nrows = nrows or rng.randint(4, 15)
    tid = sh.new_table()
    if ctypes is None:
        if text_only:
            ctypes = [rng.choice(["name", "status", "person", "code"]) for _ in range(ncols)]
        else:
            ctypes = [rng.choice(COL_TYPES) for _ in range(ncols)]
            if not any(t in ("id", "qty", "date", "price") for t in ctypes):
                ctypes[rng.randrange(ncols)] = rng.choice(["qty", "date", "price"])
    headers = headers or _header_words(rng, ncols)
    hs = header_style if header_style is not None else _style(rng, styled)
    top = r0
    box_top = r0
    if title:
        sh.put(r0, c0, "text", title, bold=True, truth=Truth(ROLE_TITLE, table=tid))
        if title_merged and ncols >= 2:
            sh.grid.merges.append((r0, c0, r0, c0 + ncols - 1))
        top = r0 + 1 + title_gap
    brd = {}
    list(range(top, top + levels))
    # 多级表头：上一层把几列合成一组，没分组的列竖着合并
    anchors: dict[int, list[Coord]] = {c: [] for c in range(c0, c0 + ncols)}
    if levels == 2:
        c = c0
        groups = ["基本信息", "验收", "Cost", "Schedule", "技术参数", "Quantity"]
        while c < c0 + ncols:
            span = rng.choice([1, 2, 3]) if c + 1 < c0 + ncols else 1
            span = min(span, c0 + ncols - c)
            if span == 1:
                sh.put(top, c, "text", headers[c - c0], bold=hs[0], fill=hs[1], truth=Truth(ROLE_HEADER, table=tid))
                sh.grid.merges.append((top, c, top + 1, c))
                anchors[c].append((top, c))
            else:
                sh.put(top, c, "text", rng.choice(groups), bold=hs[0], fill=hs[1], truth=Truth(ROLE_HEADER, table=tid))
                sh.grid.merges.append((top, c, top, c + span - 1))
                for k in range(span):
                    sh.put(top + 1, c + k, "text", headers[c + k - c0], bold=hs[0], fill=hs[1], truth=Truth(ROLE_HEADER, table=tid))
                    anchors[c + k].extend([(top, c), (top + 1, c + k)])
            c += span
    else:
        for c in range(c0, c0 + ncols):
            if c == c0 + ncols - 1 and border_right:
                brd = {"border_right": border_right}
            elif c == c0 and border_left:
                brd = {"border_left": border_left}
            else:
                brd = {}
            sh.put(top, c, "text", headers[c - c0], bold=hs[0], fill=hs[1], truth=Truth(ROLE_HEADER, table=tid), **brd)
            anchors[c].append((top, c))
    data_top = top + levels
    last = data_top + nrows - 1
    for i in range(nrows):
        r = data_top + i
        fill = FILLS[-1] if zebra and i % 2 else None
        for c in range(c0, c0 + ncols):
            ctype = ctypes[c - c0]
            if sparse and rng.random() < sparse and c != c0:
                continue
            if ctype == "remark" and rng.random() < 0.4 and not sparse:
                continue
            kind, text = _value(rng, ctype, i)
            brd = {}
            if c == c0 + ncols - 1 and border_right:
                brd = {"border_right": border_right}
            elif c == c0 and border_left:
                brd = {"border_left": border_left}
            sh.put(r, c, kind, text, fill=fill, truth=Truth(ROLE_DATA, tuple(anchors[c]), table=tid), **brd)
    if total_row:
        r = last + 1
        last = r
        sh.put(r, c0, "text", "合计" if rng.random() < 0.5 else "Total", bold=True, truth=Truth(ROLE_DATA, tuple(anchors[c0]), table=tid))
        for c in range(c0 + 1, c0 + ncols):
            if ctypes[c - c0] in ("qty", "price"):
                sh.put(r, c, "number", str(rng.randint(100, 9999)), bold=True, truth=Truth(ROLE_DATA, tuple(anchors[c]), table=tid))
    box = (top, c0, last, c0 + ncols - 1)
    if defined:
        sh.grid.tables.append(ExplicitTable(box, header_rows=levels))
    if autofilter:
        sh.grid.autofilter = (top, c0, last, c0 + ncols - 1)
    return (box_top, c0, last, c0 + ncols - 1)


def transposed(sh: FakeSheet, rng: random.Random, r0: int, c0: int, *, nattrs=None, nvals=None) -> tuple[int, int, int, int]:
    nattrs = nattrs or rng.randint(3, 8)
    nvals = nvals or rng.randint(2, 5)
    tid = sh.new_table()
    hs = _style(rng, True)
    words = _header_words(rng, nattrs)
    for i in range(nattrs):
        r = r0 + i
        sh.put(r, c0, "text", words[i], bold=hs[0], fill=hs[1], truth=Truth(ROLE_HEADER, table=tid))
        for k in range(nvals):
            kind, text = _value(rng, rng.choice(["qty", "price", "date"]), i)
            sh.put(r, c0 + 1 + k, kind, text, truth=Truth(ROLE_DATA, (), (r, c0), table=tid))
    return (r0, c0, r0 + nattrs - 1, c0 + nvals)


def crosstab(sh: FakeSheet, rng: random.Random, r0: int, c0: int) -> tuple[int, int, int, int]:
    nr = rng.randint(3, 8)
    nc = rng.randint(3, 6)
    tid = sh.new_table()
    hs = _style(rng, True)
    cols = ["一月", "二月", "三月", "四月", "五月", "六月", "Q1", "Q2"]
    sh.put(r0, c0, "text", "项目", bold=hs[0], fill=hs[1], truth=Truth(ROLE_HEADER, table=tid))
    for k in range(nc):
        sh.put(r0, c0 + 1 + k, "text", cols[k], bold=hs[0], fill=hs[1], truth=Truth(ROLE_HEADER, table=tid))
    names = rng.sample(ZH_WORDS, nr)
    for i in range(nr):
        r = r0 + 1 + i
        sh.put(r, c0, "text", names[i], bold=hs[0], fill=hs[1], truth=Truth(ROLE_HEADER, table=tid))
        for k in range(nc):
            sh.put(r, c0 + 1 + k, "number", str(rng.randint(1, 999)), truth=Truth(ROLE_DATA, ((r0, c0 + 1 + k),), (r, c0), table=tid))
    return (r0, c0, r0 + nr, c0 + nc)


def form(sh: FakeSheet, rng: random.Random, r0: int, c0: int, *, pairs=None, nrows=None) -> tuple[int, int, int, int]:
    pairs = pairs or rng.randint(1, 3)
    nrows = nrows or rng.randint(2, 5)
    tid = sh.new_table()
    colon = rng.random() < 0.4
    fill = rng.choice(FILLS)
    for i in range(nrows):
        r = r0 + i
        for p in range(pairs):
            c = c0 + 2 * p
            label = rng.choice(LABELS) + ("：" if colon else "")
            sh.put(r, c, "text", label, fill=None if colon else fill, truth=Truth(ROLE_LABEL, table=tid))
            kind, text = _value(rng, rng.choice(["person", "code", "date", "name"]), i)
            sh.put(r, c + 1, kind, text, truth=Truth(ROLE_VALUE, table=tid))
    return (r0, c0, r0 + nrows - 1, c0 + 2 * pairs - 1)


def prose(sh: FakeSheet, rng: random.Random, r0: int, c0: int, n=None) -> tuple[int, int, int, int]:
    n = n or rng.randint(2, 5)
    tid = sh.new_table()
    for i in range(n):
        sh.put(r0 + i, c0, "text", rng.choice(PROSE), truth=Truth(ROLE_TEXT, table=tid))
    return (r0, c0, r0 + n - 1, c0)


def note(sh: FakeSheet, rng: random.Random, r: int, c: int):
    sh.put(r, c, "text", rng.choice(NOTES), truth=Truth(ROLE_OTHER))


def signatures(sh: FakeSheet, rng: random.Random, r: int, c0: int, width: int):
    picks = rng.sample(SIGNS, 2)
    sh.put(r, c0 + (1 if width > 2 else 0), "text", picks[0], truth=Truth(ROLE_OTHER))
    sh.put(r, c0 + width - 1, "text", picks[1], truth=Truth(ROLE_OTHER))


def folded(sh: FakeSheet, rng: random.Random, r0: int, c0: int, *, bands=2, gap=0, styled=True) -> tuple[int, int, int, int]:
    tid = sh.new_table()
    period = rng.randint(2, 4)
    headers = _header_words(rng, period)
    ctypes = ["id"] + [rng.choice(["name", "qty", "status", "person"]) for _ in range(period - 1)]
    hs = _style(rng, styled)
    nrows = rng.randint(5, 20)
    for b in range(bands):
        cb = c0 + b * (period + gap)
        for k in range(period):
            sh.put(r0, cb + k, "text", headers[k], bold=hs[0], fill=hs[1], truth=Truth(ROLE_HEADER, table=tid))
        rows = nrows if b < bands - 1 else rng.randint(nrows // 2, nrows)
        for i in range(rows):
            for k in range(period):
                kind, text = _value(rng, ctypes[k], i + b * nrows)
                sh.put(r0 + 1 + i, cb + k, kind, text, truth=Truth(ROLE_DATA, ((r0, cb + k),), table=tid))
    return (r0, c0, r0 + nrows, c0 + bands * (period + gap) - gap - 1)


def scattered_template(sh: FakeSheet, rng: random.Random, n: int):
    """套打的单据：一格一格散着。"""
    used = set()
    for _ in range(n):
        r, c = rng.randint(1, 80), rng.randint(1, 40)
        if any((r + dr, c + dc) in used for dr in (-1, 0, 1) for dc in (-1, 0, 1)):
            continue
        used.add((r, c))
        sh.put(r, c, "text", rng.choice(LABELS + SIGNS), truth=Truth(ROLE_OTHER))


# ---------------------------------------------------------------------------
# 版式（细则 4.5 验收：单表；并排；上下叠；一长两短；折栏；夹空行空列；表单；注；横放；交叉；多级表头；稀疏；套打……）
# ---------------------------------------------------------------------------


def _r(rng, a=1, b=3):
    return rng.randint(a, b)


def L_single_styled(rng):
    sh = FakeSheet("单表（有样式）")
    table(sh, rng, _r(rng), _r(rng))
    return sh


def L_single_bold_only(rng):
    sh = FakeSheet("单表（只加粗）")
    table(sh, rng, 1, 1, styled="bold")
    return sh


def L_single_fill_only(rng):
    sh = FakeSheet("单表（只底色）")
    table(sh, rng, 1, 1, styled="fill")
    return sh


def L_single_unstyled(rng):
    sh = FakeSheet("单表（无样式）")
    table(sh, rng, 1, 1, styled=False)
    return sh


def L_single_text_only(rng):
    sh = FakeSheet("单表（全是文字）")
    table(sh, rng, 1, 1, text_only=True)
    return sh


def L_text_only_unstyled(rng):
    sh = FakeSheet("单表（全是文字、无样式）")
    table(sh, rng, 1, 1, text_only=True, styled=False)
    return sh


def L_title_gap(rng):
    sh = FakeSheet("表名隔一行")
    table(sh, rng, 1, 1, title=rng.choice(TITLES), title_gap=1)
    return sh


def L_title_touching(rng):
    sh = FakeSheet("表名紧贴")
    table(sh, rng, 1, 1, title=rng.choice(TITLES), title_gap=0)
    return sh


def L_title_unmerged(rng):
    sh = FakeSheet("表名不合并")
    table(sh, rng, 1, 2, title=rng.choice(TITLES), title_gap=rng.choice([0, 1]), title_merged=False)
    return sh


def L_side_gap(rng):
    sh = FakeSheet("左右并排隔空列")
    b = table(sh, rng, 1, 1)
    table(sh, rng, 1, b[3] + 2)
    return sh


def L_side_gap_offset(rng):
    sh = FakeSheet("左右并排、上下错开")
    b = table(sh, rng, 1, 1)
    table(sh, rng, rng.randint(2, 6), b[3] + 2)
    return sh


def L_side_touch(rng):
    sh = FakeSheet("左右紧挨、样式不同、行数不同")
    s1 = (True, FILLS[0])
    s2 = (False, FILLS[1])
    b = table(sh, rng, 1, 1, nrows=rng.randint(10, 15), header_style=s1)
    table(sh, rng, 1, b[3] + 1, nrows=rng.randint(3, 6), header_style=s2)
    return sh


def L_side_thick_border(rng):
    sh = FakeSheet("左右紧挨、粗线隔开")
    n = rng.randint(5, 12)
    b = table(sh, rng, 1, 1, nrows=n, border_right="medium")
    table(sh, rng, 1, b[3] + 1, nrows=n, border_left="double")
    return sh


def L_stack_gap_diff_width(rng):
    sh = FakeSheet("上下叠、隔空行、宽窄不同")
    b = table(sh, rng, 1, 1, ncols=rng.randint(4, 7))
    table(sh, rng, b[2] + 2, 1, ncols=rng.randint(2, 3))
    return sh


def L_stack_gap_same_width(rng):
    sh = FakeSheet("上下叠、隔空行、同宽")
    n = rng.randint(3, 6)
    b = table(sh, rng, 1, 1, ncols=n)
    table(sh, rng, b[2] + rng.randint(2, 3), 1, ncols=n)
    return sh


def L_stack_titles(rng):
    sh = FakeSheet("上下叠、各带表名")
    b = table(sh, rng, 1, 1, title=rng.choice(TITLES))
    table(sh, rng, b[2] + 2, 1, title=rng.choice(TITLES))
    return sh


def L_stack_touch_styled(rng):
    sh = FakeSheet("上下紧挨、表头有样式")
    hs = (True, FILLS[0])
    b = table(sh, rng, 1, 1, header_style=hs)
    table(sh, rng, b[2] + 1, 1, header_style=hs, ncols=b[3] - b[1] + 1)
    return sh


def L_stack_touch_title_row(rng):
    sh = FakeSheet("上下紧挨、中间横跨的表名")
    n = rng.randint(3, 6)
    b = table(sh, rng, 1, 1, ncols=n)
    table(sh, rng, b[2] + 1, 1, ncols=n, title=rng.choice(TITLES), title_gap=0)
    return sh


def L_stack_touch_unstyled(rng):
    sh = FakeSheet("上下紧挨、表头无样式、同宽")
    n = rng.randint(3, 6)
    b = table(sh, rng, 1, 1, ncols=n, styled=False)
    table(sh, rng, b[2] + 1, 1, ncols=n, styled=False)
    return sh


def L_stack_touch_width_change(rng):
    sh = FakeSheet("上下紧挨、宽窄不同")
    b = table(sh, rng, 1, 1, ncols=rng.randint(2, 3), styled=rng.choice([True, False]))
    table(sh, rng, b[2] + 1, 1, ncols=rng.randint(5, 7), styled=rng.choice([True, False]))
    return sh


def L_long_two_short(rng):
    sh = FakeSheet("一长两短（隔空列）")
    b = table(sh, rng, 1, 1, nrows=rng.randint(14, 22))
    b2 = table(sh, rng, 1, b[3] + 2, nrows=rng.randint(3, 5))
    table(sh, rng, b2[2] + 2, b[3] + 2, nrows=rng.randint(3, 5))
    return sh


def L_long_two_short_touch(rng):
    sh = FakeSheet("一长两短（紧挨）")
    b = table(sh, rng, 1, 1, nrows=rng.randint(14, 22), header_style=(True, FILLS[0]))
    b2 = table(sh, rng, 1, b[3] + 1, nrows=rng.randint(3, 5), header_style=(False, FILLS[2]))
    table(sh, rng, b2[2] + 2, b[3] + 1, nrows=rng.randint(3, 5), header_style=(False, FILLS[2]))
    return sh


def L_fig11(rng):
    """细则图 11 那一张：值班表、参数表、表单、注和落款。"""
    sh = FakeSheet("图 11")
    b = table(sh, rng, 1, 1, ncols=4, nrows=6, title="值班表", title_gap=0,
              headers=["日期", "姓名", "班次", "备注"], ctypes=["date", "person", "status", "remark"])
    t2 = table(sh, rng, 1, 6, ncols=3, nrows=3, headers=["参数", "数值", "单位"], ctypes=["name", "qty", "code"])
    form(sh, rng, t2[2] + 2, 6, pairs=2, nrows=2)
    note(sh, rng, b[2] + 2, 1)
    signatures(sh, rng, b[2] + 3, 1, 4)
    return sh


def L_folded2(rng):
    sh = FakeSheet("清单折两栏")
    folded(sh, rng, 1, 1, bands=2)
    return sh


def L_folded3(rng):
    sh = FakeSheet("清单折三栏")
    folded(sh, rng, 1, 1, bands=3)
    return sh


def L_folded_gap(rng):
    sh = FakeSheet("清单折两栏、隔空列")
    folded(sh, rng, 1, 1, bands=2, gap=1)
    return sh


def L_blank_row_inside(rng):
    sh = FakeSheet("表中间夹空行")
    tid_box = table(sh, rng, 1, 1, nrows=rng.randint(6, 12))
    # 把中间一行挪走：整行往下错一行
    mid = rng.randint(tid_box[0] + 3, tid_box[2] - 1)
    moved = {}
    for (r, c), info in list(sh.grid.cells.items()):
        if r >= mid:
            moved[(r + 1, c)] = (info, sh.truth[(r, c)])
            del sh.grid.cells[(r, c)]
            del sh.truth[(r, c)]
    for xy, (info, t) in moved.items():
        sh.grid.cells[xy] = info
        sh.truth[xy] = t
    return sh


def L_blank_col_inside(rng):
    sh = FakeSheet("表中间夹空列")
    box = table(sh, rng, 1, 1, ncols=rng.randint(4, 6))
    mid = rng.randint(box[1] + 2, box[3])
    moved = {}
    for (r, c), info in list(sh.grid.cells.items()):
        if c >= mid:
            t = sh.truth[(r, c)]
            t2 = Truth(t.role, tuple((a, b + 1) for a, b in t.column_header), t.row_header, t.table)
            moved[(r, c + 1)] = (info, t2)
            del sh.grid.cells[(r, c)]
            del sh.truth[(r, c)]
    for xy, (info, t) in moved.items():
        sh.grid.cells[xy] = info
        sh.truth[xy] = t
    return sh


def L_form_one_pair(rng):
    sh = FakeSheet("表单（一行一对）")
    form(sh, rng, 1, 1, pairs=1, nrows=rng.randint(3, 6))
    return sh


def L_form_multi_pair(rng):
    sh = FakeSheet("表单（一行多对）")
    form(sh, rng, 1, 1, pairs=rng.randint(2, 3))
    return sh


def L_form_then_table(rng):
    sh = FakeSheet("表单在上、表在下")
    f = form(sh, rng, 1, 1, pairs=2, nrows=2)
    table(sh, rng, f[2] + 2, 1)
    return sh


def L_note_below(rng):
    sh = FakeSheet("表下有注")
    b = table(sh, rng, 1, 1)
    note(sh, rng, b[2] + rng.randint(1, 2), 1)
    return sh


def L_note_touching(rng):
    sh = FakeSheet("表下紧贴注")
    b = table(sh, rng, 1, 1)
    note(sh, rng, b[2] + 1, 1)
    return sh


def L_signatures(rng):
    sh = FakeSheet("表下有落款")
    b = table(sh, rng, 1, 1)
    signatures(sh, rng, b[2] + 2, 1, b[3])
    return sh


def L_prose_above(rng):
    sh = FakeSheet("表上有说明")
    p = prose(sh, rng, 1, 1)
    table(sh, rng, p[2] + 2, 1)
    return sh


def L_prose_only(rng):
    sh = FakeSheet("成段的文字")
    prose(sh, rng, 1, 1, n=rng.randint(3, 8))
    return sh


def L_transposed(rng):
    sh = FakeSheet("横放的表")
    transposed(sh, rng, 1, 1)
    return sh


def L_crosstab(rng):
    sh = FakeSheet("交叉表")
    crosstab(sh, rng, 1, 1)
    return sh


def L_multilevel(rng):
    sh = FakeSheet("多级表头带合并格")
    table(sh, rng, 1, 1, levels=2, ncols=rng.randint(4, 7))
    return sh


def L_multilevel_title(rng):
    sh = FakeSheet("多级表头加表名")
    table(sh, rng, 1, 1, levels=2, ncols=rng.randint(4, 7), title=rng.choice(TITLES), title_gap=0)
    return sh


def L_sparse(rng):
    sh = FakeSheet("稀疏的表")
    table(sh, rng, 1, 1, sparse=0.35, nrows=rng.randint(6, 15))
    return sh


def L_template(rng):
    sh = FakeSheet("套打版面")
    scattered_template(sh, rng, rng.randint(40, 120))
    return sh


def L_defined_plus(rng):
    sh = FakeSheet("定义过的表格旁边还有一张")
    b = table(sh, rng, 1, 1, defined=True, styled=rng.choice([True, False]))
    table(sh, rng, 1, b[3] + 2)
    return sh


def L_defined_touching(rng):
    sh = FakeSheet("定义过的表格下面紧贴一张")
    b = table(sh, rng, 1, 1, defined=True)
    table(sh, rng, b[2] + 1, 1, ncols=b[3] - b[1] + 1, header_style=(True, FILLS[3]))
    return sh


def L_autofilter(rng):
    sh = FakeSheet("自动筛选")
    table(sh, rng, 1, 1, autofilter=True, styled=rng.choice([True, False]), text_only=rng.random() < 0.3)
    return sh


def L_frozen(rng):
    sh = FakeSheet("冻结窗格")
    table(sh, rng, 1, 1, styled=rng.choice([True, False]))
    sh.grid.freeze_rows = 1
    return sh


def L_frozen_two_tables(rng):
    sh = FakeSheet("冻结窗格、下面还有一张")
    b = table(sh, rng, 1, 1)
    table(sh, rng, b[2] + 2, 1)
    sh.grid.freeze_rows = 1
    return sh


def L_zebra(rng):
    sh = FakeSheet("斑马纹")
    table(sh, rng, 1, 1, zebra=True, nrows=rng.randint(6, 15))
    return sh


def L_wide(rng):
    sh = FakeSheet("很宽的表")
    table(sh, rng, 1, 1, ncols=rng.randint(15, 25), headers=[f"{w}{k}" for k, w in enumerate(rng.choices(ZH_HEADERS, k=25))])
    return sh


def L_long(rng):
    sh = FakeSheet("很长的表")
    table(sh, rng, 1, 1, nrows=rng.randint(150, 300))
    return sh


def L_total_row(rng):
    sh = FakeSheet("带合计行")
    table(sh, rng, 1, 1, total_row=True, ctypes=["name", "qty", "price", "remark"], ncols=4)
    return sh


def L_grid4(rng):
    sh = FakeSheet("四张表田字排")
    a = table(sh, rng, 1, 1, nrows=rng.randint(3, 8))
    b = table(sh, rng, 1, a[3] + 2, nrows=rng.randint(3, 8))
    top = max(a[2], b[2]) + 2
    table(sh, rng, top, 1)
    table(sh, rng, top, a[3] + 2)
    return sh


def L_section_rows(rng):
    """表里有分组行（「一、土建工程」横跨整行）。"""
    sh = FakeSheet("表里有分组行")
    ncols = rng.randint(4, 6)
    tid = sh.new_table()
    hs = (True, FILLS[0])
    headers = _header_words(rng, ncols)
    for c in range(1, ncols + 1):
        sh.put(1, c, "text", headers[c - 1], bold=hs[0], fill=hs[1], truth=Truth(ROLE_HEADER, table=tid))
    r = 2
    for g in range(rng.randint(2, 3)):
        sh.put(r, 1, "text", ["一、土建工程", "二、安装工程", "三、其他"][g], bold=True, truth=Truth(ROLE_OTHER, table=tid))
        sh.grid.merges.append((r, 1, r, ncols))
        r += 1
        for i in range(rng.randint(2, 5)):
            for c in range(1, ncols + 1):
                kind, text = _value(rng, "name" if c == 1 else "qty", i)
                sh.put(r, c, kind, text, truth=Truth(ROLE_DATA, ((1, c),), table=tid))
            r += 1
    return sh


def L_long_text_table(rng):
    sh = FakeSheet("全是文字、说明列很长")
    table(sh, rng, 1, 1, ctypes=["code", "remark", "remark"], ncols=3, headers=["编号", "问题描述", "处理意见"])
    return sh


def L_blank_template(rng):
    """待填写的空表：只有表头，下面只有边框。"""
    sh = FakeSheet("待填写的空表")
    ncols = rng.randint(3, 6)
    tid = sh.new_table()
    for c, h in enumerate(_header_words(rng, ncols), start=1):
        sh.put(1, c, "text", h, bold=True, fill=FILLS[0], truth=Truth(ROLE_HEADER, table=tid))
    for r in range(2, rng.randint(6, 12)):
        for c in range(1, ncols + 1):
            sh.border_only(r, c)
    return sh


def L_transposed_and_table(rng):
    sh = FakeSheet("横放的表旁边一张普通表")
    t = transposed(sh, rng, 1, 1)
    table(sh, rng, 1, t[3] + 2)
    return sh


def L_subtitle(rng):
    sh = FakeSheet("表名加单位行")
    tid_box = table(sh, rng, 3, 1, title=None)
    sh.put(1, 1, "text", rng.choice(TITLES), bold=True, truth=Truth(ROLE_TITLE, table=sh.next_table))
    sh.grid.merges.append((1, 1, 1, tid_box[3]))
    sh.put(2, tid_box[3], "text", "单位：元", truth=Truth(ROLE_OTHER))
    return sh


def L_code_numbers(rng):
    sh = FakeSheet("编号是文字、带日期")
    table(sh, rng, 1, 1, ctypes=["code", "name", "date", "qty"], ncols=4)
    return sh


def L_offset_far(rng):
    sh = FakeSheet("表在工作表中间")
    table(sh, rng, rng.randint(10, 40), rng.randint(5, 20))
    return sh


def L_many_small(rng):
    sh = FakeSheet("一排小表")
    c = 1
    for _ in range(rng.randint(3, 5)):
        b = table(sh, rng, 1, c, ncols=rng.randint(2, 3), nrows=rng.randint(3, 6))
        c = b[3] + 2
    return sh


LAYOUTS = [
    L_single_styled, L_single_bold_only, L_single_fill_only, L_single_unstyled, L_single_text_only,
    L_text_only_unstyled, L_title_gap, L_title_touching, L_title_unmerged, L_side_gap, L_side_gap_offset,
    L_side_touch, L_side_thick_border, L_stack_gap_diff_width, L_stack_gap_same_width, L_stack_titles,
    L_stack_touch_styled, L_stack_touch_title_row, L_stack_touch_unstyled, L_stack_touch_width_change,
    L_long_two_short, L_long_two_short_touch, L_fig11, L_folded2, L_folded3, L_folded_gap,
    L_blank_row_inside, L_blank_col_inside, L_form_one_pair, L_form_multi_pair, L_form_then_table,
    L_note_below, L_note_touching, L_signatures, L_prose_above, L_prose_only, L_transposed, L_crosstab,
    L_multilevel, L_multilevel_title, L_sparse, L_template, L_defined_plus, L_defined_touching,
    L_autofilter, L_frozen, L_frozen_two_tables, L_zebra, L_wide, L_long, L_total_row, L_grid4,
    L_section_rows, L_long_text_table, L_blank_template, L_transposed_and_table, L_subtitle,
    L_code_numbers, L_offset_far, L_many_small,
]


# ---------------------------------------------------------------------------
# 量三个数
# ---------------------------------------------------------------------------


@dataclass
class Score:
    cells: int = 0
    high: int = 0
    high_correct: int = 0
    wrong_high: int = 0  # 被安上了错的表头而且标着「高」
    low: int = 0
    examples: list = field(default_factory=list)

    def add(self, other: Score) -> None:
        self.cells += other.cells
        self.high += other.high
        self.high_correct += other.high_correct
        self.wrong_high += other.wrong_high
        self.low += other.low
        self.examples.extend(other.examples[: max(0, 20 - len(self.examples))])

    @property
    def high_accuracy(self) -> float:
        return self.high_correct / self.high if self.high else 1.0

    @property
    def wrong_high_rate(self) -> float:
        return self.wrong_high / self.cells if self.cells else 0.0

    @property
    def low_rate(self) -> float:
        return self.low / self.cells if self.cells else 0.0


_ROLE_GROUP = {ROLE_LABEL: ROLE_OTHER, ROLE_VALUE: ROLE_OTHER, ROLE_TEXT: ROLE_OTHER}


def evaluate(sheet: FakeSheet, layout: SheetLayout) -> Score:
    s = Score()
    for xy, truth in sheet.truth.items():
        ctx = layout.context_for(*xy)
        s.cells += 1
        if ctx.confidence == LOW:
            s.low += 1
        if ctx.confidence != HIGH:
            continue
        s.high += 1
        if truth.role == ROLE_DATA:
            ok = ctx.role == ROLE_DATA and ctx.column_header == truth.column_header and ctx.row_header == truth.row_header
        else:
            ok = _ROLE_GROUP.get(ctx.role, ctx.role) == _ROLE_GROUP.get(truth.role, truth.role)
        if ok:
            s.high_correct += 1
            continue
        claims_header = ctx.role == ROLE_DATA and (ctx.column_header or ctx.row_header)
        if claims_header:
            s.wrong_high += 1
        s.examples.append((sheet.name, xy, truth, ctx))
    return s


# ---- 专门来找茬的版式：想办法让「高」认错 ----


def L_side_touch_same_style_offset(rng):
    sh = FakeSheet("左右紧挨、同样式、右表靠下")
    hs = (True, FILLS[0])
    b = table(sh, rng, 1, 1, nrows=rng.randint(10, 15), header_style=hs)
    table(sh, rng, rng.randint(3, 5), b[3] + 1, nrows=rng.randint(3, 6), header_style=hs)
    return sh


def L_side_touch_same_style_top(rng):
    sh = FakeSheet("左右紧挨、同样式、同一行起")
    hs = (True, FILLS[0])
    b = table(sh, rng, 1, 1, nrows=rng.randint(8, 15), header_style=hs)
    table(sh, rng, 1, b[3] + 1, nrows=rng.randint(3, 6), header_style=hs)
    return sh


def L_numeric_headers(rng):
    """表头是年份（数字）。"""
    sh = FakeSheet("表头是年份")
    tid = sh.new_table()
    years = rng.sample(range(2018, 2027), rng.randint(3, 5))
    sh.put(1, 1, "text", "项目", bold=True, fill=FILLS[0], truth=Truth(ROLE_HEADER, table=tid))
    for k, y in enumerate(years):
        sh.put(1, 2 + k, "number", str(y), bold=True, fill=FILLS[0], truth=Truth(ROLE_HEADER, table=tid))
    for i in range(rng.randint(3, 8)):
        sh.put(2 + i, 1, "text", rng.choice(ZH_WORDS), truth=Truth(ROLE_DATA, ((1, 1),), table=tid))
        for k in range(len(years)):
            sh.put(2 + i, 2 + k, "number", str(rng.randint(1, 999)), truth=Truth(ROLE_DATA, ((1, 2 + k),), table=tid))
    return sh


def L_highlighted_first_row(rng):
    """第一行数据被标了和表头一样的底色。"""
    sh = FakeSheet("第一行数据也有底色")
    b = table(sh, rng, 1, 1, header_style=(True, FILLS[0]))
    for c in range(b[1], b[3] + 1):
        info = sh.grid.cells.get((2, c))
        if info is not None:
            sh.grid.cells[(2, c)] = CellInfo(info.kind, info.text, bold=True, fill=FILLS[0])
    return sh


def L_table_then_transposed_touch(rng):
    sh = FakeSheet("表下紧贴横放的表")
    b = table(sh, rng, 1, 1, ncols=rng.randint(3, 5))
    transposed(sh, rng, b[2] + 1, 1, nvals=rng.randint(2, 3))
    return sh


def L_vertical_merge_data(rng):
    """数据里第一列按类别竖着合并。"""
    sh = FakeSheet("数据里竖着合并")
    b = table(sh, rng, 1, 1, ctypes=["name", "code", "qty", "date"], ncols=4, nrows=rng.randint(6, 12))
    r = b[0] + 1
    while r < b[2]:
        span = min(rng.randint(2, 3), b[2] - r + 1)
        for rr in range(r + 1, r + span):
            sh.grid.cells.pop((rr, 1), None)
            sh.truth.pop((rr, 1), None)
        sh.grid.merges.append((r, 1, r + span - 1, 1))
        r += span
    return sh


def L_no_header_on_first_col(rng):
    sh = FakeSheet("第一列没有表头")
    table(sh, rng, 1, 1)
    sh.grid.cells.pop((1, 1))
    sh.truth.pop((1, 1))
    for (r, c), t in list(sh.truth.items()):
        if c == 1 and t.role == ROLE_DATA:
            sh.truth[(r, c)] = Truth(ROLE_DATA, (), None, t.table)
    return sh


def L_stray_cells(rng):
    """表旁边散着几格（斜着挨上、贴在下面、贴在右边）。"""
    sh = FakeSheet("表旁边贴着零星的格子")
    b = table(sh, rng, 2, 2)
    spots = [(b[2] + 1, b[3] + 1), (b[0] - 1, b[3] + 1), (b[2] + 1, rng.randint(b[1], b[3])), (rng.randint(b[0] + 1, b[2]), b[3] + 1)]
    for r, c in rng.sample(spots, rng.randint(1, 2)):
        if (r, c) in sh.grid.cells:
            continue
        if rng.random() < 0.5:
            sh.put(r, c, "number", str(rng.randint(1, 99)), truth=Truth(ROLE_OTHER))
        else:
            sh.put(r, c, "text", rng.choice(SIGNS + ["单位：m", "见附件"]), truth=Truth(ROLE_OTHER))
    return sh


def L_repeated_header(rng):
    """分页处又重复了一次表头。"""
    sh = FakeSheet("中间重复表头")
    hs = (True, FILLS[0])
    n = rng.randint(3, 6)
    headers = _header_words(rng, n)
    ctypes = ["name"] + ["qty"] * (n - 1)
    b = table(sh, rng, 1, 1, ncols=n, header_style=hs, headers=headers, ctypes=ctypes)
    table(sh, rng, b[2] + 1, 1, ncols=n, header_style=hs, headers=headers, ctypes=ctypes)
    return sh


def L_two_header_rows_unmerged(rng):
    """两行表头，上面一行是中文、下面一行是英文，都没合并。"""
    sh = FakeSheet("中英两行表头")
    n = rng.randint(3, 6)
    tid = sh.new_table()
    zh = rng.sample(ZH_HEADERS, n)
    en = rng.sample(EN_HEADERS, n)
    for c in range(1, n + 1):
        sh.put(1, c, "text", zh[c - 1], bold=True, fill=FILLS[0], truth=Truth(ROLE_HEADER, table=tid))
        sh.put(2, c, "text", en[c - 1], bold=True, fill=FILLS[0], truth=Truth(ROLE_HEADER, table=tid))
    for i in range(rng.randint(3, 10)):
        for c in range(1, n + 1):
            kind, text = _value(rng, "name" if c == 1 else "qty", i)
            sh.put(3 + i, c, kind, text, truth=Truth(ROLE_DATA, ((1, c), (2, c)), table=tid))
    return sh


LAYOUTS += [
    L_side_touch_same_style_offset, L_side_touch_same_style_top, L_numeric_headers, L_highlighted_first_row,
    L_table_then_transposed_touch, L_vertical_merge_data, L_no_header_on_first_col, L_stray_cells,
    L_repeated_header, L_two_header_rows_unmerged,
]
