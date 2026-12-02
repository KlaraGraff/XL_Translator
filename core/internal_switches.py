"""Internal on/off switches for the translation upgrade (design doc §13.1).

These are not user settings.  Each new behaviour of the upgrade ships behind
one switch so it can be turned back off without a code change if it misbehaves
in the field.  The default is what ships; the environment variable
``TRANSLATOR_SWITCH_<NAME>`` (``1/0``, ``on/off``, ``true/false``) overrides it
for tests, measurements and emergency rollback.
"""

from __future__ import annotations

import os

# 并发回升（工作包 1.1）：maple 2026-12-02 定为默认开。
CONCURRENCY_RECOVERY = "concurrency_recovery"
# 常驻连接、线路记录用着就续期、首个请求不再独占线路（工作包 1.5，core.http_pool）。
PERSISTENT_TRANSPORT = "persistent_transport"
# 有序组批：待译文字按原文先后、按章节 / 表格区分批（工作包 2a，core.unit_order）。
# 尺子证明不变差后默认开（2026-12-02，细则 4.4 执行记录）。
ORDERED_BATCHING = "ordered_batching"
# 有序组批里，放不进一批的把握「高」的表按列排（关掉就一律按行；实验 E3 定）。
ORDERED_COLUMNS = "ordered_columns"
# 带编号返回：请求每条带编号、返回编号到译文的对照，缺哪条只补哪条（工作包 2b，core.numbered_batch）。
NUMBERED_RETURN = "numbered_return"
# 带编号返回时，兼容 OpenAI 的接口加「只返回 JSON」参数（细则 5.4；实验 E1 定要不要）。
JSON_OUTPUT = "json_output"

_DEFAULTS: dict[str, bool] = {
    CONCURRENCY_RECOVERY: True,
    PERSISTENT_TRANSPORT: True,
    ORDERED_BATCHING: True,
    ORDERED_COLUMNS: True,
    NUMBERED_RETURN: False,
    JSON_OUTPUT: False,
}

_TRUE = {"1", "true", "on", "yes"}
_FALSE = {"0", "false", "off", "no"}


def env_name(name: str) -> str:
    return f"TRANSLATOR_SWITCH_{name.upper()}"


def is_enabled(name: str) -> bool:
    """Return whether the internal switch ``name`` is on right now."""
    raw = str(os.environ.get(env_name(name), "") or "").strip().casefold()
    if raw in _TRUE:
        return True
    if raw in _FALSE:
        return False
    return _DEFAULTS.get(name, False)
