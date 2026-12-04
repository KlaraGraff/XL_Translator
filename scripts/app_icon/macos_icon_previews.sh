#!/usr/bin/env bash
# macOS 26 icon previews with Apple's own tools (needs Xcode 26):
#   1. compile src-tauri/icons/Translator.icon the way Tauri does (actool) and
#      check Assets.car carries an app icon;
#   2. render every appearance with ictool (Icon Composer's renderer);
#   3. render a few Liquid Glass variants side by side for comparison;
#   4. put Assets.car + icon.icns in a throwaway .app and ask Finder
#      (NSWorkspace) which icon it shows on this macOS.
# usage: bash scripts/app_icon/macos_icon_previews.sh <out-dir>
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OUT="$(mkdir -p "$1" && cd "$1" && pwd)"
ICON="$ROOT/src-tauri/icons/Translator.icon"
XCODE="$(xcode-select -p | sed 's#/Contents/Developer##')"
ICTOOL="$XCODE/Contents/Applications/Icon Composer.app/Contents/Executables/ictool"
TMP="$(mktemp -d)"

sw_vers
xcrun actool --version --output-format human-readable-text

# 1. Same actool call as tauri-bundler 2.10 (macos/icon.rs).
compile() {  # <icon dir> <out dir>
  rm -rf "$TMP/Icon.icon" "$2"; cp -R "$1" "$TMP/Icon.icon"; mkdir -p "$2"
  xcrun actool "$TMP/Icon.icon" --compile "$2" --output-format human-readable-text \
    --notices --warnings --errors --output-partial-info-plist "$2/partial.plist" \
    --app-icon Icon --include-all-app-icons --accent-color AccentColor \
    --enable-on-demand-resources NO --development-region en --target-device mac \
    --minimum-deployment-target 26.0 --platform macosx || true
  test -f "$2/Assets.car"
}
if ! compile "$ICON" "$TMP/car"; then
  echo "::error::actool 没有生成 Assets.car，下面逐个试 icon.json 的简化版找原因"
  python3 - "$ICON" "$TMP/diag" <<'PY'
import json, shutil, sys
from pathlib import Path
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
base = json.loads((src / "icon.json").read_text())
def make(name, edit):
    doc = json.loads(json.dumps(base)); edit(doc)
    out = dst / name; shutil.copytree(src, out)
    (out / "icon.json").write_text(json.dumps(doc, indent=2))
make("a-squares-shared", lambda d: d.__setitem__("supported-platforms", {"squares": "shared"}))
make("b-no-platforms", lambda d: d.pop("supported-platforms"))
def nospec(d):
    d.pop("fill-specializations"); d["fill"] = {"solid": "srgb:0.93333,0.94510,0.96471,1.00000"}
    for l in d["groups"][0]["layers"]: l.pop("fill-specializations")
make("c-no-specializations", nospec)
def minimal(d):
    nospec(d); d["supported-platforms"] = {"squares": "shared"}
    d["groups"] = [{"layers": [{"image-name": l["image-name"], "name": l["name"]} for l in d["groups"][0]["layers"]]}]
make("d-minimal", minimal)
PY
  for x in /Applications/Xcode_26*.app; do
    if DEVELOPER_DIR="$x/Contents/Developer" compile "$ICON" "$TMP/xc-out" >/dev/null 2>&1; then
      echo "::notice::$(basename "$x") 能编译"; else echo "::warning::$(basename "$x") 不能编译"; fi
  done
  for v in "$TMP"/diag/*; do
    if compile "$v" "$TMP/diag-out"; then echo "::notice::$(basename "$v") 能编译"; else echo "::warning::$(basename "$v") 也不能编译"; fi
  done
  exit 1
fi
xcrun assetutil --info "$TMP/car/Assets.car" > "$OUT/assetutil-info.json"
python3 - "$OUT/assetutil-info.json" <<'PY'
import json, sys
icons = [e for e in json.load(open(sys.argv[1])) if e.get("AssetType") == "Icon Image"]
assert icons, "Assets.car 里没有 Icon Image"
print("Assets.car 图标：", sorted({(e["Name"], e.get("Appearance", "-")) for e in icons}))
PY
cp "$TMP/car/Assets.car" "$OUT/Assets.car"

# 2. Every appearance.
for r in Default Dark TintedLight TintedDark ClearLight ClearDark; do
  "$ICTOOL" "$ICON" --export-preview macOS "$r" 512 512 1 -45 "$OUT/rendition-$r.png"
done

# 3. Liquid Glass variants (icon.json copies; the artwork is the same).
python3 - "$ICON" "$TMP/variants" <<'PY'
import json, shutil, sys
from pathlib import Path
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
base = json.loads((src / "icon.json").read_text())
def variant(name, glass=True, **group):
    doc = json.loads(json.dumps(base))
    g = doc["groups"][0]
    for k, v in group.items():
        if v is None:
            g.pop(k, None)
        else:
            g[k] = v
    for layer in g["layers"]:
        layer["glass"] = glass
    out = dst / f"{name}.icon"
    shutil.copytree(src, out)
    (out / "icon.json").write_text(json.dumps(doc, indent=2))
variant("1-current")
variant("2-flat", glass=False, shadow={"kind": "none", "opacity": 0}, translucency={"enabled": False, "value": 0}, specular=False)
variant("3-colour-shadow", shadow={"kind": "layer-color", "opacity": 0.5})
variant("4-opaque", translucency={"enabled": False, "value": 0})
variant("5-more-translucent", translucency={"enabled": True, "value": 0.7})
PY
for v in "$TMP"/variants/*.icon; do
  n="$(basename "$v" .icon)"
  for r in Default Dark; do
    "$ICTOOL" "$v" --export-preview macOS "$r" 512 512 1 -45 "$OUT/glass-$n-$r.png"
  done
done

# 4. What Finder shows for a bundle carrying Assets.car + the legacy icns.
APP="$TMP/Probe.app"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
cp "$TMP/car/Assets.car" "$ROOT/src-tauri/icons/icon.icns" "$APP/Contents/Resources/"
cat > "$APP/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>dev.translator.iconprobe</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleExecutable</key><string>Probe</string>
<key>CFBundleIconFile</key><string>icon.icns</string>
<key>CFBundleIconName</key><string>Icon</string>
</dict></plist>
PLIST
printf '#!/bin/sh\n' > "$APP/Contents/MacOS/Probe"; chmod +x "$APP/Contents/MacOS/Probe"
swift "$ROOT/scripts/app_icon/render_app_icon.swift" "$APP" "$OUT/finder-$(sw_vers -productVersion).png" 512
ls -l "$OUT"

# Artifacts are not reachable from every reviewer's network; the renders are
# also printed into the log (tar.gz, base64) between these markers.
echo "-----BEGIN ICON PREVIEWS-----"
tar -C "$OUT" -czf - $(cd "$OUT" && ls *.png) | base64
echo "-----END ICON PREVIEWS-----"
