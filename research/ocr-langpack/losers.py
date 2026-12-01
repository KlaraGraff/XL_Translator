"""Temporary (this PR only): lines where the page's own language pack read its script but lost to the base model."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402

from core import ppocr_engine  # noqa: E402
from core.pdf_vector import cjk_ocr  # noqa: E402
from core.ppocr_component_install import DET_MODEL, REC_MODEL, installed_dirs, installed_packs  # noqa: E402

PAGES = {"ru_doc": "cyrillic", "ru_drawing": "cyrillic", "ru_drawscan": "cyrillic", "ru_scan": "cyrillic",
         "zhru_drawing": "cyrillic", "ko_drawing": "korean", "ko_scan": "korean", "ar_scan": "arabic",
         "ar_drawscan": "arabic", "fr_drawing": "cyrillic", "en_drawing": "cyrillic", "de_doc": "cyrillic"}


def main() -> None:
    samples = Path(sys.argv[1])
    models = installed_dirs()[1]
    engine = ppocr_engine.PPOCR(models / DET_MODEL, models / REC_MODEL, packs=installed_packs(models))
    original = engine.recognize
    for page, pack in PAGES.items():
        def spy(crops, packs=(), pack=pack):
            base = engine._read(engine._base, crops)
            other = engine._read(engine._pack(pack), crops)
            script = ppocr_engine.PACK_SCRIPTS[pack]
            for a, b in zip(base, other):
                if a.text != b.text and (script.search(b.text) or page.startswith(("fr", "en", "de"))):
                    won = script.search(b.text) and b.score >= a.score - ppocr_engine.PACK_MARGIN
                    print(json.dumps({"page": page, "won": bool(won), "base": [a.text, round(a.score, 3)],
                                      "pack": [b.text, round(b.score, 3)]}, ensure_ascii=False), flush=True)
            return original(crops, packs)
        engine.recognize = spy
        cjk_ocr.ppocr_rows(Image.open(samples / f"{page}.png").convert("L"), engine, packs=(pack,))


if __name__ == "__main__":
    main()
