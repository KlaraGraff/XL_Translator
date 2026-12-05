"""临时（PR #537 合并前删掉）：用装好的安装包里的翻译引擎，翻一个带图片的 Word 和一个图片 PDF。

    python .github/smoke-temp/packaged_smoke.py <translator-sidecar 可执行文件>

用源码 Python 只做准备（写模型设置、装 PDF/文字识别组件、造输入文件）；翻译本身由
安装包里的 sidecar 的命令行完成，用的是包里打进去的 Pillow 等依赖。
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8", errors="replace")

LINES = ["General layout plan", "Reinforced concrete foundation", "The contractor shall follow the drawings."]


def _image(lines: list[str], size=(1600, 900)):
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=64)
    for index, text in enumerate(lines):
        draw.text((80, 120 + index * 160), text, fill="black", font=font)
    return image


def _inputs(folder: Path) -> tuple[Path, Path]:
    from docx import Document
    from docx.shared import Inches

    picture = io.BytesIO()
    _image(["Site photo"], (800, 400)).save(picture, "PNG")
    picture.seek(0)
    document = Document()
    document.add_paragraph("The foundation is made of reinforced concrete.")
    document.add_picture(picture, width=Inches(4))
    document.add_paragraph("The contractor shall follow the drawings.")
    docx = folder / "word_with_image.docx"
    document.save(docx)

    pdf = folder / "image_only.pdf"
    _image(LINES).save(pdf, "PDF", resolution=150)
    return docx, pdf


def _run(command: list[str], env: dict[str, str], timeout: int) -> subprocess.CompletedProcess[str]:
    print("$ " + " ".join(command), flush=True)
    done = subprocess.run(command, env=env, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, check=False)
    print(done.stdout[-3000:], done.stderr[-3000:], sep="\n", flush=True)
    if done.returncode != 0:
        raise SystemExit(f"exit {done.returncode}: {command[:3]}")
    return done


def _chinese(text: str) -> bool:
    return any("一" <= ch <= "鿿" for ch in text)


def _pick_models() -> tuple[str, str, str]:
    """图片 PDF 要图像翻译模型：找一把能用图像模型的中转站 key（模型名不是机密）。"""
    import httpx

    base = os.environ["RELAY_BASE_URL"].rstrip("/")
    found = []
    for key_env in ("RELAY_LUNA_API_KEY", "RELAY_TERRA_API_KEY", "RELAY_SOL_API_KEY"):
        key = os.environ.get(key_env, "")
        if not key:
            continue
        try:
            ids = [m["id"] for m in httpx.get(f"{base}/models", headers={"Authorization": f"Bearer {key}"},
                                               timeout=60).json().get("data", [])]
        except Exception as error:  # noqa: BLE001
            print(f"{key_env}: {error!r}")
            continue
        print(f"{key_env}: {sorted(ids)}")
        images = sorted((m for m in ids if "image" in m), key=lambda m: (m != "gpt-image-2.6-sunburst", m))
        texts = sorted((m for m in ids if "image" not in m and m.startswith("gpt-")),
                       key=lambda m: (m != "gpt-6-luna", m))
        if images and texts:
            found.append((key_env, texts[0], images[0]))
    if not found:
        raise SystemExit("no relay key offers an image model")
    print(f"using {found[0]}")
    return found[0]


def main() -> int:
    sidecar = Path(sys.argv[1]).resolve()
    assert sidecar.is_file(), sidecar
    tmp = Path(tempfile.mkdtemp(prefix="packaged-smoke-"))
    app_data = tmp / "app-data"
    env = {**os.environ, "TRANSLATOR_APP_DATA_DIR": str(app_data)}
    env.pop("TRANSLATOR_SIDECAR_PARENT_PID", None)
    key_env, text_model, image_model = _pick_models()
    _run([sys.executable, str(ROOT / "agent/testing/seed_test_model.py"), "--target", str(app_data),
          "--provider", "custom_openai", "--model", text_model, "--base-url", os.environ["RELAY_BASE_URL"],
          "--key-env", key_env, "--image-model", image_model, "--concurrency", "2"], env, 120)
    code = ("import sys; sys.path.insert(0, %r)\n"
            "from core import pdf_component_install as p, ocr_component_install as o, ppocr_component_install as pp\n"
            "for m in (p, o, pp): print(m.__name__, m.install())") % str(ROOT)
    _run([sys.executable, "-c", code], env, 1800)

    inputs = tmp / "in"
    inputs.mkdir()
    docx, pdf = _inputs(inputs)
    problems: list[str] = []
    for source in (docx, pdf):
        try:
            _run([str(sidecar), "translate", str(source), "--from", "en", "--to", "zh", "--wait", "--yes", "--json"],
                 env, 1800)
        except SystemExit as error:
            problems.append(f"{source.name}: {error}")
        history = json.loads((app_data / "task_history.json").read_text(encoding="utf-8"))
        result = (history[0] if history else {}).get("result") or {}
        files = result.get("files") or result.get("file_results") or []
        report = result.get("report_path")
        if report and Path(report).is_file():
            print(Path(report).read_text(encoding="utf-8")[-4000:])
        if not files or not files[0].get("output") or not Path(files[0]["output"]).is_file():
            problems.append(f"{source.name}: no output file ({result})")
            continue
        output = Path(files[0]["output"])
        print(f"{source.name} -> {output} ({output.stat().st_size} bytes)")
        if source.suffix == ".docx":
            from docx import Document

            texts = [p.text for p in Document(output).paragraphs if p.text.strip()]
            print("  " + " | ".join(texts))
            with zipfile.ZipFile(output) as archive:
                media = [name for name in archive.namelist() if name.startswith("word/media/")]
            print(f"  images: {media}")
            if not any(_chinese(text) for text in texts):
                problems.append("word: no Chinese in the output")
            if not media:
                problems.append("word: the picture is gone")
        else:
            import pypdfium2

            from PIL import ImageChops

            pdf_doc = pypdfium2.PdfDocument(str(output))
            text = "".join(page.get_textpage().get_text_range() for page in pdf_doc)
            print(f"  pages: {len(pdf_doc)}, text: {text[:300]!r}")
            shots = ROOT / "smoke-shots"
            shots.mkdir(exist_ok=True)
            after = pdf_doc[0].render(scale=1).to_pil().convert("RGB")
            before = pypdfium2.PdfDocument(str(source))[0].render(scale=1).to_pil().convert("RGB").resize(after.size)
            after.save(shots / f"pdf_after_{sys.platform}.png")
            before.save(shots / f"pdf_before_{sys.platform}.png")
            changed = ImageChops.difference(before, after).getbbox()
            print(f"  page changed: {changed}")
            if not changed:
                problems.append("pdf: the page looks the same as the source")
            text = text or ("译" if changed else "")
            manifest_path = result.get("manifest_path")
            if manifest_path and Path(manifest_path).is_file():
                manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
                pages = manifest.get("pages") or []
                print("  routes: " + json.dumps([{k: page.get(k) for k in ("page_number", "route", "route_note")}
                                                  for page in pages], ensure_ascii=False)[:800])
            if not _chinese(text):
                problems.append("pdf: no Chinese text in the output")
    print("RESULT: " + ("OK" if not problems else "; ".join(problems)))
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
