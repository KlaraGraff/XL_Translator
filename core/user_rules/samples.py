"""「范围检查」用的内置示例文字（细则 10.8 第六条）。

保存规则前拿它试一遍：一条「保留原文」「保护片段」「免于复核」规则命中了这里的很多条，
多半是写得太宽（比如只写了一个「的」），保存前提醒一句。示例覆盖本软件常见的文件内容：
中文工程文件的标题、表头、正文、编号、单位，法文、英文的同类内容。只在本机用，不外发。
"""

from __future__ import annotations

_ZH = """
设备检查表
施工图设计说明
图号
图纸目录
序号
名称
规格型号
数量
单位
备注
消防报警系统
自动喷水灭火系统
防火门的耐火等级为甲级
本工程抗震设防烈度为 8 度
混凝土强度等级 C30
钢筋采用 HRB400
所有尺寸以毫米为单位，标高以米为单位
施工前应核对现场尺寸
未尽事宜按国家现行规范执行
主要设备材料表
电缆桥架安装示意图
配电箱系统图
照明平面图
一层平面图
二层平面图
屋面排水平面图
给水系统原理图
通风空调平面图
防排烟系统说明
应急照明持续时间不小于 90 分钟
消火栓箱安装高度为 1.1 米
本说明未详尽之处见各专业图纸
甲方
乙方
合同编号
签订日期
付款方式
工程概况
质量要求
安全文明施工
验收标准
保修期为两年
技术参数
额定电压 220V
额定功率 1.5kW
防护等级 IP65
工作温度 -20℃～50℃
生产厂家
出厂日期
检验合格
不合格
待定
详见说明
同上
共 3 页 第 1 页
审核
校对
设计
批准
日期
版本
修改记录
第一章 总则
第二章 设计依据
第三章 技术要求
1.1 项目背景
2.3 主要材料
附件一
附表 2
注：本图仅供参考
请选用合格产品
其他不适用
如有疑问请联系设计单位
施工单位应做好隐蔽工程验收记录
管道穿墙处应加设套管
设备基础应在设备到货后复核尺寸
所有金属管道均应可靠接地
本项目位于城市中心区域
建筑面积约 12000 平方米
地上 18 层，地下 2 层
建筑高度 63.5 米
结构形式为框架剪力墙结构
设计使用年限 50 年
屋面防水等级为一级
外墙保温采用岩棉板
门窗采用断桥铝合金
室内装修由业主另行委托
开关插座安装高度见大样图
弱电系统包括综合布线、安防监控
会议纪要
参会人员
会议时间
议题
决议事项
责任人
完成时间
项目进度计划
里程碑
风险与对策
报价单
单价
合计
税率
总价（含税）
有效期
交货期
付款条件
联系人
电话
地址
邮箱
""".strip().splitlines()

_FR = """
Cahier des prescriptions spéciales
Plan de masse
Coupe A-A
Échelle 1/100
Niveau rez-de-chaussée
Les dimensions sont exprimées en millimètres
Béton armé dosé à 350 kg/m³
Le présent document définit les conditions d'exécution
L'entrepreneur doit vérifier les cotes sur place
Désignation
Quantité
Prix unitaire
Montant total
Délai d'exécution
Maître d'ouvrage
Bureau d'études
Article 1 : Objet du marché
Réception provisoire
Garantie de parfait achèvement
Installation de détection incendie
""".strip().splitlines()

_EN = """
General Notes
Drawing No.
Revision
Title
Scope of Work
All dimensions are in millimetres
Do not scale from this drawing
Fire alarm control panel
Bill of Quantities
Item
Description
Unit Price
Total Amount
Prepared by
Checked by
Approved by
Refer to specification section 3.2
Contractor shall verify all dimensions on site
Cable tray layout
Emergency lighting duration not less than 90 minutes
""".strip().splitlines()

_CODES = """
A-101
A-102
S-201
KX-2041
DN100
DN50
φ25
2×YJV-4×95+1×50
GB 50016-2014
GB50116-2013
NF EN 54-2
ISO 9001:2015
IP65
C30
HRB400
M20
3.5m
±0.000
2026-12-04
2026年12月4日
1:100
¥ 12,500.00
15%
No. 7
REV.B
TerraLink
AutoCAD
PDF
""".strip().splitlines()

SAMPLES: tuple[str, ...] = tuple(line.strip() for line in (*_ZH, *_FR, *_EN, *_CODES) if line.strip())
