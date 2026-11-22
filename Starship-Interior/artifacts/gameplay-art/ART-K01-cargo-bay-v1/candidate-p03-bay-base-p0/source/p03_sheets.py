# K-01 P03 bay base candidate: labelled pairs (labels in a strip OUTSIDE the frames) and the x3 crop sheet incl. the ordinary-client capture.
# Usage: python p03_sheets.py <render dir> <capture 720 png> <out views dir>
import sys, os, shutil, json, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
RD, CAP, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
FT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 20); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 17)
SRC = 'Blender Cycles CPU（freight-art-v132 货舱场景，满载 8/8U，同机位 / 同灯 / 同曝光 AgX 0.5，32 采样）'
for cam, title in (('aisle', 'MAIN727 通道原机位（Circuit16 aisle：X −200, Y 30, Z 166, FOV 76）'), ('corner', '人眼高度俯看端角（站在通道边，眼高 166 cm）')):
    a, b = [os.path.join(RD, '%s_%s_720.png' % (cam, v)) for v in ('before', 'after')]
    shutil.copyfile(a, os.path.join(OUT, 'K01P03_cpu_%s_before_720.png' % cam)); shutil.copyfile(b, os.path.join(OUT, 'K01P03_cpu_%s_after_720.png' % cam))
    A = Image.open(a).convert('RGB'); B = Image.open(b).convert('RGB'); P = Image.new('RGB', (A.width * 2 + 16, A.height + 72), (24, 24, 24)); P.paste(A, (0, 72)); P.paste(B, (A.width + 16, 72))
    d = ImageDraw.Draw(P); d.text((12, 6), 'CPU 预览 · 改前：现装 Berth3 支承梁 ×3 + 通道侧锁体 · ' + title, font=FT, fill=(230, 230, 230))
    d.text((A.width + 28, 6), 'CPU 预览 · 改后：P03 私有承载梁 + 端部限位座（模型预览，非实机）', font=FT, fill=(255, 200, 90))
    d.text((12, 38), '渲染来源：' + SRC, font=FS, fill=(190, 190, 190)); P.save(os.path.join(OUT, 'K01P03_%s_pair_720.png' % cam))
# x3 crop sheet: ordinary-client capture / CPU before / CPU after (aisle) and CPU before / after (corner)
BOX = (900, 530, 1130, 690); S = 3
cap = Image.open(CAP).convert('RGB').crop(BOX); cb = Image.open(os.path.join(RD, 'aisle_before_720.png')).convert('RGB').crop(BOX); ca = Image.open(os.path.join(RD, 'aisle_after_720.png')).convert('RGB').crop(BOX)
w, h = (BOX[2] - BOX[0]) * S, (BOX[3] - BOX[1]) * S
BOX2 = (420, 120, 760, 420); S2 = 2; w2, h2 = (BOX2[2] - BOX2[0]) * S2, (BOX2[3] - BOX2[1]) * S2
kb = Image.open(os.path.join(RD, 'corner_before_720.png')).convert('RGB').crop(BOX2); ka = Image.open(os.path.join(RD, 'corner_after_720.png')).convert('RGB').crop(BOX2)
W = max(3 * w + 40, 2 * w2 + 30); H = 40 + 30 + h + 40 + 30 + h2 + 20
sh = Image.new('RGB', (W, H), (24, 24, 24)); d = ImageDraw.Draw(sh)
d.text((10, 8), '局部放大（最近邻）· 通道原机位 720p 右下 ×3 / 端角视图 ×2 · 只为核对，验收以原大全帧为准', font=FT, fill=(235, 235, 235))
y = 40
for i, (im, lab) in enumerate(((cap, 'Circuit16 普通客户端原图（现装，实机）'), (cb, 'CPU 预览 · 改前'), (ca, 'CPU 预览 · 改后'))):
    x = 10 + i * (w + 10); d.text((x, y), lab, font=FS, fill=(200, 200, 200)); sh.paste(im.resize((w, h), Image.NEAREST), (x, y + 26))
y += 30 + h + 40
for i, (im, lab) in enumerate(((kb, '端角视图 · CPU 预览 · 改前'), (ka, '端角视图 · CPU 预览 · 改后'))):
    x = 10 + i * (w2 + 10); d.text((x, y), lab, font=FS, fill=(200, 200, 200)); sh.paste(im.resize((w2, h2), Image.NEAREST), (x, y + 26))
sh.save(os.path.join(OUT, 'K01P03_crops.png'))
# native-size change counts
rep = {}
for cam in ('aisle', 'corner'):
    x = np.asarray(Image.open(os.path.join(RD, '%s_before_720.png' % cam)).convert('RGB')).astype(int); z = np.asarray(Image.open(os.path.join(RD, '%s_after_720.png' % cam)).convert('RGB')).astype(int)
    dd = np.abs(x - z).max(2); ys, xs = np.nonzero(dd > 24)
    rep[cam] = {'over8': int((dd > 8).sum()), 'over24': int((dd > 24).sum()), 'bboxOver24': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None,
                'md5': {v: hashlib.md5(open(os.path.join(RD, '%s_%s_720.png' % (cam, v)), 'rb').read()).hexdigest() for v in ('before', 'after')}}
rep['capture'] = {'path': CAP, 'sha256': hashlib.sha256(open(CAP, 'rb').read()).hexdigest()}
json.dump(rep, open(os.path.join(OUT, '..', 'render-diff.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P03_SHEETS', json.dumps(rep, ensure_ascii=False))
