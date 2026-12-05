"""哪些类型的任务能「复核译文」。

第一期：Word、Excel、扩展格式（PPT、字幕、文本和用户装的扩展）走这里的通用写回；CAD 的对照表
（``core.cad_review``）并进同一个页面。PDF 原位替换第二期再做；PDF「图像还原」的字画在图片里，不做。
"""

from __future__ import annotations

#: 用通用写回的类型。
GENERIC_SURFACES = frozenset({"word", "excel"})


def review_edit_supported(surface: str) -> bool:
    value = str(surface or "")
    return value in GENERIC_SURFACES or value.startswith("ext:")
