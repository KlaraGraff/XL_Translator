"""译文长度异常：送模型复查，不直接判错（工作包 2b，细则 5.3 第一行）。

带编号返回以后，模型把两条并成一条时，缺的那条会单独补问，但吞了它的那条译文明显变长；
漏译大半句的，译文明显变短。这两种按位置对应时会让整批作废重发，现在不会了，所以加
这一条检查兜底：译文的折算字数超过原文的 4 倍、或不到 1/6，交给模型复查意思是否一致。

只送复查，不判错：复查说一致就采用；复查不了（引擎不支持对话、出错、停止）就照用原译文，
不恢复成原文。短格子（「合」→「Closing」）天然差几倍，所以两头都有最少字数。
"""

from __future__ import annotations

from core.call_ledger import folded_length

# 【初始值】细则 5.3：超过 4 倍或不到 1/6。
MAX_RATIO = 4.0
MIN_RATIO = 1 / 6
# 折算字数少于这个数的不查：短格子译出来差几倍是常事。【初始值】
MIN_FOLDED = 12


def length_anomaly(source: str, translation: str) -> str:
    """长度异常返回给复查模型看的一句话，正常返回空串。"""
    src = folded_length(str(source or "").strip())
    out = folded_length(str(translation or "").strip())
    if not src or not out:
        return ""
    if out >= MIN_FOLDED and out > MAX_RATIO * src:
        return "译文比原文长出很多，请确认没有混进别的句子的内容、也没有重复"
    if src >= MIN_FOLDED and out < MIN_RATIO * src:
        return "译文比原文短很多，请确认没有漏译"
    return ""
