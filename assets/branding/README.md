# App icon「倒影」

A hand-drawn A above a waterline; its reflection in the water is「文」(maple, 2026-12-03).

| File | What it is |
| --- | --- |
| `app-icon.svg` | Full drawing, full-bleed 1024 square (48px and up). Also the starting point for an Icon Composer document. |
| `app-icon-small.svg` | Bolder drawing for 16–32px; also `ui/src/assets/brand-mark.svg`, the mark in the app's sidebar. |
| `app-icon-dark.svg` | Dark-appearance drawing for macOS 26 (not bundled yet). |
| `app-icon.png` | 512px render with the rounded plate. |
| `app-icon-original.png` | The old default icon, kept for reference. |

To change the drawing, edit `scripts/app_icon/reflection_mark.py` and run, from the repository root:

```
python3 scripts/app_icon/reflection_mark.py   # SVGs (needs numpy)
python3 scripts/generate_app_icons.py         # src-tauri/icons/* and app-icon.png (Pillow only, any OS)
```
