"""Build the public OCR test pages: per language a document page, a scan-like copy of it, and a drawing sheet.

    python make_samples.py OUT_DIR

Writes OUT_DIR/<lang>_<kind>.png plus OUT_DIR/gt.json (ground-truth lines from the PDF text layer:
text, box in image pixels, rotated flag). Everything is deterministic (fixed seeds).
"""
from __future__ import annotations

import io
import json
import math
import random
import sys
import unicodedata
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
from texts import TEXTS  # noqa: E402

DOC_DPI = 200
DRAW_DPI = 300


def _css(lang: str) -> str:
    rtl = "direction: rtl; text-align: right;" if lang == "ar" else ""
    return f"* {{ font-family: sans-serif; {rtl} }} td, th {{ border: 0.6pt solid black; padding: 2pt 4pt; }} table {{ border-collapse: collapse; }}"


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_doc(lang: str, t: dict) -> pymupdf.Document:
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    rows = "".join("<tr>" + "".join(f"<td>{_esc(c)}</td>" for c in r) + "</tr>" for r in t["table"])
    html = (f"<h2 style='font-size:17pt'>{_esc(t['title'])}</h2>"
            + "".join(f"<p style='font-size:10.5pt; line-height:1.45'>{_esc(p)}</p>" for p in t["paras"])
            + f"<table style='font-size:9.5pt'>{rows}</table>"
            + f"<p style='font-size:8pt'>{_esc(t['labels'][18])}</p>")
    page.insert_htmlbox(pymupdf.Rect(60, 60, 535, 800), html, css=_css(lang))
    return doc


def build_drawing(lang: str, t: dict) -> pymupdf.Document:
    rnd = random.Random(f"draw-{lang}")
    doc = pymupdf.open()
    W, H = 1191, 842
    page = doc.new_page(width=W, height=H)
    shape = page.new_shape()
    shape.draw_rect(pymupdf.Rect(20, 20, W - 20, H - 20))
    # room grid
    xs = [60, 260, 420, 600, 780, 900]
    ys = [60, 230, 400, 560]
    for x in xs:
        shape.draw_line((x, ys[0]), (x, ys[-1]))
    for y in ys:
        shape.draw_line((xs[0], y), (xs[-1], y))
    # 45-degree hatch in one room (labels are placed over it)
    hx0, hy0, hx1, hy1 = 600, 400, 780, 560
    hw, hh = hx1 - hx0, hy1 - hy0
    for k in range(8, hw + hh, 8):
        p1 = (hx0 + k, hy0) if k <= hw else (hx1, hy0 + k - hw)
        p2 = (hx0, hy0 + k) if k <= hh else (hx0 + k - hh, hy1)
        shape.draw_line(p1, p2)
    # dimension line on top
    shape.draw_line((60, 45), (900, 45))
    for x in xs:
        shape.draw_line((x, 38), (x, 52))
    # title block
    tb = pymupdf.Rect(930, 600, W - 30, H - 30)
    shape.draw_rect(tb)
    for k in range(1, 6):
        y = tb.y0 + k * tb.height / 6
        shape.draw_line((tb.x0, y), (tb.x1, y))
    shape.draw_line((tb.x0 + 70, tb.y0), (tb.x0 + 70, tb.y1))
    shape.finish(color=(0, 0, 0), width=0.6)
    shape.commit()

    css = _css(lang)
    labels = t["labels"]
    rooms = [((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2) for j in range(3) for i in range(5)]

    def put(text, cx, cy, size, rotate=0, width=160, lines=1):
        h = size * 2.4 * lines
        if rotate in (90, 270):
            r = pymupdf.Rect(cx - h / 2, cy - width / 2, cx + h / 2, cy + width / 2)
        else:
            r = pymupdf.Rect(cx - width / 2, cy - h / 2, cx + width / 2, cy + h / 2)
        spare, scale = page.insert_htmlbox(
            r, f"<p style='font-size:{size}pt; text-align:center'>{_esc(text)}</p>", css=css, rotate=rotate)
        assert spare >= 0 and scale == 1, (lang, text, spare, scale)

    put(labels[0], 300, 590, 12, width=320)             # sheet title under the plan
    for k, (cx, cy) in enumerate(rooms[:10]):           # room names, 6-9 pt
        put(labels[1 + k], cx, cy, rnd.choice([6, 7, 8, 9]), width=170)
    put(labels[11], 110, 420, 6.5, width=80)            # level mark
    put(labels[12], 160, 36, 7, width=80)               # dimensions on the dimension line
    put(labels[13], 510, 36, 7, width=80)
    put(labels[14], 590, 480, 6, rotate=90, width=150)  # vertical note next to a wall
    put(labels[15], 690, 480, 8, width=175)             # label over the hatch
    put(labels[16], 840, 480, 6, rotate=90, width=150)
    put(labels[17], 340, 480, 7, width=170, lines=2)
    put(labels[18], 300, 640, 7, width=560)             # long note
    put(labels[19], 300, 670, 7, width=320)
    cells = labels[20:]                                 # title block
    for k, text in enumerate(cells[:6]):
        y = tb.y0 + (k + 0.5) * tb.height / 6
        if k == 0:
            put(text, (tb.x0 + tb.x1) / 2, y, 7, width=tb.width - 6)
        else:
            put(text, tb.x0 + 35, y, 6, width=68)
    return doc


def gt_lines(page: pymupdf.Page, dpi: int) -> list[dict]:
    z = dpi / 72
    out = []
    for b in page.get_text("dict")["blocks"]:
        for ln in b.get("lines", []):
            text = "".join(s["text"] for s in ln["spans"]).strip()
            if not text:
                continue
            x0, y0, x1, y1 = ln["bbox"]
            rotated = abs(ln["dir"][1]) > 0.5
            out.append({"text": unicodedata.normalize("NFKC", text), "box": [x0 * z, y0 * z, x1 * z, y1 * z],
                        "rotated": rotated})
    return out


def render(page: pymupdf.Page, dpi: int) -> Image.Image:
    pix = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY)
    return Image.frombytes("L", (pix.width, pix.height), pix.samples)


def scanify(img: Image.Image, seed: str) -> Image.Image:
    rnd = np.random.default_rng(sum(map(ord, seed)))
    w, h = img.size
    im = img.resize((int(w * 0.75), int(h * 0.75)), Image.BILINEAR)      # ~150 dpi scan
    im = im.rotate(0.6, resample=Image.BICUBIC, fillcolor=255, expand=False)
    im = im.filter(ImageFilter.GaussianBlur(0.7))
    a = np.asarray(im).astype(np.float32)
    a = a * 0.85 + 30 + rnd.normal(0, 9, a.shape)                         # grey paper + noise
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=55)
    return Image.open(io.BytesIO(buf.getvalue())).convert("L")


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    gt = {}
    for lang, t in TEXTS.items():
        d = build_doc(lang, t)
        d.save(out / f"{lang}_doc.pdf")
        img = render(d[0], DOC_DPI)
        img.save(out / f"{lang}_doc.png")
        lines = gt_lines(d[0], DOC_DPI)
        gt[f"{lang}_doc"] = {"lang": lang, "kind": "doc", "lines": lines}
        scan = scanify(img, lang)
        scan.save(out / f"{lang}_scan.png")
        sl = [dict(x, box=[v * 0.75 for v in x["box"]]) for x in lines]
        gt[f"{lang}_scan"] = {"lang": lang, "kind": "scan", "lines": sl}
        dr = build_drawing(lang, t)
        dr.save(out / f"{lang}_drawing.pdf")
        dimg = render(dr[0], DRAW_DPI)
        dimg.save(out / f"{lang}_drawing.png")
        dl = gt_lines(dr[0], DRAW_DPI)
        gt[f"{lang}_drawing"] = {"lang": lang, "kind": "drawing", "lines": dl}
        # the same sheet as a paper scan (~225 dpi, grey, noisy, slightly turned)
        scanify(dimg, "d" + lang).save(out / f"{lang}_drawscan.png")
        gt[f"{lang}_drawscan"] = {"lang": lang, "kind": "drawscan",
                                  "lines": [dict(x, box=[v * 0.75 for v in x["box"]]) for x in dl]}
        print(lang, len(lines), len(gt[f"{lang}_drawing"]["lines"]))
    for other in ("ru", "ko"):
        mixed = dict(TEXTS["zh"])
        mixed["labels"] = [TEXTS["zh"]["labels"][i] if i % 2 == 0 else TEXTS[other]["labels"][i]
                           for i in range(min(len(TEXTS["zh"]["labels"]), len(TEXTS[other]["labels"])))]
        key = f"zh{other}"
        dr = build_drawing(key, mixed)
        dimg = render(dr[0], DRAW_DPI)
        dimg.save(out / f"{key}_drawing.png")
        dl = gt_lines(dr[0], DRAW_DPI)
        gt[f"{key}_drawing"] = {"lang": key, "kind": "drawing", "lines": dl}
        scanify(dimg, "d" + key).save(out / f"{key}_drawscan.png")
        gt[f"{key}_drawscan"] = {"lang": key, "kind": "drawscan",
                                 "lines": [dict(x, box=[v * 0.75 for v in x["box"]]) for x in dl]}
        print(key, len(dl))
    (out / "gt.json").write_text(json.dumps(gt, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
