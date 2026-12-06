"""kit 的干净测试页 → 带文字层的 PDF：页图当背景，PP-OCR 找到的每行字写成看不见的文字层（扫描件做过 OCR 那种）。"""
import sys, json, difflib
from pathlib import Path
sys.path.insert(0, "/home/user/XL_Translator")
import fitz
from PIL import Image
from core.pdf_vector.cjk_ocr import ppocr_rows
from core.ppocr_engine import PPOCR
eng = PPOCR('/tmp/ppocr/PP-OCRv6_det_small.onnx', '/tmp/ppocr/PP-OCRv6_rec_small.onnx')
truth = json.load(open("/tmp/exp277/kit/truth.json"))
out = Path("/tmp/t277/inputs"); out.mkdir(exist_ok=True)
for name in ("p1", "p2", "p3", "p4"):
    img = Image.open(f"/tmp/exp277/kit/{name}.png")
    rows = ppocr_rows(img.convert("L"), eng)
    w, h = img.size
    scale = 72.0 / 200.0
    doc = fitz.open(); page = doc.new_page(width=w * scale, height=h * scale)
    page.insert_image(page.rect, filename=f"/tmp/exp277/kit/{name}.png")
    lines = truth[name]
    fixed = 0
    for r in rows:
        text = r["source_text"]
        m = difflib.get_close_matches(text, lines, n=1, cutoff=0.75)
        if m and m[0] != text:
            text = m[0]; fixed += 1
        x0, y0, x1, y1 = [v * scale for v in (r.get("display_box") or r.get("bbox_px") or ())]
        size = max(4.0, (y1 - y0) * 0.8)
        page.insert_text((x0, y1 - (y1 - y0) * 0.2), text, fontsize=size, fontname="china-s", render_mode=3)
    doc.save(out / f"{name}.pdf", garbage=4, deflate=True)
    doc.close()
    print(name, len(rows), "rows; fixed to truth:", fixed, list(rows[0].keys()))
