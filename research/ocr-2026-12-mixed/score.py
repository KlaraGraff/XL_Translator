"""Score bench.py outputs against the ground truth.

    python score.py SAMPLES_DIR RESULT_JSON [...] > summary.md   (also writes scores.json next to stdout path via --json)

Per ground-truth line (spaces removed, NFKC, markup stripped):
  * exact  - the line appears verbatim in what the engine read (anywhere on the page; so engines
             without boxes are scored the same way);
  * sim    - best partial similarity (0-100) of the line inside the engine's text;
Arabic: the PDF text layer of Arabic is not reliable, so its units are the source words (>= 3 letters).
Lines shorter than 2 characters are not counted.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

from rapidfuzz import fuzz

sys.path.insert(0, str(Path(__file__).resolve().parent))
from texts import TEXTS  # noqa: E402

_MARKUP = re.compile(r"<[^>]+>|\\[a-zA-Z]+|[#*|`$_~\\{}]")
_TATWEEL_HARAKAT = re.compile(r"[ـً-ٰٟ]")


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = _MARKUP.sub("", s)
    s = _TATWEEL_HARAKAT.sub("", s)
    s = s.replace("—", "-").replace("–", "-").replace("−", "-").replace("’", "'").replace("ʼ", "'")
    return re.sub(r"\s+", "", s)


def units(page: str, info: dict) -> list[str]:
    if info["lang"] == "ar":
        t = TEXTS["ar"]
        if info["kind"] in ("drawing", "drawscan"):
            src = " ".join(t["labels"])
        else:
            src = " ".join([t["title"], *t["paras"], *(c for r in t["table"] for c in r), t["labels"][18]])
        words = [norm(w) for w in re.split(r"[\s،.:]+", src)]
        return [w for w in words if len(w) >= 3 and re.search(r"[\u0600-\u06FF]", w)]
    return [u for u in (norm(x["text"]) for x in info["lines"]) if len(u) >= 2]


def score_page(us: list[str], lines: list[dict]) -> dict:
    text = norm("".join(x.get("text", "") for x in lines))
    exact = sum(1 for u in us if u in text)
    sims = [fuzz.partial_ratio(u, text) if text else 0.0 for u in us]
    return {"n": len(us), "exact": exact, "sim": sum(sims) / max(1, len(sims)),
            "misses": [u for u in us if u not in text][:12]}


def main() -> None:
    samples = Path(sys.argv[1])
    gt = json.loads((samples / "gt.json").read_text(encoding="utf-8"))
    out_json = None
    files = []
    for a in sys.argv[2:]:
        if a.startswith("--json="):
            out_json = Path(a.split("=", 1)[1])
        else:
            files.append(Path(a))
    table = {}
    for f in files:
        r = json.loads(f.read_text(encoding="utf-8"))
        label = r.get("label") or r["engine"]
        row = {"platform": r.get("platform", ""), "machine": r.get("machine", ""), "cpus": r.get("cpus"),
               "load_seconds": r.get("load_seconds"), "error": r.get("error", ""), "pages": {}}
        for p, res in r.get("pages", {}).items():
            if "lines" not in res:
                row["pages"][p] = {"skipped": res.get("skipped", "")}
                continue
            s = score_page(units(p, gt[p]), res["lines"])
            s.update(seconds=res["seconds"], error=res.get("error", ""), rss_mb=res.get("rss_mb"))
            row["pages"][p] = s
        if label in table:  # several runs of one engine (e.g. doc+drawing first, scans after)
            table[label]["pages"].update(row["pages"])
            table[label]["error"] = table[label]["error"] or row["error"]
        else:
            table[label] = row
    if out_json:
        out_json.write_text(json.dumps(table, ensure_ascii=False, indent=1), encoding="utf-8")

    langs = list(TEXTS) + sorted({v["lang"] for v in gt.values() if v["lang"] not in TEXTS})
    kinds = ["doc", "scan", "drawing", "drawscan"]
    print("## Exact-line rate by language (doc + scan + drawing + drawing scan pooled; ar = words)\n")
    print("| engine | " + " | ".join(langs) + " | all but ar | s/page (median) |")
    print("|---" * (len(langs) + 3) + "|")
    for label, row in table.items():
        cells = []
        tot_n = tot_e = 0
        secs = []
        for lg in langs:
            n = e = 0
            for k in kinds:
                s = row["pages"].get(f"{lg}_{k}")
                if s and "n" in s:
                    n += s["n"]
                    e += s["exact"]
                    secs.append(s["seconds"])
            cells.append(f"{100 * e / n:.0f}" if n else "–")
            if lg != "ar" and n:
                tot_n += n
                tot_e += e
        secs.sort()
        med = f"{secs[len(secs) // 2]:.1f}" if secs else "–"
        allv = f"{100 * tot_e / tot_n:.1f}" if tot_n else "–"
        print(f"| {label} | " + " | ".join(cells) + f" | {allv} | {med} |")
    print("\n## Exact-line rate by page kind (all languages except ar)\n")
    print("| engine | doc | scan | drawing | drawing scan |\n|---|---|---|---|---|")
    for label, row in table.items():
        cells = []
        for k in kinds:
            n = e = 0
            for lg in langs:
                if lg == "ar":
                    continue
                s = row["pages"].get(f"{lg}_{k}")
                if s and "n" in s:
                    n += s["n"]
                    e += s["exact"]
            cells.append(f"{100 * e / n:.0f}" if n else "–")
        print(f"| {label} | " + " | ".join(cells) + " |")
    print("\n## Errors / notes\n")
    for label, row in table.items():
        errs = {p: s.get("error") or s.get("skipped") for p, s in row["pages"].items() if s.get("error") or s.get("skipped")}
        if row["error"] or errs:
            print(f"- {label}: {row['error']} {json.dumps(errs, ensure_ascii=False)[:600]}")


if __name__ == "__main__":
    main()
