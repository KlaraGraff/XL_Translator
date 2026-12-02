"""Group E (blind comparison) — running text, judged pair by pair.

Design 1.1 suggested public bilingual text (e.g. UN parallel corpus).  We wrote
our own instead: no licence question, and no chance the models have seen the
exact text.  These paragraphs carry no checkpoints; every one of them goes to
the blind comparison.  Several sentences run over two paragraphs on purpose
(design 1.1, 「一句话被拆成两段」): only a judge reading both can score those.
"""

from __future__ import annotations

from tests.quality_bench.spec import Doc, H, P


def doc_zh() -> Doc:
    texts = [
        H(1, "运行维护手册 第 5 章 加药系统"),
        P("本系统向原水投加聚合氯化铝，用于混凝沉淀。药剂以 10% 浓度的溶液投加，投加点设在配水井进水口。"),
        P("投加量根据原水浊度自动调节：浊度低于 20 NTU 时按 15 mg/L 投加，高于 100 NTU 时由值班人员根据烧杯试验结果确定。"),
        P("溶药池共两格，交替使用。一格配药时，另一格向计量泵供液，"),
        P("因此任何时候都不得同时排空两格。"),
        P("计量泵为隔膜泵，冲程和频率均可调节。调节冲程前应先停泵，频率可在运行中调整。"),
        P("如果出水管压力表读数突然升高，通常说明下游管道堵塞或背压阀卡死，应立即停泵检查，不得通过加大冲程强行投加。"),
        P("药剂具有腐蚀性。操作人员应佩戴护目镜和耐酸手套；溅到皮肤上时，用大量清水冲洗至少 15 分钟。"),
        H(1, "第 6 章 交接班"),
        P("值班人员交班前应完成以下记录：各池液位、加药量、计量泵运行时间以及当班发生的异常情况和处理结果。"),
        P("接班人员核对记录与现场一致后签字。对记录有疑问的，应当面问清，"),
        P("不得在交班人员离开后再补签。"),
        P("连续两个班次出现同一报警的，班长应上报生产技术部，由其决定是否安排检修。"),
        H(1, "第 7 章 冬季运行"),
        P("气温低于 0 ℃ 时，室外加药管道应开启电伴热，并每两小时巡检一次伴热电流。"),
        P("停用的管道和仪表应放空，阀门保持半开，防止冻裂。"),
        P("恢复运行时，先检查伴热和保温是否完好，再缓慢充水排气，确认无渗漏后方可投入使用。"),
        P("本章未列明的事项，按厂部发布的季节性运行规定执行；规定与本手册不一致的，以较严格者为准。"),
    ]
    return Doc(id="zh-e", group="E", source="zh", targets=("en", "fr"), title="运行维护手册（节选）", body=texts, blind_all=True)


def doc_fr() -> Doc:
    texts = [
        H(1, "Notice d'exploitation – Chapitre 5 : Désinfection"),
        P("L'eau filtrée est désinfectée au chlore gazeux, injecté en amont de la bâche de contact. Le temps de contact minimal est de trente minutes au débit de pointe."),
        P("La consigne de chlore résiduel en sortie d'usine est fixée à 0,3 mg/L. Elle peut être relevée temporairement à la demande de l'autorité sanitaire."),
        P("Le local chlore est maintenu en légère dépression ; toute intervention à l'intérieur se fait à deux, dont l'un reste à l'extérieur"),
        P("et garde un contact visuel permanent avec l'intervenant."),
        P("En cas d'alarme de fuite, la ventilation d'extraction démarre automatiquement et la tour de neutralisation est mise en service. Personne ne doit pénétrer dans le local avant que la concentration ne soit redescendue sous le seuil."),
        P("Les bouteilles vides sont étiquetées « VIDE », bouchonnées et stockées à l'écart des bouteilles pleines, chaînes en place."),
        H(1, "Chapitre 6 : Consignation"),
        P("Avant toute intervention sur un équipement électrique, celui-ci doit être consigné : séparation, condamnation, identification, vérification d'absence de tension et, le cas échéant, mise à la terre."),
        P("La consignation est réalisée par une personne habilitée. Le cadenas personnel de chaque intervenant est posé sur l'organe de séparation,"),
        P("et seul son propriétaire peut le retirer."),
        P("Une intervention interrompue d'une équipe à l'autre impose une nouvelle vérification d'absence de tension par l'équipe montante."),
        H(1, "Chapitre 7 : Astreinte"),
        P("L'agent d'astreinte doit pouvoir être sur site dans un délai d'une heure. Il dispose d'un véhicule de service et d'un téléphone dédié."),
        P("Toute alarme reçue hors des heures ouvrées est acquittée à distance dans les dix minutes ; à défaut, le superviseur rappelle l'agent puis, sans réponse, son suppléant."),
        P("Les interventions d'astreinte sont consignées dans le cahier d'exploitation avec l'heure d'appel, l'heure d'arrivée et la nature du défaut."),
        P("Les dispositions du présent chapitre ne dérogent pas au règlement intérieur, qui prévaut en cas de contradiction."),
    ]
    return Doc(id="fr-e", group="E", source="fr", targets=("zh",), title="Notice d'exploitation (extrait)", body=texts, blind_all=True)
