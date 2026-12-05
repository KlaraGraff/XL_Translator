"""改过的译文怎么进记忆库（maple 2026-12-05 定）。

- 短的（不超过记忆库的「最长字数」，默认 25）：存成手动维护、始终采用——以后整段相同或在句中出现都按它译；
- 长句：只存成「仅整段复用」——一模一样的整句再出现才直接用，不进别的句子的提示和核对；
- 选了「保留原文」的不存。

CAD 对照表以前把所有修改（含长句）都存成始终采用，长句会被当成词条塞进别的句子的提示里，一并改成这条规则。
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from loguru import logger

from core import tm_manager
from core.review_edit.store import CONFIRMED, KEEP_SOURCE

_CJK_RE = re.compile(r"[㐀-䶿一-鿿]")


def memory_pair(source_text: str, source_lang: str, target_lang: str) -> str | None:
    """这条修改存进记忆库时用的语言对；原文语种判断不出来时不存（返回 None）。"""
    target = str(target_lang or "").strip()
    source = str(source_lang or "").strip()
    if not target:
        return None
    if not source or source == "auto":
        if _CJK_RE.search(source_text):
            source = "zh"
        else:
            from core.text_language import latin_language_scores

            scores = {lang: score for lang, score in latin_language_scores(source_text).items() if score > 0}
            if not scores:
                return None
            source = max(scores, key=lambda lang: scores[lang])
    if source.split("-", 1)[0].lower() == target.split("-", 1)[0].lower():
        return None
    return f"{source}-{target}"


def usage_for(source: str, max_len: int) -> str:
    """短的始终采用，长句仅整段复用。"""
    return tm_manager.USAGE_ALWAYS if len(source.strip()) <= max(1, int(max_len)) else tm_manager.USAGE_SEGMENT


def remember(
    pairs: Iterable[tuple[str, str]],
    *,
    source_lang: str,
    target_lang: str,
    max_len: int,
) -> int:
    """把改过的译文存进记忆库，返回存进去几条。存不进去不影响写回。"""
    count = 0
    try:
        tm_manager.init_db()
        for source, target in pairs:
            source, target = str(source or "").strip(), str(target or "").strip()
            if not source or not target or target in (KEEP_SOURCE, CONFIRMED) or target == source:
                continue
            pair = memory_pair(source, source_lang, target_lang)
            if pair is None:
                continue
            result = tm_manager.insert_manual_entry_detailed(source, target, pair, usage=usage_for(source, max_len))
            if result.status in {"written", "unchanged"}:
                count += 1
    except Exception as exc:  # noqa: BLE001 - 记忆库出错不能让写回失败
        logger.warning(f"[复核译文] 修改未能存进记忆库：{exc!r}")
    return count


def current_max_len() -> int:
    """记忆库设置里的「短词」长度上限；读不到设置按默认值。"""
    try:
        from settings import load_settings

        return int(load_settings().tm.max_len)
    except Exception:  # noqa: BLE001 - 读不到设置按默认值
        from config import DEFAULT_MAX_LEN

        return int(DEFAULT_MAX_LEN)
