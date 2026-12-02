"""工作包 1.3（细则 3.3）：整列共享公式让渡的快路径。

两件事要证明：
1. 快：主控格一格接一格往下让时，花费和格子数成正比（格子翻倍，耗时不超过 2.5 倍）。
2. 一点没变：各种共享组形状下，快路径开和关输出的分表 XML 逐字节相同。
"""

from __future__ import annotations

import os
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from lxml import etree

from core import xlsx_patcher
from tests.test_audit_excel_fixes import _package_with_sheet, _translate_sheet

M = f"{{{xlsx_patcher.NS_MAIN}}}"
SRC = "施工内容"  # 在译文表里，会被改写
KEEP = "其它"  # 不在译文表里，保持原样


def _cell(coord: str, formula: str, value: str) -> str:
    return f'<c r="{coord}" t="str">{formula}<v>{value}</v></c>'


def _master(si: str, ref: str, text: str) -> str:
    return f'<f t="shared" si="{si}" ref="{ref}">{text}</f>'


def _dep(si: str) -> str:
    return f'<f t="shared" si="{si}"/>'


def _rows(cells: dict[int, list[str]]) -> str:
    return "".join(f'<row r="{r}">{"".join(c)}</row>' for r, c in sorted(cells.items()))


def _column(rows: int, *, col: str = "B", si: str = "0", first: int = 2, values=None,
            text: str = 'A2&amp;"合计"') -> dict[int, list[str]]:
    last = first + rows - 1
    out: dict[int, list[str]] = {}
    for i, r in enumerate(range(first, last + 1)):
        value = values(i) if values else SRC
        formula = _master(si, f"{col}{first}:{col}{last}", text) if r == first else _dep(si)
        out.setdefault(r, []).append(_cell(f"{col}{r}", formula, value))
    return out


def _merge(*parts: dict[int, list[str]]) -> dict[int, list[str]]:
    out: dict[int, list[str]] = {}
    for part in parts:
        for r, cells in part.items():
            out.setdefault(r, []).extend(cells)
    # 同一行里按列排好，和真实文件一致
    def key(c: str) -> int:
        letters = c.split('r="', 1)[1].rstrip("0123456789\"").split('"')[0]
        letters = "".join(ch for ch in letters if ch.isalpha())
        return xlsx_patcher._column_index(letters)
    return {r: sorted(cells, key=key) for r, cells in out.items()}


CASES: dict[str, str] = {
    "竖着一整列都要翻": _rows(_column(60)),
    "第一格不用翻": _rows(_column(30, values=lambda i: KEEP if i == 0 else SRC)),
    "隔一格翻一格": _rows(_column(30, values=lambda i: SRC if i % 2 else KEEP)),
    "只有最后一格要翻": _rows(_column(10, values=lambda i: SRC if i == 9 else KEEP)),
    "组里只剩一格": _rows(_column(2)),
    "组里只有主控格": _rows(_column(1)),
    "横着一整行": _rows({2: [
        _cell(f"{xlsx_patcher._column_letter(c)}2",
              _master("0", "B2:K2", 'B1&amp;"x"') if c == 2 else _dep("0"), SRC)
        for c in range(2, 12)
    ]}),
    "横着一行第一格不用翻": _rows({2: [
        _cell(f"{xlsx_patcher._column_letter(c)}2",
              _master("0", "B2:F2", "B1*2") if c == 2 else _dep("0"), KEEP if c == 2 else SRC)
        for c in range(2, 7)
    ]}),
    "两列交错的两个组": _rows(_merge(
        _column(20, col="B", si="0"),
        _column(20, col="C", si="1", text="$A$1+B2", values=lambda i: SRC if i % 3 else KEEP),
    )),
    "范围重叠的两个组": _rows(_merge(
        _column(15, col="B", si="0"),
        _column(10, col="B", si="1", first=30),
        _column(25, col="D", si="2", first=5, text="SUM(A5:B5)"),
    )),
    "二维块要整组拆开": _rows({
        2: [_cell("B2", _master("7", "B2:C4", 'A2&amp;"合计"'), SRC), _cell("C2", _dep("7"), KEEP)],
        3: [_cell("B3", _dep("7"), KEEP), _cell("C3", _dep("7"), SRC)],
        4: [_cell("B4", _dep("7"), SRC), _cell("C4", _dep("7"), KEEP)],
    }),
    "二维块第一列先翻完": _rows({
        2: [_cell("B2", _master("7", "B2:C3", "A2"), SRC), _cell("C2", _dep("7"), SRC)],
        3: [_cell("B3", _dep("7"), SRC), _cell("C3", _dep("7"), SRC)],
    }),
    "混合引用和跨表引用": _rows(_column(25, text="Sheet2!$B2+A$1+SUM($A2:A3)")),
    "主控格没有公式文本": _rows({
        2: [_cell("B2", '<f t="shared" si="3" ref="B2:B4"></f>', SRC)],
        3: [_cell("B3", _dep("3"), SRC)],
        4: [_cell("B4", _dep("3"), SRC)],
    }),
    "范围和格子对不上_从属格在主控格前面": _rows({
        2: [_cell("B2", _dep("4"), SRC), _cell("C2", _master("4", "C2:C4", "A2"), SRC)],
        3: [_cell("C3", _dep("4"), SRC)],
        4: [_cell("C4", _dep("4"), SRC)],
    }),
    "范围和格子对不上_前面的从属格不用翻": _rows({
        2: [_cell("B2", _dep("4"), KEEP), _cell("C2", _master("4", "C2:C4", "A2"), SRC)],
        3: [_cell("B3", _dep("4"), SRC), _cell("C3", _dep("4"), SRC)],
        4: [_cell("C4", _dep("4"), SRC)],
    }),
    "范围和格子对不上_格子在范围外": _rows({
        2: [_cell("B2", _master("5", "B2:B3", "A2+1"), SRC)],
        3: [_cell("B3", _dep("5"), SRC)],
        9: [_cell("E9", _dep("5"), SRC)],
    }),
    "公式没法平移": _rows(_column(5, text='A2&amp;"abc')),
}


def _run(root: Path, name: str, rows_xml: str, enabled: bool) -> bytes:
    source = _package_with_sheet(root, f"{abs(hash(name))}_{int(enabled)}", rows_xml)
    target = root / f"{abs(hash(name))}_{int(enabled)}_out.xlsx"
    target.write_bytes(source.read_bytes())
    with mock.patch.dict(os.environ, {"TRANSLATOR_XLSX_SHARED_FORMULA_FAST": "1" if enabled else "0"}):
        _translate_sheet(target)
    with zipfile.ZipFile(target) as archive:
        return archive.read("xl/worksheets/sheet1.xml")


class SharedFormulaFastPathIdenticalTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.root = Path(self._temp.name)

    def tearDown(self) -> None:
        self._temp.cleanup()

    def test_output_is_byte_identical_with_switch_on_and_off(self) -> None:
        for name, rows_xml in CASES.items():
            with self.subTest(name):
                fast = _run(self.root, name, rows_xml, True)
                slow = _run(self.root, name, rows_xml, False)
                self.assertEqual(fast, slow)

    def test_column_hand_over_keeps_every_remaining_formula(self) -> None:
        """一整列每一格都翻：最后一格之前每格都把主控权交给下一格，最后剩下的组为空。"""
        xml = _run(self.root, "col", _rows(_column(6, values=lambda i: KEEP if i == 5 else SRC)), True)
        root = etree.fromstring(xml)
        cells = {c.get("r"): c for c in root.iter(f"{M}c")}
        for r in range(2, 7):
            self.assertIsNone(cells[f"B{r}"].find(f"{M}f"), f"B{r} 应已改写成译文")
        last = cells["B7"].find(f"{M}f")
        self.assertEqual(last.get("ref"), "B7:B7")
        self.assertEqual(last.get("si"), "0")
        self.assertEqual(last.text, 'A7&"合计"')

    def test_switch_reads_environment(self) -> None:
        with mock.patch.dict(os.environ, {"TRANSLATOR_XLSX_SHARED_FORMULA_FAST": "0"}):
            self.assertFalse(xlsx_patcher._shared_formula_fast_enabled())
        with mock.patch.dict(os.environ, {"TRANSLATOR_XLSX_SHARED_FORMULA_FAST": "1"}):
            self.assertTrue(xlsx_patcher._shared_formula_fast_enabled())
        with mock.patch.dict(os.environ, {"TRANSLATOR_XLSX_SHARED_FORMULA_FAST": ""}):
            self.assertEqual(
                xlsx_patcher._shared_formula_fast_enabled(),
                xlsx_patcher.SHARED_FORMULA_FAST_DEFAULT,
            )


class SharedFormulaColumnGrowthTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp = tempfile.TemporaryDirectory()
        self.root = Path(self._temp.name)

    def tearDown(self) -> None:
        self._temp.cleanup()

    def _best_of_three(self, rows: int) -> float:
        source = _package_with_sheet(self.root, f"g{rows}", _rows(_column(rows)))
        best = float("inf")
        for attempt in range(3):
            target = self.root / f"g{rows}_{attempt}.xlsx"
            target.write_bytes(source.read_bytes())
            start = time.perf_counter()
            with mock.patch.dict(os.environ, {"TRANSLATOR_XLSX_SHARED_FORMULA_FAST": "1"}):
                _translate_sheet(target)
            best = min(best, time.perf_counter() - start)
        return best

    def test_doubling_a_shared_column_at_most_two_and_a_half_times_slower(self) -> None:
        """细则 3.3：格子翻倍，耗时不超过 2.5 倍。修复前一列共享公式是平方增长（翻倍约 4 倍）。"""
        small = self._best_of_three(1500)
        large = self._best_of_three(3000)
        self.assertLess(
            large, small * 2.5,
            f"3000 格 {large:.3f}s 是 1500 格 {small:.3f}s 的 {large / small:.1f} 倍",
        )



class UnparseableFormulaTests(unittest.TestCase):
    """openpyxl 拆不开的公式：以前整份文件写失败（两条路都要只放弃这一格）。"""

    def test_unparseable_master_formula_keeps_cell_and_does_not_crash(self) -> None:
        rows_xml = _rows({
            2: [_cell("B2", _master("0", "B2:B3", 'A2&amp;"abc'), SRC)],
            3: [_cell("B3", _dep("0"), KEEP)],
        })
        for enabled in (True, False):
            with self.subTest(enabled=enabled), tempfile.TemporaryDirectory() as tmp:
                xml = _run(Path(tmp), "bad", rows_xml, enabled)
                root = etree.fromstring(xml)
                cells = {c.get("r"): c for c in root.iter(f"{M}c")}
                master = cells["B2"].find(f"{M}f")
                self.assertIsNotNone(master, "拆不开的主控格应保持原样")
                self.assertEqual(master.get("ref"), "B2:B3")
                self.assertNotEqual(cells["B2"].get("t"), "inlineStr")


if __name__ == "__main__":
    unittest.main()
