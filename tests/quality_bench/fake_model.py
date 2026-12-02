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
import re
import threading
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
        self._send(
            {
                "id": "fake",
                "object": "chat.completion",
                "model": body.get("model") or "fake-model",
                "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": text}}],
                "usage": {"prompt_tokens": len(system + user), "completion_tokens": len(text)},
            }
        )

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
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self._server.server_address[1]}/v1"

    @property
    def calls(self) -> int:
        return self._server.calls  # type: ignore[attr-defined]

    def __enter__(self) -> Self:
        self._thread.start()
        return self

    def __exit__(self, *exc) -> None:
        self._server.shutdown()
        self._server.server_close()
