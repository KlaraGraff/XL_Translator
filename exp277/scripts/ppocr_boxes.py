import sys, json
sys.path.insert(0,'/home/user/XL_Translator')
from PIL import Image, ImageDraw, ImageFont
from core.pdf_vector.cjk_ocr import ppocr_rows
from core.ppocr_engine import PPOCR
eng=PPOCR('/tmp/ppocr/PP-OCRv6_det_small.onnx','/tmp/ppocr/PP-OCRv6_rec_small.onnx')
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15)
out={}
for name in ['p1s','p2s','p3s','p4s','p1h','p3h']:
    im=Image.open(f'/tmp/exp277/kit/{name}.png').convert('RGB')
    rows=ppocr_rows(im.convert('L'), eng)
    lines=[{'id':i+1,'text':r['source_text'],'score':round(float(r['ocr_score']),3),'box':[round(v) for v in r['display_box']]} for i,r in enumerate(rows)]
    out[name]=lines
    ov=im.copy(); d=ImageDraw.Draw(ov)
    for l in lines:
        x0,y0,x1,y1=l['box']; d.rectangle((x0-2,y0-2,x1+2,y1+2),outline=(230,0,0),width=2)
        tx,ty=x0-2,max(0,y0-18); d.rectangle((tx,ty,tx+8+9*len(str(l['id'])),ty+17),fill=(230,0,0)); d.text((tx+3,ty),str(l['id']),fill='white',font=F)
    ov.save(f'/tmp/exp277/kit/{name}_boxes.png')
json.dump(out,open('/tmp/exp277/kit/ppocr_boxes.json','w'),ensure_ascii=False,indent=1)
print({k:len(v) for k,v in out.items()})
