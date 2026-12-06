"""Group C (term consistency) — Chinese source, English and French targets.

Each document repeats a set of technical terms in different sentences,
headings and a table.  The score is how many terms kept one rendering.  The
variant lists name the renderings we recognise; an occurrence matching none
makes the term "unclear" (reported, not scored) so the lists can be widened.
"""

from __future__ import annotations

from tests.quality_bench.spec import Doc, H, P, table, term

TARGETS = ("en", "fr")


def doc_c1() -> Doc:
    terms = [
        term("zh-c1-t01", "混凝土垫层",
             en={"blinding": ["blinding"], "lean": ["lean concrete", "lean-mix", "lean mix"], "bedding": ["bedding", "concrete bed*"], "base": ["concrete base", "base course", "sub-base", "subbase"], "cushion": ["cushion"], "mud": ["mud mat", "mudmat"]},
             fr={"proprete": ["beton de proprete", "béton de propreté"], "forme": ["forme en beton", "beton de forme"], "assise": ["assise", "sous-couche", "couche de fondation"], "herisson": ["herisson"]}),
        term("zh-c1-t02", "伸缩缝",
             en={"expansion": ["expansion joint*"], "movement": ["movement joint*"], "dilatation": ["dilatation joint*"], "deformation": ["deformation joint*"]},
             fr={"dilatation": ["joint* de dilatation"], "rupture": ["joint* de rupture"], "fractionnement": ["joint* de fractionnement"], "mouvement": ["joint* de mouvement"]}),
        term("zh-c1-t03", "预埋件",
             en={"embedded": ["embedded part*", "embedded item*", "embedded plate*", "embedment*", "embeds", "embedded steel*", "embedded component*", "embedded fitting*"], "cast-in": ["cast-in*"], "insert": ["insert*"]},
             fr={"pieces": ["piece* a sceller", "piece* noyee*", "piece* incorporee*", "piece* scellee*", "pieces encastrees", "piece encastree"], "inserts": ["insert*"], "platines": ["platine*"], "elements": ["element* noye*", "element* incorpore*"], "preincorporees": ["piece* preincorporee*", "element* preincorpore*"], "pre-encastrees": ["piece* pre-encastree*", "element* pre-encastre*"]}),
        term("zh-c1-t04", "止水钢板",
             en={"steel waterstop": ["steel waterstop*", "steel water stop*", "steel water-stop*", "steel plate waterstop*", "steel plate water stop*", "waterstop steel plate*", "water stop steel plate*", "water-stop steel plate*", "waterstop plate*", "water stop plate*", "water-stop plate*"], "waterbar": ["water bar*", "waterbar*"]},
             fr={"lame": ["lame* d'arret d'eau", "lame* d'etancheite", "lame* waterstop", "lame* metallique*"], "tole": ["tole* d'arret", "tole* d'etancheite", "tole* waterstop"], "joint": ["joint* waterstop", "waterstop* metallique*", "waterstop* en acier", "joint* d'arret d'eau"], "bande": ["bande* d'arret", "bande* d'etancheite"]}),
        term("zh-c1-t05", "回填土",
             en={"backfill": ["backfill*"], "fill": ["fill material", "earth fill", "filling soil", "fill soil"]},
             fr={"remblai": ["remblai*", "remblay*"]}),
        term("zh-c1-t06", "检修孔",
             en={"manhole": ["manhole*"], "access": ["access opening*", "access hole*", "access port*", "access hatch*", "inspection opening*", "inspection hole*", "inspection port*", "access cover*"], "maintenance": ["maintenance hole*", "maintenance opening*"]},
             fr={"trou": ["trou* d'homme"], "regard": ["regard*"], "trappe": ["trappe*"], "ouverture": ["ouverture* de visite", "ouverture* d'acces", "ouverture* d'inspection", "orifice* de visite"], "acces": ["acces de visite", "acces pour maintenance", "acces d'entretien", "trou* d'acces"]}),
        term("zh-c1-t07", "爬梯",
             en={"ladder": ["ladder*"], "rung": ["rung*", "step iron*", "climbing iron*"]},
             fr={"echelle": ["echelle*"], "echelons": ["echelon*", "crampon*"]}),
        term("zh-c1-t08", "抗渗等级",
             en={"impermeability": ["impermeability*"], "permeability": ["permeability resistance", "anti-permeability", "permeability grade*", "permeability class*"], "watertight": ["watertightness", "water-tightness", "water tightness"], "seepage": ["seepage resistance", "anti-seepage", "seepage grade*"], "penetration": ["water penetration", "penetration resistance"]},
             fr={"impermeabilite": ["impermeabilite"], "etancheite": ["etancheite"], "permeabilite": ["permeabilite", "anti-permeabilite"], "infiltration": ["infiltration"], "penetration": ["penetration de l'eau"]}),
        term("zh-c1-t09", "沉降观测",
             en={"settlement": ["settlement monitoring", "settlement observation*", "settlement measurement*", "settlement survey*"]},
             fr={"tassement": ["suivi des tassements", "observation* des tassements", "mesure* des tassements", "observation* de tassement", "suivi de tassement", "controle des tassements", "mesure* de tassement", "suivi du tassement", "mesure* du tassement", "observation* du tassement", "auscultation"]}),
        term("zh-c1-t10", "施工缝",
             en={"construction": ["construction joint*"], "cold": ["cold joint*"], "day": ["day joint*"]},
             fr={"reprise": ["reprise* de betonnage", "joint* de reprise", "reprise*"], "construction": ["joint* de construction"], "arret": ["joint* d'arret"]}),
    ]
    return Doc(
        id="zh-c1",
        group="C",
        source="zh",
        targets=TARGETS,
        title="清水池土建施工技术规格书",
        terms=terms,
        body=[
            H(1, "1 基础与垫层"),
            P("基坑开挖至设计标高后，应立即浇筑混凝土垫层，防止地基土受扰动。"),
            P("混凝土垫层采用 C15 混凝土，厚度 100 mm，表面应平整。"),
            P("底板钢筋应在混凝土垫层达到 1.2 MPa 强度后方可绑扎。"),
            P("基坑周边回填土应分层夯实，每层厚度不大于 300 mm。"),
            P("回填土中不得含有淤泥、腐殖土和冻土。"),
            H(1, "2 池体结构"),
            P("清水池池体混凝土抗渗等级为 P8，池顶板为 P6。"),
            P("抗渗等级试块应在浇筑地点随机取样制作。"),
            P("池壁设一道伸缩缝，缝宽 30 mm，内填聚乙烯闭孔泡沫板。"),
            P("伸缩缝处应设橡胶止水带，不得用止水钢板代替。"),
            P("底板与池壁之间的施工缝设在底板以上 300 mm 处。"),
            P("施工缝内设止水钢板，规格为 -300×3 mm。"),
            P("止水钢板的接长应采用双面满焊，焊缝不得有夹渣和气孔。"),
            P("后浇混凝土前，施工缝表面应凿毛并冲洗干净。"),
            H(1, "3 预埋件与附属设施"),
            P("预埋件应在浇筑混凝土前安装并固定牢靠。"),
            P("预埋件的位置偏差不应大于 10 mm。"),
            P("池顶设两个检修孔，孔径 800 mm，配不锈钢盖板。"),
            P("检修孔下方设不锈钢爬梯，爬梯的踏棍间距为 300 mm。"),
            P("爬梯与池壁之间应通过预埋件连接。"),
            P("检修孔盖板应能上锁。"),
            table(
                [
                    ["构件", "要求", "检查方法"],
                    ["伸缩缝", "缝宽 30 mm，止水带居中", "尺量"],
                    ["止水钢板", "居中，焊缝饱满", "观察"],
                    ["爬梯", "安装牢固，防腐完好", "观察、手扳"],
                ]
            ),
            H(1, "4 沉降观测"),
            P("水池施工期间及满水试验期间应进行沉降观测。"),
            P("沉降观测点设在池壁四角及长边中部，共 6 个。"),
            P("沉降观测结果应绘制时间—沉降曲线，并提交监理工程师。"),
            P("当回填土完成后，沉降观测频率可减为每月一次。"),
        ],
    )


def doc_c2() -> Doc:
    terms = [
        term("zh-c2-t01", "发包人",
             en={"employer": ["employer*"], "owner": ["owner*"], "client": ["client*"], "principal": ["principal*"], "party a": ["party a"]},
             fr={"maitre d'ouvrage": ["maitre d'ouvrage", "maitre de l'ouvrage", "maitres d'ouvrage"], "employeur": ["employeur*"], "client": ["client*"], "adjudicateur": ["pouvoir adjudicateur", "adjudicateur*"], "donneur": ["donneur d'ordre*"], "proprietaire": ["proprietaire*"]}),
        term("zh-c2-t02", "承包人",
             en={"contractor": ["contractor*"], "party b": ["party b"]},
             fr={"entrepreneur": ["entrepreneur*"], "titulaire": ["titulaire*"], "entreprise": ["entreprise*"], "contractant": ["contractant*", "cocontractant*"], "prestataire": ["prestataire*"]}),
        term("zh-c2-t03", "监理人",
             en={"engineer": ["engineer*"], "supervisor": ["supervisor*", "supervision*", "supervising*"], "consultant": ["consultant*"]},
             fr={"maitre d'oeuvre": ["maitre d'oeuvre", "maitre d'œuvre", "maitrise d'oeuvre", "maitrise d'œuvre"], "ingenieur": ["ingenieur*"], "superviseur": ["superviseur*", "supervision"], "controleur": ["controleur*", "bureau de controle"]}),
        term("zh-c2-t04", "合同价格",
             en={"contract price": ["contract price*"], "contract sum": ["contract sum*"], "contract amount": ["contract amount*"], "contract value": ["contract value*"]},
             fr={"prix du marche": ["prix du marche", "prix du contrat"], "montant": ["montant du marche", "montant du contrat"], "prix contractuel": ["prix contractuel*"]}),
        term("zh-c2-t05", "缺陷责任期",
             en={"defects liability": ["defects liability period*", "defect liability period*", "defects liability"], "defects notification": ["defects notification period*"], "warranty": ["warranty period*"], "defects responsibility": ["defects responsibility", "defect responsibility"]},
             fr={"parfait achevement": ["parfait achevement"], "garantie": ["periode de garantie", "delai de garantie"], "responsabilite": ["responsabilite des defauts", "responsabilite pour defauts", "responsabilite des vices", "responsabilite pour les defauts", "responsabilite au titre des defauts"], "notification": ["notification des defauts"]}),
        term("zh-c2-t06", "工程变更",
             en={"variation": ["variation*"], "change": ["change order*", "change*", "engineering change*"], "modification": ["modification*"]},
             fr={"modification": ["modification*"], "avenant": ["avenant*"], "travaux modificatifs": ["travaux modificatifs", "travaux supplementaires"], "changement": ["changement*"], "variation": ["variation*"]}),
        term("zh-c2-t07", "质量保证金",
             en={"retention": ["retention*"], "quality guarantee": ["quality guarantee*", "quality assurance deposit*", "quality deposit*", "quality guarantee deposit*", "quality bond*", "quality security"], "warranty": ["warranty deposit*", "warranty bond*", "warranty retention*"], "performance": ["performance security", "performance bond"]},
             fr={"retenue": ["retenue* de garantie", "retenue*"], "garantie": ["garantie de qualite", "depot de garantie", "caution de qualite", "caution*", "cautionnement*"]}),
        term("zh-c2-t08", "竣工验收",
             en={"completion acceptance": ["completion acceptance", "acceptance upon completion", "acceptance on completion", "acceptance of completion", "completion inspection"], "taking over": ["taking-over", "taking over"], "final acceptance": ["final acceptance"], "completion": ["completion"]},
             fr={"reception": ["reception*"]}),
        term("zh-c2-t09", "工期",
             en={"time for completion": ["time for completion"], "contract time": ["contract time"], "construction period": ["construction period*", "construction duration*", "construction time"], "contract period": ["contract period*", "contract duration*"], "duration": ["duration*"], "schedule": ["schedule*"]},
             fr={"delai": ["delai*"], "duree": ["duree*"]}),
        term("zh-c2-t10", "违约金",
             en={"liquidated damages": ["liquidated damage*"], "penalty": ["penalt*"], "damages": ["damages"], "default": ["default fee*", "default compensation"]},
             fr={"penalite": ["penalite*"], "dommages": ["dommages*", "indemnite*"]}),
    ]
    return Doc(
        id="zh-c2",
        group="C",
        source="zh",
        targets=TARGETS,
        title="施工合同专用条款",
        terms=terms,
        body=[
            H(1, "第 1 条 合同当事人"),
            P("发包人：某市水务投资有限公司。承包人：经招标确定的施工单位。"),
            P("监理人由发包人委托，代表发包人对工程实施监督管理。"),
            P("承包人应服从监理人的指示，但监理人无权改变合同价格。"),
            H(1, "第 2 条 合同价格与支付"),
            P("合同价格为固定总价，除工程变更外不予调整。"),
            P("发包人每月按已完工程量的 80% 向承包人支付进度款。"),
            P("工程竣工验收合格后，累计付款达到合同价格的 97%。"),
            P("其余 3% 作为质量保证金，在缺陷责任期满后无息退还。"),
            H(1, "第 3 条 工期"),
            P("合同工期为 540 日历天，自开工令载明的日期起算。"),
            P("因发包人原因延误工期的，承包人有权要求延长工期。"),
            P("因承包人原因延误工期的，每延误一天，承包人应支付合同价格 0.05% 的违约金。"),
            P("违约金累计不超过合同价格的 5%。"),
            H(1, "第 4 条 工程变更"),
            P("工程变更由监理人提出，经发包人批准后实施。"),
            P("承包人收到工程变更指示后 14 天内，应向监理人提交变更估价。"),
            P("工程变更引起的费用增减，按本合同约定的计价原则调整合同价格。"),
            H(1, "第 5 条 竣工验收与缺陷责任"),
            P("承包人完成全部工程后，应书面申请竣工验收。"),
            P("监理人应在收到申请后 28 天内组织竣工验收。"),
            P("缺陷责任期为 24 个月，自竣工验收合格之日起计算。"),
            P("缺陷责任期内，承包人应负责修复工程缺陷；拒不修复的，发包人可从质量保证金中扣除修复费用。"),
            table(
                [
                    ["事项", "责任方", "期限"],
                    ["提交变更估价", "承包人", "收到工程变更指示后 14 天"],
                    ["组织竣工验收", "监理人", "收到申请后 28 天"],
                    ["退还质量保证金", "发包人", "缺陷责任期满后 14 天"],
                ]
            ),
        ],
    )
