"""合成的带图表、SmartArt 的 Excel 和 Word 样本（core/office_graphics.py 的测试共用）。

图表照 Excel 自己存的样子写：系列名、类别名带字符串缓存（c:strCache），WPS、预览显示的就是它。
SmartArt 借 PPT 测试样本 tests/fixtures/pptx/graphics.pptx 里那一个的四个部件。
"""

from __future__ import annotations

import zipfile
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference

FIXTURE_PPTX = Path(__file__).parent / "fixtures" / "pptx" / "graphics.pptx"

C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"


def _rich(text: str) -> str:
    return (
        f'<c:tx><c:rich><a:bodyPr/><a:p><a:pPr><a:defRPr/></a:pPr><a:r><a:rPr lang="zh-CN"/><a:t>{text}</a:t></a:r>'
        "</a:p></c:rich></c:tx>"
    )


def chart_xml(sheet: str, *, title: str = "各产品销售额", series_ref: bool = True, external: str = "") -> bytes:
    """一个柱形图：标题、两个坐标轴标题、系列名（链接到 B1）、类别（链接到 A2:A4）、数值；外加一个直接写的系列名。"""
    ref = f"'{sheet}'"
    series_tx = (
        f"<c:tx><c:strRef><c:f>{ref}!$B$1</c:f><c:strCache><c:ptCount val=\"1\"/><c:pt idx=\"0\"><c:v>销售额</c:v></c:pt>"
        "</c:strCache></c:strRef></c:tx>"
        if series_ref
        else "<c:tx><c:v>销售额</c:v></c:tx>"
    )
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<c:chartSpace xmlns:c="{C}" xmlns:a="{A}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
<c:chart><c:title>{_rich(title)}<c:overlay val="0"/></c:title><c:autoTitleDeleted val="0"/><c:plotArea><c:barChart><c:barDir val="col"/><c:grouping val="clustered"/>
<c:ser><c:idx val="0"/><c:order val="0"/>{series_tx}
<c:cat><c:strRef><c:f>{ref}!$A$2:$A$4</c:f><c:strCache><c:ptCount val="3"/><c:pt idx="0"><c:v>苹果</c:v></c:pt><c:pt idx="1"><c:v>香蕉</c:v></c:pt><c:pt idx="2"><c:v>橙子</c:v></c:pt></c:strCache></c:strRef></c:cat>
<c:val><c:numRef><c:f>{ref}!$B$2:$B$4</c:f><c:numCache><c:formatCode>General</c:formatCode><c:ptCount val="3"/><c:pt idx="0"><c:v>10</c:v></c:pt><c:pt idx="1"><c:v>20</c:v></c:pt><c:pt idx="2"><c:v>15</c:v></c:pt></c:numCache></c:numRef></c:val></c:ser>
<c:ser><c:idx val="1"/><c:order val="1"/><c:tx><c:v>目标值</c:v></c:tx>
<c:val><c:numLit><c:formatCode>General</c:formatCode><c:ptCount val="3"/><c:pt idx="0"><c:v>12</c:v></c:pt><c:pt idx="1"><c:v>18</c:v></c:pt><c:pt idx="2"><c:v>16</c:v></c:pt></c:numLit></c:val></c:ser>
<c:axId val="10"/><c:axId val="100"/></c:barChart>
<c:catAx><c:axId val="10"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/><c:axPos val="b"/><c:title>{_rich("产品")}<c:overlay val="0"/></c:title><c:crossAx val="100"/></c:catAx>
<c:valAx><c:axId val="100"/><c:scaling><c:orientation val="minMax"/></c:scaling><c:delete val="0"/><c:axPos val="l"/><c:title>{_rich("金额（万元）")}<c:overlay val="0"/></c:title><c:crossAx val="10"/></c:valAx>
</c:plotArea><c:legend><c:legendPos val="r"/></c:legend><c:plotVisOnly val="1"/></c:chart>{external}</c:chartSpace>""".encode()


_NEW_CHART_FRAME = (
    '<xdr:twoCellAnchor xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing">'
    '<xdr:from><xdr:col>8</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>1</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:from>'
    '<xdr:to><xdr:col>12</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>10</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:to>'
    '<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
    '<mc:Choice xmlns:cx1="http://schemas.microsoft.com/office/drawing/2015/9/8/chartex" Requires="cx1">'
    '<xdr:graphicFrame macro=""><xdr:nvGraphicFramePr><xdr:cNvPr id="9" name="Waterfall"/><xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr>'
    '<xdr:xfrm><a:off xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" x="0" y="0"/><a:ext xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" cx="0" cy="0"/></xdr:xfrm>'
    '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.microsoft.com/office/drawing/2014/chartex">'
    '<cx:chart xmlns:cx="http://schemas.microsoft.com/office/drawing/2014/chartex" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:id="rIdNone"/>'
    "</a:graphicData></a:graphic></xdr:graphicFrame></mc:Choice>"
    '<mc:Fallback><xdr:sp macro="" textlink=""><xdr:nvSpPr><xdr:cNvPr id="10" name="fallback"/><xdr:cNvSpPr/></xdr:nvSpPr><xdr:spPr/></xdr:sp></mc:Fallback>'
    "</mc:AlternateContent><xdr:clientData/></xdr:twoCellAnchor>"
)


def excel_with_chart(path: Path, *, sheet: str = "销售", new_chart: bool = False, series_ref: bool = True) -> Path:
    """一张表 + 一个柱形图（图表 XML 换成 chart_xml 的样子）；``new_chart`` 再放一个瀑布图（新式图表，只数不翻）。"""
    wb = Workbook()
    ws = wb.active
    ws.title = sheet
    ws.append(["产品", "销售额"])
    for row in (["苹果", 10], ["香蕉", 20], ["橙子", 15]):
        ws.append(row)
    chart = BarChart()
    chart.add_data(Reference(ws, min_col=2, min_row=1, max_row=4), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=2, max_row=4))
    ws.add_chart(chart, "D2")
    staged = path.with_suffix(".stage.xlsx")
    wb.save(staged)
    with zipfile.ZipFile(staged) as source, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as target:
        for info in source.infolist():
            data = source.read(info.filename)
            if info.filename == "xl/charts/chart1.xml":
                data = chart_xml(sheet, series_ref=series_ref)
            elif info.filename == "xl/drawings/drawing1.xml" and new_chart:
                data = data.replace(b"</wsDr>", _NEW_CHART_FRAME.encode() + b"</wsDr>")
            target.writestr(info, data)
    staged.unlink()
    return path


def chart_part(path: Path, name: str) -> bytes:
    with zipfile.ZipFile(path) as package:
        return package.read(name)
