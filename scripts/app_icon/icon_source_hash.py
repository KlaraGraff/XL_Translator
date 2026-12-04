"""Fingerprint of the Icon Composer document ``src-tauri/icons/Translator.icon``.

``src-tauri/icons/Assets.car`` is compiled from that document with actool
(Xcode 26 or newer) and committed, because the release build runs on macOS 15,
where actool cannot compile ``.icon`` files.  ``Assets.car.source-sha256``
records which version of the document it was compiled from:

    python3 scripts/app_icon/icon_source_hash.py           # print the fingerprint
    python3 scripts/app_icon/icon_source_hash.py --check   # exit 1 if Assets.car is stale
    python3 scripts/app_icon/icon_source_hash.py --write   # record the current fingerprint

The ``App icon`` workflow recompiles and commits ``Assets.car`` whenever the
check fails, and ``tests/test_app_icon.py`` runs the check on every PR.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ICONS = Path(__file__).resolve().parents[2] / "src-tauri" / "icons"
DOC = ICONS / "Translator.icon"
RECORD = ICONS / "Assets.car.source-sha256"


def fingerprint() -> str:
    digest = hashlib.sha256()
    for path in sorted(p for p in DOC.rglob("*") if p.is_file()):
        digest.update(path.relative_to(DOC).as_posix().encode() + b"\0")
        digest.update(path.read_bytes())
    return digest.hexdigest()


def main() -> int:
    current = fingerprint()
    if "--write" in sys.argv[1:]:
        RECORD.write_text(current + "\n", encoding="utf-8")
    elif "--check" in sys.argv[1:]:
        recorded = RECORD.read_text(encoding="utf-8").strip() if RECORD.exists() else ""
        if recorded != current or not (ICONS / "Assets.car").is_file():
            print(
                "Assets.car 不是用当前 Translator.icon 编的，需要重新编译（App icon 工作流会自动提交）。"
            )
            return 1
    print(current)
    return 0


if __name__ == "__main__":
    sys.exit(main())
