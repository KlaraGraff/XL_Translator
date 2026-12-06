"""A stand-in model server for checking that the bench runs end to end.

It speaks just enough of the OpenAI chat-completions protocol for the app's
``custom_openai`` connection: a JSON array of strings comes back as an array
of made-up "translations" (digits kept, no source script), anything else gets
an empty JSON object.  It produces no quality numbers; the bench refuses to
store a fake run as a result (see ``runner``).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Self

_WORDS = ("alpha", "bravo", "delta", "echo", "lima", "nova", "orbit", "terra")
_ZH_WORDS = ("甲", "乙", "丙", "丁", "戊", "己", "庚", "辛")


def fake_translation(text: str, target: str) -> str:
    """Deterministic, keeps every number, contains none of the source letters."""
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    words = _ZH_WORDS if target == "zh" else _WORDS
    numbers = re.findall(r"\d+(?:[.,]\d+)?", text)
    head = "".join(words[b % len(words)] for b in digest[:2]) if target == "zh" else " ".join(
        words[b % len(words)] for b in digest[:2]
    )
    return " ".join([head, *numbers]).strip()


def _target_from_system(system: str) -> str:
    if "翻译为中文" in system or "翻译为简体中文" in system or "译为中文" in system:
        return "zh"
    return "xx"


def _answer(system: str, user: str) -> str:
    try:
        payload = json.loads(user)
    except ValueError:
        return "{}"
    if isinstance(payload, list) and payload and all(isinstance(item, dict) and "id" in item for item in payload):
        # 带编号返回（工作包 2b）：回编号到译文的对照。
        target = _target_from_system(system)
        if '"source_lang"' in system:
            return json.dumps(
                {
                    item["id"]: {"translation": fake_translation(item.get("text", ""), target), "source_lang": "und"}
                    for item in payload
                },
                ensure_ascii=False,
            )
        return json.dumps(
            {item["id"]: fake_translation(item.get("text", ""), target) for item in payload}, ensure_ascii=False
        )
    if isinstance(payload, list) and all(isinstance(item, str) for item in payload):
        target = _target_from_system(system)
        if '"source_lang"' in system:
            return json.dumps(
                [{"translation": fake_translation(item, target), "source_lang": "und"} for item in payload],
                ensure_ascii=False,
            )
        return json.dumps([fake_translation(item, target) for item in payload], ensure_ascii=False)
    return "{}"


_CAPTURE_LOCK = threading.Lock()


def _capture(body: dict) -> None:
    """QUALITY_BENCH_CAPTURE=文件：把收到的每个请求体（模型、消息、缓存标识）追加一行，量提示词缓存前缀用。"""
    path = os.environ.get("QUALITY_BENCH_CAPTURE", "").strip()
    if not path:
        return
    row = {key: body.get(key) for key in ("model", "messages", "prompt_cache_key", "instructions", "input")}
    row["at"] = time.time()
    with _CAPTURE_LOCK, open(path, "a", encoding="utf-8") as stream:
        stream.write(json.dumps(row, ensure_ascii=False) + "\n")


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *args) -> None:
        return

    def do_GET(self) -> None:
        self._send({"data": [{"id": "fake-model", "object": "model"}]})

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length) or b"{}")
        if not self.path.endswith("/chat/completions"):
            self.send_response(404)
            self.end_headers()
            return
        messages = body.get("messages") or []
        system = "\n".join(str(m.get("content") or "") for m in messages if m.get("role") == "system")
        user = "\n".join(str(m.get("content") or "") for m in messages if m.get("role") == "user")
        text = _answer(system, user)
        self.server.calls += 1  # type: ignore[attr-defined]
        _capture(body)
        if body.get("stream"):
            self._send_stream(body, system, user, text)
            return
        self._send(
            {
                "id": "fake",
                "object": "chat.completion",
                "model": body.get("model") or "fake-model",
                "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": text}}],
                "usage": {"prompt_tokens": len(system + user), "completion_tokens": len(text)},
            }
        )

    def _send_stream(self, body: dict, system: str, user: str, text: str) -> None:
        """流式回答（工作包 3c）：正文切成几个字一段；字节再切成小片写出，分片会切在一个字中间。

        不写 ``[DONE]``、不写长度，以连接关闭作为结束（不少中转站就是这样）。
        """
        self.server.streams += 1  # type: ignore[attr-defined]
        model = body.get("model") or "fake-model"
        events = [{"choices": [{"index": 0, "delta": {"role": "assistant"}, "finish_reason": None}]}]
        events += [
            {"choices": [{"index": 0, "delta": {"content": text[i:i + 5]}, "finish_reason": None}]}
            for i in range(0, len(text), 5)
        ]
        events.append({"choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]})
        if (body.get("stream_options") or {}).get("include_usage"):
            events.append({"choices": [], "usage": {"prompt_tokens": len(system + user), "completion_tokens": len(text)}})
        data = b"".join(
            b"data: " + json.dumps({"id": "fake", "object": "chat.completion.chunk", "model": model, **event},
                                   ensure_ascii=False).encode("utf-8") + b"\n\n"
            for event in events
        )
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for i in range(0, len(data), 7):
            self.wfile.write(data[i:i + 7])
            self.wfile.flush()

    def _send(self, payload: dict) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class FakeModelServer:
    """``with FakeModelServer() as server: server.base_url``"""

    def __init__(self) -> None:
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._server.calls = 0  # type: ignore[attr-defined]
        self._server.streams = 0  # type: ignore[attr-defined]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self._server.server_address[1]}/v1"

    @property
    def port(self) -> int:
        return self._server.server_address[1]

    @property
    def streams(self) -> int:
        """其中流式回答了几次。"""
        return self._server.streams  # type: ignore[attr-defined]

    @property
    def calls(self) -> int:
        return self._server.calls  # type: ignore[attr-defined]

    def __enter__(self) -> Self:
        self._thread.start()
        return self

    def __exit__(self, *exc) -> None:
        self._server.shutdown()
        self._server.server_close()
