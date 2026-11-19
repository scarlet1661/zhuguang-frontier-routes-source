# MAIN675 section + breakpoint sheet (Claude, annotated, review only). Section: plane x = -171 (the cutter axis, contact, lip and chute centre line):
# rock (north wall, floor) cut lines, the greybox cut by the plane (base, turret, cutter body / crown, chute, pocket), the two boom segments projected,
# the camera sight line through the contact. Sheet: before / after native 1x and 6x crops with the three reads marked and the breakpoint stated.
# Usage: python d1_section_sheet.py <ev dir> <cmp dir> <survey json> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
EV, CM, SVJ, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18)
P = np.load(os.path.join(EV, 'parts.npz'), allow_pickle=True); V, Fa, ROLE = P['V'], P['F'], P['ROLE']; SEC = json.load(open(os.path.join(EV, 'rock-section-x-170.987.json'))); XS = -170.987   # 1.3 cm off the vertex plane
S = json.load(open(SVJ)); E = np.array(S['camera']['eye']); CON = np.array([-171.0, 115.943, 6.0]); nW = np.array(S['anchors']['cuttingHeadContact']['normal'])
v = (E - CON) / np.linalg.norm(E - CON); ang = math.degrees(math.acos(abs(nW @ v) / np.linalg.norm(nW))); dist = float(np.linalg.norm(E - CON))
FPX = 640 / math.tan(math.radians(26)); pxm = FPX / dist
# --- section
WI, HI = 1400, 900; y0, y1, z0, z1 = 96.0, 121.0, -7.0, 10.0; sc = min((WI - 160) / (y1 - y0), (HI - 260) / (z1 - z0))
Pp = lambda y, z: (80 + (y - y0) * sc, 130 + (z1 - z) * sc)
im = Image.new('RGB', (WI, HI), (250, 250, 248)); d = ImageDraw.Draw(im)
for nm, col in (('North wall - quarry to mouth', (120, 120, 120)), ('foundation574/rock00', (150, 150, 150))):
    for s in SEC[nm]: d.line([Pp(*s[0]), Pp(*s[1])], fill=col, width=4)
colr = {'base': (40, 40, 40), 'turret': (200, 150, 40), 'pinseat': (40, 40, 40), 'pin': (40, 40, 40), 'boom1': (200, 150, 40), 'boom2': (200, 150, 40), 'knuckle': (40, 40, 40), 'wrist': (40, 40, 40),
        'cutterBody': (200, 150, 40), 'pickCrown': (20, 20, 20), 'picks': (20, 20, 20), 'chute': (70, 90, 110), 'pocket': (200, 150, 40), 'pocketLegs': (40, 40, 40)}
for i, t in enumerate(Fa):                                              # exact cut by x = -171
    p = V[t]; dx = p[:, 0] - XS; pts = [p[a] + (p[(a + 1) % 3] - p[a]) * (dx[a] / (dx[a] - dx[(a + 1) % 3])) for a in range(3) if dx[a] * dx[(a + 1) % 3] < 0]
    if len(pts) == 2: d.line([Pp(pts[0][1], pts[0][2]), Pp(pts[1][1], pts[1][2])], fill=colr[str(ROLE[i])], width=3)
for a, b in (([-171.0, 101.0, -2.609], [-178.0, 104.0, 4.0]), ([-178.0, 104.0, 4.0], [-171.0, 113.343, 6.0])):   # boom axes projected (dashed)
    for k in range(20):
        if k % 2: continue
        p0 = np.array(a) + (np.array(b) - np.array(a)) * k / 20; p1 = np.array(a) + (np.array(b) - np.array(a)) * (k + 1) / 20; d.line([Pp(p0[1], p0[2]), Pp(p1[1], p1[2])], fill=(200, 150, 40), width=2)
sd = -v; t0 = 9.0; pa = CON - sd * t0; d.line([Pp(pa[1], pa[2]), Pp(CON[1], CON[2])], fill=(0, 120, 220), width=2)   # sight line toward the contact (y-z projection)
cx, cy = Pp(CON[1], CON[2]); d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], outline=(220, 30, 30), width=3)
for q, lab in (((115.472, 3.2), '唇缘 z 3.2'), ((108.4, 1.6), '导槽下端 z 1.6')):
    x_, y_ = Pp(*q); d.ellipse([x_ - 5, y_ - 5, x_ + 5, y_ + 5], fill=(0, 150, 60)); d.text((x_ + 8, y_ - 4), lab, fill=(0, 110, 40), font=FS)
d.line([Pp(115.6, 4.9), Pp(115.6, 3.35)], fill=(0, 150, 60), width=2); d.polygon([Pp(115.45, 3.6), Pp(115.75, 3.6), Pp(115.6, 3.3)], fill=(0, 150, 60))
d.rectangle([0, 0, WI, 118], fill=(250, 250, 248)); d.rectangle([0, HI - 150, WI, HI], fill=(250, 250, 248))
d.text((20, 12), 'MAIN675 取料头剖面：站点 x = −171 m 竖直面（切削头轴线、咬岩点、唇缘与导槽中线所在面；横轴 y，纵轴 z，单位 m，等比例）', fill=(20, 20, 20), font=F)
d.text((20, 48), '灰=北墙 / 地面岩（剖线）  黑=底座、销座、肘节、腕环、截齿冠  赭=回转台、机身、接料斗  蓝灰=导槽  虚线=两段力臂轴线投影（不在本面）', fill=(20, 20, 20), font=FS)
d.text((20, 78), '红圈=咬岩点 (−171, 115.94, 6)  蓝线=该点到相机的视线（投影）  绿=落料：机身下沿 z 4.95 → 唇缘 z 3.2 → 导槽 → 斗口', fill=(20, 20, 20), font=FS)
L = ['接触关系：截齿冠前端越过咬岩点 0.5 m 埋入北墙；该处墙面法线与视线夹角 %.1f°，接触边落在视线方向上，画面里看不到"岩面挡住切削头"的边。' % ang,
     '距相机 %.0f m，1 m ≈ %.1f px：切削头约 10 px，截齿冠只剩 1 px 宽深色竖线；机身赭色亮度 32–36 与岩面约 35 相同（工程色块实测），无接触阴影。' % (dist, pxm),
     '落料：机身下沿到唇缘 1.75 m（约 %.0f px），唇缘到导槽下端 7.1 m 斜面、落差 1.6 m；臂 / 头到导槽净距 1.41 m，到斗口 3.0 m。' % (1.75 * pxm)]
for i, t in enumerate(L): d.text((20, HI - 140 + i * 30), t, fill=(150, 30, 20), font=FS)
d.line([Pp(98, 8.5), Pp(103, 8.5)], fill=(0, 0, 0), width=2); d.text((Pp(98, 8.5)[0], Pp(98, 8.5)[1] + 4), '5 m', fill=(0, 0, 0), font=FS)
im.save(os.path.join(OUT, 'pickup-section-x-171.png'))
# --- breakpoint sheet
b = Image.open(os.path.join(CM, 'berth-wide_before_720.png')).convert('RGB'); a = Image.open(os.path.join(CM, 'berth-wide_after_720.png')).convert('RGB')
box = (740, 135, 870, 225); w, h = box[2] - box[0], box[3] - box[1]; Z = 6
SH = Image.new('RGB', (40 + 2 * w * Z + 40, 60 + h + 20 + h * Z + 170), (245, 245, 242)); dd = ImageDraw.Draw(SH)
dd.text((20, 12), 'MAIN675 贴岩取料头 · berth-wide 720p 同机位同曝光（后图为按工程色块实测的 CPU 合成）· 上：原大 1 倍；下：6 倍最近邻（仅说明）', fill=(20, 20, 20), font=F)
for j, (im_, lab) in enumerate(((b, '前（原图）'), (a, '后'))):
    x = 20 + j * (w * Z + 40); c = im_.crop(box); SH.paste(c, (x, 52)); dd.text((x + w + 12, 52), lab, fill=(30, 30, 30), font=FS)
    big = c.resize((w * Z, h * Z), Image.NEAREST)
    if j == 1:
        g = ImageDraw.Draw(big); mk = lambda px, py, r, col: g.ellipse([(px - box[0]) * Z - r, (py - box[1]) * Z - r, (px - box[0]) * Z + r, (py - box[1]) * Z + r], outline=col, width=3)
        mk(777.5, 162.5, 34, (230, 40, 40)); mk(826.6, 204, 40, (40, 200, 90)); mk(795, 182, 46, (40, 200, 90))
        g.text(((777.5 - box[0]) * Z - 60, (162.5 - box[1]) * Z - 70), '断点：咬岩接触边', fill=(255, 80, 80), font=FS)
        g.text(((826.6 - box[0]) * Z - 40, (204 - box[1]) * Z + 44), '臂座 可辨', fill=(90, 230, 120), font=FS); g.text(((795 - box[0]) * Z + 30, (182 - box[1]) * Z + 30), '接料口 可辨', fill=(90, 230, 120), font=FS)
    SH.paste(big, (x, 52 + h + 20))
yy = 52 + h + 20 + h * Z + 12
T = ['可辨：底座（深色，105 px）与力臂经深色销座相接；导槽（深色，194 px）落入赭色斗口（284 px），未被机臂遮挡。',
     '断点（收口原因）：咬岩接触边。北墙在该处几乎正对相机（法线与视线夹角 %.1f°），截齿冠只呈 1 px 深色竖线，' % ang,
     '  机身与岩面亮度相同，看不出切削头是咬进岩面还是悬在岩面前；不交 FBX、可编辑源、放置变换与回退。']
for i, t in enumerate(T): dd.text((20, yy + i * 30), t, fill=(150, 30, 20), font=FS)
SH.save(os.path.join(OUT, 'pickup-breakpoint-sheet.png'))
json.dump({'wallNormalVsSightDeg': round(ang, 2), 'distanceM': round(dist, 1), 'pxPerM': round(pxm, 2)}, open(os.path.join(OUT, 'contact-geometry.json'), 'w'), indent=1); print('SHEET_OK', round(ang, 2), round(dist, 1), round(pxm, 2))
