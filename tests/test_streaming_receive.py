"""流式接收和空闲超时（工作包 3c，细则第八节）。

假模型模拟：慢慢吐字、思考模型很久才吐第一个字、中途断开、太久没新内容、不标准的流
（没有 [DONE]、分片切在一个字中间）、服务商不认流式参数、用户按停止。
"""

from __future__ import annotations

import asyncio
import json
import os
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import httpx

os.environ.setdefault("TRANSLATOR_APP_DATA_DIR", tempfile.mkdtemp(prefix="xl-translator-stream-"))

from core import numbered_batch  # noqa: E402
from core import text_transport as transport  # noqa: E402

BASE = "https://relay.test/v1"


def _event(payload: dict) -> bytes:
    return b"data: " + json.dumps(payload, ensure_ascii=False).encode("utf-8") + b"\n\n"


def _content(text: str) -> bytes:
    return _event({"choices": [{"index": 0, "delta": {"content": text}, "finish_reason": None}]})


def _reasoning(text: str) -> bytes:
    return _event({"choices": [{"index": 0, "delta": {"reasoning_content": text}, "finish_reason": None}]})


def _finish(reason: str = "stop") -> bytes:
    return _event({"choices": [{"index": 0, "delta": {}, "finish_reason": reason}]})


USAGE = _event({"choices": [], "usage": {"prompt_tokens": 11, "completion_tokens": 7}})
DONE = b"data: [DONE]\n\n"


class _Stream(httpx.AsyncByteStream):
    """按给定的 (等几秒, 这几个字节) 吐出；``error`` 不空时最后抛它（连接被掐断）。"""

    def __init__(self, steps, error: Exception | None = None):
        self.steps = steps
        self.error = error

    async def __aiter__(self):
        for delay, chunk in self.steps:
            if delay:
                await asyncio.sleep(delay)
            yield chunk
        if self.error is not None:
            raise self.error

    async def aclose(self) -> None:
        return None


def _sse(steps, error=None) -> httpx.Response:
    return httpx.Response(200, headers={"content-type": "text/event-stream"}, stream=_Stream(steps, error))


class StreamingReceiveTests(unittest.TestCase):
    def setUp(self) -> None:
        transport.clear_protocol_cache()
        self.requests: list[dict] = []

    def tearDown(self) -> None:
        transport.clear_protocol_cache()

    def _call(self, responses, *, base_url=BASE, api_mode="chat", user="u", **kwargs):
        """``responses``：依次回给每个请求的（函数或 Response）。"""
        queue = list(responses)

        def handler(request: httpx.Request) -> httpx.Response:
            self.requests.append(json.loads(request.content))
            item = queue.pop(0)
            return item(request) if callable(item) else item

        real = httpx.AsyncClient

        def build(*args, **kw):
            kw["transport"] = httpx.MockTransport(handler)
            return real(*args, **kw)

        with patch.object(transport.httpx, "AsyncClient", side_effect=build):
            return transport.request_text(
                base_url=base_url, api_key="k", model="m", system="s", user=user,
                api_mode=api_mode, connection_id="stream-test", **kwargs,
            )

    # ---- 请求 ----

    def test_chat_asks_for_a_stream_with_usage(self) -> None:
        text, route = self._call([_sse([(0, _content("好")), (0, _finish()), (0, USAGE), (0, DONE)])])
        self.assertEqual(text, "好")
        self.assertTrue(self.requests[0]["stream"])
        self.assertEqual(self.requests[0]["stream_options"], {"include_usage": True})

    def test_usage_from_the_last_chunk_reaches_the_ledger(self) -> None:
        seen = []
        with patch.object(transport, "record_usage", side_effect=seen.append):
            self._call([_sse([(0, _content("OK")), (0, _finish()), (0, USAGE)])])
        self.assertEqual(seen, [{"prompt_tokens": 11, "completion_tokens": 7}])

    def test_local_models_keep_the_plain_request(self) -> None:
        answer = {"choices": [{"finish_reason": "stop", "message": {"content": "OK"}}]}
        self._call([httpx.Response(200, json=answer)], base_url="http://127.0.0.1:11434/v1")
        for body in self.requests:
            self.assertNotIn("stream", body)
            self.assertNotIn("stream_options", body)

    def test_server_that_ignores_stream_and_answers_json_is_fine(self) -> None:
        answer = {"choices": [{"finish_reason": "stop", "message": {"content": "OK"}}]}
        text, _ = self._call([httpx.Response(200, json=answer)])
        self.assertEqual(text, "OK")

    def test_refused_stream_options_is_dropped_and_remembered(self) -> None:
        refusal = httpx.Response(400, json={"error": {"message": "Unrecognized request argument: stream_options"}})
        ok = _sse([(0, _content("OK")), (0, _finish())])
        text, route = self._call([refusal, ok])
        self.assertEqual(text, "OK")
        self.assertIn("stream_options", self.requests[0])
        self.assertNotIn("stream_options", self.requests[1])
        self.assertTrue(self.requests[1]["stream"])
        self.assertIn("stream_options", route.omitted)
        # 记住了：下一次直接不带。
        self._call([_sse([(0, _content("OK")), (0, _finish())])])
        self.assertNotIn("stream_options", self.requests[2])

    def test_refused_stream_falls_back_to_a_plain_answer(self) -> None:
        refusal = httpx.Response(400, json={"error": {"message": "stream is not supported for this model"}})
        answer = {"choices": [{"finish_reason": "stop", "message": {"content": "OK"}}]}
        text, route = self._call([refusal, httpx.Response(200, json=answer)])
        self.assertEqual(text, "OK")
        self.assertNotIn("stream", self.requests[1])
        self.assertNotIn("stream_options", self.requests[1])
        self.assertIn("stream", route.omitted)

    def test_total_limit_grows_with_the_batch(self) -> None:
        self.assertEqual(transport.total_seconds_for("短"), 180.0)
        self.assertEqual(transport.total_seconds_for("字" * 1000), 240.0)
        self.assertEqual(transport.total_seconds_for("x" * 6000), 300.0)  # 6000 个拉丁字母折 2000
        self.assertEqual(transport.total_seconds_for("字" * 50_000), 600.0)
        budgets = []
        real = transport.request_budget

        def spy(*, seconds=transport.TOTAL_TIMEOUT, should_stop=None):
            budgets.append(seconds)
            return real(seconds=seconds, should_stop=should_stop)

        ok = _sse([(0, _content("OK")), (0, _finish())])
        answer = {"choices": [{"finish_reason": "stop", "message": {"content": "OK"}}]}
        with patch.object(transport, "request_budget", side_effect=spy):
            self._call([ok], user="字" * 3000)
            self._call([httpx.Response(200, json=answer)], user="字" * 3000, base_url="http://localhost:1234/v1")
            self._call([_sse([(0, _content("OK")), (0, _finish())])], user="字" * 3000, total_seconds=30)
        self.assertEqual(budgets, [360.0, 180.0, 30])

    # ---- 不标准的流 ----

    def test_chunks_cut_inside_a_character_and_no_done_marker(self) -> None:
        body = _content("译文：甲乙") + _content("丙丁") + _finish()
        steps = [(0, body[i:i + 3]) for i in range(0, len(body), 3)]  # 每 3 个字节一片，汉字被切开
        text, _ = self._call([_sse(steps)])
        self.assertEqual(text, "译文：甲乙丙丁")

    def test_done_without_finish_reason_counts_as_complete(self) -> None:
        text, _ = self._call([_sse([(0, _content("OK")), (0, DONE)])])
        self.assertEqual(text, "OK")

    def test_close_without_finish_or_done_keeps_what_arrived_as_partial(self) -> None:
        with self.assertRaises(transport.TextTransportError) as caught:
            self._call([_sse([(0, _content('{"1": "甲", ')), (0, _content('"2": "乙'))])])
        self.assertEqual(caught.exception.kind, "incomplete")
        self.assertEqual(caught.exception.partial_text, '{"1": "甲", "2": "乙')

    def test_length_cut_in_a_stream_is_truncated(self) -> None:
        with self.assertRaises(transport.TextTransportError) as caught:
            self._call([_sse([(0, _content('{"1": "甲", "2')), (0, _finish("length"))])])
        self.assertEqual(caught.exception.kind, transport.TRUNCATED_ANSWER)
        self.assertEqual(caught.exception.partial_text, '{"1": "甲", "2')

    def test_server_that_never_closes_after_finishing_is_not_waited_on(self) -> None:
        with patch.object(transport, "AFTER_FINISH_WAIT", 0.2):
            started = time.monotonic()
            text, _ = self._call([_sse([(0, _content("OK")), (0, _finish()), (5, USAGE)])])
        self.assertEqual(text, "OK")
        self.assertLess(time.monotonic() - started, 2)

    def test_rate_limit_sent_as_a_stream_error_is_a_429(self) -> None:
        # 中转站限流时回 200 加一个错误事件（2026-12-03 真模型压力测试里见到的样子）。
        error = {"error": {"message": "上游服务繁忙，请稍后重试。", "type": "rate_limit_error",
                           "code": "rate_limit_exceeded"}}
        with self.assertRaises(httpx.HTTPStatusError) as caught:
            self._call([_sse([(0, _event(error))])])
        self.assertEqual(caught.exception.response.status_code, 429)
        self.assertEqual(transport.classify_http_error(caught.exception)[0], "transient")

    def test_stream_error_status_follows_the_event(self) -> None:
        cases = [
            ({"type": "rate_limit_error"}, 429),
            ({"code": "insufficient_quota"}, 402),
            ({"type": "authentication_error"}, 401),
            ({"type": "invalid_request_error"}, 400),
            ({"code": 503, "message": "x"}, 503),
            ({"type": "server_error"}, 502),
            ("boom", 502),
        ]
        for error, status in cases:
            with self.subTest(error=error):
                self.assertEqual(transport._stream_error_status(error), status)

    def test_stream_error_after_some_words_keeps_the_partial(self) -> None:
        error = {"error": {"type": "server_error", "message": "x"}}
        with self.assertRaises(transport.TextTransportError) as caught:
            self._call([_sse([(0, _content('{"1": "甲", ')), (0, _event(error))])])
        self.assertEqual(caught.exception.kind, "incomplete")
        self.assertEqual(caught.exception.partial_text, '{"1": "甲", ')

    def test_responses_error_event_before_any_words_is_an_http_error(self) -> None:
        event = {"type": "error", "code": "rate_limit_exceeded", "message": "slow down"}
        with self.assertRaises(httpx.HTTPStatusError) as caught:
            self._call([_sse([(0, _event(event))])], api_mode="responses")
        self.assertEqual(caught.exception.response.status_code, 429)

    # ---- 超时 ----

    def test_slow_steady_output_is_not_a_timeout(self) -> None:
        steps = [(0.15, _content(str(i))) for i in range(8)] + [(0, _finish())]  # 共 1.2 秒，每段 0.15 秒
        with patch.object(transport, "IDLE_TIMEOUT", 0.5):
            text, _ = self._call([_sse(steps)])
        self.assertEqual(text, "01234567")

    def test_long_think_before_the_first_word_gets_the_first_content_limit(self) -> None:
        steps = [(0.6, _content("OK")), (0, _finish())]
        with patch.object(transport, "IDLE_TIMEOUT", 0.2), patch.object(transport, "FIRST_CONTENT_TIMEOUT", 2.0):
            text, _ = self._call([_sse(steps)])
        self.assertEqual(text, "OK")

    def test_reasoning_counts_as_new_content(self) -> None:
        steps = [(0.15, _reasoning("想")) for _ in range(6)] + [(0.15, _content("OK")), (0, _finish())]
        with patch.object(transport, "IDLE_TIMEOUT", 0.4), patch.object(transport, "FIRST_CONTENT_TIMEOUT", 0.4):
            text, _ = self._call([_sse(steps)])
        self.assertEqual(text, "OK")

    def test_keepalive_lines_do_not_count_as_content(self) -> None:
        steps = [(0, _content('{"1": "甲", '))] + [(0.1, b": keep-alive\n\n") for _ in range(20)]
        with patch.object(transport, "IDLE_TIMEOUT", 0.5):
            started = time.monotonic()
            with self.assertRaises(transport.TextTransportError) as caught:
                self._call([_sse(steps)])
        self.assertLess(time.monotonic() - started, 1.5)
        self.assertEqual(caught.exception.kind, "read_timeout")
        self.assertEqual(caught.exception.partial_text, '{"1": "甲", ')

    def test_stall_mid_answer_is_a_read_timeout_with_the_partial(self) -> None:
        steps = [(0, _content('{"1": "甲", ')), (3, _content('"2": "乙"}')), (0, _finish())]
        with patch.object(transport, "IDLE_TIMEOUT", 0.3):
            with self.assertRaises(transport.TextTransportError) as caught:
                self._call([_sse(steps)])
        self.assertEqual(caught.exception.kind, "read_timeout")
        self.assertEqual(caught.exception.partial_text, '{"1": "甲", ')

    def test_stall_is_a_read_timeout_on_a_coarse_clock(self) -> None:
        # Windows 的时钟约 15.6 毫秒一格，asyncio 会把差这么一点就到点的定时提前触发：等待超时
        # 回到开头时，算出来还差一点没到点。以前会回去接着读已被取消的流，把「卡住」报成
        # 「中途断开」（Windows 完整测试里偶发）。这里让等待提前一点超时来重现。
        class _EarlyTimers:
            """asyncio，但 wait_for 提前超时（Windows 上会提前十几毫秒，这里放大）。"""

            def __getattr__(self, name):
                return getattr(asyncio, name)

            @staticmethod
            async def wait_for(awaitable, timeout):
                return await asyncio.wait_for(awaitable, timeout / 2)

        steps = [(0, _content('{"1": "甲", ')), (3, _content('"2": "乙"}')), (0, _finish())]
        with patch.object(transport, "IDLE_TIMEOUT", 0.3), patch.object(transport, "asyncio", _EarlyTimers()):
            with self.assertRaises(transport.TextTransportError) as caught:
                self._call([_sse(steps)])
        self.assertEqual(caught.exception.kind, "read_timeout")
        self.assertEqual(caught.exception.partial_text, '{"1": "甲", ')

    def test_total_limit_still_applies_while_words_keep_coming(self) -> None:
        steps = [(0.1, _content("x")) for _ in range(40)] + [(0, _finish())]
        with self.assertRaises(transport.TextTransportError) as caught:
            self._call([_sse(steps)], total_seconds=0.6)
        self.assertEqual(caught.exception.kind, "total_timeout")
        self.assertTrue(caught.exception.partial_text.startswith("x"))

    def test_connection_dropped_mid_answer_keeps_the_partial(self) -> None:
        steps = [(0, _content('{"1": "甲", ')), (0, _content('"2": "乙", "3'))]
        with self.assertRaises(transport.TextTransportError) as caught:
            self._call([_sse(steps, error=httpx.RemoteProtocolError("peer closed connection"))])
        self.assertEqual(caught.exception.kind, "incomplete")
        self.assertEqual(caught.exception.partial_text, '{"1": "甲", "2": "乙", "3')

    def test_stop_disconnects_at_once_and_keeps_nothing(self) -> None:
        stop = threading.Event()
        steps = [(0, _content('{"1": "甲", '))] + [(0.1, _content("x")) for _ in range(50)]
        threading.Timer(0.3, stop.set).start()
        started = time.monotonic()
        with self.assertRaises(transport.TextTransportError) as caught:
            self._call([_sse(steps)], should_stop=stop.is_set)
        self.assertLess(time.monotonic() - started, 2)
        self.assertEqual(caught.exception.kind, "cancelled")
        self.assertEqual(caught.exception.partial_text, "")

    def test_responses_stream_idle_timeout_keeps_the_partial(self) -> None:
        def delta(text):
            return _event({"type": "response.output_text.delta", "delta": text})

        steps = [(0, delta('{"1": "甲", ')), (3, delta("x"))]
        with patch.object(transport, "IDLE_TIMEOUT", 0.3):
            with self.assertRaises(transport.TextTransportError) as caught:
                self._call([_sse(steps)], api_mode="responses")
        self.assertEqual(caught.exception.kind, "read_timeout")
        self.assertEqual(caught.exception.partial_text, '{"1": "甲", ')

    def test_responses_stream_still_completes(self) -> None:
        completed = {
            "type": "response.completed",
            "response": {"status": "completed", "output": [
                {"type": "message", "status": "completed", "content": [{"type": "output_text", "text": "OK"}]},
            ], "usage": {"input_tokens": 3, "output_tokens": 1}},
        }
        steps = [(0, _event({"type": "response.output_text.delta", "delta": "OK"})), (0, _event(completed))]
        text, _ = self._call([_sse(steps)], api_mode="responses")
        self.assertEqual(text, "OK")


class SalvageAfterInterruptionTests(unittest.TestCase):
    """中途断了：完整的几条收下，剩下的只补缺的（不连带相邻的）。"""

    def _run(self, kind: str):
        asked: list[list[str]] = []

        def ask(user: str) -> str:
            items = json.loads(user)
            asked.append([item["id"] for item in items])
            if len(asked) == 1:
                raise transport.TextTransportError(
                    "x", kind=kind, partial_text='{"1": "one", "2": "two", "3": "thr',
                )
            return json.dumps({item["id"]: f"again-{item['text']}" for item in items})

        result = numbered_batch.translate_numbered(ask, ["a", "b", "c", "d"])
        return asked, result

    def test_each_interruption_kind_is_salvaged(self) -> None:
        for kind in ("incomplete", "read_timeout", "total_timeout"):
            with self.subTest(kind=kind):
                asked, result = self._run(kind)
                self.assertEqual(asked, [["1", "2", "3", "4"], ["3", "4"]])
                self.assertEqual(result, {0: "one", 1: "two", 2: "again-c", 3: "again-d"})

    def test_interruption_is_not_reported_as_a_format_failure(self) -> None:
        reported = []
        with patch.object(numbered_batch, "report_answer", side_effect=lambda *a, **k: reported.append(("answer", k))), \
                patch.object(numbered_batch, "report_error", side_effect=lambda exc: reported.append(("error", exc.kind))):
            self._run("read_timeout")
        self.assertEqual(reported, [("error", "read_timeout")])

    def test_nothing_complete_raises_the_original_error(self) -> None:
        def ask(user: str) -> str:
            raise transport.TextTransportError("x", kind="read_timeout", partial_text='{"1": "on')

        with self.assertRaises(transport.TextTransportError) as caught:
            numbered_batch.translate_numbered(ask, ["a", "b"])
        self.assertEqual(caught.exception.kind, "read_timeout")

    def test_cancelled_is_never_salvaged(self) -> None:
        def ask(user: str) -> str:
            raise transport.TextTransportError("x", kind="cancelled", partial_text='{"1": "one", "2": "two"}')

        with self.assertRaises(transport.TextTransportError):
            numbered_batch.translate_numbered(ask, ["a", "b"])


if __name__ == "__main__":
    unittest.main()
