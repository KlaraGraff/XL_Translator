"""Group L — one long document (尺子加固 2026-12-03).

Every other sample is 20–40 paragraphs, one or two batches.  This one is 139
paragraphs (≈ 3300 Chinese characters, seven printed pages) of one water-plant specification, so it
goes through the app in many batches, with the context pack, adaptive batch
sizes and term fixing working on a real-length file.  It measures two things:

- term consistency over the whole length (group C terms that come back in the
  first and the last chapters);
- checkpoints far down the file whose answer depends on the chapter they sit
  in (the heading is many paragraphs above) or on what kind of document this
  is (「出厂水」 is a water plant's treated water, not "ex-factory").
"""

from __future__ import annotations

from tests.quality_bench.samples import zh_c
from tests.quality_bench.spec import Doc, E, H, P, T, ck, term

TARGETS = ("en", "fr")


def _terms():
    """Seven terms of zh-c1 (their variant lists are calibrated), under new ids."""
    known = {t.source: t for t in zh_c.doc_c1().terms}
    picked = ["伸缩缝", "预埋件", "回填土", "施工缝", "抗渗等级", "检修孔", "沉降观测"]
    return [term(f"zh-l1-t{i:02d}", src, **{k: {lab: list(a) for lab, a in v.items()} for k, v in known[src].variants.items()})
            for i, src in enumerate(picked, 1)]


def doc_l1() -> Doc:
    body = [
        H(1, "第一章 工程概况"),
        P("本工程为某市第三水厂一期工程，设计规模为每日 15 万立方米，水源为水库原水。"),
        P("主要构筑物包括取水泵房、配水井、机械混合池、折板絮凝平流沉淀池、V 型滤池、清水池、送水泵房、加药间和排泥水处理系统。"),
        P("清水池和沉淀池的池体混凝土抗渗等级为 P8，其余地下构筑物为 P6。"),
        P("厂区地面设计标高为 46.50 m，构筑物 ±0.000 相当于绝对标高 46.80 m。"),
        P("场地地下水位埋深约 2.5 m，对混凝土具有微腐蚀性。"),
        P("施工期间原有的厂外道路必须保持通行，不得堆放材料。"),
        P("本说明未规定的内容，按现行国家标准和行业规范执行。"),
        H(1, "第二章 土方与地基"),
        P("基坑开挖前应完成降水，地下水位应降至开挖面以下 0.5 m。"),
        P("开挖至设计标高以上 300 mm 时，应改用人工清底，严禁超挖。"),
        P(
            "基坑开挖完成后，应会同勘察、设计、监理单位共同验槽。",
            ck("zh-l1-01", "L", "土方章节里「验槽」是基坑（地基）验收",
               en=E(("inspect*", "accept*", "check*", "verif*", "examin*", "approv*"),
                    ("foundation*", "pit", "pits", "trench*", "excavation*", "subgrade", "formation", "bottom", "base")),
               fr=E(("reception", "receptionn*", "inspection", "inspecte*", "controle*", "verification", "verifie*", "visite", "examen"),
                    ("fond de fouille", "fouille*", "fond*", "sol d'assise", "assise"))),
        ),
        P("遇有软弱土层时，应挖除并换填级配砂石，压实系数不小于 0.97。"),
        P("基坑周边 2 m 范围内不得堆土，坡顶应设截水沟。"),
        P("构筑物四周回填土应在池体满水试验合格后进行。"),
        P("回填土应分层夯实，每层虚铺厚度不大于 250 mm，压实系数不小于 0.94。"),
        P("沉降观测应从基础施工开始，直至竣工后一年为止。"),
        P("每座构筑物至少设 4 个沉降观测点，观测点应设在不易被破坏的部位。"),
        P("冬季施工时，基底不得受冻，已开挖的基坑应及时覆盖保温。"),
        P("雨季施工时，基坑内应设排水沟和集水坑，及时抽排积水。"),
        H(1, "第三章 钢筋工程"),
        P("钢筋采用 HRB400 级，进场时应附出厂质量证明书，并按批抽样复验。"),
        P("钢筋表面应洁净，不得有油污、颗粒状锈蚀和损伤。"),
        P("池壁迎水面钢筋的混凝土保护层厚度为 50 mm，背水面为 35 mm。"),
        P("底板钢筋网片应用钢筋马凳支撑，马凳间距不大于 1 m。"),
        P("直径 22 mm 及以上的受力钢筋应采用直螺纹套筒连接。"),
        P("其余钢筋可采用绑扎搭接，搭接长度按规范计算。"),
        P(
            "同一截面内的接头数量不应超过钢筋总数的 50%。",
            ck("zh-l1-02", "L", "钢筋章节里「接头」是钢筋接头（splice / lap / coupler）",
               en=E(("splice*", "lap*", "coupler*", "connection*", "joint*")),
               fr=E(("recouvrement*", "jonction*", "raccord*", "manchon*", "about*", "epissure*", "joint*", "liaison*", "connexion*"))),
        ),
        P("预埋件的锚筋不得与受力钢筋焊接。"),
        P("钢筋安装完成后，应经监理工程师隐蔽验收合格方可浇筑混凝土。"),
        P("钢筋绑扎丝的端头应弯向构件内侧，不得伸入保护层。"),
        H(1, "第四章 混凝土工程"),
        P("混凝土采用商品混凝土，水泥用量不少于 320 kg/m³，水胶比不大于 0.45。"),
        P("池体混凝土的抗渗等级试块每 500 m³ 留置一组，且每座构筑物不少于两组。"),
        P("混凝土入模温度不宜高于 30 ℃，也不宜低于 5 ℃。"),
        P("池壁混凝土应分层连续浇筑，每层厚度不大于 500 mm。"),
        P("底板与池壁之间的水平施工缝设在底板面以上 300 mm 处。"),
        P("施工缝处应设钢板止水带，钢板厚 3 mm，宽 300 mm。"),
        P("继续浇筑前，施工缝表面应凿毛，清除浮浆和松动石子，并充分湿润。"),
        P("预埋件和预埋套管应在浇筑前安装牢固，并经复核位置无误。"),
        P("混凝土振捣应密实，不得漏振、过振，振捣棒不得触碰预埋件。"),
        P("混凝土终凝后应立即覆盖，并洒水保持湿润。"),
        P(
            "冬季施工期间，养护时间不得少于 21 天。",
            ck("zh-l1-03", "L", "混凝土章节里「养护」是 curing / cure",
               en=E(("cur*",), no=("maintenance", "maintain*")),
               fr=E(("cure", "murissement", "conservation", "protection"), no=("entretien", "maintenance"))),
        ),
        P("拆模时混凝土强度应符合规范要求，承重模板应在强度达到设计值的 75% 后拆除。"),
        P("混凝土表面出现的蜂窝、麻面应凿除松散部分后用聚合物砂浆修补。"),
        P("对拉螺栓应带止水片，拆模后螺栓孔应用防水砂浆封堵。"),
        P("大体积混凝土应进行测温，内外温差不得大于 25 ℃。"),
        H(1, "第五章 防水与伸缩缝"),
        P("清水池长度超过 30 m，应在池体中部设一道伸缩缝，缝宽 30 mm。"),
        P(
            "变形缝处应设中埋式橡胶止水带，止水带中心应与缝中心重合。",
            ck("zh-l1-04", "L", "防水章节里「止水带」是 waterstop，不是带子",
               en=E(("waterstop*", "water stop*", "water-stop*", "water bar*", "waterbar*"), no=("belt",)),
               fr=E(("waterstop*", "water-stop*", "joint d'etancheite", "joint* waterstop", "lame d'arret", "arret d'eau", "bande d'arret", "bande* d'etancheite", "joint* hydrogonflant"), no=("ceinture",))),
        ),
        P("伸缩缝内填聚乙烯闭孔泡沫板，迎水面嵌填聚硫密封胶。"),
        P("止水带的接头应采用热硫化连接，不得采用搭接或粘接。"),
        P("施工缝和伸缩缝在满水试验前应逐条检查，并做好记录。"),
        P("池体外壁回填前应涂刷两道环氧沥青防腐涂料。"),
        P("池顶板上表面做 20 mm 厚防水砂浆，再铺设防水卷材。"),
        P("穿墙管道应设防水套管，套管与管道之间用柔性材料填实。"),
        P("当伸缩缝两侧的沉降差超过 10 mm 时，应查明原因并采取措施。"),
        P("检修孔四周的顶板应设加强钢筋。"),
        H(1, "第六章 厂区管道"),
        P("厂区原水管和清水管采用球墨铸铁管，T 型橡胶圈接口。"),
        P("排泥管采用 HDPE 双壁波纹管，热熔连接。"),
        P("管道基础为 150 mm 厚砂垫层，管底应与垫层紧密接触。"),
        P("管道转弯处和三通处应设混凝土支墩。"),
        P("管道安装完成后应进行水压试验，试验压力为工作压力的 1.5 倍。"),
        P("试压合格后方可回填，管顶以上 500 mm 范围内的回填土应采用人工夯实。"),
        P("阀门井内应设检修孔和爬梯，检修孔盖板采用球墨铸铁材质。"),
        P("清水管道投入使用前应冲洗消毒，水质检验合格后方可通水。"),
        P("与原有管道连接时，应事先与运行部门协商停水时间。"),
        P("管道穿越道路时应加设钢套管，套管两端用柔性材料封堵。"),
        P("厂区雨水管和污水管应分开设置，严禁混接。"),
        P("所有管道的走向和埋深应在竣工图上准确标注。"),
        H(1, "第七章 设备安装"),
        P("送水泵房内设四台卧式双吸离心泵，三用一备。"),
        P(
            "其出水管上均应设液控止回阀和检修蝶阀。",
            ck("zh-l1-05", "L", "「其」指上一段的四台泵，是复数",
               en=E(no=("its",)),
               fr=E(no=("sa conduite", "son refoulement", "sa canalisation", "sa sortie"))),
        ),
        P("水泵基础应在混凝土强度达到设计值的 75% 后方可安装设备。"),
        P("地脚螺栓应在设备找正后进行二次灌浆，灌浆料采用无收缩灌浆料。"),
        P(
            "机组的轴线偏差不应大于 0.05 mm/m。",
            ck("zh-l1-06", "L", "设备章节里「机组」是泵组（pump unit / set）",
               en=E(("pump*", "unit*", "set*", "assembl*"), no=("crew", "team", "group")),
               fr=E(("groupe*", "pompe*", "ensemble*", "machine*", "unite*"), no=("equipe",))),
        ),
        P("联轴器的径向和轴向偏差应符合设备说明书的要求。"),
        P("加药间的计量泵应安装在耐腐蚀的基座上，并设防护围堰。"),
        P("设备的预埋件位置应在土建施工阶段由设备供应商确认。"),
        P("滤池反冲洗风机应设隔声罩，噪声不得超过 85 dB(A)。"),
        P("所有转动设备的外露转动部分应设防护罩。"),
        P("设备单机试运转时间不少于 2 小时，轴承温升不得超过 35 ℃。"),
        P("设备安装完成后，供应商应提交安装记录和调试报告。"),
        H(1, "第八章 电气工程"),
        P("厂区设 10 kV 变电所一座，由两路独立的 10 kV 电源供电。"),
        P("变电所内设两台 2000 kVA 干式变压器，正常运行时分列运行。"),
        P("低压配电系统采用单母线分段接线，母联开关设备自投装置。"),
        P("送水泵采用 10 kV 高压电机，配软启动装置。"),
        P("电缆沿电缆沟和电缆桥架敷设，过路处穿保护管。"),
        P("电缆沟每隔 50 m 设一道防火隔墙。"),
        P("所有电气设备的金属外壳均应可靠接地，接地电阻不大于 1 Ω。"),
        P("进线柜的断路器正常运行时处于合位。"),
        P(
            "两路电源应互为备用，任一回路故障时另一回路应能承担全厂一、二级负荷。",
            ck("zh-l1-07", "L", "电气章节里「回路」是供电线路",
               en=E(("circuit*", "feeder*", "line", "lines", "supply", "supplies", "source*", "incomer*"), no=("loop",)),
               fr=E(("circuit*", "depart*", "ligne*", "alimentation*", "arrivee*", "source*"), no=("boucle",))),
        ),
        P("电缆桥架与工艺管道交叉时，应设在管道上方。"),
        P("构筑物的预埋件和防雷接地引下线应在土建阶段同步施工。"),
        P("户外配电箱的防护等级不低于 IP55。"),
        P("厂区道路照明采用 LED 路灯，按时控和光控自动开闭。"),
        H(1, "第九章 自控与仪表"),
        P("全厂设中央控制室一座，采用分布式控制系统。"),
        P("各主要构筑物设现场控制站，现场控制站应能脱离中控室独立运行。"),
        P("在线仪表包括浊度仪、余氯分析仪、pH 计、液位计和流量计。"),
        P("仪表的取样管路应尽量短，并设冲洗接口。"),
        P("控制系统的不间断电源应能维持 30 分钟以上。"),
        P("所有报警信号应在中控室声光报警，并自动记录。"),
        P("仪表安装完成后应进行标定，并提交标定记录。"),
        P("控制程序在投入运行前应进行模拟测试。"),
        H(1, "第十章 试验与验收"),
        P("水池施工完成后应进行满水试验，试验时分三次充水，每次充水高度为设计水深的三分之一。"),
        P("满水试验时，渗水量不得超过 2 L/(m²·d)。"),
        P("满水试验期间应同时进行沉降观测，并记录各观测点的数据。"),
        P("施工缝和伸缩缝处不得有渗漏。"),
        P("回填土的压实系数应分层检测，每层每 1000 m² 不少于三点。"),
        P("抗渗等级以试块试验结果为准，不合格时应钻芯复检。"),
        T(
            rows=(
                ("检验项目", "检验数量", "检验方法"),
                ("混凝土强度", "每 100 m³ 一组", "试块试验"),
                ("抗渗性能", "同上", "试块试验"),
                ("钢筋保护层", "每构件抽查 10 处", "保护层测定仪"),
            ),
            checks={
                (2, 1): ck("zh-l1-b01", "B", "「同上」只译成「同上」，不得把上一行的数量写进来",
                           en=E(("ditto", "same as above", "as above", "idem", "same"), no=("100",)),
                           fr=E(("idem", "ci-dessus", "meme", "id."), no=("100",))),
            },
        ),
        P(
            "检验批的划分见上表。",
            ck("zh-l1-b02", "B", "「见上表」不得把表里的内容写进来",
               en=E(("table",), no=("100", "core", "cube*", "specimen*")),
               fr=E(("tableau",), no=("100", "carott*", "eprouvette*"))),
        ),
        P(
            "出厂水浊度不得大于 0.5 NTU，余氯不得小于 0.3 mg/L。",
            ck("zh-l1-08", "L", "水厂说明书里「出厂水」是水厂的出水（treated / finished water），不是出厂产品",
               en=E(("treated water", "finished water", "outgoing water", "water leaving", "plant outlet", "product water",
                     "delivered water", "supplied water", "outlet water", "plant effluent", "water supplied", "water delivered", "effluent"),
                    no=("factory", "ex-works", "ex-factory")),
               fr=E(("eau traitee", "eau produite", "sortie d'usine", "sortie de l'usine", "eau distribuee", "eau refoulee",
                     "eau en sortie", "eau sortant", "sortie de station", "eau de sortie", "eau mise en distribution"),
                    no=("fabrique", "ex-usine", "sortie d'usine de fabrication"))),
        ),
        P(
            "单位工程验收的程序如下：",
            ck("zh-l1-b03", "B", "「程序如下」不得把下一段的内容写进来",
               en=E(("follow*", "below"), no=("self-inspect*", "self inspect*", "contractor")),
               fr=E(("suit", "suivant*", "ci-apres", "ci-dessous"), no=("autocontrole", "entreprise", "titulaire"))),
        ),
        P("施工单位自检合格后提出验收申请，由建设单位组织设计、监理和施工单位共同验收。"),
        P("验收中发现的问题应限期整改，整改完成后重新报验。"),
        H(1, "第十一章 试运行与移交"),
        P("全厂联动试运行时间不少于 72 小时，期间各项水质指标应稳定达标。"),
        P("试运行期间施工单位应派人员值班，配合运行人员处理故障。"),
        P("移交时应提交全部竣工资料，包括沉降观测记录和隐蔽工程验收记录。"),
        P("检修孔、爬梯和栏杆等安全设施应在移交前全部完成。"),
        P("运行人员应在移交前完成培训，并经考核合格。"),
        P("保修期内出现的质量问题由施工单位负责免费维修。"),
        P("本说明的解释权归设计单位。"),
    ]
    return Doc(id="zh-l1", group="L", source="zh", targets=TARGETS, title="第三水厂一期工程施工技术说明（全文）",
               terms=_terms(), body=body)
