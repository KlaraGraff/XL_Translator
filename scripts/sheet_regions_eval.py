"""切表验收：用 tests/sheet_region_fakes.py 的假表量细则 4.5 要的三个数，逐版式打出来。

    ./.venv/bin/python3 scripts/sheet_regions_eval.py [每种版式几张，默认 30] [--examples]
"""
from __future__ import annotations

import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.sheet_regions import detect_regions
from tests.sheet_region_fakes import LAYOUTS, Score, evaluate


def run(per_layout: int = 30, seed: int = 20261202, show_examples: bool = False) -> Score:
    total = Score()
    started = time.perf_counter()
    for n, make in enumerate(LAYOUTS):
        s = Score()
        name = ""
        for k in range(per_layout):
            rng = random.Random(seed * 1000 + n * 100 + k)
            sheet = make(rng)
            name = sheet.name
            s.add(evaluate(sheet, detect_regions(sheet.grid)))
        total.add(s)
        print(
            f"{name:<24}\t格子 {s.cells:>6}\t高 {s.high / s.cells:6.1%}\t高里认对 {s.high_accuracy:7.2%}"
            f"\t错且高 {s.wrong_high:>4}\t低 {s.low_rate:6.1%}"
        )
        if show_examples:
            for ex in s.examples[:3]:
                print("    ", ex)
    print(
        f"\n合计 {len(LAYOUTS)} 种版式 × {per_layout} 张：格子 {total.cells}，标高 {total.high / total.cells:.1%}，"
        f"高里认对 {total.high_accuracy:.2%}，错且高 {total.wrong_high_rate:.3%}，低 {total.low_rate:.1%}，"
        f"用时 {time.perf_counter() - started:.1f} 秒"
    )
    return total


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    run(int(args[0]) if args else 30, show_examples="--examples" in sys.argv)
