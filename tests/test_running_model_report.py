"""A mid-run connection switch reaches the task, so the top-bar pill can show it.

The top-bar model pill sums up the models running tasks really use
(ui/src/running-models.ts).  The frozen ``model_snapshot`` says where a role
started; when the failover engine moves it to a backup connection, the task
has to learn that too (core/connection_switch_report.py), or the pill keeps
showing the connection that already failed.
"""

from __future__ import annotations

import json
import threading
import time
from unittest.mock import patch

from api.task_manager import ApiTask, TranslationTaskManager
from core.connection_switch_report import connection_switch_reporting, current_switch_reporter
from core.engine_dispatcher import build_role_engine
from core.model_roles import ROLE_TRANSLATION, add_role_connection
from core.runner_base import BaseTaskRunner
from core.task_history import TaskHistoryStore
from core.task_runner_messages import ConnectionSwitchMsg, StoppedMsg
from settings import AppSettings
from tests.app_data_isolation import IsolatedAppDataTestCase
from tests.test_failover_engine import _HttpError, _IsolatedKeyStore, _StubEngine


def _settings_with_backup() -> tuple[AppSettings, list[str]]:
    settings = AppSettings()
    settings.engine.cloud_model = "gpt-6-luna"
    add_role_connection(
        settings,
        ROLE_TRANSLATION,
        label="apiclub",
        provider="custom_openai",
        model="deepseek-v4",
        base_url="https://vendor-b.example/v1",
    )
    return settings, [conn.id for conn in settings.engine.connections]


def _fake_build_engine(role_settings):
    # The primary's key is rejected; the backup answers.
    if role_settings.engine.cloud_base_url == "https://vendor-b.example/v1":
        return _StubEngine("B")
    return _StubEngine("A", _HttpError(401))


class _SwitchingRunner(BaseTaskRunner):
    """The smallest real runner: builds a role engine and translates on a pool thread."""

    def __init__(self, settings: AppSettings, chain: list[str]) -> None:
        self._init_runner_shell()
        self._key_overrides = {}
        self._settings = settings
        self._chain = chain
        self.result: dict[str, str] = {}

    def _run(self) -> None:
        engine = build_role_engine(self._settings, ROLE_TRANSLATION, connection_ids=self._chain)
        # Batches run on worker threads; the switch fires there, not on the task thread.
        worker = threading.Thread(
            target=lambda: self.result.update(engine.translate_batch(["hello"], "en", "p", source_lang="zh"))
        )
        worker.start()
        worker.join(timeout=10)


def _drain(runner: BaseTaskRunner) -> list[object]:
    deadline = time.time() + 10
    messages: list[object] = []
    while runner.needs_poll() and time.time() < deadline:
        message = runner.get_message(timeout=0.05)
        if message is not None:
            messages.append(message)
    return messages


class RunnerReportsSwitchTests(_IsolatedKeyStore):
    def test_switch_on_a_worker_thread_reaches_the_runner_queue(self) -> None:
        settings, chain = _settings_with_backup()
        runner = _SwitchingRunner(settings, chain)
        with patch("core.engine_dispatcher.build_engine", side_effect=_fake_build_engine):
            runner.start()
            messages = _drain(runner)

        self.assertEqual(runner.result, {"hello": "B:hello"})
        switches = [m for m in messages if isinstance(m, ConnectionSwitchMsg)]
        self.assertEqual(len(switches), 1)
        self.assertEqual(switches[0].role, ROLE_TRANSLATION)
        self.assertEqual(switches[0].connection_id, chain[1])
        self.assertEqual(switches[0].connection_label, "apiclub")
        # The backup carries its own model; the pill must show that one, not the primary's.
        self.assertEqual(switches[0].model, "deepseek-v4")

    def test_an_explicit_on_switch_still_runs_alongside_the_report(self) -> None:
        settings, chain = _settings_with_backup()
        seen: list[tuple[str, str]] = []
        reported: list[tuple[str, str, str, str]] = []
        with patch("core.engine_dispatcher.build_engine", side_effect=_fake_build_engine):
            with connection_switch_reporting(lambda *args: reported.append(args)):
                engine = build_role_engine(
                    settings,
                    ROLE_TRANSLATION,
                    connection_ids=chain,
                    on_switch=lambda previous, current, *_: seen.append((previous.id, current.id)),
                )
            self.assertIsNone(current_switch_reporter())
            self.assertEqual(engine.translate_batch(["x"], "en", "p"), {"x": "B:x"})
        self.assertEqual(seen, [(chain[0], chain[1])])
        self.assertEqual(reported, [(ROLE_TRANSLATION, chain[1], "apiclub", "deepseek-v4")])

    def test_no_reporter_outside_a_task_changes_nothing(self) -> None:
        settings, chain = _settings_with_backup()
        with patch("core.engine_dispatcher.build_engine", side_effect=_fake_build_engine):
            engine = build_role_engine(settings, ROLE_TRANSLATION, connection_ids=chain)
            self.assertEqual(engine.translate_batch(["x"], "en", "p"), {"x": "B:x"})


class _Lease:
    def release(self) -> None:
        pass


class _Runner:
    def stop(self) -> None:
        pass


class TaskManagerKeepsLiveConnectionTests(IsolatedAppDataTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.manager = TranslationTaskManager(
            history_store=TaskHistoryStore(self.app_data_dir / "history.json")
        )
        self.task = ApiTask(
            task_id="live-connection-test",
            surface="excel",
            source_path=str(self.app_data_dir),
            source_label="1 file",
            runner=_Runner(),
            lease=_Lease(),
            created_at=time.time(),
            model_snapshot={
                "translation": {
                    "model": "gpt-6-luna",
                    "pool_connection_id": "conn-main",
                    "pool_connection_label": "主连接",
                }
            },
        )
        self.manager._tasks[self.task.task_id] = self.task

    def test_switch_is_kept_on_the_task_and_streamed(self) -> None:
        self.manager._handle_message(
            self.task,
            ConnectionSwitchMsg(
                role="translation", connection_id="conn-b", connection_label="apiclub", model="deepseek-v4"
            ),
        )
        status = self.manager.task_status(self.task.task_id)
        self.assertEqual(
            status["live_connections"],
            {"translation": {"connection_id": "conn-b", "connection_label": "apiclub", "model": "deepseek-v4"}},
        )
        # The frozen snapshot is what the task started with and stays untouched.
        self.assertEqual(status["model_snapshot"]["translation"]["pool_connection_id"], "conn-main")
        event = self.task.events[-1]
        self.assertEqual(event["type"], "connection_switch")
        self.assertEqual(event["data"]["role"], "translation")
        self.assertEqual(event["data"]["connection_id"], "conn-b")
        json.dumps(status)

    def test_a_late_switch_after_the_end_is_ignored(self) -> None:
        self.manager._handle_message(self.task, StoppedMsg(message="Stopped"))
        events = len(self.task.events)
        self.manager._handle_message(
            self.task, ConnectionSwitchMsg(role="translation", connection_id="conn-b")
        )
        self.assertEqual(self.task.live_connections, {})
        self.assertEqual(len(self.task.events), events)


