# MAIN681 same-camera occlusion / read sheet (Claude, annotated, review only): berth-wide 720p window crop - real frame, single-grey before / after
# (CPU), role map of the after geometry - with per-role visible pixels and mean luminance in the single-grey after frame.
# Usage: python d1_occlusion.py <work dir> <real png> <out png> <out json>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W_, REAL, OUTP, OUTJ = sys.argv[1:5]
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 17)
R = json.load(open(os.path.join(W_, 'roles.json'))); X0, Y0, X1, Y1 = R['box']; G = np.array(R['grid'])
gb = np.asarray(Image.open(os.path.join(W_, 'grey', 'grey_berth-wide_before_720.png')).convert('RGB'), float); ga = np.asarray(Image.open(os.path.join(W_, 'grey', 'grey_berth-wide_after_720.png')).convert('RGB'), float)
L = lambda im: im @ [0.2126, 0.7152, 0.0722]; La = L(ga)[Y0:Y1, X0:X1]; Lb = L(gb)[Y0:Y1, X0:X1]
stats = {r: {'px': int((G == r).sum()), 'meanLumAfter': round(float(La[G == r].mean()), 1)} for r in ('wall', 'frame', 'reveal', 'blind', 'screen', 'console', 'room') if (G == r).any()}
stats['wallBefore(meanLum, window box)'] = round(float(Lb.mean()), 1); win = np.isin(G, ['frame', 'reveal', 'blind', 'screen', 'console', 'room']); stats['openingAll'] = {'px': int(win.sum()), 'meanLumAfter': round(float(La[win].mean()), 1), 'wallAround': round(float(La[G == 'wall'].mean()), 1)}
json.dump(stats, open(OUTJ, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
col = {'frame': (255, 200, 0), 'reveal': (255, 120, 0), 'blind': (0, 220, 255), 'screen': (0, 255, 120), 'console': (0, 150, 60), 'room': (190, 80, 255)}
Z = 8; w, h = X1 - X0, Y1 - Y0
real = Image.open(REAL).convert('RGB').crop((X0, Y0, X1, Y1)); gbI = Image.fromarray(gb.astype(np.uint8)).crop((X0, Y0, X1, Y1)); gaI = Image.fromarray(ga.astype(np.uint8)).crop((X0, Y0, X1, Y1))
rm = np.zeros((h, w, 3), np.uint8) + 40
for k, c in col.items(): rm[G == k] = c
rmI = Image.fromarray(rm)
SH = Image.new('RGB', (4 * (w * Z + 16) + 20, 60 + h * Z + 20 + h + 40 + 190), (245, 245, 242)); d = ImageDraw.Draw(SH)
d.text((20, 10), 'MAIN681 值班舱观察窗 · berth-wide 720p 同机位（CPU 单灰样段，标注仅供审阅）· 上：8 倍最近邻；下：原大 1 倍', fill=(20, 20, 20), font=F)
for j, (im, lab) in enumerate(((real, '现装原图'), (gbI, '单灰 · 前'), (gaI, '单灰 · 后（开窗）'), (rmI, '后：各部件可见像素'))):
    x = 20 + j * (w * Z + 16); SH.paste(im.resize((w * Z, h * Z), Image.NEAREST), (x, 60)); SH.paste(im, (x, 60 + h * Z + 12)); d.text((x + w + 10, 60 + h * Z + 12), lab, fill=(30, 30, 30), font=FS)
y = 60 + h * Z + 20 + h + 30
T = ['开口 7.2 × 2.2 m（MAIN682 选址，站点 X −68，Y 84.4–91.6，Z 11.9–14.1）：原大约 24 × 11 px，横向约 3.3 px/m；墙厚侧壁 35 cm、内收窗框 20 cm、2 m 深小室。',
     '可见像素（几何）：窗框 %d、侧壁 %d、遮光板 %d、斜面屏 %d、台身 %d、室内 %d。' % tuple(stats.get(k, {'px': 0})['px'] for k in ('frame', 'reveal', 'blind', 'screen', 'console', 'room')),
     '单灰后图亮度：开口整体 %.1f，周围墙面 %.1f；遮光板 %.1f、斜面屏 %.1f、台身 %.1f、室内 %.1f。' % (stats['openingAll']['meanLumAfter'], stats['openingAll']['wallAround'], stats['blind']['meanLumAfter'], stats['screen']['meanLumAfter'], stats['console']['meanLumAfter'], stats['room']['meanLumAfter']),
     '读法：原大只是一条比墙暗的横槽，内景各件亮度挤在几个码值内，值班台与遮光板只有放大才分得出 → 按简报以本图收口。',
     '原因：洞室光几乎无方向（MAIN616 实测），窗内只靠开口进光；相机比窗高约 26 m、俯角约 5.6°，台面低于窗台的部分被窗台挡住。']
for i, t in enumerate(T): d.text((20, y + i * 30), t, fill=(150, 30, 20), font=FS)
SH.save(OUTP); print('SHEET_OK', json.dumps(stats, ensure_ascii=False))
