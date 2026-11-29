"""scripts/live_model_smoke.py: what counts as a translation, and the no-key skip."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("live_model_smoke", ROOT / "scripts" / "live_model_smoke.py")
smoke = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(smoke)


def test_a_french_line_counts_as_a_translation():
    assert smoke._translated("钢筋混凝土", "béton armé")


def test_the_source_an_empty_line_or_leftover_chinese_do_not():
    assert not smoke._translated("钢筋混凝土", "钢筋混凝土")
    assert not smoke._translated("钢筋混凝土", "  ")
    assert not smoke._translated("钢筋混凝土", "béton 钢筋")


def test_without_a_key_the_check_skips_and_passes(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)

    assert smoke.main() == 0
    assert "skipped" in capsys.readouterr().out


def test_the_default_model_is_the_cheapest_haiku():
    assert smoke.DEFAULT_MODEL == "claude-haiku-5-5"
