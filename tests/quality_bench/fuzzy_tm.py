"""A synthetic translation memory of "similar but not the same" sentences (Q8, 2026-12-05).

Q8 (design §11, switch ``tm_fuzzy_examples``) shows the model the most similar
old translations from the memory as examples.  maple's own memory is never used
for measuring, so the bench builds one: for about half of each sample's
sentences the judge model (gpt-6.2-sol) writes a *variant* (other numbers or
dates, other names, one or two other words, or – the trap – one or two words
that flip the meaning) and translates the variant into each target language.

- ``gen-fuzzy`` (workflow command) writes ``samples/data/fuzzy_tm/<doc>.json``
  once; look it over and commit it.  Runs only read the committed files.
- ``fuzzy_tm=1`` in the workflow's ``switches`` (env ``QUALITY_BENCH_FUZZY_TM=1``)
  seeds each job's fresh app data with that sample's entries before it
  translates, in the off run as well as the on run, so only the examples differ.
  A third of the entries are stored as hand-maintained ("用户改过"), the rest as
  auto-saved.  No variant equals a sentence of the sample, so whole-sentence reuse
  never kicks in.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "samples" / "data" / "fuzzy_tm"
ENV = "QUALITY_BENCH_FUZZY_TM"

LANG_NAMES = {"zh": "简体中文", "en": "英语", "fr": "法语"}
KINDS = {
    "num": "只改其中的数字、日期、数量或编号（一到两处），其余一字不改",
    "name": "只改其中的一个名称（单位名、地名、设备名、章节名、人名或产品名），其余一字不改",
    "word": "改其中一两个普通词语（换成意思不同但同样合理的词），其余一字不改",
    "trap": "只改一两个关键词，使句子意思明显变化甚至相反（例如合闸↔分闸、应↔不得、增加↔减少、上游↔下游），其余一字不改",
}
# Out of every 10 picked sentences: 3 numbers, 2 names, 3 words, 2 traps.
_KIND_ORDER = ("num", "num", "num", "name", "name", "word", "word", "word", "trap", "trap")
BATCH = 12

SYSTEM = (
    "你在为翻译软件的测试造一份翻译记忆库。用户给出一份文件里的若干句原文，每句带一个改写要求。\n"
    "对每一句：先按要求改写成一个相似但不同的新句子（语种不变，句式、长度和用词尽量不变，只改要求的地方），"
    "再把新句子准确、专业地翻译成用户指定的每种目标语言（按这份文件的领域用词）。\n"
    "只输出一个 JSON 数组，每项形如 {\"id\": 原编号, \"variant\": 新句子, \"语言代码\": 译文, ...}，"
    "语言代码用用户给的（例如 en、fr、zh）。不要输出其他内容。"
)


def _hash(text: str) -> int:
    return int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:8], 16)


def _key(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _long_enough(text: str) -> bool:
    value = _key(text)
    cjk = sum(1 for ch in value if "㐀" <= ch <= "鿿")
    return cjk >= 8 or (cjk == 0 and len(value.split()) >= 6)


def picked_units(doc) -> list[tuple[str, str, str]]:
    """(unit id, text, kind) for about half the sentences of ``doc``, fixed by a hash of the text."""
    out: list[tuple[str, str, str]] = []
    seen: set[str] = set()
    for unit in doc.units():
        text = _key(unit.text)
        if text in seen or not _long_enough(text):
            continue
        seen.add(text)
        h = _hash(f"{doc.id}|{text}")
        if h % 2:
            continue
        out.append((unit.id, text, _KIND_ORDER[(h // 2) % len(_KIND_ORDER)]))
    return out


def _user_message(doc, items: list[tuple[int, str, str]]) -> str:
    targets = "、".join(f"{t}（{LANG_NAMES.get(t, t)}）" for t in doc.targets)
    lines = [f"文件：{doc.title}", f"原文语种：{LANG_NAMES.get(doc.source, doc.source)}", f"目标语言：{targets}", ""]
    for index, text, kind in items:
        lines.append(f"{index}. 要求：{KINDS[kind]}\n   原文：{text}")
    return "\n".join(lines)


def _parse(raw: str) -> list[dict]:
    text = str(raw or "").strip()
    start, end = text.find("["), text.rfind("]")
    if start < 0 or end <= start:
        return []
    try:
        value = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return []
    return [item for item in value if isinstance(item, dict)]


def gen_doc(doc, chat) -> dict:
    picked = picked_units(doc)
    all_texts = {_key(u.text) for u in doc.units()}
    entries: list[dict] = []
    errors: list[str] = []
    for start in range(0, len(picked), BATCH):
        chunk = picked[start : start + BATCH]
        items = [(i, text, kind) for i, (_uid, text, kind) in enumerate(chunk, start=1)]
        answer: list[dict] = []
        for _attempt in range(3):
            try:
                answer = _parse(chat(SYSTEM, _user_message(doc, items)))
            except Exception as exc:  # noqa: BLE001 - retried, then reported
                errors.append(repr(exc)[:200])
                continue
            if answer:
                break
        by_id = {int(a["id"]): a for a in answer if str(a.get("id", "")).isdigit()}
        for i, (uid, text, kind) in enumerate(chunk, start=1):
            got = by_id.get(i) or {}
            variant = _key(got.get("variant", ""))
            translations = {t: _key(got.get(t, "")) for t in doc.targets}
            if not variant or variant == text or variant in all_texts or not all(translations.values()):
                continue
            entries.append({
                "unit": uid, "kind": kind, "source": text, "variant": variant, "translations": translations,
                "manual": _hash(f"manual|{variant}") % 3 == 0,
            })
    return {"doc": doc.id, "source": doc.source, "targets": list(doc.targets), "picked": len(picked),
            "entries": entries, "errors": errors[:5]}


def run_gen(args, docs, chat, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        results = list(pool.map(lambda d: gen_doc(d, chat), docs))
    report = {"docs": []}
    for result in results:
        (out_dir / f"{result['doc']}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        kinds: dict[str, int] = {}
        for entry in result["entries"]:
            kinds[entry["kind"]] = kinds.get(entry["kind"], 0) + 1
        report["docs"].append({"doc": result["doc"], "picked": result["picked"], "entries": len(result["entries"]),
                               "kinds": kinds, "errors": result["errors"]})
    return report


def table(report: dict) -> str:
    rows = [f"{d['doc']}: {d['entries']}/{d['picked']} {d['kinds']} {d['errors'][:1]}" for d in report["docs"]]
    total = sum(d["entries"] for d in report["docs"])
    return "\n".join(rows + [f"合计 {total} 条"])


def enabled() -> bool:
    return os.environ.get(ENV, "").strip() in {"1", "true", "on"}


def seed(app_data: Path, env: dict[str, str], doc_id: str, target: str, root: Path) -> int:
    """Put this sample's synthetic entries for ``target`` into the job's fresh memory (a subprocess: own app data)."""
    path = DATA / f"{doc_id}.json"
    if not path.exists():
        return 0
    done = subprocess.run(
        [sys.executable, "-m", "tests.quality_bench.fuzzy_tm", str(path), target],
        cwd=root, env={**env, "TRANSLATOR_APP_DATA_DIR": str(app_data)},
        capture_output=True, text=True, timeout=120, check=False,
    )
    if done.returncode != 0:
        raise RuntimeError(f"fuzzy memory seeding failed: {done.stderr[-600:]}")
    return int((done.stdout.strip().splitlines() or ["0"])[-1])


def _seed_here(path: Path, target: str) -> int:
    from core import tm_manager

    data = json.loads(path.read_text(encoding="utf-8"))
    pair = f"{data['source']}-{target}"
    tm_manager.init_db()
    auto: list[tuple[str, str]] = []
    count = 0
    for entry in data["entries"]:
        translation = entry["translations"].get(target)
        if not translation:
            continue
        if entry["manual"]:
            result = tm_manager.insert_manual_entry_detailed(
                entry["variant"], translation, pair, usage=tm_manager.USAGE_SEGMENT
            )
            count += result.status == "written"
        else:
            auto.append((entry["variant"], translation))
    if auto:
        count += tm_manager.insert_batch(auto, pair, 25, "fuzzy-tm-seed")
    return count


if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parents[1]))
    print(_seed_here(Path(sys.argv[1]), sys.argv[2]))
