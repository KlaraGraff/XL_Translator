"""架构规矩的把关：翻译工序只住在统一核心里（AGENTS.md「Translation steps」、docs/ARCHITECTURE.md「统一翻译核心」）。

统一核心（core/translation_core/）以外的代码不直接调用规则模块（rules_*.py）：规则由核心按
registry.py 的登记去调，执行器和格式插件只取文字、做只跟格式有关的决定、写回。

现在还直接用着规则模块的地方记在下面的名单里（都是搬进核心时留下的）。名单只许减少：
新增一处会让这个测试失败。真要从核心外面用一个规则函数，先想清楚它是不是该登记成一道工序；
确实只是共用的小工具（不是工序）时，把它挪到 core/translation_core/ 之外的普通模块，或者在这里
加一行并在 PR 里写明原因。
"""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIRS = ("core", "api", "adapters", "cli", "engines", "translator_adapter", "agent")
TOP_FILES = ("settings.py", "settings_migrations.py", "config.py", "app_meta.py")

# 文件 → 允许从 core.translation_core.rules_* 引入的名字。只许减少。
ALLOWED: dict[str, set[str]] = {
    "core/adapter_runner.py": {"rules_units.mask_protected", "rules_units.unmask_protected"},
    "core/task_runner.py": {
        "rules_memory.final_text",
        "rules_memory.store_pairs",
        "rules_memory.write_memory_safely",
        "rules_task.ResidualRepairOutcome",
    },
    "core/word_task_runner.py": {
        "rules_memory.final_text",
        "rules_memory.store_pairs",
        "rules_memory.write_memory_safely",
        "rules_task.ResidualRepairOutcome",
    },
}


def _rule_imports(path: Path) -> set[str]:
    found: set[str] = set()
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            module = node.module
            if module.startswith("core.translation_core.rules_"):
                short = module.rsplit(".", 1)[1]
                found.update(f"{short}.{alias.name}" for alias in node.names)
            elif module == "core.translation_core":
                found.update(f"{alias.name}.*" for alias in node.names if alias.name.startswith("rules_"))
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("core.translation_core.rules_"):
                    found.add(alias.name.rsplit(".", 1)[1] + ".*")
    return found


def _business_files() -> list[Path]:
    files = [ROOT / name for name in TOP_FILES if (ROOT / name).exists()]
    for folder in SOURCE_DIRS:
        base = ROOT / folder
        if base.exists():
            files.extend(p for p in base.rglob("*.py") if "translation_core" not in p.parts and "__pycache__" not in p.parts)
    return files


def test_rule_modules_are_only_called_by_the_core():
    extra: list[str] = []
    still_used: dict[str, set[str]] = {}
    for path in _business_files():
        rel = path.relative_to(ROOT).as_posix()
        used = _rule_imports(path)
        if used:
            still_used[rel] = used
        for name in sorted(used - ALLOWED.get(rel, set())):
            extra.append(f"{rel} 新引入了 core.translation_core.{name}")
    assert not extra, (
        "统一核心以外不直接调用规则模块：新工序登记到 core/translation_core/registry.py，由核心去调。\n"
        + "\n".join(extra)
    )
    stale = {
        rel: sorted(names - still_used.get(rel, set()))
        for rel, names in ALLOWED.items()
        if names - still_used.get(rel, set())
    }
    assert not stale, f"名单里这些已经不用了，请从 ALLOWED 删掉（名单只许减少）：{stale}"


def test_every_rule_module_is_wired_into_the_core():
    """rules_*.py 里新加的模块必须被核心自己用到（登记表或主流程），不能是没人接的孤儿。"""
    core = ROOT / "core" / "translation_core"
    others = {p.name: p.read_text(encoding="utf-8") for p in core.glob("*.py")}
    orphans = []
    for path in core.glob("rules_*.py"):
        stem = path.stem
        if not any(stem in text for name, text in others.items() if name != path.name):
            orphans.append(path.name)
    assert not orphans, f"这些规则模块没有被统一核心引用：{orphans}。在 registry.py 登记它的规则。"
