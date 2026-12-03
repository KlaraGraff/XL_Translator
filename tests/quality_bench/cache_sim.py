"""用假模型抓下来的请求（QUALITY_BENCH_CAPTURE）模拟 OpenAI 式前缀缓存，看每道工序能命中多少。

规则照 OpenAI 公开的做法：同一模型、同一 prompt_cache_key 的请求，和之前某次请求开头一字不差的那段算命中；
不到 1024 tokens 不缓存，之后按 128 tokens 一档。不算过期（同一任务几分钟内跑完）。

    python -m tests.quality_bench.cache_sim CAPTURE.jsonl [--show-diff PURPOSE]
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict

try:
    import tiktoken

    _ENC = tiktoken.get_encoding("o200k_base")

    def tokens(text: str) -> list[int]:
        return _ENC.encode(text, disallowed_special=())
except ImportError:  # 没装 tiktoken：按字粗算（中文一字约一 token）
    def tokens(text: str) -> list[int]:
        return [ord(c) for c in text]

MIN_PREFIX = 1024
STEP = 128


def _content(value) -> str:
    if isinstance(value, list):
        return "".join(str(part.get("text") or "") for part in value if isinstance(part, dict))
    return str(value or "")


def prompt_of(row: dict) -> tuple[str, str]:
    messages = row.get("messages") or []
    system = "".join(_content(m.get("content")) for m in messages if m.get("role") == "system")
    user = "".join(_content(m.get("content")) for m in messages if m.get("role") != "system")
    if row.get("instructions"):
        system = str(row["instructions"])
    return system, user


def purpose_of(system: str, user: str) -> str:
    head = system.strip().splitlines()[0] if system.strip() else user.strip()[:40]
    return head[:48]


def _common(a: list[int], b: list[int]) -> int:
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


def simulate(rows: list[dict]):
    seen: dict[tuple, list[list[int]]] = defaultdict(list)
    stats: dict[str, dict] = defaultdict(lambda: {"requests": 0, "input": 0, "cached": 0, "system": 0, "stable_max": 0})
    for row in rows:
        system, user = prompt_of(row)
        # 角色标记也算进前缀：system、user 中间隔开，免得 system 末尾和 user 开头拼出假的共同前缀。
        toks = tokens("<|system|>" + system + "<|user|>" + user)
        key = (row.get("model"), row.get("prompt_cache_key"))
        best = max((_common(toks, prev) for prev in seen[key]), default=0)
        cached = 0 if best < MIN_PREFIX else (best // STEP) * STEP
        seen[key].append(toks)
        p = purpose_of(system, user)
        s = stats[p]
        s["requests"] += 1
        s["input"] += len(toks)
        s["cached"] += cached
        s["system"] += len(tokens(system))
        s["stable_max"] = max(s["stable_max"], best)
        s.setdefault("models", set()).add(row.get("model"))
    return stats


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("capture")
    args = parser.parse_args(argv)
    with open(args.capture, encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream if line.strip()]
    rows.sort(key=lambda r: r.get("at") or 0)
    stats = simulate(rows)
    total_in = sum(s["input"] for s in stats.values())
    total_cached = sum(s["cached"] for s in stats.values())
    print(f"请求 {len(rows)} 次，输入 {total_in:,} tokens，模拟命中 {total_cached:,}（{total_cached * 100 / max(1, total_in):.0f}%）\n")
    print("| 工序（system 第一行） | 模型 | 次数 | 平均输入 | 平均 system | 最长共同前缀 | 命中率 |")
    print("|---|---|---|---|---|---|---|")
    for p, s in sorted(stats.items(), key=lambda kv: -kv[1]["input"]):
        print(f"| {p} | {','.join(sorted(map(str, s['models'])))} | {s['requests']} | {s['input'] // s['requests']:,} | "
              f"{s['system'] // s['requests']:,} | {s['stable_max']:,} | {s['cached'] * 100 / max(1, s['input']):.0f}% |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
