"""README 翻译效果用的 Excel 样本：工程量清单（合成数据），合并单元格、多行说明、单元格内局部加粗。"""

from openpyxl import Workbook
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

wb = Workbook()
ws = wb.active
ws.title = "工程量清单"
thin = Side(style="thin", color="808080")
box = Border(left=thin, right=thin, top=thin, bottom=thin)
head_fill = PatternFill("solid", fgColor="1F3864")
sec_fill = PatternFill("solid", fgColor="D9E1F2")
wrap = Alignment(wrap_text=True, vertical="center")
ws.merge_cells("A1:G1")
ws["A1"] = "综合办公楼土建工程 工程量清单"
ws["A1"].font = Font(bold=True, size=14)
ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
ws.row_dimensions[1].height = 30
heads = ["序号", "项目编码", "项目名称", "项目特征描述", "单位", "工程量", "备注"]
for i, h in enumerate(heads, 1):
    c = ws.cell(row=2, column=i, value=h)
    c.font = Font(bold=True, color="FFFFFF")
    c.fill = head_fill
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    c.border = box
rows = [
    ("sec", "一、土石方工程"),
    (
        "1",
        "010101001",
        "平整场地",
        "1. 土壤类别：三类土\n2. 弃土运距：场内平衡",
        "m²",
        1280,
        "",
    ),
    (
        "2",
        "010101004",
        "挖基坑土方",
        "1. 挖土深度：4 m 以内\n2. 含边坡修整与坑底清理",
        "m³",
        3450,
        "雨季施工须做好基坑排水",
    ),
    (
        "3",
        "010103001",
        "回填方",
        "1. 分层夯实，压实系数不小于 0.94\n2. 填方材料：原土",
        "m³",
        1860,
        "",
    ),
    ("sec", "二、混凝土及钢筋混凝土工程"),
    (
        "4",
        "010501004",
        "满堂基础",
        "1. 混凝土强度等级：C35\n2. 抗渗等级：P8",
        "m³",
        962.5,
        "大体积混凝土，需控制内外温差",
    ),
    (
        "5",
        "010502001",
        "矩形柱",
        "1. 截面尺寸：600×600 mm\n2. 混凝土强度等级：C40",
        "m³",
        214.8,
        "",
    ),
    (
        "6",
        "010515001",
        "现浇构件钢筋",
        "1. 钢筋种类：HRB400\n2. 直径：Φ12～Φ25",
        "t",
        186.32,
        "含损耗，按 GB 50854-2013 计算",
    ),
    ("sec", "三、门窗工程"),
    (
        "7",
        "010801004",
        "甲级防火门",
        "1. 洞口尺寸：1000×2100 mm\n2. 耐火极限：1.5 h",
        "樘",
        24,
        "",
    ),
    (
        "8",
        "010807001",
        "断桥铝合金窗",
        "1. 型材：70 系列断桥铝\n2. 玻璃：6+12A+6 中空玻璃",
        "m²",
        436.2,
        "",
    ),
]
r = 3
for row in rows:
    if row[0] == "sec":
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=7)
        c = ws.cell(row=r, column=1, value=row[1])
        c.font = Font(bold=True)
        c.fill = sec_fill
        c.border = box
        ws.row_dimensions[r].height = 20
    else:
        for i, v in enumerate(row, 1):
            c = ws.cell(row=r, column=i, value=v)
            c.border = box
            c.alignment = wrap
            if i in (1, 5):
                c.alignment = Alignment(horizontal="center", vertical="center")
            if i == 6:
                c.number_format = "#,##0.00"
        ws.row_dimensions[r].height = 36
    r += 1
# 单元格内局部加粗、变色
ws["G4"] = CellRichText(
    "雨季施工须做好", TextBlock(InlineFont(b=True, color="C00000"), "基坑排水")
)
ws["G6"] = CellRichText(
    TextBlock(InlineFont(b=True), "大体积混凝土"), "，需控制内外温差"
)
for col, w in zip("ABCDEFG", (6, 12, 16, 34, 7, 11, 24)):
    ws.column_dimensions[col].width = w
ws.freeze_panes = "A3"
wb.save("boq.xlsx")
