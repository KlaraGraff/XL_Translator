"""PDF 转 Word 译成中日韩文时，紧挨着表格的那一段按中文字的高度排，表格边框不压字（反馈 #28 讲义第 59 页）。

pdf2docx 的行距是固定值（exact），照原文的英文字定：讲义正文 11 号字，行距 13.6 磅。中文字（雅黑、
苹方）连上下留白比英文字高，固定行距装不下的那一截伸到行外。段落和段落之间都一样伸出去，看不出来；
下面紧挨着一张表时，表的上边框、标题条的底色就压在字上（讲义第 59 页「下表以几种不同的方式总结了
这些定义」压着表格上边框、定义 6.6 最后一行贴着注记标题条）。

以前按「1.3 个字号」估中文字多高，补在段后：第 59 页那段行距 13.6 磅已经比估的 14.3 磅只差 0.7 磅，
补了等于没补，Mac 上照样压字。字到底多高要看用户电脑上的字体和排版软件，估不准。

做法：译文是中日韩文时，紧挨着表格（中间只隔空段）、行距是固定值的段落，行距改成「最小值」
（atLeast）：数值不变，字比它高时 Word 自己把这一行撑高，字一定在行里。别的段落不动。
"""
from __future__ import annotations

from pathlib import Path

from loguru import logger

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _text(element) -> str:
    return "".join(node.text or "" for node in element.iter(f"{_W}t"))


def _spacer(element) -> bool:
    return (element.tag == f"{_W}p" and not _text(element).strip()
            and next(element.iter(f"{_W}drawing", f"{_W}pict", f"{_W}sectPr"), None) is None)


def make_room_above_tables(docx_path: Path) -> int:
    """紧挨着表格、行距固定的段落改成最小行距；返回改了几段。"""
    from docx import Document

    doc = Document(str(docx_path))
    changed = 0
    for container in [doc.element.body, *doc.element.body.iter(f"{_W}tc")]:
        children = list(container)
        for index, element in enumerate(children):
            if element.tag != f"{_W}p" or _spacer(element):
                continue
            after = index + 1
            while after < len(children) and _spacer(children[after]):
                after += 1
            if after >= len(children) or children[after].tag != f"{_W}tbl":
                continue
            spacing = element.find(f"{_W}pPr/{_W}spacing")
            if spacing is None or spacing.get(f"{_W}lineRule") != "exact":
                continue
            spacing.set(f"{_W}lineRule", "atLeast")
            changed += 1
    if changed:
        doc.save(str(docx_path))
        logger.info(f"[PDF] {changed} 段紧挨着表格的段落改成最小行距，中文字比固定行距高时行跟着撑高，表格边框不压字")
    return changed
