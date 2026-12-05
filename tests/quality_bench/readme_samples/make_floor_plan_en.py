"""README 英文版用的平面图样本：把 floor_plan.dxf 里的中文标注换成英文（合成数据），翻成中文。"""
import re
import ezdxf

ZH2EN = {
    'FM甲1021': 'FM A1021',
    'FM乙1021': 'FM B1021',
    '上': 'UP',
    '门厅': 'Entrance Hall',
    '接待室': 'Reception',
    '办公室': 'Office',
    '会议室': 'Meeting Room',
    '配电室': 'Power Distribution Room',
    '楼梯间': 'Stairwell',
    '男卫生间': "Men's Restroom",
    '女卫生间': "Women's Restroom",
    '档案室': 'Archive Room',
    '强弱电间': 'Electrical Room',
    '清洁间': 'Janitor Room',
    '茶水间': 'Tea Room',
    '走廊': 'Corridor',
    '主入口': 'Main Entrance',
    '一层平面图': 'Ground Floor Plan',
    '门窗表': 'Door and Window Schedule',
    '类型': 'Type',
    '设计编号': 'Mark',
    '洞口尺寸': 'Opening Size',
    '数量': 'Quantity',
    '备注': 'Remarks',
    '普通门': 'Single Door',
    '木质夹板门': 'Plywood Door',
    '玻璃门': 'Glass Door',
    '防火门': 'Fire Door',
    '甲级防火门，常闭': 'Class A fire door, normally closed',
    '乙级防火门，常闭': 'Class B fire door, normally closed',
    '窗': 'Window',
    '断桥铝合金窗': 'Thermally Broken Aluminium Window',
    '说明：': 'Notes:',
    '1.本图尺寸以毫米计，标高以米计。': '1. Dimensions are in millimetres and levels are in metres.',
    '2.室内外高差为0.300m。': '2. The height difference between indoors and outdoors is 0.300 m.',
    '3.防火门均设闭门器，配电室门为甲级防火门。': '3. All fire doors are fitted with door closers; the door of the power distribution room is a Class A fire door.',
    '4.未注明的墙体均为200厚加气混凝土砌块墙。': '4. Walls not otherwise marked are 200 mm aerated concrete block walls.',
    '5.门窗数量以门窗表为准，施工前须现场复核洞口尺寸。': '5. Door and window quantities follow the schedule; check opening sizes on site before construction.',
    '示例建筑设计工作室': 'Sample Architectural Design Studio',
    '工程名称': 'Project Name',
    '示例厂区综合楼项目': 'Sample Factory Complex Building',
    '图号': 'Drawing No.',
    '建施-03': 'AR-03',
    '图名': 'Title',
    '比例': 'Scale',
    '日期': 'Date',
}

def squash(text: str) -> str:
    return re.sub(r"\s+", "", text)

doc = ezdxf.readfile("floor_plan.dxf")
for e in doc.modelspace():
    if e.dxftype() == "TEXT":
        e.dxf.text = ZH2EN.get(squash(e.dxf.text), e.dxf.text)
    elif e.dxftype() == "MTEXT":
        e.text = ZH2EN.get(squash(e.text), e.text)
doc.saveas("floor_plan_en.dxf")
