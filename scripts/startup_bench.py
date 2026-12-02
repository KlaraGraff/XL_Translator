"""Measure how long the translation engine takes to become usable (work package 1.9).

The desktop shell does not show its window until the engine has printed its
handshake line and answered ``/health`` (``spawn_sidecar`` in
``src-tauri/src/main.rs``), and the home page then makes a handful of requests
before it can fill in.  So for each launch this records, from the moment the
process is started:

* ``handshake`` – the ``PORT=… TOKEN=…`` line arrived (imports done, app built);
* ``health``    – ``/health`` answered, i.e. the window is allowed to appear;
* ``first_screen`` – the requests the home page makes on start all answered.

Two kinds of launch:

* ``cold`` – the engine folder is copied to a new place first, so the system's
  security scan and the file cache see files they have not seen before
  (``--purge`` also empties the macOS file cache with ``sudo purge``).
* ``warm`` – the same folder launched again; one unrecorded launch first.

App data is isolated in a temporary folder.  The result is printed as JSON
and, with ``--output``, written to a file.

    python scripts/startup_bench.py --executable path/to/translator-sidecar --runs 5
    python scripts/startup_bench.py --source --runs 5          # run from the checkout
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# What the home page asks for when it first appears (ui/src/app.ts main(),
# ui/src/views/home.ts fillReady(), ui/src/model-pill.ts, update-controller.ts).
FIRST_SCREEN_PATHS = (
    "/api/settings",
    "/api/surfaces",
    "/api/models/roles",
    "/api/tm/language-pairs",
    "/api/tm/entries?lang_pair=zh-en&keyword=&page=1&page_size=1&entry_filter=all",
    "/api/plugins/cad",
    "/api/updates/state",
)
STEP_TIMEOUT_SECONDS = 120.0


def _get(port: int, token: str, path: str, timeout: float = 30.0) -> int:
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}", headers={"X-Translator-Token": token}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        response.read()
        return response.status


def _wait_health(port: int, token: str, deadline: float) -> None:
    while time.monotonic() < deadline:
        try:
            if _get(port, token, "/health", timeout=2.0) == 200:
                return
        except Exception:  # noqa: BLE001, S110 - not up yet（启动期间连不上是正常的，接着等）
            pass
        time.sleep(0.01)
    raise TimeoutError("engine did not pass /health in time")


def _stop(process: subprocess.Popen, port: int | None, token: str | None) -> None:
    if port and token:
        try:
            request = urllib.request.Request(
                f"http://127.0.0.1:{port}/api/system/shutdown",
                method="POST",
                headers={"X-Translator-Token": token},
            )
            urllib.request.urlopen(request, timeout=5.0).read()
        except Exception:  # noqa: BLE001, S110 - fall through to terminate（关机请求失败时下面直接结束进程）
            pass
    try:
        process.wait(timeout=30.0)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=10.0)


def launch_once(command: list[str], cwd: Path, extra_env: dict[str, str]) -> dict[str, float]:
    """Start the engine once and return the three timings in seconds."""
    with tempfile.TemporaryDirectory(prefix="translator-startup-bench-") as app_data:
        env = os.environ.copy()
        env.update(extra_env)
        env["TRANSLATOR_APP_DATA_DIR"] = app_data
        env["PYTHONUNBUFFERED"] = "1"
        started = time.monotonic()
        process = subprocess.Popen(
            command,
            cwd=str(cwd),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        port = token = None
        try:
            line_box: list[str] = []
            reader = threading.Thread(
                target=lambda: line_box.append(process.stdout.readline() if process.stdout else ""),
                daemon=True,
            )
            reader.start()
            reader.join(STEP_TIMEOUT_SECONDS)
            line = line_box[0] if line_box else ""
            handshake = time.monotonic() - started
            for part in line.split():
                if part.startswith("PORT="):
                    port = int(part[5:])
                elif part.startswith("TOKEN="):
                    token = part[6:]
            if not port or not token:
                raise RuntimeError(f"no handshake from engine: {line!r}")
            _wait_health(port, token, started + STEP_TIMEOUT_SECONDS)
            health = time.monotonic() - started
            with ThreadPoolExecutor(max_workers=len(FIRST_SCREEN_PATHS)) as pool:
                statuses = list(pool.map(lambda p: _get(port, token, p), FIRST_SCREEN_PATHS))
            first_screen = time.monotonic() - started
            if any(status != 200 for status in statuses):
                raise RuntimeError(f"first-screen request failed: {statuses}")
            return {"handshake": handshake, "health": health, "first_screen": first_screen}
        finally:
            _stop(process, port, token)


def _summary(samples: list[dict[str, float]]) -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    for key in ("handshake", "health", "first_screen"):
        values = [sample[key] for sample in samples]
        out[key] = {
            "median": round(statistics.median(values), 3),
            "min": round(min(values), 3),
            "max": round(max(values), 3),
        }
    return out


def run(args: argparse.Namespace) -> dict:
    extra_env = {}
    for item in args.env or []:
        name, _, value = item.partition("=")
        extra_env[name] = value

    if args.source:
        command = [sys.executable, "-m", "api.launcher"]
        cwd = ROOT
        source_dir = None
    else:
        executable = args.executable.resolve()
        source_dir = executable.parent
        command = [str(executable)]
        cwd = source_dir

    result: dict = {
        "platform": f"{platform.system()} {platform.release()} {platform.machine()}",
        "mode": "source" if args.source else "frozen",
        "runs": args.runs,
        "env": extra_env,
        "cold": [],
        "warm": [],
    }

    if source_dir is not None and args.cold:
        for index in range(args.runs):
            with tempfile.TemporaryDirectory(prefix="translator-startup-copy-") as copy_root:
                target = Path(copy_root) / f"engine-{index}"
                shutil.copytree(source_dir, target, symlinks=True)
                if args.purge and sys.platform == "darwin":
                    subprocess.run(["sudo", "purge"], check=False)
                sample = launch_once([str(target / Path(command[0]).name)], target, extra_env)
            print(f"cold {index + 1}: {sample}", file=sys.stderr, flush=True)
            result["cold"].append(sample)

    launch_once(command, cwd, extra_env)  # warm-up, not recorded
    for index in range(args.runs):
        sample = launch_once(command, cwd, extra_env)
        print(f"warm {index + 1}: {sample}", file=sys.stderr, flush=True)
        result["warm"].append(sample)

    result["summary"] = {
        kind: _summary(result[kind]) for kind in ("cold", "warm") if result[kind]
    }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--executable", type=Path, help="packaged engine (translator-sidecar[.exe])")
    target.add_argument("--source", action="store_true", help="run api.launcher from this checkout")
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--cold", action="store_true", help="also measure launches from a fresh copy")
    parser.add_argument("--purge", action="store_true", help="macOS: empty the file cache before each cold launch")
    parser.add_argument("--env", action="append", help="NAME=VALUE passed to the engine")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(args)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    print(text)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
