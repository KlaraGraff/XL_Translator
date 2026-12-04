# App icon「文到 A」

A hand-written「文」top left, a blue「A」bottom right, and one curved arrow
carrying the Chinese over to the foreign letter, on the cool grey of the app's
sidebar (maple, 2026-12-04). Colours come from the app's「流光」theme.

| File | What it is |
| --- | --- |
| `app-icon.svg` | Full drawing, full-bleed 1024 square (48px and up). |
| `app-icon-small.svg` | Heavier drawing for 16–32px; also `ui/src/assets/brand-mark.svg`, the mark in the app's sidebar. |
| `app-icon-dark.svg` | Dark-appearance colours (the same as the dark layer colours in the Icon Composer document). |
| `app-icon.png` | 512px render with the rounded plate. |
| `app-icon-original.png` | The old default icon, kept for reference. |
| `../../src-tauri/icons/Translator.icon` | Icon Composer document for macOS 26: one SVG layer each for「文」, A and the arrow, light/dark colours and the Liquid Glass settings in `icon.json`. Tauri compiles it into `Assets.car` (needs Xcode 26); `icon.icns` stays as the icon for macOS 12–15. |

To change the drawing, edit `scripts/app_icon/wen_to_a_mark.py` and run, from the repository root:

```
python3 scripts/app_icon/wen_to_a_mark.py   # SVGs + Translator.icon (needs numpy)
python3 scripts/generate_app_icons.py       # src-tauri/icons/*.png/.icns/.ico and app-icon.png (Pillow only, any OS)
```

`tests/test_app_icon.py` fails when the files and the generator drift apart.
The `App icon` workflow renders the icon with Apple's own tools (actool, ictool,
Finder) on macOS 26 and macOS 15 for every pull request that touches it.
