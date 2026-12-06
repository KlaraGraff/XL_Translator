"""扩展协议第 2 版（细则 10.3 第 5.4 步）：翻译单元加可选的块（``block``）和上级（``parent``），
类型用一张词表。第 1 版的扩展照常能用；``adapter test`` 对第 1 版、第 2 版的样例都通过。"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from cli.adapter_commands import TEMPLATE_DIR, check_adapter, new_adapter
from core.format_adapter import SUPPORTED_ADAPTER_API_VERSIONS, AdapterManifest
from core.review_context import contexts_by_block, neighbour_contexts, sent_blocks
from core.translation_core.rules_text import review_neighbours
from translator_adapter import ADAPTER_API_VERSION, TextUnit


def test_the_app_takes_both_versions() -> None:
    assert ADAPTER_API_VERSION == 2
    assert SUPPORTED_ADAPTER_API_VERSIONS == (1, 2)
    manifest = json.loads((TEMPLATE_DIR / "adapter.json").read_text(encoding="utf-8"))
    assert manifest["adapter_api_version"] == 2
    for version in (1, 2):
        assert AdapterManifest.model_validate({**manifest, "adapter_api_version": version}).adapter_api_version == version
    with pytest.raises(ValueError):
        AdapterManifest.model_validate({**manifest, "adapter_api_version": 3})


def test_block_and_parent_go_through_json_and_a_version_1_unit_has_none() -> None:
    unit = TextUnit("L1", "Bonjour", kind="cell", block="slide-2", parent="deck")
    again = TextUnit.from_dict(json.loads(json.dumps(unit.to_dict())))
    assert (again.block, again.parent, again.kind) == ("slide-2", "deck", "table_cell")
    old = TextUnit.from_dict({"id": "L1", "text": "Bonjour", "kind": "paragraph"})
    assert (old.block, old.parent) == ("", "")


def _copy_as_version_1(tmp_path: Path) -> Path:
    """模板改回第 1 版的写法：清单写 1，取字时不给块。"""
    directory = tmp_path / "v1-format"
    new_adapter("v1-format", directory)
    manifest = json.loads((directory / "adapter.json").read_text(encoding="utf-8"))
    manifest["adapter_api_version"] = 1
    (directory / "adapter.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    source = (directory / "adapter.py").read_text(encoding="utf-8")
    assert '                block=key.split(".", 1)[0],\n' in source
    (directory / "adapter.py").write_text(source.replace('                block=key.split(".", 1)[0],\n', ""),
                                          encoding="utf-8")
    return directory


def test_adapter_test_passes_the_samples_of_both_versions(tmp_path: Path) -> None:
    v2 = tmp_path / "v2-format"
    new_adapter("v2-format", v2)
    for directory in (v2, _copy_as_version_1(tmp_path)):
        report = check_adapter(directory)
        assert report.ok, (directory.name, report.problems)
        assert report.runs and all(run.modes == {"translation_only": "ok", "bilingual": "ok"} for run in report.runs)


def test_the_template_puts_each_entry_in_the_block_of_its_key(tmp_path: Path) -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location("template_adapter", TEMPLATE_DIR / "adapter.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    sample = tmp_path / "inventory.myfmt"
    shutil.copy(TEMPLATE_DIR / "samples" / "inventory.myfmt", sample)
    units = module.extract(str(sample))
    assert [(unit.context, unit.block) for unit in units][:3] == [
        ("app.name", "app"), ("app.welcome", "app"), ("items.count", "items"),
    ]


# ── 块在核心里的用处：复查时附带的前后文只从同一块里取（R3.2） ──────────────────────


TEXTS = ["Titre", "Premier point", "Deuxième point", "Autre diapositive", "Encore"]


def test_without_blocks_the_review_context_is_the_old_one() -> None:
    assert contexts_by_block(TEXTS, {}) == neighbour_contexts(TEXTS)
    assert contexts_by_block(TEXTS, {text: "" for text in TEXTS}) == neighbour_contexts(TEXTS)


def test_with_blocks_neighbours_stay_in_their_block() -> None:
    blocks = {"Titre": "s1", "Premier point": "s1", "Deuxième point": "s1", "Autre diapositive": "s2", "Encore": "s2"}
    contexts = contexts_by_block(TEXTS, blocks)
    assert "Autre diapositive" not in contexts["Deuxième point"]
    assert "Deuxième point" not in contexts["Autre diapositive"]
    assert contexts["Autre diapositive"] == "后面：Encore"


def test_the_core_rule_reads_the_blocks_of_the_units() -> None:
    units = [TextUnit(str(i), text, block="s1" if i < 3 else "s2") for i, text in enumerate(TEXTS)]
    units.append(TextUnit("dup", "Titre", block="s2"))  # 同一句在另一块再出现：按第一次出现的那块
    sent = {unit.id: unit.text for unit in units}
    assert sent_blocks(units, sent)["Titre"] == "s1"
    job = SimpleNamespace(units=units, sent=sent, texts=list(dict.fromkeys(sent.values())), review_contexts=None)
    review_neighbours(job)  # type: ignore[arg-type]
    assert job.review_contexts == contexts_by_block(TEXTS, {t: ("s1" if i < 3 else "s2") for i, t in enumerate(TEXTS)})
    plain = SimpleNamespace(units=[TextUnit(str(i), t) for i, t in enumerate(TEXTS)],
                            sent={str(i): t for i, t in enumerate(TEXTS)}, texts=TEXTS, review_contexts=None)
    review_neighbours(plain)  # type: ignore[arg-type]
    assert plain.review_contexts == neighbour_contexts(TEXTS)
