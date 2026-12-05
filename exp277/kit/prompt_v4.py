"""#277 第三轮 v4：v3（文字模型先翻好）+ 先判断原文语言，按「原文 → 目标」这一对加规则。只在实验里用。

产品里判断语言可以用现成的 core/language_preflight（拿不准再问模型）；实验里先用字形判断。
"""
import re
import prompt_v2 as v2
import prompt_v3 as v3

SIMP = set("这们说国体会检测报设计层门电图单项结论审核批准养护龄试达验级组复备异议责签发编号页据样状态缺乐书车东专务")
TRAD = set("這們說國體會檢測報設計層門電圖單項結論審核批準養護齡試達驗級組複備異議責簽發編號頁據樣狀態缺樂書車東專務")
NAMES = {"zh": "Simplified Chinese", "zh_hant": "Traditional Chinese", "en": "English", "fr": "French",
         "ar": "Arabic", "latin": "a Latin-script language"}


def detect_source_languages(segments: list[str]) -> list[str]:
    text = "".join(segments)
    han = len(re.findall(r"[一-鿿]", text))
    arabic = len(re.findall(r"[؀-ۿ]", text))
    latin_words = re.findall(r"[A-Za-zÀ-ÿ]{3,}", text)
    found = []
    if han >= 5:
        s = sum(ch in SIMP for ch in text)
        t = sum(ch in TRAD for ch in text)
        found.append("zh_hant" if t > s else "zh")
    if arabic >= 5:
        found.append("ar")
    if len(latin_words) >= 5:
        fr = sum(w.lower() in {"le", "la", "les", "des", "pour", "avec", "et", "du"} for w in re.findall(r"[A-Za-zÀ-ÿ]+", text))
        found.append("fr" if fr >= 3 else "en")
    return found or ["unknown"]


def pair_rules(src: str, tgt: str) -> str:
    rules = []
    if src == "zh" and tgt == "zh_hant":
        rules.append("The source is Simplified Chinese, which is NOT the target language even though it is also "
                     "Chinese: every Chinese character on the page, including names, short labels and table headers, "
                     "must be rewritten in its Traditional form. Nothing Chinese may be left as it is.")
    if src == "zh_hant" and tgt == "zh":
        rules.append("The source is Traditional Chinese: rewrite every Chinese character in Simplified form.")
    if src in ("zh", "zh_hant") and tgt not in ("zh", "zh_hant"):
        rules.append("The source is Chinese: after translation no Chinese character may remain anywhere on the page "
                     "(including dates written with 年月日, names and title-block fields), except inside stamps and seals. "
                     "Write Chinese people's names in pinyin (e.g. 王建国 → Wang Jianguo).")
    if tgt == "ar" and src != "ar":
        rules.append(f"The source is written left-to-right ({NAMES.get(src, src)}). Only the text inside each cell "
                     "becomes right-to-left; the table and form keep their left-to-right geometry exactly as in the source.")
    if src in ("en", "fr", "latin") and tgt in ("zh", "zh_hant", "ar"):
        rules.append("Brand, supplier and people's names written in Latin letters stay in Latin letters.")
    return " ".join(rules)


def build_v4(lang_code: str, display_name: str, pairs, segments: list[str]) -> str:
    srcs = [s for s in detect_source_languages(segments) if s != lang_code]
    head = "Source language(s) detected on this page: " + ", ".join(NAMES.get(s, s) for s in srcs) + "." if srcs else ""
    extra = " ".join(r for r in (pair_rules(s, lang_code) for s in srcs) if r)
    base = v3.build_v2b(lang_code, display_name)
    tail = v3.build_v3(lang_code, display_name, pairs)[len(base):]
    return base + ("\n" + head if head else "") + ("\n" + extra if extra else "") + tail
