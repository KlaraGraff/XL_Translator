"""#277 实验：同一批测试页，新旧提示词各跑一遍真图像模型。

在 Translator 仓库里运行（用仓库的代码读 maple 的应用设置、调他配置的图像 API）：
    python run_277.py --repo <仓库路径> [--reps 1] [--workers 6] [--only p1_zh_hant]
先把应用数据目录拷到临时目录再读，不改 maple 的真实设置。不打印、不保存 key。
"""
import argparse, json, os, shutil, sys, tempfile, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = [
    ("p1", "zh_hant"), ("p1", "ar"), ("p1", "en"),
    ("p2", "zh_hant"), ("p2", "fr"),
    ("p3", "en"), ("p3", "ar"),
    ("p4", "ar"), ("p4", "zh"),
]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--only", default="")
    ap.add_argument("--variants", default="old,v2")
    ap.add_argument("--outdir", default="out")
    ap.add_argument("--appdata", default=str(Path.home() / "Library/Application Support/Translator"))
    a = ap.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="t277-"))
    src = Path(a.appdata)
    for name in os.listdir(src):
        p = src / name
        if p.is_file() and p.suffix == ".json" and p.stat().st_size < 50_000_000:
            shutil.copy2(p, tmp / name)
    os.environ["TRANSLATOR_APP_DATA_DIR"] = str(tmp)
    sys.path.insert(0, str(Path(a.repo).resolve()))
    sys.path.insert(0, str(HERE))

    import core.image_generation as ig
    from core.language_registry import get_target_lang_display
    from core.model_roles import ROLE_IMAGE, resolve_effective_model_config
    from settings import load_settings
    import prompt_v2, prompt_v3, prompt_v4
    from core.model_roles import ROLE_TRANSLATION
    from core import system_proxy

    settings = load_settings()
    cfg = resolve_effective_model_config(settings, ROLE_IMAGE)
    tcfg = resolve_effective_model_config(settings, ROLE_TRANSLATION)
    segments = json.loads((HERE / "segments.json").read_text(encoding="utf-8"))
    tr_lock = threading.Lock()
    tr_cache = {}

    def translations(page, lang):
        key = (page, lang)
        with tr_lock:
            if key in tr_cache:
                return tr_cache[key]
            f = out / f"tr_{page}_{lang}.json"
            if f.exists():
                tr_cache[key] = json.loads(f.read_text(encoding="utf-8")); return tr_cache[key]
            segs = segments[page]
            name = prompt_v2.LANG_EN[lang]
            base = tcfg.base_url.rstrip("/")
            for attempt in range(3):
                try:
                    with system_proxy.http_client(timeout=180) as c:
                        r = c.post(f"{base}/chat/completions", headers={"Authorization": f"Bearer {tcfg.api_key}"},
                                   json={"model": tcfg.model, "messages": prompt_v3.translation_request(name, segs)})
                        r.raise_for_status()
                        txt = r.json()["choices"][0]["message"]["content"].strip()
                    txt = txt[txt.find("["): txt.rfind("]") + 1]
                    arr = json.loads(txt)
                    if len(arr) == len(segs):
                        break
                except Exception as e:  # noqa
                    print("翻译重试", page, lang, type(e).__name__, str(e)[:200], flush=True)
            pairs = list(zip(segs, arr))
            f.write_text(json.dumps(pairs, ensure_ascii=False, indent=1), encoding="utf-8")
            tr_cache[key] = pairs
            return pairs
    print(f"文字模型: {tcfg.model}", flush=True)
    print(f"图像模型: provider={cfg.provider} model={cfg.model} base={getattr(cfg, 'base_url', '')} key={'有' if cfg.api_key else '无'}", flush=True)
    if not cfg.api_key:
        sys.exit("应用设置里没读到图像模型 key")

    old_build = ig.build_pdf_image_translation_prompt
    local = threading.local()

    def build(target_language, *, target_lang_code=None, review_feedback=None, document_context=None):
        v = getattr(local, "variant", "old")
        if v == "v2":
            return prompt_v2.build_v2(target_lang_code or "", target_language)
        if v == "v2b":
            return prompt_v3.build_v2b(target_lang_code or "", target_language)
        if v == "v3":
            return prompt_v3.build_v3(target_lang_code or "", target_language, translations(local.page, target_lang_code))
        if v == "v4":
            return prompt_v4.build_v4(target_lang_code or "", target_language,
                                      translations(local.page, target_lang_code), segments[local.page])
        return old_build(target_language, target_lang_code=target_lang_code,
                         review_feedback=review_feedback, document_context=document_context)
    ig.build_pdf_image_translation_prompt = build

    out = HERE / a.outdir; out.mkdir(exist_ok=True)
    client = ig.OpenAICompatibleImageGenerationClient()
    jobs = []
    for page, lang in CASES:
        if a.only and f"{page}_{lang}" not in a.only.split(","):
            continue
        for v in a.variants.split(","):
            for r in range(1, a.reps + 1):
                jobs.append((page, lang, v, r))

    log = []
    def run(job):
        page, lang, v, r = job
        local.variant = v
        local.page = page
        name = f"{page}_{lang}_{v}_r{r}"
        dest = out / f"{name}.png"
        if dest.exists():
            return {"name": name, "ok": True, "skipped": True}
        disp = get_target_lang_display(lang, [], include_optional=True)
        prompt = build(disp, target_lang_code=lang)
        t = time.time()
        try:
            data = client.generate_page(source_image_path=HERE / f"{page}.png", target_language=disp,
                                        target_lang_code=lang, model_config=cfg)
            dest.write_bytes(data)
            res = {"name": name, "ok": True, "sec": round(time.time() - t, 1)}
        except Exception as e:  # noqa
            res = {"name": name, "ok": False, "sec": round(time.time() - t, 1),
                   "error": f"{type(e).__name__}: {str(e)[:300]}"}
        res["prompt_chars"] = len(prompt)
        (out / f"{name}.prompt.txt").write_text(prompt, encoding="utf-8")
        return res

    with ThreadPoolExecutor(a.workers) as ex:
        for f in as_completed([ex.submit(run, j) for j in jobs]):
            r = f.result(); log.append(r); print(json.dumps(r, ensure_ascii=False), flush=True)
    meta = {"model": cfg.model, "provider": cfg.provider, "results": sorted(log, key=lambda x: x["name"])}
    (out / f"run_{int(time.time())}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.rmtree(tmp, ignore_errors=True)
    print("完成", sum(1 for x in log if x["ok"]), "/", len(log))

if __name__ == "__main__":
    main()
