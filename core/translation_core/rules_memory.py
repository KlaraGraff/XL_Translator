"""⑨ 进不进记忆库：几种走法共用的挑法（代码结构审查 2026-12-04：一道工序只写一份）。

各走法的 job 字段名一致的部分（``translations``、``remaining``、``review_accepted``、``review_drafts``）
在这里只写一次；走法自己才有的条件（CAD 的次数怎么数、按文件走的夹杂多种语言）留在各自的规则里。
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Protocol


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
