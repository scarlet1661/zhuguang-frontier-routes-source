# MAIN680 locator (Claude, annotated, review only): the haven-glass 720p door crop at native 1x and 6x with the visible owners (ray-cast idmap), the
# jamb's visible top z 231.5, the hidden lintel-jamb junction (BoardingReturn2 meeting BoardingJamb1, x -114..-89, y 321..349, z 257..276) projected and
# drawn dashed, the engineering points and the trial's composite crop. Usage: python d1_locator.py <work dir> <real png> <out png>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W_, REAL, OUT = sys.argv[1:4]
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 17)
E = np.array([1266.193, 2310.751, 515.188]); P_, Y_ = math.radians(-8.435337), math.radians(-120.825222)
FW = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); RT = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); UP = np.array([-math.sin(P_) * math.cos(Y_), -math.sin(P_) * math.sin(Y_), math.cos(P_)]); FPX = 640 / math.tan(math.radians(38))
def pj(p):
    d = np.asarray(p, float) - E; z = d @ FW; return 640 + d @ RT / z * FPX, 360 - d @ UP / z * FPX
I = np.load(os.path.join(W_, 'sv', 'idmap.npz')); N = I['NAME']; X0, Y0, X1, Y1 = I['box']; VIS = json.load(open(os.path.join(W_, 'visibility.json'), encoding='utf-8'))
real = Image.open(REAL).convert('RGB'); box = (548, 308, 662, 425); Z = 6; w, h = box[2] - box[0], box[3] - box[1]
big = real.crop(box).resize((w * Z, h * Z), Image.NEAREST).convert('RGBA'); ov = Image.new('RGBA', big.size, (0, 0, 0, 0)); g = ImageDraw.Draw(ov)
col = {'part_02477': (255, 60, 60, 110), 'part_01127': (255, 230, 0, 150), 'part_01138': (190, 80, 255, 70), 'part_01126': (60, 200, 255, 90), 'part_01121': (0, 220, 90, 110)}
for y in range(box[1], box[3]):
    for x in range(box[0], box[2]):
        if Y0 <= y < Y1 and X0 <= x < X1:
            k = N[y - Y0, x - X0]
            if k in col: g.rectangle([(x - box[0]) * Z, (y - box[1]) * Z, (x - box[0] + 1) * Z - 1, (y - box[1] + 1) * Z - 1], fill=col[k])
big = Image.alpha_composite(big, ov).convert('RGB'); d = ImageDraw.Draw(big)
P = lambda p: ((pj(p)[0] - box[0]) * Z, (pj(p)[1] - box[1]) * Z)
cube = [[x, y, z] for x in (-114, -89) for y in (321, 349) for z in (257, 276)]; pts = [P(c) for c in cube]
for a, b in ((0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)):
    pa, pb = np.array(pts[a]), np.array(pts[b])
    for k in range(0, 10, 2): d.line([tuple(pa + (pb - pa) * k / 10), tuple(pa + (pb - pa) * (k + 1) / 10)], fill=(255, 255, 255), width=2)
la, lb = P([-112, 349, 231.5]), P([-89, 349, 231.5]); d.line([la, lb], fill=(0, 255, 120), width=3)
for q in ([-112, 410, 263], [112, 410, 263]):
    x, y = P(q)
    if 0 <= x < big.size[0]: d.ellipse([x - 6, y - 6, x + 6, y + 6], outline=(255, 140, 0), width=3)
c0 = Image.open(os.path.join(W_, 'cmp', 'haven-glass_after_720.png')).convert('RGB').crop(box)
SH = Image.new('RGB', (w * Z + 40 + 560, h * Z + 120), (245, 245, 242)); dd = ImageDraw.Draw(SH)
dd.text((20, 10), 'MAIN680 红隼登船口门楣 / 门柱交接 · 定位图（启明港 haven-glass 720p，标注仅供审阅）', fill=(20, 20, 20), font=F)
SH.paste(big, (20, 48)); SH.paste(real.crop(box), (w * Z + 40, 48)); dd.text((w * Z + 40 + w + 10, 48), '原图 1 倍', fill=(30, 30, 30), font=FS)
SH.paste(c0, (w * Z + 40, 48 + h + 30)); dd.text((w * Z + 40 + w + 10, 48 + h + 30), '试做牛腿 1 倍（CPU 比值合成）', fill=(30, 30, 30), font=FS)
T = ['红 = 门眉 Hull_DoorBrow 720 px；黄 = 上返边 BoardingReturn2 仅 120 px（4 px 高细条）；',
     '紫 = 气闸圈 Finish_blue_dark 1396 px（读作完整门框）；蓝 = 侧壁 BoardingReturn1；绿 = 门柱 BoardingJamb1 正面。',
     '绿线 = 门柱可见上限 z 231.5 cm；白虚线框 = 真实交接处（返边落在门柱上，z 257–276），',
     '  被气闸圈顶梁与门眉完全遮住；+x 门柱 BoardingJamb-1 不可见（0 px）；橙圈 = 工程两端定位点。',
     '试做：同材质承托牛腿只露出侧壁上端约 195 px，读作一块亮斑，且须伸入门眉 / 主壳才能托到返边 → 收口。']
ty = h * Z + 120 - 0
SH2 = Image.new('RGB', (SH.size[0], SH.size[1] + 150), (245, 245, 242)); SH2.paste(SH, (0, 0)); d2 = ImageDraw.Draw(SH2)
for i, t in enumerate(T): d2.text((20, SH.size[1] - 60 + i * 28), t, fill=(150, 30, 20), font=FS)
SH2.save(OUT); print('LOCATOR_OK', SH2.size)
