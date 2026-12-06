"""Draw the「文到 A」app icon artwork and write it out as SVG.

The icon (maple, 2026-12-04): a hand-written「文」top left, a blue「A」bottom
right, and one curved arrow that carries the Chinese over to the foreign
letter, on the cool grey of the app's sidebar.

Two drawings are kept:

* full  – Dock, Finder, installer, anything 48px and up;
* small – 16 to 32px (Windows taskbar, file lists, the 26px mark in the app's
  sidebar): the same picture with heavier strokes and slightly larger letters.

Outputs (run from the repository root; needs numpy, which
``requirements-test.txt`` installs)::

    python3 scripts/app_icon/wen_to_a_mark.py

* ``assets/branding/app-icon.svg``, ``app-icon-small.svg``,
  ``app-icon-dark.svg`` – flat SVGs (background + artwork) that
  ``scripts/generate_app_icons.py`` turns into the icns / ico / png files;
* ``ui/src/assets/brand-mark.svg`` – the small drawing, the mark in the window;
* ``src-tauri/icons/Translator.icon`` – the Icon Composer document for
  macOS 26 (one SVG per layer + ``icon.json`` with the light/dark colours and
  the Liquid Glass settings). Tauri compiles it into ``Assets.car``.

The strokes are seeded, so a re-run without edits gives identical files.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from brush import stroke

REPO_ROOT = Path(__file__).resolve().parents[2]
ICON_DOC = REPO_ROOT / "src-tauri" / "icons" / "Translator.icon"

# 冷灰底 (maple chose it 2026-12-04), colours from the app's「流光」theme.
PALETTES = {
    "light": {"bg": "#EEF1F6", "wen": "#101828", "a": "#2563EB", "arrow": "#2563EB"},
    "dark": {"bg": "#12161D", "wen": "#E8EBF1", "a": "#4D84F5", "arrow": "#4D84F5"},
    # Tinted appearance: macOS colours the icon by the layers' brightness, so
    # the strokes must be light (the dark ink of「文」all but vanished when
    # left to the system; maple 2026-12-04).
    "tinted": {"bg": "#1C1C1E", "wen": "#FFFFFF", "a": "#FFFFFF", "arrow": "#D9D9D9"},
}
LAYERS = ("wen", "a", "arrow")
# Liquid Glass on macOS 26: glass edges, a soft neutral shadow and a little
# translucency (variant 1 of the side-by-side ictool renders in
# assets/branding/macos-renders, 2026-12-04).
GLASS = {
    "shadow": {"kind": "neutral", "opacity": 0.5},
    "translucency": {"enabled": True, "value": 0.4},
    "specular": True,
}

# The drawing is laid out on a 1024 canvas and then scaled into the icon body
# (the rounded square), so the letters keep the size maple approved.
ART_SCALE = 0.86 * 1024 / 824


def _wen(add, cx: float, cy: float, h: float, w: float) -> None:
    """Hand-written「文」: dot, horizontal, left-falling, right-falling."""

    def p(pts):
        return [(cx + x * h, cy + y * h) for x, y in pts]

    add(
        "wen",
        p([(-0.08, -0.57), (-0.02, -0.49), (0.05, -0.41)]),
        w * 0.95,
        11,
        tin=0.1,
        tout=0.6,
        start_min=0.75,
        end_min=0.3,
        wobble=0.3,
    )
    add(
        "wen",
        p([(-0.47, -0.25), (0, -0.28), (0.47, -0.29)]),
        w * 0.82,
        12,
        tin=0.06,
        tout=0.2,
        start_min=0.85,
        end_min=0.5,
        wobble=0.4,
    )
    add(
        "wen",
        p([(0.29, -0.18), (0.17, 0.06), (-0.08, 0.31), (-0.48, 0.5)]),
        w,
        13,
        tin=0.05,
        tout=0.55,
        start_min=0.9,
        end_min=0.1,
        wobble=0.4,
    )
    add(
        "wen",
        p([(-0.27, -0.16), (-0.06, 0.14), (0.18, 0.36), (0.5, 0.47)]),
        w,
        14,
        tin=0.08,
        tout=0.12,
        start_min=0.45,
        end_min=0.6,
        press=0.12,
        wobble=0.4,
    )


def _a(add, cx: float, cy: float, h: float, w: float) -> None:
    def p(pts):
        return [(cx + x * h, cy + y * h) for x, y in pts]

    # Two legs meeting at the apex: one stroke turning that sharply would fold
    # over itself and leave a hole when rasterised.
    add(
        "a",
        p([(-0.41, 0.5), (-0.25, 0.1), (-0.015, -0.49)]),
        w,
        21,
        tin=0.04,
        tout=0.08,
        start_min=0.6,
        end_min=0.85,
        wobble=0.4,
    )
    add(
        "a",
        p([(0.015, -0.49), (0.25, 0.1), (0.41, 0.5)]),
        w,
        23,
        tin=0.08,
        tout=0.08,
        start_min=0.85,
        end_min=0.5,
        wobble=0.4,
    )
    add(
        "a",
        p([(-0.22, 0.15), (0, 0.13), (0.22, 0.14)]),
        w * 0.78,
        22,
        tin=0.05,
        tout=0.15,
        start_min=0.8,
        end_min=0.45,
        wobble=0.4,
    )


def _arrow(add, pts, w: float, head: float) -> None:
    add(
        "arrow",
        pts,
        w,
        31,
        tin=0.12,
        tout=0.04,
        start_min=0.5,
        end_min=0.85,
        wobble=0.4,
    )
    ex, ey = pts[-1]
    dx, dy = ex - pts[-2][0], ey - pts[-2][1]
    length = math.hypot(dx, dy)
    dx, dy = dx / length, dy / length

    def wing(deg: float):
        ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return (ex - head * (dx * ca - dy * sa), ey - head * (dx * sa + dy * ca))

    add(
        "arrow",
        [wing(38), (ex, ey), wing(-38)],
        w * 0.95,
        32,
        corner=True,
        tin=0.08,
        tout=0.08,
        start_min=0.7,
        end_min=0.7,
        wobble=0.2,
    )


def draw(small: bool) -> dict[str, list[str]]:
    layers: dict[str, list[str]] = {name: [] for name in LAYERS}

    def add(layer, pts, w, seed, **kw):
        layers[layer].append(stroke(pts, w=w, seed=seed, **kw))

    if small:
        _wen(add, 330, 390, 380, 66)
        _a(add, 728, 615, 380, 66)
        _arrow(add, [(220, 640), (285, 778), (410, 818), (505, 772)], 46, 46 * 1.6)
    else:
        _wen(add, 345, 400, 340, 44)
        _a(add, 712, 610, 340, 44)
        _arrow(add, [(230, 640), (285, 765), (400, 812), (515, 765)], 30, 30 * 2.0)
    return layers


def _matrix() -> str:
    offset = 512 * (1 - ART_SCALE)
    return f"matrix({ART_SCALE:.4f} 0 0 {ART_SCALE:.4f} {offset:.2f} {offset:.2f})"


def _group(name: str, colour: str, paths: list[str]) -> str:
    body = "".join(f'<path d="{d}"/>' for d in paths)
    return f'<g id="{name}" fill="{colour}">{body}</g>'


def flat_svg(palette: str, small: bool) -> str:
    pal = PALETTES[palette]
    layers = draw(small)
    groups = "".join(_group(n, pal[n], layers[n]) for n in LAYERS)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">'
        f'<rect id="background" width="1024" height="1024" fill="{pal["bg"]}"/>'
        f'<g id="artwork" transform="{_matrix()}">{groups}</g></svg>\n'
    )


def layer_svg(name: str) -> str:
    """One Icon Composer layer: transparent canvas, just that layer's strokes."""
    paths = draw(small=False)[name]
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">'
        f'<g transform="{_matrix()}">{_group(name, PALETTES["light"][name], paths)}</g></svg>\n'
    )


def _srgb(hex_colour: str) -> str:
    h = hex_colour.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))
    return f"srgb:{r:.5f},{g:.5f},{b:.5f},1.00000"


def icon_json() -> dict:
    """``icon.json`` of the Icon Composer document.

    Light, dark and tinted colours are explicit; the clear appearance is left
    to the system, which derives it from the layer shapes.  ``GLASS`` holds
    the Liquid Glass settings for the letters.
    """
    layers = []
    for name in LAYERS:
        layers.append(
            {
                "name": name,
                "image-name": f"{name}.svg",
                "glass": True,
                "fill-specializations": [
                    {"value": {"solid": _srgb(PALETTES["light"][name])}},
                    {
                        "appearance": "dark",
                        "value": {"solid": _srgb(PALETTES["dark"][name])},
                    },
                    {
                        "appearance": "tinted",
                        "value": {"solid": _srgb(PALETTES["tinted"][name])},
                    },
                ],
            }
        )
    return {
        "fill-specializations": [
            {"value": {"solid": _srgb(PALETTES["light"]["bg"])}},
            {"appearance": "dark", "value": {"solid": _srgb(PALETTES["dark"]["bg"])}},
            {
                "appearance": "tinted",
                "value": {"solid": _srgb(PALETTES["tinted"]["bg"])},
            },
        ],
        "groups": [{"layers": layers, **GLASS}],
        "supported-platforms": {"squares": ["macOS"]},
    }


def outputs() -> dict[Path, str]:
    branding = REPO_ROOT / "assets" / "branding"
    out = {
        branding / "app-icon.svg": flat_svg("light", small=False),
        branding / "app-icon-small.svg": flat_svg("light", small=True),
        branding / "app-icon-dark.svg": flat_svg("dark", small=False),
        REPO_ROOT / "ui" / "src" / "assets" / "brand-mark.svg": flat_svg(
            "light", small=True
        ),
        ICON_DOC / "icon.json": json.dumps(icon_json(), indent=2, ensure_ascii=False)
        + "\n",
    }
    for name in LAYERS:
        out[ICON_DOC / "Assets" / f"{name}.svg"] = layer_svg(name)
    return out


def main() -> None:
    check = "--check" in sys.argv[1:]
    stale = []
    for path, text in outputs().items():
        rel = path.relative_to(REPO_ROOT)
        if check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                stale.append(str(rel))
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"已写出 {rel}（{len(text) // 1024} KB）")
    if stale:
        raise SystemExit(
            "图标源文件和生成器不一致，请重新运行 wen_to_a_mark.py：" + "、".join(stale)
        )


if __name__ == "__main__":
    main()
