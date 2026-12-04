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
if [[ -n "${PRECOMPILED_CAR:-}" ]]; then
  # macOS 15: actool's asset agent crashes on .icon documents there (every
  # Xcode 26 on the runner image), so this only checks the committed
  # Assets.car and that Finder on macOS 15 falls back to icon.icns.
  mkdir -p "$TMP/car"; cp "$ROOT/$PRECOMPILED_CAR" "$TMP/car/Assets.car"
elif ! compile "$ICON" "$TMP/car"; then
  echo "::error::actool 没有生成 Assets.car"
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
if [[ -z "${PRECOMPILED_CAR:-}" ]]; then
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

fi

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
# The PNGs go in at 256px to keep the log small; base64 is wrapped because
# one huge line gets cut from the job log.
mkdir -p "$TMP/log"
for f in "$OUT"/*.png; do sips -Z 256 "$f" --out "$TMP/log/$(basename "$f")" >/dev/null; done
cp "$OUT/Assets.car" "$TMP/log/"
ls -l "$TMP/log"
echo "-----BEGIN ICON PREVIEWS-----"
tar -C "$TMP/log" -czf - . | base64 -b 76
echo "-----END ICON PREVIEWS-----"
