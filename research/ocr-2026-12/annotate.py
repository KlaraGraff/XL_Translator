"""Turn the scored results into GitHub annotations (the research workflow has no write access, and its
artifacts sit on blob storage the analysis container cannot reach; annotations come back through the API).

    python annotate.py SUMMARY_MD SCORES_JSON ART_DIR START  -> prints up to 10 ::notice lines from chunk START
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

CHUNK = 6000


def payload(summary: Path, scores: Path, art: Path) -> str:
    parts = ["### SUMMARY", summary.read_text(encoding="utf-8") if summary.exists() else "(no summary)"]
    if scores.exists():
        s = json.loads(scores.read_text(encoding="utf-8"))
        compact = {}
        for label, row in s.items():
            compact[label] = {"load": row.get("load_seconds"), "err": row.get("error", "")[:200],
                              "pages": {p: ([v.get("exact"), v.get("n"), v.get("seconds"), v.get("rss_mb"),
                                             (v.get("error") or "")[:80], v.get("misses", [])[:4]]
                                            if "n" in v else v.get("skipped"))
                                        for p, v in row["pages"].items()}}
        parts += ["### SCORES", json.dumps(compact, ensure_ascii=False, separators=(",", ":"))]
    for f in sorted(art.glob("res-*/*")):
        if f.name.startswith(("sizes", "model_sizes")) or f.suffix == ".txt":
            parts += [f"### FILE {f.parent.name}/{f.name}", f.read_text(encoding="utf-8", errors="replace")[:3000]]
    for f in sorted(art.glob("res-*/xiaomi*.json")) + sorted(art.glob("res-*/paddlevl*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        for p in ("zh_drawing", "en_drawing", "fr_doc"):
            if p in r.get("pages", {}) and "lines" in r["pages"][p]:
                txt = "\n".join(x["text"] for x in r["pages"][p]["lines"])[:1500]
                parts += [f"### RAW {f.name} {p}", txt]
    return "\n".join(parts)


def main() -> None:
    summary, scores, art, start = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4])
    text = payload(summary, scores, art)
    chunks = [text[i:i + CHUNK] for i in range(0, len(text), CHUNK)]
    for k in range(start, min(start + 10, len(chunks))):
        msg = chunks[k].replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print(f"::notice title=ocr-{k:03d}-of-{len(chunks):03d}::{msg}")


if __name__ == "__main__":
    main()
