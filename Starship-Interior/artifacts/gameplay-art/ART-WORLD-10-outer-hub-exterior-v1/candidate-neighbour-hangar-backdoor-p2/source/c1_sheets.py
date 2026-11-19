# MAIN654 sheets: (1) same-camera 720p pair from the short bridge (captions outside the images); (2) section along the passage (cut at y 65, looking north)
# with the clear opening, threshold, reveal and a 1.8 m person / loaded cargo rover for scale, plus a plan cut at z -1.5 (deck + 0.55) for the backup check
# of the outside corner and parapet ends.   Usage: python c1_sheets.py <scene dir> <P0 dir> <P1 dir> <r1 dir> <render dir> <out dir>
import os, sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
SCN, HG, GL, R1, RN, OUT = sys.argv[1:7]; os.makedirs(OUT, exist_ok=True); F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
REP = json.load(open(os.path.join(R1, 'door-report.json'), encoding='utf-8')); RR = json.load(open(os.path.join(RN, 'render-report.json'), encoding='utf-8'))
b, a = Image.open(os.path.join(RN, 'BD_bridge-eye_before.png')).convert('RGB'), Image.open(os.path.join(RN, 'BD_bridge-eye_after.png')).convert('RGB')
sh = Image.new('RGB', (1280 * 2 + 24, 720 + 92), (18, 24, 28)); d = ImageDraw.Draw(sh); sh.paste(b, (0, 86)); sh.paste(a, (1304, 86))
d.text((10, 8), '短桥人眼（桥面站端 x −104.5、桥中线 y 65，眼高 1.60 m，向西看进库内，水平视角 76°）· 720p 原大 · CPU 同机位同光照（WORLD-04 预览太阳）', font=F(21), fill=(240, 240, 240))
d.text((6, 52), 'CPU 前：P0 后墙实墙 + P1 外观门板', font=F(18), fill=(220, 220, 220)); d.text((1310, 52), 'CPU 后：4 × 4 m 门洞 + 两面深色门框（合成预览，非实拍）', font=F(18), fill=(255, 200, 120))
sh.save(os.path.join(OUT, 'pair_bridge-eye_720.png'))
# ---------------------------------------------------------------- geometry
pv = np.array(json.load(open(os.path.join(HG, 'layout.json'), encoding='utf-8'))['pivotSiteM']); Pm = np.array([[0.0, 1, 0], [1, 0, 0], [0, 0, 1]])
def tris(npz, skip=()): Z = np.load(npz); ns = sorted({k.split('__')[0] for k in Z.files}); return np.concatenate([(Z[n + '__V'][Z[n + '__F']] @ Pm.T) / 100.0 + pv for n in ns if n not in skip])
A1 = np.concatenate([tris(os.path.join(R1, 'hg', 'parts.npz')), tris(os.path.join(R1, 'gl', 'parts.npz'))]); A0 = np.concatenate([tris(os.path.join(HG, 'parts.npz')), tris(os.path.join(GL, 'parts.npz'))])
Zs = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); BT = Zs['b_tris'] / 100.0; near = (BT[:, :, 0].min(1) < -95) & (BT[:, :, 0].max(1) > -120); BT = BT[near]
def cut(T, ax, v):
    segs = []
    for t in T:
        s = t[:, ax] - v
        if (s > 1e-9).all() or (s < -1e-9).all(): continue
        pts = []
        for i in range(3):
            p, q = t[i], t[(i + 1) % 3]; sp, sq = s[i], s[(i + 1) % 3]
            if abs(sp) < 1e-9: pts.append(p)
            if sp * sq < -1e-18: pts.append(p + (q - p) * sp / (sp - sq))
        if len(pts) >= 2: segs.append((pts[0], pts[1]))
    return segs
op = REP['opening']; DECK = op['zM'][0]; HEAD = op['zM'][1]
# ---------------------------------------------------------------- section (x right = toward the station, z up)
S = 60.0; X0, X1, Z0, Z1 = -118.5, -100.5, -4.2, 12.9; W, H = int((X1 - X0) * S), int((Z1 - Z0) * S)
im = Image.new('RGB', (W, H), (24, 28, 32)); d = ImageDraw.Draw(im, 'RGBA'); Q = lambda x, z: ((x - X0) * S, (Z1 - z) * S)
for p, q in cut(BT, 1, 65.0): d.line([Q(p[0], p[2]), Q(q[0], q[2])], fill=(120, 130, 140), width=2)
for p, q in cut(A0, 1, 65.0): d.line([Q(p[0], p[2]), Q(q[0], q[2])], fill=(255, 90, 90, 150), width=2)
for p, q in cut(A1, 1, 65.0): d.line([Q(p[0], p[2]), Q(q[0], q[2])], fill=(235, 235, 235), width=3)
d.rectangle([Q(op['innerFrameFaceX'], HEAD), Q(op['outerFrameFaceX'], DECK)], fill=(120, 200, 255, 50), outline=(120, 200, 255), width=2)
def person(x):
    d.ellipse([Q(x - 0.12, DECK + 1.80), Q(x + 0.12, DECK + 1.56)], outline=(140, 240, 140), width=3); d.line([Q(x, DECK + 1.56), Q(x, DECK + 0.85)], fill=(140, 240, 140), width=3)
    d.line([Q(x, DECK + 0.85), Q(x - 0.2, DECK)], fill=(140, 240, 140), width=3); d.line([Q(x, DECK + 0.85), Q(x + 0.2, DECK)], fill=(140, 240, 140), width=3); d.line([Q(x - 0.3, DECK + 1.2), Q(x + 0.3, DECK + 1.2)], fill=(140, 240, 140), width=3)
person(-108.0); d.rectangle([Q(-115.6, DECK + 0.28), Q(-114.4, DECK)], outline=(255, 170, 90), width=3); d.rectangle([Q(-115.54, DECK + 1.46), Q(-114.46, DECK + 0.14)], outline=(255, 170, 90), width=2)
f13, f15 = F(15), F(17)
def dim_v(x, z0, z1, t, col=(255, 230, 140)):
    d.line([Q(x, z0), Q(x, z1)], fill=col, width=2); [d.line([Q(x - 0.12, z), Q(x + 0.12, z)], fill=col, width=2) for z in (z0, z1)]; d.text(Q(x + 0.15, (z0 + z1) / 2 + 0.2), t, font=f15, fill=col)
def dim_h(z, x0, x1, t, col=(255, 230, 140), dz=0.55):
    d.line([Q(x0, z), Q(x1, z)], fill=col, width=2); [d.line([Q(x, z - 0.12), Q(x, z + 0.12)], fill=col, width=2) for x in (x0, x1)]; d.text(Q(min(x0, x1), z + dz), t, font=f15, fill=col)
dim_v(-111.5, DECK, HEAD, '净高 %.2f' % REP['narrowestClearHeightM']['value']); dim_h(-3.3, op['innerFrameFaceX'], op['outerFrameFaceX'], '洞口进深 %.2f（墙 1.00 + 门框）' % op['revealDepthM'], dz=-0.15)
dim_v(-113.3, DECK, 9.95, '库内净高 12.00', (200, 200, 200))
d.text(Q(-117.8, DECK + 0.55), '库内地面 −2.05（P0 地坪延伸到 x −111）', font=f13, fill=(220, 220, 220)); d.text(Q(-110.3, DECK + 0.55), '短桥桥面 −2.05', font=f13, fill=(220, 220, 220))
d.text(Q(-111.95, DECK - 0.25), '门槛高差 %.2f m（x −111 处对接，同一平面）' % REP['thresholdStepM'], font=f15, fill=(255, 230, 140))
d.text(Q(-117.8, DECK + 2.0), '搬运车 + 四件装货盘', font=f13, fill=(255, 190, 120)); d.text(Q(-117.8, DECK + 1.6), '顶高约 1.46 m', font=f13, fill=(255, 190, 120))
d.text(Q(-108.6, DECK + 2.3), '人 1.80 m', font=f13, fill=(160, 240, 160)); d.text(Q(-104.2, 9.9), 'DeckNorth', font=f13, fill=(150, 160, 170))
d.text(Q(-117.8, 12.75), '剖面 y = 65（沿通行方向，向北看）· 白 = 改后，红 = 改前（P0 实墙 + P1 门板），灰 = 现装站体', font=F(18), fill=(240, 240, 240))
d.text(Q(-117.8, 12.15), '蓝框 = 4 × 4 m 净空棱柱：无任何三角面进入（现装站体、P0r1、P1r1 全部检查）', font=f15, fill=(150, 210, 255))
SEC = im
# ---------------------------------------------------------------- plan cut at z = -1.5 (deck + 0.55), x right, +y down as the other 北辰 plans
S2 = 48.0; PX0, PX1, PY0, PY1 = -116.5, -101.5, 58.5, 77.0; W2, H2 = int((PX1 - PX0) * S2), int((PY1 - PY0) * S2)
pl = Image.new('RGB', (W2, H2), (24, 28, 32)); e = ImageDraw.Draw(pl, 'RGBA'); Q2 = lambda x, y: ((x - PX0) * S2, (y - PY0) * S2)
for p, q in cut(BT, 2, -1.5): e.line([Q2(p[0], p[1]), Q2(q[0], q[1])], fill=(120, 130, 140), width=2)
for p, q in cut(A1, 2, -1.5): e.line([Q2(p[0], p[1]), Q2(q[0], q[1])], fill=(235, 235, 235), width=3)
for p, q in cut(A1, 2, 3.0): e.line([Q2(p[0], p[1]), Q2(q[0], q[1])], fill=(235, 235, 235, 70), width=1)
BO = REP['backupOutside']
def pdim_y(x, y0, y1, t, col=(255, 230, 140), dx=0.15):
    e.line([Q2(x, y0), Q2(x, y1)], fill=col, width=2); [e.line([Q2(x - 0.12, y), Q2(x + 0.12, y)], fill=col, width=2) for y in (y0, y1)]; e.text(Q2(x + dx, (y0 + y1) / 2 - 0.3), t, font=f15, fill=col)
pdim_y(-111.6, 63.0, 67.0, '门洞净宽 %.2f' % REP['narrowestClearWidthM']['value']); pdim_y(-105.5, 62.3, 67.7, '桥栏间净宽 %.2f' % BO['minWidthM'])
pdim_y(-110.3, 62.3, 63.0, '0.70', (255, 200, 120), 0.1); pdim_y(-110.3, 67.0, 67.7, '0.70', (255, 200, 120), 0.1)
e.text(Q2(-116.2, 59.0), '平面 z = −1.5（桥面 + 0.55，桥栏高度内），x 右，+y 下', font=F(18), fill=(240, 240, 240))
e.text(Q2(-116.2, 73.4), '桥栏端头在 x −111 贴墙，内侧面 y 62.3 / 67.7，', font=f13, fill=(255, 200, 120)); e.text(Q2(-116.2, 74.1), '比洞口两边各退 0.70 m，不缩窄通行；', font=f13, fill=(255, 200, 120))
e.text(Q2(-116.2, 74.8), '门框外缘到桥栏 %.2f m 的小凹角，留给工程决定是否收边。' % BO['outerFrameToParapetGapM'][0], font=f13, fill=(255, 200, 120))
e.text(Q2(-116.2, 75.5), '楼梯塔南面 y %.2f，在北桥栏外 %.2f m，不进桥面通道。' % (BO['towerSouthFaceY'], BO['towerBeyondParapetM']), font=f13, fill=(255, 200, 120))
e.text(Q2(-115.0, 64.7), '库内', font=f15, fill=(200, 200, 200)); e.text(Q2(-108.0, 64.7), '短桥', font=f15, fill=(200, 200, 200)); e.text(Q2(-109.6, 69.6), '楼梯塔', font=f13, fill=(200, 200, 200))
sheet = Image.new('RGB', (W + W2 + 60, max(H, H2) + 150), (18, 24, 28)); g = ImageDraw.Draw(sheet); sheet.paste(SEC, (20, 90)); sheet.paste(pl, (W + 40, 90))
g.text((20, 14), '北辰西邻库 · 短桥门洞剖面与门外核对（站点 UE 米；剖面 1 m = 60 px，平面 1 m = 48 px）', font=F(26), fill=(240, 240, 240))
g.text((20, 54), '增量：只替换 P0 Wall_Back（墙 + 内饰板绕洞重建，两面深色门框）并去掉 P1 Door_Panel；其余部件逐字节不变。无碰撞，运营关闭。', font=F(17), fill=(180, 190, 196))
g.text((20, max(H, H2) + 106), '门槛高差 %.2f m · 最窄净宽 %.2f m · 最窄净高 %.2f m · 孔内保护件碰撞 %d · 同向共面重叠 > 1 mm² %d 处 · 门外最窄 %.2f m（桥栏间）' % (REP['thresholdStepM'], REP['narrowestClearWidthM']['value'], REP['narrowestClearHeightM']['value'], REP['clearPrismHits'], len(REP['coplanarSameFacingOver1mm2']), BO['minWidthM']), font=F(18), fill=(255, 230, 150))
sheet.save(os.path.join(OUT, 'door-section-plan.png')); print('ok', sheet.size)
