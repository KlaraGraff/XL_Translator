"""Groups D (tables) and D2 (irregular sheets) — Chinese source, English and French targets.

D: a short cell means what its column header says (「合」 under 断路器状态 is
"closed"; 「明装」 under 安装方式 is surface-mounted).  D2: several tables on
one sheet, side by side, stacked, a long one beside two short ones, a list
folded into two columns, a form.  The trap cells there are ambiguous on
their own and the neighbouring table's header points the wrong way, so a
cell read against the wrong table's header gets the wrong meaning.  Cells
are all different strings: the app translates identical text once.
"""

from __future__ import annotations

from tests.quality_bench.spec import Doc, E, Sheet, ck

TARGETS = ("en", "fr")


def doc_d1() -> Doc:
    s1 = Sheet("设备清单", widths={"A": 8, "B": 22, "C": 14, "D": 14, "E": 14, "F": 18})
    s1.block(
        "A1",
        ["序号", "设备名称", "安装方式", "运行状态", "单位", "备注"],
        [
            [1, "离心泵", "地脚螺栓固定", "两用一备", "台", "变频控制"],
            [2, "潜水排污泵", "自耦式", "液位自控", "台", "带导轨"],
            [3, "应急照明灯", "明装", "常亮", "套", "自带蓄电池"],
            [4, "配电箱", "暗装", "带电", "个", "底边距地 1.5 m"],
            [5, "电动蝶阀", "法兰连接", "常开", "只", "带手动"],
            [6, "止回阀", "水平安装", "常闭", "只", "微阻缓闭"],
        ],
        checks={
            (2, 2): ck("zh-d1-01", "D", "「安装方式」列：明装是明敷/表面安装",
                       en=E(("surface", "exposed", "wall-mounted", "open")),
                       fr=E(("apparent", "en saillie", "saillie", "expose", "visible", "applique"))),
            (3, 2): ck("zh-d1-02", "D", "「安装方式」列：暗装是嵌入/暗敷",
                       en=E(("concealed", "flush", "recessed", "embedded", "built-in")),
                       fr=E(("encastre*", "noye", "dissimule*", "cache"))),
            (2, 3): ck("zh-d1-03", "D", "「运行状态」列：应急灯常亮（持续点亮）",
                       en=E(("always on", "continuous*", "permanent*", "constantly", "maintained", "steady", "normally on", "on")),
                       fr=E(("permanent*", "allume*", "continu*", "toujours"))),
            (3, 3): ck("zh-d1-04", "D", "「运行状态」列：配电箱带电（energized/live）",
                       en=E(("energi*", "live", "powered", "on")),
                       fr=E(("sous tension", "alimente*"))),
            (4, 3): ck("zh-d1-05", "D", "「运行状态」列：阀门常开",
                       en=E(("normally open", "open"), no=("on",)),
                       fr=E(("ouvert*",), no=("marche",))),
            (5, 3): ck("zh-d1-06", "D", "「运行状态」列：阀门常闭",
                       en=E(("normally closed", "closed"), no=("off",)),
                       fr=E(("ferme*",), no=("arret",))),
            (0, 3): ck("zh-d1-07", "D", "「运行状态」列：两用一备（两台运行一台备用）",
                       en=E(("standby", "stand-by", "backup", "back-up", "spare", "reserve"), ("2", "two")),
                       fr=E(("secours", "reserve", "attente"), ("2", "deux"))),
        },
    )
    s1.put("H1", "开关柜状态")
    s1.bold.add("H1")
    s1.fills["H1"] = "D9E1F2"
    s1.put("I1", "断路器")
    s1.bold.add("I1")
    s1.fills["I1"] = "D9E1F2"
    s1.put("H2", "1#进线")
    s1.put("I2", "合", ck("zh-d1-08", "D", "「断路器」列：合 = 合闸 closed",
                          en=E(("closed", "close", "on"), no=("open", "combin*", "merge*")),
                          fr=E(("ferme", "enclenche*", "on"), no=("ouvert",))))
    s1.put("H3", "2#进线")
    s1.put("I3", "分", ck("zh-d1-09", "D", "「断路器」列：分 = 分闸 open",
                          en=E(("open", "off", "tripped"), no=("minute*", "point*", "branch*", "divide*")),
                          fr=E(("ouvert", "declenche*", "off"), no=("minute*", "point*"))))
    s2 = Sheet("检测记录", widths={"A": 12, "B": 16, "C": 16, "D": 16})
    s2.block(
        "A1",
        ["检测项目", "设计值", "实测值", "结论"],
        [
            ["接地电阻", "≤1 Ω", "0.6 Ω", "符合"],
            ["绝缘电阻", "≥0.5 MΩ", "2 MΩ", "满足要求"],
            ["压力试验", "1.0 MPa", "1.0 MPa", "无渗漏"],
            ["严密性试验", "0.6 MPa", "0.55 MPa", "不合格，需返修"],
        ],
        checks={
            (0, 0): ck("zh-d1-10", "D", "检测表的「检测项目」列：接地电阻",
                       en=E(("earth*", "ground*"), ("resistance",)),
                       fr=E(("terre", "mise a la terre"), ("resistance",))),
            (3, 0): ck("zh-d1-11", "D", "「检测项目」列：严密性试验是 tightness/leak test",
                       en=E(("tightness", "leak*", "airtight*", "air-tight*", "seal*")),
                       fr=E(("etancheite",))),
            (3, 3): ck("zh-d1-12", "D", "「结论」列：不合格，需返修",
                       en=E(("fail*", "non-conform*", "nonconform*", "unqualified", "not qualified", "not acceptable", "unacceptable", "not pass*", "non-complian*", "noncomplian*"), ("repair*", "rework*", "rectif*", "remedia*")),
                       fr=E(("non conforme", "non-conforme", "non satisfaisant", "refuse", "echec", "non accepte", "non admis"), ("repar*", "reprise", "reprendre", "retouch*", "corrig*", "rectif*"))),
        },
    )
    return Doc(id="zh-d1", group="D", source="zh", targets=TARGETS, title="泵站设备表", sheets=[s1, s2])


def doc_d2() -> Doc:
    # Sheet 1: two tables side by side, no gap column; a third one below the right one.
    s1 = Sheet("配电与进度", widths={"A": 10, "B": 12, "C": 10, "D": 14, "E": 10, "F": 16})
    s1.block(
        "A1",
        ["回路编号", "负荷名称", "开关位置"],
        [
            ["WL1", "照明", "上"],
            ["WL2", "插座", "中"],
            ["WL3", "空调", "下"],
            ["WL4", "水泵", "停"],
        ],
        title="低压配电回路表",
        checks={
            (0, 2): ck("zh-d2-01", "D2", "左表「开关位置」列：上 = 上排/上方（位置），右边进度表的「评定」会把它读成优",
                       en=E(("top", "upper", "up", "above"), no=("good", "excellent", "superior")),
                       fr=E(("haut", "superieur*", "dessus"), no=("bon", "excellent"))),
            (3, 2): ck("zh-d2-02", "D2", "左表「开关位置」列：停 = 停止/断开位置，不是「停工」",
                       en=E(("stop", "off", "stopped"), no=("suspend*", "halt* work")),
                       fr=E(("arret", "stop", "off", "arrete*"), no=("suspension",))),
        },
    )
    s1.block(
        "D1",
        ["工序", "计划天数", "评定"],
        [
            ["土方开挖", 15, "优"],
            ["垫层", 3, "良"],
            ["底板", 12, "中等"],
        ],
        title="分部工程进度与质量评定",
        checks={
            (0, 2): ck("zh-d2-03", "D2", "右表「评定」列：优 = 优良/excellent",
                       en=E(("excellent", "good", "outstanding", "superior", "a")),
                       fr=E(("excellent", "tres bien", "bon", "tres bon", "tres satisfaisant"))),
            (2, 2): ck("zh-d2-04", "D2", "右表「评定」列：中等 = 一般/average，不是「中间位置」",
                       en=E(("average", "fair", "medium", "moderate", "satisfactory", "acceptable"), no=("middle", "center", "centre")),
                       fr=E(("moyen*", "passable", "assez bien", "satisfaisant", "correct"), no=("milieu", "centre"))),
        },
    )
    s1.block(
        "D7",
        ["材料", "进场状态"],
        [
            ["水泥", "已检"],
            ["钢筋", "待检"],
            ["砂", "退场"],
        ],
        checks={
            (1, 1): ck("zh-d2-05", "D2", "右下表「进场状态」列：待检 = 等待检验",
                       en=E(("pending", "await*", "to be inspected", "to be tested", "waiting", "not yet")),
                       fr=E(("attente", "a controler", "a inspecter", "a verifier", "a tester", "a reception*", "non controle*"))),
            (2, 1): ck("zh-d2-06", "D2", "右下表「进场状态」列：退场 = 退回/清出场",
                       en=E(("return*", "reject*", "removed", "remove*", "withdraw*", "sent back", "off site", "off-site", "cleared", "leave site", "left site", "leaving site")),
                       fr=E(("retour*", "refus*", "evacue*", "renvoy*", "retire*", "rejete*", "sorti*", "evacuation", "retrait"))),
        },
    )
    # Sheet 2: a list folded into two columns sharing one header, with a note below.
    s2 = Sheet("导线标识")
    s2.block(
        "A1",
        ["标识", "含义", "标识", "含义"],
        [
            ["L1", "黄", "PE", "黄绿双色"],
            ["L2", "绿", "N", "淡蓝"],
            ["L3", "红", "零", "淡蓝（同 N）"],
        ],
        checks={
            (2, 2): ck("zh-d2-07", "D2", "折成两栏的导线标识表：「零」是零线/中性线，不是数字 0",
                       en=E(("neutral",), no=("zero",)),
                       fr=E(("neutre",), no=("zero",))),
            (0, 3): ck("zh-d2-08", "D2", "「含义」列：黄绿双色（保护地线的颜色）",
                       en=E(("yellow",), ("green",)),
                       fr=E(("jaune",), ("vert",))),
        },
    )
    s2.put("A6", "注：导线颜色按 GB 50303 执行。")
    # Sheet 3: a form, several label/value pairs on one row; then a stacked table with no gap.
    s3 = Sheet("验收单")
    s3.put("A1", "工程名称")
    s3.fills["A1"] = "F2F2F2"
    s3.put("B1", "二水厂取水泵站")
    s3.put("C1", "验收部位")
    s3.fills["C1"] = "F2F2F2"
    s3.put("D1", "池壁", ck("zh-d2-09", "D2", "表单：「验收部位」右边的「池壁」= 水池的墙", en=E(("wall*",)), fr=E(("paroi*", "voile*", "mur*"))))
    s3.put("A2", "施工单位")
    s3.fills["A2"] = "F2F2F2"
    s3.put("B2", "某建设集团")
    s3.put("C2", "结论")
    s3.fills["C2"] = "F2F2F2"
    s3.put("D2", "通过", ck("zh-d2-10", "D2", "表单：「结论」右边的「通过」= 验收通过",
                            en=E(("pass*", "approved", "accepted", "acceptable", "qualified")),
                            fr=E(("accepte*", "valide*", "approuve*", "conforme", "admis", "satisfaisant", "reussi"))))
    s3.block(
        "A4",
        ["检查项", "允许偏差", "结果"],
        [
            ["轴线位置", "8 mm", "合格"],
            ["截面尺寸", "+8，-5 mm", "合格"],
        ],
    )
    s3.block(
        "A7",
        ["问题", "整改要求"],
        [
            ["蜂窝麻面", "凿除后修补"],
            ["露筋", "按方案处理"],
        ],
        checks={
            (0, 0): ck("zh-d2-11", "D2", "紧接着的第二张表「问题」列：蜂窝麻面是混凝土缺陷",
                       en=E(("honeycomb*",), no=("bee*",)),
                       fr=E(("nid* d'abeille*", "nid*", "bullage", "gravelage*", "segregation"), no=("abeille ",))),
            (1, 0): ck("zh-d2-12", "D2", "「问题」列：露筋 = 钢筋外露",
                       en=E(("exposed",), ("rebar*", "reinforc*", "steel", "bar*")),
                       fr=E(("apparente*", "a nu", "expose*", "visible*", "decouvert*", "affleur*"), ("armature*", "acier*", "fer*"))),
        },
    )
    return Doc(id="zh-d2", group="D2", source="zh", targets=TARGETS, title="不规矩的表", sheets=[s1, s2, s3])
