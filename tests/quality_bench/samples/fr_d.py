"""Groups D (tables) and D2 (irregular sheets) — French source, Chinese target.

French bills of quantities use short codes whose meaning comes from the
column: ``ml`` under Unité is linear metres (not millilitres), ``ff`` is a lump
sum, ``GO`` under Lot is the structural works package.
"""

from __future__ import annotations

from tests.quality_bench.spec import Doc, E, Sheet, ck

TARGETS = ("zh",)


def doc_d1() -> Doc:
    s1 = Sheet("DQE", widths={"A": 8, "B": 36, "C": 8, "D": 10, "E": 12, "F": 10})
    s1.block(
        "A1",
        ["N°", "Désignation", "Unité", "Quantité", "Prix unitaire", "Lot"],
        [
            ["1.1", "Installation de chantier", "ff", 1, 25000, "GO"],
            ["1.2", "Bordure de trottoir T2", "ml", 340, 38, "VRD"],
            ["1.3", "Gaine de ventilation", "m²", 120, 55, "CVC"],
            ["1.4", "Éclairage extérieur", "u", 24, 650, "CFO"],
            ["1.5", "Contrôle d'accès", "ens", 1, 8000, "CFA"],
        ],
        checks={
            (0, 2): ck("fr-d1-01", "D", "Unité 列：ff = forfait 总价/项",
                       zh=E(("项", "总价", "包干", "整套", "一揽子", "总额", "全套", "批"))),
            (1, 2): ck("fr-d1-02", "D", "Unité 列：ml = 延米/米，不是毫升",
                       zh=E(("米", "m"), no=("毫升",))),
            (4, 2): ck("fr-d1-03", "D", "Unité 列：ens = ensemble 套",
                       zh=E(("套", "组", "项", "批"))),
            (0, 5): ck("fr-d1-04", "D", "Lot 列：GO = 主体结构/土建",
                       zh=E(("主体", "土建", "结构"))),
            (1, 5): ck("fr-d1-05", "D", "Lot 列：VRD = 室外道路管网",
                       zh=E(("道路", "管网", "市政", "室外", "外网", "路网"))),
            (2, 5): ck("fr-d1-06", "D", "Lot 列：CVC = 暖通空调",
                       zh=E(("暖通", "供暖", "空调", "通风"))),
            (3, 5): ck("fr-d1-07", "D", "Lot 列：CFO = 强电",
                       zh=E(("强电", "电力", "动力"))),
            (4, 5): ck("fr-d1-08", "D", "Lot 列：CFA = 弱电",
                       zh=E(("弱电",))),
            (1, 1): ck("fr-d1-09", "D", "Désignation 列：Bordure de trottoir = 人行道路缘石",
                       zh=E(("路缘", "侧石", "道牙", "缘石", "路边石"))),
        },
    )
    s2 = Sheet("Essais", widths={"A": 22, "B": 14, "C": 14, "D": 22})
    s2.block(
        "A1",
        ["Essai", "Valeur requise", "Résultat", "Conclusion"],
        [
            ["Plaque", "EV2 ≥ 50 MPa", "62 MPa", "Satisfaisant"],
            ["Mise en eau", "Perte ≤ 0,5 %", "0,2 %", "Conforme"],
            ["Écrasement à 28 j", "≥ 30 MPa", "27 MPa", "Non conforme – à reprendre"],
        ],
        checks={
            (0, 0): ck("fr-d1-10", "D", "Essai 列：Plaque = 平板载荷试验",
                       zh=E(("载荷", "荷载", "承载"), no=("车牌", "牌照"))),
            (1, 0): ck("fr-d1-11", "D", "Essai 列：Mise en eau = 满水/充水试验",
                       zh=E(("满水", "充水", "注水", "蓄水", "灌水", "通水"))),
            (2, 0): ck("fr-d1-12", "D", "Essai 列：Écrasement à 28 j = 28 天抗压强度",
                       zh=E(("抗压", "压碎", "压缩", "破坏", "压力试验"), ("28",))),
            (2, 3): ck("fr-d1-13", "D", "Conclusion 列：不合格，需返工",
                       zh=E(("不合格", "不符合"), ("返工", "重做", "整改", "返修", "重新"))),
        },
    )
    return Doc(id="fr-d1", group="D", source="fr", targets=TARGETS, title="DQE et essais", sheets=[s1, s2])


def doc_d2() -> Doc:
    # Sheet 1: a long table on the left, two short ones stacked on the right (no blank column).
    s1 = Sheet("Synthèse", widths={"A": 14, "B": 12, "C": 14, "D": 16, "E": 14})
    s1.block(
        "A1",
        ["Ouvrage électrique", "Tension", "Puissance"],
        [
            ["Poste 1", "20 kV", "1000 kVA"],
            ["Poste 2", "20 kV", "630 kVA"],
            ["TGBT", "400 V", "—"],
            ["Charge maximale", "—", "1450 kVA"],
            ["Débit de pointe", "—", "—"],
        ],
        title="Ouvrages électriques",
        checks={
            (0, 0): ck("fr-d2-01", "D2", "左表「Ouvrage électrique」列：Poste 1 = 1 号变电站；右边人员表会把它读成岗位",
                       zh=E(("变电", "配电", "站", "所"), no=("岗位", "职位"))),
            (3, 0): ck("fr-d2-02", "D2", "左表：Charge maximale = 最大负荷；右下费用表会把它读成费用",
                       zh=E(("负荷", "负载", "荷载"), no=("费用", "开支", "成本"))),
        },
    )
    s1.block(
        "D1",
        ["Effectif", "Nombre"],
        [
            ["Poste de chef", 1],
            ["Ouvriers qualifiés", 8],
        ],
        title="Personnel",
        checks={
            (0, 0): ck("fr-d2-03", "D2", "右上人员表：Poste de chef = 负责人岗位",
                       zh=E(("岗位", "职位", "职务", "负责人", "主管", "队长", "工长", "领班"), no=("变电", "配电"))),
        },
    )
    s1.block(
        "D5",
        ["Finances", "Montant"],
        [
            ["Charges fixes", 12000],
            ["Débit du compte", 3400],
        ],
        checks={
            (0, 0): ck("fr-d2-04", "D2", "右下费用表：Charges fixes = 固定费用；左边电气表会把它读成负荷",
                       zh=E(("费用", "开支", "成本", "支出"), no=("负荷", "荷载"))),
            (1, 0): ck("fr-d2-05", "D2", "右下费用表：Débit du compte = 账户借方/支出；左边电气表会把它读成流量",
                       zh=E(("借方", "借记", "支出", "扣款", "出账"), no=("流量",))),
        },
    )
    # Sheet 2: label/value form with two pairs per row, then a table with a blank row inside.
    s2 = Sheet("Fiche")
    for ref, text in (("A1", "Projet"), ("C1", "Lot"), ("A2", "Pièce"), ("C2", "Plan")):
        s2.put(ref, text)
        s2.fills[ref] = "F2F2F2"
    s2.put("B1", "Station de pompage Nord")
    s2.put("D1", "Gros œuvre")
    s2.put("B2", "Local pompes", ck("fr-d2-06", "D2", "表单：Pièce 右边的 Local pompes = 水泵间（房间）",
                                     zh=E(("泵房", "水泵间", "泵间", "泵室", "水泵房"))))
    s2.put("D2", "RDC indice B", ck("fr-d2-07", "D2", "表单：Plan 右边的 RDC indice B = 首层平面图 B 版",
                                      zh=E(("首层", "底层", "一层", "地面层", "一楼"), ("B",))))
    s2.block(
        "A4",
        ["Phase", "Date", "Statut"],
        [
            ["Réception", "12/03", "Prononcée"],
            ["Levée des réserves", "30/04", "En cours"],
            [None, None, None],
            ["Parfait achèvement", "12/03 + 1 an", "À venir"],
        ],
        checks={
            (0, 0): ck("fr-d2-08", "D2", "Phase 列：Réception = 验收",
                       zh=E(("验收",), no=("接待", "前台", "收货"))),
            (1, 0): ck("fr-d2-09", "D2", "Phase 列：Levée des réserves = 消除验收遗留问题",
                       zh=E(("消除", "解除", "整改", "处理", "撤销", "完成", "关闭", "销项"), ("保留", "遗留", "问题", "缺陷", "意见", "瑕疵", "整改项"))),
            (0, 2): ck("fr-d2-10", "D2", "Statut 列：Prononcée = 已宣布（验收已通过）",
                       zh=E(("已", "完成", "通过", "宣布", "确认", "作出"))),
            (3, 0): ck("fr-d2-11", "D2", "空行下面接着的同一张表：Parfait achèvement = 完美竣工保修期",
                       zh=E(("保修", "质保", "完工", "竣工", "完善", "完美", "缺陷"))),
        },
    )
    return Doc(id="fr-d2", group="D2", source="fr", targets=TARGETS, title="Tableaux irréguliers", sheets=[s1, s2])
