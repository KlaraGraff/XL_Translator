"""启动三个时间点（细则 2.3）：应用启动、引擎就绪、首屏出现，只写进日志。"""

from __future__ import annotations

import unittest

from fastapi.testclient import TestClient
from loguru import logger

from core import startup_timing


class StartupTimingTests(unittest.TestCase):
    def setUp(self) -> None:
        startup_timing._reset_for_tests()
        self.lines: list[str] = []
        self._sink = logger.add(lambda message: self.lines.append(str(message.record["message"])), level="INFO")

    def tearDown(self) -> None:
        logger.remove(self._sink)
        startup_timing._reset_for_tests()

    def test_three_points_become_one_log_line_once(self) -> None:
        startup_timing._APP_STARTED_AT = 100.0
        startup_timing._ENGINE_STARTED_AT = 100.8
        startup_timing.mark_engine_ready(now=102.1)
        summary = startup_timing.mark_first_screen(now=103.4)
        self.assertEqual(summary["engine_ready"], 2.1)
        self.assertEqual(summary["first_screen"], 3.4)
        self.assertEqual(summary["engine_own"], 1.3)
        startup_lines = [line for line in self.lines if line.startswith("[启动]")]
        self.assertEqual(
            startup_lines,
            ["[启动] 应用启动后 2.1 秒引擎就绪，3.4 秒出现首屏（引擎自己启动用了 1.3 秒）。"],
        )
        # 界面重新加载（开发时刷新页面）不再记第二遍。
        self.assertEqual(startup_timing.mark_first_screen(now=200.0), {})
        self.assertEqual(len([line for line in self.lines if line.startswith("[启动]")]), 1)

    def test_missing_app_start_falls_back_to_engine_start(self) -> None:
        startup_timing._APP_STARTED_AT = None
        startup_timing._ENGINE_STARTED_AT = 50.0
        startup_timing.mark_engine_ready(now=51.0)
        summary = startup_timing.mark_first_screen(now=52.0)
        self.assertEqual(summary["engine_ready"], 1.0)
        self.assertEqual(summary["first_screen"], 2.0)
        self.assertNotIn("engine_own", summary)
        self.assertIn("[启动] 引擎启动后 1.0 秒就绪，2.0 秒出现首屏。", self.lines)

    def test_first_screen_before_engine_ready_still_logs(self) -> None:
        startup_timing._APP_STARTED_AT = 10.0
        startup_timing._ENGINE_STARTED_AT = 10.5
        summary = startup_timing.mark_first_screen(now=12.0)
        self.assertEqual(summary["first_screen"], 2.0)
        self.assertNotIn("engine_ready", summary)

    def test_parent_start_time_is_read_from_the_desktop_shell(self) -> None:
        import os
        import psutil

        expected = psutil.Process(os.getpid()).create_time()
        self.assertAlmostEqual(startup_timing._process_start(str(os.getpid())), expected, places=3)
        self.assertIsNone(startup_timing._process_start(""))
        self.assertIsNone(startup_timing._process_start("not-a-pid"))

    def test_route_records_first_screen(self) -> None:
        from api.app import create_app

        startup_timing._APP_STARTED_AT = None
        with TestClient(create_app()) as client:
            # lifespan 跑完就算引擎就绪。
            self.assertIsNotNone(startup_timing._ENGINE_READY_AT)
            response = client.post("/api/startup/first-screen")
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.json()["ok"])
            self.assertIn("first_screen", response.json())
            again = client.post("/api/startup/first-screen")
            self.assertEqual(again.json(), {"ok": True})
        self.assertEqual(len([line for line in self.lines if line.startswith("[启动]")]), 1)


if __name__ == "__main__":
    unittest.main()
