"""F 组：植入错误题（实验 E4，细则 9.6）。

两份自己写的双语文档（中译英、法译中），每份六章、每章一个标题加八条正文，译文都是对的。
实验时在译文里放进已知的错，再交给全文审校，看它查不查得出来：

- 指代：代词指的对象换错（每条单独写好错的译文）
- 用词不一：同一个词在这一条换了另一种译法（单独写好）
- 标题与正文：正文对标题那件事换了说法，或标题换了说法（单独写好）
- 否定：不、不得、ne…pas 丢了（单独写好）
- 漏译：译文有两句以上的，去掉最后一句（程序做）
- 多译：把下一条译文的第一句接在这一条后面（程序做）

每一遍「种错」（variant）按种子挑出约一成半的条，每条放一处错，六类轮流，相邻两条不同时放、一章最多两处
（种得太密，审校的「一个窗口改动超过三成就作废」会把窗口整个丢掉）。十一遍合起来每类约 30 处。全部是合成文本，可以发给模型接口。
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass

from core.full_review import ReviewUnit
from translator_adapter import labels

KINDS = ("指代", "用词不一", "标题与正文", "否定", "漏译", "多译")
AUTHORED = ("指代", "用词不一", "标题与正文", "否定")

# 每条：(原文, 译文, {错的类型: 错的译文})；每章第一条是标题。
ZH_EN: list[list[tuple[str, str, dict]]] = [
    [
        ("第一章 总则", "Chapter 1 General Provisions", {}),
        ("本规范适用于住宅楼的土建施工。", "This specification applies to the civil works of the residential buildings.", {}),
        ("承包商应按照设计图纸和本规范组织施工。", "The Contractor shall organize the works in accordance with the design drawings and this specification.",
         {"用词不一": "The Builder shall organize the works in accordance with the design drawings and this specification."}),
        ("监理工程师有权检查任何部位的施工质量。", "The Engineer has the right to inspect the quality of the works at any location.", {}),
        ("如发现质量问题，监理工程师应书面通知承包商，后者应在七日内整改。",
         "If a quality problem is found, the Engineer shall notify the Contractor in writing, and the latter shall rectify it within seven days.",
         {"指代": "If a quality problem is found, the Engineer shall notify the Contractor in writing, and the Engineer shall rectify it within seven days."}),
        ("未经监理工程师同意，承包商不得更换主要材料。", "The Contractor shall not replace any main material without the consent of the Engineer.",
         {"否定": "The Contractor shall replace the main materials without the consent of the Engineer."}),
        ("所有材料进场时应附有出厂合格证。材料的规格和数量应与送货单一致。",
         "All materials shall be accompanied by the manufacturer's certificate of conformity on delivery. The specification and quantity of the materials shall match the delivery note.", {}),
        ("承包商应建立质量管理体系，并指定一名质量负责人。", "The Contractor shall establish a quality management system and appoint a quality manager.", {}),
        ("本规范未规定的事项，按国家现行标准执行。", "Matters not covered by this specification shall be governed by the current national standards.",
         {"否定": "Matters covered by this specification shall be governed by the current national standards."}),
    ],
    [
        ("第二章 混凝土工程", "Chapter 2 Concrete Works", {"标题与正文": "Chapter 2 Masonry Works"}),
        ("混凝土工程包括模板、浇筑和养护。", "Concrete works include formwork, placing and curing.",
         {"标题与正文": "Cement works include formwork, placing and curing."}),
        ("混凝土强度等级应符合设计要求。每一批混凝土都应留置试块。",
         "The strength class of the concrete shall comply with the design requirements. Test cubes shall be taken from every batch of concrete.", {}),
        ("浇筑前应清除模板内的杂物，并浇水湿润。", "Before placing, debris shall be removed from the formwork and the formwork shall be wetted.", {}),
        ("混凝土应分层浇筑，每层厚度不宜超过 500 mm。", "Concrete shall be placed in layers, and each layer should not exceed 500 mm in thickness.",
         {"否定": "Concrete shall be placed in layers, and each layer should exceed 500 mm in thickness."}),
        ("振捣棒应快插慢拔，不得触碰钢筋。", "The poker vibrator shall be inserted quickly and withdrawn slowly, and shall not touch the reinforcement.",
         {"否定": "The poker vibrator shall be inserted quickly and withdrawn slowly, and shall touch the reinforcement."}),
        ("浇筑完成后十二小时内应开始养护，养护时间不少于七天。",
         "Curing shall start within twelve hours after placing, and the curing period shall be not less than seven days.", {}),
        ("拆模时混凝土强度应达到设计强度的百分之七十五。拆模后应检查表面质量。",
         "At the time of striking the formwork, the concrete shall have reached seventy-five percent of its design strength. The surface quality shall be inspected after striking.",
         {"用词不一": "At the time of removing the shuttering, the concrete shall have reached seventy-five percent of its design strength. The surface quality shall be inspected after striking."}),
        ("混凝土表面的蜂窝和麻面应在监理工程师检查后修补，修补方案须经其批准。",
         "Honeycombing and surface pitting of the concrete shall be repaired after inspection by the Engineer, and the repair method shall be subject to the Engineer's approval.",
         {"指代": "Honeycombing and surface pitting of the concrete shall be repaired after inspection by the Engineer, and the repair method shall be subject to the Contractor's approval."}),
    ],
    [
        ("第三章 钢筋工程", "Chapter 3 Reinforcement Works", {"标题与正文": "Chapter 3 Formwork"}),
        ("钢筋进场后应按批抽样复试，复试合格后方可使用。", "Reinforcing bars shall be sampled and retested by batch on delivery, and may be used only after passing the retest.", {}),
        ("钢筋应存放在垫木上，不得直接堆放在地面。", "Reinforcing bars shall be stored on timber bearers and shall not be stacked directly on the ground.",
         {"否定": "Reinforcing bars shall be stored on timber bearers and shall be stacked directly on the ground."}),
        ("钢筋的连接可采用绑扎搭接或机械连接。", "Reinforcing bars may be joined by lapping with tie wire or by mechanical couplers.",
         {"标题与正文": "Steel cables may be joined by lapping with tie wire or by mechanical couplers."}),
        ("受力钢筋的保护层厚度应符合设计要求。垫块应采用与构件同强度的砂浆制作。",
         "The concrete cover to the main reinforcement shall comply with the design requirements. Spacers shall be made of mortar of the same strength as the member.",
         {"用词不一": "The protective layer to the main reinforcement shall comply with the design requirements. Spacers shall be made of mortar of the same strength as the member."}),
        ("板的上层钢筋应设置马凳，其间距不大于一米。", "Chairs shall be provided for the top reinforcement of slabs, spaced at not more than one metre.",
         {"指代": "Chairs shall be provided for the top reinforcement of slabs, and the slabs shall be spaced at not more than one metre."}),
        ("钢筋绑扎完成后，应由监理工程师进行隐蔽验收。", "After the reinforcement has been fixed, the Engineer shall carry out the inspection of concealed works.", {}),
        ("隐蔽验收合格前，不得浇筑混凝土。", "Concrete shall not be placed before the inspection of concealed works has been passed.",
         {"否定": "Concrete shall be placed before the inspection of concealed works has been passed."}),
        ("钢筋表面的油污和浮锈应在绑扎前清除干净。", "Oil and loose rust on the surface of the reinforcement shall be removed before fixing.", {}),
    ],
    [
        ("第四章 防水工程", "Chapter 4 Waterproofing", {"标题与正文": "Chapter 4 Drainage"}),
        ("屋面防水采用两层改性沥青卷材。", "The roof waterproofing shall consist of two layers of modified bitumen membrane.",
         {"标题与正文": "The roof insulation shall consist of two layers of modified bitumen membrane."}),
        ("基层应平整、干燥，含水率不大于百分之九。", "The substrate shall be even and dry, with a moisture content of not more than nine percent.", {}),
        ("卷材铺贴前应先涂刷基层处理剂。待其干燥后方可铺贴卷材。",
         "A primer shall be applied to the substrate before laying the membrane. The membrane may be laid only after the primer has dried.",
         {"指代": "A primer shall be applied to the substrate before laying the membrane. The membrane may be laid only after the membrane has dried."}),
        ("卷材搭接宽度不应小于 100 mm。", "The lap width of the membrane shall be not less than 100 mm.",
         {"用词不一": "The overlap width of the sheet shall be not less than 100 mm."}),
        ("雨天和五级以上大风天气不得进行防水施工。", "Waterproofing shall not be carried out in rain or in winds of force five or above.",
         {"否定": "Waterproofing shall be carried out in rain or in winds of force five or above."}),
        ("防水层完成后应做蓄水试验，蓄水时间不少于二十四小时。",
         "After the waterproofing layer is completed, a flood test shall be carried out for not less than twenty-four hours.", {}),
        ("试验期间如发现渗漏，承包商应查明原因并修复。修复后应重新试验。",
         "If any leakage is found during the test, the Contractor shall identify the cause and repair it. The test shall be repeated after the repair.", {}),
        ("防水层上不得堆放重物，也不得在其上直接行走推车。", "No heavy objects shall be stacked on the waterproofing layer, and no barrows shall be pushed directly on it.", {}),
    ],
    [
        ("第五章 付款", "Chapter 5 Payment", {"标题与正文": "Chapter 5 Pricing"}),
        ("业主应在签约后十四日内支付合同价的百分之十作为预付款。",
         "The Employer shall pay ten percent of the Contract Price as an advance payment within fourteen days after signing.",
         {"用词不一": "The Owner shall pay ten percent of the Contract Price as an advance payment within fourteen days after signing."}),
        ("预付款从第三期进度款起分期扣回。", "The advance payment shall be recovered in instalments starting from the third interim payment.",
         {"标题与正文": "The deposit shall be recovered in instalments starting from the third interim payment."}),
        ("承包商应于每月二十五日前提交已完工程量报表。", "The Contractor shall submit the statement of work completed before the twenty-fifth day of each month.", {}),
        ("监理工程师应在收到报表后七日内审核并签发付款证书。",
         "The Engineer shall review the statement and issue a payment certificate within seven days after receiving it.", {}),
        ("业主应在付款证书签发后二十八日内付款。逾期付款应按银行同期利率支付利息。",
         "The Employer shall pay within twenty-eight days after the payment certificate is issued. Interest at the bank rate for the same period shall be paid on late payments.",
         {"用词不一": "The Owner shall pay within twenty-eight days after the payment certificate is issued. Interest at the bank rate for the same period shall be paid on late payments."}),
        ("每期付款中应扣留百分之五作为质量保证金。", "Five percent of each payment shall be withheld as retention money.", {}),
        ("质量保证金在缺陷责任期满后退还，但承包商未履行修复义务的除外。",
         "The retention money shall be returned after the expiry of the defects liability period, except where the Contractor has failed to perform its obligation to remedy defects.",
         {"否定": "The retention money shall be returned after the expiry of the defects liability period, including where the Contractor has failed to perform its obligation to remedy defects."}),
        ("业主不得因与本合同无关的争议扣留应付款项。", "The Employer shall not withhold any amount due on account of a dispute unrelated to this Contract.",
         {"否定": "The Employer shall withhold any amount due on account of a dispute unrelated to this Contract."}),
    ],
    [
        ("第六章 变更与索赔", "Chapter 6 Variations and Claims", {"标题与正文": "Chapter 6 Variations and Penalties"}),
        ("监理工程师可在竣工前随时发出变更指令。", "The Engineer may issue a variation instruction at any time before completion.",
         {"标题与正文": "The Engineer may issue a modification order at any time before completion."}),
        ("承包商收到变更指令后应及时执行，不得以价格未定为由拖延。",
         "The Contractor shall carry out a variation instruction promptly on receipt and shall not delay it on the ground that the price has not been agreed.",
         {"否定": "The Contractor shall carry out a variation instruction promptly on receipt and may delay it on the ground that the price has not been agreed."}),
        ("变更的价格按合同中的单价确定；没有适用单价的，由双方协商。",
         "The price of a variation shall be determined using the unit rates in the Contract; where no rate applies, it shall be agreed by the parties.", {}),
        ("承包商认为有权获得延期或额外付款时，应在知道该事件后二十八日内发出索赔通知。",
         "If the Contractor considers itself entitled to an extension of time or additional payment, it shall give notice of the claim within twenty-eight days after becoming aware of the event.",
         {"指代": "If the Contractor considers itself entitled to an extension of time or additional payment, the Engineer shall give notice of the claim within twenty-eight days after becoming aware of the event."}),
        ("逾期未发出通知的，承包商丧失索赔的权利。", "If the notice is not given within that period, the Contractor shall lose its right to claim.",
         {"用词不一": "If the notice is not given within that period, the Builder shall lose its right to claim."}),
        ("索赔通知应附有详细的计算和证明材料。", "The notice of claim shall be accompanied by detailed calculations and supporting documents.", {}),
        ("监理工程师应在收到索赔后四十二日内作出答复。其答复对双方均有约束力，除非一方提出异议。",
         "The Engineer shall respond within forty-two days after receiving the claim. The Engineer's response shall be binding on both parties unless either party objects.",
         {"指代": "The Engineer shall respond within forty-two days after receiving the claim. The Contractor's response shall be binding on both parties unless either party objects."}),
        ("争议未能协商解决的，提交合同约定的仲裁机构仲裁。", "Disputes not settled by negotiation shall be referred to the arbitration institution agreed in the Contract.", {}),
    ],
]

FR_ZH: list[list[tuple[str, str, dict]]] = [
    [
        ("Article 1 – Objet du marché", "第 1 条 合同标的", {"标题与正文": "第 1 条 合同范围"}),
        ("Le présent marché a pour objet la construction d'un bâtiment administratif de trois niveaux.", "本合同的标的是建造一栋三层的行政办公楼。",
         {"标题与正文": "本合同的范围是建造一栋三层的行政办公楼。"}),
        ("L'entrepreneur exécute les travaux conformément aux plans et au cahier des prescriptions techniques.", "承包商按照图纸和技术规范书施工。",
         {"用词不一": "施工方按照图纸和技术规范书施工。"}),
        ("Le maître d'ouvrage met le terrain à la disposition de l'entrepreneur dans un délai de quinze jours.", "业主在十五天内将场地交给承包商使用。", {}),
        ("Celui-ci en assure la garde jusqu'à la réception des travaux.", "承包商负责看管场地，直至工程验收。",
         {"指代": "业主负责看管场地，直至工程验收。"}),
        ("Les travaux ne peuvent commencer qu'après la notification de l'ordre de service.", "只有在接到开工令后才能开工。",
         {"否定": "在接到开工令前就可以开工。"}),
        ("Le délai d'exécution est de dix-huit mois. Il court à compter de la date de l'ordre de service.", "工期为十八个月。工期自开工令之日起计算。",
         {"指代": "工期为十八个月。开工令自工期之日起计算。"}),
        ("L'entrepreneur désigne un conducteur de travaux présent en permanence sur le chantier.", "承包商指派一名常驻工地的施工经理。", {}),
        ("Toute sous-traitance doit être acceptée par le maître d'ouvrage.", "任何分包均须经业主同意。",
         {"用词不一": "任何分包均须经甲方同意。"}),
    ],
    [
        ("Article 2 – Terrassements", "第 2 条 土方工程", {"标题与正文": "第 2 条 基础工程"}),
        ("Les terrassements comprennent les déblais, les remblais et l'évacuation des terres excédentaires.", "土方工程包括挖方、填方和余土外运。",
         {"标题与正文": "土石方作业包括挖方、填方和余土外运。"}),
        ("Avant tout terrassement, l'entrepreneur fait repérer les réseaux existants.", "开挖前，承包商应查明现有地下管线的位置。", {}),
        ("Les fouilles ne doivent pas rester ouvertes plus de huit jours.", "基坑敞开的时间不得超过八天。",
         {"否定": "基坑敞开的时间应超过八天。"}),
        ("Les parois des fouilles de plus de 1,30 m de profondeur sont blindées. Le blindage est déposé au fur et à mesure du remblaiement.",
         "深度超过 1.30 m 的基坑侧壁应设支护。支护随回填逐步拆除。", {}),
        ("Les remblais sont mis en œuvre par couches de 30 cm et compactés.", "填方分层施工，每层 30 cm，并压实。",
         {"用词不一": "回填土分层施工，每层 30 cm，并压实。"}),
        ("Le compactage est contrôlé par des essais de plaque ; ceux-ci sont à la charge de l'entrepreneur.", "压实度用平板载荷试验检测；试验费用由承包商承担。",
         {"指代": "压实度用平板载荷试验检测；压实费用由承包商承担。"}),
        ("Les terres excédentaires sont évacuées vers une décharge agréée.", "余土运至经批准的弃土场。", {}),
        ("Aucun remblai ne peut être exécuté sur un fond de fouille gorgé d'eau.", "坑底积水时不得进行回填。",
         {"否定": "坑底积水时可以进行回填。"}),
    ],
    [
        ("Article 3 – Maçonnerie", "第 3 条 砌体工程", {"标题与正文": "第 3 条 抹灰工程"}),
        ("Les murs de maçonnerie sont réalisés en blocs de béton creux de 20 cm.", "砌体墙采用 20 cm 厚的混凝土空心砌块。",
         {"标题与正文": "砖墙采用 20 cm 厚的混凝土空心砌块。"}),
        ("Les blocs sont posés à joints croisés avec un mortier dosé à 350 kg de ciment par mètre cube.", "砌块错缝砌筑，砂浆每立方米掺水泥 350 kg。", {}),
        ("Les joints ont une épaisseur de 1 cm et sont soigneusement remplis.", "灰缝厚度为 1 cm，并应饱满。", {}),
        ("Un chaînage horizontal est prévu à chaque niveau de plancher. Il est armé de quatre barres de 10 mm.", "每层楼板处设一道水平圈梁。圈梁配四根 10 mm 的钢筋。",
         {"用词不一": "每层楼板处设一道水平圈梁。腰梁配四根 10 mm 的钢筋。"}),
        ("Les maçonneries ne sont pas exécutées par temps de gel.", "冰冻天气不得进行砌筑。",
         {"否定": "冰冻天气应进行砌筑。"}),
        ("Les ouvertures de plus de 1 m de largeur reçoivent un linteau en béton armé.", "宽度超过 1 m 的洞口应设钢筋混凝土过梁。", {}),
        ("Celui-ci repose de 20 cm au moins de chaque côté de l'ouverture.", "过梁两端各伸入洞口两侧至少 20 cm。",
         {"指代": "洞口两端各伸入过梁两侧至少 20 cm。"}),
        ("Les murs fraîchement montés sont protégés de la pluie et du soleil.", "新砌的墙体应防雨防晒。", {}),
    ],
    [
        ("Article 4 – Électricité", "第 4 条 电气工程", {"标题与正文": "第 4 条 给排水工程"}),
        ("Les installations électriques sont conformes à la norme NF C 15-100.", "电气装置应符合 NF C 15-100 标准。",
         {"标题与正文": "给排水装置应符合 NF C 15-100 标准。"}),
        ("Les câbles sont posés sous fourreaux encastrés dans les murs.", "电缆穿管暗敷在墙内。", {}),
        ("Chaque circuit est protégé par un disjoncteur différentiel de 30 mA.", "每个回路均由 30 mA 的漏电断路器保护。",
         {"用词不一": "每个回路均由 30 mA 的漏电开关保护。"}),
        ("Le tableau général est installé dans le local technique du rez-de-chaussée.", "总配电箱安装在一层的设备间内。", {}),
        ("Il est fermé à clé et n'est accessible qu'au personnel habilité.", "总配电箱上锁，只有经授权的人员才能接触。",
         {"否定": "总配电箱上锁，所有人员都可以接触。"}),
        ("L'entrepreneur remet les schémas des circuits avant la réception. Ceux-ci tiennent compte des modifications faites en cours de chantier.",
         "承包商在验收前提交回路图。回路图应反映施工过程中的修改。",
         {"指代": "承包商在验收前提交回路图。验收应反映施工过程中的修改。"}),
        ("La résistance de la prise de terre ne doit pas dépasser 10 ohms.", "接地电阻不得超过 10 欧姆。",
         {"否定": "接地电阻应超过 10 欧姆。"}),
        ("Les essais de continuité et d'isolement sont réalisés en présence du maître d'œuvre.", "导通试验和绝缘试验应在监理在场时进行。", {}),
    ],
    [
        ("Article 5 – Réception des travaux", "第 5 条 工程验收", {"标题与正文": "第 5 条 工程移交"}),
        ("L'entrepreneur avise le maître d'œuvre de l'achèvement des travaux par écrit.", "承包商书面通知监理工程已完工。", {}),
        ("Les opérations préalables à la réception ont lieu dans un délai de vingt jours.", "验收前的检查在二十天内进行。",
         {"标题与正文": "移交前的检查在二十天内进行。"}),
        ("Elles font l'objet d'un procès-verbal signé par les parties présentes.", "检查情况记入由到场各方签字的记录。",
         {"指代": "各方记入由到场检查情况签字的记录。"}),
        ("La réception peut être prononcée avec réserves. L'entrepreneur lève alors les réserves dans le délai fixé.", "可以有保留地宣布验收。承包商随后应在规定期限内消除保留项。",
         {"用词不一": "可以有保留地宣布验收。施工方随后应在规定期限内消除保留项。"}),
        ("La réception n'est pas prononcée si les ouvrages ne sont pas conformes au marché.", "工程不符合合同的，不予验收。",
         {"否定": "工程不符合合同的，也予以验收。"}),
        ("La garantie de parfait achèvement court pendant un an à compter de la réception.", "完工保修期自验收之日起一年。", {}),
        ("Pendant cette période, l'entrepreneur répare tous les désordres signalés par le maître d'ouvrage.", "在此期间，承包商应修复业主报告的所有缺陷。",
         {"指代": "在此期间，业主应修复承包商报告的所有缺陷。"}),
        ("La retenue de garantie est restituée à l'expiration du délai de garantie.", "质保金在保修期满时退还。", {}),
    ],
    [
        ("Article 6 – Pénalités", "第 6 条 违约金", {"标题与正文": "第 6 条 罚款"}),
        ("En cas de retard, l'entrepreneur encourt une pénalité journalière.", "如有延误，承包商须按日支付违约金。",
         {"标题与正文": "如有延误，承包商须按日缴纳罚款。"}),
        ("La pénalité est fixée à un millième du montant du marché par jour calendaire.", "违约金为每日历日合同金额的千分之一。", {}),
        ("Son montant total ne peut excéder dix pour cent du montant du marché.", "违约金总额不得超过合同金额的百分之十。",
         {"否定": "违约金总额可以超过合同金额的百分之十。"}),
        ("Les pénalités sont déduites des acomptes mensuels.", "违约金从每月的进度款中扣除。",
         {"用词不一": "罚金从每月的进度款中扣除。"}),
        ("Le maître d'ouvrage peut accorder une remise de pénalités. Celle-ci fait l'objet d'une décision écrite.", "业主可以减免违约金。减免须有书面决定。",
         {"指代": "业主可以减免违约金。违约金须有书面决定。"}),
        ("Aucune pénalité n'est appliquée pour les retards dus à des intempéries reconnues.", "因经确认的恶劣天气造成的延误不计违约金。",
         {"否定": "因经确认的恶劣天气造成的延误也计违约金。"}),
        ("L'entrepreneur peut contester les pénalités dans un délai de deux mois.", "承包商可在两个月内对违约金提出异议。", {}),
        ("Le litige est porté devant le tribunal administratif compétent.", "争议提交有管辖权的行政法院。", {}),
    ],
]

DOCS = {"zh-en": ("zh", "en", ZH_EN), "fr-zh": ("fr", "zh", FR_ZH)}

_SENTENCE_RE = re.compile(r"(?<=[.。;；!?！？])\s*")


def _sentences(text: str) -> list[str]:
    return [part for part in _SENTENCE_RE.split(text.strip()) if part.strip()]


@dataclass(frozen=True)
class Plant:
    unit_id: str
    kind: str
    correct: str
    wrong: str


def base_units(direction: str) -> list[ReviewUnit]:
    _source_lang, _target, chapters = DOCS[direction]
    units = []
    for c, chapter in enumerate(chapters):
        for i, (source, translation, _mutations) in enumerate(chapter):
            units.append(
                ReviewUnit(
                    id=f"{direction}:{c}:{i}",
                    source=source,
                    translation=translation,
                    block=(direction, c),
                    parent=(direction,),
                    kind=labels.HEADING if i == 0 else labels.PARAGRAPH,
                    place="" if i == 0 else chapter[0][0],
                )
            )
    return units


def _options(direction: str) -> dict[str, list[tuple[str, str]]]:
    """{unit_id: [(类型, 错的译文)]}：写好的四类加程序做的两类。"""
    _s, _t, chapters = DOCS[direction]
    flat = [(c, i, row) for c, chapter in enumerate(chapters) for i, row in enumerate(chapter)]
    out: dict[str, list[tuple[str, str]]] = {}
    for n, (c, i, (_source, translation, mutations)) in enumerate(flat):
        key = f"{direction}:{c}:{i}"
        options = [(kind, wrong) for kind, wrong in mutations.items()]
        parts = _sentences(translation)
        if i > 0 and len(parts) >= 2:
            joiner = "" if direction == "fr-zh" else " "
            options.append(("漏译", joiner.join(parts[:-1])))
        if i > 0 and n + 1 < len(flat) and flat[n + 1][1] > 0:
            following = _sentences(flat[n + 1][2][1])[0]
            joiner = "" if direction == "fr-zh" else " "
            options.append(("多译", translation + joiner + following))
        out[key] = options
    return out


def plant_all(
    direction: str, variants: int, *, rate: float = 0.15, one_block: bool = False
) -> list[tuple[list[ReviewUnit], list[Plant]]]:
    """第 0 到 ``variants - 1`` 遍种错，同一处错在各遍里尽量轮着用。结果只取决于参数。

    ``one_block``：整份文档当成一个很长的章节（六章连成一块），量不同窗口大小时用；
    各章分开时一章九条，四种窗口切出来是一样的。种错的位置不变（仍按原来的章限两处）。"""
    used: dict[tuple, int] = {}
    out = []
    for variant in range(variants):
        units, plants = plant(direction, variant, rate=rate, used=used)
        if one_block:
            units = [ReviewUnit(**{**unit.__dict__, "block": (direction,)}) for unit in units]
        out.append((units, plants))
    return out


def plant(
    direction: str, variant: int, *, rate: float = 0.15, used: dict[tuple, int] | None = None
) -> tuple[list[ReviewUnit], list[Plant]]:
    """第 ``variant`` 遍种错：约 ``rate`` 的条各放一处错，六类轮流，相邻两条不同时放。"""
    used = {} if used is None else used
    units = base_units(direction)
    options = _options(direction)
    rng = random.Random(f"f-group-{direction}-{variant}")
    target = round(rate * len(units))
    chosen: dict[int, tuple[str, str]] = {}
    # 每一类轮流挑一条：先挑这一类的错在前几遍里用得最少的那条（``used``），相邻两条不同时放。
    kinds = list(KINDS)
    rng.shuffle(kinds)
    stuck = 0
    while len(chosen) < target and stuck < len(kinds):
        kind = kinds[len(chosen) % len(kinds)] if stuck == 0 else kinds[(len(chosen) + stuck) % len(kinds)]
        pool = [
            (index, wrong)
            for index, unit in enumerate(units)
            if index not in chosen and index - 1 not in chosen and index + 1 not in chosen
            and sum(1 for other in chosen if units[other].block == unit.block) < 2
            for option_kind, wrong in options.get(unit.id) or []
            if option_kind == kind
        ]
        if not pool:
            stuck += 1
            continue
        stuck = 0
        rng.shuffle(pool)
        index, wrong = min(pool, key=lambda item: used.get((direction, item[0], kind), 0))
        used[(direction, index, kind)] = used.get((direction, index, kind), 0) + 1
        chosen[index] = (kind, wrong)
    plants = []
    out = []
    for index, unit in enumerate(units):
        if index in chosen:
            kind, wrong = chosen[index]
            plants.append(Plant(unit.id, kind, unit.translation, wrong))
            unit = ReviewUnit(**{**unit.__dict__, "translation": wrong})
        out.append(unit)
    return out, plants
