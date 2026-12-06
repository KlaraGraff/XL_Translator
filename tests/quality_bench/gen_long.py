"""Write the text of the extra-long sample ``zh-x2`` once (Q3, 2026-12-03).

Q3 (design §11) only changes anything on files over 30 000 folded characters;
``zh-x1`` (≈ 11 600) needed the round size shrunk.  ``zh-x2`` is a 34-chapter
specification of a new-district utility tunnel, roads and bridges, ≈ 70 000
Chinese characters, so the app splits term fixing into three rounds with the
real round size.

The cloud containers can't fetch public long documents (the network only
reaches PyPI), so the text is synthetic, as design 0.1 allows: the judge model
(gpt-6.2-sol) writes one chapter per request from the outline below, which
names the terms each chapter must use again and again.  Run it once
(``python -m tests.quality_bench gen-long --label x2``, workflow command
``gen-long``), look the text over and commit it under ``samples/data/``; the
sample reads the committed text, never the model.
"""

from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TITLE = "某新区综合管廊、市政道路及桥梁工程施工技术规格书"

# (chapter title, terms the chapter must use, each at least three times)
OUTLINE: list[tuple[str, tuple[str, ...]]] = [
    ("总则", ("综合管廊", "监理工程师", "承包人", "专项施工方案", "危险性较大的分部分项工程")),
    ("施工测量", ("平面控制网", "导线点", "水准点", "全站仪", "竣工测量")),
    ("施工降水与排水", ("管井降水", "轻型井点", "集水井", "回灌井", "地下水位")),
    ("基坑支护", ("钢板桩", "冠梁", "钢支撑", "围檩", "止水帷幕", "轴力")),
    ("土方开挖与回填", ("分层开挖", "验槽", "回填土", "压实度", "弃土场")),
    ("地基处理", ("水泥搅拌桩", "褥垫层", "换填垫层", "复合地基", "静载试验")),
    ("钢筋工程", ("直螺纹套筒", "保护层厚度", "箍筋", "隐蔽验收", "钢筋笼")),
    ("模板与支架", ("盘扣式支架", "对拉螺栓", "脱模剂", "模板拼缝", "支架预压")),
    ("管廊混凝土", ("抗渗等级", "施工缝", "后浇带", "大体积混凝土", "测温")),
    ("管廊结构防水", ("止水带", "止水钢板", "变形缝", "防水卷材", "膨润土防水毯")),
    ("管廊附属结构", ("吊装口", "通风口", "逃生口", "管线分支口", "防火门")),
    ("预制管廊节段", ("预制节段", "承插口", "预应力筋", "张拉", "遇水膨胀橡胶圈")),
    ("管廊支吊架与预埋件", ("电缆支架", "管道支墩", "预埋槽道", "化学锚栓", "预埋件")),
    ("管廊消防", ("超细干粉灭火装置", "防火分区", "防火封堵", "感温光纤", "防火门")),
    ("管廊通风与排水", ("排风机", "集水坑", "潜水排污泵", "电动风阀", "通风口")),
    ("管廊供配电", ("环网柜", "电缆桥架", "接地极", "等电位联结", "应急照明")),
    ("管廊监控与报警", ("环境与设备监控系统", "巡检机器人", "气体探测器", "光纤光栅", "电缆桥架")),
    ("给水管道入廊", ("球墨铸铁管", "伸缩节", "闸阀", "水压试验", "管道支墩")),
    ("雨污水管道", ("检查井", "闭水试验", "顶管", "工作井", "接收井")),
    ("道路路基", ("路基", "石灰土", "弯沉", "压实度", "回填土")),
    ("道路基层", ("水泥稳定碎石", "底基层", "透层油", "无侧限抗压强度", "养生")),
    ("沥青面层", ("沥青混合料", "摊铺机", "粘层油", "平整度", "压实度")),
    ("人行道与路缘石", ("路缘石", "透水砖", "树池", "无障碍坡道", "检查井")),
    ("桥梁桩基", ("钻孔灌注桩", "护筒", "泥浆", "声测管", "钢筋笼")),
    ("桥梁承台与墩柱", ("承台", "墩柱", "盖梁", "支座垫石", "大体积混凝土")),
    ("现浇预应力箱梁", ("现浇箱梁", "满堂支架", "支架预压", "波纹管", "张拉", "孔道压浆")),
    ("桥面系", ("桥面铺装", "伸缩装置", "防撞护栏", "泄水管", "支座")),
    ("交通设施", ("标线", "标志杆", "信号灯", "隔离栏", "防撞护栏")),
    ("道路照明", ("路灯基础", "灯杆", "电缆井", "接地极", "预埋件")),
    ("绿化工程", ("种植土", "乔木", "树木支撑", "成活率", "树池")),
    ("安全文明施工", ("临边防护", "有限空间", "动火作业", "专项施工方案", "气体探测器")),
    ("环境保护", ("扬尘", "洗车台", "噪声", "泥浆", "弃土场")),
    ("质量检验与验收", ("检验批", "隐蔽验收", "闭水试验", "水压试验", "竣工资料")),
    ("移交与缺陷责任期", ("缺陷责任期", "巡检", "竣工资料", "综合管廊", "监理工程师")),
]

_NUMERALS = "一二三四五六七八九十"

SYSTEM = (
    "你是市政工程的技术规格书撰写人。按用户给的章名和术语，写一章完整的施工技术规格书正文。要求：\n"
    "1. 约 2200 个汉字，分 3 到 5 个小节，每个小节第一行写「## 章号.小节号 小节名」。\n"
    "2. 其余每行一段，每段 40 到 90 个字，一段只说一件事，写具体做法、数值、允许偏差、检查方法和责任方，像真实的规格书。\n"
    "3. 用户列出的每个术语原样写出，每个至少出现在 3 个不同的段落里，不要换成近义词或简称。\n"
    "4. 段落之间不要重复同样的句子。不要列表符号、编号列表、表格、加粗或其他 Markdown 记号。\n"
    "5. 第一行写「# 第X章 章名」，只输出正文，不要前言和总结。"
)


def chapter_number(index: int) -> str:
    n = index + 1
    if n <= 10:
        return _NUMERALS[n - 1] if n < 10 else "十"
    tens, ones = divmod(n, 10)
    return (_NUMERALS[tens - 1] if tens > 1 else "") + "十" + (_NUMERALS[ones - 1] if ones else "")


def user_message(index: int) -> str:
    title, terms = OUTLINE[index]
    return (
        f"文件：{TITLE}\n章号：第{chapter_number(index)}章（小节号用 {index + 1}.1、{index + 1}.2 …）\n"
        f"章名：{title}\n必须反复使用的术语：{'、'.join(terms)}"
    )


def clean(raw: str, index: int) -> list[str]:
    """One heading or paragraph per line; drop Markdown left-overs and blank lines."""
    lines: list[str] = []
    for line in str(raw or "").splitlines():
        line = line.strip().replace("**", "")
        line = re.sub(r"^[-*•]\s*", "", line)
        if not line or line.startswith("```"):
            continue
        if line.startswith("#"):
            level = 2 if line.startswith("##") else 1
            line = "#" * level + " " + line.lstrip("#").strip()
        lines.append(line)
    title = f"# 第{chapter_number(index)}章 {OUTLINE[index][0]}"
    if not lines or not lines[0].startswith("# "):
        lines.insert(0, title)
    else:
        lines[0] = title
    return lines


def run_gen(args, conn, out_dir: Path, chat) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)

    def one(index: int) -> tuple[int, list[str], str]:
        error = ""
        for _attempt in range(3):
            try:
                lines = clean(chat(SYSTEM, user_message(index)), index)
            except Exception as exc:  # noqa: BLE001 - retried, then reported
                error = repr(exc)
                continue
            if sum(len(line) for line in lines) >= 1200:
                return index, lines, ""
            error = "too short"
        return index, [], error

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        done = sorted(pool.map(one, range(len(OUTLINE))))
    report = {"label": args.label, "chapters": []}
    for index, lines, error in done:
        path = out_dir / f"{args.label}_part{index + 1:02d}.txt"
        if lines:
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        report["chapters"].append({"chapter": index + 1, "lines": len(lines),
                                   "chars": sum(len(line) for line in lines), "error": error})
    (out_dir / f"{args.label}.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report


def table(report: dict) -> str:
    rows = [f"第{c['chapter']}章 {c['lines']} 行 {c['chars']} 字 {c['error']}" for c in report["chapters"]]
    total = sum(c["chars"] for c in report["chapters"])
    return "\n".join(rows + [f"合计 {total} 字"])
