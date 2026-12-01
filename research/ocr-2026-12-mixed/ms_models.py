"""Fetch RapidOCR's ONNX exports (ModelScope, RapidOCR v3.10.0 tag) of the PP-OCR language models.

    python ms_models.py OUT_DIR
Checks SHA256 from rapidocr's default_models.yaml; writes <key>.chars.txt when the ONNX has no
character list in its metadata (taken from the matching Paddle dict file). Prints sizes.
"""
from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

import onnxruntime as ort
import yaml

BASE = "https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/"
WANT = ["korean_PP-OCRv5_rec_mobile", "eslav_PP-OCRv5_rec_mobile", "cyrillic_PP-OCRv5_rec_mobile",
        "arabic_PP-OCRv5_rec_mobile", "latin_PP-OCRv5_rec_mobile", "en_PP-OCRv5_rec_mobile",
        "multi_PP-OCRv6_det_medium", "multi_PP-OCRv6_rec_medium", "multi_PP-OCRv6_det_tiny", "multi_PP-OCRv6_rec_tiny"]


def find_entries(cfg, out):
    if isinstance(cfg, dict):
        for k, v in cfg.items():
            if isinstance(v, dict) and "model_dir" in v and str(v["model_dir"]).endswith(".onnx"):
                out.setdefault(k, v)
            else:
                find_entries(v, out)
    elif isinstance(cfg, list):
        for v in cfg:
            find_entries(v, out)


def main(out: Path) -> None:
    import rapidocr
    cfg = yaml.safe_load((Path(rapidocr.__file__).parent / "default_models.yaml").read_text(encoding="utf-8"))
    entries: dict = {}
    find_entries(cfg, entries)
    dict_urls: dict = {}

    def find_dicts(c):
        if isinstance(c, dict):
            for k, v in c.items():
                if isinstance(v, dict) and v.get("dict_url"):
                    dict_urls.setdefault(k, v["dict_url"])
                else:
                    find_dicts(v)
        elif isinstance(c, list):
            for v in c:
                find_dicts(v)
    find_dicts(cfg)
    out.mkdir(parents=True, exist_ok=True)
    sizes = {}
    for key in WANT:
        e = entries.get(key)
        if not e:
            print("no entry", key)
            continue
        dest = out / f"{key}.onnx"
        try:
            data = urllib.request.urlopen(e["model_dir"], timeout=300).read()
        except Exception as exc:  # noqa: BLE001
            print("download failed", key, exc)
            continue
        ok = hashlib.sha256(data).hexdigest() == e.get("SHA256")
        dest.write_bytes(data)
        sizes[key] = round(len(data) / 2 ** 20, 2)
        meta = ort.InferenceSession(str(dest), providers=["CPUExecutionProvider"]).get_modelmeta().custom_metadata_map
        has_chars = bool(meta.get("character"))
        if "_rec_" in key and not has_chars and key in dict_urls:
            txt = urllib.request.urlopen(dict_urls[key], timeout=120).read().decode("utf-8")
            (out / f"{key}.chars.txt").write_text(txt.strip("\n"), encoding="utf-8")
        print(key, "sha_ok" if ok else "SHA MISMATCH", sizes[key], "MB", "chars in meta" if has_chars else "no chars in meta")
    (out / "ms_sizes.json").write_text(json.dumps(sizes, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
