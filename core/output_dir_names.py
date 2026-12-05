"""程序自己建的输出文件夹叫什么、怎么认出来。

新建的文件夹名跟界面语言走（maple 2026-12-05）：

- 中文：``资料_翻译输出_20261205_221500``
- 繁體：``资料_翻譯輸出_20261205_221500``
- English：``资料_Translation_20261205_221500``
- Français：``资料_Traduction_20261205_221500``

认文件夹时四种都认，所以换了界面语言，续译、跳过旧输出、清理空文件夹照常。
中文「_翻译输出_」照旧只看名字里有没有这一段（老文件夹、批量文件夹都这么认）；
其他三种名字是普通单词，用户自己的文件夹也可能带，所以要求后面紧跟时间
``_YYYYMMDD_HHMMSS``（同一秒重名时再带 ``_2``、``_3``）。
"""

from __future__ import annotations

import re

# 老名字，也是中文界面的名字。只在这里写一次，其他地方用下面的函数。
LEGACY_OUTPUT_DIR_LABEL = "翻译输出"
LEGACY_OUTPUT_DIR_MARKER = f"_{LEGACY_OUTPUT_DIR_LABEL}_"

OUTPUT_DIR_LABELS: dict[str, str] = {
    "zh": LEGACY_OUTPUT_DIR_LABEL,
    "zh-Hant": "翻譯輸出",
    "en": "Translation",
    "fr": "Traduction",
}

_STAMP = r"\d{8}_\d{6}(?:_\d+)?"
_LOCALIZED_LABELS = tuple(label for label in OUTPUT_DIR_LABELS.values() if label != LEGACY_OUTPUT_DIR_LABEL)
_LOCALIZED_NAME_RE = re.compile(
    "_(?:" + "|".join(re.escape(label) for label in _LOCALIZED_LABELS) + r")_" + _STAMP + "$"
)
_TIMESTAMP_RE = re.compile(
    "_(?:" + "|".join(re.escape(label) for label in OUTPUT_DIR_LABELS.values()) + r")_(\d{8}_\d{6})(?:_\d+)?$"
)


def current_ui_language() -> str:
    """设置里存的界面语言；读不到就按中文。只读文件、不做迁移，很便宜。"""
    try:
        from settings import UI_LANGUAGES, _raw_settings_payload

        payload = _raw_settings_payload() or {}
        appearance = payload.get("appearance")
        value = appearance.get("ui_language") if isinstance(appearance, dict) else None
        return value if isinstance(value, str) and value in UI_LANGUAGES else "zh"
    except Exception:
        return "zh"


def output_dir_label(ui_language: str | None = None) -> str:
    language = ui_language if ui_language is not None else current_ui_language()
    return OUTPUT_DIR_LABELS.get(language, LEGACY_OUTPUT_DIR_LABEL)


def output_dir_marker(ui_language: str | None = None) -> str:
    """新建文件夹名中间那一段，如 ``_Translation_``。"""
    return f"_{output_dir_label(ui_language)}_"


def is_generated_output_dir_name(name: str) -> bool:
    """这个文件夹名是不是程序自己建的输出文件夹（任一界面语言建的都算）。"""
    if LEGACY_OUTPUT_DIR_MARKER in name:
        return True
    return bool(_LOCALIZED_NAME_RE.search(name))


def is_under_generated_output_dir(parts) -> bool:
    """路径的某一段是输出文件夹（``Path.parts`` 或任意字符串序列）。"""
    return any(is_generated_output_dir_name(part) for part in parts)


def generated_output_dir_prefixes(root_name: str) -> tuple[str, ...]:
    """源文件夹 ``root_name`` 的输出文件夹名可能的开头，四种语言各一个。"""
    return tuple(f"{root_name}_{label}_" for label in OUTPUT_DIR_LABELS.values())


def generated_output_dir_timestamp(name: str) -> str | None:
    """名字末尾的 ``YYYYMMDD_HHMMSS``；不是这种名字时返回 None。"""
    match = _TIMESTAMP_RE.search(name)
    return match.group(1) if match else None
