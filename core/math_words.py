"""一截字是公式还是要翻译的话：PDF 转 Word 找整行公式（core.pdf_word_formulas）、Word 段落里
局部格式太多时把公式那几截当占位符（core.word_inline_marks）都按这里认。"""
from __future__ import annotations

import re

#: TeX 里按正体写的函数名（\\log、\\sin、\\max、\\bmod……）：公式里有它们也还是公式。
OPERATOR_NAMES = frozenset((
    "arccos", "arcsin", "arctan", "arg", "cos", "cosh", "cot", "coth", "csc", "deg", "det", "dim", "exp",
    "gcd", "hom", "inf", "ker", "lcm", "lg", "lim", "liminf", "limsup", "ln", "log", "max", "min", "mod",
    "Pr", "sec", "sin", "sinh", "sup", "tan", "tanh",
))

# LaTeX 讲义里的数学字体：CMSY10、CMMI10、MSAM10 等（PDF 里常带「ABCDEF+」子集前缀）。
TEX_MATH_FONT = re.compile(
    r"(?:CMSY|CMBSY|CMMI|CMMIB|CMEX|MSAM|MSBM|EUFM|EUFB|EUSM|EUSB|EUEX|RSFS|STMARY|LASY|WASY"
    r"|LMMathSymbols|LMMathItalic|LMMathExtension)\d*(?:-\w+)?"
)
_SUBSET_PREFIX = re.compile(r"^[A-Z]{6}\+")

_LETTER_RUN = re.compile(r"[^\W\d_]{2,}")
_CJK = re.compile(r"[぀-ヿ㐀-鿿가-힯豈-﫿]")
_ROMAN = re.compile(r"x{0,3}(?:ix|iv|v?i{0,3})")


def is_math_font(name: str) -> bool:
    """TeX 的数学字体，或 Cambria Math 这类数学字体。"""
    name = _SUBSET_PREFIX.sub("", str(name or ""))
    return bool(TEX_MATH_FONT.fullmatch(name)) or name.endswith(" Math")


def _roman_label(text: str, match: re.Match) -> bool:
    return (bool(_ROMAN.fullmatch(match.group(0))) and text[match.start() - 1:match.start()] == "("
            and text[match.end():match.end() + 1] == ")")


def is_word(text: str) -> bool:
    """这截字里有没有要翻译的词：两个以上字母连写（函数名、括号里的罗马数字编号「(ii)」除外），
    或有汉字、假名、韩文。"""
    if _CJK.search(text):
        return True
    return any(match.group(0) not in OPERATOR_NAMES and not _roman_label(text, match)
               for match in _LETTER_RUN.finditer(text))
