"""类型词表并成一张（细则 10.7「现在就做的三件小事」第 1 条）。

只改叫法、不改行为：有序组批和三个内置适配器都用 translator_adapter.labels；
适配器协议里旧的叫法（cell、label……）照样认。
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from docx import Document

from core import unit_order
from translator_adapter import TextUnit, labels


class VocabularyTests(unittest.TestCase):
    def test_old_spellings_map_to_the_vocabulary(self) -> None:
        self.assertEqual(labels.normalize_label("cell"), labels.TABLE_CELL)
        self.assertEqual(labels.normalize_label("label"), labels.FORM_LABEL)
        self.assertEqual(labels.normalize_label(""), labels.PARAGRAPH)
        self.assertEqual(labels.normalize_label("my_own_kind"), "my_own_kind")

    def test_protocol_reads_old_spellings(self) -> None:
        unit = TextUnit.from_dict({"id": "1", "text": "a", "kind": "cell"})
        self.assertEqual(unit.kind, labels.TABLE_CELL)
        self.assertEqual(TextUnit.from_dict({"id": "1", "text": "a"}).kind, labels.PARAGRAPH)

    def test_unit_order_kinds_are_in_the_vocabulary(self) -> None:
        names = [name for name in dir(unit_order) if name.startswith("KIND_")]
        self.assertTrue(names)
        for name in names:
            self.assertIn(getattr(unit_order, name), labels.LABELS, name)

    def test_a_word_page_header_is_not_a_table_header(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "h.docx"
            doc = Document()
            doc.add_paragraph("正文")
            doc.sections[0].header.paragraphs[0].text = "页眉文字"
            doc.save(path)
            order = unit_order.build_word_order(
                [(path, ["正文", "页眉文字"], {"正文": [("body.paragraph[0]", "paragraph")],
                                              "页眉文字": [("header[0].paragraph[0]", "header")]})]
            )
        self.assertEqual(order.place("页眉文字").kind, labels.HEADER_FOOTER)

    def test_built_in_adapters_only_use_the_vocabulary(self) -> None:
        from adapters.subtitle import adapter as subtitle
        from adapters.text import adapter as text

        root = Path(__file__).resolve().parents[1] / "adapters"
        kinds: set[str] = set()
        for module, folder in ((text, "text"), (subtitle, "subtitle")):
            for sample in sorted((root / folder / "samples").iterdir()):
                if sample.is_file():
                    try:
                        kinds.update(unit.kind for unit in module.extract(str(sample)))
                    except Exception:  # noqa: BLE001 - a sample the adapter rejects says nothing about labels
                        continue
        self.assertTrue(kinds)
        self.assertLessEqual(kinds, labels.LABELS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
