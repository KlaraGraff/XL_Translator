"""Type labels: what a piece of text is.  One vocabulary for the whole app.

Design doc ``docs/TRANSLATION_UPGRADE_DESIGN_2026-12-02.md`` 10.6–10.7: rules
pick the text they apply to by its label, never by the file type, so every
format — built-in or an extension — names the same thing the same way.  A
format that has a concept missing here adds it here, for every format to use;
it does not invent a private name.

``TextUnit.kind`` carries one of these.  Older spellings that adapters already
send (``"cell"``, ``"label"``, ``"endnote"`` …) are still accepted and mapped
by :func:`normalize_label`.  Labels nobody knows pass through unchanged.

Standard library only: extension adapters run in a plain Python process.
"""

from __future__ import annotations

#: A document's or a table's own title (the name above a table).
TITLE = "title"
#: A heading that opens a section.
HEADING = "heading"
#: Running text: a paragraph, a block of prose in a cell.
PARAGRAPH = "paragraph"
#: An entry of a bulleted or numbered list.
LIST_ITEM = "list_item"
#: A table's header cell (column or row header).
TABLE_HEADER = "table_header"
#: A table cell that is not a header.
TABLE_CELL = "table_cell"
#: The label half of a form ("Project name:" next to its value).
FORM_LABEL = "form_label"
#: Page header or footer.
HEADER_FOOTER = "header_footer"
#: Footnote or endnote.
FOOTNOTE = "footnote"
#: Text in a text box or shape.
TEXTBOX = "textbox"
#: A reviewer's comment or a cell note.
COMMENT = "comment"
#: A figure or table caption.
CAPTION = "caption"
#: Speaker notes under a slide.
NOTES = "notes"
#: One subtitle cue.
SUBTITLE = "subtitle"
#: Locked stretches (never translated): code, front matter, raw markup, link
#: reference definitions, a table's separator row.
CODE = "code"
FRONT_MATTER = "front_matter"
HTML = "html"
REFERENCE = "reference"
TABLE_SEPARATOR = "table_separator"
#: Anything else.
OTHER = "other"

LABELS = frozenset(
    {
        TITLE,
        HEADING,
        PARAGRAPH,
        LIST_ITEM,
        TABLE_HEADER,
        TABLE_CELL,
        FORM_LABEL,
        HEADER_FOOTER,
        FOOTNOTE,
        TEXTBOX,
        COMMENT,
        CAPTION,
        NOTES,
        SUBTITLE,
        CODE,
        FRONT_MATTER,
        HTML,
        REFERENCE,
        TABLE_SEPARATOR,
        OTHER,
    }
)

#: Older spellings still accepted from adapters.
ALIASES = {
    "cell": TABLE_CELL,
    "label": FORM_LABEL,
    "header": HEADER_FOOTER,
    "footer": HEADER_FOOTER,
    "endnote": FOOTNOTE,
    "text": PARAGRAPH,
}


def normalize_label(value: object, default: str = PARAGRAPH) -> str:
    """The vocabulary's spelling of ``value``; unknown labels are kept as given, empty ones get ``default``."""
    text = str(value or "").strip()
    if not text:
        return default
    return ALIASES.get(text, text)
