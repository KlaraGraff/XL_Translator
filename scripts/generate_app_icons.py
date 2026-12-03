"""Regenerate the bundle icons from the「倒影」artwork SVGs.

Sources (drawn by ``scripts/app_icon/reflection_mark.py``):

* ``assets/branding/app-icon.svg``       – the full drawing, 48px and up;
* ``assets/branding/app-icon-small.svg`` – the bolder drawing for 16–32px.

The 26px mark in the app's sidebar (``ui/src/assets/brand-mark.svg``) is the
small drawing too, so the Dock icon and the mark in the window are one thing.

Run from the repository root (only Pillow is needed, on any OS)::

    python3 scripts/generate_app_icons.py

It rewrites every file listed under ``bundle.icon`` in
``src-tauri/tauri.conf.json`` plus ``assets/branding/app-icon.png``.

Shapes:

* macOS (``icon.icns``): Apple's grid – a 824px continuous-corner square
  centred on a 1024px canvas, with the soft shadow macOS icons carry; sizes
  below 48px use the small drawing.
* Windows and the PNGs (``icon.ico``, ``*.png``): the same rounded square with a
  little air around it, small drawing at 16–32px so the taskbar and file
  lists stay legible.

The SVGs only use filled polygons (``M x,y L … Z``) and one luminance mask, so
they are rasterised here with Pillow instead of pulling in an SVG library.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

REPO_ROOT = Path(__file__).resolve().parent.parent
ICONS_DIR = REPO_ROOT / "src-tauri" / "icons"
BRANDING_DIR = REPO_ROOT / "assets" / "branding"
FULL_SVG = BRANDING_DIR / "app-icon.svg"
SMALL_SVG = BRANDING_DIR / "app-icon-small.svg"

SVG_NS = "{http://www.w3.org/2000/svg}"
CANVAS = 1024
# Drawn at 4x of the target (at least 1024) and downsampled.
SUPERSAMPLE = 4
SMALL_MAX = 32

# macOS: Apple's 1024 template puts the 824px body at 100px from each edge.
MAC_INSET = 100 / 1024
# Windows / PNG: a little air so it doesn't look oversized next to neighbours;
# at 16–32px every pixel counts, so the plate nearly fills the square.
PLATE_INSET = 0.06
SMALL_PLATE_INSET = 1 / 32
SUPERELLIPSE_N = 5

PNG_OUTPUTS = {
    "32x32.png": 32,
    "128x128.png": 128,
    "128x128@2x.png": 256,
    "icon.png": 512,
}
ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)
ICNS_SIZES = (16, 32, 64, 128, 256, 512, 1024)


def _parse_points(d: str) -> list[tuple[float, float]]:
    if re.search(r"[^MLZ0-9.,\s-]", d):
        raise SystemExit(
            "图标 SVG 只支持 M/L/Z 组成的多边形，请用 reflection_mark.py 重新生成。"
        )
    nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", d)]
    return list(zip(nums[0::2], nums[1::2]))


def _hex(colour: str) -> tuple[int, int, int, int]:
    colour = colour.lstrip("#")
    return int(colour[0:2], 16), int(colour[2:4], 16), int(colour[4:6], 16), 255


def render_artwork(svg: Path, size: int) -> Image.Image:
    """The full-bleed square artwork (background + strokes), no plate shape."""
    root = ET.parse(svg).getroot()
    work = max(size * SUPERSAMPLE, CANVAS)
    unit = work / CANVAS
    background = root.find(f"{SVG_NS}rect[@id='background']")
    artwork = root.find(f"{SVG_NS}g[@id='artwork']")
    if background is None or artwork is None:
        raise SystemExit(
            f"{svg} 缺少 background 或 artwork，请用 reflection_mark.py 重新生成。"
        )
    a, _, _, d, e, f = (
        float(v)
        for v in re.findall(
            r"-?[\d.]+", artwork.get("transform", "matrix(1 0 0 1 0 0)")
        )
    )

    def place(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
        return [((a * x + e) * unit, (d * y + f) * unit) for x, y in points]

    image = Image.new("RGBA", (work, work), _hex(background.get("fill", "#ffffff")))
    strokes = Image.new("RGBA", (work, work), (0, 0, 0, 0))
    draw = ImageDraw.Draw(strokes)
    for group in artwork.findall(f"{SVG_NS}g"):
        fill = _hex(group.get("fill", "#000000"))
        for path in group.findall(f"{SVG_NS}path"):
            draw.polygon(place(_parse_points(path.get("d", ""))), fill=fill)

    mask_el = root.find(f".//{SVG_NS}mask")
    if mask_el is not None and artwork.get("mask"):
        keep = Image.new("L", (work, work), 255)
        cut = ImageDraw.Draw(keep)
        for path in mask_el.findall(f"{SVG_NS}path"):
            cut.polygon(place(_parse_points(path.get("d", ""))), fill=0)
        strokes.putalpha(ImageChops.multiply(strokes.getchannel("A"), keep))

    image.alpha_composite(strokes)
    return image


def _superellipse(work: int, inset: float) -> Image.Image:
    import math

    mask = Image.new("L", (work, work), 0)
    centre, radius = work / 2, work / 2 - work * inset
    points = []
    for i in range(720):
        t = i / 720 * 2 * math.pi
        ct, st = math.cos(t), math.sin(t)
        points.append(
            (
                centre + radius * math.copysign(abs(ct) ** (2 / SUPERELLIPSE_N), ct),
                centre + radius * math.copysign(abs(st) ** (2 / SUPERELLIPSE_N), st),
            )
        )
    ImageDraw.Draw(mask).polygon(points, fill=255)
    return mask


def render_icon(size: int, *, mac: bool = False) -> Image.Image:
    small = size <= SMALL_MAX
    art = render_artwork(SMALL_SVG if small else FULL_SVG, size)
    work = art.width
    if mac:
        inset = MAC_INSET
    else:
        inset = SMALL_PLATE_INSET if small else PLATE_INSET
    plate = _superellipse(work, inset)
    # Scale the artwork into the plate so the drawing keeps its proportions.
    body = round(work * (1 - 2 * inset))
    pad = (work - body) // 2
    shaped = Image.new("RGBA", (work, work), (0, 0, 0, 0))
    shaped.paste(art.resize((body, body), Image.LANCZOS), (pad, pad))
    shaped.putalpha(ImageChops.multiply(shaped.getchannel("A"), plate))

    canvas = Image.new("RGBA", (work, work), (0, 0, 0, 0))
    if mac and not small:
        # The soft drop shadow of Apple's template: ~28% black, offset down.
        shadow = Image.new("RGBA", (work, work), (0, 0, 0, 0))
        shadow.putalpha(plate.point(lambda v: v * 72 // 255))
        shadow = shadow.filter(ImageFilter.GaussianBlur(work * 10 / 1024))
        canvas.alpha_composite(shadow, (0, round(work * 10 / 1024)))
    canvas.alpha_composite(shaped)
    return canvas.resize((size, size), Image.LANCZOS)


def main() -> None:
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    for name, size in PNG_OUTPUTS.items():
        render_icon(size).save(ICONS_DIR / name)
        print(f"已写出 {name}（{size}×{size}）")

    render_icon(512).save(BRANDING_DIR / "app-icon.png")
    print("已写出 assets/branding/app-icon.png")

    ico = [render_icon(size) for size in ICO_SIZES]
    ico[-1].save(
        ICONS_DIR / "icon.ico",
        sizes=[(s, s) for s in ICO_SIZES],
        append_images=ico[:-1],
    )
    print("已写出 icon.ico（" + "、".join(str(s) for s in ICO_SIZES) + "）")

    icns = [render_icon(size, mac=True) for size in ICNS_SIZES]
    icns[-1].save(ICONS_DIR / "icon.icns", append_images=icns[:-1])
    print("已写出 icon.icns（" + "、".join(str(s) for s in ICNS_SIZES) + "）")


if __name__ == "__main__":
    main()
