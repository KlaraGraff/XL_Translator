"""README 英文版用的 Excel 样本：make_boq.py 的英文版（合成数据），翻成中文。"""

from openpyxl import Workbook
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

wb = Workbook()
ws = wb.active
ws.title = "Bill of Quantities"
thin = Side(style="thin", color="808080")
box = Border(left=thin, right=thin, top=thin, bottom=thin)
head_fill = PatternFill("solid", fgColor="1F3864")
sec_fill = PatternFill("solid", fgColor="D9E1F2")
wrap = Alignment(wrap_text=True, vertical="center")
ws.merge_cells("A1:G1")
ws["A1"] = "Multi-purpose Office Building – Civil Works Bill of Quantities"
ws["A1"].font = Font(bold=True, size=14)
ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
ws.row_dimensions[1].height = 30
heads = ["No.", "Item code", "Item name", "Item description", "Unit", "Quantity", "Remarks"]
for i, h in enumerate(heads, 1):
    c = ws.cell(row=2, column=i, value=h)
    c.font = Font(bold=True, color="FFFFFF")
    c.fill = head_fill
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    c.border = box
rows = [
    ("sec", "I. Earthworks"),
    (
        "1",
        "010101001",
        "Site levelling",
        "1. Soil category: class III soil\n2. Spoil haul distance: balanced on site",
        "m²",
        1280,
        "",
    ),
    (
        "2",
        "010101004",
        "Foundation pit excavation",
        "1. Excavation depth: up to 4 m\n2. Includes slope trimming and pit bottom cleaning",
        "m³",
        3450,
        "Pit drainage must be arranged during the rainy season",
    ),
    (
        "3",
        "010103001",
        "Backfill",
        "1. Compacted in layers, compaction factor not less than 0.94\n2. Fill material: original soil",
        "m³",
        1860,
        "",
    ),
    ("sec", "II. Concrete and Reinforced Concrete Works"),
    (
        "4",
        "010501004",
        "Raft foundation",
        "1. Concrete strength grade: C35\n2. Impermeability grade: P8",
        "m³",
        962.5,
        "Mass concrete: the temperature difference between inside and outside must be controlled",
    ),
    (
        "5",
        "010502001",
        "Rectangular column",
        "1. Section size: 600×600 mm\n2. Concrete strength grade: C40",
        "m³",
        214.8,
        "",
    ),
    (
        "6",
        "010515001",
        "Reinforcement for cast-in-place members",
        "1. Rebar type: HRB400\n2. Diameter: Φ12–Φ25",
        "t",
        186.32,
        "Includes wastage; calculated per GB 50854-2013",
    ),
    ("sec", "III. Doors and Windows"),
    (
        "7",
        "010801004",
        "Class A fire door",
        "1. Opening size: 1000×2100 mm\n2. Fire resistance: 1.5 h",
        "leaf",
        24,
        "",
    ),
    (
        "8",
        "010807001",
        "Thermally broken aluminium window",
        "1. Profile: 70-series thermally broken aluminium\n2. Glass: 6+12A+6 insulating glass",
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
    "Pit drainage must be arranged ", TextBlock(InlineFont(b=True, color="C00000"), "during the rainy season")
)
ws["G6"] = CellRichText(
    TextBlock(InlineFont(b=True), "Mass concrete"), ": the temperature difference between inside and outside must be controlled"
)
for col, w in zip("ABCDEFG", (6, 12, 16, 34, 7, 11, 24)):
    ws.column_dimensions[col].width = w
ws.freeze_panes = "A3"
wb.save("boq_en.xlsx")
