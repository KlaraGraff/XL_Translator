"""「我的规则」的数据：规则包、规则、匹配方式（细则 10.8，工作包 6.1）。

规则只是数据。种类是我们写的程序（``session`` 里五种处理），用户填的只是「认哪种写法」和
「怎么处理」。这里只管读写、校验和把匹配条件编成正则；不碰翻译。

文件格式（规则库文件和导出的 ``.xltrules`` 一样）::

    {"format": "xltrules", "version": 1, "packs": [
        {"id": "...", "name": "我的规则", "enabled": true, "imported": false, "imported_at": "",
         "rules": [
            {"id": "...", "name": "料号", "kind": "protect", "enabled": true,
             "match": {"mode": "pattern", "value": "KX-####"},
             "when": {"target_langs": [], "surfaces": [], "presets": [], "paths": []},
             "requirement": "", "expect": {"mode": "regex", "value": ""}, "hint": "",
             "exempt": []}
         ]}
    ]}

以后只加字段、不改字段：读到不认识的字段保留不动，缺的字段按默认值补（AGENTS.md 旧数据兼容）。
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import PurePath
from typing import Any

try:  # 只用来查正则的结构，判断会不会卡住；3.11 起叫 re._parser
    from re import _parser as sre_parse  # type: ignore[attr-defined]
except ImportError:  # pragma: no cover - 旧版 Python
    import sre_parse  # type: ignore[no-redef]

FORMAT_NAME = "xltrules"
FORMAT_VERSION = 1
FILE_SUFFIX = ".xltrules"

#: 五种规则（一期）。替换（replace）在二期。
KIND_KEEP = "keep"  # 保留原文：整段不翻译
KIND_PROTECT = "protect"  # 保护片段：匹配的片段保持不变
KIND_REQUIRE = "require"  # 附加要求：命中时向模型附加一条要求
KIND_CHECK = "check"  # 核对：翻译后核对，不符合时请模型复查、仍不符合的标记需复核
KIND_EXEMPT = "exempt"  # 免于复核：不因指定检查标记需复核
KINDS: tuple[str, ...] = (KIND_KEEP, KIND_PROTECT, KIND_REQUIRE, KIND_CHECK, KIND_EXEMPT)

#: 几条规则同时命中同一段文字时，更保守的先处理（细则 10.8 第四条）。附加要求不和别的冲突，排最后。
KIND_PRIORITY: dict[str, int] = {KIND_KEEP: 0, KIND_PROTECT: 1, KIND_CHECK: 2, KIND_EXEMPT: 3, KIND_REQUIRE: 4}

MODE_CONTAINS = "contains"  # 包含
MODE_EQUALS = "equals"  # 完全相同
MODE_PATTERN = "pattern"  # 格式匹配：# 一位数字，@ 一个字母，* 任意字符
MODE_REGEX = "regex"  # 正则表达式（高级）
MODES: tuple[str, ...] = (MODE_CONTAINS, MODE_EQUALS, MODE_PATTERN, MODE_REGEX)

#: 免于复核能放行的检查（只放行意思层面的检查，结构保证不能放行，细则 10.8 第四条）。
EXEMPT_SAME = "same_as_source"  # 译文与原文相同
EXEMPT_RESIDUAL = "residual"  # 残留原文
EXEMPT_NUMBERS = "numbers"  # 数字不一致
EXEMPT_CHECKS: tuple[str, ...] = (EXEMPT_SAME, EXEMPT_RESIDUAL, EXEMPT_NUMBERS)

#: 核对的两种要求：译文里必须有 / 不能有。
EXPECT_PRESENT = "present"
EXPECT_ABSENT = "absent"

#: 长度上限：防止一个包把内存撑爆，也防止一条正则太长难以判断。
MAX_RULES_PER_PACK = 500
MAX_PACKS = 50
MAX_VALUE_CHARS = 300
MAX_TEXT_CHARS = 500
MAX_NAME_CHARS = 60


class RuleError(ValueError):
    """规则写得不对：``field`` 是哪一项，``message`` 是给用户看的一句话。"""

    def __init__(self, message: str, *, field: str = "", rule_name: str = "") -> None:
        super().__init__(message)
        self.message = message
        self.field = field
        self.rule_name = rule_name


def new_id() -> str:
    return uuid.uuid4().hex[:12]


@dataclass
class Match:
    mode: str = MODE_CONTAINS
    value: str = ""
    #: 不区分大小写（默认区分：KX-2041 和 kx-2041 不是同一种写法）。
    ignore_case: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {"mode": self.mode, "value": self.value, "ignore_case": self.ignore_case}

    @classmethod
    def from_dict(cls, raw: Any) -> Match:
        raw = raw if isinstance(raw, dict) else {}
        return cls(
            mode=str(raw.get("mode") or MODE_CONTAINS),
            value=str(raw.get("value") or ""),
            ignore_case=bool(raw.get("ignore_case", False)),
        )

    @property
    def empty(self) -> bool:
        return not self.value.strip()


@dataclass
class When:
    """适用范围。空列表表示不限。

    ``paths``：生效范围（「按要求重译」12-06 加）——文件路径里某一段含这个名字（文件夹名或文件名，
    不分大小写）才用，和记忆库词条的「生效范围」一样。没填 = 以前的行为（所有文件都用）。"""

    target_langs: list[str] = field(default_factory=list)
    surfaces: list[str] = field(default_factory=list)
    presets: list[str] = field(default_factory=list)
    paths: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "target_langs": list(self.target_langs), "surfaces": list(self.surfaces), "presets": list(self.presets),
        }
        if self.paths:
            # 没填时不写这一项：旧规则存出来、导出的 .xltrules 和以前一字不差。
            data["paths"] = list(self.paths)
        return data

    @classmethod
    def from_dict(cls, raw: Any) -> When:
        raw = raw if isinstance(raw, dict) else {}

        def strings(key: str) -> list[str]:
            value = raw.get(key)
            if not isinstance(value, list):
                return []
            return [str(item).strip() for item in value if str(item or "").strip()]

        return cls(strings("target_langs"), strings("surfaces"), strings("presets"), strings("paths"))

    def holds(self, *, target_lang: str, surface: str, preset: str, file_paths: Iterable[object] | None = None) -> bool:
        if self.target_langs and _lang_base(target_lang) not in {_lang_base(lang) for lang in self.target_langs}:
            return False
        if self.surfaces and surface not in self.surfaces:
            return False
        if self.presets and preset not in self.presets:
            return False
        if self.paths and not path_in_scope(self.paths, file_paths or ()):
            return False
        return True


def path_in_scope(scopes: Iterable[str], file_paths: Iterable[object]) -> bool:
    """这次的文件里有没有路径某一段含生效范围里的名字（规则 core.tm_terms 记忆库词条一样）。"""
    parts: list[str] = []
    for raw in file_paths:
        try:
            parts.extend(part.casefold() for part in PurePath(str(raw)).parts if part)
        except (TypeError, ValueError):
            continue
    wanted = [str(scope).strip().casefold() for scope in scopes if str(scope or "").strip()]
    return any(scope in part for scope in wanted for part in parts)


def _lang_base(code: str) -> str:
    code = str(code or "").strip().casefold().replace("_", "-")
    # 简繁中文分开认（zh-hant 和 zh 是两种目标语言），其余只看主语种。
    if code.startswith("zh-hant") or code in {"zh-tw", "zh-hk"}:
        return "zh-hant"
    return code.split("-", 1)[0]


@dataclass
class Rule:
    id: str = field(default_factory=new_id)
    name: str = ""
    kind: str = KIND_KEEP
    enabled: bool = True
    match: Match = field(default_factory=Match)
    when: When = field(default_factory=When)
    #: 附加要求的那句话。
    requirement: str = ""
    #: 核对：译文里应有（present）或不应有（absent）的写法。
    expect: Match = field(default_factory=lambda: Match(mode=MODE_REGEX))
    expect_kind: str = EXPECT_PRESENT
    #: 核对：没通过时告诉模型的一句话（不填按规则名称生成）。
    hint: str = ""
    #: 免于复核：放行哪几项检查。
    exempt: list[str] = field(default_factory=list)
    #: 认不得的字段原样保留（新版本导出、旧版本导入后再导出不丢东西）。
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = dict(self.extra)
        data.update({
            "id": self.id,
            "name": self.name,
            "kind": self.kind,
            "enabled": self.enabled,
            "match": self.match.to_dict(),
            "when": self.when.to_dict(),
            "requirement": self.requirement,
            "expect": self.expect.to_dict(),
            "expect_kind": self.expect_kind,
            "hint": self.hint,
            "exempt": list(self.exempt),
        })
        return data

    @classmethod
    def from_dict(cls, raw: Any) -> Rule:
        raw = raw if isinstance(raw, dict) else {}
        known = {"id", "name", "kind", "enabled", "match", "when", "requirement", "expect", "expect_kind", "hint", "exempt"}
        exempt = raw.get("exempt")
        expect_raw = raw.get("expect")
        return cls(
            id=str(raw.get("id") or new_id()),
            name=str(raw.get("name") or ""),
            kind=str(raw.get("kind") or KIND_KEEP),
            enabled=bool(raw.get("enabled", True)),
            match=Match.from_dict(raw.get("match")),
            when=When.from_dict(raw.get("when")),
            requirement=str(raw.get("requirement") or ""),
            expect=Match.from_dict(expect_raw) if isinstance(expect_raw, dict) else Match(mode=MODE_REGEX),
            expect_kind=str(raw.get("expect_kind") or EXPECT_PRESENT),
            hint=str(raw.get("hint") or ""),
            exempt=[str(item) for item in exempt] if isinstance(exempt, list) else [],
            extra={key: value for key, value in raw.items() if key not in known},
        )

    def display_name(self) -> str:
        return self.name.strip() or self.match.value.strip() or self.kind


@dataclass
class Pack:
    id: str = field(default_factory=new_id)
    name: str = ""
    enabled: bool = True
    #: 从文件导入的包（导入后默认不启用）。
    imported: bool = False
    imported_at: str = ""
    rules: list[Rule] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = dict(self.extra)
        data.update({
            "id": self.id,
            "name": self.name,
            "enabled": self.enabled,
            "imported": self.imported,
            "imported_at": self.imported_at,
            "rules": [rule.to_dict() for rule in self.rules],
        })
        return data

    @classmethod
    def from_dict(cls, raw: Any) -> Pack:
        raw = raw if isinstance(raw, dict) else {}
        known = {"id", "name", "enabled", "imported", "imported_at", "rules"}
        rules = raw.get("rules")
        return cls(
            id=str(raw.get("id") or new_id()),
            name=str(raw.get("name") or ""),
            enabled=bool(raw.get("enabled", True)),
            imported=bool(raw.get("imported", False)),
            imported_at=str(raw.get("imported_at") or ""),
            rules=[Rule.from_dict(item) for item in rules] if isinstance(rules, list) else [],
            extra={key: value for key, value in raw.items() if key not in known},
        )


def document(packs: list[Pack]) -> dict[str, Any]:
    return {"format": FORMAT_NAME, "version": FORMAT_VERSION, "packs": [pack.to_dict() for pack in packs]}


def packs_from_document(raw: Any) -> list[Pack]:
    """读规则库文件或 ``.xltrules``。不是这种文件时抛 ``RuleError``。"""
    if not isinstance(raw, dict) or raw.get("format") != FORMAT_NAME:
        raise RuleError("这不是规则包文件。")
    try:
        version = int(raw.get("version") or 0)
    except (TypeError, ValueError):
        version = 0
    if version < 1:
        raise RuleError("规则包文件的版本号无法识别。")
    # 更高版本的文件照读：只加字段、不改字段，认不得的字段保留。
    packs = raw.get("packs")
    if not isinstance(packs, list):
        raise RuleError("规则包文件里没有规则包。")
    return [Pack.from_dict(item) for item in packs]


# ── 匹配条件编成正则 ────────────────────────────────────────────────────


def pattern_to_regex(value: str) -> str:
    """格式匹配 → 正则：# 一位数字，@ 一个字母，* 任意字符（尽量少），其余照字面。"""
    parts: list[str] = []
    for char in value:
        if char == "#":
            parts.append(r"\d")
        elif char == "@":
            parts.append(r"[^\W\d_]")
        elif char == "*":
            parts.append(r".*?")
        else:
            parts.append(re.escape(char))
    return "".join(parts)


def _boundaries(body: str, value: str) -> str:
    """格式匹配的两头不许粘着同类字符：KX-#### 不该认 KX-20411 的前五位。"""
    prefix = r"(?<![0-9A-Za-z])" if value[:1].isalnum() or value[:1] in "#@" else ""
    suffix = r"(?![0-9A-Za-z])" if value[-1:].isalnum() or value[-1:] in "#@" else ""
    return f"{prefix}(?:{body}){suffix}"


def compile_match(match: Match) -> re.Pattern[str]:
    """编成正则。写错时抛 ``RuleError``（指出哪一项、错在哪）。"""
    value = match.value
    if not value.strip():
        raise RuleError("请填写匹配内容。", field="match")
    if len(value) > MAX_VALUE_CHARS:
        raise RuleError(f"匹配内容不能超过 {MAX_VALUE_CHARS} 个字符。", field="match")
    flags = re.IGNORECASE if match.ignore_case else 0
    if match.mode == MODE_CONTAINS:
        source = re.escape(value)
    elif match.mode == MODE_EQUALS:
        source = r"\A\s*" + re.escape(value.strip()) + r"\s*\Z"
    elif match.mode == MODE_PATTERN:
        if not value.strip("*").strip():
            raise RuleError("格式匹配不能只有 *。", field="match")
        source = _boundaries(pattern_to_regex(value), value)
    elif match.mode == MODE_REGEX:
        source = value
        _check_regex_safety(value)
    else:
        raise RuleError("匹配方式无法识别。", field="match")
    try:
        return re.compile(source, flags)
    except re.error as exc:
        raise RuleError(f"正则表达式有误（第 {int(exc.pos or 0) + 1} 个字符附近）。", field="match") from exc


def _check_regex_safety(value: str) -> None:
    """拒绝容易卡住的写法：重复里再套重复（如 (a+)+）、反向引用。

    Python 的正则不能设时间上限，卡住会拖住整个程序，所以在保存时就挡住。"""
    try:
        parsed = sre_parse.parse(value)
    except re.error as exc:
        raise RuleError(f"正则表达式有误（第 {int(exc.pos or 0) + 1} 个字符附近）。", field="match") from exc

    def walk(items: Any, inside_repeat: bool) -> None:
        for op, arg in items:
            name = str(op)
            if name in {"GROUPREF", "GROUPREF_EXISTS"}:
                raise RuleError("正则表达式不支持反向引用。", field="match")
            if name in {"MAX_REPEAT", "MIN_REPEAT", "POSSESSIVE_REPEAT"}:
                low, high, body = arg
                unbounded = high is sre_parse.MAXREPEAT or high > 50
                if inside_repeat and unbounded:
                    raise RuleError("正则表达式里有嵌套的重复（如 (a+)+），可能运行过慢，请改写。", field="match")
                walk(body, inside_repeat or unbounded)
            elif name == "SUBPATTERN":
                walk(arg[-1], inside_repeat)
            elif name == "BRANCH":
                for branch in arg[1]:
                    walk(branch, inside_repeat)
            elif name in {"ASSERT", "ASSERT_NOT"}:
                walk(arg[1], inside_repeat)

    walk(parsed, False)


# ── 校验 ──────────────────────────────────────────────────────────────


def validate_rule(rule: Rule) -> None:
    """保存或导入前校验一条规则。不对时抛 ``RuleError``。"""
    name = rule.display_name()
    if rule.kind not in KINDS:
        raise RuleError("规则类型无法识别。", field="kind", rule_name=name)
    if len(rule.name) > MAX_NAME_CHARS:
        raise RuleError(f"规则名称不能超过 {MAX_NAME_CHARS} 个字符。", field="name", rule_name=name)
    try:
        compile_match(rule.match)
    except RuleError as exc:
        exc.rule_name = name
        raise
    if any(len(scope) > MAX_NAME_CHARS for scope in rule.when.paths):
        raise RuleError(f"生效范围的名字不能超过 {MAX_NAME_CHARS} 个字符。", field="paths", rule_name=name)
    if rule.kind == KIND_REQUIRE:
        text = rule.requirement.strip()
        if not text:
            raise RuleError("请填写要附加的要求。", field="requirement", rule_name=name)
        if len(text) > MAX_TEXT_CHARS:
            raise RuleError(f"附加要求不能超过 {MAX_TEXT_CHARS} 个字符。", field="requirement", rule_name=name)
    if rule.kind == KIND_CHECK:
        if rule.expect_kind not in {EXPECT_PRESENT, EXPECT_ABSENT}:
            raise RuleError("核对要求无法识别。", field="expect", rule_name=name)
        try:
            compile_match(rule.expect)
        except RuleError as exc:
            raise RuleError(exc.message.replace("匹配内容", "译文要求"), field="expect", rule_name=name) from exc
        if len(rule.hint) > MAX_TEXT_CHARS:
            raise RuleError(f"提示不能超过 {MAX_TEXT_CHARS} 个字符。", field="hint", rule_name=name)
    if rule.kind == KIND_EXEMPT:
        if not rule.exempt:
            raise RuleError("请选择免于哪项检查。", field="exempt", rule_name=name)
        unknown = [item for item in rule.exempt if item not in EXEMPT_CHECKS]
        if unknown:
            raise RuleError("免于复核的检查项无法识别。", field="exempt", rule_name=name)


def validate_pack(pack: Pack) -> None:
    if not pack.name.strip():
        raise RuleError("请填写规则包名称。", field="pack_name")
    if len(pack.name) > MAX_NAME_CHARS:
        raise RuleError(f"规则包名称不能超过 {MAX_NAME_CHARS} 个字符。", field="pack_name")
    if len(pack.rules) > MAX_RULES_PER_PACK:
        raise RuleError(f"一个规则包最多 {MAX_RULES_PER_PACK} 条规则。", field="rules")
    for rule in pack.rules:
        validate_rule(rule)
