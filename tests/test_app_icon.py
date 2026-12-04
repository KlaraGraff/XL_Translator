"""The app icon files stay in step with their sources and the bundle config."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ICONS = ROOT / "src-tauri" / "icons"
ICON_DOC = ICONS / "Translator.icon"


def _bundle_icons() -> list[str]:
    conf = json.loads(
        (ROOT / "src-tauri" / "tauri.conf.json").read_text(encoding="utf-8")
    )
    return conf["bundle"]["icon"]


def test_bundle_lists_every_platform_icon_and_they_exist():
    listed = _bundle_icons()
    for required in ("icons/icon.icns", "icons/icon.ico", "icons/Assets.car"):
        assert required in listed
    for rel in listed:
        assert (ROOT / "src-tauri" / rel).exists(), rel


def test_icon_composer_document_is_complete():
    doc = json.loads((ICON_DOC / "icon.json").read_text(encoding="utf-8"))
    names = [layer["image-name"] for g in doc["groups"] for layer in g["layers"]]
    assert names
    for name in names:
        assert (ICON_DOC / "Assets" / name).is_file(), name
    appearances = {s.get("appearance") for s in doc["fill-specializations"]}
    assert appearances == {None, "dark", "tinted"}


def test_window_mark_is_the_small_drawing():
    small = (ROOT / "assets" / "branding" / "app-icon-small.svg").read_bytes()
    assert (ROOT / "ui" / "src" / "assets" / "brand-mark.svg").read_bytes() == small


def test_raster_icons_have_every_size():
    ico = Image.open(ICONS / "icon.ico")
    assert {16, 24, 32, 48, 256} <= {w for w, _ in ico.info["sizes"]}
    icns = Image.open(ICONS / "icon.icns")
    assert (1024, 1024) in {s[:2] for s in icns.info["sizes"]} or icns.size == (
        1024,
        1024,
    )
    for name, size in {
        "32x32.png": 32,
        "128x128.png": 128,
        "128x128@2x.png": 256,
        "icon.png": 512,
    }.items():
        assert Image.open(ICONS / name).size == (size, size)


def test_svg_sources_match_the_generator():
    pytest.importorskip("numpy")
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "app_icon" / "wen_to_a_mark.py"),
            "--check",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def test_compiled_assets_car_matches_the_icon_document():
    """Assets.car is compiled from Translator.icon on a Mac and committed."""
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "app_icon" / "icon_source_hash.py"),
            "--check",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout
