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
