"""Write a sample (``spec.Doc``) out as a real .docx / .xlsx file."""

from __future__ import annotations

from pathlib import Path

from tests.quality_bench.spec import H, P, Sheet, T


def render(doc, folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / doc.filename
    if doc.fmt:
        from tests.quality_bench.formats import render_format

        render_format(doc, path)
    elif doc.kind == "docx":
        _render_docx(doc, path)
    else:
        _render_xlsx(doc, path)
    return path


def _render_docx(doc, path: Path) -> None:
    from docx import Document

    document = Document()
    for block in doc.body:
        if isinstance(block, H):
            document.add_heading(block.text, level=block.level)
        elif isinstance(block, P):
            document.add_paragraph(block.text, style=block.style or None)
        elif isinstance(block, T):
            width = max(len(r) for r in block.rows)
            tbl = document.add_table(rows=len(block.rows), cols=width)
            tbl.style = "Table Grid"
            for r, row in enumerate(block.rows):
                for c, text in enumerate(row):
                    cell = tbl.cell(r, c)
                    cell.text = str(text)
                    if r < block.header_rows:
                        for run in cell.paragraphs[0].runs:
                            run.bold = True
        else:  # pragma: no cover - spec only has the three kinds
            raise TypeError(block)
    document.core_properties.title = doc.title
    document.save(path)


def _render_xlsx(doc, path: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Border, Font, PatternFill, Side

    thin = Side(style="thin", color="808080")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    workbook = Workbook()
    workbook.remove(workbook.active)
    for sheet in doc.sheets:
        assert isinstance(sheet, Sheet)
        ws = workbook.create_sheet(sheet.name)
        for ref, value in sheet.cells.items():
            ws[ref] = value
        for ref in sheet.bold:
            ws[ref].font = Font(bold=True)
        for ref, color in sheet.fills.items():
            ws[ref].fill = PatternFill("solid", fgColor=color)
        for ref in sheet.borders:
            ws[ref].border = box
        for rng in sheet.merges:
            ws.merge_cells(rng)
        for col, width in sheet.widths.items():
            ws.column_dimensions[col].width = width
    workbook.properties.title = doc.title
    workbook.save(path)
