from __future__ import annotations

import base64
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from PIL import Image

from core.image_generation import (
    GPT_IMAGE_2_MAX_EDGE,
    GPT_IMAGE_2_MAX_PIXELS,
    ImageModelUnavailableError,
    _pdf_page_image_size_for_model,
    build_pdf_image_translation_prompt,
    check_image_generation_connectivity,
    OpenAICompatibleImageGenerationClient,
)
from core.model_roles import EffectiveModelConfig, ROLE_IMAGE, SOURCE_INDEPENDENT
from settings import AppSettings


class _FakeImageEditResponse:
    def __init__(self, payload=None, *, status_code: int = 200, text: str = "") -> None:
        self._payload = payload if payload is not None else {}
        self.status_code = status_code
        self.text = text
        self.request = httpx.Request("POST", "https://images.example/v1/images/edits")

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise httpx.HTTPStatusError(
                f"Client error '{self.status_code}'",
                request=self.request,
                response=httpx.Response(
                    self.status_code,
                    request=self.request,
                    text=self.text,
                ),
            )

    def json(self):
        return self._payload


class _FakeImageEditClient:
    def __init__(self, responses: list[_FakeImageEditResponse]) -> None:
        self.responses = list(responses)
        self.post_calls: list[dict] = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def post(self, url: str, *, headers=None, data=None, files=None):
        self.post_calls.append(
            {
                "url": url,
                "headers": headers,
                "data": dict(data or {}),
                "files": files,
            }
        )
        if not self.responses:
            raise AssertionError("unexpected image edit request")
        return self.responses.pop(0)


def _image_model_config() -> EffectiveModelConfig:
    return EffectiveModelConfig(
        role=ROLE_IMAGE,
        label="PDF 翻译模型",
        capability="image",
        mode="cloud",
        provider="custom_openai",
        model="gpt-image-2",
        base_url="https://images.example/v1",
        api_key="secret-token",
    )


class ImageGenerationTests(unittest.TestCase):
    def test_pdf_prompt_uses_only_current_language_specific_rule(self) -> None:
        prompt = build_pdf_image_translation_prompt("法文", target_lang_code="fr")

        self.assertIn("Translate every readable visible text element", prompt)
        self.assertIn("concise professional French", prompt)
        self.assertIn("do not mirror, reorder, relayout", prompt)
        self.assertIn("do not omit source meaning", prompt)
        self.assertNotIn("concise professional English", prompt)
        self.assertNotIn("Simplified Chinese", prompt)
        self.assertNotIn("Modern Standard Arabic", prompt)

    def test_pdf_prompt_uses_english_specific_rule(self) -> None:
        prompt = build_pdf_image_translation_prompt("英文", target_lang_code="en")

        self.assertIn("concise professional English", prompt)
        self.assertIn("short noun phrases", prompt)
        self.assertNotIn("concise professional French", prompt)
        self.assertNotIn("Simplified Chinese", prompt)

    def test_pdf_prompt_uses_generic_rule_for_unconfigured_language(self) -> None:
        prompt = build_pdf_image_translation_prompt("德文", target_lang_code="de")

        self.assertIn("Use natural, concise 德文", prompt)
        self.assertIn("compact noun phrases", prompt)
        self.assertNotIn("concise professional English", prompt)
        self.assertNotIn("concise professional French", prompt)
        self.assertNotIn("Simplified Chinese", prompt)

    def test_pdf_prompt_uses_arabic_specific_rtl_without_table_mirroring(self) -> None:
        prompt = build_pdf_image_translation_prompt("阿拉伯语", target_lang_code="ar")

        self.assertIn("Modern Standard Arabic", prompt)
        self.assertIn("inside each original text box or table cell", prompt)
        self.assertIn("source leftmost column must remain leftmost", prompt)
        self.assertIn("Do not mirror the page, table, column order", prompt)
        self.assertIn("never move that cell", prompt)
        self.assertIn("mixed-language identifiers stable", prompt)
        self.assertNotIn("concise professional French", prompt)
        self.assertNotIn("concise professional English", prompt)

    def test_pdf_prompt_keeps_review_feedback_after_language_rule(self) -> None:
        prompt = build_pdf_image_translation_prompt(
            "中文",
            target_lang_code="zh",
            review_feedback="第 1 行仍有漏译。",
        )

        self.assertIn("Simplified Chinese", prompt)
        self.assertIn("Previous candidate review found blocking issues", prompt)
        self.assertTrue(prompt.endswith("第 1 行仍有漏译。"))

    def test_gpt_image_2_pdf_page_size_preserves_a4_ratio_and_limits(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "page.png"
            Image.new("RGB", (2480, 3504), "white").save(source, format="PNG")

            size = _pdf_page_image_size_for_model(source, "gpt-image-2")

        width, height = [int(part) for part in size.split("x")]
        self.assertGreaterEqual(width, 1200)
        self.assertGreaterEqual(height, 1600)
        self.assertLessEqual(max(width, height), GPT_IMAGE_2_MAX_EDGE)
        self.assertLessEqual(width * height, GPT_IMAGE_2_MAX_PIXELS)
        self.assertEqual(width % 16, 0)
        self.assertEqual(height % 16, 0)
        self.assertLess(abs((width / height) - (2480 / 3504)) / (2480 / 3504), 0.01)

    def test_legacy_gpt_image_size_uses_supported_orientation_bucket(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            portrait = Path(tmp) / "portrait.png"
            landscape = Path(tmp) / "landscape.png"
            Image.new("RGB", (1200, 1800), "white").save(portrait, format="PNG")
            Image.new("RGB", (1800, 1200), "white").save(landscape, format="PNG")

            portrait_size = _pdf_page_image_size_for_model(portrait, "gpt-image-1")
            landscape_size = _pdf_page_image_size_for_model(landscape, "gpt-image-1")

        self.assertEqual(portrait_size, "1024x1536")
        self.assertEqual(landscape_size, "1536x1024")

    def test_later_gpt_image_2_versions_request_the_page_ratio(self) -> None:
        # gpt-image-2.5-flare / 2.6-flare 以前被当成老模型，只能要 1024x1536，A4 页要补白边。
        with tempfile.TemporaryDirectory() as tmp:
            a4 = Path(tmp) / "a4.png"
            Image.new("RGB", (1240, 1754), "white").save(a4, format="PNG")
            for model in (
                "gpt-image-2",
                "gpt-image-2.5-flare",
                "gpt-image-2.6-flare",
                "GPT-Image-2-mini",
                "openai/gpt-image-2.6-flare",
            ):
                with self.subTest(model=model):
                    self.assertEqual(_pdf_page_image_size_for_model(a4, model), "1440x2048")
            for model in ("gpt-image-1", "gpt-image-1.5", "gpt-image-20"):
                with self.subTest(model=model):
                    self.assertEqual(_pdf_page_image_size_for_model(a4, model), "1024x1536")

    def test_gpt_image_edit_retries_with_minimal_payload_after_400(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "page.png"
            Image.new("RGB", (1200, 1600), "white").save(source, format="PNG")
            output = Path(tmp) / "out.png"
            Image.new("RGB", (1200, 1600), "white").save(output, format="PNG")
            expected_bytes = output.read_bytes()
            fake_client = _FakeImageEditClient(
                [
                    _FakeImageEditResponse(
                        status_code=400,
                        text='{"error":"unsupported parameter: quality"}',
                    ),
                    _FakeImageEditResponse(
                        {
                            "data": [
                                {
                                    "b64_json": base64.b64encode(expected_bytes).decode(
                                        "ascii"
                                    )
                                }
                            ]
                        }
                    ),
                ]
            )

            with patch(
                "core.image_generation.httpx.Client",
                autospec=True,
                return_value=fake_client,
            ):
                image_bytes = OpenAICompatibleImageGenerationClient().generate_page(
                    source_image_path=source,
                    target_language="中文",
                    target_lang_code="zh",
                    model_config=_image_model_config(),
                )

        self.assertEqual(image_bytes, expected_bytes)
        self.assertEqual(len(fake_client.post_calls), 2)
        self.assertIn("quality", fake_client.post_calls[0]["data"])
        # 回退链丢的是 n / output_format 这些真正可选的参数，quality 是成本/
        # 时延底线，任何一档回退都不能把它当成可丢弃的参数（见
        # core/image_generation.py 里 request_variants 的注释）。
        self.assertIn("quality", fake_client.post_calls[1]["data"])
        self.assertEqual(fake_client.post_calls[1]["data"]["quality"], "medium")
        self.assertIn("size", fake_client.post_calls[1]["data"])
        self.assertNotIn("n", fake_client.post_calls[1]["data"])
        self.assertNotIn("output_format", fake_client.post_calls[1]["data"])

    def test_gpt_image_edit_downloads_url_only_reply(self) -> None:
        # 有的中转站对 /images/edits 只回 data[].url：图已画好、已计费，要下载下来，
        # 不能当成「没有图」去重试（重试等于再付一次钱）。下载不带密钥。
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "page.png"
            Image.new("RGB", (1200, 1600), "white").save(source, format="PNG")
            output = Path(tmp) / "out.png"
            Image.new("RGB", (1200, 1600), "white").save(output, format="PNG")
            expected_bytes = output.read_bytes()
            fake_client = _FakeImageEditClient(
                [_FakeImageEditResponse({"data": [{"url": "https://files.example/x.png?sig=1"}]})]
            )
            gets: list[tuple[str, object]] = []

            def fake_get(url, headers=None):
                gets.append((url, headers))
                return httpx.Response(200, content=expected_bytes, request=httpx.Request("GET", url))

            fake_client.get = fake_get  # type: ignore[attr-defined]
            with patch("core.image_generation.httpx.Client", autospec=True, return_value=fake_client):
                image_bytes = OpenAICompatibleImageGenerationClient().generate_page(
                    source_image_path=source,
                    target_language="中文",
                    target_lang_code="zh",
                    model_config=_image_model_config(),
                )

        self.assertEqual(image_bytes, expected_bytes)
        self.assertEqual(len(fake_client.post_calls), 1)
        self.assertEqual(gets, [("https://files.example/x.png?sig=1", None)])

    def test_gpt_image_edit_url_that_is_not_an_image_counts_as_no_image(self) -> None:
        from core.raw_error_digest import ImageResponseWithoutImage

        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "page.png"
            Image.new("RGB", (1200, 1600), "white").save(source, format="PNG")
            fake_client = _FakeImageEditClient(
                [_FakeImageEditResponse({"data": [{"url": "https://files.example/x.png"}]})]
            )
            fake_client.get = lambda url, headers=None: httpx.Response(  # type: ignore[attr-defined]
                200, content=b"<html>expired</html>", request=httpx.Request("GET", url)
            )
            with patch("core.image_generation.httpx.Client", autospec=True, return_value=fake_client):
                with self.assertRaises(ImageResponseWithoutImage):
                    OpenAICompatibleImageGenerationClient().generate_page(
                        source_image_path=source,
                        target_language="中文",
                        target_lang_code="zh",
                        model_config=_image_model_config(),
                    )

    def test_gpt_image_edit_error_includes_response_body_after_fallbacks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "page.png"
            Image.new("RGB", (1200, 1600), "white").save(source, format="PNG")
            fake_client = _FakeImageEditClient(
                [
                    _FakeImageEditResponse(status_code=400, text='{"error":"bad quality"}'),
                    _FakeImageEditResponse(status_code=400, text='{"error":"bad size"}'),
                    _FakeImageEditResponse(status_code=400, text='{"error":"bad output"}'),
                    _FakeImageEditResponse(status_code=400, text='{"error":"bad image"}'),
                ]
            )

            with patch(
                "core.image_generation.httpx.Client",
                autospec=True,
                return_value=fake_client,
            ), self.assertRaisesRegex(RuntimeError, "bad image"):
                OpenAICompatibleImageGenerationClient().generate_page(
                    source_image_path=source,
                    target_language="中文",
                    target_lang_code="zh",
                    model_config=_image_model_config(),
                )

        # 回退链现在是 4 档：前三档都钉着 quality="medium"（分别丢 n/output_format、
        # size、两者都丢），只有最后一档在连 quality 都被拒时才彻底裸奔。
        self.assertEqual(len(fake_client.post_calls), 4)
        self.assertEqual(
            set(fake_client.post_calls[-1]["data"].keys()),
            {"model", "prompt"},
        )
        self.assertEqual(
            set(fake_client.post_calls[-2]["data"].keys()),
            {"model", "prompt", "quality"},
        )

    def test_image_connectivity_retries_model_level_errors_three_times(self) -> None:
        class FailingClient:
            def __init__(self) -> None:
                self.calls = 0

            def generate_page(self, **_kwargs):
                self.calls += 1
                raise ImageModelUnavailableError("invalid api key")

        settings = AppSettings()
        settings.image_model_role.source_role = SOURCE_INDEPENDENT
        settings.image_model_role.cloud_provider = "custom_openai"
        settings.image_model_role.cloud_model = "gpt-image-2"
        settings.image_model_role.cloud_base_url = "https://images.example/v1"
        client = FailingClient()

        with patch("core.model_roles.get_key", return_value="secret"):
            result = check_image_generation_connectivity(
                settings,
                client=client,
                max_attempts=3,
            )

        self.assertFalse(result.ok)
        self.assertEqual(client.calls, 3)
        self.assertEqual(settings.image_model_role.availability_status, "unavailable")

    def test_image_connectivity_failure_message_is_plain_words(self) -> None:
        # 设置页把这句说明原样显示在「测试失败」胶囊下面；以前里面夹着 httpx 的英文原文。
        class UnreachableClient:
            def generate_page(self, **_kwargs):
                raise httpx.ConnectError("All connection attempts failed")

        settings = AppSettings()
        settings.image_model_role.source_role = SOURCE_INDEPENDENT
        settings.image_model_role.cloud_provider = "custom_openai"
        settings.image_model_role.cloud_model = "gpt-image-2"
        settings.image_model_role.cloud_base_url = "http://127.0.0.1:9/v1"

        with patch("core.model_roles.get_key", return_value="secret"):
            result = check_image_generation_connectivity(
                settings,
                client=UnreachableClient(),
                max_attempts=1,
            )

        self.assertFalse(result.ok)
        self.assertNotIn("All connection attempts", result.message)
        self.assertIn("接口拒绝了连接", result.message)
        self.assertEqual(result.message, settings.image_model_role.availability_message)
        # 原始报错没丢，留在 detail 里供诊断。
        self.assertIn("All connection attempts failed", result.detail)

        class OddClient:
            def generate_page(self, **_kwargs):
                raise RuntimeError("weird upstream envelope {\"x\": 1}")

        with patch("core.model_roles.get_key", return_value="secret"):
            odd = check_image_generation_connectivity(settings, client=OddClient(), max_attempts=1)
        self.assertNotIn("weird upstream", odd.message)
        self.assertIn("图像模型未正常响应", odd.message)


if __name__ == "__main__":
    unittest.main(verbosity=2)
