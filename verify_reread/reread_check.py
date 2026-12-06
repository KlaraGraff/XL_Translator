"""#277 后续实验（临时，合并前删）：扫描页上含数字的行，第二个模型（或同一模型）把这一小块放大后单独再读，
看「两遍一样就用、不一样读第三遍取多数、还不行才复核」能抓住多少读错。只读字，不出图。

在 maple 的 Mac 上跑（key 只在应用数据里）：
    <python> reread_check.py --repo <仓库工作树> --label r1
- 应用数据的 json 拷到临时目录再读（plugins/ 只读链接），不改设置、不碰记忆库，不打印、不保存 key。
- 每页：本机文字识别找行 → 第一遍和软件一样（文本翻译模型看整页画框图逐框读，core.pdf_page_text_list）
  → 含数字的行裁成小块放大，不给前一遍的读法，文本翻译模型、审核模型各读两遍（crop_t1/t2、crop_r1/r2）。
- 输出 out/<label>/<page>.json：每行的本地识别、第一遍、四次小块读、正确答案（按 truth.json 最像的一行）。
"""
from __future__ import annotations

import argparse
import copy
import difflib
import json
import os
import re
import shutil
import sys
import tempfile
import time
import unicodedata
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
PAGES = ["p1h", "p3h", "p1s", "p2s", "p3s", "p4s"]
# 小块拼成一张印编号的单子发一次（和产品 core/pdf_page_reread.build_sheet 一样）。t1 那轮一块一张图发，
# 重度模糊页上模型把读法对错一位
CROP_BATCH = 12
CROP_PROMPT = (
    "The attached image is a sheet of strips cut from a scanned document page, stacked top to bottom and "
    "separated by grey lines. Each strip has its id printed in red in the left margin, like [1], [2]. "
    "Transcribe the printed text in each strip exactly, character by character: digits, letters (keep "
    "upper/lower case), punctuation, units, symbols and Chinese characters. Only read what is inside that "
    "strip, never text from the strip above or below, and do not read the red id. Do not correct, complete "
    "or guess from context. If any character is too blurry to be sure, still give your best reading and set "
    "unsure to true. If a strip shows no text, give an empty text. Reply with JSON only, one entry per id: "
    '{"boxes": [{"id": 1, "text": "...", "unsure": false}]}'
)


def build_sheet(crops: list[Path], path: Path) -> Path:
    """几小块从上到下拼成一张图，左边红字印 [1]、[2]……，块之间留白加灰线。模型按印在图上的编号回答，
    不靠附图顺序（实验里按附图顺序数会错一位）。"""
    from PIL import Image, ImageDraw, ImageFont

    pieces = []
    for crop in crops:
        with Image.open(crop) as picture:
            piece = picture.convert("RGB")
        if piece.width > 1600:
            factor = 1600 / piece.width
            piece = piece.resize((1600, max(1, int(piece.height * factor))),
                                 Image.Resampling.LANCZOS)
        pieces.append(piece)
    width = 120 + max(piece.width for piece in pieces) + 24
    height = sum(piece.height for piece in pieces) + 24 * (len(pieces) + 1)
    sheet = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=40)
    top = 24
    for number, piece in enumerate(pieces, 1):
        sheet.paste(piece, (120, top))
        label_y = top + max(0, (piece.height - 44) // 2)
        draw.text((10, label_y), f"[{number}]", fill=(220, 0, 0), font=font)
        line_y = top + piece.height + 24 // 2
        if number < len(pieces):
            draw.line([(0, line_y), (width, line_y)], fill=(150, 150, 150), width=2)
        top += piece.height + 24
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    return path


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", str(text or ""))
    text = text.replace("–", "-").replace("—", "-").replace("−", "-").replace("·", "-")
    return re.sub(r"\s+", "", text)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--pages", default=",".join(PAGES))
    # 只跑其中几种小块再读（审核模型慢，一页 25 分钟还会超时）：如 crop_t1,crop_t2
    ap.add_argument("--keys", default="crop_t1,crop_t2,crop_r1,crop_r2")
    ap.add_argument("--out", default=str(HERE / "out"))
    ap.add_argument("--appdata", default=str(Path.home() / "Library/Application Support/Translator"))
    a = ap.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="reread-"))
    src = Path(a.appdata)
    for name in os.listdir(src):
        p = src / name
        if p.is_file() and p.suffix == ".json" and p.stat().st_size < 50_000_000:
            shutil.copy2(p, tmp / name)
    if (src / "plugins").is_dir():
        os.symlink(src / "plugins", tmp / "plugins")
    os.environ["TRANSLATOR_APP_DATA_DIR"] = str(tmp)
    sys.path.insert(0, str(Path(a.repo).resolve()))

    from PIL import Image

    from api.surfaces.pdf import _page_text_hooks
    from core import pdf_page_text_list as ptl
    from core.pdf_review import OpenAICompatiblePdfReviewClient
    from core.pdf_vector.common import fitz
    from settings import load_settings

    settings = load_settings()
    configs = ptl._reader_configs(settings)
    print("读字模型:", [(label, getattr(c, "model", "")) for label, c in configs], flush=True)
    if not configs:
        raise SystemExit("没有能看图的模型")
    by_label = dict(configs)
    text_cfg = by_label.get("文本翻译模型") or configs[0][1]
    review_cfg = by_label.get("图像翻译审核模型") or text_cfg
    hooks = _page_text_hooks(settings)
    if hooks is None or getattr(hooks, "ocr_reader", None) is None:
        raise SystemExit("文字识别组件不可用")
    truth_all = json.loads((HERE / "inputs" / "truth.json").read_text(encoding="utf-8"))
    calls = {"n": 0}

    def asker(config: Any):
        def ask(instructions: str, user_text: str, images: list[Path]) -> str:
            calls["n"] += 1
            client = OpenAICompatiblePdfReviewClient(timeout_seconds=ptl.READ_TIMEOUT_SECONDS)
            return client.read_images(model_config=config, instructions=instructions, user_text=user_text,
                                      images=images)
        return ask

    out = Path(a.out) / a.label
    out.mkdir(parents=True, exist_ok=True)
    for page_name in [p for p in a.pages.split(",") if p]:
        started = time.time()
        work = Path(tempfile.mkdtemp(prefix=f"reread-{page_name}-"))
        page_pdf = ptl.make_page_pdf(work / "page.pdf", image_path=HERE / "inputs" / f"{page_name}.png")
        rows, _lang = ptl.read_rows(page_pdf, work, ocr_reader=hooks.ocr_reader,
                                    tesseract=getattr(hooks, "tesseract", None),
                                    tesseract_languages=getattr(hooks, "tesseract_languages", None))
        local = [str(r.get("source_text") or "") for r in rows]
        first = copy.deepcopy(rows)
        error = ""
        try:
            ptl.read_boxes_with_model(first, page_pdf, work / "first", asker(text_cfg))
        except Exception as exc:  # noqa: BLE001
            error = f"first: {exc!r}"
        targets = [i for i, r in enumerate(rows) if r.get("display_box") and (
            any(ch.isdigit() for ch in local[i]) or any(ch.isdigit() for ch in str(first[i].get("source_text") or "")))]
        with fitz.open(page_pdf) as doc:
            pg = doc[0]
            zoom = ptl.READ_DPI / 72.0
            pix = pg.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        crops: list[Path] = []
        for i in targets:
            x0, y0, x1, y1 = (float(v) for v in rows[i]["display_box"])
            h = max(8.0, y1 - y0)
            box = (max(0, int(x0 - 0.6 * h)), max(0, int(y0 - 0.35 * h)),
                   min(image.width, int(x1 + 0.6 * h)), min(image.height, int(y1 + 0.35 * h)))
            piece = image.crop(box)
            factor = min(4.0, max(1.0, 128.0 / max(1, piece.height)))
            piece = piece.resize((int(piece.width * factor), int(piece.height * factor)), Image.LANCZOS)
            path = work / "crops" / f"{i}.png"
            path.parent.mkdir(exist_ok=True)
            piece.save(path)
            crops.append(path)
        readings: dict[str, list[tuple[str, bool]]] = {}
        wanted = [k for k in a.keys.split(",") if k]
        for key, cfg in (("crop_t1", text_cfg), ("crop_t2", text_cfg), ("crop_r1", review_cfg), ("crop_r2", review_cfg)):
            if key not in wanted:
                continue
            got: list[tuple[str, bool]] = []
            for start in range(0, len(crops), CROP_BATCH):
                batch = crops[start:start + CROP_BATCH]
                try:
                    sheet = build_sheet(batch, work / "sheets" / f"{key}-{start}.png")
                    reply = asker(cfg)(CROP_PROMPT, "Read every numbered strip.", [sheet])
                    parsed = ptl.parse_box_reply(reply)
                except Exception as exc:  # noqa: BLE001
                    error += f" {key}: {exc!r}"
                    parsed = {}
                got.extend(parsed.get(n, ("", False)) for n in range(1, len(batch) + 1))
            readings[key] = got
        lines = [t for t in truth_all[page_name[:2]] if any(ch.isdigit() for ch in t)]
        records = []
        for k, i in enumerate(targets):
            cands = [local[i], str(first[i].get("source_text") or "")]
            best, score = "", 0.0
            for line in lines:
                s = max(difflib.SequenceMatcher(None, norm(c), norm(line)).ratio() for c in cands)
                if s > score:
                    best, score = line, s
            records.append({
                "i": i, "box": rows[i]["display_box"], "local": local[i],
                "first": str(first[i].get("source_text") or ""), "first_unsure": bool(first[i].get("model_read_unsure")),
                **{key: readings[key][k][0] for key in readings},
                **{key + "_unsure": readings[key][k][1] for key in readings},
                "truth": best, "truth_score": round(score, 3),
            })
        result = {"page": page_name, "label": a.label, "text_model": getattr(text_cfg, "model", ""),
                  "review_model": getattr(review_cfg, "model", ""), "rows": len(rows), "targets": len(targets),
                  "seconds": round(time.time() - started, 1), "error": error.strip(), "records": records}
        (out / f"{page_name}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{a.label} {page_name}: 行 {len(rows)}，含数字 {len(targets)}，{result['seconds']}s，调用累计 {calls['n']}"
              + (f"，错误 {result['error']}" if result["error"] else ""), flush=True)
        shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
