"""#277 第四轮：扫描页（没文字层）怎么拿原文。在 Mac 上跑，用 maple 软件里配的模型。

步骤：R 读字（翻译模型 / 审核模型，各「整页读」和「本地框 + 逐框读」）→ T 把读出的文字用翻译模型翻好
→ G 生图对比（old / v5ppocr / v5model / v5truth / v5inject / v3inject）。
    python run_ocr277.py --repo <仓库> [--steps R,T,G] [--reps 2] [--workers 9]
先把应用数据拷到临时目录再读；不打印、不保存 key。
"""
import argparse, base64, json, os, re, shutil, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGES = ["p1s", "p2s", "p3s", "p4s", "p1h", "p3h"]
CASES = [("p1s", "en"), ("p2s", "zh_hant"), ("p3s", "ar"), ("p4s", "zh"), ("p1h", "zh_hant"), ("p3h", "en")]
VARIANTS = ["old", "v5ppocr", "v5model", "v5truth", "v5inject", "v3inject"]

READ_FULL = (
    "You are an OCR engine for scanned documents. Transcribe every piece of text visible on this page image, "
    "line by line in reading order (each table cell, label, title, note and stamp text as its own line). Copy "
    "characters exactly as printed: do not translate, correct, normalise or convert Simplified/Traditional Chinese. "
    "If you cannot read a line with confidence (blurry, cut off, ambiguous characters), still give your best "
    "reading but set \"unsure\": true. Return only JSON: {\"lines\": [{\"text\": \"...\", \"unsure\": false}, ...]}"
)
READ_BOXES = (
    "You are an OCR engine for scanned documents. Image 1 is the page. Image 2 is the same page with numbered red "
    "boxes around each detected text line. For every box id, write exactly the text printed inside that box on the "
    "page (use image 1 to read it; image 2 only shows where the box is). A local OCR reading is given for each box "
    "as a hint; it may be wrong. Copy characters exactly; do not translate or convert Simplified/Traditional Chinese. "
    "Set \"unsure\": true when you cannot read it with confidence. Return only JSON: "
    "{\"boxes\": [{\"id\": 1, \"text\": \"...\", \"unsure\": false}, ...]}\nBoxes (id: local reading):\n"
)

INJECT = {  # 模拟读错：原文和译文都按读错的样子改（检验图像模型会不会照抄错的）
    ("p1s", "en"): {"一层框架梁 KL-5": ("一层框架柱 KL-5", "First-Floor Frame Column KL-5"),
                    "剪力墙 Q-1": ("剪力柱 Q-1", "Shear Column Q-1"), "后浇带": ("后浇墙", "Post-Cast Wall")},
    ("p1h", "zh_hant"): {"一层框架梁 KL-5": ("一层框架柱 KL-5", "一層框架柱 KL-5"),
                         "剪力墙 Q-1": ("剪力柱 Q-1", "剪力柱 Q-1"), "后浇带": ("后浇墙", "後澆牆")},
    ("p2s", "zh_hant"): {"3# 楼地下一层水泵房，消防管道焊接": ("3# 楼地下二层水泵房，消防管道焊接", "3# 樓地下二層水泵房，消防管道焊接"),
                         "赵磊（安全员）": ("赵磊（电工）", "趙磊（電工）"),
                         "同意动火，须严格落实上述措施。": ("不同意动火，须严格落实上述措施。", "不同意動火，須嚴格落實上述措施。")},
    ("p3s", "ar"): {"值班室": ("仓库", "مستودع"), "卫生间": ("会议室", "غرفة الاجتماعات")},
    ("p3h", "en"): {"值班室": ("仓库", "Warehouse"), "卫生间": ("会议室", "Meeting Room")},
    ("p4s", "zh"): {"Rejected": ("Approved", "已批准"), "Due 2026-12-05": ("Due 2026-12-15", "截止 2026-12-15")},
}


def keep(t):
    t = (t or "").strip()
    if not re.search(r"[A-Za-z一-鿿؀-ۿ]", t):
        return False
    if not re.search(r"[一-鿿]", t) and " " not in t and re.search(r"\d", t):
        return False
    return True


def parse_json(txt):
    txt = txt.strip()
    m = re.search(r"\{.*\}", txt, re.S)
    return json.loads(m.group(0) if m else txt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--steps", default="R,T,G")
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--workers", type=int, default=9)
    ap.add_argument("--outdir", default="out4")
    ap.add_argument("--cases", default="", help="只跑这些页，逗号分隔，如 p1h,p3h")
    ap.add_argument("--variants", default=",".join(VARIANTS))
    ap.add_argument("--appdata", default=str(Path.home() / "Library/Application Support/Translator"))
    a = ap.parse_args()
    cases = [c for c in CASES if not a.cases or c[0] in a.cases.split(",")]
    variants = a.variants.split(",")
    tmp = Path(tempfile.mkdtemp(prefix="t277-"))
    for p in Path(a.appdata).iterdir():
        if p.is_file() and p.suffix == ".json" and p.stat().st_size < 50_000_000:
            shutil.copy2(p, tmp / p.name)
    os.environ["TRANSLATOR_APP_DATA_DIR"] = str(tmp)
    sys.path.insert(0, str(Path(a.repo).resolve())); sys.path.insert(0, str(HERE))
    import core.image_generation as ig
    from core import system_proxy
    from core.language_registry import get_target_lang_display
    from core.model_roles import ROLE_IMAGE, ROLE_PDF_REVIEW, ROLE_TRANSLATION, resolve_effective_model_config
    from settings import load_settings
    import prompt_v2, prompt_v3

    settings = load_settings()
    roles = {}
    for name, role in (("tr", ROLE_TRANSLATION), ("rv", ROLE_PDF_REVIEW)):
        try:
            c = resolve_effective_model_config(settings, role)
            if c.api_key and c.model:
                roles[name] = c
        except Exception as e:  # noqa
            print("模型角色不可用", name, type(e).__name__, flush=True)
    icfg = resolve_effective_model_config(settings, ROLE_IMAGE)
    print("模型:", {k: v.model for k, v in roles.items()}, "图像:", icfg.model, flush=True)
    out = HERE / a.outdir; out.mkdir(exist_ok=True)
    boxes = json.loads((HERE / "ppocr_boxes.json").read_text(encoding="utf-8"))

    def b64(p):
        return "data:image/png;base64," + base64.b64encode(Path(p).read_bytes()).decode()

    def chat(cfg, system, user_text, images=(), timeout=300):
        base = cfg.base_url.rstrip("/")
        headers = {"Authorization": f"Bearer {cfg.api_key}"}
        content = [{"type": "text", "text": user_text}] + [{"type": "image_url", "image_url": {"url": b64(p)}} for p in images]
        body = {"model": cfg.model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": content if images else user_text}]}
        last = None
        for attempt in range(3):
            try:
                with system_proxy.http_client(timeout=timeout) as c:
                    r = c.post(f"{base}/chat/completions", headers=headers, json=body)
                    if r.status_code >= 400:
                        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
                    j = r.json()
                return j["choices"][0]["message"]["content"], j.get("usage")
            except Exception as e:  # noqa
                last = e; time.sleep(3)
        raise last

    # ---------------- R：读字
    if "R" in a.steps:
        jobs = []
        for page in PAGES:
            for role in roles:
                for mode in ("full", "boxes"):
                    jobs.append((page, role, mode))

        def read(job):
            page, role, mode = job
            f = out / f"read_{page}_{role}_{mode}.json"
            if f.exists():
                return f.name, "skip"
            t = time.time()
            try:
                if mode == "full":
                    txt, usage = chat(roles[role], READ_FULL, "Transcribe this page.", [HERE / f"{page}.png"])
                else:
                    hint = "\n".join(f"{b['id']}: {b['text']}" for b in boxes[page])
                    txt, usage = chat(roles[role], READ_BOXES + hint, "Read every box.", [HERE / f"{page}.png", HERE / f"{page}_boxes.png"])
                data = parse_json(txt)
                f.write_text(json.dumps({"sec": round(time.time() - t, 1), "usage": usage, "model": roles[role].model, **data}, ensure_ascii=False, indent=1), encoding="utf-8")
                return f.name, "ok", round(time.time() - t, 1)
            except Exception as e:  # noqa
                (out / f"read_{page}_{role}_{mode}.error.txt").write_text(f"{type(e).__name__}: {str(e)[:500]}", encoding="utf-8")
                return f.name, "error", f"{type(e).__name__}: {str(e)[:200]}"
        with ThreadPoolExecutor(a.workers) as ex:
            for fu in as_completed([ex.submit(read, j) for j in jobs]):
                print("R", fu.result(), flush=True)

    # ---------------- T：翻译读出的文字
    def model_lines(page):
        for role in ("tr", "rv"):
            f = out / f"read_{page}_{role}_full.json"
            if f.exists():
                d = json.loads(f.read_text(encoding="utf-8"))
                return role, [l["text"] for l in d.get("lines", []) if not l.get("unsure") and keep(l.get("text"))]
        return None, []

    def translate(segs, lang):
        name = prompt_v2.LANG_EN[lang]
        txt, _ = chat(roles["tr"], prompt_v3.translation_request(name, segs)[0]["content"], json.dumps(segs, ensure_ascii=False))
        txt = txt[txt.find("["): txt.rfind("]") + 1]
        arr = json.loads(txt)
        if len(arr) != len(segs):
            raise ValueError("译文条数不对")
        return list(zip(segs, arr))

    if "T" in a.steps:
        def tjob(case):
            page, lang = case
            res = []
            srcs = ["ppocr", "model"] + [v[2:] for v in variants if v.startswith("v5box")]
            for src in srcs:
                f = out / f"tr_{src}_{page}_{lang}.json"
                if f.exists():
                    continue
                if src.startswith("box"):  # 本地定位 + 模型逐框读；读不准的不放进清单
                    rf = out / f"read_{page}_{src[3:]}_boxes.json"
                    if not rf.exists():
                        continue
                    d = json.loads(rf.read_text(encoding="utf-8"))
                    segs = [b["text"] for b in d.get("boxes", []) if not b.get("unsure") and keep(b.get("text"))]
                elif src == "ppocr":
                    segs = [b["text"] for b in boxes[page] if b["score"] >= 0.8 and keep(b["text"])]
                else:
                    role, segs = model_lines(page)
                seen = []; [seen.append(s) for s in segs if s not in seen]
                for attempt in range(3):
                    try:
                        f.write_text(json.dumps(translate(seen, lang), ensure_ascii=False, indent=1), encoding="utf-8"); break
                    except Exception as e:  # noqa
                        print("T 重试", page, lang, src, type(e).__name__, str(e)[:150], flush=True)
                res.append((src, len(seen)))
            return case, res
        with ThreadPoolExecutor(a.workers) as ex:
            for fu in as_completed([ex.submit(tjob, c) for c in cases]):
                print("T", fu.result(), flush=True)

    # ---------------- G：生图
    if "G" in a.steps:
        local = threading.local()
        old_build = ig.build_pdf_image_translation_prompt

        def pairs_for(page, lang, src):
            if src in ("ppocr", "model") or src.startswith("box"):
                return json.loads((out / f"tr_{src}_{page}_{lang}.json").read_text(encoding="utf-8"))
            truth = json.loads((HERE / f"tr_truth_{page[:2]}_{lang}.json").read_text(encoding="utf-8"))
            if src == "inject":
                inj = INJECT.get((page, lang), {})
                truth = [list(inj[s]) if s in inj else [s, t] for s, t in truth]
            return truth

        def v5(lang, disp, pairs):
            lines = "\n".join(f"{s} => {t}" for s, t in pairs if s and t)
            lname = prompt_v2.LANG_EN.get(lang, disp)
            return (prompt_v3.build_v2b(lang, disp)
                    + f"\nReference translations: the text below was read from this page by a machine and then translated "
                    f"into {lname}. Use them for wording and terminology. The reading may contain mistakes, so before using "
                    "an entry check that its source text matches what the page actually shows at that place. If it "
                    "matches, write the given translation exactly. If the page clearly shows different words or numbers, "
                    "ignore that entry and translate what the page shows. Text that is not listed (including parts the "
                    "reader could not read clearly) is translated by you from the image.\n" + lines)

        def build(target_language, *, target_lang_code=None, review_feedback=None, document_context=None):
            v = local.variant; page = local.page; lang = target_lang_code
            if v == "old":
                return old_build(target_language, target_lang_code=lang)
            if v == "v3inject":
                return prompt_v3.build_v3(lang, target_language, pairs_for(page, lang, "inject"))
            return v5(lang, target_language, pairs_for(page, lang, v[2:]))
        ig.build_pdf_image_translation_prompt = build
        client = ig.OpenAICompatibleImageGenerationClient()
        jobs = [(p, l, v, r) for p, l in cases for v in variants for r in range(1, a.reps + 1)]

        def gen(job):
            page, lang, v, r = job
            local.variant, local.page = v, page
            name = f"{page}_{lang}_{v}_r{r}"; dest = out / f"{name}.png"
            if dest.exists():
                return name, "skip"
            disp = get_target_lang_display(lang, [], include_optional=True)
            t = time.time()
            try:
                prompt = build(disp, target_lang_code=lang)
                (out / f"{name}.prompt.txt").write_text(prompt, encoding="utf-8")
                dest.write_bytes(client.generate_page(source_image_path=HERE / f"{page}.png", target_language=disp,
                                                      target_lang_code=lang, model_config=icfg))
                return name, "ok", round(time.time() - t, 1)
            except Exception as e:  # noqa
                return name, "error", f"{type(e).__name__}: {str(e)[:200]}"
        with ThreadPoolExecutor(a.workers) as ex:
            results = [fu.result() for fu in as_completed([ex.submit(gen, j) for j in jobs])]
        for r in sorted(results):
            print("G", r, flush=True)
        print("完成", sum(1 for r in results if r[1] in ("ok", "skip")), "/", len(results))
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
