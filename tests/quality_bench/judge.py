"""Blind comparison (design 1.2 item 4): a judge model picks the better of two
translations of the same unit without knowing which run is which.

Every pair is asked twice, in both orders.  Only an answer that survives the
swap counts as a win; anything else is a tie, which cancels the judge's
habit of preferring one position.  Identical translations are ties without a
call.  A pair whose two calls did not both come back is ``error`` and is left
out of the score (design 1.4: failed requests do not count as quality).
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed

from tests.quality_bench.spec import normalize

JUDGE_SYSTEM = (
    "你是资深的专业译审，负责在两个译文中选出更好的一个。评判标准按先后：\n"
    "1. 忠实准确第一：意思、数字、单位、否定、指代对象、术语是否和原文及上下文一致。"
    "漏译、错译、加进原文没有的内容（包括把上下文里的内容写进译文）都是严重错误。\n"
    "2. 其次是符合该领域的习惯说法、通顺自然。\n"
    "不要因为译文更长、更华丽或解释更多而加分。上下文只帮助理解原文，不是要翻译的内容。"
    "两个译文质量相当、或各有轻重相当的问题时，判「平」。\n"
    "严格只输出 JSON 数组，每条一个对象："
    '{"id": "条目编号", "better": "1" 或 "2" 或 "平", "reason": "不超过 30 字的理由"}。'
    "数组长度和条目数一致，不要输出别的内容。"
)

_LANG = {"zh": "中文", "en": "英文", "fr": "法文"}


def _user_message(batch: list[dict], flipped: bool) -> str:
    parts = []
    for item in batch:
        first, second = (item["new"], item["old"]) if flipped else (item["old"], item["new"])
        parts.append(
            "\n".join(
                [
                    (
                        f"【条目 {item['id']}】{_LANG.get(item['source_lang'], item['source_lang'])}译"
                        f"{_LANG.get(item['target'], item['target'])}"
                    ),
                    f"上下文（只供理解，不需翻译）：\n{item['context'] or '（无）'}",
                    f"原文：{item['source']}",
                    f"译文1：{first}",
                    f"译文2：{second}",
                ]
            )
        )
    return "\n\n".join(parts)


def _parse(raw: str, ids: list[str]) -> dict[str, tuple[str, str]]:
    text = str(raw or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text[text.find("[") :] if "[" in text else text
    start, end = text.find("["), text.rfind("]")
    if start < 0 or end < start:
        return {}
    try:
        payload = json.loads(text[start : end + 1])
    except ValueError:
        return {}
    out: dict[str, tuple[str, str]] = {}
    for entry in payload if isinstance(payload, list) else []:
        if not isinstance(entry, dict):
            continue
        # The judge sometimes echoes the label ("条目 1") or the side ("译文2"):
        # keep only the number.
        key = "".join(re.findall(r"\d+", str(entry.get("id") or "")))
        better = str(entry.get("better") or "").strip()
        if "平" in better or better.lower() in ("tie", "same", "equal"):
            better = "平"
        else:
            better = "".join(re.findall(r"[12]", better)) if len(re.findall(r"\d", better)) == 1 else better
        if key in ids and better in ("1", "2", "平"):
            out[key] = (better, str(entry.get("reason") or "").strip()[:200])
    return out


def _side(answer: str | None, flipped: bool) -> str | None:
    """Map '1'/'2'/'平' back to old/new/tie."""
    if answer is None:
        return None
    if answer == "平":
        return "tie"
    first_is_new = flipped
    return ("new" if first_is_new else "old") if answer == "1" else ("old" if first_is_new else "new")


#: Each call is tried this many times before its items are asked one by one.
ATTEMPTS = 3


def _ask(chat, numbered: list[dict], flipped: bool, log) -> dict[str, tuple[str, str]]:
    """One order of one batch; retried until every item has an answer or attempts run out."""
    ids = [x["id"] for x in numbered]
    answers: dict[str, tuple[str, str]] = {}
    for attempt in range(1, ATTEMPTS + 1):
        try:
            raw = chat(JUDGE_SYSTEM, _user_message(numbered, flipped))
        except Exception as error:  # noqa: BLE001 - logged; the pair becomes an error if it never answers
            if log:
                log(f"  judge call failed (attempt {attempt}): {type(error).__name__}: {str(error)[:200]}")
            continue
        answers.update(_parse(raw, ids))
        if all(i in answers for i in ids):
            break
        if log:
            log(f"  judge answer incomplete (attempt {attempt}): {str(raw)[:200]!r}")
    return answers


def _judge_batch(batch: list[dict], chat, log) -> list[tuple[dict, dict]]:
    """Both orders for a batch; items still unanswered are asked one at a time."""
    numbered = [{**item, "id": str(i + 1)} for i, item in enumerate(batch)]
    answers = {flipped: _ask(chat, numbered, flipped, log) for flipped in (False, True)}
    out = []
    for original, item in zip(batch, numbered, strict=True):
        first = answers[False].get(item["id"])
        second = answers[True].get(item["id"])
        if (first is None or second is None) and len(batch) > 1:
            single = {**item, "id": "1"}
            if first is None:
                first = _ask(chat, [single], False, log).get("1")
            if second is None:
                second = _ask(chat, [single], True, log).get("1")
        a = _side(first[0] if first else None, False)
        b = _side(second[0] if second else None, True)
        if a is None or b is None:
            winner = "error"
        elif a == b:
            winner = a
        else:
            winner = "tie"
        out.append((original, {
            "winner": winner,
            "answers": [a, b],
            "reasons": [first[1] if first else "", second[1] if second else ""],
        }))
    return out


def pair_key(item: dict) -> str:
    digest = hashlib.sha256(f"{item['old']}\x00{item['new']}".encode()).hexdigest()[:16]
    return f"{item['key']}#{digest}"


def judge_pairs(
    pairs: list[dict],
    chat: Callable[[str, str], str],
    *,
    batch_size: int = 5,
    cache: dict[str, dict] | None = None,
    on_progress: Callable[[int, int], None] | None = None,
    log: Callable[[str], None] | None = None,
    workers: int = 8,
) -> dict[str, dict]:
    """``pairs``: dicts with key, source, context, source_lang, target, old, new.

    Returns ``{key: {"winner": "new"|"old"|"tie"|"error", "answers": [...]}}``.
    ``cache`` (keyed by ``pair_key``) is read and filled so a rerun only asks
    about pairs whose translations changed.
    """
    cache = cache if cache is not None else {}
    result: dict[str, dict] = {}
    todo: list[dict] = []
    for item in pairs:
        if item["old"] is None or item["new"] is None:
            continue
        if normalize(item["old"]) == normalize(item["new"]):
            result[item["key"]] = {"winner": "tie", "answers": ["same"]}
            continue
        cached = cache.get(pair_key(item))
        if cached and cached.get("winner") != "error":
            result[item["key"]] = cached
            continue
        todo.append(item)
    batches = [todo[i : i + batch_size] for i in range(0, len(todo), batch_size)]
    # Batches are independent: ask several at once (the judge model is slow), and
    # collect the answers here in the calling thread so result/cache stay simple.
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = [pool.submit(_judge_batch, batch, chat, log) for batch in batches]
        for n, future in enumerate(as_completed(futures), 1):
            for item, entry in future.result():
                result[item["key"]] = entry
                cache[pair_key(item)] = entry
            if on_progress:
                on_progress(n, len(batches))
    return result
