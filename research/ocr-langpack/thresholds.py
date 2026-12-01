"""Temporary (this PR only): how sure must a Korean / Cyrillic / Arabic line be to be translated?

    python thresholds.py SAMPLES RESULT_JSON
For every read line holding one of those scripts: is it exactly a ground-truth line (or, for Arabic,
are all its words ground-truth words)?  Prints how many lines pass at each line / word threshold
and how many of the passing ones are right.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[0]).resolve().parents[1] / "ocr-2026-12-mixed"))
from score import norm, units  # noqa: E402

SCRIPTS = {"hangul": r"[가-힯]", "cyrillic": r"[Ѐ-ӿ]", "arabic": r"[؀-ۿ]"}


def main() -> None:
    samples, res = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    gt = json.loads((samples / "gt.json").read_text(encoding="utf-8"))
    rows = {k: [] for k in SCRIPTS}
    for page, r in res["pages"].items():
        us = set(units(page, gt[page]))
        gtl = {norm(x["text"]) for x in gt[page]["lines"]}
        for ln in r.get("lines", []):
            for k, pat in SCRIPTS.items():
                if re.search(pat, ln["text"]):
                    t = norm(ln["text"])
                    if k == "arabic":
                        words = [norm(w) for w in ln["text"].split() if re.search(pat, w) and len(norm(w)) >= 3]
                        ok = bool(words) and all(w in us for w in words)
                    else:
                        ok = t in gtl or any(t and t in g for g in gtl)
                    rows[k].append((ln["score"], ln.get("wmin", ln["score"]), ok))
    for k, xs in rows.items():
        if not xs:
            continue
        print(f"\n{k}: {len(xs)} lines read, {sum(o for *_, o in xs)} right")
        print("line>= word>= | pass | right | wrong passed | right dropped")
        for ls in (0.0, 0.8, 0.85, 0.9, 0.95):
            for ws in (0.0, 0.5, 0.6, 0.7):
                p = [o for s, w, o in xs if s >= ls and w >= ws]
                print(f" {ls:.2f}  {ws:.2f}   | {len(p):4d} | {sum(p):4d} | {len(p) - sum(p):4d} | "
                      f"{sum(o for *_, o in xs) - sum(p):4d}")


if __name__ == "__main__":
    main()
