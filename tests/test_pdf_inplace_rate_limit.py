"""PDF 原位替换被中转站限流（429）时，和 Excel / Word 一样降速、退避、重发。

以前两处不一样：
* 中转站的 429 正文只有一句中文，限流判断只认英文关键词，第一次 429 就整批放弃；
* 原位替换的文字翻译没接任务的并发调度器，每页各开一个，几页同时跑就成倍地发请求。
中译英一整份 26 秒就「全部失败」（质量尺子 54pdf-off-1）。
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

from core.api_scheduler import WeightedApiScheduler
from core.text_transport import TextTransportHTTPError
from settings import AppSettings, PdfSettings


def _relay_429() -> TextTransportHTTPError:
    request = httpx.Request("POST", "https://relay.test/v1/chat/completions")
    response = httpx.Response(
        429, text='{"error":{"message":"当前分组上游负载已饱和，请稍后再试","type":"new_api_error"}}',
        request=request,
    )
    return TextTransportHTTPError("HTTP 429", request=request, response=response, kind="transient")


class _CountingScheduler(WeightedApiScheduler):
    def __init__(self, capacity: int) -> None:
        super().__init__(capacity)
        self.slots = 0

    def slot(self, *args, **kwargs):
        self.slots += 1
        return super().slot(*args, **kwargs)


class PdfInplaceRateLimitTests(unittest.TestCase):
    def _hooks(self, engine, scheduler):
        from api.surfaces.pdf import _inplace_hooks
        from core import tm_manager

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        settings = AppSettings(target_lang="en")
        settings.pdf = PdfSettings.model_validate({"target_lang": "en"})
        settings.rate.pdf_text.batch_items = 10
        settings.rate.pdf_text.concurrency = 4
        for patcher in (
            patch("core.engine_dispatcher.build_role_engine", return_value=engine),
            patch("core.engine_dispatcher._backoff_sleep", lambda *args, **kwargs: None),
            patch("core.api_concurrency_control._interruptible_sleep", lambda *args, **kwargs: None),
            patch("core.ocr_engine.resolve_tesseract", return_value=None),
            patch.object(tm_manager, "DB_PATH", Path(tmp.name) / "tm.db"),
            patch.object(tm_manager, "BACKUPS_DIR", Path(tmp.name) / "backups"),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        return _inplace_hooks(settings, (), api_scheduler=scheduler)

    def test_a_relay_429_is_retried_on_the_task_scheduler(self) -> None:
        calls: list[list[str]] = []

        class Engine:
            engine_name = "openai/fake"
            failures = 3

            def translate_batch(self, texts, target_lang, system_prompt, source_lang="zh"):
                calls.append(list(texts))
                if Engine.failures > 0:
                    Engine.failures -= 1
                    raise _relay_429()
                return {text: f"EN:{text}" for text in texts}

        scheduler = _CountingScheduler(4)
        hooks = self._hooks(Engine(), scheduler)

        result = hooks.translate(["防火墙", "配电箱"], "Translate into English.")

        self.assertEqual(dict(result), {"防火墙": "EN:防火墙", "配电箱": "EN:配电箱"})
        self.assertEqual(len(calls), 4)
        # 走的是任务的调度器（降速对所有页一起生效），不是每页自己新开一个。
        self.assertGreaterEqual(scheduler.slots, 4)
        self.assertLess(scheduler.capacity, 4)


if __name__ == "__main__":
    unittest.main()
