"""PPT 复核项的「位置」：「第 5 张幻灯片」+ 这张幻灯片的标题。

PPT 的复核项位置是格式写给人看的说明（「第 2 页 · Content Placeholder 2 · 第 1 段」，
core/pptx_text.py），里面的占位符名是 PowerPoint 内部的英文名，用户在幻灯片上看不到。
这里从说明里取出第几页、是不是备注，再到文件里取那张幻灯片的标题，界面拼成
「第 2 张幻灯片」+ 灰字「标题「项目概况」」，原来的说明放进悬停。只做显示，不碰译文。
"""

from __future__ import annotations

import re
from pathlib import Path

from loguru import logger

PPTX_SUFFIXES = frozenset({".pptx", ".pptm", ".ppsx", ".potx"})
_SLIDE_RE = re.compile(r"^第 (\d+) 页(备注)?(?:\s*·|$)")
# 说明末尾的「第 3 段」「第 2 行第 1 列」：同一张幻灯片上几条复核项靠它区分。
_DETAIL_RE = re.compile(r"第 (\d+) 段$|第 (\d+) 行第 (\d+) 列$")


class SlideTitles:
    """每份文件的幻灯片标题只读一次（复核清单在任务进行中会重算好几次）。"""

    def __init__(self) -> None:
        self._titles: dict[Path, dict[int, str]] = {}

    def titles(self, path: Path) -> dict[int, str]:
        if path not in self._titles:
            from core.pptx_text import slide_titles

            try:
                self._titles[path] = slide_titles(path) if path.suffix.lower() in PPTX_SUFFIXES else {}
            except Exception as exc:  # noqa: BLE001 - 位置只是显示，读不了就不写标题
                logger.debug(f"[复核位置] 读不了幻灯片标题：{exc!r}")
                self._titles[path] = {}
        return self._titles[path]

    def position(self, path: Path | None, location: str) -> dict | None:
        """``location`` 是 PPT 的位置说明；不是「第 N 页」开头（母版、版式）返回 None。"""
        if path is None or Path(path).suffix.lower() not in PPTX_SUFFIXES:
            return None
        match = _SLIDE_RE.match(str(location or "").strip())
        if match is None:
            return None
        number = int(match.group(1))
        position: dict = {"kind": "slide", "slide": number}
        if match.group(2):
            position["notes"] = True
        detail = _DETAIL_RE.search(str(location).strip())
        if detail is not None:
            if detail.group(1):
                position["paragraph"] = int(detail.group(1))
            else:
                position["row"], position["column"] = int(detail.group(2)), int(detail.group(3))
        title = self.titles(Path(path)).get(number)
        if title:
            position["title"] = title
        return position
