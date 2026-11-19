# MAIN669 review sheet + section (Claude, annotated, review only). Sheet: silhouette / grey / lit, before and after, native 1x and 5x nearest, with the
# notch measures. Section: vertical plane through the eye and the image column of the deepest cut point: old surface (= old collision) vs the new display
# surface, break faces A (front, short) / B (rear, long), deepest retreat. Usage: python f1_sheet.py <survey dir> <final dir> <views dir> <build report> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SV, FD, VD, BR, OUT = sys.argv[1:6]; os.makedirs(OUT, exist_ok=True)
S = json.load(open(os.path.join(SV, 'survey.json'))); cam = S['camera']; E = np.array(cam['eye']); FW, RT, UP = [np.array(x, float) for x in cam['basis']]; FPX = 640 / math.tan(math.radians(cam['fov'] / 2))
M = np.load(os.path.join(FD, 'after_mesh.npz')); W0, T0, V1, F1, LAB, DEEP = M['W0'], M['T0'], M['V'], M['F'], M['LAB'], M['DEEP']
NM = json.load(open(os.path.join(VD, 'notch-metrics.json'), encoding='utf-8')); REP = json.load(open(BR, encoding='utf-8')); FIN = json.load(open(os.path.join(FD, 'final.json')))
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18)
mpp = float(np.linalg.norm(DEEP - E)) / FPX                                     # metres per pixel at the notch
box = (395, 28, 450, 70); w, h = box[2] - box[0], box[3] - box[1]; Z = 5; colw = w + 10 + w * Z + 30
SH = Image.new('RGB', (max(1180, 30 + 2 * colw), 60 + 3 * (h * Z + 44) + 190), (245, 245, 242)); dr = ImageDraw.Draw(SH)
dr.text((20, 12), 'MAIN669 C00 右上缘临空缺口 · 2.04 km approach-far 720p · 每格：原大 1 倍 | 5 倍最近邻（仅说明）', fill=(20, 20, 20), font=F)
y = 52
for nm, title in (('silhouette', '纯黑剪影（任何命中为黑，天空为白）'), ('grey', '单灰几何（原图拟合主光，同曝光）'), ('approach-far', '原光照原材质（前=原图；后=同帧逐像素按明暗比重算，CPU 估算）')):
    dr.text((20, y), title, fill=(30, 30, 30), font=FS); y += 26
    for j, st in enumerate(('before', 'after')):
        im = Image.open(os.path.join(VD, 'c00_%s_%s_720.png' % (nm, st))).convert('RGB').crop(box); x = 20 + j * colw; SH.paste(im, (x, y)); SH.paste(im.resize((w * Z, h * Z), Image.NEAREST), (x + w + 10, y))
        dr.text((x, y + h + 4), '前' if st == 'before' else '后', fill=(30, 30, 30), font=FS)
    y += h * Z + 18
L = ['缺口投影：宽 %d px、最深 %d px（此处 1 px ≈ %.2f m，仅为投影，不是切深）。' % (NM['notchWidthPx'], NM['notchDepthPxMax'], mpp),
     '新增天空 %d px，范围 x %d–%d、y %d–%d。' % (NM['skyNewPx'], NM['skyBox'][0], NM['skyBox'][2], NM['skyBox'][1], NM['skyBox'][3]),
     '后侧断面 B（长，朝向相机 %.2f）：可见 %d px，平均亮度 %.0f（岩缘 %.0f，天空约 1）。' % (FIN['facesTowardCamera']['B'], NM['rearFaceB_px'], NM['meanLumAfter']['rearFaceB'], NM['meanLumAfter']['rimOriginalNearNotch']),
     '前侧断面 A（短，背向相机 %.2f）：本身不可见；它与原岩缘的交线在 B 前方，遮住 B 下部一段（%d 条像素边）。' % (FIN['facesTowardCamera']['A'], FIN['coverEdges'].get('rim_covers_B', 0)),
     '相对旧表面（= 保留的旧碰撞）最大退入 %.1f m。D03 未改。' % REP['cut']['maxRetreatFromOldSurfaceM']]
for i, t in enumerate(L): dr.text((20, y + 6 + i * 28), t, fill=(150, 30, 20), font=FS)
SH.save(os.path.join(OUT, 'review-sheet.png'))
# section through the deepest point's image column
q = DEEP - E; XS = 640 + (q @ RT) / (q @ FW) * FPX
dirp = lambda px, py: FW + RT * ((px - 640) / FPX) - UP * ((py - 360) / FPX)
pn = np.cross(dirp(XS, 0), dirp(XS, 720)); pn /= np.linalg.norm(pn); ax = np.cross(pn, FW); ax /= np.linalg.norm(ax)
if ax @ UP < 0: ax = -ax
fw2 = np.cross(ax, pn)
if (W0.mean(0) - E) @ fw2 < 0: fw2 = -fw2
def cut(TRI):
    out = []
    for t in TRI:
        d = (t - E) @ pn; pts = [t[i] + (t[(i + 1) % 3] - t[i]) * (d[i] / (d[i] - d[(i + 1) % 3])) for i in range(3) if d[i] * d[(i + 1) % 3] < 0]
        out.append([[(p - E) @ fw2, (p - E) @ ax] for p in pts] if len(pts) == 2 else None)
    return out
SB = [s for s in cut(W0[T0]) if s]; SA = cut(V1[F1])
dq = [(DEEP - E) @ fw2, (DEEP - E) @ ax]
pts = np.array([p for s in SB for p in s]); cx, cy = dq; R_ = 70.0                       # zoom: 140 m box around the deepest point
WI, HI = 1300, 980; sc = (HI - 300) / (2 * R_); P = lambda p: (WI / 2 + (p[0] - cx) * sc, 120 + (HI - 300) / 2 - (p[1] - cy) * sc)
im = Image.new('RGB', (WI, HI), (250, 250, 248)); d2 = ImageDraw.Draw(im)
for s in SB: d2.line([P(s[0]), P(s[1])], fill=(160, 160, 160), width=5)
col = {0: (40, 40, 40), 1: (200, 60, 40), 2: (40, 110, 200)}
for s, k in zip(SA, LAB):
    if s: d2.line([P(s[0]), P(s[1])], fill=col[int(k)], width=3 if k == 0 else 4)
px, py = P(dq); d2.ellipse([px - 7, py - 7, px + 7, py + 7], outline=(0, 150, 60), width=3)
# eye direction arrow (towards the camera = -x in this plot)
d2.line([(60, 200), (160, 200)], fill=(0, 0, 0), width=2); d2.polygon([(160, 194), (172, 200), (160, 206)], fill=(0, 0, 0)); d2.text((40, 210), '视线方向（相机在左侧 %.0f m）' % (np.linalg.norm(DEEP - E)), fill=(0, 0, 0), font=FS)
y0 = 120 + (HI - 300) / 2 + R_ * sc; d2.line([(WI / 2 - 50 * sc / 2, y0 + 30), (WI / 2 + 50 * sc / 2, y0 + 30)], fill=(0, 0, 0), width=2); d2.text((WI / 2 - 20, y0 + 36), '50 m', fill=(0, 0, 0), font=FS)
d2.text((20, 14), 'MAIN669 C00 缺口剖面：过相机、沿 720p 第 %.0f 列的竖直面（纵轴=画面向上，单位 m，等比例，局部 140 m）' % XS, fill=(20, 20, 20), font=F)
d2.text((20, 50), '灰粗线=原岩体表面（即保留的旧碰撞）  黑=未改面  红=前侧断面 A（短，背向相机）  蓝=后侧断面 B（长，朝向相机）  绿圈=最深切点', fill=(20, 20, 20), font=FS)
d2.rectangle([0, HI - 120, WI, HI], fill=(250, 250, 248)); d2.rectangle([0, 0, WI, 90], fill=(250, 250, 248))
d2.text((20, 14), 'MAIN669 C00 缺口剖面：过相机、沿 720p 第 %.0f 列的竖直面（横轴=视线深度，纵轴=画面向上，单位 m，等比例）' % XS, fill=(20, 20, 20), font=F)
d2.text((20, 50), '灰粗线=原岩体表面（即保留的旧碰撞）  黑=未改面  红=前侧断面 A（短，背向相机）  蓝=后侧断面 B（长，朝向相机）  绿圈=最深切点', fill=(20, 20, 20), font=FS)
d2.text((20, HI - 110),'最深切点距旧表面（旧碰撞）%.1f m（三维最近距离）；楔形参数：切深 d %.0f m，前片半角 %.0f°、后片 %.0f°，楔轴沿岩缘切向斜 %.0f°。' % (REP['cut']['maxRetreatFromOldSurfaceM'], FIN['cand']['d'], FIN['cand']['bA'], FIN['cand']['bB'], FIN['cand']['theta']), fill=(150, 30, 20), font=FS)
d2.text((20, HI - 80), '画面投影：缺口宽 %d px、深 %d px（1 px ≈ %.2f m）。剖面只截到经过该列的部分断面，另一侧在别的列。' % (NM['notchWidthPx'], NM['notchDepthPxMax'], mpp), fill=(150, 30, 20), font=FS)
im.save(os.path.join(OUT, 'c00-notch-section.png')); print('SHEET_OK', round(XS, 1), round(mpp, 3))
