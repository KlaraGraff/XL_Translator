"""限流重试按「已经等了多久」算，和 120 秒宽限对齐（整体审查 12-05 第 7 条）。

以前每批最多重试 8 轮（间隔 0.5–8 秒），约 40 秒就用完，比 120 秒宽限先到：中转站
持续限流一分钟，任务就整个失败。模型地址是本机时（不建调度器）遇到 429 直接放弃。

这里用假时钟：等待只拨表，不真睡，几百「秒」的限流一瞬间跑完。
"""

from __future__ import annotations

import threading
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

import pytest

import core.api_concurrency_control as concurrency_control
import core.engine_dispatcher as dispatcher
import core.word_batching as word_batching
from core.api_concurrency_control import (
    LIMIT_RETRY_BATCH_WINDOW_SECONDS,
    MINIMUM_CAPACITY_GRACE_SECONDS,
    ApiKeyTemporarilyUnavailableError,
)
from core.api_scheduler import WeightedApiScheduler
from engines.base_engine import TranslationEngine
from settings import WordBatchSettings


class _FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0
        self.lock = threading.Lock()

    def monotonic(self) -> float:
        with self.lock:
            return self.now

    def sleep(self, seconds: float) -> None:
        with self.lock:
            self.now += max(0.0, float(seconds))

    def advance(self, seconds: float) -> None:
        self.sleep(seconds)


@pytest.fixture
def clock():
    fake = _FakeClock()
    fake_time = SimpleNamespace(monotonic=fake.monotonic, sleep=fake.sleep, time=fake.monotonic)
    with ExitStack() as stack:
        for module in (concurrency_control, dispatcher, word_batching):
            stack.enter_context(patch.object(module, "time", fake_time))
        yield fake


class _Http429(RuntimeError):
    """中转站的 429：正文只有中文（见 PR #454），状态码在异常上。"""

    status_code = 429


class _LimitedFor(TranslationEngine):
    """前 ``seconds`` 秒（假时钟）一律回 429，之后正常翻译。每个请求本身花 1 秒。"""

    def __init__(self, clock: _FakeClock, seconds: float, name: str = "openai/relay") -> None:
        self.clock = clock
        self.until = clock.monotonic() + seconds
        self.name = name
        self.calls = 0

    @property
    def engine_name(self) -> str:
        return self.name

    def translate_batch(self, texts, target_lang, system_prompt, source_lang="zh"):
        self.calls += 1
        self.clock.advance(1.0)
        if self.clock.monotonic() < self.until:
            raise _Http429("HTTP 429: 当前分组上游负载已饱和，请稍后再试")
        return {text: "译" + text for text in texts}


TEXTS = [f"第 {index} 段" for index in range(6)]


@pytest.mark.parametrize("engine_name", ["openai/relay", "local_openai/relay"])
def test_a_ninety_second_limit_is_waited_out(clock, engine_name):
    """中转站限流 90 秒后恢复：任务完成，一条都不丢。本机地址（local_openai）同样。"""
    engine = _LimitedFor(clock, 90, engine_name)
    stats = dispatcher.TranslationBatchRunStats()
    result = dispatcher.translate_texts(TEXTS, engine, "en", "sp", 20, 1, stats=stats)
    assert result == {text: "译" + text for text in TEXTS}
    assert clock.monotonic() - 1000.0 >= 90


def test_a_limit_starting_at_full_speed_is_waited_out(clock):
    """从设置速度（并发 30）一档档降到最低：以前 8 轮刚好在降档里用完（30→21→…→1），
    约 40 秒就放弃。现在降到底以后照样有 120 秒宽限。"""
    engine = _LimitedFor(clock, 90)
    texts = [f"第 {index} 段" for index in range(60)]
    result = dispatcher.translate_texts(texts, engine, "en", "sp", 2, 30)
    assert result == {text: "译" + text for text in texts}


@pytest.mark.parametrize("engine_name", ["openai/relay", "local_openai/relay"])
def test_a_limit_that_never_ends_fails_after_about_two_minutes(clock, engine_name):
    engine = _LimitedFor(clock, 10**9, engine_name)
    start = clock.monotonic()
    with pytest.raises(ApiKeyTemporarilyUnavailableError) as raised:
        dispatcher.translate_texts(TEXTS, engine, "en", "sp", 20, 1)
    waited = clock.monotonic() - start
    assert MINIMUM_CAPACITY_GRACE_SECONDS <= waited <= LIMIT_RETRY_BATCH_WINDOW_SECONDS + 40
    message = str(raised.value)
    assert "秒内仍未恢复" in message
    assert "放慢并重试" not in message


def test_a_batch_whose_grace_keeps_being_refreshed_still_stops(clock):
    """调度器的宽限被别处的进展反复刷新时，这一批按自己等了多久兜底，不会无限转。"""
    engine = _LimitedFor(clock, 10**9)
    scheduler = WeightedApiScheduler(4)
    real_handle = concurrency_control.handle_api_concurrency_limit

    def refreshed(*args, **kwargs):
        concurrency_control.reset_minimum_capacity_watch(kwargs["scheduler"])
        return real_handle(*args, **kwargs)

    start = clock.monotonic()
    with patch.object(dispatcher, "handle_api_concurrency_limit", refreshed), pytest.raises(
        ApiKeyTemporarilyUnavailableError
    ):
        dispatcher.translate_texts(TEXTS, engine, "en", "sp", 20, 4, api_scheduler=scheduler)
    waited = clock.monotonic() - start
    assert LIMIT_RETRY_BATCH_WINDOW_SECONDS <= waited <= LIMIT_RETRY_BATCH_WINDOW_SECONDS + 40


def test_word_on_a_local_address_waits_out_a_limit_too(clock):
    """Word 本机地址（没有任务调度器）遇到 429 也按同一套宽限等，不再拆批放弃。"""
    engine = _LimitedFor(clock, 90, "local_openai/relay")
    stats = word_batching.WordBatchRunStats()
    result = word_batching.translate_word_texts(
        TEXTS, engine, "en", "sp", WordBatchSettings(max_paragraphs_per_batch=8), 1,
        source_lang="zh", stats=stats,
    )
    assert result == {text: "译" + text for text in TEXTS}
    assert stats.retry_count == 0  # 没有拆批


def test_word_on_a_local_address_fails_with_an_honest_message(clock):
    engine = _LimitedFor(clock, 10**9, "local_openai/relay")
    start = clock.monotonic()
    with pytest.raises(ApiKeyTemporarilyUnavailableError) as raised:
        word_batching.translate_word_texts(
            TEXTS, engine, "en", "sp", WordBatchSettings(max_paragraphs_per_batch=8), 1,
            source_lang="zh",
        )
    assert MINIMUM_CAPACITY_GRACE_SECONDS <= clock.monotonic() - start <= LIMIT_RETRY_BATCH_WINDOW_SECONDS + 40
    assert "秒内仍未恢复" in str(raised.value)
