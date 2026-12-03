"""原位替换遇到 LaTeX 论文（README 样本论文第 1 页，2026-12-03）：

- 整行公式在 PDF 里是普通文字，以前整截送去翻译，「cos」成了「余弦」、「exp」成了「指数函数」、
  「T_ad(t) = T_∞」成了「绝热温升Tad(t)=环境温度T∞」。数学字体的字去掉以后没有词的，照原样留着。
- 双栏页的段落译文长了，一路写过栏间空白、写进右栏（右栏的原文已擦掉，看着是空的）。排满一栏的段落
  只长到这一栏的右边。
"""
from __future__ import annotations

import pytest

fitz = pytest.importorskip("fitz")


def _inked(*parts: tuple[str, str]):
    """[(字, 外框, span)]：parts 是 (这几个字, 字体名)。"""
    out = []
    for text, font in parts:
        span = {"font": font, "size": 10.0}
        out.extend((ch, fitz.Rect(0, 0, 1, 1), span) for ch in text if not ch.isspace())
    return out


@pytest.mark.parametrize("parts", [
    # T_ad(t) = T_∞：字母全是 CMMI，括号等号是 CMR
    (("T", "CMMI10"), ("ad", "CMMI7"), ("(", "CMR10"), ("t", "CMMI10"), (")=", "CMR10"), ("T", "CMMI10"),
     ("∞", "CMSY7")),
    # 1 − exp：函数名用正文罗马体
    (("1", "CMR10"), ("−", "CMSY10"), ("exp", "CMR10")),
    # A_n cos(λ_n z / H)，字体带子集前缀
    (("A", "ABCDEF+CMMI10"), ("n", "ABCDEF+CMMI7"), ("cos", "ABCDEF+CMR10")),
    # Word 公式：Cambria Math
    (("x", "Cambria Math"), ("=", "Cambria Math"), ("sin", "Cambria Math")),
    # 单独一截的「exp」「min」（TeX 的罗马体，这一截没有数学字体的字）
    (("exp", "CMR10"),),
    (("min", "ABCDEF+CMR7"),),
])
def test_formula_pieces_are_kept(parts):
    from core.pdf_vector.extract import _formula_only

    assert _formula_only(_inked(*parts))


@pytest.mark.parametrize("parts", [
    # 夹着行内公式的正文：有词，照常翻译
    (("where ", "NimbusRomNo9L-Regu"), ("ρ", "CMMI10"), (" is the density", "NimbusRomNo9L-Regu")),
    # 没有数学字体的普通文字，哪怕只有 max / min（图纸、表格表头）
    (("max", "Helvetica"),),
    (("Min", "ArialMT"),),
    # Computer Modern 排的正文
    (("Thermal Model", "CMBX12"),),
    (("the series solution", "CMR10"),),
])
def test_text_pieces_are_translated(parts):
    from core.pdf_vector.extract import _formula_only

    assert not _formula_only(_inked(*parts))


def test_a_formula_row_keeps_its_source():
    from core.pdf_vector.classify import classify

    row = {"source_text": "Tad(t) = T∞", "origin": "native", "formula": True}
    assert classify(row, 0.45, "en", None, "zh") == ("keep_source", "retained_formula")
    row["formula"] = False
    assert classify(row, 0.45, "en", None, "zh")[0] == "translate"


def test_a_column_paragraph_stays_in_its_column(tmp_path):
    from core.pdf_vector import translate_page_inplace

    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    left = ("Mass concrete is defined as any volume of concrete with dimensions large enough to require "
            "measures to cope with the generation of heat and the attendant volume change. In foundations "
            "thicker than about one metre, the core temperature may rise far above the placing temperature.")
    page.insert_textbox(fitz.Rect(50, 100, 280, 200), left, fontsize=9, fontname="helv", align=fitz.TEXT_ALIGN_JUSTIFY)
    page.insert_textbox(fitz.Rect(310, 100, 545, 125), "Boundary conditions apply at the top surface.",
                        fontsize=9, fontname="helv")
    doc.save(tmp_path / "source.pdf")

    def translate(texts, prompt, **_extra):
        # 译文比原文长得多，原来会往右长进右栏
        return {t: "大体积混凝土的定义是尺寸足够大、需要采取措施应对水化热和随之而来的体积变化的任何混凝土体积" * 3
                if t.startswith("Mass") else "边界条件" for t in texts}

    result = translate_page_inplace(tmp_path / "source.pdf", 0, tmp_path / "work", translate=translate,
                                    source_lang="en", target_lang="zh", native_only=True)
    assert result.ok, result
    with fitz.open(result.output_pdf) as out:
        chars = [(char["bbox"], char["c"]) for block in out[0].get_text("rawdict")["blocks"]
                 for line in block.get("lines", []) for span in line["spans"] for char in span["chars"]
                 if "一" <= char["c"] <= "鿿" and char["c"] not in "边界条件"]
    assert chars
    assert max(box[2] for box, _c in chars) <= 290, max(box[2] for box, _c in chars)
