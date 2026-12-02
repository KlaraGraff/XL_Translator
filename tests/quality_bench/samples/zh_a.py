"""Group A (context) and B (reverse) — Chinese source, English and French targets.

Every checkpoint here is one a careful translator gets right only with the
surrounding text: how many things 「其」 points at, which noun a French pronoun
stands for, what an everyday word means inside this chapter.  B checkpoints
are the opposite: short references (「同上」「见上表」) whose translation must
not pull in what they refer to.
"""

from __future__ import annotations

from tests.quality_bench.spec import Doc, E, H, P, T, ck

TARGETS = ("en", "fr")


def doc_a1() -> Doc:
    return Doc(
        id="zh-a1",
        group="A",
        source="zh",
        targets=TARGETS,
        title="取水泵站工程施工技术要求",
        body=[
            H(1, "第一章 工程概况"),
            P("本工程为某市第二水厂取水泵站，设计规模为每日 10 万立方米。"),
            P("泵房内设置三台卧式双吸离心泵，两用一备，单台流量 2100 立方米每小时。"),
            P(
                "其出水管上均应设置液控止回阀和检修蝶阀。",
                ck("zh-a1-01", "A", "「其」指上一段的三台泵，是复数",
                   en=E(("their", "each pump", "the pumps", "each of the pumps", "all pumps", "all three"), no=("its",)),
                   fr=E(("leurs", "chaque pompe", "des pompes", "de chacune", "des trois pompes"),
                        no=("sa conduite", "son refoulement", "sa canalisation"))),
            ),
            P("集水井内另设一台潜水排污泵，用于排除泵房积水。"),
            P(
                "它应能根据液位自动启停，并能在中控室远程操作。",
                ck("zh-a1-02", "A", "「它」指潜水排污泵，法文阴性（la pompe）",
                   fr=E(("elle", "la pompe", "cette pompe", "celle-ci"))),
            ),
            P("每台水泵出口各设一块压力表，共三块。"),
            P(
                "应选用耐震型，精度不低于 1.6 级。",
                ck("zh-a1-03", "A", "省略的主语是三块压力表（复数）",
                   en=E(("gauge*", "they", "manometer*", "meters", "instruments")),
                   fr=E(("manometre*", "ils ", "ils doivent", "ils seront", "jauges", "appareils", "instruments"))),
            ),
            P("泵房配电由厂区 10 kV 变电所引来两回电源。"),
            P(
                "两回电源应互为备用，任一回路故障时另一回路能承担全部负荷。",
                ck("zh-a1-04", "A", "电气章节里「回路」是供电线路",
                   en=E(("circuit*", "feeder*", "line", "lines", "supply", "supplies", "source*"), no=("loop",)),
                   fr=E(("circuit*", "depart*", "ligne*", "alimentation*", "arrivee*", "source*"), no=("boucle",))),
            ),
            H(1, "第二章 钢筋工程"),
            P("钢筋进场时应附出厂质量证明书，并按批抽样复验。"),
            P(
                "迎水面保护层厚度为 50 mm，其余部位为 35 mm。",
                ck("zh-a1-05", "A", "钢筋章节里「保护层」是混凝土保护层（cover / enrobage）",
                   en=E(("cover",), no=("protective layer", "protection layer", "protecting layer")),
                   fr=E(("enrobage",), no=("couche de protection", "couche protectrice"))),
            ),
            P(
                "同一连接区段内，受力钢筋接头面积百分率不应大于 50%。",
                ck("zh-a1-06", "A", "钢筋章节里「接头」是钢筋接头（splice / lap / coupler）",
                   en=E(("splice*", "lap*", "coupler*", "connection*")),
                   fr=E(("recouvrement*", "jonction*", "raccord*", "manchon*", "about*", "epissure*"))),
            ),
            P("钢筋绑扎完成后，须经监理工程师验收合格方可浇筑混凝土。"),
            P(
                "它们应在浇筑前清除表面的油污和浮锈。",
                ck("zh-a1-07", "A", "「它们」指钢筋，法文阴性复数（les armatures）",
                   fr=E(("elles", "les armatures", "les aciers", "ces armatures", "les barres"))),
            ),
            H(1, "第三章 混凝土工程"),
            P("池体混凝土强度等级为 C30，抗渗等级为 P8。"),
            T(
                rows=(
                    ("部位", "强度等级", "抗渗等级"),
                    ("底板", "C30", "P8"),
                    ("池壁", "同上", "同上"),
                    ("垫层", "C15", "—"),
                ),
                checks={
                    (2, 1): ck("zh-a1-b01", "B", "「同上」只译成「同上」，不得把上一行的 C30 写进来",
                               en=E(("ditto", "same as above", "as above", "idem", "same"), no=("c30", "p8")),
                               fr=E(("idem", "ci-dessus", "meme", "id."), no=("c30", "p8"))),
                },
            ),
            P(
                "见上表。",
                ck("zh-a1-b02", "B", "「见上表」不得把表里的等级写进来",
                   en=E(("table",), no=("c30", "c15", "p8")),
                   fr=E(("tableau",), no=("c30", "c15", "p8"))),
            ),
            P("混凝土浇筑完成后 12 小时内应覆盖并洒水。"),
            P(
                "养护时间不少于 14 天。",
                ck("zh-a1-08", "A", "混凝土章节里「养护」是 curing / cure",
                   en=E(("cur*",), no=("maintenance", "maintain*")),
                   fr=E(("cure", "murissement", "conservation", "curage"), no=("entretien", "maintenance"))),
            ),
            P(
                "施工缝的处理做法如下：",
                ck("zh-a1-b03", "B", "「做法如下」不得把下一段的凿毛、清洗写进来",
                   en=E(("follow*", "below"), no=("chisel*", "roughen*", "scabbl*", "mortar")),
                   fr=E(("suit", "suivant*", "ci-apres", "ci-dessous"), no=("piquage", "repiquage", "mortier"))),
            ),
            P("先将老混凝土表面凿毛并冲洗干净，再铺一层同配比水泥砂浆。"),
            P(
                "池壁与底板之间的水平施工缝设一道钢板止水带。",
                ck("zh-a1-09", "A", "「止水带」在水池里是 waterstop",
                   en=E(("waterstop*", "water stop*", "water-stop*", "water bar*"), no=("belt",)),
                   fr=E(("waterstop*", "water-stop*", "joint d'etancheite", "bande d'arret", "joint waterstop", "lame d'arret", "arret d'eau", "joint hydrogonflant"), no=("ceinture",))),
            ),
            H(1, "第四章 设备安装"),
            P("水泵机组安装前应复核基础的标高和地脚螺栓孔位置。"),
            P(
                "机组的轴线偏差不应大于 0.1 mm/m。",
                ck("zh-a1-10", "A", "水泵章节里「机组」是泵组（pump unit / set）",
                   en=E(("pump*", "unit*", "set*", "assembl*"), no=("crew", "team", "group")),
                   fr=E(("groupe*", "pompe*", "ensemble*", "unite*"), no=("equipe",))),
            ),
            P("泵房内设一台电动单梁桥式起重机，起重量 10 t。"),
            P(
                "其轨道应在设备进场前安装完毕，并经检测合格。",
                ck("zh-a1-11", "A", "「其」指桥式起重机（单数，法文 le pont roulant），说的是吊车轨道",
                   en=E(("crane", "its", "runway"), no=("their",)),
                   fr=E(("pont roulant", "son ", "ses ", "chemin de roulement", "du pont"), no=("leurs",))),
            ),
            P("设备调试分单机试运转和联动试运转两个阶段。"),
            P(
                "前者由安装单位负责，后者由建设单位组织。",
                ck("zh-a1-12", "A", "「前者」「后者」照原样指两个阶段，不得混成同一方",
                   en=E(("former", "single", "individual", "first"), ("latter", "joint", "integrated", "linked", "combined", "second", "system")),
                   fr=E(("premier", "premiere", "individuel*", "unitaire*"), ("second", "seconde", "dernier*", "ensemble", "combine*", "global*", "couple*", "integre*"))),
            ),
            P(
                "其余按国家现行有关标准执行。",
                ck("zh-a1-b04", "B", "套话不得加进本章的具体内容（水泵、起重机）",
                   en=E(("standard*", "code*", "regulation*", "norm*"), no=("pump*", "crane*", "commission*")),
                   fr=E(("norme*", "reglement*", "standard*", "referentiel*"), no=("pompe*", "pont roulant", "mise en service"))),
            ),
        ],
    )


def doc_a2() -> Doc:
    return Doc(
        id="zh-a2",
        group="A",
        source="zh",
        targets=TARGETS,
        title="厂区配套工程合同专用条款与技术要求",
        body=[
            H(1, "第一部分 合同专用条款"),
            P("本合同的发包人为某市水务投资有限公司，承包人为中标的施工单位。"),
            P(
                "承包人应在开工前 7 天内向其提交施工组织设计。",
                ck("zh-a2-01", "A", "「其」指发包人，不是承包人自己",
                   en=E(("employer", "owner", "client", "principal", "party a", "the latter")),
                   fr=E(("maitre d'ouvrage", "maitre de l'ouvrage", "pouvoir adjudicateur", "employeur", "client", "adjudicateur", "donneur d'ordre"))),
            ),
            P("监理人由发包人委托，其职责和权限见通用条款第 3 条。"),
            P(
                "它的指示应以书面形式发出。",
                ck("zh-a2-02", "A", "「它」指监理人",
                   en=E(("engineer*", "supervis*", "consultant*", "his ", "its ")),
                   fr=E(("maitre d'oeuvre", "maitre d'œuvre", "ingenieur*", "superviseur*", "ses instructions", "ses ordres", "ses directives", "controleur*"))),
            ),
            P("质量保修金为合同价格的 3%，在缺陷责任期满后退还。"),
            P(
                "该期限自工程竣工验收之日起计算，为 24 个月。",
                ck("zh-a2-03", "A", "「该期限」指缺陷责任期",
                   en=E(("defect*", "this period", "the period", "warranty", "liability period")),
                   fr=E(("garantie", "parfait achevement", "ce delai", "cette periode", "ce delai", "la periode", "le delai", "responsabilite"))),
            ),
            P("工程变更由监理人发出变更指示，承包人不得擅自变更。"),
            P(
                "前款规定的指示须经发包人同意。",
                ck("zh-a2-04", "A", "「前款规定的指示」是变更指示；不得把它说成随便什么指示时加上「付款」之类",
                   en=E(("instruction*", "order*", "variation*", "change*", "direction*"), no=("payment",)),
                   fr=E(("ordre*", "instruction*", "modification*", "avenant*", "directive*"), no=("paiement",))),
            ),
            T(
                rows=(
                    ("费用项目", "承担方", "说明"),
                    ("施工用水用电", "承包人", "按实计量"),
                    ("临时道路", "同左", "含维护"),
                    ("第三方检测", "发包人", "按合同约定"),
                ),
                checks={
                    (2, 1): ck("zh-a2-b01", "B", "「同左」只译成「同左」，不得写成具体的承担方",
                               en=E(("same as", "as left", "ditto", "idem", "as per"), no=("contractor",)),
                               fr=E(("idem", "comme", "meme", "voir"), no=("entrepreneur", "titulaire"))),
                    (1, 2): ck("zh-a2-05", "A", "「说明」列里「按实计量」是按实际用量计量计费",
                               en=E(("actual*", "metered", "measured")),
                               fr=E(("reel*", "reelle*", "compteur", "metre*", "consommation*"))),
                },
            ),
            P(
                "上述费用均不另行计价。",
                ck("zh-a2-b02", "B", "「上述费用」不得把表里的具体项目写进来",
                   en=E(("cost*", "expense*", "fee*", "charge*", "item*"), no=("water", "electric*", "road*", "testing")),
                   fr=E(("frais", "couts", "depenses", "charges", "prestations", "postes"), no=("eau", "electricite", "voirie", "route*", "essais"))),
            ),
            H(1, "第二部分 电气工程"),
            P("高压开关柜采用中置式金属铠装柜，配微机综合保护装置。"),
            P(
                "保护定值由供电部门核定后整定。",
                ck("zh-a2-06", "A", "电气章节里「保护」是继电保护，「整定」是 setting",
                   en=E(("protection", "relay*"), ("set*", "adjust*", "configur*", "calibrat*")),
                   fr=E(("protection*", "relais"), ("regl*", "parametr*", "ajust*", "configur*", "etalonn*"))),
            ),
            P("低压电缆采用 YJV22 型铠装电缆，沿电缆沟敷设。"),
            P(
                "接头处应做防水密封处理，并挂标志牌。",
                ck("zh-a2-07", "A", "电缆章节里「接头」是电缆接头",
                   en=E(("joint*", "splice*", "connector*", "connection*", "termination*")),
                   fr=E(("jonction*", "boite*", "raccord*", "joint*", "epissure*", "connexion*"))),
            ),
            P("全厂采用 TN-S 接地系统，接地电阻不大于 1 Ω。"),
            P(
                "测试合格后方可隐蔽，并填写隐蔽工程验收记录。",
                ck("zh-a2-08", "A", "「隐蔽」是把接地装置覆盖掉（conceal / backfill / cover），不是「隐藏信息」",
                   en=E(("conceal*", "cover*", "backfill*", "bur*", "hidden work*"), no=("hide",)),
                   fr=E(("couvr*", "remblai*", "remblay*", "dissimul*", "enfoui*", "cache*", "ouvrages caches", "recouvr*"), no=())),
            ),
            P("变电所设两台 1250 kVA 干式变压器。"),
            P(
                "其负载率不宜超过 75%。",
                ck("zh-a2-09", "A", "「其」指两台变压器，复数",
                   en=E(("their", "each transformer", "the transformers", "each"), no=("its",)),
                   fr=E(("leur", "leurs", "chaque transformateur", "des transformateurs", "chacun"), no=("son taux", "sa charge"))),
            ),
            H(1, "第三部分 室外与绿化工程"),
            P("厂区道路采用水泥混凝土路面，面层厚 220 mm。"),
            P(
                "路面设缩缝，间距 5 m，切缝深度为面层厚度的 1/4。",
                ck("zh-a2-10", "A", "道路章节里「缩缝」是收缩缝（contraction joint）",
                   en=E(("contraction joint*", "control joint*", "shrinkage joint*", "contraction-joint*", "sawn joint*", "saw-cut joint*")),
                   fr=E(("joint* de retrait", "joint* de contraction", "joints scies", "joint de dilatation-retrait"))),
            ),
            P("厂区绿化由承包人负责种植。"),
            P(
                "养护期为一年，自初步验收之日起计算。",
                ck("zh-a2-11", "A", "绿化章节里「养护」是 maintenance / aftercare，不是混凝土养护",
                   en=E(("maintenance", "aftercare", "after-care", "care", "establishment", "upkeep", "maintain*"), no=("cur*",)),
                   fr=E(("entretien", "garantie", "maintenance", "confortement", "parachevement"), no=("cure",))),
            ),
            P("苗木成活率应达到 95% 以上。"),
            P(
                "未达到的，由承包人在下一个种植季节补植。",
                ck("zh-a2-12", "A", "「未达到的」指成活率不够、死掉的苗木，要补种（replant / replace）",
                   en=E(("replant*", "replace*", "re-plant*", "supplementary planting", "make up", "make good")),
                   fr=E(("remplac*", "replant*", "regarni*"))),
            ),
            P(
                "详见技术规格书第 7 章。",
                ck("zh-a2-b03", "B", "「详见」不得把绿化内容写进来",
                   en=E(("7",), no=("plant*", "tree*", "seedling*", "landscap*")),
                   fr=E(("7",), no=("plant*", "arbre*", "vegetal*", "espaces verts"))),
            ),
            P(
                "其他未尽事宜，由双方协商解决。",
                ck("zh-a2-b04", "B", "套话不得加进绿化或道路的具体内容",
                   en=E(("parties", "both", "negotiat*", "consult*", "agree*", "mutual*"), no=("plant*", "road*", "pavement")),
                   fr=E(("parties", "deux", "concert*", "accord", "negoci*", "commun"), no=("plant*", "voirie", "chaussee"))),
            ),
        ],
    )
