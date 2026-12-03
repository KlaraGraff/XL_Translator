"""Harder questions to win back headroom (尺子加固 2026-12-03).

After the 2026-12-03 samples, 10.5.5 still missed 15–24 of 243 checkpoints
but main missed only 7–9.  These are more of the kinds main still gets wrong
in every run: 「其」 after a plural subject (it writes "its"), French contract
roles read as everyday words (l'Entreprise → 企业, maître d'œuvre → 业主), and
short control-panel words whose meaning comes from the column (Lag, Hand, Assist).
"""

from __future__ import annotations

from tests.quality_bench.spec import Doc, E, H, P, Sheet, ck

_PLURAL_EN = dict(no=("its",))


def doc_zh() -> Doc:
    return Doc(
        id="zh-h1",
        group="A",
        source="zh",
        targets=("en", "fr"),
        title="反应沉淀池及滤池设备技术要求",
        body=[
            H(1, "1 絮凝沉淀"),
            P("每组絮凝池设六台机械搅拌机，分三档调速。"),
            P(
                "其减速机应采用硬齿面齿轮，服务系数不小于 1.5。",
                ck("zh-h1-01", "A", "「其」指六台搅拌机，复数",
                   en=E(**_PLURAL_EN),
                   fr=E(no=("son reducteur", "sa boite", "son motoreducteur"))),
            ),
            P("沉淀池共两座，每座设一台中心传动刮泥机。"),
            P(
                "其驱动装置均设过载保护，过载时自动停机并报警。",
                ck("zh-h1-02", "A", "「其……均」指两台刮泥机，复数",
                   en=E(**_PLURAL_EN),
                   fr=E(no=("son entrainement", "son dispositif", "sa motorisation"))),
            ),
            P("排泥阀采用气动快开阀，每座沉淀池八只。"),
            P(
                "其开启时间和间隔由控制系统设定，可在中控室修改。",
                ck("zh-h1-03", "A", "「其」指排泥阀（复数）",
                   en=E(**_PLURAL_EN),
                   fr=E(no=("son ouverture", "sa duree", "son temps"))),
            ),
            H(1, "2 滤池"),
            P("滤池共十二格，单排布置，每格面积 96 平方米。"),
            P(
                "其进水堰顶标高应一致，误差不大于 2 mm。",
                ck("zh-h1-04", "A", "「其」指十二格滤池，复数",
                   en=E(**_PLURAL_EN),
                   fr=E(no=("son deversoir", "sa crete", "son seuil"))),
            ),
            P("反冲洗采用气水联合冲洗，设两台鼓风机和三台冲洗水泵。"),
            P(
                "前者一用一备，后者两用一备。",
                ck("zh-h1-05", "A", "「前者」是鼓风机、「后者」是冲洗水泵；照写 former / latter 也忠实",
                   en=E(("blower*", "former"), ("pump*", "latter")),
                   fr=E(("surpresseur*", "soufflante*", "premier*", "ceux-la", "les uns"), ("pompe*", "dernier*", "second*", "ceux-ci", "les autres"))),
            ),
            P("滤池出水阀为电动调节蝶阀，按滤池液位恒定控制。"),
            P(
                "它们应在全行程内线性调节，回差不大于 1%。",
                ck("zh-h1-06", "A", "「它们」指滤池出水阀（复数），法文阴性 vannes",
                   en=E(("they", "valves", "these", "each"), no=("it shall", "it must")),
                   fr=E(("elles", "les vannes", "ces vannes", "chaque vanne"), no=("ils ", "il doit"))),
            ),
            P("滤料为均质石英砂，有效粒径 0.95 mm，不均匀系数不大于 1.3。"),
            P(
                "装填前应逐批检验其粒径和含泥量。",
                ck("zh-h1-07", "A", "「其」指滤料：英文 media 可单可复，不判；法文 matériau filtrant 阳性 / sable 阳性",
                   fr=E(no=("sa granulometrie", "sa teneur"))),
            ),
            H(1, "3 加药"),
            P("加药间设三台隔膜计量泵和两台螺杆泵。"),
            P(
                "所有计量泵的出口均设背压阀和安全阀，其设定压力由供货商确定。",
                ck("zh-h1-08", "A", "「其」指背压阀和安全阀（复数）",
                   en=E(**_PLURAL_EN),
                   fr=E(no=("sa pression", "son tarage", "sa consigne"))),
            ),
        ],
    )


def doc_fr() -> Doc:
    return Doc(
        id="fr-h1",
        group="A",
        source="fr",
        targets=("zh",),
        title="CCAP – Station de traitement, lot 2",
        body=[
            H(1, "Article 1 – Parties"),
            P("Le pouvoir adjudicateur est la Régie des eaux ; le maître d'œuvre est le bureau d'études désigné à l'acte d'engagement."),
            P(
                "L'Entreprise désigne un représentant ayant pouvoir de décision sur le chantier.",
                ck("fr-h1-01", "A", "合同里 l'Entreprise 是承包商（承包企业、施工企业也对），不是光秃秃的「企业」",
                   zh=E(("承包", "施工单位", "乙方", "中标", "施工方", "施工企业"))),
            ),
            P(
                "Le maître d'œuvre peut refuser tout matériau non conforme.",
                ck("fr-h1-02", "A", "maître d'œuvre 是监理/工程师，不是业主",
                   zh=E(("监理", "工程师", "项目管理", "设计", "工程管理", "管理方"), no=("业主", "发包", "甲方"))),
            ),
            P(
                "Le pouvoir adjudicateur notifie la décision par ordre de service.",
                ck("fr-h1-03", "A", "pouvoir adjudicateur 是发包人/招标人，不是「裁决权」",
                   zh=E(("发包", "招标", "采购", "业主", "甲方", "委托"), no=("裁决权", "判决权", "权力机关"))),
            ),
            H(1, "Article 2 – Délais et pénalités"),
            P("Le délai d'exécution part de la date de l'ordre de service prescrivant le commencement des travaux."),
            P(
                "Le titulaire supporte les pénalités même en l'absence de préjudice.",
                ck("fr-h1-04", "A", "titulaire 是承包人（中标人），不是「持有人」",
                   zh=E(("承包", "中标", "施工单位", "乙方", "施工方", "合同方"), no=("持有人", "所有人", "持证"))),
            ),
            P(
                "Les intempéries reconnues prolongent le délai d'autant.",
                ck("fr-h1-05", "A", "合同里 intempéries 是（经确认的）恶劣天气，工期相应顺延",
                   zh=E(("天气", "气候", "降雨", "风雨"), ("顺延", "延长", "延期"))),
            ),
            H(1, "Article 3 – Réception"),
            P(
                "La réception est prononcée avec ou sans réserves.",
                ck("fr-h1-06", "A", "合同里 réception 是（工程）验收，不是接待、收到",
                   zh=E(("验收",), no=("接待", "收到", "接收到"))),
            ),
            P(
                "Les réserves sont levées dans un délai de trois mois.",
                ck("fr-h1-07", "A", "réserves 是验收保留意见（遗留问题），不是储备",
                   zh=E(("保留", "遗留", "问题", "缺陷", "整改", "异议"), no=("储备", "储量", "预备金"))),
            ),
            P(
                "Le décompte général est notifié au titulaire, qui dispose de trente jours pour le signer.",
                ck("fr-h1-08", "A", "décompte général 是（工程）总结算，不是总倒计时",
                   zh=E(("结算", "决算", "总账", "清算", "总计算"), no=("倒计时", "倒数"))),
            ),
        ],
    )


def doc_en() -> Doc:
    s = Sheet("MCC schedule", widths={"A": 14, "B": 14, "C": 14, "D": 4, "E": 16, "F": 14})
    s.block(
        "A1", ["Drive", "Selector", "Duty"],
        [["P-201", "Hand", "Assist"], ["P-202", "Auto", "Lead"], ["P-203", "Off", "Lag 2"]],
        title="Pump starters",
        checks={
            (0, 1): ck("en-h1-01", "D", "选择开关列：Hand = 手动，不是手",
                       zh=E(("手动",), no=("手部",))),
            (0, 2): ck("en-h1-02", "D", "运行方式列：Assist = 辅助（泵），不是协助、助攻",
                       zh=E(("辅",), no=("协助", "助攻", "帮助"))),
            (2, 2): ck("en-h1-03", "D", "运行方式列：Lag 2 = 第二台后启泵，不是滞后、延迟",
                       zh=E(("辅", "后启", "第二", "跟随", "次", "后备", "从"), no=("延迟", "滞后", "迟滞", "落后"))),
            (2, 1): ck("en-h1-04", "D", "选择开关列：Off = 停止/断开（手-停-自动开关的中间档）",
                       zh=E(("停", "关", "断"), no=("休息", "下班"))),
        },
    )
    s.block(
        "E1", ["Signal", "Type"],
        [["Pump running", "Status"], ["Motor overload", "Trip"], ["Seal leak", "Alarm"]],
        title="I/O list",
        checks={
            (1, 1): ck("en-h1-05", "D2", "信号类型列：Trip = 跳闸（信号），不是旅行",
                       zh=E(("跳闸", "脱扣", "跳机", "跳车", "跳停"), no=("旅行", "行程"))),
        },
    )
    return Doc(id="en-h1", group="D", source="en", targets=("zh",), title="Motor control schedule", sheets=[s])
