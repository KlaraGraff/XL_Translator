"""Check that a built Translator.app carries its icon.

* ``CFBundleIconFile`` names an .icns that exists in ``Contents/Resources``
  (the icon macOS 12–15 show);
* ``Assets.car`` exists and ``CFBundleIconName`` names an app icon inside it
  (the Liquid Glass icon macOS 26 shows).  Tauri only builds ``Assets.car``
  with Xcode 26 or newer, so a build with an older Xcode gets a warning here,
  except on GitHub Actions, where the release job selects Xcode 26 and a
  missing ``Assets.car`` means the icon was silently dropped.

usage: python3 scripts/app_icon/verify_macos_app_icon.py path/to/Translator.app
"""

from __future__ import annotations

import json
import os
import plistlib
import subprocess
import sys
from pathlib import Path


def main(app: Path) -> int:
    plist = plistlib.loads((app / "Contents" / "Info.plist").read_bytes())
    resources = app / "Contents" / "Resources"
    problems = []

    icns = plist.get("CFBundleIconFile", "")
    if not icns:
        problems.append("Info.plist 没有 CFBundleIconFile")
    elif not (
        resources / (icns if icns.endswith(".icns") else icns + ".icns")
    ).is_file():
        problems.append(f"CFBundleIconFile 指向的 {icns} 不在 Resources 里")

    car = resources / "Assets.car"
    name = plist.get("CFBundleIconName", "")
    if car.is_file() and name:
        info = json.loads(
            subprocess.run(
                ["assetutil", "--info", str(car)],
                check=True,
                capture_output=True,
                text=True,
            ).stdout
        )
        icons = {e.get("Name") for e in info if e.get("AssetType") == "Icon Image"}
        if name not in icons:
            problems.append(
                f"Assets.car 里没有名为 {name} 的图标（有：{sorted(icons)}）"
            )
        else:
            print(f"Assets.car 带 macOS 26 图标「{name}」")
    else:
        missing = (
            "没有 Assets.car"
            if not car.is_file()
            else "Info.plist 没有 CFBundleIconName"
        )
        if os.environ.get("GITHUB_ACTIONS") == "true":
            problems.append(
                f"{missing}：macOS 26 会显示不出新图标（需要 Xcode 26 编译）"
            )
        else:
            print(
                f"[WARN] {missing}：本机 Xcode 低于 26 时正常，macOS 26 上会用旧版 icns 图标。"
            )

    for p in problems:
        print(f"[FAIL] {p}", file=sys.stderr)
    if not problems:
        print(
            f"图标检查通过：{icns}" + (f" + Assets.car/{name}" if car.is_file() else "")
        )
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
