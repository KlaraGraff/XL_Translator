"""Group C (term consistency) — English source, Chinese target (尺子加固 2026-12-03).

Same rules as ``zh_c``: each term recurs in different sentences, headings and a
table; a term counts as consistent when every occurrence got one rendering.
"""

from __future__ import annotations

from tests.quality_bench.spec import Doc, H, P, table, term

TARGETS = ("zh",)


def doc_c1() -> Doc:
    terms = [
        term("en-c1-t01", "blinding",
             zh={"垫层": ["垫层"], "找平层": ["找平层"], "素混凝土": ["素混凝土", "素砼"], "封底": ["封底"]}),
        term("en-c1-t02", "waterstop",
             zh={"止水带": ["止水带"], "止水条": ["止水条"], "止水片": ["止水片", "止水板", "止水钢板"], "止水": ["止水"]}),
        term("en-c1-t03", "construction joint",
             zh={"施工缝": ["施工缝"], "工作缝": ["工作缝"], "施工接缝": ["施工接缝"]}),
        term("en-c1-t04", "anchor bolt",
             zh={"地脚螺栓": ["地脚螺栓"], "锚栓": ["锚栓", "锚固螺栓"], "预埋螺栓": ["预埋螺栓"]}),
        term("en-c1-t05", "access hatch",
             zh={"检修孔": ["检修孔"], "检修口": ["检修口"], "人孔": ["人孔"], "检修盖": ["检修盖", "检修舱口", "检修门"], "入孔": ["入孔", "进人孔"], "检查口": ["检查口", "检查孔"], "舱口": ["舱口"]}),
        term("en-c1-t06", "air valve",
             zh={"排气阀": ["排气阀"], "空气阀": ["空气阀"], "进排气阀": ["进排气阀", "吸排气阀"], "通气阀": ["通气阀"]}),
        term("en-c1-t07", "washout",
             zh={"泄水": ["泄水"], "排泥": ["排泥"], "冲洗": ["冲洗"], "放空": ["放空"], "排空": ["排空"], "泄空": ["泄空"], "排水阀": ["排水阀", "排水口"]}),
        term("en-c1-t08", "thrust block",
             zh={"镇墩": ["镇墩"], "支墩": ["支墩"], "止推": ["止推"], "推力": ["推力墩", "推力块", "推力支墩"], "挡墩": ["挡墩"]}),
        term("en-c1-t09", "sump",
             zh={"集水坑": ["集水坑"], "集水井": ["集水井"], "积水坑": ["积水坑"], "污水坑": ["污水坑"], "集水池": ["集水池"], "吸水井": ["吸水井"]}),
        term("en-c1-t10", "handover",
             zh={"移交": ["移交"], "交接": ["交接"], "交付": ["交付"], "交工": ["交工"]}),
    ]
    return Doc(
        id="en-c1",
        group="C",
        source="en",
        targets=TARGETS,
        title="Treated Water Storage – Civil and Mechanical Specification",
        terms=terms,
        body=[
            H(1, "1 Foundations and blinding"),
            P("After the formation has been inspected, a 75 mm layer of blinding shall be placed without delay."),
            P("The blinding shall be grade C12/15 concrete finished to within ±10 mm of the design level."),
            P("No reinforcement shall be fixed until the blinding has reached a strength of 5 MPa."),
            H(1, "2 Joints and waterstops"),
            P("A 230 mm PVC waterstop shall be cast into every construction joint in the walls and base slab."),
            P("The waterstop shall be held in position by clips at 300 mm centres so that it cannot be displaced during concreting."),
            P("Each construction joint shall be prepared by removing laitance and exposing the coarse aggregate."),
            P("The location of every construction joint not shown on the drawings shall be agreed in advance."),
            P("Welded corners and intersections of the waterstop shall be prefabricated in the factory."),
            H(1, "3 Anchor bolts and access hatches"),
            P("The anchor bolts for the pump bedplates shall be cast in using steel templates."),
            P("The position of each anchor bolt shall be checked by survey before the concrete is placed."),
            P("An access hatch of 900 × 900 mm shall be provided above each compartment of the reservoir."),
            P("Every access hatch shall be lockable and fitted with a gas-tight seal."),
            P("Any anchor bolt damaged during the works shall be replaced with a chemical anchor of equal capacity."),
            H(1, "4 Pipework accessories"),
            P("An air valve shall be installed at every high point of the rising main."),
            P("A washout shall be provided at every low point, discharging to the nearest drain."),
            P("Each air valve shall be housed in a chamber with its own isolating valve."),
            P("A thrust block shall be constructed at every bend of 22.5° or more."),
            P("No pressure test shall be carried out until each thrust block is at least seven days old."),
            P("The washout chambers shall be covered with ductile iron covers of class D400."),
            H(1, "5 Drainage"),
            P("A sump of 1.0 × 1.0 × 0.8 m shall be formed in the floor of the valve chamber."),
            P("The sump shall be fitted with a submersible pump started by a float switch."),
            P("Water from the sump shall be discharged to the surface water drain through a non-return valve."),
            H(1, "6 Handover"),
            P("Handover shall take place only after the reservoir has passed the watertightness test and has been disinfected."),
            P("At handover, the Contractor shall deliver the as-built drawings and the operation and maintenance manuals."),
            P("Any defects found during the inspection before handover shall be listed and corrected within 28 days."),
            table(
                [
                    ["Item", "Quantity", "Remarks"],
                    ["Air valve DN 80", "6", "With isolating valve"],
                    ["Washout DN 150", "4", "Discharge to drain"],
                    ["Thrust block", "11", "See drawing C-204"],
                    ["Access hatch 900 × 900", "4", "Lockable"],
                    ["Anchor bolt M24", "48", "Stainless steel"],
                ]
            ),
            P("The quantities above are provisional and shall be confirmed before ordering."),
        ],
    )
