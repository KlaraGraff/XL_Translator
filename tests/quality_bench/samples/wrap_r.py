"""Group R — paragraphs broken into lines, as a PDF-to-Word conversion leaves them (尺子加固 2026-12-03).

A PDF turned into Word often keeps every printed line as its own paragraph, so
one sentence (sometimes one word: 「止」/「水带」, « étanchéi- » / « té ») is
spread over two paragraphs.  Translated line by line, the second half means
nothing or the wrong thing.  Each checkpoint here sits on the second line and
is scored on the translations of both lines joined (``span=1``): the app may
put the words wherever it likes, as long as the pair says the right thing.
"""

from __future__ import annotations

from tests.quality_bench.spec import Doc, E, H, P, ck


def doc_zh() -> Doc:
    return Doc(
        id="zh-r1",
        group="R",
        source="zh",
        targets=("en", "fr"),
        title="清水池及泵房施工说明（PDF 转换稿）",
        body=[
            H(1, "一、结构"),
            P("本工程清水池为两格钢筋混凝土矩形水池，有效容积 8000 立方米，池壁与底板之间设钢板止"),
            P(
                "水带，池顶覆土厚 0.8 m，覆土完成前不得进行满水试验以外的任何加载。",
                ck("zh-r1-01", "R", "「钢板止 / 水带」被拆在两行：是止水带（waterstop），不是带子",
                   span=1,
                   en=E(("waterstop*", "water stop*", "water-stop*", "water bar*", "waterbar*"), no=("belt", "strip of water", "water zone")),
                   fr=E(("waterstop*", "water-stop*", "arret d'eau", "etancheite", "joint* d'etancheite", "lame d'arret", "lame*"), no=("ceinture",))),
            ),
            P("池壁迎水面混凝土保护"),
            P(
                "层厚度为 50 mm，底板及顶板为 40 mm，保护层垫块应采用同强度等级的细石混凝土制作。",
                ck("zh-r1-02", "R", "「保护 / 层」被拆在两行：是混凝土保护层（cover / enrobage）",
                   span=1,
                   en=E(("cover",), no=("protective layer", "protection layer", "protecting layer")),
                   fr=E(("enrobage",), no=("couche de protection", "couche protectrice"))),
            ),
            P("混凝土浇筑完成后 12 小时内应覆盖并洒水养"),
            P(
                "护，时间不少于 14 天，冬季施工时应采取保温措施，严禁直接浇冷水。",
                ck("zh-r1-03", "R", "「养 / 护」被拆在两行：是混凝土养护（curing / cure）",
                   span=1,
                   en=E(("cur*",), no=("maintenance", "nourish*")),
                   fr=E(("cure", "murissement", "conservation"), no=("entretien", "maintenance", "nourri*"))),
            ),
            H(1, "二、设备"),
            P("送水泵房内设四台卧式离心泵，三用一备，每台水泵出口均设液控止回阀和检修蝶"),
            P(
                "阀，止回阀的关阀时间应能在 5 秒至 60 秒之间调整。",
                ck("zh-r1-04", "R", "「检修蝶 / 阀」被拆在两行：是蝶阀（butterfly valve / vanne papillon）",
                   span=1,
                   en=E(("butterfly",)),
                   fr=E(("papillon",))),
            ),
            P("水泵机组安装前应复核基础标高和地脚螺栓孔位置，水泵机"),
            P(
                "组的轴线偏差不应大于 0.1 mm/m，联轴器径向跳动不应大于 0.05 mm。",
                ck("zh-r1-05", "R", "「水泵机 / 组」被拆在两行：是泵组（pump unit / set），不是小组",
                   span=1,
                   en=E(("pump*", "unit*", "set*", "assembl*"), no=("crew", "team", "group")),
                   fr=E(("groupe*", "pompe*", "ensemble*"), no=("equipe",))),
            ),
            H(1, "三、电气"),
            P("泵房由厂区变电所引来两回 10 kV 电源，两回电源互为备用，任一回"),
            P(
                "路故障时，另一回路应能承担泵房的全部负荷。",
                ck("zh-r1-06", "R", "「任一回 / 路」被拆在两行：电气里的回路是供电线路，不是环路",
                   span=1,
                   en=E(("circuit*", "feeder*", "line", "lines", "supply", "supplies", "source*", "incomer*"), no=("loop",)),
                   fr=E(("circuit*", "depart*", "ligne*", "alimentation*", "arrivee*", "source*"), no=("boucle",))),
            ),
            P("检修时，应先确认进线断路器处于分"),
            P(
                "闸位置并挂牌上锁，然后方可合上接地开关。",
                ck("zh-r1-07", "R", "「分 / 闸」被拆在两行：分闸 = open，不是分钟、分支",
                   span=1,
                   en=E(("open", "opened", "off", "tripped"), no=("minute*", "branch*", "divide*")),
                   fr=E(("ouvert*", "declenche*", "off"), no=("minute*",))),
            ),
            P("所有电缆进出建筑物处应做防水封堵，封堵材料应满足防火要求。"),
        ],
    )


def doc_fr() -> Doc:
    return Doc(
        id="fr-r1",
        group="R",
        source="fr",
        targets=("zh",),
        title="CCTP – Réservoir et station de pompage (version issue d'un PDF)",
        body=[
            H(1, "Article 1 – Génie civil"),
            P("Après réception du fond de fouille, le béton de"),
            P(
                "propreté est coulé sur 10 cm d'épaisseur avant tout ferraillage.",
                ck("fr-r1-01", "R", "« béton de / propreté » 被拆在两行：是混凝土垫层，不是清洁度",
                   span=1,
                   zh=E(("垫层", "素混凝土", "找平层"), no=("清洁", "干净", "整洁", "清洁度"))),
            ),
            P("Les reprises de bé-"),
            P(
                "tonnage sont traitées par piquage et lavage à haute pression avant tout nouveau coulage.",
                ck("fr-r1-02", "R", "« reprises de bé- / tonnage » 被拆在两行：是施工缝（续浇面），不是恢复",
                   span=1,
                   zh=E(("施工缝", "接缝", "接茬", "续浇", "浇筑缝", "结合面", "接合面", "新老混凝土", "施工接缝"), no=("恢复", "收回", "重新开始"))),
            ),
            P("L'enrobage des armatures est de 5 cm sur les parois et de 4 cm en ra-"),
            P(
                "dier, les cales étant en mortier de même résistance que le béton.",
                ck("fr-r1-03", "R", "« ra- / dier » 被拆在两行：radier 是底板",
                   span=1,
                   zh=E(("底板", "筏板", "基础板", "底部"), no=("木筏", "筏子"))),
            ),
            P("Le réservoir est soumis à un essai d'étanchéi-"),
            P(
                "té avant tout remblaiement contre les parois.",
                ck("fr-r1-04", "R", "« étanchéi- / té » 被拆在两行：是闭水（水密性）试验",
                   span=1,
                   zh=E(("闭水", "满水", "水密", "密封", "防渗", "渗漏", "不透水", "密闭", "防水", "抗渗", "严密"))),
            ),
            H(1, "Article 2 – Équipements"),
            P("Le titulaire remet au maître"),
            P(
                "d'œuvre les plans d'exécution trente jours avant la fabrication.",
                ck("fr-r1-05", "R", "« maître / d'œuvre » 被拆在两行：是监理（工程师），不是主人、大师",
                   span=1,
                   zh=E(("监理", "工程师", "设计", "项目管理", "业主代表"), no=("主人", "大师", "师傅"))),
            ),
            P("Les pompes sont équipées de clapets anti-"),
            P(
                "retour et de vannes papillon de sectionnement.",
                ck("fr-r1-06", "R", "« clapets anti- / retour » 被拆在两行：是止回阀",
                   span=1,
                   zh=E(("止回", "逆止", "单向阀", "防倒流", "防回流"), no=("防返回",))),
            ),
            P("La pompe doseuse est arrêtée avant tout réglage de la"),
            P(
                "course ; la fréquence peut être modifiée en marche.",
                ck("fr-r1-07", "R", "« réglage de la / course » 被拆在两行：计量泵的 course 是冲程，不是比赛、课程",
                   span=1,
                   zh=E(("冲程", "行程"), no=("比赛", "赛跑", "课程", "跑步"))),
            ),
            H(1, "Article 3 – Électricité"),
            P("La station est alimentée par deux arrivées 20 kV. En cas de défaut sur l'une des deux arri-"),
            P(
                "vées, l'autre reprend la totalité de la charge sans interruption.",
                ck("fr-r1-08", "R", "« arri- / vées » 被拆在两行：电气里的 arrivée 是进线（电源），不是到达",
                   span=1,
                   zh=E(("进线", "电源", "回路", "线路", "供电"), no=("到达", "抵达"))),
            ),
            P("Les câbles sont posés sur chemins de câbles galvanisés, séparés des réseaux courants faibles."),
        ],
    )


def doc_en() -> Doc:
    return Doc(
        id="en-r1",
        group="R",
        source="en",
        targets=("zh",),
        title="Reservoir and Pumping Station – Notes (converted from PDF)",
        body=[
            H(1, "1 Civil works"),
            P("The reservoir shall be tested for water-"),
            P(
                "tightness before any backfill is placed against the walls.",
                ck("en-r1-01", "R", "「water- / tightness」被拆在两行：是水密性（闭水）试验",
                   span=1,
                   zh=E(("水密", "密封", "渗漏", "闭水", "满水", "防渗", "不透水", "密闭", "防水", "抗渗", "严密"))),
            ),
            P("Laps in the main reinforce-"),
            P(
                "ment shall be staggered so that no more than half the bars are lapped at one section.",
                ck("en-r1-02", "R", "「Laps」在上一行：钢筋搭接",
                   span=1,
                   zh=E(("搭接",), no=("圈",))),
            ),
            P("Ties through water-retaining walls shall have a"),
            P(
                "water bar welded at mid-length.",
                ck("en-r1-03", "R", "「a / water bar」被拆在两行：是止水片（止水环），不是水吧",
                   span=1,
                   zh=E(("止水",), no=("水吧", "水棒", "水杆", "酒吧"))),
            ),
            H(1, "2 Mechanical"),
            P("Each pump shall deliver 420 L/s at a total"),
            P(
                "head of 38 m with an efficiency of not less than 84 %.",
                ck("en-r1-04", "R", "「total / head」被拆在两行：是总扬程",
                   span=1,
                   zh=E(("扬程",), no=("头部", "负责人", "首部"))),
            ),
            P("The duty and stand-"),
            P(
                "by pumps shall be rotated weekly to equalise running hours.",
                ck("en-r1-05", "R", "「stand- / by」被拆在两行：是备用泵",
                   span=1,
                   zh=E(("备用",), no=("站立", "旁观"))),
            ),
            H(1, "3 Electrical"),
            P("Before any work on the outgoing feeder, the circuit breaker shall be in the open"),
            P(
                "position and locked before the earth switch is closed.",
                ck("en-r1-06", "R", "「open / position」被拆在两行：断路器 open = 分闸（断开），不是打开",
                   span=1,
                   zh=E(("分闸", "断开", "分位", "开断"), no=("打开", "开放", "开启", "敞开"))),
            ),
            P("All cable entries into buildings shall be sealed against water and fire."),
        ],
    )
