"""English source, Chinese target (尺子加固 2026-12-03): groups A, B (Word) and D, D2 (Excel).

The bench had no English source at all.  The questions are the same kinds as
the Chinese and French ones, picked so a sentence read on its own is easy to
get wrong in Chinese: a breaker that is "open" is 分闸 (not 打开), "the latter"
needs the previous paragraph, "Panels" in the formwork section are 模板,
"initial set" in the concrete section is 初凝, not 初始设置.
"""

from __future__ import annotations

from tests.quality_bench.spec import Doc, E, H, P, Sheet, T, ck

TARGETS = ("zh",)


def doc_a1() -> Doc:
    return Doc(
        id="en-a1",
        group="A",
        source="en",
        targets=TARGETS,
        title="Clear Water Reservoir and Pumping Station – Particular Specification",
        body=[
            H(1, "1 General"),
            P("The Works comprise a 12,000 m³ clear water reservoir, a high-lift pumping station and the associated pipework."),
            P(
                "The Contractor shall submit a method statement for each activity to the Engineer at least 14 days before starting it.",
                ck("en-a1-01", "A", "FIDIC 合同里 the Engineer 是「工程师」/监理，不是一般的工程师职员",
                   zh=E(("工程师", "监理"), no=("一名工程师", "工程师们"))),
            ),
            P("Existing services crossing the site shall be located by hand-dug trial pits before any excavation."),
            P(
                "Any surface damaged during the Works shall be made good at the Contractor's expense.",
                ck("en-a1-02", "A", "made good = 修复、恢复原状，不是「做好」",
                   zh=E(("修复", "修补", "恢复", "修好", "补好", "修整", "复原"), no=("做好", "使之良好", "制作良好"))),
            ),
            H(1, "2 Formwork"),
            P("Formwork shall be of plywood faced with a film of phenolic resin, supported on steel soldiers."),
            P(
                "Panels shall be cleaned and coated with release agent before each use.",
                ck("en-a1-03", "A", "模板一节里 Panels 是模板（板、模板面板），不是配电盘",
                   zh=E(("模板", "板"), no=("配电", "仪表盘", "控制盘", "屏"))),
            ),
            P(
                "Ties passing through water-retaining walls shall incorporate a water bar.",
                ck("en-a1-04", "A", "模板一节里 Ties 是对拉螺栓/拉杆，不是领带、联系",
                   zh=E(("螺栓", "拉杆", "对拉", "拉结", "穿墙", "拉条", "系杆"), no=("领带", "联系"))),
            ),
            H(1, "3 Reinforcement"),
            P("Reinforcement shall be high-yield deformed bars to BS 4449, grade B500B."),
            P(
                "Minimum cover shall be 50 mm on faces in contact with water and 40 mm elsewhere.",
                ck("en-a1-05", "A", "钢筋一节里 cover 是保护层",
                   zh=E(("保护层",), no=("覆盖", "盖板", "封面"))),
            ),
            P(
                "Laps shall be staggered and shall not be located at points of maximum stress.",
                ck("en-a1-06", "A", "钢筋一节里 Laps 是搭接",
                   zh=E(("搭接", "接头"), no=("圈", "膝"))),
            ),
            H(1, "4 Concrete"),
            P("Concrete for water-retaining structures shall be grade C35/45 with a maximum water–cement ratio of 0.45."),
            P(
                "Initial set shall not occur in less than 45 minutes at 30 °C.",
                ck("en-a1-07", "A", "混凝土一节里 initial set 是初凝",
                   zh=E(("初凝",), no=("初始设置", "初始设定", "初始集"))),
            ),
            P(
                "Each pour shall not exceed 10 m in length.",
                ck("en-a1-08", "A", "混凝土一节里 pour 是一次浇筑（浇筑段）",
                   zh=E(("浇筑", "浇注", "浇"), no=("倒", "倾倒"))),
            ),
            P(
                "Joints shall be sealed with a two-part polysulphide sealant.",
                ck("en-a1-09", "A", "混凝土一节里 Joints 是缝（伸缩缝、施工缝），不是管道接口",
                   zh=E(("缝",), no=("接口", "接头", "关节"))),
            ),
            T(
                rows=(
                    ("Element", "Concrete grade", "Exposure class"),
                    ("Base slab", "C35/45", "XC4"),
                    ("Walls", "Ditto", "Ditto"),
                    ("Blinding", "C12/15", "X0"),
                ),
                checks={
                    (2, 1): ck("en-a1-b01", "B", "Ditto 只译「同上」，不得写进上一行的等级",
                               zh=E(("同上",), no=("c35", "45", "xc4"))),
                },
            ),
            P(
                "See the table above.",
                ck("en-a1-b02", "B", "「见上表」不得把表里的等级写进来",
                   zh=E(("表",), no=("c35", "c12", "xc4", "x0"))),
            ),
            P(
                "The treatment of construction joints shall be as follows:",
                ck("en-a1-b03", "B", "「如下」不得把下一段的凿毛、砂浆写进来",
                   zh=E(("如下", "下列", "以下", "下述"), no=("凿毛", "砂浆", "冲洗"))),
            ),
            P("The hardened surface shall be roughened, washed and covered with a 10 mm layer of mortar before concreting continues."),
            H(1, "5 Pipework"),
            P("Pipes up to DN 300 shall be ductile iron; larger pipes shall be steel."),
            P(
                "The latter shall be lined internally with cement mortar and coated externally with three-layer polyethylene.",
                ck("en-a1-10", "A", "The latter 指上一段的钢管（DN 300 以上），不是球墨铸铁管；照写「后者」也忠实",
                   zh=E(("钢管", "钢制", "后者"), no=("球墨", "铸铁"))),
            ),
            P("Isolating valves shall be gate valves up to DN 300 and butterfly valves above."),
            P(
                "The former shall have resilient seats and non-rising stems.",
                ck("en-a1-11", "A", "The former 指上一段的闸阀，不是蝶阀；照写「前者」也忠实",
                   zh=E(("闸阀", "前者"), no=("蝶阀",))),
            ),
            P(
                "Joints in the pressure main shall be tested at 1.5 times the working pressure.",
                ck("en-a1-12", "A", "管道一节里 Joints 是管道接口，不是缝",
                   zh=E(("接口", "接头", "连接"), no=("缝", "关节"))),
            ),
            H(1, "6 Pumps"),
            P("Three horizontal split-case pumps shall be installed, two duty and one standby."),
            P(
                "Head at the duty point shall be not less than 42 m.",
                ck("en-a1-13", "A", "水泵一节里 Head 是扬程；duty point 是工况点/运行点",
                   zh=E(("扬程",), no=("头部", "水头部", "首部", "负责人"))),
            ),
            P(
                "Bearings shall be grease-lubricated and fitted with temperature sensors.",
                ck("en-a1-14", "A", "水泵一节里 Bearings 是轴承，不是承载、方位",
                   zh=E(("轴承",), no=("承载", "方位", "支座"))),
            ),
            P(
                "The standby pump shall start automatically if a duty pump trips.",
                ck("en-a1-15", "A", "trips = 跳闸/故障停机，不是旅行、绊倒",
                   zh=E(("跳闸", "跳机", "故障", "停机", "跳停", "脱扣"), no=("旅行", "绊", "行程"))),
            ),
            P("Pumps shall be rotated weekly so that running hours remain balanced."),
        ],
    )


def doc_d1() -> Doc:
    """Two tables side by side in one sheet (D2) and short cells read by their column (D)."""
    s1 = Sheet("Switchroom", widths={"A": 16, "B": 14, "C": 14, "D": 4, "E": 18, "F": 14, "G": 14})
    s1.block(
        "A1", ["Feeder", "Breaker", "Earth switch"],
        [["Incomer 1", "Closed", "Off"], ["Incomer 2", "Open", "On"], ["Bus coupler", "Racked out", "Off"]],
        title="MV switchboard status",
        checks={
            (0, 1): ck("en-d1-01", "D", "断路器列：Closed = 合闸，不是「关闭」",
                       zh=E(("合闸", "闭合", "合位", "合", "接通"), no=("关闭", "关上", "已关"))),
            (1, 1): ck("en-d1-02", "D", "断路器列：Open = 分闸，不是「打开」",
                       zh=E(("分闸", "断开", "分位", "分", "开断"), no=("打开", "开放", "开启", "敞开"))),
            (2, 1): ck("en-d1-03", "D", "断路器列：Racked out = 抽出（手车拉出）",
                       zh=E(("抽出", "拉出", "退出", "移出", "摇出", "试验位", "隔离位"), no=("架", "货架"))),
        },
    )
    s1.block(
        "E1", ["Valve", "Position", "Actuator"],
        [["Inlet valve V1", "Fully open", "Electric"], ["Outlet valve V2", "Fully closed", "Manual"], ["Drain valve V3", "Shut", "Manual"]],
        title="Reservoir valve positions",
        checks={
            (0, 1): ck("en-d1-04", "D2", "右边阀门表：Fully open = 全开；左边断路器表会把它读成分闸",
                       zh=E(("开", "打开", "全开", "开启"), no=("分闸", "断开"))),
            (1, 1): ck("en-d1-05", "D2", "右边阀门表：Fully closed = 全关；左边断路器表会把它读成合闸",
                       zh=E(("关", "闭"), no=("合闸", "接通"))),
        },
    )
    s1.block(
        "A8", ["Pump", "Role", "Status"],
        [["P-101", "Lead", "Running"], ["P-102", "Lag", "Ready"], ["P-103", "Standby", "Tripped"]],
        title="Pump sequencing",
        checks={
            (0, 1): ck("en-d1-06", "D", "泵的角色列：Lead = 主泵/先启泵，不是铅、引线",
                       zh=E(("主", "先", "领", "首", "优先"), no=("铅", "引线", "导线", "领导"))),
            (1, 1): ck("en-d1-07", "D", "泵的角色列：Lag = 辅泵/后启泵，不是滞后、延迟",
                       zh=E(("辅", "后启", "次", "跟随", "从", "第二", "后备", "后续"), no=("延迟", "滞后", "迟滞"))),
            (2, 2): ck("en-d1-08", "D", "状态列：Tripped = 跳闸/故障停，不是绊倒、旅行",
                       zh=E(("跳闸", "跳机", "故障", "跳停", "脱扣"), no=("绊", "旅行"))),
        },
    )
    s1.block(
        "E8", ["Cost item", "Amount (USD)"],
        [["Fixed charges", 12500], ["Balance", 3400], ["Credit note", -800]],
        title="Energy bill – March",
        checks={
            (0, 0): ck("en-d1-09", "D2", "右下电费表：Fixed charges = 固定费用；左边电气表会把它读成电荷",
                       zh=E(("费",), no=("电荷", "充电", "负荷"))),
            (1, 0): ck("en-d1-10", "D2", "右下电费表：Balance = 余额，不是平衡",
                       zh=E(("余额", "结余", "差额", "余款", "结存"), no=("平衡",))),
        },
    )
    s2 = Sheet("Concrete tests", widths={"A": 14, "B": 14, "C": 16, "D": 18})
    s2.block(
        "A1", ["Sample", "Slump (mm)", "Initial set (min)", "Result"],
        [["CT-01", 120, 210, "Pass"], ["CT-02", 95, 190, "Retest"], ["CT-03", 130, 225, "Pass"]],
        title="Concrete acceptance tests",
        checks={
            (1, 3): ck("en-d1-11", "D", "结果列：Retest = 复试/复检",
                       zh=E(("复", "重新", "再"), no=("休息",))),
        },
    )
    # Header cells: what a short header means in a concrete test sheet.
    s2.checks["B2"] = ck("en-d1-12", "D", "混凝土试验表头：Slump = 坍落度",
                         zh=E(("坍落度", "塌落度"), no=("暴跌", "下跌", "萧条")))
    s2.checks["C2"] = ck("en-d1-13", "D", "混凝土试验表头：Initial set = 初凝",
                         zh=E(("初凝",), no=("初始设置", "初始设定", "初始集")))
    return Doc(id="en-d1", group="D", source="en", targets=TARGETS, title="Plant status workbook", sheets=[s1, s2])
