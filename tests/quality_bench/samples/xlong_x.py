"""Group L, extra long — one ~370-paragraph specification (Q3, 2026-12-03).

``zh-l1`` is seven pages.  Q3 (design §11: fix recurring terms in several
rounds, one per 30 000 folded characters) only changes anything on longer
files, so this sample is a 24-chapter waste-water plant and sewer
specification (≈ 11 600 folded characters, ≈ 210 recurring-term candidates,
more than one round's 150).  22 terms come back in chapters far apart (the
manhole of chapter 19 is the jacking shaft of chapter 20 and the confined
space of chapter 23), so a rendering that drifts between batches shows up.

Not part of a default run (``--docs xlong`` or ``zh-x1``): it is several
times the size of every other sample.  Units holding a term go to the blind
comparison too (``blind_terms``), so a term fixed wrongly but consistently
still costs points.  The text is in ``data/zh_x1_part*.txt``: ``# `` and
``## `` start headings, every other line is one paragraph.
"""

from __future__ import annotations

from pathlib import Path

from tests.quality_bench.samples import zh_c
from tests.quality_bench.spec import Doc, H, P, term

TARGETS = ("en", "fr")
DATA = Path(__file__).with_name("data")


def _body() -> list[H | P]:
    body: list[H | P] = []
    for path in sorted(DATA.glob("zh_x1_part*.txt")):
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("## "):
                body.append(H(2, line[3:]))
            elif line.startswith("# "):
                body.append(H(1, line[2:]))
            else:
                body.append(P(line))
    return body


def _reused():
    """Four terms of zh-c1 (their variant lists are calibrated), under new ids."""
    known = {t.source: t for t in zh_c.doc_c1().terms}
    picked = ["伸缩缝", "预埋件", "回填土", "施工缝"]
    extra = {"预埋件": {"fr": {"prescellees": ["piece* pre-scellee*", "piece* prescellee*"]}}}
    out = []
    for i, src in enumerate(picked, 1):
        variants = {k: {lab: list(a) for lab, a in v.items()} for k, v in known[src].variants.items()}
        for target, labels in extra.get(src, {}).items():
            variants[target].update(labels)
        out.append(term(f"zh-x1-c{i:02d}", src, **variants))
    return out


def _terms():
    return [
        term("zh-x1-t01", "冠梁",
             en={"capping": ["capping beam*", "cap beam*"], "crown": ["crown beam*"], "top": ["top beam*", "head beam*"], "coping": ["coping beam*"], "ring": ["ring beam*"]},
             fr={"couronnement": ["poutre* de couronnement", "longrine* de couronnement", "poutre* couronnement"], "tete": ["poutre* de tete", "longrine* de tete"], "chainage": ["chainage*", "poutre* de chainage"], "lierne": ["lierne*"]}),
        term("zh-x1-t02", "内支撑",
             en={"strut": ["strut*"], "brace": ["brac*"], "support": ["internal support*", "inner support*"], "shoring": ["shoring"], "prop": ["prop", "props", "propping"]},
             fr={"buton": ["buton*"], "etai": ["etai*", "etresillon*"], "soutenement": ["soutenement*"], "appui": ["appui* interne*"]}),
        term("zh-x1-t03", "护筒",
             en={"casing": ["casing*"], "sleeve": ["sleeve*"], "guide": ["guide tube*", "guide pipe*"], "liner": ["liner*"]},
             fr={"tube": ["tube* de travail", "tube* guide*", "tube* de protection", "tube* protecteur*"], "tubage": ["tubage*"], "chemise": ["chemise*", "chemisage*"], "virole": ["virole*"], "fourreau": ["fourreau*"]}),
        term("zh-x1-t04", "保护层厚度",
             en={"cover": ["cover"], "protective": ["protective layer*", "protection layer*", "protective cover*"]},
             fr={"enrobage": ["enrobage*"], "couche": ["couche* de protection", "couche* protectrice*"], "recouvrement": ["recouvrement*"]}),
        term("zh-x1-t05", "止水带",
             en={"waterstop": ["waterstop*", "water stop*", "water-stop*"], "waterbar": ["water bar*", "waterbar*", "water-bar*"], "strip": ["sealing strip*", "sealing band*", "water seal*"]},
             fr={"waterstop": ["waterstop*", "water-stop*"], "bande": ["bande* d'arret", "bande* d'etancheite", "bande* waterstop*"], "joint": ["joint* d'etancheite", "joint* hydrogonflant*", "joint* d'arret"], "lame": ["lame* d'etancheite", "lame* d'arret"]}),
        term("zh-x1-t06", "膨润土防水毯",
             en={"blanket": ["bentonite blanket*", "bentonite waterproof* blanket*", "bentonite waterproofing blanket*"], "mat": ["bentonite mat*", "bentonite waterproof* mat*"], "gcl": ["gcl*", "geosynthetic clay liner*"], "membrane": ["bentonite membrane*", "bentonite waterproof* membrane*"], "sheet": ["bentonite sheet*"]},
             fr={"natte": ["natte* bentonitique*", "natte* de bentonite", "natte* d'etancheite bentonitique*"], "geosynthetique": ["geosynthetique* bentonitique*", "gsb", "geocomposite* bentonitique*"], "couverture": ["couverture* bentonitique*", "couverture* de bentonite"], "membrane": ["membrane* bentonitique*", "membrane* de bentonite"], "tapis": ["tapis bentonitique*", "tapis de bentonite"], "feutre": ["feutre* bentonitique*"]}),
        term("zh-x1-t07", "检查井",
             en={"manhole": ["manhole*"], "inspection well": ["inspection well*"], "inspection chamber": ["inspection chamber*"], "inspection shaft": ["inspection shaft*"], "inspection pit": ["inspection pit*"]},
             fr={"regard": ["regard*"], "chambre": ["chambre* de visite", "chambre* d'inspection"], "puits": ["puits de visite", "puits d'inspection"]}),
        term("zh-x1-t08", "闭水试验",
             en={"closed": ["closed water test*", "closed-water test*", "closed water testing"], "closure": ["water closure test*", "water-closure test*", "water closing test*", "water-closing test*"], "tightness": ["water tightness test*", "watertightness test*", "water-tightness test*", "tightness test*"], "leakage": ["leakage test*", "leak test*", "leak-tightness test*"], "exfiltration": ["exfiltration test*"], "water test": ["water test*"], "hydrostatic": ["hydrostatic test*"]},
             fr={"etancheite": ["essai* d'etancheite", "epreuve* d'etancheite", "test* d'etancheite", "controle* d'etancheite"], "eau": ["essai* a l'eau", "epreuve* a l'eau", "essai* en eau", "essai* hydraulique*", "epreuve* hydraulique*"], "exfiltration": ["essai* d'exfiltration"], "fermeture": ["essai* de fermeture"]}),
        term("zh-x1-t09", "满水试验",
             en={"filling": ["water filling test*", "water-filling test*", "filling test*", "water fill test*", "fill test*"], "full": ["full water test*", "full-water test*", "full of water test*"], "tightness": ["water tightness test*", "watertightness test*", "water-tightness test*", "tightness test*"], "leakage": ["leakage test*", "leak test*"], "hydrostatic": ["hydrostatic test*"], "retention": ["water retention test*", "water-retention test*"], "water test": ["water test*"]},
             fr={"mise en eau": ["essai* de mise en eau", "epreuve* de mise en eau"], "remplissage": ["essai* de remplissage", "epreuve* de remplissage"], "etancheite": ["essai* d'etancheite", "epreuve* d'etancheite", "test* d'etancheite"], "eau": ["essai* a l'eau", "epreuve* a l'eau", "essai* en eau", "essai* hydraulique*", "epreuve* hydraulique*"], "plein": ["essai* a plein*", "essai* en charge"]}),
        term("zh-x1-t10", "工作井",
             en={"working": ["working shaft*", "working pit*", "work shaft*", "work pit*", "working well*"], "jacking": ["jacking shaft*", "jacking and receiving shaft*", "jacking pit*", "thrust pit*", "thrust shaft*"], "launch": ["launch shaft*", "launching shaft*", "launch pit*", "launching pit*", "entry shaft*", "starting shaft*", "start shaft*", "drive shaft*", "driving shaft*"]},
             fr={"travail": ["puits de travail", "puits d'intervention"], "poussee": ["puits de poussee", "chambre* de poussee", "fosse* de poussee", "puits de foncage"], "depart": ["puits de depart", "puits d'entree", "puits de lancement", "puits d'attaque"]}),
        term("zh-x1-t11", "接收井",
             en={"receiving": ["receiving shaft*", "receiving pit*", "receiving well*", "receiver shaft*"], "reception": ["reception shaft*", "reception pit*"], "exit": ["exit shaft*", "exit pit*"], "arrival": ["arrival shaft*", "arrival pit*"], "retrieval": ["retrieval shaft*", "recovery shaft*"]},
             fr={"reception": ["puits de reception", "chambre* de reception", "et de reception"], "arrivee": ["puits d'arrivee"], "sortie": ["puits de sortie"], "recuperation": ["puits de recuperation"]}),
        term("zh-x1-t12", "鼓风机",
             en={"blower": ["blower*"], "fan": ["fan", "fans"], "compressor": ["compressor*"]},
             fr={"surpresseur": ["surpresseur*"], "soufflante": ["soufflante*"], "ventilateur": ["ventilateur*"], "compresseur": ["compresseur*"]}),
        term("zh-x1-t13", "潜水搅拌器",
             en={"mixer": ["mixer*"], "agitator": ["agitator*"], "stirrer": ["stirrer*"], "propeller": ["propeller*"]},
             fr={"agitateur": ["agitateur*"], "melangeur": ["melangeur*"], "mixeur": ["mixeur*"], "brasseur": ["brasseur*"]}),
        term("zh-x1-t14", "电缆桥架",
             en={"tray": ["cable tray*", "tray", "trays"], "ladder": ["cable ladder*"], "bridge": ["cable bridge*", "bridge"], "trunking": ["cable trunking*", "trunking"], "rack": ["cable rack*"]},
             fr={"chemin": ["chemin* de cable*"], "goulotte": ["goulotte*"], "dalle": ["dalle* de cable*", "dalle* a cable*", "dalle* porte-cable*"], "echelle": ["echelle* a cable*", "echelle* de cable*", "echelle* porte-cable*"], "tablette": ["tablette*"]}),
        term("zh-x1-t15", "接地极",
             en={"electrode": ["electrode*"], "rod": ["ground rod*", "earth rod*", "grounding rod*", "earthing rod*"], "pole": ["grounding pole*", "earthing pole*", "earth pole*", "ground pole*"], "stake": ["ground stake*", "earth stake*", "grounding stake*"]},
             fr={"electrode": ["electrode*"], "piquet": ["piquet*"], "prise": ["prise* de terre"]}),
        term("zh-x1-t16", "沉井",
             en={"caisson": ["caisson*"], "well": ["sunk well*", "sinking well*", "open well*", "sunken well*"]},
             fr={"caisson": ["caisson*"], "puits": ["puits have*", "puits fonce*", "puits descendu*", "puits immerge*"], "foncage": ["foncage du puits", "foncage de puits", "foncage des puits"]}),
        term("zh-x1-t17", "刮泥机",
             en={"scraper": ["scraper*"], "collector": ["sludge collector*", "mud collector*"], "rake": ["sludge rake*", "rake", "rakes"]},
             fr={"racleur": ["racleur*", "raclage"], "pont": ["pont* roulant*"], "ecremeur": ["ecremeur*"]}),
    ]


def doc_x1() -> Doc:
    return Doc(
        id="zh-x1",
        group="L",
        source="zh",
        targets=TARGETS,
        title="东郊污水处理厂二期扩建及配套管网工程施工技术规格书",
        body=[H(1, "东郊污水处理厂二期扩建及配套管网工程施工技术规格书"), *_body()],
        terms=[*_terms(), *_reused()],
        blind_terms=True,
    )
