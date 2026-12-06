"""#277 后续实验（临时，合并前删）：整页再读。小块单独读（reread_check.py 的 t1/s1）在重度模糊页上
模型没有上下文就乱编（一页 53 行错 42 行），多数票反而把对的改错。这里改成和第一遍一样看整页、
只给含数字的那些行画框再读，比较：
- w_h1/w_h2：框旁给本地识别的读法作提示（和第一遍一样）；
- w_n1/w_n2：不给提示，模型独立读（错得不跟第一遍一样，投票才有用）。
输出格式和 reread_check.py 一样（键换成上面四个），用同一个分析脚本。

    <python> reread_page.py --repo <仓库工作树> --label w1 [--keys w_n1,w_n2]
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
    ap.add_argument("--keys", default="w_h1,w_h2,w_n1,w_n2")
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


    from api.surfaces.pdf import _page_text_hooks
    from core import pdf_page_text_list as ptl
    from core.pdf_review import OpenAICompatiblePdfReviewClient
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
    nohint_prompt = ptl.READ_BOXES_PROMPT.replace(
        "A local OCR reading is given for each box as a hint; it may be wrong. ", "").replace(
        "Boxes (id: local reading):\n", "Box ids:\n")
    assert nohint_prompt != ptl.READ_BOXES_PROMPT

    def reread(rows_in: list[dict], page_pdf: Path, work: Path, hints: bool) -> list[tuple[str, bool]]:
        if hints:
            copies = [dict(copy.deepcopy(r), origin="ocr") for r in rows_in]
            for c in copies:
                c["source_text"] = c.get("ocr_text") or c.get("source_text") or "?"
            ptl.read_boxes_with_model(copies, page_pdf, work, asker(text_cfg))
            return [(str(c.get("source_text") or "") if c.get("origin") == "model_read" else "",
                     bool(c.get("model_read_unsure"))) for c in copies]
        got: list[tuple[str, bool]] = []
        for start in range(0, len(rows_in), ptl.MAX_BOXES_PER_READ):
            group = rows_in[start:start + ptl.MAX_BOXES_PER_READ]
            images = ptl.box_images(page_pdf, group, work / f"n{start}")
            ids = "\n".join(str(n) for n in range(1, len(group) + 1))
            parsed = ptl.parse_box_reply(asker(text_cfg)(nohint_prompt + ids, "Read every box.", list(images)))
            got.extend(parsed.get(n, ("", False)) for n in range(1, len(group) + 1))
        return got

    for page_name in [p for p in a.pages.split(",") if p]:
        started = time.time()
        work = Path(tempfile.mkdtemp(prefix=f"rereadw-{page_name}-"))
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
        readings: dict[str, list[tuple[str, bool]]] = {}
        for key in [k for k in a.keys.split(",") if k]:
            try:
                readings[key] = reread([rows[i] for i in targets], page_pdf, work / key, key.startswith("w_h"))
            except Exception as exc:  # noqa: BLE001
                error += f" {key}: {exc!r}"
                readings[key] = [("", False)] * len(targets)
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
