"""Run one OCR engine over the test pages and save what it read.

    python bench.py ENGINE SAMPLES_DIR OUT_JSON [--pages zh_doc,en_drawing] [--timeout 600] [--repo PATH]

Every engine returns lines as {"text", "box"} (box may be None for page-level VLM output).
The JSON also holds seconds per page (first page includes warm-up, reported separately)
and the model load time. Scoring is in score.py.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent

# ----------------------------------------------------------------------------- engines
# Each factory returns read(image_path, lang, kind) -> list[{"text", "box"}].

TESS_LANGS = {"zh": "chi_sim+eng", "ja": "jpn+eng", "ko": "kor+eng", "en": "eng", "fr": "fra+eng",
              "de": "deu+eng", "es": "spa+eng", "ru": "rus+eng", "ar": "ara+eng"}


def eng_tesseract(args):
    exe = os.environ.get("TESSERACT", "tesseract")

    def read(img, lang, kind):
        psm = "11" if kind == "drawing" else "3"
        out = subprocess.run([exe, str(img), "stdout", "-l", TESS_LANGS[lang], "--psm", psm, "tsv"],
                             capture_output=True, text=True, encoding="utf-8", check=True).stdout
        lines: dict[tuple, dict] = {}
        for row in out.splitlines()[1:]:
            f = row.split("\t")
            if len(f) < 12 or not f[11].strip() or f[10] == "-1":
                continue
            key = tuple(f[1:5])
            x, y, w, h = map(int, f[6:10])
            ln = lines.setdefault(key, {"words": [], "box": [x, y, x + w, y + h]})
            ln["words"].append(f[11])
            b = ln["box"]
            ln["box"] = [min(b[0], x), min(b[1], y), max(b[2], x + w), max(b[3], y + h)]
        sep = "" if lang in ("zh", "ja") else " "
        return [{"text": sep.join(v["words"]), "box": v["box"]} for v in lines.values()]
    return read


def _ppocr_engine(det: str, rec: str, repo: Path):
    sys.path.insert(0, str(repo))
    import numpy as np  # noqa: F401
    from core import ppocr_engine
    from core.ppocr_engine import PPOCR

    chars_file = Path(rec).with_suffix(".chars.txt")
    if chars_file.exists():  # official ONNX exports carry no character list: give it from the yml
        keys = chars_file.read_text(encoding="utf-8").splitlines()

        class _P(PPOCR):
            def __init__(self, d, r):
                ort = ppocr_engine._ort()
                opts = ort.SessionOptions()
                opts.inter_op_num_threads = 1
                opts.log_severity_level = 3
                opts.enable_cpu_mem_arena = False
                self.det = ort.InferenceSession(str(d), sess_options=opts, providers=["CPUExecutionProvider"])
                self.rec = ort.InferenceSession(str(r), sess_options=opts, providers=["CPUExecutionProvider"])
                self.chars = ["", *keys, " "]
                self._det_in = self.det.get_inputs()[0].name
                self._rec_in = self.rec.get_inputs()[0].name
                import threading
                self._lock = threading.Lock()
        return _P(det, rec)
    return PPOCR(det, rec)


def _pred_reverse(pred: str) -> str:
    import re
    parts, cur = [], ""
    for c in pred:
        if not re.search("[a-zA-Z0-9 :*./%+-]", c):
            if cur:
                parts.append(cur)
            parts.append(c)
            cur = ""
        else:
            cur += c
    if cur:
        parts.append(cur)
    return "".join(parts[::-1])


_SCRIPTS = {"cyrillic": "[\u0400-\u04FF]", "hangul": "[\uAC00-\uD7AF\u1100-\u11FF\u3130-\u318F]",
            "arabic": "[\u0600-\u06FF]"}


def eng_ppocr_dual(args):
    import re
    det, rec, rec2 = os.environ["PPOCR_DET"], os.environ["PPOCR_REC"], os.environ["PPOCR_REC2"]
    base = _ppocr_engine(det, rec, Path(args.repo))
    pack = _ppocr_engine(det, rec2, Path(args.repo))
    script = re.compile(_SCRIPTS[os.environ["PPOCR_SCRIPT"]])
    margin = float(os.environ.get("PPOCR_MARGIN", "0.05"))

    class Dual:
        def detect(self, gray):
            return base.detect(gray)

        def recognize(self, crops):
            a = base.recognize(crops)
            b = pack.recognize(crops)
            return [y if (script.search(y.text) and y.score >= x.score - margin) else x for x, y in zip(a, b)]

    engine = Dual()
    from PIL import Image
    from core.pdf_vector.cjk_ocr import ppocr_rows

    def read(img, lang, kind):
        rows = ppocr_rows(Image.open(img).convert("L"), engine)
        return [{"text": r.get("source_text", ""), "box": [float(v) for v in r["display_box"]] if r.get("display_box") else None,
                 "score": round(float(r.get("ocr_score", 0)), 3)} for r in rows]
    return read


def eng_ppocr(args):
    """Our production reader (core.pdf_vector.cjk_ocr.ppocr_rows: tiles, turned lines, columns)."""
    det, rec = os.environ["PPOCR_DET"], os.environ["PPOCR_REC"]
    engine = _ppocr_engine(det, rec, Path(args.repo))
    from PIL import Image
    from core.pdf_vector.cjk_ocr import ppocr_rows

    rev = os.environ.get("PPOCR_REVERSE") == "1"

    def read(img, lang, kind):
        rows = ppocr_rows(Image.open(img).convert("L"), engine)
        if rev:  # right-to-left scripts: PaddleOCR's CTCLabelDecode.pred_reverse (CTC reads left to right)
            for r in rows:
                r["source_text"] = _pred_reverse(r.get("source_text", ""))
        out = []
        for r in rows:
            b = r.get("display_box")
            out.append({"text": r.get("source_text", ""), "box": [float(v) for v in b] if b else None,
                        "score": round(float(r.get("ocr_score", 0)), 3)})
        return out
    return read


PADDLE_LANG = {"zh": "ch", "ja": "japan", "ko": "korean", "en": "en", "fr": "fr", "de": "de", "es": "es",
               "ru": "ru", "ar": "ar"}


def eng_paddleocr(args):
    """PaddleOCR 3.x pipeline. PADDLE_MODEL=v6_medium | v6_tiny | v6_small | v5_server | lang (v5 per-language rec)."""
    from paddleocr import PaddleOCR
    which = os.environ.get("PADDLE_MODEL", "lang")
    cache: dict = {}

    def get(lang):
        key = lang if which == "lang" else which
        if key not in cache:
            common = dict(use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=True)
            if os.environ.get("PADDLE_NO_MKLDNN") == "1":  # paddle 3.3 CPU + oneDNN: ConvertPirAttribute2RuntimeAttribute
                common["enable_mkldnn"] = False
            if which == "lang":
                cache[key] = PaddleOCR(lang=PADDLE_LANG[lang], ocr_version="PP-OCRv5", **common)
            else:
                size = {"v6_medium": "PP-OCRv6_medium", "v6_tiny": "PP-OCRv6_tiny", "v6_small": "PP-OCRv6_small",
                        "v5_server": "PP-OCRv5_server"}[which]
                cache[key] = PaddleOCR(text_detection_model_name=f"{size}_det",
                                       text_recognition_model_name=f"{size}_rec", **common)
        return cache[key]

    def read(img, lang, kind):
        res = get(lang).predict(str(img))
        out = []
        for r in res:
            j = r.json.get("res", r.json)
            for text, box in zip(j.get("rec_texts", []), j.get("rec_boxes", [])):
                out.append({"text": text, "box": [float(v) for v in box]})
        return out
    return read


def eng_onnxtr(args):
    from onnxtr.io import DocumentFile
    from onnxtr.models import ocr_predictor
    model = ocr_predictor(det_arch=os.environ.get("ONNXTR_DET", "db_resnet50"),
                          reco_arch=os.environ.get("ONNXTR_REC", "parseq"))

    def read(img, lang, kind):
        doc = DocumentFile.from_images([str(img)])
        res = model(doc).export()
        page = res["pages"][0]
        h, w = page["dimensions"]
        out = []
        for blk in page["blocks"]:
            for ln in blk["lines"]:
                (x0, y0), (x1, y1) = ln["geometry"][:2] if len(ln["geometry"]) == 2 else (
                    (min(p[0] for p in ln["geometry"]), min(p[1] for p in ln["geometry"])),
                    (max(p[0] for p in ln["geometry"]), max(p[1] for p in ln["geometry"])))
                out.append({"text": " ".join(wd["value"] for wd in ln["words"]),
                            "box": [x0 * w, y0 * h, x1 * w, y1 * h]})
        return out
    return read


EASY_LANGS = {"zh": ["ch_sim", "en"], "ja": ["ja", "en"], "ko": ["ko", "en"], "en": ["en"], "fr": ["fr", "en"],
              "de": ["de", "en"], "es": ["es", "en"], "ru": ["ru", "en"], "ar": ["ar", "en"]}


def eng_easyocr(args):
    import easyocr
    cache: dict = {}

    def read(img, lang, kind):
        if lang not in cache:
            cache[lang] = easyocr.Reader(EASY_LANGS[lang], gpu=False, verbose=False)
        res = cache[lang].readtext(str(img), paragraph=False)
        out = []
        for quad, text, _conf in res:
            xs = [p[0] for p in quad]
            ys = [p[1] for p in quad]
            out.append({"text": text, "box": [min(xs), min(ys), max(xs), max(ys)]})
        return out
    return read


VISION_LANGS = {"zh": ["zh-Hans", "en-US"], "ja": ["ja-JP", "en-US"], "ko": ["ko-KR", "en-US"], "en": ["en-US"],
                "fr": ["fr-FR", "en-US"], "de": ["de-DE", "en-US"], "es": ["es-ES", "en-US"],
                "ru": ["ru-RU", "en-US"], "ar": ["ar-SA", "en-US"]}


def eng_applevision(args):
    import Vision  # pyobjc-framework-Vision
    from Foundation import NSURL

    req0 = Vision.VNRecognizeTextRequest.alloc().init()
    req0.setRecognitionLevel_(0)
    sup, _ = req0.supportedRecognitionLanguagesAndReturnError_(None)
    print("Apple Vision languages:", list(sup), flush=True)

    def read(img, lang, kind):
        from PIL import Image
        w, h = Image.open(img).size
        handler = Vision.VNImageRequestHandler.alloc().initWithURL_options_(NSURL.fileURLWithPath_(str(img)), None)
        req = Vision.VNRecognizeTextRequest.alloc().init()
        req.setRecognitionLevel_(0)  # accurate
        req.setUsesLanguageCorrection_(True)
        req.setRecognitionLanguages_(VISION_LANGS[lang])
        if hasattr(req, "setMinimumTextHeight_"):
            req.setMinimumTextHeight_(0.0)
        ok, err = handler.performRequests_error_([req], None)
        out = []
        for obs in req.results() or []:
            cand = obs.topCandidates_(1)
            if not cand:
                continue
            bb = obs.boundingBox()
            x0, y0 = bb.origin.x * w, (1 - bb.origin.y - bb.size.height) * h
            out.append({"text": str(cand[0].string()), "box": [x0, y0, x0 + bb.size.width * w, y0 + bb.size.height * h]})
        return out
    return read


WIN_LANGS = {"zh": "zh-Hans-CN", "ja": "ja-JP", "ko": "ko-KR", "en": "en-US", "fr": "fr-FR", "de": "de-DE",
             "es": "es-ES", "ru": "ru-RU", "ar": "ar-SA"}


def eng_windowsocr(args):
    import asyncio

    from winrt.windows.globalization import Language
    from winrt.windows.graphics.imaging import BitmapDecoder
    from winrt.windows.media.ocr import OcrEngine
    from winrt.windows.storage import FileAccessMode, StorageFile

    avail = [lang.language_tag for lang in OcrEngine.available_recognizer_languages]
    print("Windows OCR languages:", avail, flush=True)

    async def _read(img, tag):
        f = await StorageFile.get_file_from_path_async(str(Path(img).resolve()))
        stream = await f.open_async(FileAccessMode.READ)
        dec = await BitmapDecoder.create_async(stream)
        bmp = await dec.get_software_bitmap_async()
        eng = OcrEngine.try_create_from_language(Language(tag))
        if eng is None:
            raise RuntimeError(f"no Windows OCR language {tag} (installed: {avail})")
        if max(bmp.pixel_width, bmp.pixel_height) > OcrEngine.max_image_dimension:
            raise RuntimeError(f"image larger than OcrEngine.max_image_dimension={OcrEngine.max_image_dimension}")
        res = await eng.recognize_async(bmp)
        out = []
        for ln in res.lines:
            ws = list(ln.words)
            xs0 = min(w.bounding_rect.x for w in ws)
            ys0 = min(w.bounding_rect.y for w in ws)
            xs1 = max(w.bounding_rect.x + w.bounding_rect.width for w in ws)
            ys1 = max(w.bounding_rect.y + w.bounding_rect.height for w in ws)
            out.append({"text": ln.text, "box": [xs0, ys0, xs1, ys1]})
        return out

    def read(img, lang, kind):
        return asyncio.run(_read(img, WIN_LANGS[lang]))
    return read


def eng_xiaomi(args):
    """Xiaomi-OCR-0 through Transformers, the plain-OCR prompt from its model card."""
    import torch
    from PIL import Image
    from transformers import AutoModelForImageTextToText, AutoProcessor

    model_id = os.environ.get("XIAOMI_MODEL", "xiaomi-research/Xiaomi-OCR-0")
    dev = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    dtype = torch.float32 if dev == "cpu" else torch.float16
    torch.set_num_threads(os.cpu_count() or 4)
    proc = AutoProcessor.from_pretrained(model_id)
    model = AutoModelForImageTextToText.from_pretrained(model_id, dtype=dtype).to(dev).eval()
    prompt = os.environ.get("XIAOMI_PROMPT", "Extract the text in the image.")
    max_side = int(os.environ.get("XIAOMI_MAX_SIDE", "0"))
    print("xiaomi device", dev, dtype, flush=True)

    def read(img, lang, kind):
        im = Image.open(img).convert("RGB")
        if max_side and max(im.size) > max_side:
            s = max_side / max(im.size)
            im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
        messages = [{"role": "user", "content": [{"type": "image", "image": im}, {"type": "text", "text": prompt}]}]
        inputs = proc.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, return_dict=True,
                                          return_tensors="pt").to(dev)
        with torch.inference_mode():
            out = model.generate(**inputs, max_new_tokens=int(os.environ.get("XIAOMI_MAX_NEW", "3072")),
                                 do_sample=False)
        text = proc.batch_decode(out[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0]
        print(f"  {Path(img).name}: {inputs['input_ids'].shape[1]} input tokens, "
              f"{out.shape[1] - inputs['input_ids'].shape[1]} new", flush=True)
        return [{"text": t, "box": None} for t in text.splitlines()]
    return read


def eng_paddlevl(args):
    from paddleocr import PaddleOCRVL
    try:
        pipe = PaddleOCRVL(enable_mkldnn=False) if os.environ.get("PADDLE_NO_MKLDNN") == "1" else PaddleOCRVL()
    except TypeError:
        pipe = PaddleOCRVL()

    def read(img, lang, kind):
        res = pipe.predict(str(img))
        out = []
        for r in res:
            j = r.json.get("res", r.json)
            for blk in j.get("parsing_res_list", []):
                text = blk.get("block_content") or blk.get("content") or ""
                box = blk.get("block_bbox")
                for t in str(text).splitlines():
                    out.append({"text": t, "box": [float(v) for v in box] if box else None})
        return out
    return read


ENGINES = {"tesseract": eng_tesseract, "ppocr": eng_ppocr, "ppocr_dual": eng_ppocr_dual, "paddleocr": eng_paddleocr, "onnxtr": eng_onnxtr,
           "easyocr": eng_easyocr, "applevision": eng_applevision, "windowsocr": eng_windowsocr,
           "xiaomi": eng_xiaomi, "paddlevl": eng_paddlevl}


def _jsonable(o):
    try:
        return o.tolist()
    except AttributeError:
        return float(o) if hasattr(o, "__float__") else str(o)


def _rss_mb() -> float:
    try:
        import psutil
        return psutil.Process().memory_info().rss / 2 ** 20
    except Exception:  # noqa: BLE001
        return -1.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("engine")
    ap.add_argument("samples")
    ap.add_argument("out")
    ap.add_argument("--label", default="")
    ap.add_argument("--pages", default="")
    ap.add_argument("--langs", default="")
    ap.add_argument("--kinds", default="")
    ap.add_argument("--budget", type=float, default=0, help="stop starting new pages after this many seconds")
    ap.add_argument("--repo", default=str(HERE.parent.parent))
    args = ap.parse_args()
    samples = Path(args.samples)
    gt = json.loads((samples / "gt.json").read_text(encoding="utf-8"))
    pages = [p for p in gt if (not args.pages or p in args.pages.split(","))
             and (not args.langs or gt[p]["lang"] in args.langs.split(","))
             and (not args.kinds or gt[p]["kind"] in args.kinds.split(","))]
    result = {"engine": args.engine, "label": args.label or args.engine, "platform": platform.platform(),
              "machine": platform.machine(), "cpus": os.cpu_count(), "python": sys.version.split()[0],
              "pages": {}}
    t0 = time.time()
    try:
        read = ENGINES[args.engine](args)
    except Exception as exc:  # noqa: BLE001
        result["error"] = f"load failed: {type(exc).__name__}: {exc}"
        Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=1, default=_jsonable), encoding="utf-8")
        print(result["error"])
        sys.exit(0)
    result["load_seconds"] = round(time.time() - t0, 2)
    start = time.time()
    for p in pages:
        if args.budget and time.time() - start > args.budget:
            result["pages"][p] = {"skipped": "time budget"}
            continue
        info = gt[p]
        t = time.time()
        try:
            lines = read(samples / f"{p}.png", info["lang"], info["kind"])
            err = ""
        except Exception as exc:  # noqa: BLE001
            lines, err = [], f"{type(exc).__name__}: {exc}"[:500]
        dt = time.time() - t
        result["pages"][p] = {"seconds": round(dt, 2), "lines": lines, "error": err, "rss_mb": round(_rss_mb())}
        print(f"{args.label or args.engine} {p}: {dt:.1f}s {len(lines)} lines {err}", flush=True)
        Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=1, default=_jsonable), encoding="utf-8")
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=1, default=_jsonable), encoding="utf-8")


if __name__ == "__main__":
    main()
