import io, random
from PIL import Image, ImageFilter, ImageEnhance
import numpy as np
random.seed(7); np.random.seed(7)
def scan(src, out, level):
    im=Image.open(src).convert('L'); W,H=im.size
    f={'s':0.55,'h':0.38}[level]          # 扫描分辨率约 165 dpi / 115 dpi
    im=im.resize((int(W*f),int(H*f)),Image.BILINEAR).resize((W,H),Image.BICUBIC)
    im=im.rotate({'s':0.6,'h':1.2}[level],resample=Image.BICUBIC,fillcolor=255)
    im=im.filter(ImageFilter.GaussianBlur({'s':0.8,'h':1.3}[level]))
    a=np.asarray(im).astype(np.float32)
    a=a*0.92+12+np.random.normal(0,{'s':6,'h':12}[level],a.shape)   # 纸色偏灰、噪点
    yy=np.linspace(0,1,H)[:,None]; a=a-18*yy*(level=='h')              # 重度：下半页偏暗
    im=Image.fromarray(np.clip(a,0,255).astype(np.uint8))
    b=io.BytesIO(); im.save(b,'JPEG',quality={'s':55,'h':35}[level]); b.seek(0)
    Image.open(b).convert('RGB').save(out)
for p in ['p1','p2','p3','p4']:
    scan(f'/tmp/exp277/src/{p}.png', f'/tmp/exp277/kit/{p}s.png','s')
for p in ['p1','p3']:
    scan(f'/tmp/exp277/src/{p}.png', f'/tmp/exp277/kit/{p}h.png','h')
