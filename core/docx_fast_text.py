"""Word 读写段落文字的快写法（2026-12-03 测量，maple 选第 1、2 项）。

一次 Word 任务要读约 7.5 万次「这一段的文字」（3,000 段的文档）：数段数、编号预处理、
抽取、排顺序、写回、写完复查每一步都在读。python-docx 读一段先用 XPath 找出段里的
``w:r`` / ``w:hyperlink``，再对每个 run 用 XPath 找出 ``w:t`` / ``w:tab`` / ``w:br`` 等，
一段约 28 微秒。这里改成按子元素顺序走一遍、看标签名挑出同样的元素、拼同样的
``str()``，一段约 2.5 微秒。结果逐字相同：挑的是同一批直接子元素、顺序相同，每个
元素的文字仍由 python-docx 自己的 ``__str__`` 给出（分页符、分栏符给空串，换行给
``\\n``）。

写也一样：python-docx 往一个 run 里写字是一个字一个字过一遍状态机（3,000 段写回
要过 87 万次）；这里按制表符、换行切成几段，整段交给同样的 ``add_t`` / ``add_tab`` /
``add_br``，生成的 XML 逐字节相同（``xml:space="preserve"`` 仍由 ``add_t`` 按每一段
自己判断）。

开关：内部开关 ``TRANSLATOR_SWITCH_DOCX_FAST_TEXT``（:mod:`core.internal_switches`），
默认开，进程启动时读一次；关掉就不替换，完全是 python-docx 原来的写法。

python-docx 升级时要复核：``tests/test_docx_fast_text.py`` 拿原写法逐段比对，原写法的
挑选规则变了这里的测试会失败。
"""

from __future__ import annotations

import re
import threading

from core import internal_switches

_lock = threading.Lock()
_installed = False
#: 替换前 python-docx 原来的属性（测试拿它逐段比对）：{"CT_P.text": property, ...}
ORIGINAL_PROPERTIES: dict[str, property] = {}

_SPLIT_RE = re.compile(r"([\t\r\n])")


def install_docx_fast_text() -> bool:
    """按开关替换 python-docx 读写段落 / run 文字的实现；返回是否替换了。可重复调用。"""
    global _installed
    with _lock:
        if _installed:
            return True
        if not internal_switches.is_enabled(internal_switches.DOCX_FAST_TEXT):
            return False

        from docx.oxml.ns import qn
        from docx.oxml.text.hyperlink import CT_Hyperlink
        from docx.oxml.text.paragraph import CT_P
        from docx.oxml.text.run import CT_R

        tag_r = qn("w:r")
        tag_hyperlink = qn("w:hyperlink")
        # 与 CT_R.text 的 XPath「w:br | w:cr | w:noBreakHyphen | w:ptab | w:t | w:tab」同一批元素
        inner = frozenset(qn(name) for name in ("w:br", "w:cr", "w:noBreakHyphen", "w:ptab", "w:t", "w:tab"))

        def run_text(r) -> str:
            return "".join([str(child) for child in r if child.tag in inner])

        def hyperlink_text(h) -> str:
            return "".join([run_text(child) for child in h if child.tag == tag_r])

        def paragraph_text(p) -> str:
            parts = []
            for child in p:
                tag = child.tag
                if tag == tag_r:
                    parts.append(run_text(child))
                elif tag == tag_hyperlink:
                    parts.append(hyperlink_text(child))
            return "".join(parts)

        def set_run_text(r, text: str) -> None:
            r.clear_content()
            for piece in _SPLIT_RE.split(text):
                if piece == "\t":
                    r.add_tab()
                elif piece == "\r" or piece == "\n":
                    r.add_br()
                elif piece:
                    r.add_t(piece)

        ORIGINAL_PROPERTIES.update(
            {"CT_P.text": CT_P.text, "CT_R.text": CT_R.text, "CT_Hyperlink.text": CT_Hyperlink.text}
        )
        CT_P.text = property(paragraph_text, CT_P.text.fset, CT_P.text.fdel, CT_P.text.__doc__)  # pyright: ignore[reportAttributeAccessIssue]
        CT_R.text = property(run_text, set_run_text, CT_R.text.fdel, CT_R.text.__doc__)  # pyright: ignore[reportAttributeAccessIssue]
        CT_Hyperlink.text = property(  # pyright: ignore[reportAttributeAccessIssue]
            hyperlink_text, CT_Hyperlink.text.fset, CT_Hyperlink.text.fdel, CT_Hyperlink.text.__doc__
        )
        _installed = True
        return True


__all__ = ["install_docx_fast_text"]
