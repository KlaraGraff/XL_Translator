"""Read the translations back out of the app's bilingual output.

The bench runs the app with its default output (bilingual), which is what
users get.  Word puts each translation in its own paragraph after the source
paragraph (in table cells: after the source paragraph inside the cell); Excel
writes ``source\\ntranslation`` into the cell of the translated sheet.  A unit
we cannot find comes back as ``None`` and counts as missing, not as wrong.
"""

from __future__ import annotations

from pathlib import Path

from tests.quality_bench.spec import H, P, T, normalize


def extract(doc, output: Path, sheet_names: dict[str, str] | None = None) -> dict[str, str | None]:
    if doc.fmt:  # PowerPoint / text / CAD: translation-only output, read by position
        from tests.quality_bench.formats import extract_format

        return extract_format(doc, output)
    if doc.kind == "docx":
        return _extract_docx(doc, output)
    return _extract_xlsx(doc, output, sheet_names or {})


def _same(a: str, b: str) -> bool:
    return normalize(a).replace(" ", "") == normalize(b).replace(" ", "")


def _after_source(lines: list[str], source: str) -> str | None:
    """The translation lines that follow ``source`` among ``lines``."""
    for i, line in enumerate(lines):
        if _same(line, source):
            rest = [x for x in lines[i + 1 :] if x.strip()]
            return "\n".join(rest).strip()
    joined = "\n".join(lines).strip()
    if normalize(joined).startswith(normalize(source)) and len(normalize(joined)) > len(normalize(source)):
        return joined[len(source) :].strip() if joined.startswith(source) else None
    if lines and not any(_same(line, source) for line in lines):
        # Translation only (no source left): the whole cell is the translation.
        return joined or None
    return None


def _extract_docx(doc, output: Path) -> dict[str, str | None]:
    from docx import Document

    document = Document(str(output))
    body = [p.text for p in document.paragraphs]
    sources = [(f"p{i}", b.text) for i, b in enumerate(x for x in doc.body if isinstance(x, (H, P)))]
    found: dict[str, str | None] = {uid: None for uid, _ in sources}
    # Walk the output in order: each source paragraph, then its translation lines
    # up to the next source paragraph.
    pos = 0
    hits: list[tuple[str, int]] = []
    for uid, text in sources:
        for j in range(pos, len(body)):
            if _same(body[j], text):
                hits.append((uid, j))
                pos = j + 1
                break
    for k, (uid, j) in enumerate(hits):
        end = hits[k + 1][1] if k + 1 < len(hits) else len(body)
        lines = [x for x in body[j + 1 : end] if x.strip()]
        found[uid] = "\n".join(lines).strip()
    tables = [b for b in doc.body if isinstance(b, T)]
    for t, block in enumerate(tables):
        if t >= len(document.tables):
            break
        out_table = document.tables[t]
        for r, row in enumerate(block.rows):
            for c, text in enumerate(row):
                if not str(text).strip():
                    continue
                uid = f"t{t}r{r}c{c}"
                try:
                    cell = out_table.cell(r, c)
                except IndexError:
                    found[uid] = None
                    continue
                found[uid] = _after_source([p.text for p in cell.paragraphs], str(text))
    return found


def _extract_xlsx(doc, output: Path, sheet_names: dict[str, str]) -> dict[str, str | None]:
    from openpyxl import load_workbook

    workbook = load_workbook(str(output))
    found: dict[str, str | None] = {}
    for s, sheet in enumerate(doc.sheets):
        name = sheet_names.get(sheet.name, sheet.name)
        ws = workbook[name] if name in workbook.sheetnames else None
        for ref, value in sheet.cells.items():
            if not isinstance(value, str) or not value.strip():
                continue
            uid = f"s{s}!{ref}"
            if ws is None:
                found[uid] = None
                continue
            cell = ws[ref].value
            found[uid] = None if cell is None else _after_source(str(cell).split("\n"), value)
    return found
