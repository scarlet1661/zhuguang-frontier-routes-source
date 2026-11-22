# K-01 representative case +X end panel candidate (derived from case_sheets.py): labelled full-frame pairs (labels in a strip outside the frames) and the enlarged check sheet.
# Usage: python case_sheets.py <render dir> <capture 720 png> <out dir>
import sys, os, shutil, json, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
RD, CAP, OUT = sys.argv[1:4]; V = os.path.join(OUT, 'views'); os.makedirs(V, exist_ok=True)
FT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 20); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 17)
SRC = 'Blender Cycles CPU（复用 P03 满载场景：freight-art-v132 货舱 + 8/8U，现装灯光，AgX MHC 曝光 0.5，32 采样，同种子）'
for cam, title in (('aisle', 'MAIN727 通道原机位（Circuit16 aisle：X −200, Y 30, Z 166, FOV 76）'), ('corner', '走近斜视（通道内距箱端面约 1.4 m，眼高 166 cm）：核对下角收边与货签是否悬浮')):
    a, b = [os.path.join(RD, '%s_%s_720.png' % (cam, v)) for v in ('before', 'after')]
    tag = 'aisle' if cam == 'aisle' else 'walkup'
    shutil.copyfile(a, os.path.join(V, 'K01CaseEnd_cpu_%s_before_720.png' % tag)); shutil.copyfile(b, os.path.join(V, 'K01CaseEnd_cpu_%s_after_720.png' % tag))
    A = Image.open(a).convert('RGB'); B = Image.open(b).convert('RGB'); P = Image.new('RGB', (A.width * 2 + 16, A.height + 72), (24, 24, 24)); P.paste(A, (0, 72)); P.paste(B, (A.width + 16, 72))
    d = ImageDraw.Draw(P); d.text((12, 6), 'CPU 预览 · 改前：现装 supplies_S1_secured（B3 上层通道列最前，工程配件）· ' + title, font=FT, fill=(230, 230, 230))
    d.text((A.width + 28, 6), 'CPU 预览 · 改后：+X 端面浅压入面板 + 两侧护边 + 45° 折肩 + 货签垫台（模型预览，非实机）', font=FT, fill=(255, 200, 90))
    d.text((12, 38), '渲染来源：' + SRC, font=FS, fill=(190, 190, 190)); P.save(os.path.join(V, 'K01CaseEnd_%s_pair_720.png' % tag))
def up(im, box, s): return im.crop(box).resize(((box[2] - box[0]) * s, (box[3] - box[1]) * s), Image.NEAREST)
cap = Image.open(CAP).convert('RGB'); cb = Image.open(os.path.join(RD, 'aisle_before_720.png')).convert('RGB'); ca = Image.open(os.path.join(RD, 'aisle_after_720.png')).convert('RGB')
B1, S1 = (980, 335, 1190, 480), 3; B2, S2 = (990, 345, 1120, 400), 6
t1 = [up(x, B1, S1) for x in (cap, cb, ca)]; t2 = [up(x, B2, S2) for x in (cb, ca)]
W = max(3 * t1[0].width + 40, 2 * t2[0].width + 30); H = 44 + 28 + t1[0].height + 44 + 28 + t2[0].height + 20
sh = Image.new('RGB', (W, H), (24, 24, 24)); d = ImageDraw.Draw(sh)
d.text((10, 8), '放大核对（最近邻；验收以原大全帧为准）· 通道原机位 720p · 右侧相邻同款箱保持原样作同屏对照', font=FT, fill=(235, 235, 235)); y = 44
for i, (im, lab) in enumerate(zip(t1, ('Circuit16 普通客户端原图（现装，实机）×3', 'CPU 预览 · 改前 ×3', 'CPU 预览 · 改后 ×3'))):
    x = 10 + i * (im.width + 10); d.text((x, y), lab, font=FS, fill=(200, 200, 200)); sh.paste(im, (x, y + 26))
y += 28 + t1[0].height + 44
for i, (im, lab) in enumerate(zip(t2, ('端面上沿局部 ×6 · CPU 改前', '端面上沿局部 ×6 · CPU 改后'))):
    x = 10 + i * (im.width + 10); d.text((x, y), lab, font=FS, fill=(200, 200, 200)); sh.paste(im, (x, y + 26))
sh.save(os.path.join(V, 'K01CaseEnd_crops.png'))
NB = (900, 300, 1280, 560); nat = Image.new('RGB', (2 * (NB[2] - NB[0]) + 8, NB[3] - NB[1] + 30), (24, 24, 24)); dn = ImageDraw.Draw(nat)
dn.text((6, 4), '原大 1:1 局部（不放大）· 左 CPU 改前 / 右 CPU 改后', font=FS, fill=(230, 230, 230)); nat.paste(cb.crop(NB), (0, 30)); nat.paste(ca.crop(NB), (NB[2] - NB[0] + 8, 30)); nat.save(os.path.join(V, 'K01CaseEnd_native_1to1.png'))
rep = {}
for cam in ('aisle', 'corner'):
    x = np.asarray(Image.open(os.path.join(RD, '%s_before_720.png' % cam)).convert('RGB')).astype(int); z = np.asarray(Image.open(os.path.join(RD, '%s_after_720.png' % cam)).convert('RGB')).astype(int)
    dd = np.abs(x - z).max(2); ys, xs = np.nonzero(dd > 24)
    rep['walkup' if cam == 'corner' else cam] = {'over8': int((dd > 8).sum()), 'over24': int((dd > 24).sum()), 'bboxOver24': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None,
                                                 'md5': {v: hashlib.md5(open(os.path.join(RD, '%s_%s_720.png' % (cam, v)), 'rb').read()).hexdigest() for v in ('before', 'after')}}
rep['capture'] = {'path': 'Starship-Unreal-Lab/Automation/Evidence/Circuit16/normal/shipping/720/aisle.png', 'sha256': hashlib.sha256(open(CAP, 'rb').read()).hexdigest()}
json.dump(rep, open(os.path.join(OUT, 'render-diff.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('CASE_SHEETS', json.dumps(rep, ensure_ascii=False))
