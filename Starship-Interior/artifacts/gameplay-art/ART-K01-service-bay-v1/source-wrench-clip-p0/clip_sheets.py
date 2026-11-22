# K-01 service bay right wrench clip: labelled full-frame pairs (labels in a strip outside the frames), native 1:1 and enlarged check sheet.
# Usage: python clip_sheets.py <render dir> <capture dir 720> <out dir>
import sys, os, shutil, json, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
RD, CAPD, OUT = sys.argv[1:4]; V = os.path.join(OUT, 'views'); os.makedirs(V, exist_ok=True)
FT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 20); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 17)
SRC = 'Blender Cycles CPU（freight-art-v132 货舱场景，现装灯光，AgX MHC 曝光 0.5，32 采样，同种子）；场景里的配电柜是旧版，扳手 / 黄块 / 挂板为现装源件'
for cam, tag, title in (('aisle', 'service', '维修位原机位（Circuit16 service：X −780, Y 0, Z 168, P −9.25, FOV 76）'), ('corner', 'aisle', '通道原机位（Circuit16 aisle，只看轮廓）')):
    a, b = [os.path.join(RD, '%s_%s_720.png' % (cam, v)) for v in ('before', 'after')]
    shutil.copyfile(a, os.path.join(V, 'K01Clip_cpu_%s_before_720.png' % tag)); shutil.copyfile(b, os.path.join(V, 'K01Clip_cpu_%s_after_720.png' % tag))
    A = Image.open(a).convert('RGB'); B = Image.open(b).convert('RGB'); P = Image.new('RGB', (A.width * 2 + 16, A.height + 72), (24, 24, 24)); P.paste(A, (0, 72)); P.paste(B, (A.width + 16, 72))
    d = ImageDraw.Draw(P); d.text((12, 6), 'CPU 预览 · 改前：现装右侧扳手黄块（part_00264）· ' + title, font=FT, fill=(230, 230, 230))
    d.text((A.width + 28, 6), 'CPU 预览 · 改后：右侧弹片夹座（模型预览，非实机）· 左侧同款保持原样', font=FT, fill=(255, 200, 90))
    d.text((12, 38), '渲染来源：' + SRC, font=FS, fill=(190, 190, 190)); P.save(os.path.join(V, 'K01Clip_%s_pair_720.png' % tag))
ca, cb = [Image.open(os.path.join(RD, 'aisle_%s_720.png' % v)).convert('RGB') for v in ('after', 'before')]
NB = (1000, 300, 1280, 640); nat = Image.new('RGB', (2 * (NB[2] - NB[0]) + 8, NB[3] - NB[1] + 30), (24, 24, 24)); dn = ImageDraw.Draw(nat)
dn.text((6, 4), '原大 1:1 局部（不放大）· 左 CPU 改前 / 右 CPU 改后', font=FS, fill=(230, 230, 230)); nat.paste(cb.crop(NB), (0, 30)); nat.paste(ca.crop(NB), (NB[2] - NB[0] + 8, 30)); nat.save(os.path.join(V, 'K01Clip_service_native_1to1.png'))
cap = Image.open(os.path.join(CAPD, 'service.png')).convert('RGB')
def up(im, box, s): return im.crop(box).resize(((box[2] - box[0]) * s, (box[3] - box[1]) * s), Image.NEAREST)
B1, S1 = (1150, 420, 1260, 540), 4
t = [up(x, B1, S1) for x in (cap, cb, ca)]
sh = Image.new('RGB', (3 * t[0].width + 40, t[0].height + 80), (24, 24, 24)); d = ImageDraw.Draw(sh)
d.text((10, 8), '放大核对 ×4（最近邻；验收以原大全帧为准）· 维修位原机位 720p 右侧扳手中段', font=FT, fill=(235, 235, 235))
for i, (im, lab) in enumerate(zip(t, ('Circuit16 普通客户端原图（现装，实机）', 'CPU 预览 · 改前', 'CPU 预览 · 改后'))):
    x = 10 + i * (im.width + 10); d.text((x, 44), lab, font=FS, fill=(200, 200, 200)); sh.paste(im, (x, 70))
sh.save(os.path.join(V, 'K01Clip_crops.png'))
rep = {}
for cam, tag in (('aisle', 'service'), ('corner', 'aisle')):
    x = np.asarray(Image.open(os.path.join(RD, '%s_before_720.png' % cam)).convert('RGB')).astype(int); z = np.asarray(Image.open(os.path.join(RD, '%s_after_720.png' % cam)).convert('RGB')).astype(int)
    dd = np.abs(x - z).max(2); ys, xs = np.nonzero(dd > 24)
    rep[tag] = {'over8': int((dd > 8).sum()), 'over24': int((dd > 24).sum()), 'bboxOver24': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None,
                'md5': {v: hashlib.md5(open(os.path.join(RD, '%s_%s_720.png' % (cam, v)), 'rb').read()).hexdigest() for v in ('before', 'after')}}
rep['captures'] = {n: hashlib.sha256(open(os.path.join(CAPD, n), 'rb').read()).hexdigest() for n in ('service.png', 'aisle.png')}
json.dump(rep, open(os.path.join(OUT, 'render-diff.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('CLIP_SHEETS', json.dumps(rep))
