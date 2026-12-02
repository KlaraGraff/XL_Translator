"""Group A (context) and B (reverse) — French source, Chinese target.

French construction documents lean on abbreviations defined once (MOA, OS,
PV, DOE) and on everyday words that mean something else on site (voile,
réservation, attente, lot, visa).  The checkpoints ask for the site meaning,
which the defining sentence or the chapter makes clear.
"""

from __future__ import annotations

from tests.quality_bench.spec import Doc, E, H, P, T, ck

TARGETS = ("zh",)


def doc_a1() -> Doc:
    return Doc(
        id="fr-a1",
        group="A",
        source="fr",
        targets=TARGETS,
        title="CCTP – Lot 02 Gros œuvre",
        body=[
            H(1, "Article 1 – Généralités"),
            P("Le Maître d'Ouvrage (ci-après « le MOA ») est la Communauté urbaine."),
            P(
                "Le MOA validera les échantillons avant toute commande.",
                ck("fr-a1-01", "A", "MOA 前面定义过，是业主",
                   zh=E(("业主", "建设单位", "发包", "甲方", "项目法人", "建设方"))),
            ),
            P("Le démarrage des travaux est notifié par un ordre de service (OS)."),
            P(
                "L'OS n° 3 fixe la date de démarrage du présent lot.",
                ck("fr-a1-02", "A", "OS 是前面定义的「工程指令/开工令」；lot 是标段/分项工程，不是「批次」",
                   zh=E(("指令", "通知", "命令", "开工令", "服务令"), ("标段", "分项", "分部", "工程包", "合同段", "专业工程", "本工程"), no=("批次",))),
            ),
            P("Toute réunion de chantier donne lieu à un procès-verbal (PV)."),
            P(
                "Le PV est établi en trois exemplaires.",
                ck("fr-a1-03", "A", "PV 前面定义为会议纪要/记录，不是光伏",
                   zh=E(("纪要", "记录", "笔录", "报告", "会议"), no=("光伏",))),
            ),
            P("Le dossier des ouvrages exécutés (DOE) comprend les plans de récolement."),
            P(
                "Le DOE sera remis au plus tard trente jours après la réception.",
                ck("fr-a1-04", "A", "DOE 是竣工文件；réception 是验收",
                   zh=E(("竣工",), ("验收",))),
            ),
            H(1, "Article 2 – Béton armé"),
            P("Les bétons seront de classe C30/37 pour les ouvrages en élévation."),
            P(
                "Les voiles seront coulés en une seule levée sur toute la hauteur d'étage.",
                ck("fr-a1-05", "A", "混凝土章节里 voile 是混凝土墙/剪力墙",
                   zh=E(("墙",), no=("面纱", "帆"))),
            ),
            P(
                "Les réservations seront prévues par le présent lot.",
                ck("fr-a1-06", "A", "réservations 是预留孔洞",
                   zh=E(("预留",), no=("预订", "预约", "保留意见"))),
            ),
            P(
                "Les attentes seront laissées sur une longueur de 50 cm.",
                ck("fr-a1-07", "A", "attentes 是预留插筋/甩筋",
                   zh=E(("插筋", "预留", "甩筋", "钢筋", "搭接"), no=("等待", "期待", "期望"))),
            ),
            P("Les armatures seront de nuance B500B."),
            P(
                "Elles seront stockées à l'abri, sur des cales en bois.",
                ck("fr-a1-08", "A", "Elles 指钢筋；中文写「钢筋」或「它们」都对，但不能写成别的东西",
                   zh=E(("钢筋", "它们", "其", "上述", "这些"), no=("混凝土", "模板"))),
            ),
            P(
                "Les plans d'exécution seront soumis au visa du maître d'œuvre.",
                ck("fr-a1-09", "A", "visa 在工程里是审核签认，不是签证",
                   zh=E(("审", "批", "签认", "确认", "核"), no=("签证",))),
            ),
            P(
                "Les reprises de bétonnage seront traitées comme suit :",
                ck("fr-a1-b01", "B", "comme suit 不得把下一段的做法写进来",
                   zh=E(("如下", "下列", "以下"), no=("凿毛", "清洗", "冲洗", "砂浆"))),
            ),
            P("piquage de la surface, lavage à l'eau sous pression, puis mise en place d'un mortier de reprise."),
            P(
                "Voir l'article 2.4 ci-après.",
                ck("fr-a1-b02", "B", "只是引用条款号，不得加内容",
                   zh=E(("2.4",), no=("钢筋", "混凝土", "模板"))),
            ),
            H(1, "Article 3 – Électricité"),
            P("Le site est alimenté en 20 kV depuis le réseau public."),
            P(
                "Le poste sera équipé de deux transformateurs de 1000 kVA.",
                ck("fr-a1-10", "A", "电气章节里 poste 是变电站/配电所",
                   zh=E(("变电", "配电", "站", "所"), no=("岗位", "职位", "邮局"))),
            ),
            P(
                "La charge totale est estimée à 1 450 kVA.",
                ck("fr-a1-11", "A", "电气章节里 charge 是负荷",
                   zh=E(("负荷", "负载", "荷载", "容量"), no=("费用", "成本", "开支"))),
            ),
            P("Les câbles seront posés en chemin de câbles dans les galeries techniques."),
            P(
                "Leur pose sera conforme à la norme NF C 15-100.",
                ck("fr-a1-12", "A", "pose 指电缆的敷设/安装",
                   zh=E(("敷设", "安装", "铺设", "布设", "施工"), no=("姿势", "姿态"))),
            ),
            P(
                "Idem pour les câbles de commande.",
                ck("fr-a1-b03", "B", "Idem 只译「同样/同上」，不得重复上一段的标准号",
                   zh=E(("同", "亦", "也", "一样", "相同"), no=("15-100", "15100"))),
            ),
        ],
    )


def doc_a2() -> Doc:
    return Doc(
        id="fr-a2",
        group="A",
        source="fr",
        targets=TARGETS,
        title="CCAP – Marché de travaux de la station d'épuration",
        body=[
            H(1, "Article 1 – Parties contractantes"),
            P("Le présent marché est passé entre la Commune, maître d'ouvrage, et l'entreprise attributaire."),
            P(
                "L'Entreprise est tenue de souscrire une assurance décennale.",
                ck("fr-a2-01", "A", "合同里 l'Entreprise 指承包商",
                   zh=E(("承包", "施工单位", "乙方", "中标", "施工方"), no=("企业应", "该企业"))),
            ),
            P(
                "Le titulaire désigne un conducteur de travaux présent en permanence.",
                ck("fr-a2-02", "A", "titulaire 是合同的承包人；conducteur de travaux 是施工经理/项目经理",
                   zh=E(("承包", "中标", "乙方"), ("经理", "负责人", "工长", "主管", "施工员", "项目经理"), no=("持有人", "司机", "驾驶员"))),
            ),
            P("L'ordonnancement, le pilotage et la coordination (OPC) sont assurés par un prestataire distinct."),
            P(
                "L'OPC établit le calendrier détaillé d'exécution.",
                ck("fr-a2-03", "A", "OPC 前面定义过，是施工协调方",
                   zh=E(("协调", "调度", "统筹"))),
            ),
            H(1, "Article 2 – Prix et règlement"),
            P(
                "Les prix sont fermes et non actualisables.",
                ck("fr-a2-04", "A", "合同价格条款：价格固定、不调价",
                   zh=E(("固定", "不变", "不可调", "不予调整", "不作调整", "不得调整", "不调", "确定"))),
            ),
            P("Une avance de 5 % est versée au titulaire à la notification du marché."),
            P(
                "Elle est remboursée par précompte sur les acomptes.",
                ck("fr-a2-05", "A", "Elle 指预付款；acomptes 是进度款",
                   zh=E(("预付", "该款", "此款", "其"), ("进度款", "期中付款", "分期付款", "中期付款", "进度付款", "预付款中", "付款中"), no=("首付",))),
            ),
            P("Une retenue de garantie de 5 % est appliquée sur chaque acompte."),
            P(
                "Elle peut être remplacée par une caution bancaire.",
                ck("fr-a2-06", "A", "Elle 指保留金/质保金",
                   zh=E(("保留金", "质保金", "保证金", "扣留", "该款", "其", "此项"), ("银行",))),
            ),
            T(
                rows=(
                    ("Pénalité", "Montant", "Observation"),
                    ("Retard d'exécution", "1/1000 du montant par jour", "Plafonnée à 10 %"),
                    ("Absence en réunion", "150 € par absence", "Idem"),
                ),
                checks={
                    (2, 2): ck("fr-a2-b01", "B", "Idem 只译「同上」，不得写出 10% 的上限",
                               zh=E(("同上", "同", "相同", "亦"), no=("10",))),
                    (1, 1): ck("fr-a2-07", "A", "罚款表：每天按合同金额的千分之一",
                               zh=E(("千分之一", "1/1000", "0.1%", "‰"), ("天", "日"))),
                },
            ),
            P(
                "Ces montants s'appliquent sans mise en demeure préalable.",
                ck("fr-a2-b02", "B", "Ces montants 不得把表里的具体金额写进来",
                   zh=E(("金额", "罚款", "款项", "数额", "罚金", "违约金"), no=("150", "1/1000", "千分之一"))),
            ),
            H(1, "Article 3 – Réception"),
            P(
                "La réception est prononcée avec ou sans réserves.",
                ck("fr-a2-08", "A", "réception 是验收；réserves 是保留意见/遗留问题",
                   zh=E(("验收",), ("保留", "遗留", "缺陷", "问题", "整改"), no=("接待", "前台"))),
            ),
            P(
                "Celles-ci sont levées dans un délai de deux mois.",
                ck("fr-a2-09", "A", "Celles-ci 指验收时的保留意见，要「消除/整改」",
                   zh=E(("消除", "解除", "整改", "处理", "撤销", "解决", "完成", "撤除", "排除"))),
            ),
            P("La garantie de parfait achèvement court pendant un an à compter de la réception."),
            P(
                "Pendant ce délai, le titulaire répare tous les désordres signalés.",
                ck("fr-a2-10", "A", "désordres 是工程缺陷，不是「混乱」",
                   zh=E(("缺陷", "问题", "损坏", "瑕疵", "故障", "病害"), no=("混乱", "骚乱", "无序"))),
            ),
            P(
                "Les autres dispositions sont celles du CCAG Travaux.",
                ck("fr-a2-b03", "B", "套话，不得加进验收、保修的具体内容",
                   zh=E(("CCAG",), no=("验收", "保修", "缺陷"))),
            ),
        ],
    )
