"""拖进窗口的配置文件：按后缀认类型、读出内容，交给界面弹和导入按钮相同的预览。

只看后缀和内容，不看文件名：文件名谁都能改，后缀是我们导出时定的，内容里还有 ``type``
等字段兜底。几种配置各有一个后缀；以前导出的 ``.json`` 没有专属后缀，只能按内容认。

内容格式和以前完全一样（仍是 JSON），换的只是后缀，所以旧版本只要导入框肯选这个后缀
就能读。模型配置的 ``.xltcfg`` 从 9.2.5 起导入框就接受，其余几种只在本版及以后。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from loguru import logger

from core.document_config import DOCUMENT_CONFIG_EXPORT_TYPE
from core.model_config import MODEL_CONFIG_EXPORT_TYPE
from core.user_rules.model import FORMAT_NAME as RULES_FORMAT

# 内容类型。翻译参数和提示词是同一种内容（提示词文件只带其中几项），导入走同一条路。
KIND_MODEL = "model"
KIND_DOCUMENT = "document"
KIND_TM_FULL = "tm_full"
KIND_TM_PAIR = "tm_pair"
KIND_RULES = "rules"  # 我的规则的规则包

# 后缀（小写、不带点）→ 应有的内容类型。界面 ui/src/config-drop.ts 有同一张表，
# 用来在拖入时先把配置文件挑出来；两边改一处必须改另一处（tests/test_config_file_detect.py 会比对）。
CONFIG_SUFFIX_KINDS: dict[str, str] = {
    "xltcfg": KIND_MODEL,
    "xltparams": KIND_DOCUMENT,
    "xltprompt": KIND_DOCUMENT,
    "xltmem": KIND_TM_FULL,
    "xltpair": KIND_TM_PAIR,
    "xltrules": KIND_RULES,
}
# 旧版导出的后缀：没有专属后缀，只能按内容认。
LEGACY_SUFFIX = "json"

TM_FULL_FORMAT = "tm-full-v1"

# 完整记忆库备份可能很大；再大就不是我们导出的配置了，免得把整个文件读进内存。
MAX_CONFIG_BYTES = 512 * 1024 * 1024

ERROR_NOT_CONFIG = "not_config"  # 读得出来，但不是本软件导出的配置
ERROR_MISMATCH = "mismatch"  # 后缀说是一种，内容是另一种
ERROR_UNREADABLE = "unreadable"  # 找不到、读不了、不是合法 JSON
ERROR_TOO_LARGE = "too_large"


@dataclass
class ConfigFileInfo:
    path: str
    name: str
    suffix: str
    # 认出来的内容类型；认不出时为空。
    kind: str = ""
    # 后缀要求的类型（.json 为空）。类型不符时界面用它说「这是 X 文件，但内容是 Y」。
    expected: str = ""
    error: str = ""
    payload: dict[str, Any] | None = field(default=None)


def suffix_of(path: str | Path) -> str:
    return Path(str(path)).suffix.lower().lstrip(".")


def is_config_suffix(path: str | Path) -> bool:
    return suffix_of(path) in CONFIG_SUFFIX_KINDS


def _own_tm_entries(payload: dict[str, Any]) -> bool:
    """本软件导出的单语言对记忆库：``entries`` 不空，每条都有原文和译文。"""
    entries = payload.get("entries")
    if not isinstance(entries, list) or not entries:
        return False
    return all(
        isinstance(entry, dict) and "source_text" in entry and "target_text" in entry
        for entry in entries
    )


def detect_content_kind(payload: Any) -> str:
    """按内容认是哪一种配置；不是本软件导出的配置返回空串。"""
    if not isinstance(payload, dict):
        return ""
    kind = payload.get("type")
    if kind == MODEL_CONFIG_EXPORT_TYPE:
        return KIND_MODEL
    if kind == DOCUMENT_CONFIG_EXPORT_TYPE:
        return KIND_DOCUMENT
    if payload.get("format") == RULES_FORMAT:
        return KIND_RULES
    if payload.get("format_version") == TM_FULL_FORMAT:
        return KIND_TM_FULL
    if _own_tm_entries(payload):
        return KIND_TM_PAIR
    return ""


def _load_json(raw: bytes) -> Any:
    try:
        return json.loads(raw.decode("utf-8-sig"))
    except UnicodeDecodeError:
        # 被编辑器另存成 UTF-16 之类：json 自己会按 BOM 认编码。
        return json.loads(raw)


def inspect_config_file(path: str) -> ConfigFileInfo:
    source = Path(str(path)).expanduser()
    suffix = suffix_of(source)
    info = ConfigFileInfo(path=str(path), name=source.name, suffix=suffix)
    info.expected = CONFIG_SUFFIX_KINDS.get(suffix, "")
    try:
        size = source.stat().st_size
        if size > MAX_CONFIG_BYTES:
            info.error = ERROR_TOO_LARGE
            return info
        payload = _load_json(source.read_bytes())
    except (OSError, ValueError) as exc:
        logger.debug(f"拖入的配置文件读不出来：{source.name}：{exc}")
        info.error = ERROR_UNREADABLE if info.expected else ERROR_NOT_CONFIG
        return info
    info.kind = detect_content_kind(payload)
    if not info.kind:
        info.error = ERROR_NOT_CONFIG
    elif info.expected and info.kind != info.expected:
        info.error = ERROR_MISMATCH
    else:
        info.payload = payload
    return info
