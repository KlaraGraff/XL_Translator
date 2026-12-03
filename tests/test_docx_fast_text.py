"""读写段落文字的快写法（core.docx_fast_text）与 python-docx 原写法逐字、逐字节相同。"""

from __future__ import annotations

import os
import random
import subprocess
import sys
from pathlib import Path

import pytest
from docx import Document
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.oxml.text.hyperlink import CT_Hyperlink
from docx.oxml.text.paragraph import CT_P
from docx.oxml.text.run import CT_R
from lxml import etree

import core.word_document  # noqa: F401  导入时按开关替换
from core.docx_fast_text import ORIGINAL_PROPERTIES

ROOT = Path(__file__).resolve().parents[1]

pytestmark = pytest.mark.skipif(not ORIGINAL_PROPERTIES, reason="开关关着，没有替换")

_RUN_PIECES = [
    "<w:t>普通文字</w:t>",
    '<w:t xml:space="preserve">  前后空格  </w:t>',
    "<w:t/>",
    "<w:tab/>",
    "<w:br/>",
    '<w:br w:type="page"/>',
    '<w:br w:type="column"/>',
    '<w:br w:type="textWrapping"/>',
    "<w:cr/>",
    "<w:noBreakHyphen/>",
    "<w:softHyphen/>",
    '<w:ptab w:relativeTo="margin" w:alignment="right" w:leader="none"/>',
    '<w:sym w:font="Wingdings" w:char="F0FC"/>',
    "<w:drawing/>",
    '<w:fldChar w:fldCharType="begin"/>',
    "<w:instrText> PAGE </w:instrText>",
    "<w:delText>删掉的字</w:delText>",
    "<w:t>Latin text, 3.5 MPa</w:t>",
    "<!-- 注释 -->",
]


def _run_xml(rng: random.Random) -> str:
    pieces = "".join(rng.choice(_RUN_PIECES) for _ in range(rng.randint(0, 5)))
    rpr = "<w:rPr><w:b/></w:rPr>" if rng.random() < 0.3 else ""
    return f"<w:r>{rpr}{pieces}</w:r>"


def _paragraph_xml(rng: random.Random) -> str:
    children = []
    for _ in range(rng.randint(0, 6)):
        roll = rng.random()
        if roll < 0.55:
            children.append(_run_xml(rng))
        elif roll < 0.7:
            inner = "".join(_run_xml(rng) for _ in range(rng.randint(0, 3)))
            children.append(f'<w:hyperlink r:id="rId9">{inner}<w:proofErr w:type="spellStart"/></w:hyperlink>')
        elif roll < 0.78:
            children.append(f'<w:ins w:id="1" w:author="a">{_run_xml(rng)}</w:ins>')
        elif roll < 0.84:
            children.append(f"<w:smartTag>{_run_xml(rng)}</w:smartTag>")
        elif roll < 0.9:
            children.append(f'<w:fldSimple w:instr="PAGE">{_run_xml(rng)}</w:fldSimple>')
        elif roll < 0.95:
            children.append('<w:bookmarkStart w:id="0" w:name="x"/>')
        else:
            children.append("<w:pPr><w:pStyle w:val=\"Heading1\"/></w:pPr>")
    return f"<w:p {nsdecls('w', 'r')}>{''.join(children)}</w:p>"


def _original_text(element) -> str:
    if isinstance(element, CT_P):
        return ORIGINAL_PROPERTIES["CT_P.text"].fget(element)
    if isinstance(element, CT_Hyperlink):
        return ORIGINAL_PROPERTIES["CT_Hyperlink.text"].fget(element)
    return ORIGINAL_PROPERTIES["CT_R.text"].fget(element)


def test_paragraph_run_hyperlink_text_same_as_python_docx():
    rng = random.Random(20261203)
    checked = 0
    for _ in range(3000):
        paragraph = parse_xml(_paragraph_xml(rng))
        assert paragraph.text == _original_text(paragraph)
        for element in paragraph.iter():
            if isinstance(element, (CT_R, CT_Hyperlink)):
                assert element.text == _original_text(element)
                checked += 1
    assert checked > 3000


def test_generated_document_text_same_as_python_docx(tmp_path):
    doc = Document()
    rng = random.Random(7)
    for index in range(200):
        paragraph = doc.add_paragraph()
        for _ in range(rng.randint(1, 4)):
            paragraph.add_run(rng.choice(["施工\t方案", "第 3 条\n", " 前导空格", "尾随空格 ", "", "A–B"]))
        if index % 10 == 0:
            paragraph.add_run().add_break()
    table = doc.add_table(rows=3, cols=3)
    for cell in table._cells:
        cell.text = "格子\t文字\r换行"
    path = tmp_path / "sample.docx"
    doc.save(path)
    reopened = Document(path)
    paragraphs = list(reopened.element.body.iter(qn("w:p")))
    assert len(paragraphs) > 200
    for paragraph in paragraphs:
        assert paragraph.text == _original_text(paragraph)


@pytest.mark.parametrize("seed", range(5))
def test_run_text_setter_xml_same_as_python_docx(seed):
    rng = random.Random(seed)
    alphabet = ["施", "工", "a", "B", " ", " ", "\t", "\n", "\r", "　", " ", "-", "1"]
    original_set = ORIGINAL_PROPERTIES["CT_R.text"].fset
    for _ in range(400):
        text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 12)))
        start = f"<w:r {nsdecls('w')}><w:rPr><w:i/></w:rPr><w:t>旧</w:t><w:tab/></w:r>"
        fast_run = parse_xml(start)
        slow_run = parse_xml(start)
        fast_run.text = text
        original_set(slow_run, text)
        assert etree.tostring(fast_run) == etree.tostring(slow_run), repr(text)
        assert fast_run.text == _original_text(slow_run)


def test_switch_off_keeps_python_docx():
    env = dict(os.environ, TRANSLATOR_SWITCH_DOCX_FAST_TEXT="0")
    code = (
        "import core.word_document, core.docx_fast_text as m;"
        "from docx.oxml.text.paragraph import CT_P;"
        "print(bool(m.ORIGINAL_PROPERTIES), CT_P.text.fget.__module__)"
    )
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True, check=True)
    assert out.stdout.split() == ["False", "docx.oxml.text.paragraph"]
