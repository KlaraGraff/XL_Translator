"""#277 实验：PDF 图像翻译提示词候选 v2（只在实验里用，不进软件）。"""

LANG_EN = {
    "zh": "Simplified Chinese",
    "zh_hant": "Traditional Chinese",
    "en": "English",
    "fr": "French",
    "ar": "Arabic",
}

BASE_V2 = (
    "Edit this document page image: produce the same page with all of its text translated into {lang}. "
    "Return one complete full-page image.\n"
    "Follow these rules in priority order (an earlier rule wins over a later one):\n"
    "1. Fixed page geometry. Keep the orientation, aspect ratio, margins and scale. Every table, form field, row, "
    "column, cell border, line, drawing, symbol, image, logo, stamp, signature, header and footer stays in exactly "
    "the same place at the same size. Never mirror, reorder, crop, rotate, redesign, add or remove anything. The "
    "physical left-to-right order of columns and fields must stay exactly as in the source, even for right-to-left "
    "languages.\n"
    "2. Complete translation. Translate every piece of readable source-language text: titles, headings, paragraphs, "
    "labels, field names, table headers and cells, checkbox options, notes, footnotes, legends, drawing annotations, "
    "leader notes, title-block fields and small print. Translate each text from its own source text; never copy a "
    "neighbouring label or repeat a cell. After translation no source-language text may remain except the items "
    "in rule 4.\n"
    "3. Faithful meaning. Keep the full meaning, including leading qualifiers, negations, conditions, quantities "
    "and list numbering. Use the standard technical term a professional would use in this kind of document. Do "
    "not summarize, explain, or invent text. If some text is too blurry to read, leave it as it is instead of "
    "guessing.\n"
    "4. Keep exactly as in the source: numbers, units, dates, codes, reference and document numbers, standard "
    "numbers (such as GB/T 50081), grid and axis labels, part and model numbers, email addresses, phone numbers, "
    "URLs, checkbox marks and their checked state, signatures, logos, stamps and seals, and any text already in "
    "{lang}. A cell that contains only such items stays unchanged. Personal names and company or project names "
    "written in another script are translated or romanized so a {lang} reader can read them.\n"
    "5. Fit and legibility. Put each translation inside its original text box or cell, in a similar font style, "
    "weight, colour and alignment. When the translation is longer, reduce the font size or wrap inside the same "
    "box rather than crossing borders or overlapping lines and other text. All text must be sharp, correctly "
    "spelled and made of complete, real characters; never draw garbled or made-up glyphs.\n"
    "Before returning the image, compare it with the source: same layout, every text translated once, nothing "
    "duplicated, every number identical."
)

GENERIC_V2 = (
    "Language: use natural, concise {lang} with short official document labels and compact noun phrases."
)

RULES_V2 = {
    "zh": (
        "Language: concise Simplified Chinese (简体中文) with standard mainland engineering and document "
        "terminology; short labels and field names, no Traditional characters, no verbose paraphrases."
    ),
    "zh_hant": (
        "Language: concise Traditional Chinese (繁體中文) with Taiwan standard characters and wording. Simplified "
        "Chinese source text is NOT already in the target language: convert every Chinese character on the page, "
        "including names, titles and short labels, to its Traditional form. Never output a Simplified character "
        "(for example write 這、們、說、國、體、會、檢測、報告、設計、層、門、電、圖, not 这、们、说、国、体、会、检测、报告、设计、层、门、电、图). "
        "Use Taiwan terms where they differ (for example 混凝土 stays 混凝土, 软件→軟體). Short engineering/document "
        "labels; no verbose paraphrases."
    ),
    "en": (
        "Language: concise professional English as used in engineering, administrative and document-control "
        "documents. Headings, field names, table headers and labels use compact official wording and short noun "
        "phrases, not explanatory sentences."
    ),
    "fr": (
        "Language: concise professional French as used in engineering, administrative and document-control "
        "documents. Use compact official French labels and standard short forms when space is tight; keep correct "
        "accents (é, è, à, ç) and French typography; avoid long clauses that would overflow the boxes."
    ),
    "ar": (
        "Language: concise Modern Standard Arabic. Write Arabic words with correctly joined, correctly shaped letters "
        "in right-to-left order inside each original text box or cell, right-aligned within that cell when useful. "
        "Only the text direction inside a cell changes: the page, the table, the column order and the row order are "
        "NOT mirrored. The source leftmost column stays leftmost and the source rightmost column stays rightmost; "
        "numeric columns, stamps, logos and signatures stay where they are. Keep digits as Western digits (0-9) "
        "exactly as in the source. Keep Latin company names, document numbers, dates, decimal separators, units, "
        "test codes and mixed-language identifiers stable, readable and left-to-right."
    ),
}


def build_v2(lang_code: str, display_name: str) -> str:
    lang = LANG_EN.get(lang_code, display_name)
    if lang_code not in LANG_EN and display_name:
        lang = display_name
    rule = RULES_V2.get(lang_code, GENERIC_V2.format(lang=lang))
    return BASE_V2.format(lang=lang) + "\n" + rule
