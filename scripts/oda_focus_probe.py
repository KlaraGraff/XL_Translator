"""真机量「转换图纸时 ODA 会不会抢到前台 / 露出窗口」。

在 macOS / Windows 的 GitHub 运行器上跑（.github/workflows/oda-focus-probe.yml）：从 ODA 官网
装一份到临时目录，先让另一个程序待在前台，再用几种启动方式各转一张小图纸，转换期间每
几十毫秒看一次前台是谁、ODA 有没有可见窗口。每种方式打一行结果，最后写 JSON 报告。

    python scripts/oda_focus_probe.py --report oda-focus.json [--strict]

--strict：软件实际用的那种方式（SubprocessCadConverter）抢了前台或露了窗口就退出 1。
"""
from __future__ import annotations

import argparse
import json
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


# ---- 看前台 ----

def _mac_front() -> dict[str, str]:
    asn = subprocess.run(["lsappinfo", "front"], capture_output=True, text=True).stdout.strip()
    if not asn:
        return {}
    info = subprocess.run(["lsappinfo", "info", "-only", "name", asn], capture_output=True, text=True).stdout
    return {"front": info.strip()}


def _mac_oda_apps() -> list[str]:
    """lsappinfo 里所有 ODA 进程的类型（Foreground = Dock 里有图标，可被激活）。"""
    out = subprocess.run(["lsappinfo", "list"], capture_output=True, text=True).stdout
    found: list[str] = []
    block: list[str] = []
    for line in out.splitlines() + [""]:
        if line and not line[0].isspace() and block:
            text = "\n".join(block)
            if "ODA" in text:
                kind = next((part for part in text.split() if part.startswith("type=")), "")
                found.append(kind or "?")
            block = []
        if line:
            block.append(line)
    return found


_MAC_WINDOWS_SWIFT = r"""
import CoreGraphics
let opts = CGWindowListOption(arrayLiteral: .optionOnScreenOnly, .excludeDesktopElements)
if let list = CGWindowListCopyWindowInfo(opts, kCGNullWindowID) as? [[String: Any]] {
  for w in list {
    let owner = w[kCGWindowOwnerName as String] as? String ?? ""
    let layer = w[kCGWindowLayer as String] as? Int ?? 0
    if owner.contains("ODA") { print("\(owner) layer=\(layer)") }
  }
}
"""


def _mac_window_lister(work: Path) -> Callable[[], list[str]]:
    source = work / "oda_windows.swift"
    binary = work / "oda_windows"
    source.write_text(_MAC_WINDOWS_SWIFT, encoding="utf-8")
    built = subprocess.run(["swiftc", "-O", str(source), "-o", str(binary)], capture_output=True, text=True)
    if built.returncode != 0:
        print(f"swiftc failed, no window check: {built.stderr[-400:]}")
        return lambda: []
    return lambda: [line for line in subprocess.run([str(binary)], capture_output=True, text=True).stdout.splitlines() if line]


def _win_sampler() -> Callable[[], dict[str, Any]]:
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def exe_of(pid: int) -> str:
        handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return ""
        try:
            size = wintypes.DWORD(1024)
            buffer = ctypes.create_unicode_buffer(1024)
            if kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
                return Path(buffer.value).name
            return ""
        finally:
            kernel32.CloseHandle(handle)

    def sample() -> dict[str, Any]:
        visible: list[str] = []

        def callback(hwnd: int, _: int) -> bool:
            if user32.IsWindowVisible(hwnd):
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                name = exe_of(pid.value)
                if "ODA" in name.upper():
                    title = ctypes.create_unicode_buffer(256)
                    user32.GetWindowTextW(hwnd, title, 256)
                    visible.append(f"{name}:{title.value!r}")
            return True

        user32.EnumWindows(enum_proc(callback), 0)
        front = user32.GetForegroundWindow()
        pid = wintypes.DWORD()
        if front:
            user32.GetWindowThreadProcessId(front, ctypes.byref(pid))
        return {"front": exe_of(pid.value) if front else "", "windows": visible}

    return sample


class Watch:
    """转换期间后台不停采样，记下前台出现过谁、ODA 露过什么窗口。"""

    def __init__(self, sample: Callable[[], dict[str, Any]]) -> None:
        self.sample = sample
        self.fronts: list[str] = []
        self.windows: set[str] = set()
        self.kinds: set[str] = set()
        self.count = 0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True)

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                data = self.sample()
            except Exception as exc:  # noqa: BLE001 - probe only
                data = {"error": repr(exc)}
            self.count += 1
            front = str(data.get("front") or "")
            if not self.fronts or self.fronts[-1] != front:
                self.fronts.append(front)
            self.windows.update(data.get("windows") or [])
            self.kinds.update(data.get("kinds") or [])
            time.sleep(0.02)

    def __enter__(self) -> "Watch":
        self._thread.start()
        time.sleep(0.3)
        return self

    def __exit__(self, *_: object) -> None:
        time.sleep(0.5)
        self._stop.set()
        self._thread.join()

    def stole(self) -> bool:
        return any("ODA" in front.upper() for front in self.fronts)


# ---- 各种启动方式 ----

def _convert_with(runner: Callable[[list[str]], None], sample_dxf: Path, work: Path, version: str) -> bool:
    """按 SubprocessCadConverter._run 的参数格式转一张图：DXF → DWG。"""
    in_dir = Path(tempfile.mkdtemp(prefix="in-", dir=work))
    out_dir = Path(tempfile.mkdtemp(prefix="out-", dir=work))
    shutil.copy2(sample_dxf, in_dir / sample_dxf.name)
    runner([str(in_dir), str(out_dir), version, "DWG", "0", "1"])
    produced = out_dir / f"{sample_dxf.stem}.dwg"
    return produced.is_file() and produced.read_bytes()[:4] == b"AC10"


def _mac_variants(executable: Path, work: Path) -> dict[str, Callable[[list[str]], None]]:
    app = next(parent for parent in executable.parents if parent.suffix == ".app")

    def via_open(flags: list[str], bundle: Path) -> Callable[[list[str]], None]:
        return lambda args: subprocess.run(["open", "-n", *flags, "-W", "-a", str(bundle), "--args", *args],
                                           check=True, timeout=180, capture_output=True)

    def patched(key: str) -> Path:
        copy = work / f"agent-{key}" / app.name
        shutil.copytree(app, copy, symlinks=True)
        info_path = copy / "Contents" / "Info.plist"
        with info_path.open("rb") as handle:
            info = plistlib.load(handle)
        info[key] = True
        with info_path.open("wb") as handle:
            plistlib.dump(info, handle)
        signed = subprocess.run(["codesign", "--force", "--deep", "--sign", "-", str(copy)], capture_output=True, text=True)
        print(f"codesign {key}: rc={signed.returncode} {signed.stderr.strip()[-300:]}")
        return copy

    def direct(args: list[str]) -> None:
        subprocess.run([str(executable), *args], check=True, timeout=180, capture_output=True)

    def app_code(args: list[str]) -> None:
        from core.cad_translation import SubprocessCadConverter

        converter = SubprocessCadConverter(executable, timeout=180)
        sample = Path(args[0]) / next(iter(os.listdir(args[0])))
        converter.dxf_to_dwg(sample, Path(args[1]) / f"{sample.stem}.dwg")

    return {
        "app_code": app_code,
        "open -g": via_open(["-g"], app),
        "open -g -j": via_open(["-g", "-j"], app),
        "LSUIElement copy, open -g -j": via_open(["-g", "-j"], patched("LSUIElement")),
        "LSBackgroundOnly copy, open -g -j": via_open(["-g", "-j"], patched("LSBackgroundOnly")),
        "direct exec": direct,
    }


def _win_variants(executable: Path) -> dict[str, Callable[[list[str]], None]]:
    def plain(args: list[str]) -> None:
        subprocess.run([str(executable), *args], check=True, timeout=180, capture_output=True)

    def hidden(args: list[str]) -> None:
        info = subprocess.STARTUPINFO()
        info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        info.wShowWindow = 0  # SW_HIDE
        subprocess.run([str(executable), *args], check=True, timeout=180, capture_output=True,
                       startupinfo=info, creationflags=subprocess.CREATE_NO_WINDOW)

    def app_code(args: list[str]) -> None:
        from core.cad_translation import SubprocessCadConverter

        converter = SubprocessCadConverter(executable, timeout=180)
        sample = Path(args[0]) / next(iter(os.listdir(args[0])))
        converter.dxf_to_dwg(sample, Path(args[1]) / f"{sample.stem}.dwg")

    return {"app_code": app_code, "plain": plain, "SW_HIDE + CREATE_NO_WINDOW": hidden}


def _bring_other_app_forward() -> None:
    if sys.platform == "darwin":
        subprocess.run(["open", "-a", "TextEdit"], check=False)
        time.sleep(3)
        subprocess.run(["osascript", "-e", 'tell application "TextEdit" to activate'], check=False, timeout=20)
        time.sleep(1)
    else:
        subprocess.Popen(["notepad.exe"])
        time.sleep(2)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", default="oda-focus.json")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--rounds", type=int, default=2)
    options = parser.parse_args()
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    os.environ["TRANSLATOR_APP_DATA_DIR"] = tempfile.mkdtemp(prefix="oda-focus-")
    from core import oda_component_install as oda
    from core.cad_translation import DWG_DEFAULT_OUTPUT

    info = oda.install()
    executable = oda.installed_executable()
    assert executable is not None
    print(f"ODA installed: {info}")
    work = Path(tempfile.mkdtemp(prefix="oda-focus-work-"))
    sample = work / "focus-sample.dxf"
    sample.write_text(oda._SAMPLE_DXF, encoding="ascii")

    if sys.platform == "darwin":
        windows = _mac_window_lister(work)

        def sample_fn() -> dict[str, Any]:
            return {**_mac_front(), "windows": windows(), "kinds": _mac_oda_apps()}

        variants = _mac_variants(executable, work)
    else:
        sample_fn = _win_sampler()
        variants = _win_variants(executable)

    _bring_other_app_forward()
    print(f"before: {sample_fn()}")
    results: list[dict[str, Any]] = []
    for name, runner in variants.items():
        for round_no in range(options.rounds):
            _bring_other_app_forward()
            started = time.monotonic()
            error = ""
            with Watch(sample_fn) as watch:
                try:
                    ok = _convert_with(runner, sample, work, DWG_DEFAULT_OUTPUT)
                except Exception as exc:  # noqa: BLE001 - probe only
                    ok, error = False, repr(exc)[-400:]
            row = {
                "variant": name, "round": round_no, "converted": ok, "error": error,
                "seconds": round(time.monotonic() - started, 2), "samples": watch.count,
                "stole_front": watch.stole(), "fronts": watch.fronts,
                "oda_windows": sorted(watch.windows), "oda_app_types": sorted(watch.kinds),
            }
            results.append(row)
            print(json.dumps(row, ensure_ascii=False))
    Path(options.report).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    app_rows = [row for row in results if row["variant"] == "app_code"]
    bad = [row for row in app_rows if not row["converted"] or row["stole_front"] or row["oda_windows"]]
    print("APP CODE:", "BAD" if bad else "OK (no focus steal, no window)")
    return 1 if options.strict and bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
