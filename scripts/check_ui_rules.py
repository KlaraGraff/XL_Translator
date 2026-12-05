#!/usr/bin/env python3
"""界面规范检查：样式里不写死数值、页面里不另写弹窗和动画。规范见 docs/UI_DESIGN.md。

查两类（每个样式文件分别数）：
- 写死的数值，应该用 ui/src/styles/tokens.css 的档位：
  color     颜色（#rrggbb、rgb()、hsl()）
  duration  过渡和动画的时长（120ms、.6s）
  weight    字重数字（font-weight: 600）
- 页面自己另写的一套，应该用 ui/src/components.ts 的共用件和 app.css 的共用动画：
  keyframes 页面样式里自己定义的 @keyframes
  backdrop  页面样式里自己铺满窗口的遮罩（position: fixed 加 inset: 0）

另查一条界面代码（ui/src 下的 .ts，不看名单，有就报红）：
- 导入导出图标：按钮文字以「导入」开头的图标必须是 down（箭头进框），以「导出」开头的必须是 upload
  （箭头出框），全软件同一种画法（记忆库、设置、我的规则、任务详情、复核译文）。

做法是「只许减少」：现有的数量记在 scripts/ui_rules_baseline.json，哪个文件的哪一类比名单多了就报红。
改少了不会报红；顺手运行 `python scripts/check_ui_rules.py --update` 把名单收紧。
新文件没有名单，一处都不许有。确实需要一个新数值时，先到 tokens.css 加一档并在 docs/UI_DESIGN.md 登记。

用法：python scripts/check_ui_rules.py [--update]
退出码：0 通过，1 有新增。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "ui" / "src"
BASELINE = ROOT / "scripts" / "ui_rules_baseline.json"
TOKENS = "ui/src/styles/tokens.css"
SHARED = "ui/src/styles/app.css"  # 共用件的样式：可以有共用动画和遮罩，数值同样要用档位

COMMENT = re.compile(r"/\*.*?\*/", re.S)
COLOR = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?)\(")
DURATION_DECL = re.compile(r"(?:transition|animation)(?:-duration|-delay)?\s*:[^;{}]*", re.I)
DURATION = re.compile(r"(?<![\w.-])(?:\d+\.?\d*|\.\d+)m?s\b")
WEIGHT = re.compile(r"font-weight\s*:\s*\d{3}\b", re.I)
KEYFRAMES = re.compile(r"@keyframes\s")
RULE = re.compile(r"\{([^{}]*)\}")

LABELS = {
    "color": "写死的颜色（用 tokens.css 的颜色档位）",
    "duration": "写死的动画时长（用 --t-fast / --t-base / --t-page / --t-slow）",
    "weight": "写死的字重（用 --fw-*）",
    "keyframes": "页面自己定义的动画（用 app.css 的共用动画，或加到共用件里）",
    "backdrop": "页面自己铺的遮罩（用 components.ts 的 openModal）",
}


def count_file(path: Path, rel: str) -> dict[str, int]:
    css = COMMENT.sub("", path.read_text(encoding="utf-8"))
    counts = {
        "color": len(COLOR.findall(css)),
        "duration": sum(len(DURATION.findall(decl)) for decl in DURATION_DECL.findall(css)),
        "weight": len(WEIGHT.findall(css)),
    }
    if rel != SHARED:
        counts["keyframes"] = len(KEYFRAMES.findall(css))
        counts["backdrop"] = sum(
            1 for body in RULE.findall(css)
            if re.search(r"position\s*:\s*fixed", body) and re.search(r"inset\s*:\s*0\b", body)
        )
    return {key: value for key, value in counts.items() if value}


IO_ICONS = {"导入": "down", "导出": "upload"}
_LABEL = r'label\s*:\s*t\(\s*"(导入|导出)[^"]*"\s*\)'
_ICON = r'icon\s*:\s*"([\w-]+)"'
IO_LABEL_FIRST = re.compile(_LABEL + r"[^{}]*?" + _ICON)
IO_ICON_FIRST = re.compile(_ICON + r"[^{}]*?" + _LABEL)


def check_io_icons() -> list[str]:
    """按钮文字以「导入」「导出」开头时，图标必须是对应的那个（同一个对象字面量里，不跨大括号）。"""
    problems: list[str] = []
    for path in sorted(UI.rglob("*.ts")):
        source = path.read_text(encoding="utf-8")
        rel = path.relative_to(ROOT).as_posix()
        found: list[tuple[int, str, str]] = []
        for match in IO_LABEL_FIRST.finditer(source):
            found.append((match.start(), match.group(1), match.group(2)))
        for match in IO_ICON_FIRST.finditer(source):
            found.append((match.start(), match.group(2), match.group(1)))
        for start, verb, icon_name in found:
            want = IO_ICONS[verb]
            if icon_name != want:
                line = source.count("\n", 0, start) + 1
                problems.append(f"{rel}:{line}: 「{verb}」按钮的图标是 {icon_name}，应为 {want}（导入用箭头进框 down，导出用箭头出框 upload）")
    return problems


def scan() -> dict[str, dict[str, int]]:
    result: dict[str, dict[str, int]] = {}
    for path in sorted(UI.rglob("*.css")):
        rel = path.relative_to(ROOT).as_posix()
        if rel == TOKENS:
            continue
        counts = count_file(path, rel)
        if counts:
            result[rel] = counts
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--update", action="store_true", help="把名单改成现在的数量（只在数量减少后用）")
    args = parser.parse_args()
    now = scan()
    if args.update:
        BASELINE.write_text(json.dumps(now, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"已写入 {BASELINE.relative_to(ROOT)}。")
        return 0
    base: dict[str, dict[str, int]] = json.loads(BASELINE.read_text(encoding="utf-8")) if BASELINE.exists() else {}
    problems: list[str] = []
    fewer = 0
    for rel, counts in now.items():
        for kind, value in counts.items():
            allowed = base.get(rel, {}).get(kind, 0)
            if value > allowed:
                problems.append(f"{rel}: {LABELS[kind]}：名单里 {allowed} 处，现在 {value} 处")
            elif value < allowed:
                fewer += 1
    for rel, counts in base.items():
        for kind, allowed in counts.items():
            if now.get(rel, {}).get(kind, 0) < allowed:
                fewer += 0 if rel in now and kind in now[rel] else 1
    io_problems = check_io_icons()
    for problem in problems + io_problems:
        print(problem)
    total = sum(sum(c.values()) for c in now.values())
    print(f"样式文件 {len(now)} 个里共有 {total} 处记在名单上，新增 {len(problems)} 类。规范见 docs/UI_DESIGN.md。")
    if fewer and not problems:
        print(f"有 {fewer} 类比名单少了：运行 python scripts/check_ui_rules.py --update 收紧名单。")
    return 1 if problems or io_problems else 0


if __name__ == "__main__":
    sys.exit(main())
