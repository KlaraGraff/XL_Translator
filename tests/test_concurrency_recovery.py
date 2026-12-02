"""Concurrency climbs back after upstream rate limiting (design doc §3.1, work package 1.1)."""

from __future__ import annotations

import pytest

import core.adaptive_concurrency as ac
from core.adaptive_concurrency import (
    AdaptiveConcurrency,
    forget_stable_levels,
    raised_capacity,
    reduced_capacity,
)
from core.api_concurrency_control import wait_for_upstream_retry_after
from core.api_scheduler import (
    API_CONCURRENCY_ACTION_REDUCED,
    API_CONCURRENCY_ACTION_RETRY_CURRENT,
    WeightedApiScheduler,
)
from core.internal_switches import CONCURRENCY_RECOVERY, env_name
from core.task_resources import FairApiGroupScheduler, TaskResourceRegistry

CONNECTION = ("openai", "relay.example", "key-a")


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> FakeClock:
    fake = FakeClock()
    monkeypatch.setattr(ac, "_now", fake)
    monkeypatch.delenv(env_name(CONCURRENCY_RECOVERY), raising=False)
    forget_stable_levels()
    yield fake
    forget_stable_levels()


def _succeed(scheduler, count: int, weight: int = 1) -> None:
    for _ in range(count):
        with scheduler.slot(weight):
            pass


# -- step sizes ---------------------------------------------------------------


def test_steps_down_by_seven_tenths_to_a_floor_of_one() -> None:
    assert reduced_capacity(12) == 8  # used to jump 12 → 6 in the review run
    assert reduced_capacity(30) == 21
    assert reduced_capacity(3) == 2
    assert reduced_capacity(2) == 1
    assert reduced_capacity(1) == 1


def test_steps_up_by_a_quarter_and_at_least_one_never_above_the_setting() -> None:
    assert raised_capacity(8, 30) == 10
    assert raised_capacity(2, 30) == 3
    assert raised_capacity(1, 30) == 2
    assert raised_capacity(28, 30) == 30
    assert raised_capacity(30, 30) == 30


# -- the policy on its own -----------------------------------------------------


def test_climbs_only_after_a_quiet_stretch_and_enough_finished_requests(clock: FakeClock) -> None:
    assert ac.RECOVERY_QUIET_SECONDS == 15
    policy = AdaptiveConcurrency(30)
    policy.note_limit_signal()
    assert policy.reduce(30) == 21

    clock.advance(14)
    for _ in range(60):
        assert policy.record_success(1, 21) is None  # quiet long enough? not yet

    clock.advance(2)
    assert policy.record_success(1, 21) == 26  # 61 ≥ 2 × 21 finished, 16 s quiet


def test_not_enough_finished_requests_means_no_climb(clock: FakeClock) -> None:
    policy = AdaptiveConcurrency(30)
    policy.reduce(30)
    clock.advance(120)
    for _ in range(2 * 21 - 1):
        assert policy.record_success(1, 21) is None
    assert policy.record_success(1, 21) == 26


def test_any_limit_signal_restarts_the_quiet_clock(clock: FakeClock) -> None:
    policy = AdaptiveConcurrency(30)
    policy.reduce(30)
    clock.advance(12)
    policy.note_limit_signal()  # e.g. a stale request from before the step down
    clock.advance(12)
    for _ in range(100):
        assert policy.record_success(1, 21) is None
    clock.advance(4)
    assert policy.record_success(1, 21) == 26


def _climb(policy: AdaptiveConcurrency, clock: FakeClock, capacity: int) -> int:
    clock.advance(policy.recovery_wait + 1)
    raised = None
    for _ in range(2 * capacity):
        raised = policy.record_success(1, capacity) or raised
    assert raised is not None
    return raised


def test_a_limit_soon_after_a_climb_goes_back_and_doubles_the_wait(clock: FakeClock) -> None:
    policy = AdaptiveConcurrency(30)
    policy.reduce(30)  # 21
    assert _climb(policy, clock, 21) == 26

    clock.advance(10)  # still on probation
    assert policy.reduce(26) == 21  # back to the level that held, not 26 × 0.7
    assert policy.recovery_wait == 30

    clock.advance(29)
    for _ in range(100):
        assert policy.record_success(1, 21) is None
    clock.advance(2)
    assert policy.record_success(1, 21) == 26

    clock.advance(5)
    assert policy.reduce(26) == 21
    assert policy.recovery_wait == 60


def test_a_limit_during_probation_falls_back_one_step_only(clock: FakeClock) -> None:
    policy = AdaptiveConcurrency(30)
    policy.reduce(30)  # 21
    assert _climb(policy, clock, 21) == 26  # +16 s, on probation
    assert _climb(policy, clock, 26) == 30  # +16 s, probation restarts
    assert policy.stable_level == 26
    clock.advance(5)
    assert policy.reduce(30) == 26
    assert policy.recovery_wait == 30


def test_the_wait_never_grows_past_ten_minutes(clock: FakeClock) -> None:
    policy = AdaptiveConcurrency(30)
    policy.reduce(30)
    for _ in range(10):
        assert _climb(policy, clock, 21) == 26
        clock.advance(1)
        assert policy.reduce(26) == 21
    assert policy.recovery_wait == 600


def test_a_limit_after_probation_is_an_ordinary_step_down(clock: FakeClock) -> None:
    policy = AdaptiveConcurrency(30)
    policy.reduce(30)  # 21
    assert _climb(policy, clock, 21) == 26
    clock.advance(31)
    policy.record_success(1, 26)  # probation passed: 26 is the stable level
    assert policy.stable_level == 26
    assert policy.reduce(26) == 18
    assert policy.recovery_wait == 15


# -- WeightedApiScheduler -------------------------------------------------------


def test_weighted_scheduler_recovers_to_the_setting_after_a_short_limit(clock: FakeClock) -> None:
    scheduler = WeightedApiScheduler(30)
    while scheduler.capacity > 9:
        lease = scheduler.acquire_lease(1)
        scheduler.release(lease)
        decision = scheduler.register_concurrency_limit_hit(lease.generation)
        assert decision.action == API_CONCURRENCY_ACTION_REDUCED
    assert scheduler.capacity == 9  # 30 → 21 → 14 → 9
    levels = [scheduler.capacity]
    for _ in range(20):
        clock.advance(31)
        _succeed(scheduler, 2 * scheduler.capacity)
        levels.append(scheduler.capacity)
        if scheduler.capacity == 30:
            break
    assert scheduler.capacity == 30
    assert levels == sorted(levels)
    assert scheduler.snapshot().capacity == 30


def test_a_request_that_raised_does_not_count_as_finished(clock: FakeClock) -> None:
    scheduler = WeightedApiScheduler(10)
    scheduler.register_concurrency_limit_hit(None)  # 7
    clock.advance(60)
    for _ in range(50):
        with pytest.raises(RuntimeError):
            with scheduler.slot(1):
                raise RuntimeError("timeout")
    assert scheduler.capacity == 7
    _succeed(scheduler, 14)
    assert scheduler.capacity == 8


def test_heavier_requests_count_by_weight(clock: FakeClock) -> None:
    scheduler = WeightedApiScheduler(10)
    scheduler.register_concurrency_limit_hit(None)  # 7
    clock.advance(31)
    _succeed(scheduler, 3, weight=5)  # 15 ≥ 14
    assert scheduler.capacity == 8


def test_stale_generation_hits_only_retry_and_do_not_step_down_twice(clock: FakeClock) -> None:
    scheduler = WeightedApiScheduler(10)
    lease = scheduler.acquire_lease(1)
    first = scheduler.register_concurrency_limit_hit(lease.generation)
    second = scheduler.register_concurrency_limit_hit(lease.generation)
    scheduler.release(lease)
    assert first.action == API_CONCURRENCY_ACTION_REDUCED
    assert second.action == API_CONCURRENCY_ACTION_RETRY_CURRENT
    assert scheduler.capacity == 7


def test_lowering_the_setting_applies_at_once_and_caps_the_climb(clock: FakeClock) -> None:
    scheduler = WeightedApiScheduler(30)
    scheduler.register_concurrency_limit_hit(None)  # 21
    scheduler.set_capacity(12)
    assert scheduler.capacity == 12
    for _ in range(5):
        clock.advance(31)
        _succeed(scheduler, 40)
    assert scheduler.capacity == 12


def test_switch_off_keeps_the_old_step_down_only_behaviour(
    clock: FakeClock, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(env_name(CONCURRENCY_RECOVERY), "0")
    scheduler = WeightedApiScheduler(10)
    assert scheduler.register_concurrency_limit_hit(None).current_capacity == 8
    assert scheduler.minimum_capacity == 2
    clock.advance(3600)
    _succeed(scheduler, 500)
    assert scheduler.capacity == 8

    group = FairApiGroupScheduler(CONNECTION)
    group.add_task("t", 10)
    assert group.register_concurrency_limit_hit(None).current_capacity == 8
    group.remove_task("t")
    fresh = FairApiGroupScheduler(CONNECTION)
    fresh.add_task("t2", 10)
    assert fresh.capacity == 10


# -- per-connection group scheduler ---------------------------------------------


def _reserve(registry: TaskResourceRegistry, owner: str, task_type: str, capacity: int, resource=CONNECTION):
    attempt = registry.reserve_task(
        owner_key=owner,
        owner_label=owner,
        task_type=task_type,
        group_capacities={resource: capacity},
    )
    assert attempt.lease is not None
    scheduler = attempt.lease.scheduler_for(resource)
    assert scheduler is not None
    return attempt.lease, scheduler


def test_group_scheduler_climbs_back(clock: FakeClock) -> None:
    registry = TaskResourceRegistry()
    lease, scheduler = _reserve(registry, "excel-1", "excel", 30)
    scheduler.register_concurrency_limit_hit(None)
    assert scheduler.capacity == 21
    clock.advance(31)
    _succeed(scheduler, 42)
    assert scheduler.capacity == 26
    lease.release()


def test_two_tasks_on_one_connection_share_one_level(clock: FakeClock) -> None:
    registry = TaskResourceRegistry()
    lease_a, excel = _reserve(registry, "excel-1", "excel", 30)
    excel.register_concurrency_limit_hit(None)  # 21
    lease_b, word = _reserve(registry, "word-1", "word", 20)
    # Joining keeps the connection's level instead of resetting to 30.
    assert excel.capacity == word.capacity == 21
    clock.advance(31)
    _succeed(word, 42)
    assert excel.capacity == 26
    lease_a.release()
    # Ceiling follows the remaining task's value.
    assert word.capacity == 20
    lease_b.release()


def test_each_connection_has_its_own_level(clock: FakeClock) -> None:
    other = ("openai", "relay.example", "key-b")
    registry = TaskResourceRegistry()
    attempt = registry.reserve_task(
        owner_key="excel-1",
        owner_label="excel-1",
        task_type="excel",
        group_capacities={CONNECTION: 30, other: 30},
    )
    assert attempt.lease is not None
    first = attempt.lease.scheduler_for(CONNECTION)
    second = attempt.lease.scheduler_for(other)
    first.register_concurrency_limit_hit(None)
    assert (first.capacity, second.capacity) == (21, 30)
    attempt.lease.release()


def test_next_task_on_the_connection_starts_from_the_remembered_level(clock: FakeClock) -> None:
    registry = TaskResourceRegistry()
    lease, scheduler = _reserve(registry, "excel-1", "excel", 30)
    scheduler.register_concurrency_limit_hit(None)
    scheduler.register_concurrency_limit_hit(None)  # 14
    lease.release()

    clock.advance(300)
    lease, scheduler = _reserve(registry, "word-1", "word", 30)
    assert scheduler.capacity == 14
    lease.release()

    # A different connection is not affected.
    lease, scheduler = _reserve(registry, "word-2", "word", 30, resource=("other",))
    assert scheduler.capacity == 30
    lease.release()


def test_the_memory_expires_after_ten_minutes(clock: FakeClock) -> None:
    registry = TaskResourceRegistry()
    lease, scheduler = _reserve(registry, "excel-1", "excel", 30)
    scheduler.register_concurrency_limit_hit(None)
    lease.release()
    clock.advance(601)
    lease, scheduler = _reserve(registry, "word-1", "word", 30)
    assert scheduler.capacity == 30
    lease.release()


def test_a_task_that_recovered_fully_leaves_nothing_behind(clock: FakeClock) -> None:
    registry = TaskResourceRegistry()
    lease, scheduler = _reserve(registry, "excel-1", "excel", 10)
    scheduler.register_concurrency_limit_hit(None)  # 7
    for _ in range(6):
        clock.advance(31)
        _succeed(scheduler, 2 * scheduler.capacity)
    assert scheduler.capacity == 10
    lease.release()
    lease, scheduler = _reserve(registry, "word-1", "word", 10)
    assert scheduler.capacity == 10
    lease.release()


def test_remembered_level_never_exceeds_the_new_tasks_setting(clock: FakeClock) -> None:
    registry = TaskResourceRegistry()
    lease, scheduler = _reserve(registry, "excel-1", "excel", 30)
    scheduler.register_concurrency_limit_hit(None)  # 21
    lease.release()
    lease, scheduler = _reserve(registry, "word-1", "word", 8)
    assert scheduler.capacity == 8
    lease.release()


def test_a_recalled_level_on_probation_is_not_remembered_as_stable(clock: FakeClock) -> None:
    registry = TaskResourceRegistry()
    lease, scheduler = _reserve(registry, "excel-1", "excel", 30)
    scheduler.register_concurrency_limit_hit(None)  # 21
    clock.advance(16)
    _succeed(scheduler, 42)  # 26, on probation
    lease.release()
    lease, scheduler = _reserve(registry, "word-1", "word", 30)
    assert scheduler.capacity == 21
    lease.release()


# -- Retry-After on the Word step-down path -----------------------------------


class _Response:
    status_code = 429
    headers = {"Retry-After": "0.3"}


class _LimitError(RuntimeError):
    response = _Response()


def test_waits_the_retry_after_upstream_sent(monkeypatch: pytest.MonkeyPatch) -> None:
    slept: list[float] = []
    monkeypatch.setattr(
        "core.api_concurrency_control._interruptible_sleep",
        lambda delay, should_stop: slept.append(delay),
    )
    assert wait_for_upstream_retry_after(_LimitError("too many requests")) == pytest.approx(0.3)
    assert slept == [pytest.approx(0.3)]
    assert wait_for_upstream_retry_after(RuntimeError("too many requests")) == 0.0
    assert len(slept) == 1
