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
        self._local = threading.local()

    def monotonic(self) -> float:
        with self.lock:
            self._mark()
            return self.now

    def sleep(self, seconds: float) -> None:
        # 多个线程同时等：时钟拨到最晚醒来的那个，而不是把各自的等待加起来
        # （否则并发 30 时假时间跑得比真的快 30 倍）。
        with self.lock:
            self.now = max(self.now, self._started() + max(0.0, float(seconds)))
            self._mark()

    def _started(self) -> float:
        return getattr(self._local, "at", self.now)

    def _mark(self) -> None:
        self._local.at = self.now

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


def test_one_batch_limited_while_others_get_through_keeps_its_source(clock):
    """别的批次在过、只有这一批一直被限流：调度器的宽限不断被别处刷新，这一批按自己等了
    多久兜底，等满就保留原文、任务接着走，不会无限转，也不拖垮整个任务。"""
    engine = _LimitedFor(clock, 10**9)
    real_handle = concurrency_control.handle_api_concurrency_limit

    def refreshed(*args, **kwargs):
        concurrency_control.reset_minimum_capacity_watch(kwargs["scheduler"])
        return real_handle(*args, **kwargs)

    stats = dispatcher.TranslationBatchRunStats()
    start = clock.monotonic()
    with patch.object(dispatcher, "handle_api_concurrency_limit", refreshed):
        result = dispatcher.translate_texts(
            TEXTS, engine, "en", "sp", 20, 4, api_scheduler=WeightedApiScheduler(4), stats=stats
        )
    waited = clock.monotonic() - start
    assert LIMIT_RETRY_BATCH_WINDOW_SECONDS <= waited <= LIMIT_RETRY_BATCH_WINDOW_SECONDS + 40
    assert result == {text: text for text in TEXTS}


class _LimitedNowAndThen(TranslationEngine):
    """每隔约 60 秒（假时钟）回一次 429，其余请求都成功。"""

    def __init__(self, clock: _FakeClock, name: str = "local_openai/relay") -> None:
        self.clock = clock
        self.name = name
        self.next_limit = clock.monotonic()

    @property
    def engine_name(self) -> str:
        return self.name

    def translate_batch(self, texts, target_lang, system_prompt, source_lang="zh"):
        self.clock.advance(10.0)
        if self.clock.monotonic() >= self.next_limit:
            self.next_limit = self.clock.monotonic() + 60
            raise _Http429("HTTP 429: too many requests")
        return {text: "译" + text for text in texts}


@pytest.mark.parametrize("engine_name", ["openai/relay", "local_openai/relay"])
def test_an_occasional_limit_between_successes_never_ends_the_task(clock, engine_name):
    """最低速度下中间有请求成功，120 秒宽限就从下一次限流重新算；以前不清零，
    每分钟一次 429、其余都成功，两分钟后整个任务照样失败。"""
    engine = _LimitedNowAndThen(clock, engine_name)
    texts = [f"第 {index} 段" for index in range(40)]
    result = dispatcher.translate_texts(texts, engine, "en", "sp", 1, 1)
    assert result == {text: "译" + text for text in texts}
    assert clock.monotonic() - 1000.0 > 300  # 跑了好几分钟、被限流好几次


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
