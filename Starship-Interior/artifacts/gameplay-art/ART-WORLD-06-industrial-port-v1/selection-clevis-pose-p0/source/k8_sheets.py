# Clevis pose selection (Claude): selection sheets. One 720p native-size side-by-side per fixed observer: left = IndustrialSample739 real frame
# (current rack), right = design composite of the effective pose; caption bars outside the frames say which is the real capture and which is a
# design composite. Plus labelled zoom crops (only to explain the build; not for the native-size judgement) and the rejected tilt for the record.
# Usage: python k8_sheets.py <compose dir> <out views dir> <out rejected dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k1_common as K
CD, OV, OR = sys.argv[1:4]; os.makedirs(OV, exist_ok=True); os.makedirs(OR, exist_ok=True)
FONT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18)
VN = {'entry': '大厅入口', 'counter': '交易站位'}
def pair(left, right, capl, capr, out, scale=1, box=None):
    a, b = left, right
    if box: a, b = a.crop(box), b.crop(box)
    if scale != 1: a, b = a.resize((a.width * scale, a.height * scale), Image.NEAREST), b.resize((b.width * scale, b.height * scale), Image.NEAREST)
    w, h = a.size; o = Image.new('RGB', (w * 2 + 12, h + 40), (24, 26, 30)); o.paste(a, (0, 40)); o.paste(b, (w + 12, 40)); d = ImageDraw.Draw(o)
    f = FONT if w >= 900 else FS; d.text((10, 8), capl, fill=(230, 230, 230), font=f); d.text((w + 22, 8), capr, fill=(255, 214, 120), font=f); o.save(out)
for view in ('entry', 'counter'):
    real = Image.open(os.path.join(K.CAP720, K.VIEWS[view]['file'])).convert('RGB'); opt = Image.open(os.path.join(CD, 'opt1_riser_%s_720.png' % view)).convert('RGB')
    rej = Image.open(os.path.join(CD, 'rej_tilt25_%s_720.png' % view)).convert('RGB')
    opt.save(os.path.join(OV, 'opt1-riser_%s_720.png' % view)); real.save(os.path.join(OV, 'current-real_%s_720.png' % view))
    pair(real, opt, '现版 · IndustrialSample739 实拍 · %s 720p 原大' % VN[view], '摆法一 托块垫高 · 设计合成（CPU） · %s 720p 原大' % VN[view], os.path.join(OV, 'select-%s-720.png' % view))
    box = (686, 96, 786, 170) if view == 'counter' else (860, 392, 910, 430); sc = 4 if view == 'counter' else 8
    pair(real, opt, '现版实拍 · 放大 %d 倍' % sc, '摆法一 设计合成 · 放大 %d 倍（仅示意）' % sc, os.path.join(OV, 'zoom-%s-%dx.png' % (view, sc)), sc, box)
    rej.save(os.path.join(OR, 'rejected-tilt25_%s_720.png' % view))
    pair(real, rej, '现版实拍 · 放大 %d 倍' % sc, '未采用：前倾 25° 斜托 · 设计合成 · 放大 %d 倍' % sc, os.path.join(OR, 'rejected-tilt25-zoom-%s-%dx.png' % (view, sc)), sc, box)
print('K8_OK')
