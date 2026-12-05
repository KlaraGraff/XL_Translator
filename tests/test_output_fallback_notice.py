"""首选输出位置写不进、改存桌面时，收尾消息带上 output_fallback（12-04 删「备用输出文件夹」）。"""

from __future__ import annotations

from pathlib import Path

from core import bilingual_writer
from core.runner_base import BaseTaskRunner
from core.task_runner_messages import DoneMsg, ErrorMsg, LogMsg, StoppedMsg


class _Runner(BaseTaskRunner):
    def __init__(self) -> None:  # 只测收尾消息那一步，不起线程
        import queue

        self._queue = queue.Queue()


def _finish(runner: _Runner, message):
    runner._queue.put(message)
    return runner.get_message(timeout=0.1)


def test_desktop_fallback_is_reported_on_every_terminal_message(tmp_path: Path, monkeypatch):
    desktop = tmp_path / "Desktop"
    desktop.mkdir()
    monkeypatch.setattr(bilingual_writer, "desktop_output_root", lambda: desktop)
    blocker = tmp_path / "a-file"
    blocker.write_text("x", encoding="utf-8")
    runner = _Runner()
    runner._output_resolution = bilingual_writer.resolve_output_directory(tmp_path / "src", custom_output_dir=blocker)
    assert runner._output_resolution.output_dir.parent == desktop
    for message in (
        DoneMsg(output_dir="", file_results=[], elapsed_sec=0, tm_hit_count=0, api_call_count=0),
        ErrorMsg(message="x"),
        StoppedMsg(message="x"),
    ):
        assert _finish(runner, message).output_fallback == "desktop"
    assert not hasattr(_finish(runner, LogMsg(level="INFO", message="x")), "output_fallback")


def test_normal_output_leaves_the_notice_empty(tmp_path: Path):
    runner = _Runner()
    runner._output_resolution = bilingual_writer.resolve_output_directory(tmp_path / "src")
    done = _finish(runner, DoneMsg(output_dir="", file_results=[], elapsed_sec=0, tm_hit_count=0, api_call_count=0))
    assert done.output_fallback == ""


def test_cad_and_extension_runners_are_read_too():
    runner = _Runner()
    runner._translation_identity = {"fallback_used": "desktop"}
    assert _finish(runner, StoppedMsg(message="x")).output_fallback == "desktop"
    runner = _Runner()
    runner._fallback_used = "desktop"
    assert _finish(runner, ErrorMsg(message="x")).output_fallback == "desktop"


def test_a_batch_folder_that_landed_on_the_desktop_is_reported(tmp_path: Path, monkeypatch):
    desktop = tmp_path / "Desktop"
    desktop.mkdir()
    monkeypatch.setattr(bilingual_writer, "desktop_output_root", lambda: desktop)
    source = tmp_path / "docs"
    source.mkdir()
    batch_on_desktop = desktop / "docs_翻译输出_1"
    resolved = bilingual_writer.resolve_output_directory(source, batch_output_dir=batch_on_desktop)
    assert resolved.output_dir == batch_on_desktop
    assert resolved.fallback_used == "desktop"
    # 源文件本来就在桌面上：批量文件夹建在旁边是正常位置，不提示。
    on_desktop_source = desktop / "合同"
    on_desktop_source.mkdir()
    normal = bilingual_writer.resolve_output_directory(on_desktop_source, batch_output_dir=desktop / "合同_翻译输出_1")
    assert normal.fallback_used == ""
    beside = bilingual_writer.resolve_output_directory(source, batch_output_dir=tmp_path / "docs_翻译输出_1")
    assert beside.fallback_used == ""
