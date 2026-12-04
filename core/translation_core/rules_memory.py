"""⑨ 进不进记忆库：几种走法共用的挑法（代码结构审查 2026-12-04：一道工序只写一份）。

各走法的 job 字段名一致的部分（``translations``、``remaining``、``review_accepted``、``review_drafts``）
在这里只写一次；走法自己才有的条件（CAD 的次数怎么数、按文件走的夹杂多种语言）留在各自的规则里。
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Mapping
from typing import Protocol

from loguru import logger

from core import tm_manager
from core.tm_hygiene import sanitize_tm_pairs, tm_hygiene_log_lines
from core.user_facing_errors import user_facing_reason


class _FinalJob(Protocol):
    @property
    def translations(self) -> Mapping[str, str]: ...
    @property
    def remaining(self) -> Collection[str]: ...
    @property
    def review_accepted(self) -> Collection[str]: ...
    @property
    def review_drafts(self) -> Collection[str]: ...


def final_for_session(job: _FinalJob) -> dict[str, str]:
    """R9.3 交给记忆库会话收尾的译文：还在用的、有译文的；复查后才采用的、写最后一版的这次照用，
    但不当作以后复用的标准译法，不交。"""
    translations = job.translations
    return {
        text: translations[text]
        for text in job.remaining
        if text in translations and text not in job.review_accepted and text not in job.review_drafts
    }


def final_text(finals: Mapping[str, str], source: str, fallback: str) -> str:
    """R9.1 入库以最终译文为准（修复、标题统一之后的版本）；最终表里没有或是空的，才用模型原样交回的。"""
    value = finals.get(source)
    return value if isinstance(value, str) and value.strip() else fallback


def store_pairs(
    pairs: Iterable[tuple[str, str]],
    *,
    lang_pair: str | None,
    target_lang: str,
    convention: str,
    heading_majority: str | None,
    max_len: int,
    engine_name: str,
    log: Callable[[str, str], None],
) -> int:
    """R9.1、R9.2：整句译文过入库口（``sanitize_tm_pairs``：仍带残留的不存，序号和标题写法跟全文统一）
    后存进一个语言对，返回存了几条。Excel、Word 原文语言不是「自动」时走这里。"""
    hygiene = sanitize_tm_pairs(
        pairs, target_lang=target_lang, convention=convention, heading_majority=heading_majority
    )
    for level, message in tm_hygiene_log_lines(hygiene):
        log(level, message)
    # 原文语言不是「自动」时语言对一定有（自动走逐段定语言对那条路），这里跟搬过来之前一样直接传。
    return tm_manager.insert_batch(
        list(hygiene.pairs), lang_pair, max_len, engine_name, sync_reverse=False  # pyright: ignore[reportArgumentType]
    )


def write_memory_safely(write: Callable[[], int]) -> tuple[int, str | None]:
    """写记忆库不许弄死任务：此刻模型已全部付费返回、文件还没写，词库写不进去（典型：记忆库页长写入
    占着锁）只换成一句给用户看的提示，返回（存了几条, 提示）。"""
    try:
        return write(), None
    except Exception as exc:  # noqa: BLE001 - never lose finished work
        logger.warning(f"记忆库写入失败原始错误：{exc!r}")
        return 0, "记忆库写入失败。本次译文不受影响，但该批译文未保存到记忆库：" + user_facing_reason(
            exc, fallback="记忆库暂时无法写入。"
        )
