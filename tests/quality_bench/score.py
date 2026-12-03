"""The four numbers (design 1.2) for one run, and the per-item records behind them.

A *run* is one pass of every sample through the app.  Its record keeps the
translation of every unit, so any two runs can be compared item by item later
without translating again.
"""

from __future__ import annotations

from collections import defaultdict

from tests.quality_bench.spec import check_passes, term_labels


def direction(source: str, target: str) -> str:
    return f"{source}-{target}"


def items(docs) -> dict[str, list[dict]]:
    """Everything a run is scored on, with its half, grouped by kind.

    ``checks``: one entry per (checkpoint, target); ``terms``: per (term, target);
    ``blind``: per (unit, target) that goes to the blind comparison.
    """
    out: dict[str, list[dict]] = {"checks": [], "terms": [], "blind": []}
    for doc in docs:
        units = doc.units()
        # A sample laid out as another file type (formats.py) keeps the checks
        # and terms of its source sample: prefix the type so both can be scored
        # in one run without one overwriting the other.
        pre = f"{doc.fmt}:" if doc.fmt else ""
        for target in doc.targets:
            d = direction(doc.source, target)
            n = 0
            for index, unit in enumerate(units):
                if unit.check is None or target not in unit.check.expect:
                    continue
                span = [u.id for u in units[max(0, index - unit.check.span) : index]]
                out["checks"].append(
                    {
                        "key": f"{pre}{unit.check.id}@{target}",
                        "check": unit.check,
                        "doc": doc.id,
                        "unit": unit.id,
                        "span": span,
                        "target": target,
                        "direction": d,
                        "group": unit.check.group,
                        "half": "dev" if n % 2 == 0 else "holdout",
                    }
                )
                n += 1
            for i, t in enumerate(doc.terms):
                out["terms"].append(
                    {
                        "key": f"{pre}{t.id}@{target}",
                        "term": t,
                        "doc": doc.id,
                        "target": target,
                        "direction": d,
                        "half": "dev" if i % 2 == 0 else "holdout",
                    }
                )
            m = 0
            for unit in units:
                if (
                    doc.blind_all
                    or (unit.check is not None and unit.check.group in ("A", "B", "D", "D2", "L", "R"))
                    or (doc.blind_terms and any(t.source in unit.text for t in doc.terms))
                ):
                    out["blind"].append(
                        {
                            "key": f"{doc.id}/{unit.id}@{target}",
                            "doc": doc.id,
                            "unit": unit.id,
                            "source": unit.text,
                            "context": unit.context,
                            "target": target,
                            "source_lang": doc.source,
                            "direction": d,
                            "half": "dev" if m % 2 == 0 else "holdout",
                        }
                    )
                    m += 1
    return out


def score_checks(docs, translations: dict[str, dict[str, str | None]]) -> dict[str, dict]:
    """``translations[job][unit]`` where job is ``doc@target``.  None = missing."""
    result: dict[str, dict] = {}
    for entry in items(docs)["checks"]:
        job = translations.get(f"{entry['doc']}@{entry['target']}") or {}
        parts = [job.get(unit) for unit in [*entry["span"], entry["unit"]]]
        text = None if any(part is None for part in parts) else " ".join(parts)
        result[entry["key"]] = {
            "doc": entry["doc"],
            "unit": entry["unit"],
            "direction": entry["direction"],
            "group": entry["group"],
            "half": entry["half"],
            "pass": None if text is None else check_passes(entry["check"].expect[entry["target"]], text),
        }
    return result


def score_terms(docs, translations: dict[str, dict[str, str | None]]) -> dict[str, dict]:
    """Per term: consistent (one rendering), inconsistent, or unclear.

    Each occurrence (a unit whose source contains the term) gets the set of
    recognised renderings.  Two occurrences with no rendering in common make
    the term inconsistent.  Otherwise, an occurrence with no recognised
    rendering makes it unclear (excluded from the rate, listed for widening
    the variant lists); else consistent.
    """
    by_doc = {doc.id: doc for doc in docs}
    result: dict[str, dict] = {}
    for entry in items(docs)["terms"]:
        doc = by_doc[entry["doc"]]
        job = translations.get(f"{doc.id}@{entry['target']}") or {}
        occurrences = []
        for unit in doc.units():
            if entry["term"].source in unit.text:
                text = job.get(unit.id)
                if text is None:
                    continue
                occurrences.append((unit.id, sorted(term_labels(entry["term"], entry["target"], text))))
        state = _term_state([set(labels) for _, labels in occurrences])
        result[entry["key"]] = {
            "doc": doc.id,
            "direction": entry["direction"],
            "half": entry["half"],
            "state": state,
            "occurrences": occurrences,
        }
    return result


def _term_state(label_sets: list[set[str]]) -> str | None:
    if len(label_sets) < 2:
        return None
    known = [s for s in label_sets if s]
    if known:
        common = set.intersection(*known)
        if not common:
            return "inconsistent"
    if len(known) < len(label_sets):
        return "unclear"
    return "consistent"


def summarize(run: dict, *, half: str = "all") -> dict[str, dict]:
    """The four numbers per direction (plus ``all``) for one run record."""
    out: dict[str, dict] = defaultdict(lambda: {"checks_total": 0, "checks_passed": 0, "missing": 0,
                                                 "terms_total": 0, "terms_consistent": 0, "terms_unclear": 0,
                                                 "needs_review": 0})
    for entry in run["checks"].values():
        if half != "all" and entry["half"] != half:
            continue
        for d in (entry["direction"], "all"):
            if entry["pass"] is None:
                out[d]["missing"] += 1
                continue
            out[d]["checks_total"] += 1
            out[d]["checks_passed"] += int(bool(entry["pass"]))
    for entry in run["terms"].values():
        if half != "all" and entry["half"] != half:
            continue
        for d in (entry["direction"], "all"):
            if entry["state"] == "unclear":
                out[d]["terms_unclear"] += 1
            elif entry["state"] in ("consistent", "inconsistent"):
                out[d]["terms_total"] += 1
                out[d]["terms_consistent"] += int(entry["state"] == "consistent")
    for job in run["jobs"].values():
        for d in (job["direction"], "all"):
            out[d]["needs_review"] += int(job.get("needs_review") or 0)
    for numbers in out.values():
        numbers["check_rate"] = _rate(numbers["checks_passed"], numbers["checks_total"])
        numbers["term_rate"] = _rate(numbers["terms_consistent"], numbers["terms_total"])
    return dict(out)


def _rate(n: int, total: int) -> float | None:
    return round(n / total, 4) if total else None
