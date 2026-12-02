"""Group C (term consistency) — French source, Chinese target."""

from __future__ import annotations

from tests.quality_bench.spec import Doc, H, P, table, term

TARGETS = ("zh",)


def doc_c1() -> Doc:
    terms = [
        term("fr-c1-t01", "béton de propreté", zh={"垫层": ["垫层"], "素混凝土": ["素混凝土", "素砼"], "找平": ["找平混凝土", "找平层"], "清洁": ["清洁混凝土", "清洁层"]}),
        term("fr-c1-t02", "joint de dilatation", zh={"伸缩缝": ["伸缩缝"], "膨胀缝": ["膨胀缝"], "变形缝": ["变形缝"], "温度缝": ["温度缝"]}),
        term("fr-c1-t03", "regard de visite", zh={"检查井": ["检查井"], "检修井": ["检修井"], "人孔": ["人孔"], "观察井": ["观察井"], "窨井": ["窨井"], "检修孔": ["检修孔"], "探视井": ["探视井"]}),
        term("fr-c1-t04", "enrobage", zh={"保护层": ["保护层"], "包裹": ["包裹"], "覆盖层": ["覆盖层"]}),
        term("fr-c1-t05", "réservation", zh={"预留孔": ["预留孔", "预留洞"], "预留": ["预留"]}),
        term("fr-c1-t06", "coffrage", zh={"模板": ["模板"], "支模": ["支模"]}),
        term("fr-c1-t07", "remblai", zh={"回填": ["回填"], "填方": ["填方"], "填土": ["填土"]}),
        term("fr-c1-t08", "étanchéité", zh={"防水": ["防水"], "密封": ["密封"], "止水": ["止水"], "抗渗": ["抗渗"]}),
    ]
    return Doc(
        id="fr-c1",
        group="C",
        source="fr",
        targets=TARGETS,
        title="CCTP – Bâche de stockage d'eau traitée",
        terms=terms,
        body=[
            H(1, "1. Terrassements et fondations"),
            P("Après réception du fond de fouille, un béton de propreté de 10 cm sera coulé sans délai."),
            P("Le béton de propreté sera dosé à 150 kg de ciment par mètre cube."),
            P("Aucune armature ne sera posée avant durcissement du béton de propreté."),
            P("Le remblai sera exécuté par couches de 30 cm compactées."),
            P("Les matériaux de remblai seront exempts de terre végétale et de débris."),
            H(1, "2. Structure de la bâche"),
            P("Le coffrage des voiles sera en panneaux métalliques."),
            P("Le décoffrage des voiles interviendra au plus tôt 48 heures après le coulage."),
            P("Les tiges de coffrage traversantes sont interdites ; seules les tiges avec cône d'étanchéité sont admises."),
            P("L'enrobage des armatures sera de 5 cm sur les faces en contact avec l'eau."),
            P("L'enrobage sera assuré par des cales en mortier de même classe que le béton."),
            P("Un joint de dilatation sera disposé tous les 25 mètres."),
            P("Le joint de dilatation sera équipé d'une bande d'étanchéité en PVC."),
            P("L'étanchéité intérieure de la bâche sera réalisée par un revêtement minéral."),
            P("Les essais d'étanchéité seront réalisés avant tout remblai contre les voiles."),
            H(1, "3. Réservations et équipements"),
            P("Chaque réservation sera repérée sur les plans d'exécution."),
            P("Toute réservation oubliée sera réalisée par carottage, aux frais de l'Entreprise."),
            P("Deux regards de visite de 80 × 80 cm seront prévus en toiture."),
            P("Chaque regard de visite sera muni d'un capot verrouillable en inox."),
            P("Le coffrage des réservations sera fixé de manière à éviter tout déplacement."),
            table(
                [
                    ["Ouvrage", "Exigence", "Contrôle"],
                    ["Joint de dilatation", "Largeur 2 cm", "Mesure"],
                    ["Regard de visite", "Capot étanche", "Visuel"],
                    ["Enrobage", "5 cm minimum", "Pachomètre"],
                ]
            ),
        ],
    )


def doc_c2() -> Doc:
    terms = [
        term("fr-c2-t01", "maître d'ouvrage", zh={"业主": ["业主"], "发包人": ["发包人", "发包方"], "建设单位": ["建设单位", "建设方"], "甲方": ["甲方"], "项目法人": ["项目法人"], "委托人": ["委托人"]}),
        term("fr-c2-t02", "titulaire", zh={"承包人": ["承包人"], "承包商": ["承包商"], "承包方": ["承包方"], "中标人": ["中标人", "中标方"], "乙方": ["乙方"], "持有人": ["持有人"]}),
        term("fr-c2-t03", "maître d'œuvre", zh={"监理": ["监理"], "工程师": ["工程师"], "设计方": ["设计方", "设计单位"], "项目管理": ["项目管理"], "总包": ["总承包"]}),
        term("fr-c2-t04", "retenue de garantie", zh={"保留金": ["保留金"], "质保金": ["质保金", "质量保证金"], "保证金": ["保证金"], "扣留": ["扣留"]}),
        term("fr-c2-t05", "ordre de service", zh={"指令": ["指令"], "通知": ["通知"], "命令": ["命令"], "服务令": ["服务令"], "工作令": ["工作令"], "开工令": ["开工令"]}),
        term("fr-c2-t06", "pénalités de retard", zh={"违约金": ["违约金"], "罚款": ["罚款", "罚金"], "滞纳金": ["滞纳金"]}),
        term("fr-c2-t07", "délai d'exécution", zh={"工期": ["工期"], "期限": ["施工期限", "执行期限", "履行期限", "实施期限"], "时间": ["施工时间", "执行时间"]}),
        term("fr-c2-t08", "réception", zh={"验收": ["验收"], "接收": ["接收"], "交付": ["交付"]}),
    ]
    return Doc(
        id="fr-c2",
        group="C",
        source="fr",
        targets=TARGETS,
        title="CCAP – Marché de travaux de réseaux",
        terms=terms,
        body=[
            H(1, "Article 1 – Intervenants"),
            P("Le maître d'ouvrage est la Régie intercommunale des eaux."),
            P("Le maître d'œuvre est désigné par le maître d'ouvrage et le représente sur le chantier."),
            P("Le titulaire exécute les travaux conformément aux instructions du maître d'œuvre."),
            H(1, "Article 2 – Délais"),
            P("Le délai d'exécution est de huit mois à compter de l'ordre de service de démarrage."),
            P("Le délai d'exécution peut être prolongé par ordre de service en cas d'intempéries."),
            P("Tout ordre de service est notifié au titulaire par écrit."),
            P("Le titulaire qui conteste un ordre de service le fait connaître dans un délai de quinze jours."),
            H(1, "Article 3 – Pénalités et garanties"),
            P("En cas de dépassement du délai d'exécution, des pénalités de retard sont appliquées."),
            P("Les pénalités de retard sont fixées à 1/3000 du montant du marché par jour calendaire."),
            P("Une retenue de garantie de 5 % est prélevée sur chaque acompte."),
            P("La retenue de garantie est restituée un mois après l'expiration du délai de garantie."),
            P("Le titulaire peut substituer à la retenue de garantie une garantie à première demande."),
            H(1, "Article 4 – Réception"),
            P("Le titulaire avise le maître d'œuvre de la date d'achèvement des travaux."),
            P("Le maître d'œuvre organise les opérations préalables à la réception."),
            P("La réception est prononcée par le maître d'ouvrage sur proposition du maître d'œuvre."),
            P("La date d'effet de la réception fait courir le délai de garantie."),
            table(
                [
                    ["Étape", "Responsable", "Délai"],
                    ["Avis d'achèvement", "Titulaire", "Fin des travaux"],
                    ["Opérations préalables à la réception", "Maître d'œuvre", "20 jours"],
                    ["Décision de réception", "Maître d'ouvrage", "45 jours"],
                ]
            ),
        ],
    )
