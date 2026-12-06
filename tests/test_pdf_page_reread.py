"""扫描页上读出的编号、数字裁小块再读、投票，对不上的请用户确认（#277 后续，core/pdf_page_reread.py）。

全部用假模型：看图读字按提示词分「整页画框读」和「小块再读」两种固定回答。
"""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image, ImageDraw

from core import pdf_page_reread as rr
from core import pdf_page_text_list as ptl
from core.pdf_image_translation import SOURCE_TYPE_IMAGE, PdfFileRecord, PdfPageRecord, pdf_page_snapshot_entry
from core.pdf_task_report import _summary_issues
from core.pdf_vector import InplaceHooks
from core.pdf_image_translation import PDF_OUTPUT_STATE_COMPLETED, PDF_OUTPUT_STATE_NEEDS_REVIEW, PdfFileItem, \
    PdfImageTranslationRunner
from tests.test_audit_pdf_fixes import _await_rerun
from tests.test_pdf_page_text_list import HAVE_FITZ, _ocr_row, _png_bytes, _reader_config, _RecordingImageClient, \
    _runner, _settings, _Translator


def _r(text: str, unsure: bool = False) -> tuple[str, bool]:
    return (text, unsure)


class VoteTests(unittest.TestCase):
    def test_first_two_the_same_is_taken(self) -> None:
        self.assertEqual(rr.vote([_r("M0921"), _r("M 0921")]), ("agree", "M0921"))

    def test_two_different_readings_ask_for_a_third(self) -> None:
        self.assertEqual(rr.vote([_r("M0921"), _r("M1021")]), ("more", "M0921"))

    def test_the_majority_of_three_wins(self) -> None:
        self.assertEqual(rr.vote([_r("M1021"), _r("M0921"), _r("M0921")]), ("agree", "M0921"))

    def test_a_majority_the_model_calls_blurry_goes_to_the_user(self) -> None:
        reads = [_r("M1021"), _r("M0921", True), _r("M0921", True)]
        self.assertEqual(rr.vote(reads), (rr.SPOT_REASON_UNSURE, "M1021"))

    def test_three_different_readings_go_to_the_user(self) -> None:
        self.assertEqual(rr.vote([_r("FM甲1524"), _r("FMP1524"), _r("FM1524")]),
                         (rr.SPOT_REASON_DISAGREE, "FM甲1524"))

    def test_a_crop_that_was_not_read_keeps_the_first_reading(self) -> None:
        self.assertEqual(rr.vote([_r("M0921"), None]), ("agree", "M0921"))
        self.assertEqual(rr.vote([_r("M0921"), _r("M1021"), None]), ("more", "M0921"))

    def test_readings_for_the_user_are_distinct_and_first_reading_first(self) -> None:
        self.assertEqual(rr.distinct_readings([_r("A-12"), _r("A–12"), None, _r("A-17")]), ["A-12", "A-17"])

    def test_only_rows_read_from_the_image_with_digits_are_checked(self) -> None:
        self.assertTrue(rr.needs_recheck(_ocr_row("M0921", (0, 0, 10, 10))))
        self.assertFalse(rr.needs_recheck(_ocr_row("Porte", (0, 0, 10, 10))))
        self.assertFalse(rr.needs_recheck(_ocr_row("7", (0, 0, 10, 10))))
        self.assertFalse(rr.needs_recheck({"source_text": "M0921", "origin": "native", "display_box": [0, 0, 1, 1]}))


class CorrectedPairsTests(unittest.TestCase):
    def _spot(self, **extra) -> dict:
        return {"id": 1, "drawn": "M1021", "choice": "M0921", "redrawn": False, "literal": True, "lang": "fr",
                **extra}

    def test_a_code_is_swapped_on_both_sides(self) -> None:
        pairs, applied = rr.corrected_pairs([("Porte", "门"), ("M1021", "M1021")], [self._spot()], None)
        self.assertEqual(pairs, [("Porte", "门"), ("M0921", "M0921")])
        self.assertEqual(applied, [1])

    def test_a_translated_line_is_translated_again(self) -> None:
        spot = self._spot(drawn="Porte M1021", choice="Porte M0921", literal=False)
        pairs, _ = rr.corrected_pairs([("Porte M1021", "门 M1021")], [spot], lambda text, lang: f"门 {text[-5:]}")
        self.assertEqual(pairs, [("Porte M0921", "门 M0921")])

    def test_without_a_new_translation_the_changed_part_is_swapped(self) -> None:
        spot = self._spot(drawn="Porte M1021", choice="Porte M0921", literal=False)
        pairs, _ = rr.corrected_pairs([("Porte M1021", "门 M1021")], [spot], None)
        self.assertEqual(pairs, [("Porte M0921", "门 M0921")])

    def test_a_reading_that_is_already_in_the_list_is_not_added_again(self) -> None:
        pairs, applied = rr.corrected_pairs([("M0921", "M0921")], [self._spot(redrawn=True, redraw_ok=False)], None)
        self.assertEqual((pairs, applied), ([("M0921", "M0921")], [1]))

    def test_choices_equal_to_what_was_drawn_change_nothing(self) -> None:
        pairs, applied = rr.corrected_pairs([("M1021", "M1021")], [self._spot(choice="M1021")], None)
        self.assertEqual((pairs, applied), ([("M1021", "M1021")], []))

    def test_settled_counts(self) -> None:
        spots = [self._spot(choice=""), self._spot(id=2, choice="M1021"), self._spot(id=3)]
        # 没确认 1 处 + 改了没重画 1 处；和画的一样的那处不用管
        self.assertEqual(rr.page_spots_unsettled(spots), 2)
        spots[2]["redrawn"] = True
        self.assertEqual(rr.page_spots_unsettled(spots), 1)
        spots[2]["redraw_ok"] = False
        self.assertEqual(rr.page_spots_unsettled(spots), 2)


def _scan(path: Path, lines: list[tuple[str, tuple[int, int]]]) -> None:
    image = Image.new("RGB", (1224, 1584), "white")
    draw = ImageDraw.Draw(image)
    for text, (x, y) in lines:
        draw.text((x, y), text, fill="black")
    image.save(path)


@unittest.skipUnless(HAVE_FITZ, "需要 PyMuPDF")
class RecheckTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.image = self.root / "scan.png"
        _scan(self.image, [("M0921", (200, 300)), ("FM1524", (200, 400)), ("Porte", (200, 500))])
        self.page_pdf = ptl.make_page_pdf(self.root / "page.pdf", image_path=self.image)
        self.calls: list[int] = []

    def _ask(self, answers: list[dict[int, str]]):
        def ask(instructions, user_text, images):
            # 和第一遍一样看整页：这一页 + 只给要再读的行画了框的同一页
            self.assertTrue(instructions.startswith(rr.REREAD_NOTE))
            self.assertEqual(len(images), 2)
            answer = answers[len(self.calls)]
            self.calls.append(len(re.findall(r"^\d+(?::|$)", instructions, re.M)))
            return json.dumps({"boxes": [{"id": n, "text": t} for n, t in answer.items()]})
        return ask

    def test_majority_fixes_a_misread_and_disagreement_becomes_a_spot(self) -> None:
        with Image.open(self.image) as picture:
            size = picture.size
        rows = [
            {**_ocr_row("M1021", (190, 290, 260, 315)), "origin": "model_read"},
            {**_ocr_row("FM甲1524", (190, 390, 260, 415)), "origin": "model_read"},
            {**_ocr_row("Porte", (190, 490, 260, 515)), "origin": "model_read"},
        ]
        # 第二遍两行都和第一遍不一样 → 只这两行再读第三遍
        ask = self._ask([{1: "M0921", 2: "FMP1524"}, {1: "M0921", 2: "FM1524"}])
        spots, checked = rr.recheck_rows(rows, self.page_pdf, self.root / "w", ask,
                                         page_size_px=(float(size[0]), float(size[1])))
        self.assertEqual(checked, 2)
        self.assertEqual(self.calls, [2, 2])
        self.assertEqual(rows[0]["source_text"], "M0921")
        self.assertEqual(rows[0]["first_read_text"], "M1021")
        self.assertEqual(rows[1]["source_text"], "FM甲1524")
        self.assertEqual(rows[1]["reading_spot"], 1)
        self.assertEqual(len(spots), 1)
        spot = spots[0]
        self.assertEqual(spot["readings"], ["FM甲1524", "FMP1524", "FM1524"])
        self.assertEqual(spot["drawn"], "FM甲1524")
        self.assertEqual(spot["reason"], rr.SPOT_REASON_DISAGREE)
        self.assertAlmostEqual(spot["box"][0], 190 / size[0], places=4)
        self.assertAlmostEqual(spot["box"][3], 415 / size[1], places=4)

    def test_rows_that_agree_ask_only_once(self) -> None:
        rows = [{**_ocr_row("M0921", (190, 290, 260, 315)), "origin": "model_read"}]
        spots, _ = rr.recheck_rows(rows, self.page_pdf, self.root / "w", self._ask([{1: "M0921"}]),
                                   page_size_px=(1224.0, 1584.0))
        self.assertEqual((spots, self.calls), ([], [1]))

    def test_a_redrawn_page_is_read_again_where_the_user_corrected_it(self) -> None:
        translated = self.root / "translated.png"
        _scan(translated, [("M0921", (200, 300))])
        spot = {"id": 1, "box": [190 / 1224, 290 / 1584, 260 / 1224, 315 / 1584], "choice": "Porte M0921"}
        self.assertEqual(rr.check_redrawn(translated, [spot], self._sheet_ask("门 M0921")), {1: True})
        self.assertEqual(rr.check_redrawn(translated, [spot], self._sheet_ask("M1021")), {1: False})

    def test_the_second_look_hints_the_local_reading_not_the_first_model_reading(self) -> None:
        row = {"source_text": "M1021", "ocr_text": "M0g21", "display_box": [0, 0, 1, 1]}
        with patch.object(rr, "REREAD_WITH_HINTS", True):
            prompt = rr.reread_prompt([row])
        self.assertTrue(prompt.endswith("1: M0g21"))
        self.assertNotIn("M1021", prompt)
        with patch.object(rr, "REREAD_WITH_HINTS", False):
            prompt = rr.reread_prompt([row])
        self.assertNotIn("M0g21", prompt)
        self.assertNotIn("hint", prompt)
        self.assertTrue(prompt.endswith("Box ids:\n1"))

    def _sheet_ask(self, text: str):
        def ask(instructions, user_text, images):
            # 新译图上那几处裁成小块，拼成一张印了编号的单子发一次；每块至少 CROP_MIN_HEIGHT 高
            self.assertEqual(instructions, rr.CROP_PROMPT)
            self.assertEqual(len(images), 1)
            with Image.open(images[0]) as sheet:
                self.assertGreaterEqual(sheet.height, rr.CROP_MIN_HEIGHT - 1 + 2 * rr.SHEET_GAP)
            return json.dumps({"boxes": [{"id": 1, "text": text}]})
        return ask


@unittest.skipUnless(HAVE_FITZ, "需要 PyMuPDF")
class RunnerSpotTests(unittest.TestCase):
    """整页图像翻译里：读字 → 编号再读 → 需复核的几处记在页上；用户确认后重新生成时按确认的读法画。"""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.image = self.root / "scan.png"
        _scan(self.image, [("Porte coupe-feu", (200, 300)), ("M0921", (200, 400))])
        self.page = PdfPageRecord(page_number=1, source_image_path=str(self.image))
        self.rows = [_ocr_row("P0rte coupe-feu", (200, 300, 700, 340), ocr_score=0.3),
                     _ocr_row("M0g21", (200, 400, 400, 440), ocr_score=0.3)]
        self.translate = _Translator({"Porte coupe-feu": "防火门"})
        self.runner = _runner(self.root, self.image, hooks=InplaceHooks(translate=self.translate, ocr_reader=None))
        self.runner._page_text_reader_configs = [("文本翻译模型", _reader_config("luna")),
                                                 ("图像翻译审核模型", _reader_config("terra"))]
        self.asked: list[tuple[str, str]] = []

    def _read_images(self, crop_answers: list[str]):
        def read_images(_client, *, model_config, instructions, user_text, images):
            if instructions.startswith(rr.REREAD_NOTE):
                self.asked.append(("crop", model_config.model))
                text = crop_answers[sum(1 for kind, _ in self.asked if kind == "crop") - 1]
                return json.dumps({"boxes": [{"id": 1, "text": text}]})
            self.asked.append(("page", model_config.model))
            return json.dumps({"boxes": [{"id": 1, "text": "Porte coupe-feu"}, {"id": 2, "text": "M0921"}]})

        return read_images

    def _pairs(self, crop_answers: list[str]):
        rows = [dict(row) for row in self.rows]
        with patch.object(ptl, "read_rows", return_value=(rows, "fr")), \
                patch("core.pdf_review.OpenAICompatiblePdfReviewClient.read_images",
                      autospec=True, side_effect=self._read_images(crop_answers)):
            return self.runner._page_text_pairs(self.page, str(self.image), SOURCE_TYPE_IMAGE, self.root / "w")

    def test_a_disputed_code_is_drawn_as_first_read_and_waits_for_the_user(self) -> None:
        pairs = self._pairs(["M1021", "M0927"])
        self.assertIn(("M0921", "M0921"), pairs)
        # 整页读、小块再读都先用文本翻译模型（RECHECK_READER_ORDER）
        self.assertEqual(self.asked, [("page", "luna"), ("crop", "luna"), ("crop", "luna")])
        self.assertEqual(len(self.page.reading_spots), 1)
        spot = self.page.reading_spots[0]
        self.assertEqual((spot["drawn"], spot["literal"], spot["choice"]), ("M0921", True, ""))

        record = PdfFileRecord(name="scan", relative_path="scan.png", source_path=str(self.image),
                               source_type=SOURCE_TYPE_IMAGE, pages=[self.page])
        issues = [issue for issue in _summary_issues([record]) if issue.get("kind") == "reading_spots"]
        self.assertEqual(len(issues), 1)
        self.assertEqual((issues[0]["status"], issues[0]["page_number"]), ("已确认 0 / 1 处", 1))
        entry = pdf_page_snapshot_entry(1, self.page)
        self.assertEqual(entry["reading_spots"][0]["readings"], ["M0921", "M1021", "M0927"])
        self.assertNotIn("lang", entry["reading_spots"][0])

        # 用户选另一种读法：只记下来；重新生成时清单换成新读法，不再读、不再翻
        with patch.object(self.runner, "_find_prepared_file", return_value=SimpleNamespace(record=record)):
            accepted = self.runner.set_reading_spot_choice(relative_path="scan.png", page_number=1, spot_id=1,
                                                           choice="M1021")
        self.assertEqual((accepted["unsettled"], accepted["needs_redraw"]), (1, True))
        self.assertEqual(issues and _summary_issues([record])[-1]["status"], "已确认，待重新生成这一页")
        self.asked.clear()
        calls = len(self.translate.calls)
        redrawn_page = PdfPageRecord(page_number=1, source_image_path=str(self.image))
        with patch("core.pdf_review.OpenAICompatiblePdfReviewClient.read_images",
                   autospec=True, side_effect=self._read_images([])):
            pairs = self.runner._page_text_pairs(redrawn_page, str(self.image), SOURCE_TYPE_IMAGE, self.root / "w")
        self.assertIn(("M1021", "M1021"), pairs)
        self.assertNotIn(("M0921", "M0921"), pairs)
        self.assertEqual((self.asked, len(self.translate.calls)), ([], calls))
        self.assertTrue(redrawn_page.reading_spots[0]["redrawn"])
        self.assertEqual(rr.page_spots_unsettled(redrawn_page.reading_spots), 0)

    def test_choosing_what_was_drawn_settles_the_page_without_redrawing(self) -> None:
        self._pairs(["M1021", "M0927"])
        record = PdfFileRecord(name="scan", relative_path="scan.png", source_path=str(self.image),
                               source_type=SOURCE_TYPE_IMAGE, pages=[self.page])
        with patch.object(self.runner, "_find_prepared_file", return_value=SimpleNamespace(record=record)):
            accepted = self.runner.set_reading_spot_choice(relative_path="scan.png", page_number=1, spot_id=1,
                                                           choice="M0921")
        self.assertEqual((accepted["unsettled"], accepted["needs_redraw"]), (0, False))
        self.assertFalse([issue for issue in _summary_issues([record]) if issue.get("kind") == "reading_spots"])

    def test_agreeing_crops_leave_nothing_to_review(self) -> None:
        self._pairs(["M0921"])
        self.assertEqual(self.page.reading_spots, [])
        self.assertEqual(self.asked, [("page", "luna"), ("crop", "luna")])

    def test_when_the_translation_model_cannot_see_images_the_review_model_reads_again(self) -> None:
        self.runner._page_text_readers_off.add("文本翻译模型")
        self._pairs(["M0921"])
        self.assertEqual(self.asked, [("page", "terra"), ("crop", "terra")])


@unittest.skipUnless(HAVE_FITZ, "需要 PyMuPDF")
class WholeTaskSpotTests(unittest.TestCase):
    """整份任务：扫描图片 → 编号对不上 → 文件需复核 → 用户确认 → 单页重新生成按确认的读法画 → 重画后再读核对。"""

    def test_confirm_and_regenerate(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            image = root / "scan.png"
            _scan(image, [("M0921", (200, 400))])
            image_client = _RecordingImageClient(_png_bytes(1224, 1584))
            runner = PdfImageTranslationRunner(
                [PdfFileItem(path=image, name="scan", size_kb=1.0, page_count=1, source_type=SOURCE_TYPE_IMAGE)],
                _settings(root), source_root=root, image_client=image_client, task_logger_enabled=False,
                page_text_hooks=InplaceHooks(translate=_Translator(), ocr_reader=None),
            )
            runner._page_text_reader_configs = [("文本翻译模型", _reader_config("luna"))]
            crops = ["M1021", "M0927", "M1021"]

            def read_images(_client, *, model_config, instructions, user_text, images):
                # 再读（整页）两遍 + 重画后裁小块核对一遍
                if instructions.startswith(rr.REREAD_NOTE) or instructions == rr.CROP_PROMPT:
                    return json.dumps({"boxes": [{"id": 1, "text": crops.pop(0)}]})
                return json.dumps({"boxes": [{"id": 1, "text": "M0921"}]})

            rows = [_ocr_row("M0g21", (200, 400, 400, 440), ocr_score=0.3)]
            with patch.object(ptl, "read_rows", side_effect=lambda *_a, **_k: ([dict(r) for r in rows], "fr")), \
                    patch("core.pdf_review.OpenAICompatiblePdfReviewClient.read_images", autospec=True,
                          side_effect=read_images), \
                    patch("core.model_roles.get_key", return_value="secret"):
                runner._run()
                record = runner._prepared_files[0].record
                self.assertEqual(record.status, PDF_OUTPUT_STATE_NEEDS_REVIEW)
                self.assertEqual(image_client.kwargs[0]["page_translations"], [("M0921", "M0921")])
                self.assertIn("reading_spots", [issue.get("kind") for issue in runner._task_issues([record])])

                runner.set_reading_spot_choice(relative_path=record.relative_path, page_number=1, spot_id=1,
                                               choice="M1021")
                self.assertEqual(record.status, PDF_OUTPUT_STATE_NEEDS_REVIEW)
                runner.rerun_page(relative_path=record.relative_path, page_number=1)
                _await_rerun(self, runner)

            self.assertEqual(runner.page_rerun_state()["error"], "")
            self.assertEqual(image_client.kwargs[-1]["page_translations"], [("M1021", "M1021")])
            spot = record.pages[0].reading_spots[0]
            self.assertEqual((spot["redrawn"], spot["redraw_ok"]), (True, True))
            self.assertEqual(record.status, PDF_OUTPUT_STATE_COMPLETED)
            self.assertNotIn("reading_spots", [issue.get("kind") for issue in runner.result_patch()["issues"]])
            self.assertEqual(crops, [])


if __name__ == "__main__":
    unittest.main()
