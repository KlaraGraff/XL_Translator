"""Old run vs new run, item by item (design 1.3), and the noise between runs.

Only items where the two runs disagree count: for checkpoints and terms,
``net = new right & old wrong − old right & new wrong``; for the blind
comparison, ``net = new wins − old wins``; for needs-review, ``net = old − new``
(fewer is better).  A change counts only when ``|net|`` is larger than the
fluctuation range measured by running one version several times (E0).
"""

from __future__ import annotations

from collections import defaultdict
from itertools import combinations

METRICS = ("checks", "terms", "blind", "needs_review")
# Metrics that can show an improvement (design 1.3: 检查点、术语一致率、盲评).
GAIN_METRICS = ("checks", "terms", "blind")
# Three runs underestimate the noise: a measured range of 0 or 1 would make a
# single item flipping count as better/worse.  E0 on 10.5.5 (2026-12-02) gave
# ranges of 0–3 for checkpoints, terms and needs-review, so every range is
# taken as at least this much.
MIN_RANGE = 2


def _blank() -> dict[str, dict]:
    return {m: {"new": 0, "old": 0, "net": 0} for m in METRICS}


def compare(old: dict, new: dict, judgments: dict[str, dict] | None = None, *, half: str = "all") -> dict[str, dict]:
    """Per direction (and ``all``): wins either way and the net for each metric."""
    out: dict[str, dict] = defaultdict(_blank)

    def add(metric: str, d: str, side: str) -> None:
        for key in (d, "all"):
            out[key][metric][side] += 1

    for key, a in old["checks"].items():
        b = new["checks"].get(key)
        if b is None or (half != "all" and a["half"] != half):
            continue
        if a["pass"] is None or b["pass"] is None or a["pass"] == b["pass"]:
            continue
        add("checks", a["direction"], "new" if b["pass"] else "old")
    for key, a in old["terms"].items():
        b = new["terms"].get(key)
        if b is None or (half != "all" and a["half"] != half):
            continue
        states = {a["state"], b["state"]}
        if states != {"consistent", "inconsistent"}:
            continue
        add("terms", a["direction"], "new" if b["state"] == "consistent" else "old")
    for key, verdict in (judgments or {}).items():
        if half != "all" and verdict.get("half") != half:
            continue
        if verdict["winner"] in ("new", "old"):
            add("blind", verdict["direction"], verdict["winner"])
    for job, a in old["jobs"].items():
        b = new["jobs"].get(job)
        if b is None or not a.get("ok") or not b.get("ok"):
            continue
        for key in (a["direction"], "all"):
            out[key]["needs_review"]["old"] += int(a.get("needs_review") or 0)
            out[key]["needs_review"]["new"] += int(b.get("needs_review") or 0)
    for numbers in out.values():
        for metric in ("checks", "terms", "blind"):
            numbers[metric]["net"] = numbers[metric]["new"] - numbers[metric]["old"]
        # fewer needs-review items is better
        numbers["needs_review"]["net"] = numbers["needs_review"]["old"] - numbers["needs_review"]["new"]
    return dict(out)


def restrict(run: dict, jobs: set[str]) -> dict:
    """The part of a run that is about these ``doc@target`` jobs."""

    def keep(key: str, entry: dict) -> bool:
        return f"{entry['doc']}@{key.rsplit('@', 1)[1]}" in jobs

    return {
        **run,
        "jobs": {k: v for k, v in run["jobs"].items() if k in jobs},
        "checks": {k: v for k, v in run["checks"].items() if keep(k, v)},
        "terms": {k: v for k, v in run["terms"].items() if keep(k, v)},
    }


def restrict_judgments(verdicts: dict[str, dict], jobs: set[str]) -> dict[str, dict]:
    """Blind verdicts (keyed ``doc/unit@target``) of these jobs only."""
    return {k: v for k, v in verdicts.items() if f"{k.split('/', 1)[0]}@{k.rsplit('@', 1)[1]}" in jobs}


def fluctuation(runs: list[dict], judgments: dict[tuple[int, int], dict[str, dict]] | None = None, *, half: str = "all") -> dict[str, dict[str, int]]:
    """Largest ``|net|`` per metric and direction over every pair of runs of one version."""
    if len(runs) < 2:
        raise ValueError("need at least two runs of the same version")
    ranges: dict[str, dict[str, int]] = defaultdict(lambda: {m: 0 for m in METRICS})
    for i, j in combinations(range(len(runs)), 2):
        cmp = compare(runs[i], runs[j], (judgments or {}).get((i, j)), half=half)
        for d, numbers in cmp.items():
            for metric in METRICS:
                ranges[d][metric] = max(ranges[d][metric], abs(numbers[metric]["net"]))
    return dict(ranges)


def verdict(cmp: dict[str, dict], ranges: dict[str, dict[str, int]]) -> dict[str, dict]:
    """Design 1.3: worse / unchanged / better, and whether a gain is only marginal.

    - worse: some metric is lower than the baseline by more than its range;
    - better: checkpoints, terms or blind higher by more than its range, nothing worse;
    - every range is at least ``MIN_RANGE``;
    - marginal: better, but the best gain is under twice its range (the case
      design 1.3 says to bring back to maple with numbers when the cost is large).
    Directions are judged separately (1.4: 「三个语言方向分开报数」).
    """
    out: dict[str, dict] = {}
    for d, numbers in cmp.items():
        measured = ranges.get(d) or ranges.get("all") or {m: 0 for m in METRICS}
        r = {m: max(int(measured.get(m, 0)), MIN_RANGE) for m in METRICS}
        worse = [m for m in METRICS if numbers[m]["net"] < -r[m]]
        gains = [m for m in GAIN_METRICS if numbers[m]["net"] > r[m]]
        if worse:
            label = "worse"
        elif gains:
            label = "better"
        else:
            label = "unchanged"
        marginal = label == "better" and all(numbers[m]["net"] < 2 * r[m] for m in gains)
        out[d] = {"verdict": label, "worse": worse, "gains": gains, "marginal": marginal}
    return out
