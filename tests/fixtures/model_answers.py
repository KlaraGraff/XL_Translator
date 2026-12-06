"""假模型回答两种请求格式都用得上的小工具（工作包 2b 起有了带编号返回）。

旧格式：请求是字符串数组，回答是等长的字符串数组。
带编号：请求是 ``[{"id", "text"}]``，回答是 ``{id: 译文}``。
"""

from __future__ import annotations

import json
from typing import Any


def texts_of(payload: Any) -> list[str]:
    """请求里的原文，两种格式都按先后给。``payload`` 可以是 JSON 字符串。"""
    if isinstance(payload, str):
        payload = json.loads(payload)
    return [item["text"] if isinstance(item, dict) else item for item in payload]


def reply(payload: Any, values: list[Any]) -> str:
    """按请求的格式回答：``values`` 和原文一一对应。"""
    if isinstance(payload, str):
        payload = json.loads(payload)
    if payload and isinstance(payload[0], dict):
        return json.dumps({item["id"]: value for item, value in zip(payload, values)}, ensure_ascii=False)
    return json.dumps(list(values), ensure_ascii=False)
