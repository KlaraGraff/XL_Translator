"""How a bench sample is written down: documents, checkpoints, terms.

A sample is a small Word or Excel file described in Python (``samples/``).
``render`` turns it into a real file that goes through the whole app; ``extract``
reads the translations back out of the app's output.  Every piece of text the
app translates is a *unit* with a stable id:

- Word body paragraph: ``p<n>`` (n counts the paragraphs we wrote, from 0)
- Word table cell: ``t<table>r<row>c<col>``
- Excel cell: ``s<sheet>!<A1>``

A *checkpoint* is attached to one unit and says, per target language, which
words the translation must contain and which it must not.  A checkpoint only
scores the targets it names: a French gender question has nothing to ask of
the English translation of the same sentence.  A *term* (group C)
is a source phrase that recurs; we count how many different renderings it got.

Halves (design 1.1, 「留一半不看」): every checkpoint, term and blind unit is
either ``dev`` (look at it while tuning) or ``holdout`` (only for the final
verdict).  The split alternates in writing order within each document and
target, so both halves get the same mix.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

GROUPS = ("A", "B", "C", "D", "D2", "E", "L", "R")
HALVES = ("dev", "holdout")


# ── checkpoints ──────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Expect:
    """What one target language's translation must / must not contain.

    ``must`` is a list of groups; every group must match, a group matches when
    any of its alternatives occurs.  ``must_not`` alternatives must all be
    absent.  Matching ignores case, accents, spacing and apostrophe style; for
    Latin text an alternative must start at a word start and, unless it ends
    with ``*``, end at a word end (``inspect*`` matches ``inspection``).
    """

    must: tuple[tuple[str, ...], ...] = ()
    must_not: tuple[str, ...] = ()


def E(*must: str | tuple[str, ...] | list[str], no: tuple[str, ...] | list[str] = ()) -> Expect:
    groups = tuple((m,) if isinstance(m, str) else tuple(m) for m in must)
    return Expect(must=groups, must_not=tuple(no))


@dataclass(frozen=True)
class Check:
    id: str
    group: str
    note: str  # why the right answer is right, for people reading results
    expect: dict[str, Expect]
    #: Score the translations of this many units before this one joined with
    #: it (group R: a sentence a PDF-to-Word layout broke over several lines;
    #: the app may put the words of one line into its neighbour's translation).
    span: int = 0

    def __post_init__(self) -> None:
        if self.group not in GROUPS:
            raise ValueError(f"{self.id}: unknown group {self.group}")
        if not self.expect:
            raise ValueError(f"{self.id}: no target language")


def ck(id: str, group: str, note: str, *, span: int = 0, **expect: Expect) -> Check:
    return Check(id=id, group=group, note=note, expect=dict(expect), span=span)


# ── terms (group C) ──────────────────────────────────────────────────────


@dataclass(frozen=True)
class Term:
    """A recurring source phrase and the renderings we can recognise.

    ``variants[target][label]`` lists alternatives (same matching as
    checkpoints) that count as rendering ``label``.
    """

    id: str
    source: str
    variants: dict[str, dict[str, tuple[str, ...]]]


def term(id: str, source: str, **variants: dict[str, list[str] | tuple[str, ...]]) -> Term:
    return Term(id=id, source=source, variants={k: {lab: tuple(a) for lab, a in v.items()} for k, v in variants.items()})


# ── Word documents ───────────────────────────────────────────────────────


@dataclass(frozen=True)
class H:
    level: int
    text: str
    check: Check | None = None


@dataclass(frozen=True)
class P:
    text: str
    check: Check | None = None
    style: str = ""  # e.g. "List Bullet"


@dataclass(frozen=True)
class T:
    rows: tuple[tuple[str, ...], ...]
    checks: dict[tuple[int, int], Check] = field(default_factory=dict)
    header_rows: int = 1


def table(rows: list[list[str]], checks: dict[tuple[int, int], Check] | None = None, header_rows: int = 1) -> T:
    return T(rows=tuple(tuple(r) for r in rows), checks=dict(checks or {}), header_rows=header_rows)


# ── Excel workbooks ──────────────────────────────────────────────────────


@dataclass
class Sheet:
    """One worksheet: plain cells plus the styling the table-region logic reads."""

    name: str
    cells: dict[str, object] = field(default_factory=dict)
    checks: dict[str, Check] = field(default_factory=dict)
    bold: set[str] = field(default_factory=set)
    fills: dict[str, str] = field(default_factory=dict)  # cell -> RRGGBB
    borders: set[str] = field(default_factory=set)
    merges: list[str] = field(default_factory=list)
    widths: dict[str, float] = field(default_factory=dict)

    def put(self, ref: str, value: object, check: Check | None = None) -> None:
        if ref in self.cells:
            raise ValueError(f"{self.name}!{ref} written twice")
        self.cells[ref] = value
        if check is not None:
            self.checks[ref] = check

    def block(
        self,
        origin: str,
        header: list[str] | None,
        rows: list[list[object]],
        *,
        title: str = "",
        checks: dict[tuple[int, int], Check] | None = None,
        header_fill: str = "D9E1F2",
        bold_header: bool = True,
        border: bool = True,
        title_merge: bool = True,
    ) -> None:
        """Write a little table with its top-left cell at ``origin``.

        ``checks`` keys are (data row, column) counted from 0 under the header.
        A title, when given, goes in the row above and is merged across.
        """
        col0, row0 = _split_ref(origin)
        width = max([len(header or [])] + [len(r) for r in rows])
        r = row0
        if title:
            self.put(_ref(col0, r), title)
            self.bold.add(_ref(col0, r))
            if title_merge and width > 1:
                self.merges.append(f"{_ref(col0, r)}:{_ref(col0 + width - 1, r)}")
            r += 1
        if header:
            for c, text in enumerate(header):
                ref = _ref(col0 + c, r)
                self.put(ref, text)
                if bold_header:
                    self.bold.add(ref)
                if header_fill:
                    self.fills[ref] = header_fill
                if border:
                    self.borders.add(ref)
            r += 1
        for i, values in enumerate(rows):
            for c, value in enumerate(values):
                if value is None or value == "":
                    continue
                ref = _ref(col0 + c, r + i)
                self.put(ref, value, (checks or {}).get((i, c)))
                if border:
                    self.borders.add(ref)
        for i, c in (checks or {}):
            ref = _ref(col0 + c, r + i)
            if ref not in self.cells:
                raise ValueError(f"{self.name}!{ref}: check on an empty cell")


_REF = re.compile(r"^([A-Z]+)(\d+)$")


def _split_ref(ref: str) -> tuple[int, int]:
    m = _REF.match(ref)
    if not m:
        raise ValueError(ref)
    col = 0
    for ch in m.group(1):
        col = col * 26 + (ord(ch) - 64)
    return col - 1, int(m.group(2))


def _ref(col: int, row: int) -> str:
    letters = ""
    col += 1
    while col:
        col, rem = divmod(col - 1, 26)
        letters = chr(65 + rem) + letters
    return f"{letters}{row}"


# ── a sample document ────────────────────────────────────────────────────


@dataclass
class Doc:
    id: str
    group: str  # main group; checks carry their own (B checks live in A docs)
    source: str  # "zh" | "fr" | "en"
    targets: tuple[str, ...]
    title: str
    body: list[H | P | T] = field(default_factory=list)  # docx
    sheets: list[Sheet] = field(default_factory=list)  # xlsx
    terms: list[Term] = field(default_factory=list)
    blind_all: bool = False  # every unit goes to the blind comparison (group E)
    #: Every unit holding one of ``terms`` goes to the blind comparison too
    #: (``zh-x1``: a term fixed wrongly but consistently still costs points).
    blind_terms: bool = False
    #: Written out as another file type (``tests/quality_bench/formats.py``):
    #: "pptx" / "txt" (from a Word sample) or "dxf" (from an Excel sample).  The
    #: units, their ids, checks and terms stay those of the Word / Excel sample.
    fmt: str = ""

    @property
    def base_kind(self) -> str:
        return "xlsx" if self.sheets else "docx"

    @property
    def kind(self) -> str:
        return self.fmt or self.base_kind

    @property
    def filename(self) -> str:
        return f"{self.id}.{self.kind}"

    # Units in writing order: (unit id, source text, check or None, context for the judge)
    def units(self) -> list[Unit]:
        out: list[Unit] = []
        if self.base_kind == "docx":
            p = 0
            heading = ""
            recent: list[str] = []
            t = 0
            for block in self.body:
                if isinstance(block, (H, P)):
                    if isinstance(block, H):
                        heading = block.text
                    out.append(Unit(f"p{p}", block.text, block.check, _context(heading, recent)))
                    recent = (recent + [block.text])[-3:]
                    p += 1
                else:
                    header = block.rows[0] if block.header_rows else ()
                    for r, row in enumerate(block.rows):
                        for c, text in enumerate(row):
                            if not str(text).strip():
                                continue
                            ctx = _context(heading, recent)
                            if header and r >= block.header_rows:
                                ctx += f"\n所在列的表头：{header[c]}\n所在行第一格：{row[0]}"
                            out.append(Unit(f"t{t}r{r}c{c}", str(text), block.checks.get((r, c)), ctx))
                    recent = (recent + [" | ".join(block.rows[0])])[-3:]
                    t += 1
        else:
            for s_index, sheet in enumerate(self.sheets):
                for ref in sorted(sheet.cells, key=lambda x: (_split_ref(x)[1], _split_ref(x)[0])):
                    value = sheet.cells[ref]
                    if not isinstance(value, str) or not value.strip():
                        continue
                    out.append(
                        Unit(f"s{s_index}!{ref}", value, sheet.checks.get(ref), _sheet_context(sheet, ref))
                    )
        return out

    def validate(self) -> None:
        seen: set[str] = set()
        texts: dict[str, str] = {}
        for unit in self.units():
            if unit.check is None:
                continue
            if unit.check.id in seen:
                raise ValueError(f"{self.id}: check {unit.check.id} used twice")
            seen.add(unit.check.id)
            extra = set(unit.check.expect) - set(self.targets)
            if extra:
                raise ValueError(f"{unit.check.id}: expectation for {sorted(extra)}, not a target of {self.id}")
            # The app translates identical text once (maple 12-02 #5): two checks
            # on the same source text would be judged on one translation.
            other = texts.get(unit.text)
            if other:
                raise ValueError(f"{unit.check.id}: same source text as {other}: {unit.text!r}")
            texts[unit.text] = unit.check.id
        for t in self.terms:
            if not any(t.source in u.text for u in self.units()):
                raise ValueError(f"{self.id}: term {t.id} {t.source!r} never occurs")
            missing = set(self.targets) - set(t.variants)
            if missing:
                raise ValueError(f"{t.id}: no variants for {sorted(missing)}")


@dataclass(frozen=True)
class Unit:
    id: str
    text: str
    check: Check | None
    context: str


def _context(heading: str, recent: list[str]) -> str:
    parts = []
    if heading:
        parts.append(f"所在章节：{heading}")
    if recent:
        parts.append("前文：" + " / ".join(recent))
    return "\n".join(parts)


def _sheet_context(sheet: Sheet, ref: str) -> str:
    """For the judge: what a person sees around the cell (row 1..3 above, left)."""
    col, row = _split_ref(ref)
    near: list[str] = []
    for dr, dc in ((-1, 0), (-2, 0), (0, -1), (0, -2)):
        other = _ref(col + dc, row + dr) if col + dc >= 0 and row + dr >= 1 else ""
        if other and isinstance(sheet.cells.get(other), str):
            near.append(f"{other}：{sheet.cells[other]}")
    up = [
        sheet.cells[_ref(col, r)]
        for r in range(1, row)
        if _ref(col, r) in sheet.bold and isinstance(sheet.cells.get(_ref(col, r)), str)
    ]
    out = [f"工作表：{sheet.name}"]
    if up:
        out.append(f"这一列上方加粗的格子：{' / '.join(up[-2:])}")
    if near:
        out.append("附近：" + "；".join(near))
    return "\n".join(out)


# ── matching ─────────────────────────────────────────────────────────────


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.replace("’", "'").replace("‘", "'").replace("`", "'").replace(" ", " ")
    text = re.sub(r"[‐‑‒–—-]", "-", text)
    text = re.sub(r"\s+", " ", text)
    return text.casefold().strip()


def _is_word_char(ch: str) -> bool:
    return ch.isalnum() and not _is_cjk(ch)


def _is_cjk(ch: str) -> bool:
    return "　" <= ch <= "鿿" or "豈" <= ch <= "﫿" or "가" <= ch <= "힯"


def contains(text: str, alternative: str) -> bool:
    """Does ``alternative`` occur in ``text`` (see ``Expect`` for the rules).

    ``*`` means "the word may go on here" and may sit after any word of the
    alternative (``joint* de dilatation`` matches ``joints de dilatation``).
    """
    hay = normalize(text)
    needle = normalize(alternative)
    if not needle.replace("*", ""):
        return False
    core = needle.replace("*", "")
    if _is_cjk(core[0]) and _is_cjk(core[-1]):
        return core.replace(" ", "") in hay.replace(" ", "")
    pattern = r"[0-9a-z]*".join(re.escape(part) for part in needle.split("*"))
    if _is_word_char(core[0]):
        pattern = r"(?<![0-9a-z])" + pattern
    if not needle.endswith("*") and _is_word_char(core[-1]):
        pattern += r"(?![0-9a-z])"
    return re.search(pattern, hay) is not None


def check_passes(expect: Expect, translation: str) -> bool:
    if not str(translation or "").strip():
        return False
    for group in expect.must:
        if not any(contains(translation, alt) for alt in group):
            return False
    return not any(contains(translation, alt) for alt in expect.must_not)


def term_labels(term_: Term, target: str, translation: str) -> set[str]:
    return {
        label
        for label, alts in term_.variants.get(target, {}).items()
        if any(contains(translation, alt) for alt in alts)
    }
