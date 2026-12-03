"""找反复出现的词：判断词两头的快写法与原写法结果完全相同（core.document_terms._free_edges）。"""

from __future__ import annotations

import random

from core import document_terms as dt
from core.internal_switches import DOCUMENT_TERMS_FAST, env_name

_WORDS = "基坑 开挖 土方 监理 工程师 混凝土 浇筑 钢筋 绑扎 项目部 审批 下一道 工序 合格 后方可 进行 电梯 机房".split()
_GLUE = ["，", "。", "的", "及", "（DN100）", " ", "\t", "3.5MPa", "A", "豈", "﫿", "㐀", "鿿", "ア", "가", ""]


def _texts(seed: int, count: int) -> list[str]:
    rng = random.Random(seed)
    texts = []
    for _ in range(count):
        parts = []
        for _ in range(rng.randint(1, 12)):
            parts.append(rng.choice(_WORDS))
            parts.append(rng.choice(_GLUE))
        texts.append("".join(parts))
    return texts


def test_free_edges_same_as_reference_for_every_term():
    for seed in range(6):
        texts = _texts(seed, 300)
        occurs: dict[str, list[int]] = {}
        for index, text in enumerate(texts):
            for term in dt._cjk_substrings(text):
                occurs.setdefault(term, []).append(index)
        checked = 0
        for term, where in occurs.items():
            if len(where) < 2:
                continue
            assert dt._free_edges(term, texts, where) == dt._free_edges_reference(term, texts, where), term
            checked += 1
        assert checked > 200


def test_find_recurring_terms_same_with_switch_on_and_off(monkeypatch):
    for seed in range(4):
        texts = _texts(100 + seed, 400)
        monkeypatch.setenv(env_name(DOCUMENT_TERMS_FAST), "1")
        fast = dt.find_recurring_terms(texts)
        monkeypatch.setenv(env_name(DOCUMENT_TERMS_FAST), "0")
        slow = dt.find_recurring_terms(texts)
        assert fast == slow
        assert fast
