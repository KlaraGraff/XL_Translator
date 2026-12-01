"""Temporary (this PR only): read the public sample pages with the installed text recognition
component, the way in-place replacement reads them (core.pdf_vector.cjk_ocr.ppocr_rows).

    python bench.py SAMPLES OUT_JSON MODE [--pages a,b]
MODE: base (no packs) | lang (the pack for the page's language, as runner.py picks it) | auto (every pack)
Output is the format of the research bench (score.py reads it); every line also has its lowest word score.
"""
from __future__ import annotations

import json
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402

from core.pdf_vector.cjk_ocr import ppocr_rows  # noqa: E402
from core.pdf_vector.runner import _PACKS  # noqa: E402
from core.ppocr_component_install import DET_MODEL, REC_MODEL, installed_dirs, installed_packs  # noqa: E402
from core.ppocr_engine import PPOCR  # noqa: E402

LANG_PACKS = {"zhru": ("cyrillic",), "zhko": ("korean",)}


def main() -> None:
    samples, out, mode = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    only = sys.argv[sys.argv.index("--pages") + 1].split(",") if "--pages" in sys.argv else None
    models = installed_dirs()[1]
    have = installed_packs(models)
    t0 = time.time()
    engine = PPOCR(models / DET_MODEL, models / REC_MODEL, packs=have)
    gt = json.loads((samples / "gt.json").read_text(encoding="utf-8"))
    result = {"engine": f"ppocr-{mode}", "label": mode, "platform": platform.platform(),
              "load_seconds": round(time.time() - t0, 2), "pages": {}}
    for page, info in gt.items():
        if only and page not in only:
            continue
        lang = info["lang"]
        if mode == "base":
            packs = ()
        elif mode == "auto":
            packs = tuple(sorted(have))
        else:
            packs = LANG_PACKS.get(lang) or ((_PACKS[lang],) if lang in _PACKS else ())
        t = time.time()
        own = packs[0] if mode == "lang" and len(packs) == 1 else ""
        rows = ppocr_rows(Image.open(samples / f"{page}.png").convert("L"), engine, packs=packs, own=own)
        dt = time.time() - t
        lines = [{"text": r["source_text"], "box": [float(v) for v in r["display_box"]],
                  "score": round(float(r["ocr_score"]), 3),
                  "wmin": round(min((w["score"] for w in r["words"] or []), default=float(r["ocr_score"])), 3)}
                 for r in rows]
        result["pages"][page] = {"seconds": round(dt, 2), "lines": lines, "error": "", "packs": list(packs)}
        print(f"{mode} {page} packs={','.join(packs) or '-'}: {dt:.1f}s {len(lines)} lines", flush=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
