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


def _body(prefix: str = "zh_x1") -> list[H | P]:
    body: list[H | P] = []
    for path in sorted(DATA.glob(f"{prefix}_part*.txt")):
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


# ── zh-x2: past the real round size ─────────────────────────────────────────


def _x2_terms():
    """Terms of zh-x2.  The ones that only make the second or third round of term
    fixing (their candidates rank 151–450) are the ones Q3 can change; 止水带,
    膨润土防水毯, 接地极 and 闭水试验 rank further down and act as controls."""
    x1 = {t.source: t for t in _terms() + _reused()}
    reused = ["预埋件", "回填土", "施工缝", "保护层厚度", "电缆桥架", "检查井", "止水带", "膨润土防水毯", "接地极", "闭水试验"]
    extra = {
        "膨润土防水毯": {"fr": {"nappe": ["nappe* d'etancheite bentonitique*", "nappe* bentonitique*"]}},
        "闭水试验": {"en": {"infiltration": ["infiltration test*"]}},
    }
    out = []
    for i, src in enumerate(reused, 1):
        variants = {k: {lab: list(a) for lab, a in v.items()} for k, v in x1[src].variants.items()}
        for target, labels in extra.get(src, {}).items():
            variants[target].update(labels)
        out.append(term(f"zh-x2-r{i:02d}", src, **variants))
    out += [
        term("zh-x2-t01", "钢支撑",
             en={"strut": ["strut*"], "support": ["steel support*"], "brace": ["brac*"], "prop": ["steel prop*", "prop", "props"]},
             fr={"buton": ["buton*"], "etai": ["etai*", "etresillon*"], "appui": ["appui* metallique*", "support* metallique*", "support* en acier"], "soutenement": ["soutenement*"]}),
        term("zh-x2-t02", "变形缝",
             en={"deformation": ["deformation joint*"], "movement": ["movement joint*"], "expansion": ["expansion joint*"], "settlement": ["settlement joint*"], "structural": ["structural joint*"]},
             fr={"dilatation": ["joint* de dilatation"], "deformation": ["joint* de deformation"], "rupture": ["joint* de rupture"], "mouvement": ["joint* de mouvement"], "tassement": ["joint* de tassement"], "structurel": ["joint* structurel*"]}),
        term("zh-x2-t03", "吊装口",
             en={"hoisting": ["hoisting opening*", "hoisting hatch*", "hoisting port*", "hoist opening*", "hoist hatch*", "hoisting hole*"], "lifting": ["lifting opening*", "lifting hatch*", "lifting port*", "lifting hole*"], "installation": ["installation opening*", "installation hatch*"], "access": ["access opening*", "lifting access*", "openings for lifting access"], "equipment": ["equipment hatch*", "material hatch*", "equipment opening*", "material opening*", "loading hatch*"]},
             fr={"levage": ["acces de levage", "tremie* de levage", "ouverture* de levage", "trappe* de levage", "orifice* de levage", "tremie* de hissage"], "manutention": ["tremie* de manutention", "ouverture* de manutention", "trappe* de manutention"], "montage": ["tremie* d'installation", "ouverture* d'installation", "tremie* de montage", "ouverture* de montage", "trappe* de montage"], "materiel": ["tremie* de materiel", "trappe* de materiel", "tremie* d'equipement*", "trappe* d'equipement*"]}),
        term("zh-x2-t04", "逃生口",
             en={"hatch": ["escape hatch*"], "opening": ["escape opening*", "escape-opening*", "escape port*", "escape outlet*", "escape hole*"], "shaft": ["escape shaft*"], "exit": ["escape exit*", "emergency exit*", "evacuation exit*"]},
             fr={"issue": ["issue* de secours", "issue* d'evacuation"], "sortie": ["sortie* de secours", "sortie* d'evacuation", "sortie* de fuite"], "trappe": ["trappe* d'evacuation", "trappe* de secours", "trappe* d'echappement"], "ouverture": ["ouverture* d'evacuation", "orifice* d'evacuation", "ouverture* de secours"], "acces": ["acces de secours"]}),
        term("zh-x2-t05", "管线分支口",
             en={"opening": ["branch opening*", "pipeline branch opening*", "utility branch opening*", "line branch opening*"], "outlet": ["branch outlet*", "pipeline branch outlet*", "utility branch outlet*"], "port": ["branch port*", "branch-off port*"], "exit": ["branch exit*", "branch-out*", "branching exit*"], "connection": ["branch connection*", "branch point*"]},
             fr={"ouverture": ["ouverture* de branchement", "ouverture* de derivation", "orifice* de branchement", "orifice* de derivation"], "sortie": ["sortie* de branchement", "sortie* de derivation", "sortie* de reseaux", "sortie* des reseaux"], "point": ["point* de branchement", "point* de derivation"], "piquage": ["piquage*"], "branchement": ["branchement* de canalisation*", "branchement* de reseau*", "branchement* des reseaux", "embranchement*"]}),
        term("zh-x2-t06", "化学锚栓",
             en={"chemical": ["chemical anchor*"], "adhesive": ["adhesive anchor*"], "bonded": ["bonded anchor*"], "resin": ["resin anchor*"]},
             fr={"cheville": ["cheville* chimique*", "cheville* a scellement chimique"], "ancrage": ["ancrage* chimique*", "boulon* d'ancrage chimique*", "tige* d'ancrage chimique*"], "scellement": ["scellement* chimique*"], "goujon": ["goujon* chimique*"]}),
        term("zh-x2-t07", "防火封堵",
             en={"firestop": ["fire stopping", "firestop*", "fire-stop*", "fire stop*"], "seal": ["fire seal*", "fire sealing", "fireproof seal*", "fire-resistant seal*", "fire-rated seal*", "fire-resistant sealing"], "block": ["fire blocking", "fireproof plugging", "fire plugging", "fire-proof plugging"]},
             fr={"calfeutrement": ["calfeutrement*"], "obturation": ["obturation*", "obturateur*"], "colmatage": ["colmatage*"], "bouchage": ["bouchage*", "bouchon* coupe-feu"]}),
        term("zh-x2-t08", "路缘石",
             en={"curb": ["curb*"], "kerb": ["kerb*"]},
             fr={"bordure": ["bordure*"], "caniveau": ["caniveau*"]}),
        term("zh-x2-t09", "伸缩装置",
             en={"joint": ["expansion joint*", "expansion-joint*", "deck joint*", "bridge joint*"], "device": ["expansion device*", "expansion and contraction device*", "expansion joint device*"], "movement": ["movement joint*"]},
             fr={"dilatation": ["joint* de dilatation"], "chaussee": ["joint* de chaussee"], "dispositif": ["dispositif* de dilatation", "dispositif* d'expansion"], "tablier": ["joint* de tablier", "joint* de pont"], "appareil": ["appareil* de dilatation"]}),
        term("zh-x2-t10", "防撞护栏",
             en={"crash": ["crash barrier*", "crash-barrier*"], "anticollision": ["anti-collision guardrail*", "anti-collision barrier*", "anti-collision railing*", "anticollision*", "collision barrier*", "collision-proof*"], "guardrail": ["guardrail*", "guard rail*"], "safety": ["safety barrier*"], "traffic": ["traffic barrier*"], "parapet": ["parapet*"], "impact": ["impact barrier*"], "restraint": ["restraint barrier*", "vehicle restraint*"]},
             fr={"glissiere": ["glissiere*"], "barriere": ["barriere* de securite", "barriere* anti-collision*", "barriere* anticollision*"], "garde-corps": ["garde-corps"], "retenue": ["dispositif* de retenue"], "parapet": ["parapet*"], "muret": ["muret*"]}),
        term("zh-x2-t11", "缺陷责任期",
             en={"liability": ["defects liability period*", "defect liability period*"], "notification": ["defects notification period*", "defect notification period*"], "warranty": ["warranty period*"], "responsibility": ["defect responsibility period*", "defects responsibility period*"], "guarantee": ["guarantee period*"]},
             fr={"garantie": ["periode* de garantie", "delai* de garantie"], "responsabilite": ["periode* de responsabilite*", "delai* de responsabilite*"], "notification": ["periode* de notification*", "delai* de notification*"], "parfait": ["parfait achevement"]}),
        term("zh-x2-t12", "水泥稳定碎石",
             en={"crushed": ["cement-stabilized crushed*", "cement stabilized crushed*", "cement-stabilised crushed*", "cement stabilised crushed*"], "macadam": ["cement-stabilized macadam*", "cement stabilized macadam*"], "aggregate": ["cement-stabilized aggregate*", "cement stabilized aggregate*", "cement-stabilised aggregate*"], "gravel": ["cement-stabilized gravel*", "cement stabilized gravel*"], "treated": ["cement-treated*", "cement treated*"]},
             fr={"grave-ciment": ["grave-ciment", "grave ciment", "graves-ciment", "graves ciment"], "traitee": ["grave* traitee* au ciment", "grave* concassee* traitee* au ciment", "granulat* traite* au ciment"], "stabilisee": ["grave* stabilisee* au ciment", "concasse* stabilise* au ciment", "pierre* concassee* stabilisee*", "granulat* stabilise* au ciment", "gravier* stabilise*", "pierres concassees stabilisees"]}),
        term("zh-x2-t13", "弃土场",
             en={"spoil": ["spoil-area*", "spoil-site*", "spoil-disposal*", "spoil area*", "spoil site*", "spoil disposal*", "spoil yard*", "spoil dump*", "spoil ground*", "spoil tip*"], "disposal": ["disposal site*", "disposal area*", "disposal yard*", "soil disposal*"], "dump": ["dump site*", "dumping site*", "dumping ground*", "dump yard*", "dumping area*"], "landfill": ["landfill*"]},
             fr={"depot": ["zone* de depot", "site* de depot", "aire* de depot", "lieu* de depot", "depot* de deblais", "zone* de mise en depot", "site* de mise en depot"], "decharge": ["decharge*"], "stockage": ["stockage des deblais", "zone* de stockage", "site* de stockage"]}),
        term("zh-x2-t14", "感温光纤",
             en={"sensing": ["temperature-sensing*", "temperature sensing*"], "heat": ["linear heat*", "heat-sensing*", "heat sensing*", "heat detection*", "heat-detecting*"], "dts": ["dts"], "fiber-temperature": ["fiber-optic temperature*", "fiber optic temperature*", "optical fiber temperature*", "optical fibre temperature*", "fibre optic temperature*", "fibre-optic temperature*"], "thermal": ["thermal-sensing*", "thermal sensing*"]},
             fr={"thermosensible": ["fibre* optique* thermosensible*", "fibre* thermosensible*", "cable* thermosensible*"], "detection": ["fibre* optique* detectrice*", "fibre* optique* de detection*", "fibre* de detection*", "detection lineaire*", "cable* de detection*"], "mesure": ["fibre* optique* de mesure*", "fibre* de mesure*"], "sensible": ["fibre* optique* sensible*", "fibre* sensible*"]}),
        term("zh-x2-t15", "集水坑",
             en={"sump": ["sump*"], "collecting": ["collecting pit*", "collection pit*", "water collection pit*", "water-collecting pit*", "water collecting pit*"], "catch": ["catch pit*"]},
             fr={"puisard": ["puisard*"], "fosse": ["fosse* de collecte", "fosse* de recuperation", "fosse* de captage", "fosse* de pompage"], "bac": ["bac* de collecte", "cuvette* de collecte", "cuvette*"]}),
        term("zh-x2-t16", "防火门",
             en={"fire door": ["fire door*", "fire-door*"], "resistant": ["fire-resistant door*", "fire resistant door*"], "proof": ["fireproof door*", "fire-proof door*"], "rated": ["fire-rated door*", "fire rated door*"]},
             fr={"coupe-feu": ["porte* coupe-feu", "portes coupe-feu"], "resistante": ["porte* resistante* au feu"], "pare": ["porte* pare-flamme*"], "ignifuge": ["porte* ignifuge*"]}),
    ]
    return out


def doc_x2() -> Doc:
    return Doc(
        id="zh-x2",
        group="L",
        source="zh",
        targets=TARGETS,
        title="某新区综合管廊、市政道路及桥梁工程施工技术规格书",
        body=[H(1, "某新区综合管廊、市政道路及桥梁工程施工技术规格书"), *_body("zh_x2")],
        terms=_x2_terms(),
        blind_terms=True,
    )
