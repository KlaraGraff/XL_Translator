"""启动的三个时间点（翻译升级细则 2.3）：应用启动、引擎就绪、首屏出现。

- 应用启动：桌面外壳进程的创建时间。外壳拉起引擎时把自己的进程号放在
  ``TRANSLATOR_SIDECAR_PARENT_PID`` 里（见 ``src-tauri/src/main.rs``），这里用 psutil 读它
  的创建时间；读不到（开发时直接跑引擎）就用引擎自己的进程创建时间代替。
- 引擎就绪：``api.app`` 的 lifespan 跑完、开始接请求的那一刻。
- 首屏出现：界面第一次画完后发一次 ``POST /api/startup/first-screen``，按收到的时间算。

只写一行进 app.log（``[启动] …``），给以后比较「启动变快还是变慢」用，不显示给用户。
任何一步取不到时间都只少写那一段，绝不影响启动。
"""

from __future__ import annotations

import os
import threading
import time
from typing import Any

from loguru import logger

_LOCK = threading.Lock()
_APP_STARTED_AT: float | None = None
_ENGINE_STARTED_AT: float | None = None
_ENGINE_READY_AT: float | None = None
_FIRST_SCREEN_LOGGED = False
_LOADED = False


def _process_start(pid_text: str) -> float | None:
    """进程的创建时间（秒，和 time.time() 同一基准）；没有这个进程或读不到时返回 None。"""
    try:
        pid = int(str(pid_text).strip())
    except (TypeError, ValueError):
        return None
    try:
        import psutil

        return float(psutil.Process(pid).create_time())
    except Exception:  # noqa: BLE001 - 启动计时取不到就不写这一段
        return None


def _load_start_points() -> None:
    global _APP_STARTED_AT, _ENGINE_STARTED_AT, _LOADED
    if _LOADED:
        return
    _LOADED = True
    if _ENGINE_STARTED_AT is None:
        _ENGINE_STARTED_AT = _process_start(str(os.getpid()))
    if _APP_STARTED_AT is None:
        _APP_STARTED_AT = _process_start(os.environ.get("TRANSLATOR_SIDECAR_PARENT_PID", ""))


def mark_engine_ready(*, now: float | None = None) -> None:
    """引擎开始接请求。只记第一次。"""
    global _ENGINE_READY_AT
    with _LOCK:
        _load_start_points()
        if _ENGINE_READY_AT is None:
            _ENGINE_READY_AT = time.time() if now is None else now


def mark_first_screen(*, now: float | None = None) -> dict[str, Any]:
    """界面第一次画完。写一行日志并返回各段秒数；已经记过（界面刷新）时返回空字典。"""
    global _FIRST_SCREEN_LOGGED
    with _LOCK:
        if _FIRST_SCREEN_LOGGED:
            return {}
        _FIRST_SCREEN_LOGGED = True
        _load_start_points()
        at = time.time() if now is None else now
        app_start = _APP_STARTED_AT
        engine_start = _ENGINE_STARTED_AT
        # 外壳进程比引擎晚建、或差得离谱（进程号被别的程序复用）时不当真。
        if app_start is not None and engine_start is not None and not (0 <= engine_start - app_start < 600):
            app_start = None
        origin = app_start if app_start is not None else engine_start
        summary: dict[str, Any] = {}
        if origin is None:
            return summary
        if _ENGINE_READY_AT is not None and _ENGINE_READY_AT >= origin:
            summary["engine_ready"] = round(_ENGINE_READY_AT - origin, 2)
        if at >= origin:
            summary["first_screen"] = round(at - origin, 2)
        if app_start is not None and engine_start is not None and _ENGINE_READY_AT is not None:
            summary["engine_own"] = round(_ENGINE_READY_AT - engine_start, 2)
    line = _format(summary, from_app=app_start is not None)
    if line:
        logger.info(line)
    return summary


def _format(summary: dict[str, Any], *, from_app: bool) -> str:
    if not summary:
        return ""
    pieces = []
    if "engine_ready" in summary:
        pieces.append(f"{summary['engine_ready']:.1f} 秒引擎就绪" if from_app else f"{summary['engine_ready']:.1f} 秒就绪")
    if "first_screen" in summary:
        pieces.append(f"{summary['first_screen']:.1f} 秒出现首屏")
    if not pieces:
        return ""
    text = ("[启动] 应用启动后 " if from_app else "[启动] 引擎启动后 ") + "，".join(pieces)
    if "engine_own" in summary:
        text += f"（引擎自己启动用了 {summary['engine_own']:.1f} 秒）"
    return text + "。"


def _reset_for_tests() -> None:
    global _APP_STARTED_AT, _ENGINE_STARTED_AT, _ENGINE_READY_AT, _FIRST_SCREEN_LOGGED, _LOADED
    with _LOCK:
        _APP_STARTED_AT = None
        _ENGINE_STARTED_AT = None
        _ENGINE_READY_AT = None
        _FIRST_SCREEN_LOGGED = False
        _LOADED = False
