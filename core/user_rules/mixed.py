"""「我的规则」在混合语言那条路上（``core.mixed_language.translate_mixed_language_texts``）。

原文里夹着外文的段落不走翻译主函数，而是单独按结构化动作翻。这里用同一份规则：
保留原文的不送；受保护片段不遮标记（会干扰判断外文片段），改为在提示里点名，译后核对；
附加要求接在提示后面；核对不过、片段没保住的按「拿不准」处理（原样保留并标需复核）。
「免于复核」在 ``_check_mixed_result`` 里放行。
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from core.user_rules.session import KEEP_LIST_HINT, RuleSession


def run(session: RuleSession, texts: list[str], plain: Callable[..., dict], system_prompt: str, kwargs: dict[str, Any]) -> dict:
    from core.mixed_language import MIXED_ACTION_TRANSLATE, MixedLanguageResult, _uncertain_result
    from core.prompt_cache import append_batch_block

    send, kept = session.split_kept(list(texts))
    lines = session.requirements_for(send)
    fragments = session.note_protected(send)
    if fragments:
        lines = [KEEP_LIST_HINT.format("、".join(fragments)), *lines]
    if lines:
        system_prompt = append_batch_block(system_prompt, "【用户规则】\n" + "\n".join(f"- {line}" for line in lines))
    results: dict[str, MixedLanguageResult] = plain(send, system_prompt=system_prompt, **kwargs) if send else {}

    translated = {source: result.translation for source, result in results.items() if result.has_translation}
    lost = session.verify_protected(translated)
    reset: dict[str, str] = {}
    for source, translation in translated.items():
        if source in lost:
            continue
        problem = session.check(source, translation)
        if problem:
            reset[source] = problem
    session.note_check_failures(reset)
    for source, reason in {**lost, **reset}.items():
        results[source] = _uncertain_result(source, note=reason)
    for source in kept:
        results[source] = MixedLanguageResult(
            source=source, action=MIXED_ACTION_TRANSLATE, translation=source, accepted_by="user_rules"
        )
    return results
