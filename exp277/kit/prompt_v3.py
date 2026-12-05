"""#277 第二轮：v2b（修正 v2 的问题）和 v3（文字模型先翻好，图像模型照着画）。只在实验里用。"""
import prompt_v2 as v2

# v2 的第 4 条把拉丁字母的品牌/人名也改写了（阿语把 Philips 写成阿拉伯字母），这里收紧。
BASE_V2B = v2.BASE_V2.replace(
    "Personal names and company or project names written in another script are translated or romanized so a "
    "{lang} reader can read them.",
    "Keep names already written in Latin letters (companies, brands, people) unchanged. Names written in Chinese "
    "characters: for a Chinese target only convert the character form; for other targets write people's names in "
    "pinyin and translate company and project names. Keep units as written (kg stays kg).",
)

# v2 第一轮里阿语表格出现过整表镜像：阿语规则回到旧版原文（修 bug 时加的），只加一句字母连写。
RULES_V2B = dict(v2.RULES_V2)
RULES_V2B["ar"] = (
    "Language: use concise Modern Standard Arabic with correct right-to-left text flow inside each original text box or "
    "table cell, with correctly joined and shaped Arabic letters. Preserve the original physical table and form layout exactly: the source leftmost column must "
    "remain leftmost, the source rightmost column must remain rightmost, and columns must not be switched into "
    "right-to-left order. Do not mirror the page, table, column order, row order, coordinate system, numeric "
    "columns, stamps, logos, or signatures. Right-align Arabic text inside its existing cell when useful, but "
    "never move that cell. Keep Latin company names, project names, document numbers, dates, decimal separators, "
    "units, test codes, contacts, stamps, signatures, logos, and mixed-language identifiers stable and readable."
)


def build_v2b(lang_code: str, display_name: str) -> str:
    lang = v2.LANG_EN.get(lang_code, display_name)
    rule = RULES_V2B.get(lang_code, v2.GENERIC_V2.format(lang=lang))
    return BASE_V2B.format(lang=lang) + "\n" + rule


def build_v3(lang_code: str, display_name: str, pairs: list[tuple[str, str]]) -> str:
    lang = v2.LANG_EN.get(lang_code, display_name)
    lines = "\n".join(f"{s} => {t}" for s, t in pairs if s and t)
    return (
        build_v2b(lang_code, display_name)
        + "\nApproved translations: the page text below was already translated by a professional translator and "
        "checked. For every listed source text, write exactly the given {lang} text in its place; do not translate "
        "it again, shorten it, or change its wording or numbers. Only text that is not listed is translated by you.\n"
        .format(lang=lang)
        + lines
    )


def translation_request(lang_name: str, segments: list[str]) -> list[dict]:
    import json
    return [
        {"role": "system", "content": (
            f"You are a professional translator of engineering and administrative documents. Translate each item "
            f"into {lang_name}. Items are labels, table cells and sentences from one document page; keep them "
            "concise like the original document labels. Keep numbers, codes, units, dates and Latin-letter brand and "
            "people names unchanged. For Chinese people's names into non-Chinese targets use pinyin; translate "
            "company and project names. Return only a JSON array of strings, same length and order as the input.")},
        {"role": "user", "content": json.dumps(segments, ensure_ascii=False)},
    ]
