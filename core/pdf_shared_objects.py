"""装配好的译文 PDF：相同的对象只存一份。

逐页拼装（段落重排、原位替换、转 Word 的段、原样保留的页）时，pdfium 每导入一页都会把
这一页引用的字体、图片整份复制一遍。段落重排的单页是从整份结果里拆出来的，每页都带着
整份文档共用的那套中文字体，132 页就有 132 份一模一样的字体，1.7 MB 的原文拼出 105 MB。
这里用 PyMuPDF 存一遍，把内容完全相同的对象合成一个，不改任何一页的内容。"""

from __future__ import annotations

import os
from pathlib import Path

from loguru import logger


def merge_identical_objects(path: Path) -> bool:
    """把 ``path`` 里内容相同的对象合成一份，原地替换；变小了返回 True。

    PyMuPDF 属于「PDF 处理组件」，没装时（这时也不会有段落重排、原位替换的页）原样不动。
    合并失败也原样不动：文件只是大一些，内容没有问题。"""
    from core.pdf_component import PdfComponentMissing, require_fitz

    try:
        fitz = require_fitz()
    except PdfComponentMissing as exc:
        logger.debug(f"[PDF] 没有 PDF 处理组件，装配结果不合并相同对象：{exc}")
        return False
    merged = path.with_name(f"{path.name}.merged")
    try:
        with fitz.open(str(path), filetype="pdf") as doc:
            pages = doc.page_count
            # garbage=4：去掉没用到的对象，并把内容完全相同的对象（含字体、图片的数据流）合成一个。
            doc.save(str(merged), garbage=4, deflate=True)
        with fitz.open(str(merged), filetype="pdf") as check:
            if check.page_count != pages:
                raise RuntimeError(f"合并后页数不对：{check.page_count} ≠ {pages}")
        before, after = path.stat().st_size, merged.stat().st_size
        if after >= before:
            merged.unlink(missing_ok=True)
            return False
        os.replace(merged, path)
        logger.info(f"[PDF] 合并相同的字体、图片：{before / 1e6:.1f} MB → {after / 1e6:.1f} MB")
        return True
    except Exception as exc:  # noqa: BLE001 - the unmerged file is still a correct PDF
        logger.opt(exception=exc).warning("[PDF] 合并相同对象失败，保留未合并的文件")
        try:
            merged.unlink(missing_ok=True)
        except OSError as cleanup_exc:
            logger.debug(f"[PDF] 清理合并临时文件失败：{cleanup_exc!r}")
        return False
