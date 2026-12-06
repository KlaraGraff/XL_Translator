"""Word 样式查找表（细则 3.2）：查到的和原来一模一样，改了样式表就重查。"""

from __future__ import annotations

import re
import tempfile
import threading
import unittest
from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn

from core import word_style_cache
from core.word_style_cache import (
    install_word_style_cache,
    invalidate_word_style_cache,
    set_word_style_cache_enabled,
)

install_word_style_cache()

REPO = Path(__file__).resolve().parents[1]


def _paragraph_style_ids(doc) -> list[str | None]:
    return [p.style.style_id for p in doc.paragraphs]


class WordStyleCacheTests(unittest.TestCase):
    def setUp(self) -> None:
        set_word_style_cache_enabled(True)
        self.addCleanup(set_word_style_cache_enabled, None)

    def _doc(self):
        doc = Document()
        doc.add_heading("标题", 1)
        doc.add_paragraph("正文")
        doc.add_paragraph("列表", style="List Bullet")
        p = doc.add_paragraph("没有这个样式")
        p._p.get_or_add_pPr().get_or_add_pStyle().val = "NoSuchStyle"
        return doc

    def test_lookups_match_the_uncached_result(self) -> None:
        doc = self._doc()
        set_word_style_cache_enabled(False)
        expected = [(p.style.style_id, p.style.name, p.style.element) for p in doc.paragraphs]
        expected_base = [p.style.base_style.style_id if p.style.base_style else None for p in doc.paragraphs]
        styles = doc.styles.element
        expected_default = styles.default_for(WD_STYLE_TYPE.PARAGRAPH)
        expected_missing = styles.get_by_id("NoSuchStyle")
        set_word_style_cache_enabled(True)
        for _ in range(3):  # 第二、三次走表
            self.assertEqual([(p.style.style_id, p.style.name, p.style.element) for p in doc.paragraphs], expected)
            self.assertEqual(
                [p.style.base_style.style_id if p.style.base_style else None for p in doc.paragraphs],
                expected_base,
            )
            self.assertIs(styles.default_for(WD_STYLE_TYPE.PARAGRAPH), expected_default)
            self.assertIs(styles.get_by_id("NoSuchStyle"), expected_missing)
        # 找不到的样式落到默认段落样式，和 python-docx 原来一样
        self.assertEqual(doc.paragraphs[-1].style.style_id, "Normal")

    def test_style_content_changes_are_seen_without_invalidating(self) -> None:
        doc = self._doc()
        style = doc.paragraphs[1].style
        self.assertIsNone(doc.paragraphs[1].style.font.size)
        style.font.size = 127000  # 10 磅。 改的是样式内容：表里存的是元素本身，直接看得到
        self.assertEqual(doc.paragraphs[1].style.font.size, 127000)

    def test_adding_a_style_is_seen(self) -> None:
        doc = self._doc()
        p = doc.paragraphs[-1]
        self.assertEqual(p.style.style_id, "Normal")  # 先记下「找不到 → 默认」
        doc.styles.add_style("No Such Style", WD_STYLE_TYPE.PARAGRAPH)
        added = doc.styles.element.get_by_id("NoSuchStyle")
        self.assertIsNotNone(added)
        self.assertEqual(p.style.style_id, "NoSuchStyle")

    def test_style_added_by_raw_xml_is_seen(self) -> None:
        doc = self._doc()
        p = doc.paragraphs[-1]
        self.assertEqual(p.style.style_id, "Normal")
        styles = doc.styles.element
        clone = deepcopy(styles.get_by_id("Heading1"))
        clone.set(qn("w:styleId"), "NoSuchStyle")
        styles.append(clone)  # 子元素个数变了，整张表重建
        self.assertEqual(p.style.style_id, "NoSuchStyle")

    def test_deleting_a_style_is_seen(self) -> None:
        doc = self._doc()
        p = doc.paragraphs[2]
        self.assertEqual(p.style.style_id, "ListBullet")
        doc.styles["List Bullet"].delete()
        self.assertEqual(p.style.style_id, "Normal")

    def test_renaming_style_id_and_changing_type_are_seen(self) -> None:
        doc = self._doc()
        p = doc.paragraphs[-1]
        self.assertEqual(p.style.style_id, "Normal")
        doc.styles["Heading 2"].style_id = "NoSuchStyle"  # 个数没变，靠写入口作废
        self.assertEqual(p.style.style_id, "NoSuchStyle")
        doc.styles.element.get_by_id("NoSuchStyle").type = WD_STYLE_TYPE.CHARACTER
        self.assertEqual(p.style.style_id, "Normal")  # 类型不对，落到默认

    def test_changing_the_default_flag_is_seen(self) -> None:
        doc = self._doc()
        styles = doc.styles.element
        normal = styles.get_by_id("Normal")
        self.assertIs(styles.default_for(WD_STYLE_TYPE.PARAGRAPH), normal)
        heading = styles.get_by_id("Heading1")
        heading.default = True  # 规范：同类型多个默认取最后一个
        self.assertIs(styles.default_for(WD_STYLE_TYPE.PARAGRAPH), heading)

    def test_manual_invalidation_covers_raw_attribute_edits(self) -> None:
        doc = self._doc()
        p = doc.paragraphs[-1]
        self.assertEqual(p.style.style_id, "Normal")
        doc.styles.element.get_by_id("Heading2").set(qn("w:styleId"), "NoSuchStyle")
        invalidate_word_style_cache()
        self.assertEqual(p.style.style_id, "NoSuchStyle")

    def test_saved_and_reopened_document_gets_its_own_table(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.docx"
            doc = self._doc()
            before = _paragraph_style_ids(doc)
            doc.styles["List Bullet"].delete()
            doc.save(str(path))
            reopened = Document(str(path))
            self.assertEqual(_paragraph_style_ids(reopened), [before[0], before[1], "Normal", "Normal"])

    def test_document_without_styles_part(self) -> None:
        doc = self._doc()
        part = doc.part
        rid = next(r for r, rel in part.rels.items() if rel.reltype.endswith("/styles"))
        part.drop_rel(rid)
        part.rels.pop(rid, None)
        # python-docx 自己会补一个空样式表；查找表跟着它走，不报错
        self.assertIsNotNone(doc.paragraphs[0].style)

    def test_switch_off_uses_python_docx_directly(self) -> None:
        set_word_style_cache_enabled(False)
        doc = self._doc()
        _paragraph_style_ids(doc)
        self.assertNotIn(doc.styles.element, word_style_cache._styles_tables)
        self.assertNotIn(doc.part, word_style_cache._document_tables)

    def test_parallel_lookups_agree(self) -> None:
        doc = self._doc()
        set_word_style_cache_enabled(False)
        expected = _paragraph_style_ids(doc) * 50
        set_word_style_cache_enabled(True)
        results: list[list] = []

        def worker() -> None:
            results.append(_paragraph_style_ids(doc) * 50)

        threads = [threading.Thread(target=worker) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(results, [expected] * 8)

    def test_env_switch(self) -> None:
        set_word_style_cache_enabled(None)
        import os
        from unittest.mock import patch

        with patch.dict(os.environ, {"TRANSLATOR_WORD_STYLE_CACHE": "0"}):
            self.assertFalse(word_style_cache.word_style_cache_enabled())
        with patch.dict(os.environ, {"TRANSLATOR_WORD_STYLE_CACHE": "1"}):
            self.assertTrue(word_style_cache.word_style_cache_enabled())
        with patch.dict(os.environ, {"TRANSLATOR_WORD_STYLE_CACHE": ""}):
            self.assertEqual(word_style_cache.word_style_cache_enabled(), word_style_cache.DEFAULT_ENABLED)


class NoRawStyleKeyWritesTests(unittest.TestCase):
    """查找表靠 python-docx 的写入口作废。绕过它直接改样式编号/类型/默认标记的代码，
    改完要调 invalidate_word_style_cache()；这里守着，新加这种写法时提醒一下。"""

    _RAW_WRITE = re.compile(r"""\.set\(\s*qn\(\s*["']w:(styleId|type|default)["']\s*\)""")

    def test_no_raw_writes_outside_invalidating_code(self) -> None:
        offenders = []
        for path in sorted((REPO / "core").rglob("*.py")):
            text = path.read_text(encoding="utf-8")
            if self._RAW_WRITE.search(text) and "invalidate_word_style_cache" not in text:
                offenders.append(str(path.relative_to(REPO)))
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
