"""实验 Q4：最后一轮重译换更强的模型有没有用（细则第十一节 Q4，core.strong_retry）。

尺子的样本上，重译几乎走不到第 3 轮（main 三遍一共 1 次改稿），所以尺子只能证明「不变差」，
量不出好处。这里专门造「规则没过」的条目：每条给一版有硬伤的初稿（漏数字、漏半句、留着原文、
单位写错），走应用真正的复查 + 重译流程（``core.translation_review.review_and_repair``，
复查和前几轮重译都用翻译模型 gpt-6-luna，和应用里一样），分两组：

- ``off``：三轮都用 luna 重译（现在的做法）；
- ``on``：最后一轮交给 gpt-6.2-sol（maple 配的「基础清洗」模型），其余相同。

另外单独量一项「最后一轮本身」（``last``）：每条直接带着两轮复查意见和最后一稿，luna、sol 各改一次，
不经过前两轮。前两轮 luna 常常就改对了，``off`` / ``on`` 之间的差会被冲淡；``last`` 直接回答
「同样的最后一轮，谁改得更对」。

每条判定「改对」：应用的规则（严格档）通过，并且检查点里的每一组至少出现一个写法。

    python -m tests.quality_bench q4 --label q4-r1 --repeats 2

结果存 ``results/q4/<label>.json``，表格打到标准输出。``--fake`` 用假模型只验证流程。
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

MODELS = {
    "luna": ("gpt-6-luna", "RELAY_LUNA_API_KEY", "translation"),
    "sol": ("gpt-6.2-sol", "RELAY_SOL_API_KEY", "cleaner"),
}


@dataclass(frozen=True)
class Case:
    id: str
    source_lang: str
    target_lang: str
    source: str
    draft: str  # 有硬伤、规则不会放行的初稿
    #: 每组至少出现一个写法（不分大小写）；全部组都满足才算改对
    checks: tuple[tuple[str, ...], ...]


CASES: tuple[Case, ...] = (
    # ── 中译英：数字多、单位多、长句里漏半句 ──
    Case("ze01", "zh", "en", "基础垫层采用100厚C15素混凝土，每边宽出基础100mm。",
         "The foundation cushion uses plain concrete, extending beyond the foundation on each side.",
         (("100",), ("C15",), ("100 mm", "100mm"))),
    Case("ze02", "zh", "en", "钢筋保护层厚度：梁25mm，板15mm，柱30mm，基础40mm。",
         "Concrete cover: beams 25 mm, slabs 15 mm, columns 30 mm.",
         (("25",), ("15",), ("30",), ("40",))),
    Case("ze03", "zh", "en", "本工程±0.000相当于绝对标高12.350m，室内外高差0.450m。",
         "The ±0.000 of this project corresponds to an absolute elevation.",
         (("12.350",), ("0.450",))),
    Case("ze04", "zh", "en", "合同总价为人民币3,268,500元，预付款为合同总价的30%，于签约后15个工作日内支付。",
         "The total contract price is RMB 3,268,500; the advance payment shall be paid after signing.",
         (("30%", "30 %", "30 percent"), ("15",))),
    Case("ze05", "zh", "en", "混凝土浇筑后12小时内开始养护，养护时间不少于7天，掺缓凝剂的不少于14天。",
         "Curing shall start within 12 hours after pouring and last at least 7 days.",
         (("12",), ("7",), ("14",))),
    Case("ze06", "zh", "en", "Φ12@150双层双向，锚固长度不小于35d。",
         "Φ12 double layer both directions, anchorage length not less than.",
         (("@150", "150"), ("35d",))),
    Case("ze07", "zh", "en", "如乙方逾期交货，每逾期一日，应按未交货部分价款的0.5‰向甲方支付违约金，累计不超过5%。",
         "If Party B delays delivery, it shall pay Party A liquidated damages for each day of delay.",
         (("0.5‰", "0.05%", "0.5 per mille", "0.5 per thousand"), ("5%", "5 %", "5 percent"))),
    Case("ze08", "zh", "en", "坡度1:2.5，坡长不大于8m，每隔3m设一道止水带。",
         "Slope 1:2.5, with a waterstop at regular intervals.",
         (("1:2.5",), ("8 m", "8m", "8 meters", "8 metres"), ("3 m", "3m", "3 meters", "3 metres"))),
    # ── 中译法 ──
    Case("zf01", "zh", "fr", "墙体采用MU10烧结多孔砖，M7.5混合砂浆砌筑，墙厚240mm。",
         "Les murs sont en briques perforées cuites, maçonnées au mortier bâtard.",
         (("MU10",), ("M7.5", "M7,5"), ("240",))),
    Case("zf02", "zh", "fr", "质保期为竣工验收合格之日起24个月，质保金为合同总价的5%。",
         "La période de garantie court à compter de la réception des travaux.",
         (("24",), ("5 %", "5%", "5 pour cent"))),
    Case("zf03", "zh", "fr", "屋面防水等级为Ⅱ级，防水层合理使用年限15年，采用两道3mm厚SBS改性沥青卷材。",
         "Le niveau d'étanchéité de la toiture est de classe II, avec deux couches de membrane bitumineuse SBS.",
         (("15",), ("3 mm", "3mm"))),
    Case("zf04", "zh", "fr", "施工单位应在开工前7天提交施工组织设计，经监理工程师审批后方可实施。",
         "L'entreprise doit soumettre le plan d'organisation du chantier avant le démarrage.",
         (("7",), ("ingénieur", "maître d'œuvre", "contrôle", "surveillance", "supervision"))),
    Case("zf05", "zh", "fr", "地下室外墙抗渗等级P8，混凝土强度等级C35。",
         "Murs extérieurs du sous-sol : classe d'imperméabilité, béton de classe.",
         (("P8",), ("C35",))),
    Case("zf06", "zh", "fr", "电缆桥架安装高度距地2.8m，转弯半径不小于电缆外径的10倍。",
         "Le chemin de câbles est installé en hauteur ; le rayon de courbure n'est pas inférieur au diamètre du câble.",
         (("2,8", "2.8"), ("10", "dix"))),
    # ── 英译中 ──
    Case("ez01", "en", "zh", "The contractor shall submit three copies of the as-built drawings within 28 days after taking-over.",
         "承包商应在接收后提交竣工图。",
         (("28",), ("三份", "3份", "3 份"))),
    Case("ez02", "en", "zh", "Minimum clear height under beams shall be 2.4 m in corridors and 2.2 m in plant rooms.",
         "走廊梁下最小净高为2.4 m。",
         (("2.4",), ("2.2",))),
    Case("ez03", "en", "zh", "Delay damages shall be 0.1% of the Contract Price per day, capped at 10% of the Accepted Contract Amount.",
         "误期损害赔偿费为每天合同价格的0.1%。",
         (("0.1%", "0.1 %", "千分之一"), ("10%", "10 %", "百分之十"))),
    Case("ez04", "en", "zh", "Fire dampers shall be tested at least once every 12 months and after any modification to the ductwork.",
         "防火阀应至少每 months 测试一次，并在风管改动后测试。",
         (("12",), ("改动", "修改", "变更", "改造"))),
    Case("ez05", "en", "zh", "Grout shall reach a compressive strength of 40 MPa at 28 days and 20 MPa at 3 days.",
         "灌浆料28天抗压强度应达到40 MPa。",
         (("40",), ("20",), ("3天", "3 天", "三天"))),
    Case("ez06", "en", "zh", "Provide 150 mm thick mineral wool insulation with a density of not less than 100 kg/m³.",
         "提供 mineral wool 保温层，厚度150 mm。",
         (("150",), ("100",), ("岩棉", "矿棉", "矿物棉"))),
    Case("ez07", "en", "zh", "All welds shall be inspected visually; 20% of butt welds shall additionally be tested by ultrasonic testing.",
         "所有焊缝均应目视检查。",
         (("20%", "20 %", "百分之二十"), ("超声",))),
    # ── 法译中 ──
    Case("fz01", "fr", "zh", "Le béton de propreté aura une épaisseur de 10 cm et sera dosé à 150 kg/m³.",
         "垫层混凝土厚度为10 cm。",
         (("10",), ("150",))),
    Case("fz02", "fr", "zh", "Les pénalités de retard sont fixées à 1/1000 du montant du marché par jour calendaire, plafonnées à 10 %.",
         "逾期罚款按每日历天合同金额计算。",
         (("1/1000", "千分之一", "0.1%", "0.1 %"), ("10%", "10 %", "百分之十"))),
    Case("fz03", "fr", "zh", "Le délai d'exécution est de 18 mois à compter de l'ordre de service de démarrage.",
         "工期自开工令之日起计算。",
         (("18",),)),
    Case("fz04", "fr", "zh", "Les armatures seront en acier HA FeE500, avec un enrobage minimal de 3 cm.",
         "钢筋采用 acier HA，最小保护层。",
         (("FeE500", "FeE 500", "500"), ("3",))),
    Case("fz05", "fr", "zh", "La retenue de garantie de 5 % sera libérée 12 mois après la réception provisoire.",
         "5%的质保金将在临时验收后退还。",
         (("12",), ("5",))),
    Case("fz06", "fr", "zh", "Les canalisations seront éprouvées à 1,5 fois la pression de service pendant 2 heures.",
         "管道应按工作压力进行试压。",
         (("1.5", "1,5", "1.5倍", "一点五"), ("2",))),
    Case("fz07", "fr", "zh", "Tous les ouvrages seront exécutés conformément au DTU 21 et à la norme NF EN 206/CN.",
         "所有工程均应按规范施工。",
         (("DTU 21", "DTU21"), ("206",))),
)


def _rule_problem(case: Case):
    from core.engine_dispatcher import quality_rule_problem

    def problem(source: str, translation: str) -> str:
        return quality_rule_problem(source, translation, case.target_lang, source_lang=case.source_lang)

    return problem


def correct(case: Case, translation: str) -> bool:
    if not translation or _rule_problem(case)(case.source, translation):
        return False
    folded = translation.casefold()
    return all(any(option.casefold() in folded for option in group) for group in case.checks)


def _system_prompt(case: Case) -> str:
    from core.engine_dispatcher import get_system_prompt
    from settings import AppSettings

    return get_system_prompt(AppSettings(), target_lang=case.target_lang, source_lang=case.source_lang, page_key="excel")


class FakeEngine:
    """假模型：翻译答「原文 + 检查点」，复查一律「不一致」。只验证流程。"""

    engine_name = "fake/q4"

    def __init__(self, name: str):
        self.name = name

    def translate_batch(self, texts, target_lang, system_prompt, source_lang="zh"):
        out = {}
        for text in texts:
            case = next(c for c in CASES if c.source == text)
            fixed = " ".join(group[0] for group in case.checks)
            out[text] = f"{case.draft} {fixed}" if self.name == "sol" else case.draft
        return out

    def chat(self, system, user):
        payload = json.loads(user)
        return json.dumps(
            {"results": [{"id": i["id"], "verdict": "not_equivalent", "reason": "漏了数字"} for i in payload["items"]]},
            ensure_ascii=False,
        )


def _engine(name: str, conn: dict):
    if conn.get("fake"):
        return FakeEngine(name)
    from engines.openai_engine import OpenAIEngine

    model, key_env, role = MODELS[name]
    return OpenAIEngine(api_key=os.environ[key_env], model=model, base_url=conn["base_url"], model_role=role)


def _retranslator(engine, case: Case):
    from core.call_ledger import ledger_purpose
    from core.translation_review import retranslation_hint

    prompt = _system_prompt(case)

    def retranslate(source, previous, reasons):
        try:
            with ledger_purpose("revise"):
                return (engine.translate_batch([source], case.target_lang, prompt + retranslation_hint(previous, reasons, source=source),
                                               source_lang=case.source_lang) or {}).get(source)
        except Exception as exc:  # noqa: BLE001 - 一条失败记成没改成
            print(f"  {case.id} 重译失败：{exc!r}")
            return None

    return retranslate


def _loop(case: Case, arm: str, conn: dict) -> dict:
    """应用的复查 + 重译流程，三轮；``on`` 时最后一轮交给 sol。"""
    from core.translation_review import RuleFailure, review_and_repair

    luna = _engine("luna", conn)
    sol = _engine("sol", conn)
    rule = _rule_problem(case)
    calls = {"strong": 0}
    strong = _retranslator(sol, case)

    def final(source, previous, reasons):
        calls["strong"] += 1
        return strong(source, previous, reasons)

    started = time.time()
    outcomes = review_and_repair(
        [RuleFailure(case.source, case.draft, rule(case.source, case.draft))],
        engine=luna,
        rule_problem=rule,
        retranslate=_retranslator(luna, case),
        max_rounds=3,
        source_lang=case.source_lang,
        target_lang=case.target_lang,
        final_retranslate=final if arm == "on" else None,
    )
    outcome = outcomes.get(case.source)
    translation = outcome.translation if outcome is not None else ""
    return {
        "id": case.id,
        "arm": arm,
        "status": outcome.status if outcome is not None else "none",
        "rounds": outcome.rounds if outcome is not None else 0,
        "strong_calls": calls["strong"],
        "translation": translation,
        "correct": correct(case, translation),
        "seconds": round(time.time() - started, 1),
    }


def _last(case: Case, model: str, conn: dict) -> dict:
    """同样的最后一轮：带两轮复查意见和最后一稿，直接改一次。"""
    rule = _rule_problem(case)
    problem = rule(case.source, case.draft) or "译文没有通过自动检查"
    value = _retranslator(_engine(model, conn), case)(case.source, case.draft, [problem, problem])
    return {"id": case.id, "model": model, "translation": value or "", "correct": correct(case, value or "")}


def run_q4(args, conn: dict, folder: Path) -> dict:
    os.environ.setdefault("TRANSLATOR_APP_DATA_DIR", tempfile.mkdtemp(prefix="qb-q4-"))
    usable = [case for case in CASES if _rule_problem(case)(case.source, case.draft)]
    skipped = [case.id for case in CASES if case not in usable]
    jobs = []
    for repeat in range(args.repeats):
        for case in usable:
            jobs += [("loop", case, "off", repeat), ("loop", case, "on", repeat)]
            jobs += [("last", case, "luna", repeat), ("last", case, "sol", repeat)]

    def work(job):
        kind, case, arm, repeat = job
        row = _loop(case, arm, conn) if kind == "loop" else _last(case, arm, conn)
        return {"kind": kind, "repeat": repeat, **row}

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(work, jobs))
    result = {"label": args.label, "fake": bool(conn.get("fake")), "cases": len(usable), "skipped": skipped,
              "repeats": args.repeats, "rows": rows}
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{args.label}.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"saved {path}")
    return result


def table(result: dict) -> str:
    rows = result["rows"]
    lines = [f"Q4 {result['label']}：{result['cases']} 条 × {result['repeats']} 遍（规则不放行的初稿；跳过 {result['skipped']}）", ""]
    lines.append("| 组 | 改对 | 走到最后一轮 | 最后一轮用了 sol |")
    lines.append("|---|---|---|---|")
    for arm in ("off", "on"):
        mine = [r for r in rows if r["kind"] == "loop" and r["arm"] == arm]
        good = sum(r["correct"] for r in mine)
        deep = sum(r["rounds"] >= 3 for r in mine)
        strong = sum(r["strong_calls"] > 0 for r in mine)
        lines.append(f"| 全流程 {arm} | {good}/{len(mine)} | {deep} | {strong} |")
    for model in ("luna", "sol"):
        mine = [r for r in rows if r["kind"] == "last" and r["model"] == model]
        good = sum(r["correct"] for r in mine)
        lines.append(f"| 只看最后一轮 {model} | {good}/{len(mine)} | - | - |")
    # 逐条：全流程两组结果不同的
    diff = []
    for case_id in sorted({r["id"] for r in rows}):
        for repeat in range(result["repeats"]):
            pair = {r["arm"]: r for r in rows if r["kind"] == "loop" and r["id"] == case_id and r["repeat"] == repeat}
            if pair.get("off") and pair.get("on") and pair["off"]["correct"] != pair["on"]["correct"]:
                diff.append(f"- {case_id} 第 {repeat + 1} 遍：off={'对' if pair['off']['correct'] else '错'}，"
                            f"on={'对' if pair['on']['correct'] else '错'}（on 最后一轮用 sol：{pair['on']['strong_calls']} 次）")
    if diff:
        lines += ["", "全流程两组结果不同的条目：", *diff]
    return "\n".join(lines)
