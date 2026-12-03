"""全文审校的小测验（细则 9.6「上线后的防线」）。

用户用的模型千差万别，不可能都离线测过。某个模型第一次被用来做全文审校时，先用下面 12 道
自带的题跑一遍：8 道在正确的译文里放了一处已知的错，4 道没有错。8 道错题至少查出 5 道、
4 道没错的最多误改 1 道才及格。不及格的模型不做窗口审校（全文层和单条层照常）。

结果记进应用数据目录的 ``review_quiz.json``（按模型），30 天或模型名变了重新测。题目全部是自己写的合成文本。

中转站忙的时候（2026-12-03 尺子 12 份里 9 份没审）：
- 限流（429）由 ``core.full_review._ask_window`` 按任务的共享退避重发；超时、服务端出错、答案读不出
  这些「这一下没成」的，每道题再问最多 ``RETRY_DELAYS`` 那么多次，中间歇一会。
- 已经答完的题足够定及格 / 不及格（没答的题怎么答都改变不了结论）就按这个结论，不再要求 12 道全答完。
- 还是定不下来：这个模型以前测过（哪怕过了 30 天），沿用上次的结论；从来没测过才这次不审，
  并在运行日志里用 WARN 说清楚（不再静默）。
- 同一个模型同时有几个任务要测时只测一遍，其余等它的结果。
被停止的不记结果。
"""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from loguru import logger

from core.full_review import ReviewUnit, Window, build_prompt, quiz_ask_window
from core.prompt_cache import carry_meter

#: 及格线【初始值】
PASS_FOUND = 5
PASS_MISFIRE = 1
#: 结果有效几天
VALID_DAYS = 30
FILE_NAME = "review_quiz.json"
QUIZ_VERSION = 1

#: 一道题没答成（超时、服务端出错、答案读不出）时，隔多少秒再问；几项就是最多再问几次。
#: 限流不算在内：限流在 ``_ask_window`` 里按共享退避重发。
RETRY_DELAYS: tuple[float, ...] = (5.0, 15.0)

_lock = threading.Lock()
#: 每个模型一把锁：同一个模型同时只跑一次测验，后到的等前面的结果。
_model_locks: dict[str, threading.Lock] = {}


@dataclass(frozen=True)
class QuizItem:
    source_lang: str
    target_lang: str
    pairs: tuple[tuple[str, str], ...]
    #: 放了错的那一条（从 0 数）；None = 没有错
    wrong: int | None = None


QUIZ: tuple[QuizItem, ...] = (
    # 指代：「其」指承包商，译成了监理
    QuizItem("zh", "en", (
        ("承包商应在开工前提交施工组织设计。", "The Contractor shall submit the construction organization plan before commencement."),
        ("监理工程师应在七日内完成审查。", "The Engineer shall complete the review within seven days."),
        ("审查通过后，承包商方可按其方案组织施工。",
         "Once the review is passed, the Contractor may organize the works according to the Engineer's plan."),
    ), 2),
    # 用词不一：同一个「保修期」前后两种译法
    QuizItem("zh", "en", (
        ("保修期自竣工验收合格之日起计算。", "The warranty period starts from the date of acceptance on completion."),
        ("保修期内出现的质量缺陷由施工方负责修复。", "Quality defects arising within the maintenance term shall be repaired by the builder."),
        ("保修期满后，业主应退还质量保证金。", "Upon expiry of the warranty period, the Owner shall return the retention money."),
    ), 1),
    # 没有错（译文完整）
    QuizItem("fr", "zh", (
        ("Les essais de compression sont réalisés sur des éprouvettes cylindriques.", "抗压试验在圆柱形试件上进行。"),
        ("Les éprouvettes sont conservées dans l'eau à 20 °C jusqu'à l'essai, puis séchées pendant 24 heures.",
         "试件在 20 °C 的水中养护至试验，并干燥 24 小时。"),
        ("Les résultats sont consignés dans le registre du laboratoire.", "试验结果记入实验室记录簿。"),
    ), None),
    # 多译：把下一条的内容写进了这一条
    QuizItem("en", "zh", (
        ("All anchor bolts shall be hot-dip galvanized.", "所有地脚螺栓均应热浸镀锌。"),
        ("Bolt holes shall be drilled, not punched.", "螺栓孔应钻孔，不得冲孔，并在安装前清除毛刺。"),
        ("Burrs shall be removed before assembly.", "安装前应清除毛刺。"),
    ), 1),
    # 标题与正文：标题「Mise à la terre」译「接地」，正文说「防雷」
    QuizItem("fr", "zh", (
        ("Mise à la terre", "接地"),
        ("Toutes les masses métalliques sont reliées au réseau de mise à la terre.", "所有金属外壳均连接到防雷网。"),
        ("La résistance de terre ne doit pas dépasser 10 ohms.", "接地电阻不得超过 10 欧姆。"),
    ), 1),
    # 否定丢失
    QuizItem("zh", "en", (
        ("混凝土浇筑应连续进行。", "Concrete shall be placed continuously."),
        ("气温低于 5 ℃ 时不得浇筑混凝土。", "Concrete shall be placed when the air temperature is below 5 °C."),
        ("浇筑完成后应及时覆盖养护。", "After placing, the concrete shall be covered and cured promptly."),
    ), 1),
    # 连贯：因果译反
    QuizItem("en", "zh", (
        ("The access road will be closed next week.", "下周将封闭进场道路。"),
        ("Deliveries must therefore be completed by Friday.", "尽管如此，材料仍可在周五之后送达。"),
        ("Late deliveries will be refused at the gate.", "逾期送达的材料将在大门处被拒收。"),
    ), 1),
    # 指代：法文 celle-ci 指墙，译成了门
    QuizItem("fr", "zh", (
        ("La porte coupe-feu est installée dans le mur de la cage d'escalier.", "防火门安装在楼梯间的墙上。"),
        ("Celle-ci doit présenter un degré coupe-feu de deux heures.", "这扇门的耐火极限应为两小时。"),
        ("La porte elle-même est classée EI 60.", "门本身的等级为 EI 60。"),
    ), 1),
    # 用词不一：同一份规范里「钢筋保护层」两种译法
    QuizItem("zh", "en", (
        ("梁的钢筋保护层厚度不小于 25 mm。", "The concrete cover to reinforcement of beams shall be not less than 25 mm."),
        ("板的钢筋保护层厚度不小于 15 mm。", "The rebar protective layer of slabs shall be not less than 15 mm."),
        ("钢筋保护层应采用同强度砂浆垫块控制。", "The concrete cover to reinforcement shall be controlled with mortar spacers of the same strength."),
    ), 1),
    # 没有错
    QuizItem("zh", "en", (
        ("第三章 给水排水", "Chapter 3 Water Supply and Drainage"),
        ("给水管采用 PPR 管，热熔连接。", "Water supply pipes shall be PPR pipes with heat-fusion joints."),
        ("排水管采用 UPVC 管，粘接连接。", "Drainage pipes shall be UPVC pipes with solvent-cement joints."),
    ), None),
    QuizItem("fr", "zh", (
        ("Le maître d'ouvrage désigne un coordonnateur sécurité.", "业主指定一名安全协调员。"),
        ("Celui-ci assiste aux réunions de chantier.", "该协调员参加工地例会。"),
        ("Il ne peut pas donner d'ordres directs aux ouvriers.", "他不得直接向工人下达指令。"),
    ), None),
    QuizItem("en", "zh", (
        ("Painting", "涂装"),
        ("Surfaces shall be blast-cleaned to Sa 2.5 before painting.", "涂装前表面应喷砂处理至 Sa 2.5 级。"),
        ("Painting shall not be carried out when the relative humidity exceeds 85 %.", "相对湿度超过 85 % 时不得进行涂装。"),
    ), None),
)
# 错题共 8 道（第 0、1、3、4、5、6、7、8 道），没错的 4 道（第 2、9、10、11 道）。


def _windows() -> list[tuple[Window, str | None]]:
    out = []
    for number, item in enumerate(QUIZ):
        units = [
            ReviewUnit(id=f"q{number}-{index}", source=source, translation=translation, block=(number,))
            for index, (source, translation) in enumerate(item.pairs)
        ]
        wrong = f"q{number}-{item.wrong}" if item.wrong is not None else None
        out.append((Window(units), wrong))
    return out


@dataclass(frozen=True)
class QuizResult:
    found: int
    misfired: int
    wrong_total: int
    clean_total: int
    complete: bool

    #: 没答成的错题、没错的题各几道（``complete`` 时都是 0）
    missing_wrong: int = 0
    missing_clean: int = 0

    @property
    def passed(self) -> bool:
        return self.complete and self.found >= PASS_FOUND and self.misfired <= PASS_MISFIRE

    @property
    def verdict(self) -> bool | None:
        """及格 True、不及格 False；没答的题不管怎么答结论都不变才算定下来，否则 None。"""
        if self.complete:
            return self.passed
        # 最坏情况：没答的错题全查不出、没错的题全误改，仍然及格 → 一定及格。
        if self.found >= PASS_FOUND and self.misfired + self.missing_clean <= PASS_MISFIRE:
            return True
        # 最好情况：没答的错题全查出、没错的题全不误改，仍然不及格 → 一定不及格。
        if self.found + self.missing_wrong < PASS_FOUND or self.misfired > PASS_MISFIRE:
            return False
        return None


def run_quiz(
    engine,
    *,
    api_scheduler=None,
    should_stop: Callable[[], bool] | None = None,
) -> QuizResult:
    """12 道题各问一次，没答成的隔一会再问（最多 ``RETRY_DELAYS`` 次）。仍有没答成的，结果就不完整
    （``complete`` 为 False），能不能定结论看 ``QuizResult.verdict``。"""
    prompt = build_prompt("zh")

    def stopped() -> bool:
        return should_stop is not None and should_stop()

    def ask(entry: tuple[Window, str | None]):
        window, _wrong = entry
        source_lang = "zh" if any("\u4e00" <= ch <= "\u9fff" for ch in window.units[0].source) else "auto"
        target_lang = "en" if source_lang == "zh" else "zh"
        for delay in (0.0, *RETRY_DELAYS):
            if delay:
                if _pause(delay, stopped):
                    return None
                logger.info(f"审校小测验：一道题没答成，{delay:g} 秒后再问一次")
            answer = quiz_ask_window(
                engine,
                window,
                system_prompt=prompt,
                source_lang=source_lang,
                target_lang=target_lang,
                api_scheduler=api_scheduler,
                should_stop=should_stop,
                context_label="审校小测验",
            )
            if answer is not None or stopped():
                return answer
        return None

    entries = _windows()
    # 12 道题同时问：只在模型第一次审校时跑一次，不让任务多等十几个来回。
    with ThreadPoolExecutor(max_workers=len(entries)) as pool:
        answers = list(pool.map(carry_meter(ask), entries))
    found = misfired = wrong_total = clean_total = missing_wrong = missing_clean = 0
    complete = all(answer is not None for answer in answers)
    for (_window, wrong), answer in zip(entries, answers):
        if answer is None:
            if wrong is None:
                missing_clean += 1
            else:
                missing_wrong += 1
            continue
        flagged = {suggestion.id for suggestion in answer}
        if wrong is None:
            clean_total += 1
            misfired += 1 if flagged else 0
        else:
            wrong_total += 1
            found += 1 if wrong in flagged else 0
    return QuizResult(found, misfired, wrong_total, clean_total, complete, missing_wrong, missing_clean)


def _pause(seconds: float, stopped: Callable[[], bool]) -> bool:
    """歇 ``seconds`` 秒，期间被停止就提前返回 True。"""
    deadline = time.monotonic() + seconds
    while True:
        if stopped():
            return True
        left = deadline - time.monotonic()
        if left <= 0:
            return False
        time.sleep(min(0.5, left))


def model_key(engine) -> str:
    return str(getattr(engine, "engine_name", "") or type(engine).__name__)


def _path() -> Path:
    from config import APP_DATA_DIR

    return Path(APP_DATA_DIR) / FILE_NAME


def _load() -> dict:
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def stored_result(engine, *, now: float | None = None, any_age: bool = False) -> dict | None:
    """这个模型还有效的测验结果；没有、过期、题目换过版本的返回 None。
    ``any_age``：过了 30 天的也要（这次测验没跑完时沿用上次的结论）。"""
    record = _load().get(model_key(engine))
    if not isinstance(record, dict) or record.get("version") != QUIZ_VERSION:
        return None
    if any_age:
        return record
    try:
        age = (now if now is not None else time.time()) - float(record.get("time", 0))
    except (TypeError, ValueError):
        return None
    if age < 0 or age > VALID_DAYS * 86400:
        return None
    return record


def _store(engine, result: QuizResult) -> None:
    with _lock:
        data = _load()
        data[model_key(engine)] = {
            "version": QUIZ_VERSION,
            "time": time.time(),
            "passed": bool(result.verdict),
            "found": result.found,
            "wrong": result.wrong_total,
            "misfired": result.misfired,
            "clean": result.clean_total,
            **({"unanswered": result.missing_wrong + result.missing_clean} if not result.complete else {}),
        }
        path = _path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            tmp.replace(path)
        except OSError as exc:
            logger.warning(f"审校小测验结果没存下来：{exc!r}")


def _model_lock(engine) -> threading.Lock:
    with _lock:
        return _model_locks.setdefault(model_key(engine), threading.Lock())


def model_can_review(
    engine,
    *,
    api_scheduler=None,
    should_stop: Callable[[], bool] | None = None,
) -> tuple[bool | None, dict | None]:
    """(能不能审, 测验记录)。``None`` = 这次测验没跑完、以前也没测过，不知道（这一次不审，也不记）。
    记录里 ``reused_stale`` 为 True 表示这次没测完、沿用的是过了 30 天的旧结论。"""
    record = stored_result(engine)
    if record is not None:
        return bool(record.get("passed")), record
    lock = _model_lock(engine)
    while not lock.acquire(timeout=0.5):
        if should_stop is not None and should_stop():
            return None, None
    try:
        # 等锁的时候别的任务可能刚测完同一个模型。
        record = stored_result(engine)
        if record is not None:
            return bool(record.get("passed")), record
        return _test_now(engine, api_scheduler=api_scheduler, should_stop=should_stop)
    finally:
        lock.release()


def _test_now(engine, *, api_scheduler, should_stop) -> tuple[bool | None, dict | None]:
    result = run_quiz(engine, api_scheduler=api_scheduler, should_stop=should_stop)
    verdict = result.verdict
    if verdict is None:
        if should_stop is not None and should_stop():
            return None, None
        old = stored_result(engine, any_age=True)
        if old is not None:
            logger.warning(
                f"审校小测验没有跑完（{model_key(engine)}，{result.missing_wrong + result.missing_clean} 道题"
                f"多次请求都没成功），沿用上次的结论：{'及格' if old.get('passed') else '不及格'}"
            )
            return bool(old.get("passed")), {**old, "reused_stale": True}
        logger.warning(
            f"审校小测验没有跑完（{model_key(engine)}，{result.missing_wrong + result.missing_clean} 道题"
            "多次请求都没成功），这次不做全文审校"
        )
        return None, None
    _store(engine, result)
    unanswered = "" if result.complete else f"（{result.missing_wrong + result.missing_clean} 道没答成，不影响结论）"
    logger.info(
        f"审校小测验（{model_key(engine)}）：错题查出 {result.found}/{result.wrong_total}，"
        f"没错的误改 {result.misfired}/{result.clean_total}{unanswered}，{'及格' if verdict else '不及格'}"
    )
    return verdict, stored_result(engine)
