"""实验 E4：全文审校的窗口多大、谁来审（细则 9.6、第十二节）。

F 组（``f_group``）在正确的译文里种进已知的错，交给 ``core.full_review`` 审，量四个数：

1. 查出率：种进去的错，那一条被指出来（不管模型说的是什么类型）的比例；按模型第一次看这个窗口
   时的回答算，不管后面有没有因为改动过多被丢掉（丢掉的窗口数另列）
2. 中间位置的查出率：只看落在窗口中间三分之一的那些
3. 误改率：没种错的条被要求改的比例
4. 改坏率：把关后采用的改动里，裁判（gpt-6.2-sol，正反各问一次）认为不如改前的比例

变量：窗口 10 条 / 3,000、20 条 / 6,000、40 条 / 12,000、整章不切；审校模型 gpt-6-luna、gpt-6.2-sol
（deepseek 没有密钥，没测）。把关用应用的规则检查（严格档），不改稿（量的是审校本身）。

    python -m tests.quality_bench e4 --label e4-r1 --models luna sol --variants 11

结果存 ``results/e4/<label>.json``，表格打到标准输出。``--fake`` 用假审校只验证流程。
"""

from __future__ import annotations

import contextvars
import json
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SIZES = {"10x3000": (10, 3000, False), "20x6000": (20, 6000, False), "40x12000": (40, 12000, False), "whole": (0, 0, True)}
MODELS = {
    "luna": ("gpt-6-luna", "RELAY_LUNA_API_KEY", "translation"),
    "sol": ("gpt-6.2-sol", "RELAY_SOL_API_KEY", "cleaner"),
    # maple 应用里「图像翻译审核模型」常配的 terra（2026-12-03 问能不能拿它做审校）。
    "terra": ("gpt-5.6-terra", "RELAY_TERRA_API_KEY", "pdf_review"),
    "terra61": ("gpt-6.1-terra", "RELAY_TERRA_API_KEY", "pdf_review"),
}


class FakeReviewer:
    """假审校：认得出种进去的错（知道正确答案），另外随机误报一点，用来验证流程和计数。"""

    engine_name = "fake/e4"

    def __init__(self, plants_by_translation: dict[str, str], seed: int = 1):
        self._fix = plants_by_translation
        self._rng = random.Random(seed)

    def chat(self, system, user):
        payload = json.loads(user)
        changes = []
        for item in payload["items"]:
            if item["translation"] in self._fix and self._rng.random() < 0.8:
                changes.append({"id": item["id"], "type": "指代", "reason": "fake", "translation": self._fix[item["translation"]]})
            elif self._rng.random() < 0.03:
                changes.append({"id": item["id"], "type": "连贯", "reason": "fake", "translation": item["translation"] + "!"})
        return json.dumps({"changes": changes}, ensure_ascii=False)


def _engine(name: str, conn: dict):
    from engines.openai_engine import OpenAIEngine

    model, key_env, role = MODELS[name]
    return OpenAIEngine(api_key=os.environ[key_env], model=model, base_url=conn["base_url"], model_role=role)


def _rule_problem(source_lang: str, target_lang: str):
    from core.translation_filter import validate_translation

    def problem(source: str, translation: str) -> str:
        result = validate_translation(source, translation, target_lang=target_lang, source_lang=source_lang)
        return "" if result.is_pass else ",".join(sorted(i.code for i in result.issues))

    return problem


def _positions(units, size) -> dict[str, str]:
    from core.full_review import build_windows

    out = {}
    for window in build_windows(units, size)[0]:
        count = len(window.units)
        third = count / 3
        for index, unit in enumerate(window.units):
            out[unit.id] = "start" if index < third else ("end" if index >= count - third else "middle")
    return out


def one_cell(model: str, size_name: str, variants: int, conn: dict, one_block: bool = False) -> dict:
    """一个模型、一种窗口：两个方向 × ``variants`` 遍。"""
    from core.call_ledger import task_ledger
    from core.full_review import WindowSize, run_full_review
    from tests.quality_bench import f_group

    max_items, max_chars, whole = SIZES[size_name]
    size = WindowSize(max_items or 10, max_chars or 3000, whole)
    rows = []
    with task_ledger() as ledger:
        started = time.monotonic()
        for direction, (source_lang, target_lang, _chapters) in f_group.DOCS.items():
            for units, plants in f_group.plant_all(direction, variants, one_block=one_block):
                engine = (
                    FakeReviewer({p.wrong: p.correct for p in plants}) if conn["fake"] else _engine(model, conn)
                )
                result = run_full_review(
                    units,
                    engine=engine,
                    source_lang=source_lang,
                    target_lang=target_lang,
                    size=size,
                    rule_problem=_rule_problem(source_lang, target_lang),
                    concurrency=4,
                    min_size=False,
                )
                positions = _positions(units, size)
                planted = {p.unit_id: p for p in plants}
                flagged = {s.id: s for s in result.raw}
                by_id = {u.id: u for u in units}
                rows.append({
                    "direction": direction,
                    "windows": result.windows,
                    "failed": result.failed,
                    "dropped": result.dropped,
                    "split": result.split,
                    "plants": [
                        {"id": p.unit_id, "kind": p.kind, "position": positions.get(p.unit_id, ""),
                         "found": p.unit_id in flagged, "said": flagged[p.unit_id].kind if p.unit_id in flagged else ""}
                        for p in plants
                    ],
                    "clean": len(units) - len(plants),
                    "misfires": [s.id for s in result.raw if s.id not in planted],
                    "adopted": [
                        {"id": o.id, "kind": o.kind, "planted": o.id in planted, "source": by_id[o.id].source,
                         "old": o.previous, "new": o.translation,
                         "correct": planted[o.id].correct if o.id in planted else o.previous,
                         "source_lang": source_lang, "target": target_lang}
                        for o in result.outcomes if o.adopted
                    ],
                    "rejected": [{"id": o.id, "problem": o.problem} for o in result.rejected],
                })
        usage = ledger.summary()
    return {"model": model, "size": size_name, "rows": rows, "seconds": round(time.monotonic() - started, 1),
            "calls": usage.get("calls"), "input_tokens": usage.get("input_tokens"),
            "output_tokens": usage.get("output_tokens")}


def judge_cell(cell: dict, chat) -> None:
    """改坏率：每条采用的改动，裁判比较改前和改后。"""
    from tests.quality_bench.judge import judge_pairs

    pairs = []
    for r, row in enumerate(cell["rows"]):
        for a, item in enumerate(row["adopted"]):
            pairs.append({"key": f"{r}:{a}", "source": item["source"], "context": "", "source_lang": item["source_lang"],
                          "target": item["target"], "old": item["old"], "new": item["new"]})
    verdicts = judge_pairs(pairs, chat) if pairs else {}
    for r, row in enumerate(cell["rows"]):
        for a, item in enumerate(row["adopted"]):
            item["judge"] = verdicts.get(f"{r}:{a}", {}).get("winner", "error")


def stats(cell: dict) -> dict:
    plants = [p for row in cell["rows"] for p in row["plants"]]
    middle = [p for p in plants if p["position"] == "middle"]
    clean = sum(row["clean"] for row in cell["rows"])
    misfires = sum(len(row["misfires"]) for row in cell["rows"])
    adopted = [a for row in cell["rows"] for a in row["adopted"]]
    judged = [a for a in adopted if a.get("judge") in ("old", "new", "tie")]
    worse = sum(1 for a in judged if a["judge"] == "old")
    by_kind = {}
    for p in plants:
        hit = by_kind.setdefault(p["kind"], [0, 0])
        hit[0] += p["found"]
        hit[1] += 1
    return {
        "found": sum(p["found"] for p in plants), "planted": len(plants),
        "middle_found": sum(p["found"] for p in middle), "middle": len(middle),
        "misfires": misfires, "clean": clean,
        "adopted": len(adopted), "adopted_planted": sum(1 for a in adopted if a["planted"]),
        "worse": worse, "judged": len(judged),
        "failed": sum(row["failed"] for row in cell["rows"]), "windows": sum(row["windows"] for row in cell["rows"]),
        "dropped": sum(row["dropped"] for row in cell["rows"]),
        "by_kind": {k: f"{v[0]}/{v[1]}" for k, v in sorted(by_kind.items())},
        "calls": cell.get("calls"), "input_tokens": cell.get("input_tokens"), "output_tokens": cell.get("output_tokens"),
        "seconds": cell.get("seconds"),
    }


def _pct(a: int, b: int) -> str:
    return f"{100 * a / b:.0f}%（{a}/{b}）" if b else "—"


def table(result: dict) -> str:
    lines = [
        "| 模型 | 窗口 | 查出率 | 中间位置查出率 | 误改率 | 改坏率 | 采用（其中种的错） | 失败窗口 | 丢掉 | 请求 | 输入 token | 输出 token |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for cell in result["cells"]:
        s = stats(cell)
        lines.append(
            f"| {cell['model']} | {cell['size']} | {_pct(s['found'], s['planted'])} | {_pct(s['middle_found'], s['middle'])}"
            f" | {_pct(s['misfires'], s['clean'])} | {_pct(s['worse'], s['judged'])} | {s['adopted']}（{s['adopted_planted']}）"
            f" | {s['failed']}/{s['windows']} | {s['dropped']} | {s['calls']} | {s['input_tokens']} | {s['output_tokens']} |"
        )
    lines += ["", "| 模型 | 窗口 | 各类查出 |", "|---|---|---|"]
    for cell in result["cells"]:
        s = stats(cell)
        lines.append(f"| {cell['model']} | {cell['size']} | {'，'.join(f'{k} {v}' for k, v in s['by_kind'].items())} |")
    return "\n".join(lines) + "\n"


def run_e4(args, conn: dict, out_dir: Path, judge_chat) -> dict:
    jobs = [(model, size) for model in args.models for size in args.sizes]
    context = contextvars.copy_context()

    def work(job):
        model, size = job
        cell = context.copy().run(one_cell, model, size, args.variants, conn, args.one_block)
        print(f"  {model} {size}: {json.dumps(stats(cell), ensure_ascii=False)}", flush=True)
        return cell

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        cells = list(pool.map(work, jobs))
    for cell in cells:
        judge_cell(cell, judge_chat)
    result = {"label": args.label, "variants": args.variants, "one_block": args.one_block, "cells": cells}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{args.label}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    result["summary"] = {f"{c['model']}|{c['size']}": stats(c) for c in cells}
    (out_dir / f"{args.label}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result
