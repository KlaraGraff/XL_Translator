"""Excel 复核项的「位置」第二行：这一格所在列的列名、所在行的行名。

复核表第一行照旧是「报价单 · B12」（单元格坐标本来就准）；第二行加上切表模块
（core/sheet_regions.py）认出来的表头：「列「Désignation」 · 行「Carrelage mural」」，
用户不用数列号也能在表里找到。认不出表头、或者把握低的表格区就不写——
宁可不写，也不能把别的表的表头安到这一格头上（sheet_regions 的原则）。

只做显示，不碰译文。先读原文件（表头是用户原来的写法；双语成品里表头是原文、译文挤在一格），
工作表名对不上（工作表名也翻译了）再读成品。任务收尾时同步做，所以太大的工作簿不读：
为一行灰字让用户多等几十秒不值得。
"""

from __future__ import annotations

import re
from pathlib import Path

from loguru import logger

_CELL_RE = re.compile(r"^\$?([A-Za-z]{1,3})\$?(\d{1,7})$")
_LABEL_LIMIT = 40
# 超过这么大的工作簿不读表头（只读方式也要把整张表过一遍，几十万行要等很久）。
_MAX_WORKBOOK_BYTES = 8 * 1024 * 1024


def _column_number(letters: str) -> int:
    number = 0
    for char in letters.upper():
        number = number * 26 + (ord(char) - 64)
    return number


def _clip(text: str) -> str:
    cleaned = " ".join(str(text or "").split())
    return cleaned if len(cleaned) <= _LABEL_LIMIT else f"{cleaned[: _LABEL_LIMIT - 1]}…"


def _headers_for(layout, row: int, col: int) -> dict:
    from core.sheet_regions import HIGH, MEDIUM, ROLE_DATA, ROLE_VALUE

    context = layout.context_for(row, col)
    if context.confidence not in (HIGH, MEDIUM) or context.role not in (ROLE_DATA, ROLE_VALUE):
        return {}
    sheet = layout.sheet

    def text_at(coord) -> str:
        if coord is None:
            return ""
        info = sheet.content(*coord)
        return _clip(info.text) if info is not None and info.kind == "text" else ""

    fields: dict = {}
    column = " / ".join(dict.fromkeys(filter(None, (text_at(coord) for coord in context.column_header))))
    if column:
        fields["column_header"] = column
    row_name = text_at(context.row_header) or text_at(context.row_title)
    if row_name and row_name != column:
        fields["row_header"] = row_name
    # 表单里这一格旁边（左边或上边）的标签：不是「行名」，单独一个键。
    label = text_at(context.label)
    if label and not fields:
        fields["label"] = label
    return fields


def attach_excel_positions(items: list[dict], workbooks: list[Path]) -> int:
    """给一份文件的复核项（``worksheet`` + ``cell``）补上 ``position``（就地改）。

    ``workbooks``：按先后试的工作簿（原文件、成品）；第一份里找得到这个工作表的就用它。
    只读有复核项的那几个工作表。返回补上了几条。"""
    from core.sheet_regions import detect_regions, read_workbook_grids

    wanted: dict[str, list[tuple[dict, int, int]]] = {}
    for item in items:
        if not isinstance(item, dict) or item.get("position"):
            continue
        match = _CELL_RE.match(str(item.get("cell") or "").strip())
        sheet = str(item.get("worksheet") or "")
        if match is None or not sheet:
            continue
        wanted.setdefault(sheet, []).append((item, int(match.group(2)), _column_number(match.group(1))))
    if not wanted:
        return 0
    attached = 0
    for path in workbooks:
        if not wanted:
            break
        if path is None or not Path(path).exists() or Path(path).suffix.lower() not in {".xlsx", ".xlsm"}:
            continue
        if Path(path).stat().st_size > _MAX_WORKBOOK_BYTES:
            logger.debug(f"[复核位置] {Path(path).name} 太大，不读表头")
            continue
        try:
            grids = read_workbook_grids(path, sheets=set(wanted))
        except Exception as exc:  # noqa: BLE001 - 位置只是显示，读不了就不写第二行
            logger.debug(f"[复核位置] 读不了 {Path(path).name}：{exc!r}")
            continue
        for name, grid in grids:
            entries = wanted.pop(name, None)
            if not entries:
                continue
            try:
                layout = detect_regions(grid)
            except Exception as exc:  # noqa: BLE001 - 同上
                logger.debug(f"[复核位置] 切表失败：{exc!r}")
                continue
            for item, row, col in entries:
                fields = _headers_for(layout, row, col)
                if fields:
                    item["position"] = {"kind": "cell", **fields}
                    attached += 1
    return attached
