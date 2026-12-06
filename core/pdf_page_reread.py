"""扫描页上读出的编号、数字再读一遍，读不准的才请用户对照原图确认（#277 后续）。

整页图像翻译前，扫描页的字由能看图的模型看着整页画框图逐框读（core/pdf_page_text_list.py），
错字 1–3%，错的多是模糊的门号、日期、编号（M0921 读成 M1021）。图像模型照着清单画，读错的
编号会被原样画进译图里。所以含数字的行再读：

- 和第一遍一样看整页，只给这些行画框，再读一遍（read_page_boxes）。不裁小块单独读：#277 再读实验
  里重度模糊页的小块没有上下文，模型乱编（一页 53 行错 42 行），多数票反把对的改错；
- 和第一遍一样就用；不一样再读一遍，三遍里有两遍一样就取它（maple 12-06：能自己解决的就不要
  留着复核）；
- 三遍各不相同，或多数那一方模型都说看不清（unsure），才记成一处「需复核」：对比窗口里红框圈出
  那一处，用户点选读法或自己填（ui/src/views/workspace-pdf-review-spots.ts）。

每处需复核记成一个 dict（PdfPageRecord.reading_spots），也是快照里给界面的样子：
    id        这一页里的编号，从 1 起
    box       在页面上的位置，按页宽高的比例 [x0, y0, x1, y1]
    readings  几种读法（第一种是交给图像模型画的那一种）
    drawn     交给图像模型画的读法
    reason    disagree（三遍对不上）/ unsure（模型说看不清）
    choice    用户确认的读法；没确认时为空
    redrawn   按用户改的读法重画过了
    literal   这一行在清单里是「原文 => 原文」（编号、数字原样画）
    lang      这一行的原文语言（改了读法要重翻时用）
用户选的和 drawn 一样就不用重画；全页都这样时不调模型，直接算确认完（core/pdf_page_actions.py）。
"""

from __future__ import annotations

import contextlib
import copy
import re
import unicodedata
from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from loguru import logger

# 一页最多再读这么多行：图纸上尺寸数字成百上千，全读太贵；超出的先读第一遍说看不清的
MAX_RECHECK_ROWS = 160
# 再读时框旁给不给本地识别的读法当提示（#277 再读实验 w1 定）。不给第一遍模型的读法，免得照抄
REREAD_WITH_HINTS = True
REREAD_NOTE = "Second look: read each numbered box again carefully from the page; these lines hold codes and numbers. "
_HINT_SENTENCE = "A local OCR reading is given for each box as a hint; it may be wrong. "
_HINT_HEADER = "Boxes (id: local reading):\n"

# 重画后核对：新译图（清楚）上那几处裁成小块拼成一张印了编号的单子读（build_sheet）。不一块一张图
# 发：实验里模型按附图顺序数会对错一位。一次最多读几小块
CROPS_PER_READ = 12
# 小块放大到至少 128 像素高，最多放大 4 倍
CROP_MIN_HEIGHT = 128
CROP_MAX_SCALE = 4.0
# 编号单：左边留一栏印红色编号，小块之间留白加一条灰线；太宽的小块缩到这么宽
SHEET_LABEL_WIDTH = 120
SHEET_GAP = 24
SHEET_MAX_STRIP_WIDTH = 1600

CROP_PROMPT = (
    "The attached image is a sheet of strips cut from a scanned document page, stacked top to bottom and "
    "separated by grey lines. Each strip has its id printed in red in the left margin, like [1], [2]. "
    "Transcribe the printed text in each strip exactly, character by character: digits, letters (keep "
    "upper/lower case), punctuation, units, symbols and Chinese characters. Only read what is inside that "
    "strip, never text from the strip above or below, and do not read the red id. Do not correct, complete "
    "or guess from context. If any character is too blurry to be sure, still give your best reading and set "
    "unsure to true. If a strip shows no text, give an empty text. Reply with JSON only, one entry per id: "
    '{"boxes": [{"id": 1, "text": "...", "unsure": false}]}'
)

AskFn = Callable[[str, str, list[Path]], str]

SPOT_REASON_DISAGREE = "disagree"
SPOT_REASON_UNSURE = "unsure"


def _unify(text: str) -> str:
    text = unicodedata.normalize("NFKC", str(text or ""))
    return text.replace("–", "-").replace("—", "-").replace("−", "-").replace("·", "-")


def norm(text: str) -> str:
    """比较读法时用：全角半角、各种横线一样，不管空格。"""
    return re.sub(r"\s+", "", _unify(text))


def needs_recheck(row: dict) -> bool:
    """要再读的行：从图上读出来的（不是文字层的字）、至少两个字、里面有数字。"""
    text = norm(row.get("source_text", ""))
    return (row.get("origin") in {"model_read", "ocr"} and bool(row.get("display_box"))
            and len(text) >= 2 and any(ch.isdigit() for ch in text))


# ── 裁块 ────────────────────────────────────────────────────────────────────


def reread_prompt(rows: list[dict]) -> str:
    """再读的提示词：和第一遍同一套（整页 + 标了号的框），开头注明是再看一遍。REREAD_WITH_HINTS 时框旁
    给本地识别的读法（不给第一遍模型的读法，免得照抄）。"""
    from core.pdf_page_text_list import READ_BOXES_PROMPT, one_line

    if REREAD_WITH_HINTS:
        hints = "\n".join(f"{number}: {one_line(str(row.get('ocr_text') or row.get('source_text') or ''))}"
                          for number, row in enumerate(rows, 1))
        return REREAD_NOTE + READ_BOXES_PROMPT + hints
    prompt = READ_BOXES_PROMPT.replace(_HINT_SENTENCE, "").replace(_HINT_HEADER, "Box ids:\n")
    return REREAD_NOTE + prompt + "\n".join(str(number) for number in range(1, len(rows) + 1))


def read_page_boxes(rows: list[dict], page_pdf: Path, work_dir: Path, ask: AskFn,
                    render_lock: Any = None) -> list[tuple[str, bool] | None]:
    """整页再读这几行：只给这几行画框，模型照样看整页（有上下文）。返回 [(读法, 看不清)]，和 rows
    一一对应；没读到的为 None。行多时分组同时问，一组失败只丢这一组。"""
    from core.pdf_page_text_list import MAX_BOXES_PER_READ, box_images, parse_box_reply
    from core.prompt_cache import carry_meter

    groups = [rows[start:start + MAX_BOXES_PER_READ] for start in range(0, len(rows), MAX_BOXES_PER_READ)]
    if not groups:
        return []
    with render_lock or contextlib.nullcontext():
        images = [box_images(page_pdf, group, work_dir / f"group{number}") for number, group in enumerate(groups, 1)]

    def read(index: int) -> dict[int, tuple[str, bool]]:
        return parse_box_reply(ask(reread_prompt(groups[index]), "Read every box.", list(images[index])))

    out: list[tuple[str, bool] | None] = []
    with ThreadPoolExecutor(max_workers=min(len(groups), 4)) as pool:
        futures = [pool.submit(carry_meter(read), index) for index in range(len(groups))]
        for group, future in zip(groups, futures):
            try:
                readings = future.result()
            except Exception as exc:  # noqa: BLE001 - this group simply was not re-read
                logger.debug(f"[PDF] 编号整页再读有一组没读成：{exc!r}")
                readings = {}
            for number in range(1, len(group) + 1):
                text, unsure = readings.get(number, ("", False))
                out.append((text.strip(), unsure) if text.strip() else None)
    return out


def build_sheet(crops: list[Path], path: Path) -> Path:
    """几小块从上到下拼成一张图，左边红字印 [1]、[2]……，块之间留白加灰线。模型按印在图上的编号回答，
    不靠附图顺序（实验里按附图顺序数会错一位）。"""
    from PIL import Image, ImageDraw, ImageFont

    pieces = []
    for crop in crops:
        with Image.open(crop) as picture:
            piece = picture.convert("RGB")
        if piece.width > SHEET_MAX_STRIP_WIDTH:
            factor = SHEET_MAX_STRIP_WIDTH / piece.width
            piece = piece.resize((SHEET_MAX_STRIP_WIDTH, max(1, int(piece.height * factor))),
                                 Image.Resampling.LANCZOS)
        pieces.append(piece)
    width = SHEET_LABEL_WIDTH + max(piece.width for piece in pieces) + SHEET_GAP
    height = sum(piece.height for piece in pieces) + SHEET_GAP * (len(pieces) + 1)
    sheet = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=40)
    top = SHEET_GAP
    for number, piece in enumerate(pieces, 1):
        sheet.paste(piece, (SHEET_LABEL_WIDTH, top))
        label_y = top + max(0, (piece.height - 44) // 2)
        draw.text((10, label_y), f"[{number}]", fill=(220, 0, 0), font=font)
        line_y = top + piece.height + SHEET_GAP // 2
        if number < len(pieces):
            draw.line([(0, line_y), (width, line_y)], fill=(150, 150, 150), width=2)
        top += piece.height + SHEET_GAP
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    return path


def read_crops(crops: list[Path], ask: AskFn) -> list[tuple[str, bool] | None]:
    """请模型读每一小块：[(读法, 看不清)]，和 crops 一一对应；没读到的为 None。

    每 CROPS_PER_READ 块拼成一张编号单问一次，几组同时问。一组失败只丢这一组（那几行当没再读）。"""
    from core.pdf_page_text_list import parse_box_reply
    from core.prompt_cache import carry_meter

    groups = [crops[start:start + CROPS_PER_READ] for start in range(0, len(crops), CROPS_PER_READ)]
    if not groups:
        return []

    def read(group: list[Path], index: int) -> dict[int, tuple[str, bool]]:
        sheet = build_sheet(group, group[0].parent / "sheets" / f"{group[0].stem}-{index}.png")
        return parse_box_reply(ask(CROP_PROMPT, "Read every numbered strip.", [sheet]))

    out: list[tuple[str, bool] | None] = []
    with ThreadPoolExecutor(max_workers=min(len(groups), 4)) as pool:
        futures = [pool.submit(carry_meter(read), group, index) for index, group in enumerate(groups)]
        for group, future in zip(groups, futures):
            try:
                readings = future.result()
            except Exception as exc:  # noqa: BLE001 - this group simply was not re-read
                logger.debug(f"[PDF] 编号小块再读有一组没读成：{exc!r}")
                readings = {}
            for number in range(1, len(group) + 1):
                text, unsure = readings.get(number, ("", False))
                out.append((text.strip(), unsure) if text.strip() else None)
    return out


# ── 投票 ────────────────────────────────────────────────────────────────────


def vote(reads: list[tuple[str, bool] | None]) -> tuple[str, str]:
    """几遍读法 → (结论, 采用的读法)。结论：agree（采用）、more（要再读一遍）、
    disagree / unsure（需复核，采用的读法是第一遍的）。第一遍总在。

    - 前两遍一样：采用；
    - 只有两遍且不一样：再读一遍；
    - 三遍里有两遍以上一样：采用它，除非这几遍模型都说看不清；
    - 三遍各不相同：需复核。
    没读到的那一遍不算（小块读失败时第一遍照旧用）。"""
    got = [r for r in reads if r is not None and norm(r[0])]
    first = got[0][0] if got else ""
    if len(got) < 2:
        return "agree", first
    if norm(got[0][0]) == norm(got[1][0]):
        return "agree", got[0][0]
    if len(got) < 3:
        return "more", first
    counts = Counter(norm(text) for text, _ in got)
    best, count = counts.most_common(1)[0]
    if count >= 2:
        majority = [(text, unsure) for text, unsure in got if norm(text) == best]
        if all(unsure for _, unsure in majority):
            return SPOT_REASON_UNSURE, first
        return "agree", majority[0][0]
    return SPOT_REASON_DISAGREE, first


def distinct_readings(reads: list[tuple[str, bool] | None]) -> list[str]:
    """给用户选的几种读法：去重（按 norm），第一遍的在最前。"""
    seen: set[str] = set()
    out: list[str] = []
    for read in reads:
        if read is None or not norm(read[0]) or norm(read[0]) in seen:
            continue
        seen.add(norm(read[0]))
        out.append(read[0].strip())
    return out


# ── 一页 ────────────────────────────────────────────────────────────────────


def recheck_rows(rows: list[dict], page_pdf: Path, work_dir: Path, ask: AskFn, *,
                 page_size_px: tuple[float, float], should_stop: Callable[[], bool] = lambda: False,
                 render_lock: Any = None) -> tuple[list[dict], int]:
    """含数字的行整页再读、投票。读法有多数的直接改进 row["source_text"]；对不上的行记成需复核
    （row["reading_spot"] = 编号，读法留第一遍的）。返回 (需复核, 再读了几行)。

    rows 里第一遍的读法就是 row["source_text"]，看不清标在 row["model_read_unsure"]。"""
    targets = [row for row in rows if needs_recheck(row)]
    if len(targets) > MAX_RECHECK_ROWS:
        # 第一遍说看不清的先读，其余按页面上的顺序
        targets.sort(key=lambda row: not row.get("model_read_unsure"))
        targets = targets[:MAX_RECHECK_ROWS]
    if not targets or should_stop():
        return [], 0
    reads: list[list[tuple[str, bool] | None]] = [
        [(str(row["source_text"]), bool(row.get("model_read_unsure")))] for row in targets
    ]
    second = read_page_boxes(targets, page_pdf, work_dir / "second", ask, render_lock)
    for index, read in enumerate(second):
        reads[index].append(read)
    again = [index for index, r in enumerate(reads) if vote(r)[0] == "more"]
    if again and not should_stop():
        third = read_page_boxes([targets[index] for index in again], page_pdf, work_dir / "third", ask, render_lock)
        for index, read in zip(again, third):
            reads[index].append(read)
    width, height = page_size_px
    spots: list[dict] = []
    for row, row_reads in zip(targets, reads):
        verdict, text = vote(row_reads)
        if verdict == "agree":
            if norm(text) != norm(row["source_text"]):
                row["first_read_text"] = row["source_text"]
                row["source_text"] = text
            continue
        if verdict == "more":
            # 第三遍没读到：两种读法对不上，也要用户看
            verdict = SPOT_REASON_DISAGREE
        x0, y0, x1, y1 = (float(v) for v in row["display_box"])
        spot = {
            "id": len(spots) + 1,
            "box": [round(x0 / width, 5), round(y0 / height, 5), round(x1 / width, 5), round(y1 / height, 5)],
            "readings": distinct_readings(row_reads),
            "drawn": str(row["source_text"]),
            "reason": verdict,
            "choice": "",
            "redrawn": False,
            "literal": False,
            "lang": "",
        }
        row["reading_spot"] = spot["id"]
        spots.append(spot)
    return spots, len(targets)


# ── 用户确认 ────────────────────────────────────────────────────────────────


def spot_open(spot: dict) -> bool:
    """还没确认的一处。"""
    return not str(spot.get("choice") or "").strip()


def spot_changed(spot: dict) -> bool:
    """确认的读法和画的不一样。"""
    return not spot_open(spot) and norm(spot.get("choice", "")) != norm(spot.get("drawn", ""))


def spot_waits_redraw(spot: dict) -> bool:
    """改了读法、还没重画（或重画后再读，图上还不是确认的读法）。"""
    return spot_changed(spot) and (not spot.get("redrawn") or spot.get("redraw_ok") is False)


def page_spots_unsettled(spots: list[dict]) -> int:
    """这一页还要用户管的处数：没确认的 + 改了还没重画的。"""
    return sum(1 for spot in spots if spot_open(spot) or spot_waits_redraw(spot))


def public_spots(spots: list[dict]) -> list[dict[str, Any]]:
    """快照里给界面的样子（不含内部用的 literal、lang）。"""
    keys = ("id", "box", "readings", "drawn", "reason", "choice", "redrawn", "redraw_ok")
    return [{key: copy.deepcopy(spot.get(key)) for key in keys} for spot in spots]


def corrected_pairs(pairs: list[tuple[str, str]], spots: list[dict],
                    retranslate: Callable[[str, str], str] | None) -> tuple[list[tuple[str, str]], list[int]]:
    """把用户改过、还没重画的读法换进清单。返回 (新清单, 换上的编号)。

    编号、数字那种（literal）原文译文都换成新读法；要翻的那种，新读法交 retranslate(原文, 语言) 重翻，
    重翻不了时在原译文里把不同的那几个字照样换掉（编号在译文里一般原样出现）。"""
    from core.pdf_image_list_prompt import one_line

    out = list(pairs)
    applied: list[int] = []
    for spot in spots:
        if not spot_waits_redraw(spot):
            continue
        old = one_line(spot.get("drawn", ""))
        new = one_line(spot.get("choice", ""))
        if any(source == new for source, _ in out):
            # 已经换进去过（上次重画失败，或重画后图上还不对、再画一次）
            applied.append(int(spot["id"]))
            continue
        index = next((i for i, (source, _) in enumerate(out) if source == old), None)
        if spot.get("literal") or index is None:
            target = new
        else:
            target = ""
            if retranslate is not None:
                try:
                    target = one_line(retranslate(new, str(spot.get("lang") or "")))
                except Exception as exc:  # noqa: BLE001 - fall back to swapping the differing characters
                    logger.debug(f"[PDF] 改过的读法重翻失败：{exc!r}")
            if not target:
                target = _swap_changed_part(out[index][1], old, new)
        if index is None:
            out.append((new, target))
        else:
            out[index] = (new, target)
        applied.append(int(spot["id"]))
    return out, applied


def _swap_changed_part(translation: str, old: str, new: str) -> str:
    """old → new 里改了的编号、数字（含数字的那几段），在译文里照样换；对不上（段数不同、译文里找不到）
    就把新读法附在译文后面，图像模型照着画。"""
    old_tokens = _CODE_TOKEN.findall(old)
    new_tokens = _CODE_TOKEN.findall(new)
    if len(old_tokens) != len(new_tokens):
        return f"{translation} ({new})"
    result = translation
    for before, after in zip(old_tokens, new_tokens):
        if before == after:
            continue
        if before not in result:
            return f"{translation} ({new})"
        result = result.replace(before, after, 1)
    return result


# 编号、数字那一段：连着的字母、数字、汉字和 . / : - 里含数字的
_CODE_TOKEN = re.compile(r"[0-9A-Za-z\u4e00-\u9fff./:-]*[0-9][0-9A-Za-z\u4e00-\u9fff./:-]*")


# ── 重画后核对 ──────────────────────────────────────────────────────────────


def check_redrawn(image_path: Path, spots: list[dict], ask: AskFn) -> dict[int, bool]:
    """按用户改的读法重画以后，把新译图上那几处裁下来再读，看画上的是不是确认的读法。

    返回 {编号: 对不对}；读不出来的不算（不在结果里）。只比含数字的那几段（编号、日期）：要翻的行，
    译文里别的字本来就和原文不一样。"""
    from PIL import Image

    if not spots:
        return {}
    work_dir = image_path.parent / f".redraw_check_{image_path.stem}"
    work_dir.mkdir(parents=True, exist_ok=True)
    crops: list[Path] = []
    try:
        with Image.open(image_path) as image:
            picture = image.convert("RGB")
        width, height = picture.size
        for spot in spots:
            x0, y0, x1, y1 = (float(v) for v in spot["box"])
            box_h = max(8.0, (y1 - y0) * height)
            # 译图和原图版式大致一样，但字可能挪了一点：比再读原图时多留些边
            left = max(0, int(x0 * width - 2 * box_h))
            top = max(0, int(y0 * height - box_h))
            right = min(width, int(x1 * width + 2 * box_h))
            bottom = min(height, int(y1 * height + box_h))
            piece = picture.crop((left, top, max(left + 1, right), max(top + 1, bottom)))
            factor = min(CROP_MAX_SCALE, max(1.0, CROP_MIN_HEIGHT / max(1, piece.height)))
            if factor > 1.0:
                piece = piece.resize((max(1, int(piece.width * factor)), max(1, int(piece.height * factor))),
                                     Image.Resampling.LANCZOS)
            path = work_dir / f"spot{int(spot['id']):03d}.png"
            piece.save(path)
            crops.append(path)
        reads = read_crops(crops, ask)
    finally:
        import shutil

        shutil.rmtree(work_dir, ignore_errors=True)
    result: dict[int, bool] = {}
    for spot, read in zip(spots, reads):
        if read is None:
            continue
        seen = norm(read[0])
        tokens = [norm(token) for token in _CODE_TOKEN.findall(_unify(spot.get("choice", "")))]
        result[int(spot["id"])] = all(token in seen for token in tokens) if tokens else norm(spot["choice"]) in seen
    return result
