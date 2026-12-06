"""翻译请求的采样温度（细则 Q6，实验 E5，core.sampling）。"""

from __future__ import annotations

import json

import httpx
import pytest

from core.internal_switches import SAMPLING_TEMPERATURE, env_name
from core.sampling import DEFAULT_TEMPERATURE, TEMPERATURE_ENV, translation_temperature
from core.text_transport import TEMPERATURE_KEY, Route, _payload, classify_http_error
from engines.openai_engine import OpenAIEngine


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.delenv(TEMPERATURE_ENV, raising=False)
    monkeypatch.delenv(env_name(SAMPLING_TEMPERATURE), raising=False)


def test_off_by_default_switch_gives_the_default_env_overrides(monkeypatch):
    assert translation_temperature() is None
    monkeypatch.setenv(env_name(SAMPLING_TEMPERATURE), "1")
    assert translation_temperature() == DEFAULT_TEMPERATURE
    monkeypatch.setenv(TEMPERATURE_ENV, "0")
    assert translation_temperature() == 0.0
    monkeypatch.setenv(TEMPERATURE_ENV, "abc")  # 写错了就按开关
    assert translation_temperature() == DEFAULT_TEMPERATURE


def test_both_routes_send_temperature_and_drop_it_once_refused():
    chat = _payload(Route("chat", "https://x/v1/chat/completions"), "m", "S", "U", {TEMPERATURE_KEY: 0.2})
    assert chat["temperature"] == 0.2 and TEMPERATURE_KEY not in chat
    responses = _payload(Route("responses", "https://x/v1/responses"), "m", "S", "U", {TEMPERATURE_KEY: 0})
    assert responses["temperature"] == 0
    dropped = _payload(
        Route("chat", "https://x/v1/chat/completions", frozenset({"temperature"})), "m", "S", "U", {TEMPERATURE_KEY: 0.2}
    )
    assert "temperature" not in dropped
    request = httpx.Request("POST", "https://x/v1/chat/completions")
    for body in (
        '{"error": {"message": "Unsupported value: temperature does not support 0.2", "param": "temperature"}}',
        '{"error": {"message": "temperature must be 1 for this model"}}',
    ):
        rejected = httpx.Response(400, text=body, request=request)
        assert classify_http_error(httpx.HTTPStatusError("x", request=request, response=rejected)) == (
            "parameter", "temperature",
        )


def test_only_the_translation_role_sends_it(monkeypatch):
    seen: list[dict] = []

    def fake_request_text(**kwargs):
        seen.append(dict(kwargs.get("chat_extra") or {}))
        if not kwargs["user"].startswith("["):
            return "ok", None
        items = json.loads(kwargs["user"])
        return json.dumps({i["id"]: f"T{i['text']}" for i in items}), None

    monkeypatch.setattr("engines.openai_engine.request_text", fake_request_text)
    monkeypatch.setenv(TEMPERATURE_ENV, "0.2")
    OpenAIEngine(api_key="k", model="m", base_url="https://x/v1").translate_batch(["甲"], "en", "S")
    OpenAIEngine(api_key="k", model="m", base_url="https://x/v1", model_role="cleaner").chat("S", "U")
    assert [extra.get(TEMPERATURE_KEY) for extra in seen] == [0.2, None]
