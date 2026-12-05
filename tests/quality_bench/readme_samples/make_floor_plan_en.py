"""README 英文版用的平面图样本：把 floor_plan.dxf 里的中文标注换成英文（合成数据），翻成中文。"""
import re
import ezdxf

ZH2EN = {
    'FM甲1021': 'FM A1021',
    'FM乙1021': 'FM B1021',
    '上': 'UP',
    '门厅': 'Lobby',
    '接待室': 'Reception',
    '办公室': 'Office',
    '会议室': 'Meeting',
    '配电室': 'Power Room',
    '楼梯间': 'Stairwell',
    '男卫生间': "Men's WC",
    '女卫生间': "Women's WC",
    '档案室': 'Archives',
    '强弱电间': 'Electrical',
    '清洁间': 'Cleaning',
    '茶水间': 'Tea Room',
    '走廊': 'Corridor',
    '主入口': 'Entrance',
    '一层平面图': 'Floor Plan',
    '门窗表': 'Door and Window Schedule',
    '类型': 'Type',
    '设计编号': 'Mark',
    '洞口尺寸': 'Size',
    '数量': 'Quantity',
    '备注': 'Remarks',
    '普通门': 'Door',
    '木质夹板门': 'Wood door',
    '玻璃门': 'Glass Door',
    '防火门': 'Fire door',
    '甲级防火门，常闭': 'Class A, kept closed',
    '乙级防火门，常闭': 'Class B, kept closed',
    '窗': 'Window',
    '断桥铝合金窗': 'Aluminium window',
    '说明：': 'Notes:',
    '1.本图尺寸以毫米计，标高以米计。': '1. Dimensions in mm, levels in m.',
    '2.室内外高差为0.300m。': '2. Indoor/outdoor level difference: 0.300 m.',
    '3.防火门均设闭门器，配电室门为甲级防火门。': '3. Fire doors have door closers; the power room door is Class A.',
    '4.未注明的墙体均为200厚加气混凝土砌块墙。': '4. Unmarked walls are 200 mm aerated concrete block walls.',
    '5.门窗数量以门窗表为准，施工前须现场复核洞口尺寸。': '5. Quantities follow the schedule; check sizes on site.',
    '示例建筑设计工作室': 'Sample Design Studio',
    '工程名称': 'Project',
    '示例厂区综合楼项目': 'Sample Office Building',
    '图号': 'Drawing No.',
    '建施-03': 'AR-03',
    '图名': 'Title',
    '比例': 'Scale',
    '日期': 'Date',
}

def squash(text: str) -> str:
    return re.sub(r"\s+", "", text)

doc = ezdxf.readfile("floor_plan.dxf")
layouts = [doc.modelspace(), *doc.blocks]  # 图框、标题栏在块 TK-A2 里
for layout in layouts:
    for e in layout:
        if e.dxftype() == "TEXT":
            e.dxf.text = ZH2EN.get(squash(e.dxf.text), e.dxf.text)
        elif e.dxftype() == "MTEXT":
            e.text = ZH2EN.get(squash(e.text), e.text)
doc.saveas("floor_plan_en.dxf")
