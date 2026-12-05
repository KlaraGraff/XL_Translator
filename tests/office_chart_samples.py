"""合成的带图表、SmartArt 的 Excel 和 Word 样本（core/office_graphics.py 的测试共用）。

图表照 Excel 自己存的样子写：系列名、类别名带字符串缓存（c:strCache），WPS、预览显示的就是它。
SmartArt 借 PPT 测试样本 tests/fixtures/pptx/graphics.pptx 里那一个的四个部件。
"""

from __future__ import annotations

import re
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
    '<xdr:to><xdr:col>14</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>16</xdr:row><xdr:rowOff>0</xdr:rowOff></xdr:to>'
    '<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
    '<mc:Choice xmlns:cx1="http://schemas.microsoft.com/office/drawing/2015/9/8/chartex" Requires="cx1">'
    '<xdr:graphicFrame macro=""><xdr:nvGraphicFramePr><xdr:cNvPr id="9" name="Waterfall"/><xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr>'
    '<xdr:xfrm><a:off xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" x="0" y="0"/>'
    '<a:ext xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" cx="0" cy="0"/></xdr:xfrm>'
    '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.microsoft.com/office/drawing/2014/chartex">'
    '<cx:chart xmlns:cx="http://schemas.microsoft.com/office/drawing/2014/chartex" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" r:id="rIdChartEx1"/>'
    "</a:graphicData></a:graphic></xdr:graphicFrame></mc:Choice>"
    '<mc:Fallback><xdr:sp macro="" textlink=""><xdr:nvSpPr><xdr:cNvPr id="10" name="fallback"/><xdr:cNvSpPr><a:spLocks '
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noTextEdit="1"/></xdr:cNvSpPr></xdr:nvSpPr>'
    '<xdr:spPr><a:xfrm xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:off x="5486400" y="190500"/>'
    '<a:ext cx="3657600" cy="2857500"/></a:xfrm><a:prstGeom xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'prst="rect"><a:avLst/></a:prstGeom></xdr:spPr></xdr:sp></mc:Fallback>'
    "</mc:AlternateContent><xdr:clientData/></xdr:twoCellAnchor>"
)

#: 瀑布图本体（照 Excel 存的样子：数据区 + 图表区，只有一个系列，标题直接写字）。
_CHART_EX_PART = "xl/charts/chartEx1.xml"
_CHART_EX_REL = "http://schemas.microsoft.com/office/2014/relationships/chartEx"
_CHART_EX_TYPE = "application/vnd.ms-office.chartex+xml"


def _chart_ex_xml(sheet: str) -> bytes:
    ref = f"'{sheet}'"
    return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cx:chartSpace xmlns:a="{A}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:cx="http://schemas.microsoft.com/office/drawing/2014/chartex">
<cx:chartData><cx:data id="0">
<cx:strDim type="cat"><cx:f>{ref}!$A$2:$A$4</cx:f><cx:lvl ptCount="3"><cx:pt idx="0">苹果</cx:pt><cx:pt idx="1">香蕉</cx:pt><cx:pt idx="2">橙子</cx:pt></cx:lvl></cx:strDim>
<cx:numDim type="val"><cx:f>{ref}!$B$2:$B$4</cx:f><cx:lvl ptCount="3" formatCode="General"><cx:pt idx="0">10</cx:pt><cx:pt idx="1">20</cx:pt><cx:pt idx="2">15</cx:pt></cx:lvl></cx:numDim>
</cx:data></cx:chartData>
<cx:chart>
<cx:title pos="t" align="ctr" overlay="0"><cx:tx><cx:txData><cx:v>利润构成</cx:v></cx:txData></cx:tx></cx:title>
<cx:plotArea><cx:plotAreaRegion>
<cx:series layoutId="waterfall" uniqueId="{{6B2D1C7E-3F4A-4E7B-9C1D-2A5B8E9F0C11}}"><cx:tx><cx:txData><cx:f>{ref}!$B$1</cx:f><cx:v>销售额</cx:v></cx:txData></cx:tx><cx:dataId val="0"/><cx:layoutPr><cx:subtotals/></cx:layoutPr></cx:series>
</cx:plotAreaRegion>
<cx:axis id="0"><cx:catScaling gapWidth="0.5"/><cx:tickLabels/></cx:axis>
<cx:axis id="1"><cx:valScaling/><cx:majorGridlines/><cx:tickLabels/></cx:axis>
</cx:plotArea>
<cx:legend pos="t" align="ctr" overlay="0"/>
</cx:chart>
</cx:chartSpace>""".encode()


def _add_chart_ex(name: str, data: bytes) -> bytes:
    """瀑布图要的另外三处：绘图的关系、内容类型登记（图表本体另写一个部件）。"""
    if name == "xl/drawings/_rels/drawing1.xml.rels":
        rel = f'<Relationship Id="rIdChartEx1" Type="{_CHART_EX_REL}" Target="../charts/chartEx1.xml"/>'
        return data.replace(b"</Relationships>", rel.encode() + b"</Relationships>")
    if name == "[Content_Types].xml":
        override = f'<Override PartName="/{_CHART_EX_PART}" ContentType="{_CHART_EX_TYPE}"/>'
        return data.replace(b"</Types>", override.encode() + b"</Types>")
    return data


def excel_with_chart(path: Path, *, sheet: str = "销售", new_chart: bool = False, series_ref: bool = True) -> Path:
    """一张表 + 一个柱形图（图表 XML 换成 chart_xml 的样子）；``new_chart`` 再放一个瀑布图（新式图表，只数不翻；部件、关系、内容类型齐全，真 Excel 能打开）。"""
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
            elif new_chart:
                data = _add_chart_ex(info.filename, data)
            target.writestr(info, data)
        if new_chart:
            target.writestr(_CHART_EX_PART, _chart_ex_xml(sheet))
    staged.unlink()
    return path


def chart_part(path: Path, name: str) -> bytes:
    with zipfile.ZipFile(path) as package:
        return package.read(name)


_W_NS = (
    'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
    'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
)
_R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"


def _inline(doc_pr: int, uri: str, inner: str) -> str:
    return (
        f'<w:p {_W_NS}><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="5486400" cy="3200400"/><wp:docPr id="{doc_pr}" name="Graphic {doc_pr}"/>'
        f'<a:graphic><a:graphicData uri="{uri}">{inner}</a:graphicData></a:graphic>'
        "</wp:inline></w:drawing></w:r></w:p>"
    )


def word_with_chart(path: Path, *, smartart: bool = True) -> Path:
    """一段正文 + 一个柱形图（数据在内嵌工作簿里，和 Word 自己存的一样）+ 可选 PPT 样本里的 SmartArt。"""
    from docx import Document

    document = Document()
    document.add_paragraph("销售情况如下图所示。")
    document.add_paragraph("PLACEHOLDER_CHART")
    if smartart:
        document.add_paragraph("PLACEHOLDER_SMARTART")
    staged = path.with_suffix(".stage.docx")
    document.save(staged)

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Sheet1"
    sheet.append(["产品", "销售额"])
    for row in (["苹果", 10], ["香蕉", 20], ["橙子", 15]):
        sheet.append(row)
    embedded = path.with_suffix(".embedded.xlsx")
    workbook.save(embedded)

    chart_frame = _inline(
        101,
        "http://schemas.openxmlformats.org/drawingml/2006/chart",
        f'<c:chart xmlns:c="{C}" r:id="rIdChart1"/>',
    )
    smart_frame = _inline(
        102,
        "http://schemas.openxmlformats.org/drawingml/2006/diagram",
        '<dgm:relIds xmlns:dgm="http://schemas.openxmlformats.org/drawingml/2006/diagram" '
        'r:dm="rIdDm" r:lo="rIdLo" r:qs="rIdQs" r:cs="rIdCs"/>',
    )
    rels = {
        "rIdChart1": (_R + "chart", "charts/chart1.xml"),
    }
    overrides = {
        "/word/charts/chart1.xml": "application/vnd.openxmlformats-officedocument.drawingml.chart+xml",
    }
    extra: dict[str, bytes] = {
        "word/charts/chart1.xml": chart_xml(
            "Sheet1", external='<c:externalData r:id="rId1"><c:autoUpdate val="0"/></c:externalData>'
        ),
        "word/charts/_rels/chart1.xml.rels": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{_R}package" Target="../embeddings/Microsoft_Excel_Worksheet.xlsx"/>'
            "</Relationships>"
        ).encode(),
        "word/embeddings/Microsoft_Excel_Worksheet.xlsx": embedded.read_bytes(),
    }
    embedded.unlink()
    if smartart:
        with zipfile.ZipFile(FIXTURE_PPTX) as pptx:
            for name in ("data1", "layout1", "quickStyle1", "colors1", "drawing1"):
                extra[f"word/diagrams/{name}.xml"] = pptx.read(f"ppt/diagrams/{name}.xml")
            # data1.xml 的 dsp:dataModelExt 写的是 rId6（PPT 样本里幻灯片关系的 id），Word 正文里 rId6 已有别的用处。
            extra["word/diagrams/data1.xml"] = extra["word/diagrams/data1.xml"].replace(b'relId="rId6"', b'relId="rIdDsp"')
            extra["word/diagrams/_rels/data1.xml.rels"] = pptx.read("ppt/diagrams/_rels/data1.xml.rels")
            extra["word/diagrams/_rels/drawing1.xml.rels"] = pptx.read("ppt/diagrams/_rels/drawing1.xml.rels")
            extra["word/media/image_dgm1.jpeg"] = pptx.read("ppt/media/image_dgm1.jpeg")
        rels.update(
            {
                "rIdDm": (_R + "diagramData", "diagrams/data1.xml"),
                "rIdLo": (_R + "diagramLayout", "diagrams/layout1.xml"),
                "rIdQs": (_R + "diagramQuickStyle", "diagrams/quickStyle1.xml"),
                "rIdCs": (_R + "diagramColors", "diagrams/colors1.xml"),
                "rIdDsp": ("http://schemas.microsoft.com/office/2007/relationships/diagramDrawing", "diagrams/drawing1.xml"),
            }
        )
        ct = "application/vnd.openxmlformats-officedocument.drawingml."
        overrides.update(
            {
                "/word/diagrams/data1.xml": ct + "diagramData+xml",
                "/word/diagrams/layout1.xml": ct + "diagramLayout+xml",
                "/word/diagrams/quickStyle1.xml": ct + "diagramStyle+xml",
                "/word/diagrams/colors1.xml": ct + "diagramColors+xml",
                "/word/diagrams/drawing1.xml": "application/vnd.ms-office.drawingml.diagramDrawing+xml",
            }
        )

    with zipfile.ZipFile(staged) as source, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as target:
        for info in source.infolist():
            data = source.read(info.filename)
            if info.filename == "word/document.xml":
                text = data.decode()
                text = re.sub(r"<w:p>(?:(?!<w:p>).)*?PLACEHOLDER_CHART.*?</w:p>", chart_frame, text, count=1)
                text = re.sub(r"<w:p>(?:(?!<w:p>).)*?PLACEHOLDER_SMARTART.*?</w:p>", smart_frame, text, count=1)
                data = text.encode()
            elif info.filename == "word/_rels/document.xml.rels":
                items = "".join(f'<Relationship Id="{rid}" Type="{kind}" Target="{target}"/>' for rid, (kind, target) in rels.items())
                data = data.replace(b"</Relationships>", items.encode() + b"</Relationships>")
            elif info.filename == "[Content_Types].xml":
                items = "".join(f'<Override PartName="{name}" ContentType="{kind}"/>' for name, kind in overrides.items())
                if b'Extension="xlsx"' not in data:
                    items += '<Default Extension="xlsx" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"/>'
                if b'Extension="jpeg"' not in data:
                    items += '<Default Extension="jpeg" ContentType="image/jpeg"/>'
                data = data.replace(b"</Types>", items.encode() + b"</Types>")
            target.writestr(info, data)
        for name, data in extra.items():
            target.writestr(name, data)
    staged.unlink()
    return path
