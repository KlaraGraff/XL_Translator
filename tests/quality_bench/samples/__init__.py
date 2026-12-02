"""Every bench sample, in a fixed order (the order is part of the halves split)."""

from __future__ import annotations

from tests.quality_bench.samples import blind_e, fr_a, fr_c, fr_d, zh_a, zh_c, zh_d


def all_docs():
    docs = [
        zh_a.doc_a1(), zh_a.doc_a2(), fr_a.doc_a1(), fr_a.doc_a2(),
        zh_c.doc_c1(), zh_c.doc_c2(), fr_c.doc_c1(), fr_c.doc_c2(),
        zh_d.doc_d1(), zh_d.doc_d2(), fr_d.doc_d1(), fr_d.doc_d2(),
        blind_e.doc_zh(), blind_e.doc_fr(),
    ]
    for doc in docs:
        doc.validate()
    return docs


def format_docs():
    """The same samples as PowerPoint, plain text and CAD drawings (``formats.py``).

    Not part of a default run (``--docs formats`` or a file type picks them):
    they measure the extension-format and CAD runners, which the Word / Excel
    samples never reach.  ``fr-c-pptx`` joins the two French term samples so
    the file is long enough (3000 characters) for the app to fix recurring
    terms before translating.
    """
    from tests.quality_bench.formats import as_format, joined

    docs = [
        as_format(zh_a.doc_a1(), "pptx"), as_format(fr_a.doc_a1(), "pptx"),
        joined("fr-c-pptx", "CCTP / CCAP – Bâche de stockage et réseaux", [fr_c.doc_c1(), fr_c.doc_c2()], "pptx"),
        as_format(zh_a.doc_a2(), "txt"), as_format(fr_a.doc_a2(), "txt"),
        as_format(zh_d.doc_d1(), "dxf"), as_format(fr_d.doc_d1(), "dxf"),
    ]
    for doc in docs:
        doc.validate()
    return docs
