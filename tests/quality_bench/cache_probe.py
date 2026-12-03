"""提示词缓存探针（缓存统一优化）：中转站对 gpt-6-luna / gpt-6.2-sol 到底缓不缓存、怎么报命中。

每组：同一段很长的固定 system（约 3000 tokens），连发几次，每次 user 不同，打印服务商返回的 usage 原样。
组合：两把 key × chat 流式 / chat 非流式 / Responses × 带不带 prompt_cache_key。
另有「固定段长度」一组：固定段 600 / 1100 / 2000 tokens 各连发 3 次，看门槛。
只打印模型名和 usage，不打印密钥和地址。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import time

import httpx

# 一段确定的、像翻译规则的长文字（每次运行都一样，前后各次请求一字不差）。
_RULE = (
    "第{n}条：译文必须忠实、完整地表达原文含义，不得增译、漏译；专有名词、型号、标准编号、单位、数字"
    "与原文保持一致；表格中的短语按术语译，不加句号；原文已是目标语言的内容原样返回。Rule {n}: keep "
    "numbers, units, codes and standard references exactly as in the source; never add explanations.\n"
)


def fixed_system(tokens: int) -> str:
    # 一条规则约 110 tokens。
    count = max(1, tokens // 110)
    return "You are a professional technical translator.\n" + "".join(_RULE.format(n=i) for i in range(1, count + 1))


def _usage_from_sse(lines) -> dict | None:
    usage = None
    for line in lines:
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if not data or data == "[DONE]":
            continue
        try:
            event = json.loads(data)
        except ValueError:
            continue
        if isinstance(event.get("usage"), dict):
            usage = event["usage"]
        response = event.get("response")
        if isinstance(response, dict) and isinstance(response.get("usage"), dict):
            usage = response["usage"]
    return usage


def send(client: httpx.Client, base: str, key: str, model: str, mode: str, system: str, user: str,
         cache_key: str | None) -> tuple[dict | None, str, float]:
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    started = time.monotonic()
    if mode in {"chat-stream", "chat"}:
        body: dict = {"model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if mode == "chat-stream":
            body["stream"] = True
            body["stream_options"] = {"include_usage": True}
        url = base + "/chat/completions"
    else:
        body = {"model": model, "instructions": system, "store": False, "stream": True,
                "input": [{"role": "user", "content": [{"type": "input_text", "text": user}]}]}
        url = base + "/responses"
    if cache_key:
        body["prompt_cache_key"] = cache_key
    try:
        if body.get("stream"):
            with client.stream("POST", url, headers=headers, json=body, timeout=180) as response:
                if response.status_code >= 300:
                    response.read()
                    return None, f"HTTP {response.status_code}: {response.text[:200]}", time.monotonic() - started
                usage = _usage_from_sse(response.iter_lines())
        else:
            response = client.post(url, headers=headers, json=body, timeout=180)
            if response.status_code >= 300:
                return None, f"HTTP {response.status_code}: {response.text[:200]}", time.monotonic() - started
            usage = response.json().get("usage")
    except httpx.HTTPError as error:
        return None, f"{type(error).__name__}: {str(error)[:200]}", time.monotonic() - started
    return usage, "", time.monotonic() - started


def cached_of(usage: dict | None) -> tuple[int | None, int | None]:
    if not isinstance(usage, dict):
        return None, None
    total = usage.get("prompt_tokens", usage.get("input_tokens"))
    cached = None
    for k in ("prompt_tokens_details", "input_tokens_details"):
        d = usage.get(k)
        if isinstance(d, dict) and "cached_tokens" in d:
            cached = d.get("cached_tokens")
    if cached is None:
        cached = usage.get("prompt_cache_hit_tokens", usage.get("cache_read_input_tokens", usage.get("cached_tokens")))
    return total, cached


def burst(base: str, keys: dict, run_tag: str, size: int = 8) -> None:
    """同时发 size 个同前缀请求（冷），对比「先发一个、等它出第一个字、再发其余」（预热）。"""
    import threading

    print("\n## 同时发：冷启动 vs 先预热一个\n")
    print("| 模型 | 做法 | 请求数 | 输入合计 | 命中合计 | 命中率 | 用时 |")
    print("|---|---|---|---|---|---|---|")
    for model, key in keys.items():
        for primed in (False, True):
            system = f"[burst {run_tag} {model} {primed}]\n" + fixed_system(3000)
            ck = f"xlt-burst-{run_tag}-{model}-{primed}"
            results: list = []
            started = time.monotonic()

            def one(i: int) -> None:
                with httpx.Client() as client:
                    results.append(send(client, base, key, model, "chat-stream", system,
                                        f"Translate into Chinese: burst sentence {i} about valves.", ck))

            threads = [threading.Thread(target=one, args=(i,)) for i in range(size)]
            if primed:
                first_token = threading.Event()
                # 预热：第一个请求单独发，收到第一个字就放行其余（不等它答完）。
                def primer() -> None:
                    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
                    body = {"model": model, "stream": True, "stream_options": {"include_usage": True},
                            "prompt_cache_key": ck,
                            "messages": [{"role": "system", "content": system},
                                         {"role": "user", "content": "Translate into Chinese: primer sentence."}]}
                    usage = None
                    with httpx.Client() as client, client.stream("POST", base + "/chat/completions", headers=headers,
                                                                  json=body, timeout=180) as response:
                        lines = []
                        for line in response.iter_lines():
                            if line.startswith("data:") and '"content"' in line:
                                first_token.set()
                            lines.append(line)
                        usage = _usage_from_sse(lines)
                    first_token.set()
                    results.append((usage, "", 0.0))
                t0 = threading.Thread(target=primer)
                t0.start()
                first_token.wait(60)
                for t in threads[1:]:
                    t.start()
                for t in [t0, *threads[1:]]:
                    t.join()
            else:
                for t in threads:
                    t.start()
                for t in threads:
                    t.join()
            total = sum((cached_of(u)[0] or 0) for u, _, _ in results)
            cached = sum((cached_of(u)[1] or 0) for u, _, _ in results)
            print(f"| {model} | {'预热' if primed else '冷'} | {len(results)} | {total} | {cached} | "
                  f"{cached * 100 / max(1, total):.0f}% | {time.monotonic() - started:.1f}s |", flush=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--quick", action="store_true", help="只跑 chat 流式带 key 一组")
    parser.add_argument("--burst", action="store_true", help="只跑「同时发」一组：冷启动 vs 先预热一个")
    args = parser.parse_args(argv)
    base = os.environ["RELAY_BASE_URL"].rstrip("/")
    keys = {"gpt-6-luna": os.environ["RELAY_LUNA_API_KEY"], "gpt-6.2-sol": os.environ["RELAY_SOL_API_KEY"]}
    run_tag = hashlib.sha256(str(time.time()).encode()).hexdigest()[:8]
    if args.burst:
        for round_no in range(2):
            burst(base, keys, f"{run_tag}-{round_no}")
        return 0
    print(f"## 提示词缓存探针（{run_tag}）\n")
    print("| 模型 | 线路 | cache key | 固定段 | 第几次 | 输入 | 命中 | 秒 | usage 原样 |")
    print("|---|---|---|---|---|---|---|---|---|")
    modes = ["chat-stream"] if args.quick else ["chat-stream", "chat", "responses"]
    with httpx.Client(http2=False) as client:
        for model, key in keys.items():
            for mode in modes:
                for with_key in (True, False):
                    # 每组用不同的开头（带组名），免得上一组把缓存热好了。
                    system = f"[probe {run_tag} {model} {mode} {with_key}]\n" + fixed_system(3000)
                    ck = f"xlt-probe-{run_tag}-{mode}" if with_key else None
                    for i in range(args.repeats):
                        usage, error, secs = send(client, base, key, model, mode, system,
                                                  f"Translate into Chinese: sample sentence number {i} about pumps.", ck)
                        total, cached = cached_of(usage)
                        raw = json.dumps(usage, ensure_ascii=False) if usage else error
                        print(f"| {model} | {mode} | {'有' if with_key else '无'} | 3000 | {i + 1} | {total} | {cached} | {secs:.1f} | `{raw[:300]}` |", flush=True)
                        time.sleep(1.5)
            if args.quick:
                continue
            for size in (600, 1100, 2000):
                system = f"[probe {run_tag} {model} size {size}]\n" + fixed_system(size)
                for i in range(3):
                    usage, error, secs = send(client, base, key, model, "chat-stream", system,
                                              f"Translate into Chinese: sentence {i}.", f"xlt-probe-{run_tag}-{size}")
                    total, cached = cached_of(usage)
                    raw = json.dumps(usage, ensure_ascii=False) if usage else error
                    print(f"| {model} | chat-stream | 有 | {size} | {i + 1} | {total} | {cached} | {secs:.1f} | `{raw[:300]}` |", flush=True)
                    time.sleep(1.5)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
