"""#277 真模型对照：用仓库里的任务代码（PdfSurface.build_runner → PdfImageTranslationRunner._run）跑测试页。

在 maple 的 Mac 上跑（图像模型的 key 只在应用数据里）。同一份脚本对 main（改前）和 PR 分支（改后）各跑一遍：
    <python> verify277.py --repo <仓库工作树> --label old|new [--cases p1.pdf:zh_hant,...] [--workers 4]
- 先把应用数据目录的 json 拷到临时目录（plugins/ 用符号链接，只读），之后只读临时目录，不改 maple 的设置，
  不碰记忆库（tm.db 不拷）。不打印、不保存 key。
- 翻译方式固定「全部用图像翻译」，其余设置（审核、并发、自动识别场景）照 maple 软件里的。
- 输出 out/<label>/<case>.jpg（译图，长边 2048）和 <case>.json（状态、用时、提示词、清单、日志），最后打印汇总。
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
CASES = ["p1.pdf:zh_hant", "p1.pdf:en", "p2.pdf:fr", "p3.pdf:en", "p3.pdf:ar", "p4.pdf:zh",
         "p1h.png:zh_hant", "p3h.png:en", "p1s.png:en", "p4s.png:zh"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--cases", default=",".join(CASES))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default=str(HERE / "out"))
    ap.add_argument("--appdata", default=str(Path.home() / "Library/Application Support/Translator"))
    a = ap.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="v277-"))
    src = Path(a.appdata)
    for name in os.listdir(src):
        p = src / name
        if p.is_file() and p.suffix == ".json" and p.stat().st_size < 50_000_000:
            shutil.copy2(p, tmp / name)
    if (src / "plugins").is_dir():
        os.symlink(src / "plugins", tmp / "plugins")
    os.environ["TRANSLATOR_APP_DATA_DIR"] = str(tmp)
    sys.path.insert(0, str(Path(a.repo).resolve()))

    from loguru import logger

    import core.image_generation as ig
    from api.surfaces.base import RunnerRequest
    from api.surfaces.pdf import PdfSurface
    from api.task_contracts import TaskOptions
    from core.pdf_image_translation import scan_pdf_sources
    from settings import load_settings

    if not hasattr(ig, "_download_first_image"):
        # 改前的 main 不会下载 data[].url（中转站现在 /images/edits 只回链接），
        # 对照时给它补上同样的下载，只比「先读字翻好再画」这一处差别。
        import httpx

        original_extract = ig._extract_image_bytes

        def extract_or_download(payload: Any) -> bytes:
            found = original_extract(payload)
            if found:
                return found
            link = ig._first_image_url(payload)
            if not link:
                return b""
            with httpx.Client(timeout=300, trust_env=True) as client:
                got = client.get(link)
                got.raise_for_status()
                return got.content

        ig._extract_image_bytes = extract_or_download  # type: ignore[assignment]

    out = Path(a.out) / a.label
    out.mkdir(parents=True, exist_ok=True)
    local = threading.local()
    prompts: dict[str, list[str]] = {}
    logs: dict[str, list[str]] = {}
    lock = threading.Lock()
    original_prompt = ig.build_pdf_image_translation_prompt

    def recording_prompt(*args, **kwargs):
        text = original_prompt(*args, **kwargs)
        with lock:
            prompts.setdefault(getattr(local, "case", "?"), []).append(text)
        return text

    ig.build_pdf_image_translation_prompt = recording_prompt

    def sink(message):
        record = message.record
        case = getattr(local, "case", "")
        if case and ("看图" in record["message"] or "读字" in record["message"]):
            with lock:
                logs.setdefault(case, []).append(f'{record["time"]:%H:%M:%S} {record["level"].name} {record["message"]}')

    logger.add(sink, level="DEBUG")
    try:
        from core.pdf_component import is_available
        from core.ppocr_component import make_reader

        print("PDF 处理组件可用:", is_available(), "| 文字识别组件可用:", make_reader() is not None, flush=True)
    except Exception as exc:  # noqa: BLE001
        print("组件检测出错:", repr(exc), flush=True)
    base = load_settings()
    print("图像模型:", base.image_model_role.cloud_model or "(跟随)", "| 审核开:", base.pdf.review_enabled, flush=True)

    def run_case(case: str) -> dict:
        threading.current_thread().name = case
        local.case = case
        name, lang = case.split(":")
        work = Path(tempfile.mkdtemp(prefix=f"v277-{a.label}-"))
        (work / "in").mkdir()
        shutil.copy2(HERE / "inputs" / name, work / "in" / name)
        settings = load_settings()
        settings.pdf.translation_route = "image"
        settings.pdf.target_lang = lang
        settings.output.use_custom_output_dir = True
        settings.output.custom_output_dir = str(work / "out")
        scan = scan_pdf_sources(work / "in", include_images=True)
        if not scan.items:
            raise RuntimeError(f"没扫到文件：{scan.skipped}")
        request = RunnerRequest(files=list(scan.items), settings=settings, source_root=work / "in",
                                options=TaskOptions(), source_lang="auto", key_overrides={})
        runner: Any = PdfSurface().build_runner(request)
        log = runner._log
        client = runner._image_client
        generate = client.generate_page

        def recording_log(level, message, *args, **kwargs):
            with lock:
                logs.setdefault(case, []).append(f"{time.strftime('%H:%M:%S')} {level} {message}")
            return log(level, message, *args, **kwargs)

        def generate_for_case(**kwargs):
            local.case = case
            return generate(**kwargs)

        runner._log = recording_log
        client.generate_page = generate_for_case
        started = time.time()
        error = ""
        try:
            runner._run()
        except Exception:  # noqa: BLE001
            error = traceback.format_exc()[-2000:]
        elapsed = round(time.time() - started, 1)
        result = {"case": case, "label": a.label, "elapsed_s": elapsed, "error": error}
        prepared = list(getattr(runner, "_prepared_files", []) or [])
        page = prepared[0].record.pages[0] if prepared and prepared[0].record.pages else None
        if page is not None:
            result.update(status=page.status, review_status=getattr(page, "review_status", ""),
                          error_page=page.error, route_note=getattr(page, "route_note", ""))
            image = Path(page.translated_image_path) if page.translated_image_path else None
            if image and image.is_file():
                from PIL import Image

                with Image.open(image) as im:
                    im = im.convert("RGB")
                    im.thumbnail((2048, 2048))
                    im.save(out / f"{case.replace(':', '_').replace('.', '_')}.jpg", quality=90)
        cache = getattr(runner, "_page_text_cache", {}) or {}
        result["pairs"] = [list(p) for pairs in cache.values() for p in pairs]
        result["prompts"] = prompts.get(case, [])
        result["log"] = logs.get(case, [])[-80:]
        (out / f"{case.replace(':', '_').replace('.', '_')}.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        shutil.rmtree(work, ignore_errors=True)
        return result

    cases = [c for c in a.cases.split(",") if c]
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        futures = {pool.submit(run_case, c): c for c in cases}
        for future in as_completed(futures):
            r = future.result()
            print(f'{r["case"]:18s} {r.get("status", "?"):9s} 审核 {r.get("review_status", ""):8s} '
                  f'{r["elapsed_s"]:6.1f}s 清单 {len(r["pairs"]):3d} 条 提示词 {len(r["prompts"])} 次'
                  + (f' 出错 {r["error"].splitlines()[-1]}' if r["error"] else ""), flush=True)
    shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
