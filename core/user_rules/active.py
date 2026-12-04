"""这一次任务用哪一份「我的规则」：一个随任务线程走的 ContextVar。

单独放一个不引用别的模块的文件：``core.call_ledger`` 把它和账本一起带进任务线程、线程池
（``carry_meter``），各格式不用自己传。
"""

from __future__ import annotations

from contextvars import ContextVar
from typing import Any

#: 值是 ``core.user_rules.session.RuleSession`` 或 None。
ACTIVE_RULES: ContextVar[Any] = ContextVar("user_rules_session", default=None)


def kept_by_user_rules(text: str) -> bool:
    """这一次任务里，这段文字是否按「我的规则」原样保留（各格式的「未译源文」判断用）。"""
    session = ACTIVE_RULES.get()
    if session is None or not text:
        return False
    return session.keeps_source(text) or session.keeps_source(str(text).strip())
