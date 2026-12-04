"""读取（/api/sources/scan）只列文件、大文件不在读取里打开（core/source_stats.py）。

钉住的事：
- 超过页面上限的文件、读取已经数够久之后的文件，读取时一个字节内容都不读，只给「统计中」；
- 点开始（Surface.scan）只列文件、用记住的结果，不再把整个文件夹重新打开数一遍；
- 逐个统计（/api/sources/inspect）数出来的结果记住，再读取直接用；文件一改就重数；
- 命令行和 MCP（counts="all"）照旧每个都数。
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import docx
import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook

import core.file_scanner as file_scanner
import core.word_document as word_document
from api.app import create_app
from api.surfaces import get_surface, unregister_surface
from api.task_contracts import TaskOptions
from core.source_stats import SOURCE_STATS_MEMO, ScanBudget, SourceStatsMemo, xml_parts_size
from tests.app_data_isolation import IsolatedAppDataTestCase
from tests.test_format_adapter import ECHO_KEY, register_echo


@pytest.fixture(autouse=True)
def _fresh_memo():
    SOURCE_STATS_MEMO.clear()
    yield
    SOURCE_STATS_MEMO.clear()


def _xlsx(path: Path, rows: int = 3) -> Path:
    wb = Workbook()
    ws = wb.active
    for index in range(rows):
        ws.append([f"文字 {index}", f"text {index}"])
    wb.save(path)
    return path


def _docx(path: Path, paragraphs: int = 3) -> Path:
    document = docx.Document()
    for index in range(paragraphs):
        document.add_paragraph(f"第 {index} 段正文")
    document.save(path)
    return path


def _forbid(monkeypatch, module, name: str) -> None:
    def refuse(*_args, **_kwargs):
        raise AssertionError(f"读取时不应打开文件内容（{name}）")

    monkeypatch.setattr(module, name, refuse)


# ── 共用规则 ─────────────────────────────────────────────────────────────────


def test_memo_forgets_a_file_once_it_changes(tmp_path):
    memo = SourceStatsMemo()
    target = tmp_path / "a.txt"
    target.write_text("one", encoding="utf-8")
    memo.put("text", target, 1)
    assert memo.get("text", target) == 1
    # 不同页面、不同选项各记各的。
    assert memo.get("word", target) is None
    assert memo.get("text", target, ("fr",)) is None
    target.write_text("one two", encoding="utf-8")
    assert memo.get("text", target) is None


def test_memo_drops_the_oldest_when_full(tmp_path):
    memo = SourceStatsMemo(limit=2)
    files = []
    for index in range(3):
        path = tmp_path / f"{index}.txt"
        path.write_text(str(index), encoding="utf-8")
        files.append(path)
        memo.put("text", path, index)
    assert memo.get("text", files[0]) is None
    assert memo.get("text", files[2]) == 2


def test_budget_defers_big_files_and_stops_after_its_time(tmp_path):
    small = tmp_path / "small.txt"
    small.write_text("x", encoding="utf-8")
    big = tmp_path / "big.txt"
    big.write_text("x" * 100, encoding="utf-8")
    budget = ScanBudget(kind="text", max_cost=10, time_budget=0.05)
    assert budget.allows(small)
    assert not budget.allows(big)
    budget.count(small, lambda: time.sleep(0.06) or "counted")
    assert budget.remembered(small) == "counted"
    # 这次读取已经数够久了：小文件也留给逐个统计。
    other = tmp_path / "other.txt"
    other.write_text("y", encoding="utf-8")
    assert not budget.allows(other)
    assert budget.deferred == 2


def test_list_only_budget_counts_nothing(tmp_path):
    path = tmp_path / "a.txt"
    path.write_text("x", encoding="utf-8")
    assert not ScanBudget(kind="text", time_budget=0.0).allows(path)


def test_office_cost_reads_only_the_zip_directory(tmp_path):
    path = _docx(tmp_path / "a.docx", paragraphs=200)
    size = xml_parts_size(("word/",))(path)
    assert size is not None and size > path.stat().st_size / 10
    # 不是 zip：估不出来，交给真正的读取去报原因。
    broken = tmp_path / "broken.docx"
    broken.write_text("not a zip", encoding="utf-8")
    assert xml_parts_size(("word/",))(broken) is None


# ── Excel ────────────────────────────────────────────────────────────────────


def test_excel_scan_does_not_open_a_big_workbook(tmp_path, monkeypatch):
    _xlsx(tmp_path / "big.xlsx")
    monkeypatch.setattr(file_scanner, "EXCEL_SCAN_MAX_XML_BYTES", 10)
    _forbid(monkeypatch, file_scanner, "_build_file_item")
    result = file_scanner.scan_excel_sources(tmp_path, budget=file_scanner.excel_scan_budget())
    [item] = result.items
    assert item.counts_pending and item.text_cell_count == 0 and item.image_count is None
    assert result.summary["counts_pending_count"] == 1


def test_excel_scan_counts_small_workbooks_and_remembers_them(tmp_path, monkeypatch):
    _xlsx(tmp_path / "small.xlsx")
    first = file_scanner.scan_excel_sources(tmp_path, budget=file_scanner.excel_scan_budget())
    [item] = first.items
    assert not item.counts_pending and item.text_cell_count == 6
    _forbid(monkeypatch, file_scanner, "_build_file_item")
    again = file_scanner.scan_excel_sources(tmp_path, budget=file_scanner.excel_scan_budget())
    assert again.items[0].text_cell_count == 6


def test_excel_task_start_lists_without_reopening(tmp_path, monkeypatch):
    _xlsx(tmp_path / "a.xlsx")
    _xlsx(tmp_path / "b.xlsx")
    _forbid(monkeypatch, file_scanner, "_build_file_item")
    files = get_surface("excel").scan(tmp_path, TaskOptions())
    assert sorted(item.name for item in files) == ["a", "b"]


def test_excel_without_budget_counts_everything(tmp_path, monkeypatch):
    _xlsx(tmp_path / "big.xlsx")
    monkeypatch.setattr(file_scanner, "EXCEL_SCAN_MAX_XML_BYTES", 10)
    [item] = file_scanner.scan_excel_sources(tmp_path).items
    assert not item.counts_pending and item.text_cell_count == 6


# ── Word ─────────────────────────────────────────────────────────────────────


def test_word_scan_does_not_open_a_big_document(tmp_path, monkeypatch):
    _docx(tmp_path / "big.docx")
    monkeypatch.setattr(word_document, "WORD_SCAN_MAX_XML_BYTES", 10)
    _forbid(monkeypatch, word_document, "_word_file_counts")
    result = word_document.scan_word_sources(tmp_path, budget=word_document.word_scan_budget())
    [item] = result.items
    assert item.counts_pending and item.paragraph_count is None
    assert result.summary["counts_pending_count"] == 1
    assert result.summary["paragraph_count"] == 0


def test_word_task_start_lists_without_reopening(tmp_path, monkeypatch):
    _docx(tmp_path / "a.docx")
    _forbid(monkeypatch, word_document, "_word_file_counts")
    [item] = get_surface("word").scan(tmp_path, TaskOptions())
    assert item.name == "a"


# ── 接口 ─────────────────────────────────────────────────────────────────────


class SourceInspectRouteTests(IsolatedAppDataTestCase):
    def setUp(self) -> None:
        super().setUp()
        SOURCE_STATS_MEMO.clear()
        self.addCleanup(SOURCE_STATS_MEMO.clear)
        self.folder = self.app_data_dir.parent / "docs"
        self.folder.mkdir()
        _docx(self.folder / "a.docx", paragraphs=4)
        _docx(self.folder / "b.docx", paragraphs=2)

    def _scan(self, client: TestClient, **fields):
        response = client.post(
            "/api/sources/scan", json={"surface": "word", "path": str(self.folder), **fields}
        )
        assert response.status_code == 200, response.text
        return {Path(item["path"]).name: item for item in response.json()["items"]}

    def test_big_files_come_back_pending_then_inspect_counts_and_remembers(self) -> None:
        original = word_document.WORD_SCAN_MAX_XML_BYTES
        word_document.WORD_SCAN_MAX_XML_BYTES = 10
        self.addCleanup(setattr, word_document, "WORD_SCAN_MAX_XML_BYTES", original)
        with TestClient(create_app()) as client:
            items = self._scan(client)
            assert all(item["counts_pending"] for item in items.values())
            assert items["a.docx"]["relative_path"] == "a.docx"
            inspected = client.post(
                "/api/sources/inspect",
                json={"surface": "word", "path": str(self.folder), "file": str(self.folder / "a.docx")},
            )
            assert inspected.status_code == 200, inspected.text
            item = inspected.json()["item"]
            assert item["counts_pending"] is False and item["paragraph_count"] == 4
            assert item["file_id"]
            # 再读取：数过的直接用，没数的还是「统计中」。
            items = self._scan(client)
            assert items["a.docx"]["paragraph_count"] == 4 and not items["a.docx"]["counts_pending"]
            assert items["b.docx"]["counts_pending"]
            # 命令行和 MCP 要完整的数。
            items = self._scan(client, counts="all")
            assert items["b.docx"]["paragraph_count"] == 2 and not items["b.docx"]["counts_pending"]
            # 文件改了就重数。
            later = time.time() + 5
            _docx(self.folder / "a.docx", paragraphs=1)
            os.utime(self.folder / "a.docx", (later, later))
            assert self._scan(client)["a.docx"]["counts_pending"]

    def test_inspect_reports_an_unreadable_file_as_skipped(self) -> None:
        broken = self.folder / "broken.docx"
        broken.write_text("not a document", encoding="utf-8")
        with TestClient(create_app()) as client:
            response = client.post(
                "/api/sources/inspect", json={"surface": "word", "file": str(broken)}
            )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["item"] is None
        assert body["skipped"]["reason"].startswith("读取失败")

    def test_inspect_needs_an_existing_file(self) -> None:
        with TestClient(create_app()) as client:
            response = client.post(
                "/api/sources/inspect", json={"surface": "word", "file": str(self.folder / "nope.docx")}
            )
        assert response.status_code >= 400


class AdapterSourceStatsTests(IsolatedAppDataTestCase):
    def setUp(self) -> None:
        super().setUp()
        SOURCE_STATS_MEMO.clear()
        self.addCleanup(SOURCE_STATS_MEMO.clear)
        self.surface = register_echo()
        self.addCleanup(unregister_surface, ECHO_KEY)
        self.folder = self.app_data_dir.parent / "notes"
        self.folder.mkdir()
        (self.folder / "a.txt").write_text("Hello\nWorld\n", encoding="utf-8")

    def test_a_big_file_is_not_handed_to_the_adapter_while_reading(self) -> None:
        import api.surfaces.adapter as adapter_surface

        original = adapter_surface.ADAPTER_SCAN_MAX_BYTES
        adapter_surface.ADAPTER_SCAN_MAX_BYTES = 4
        self.addCleanup(setattr, adapter_surface, "ADAPTER_SCAN_MAX_BYTES", original)
        calls: list[Path] = []
        real_scan = self.surface.host.scan

        def counting_scan(path, options=None):
            calls.append(Path(path))
            return real_scan(path, options)

        self.surface.host.scan = counting_scan  # type: ignore[method-assign]
        self.addCleanup(delattr, self.surface.host, "scan")
        with TestClient(create_app()) as client:
            scanned = client.post("/api/sources/scan", json={"surface": ECHO_KEY, "path": str(self.folder)})
            [item] = scanned.json()["items"]
            assert item["counts_pending"] and item["unit_count"] is None
            assert calls == []
            inspected = client.post(
                "/api/sources/inspect", json={"surface": ECHO_KEY, "file": str(self.folder / "a.txt")}
            ).json()["item"]
            assert inspected["unit_count"] == 2 and not inspected["counts_pending"]
            assert len(calls) == 1
            [item] = client.post("/api/sources/scan", json={"surface": ECHO_KEY, "path": str(self.folder)}).json()["items"]
            assert item["unit_count"] == 2 and not item["counts_pending"]
            assert len(calls) == 1
            # 目标语言变了，记住的数不算数。
            [item] = client.post(
                "/api/sources/scan",
                json={"surface": ECHO_KEY, "path": str(self.folder), "target_language": "fr"},
            ).json()["items"]
            assert item["counts_pending"]


def test_old_ppt_is_left_for_the_per_file_count(tmp_path):
    """旧版 .ppt 要先转换（几秒到几十秒），读取里不转。"""
    from api.surfaces.adapter import register_bundled_adapters
    from api.surfaces.base import scan_with_budget

    register_bundled_adapters()
    surface = get_surface("ext:pptx")
    (tmp_path / "old.ppt").write_bytes(b"\xd0\xcf\x11\xe0 not really")
    request = type("Request", (), {"target_language": "en"})()
    result = scan_with_budget(surface, tmp_path, request, surface.scan_budget())
    [item] = result.items
    assert item.counts_pending and not result.skipped


def test_task_start_still_drops_a_file_that_is_not_a_workbook(tmp_path):
    """点开始只列文件，但打不开的文件（zip 目录都读不出）照旧现读、列进跳过，不混进任务。"""
    _xlsx(tmp_path / "good.xlsx")
    (tmp_path / "broken.xlsx").write_text("not a workbook", encoding="utf-8")
    result = file_scanner.scan_excel_sources(tmp_path, budget=file_scanner.excel_scan_budget(list_only=True))
    assert [item.name for item in result.items] == ["good"]
    assert [item.path.name for item in result.skipped] == ["broken.xlsx"]


def test_pending_files_are_not_reported_as_uncountable(tmp_path, monkeypatch):
    _xlsx(tmp_path / "big.xlsx")
    monkeypatch.setattr(file_scanner, "EXCEL_SCAN_MAX_XML_BYTES", 10)
    summary = file_scanner.scan_excel_sources(tmp_path, budget=file_scanner.excel_scan_budget()).summary
    assert summary["image_count_unknown_files"] == 0
    assert summary["counts_pending_count"] == 1


def test_each_kind_keeps_its_own_room_in_the_memo(tmp_path):
    memo = SourceStatsMemo(limit=1)
    drawing = tmp_path / "a.dxf"
    drawing.write_text("0\nEOF\n", encoding="utf-8")
    memo.put("cad", drawing, "drawing")
    for index in range(3):
        path = tmp_path / f"{index}.xlsx"
        path.write_text(str(index), encoding="utf-8")
        memo.put("excel", path, index)
    assert memo.get("cad", drawing) == "drawing"


class CountAllRemembersTests(IsolatedAppDataTestCase):
    def test_counts_all_is_remembered_for_the_task_start(self) -> None:
        SOURCE_STATS_MEMO.clear()
        self.addCleanup(SOURCE_STATS_MEMO.clear)
        folder = self.app_data_dir.parent / "sheets"
        folder.mkdir()
        _xlsx(folder / "a.xlsx")
        with TestClient(create_app()) as client:
            response = client.post("/api/sources/scan", json={"surface": "excel", "path": str(folder), "counts": "all"})
        assert response.status_code == 200, response.text
        [item] = get_surface("excel").scan(folder, TaskOptions())
        assert not item.counts_pending and item.sheets == ["Sheet"]
