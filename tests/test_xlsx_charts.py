"""Excel 里的图表和 SmartArt（core/xlsx_charts.py，内部开关 office_charts）。

样本是合成的（tests/office_chart_samples.py）：一张表、一个柱形图（标题、两个坐标轴标题、链接到格子的
系列名和类别、一个直接写的系列名），可选一个瀑布图（新式图表，只数不翻）。
"""

from __future__ import annotations

import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest
from lxml import etree
from openpyxl import load_workbook

from config import REVIEW_MARK_UNRESOLVED
from core.pptx_charts import NS_C
from core.xlsx_charts import collect_chart_units
from core.xlsx_embedded_text import EmbeddedTextOptions
from core.xlsx_patcher import write_bilingual_workbook
from tests.office_chart_samples import chart_part, excel_with_chart

TRANSLATIONS = {
    "产品": "Product",
    "销售额": "Sales",
    "苹果": "Apple",
    "香蕉": "Banana",
    "橙子": "Orange",
    "各产品销售额": "Sales by product",
    "金额（万元）": "Amount (10k CNY)",
    "目标值": "Target",
}
CHART = "xl/charts/chart1.xml"


def _values(data: bytes, tag: str = "v") -> list[str]:
    root = etree.fromstring(data)
    return [item.text or "" for item in root.iter(f"{{{NS_C}}}{tag}")]


def _texts(data: bytes) -> list[str]:
    root = etree.fromstring(data)
    return [item.text or "" for item in root.iter("{http://schemas.openxmlformats.org/drawingml/2006/main}t")]


def _write(path: Path, *, translation_only: bool, charts: bool = True, translations=None, review_marks=None):
    positions: list[dict[str, str]] = []
    logs: list[str] = []
    write_bilingual_workbook(
        path,
        translations=dict(TRANSLATIONS if translations is None else translations),
        target_lang="en",
        output_translation_only=translation_only,
        review_marks=review_marks,
        review_positions=positions,
        log_callback=logs.append,
        embedded_text=EmbeddedTextOptions(
            shapes=True,
            translations=dict(TRANSLATIONS if translations is None else translations),
            charts=charts,
            target_lang="en",
        ),
    )
    return positions, logs


def test_collects_chart_texts_and_counts_new_charts(tmp_path: Path) -> None:
    path = excel_with_chart(tmp_path / "a.xlsx", new_chart=True)
    units, new_charts = collect_chart_units(path)
    assert new_charts == 1
    assert [unit.text for unit in units] == ["各产品销售额", "产品", "金额（万元）", "销售额", "苹果", "香蕉", "橙子", "目标值"]
    assert {unit.sheet for unit in units} == {"销售"}
    # 复核表的位置：图表「标题」 · 哪一处。
    assert units[1].location == "图表「各产品销售额」 · 坐标轴标题"
    assert units[4].location == "图表「各产品销售额」 · 类别"


def test_bilingual_cache_follows_the_cells(tmp_path: Path) -> None:
    path = excel_with_chart(tmp_path / "a.xlsx")
    source_chart = chart_part(path, CHART)
    _positions, logs = _write(path, translation_only=False)
    chart = chart_part(path, CHART)
    # 类别、系列名的缓存和格子写完的文字一字不差（双语：原文换行译文）。
    wb = load_workbook(path)
    ws = wb["销售"]
    cells = [ws["B1"].value, ws["A2"].value, ws["A3"].value, ws["A4"].value]
    assert cells == ["销售额\nSales", "苹果\nApple", "香蕉\nBanana", "橙子\nOrange"]
    assert _values(chart) == [*cells, "10", "20", "15", "目标值\nTarget", "12", "18", "16"]
    # 标题、坐标轴标题：原段后面接一段译文。
    assert _texts(chart) == ["各产品销售额", "Sales by product", "产品", "Product", "金额（万元）", "Amount (10k CNY)"]
    # 数值和引用一个不变。
    for tag in ("numCache", "numLit", "f"):
        before = [etree.tostring(item, method="c14n") for item in etree.fromstring(source_chart).iter(f"{{{NS_C}}}{tag}")]
        after = [etree.tostring(item, method="c14n") for item in etree.fromstring(chart).iter(f"{{{NS_C}}}{tag}")]
        assert before == after, tag
    assert "[INFO] 已翻译图表 1 个" in logs


def test_translation_only(tmp_path: Path) -> None:
    path = excel_with_chart(tmp_path / "a.xlsx")
    _write(path, translation_only=True)
    chart = chart_part(path, CHART)
    assert _values(chart)[:4] == ["Sales", "Apple", "Banana", "Orange"]
    assert _texts(chart) == ["Sales by product", "Product", "Amount (10k CNY)"]
    assert 'lang="en-US"' in chart.decode()


def test_cache_keeps_the_text_of_a_cell_left_alone(tmp_path: Path) -> None:
    """格子没改（这句没有译文），图表缓存也不改；直接写的系列名照查表。"""
    path = excel_with_chart(tmp_path / "a.xlsx")
    translations = {key: value for key, value in TRANSLATIONS.items() if key != "香蕉"}
    _write(path, translation_only=True, translations=translations)
    assert _values(chart_part(path, CHART))[:4] == ["Sales", "Apple", "香蕉", "Orange"]


def test_unlinked_series_name_uses_the_table(tmp_path: Path) -> None:
    path = excel_with_chart(tmp_path / "a.xlsx", series_ref=False)
    _write(path, translation_only=False)
    assert _values(chart_part(path, CHART))[0] == "销售额\nSales"


def test_switch_off_leaves_the_chart_byte_identical(tmp_path: Path) -> None:
    path = excel_with_chart(tmp_path / "a.xlsx")
    before = chart_part(path, CHART)
    _write(path, translation_only=False, charts=False)
    assert chart_part(path, CHART) == before


def test_review_marks_list_the_chart_position(tmp_path: Path) -> None:
    path = excel_with_chart(tmp_path / "a.xlsx")
    positions, _logs = _write(path, translation_only=False, review_marks={"金额（万元）": REVIEW_MARK_UNRESOLVED})
    chart_items = [item for item in positions if item["cell"].startswith("图表")]
    assert chart_items == [
        {
            "worksheet": "销售",
            "cell": "图表「各产品销售额」 · 坐标轴标题",
            "category": REVIEW_MARK_UNRESOLVED,
            "action": "listed_only",
        }
    ]


def test_coverage_skips_a_chart_already_translated(tmp_path: Path) -> None:
    from core.xlsx_charts import scan_workbook
    from core.opc_package import OpcPackage, OpcParts

    path = excel_with_chart(tmp_path / "a.xlsx")
    _write(path, translation_only=False)
    with OpcPackage(path) as package:
        found = scan_workbook(OpcParts(package), coverage=("zh", "en"))
    assert found.sheets == [] and found.skipped == 1


@pytest.mark.skipif(shutil.which("soffice") is None, reason="没有 LibreOffice")
def test_libreoffice_opens_the_output(tmp_path: Path) -> None:
    path = excel_with_chart(tmp_path / "a.xlsx", new_chart=True)
    _write(path, translation_only=False)
    out = tmp_path / "pdf"
    subprocess.run(
        ["soffice", "--headless", f"-env:UserInstallation=file://{tmp_path / 'lo'}", "--convert-to", "pdf", "--outdir", str(out), str(path)],
        check=True,
        capture_output=True,
        timeout=180,
    )
    assert (out / "a.pdf").stat().st_size > 1000
    with zipfile.ZipFile(path) as package:
        assert package.testzip() is None
    assert re.search(r"Sales", chart_part(path, CHART).decode())


def test_untranslated_chart_text_is_listed_for_review(tmp_path: Path) -> None:
    """超时没翻成的（译文交回原文、标需复核）：图表里那一处也进复核表，不只是格子。"""
    path = excel_with_chart(tmp_path / "a.xlsx")
    translations = {**TRANSLATIONS, "产品": "产品"}
    positions, _logs = _write(
        path, translation_only=False, translations=translations, review_marks={"产品": REVIEW_MARK_UNRESOLVED}
    )
    assert {item["cell"] for item in positions if item["worksheet"] == "销售"} == {
        "A1",
        "图表「各产品销售额」 · 坐标轴标题",
    }


def test_sheet_rename_follows_new_chart_references_with_the_switch(tmp_path: Path, monkeypatch) -> None:
    """瀑布图（chartEx）里的引用：开关开着跟着改表名；关着照旧整本不改表名。"""
    from core.excel_sheet_naming import rename_worksheets
    from core.internal_switches import OFFICE_CHARTS, env_name

    path = excel_with_chart(tmp_path / "a.xlsx", new_chart=True)
    monkeypatch.setenv(env_name(OFFICE_CHARTS), "0")
    assert rename_worksheets(path, tmp_path / "off.xlsx", {"销售": "Sales"}).status == "preserved"
    monkeypatch.setenv(env_name(OFFICE_CHARTS), "1")
    assert rename_worksheets(path, tmp_path / "on.xlsx", {"销售": "Sales"}).status == "renamed"
    chart_ex = chart_part(tmp_path / "on.xlsx", "xl/charts/chartEx1.xml").decode()
    assert re.findall(r"<cx:f>([^<]*)</cx:f>", chart_ex) == ["'Sales'!$A$2:$A$4", "'Sales'!$B$2:$B$4", "'Sales'!$B$1"]


def test_original_sheet_copy_gets_its_own_charts(tmp_path: Path) -> None:
    """保留原文分表时，原文表的绘图要有自己的图表部件：两张绘图共用一个图表，真 Excel 会修复并删掉两张绘图。"""
    path = excel_with_chart(tmp_path / "a.xlsx", new_chart=True)
    write_bilingual_workbook(
        path,
        translations=dict(TRANSLATIONS),
        target_lang="en",
        output_translation_only=False,
        keep_original_sheets=True,
        embedded_text=EmbeddedTextOptions(shapes=True, translations=dict(TRANSLATIONS), charts=True, target_lang="en"),
    )
    with zipfile.ZipFile(path) as package:
        targets: list[str] = []
        for name in ("xl/drawings/_rels/drawing1.xml.rels", "xl/drawings/_rels/drawing2.xml.rels"):
            root = etree.fromstring(package.read(name))
            targets.extend(rel.get("Target").rsplit("/", 1)[-1] for rel in root)
        types = package.read("[Content_Types].xml").decode()
        copy = package.read("xl/charts/chart2.xml").decode()
        copy_ex = package.read("xl/charts/chartEx2.xml").decode()
    assert sorted(targets) == ["chart1.xml", "chart2.xml", "chartEx1.xml", "chartEx2.xml"]
    assert '/xl/charts/chart2.xml"' in types and '/xl/charts/chartEx2.xml"' in types
    # 原文表的图表是原文，画的是原文表自己的格子。
    assert "各产品销售额" in copy and "Sales by product" not in copy
    assert set(re.findall(r"<c:f>'([^']*)'!", copy)) == {"销售_原文"}
    assert set(re.findall(r"<cx:f>'([^']*)'!", copy_ex)) == {"销售_原文"}
    assert "Sales by product" in chart_part(path, CHART).decode()


def test_fallback_placeholder_text_is_not_translated(tmp_path: Path) -> None:
    """新式图表的 mc:Fallback 占位文字只给旧版 Excel 看，不收、不写。"""
    from core.xlsx_embedded_text import collect_embedded_units

    path = excel_with_chart(tmp_path / "a.xlsx", new_chart=True)
    staged = tmp_path / "b.xlsx"
    with zipfile.ZipFile(path) as source, zipfile.ZipFile(staged, "w") as target:
        for info in source.infolist():
            data = source.read(info.filename)
            if info.filename == "xl/drawings/drawing1.xml":
                data = data.replace(
                    b"</xdr:spPr></xdr:sp></mc:Fallback>",
                    b'</xdr:spPr><xdr:txBody><a:bodyPr xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/>'
                    + '<a:p xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:r><a:t>此图表在您的 Excel 版本中不可用。</a:t></a:r></a:p>'.encode()
                    + b"</xdr:txBody></xdr:sp></mc:Fallback>",
                )
                assert "不可用".encode() in data
            target.writestr(info, data)
    texts = [unit.text for unit in collect_embedded_units(staged, shapes=True, comments=False)]
    assert not any("不可用" in text for text in texts)
