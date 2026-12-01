"""Installed size of packages and model folders: python sizes.py OUT_JSON [dist ...] [--dir NAME=PATH ...]"""
from __future__ import annotations

import json
import sys
from importlib import metadata
from pathlib import Path


def dist_mb(name: str) -> float | None:
    try:
        d = metadata.distribution(name)
    except metadata.PackageNotFoundError:
        return None
    total = 0
    for f in d.files or []:
        p = Path(d.locate_file(f))
        if p.is_file():
            total += p.stat().st_size
    return round(total / 2 ** 20, 1)


def dir_mb(path: str) -> float | None:
    p = Path(path).expanduser()
    if not p.exists():
        return None
    return round(sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) / 2 ** 20, 1)


def main() -> None:
    out = Path(sys.argv[1])
    res = {}
    for a in sys.argv[2:]:
        if a.startswith("--dir"):
            continue
        if "=" in a:
            k, v = a.split("=", 1)
            res["dir:" + k] = dir_mb(v)
        else:
            res[a] = dist_mb(a)
    print(json.dumps(res, indent=1))
    out.write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
