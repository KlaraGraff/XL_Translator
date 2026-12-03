"""Draw the「倒影」app icon artwork and write it out as SVG.

The icon: a hand-drawn A above a waterline, and its reflection in the water is
「文」.  The reflection is cut by three thin ripples (an SVG mask), so it reads
as being under the water.

Two drawings are kept:

* full  – Dock, Finder, installer, anything 48px and up;
* small – 16 to 32px (Windows taskbar, file lists, the 26px mark in the app's
  sidebar): thicker strokes, larger artwork, the reflection reduced to the
  bones of 「文」 and no ripples, which would only turn to mush at that size.

Run from the repository root (needs numpy, which ``requirements-test.txt``
installs)::

    python3 scripts/app_icon/reflection_mark.py

It rewrites ``assets/branding/app-icon*.svg`` and ``ui/src/assets/brand-mark.svg``.
``scripts/generate_app_icons.py`` then turns the SVGs into the bundle icons.
The strokes are seeded, so a re-run without edits gives identical files.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brush import stroke

REPO_ROOT = Path(__file__).resolve().parents[2]

# 沙灰 (maple chose it 2026-12-03); the dark set is for the macOS 26 dark
# appearance and is not bundled yet.
PALETTES = {
    "light": {"bg": "#E6E2D3", "ink": "#2B2723", "accent": "#C8643A"},
    "dark": {"bg": "#1E1D1C", "ink": "#EFE6D6", "accent": "#EA8C5C"},
}

LINE = {"tin": 0.05, "tout": 0.15, "end_min": 0.45, "start_min": 0.8}


def _wave(
    x0: float, x1: float, y: float, amp: float, n: int
) -> list[tuple[float, float]]:
    return [
        (x0 + (x1 - x0) * k / (n * 4), y + amp * math.sin(k * math.pi / 2))
        for k in range(n * 4 + 1)
    ]


def build(palette: str, small: bool) -> str:
    pal = PALETTES[palette]
    k = 1.45 if small else 1.0  # stroke weight
    groups: dict[str, list[str]] = {
        "letter-a": [],
        "waterline": [],
        "reflection": [],
        "ripples": [],
    }

    def add(group: str, pts, w: float, **kw) -> None:
        groups[group].append(stroke(pts, w=w * k, **kw))

    top = 220 if small else 236
    add(
        "letter-a",
        [
            (398, 520),
            (430, 440),
            (474, 330),
            (506, top + 6),
            (514, top),
            (522, top + 6),
            (552, 330),
            (594, 440),
            (628, 520),
        ],
        46,
        tin=0.05,
        tout=0.12,
        end_min=0.45,
        start_min=0.6,
        seed=301,
    )
    add("letter-a", [(452, 428), (512, 424), (574, 428)], 30, seed=302, **LINE)
    if small:
        add(
            "waterline",
            _wave(250, 774, 572, 9, 2),
            26,
            tin=0.08,
            tout=0.2,
            end_min=0.3,
            seed=303,
        )
        add("reflection", [(436, 650), (512, 647), (590, 650)], 26, seed=308, **LINE)
        add(
            "reflection",
            [(566, 664), (532, 720), (444, 790)],
            26,
            tin=0.05,
            tout=0.4,
            end_min=0.2,
            seed=309,
        )
        add(
            "reflection",
            [(462, 676), (512, 740), (586, 790)],
            26,
            tin=0.05,
            tout=0.4,
            end_min=0.2,
            seed=310,
        )
    else:
        add(
            "waterline",
            _wave(226, 798, 572, 9, 4),
            26,
            tin=0.08,
            tout=0.2,
            end_min=0.3,
            seed=303,
        )
        add(
            "reflection",
            [(500, 616), (514, 640)],
            30,
            tin=0.2,
            tout=0.5,
            end_min=0.4,
            start_min=0.7,
            seed=304,
        )
        add("reflection", [(414, 664), (512, 660), (610, 663)], 28, seed=305, **LINE)
        add(
            "reflection",
            [(574, 676), (536, 728), (430, 792)],
            28,
            tin=0.05,
            tout=0.45,
            end_min=0.12,
            seed=306,
        )
        add(
            "reflection",
            [(452, 688), (510, 750), (606, 794)],
            28,
            tin=0.05,
            tout=0.35,
            end_min=0.2,
            seed=307,
        )
        for x0, x1, y, w in [
            (420, 500, 712, 9),
            (540, 612, 742, 8),
            (446, 520, 772, 7),
        ]:
            add(
                "ripples",
                [(x0, y), ((x0 + x1) / 2, y - 1), (x1, y)],
                w,
                tin=0.3,
                tout=0.3,
                end_min=0.3,
                start_min=0.3,
                wobble=0.3,
                seed=int(x0 + y),
            )

    scale = 1.2 if small else 1.0
    offset = 512 * (1 - scale)
    colour = {
        "letter-a": pal["ink"],
        "waterline": pal["ink"],
        "reflection": pal["accent"],
    }
    body = "".join(
        f'<g id="{g}" fill="{colour[g]}">'
        + "".join(f'<path d="{d}"/>' for d in groups[g])
        + "</g>"
        for g in ("letter-a", "waterline", "reflection")
    )
    mask = ""
    mask_ref = ""
    if groups["ripples"]:
        mask = (
            '<defs><mask id="ripples" maskUnits="userSpaceOnUse" x="0" y="0" width="1024" height="1024">'
            '<rect width="1024" height="1024" fill="#fff"/>'
            + "".join(f'<path d="{d}" fill="#000"/>' for d in groups["ripples"])
            + "</mask></defs>"
        )
        mask_ref = ' mask="url(#ripples)"'
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">'
        f'{mask}<rect id="background" width="1024" height="1024" fill="{pal["bg"]}"/>'
        f'<g id="artwork" transform="matrix({scale:g} 0 0 {scale:g} {offset:g} {offset:g})"{mask_ref}>{body}</g></svg>\n'
    )


def main() -> None:
    branding = REPO_ROOT / "assets" / "branding"
    outputs = {
        branding / "app-icon.svg": build("light", small=False),
        branding / "app-icon-small.svg": build("light", small=True),
        branding / "app-icon-dark.svg": build("dark", small=False),
        REPO_ROOT / "ui" / "src" / "assets" / "brand-mark.svg": build(
            "light", small=True
        ),
    }
    for path, svg in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(svg, encoding="utf-8")
        print(f"已写出 {path.relative_to(REPO_ROOT)}（{len(svg) // 1024} KB）")


if __name__ == "__main__":
    main()
