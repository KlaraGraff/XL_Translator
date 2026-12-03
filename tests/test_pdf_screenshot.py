"""截图改走「文字识别 + 原位替换」（core/pdf_screenshot.py），图像模型保底。

图都是在这里用 PIL 画的合成截图，识别用假的识别函数（按画字的位置给出各行），
不需要真的文字识别组件，也不用任何真实文件。"""
from __future__ import annotations

import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from PIL import Image, ImageDraw, ImageFont

from core.pdf_screenshot import (
    PdfScreenshotPagesMixin,
    looks_like_screenshot,
    render_pdf_png,
    too_many_problems,
    wrap_image_as_pdf,
)
from core.pdf_vector.common import fitz
from core.pdf_vector.fonts import find_cjk_font
from core.pdf_vector.writeback import ground_color, sample_color

_FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")

GROUND = (255, 255, 255)
HIGHLIGHT = (210, 210, 210)
PHOTO_BOX = (40, 520, 700, 820)
# (text, x, y, colour); fontsize 34
LINES = (
    ("Les semelles sont coulées", 60, 80, (17, 27, 33)),
    ("Plan de coffrage niveau 2", 60, 300, (60, 60, 60)),     # on the gray highlight
    ("Photo du chantier", 80, 700, (255, 255, 255)),          # on the photo
)
ZH = {"Les semelles sont coulées": "基础底板已浇筑", "Plan de coffrage niveau 2": "2层模板图",
      "Photo du chantier": "工地照片"}


def _font(size=34):
    if _FONT.exists():
        return ImageFont.truetype(str(_FONT), size)
    return ImageFont.load_default(size)


def _screenshot(path: Path) -> dict[str, tuple[int, int, int, int]]:
    """Chat-like screenshot: plain ground, a gray highlight band, a noisy photo with a caption.
    Returns each line's ink box (source px)."""
    im = Image.new("RGB", (1000, 900), GROUND)
    d = ImageDraw.Draw(im)
    d.rectangle([40, 270, 900, 370], fill=HIGHLIGHT)
    photo = Image.effect_noise((PHOTO_BOX[2] - PHOTO_BOX[0], PHOTO_BOX[3] - PHOTO_BOX[1]), 70).convert("RGB")
    im.paste(photo, PHOTO_BOX[:2])
    boxes = {}
    for text, x, y, colour in LINES:
        d.text((x, y), text, font=_font(), fill=colour)
        boxes[text] = d.textbbox((x, y), text, font=_font())
    im.save(path)
    return boxes


def _reader(boxes, source_width):
    """Fake PP-OCR: the drawn lines, in the reader raster's pixels."""
    def read(gray, progress=None, **_kw):
        if progress:
            progress(1, 1)
        k = gray.size[0] / source_width
        return [{"origin": "ocr", "source_text": text, "display_box": [v * k for v in box], "display_rotation": 0,
                 "words": None, "ocr_score": 0.98, "source_passes": ["ppocr_h"], "clipped": False, "engine": "ppocr"}
                for text, box in boxes.items()]
    return read


def _px(image):
    return list(image.get_flattened_data() if hasattr(image, "get_flattened_data") else image.getdata())


def _translate(texts, _prompt, **_kw):
    return {t: ZH.get(t, t) for t in texts}


class LooksLikeScreenshotTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def test_screenshot_png_and_jpeg(self):
        _screenshot(self.dir / "s.png")
        self.assertTrue(looks_like_screenshot(self.dir / "s.png"))
        Image.open(self.dir / "s.png").save(self.dir / "s.jpg", quality=70)
        self.assertTrue(looks_like_screenshot(self.dir / "s.jpg"))

    def test_photo_and_noisy_scan_are_not(self):
        Image.effect_noise((1200, 900), 60).convert("RGB").save(self.dir / "photo.jpg")
        self.assertFalse(looks_like_screenshot(self.dir / "photo.jpg"))
        # 白纸黑字的扫描件：纸面有噪点（标准差约 3 级）
        page = Image.new("L", (1240, 1754), 240)
        ImageDraw.Draw(page).text((100, 200), "Rapport de chantier", font=_font(40), fill=30)
        noisy = Image.blend(page, Image.effect_noise(page.size, 30).point(lambda v: v), 0.1)
        noisy.convert("RGB").save(self.dir / "scan.jpg", quality=85)
        self.assertFalse(looks_like_screenshot(self.dir / "scan.jpg"))

    def test_camera_exif_is_not(self):
        _screenshot(self.dir / "s.png")
        exif = Image.Exif()
        exif[0x010F] = "Canon"
        Image.open(self.dir / "s.png").save(self.dir / "cam.jpg", quality=95, exif=exif)
        self.assertFalse(looks_like_screenshot(self.dir / "cam.jpg"))

    def test_unreadable_is_not(self):
        (self.dir / "bad.png").write_bytes(b"not an image")
        self.assertFalse(looks_like_screenshot(self.dir / "bad.png"))


class GroundColourTests(unittest.TestCase):
    def test_plain_and_mixed_rings(self):
        im = Image.new("RGB", (200, 100), HIGHLIGHT)
        ImageDraw.Draw(im).text((20, 30), "Plan", font=_font(30), fill=(60, 60, 60))
        colour, share = ground_color(im, (15, 25, 120, 75))
        self.assertEqual(colour, HIGHLIGHT)
        self.assertGreater(share, 0.95)
        noisy = Image.effect_noise((200, 100), 70).convert("RGB")
        self.assertLess(ground_color(noisy, (15, 25, 120, 75))[1], 0.6)

    def test_text_colour_measured_against_the_ground(self):
        # 灰色底上的深灰字：以前把整片灰底当成字的颜色
        im = Image.new("RGB", (200, 60), HIGHLIGHT)
        ImageDraw.Draw(im).text((10, 10), "Plan de", font=_font(34), fill=(60, 60, 60))
        colour = sample_color(im, (5, 5, 190, 55), HIGHLIGHT)
        self.assertLess(max(colour), 0.35)
        # 深色屏幕上的白字：以前写回成黑字
        dark = Image.new("RGB", (200, 60), (18, 18, 18))
        ImageDraw.Draw(dark).text((10, 10), "Plan de", font=_font(34), fill=(240, 240, 240))
        self.assertGreater(min(sample_color(dark, (5, 5, 190, 55), (18, 18, 18))), 0.8)
        self.assertEqual(sample_color(dark, (5, 5, 190, 55)), (0.0, 0.0, 0.0))  # without the ground: black


@unittest.skipUnless(find_cjk_font(), "no CJK font on this machine")
class ScreenshotInplaceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.png = self.dir / "chat.png"
        self.boxes = _screenshot(self.png)

    def _run(self):
        from core.pdf_vector import translate_page_inplace

        pdf = self.dir / "chat.pdf"
        size = wrap_image_as_pdf(self.png, pdf)
        result = translate_page_inplace(pdf, 0, self.dir / "work", translate=_translate,
                                        ocr_reader=_reader(self.boxes, size[0]), source_lang="fr",
                                        target_lang="zh", paint_raster=True)
        out = self.dir / "out.png"
        out_size = render_pdf_png(result.output_pdf, out, size)
        return result, size, out, out_size

    def test_lines_on_plain_ground_are_covered_and_written(self):
        result, size, out, out_size = self._run()
        self.assertTrue(result.ok, result.error)
        self.assertEqual(out_size, (size[0] * 2, size[1] * 2))
        # 白底和灰色高亮上的两行写进去了；压在照片上的那行保留原文
        self.assertEqual(result.written, 2, result.review_items)
        self.assertEqual([item["text"] for item in result.review_items], ["Photo du chantier"])
        with fitz.open(result.output_pdf) as doc:
            text = doc[0].get_text()
        self.assertIn("基础底板已浇筑", text)
        self.assertIn("2层模板图", text)
        self.assertEqual(Image.open(out).size, out_size)
        with fitz.open(result.output_pdf) as doc:  # one pixel per source pixel
            pix = doc[0].get_pixmap(matrix=fitz.Matrix(200 / 72, 200 / 72), alpha=False)
            rendered = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        self.assertEqual(rendered.size, size)
        source = Image.open(self.png).convert("RGB")
        # 原文所在的地方：一半以上的像素成了底色（剩下的是译文）
        for text, ground in (("Les semelles sont coulées", GROUND), ("Plan de coffrage niveau 2", HIGHLIGHT)):
            box = self.boxes[text]
            crop = list(_px(rendered.crop(box)))
            plain = sum(1 for p in crop if sum(abs(a - b) for a, b in zip(p, ground)) <= 30)
            self.assertGreater(plain / len(crop), 0.6, text)
        # 照片一点没动
        ph = PHOTO_BOX
        diff = sum(sum(abs(a - b) for a, b in zip(p, q)) for p, q in zip(
            _px(rendered.crop(ph)), _px(source.crop(ph)))) / ((ph[2] - ph[0]) * (ph[3] - ph[1]))
        self.assertLess(diff, 25)

    def test_report_carries_the_paint_flag(self):
        import json

        result, *_ = self._run()
        rep = json.loads((self.dir / "work" / "writeback.json").read_text(encoding="utf-8"))
        self.assertTrue(rep["paint_raster"])
        qa = json.loads((self.dir / "work" / "qa.json").read_text(encoding="utf-8"))
        # 自检在涂过底色的页上看新字下面有没有墨迹：不再把原文当成图里的线条
        self.assertEqual(qa["text_on_drawing_ink"]["rows_over_2pct"], 0)
        self.assertEqual(qa["status"], "pass")


class _Runner(PdfScreenshotPagesMixin):
    def __init__(self, *, route="auto", hooks="default", rerun=None):
        self._settings = SimpleNamespace(pdf=SimpleNamespace(translation_route=route, target_lang="zh"))
        self._inplace_hooks = (SimpleNamespace(translate=_translate, ocr_reader=object(), tesseract=None)
                               if hooks == "default" else hooks)
        self._rerun_page_key = rerun
        self._screenshot_tried: set[str] = set()
        self._stop_event = threading.Event()
        self.logs: list[tuple[str, str]] = []
        self.generated: list = []

    def _log(self, level, message, **_kw):
        self.logs.append((level, message))

    def _pdf_component_ready(self):
        return True

    def _generate_page_with_retries(self, page, *args, **kwargs):
        self.generated.append((args, kwargs))
        page.status = "success"
        page.translated_image_path = "model.png"
        return page


class RouteTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.png = self.dir / "chat.png"
        _screenshot(self.png)
        self.photo = self.dir / "photo.jpg"
        Image.effect_noise((600, 400), 60).convert("RGB").save(self.photo)

    def _prepared(self, path):
        return SimpleNamespace(item=SimpleNamespace(path=path), record=SimpleNamespace(source_type="image", name=path.name))

    def _page(self, path):
        return SimpleNamespace(source_image_path=str(path), status="rendered", route_note="", translated_image_path="")

    def test_wanted_only_for_screenshots_in_auto_route_once(self):
        runner = _Runner()
        self.assertTrue(runner._screenshot_inplace_wanted(self._prepared(self.png), self._page(self.png)))
        # 一次任务只试一次
        self.assertFalse(runner._screenshot_inplace_wanted(self._prepared(self.png), self._page(self.png)))
        self.assertFalse(_Runner()._screenshot_inplace_wanted(self._prepared(self.photo), self._page(self.photo)))
        self.assertFalse(_Runner(route="image")._screenshot_inplace_wanted(self._prepared(self.png), self._page(self.png)))
        self.assertFalse(_Runner(hooks=None)._screenshot_inplace_wanted(self._prepared(self.png), self._page(self.png)))
        no_ocr = SimpleNamespace(translate=_translate, ocr_reader=None, tesseract=None)
        self.assertFalse(_Runner(hooks=no_ocr)._screenshot_inplace_wanted(self._prepared(self.png), self._page(self.png)))
        # 单页「重新生成」直接用图像模型
        rerun = _Runner(rerun=("chat.png", 1))
        self.assertFalse(rerun._screenshot_inplace_wanted(self._prepared(self.png), self._page(self.png)))
        pdf = SimpleNamespace(item=SimpleNamespace(path=self.png), record=SimpleNamespace(source_type="pdf", name="a"))
        self.assertFalse(_Runner()._screenshot_inplace_wanted(pdf, self._page(self.png)))

    def test_failure_falls_back_to_the_image_model(self):
        runner = _Runner()
        page = self._page(self.png)
        with mock.patch.object(_Runner, "_translate_screenshot", return_value="截图原位替换自检没有通过"):
            out = runner._screenshot_or_generate(page, 1, self.dir, "rev", screenshot_name="chat.png",
                                                 source_type="image")
        self.assertEqual(out.translated_image_path, "model.png")
        self.assertEqual(runner.generated, [((1, self.dir, "rev"), {"source_type": "image"})])
        self.assertIn("改用图像翻译模型", page.route_note)

    def test_error_falls_back_too(self):
        runner = _Runner()
        page = self._page(self.png)
        with mock.patch.object(_Runner, "_translate_screenshot", side_effect=RuntimeError("boom")):
            runner._screenshot_or_generate(page, 1, self.dir, screenshot_name="chat.png")
        self.assertEqual(len(runner.generated), 1)

    def test_success_does_not_call_the_image_model(self):
        runner = _Runner()
        page = self._page(self.png)

        def done(self_, page_, _dir, _name):
            page_.status = "success"
            return ""

        with mock.patch.object(_Runner, "_translate_screenshot", done):
            runner._screenshot_or_generate(page, 1, self.dir, screenshot_name="chat.png")
        self.assertEqual(runner.generated, [])

    def test_too_many_problems(self):
        self.assertTrue(too_many_problems(SimpleNamespace(written=0, review=0, untranslated=0, not_written=0)))
        self.assertTrue(too_many_problems(SimpleNamespace(written=4, review=2, untranslated=1, not_written=0)))
        self.assertFalse(too_many_problems(SimpleNamespace(written=4, review=1, untranslated=1, not_written=0)))


@unittest.skipUnless(find_cjk_font(), "no CJK font on this machine")
class ScreenshotTaskTests(unittest.TestCase):
    """整个 PDF/图片任务里走一遍：截图不送图像模型，照片照旧送。"""

    def _run(self, image: Path, hooks):
        from core.api_scheduler import WeightedApiScheduler
        from core.model_roles import ROLE_IMAGE, SOURCE_INDEPENDENT, resolve_effective_model_config
        from core.pdf_image_translation import (
            PdfFileItem,
            PdfImageTranslationRunner,
            max_page_generation_attempts,
        )
        from settings import AppSettings, PdfSettings
        from tests.test_pdf_image_translation import _png_bytes, _RecordingImageClient

        root = image.parent
        settings = AppSettings(target_lang="zh")
        settings.pdf = PdfSettings.model_validate({"target_lang": "zh", "translation_route": "auto"})
        settings.image_model_role.source_role = SOURCE_INDEPENDENT
        settings.image_model_role.cloud_provider = "custom_openai"
        settings.image_model_role.cloud_model = "image-model"
        settings.image_model_role.cloud_base_url = "https://images.example/v1"
        with Image.open(image) as im:
            size = im.size
        client = _RecordingImageClient(_png_bytes(*size))
        runner = PdfImageTranslationRunner(
            [PdfFileItem(path=image, name=image.name, size_kb=1.0, page_count=1, source_type="image")],
            settings, source_root=root, image_client=client, task_logger_enabled=False, inplace_hooks=hooks,
        )
        with mock.patch("core.model_roles.get_key", return_value="secret"):
            prepared = runner._prepare_pdf_files(output_dir=root / "out", app_managed=True)[0]
            runner._total_page_count = 1
            runner._process_prepared_pages(
                [prepared], max_attempts=max_page_generation_attempts(0), scheduler=WeightedApiScheduler(1),
                review_scheduler=WeightedApiScheduler(1),
                model_config=resolve_effective_model_config(settings, ROLE_IMAGE),
                review_model_config=None, concurrency=1, total_pages=1,
            )
            runner._finalize_file_record(prepared, should_assemble=True)
        return runner, prepared.record, client

    def _hooks(self, boxes, width, translate=_translate):
        from core.pdf_vector import InplaceHooks

        return InplaceHooks(translate=translate, profile=None, tesseract=None, tesseract_languages=None,
                            ocr_reader=_reader(boxes, width), source_lang="fr", ocr_wanted=True)

    def test_screenshot_is_translated_in_place_without_the_image_model(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        png = Path(tmp.name) / "chat.png"
        boxes = _screenshot(png)
        runner, record, client = self._run(png, self._hooks(boxes, 1000))
        self.assertEqual(client.calls, [])
        self.assertEqual(record.status, "completed", record.error)
        page = record.pages[0]
        self.assertEqual(page.status, "success")
        self.assertIn("截图：文字识别后原位替换 2 处", page.route_note)
        with Image.open(record.translated_image_path) as out:
            self.assertEqual(out.size, (2000, 1800))

    def test_failed_screenshot_goes_to_the_image_model(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        png = Path(tmp.name) / "chat.png"
        boxes = _screenshot(png)
        # 文本翻译一个字都没译出来：交给图像模型
        runner, record, client = self._run(png, self._hooks(boxes, 1000, translate=lambda texts, _p, **_k: {}))
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(record.pages[0].status, "success")
        self.assertIn("改用图像翻译模型", record.pages[0].route_note)

    def test_photo_goes_to_the_image_model(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        photo = Path(tmp.name) / "photo.png"
        Image.effect_noise((600, 400), 60).convert("RGB").save(photo)
        runner, record, client = self._run(photo, self._hooks({}, 600))
        self.assertEqual(len(client.calls), 1)
        self.assertEqual(record.pages[0].route_note, "")


if __name__ == "__main__":
    unittest.main()
