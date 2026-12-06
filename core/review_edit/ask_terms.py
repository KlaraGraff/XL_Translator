"""「按要求重译」里，软件自己从用户那句话里认出的词条和规则（maple 12-06 定稿）。

不让模型输出词条、规则（小模型做不稳复杂 JSON）：模型只交新译文和一句说明，这里按固定说法认：

- 「A 译成 / 翻成 / 都用 / 统一用 B」「translate A as B」「traduire A par B」→ 固定译法（记忆库）；
- 「A 别翻 / 不要翻 / 保持原文 / 保留英文」「don't translate A」「ne pas traduire A」→ 保护片段（我的规则）；
- 「不能出现 A / 别用 A」「never use A」「ne jamais utiliser A」→ 核对：译文里不能有 A（我的规则）。

核对：A 必须在这句原文里（不能出现 A 的那种看新译文里没有 A）、B 必须在新译文里，对不上就不出这一条。
认不出来的只给一条「把这句要求存下来」（附加要求，存用户原话）。

默认勾选（maple 定）：记忆库词条默认勾、只用于这份文件所在的文件夹；我的规则一律默认不勾；用户说了
「这份 / 这次 / 只改这句」时全部不勾。
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

#: 下载、桌面、文档这类通用文件夹：按文件夹名限定范围没有意义，改用文件名。
GENERIC_FOLDERS = frozenset({
    "downloads", "download", "desktop", "documents", "document", "下载", "桌面", "文档", "téléchargements",
    "telechargements", "bureau", "home", "users", "user", "tmp", "temp", "onedrive", "icloud drive", "mobile documents",
})

_QUOTES = "「」『』“”\"'‘’«»《》"
_TERM = r"[「『“\"'‘«]?\s*(?P<{name}>[^「」『』“”\"‘’«»，,。；;：:\n]{{1,60}}?)\s*[」』”\"'’»]?"


def _term(name: str) -> str:
    return _TERM.format(name=name)


# 「A 译成 B」：A 在前、B 在后。
_RENDER_PATTERNS = [
    re.compile(_term("a") + r"\s*(?:都|全部|一律|统一|一般|要|应该|请|就)?\s*(?:译成|翻成|翻译成|译为|翻译为|改成|改为|写成|用|叫|换成)\s*" + _term("b") + r"\s*(?:$|[，,。；;！!]|吧|就行|即可)"),
    re.compile(r"(?:把\s*)?" + _term("a") + r"\s*(?:统一|都)\s*(?:用|写)\s*" + _term("b") + r"\s*(?:$|[，,。；;！!])"),
    re.compile(r"(?i)\btranslate\s+" + _term("a") + r"\s+(?:as|into|to)\s+" + _term("b") + r"\s*(?:$|[,.;!])"),
    re.compile(r"(?i)\b(?:use|always use)\s+" + _term("b") + r"\s+for\s+" + _term("a") + r"\s*(?:$|[,.;!])"),
    re.compile(r"(?i)" + _term("a") + r"\s+(?:should be|must be|=|->|→)\s*(?:translated as\s+)?" + _term("b") + r"\s*(?:$|[,.;!])"),
    re.compile(r"(?i)\btraduire\s+" + _term("a") + r"\s+par\s+" + _term("b") + r"\s*(?:$|[,.;!])"),
    re.compile(r"(?i)" + _term("a") + r"\s+(?:doit être traduit|se traduit)\s+par\s+" + _term("b") + r"\s*(?:$|[,.;!])"),
    re.compile(r"(?i)\butiliser\s+" + _term("b") + r"\s+pour\s+" + _term("a") + r"\s*(?:$|[,.;!])"),
]
_KEEP_WORDS = r"(?:别翻|不要翻|不用翻|不翻|别翻译|不要翻译|不用翻译|不翻译|保持原文|保留原文|保持原样|保留原样|保留英文|保持英文|保留法文|保持不变|原样保留)"
# 「A 别翻」。
_KEEP_PATTERNS = [
    # 「CIVISAFE 是公司名，保持原文不要翻」
    re.compile(_term("a") + r"\s*是\s*(?:公司名|公司名称|品牌|品牌名|人名|名字|型号|专有名词|产品名)\s*[，,、]?\s*(?:要|请|就|所以)?\s*" + _KEEP_WORDS + "+"),
    re.compile(_term("a") + r"\s*(?:都|也|请|就)?\s*" + _KEEP_WORDS),
    re.compile(r"(?:不要|别|不用)\s*(?:翻译?|译)\s*" + _term("a") + r"\s*(?:$|[，,。；;！!])"),
    re.compile(r"(?i)\b(?:don'?t|do not|never)\s+translate\s+" + _term("a") + r"\s*(?:$|[,.;!])"),
    re.compile(r"(?i)\bkeep\s+" + _term("a") + r"\s+(?:as is|untranslated|unchanged|in english|in the original)"),
    re.compile(r"(?i)" + _term("a") + r"\s+(?:stays|should stay|must stay)\s+(?:as is|untranslated|in english)"),
    re.compile(r"(?i)\bne (?:pas|jamais) traduire\s+" + _term("a") + r"\s*(?:$|[,.;!])"),
    re.compile(r"(?i)\b(?:garder|conserver)\s+" + _term("a") + r"\s+(?:tel quel|telle quelle|en anglais|sans traduction|non traduit)"),
]
# 「不能出现 A」。
_FORBID_PATTERNS = [
    re.compile(r"(?:不能|不要|别|不准|不许|不可以)\s*(?:出现|用|使用|写)\s*" + _term("a") + r"\s*(?:这个字|这个词|这种说法|字)?\s*(?:$|[，,。；;！!])"),
    re.compile(r"(?i)\b(?:never|don'?t|do not)\s+(?:use|write)\s+" + _term("a") + r"\s*(?:$|[,.;!])"),
    re.compile(r"(?i)\b(?:ne jamais|ne pas)\s+(?:utiliser|écrire)\s+" + _term("a") + r"\s*(?:$|[,.;!])"),
]
# 「这份 / 这次 / 只改这句」：要求只管这一次，卡片全不勾。
_ONLY_HERE = re.compile(
    r"这份|这次|本次|这一次|只改这|只这一|这一句|这句就|仅此|"
    r"(?i:\bthis (?:file|document|time|one|sentence)\b|\bonly here\b|"
    r"\bce (?:fichier|document)\b|\bcette (?:fois|phrase)\b|\bici seulement\b)"
)
# 只是提问：「为什么」「?」开头/结尾，没有要改的说法。
_QUESTION = re.compile(r"为什么|为啥|什么意思|对吗|对不对|是不是|[?？]\s*$|(?i:^\s*(?:why|what|is it|pourquoi|est-ce)\b)")


@dataclass
class Suggestion:
    """卡片上的一行。``kind``：memory（记忆库固定译法）、keep（保护片段）、forbid（核对：不能出现）、
    requirement（附加要求，存用户原话）。"""

    id: str
    kind: str
    source: str = ""
    target: str = ""
    text: str = ""
    checked: bool = False
    #: 记忆库已有不同的译法时：原来的译法（卡片写「会把原来的 X 改成 Y」）。
    replaces: str = ""
    #: 一样的已经有了：不重复存，这一行不出。
    exists: bool = False
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind,
            "source": self.source,
            "target": self.target,
            "text": self.text,
            "checked": self.checked,
            "replaces": self.replaces,
        }


def _clean(value: str) -> str:
    return str(value or "").strip().strip(_QUOTES).strip()


def _contains(haystack: str, needle: str) -> bool:
    return bool(needle) and needle.casefold() in str(haystack or "").casefold()


def only_here(request: str) -> bool:
    return bool(_ONLY_HERE.search(str(request or "")))


def is_question(request: str) -> bool:
    text = str(request or "")
    return bool(_QUESTION.search(text)) and not (recognize_pairs(text) or recognize_keeps(text))


def _clauses(request: str) -> list[str]:
    # 一句话里说了几件事：「A 译成 B，C 别翻」。
    parts = re.split(r"[；;\n]|(?<=[。！!])|，(?!\s*(?:保持|保留|不要|别|不用|不翻|原样))(?=\S+\s*(?:都|全部|一律|统一)?\s*(?:译成|翻成|翻译成|译为|改成|改为|写成|换成|别翻|不要翻|都用|统一用))|,\s*(?=(?:and\s+)?(?:translate|don'?t|keep|never)\b)", str(request or ""))
    return [part.strip() for part in parts if part and part.strip()]


def recognize_pairs(request: str) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for clause in _clauses(request):
        if _QUESTION.search(clause):
            continue  # 「为什么这里用 grade？」是提问，不是译法
        for pattern in _RENDER_PATTERNS:
            match = pattern.search(clause)
            if match:
                a, b = _clean(match.group("a")), _clean(match.group("b"))
                a = re.sub(r"^(?:把|将|请把|请将)\s*", "", a)
                if re.search(r"(?:别|不要|不|勿|不能|不用)$", a):
                    break  # 「Provide 别译成「提供」」说的是不要这样译

                if a and b and a.casefold() != b.casefold() and (a, b) not in found:
                    found.append((a, b))
                break
    return found


def recognize_keeps(request: str) -> list[str]:
    found: list[str] = []
    for clause in _clauses(request):
        for pattern in _KEEP_PATTERNS:
            match = pattern.search(clause)
            if match:
                a = re.sub(r"^(?:把|将|请把|请将|公司名|名字|品牌名|型号)\s*", "", _clean(match.group("a")))
                if re.fullmatch(_KEEP_WORDS + r"+|[^\w]*|这个|这句|它|这里", a):
                    continue  # 「保持原文不要翻」里前半句不是要保留的词
                if a and a not in found:
                    found.append(a)
                break
    return found


def recognize_forbids(request: str) -> list[str]:
    found: list[str] = []
    for clause in _clauses(request):
        for pattern in _FORBID_PATTERNS:
            match = pattern.search(clause)
            if match:
                a = _clean(match.group("a"))
                if a and a not in found:
                    found.append(a)
                break
    return found


def suggestions_for(
    request: str,
    *,
    source: str,
    translation: str,
    existing: Mapping[str, str] | None = None,
) -> list[Suggestion]:
    """卡片上的几行。``existing``：记忆库里这些原文现在手动维护的译法（没有的不在里面）。"""
    existing = existing or {}
    here = only_here(request)
    items: list[Suggestion] = []
    #: 认出来了、但记忆库里已经一模一样：什么都不用存（也不出「存下这句要求」）。
    already = False
    for a, b in recognize_pairs(request):
        if not _contains(source, a) or not _contains(translation, b):
            continue
        old = existing.get(a, "")
        if old and old.strip() == b.strip():
            already = True
            continue  # 一样的已经有了，不重复存
        items.append(Suggestion(id=f"m{len(items)}", kind="memory", source=a, target=b, checked=not here, replaces=old))
    for a in recognize_keeps(request):
        if not _contains(source, a) or not _contains(translation, a):
            continue
        items.append(Suggestion(id=f"k{len(items)}", kind="keep", source=a, checked=False))
    for a in recognize_forbids(request):
        if _contains(translation, a):
            continue
        items.append(Suggestion(id=f"f{len(items)}", kind="forbid", source=a, checked=False))
    if not items and not already and not is_question(request):
        items.append(Suggestion(id="r0", kind="requirement", text=str(request or "").strip(), checked=False))
    return items


# ── 生效范围 ──────────────────────────────────────────────


def scope_choices(path: str) -> dict[str, Any]:
    """这份文件的生效范围选项：默认（所在文件夹，通用文件夹时用文件名）、上两级文件夹、只这个文件名。"""
    p = Path(str(path or ""))
    stem = p.stem
    folders: list[str] = []
    for parent in list(p.parents)[:3]:
        name = parent.name
        if name and name.casefold() not in GENERIC_FOLDERS and name not in folders:
            folders.append(name)
    parent_name = p.parent.name
    if parent_name and parent_name.casefold() not in GENERIC_FOLDERS:
        default = {"kind": "folder", "value": parent_name}
    elif stem:
        default = {"kind": "file", "value": stem}
    else:
        default = {"kind": "all", "value": ""}
    return {"default": default, "folders": folders, "file": stem}


def default_scope(path: str) -> str:
    return str(scope_choices(path)["default"]["value"])


# ── 同样的问题，一起改 ───────────────────────────────────


def similar_rows(
    rows: Sequence[Mapping[str, Any]],
    *,
    request: str,
    skip_key: str,
    translation_of,
) -> list[Mapping[str, Any]]:
    """这次任务里原文含同一个词、译文却不符合要求的段落（只在本地找，不花钱）。

    ``translation_of(row)``：这一段现在的译文（改过的用改过的）。"""
    pairs = recognize_pairs(request)
    keeps = recognize_keeps(request)
    forbids = recognize_forbids(request)
    if not (pairs or keeps or forbids):
        return []
    hits: list[Mapping[str, Any]] = []
    for row in rows:
        if str(row.get("key")) == skip_key:
            continue
        source = str(row.get("source") or "")
        current = str(translation_of(row) or "")
        if not current.strip():
            continue
        bad = any(_contains(source, a) and not _contains(current, b) for a, b in pairs)
        bad = bad or any(_contains(source, a) and not _contains(current, a) for a in keeps)
        bad = bad or any(_contains(current, a) for a in forbids)
        if bad:
            hits.append(row)
    return hits


def terms_in(request: str) -> list[str]:
    """要求里点名的词（一起改时原文里标黄用）。"""
    words: Iterable[str] = [a for a, _b in recognize_pairs(request)] + recognize_keeps(request) + recognize_forbids(request)
    return list(dict.fromkeys(words))
