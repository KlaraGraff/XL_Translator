"""Fetch the PP-OCRv6 ONNX models for the production reader.

    python fetch_models.py OUT_DIR

small: the exact files the app's 「文字识别组件」 installs (rapidocr-3.10.0 wheel from PyPI).
tiny / medium: PaddlePaddle's official ONNX exports on Hugging Face; their character list comes from
the matching Paddle model's inference.yml and is written next to the rec model (<name>.chars.txt).
Prints file sizes. Missing repos are reported, not fatal.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    sizes = {}
    tmp = out / "_wheel"
    subprocess.run([sys.executable, "-m", "pip", "download", "rapidocr==3.10.0", "--no-deps", "-d", str(tmp)], check=True)
    whl = next(tmp.glob("rapidocr-3.10.0-*.whl"))
    with zipfile.ZipFile(whl) as z:
        for part in ("det", "rec"):
            data = z.read(f"rapidocr/models/PP-OCRv6_{part}_small.onnx")
            (out / f"v6_small_{part}.onnx").write_bytes(data)
    shutil.rmtree(tmp)

    try:
        import yaml
        from huggingface_hub import snapshot_download
    except ImportError:
        print("huggingface_hub / pyyaml missing: only the small models")
    else:
        for size in ("tiny", "medium"):
            try:
                for part in ("det", "rec"):
                    d = Path(snapshot_download(f"PaddlePaddle/PP-OCRv6_{size}_{part}_onnx"))
                    onnx = sorted(d.rglob("*.onnx"))[0]
                    shutil.copy(onnx, out / f"v6_{size}_{part}.onnx")
                    print(size, part, "files:", [p.name for p in d.rglob("*") if p.is_file()])
                    yml = next(iter(sorted(d.rglob("inference.yml"))), None)
                    if part == "rec":
                        if yml is None:
                            yml = next(iter(sorted(Path(snapshot_download(f"PaddlePaddle/PP-OCRv6_{size}_rec")).rglob("inference.yml"))))
                        cfg = yaml.safe_load(yml.read_text(encoding="utf-8"))
                        chars = cfg["PostProcess"]["character_dict"]
                        (out / f"v6_{size}_rec.chars.txt").write_text("\n".join(chars), encoding="utf-8")
                        print(size, "rec preprocess:", json.dumps(cfg.get("PreProcess", {}))[:400])
            except Exception as exc:  # noqa: BLE001
                print(f"PP-OCRv6 {size}: {type(exc).__name__}: {exc}")
    for f in sorted(out.glob("*.onnx")):
        sizes[f.name] = round(f.stat().st_size / 2 ** 20, 2)
    print(json.dumps(sizes, indent=1))
    (out / "sizes.json").write_text(json.dumps(sizes, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
