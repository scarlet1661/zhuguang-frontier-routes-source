# 砾环 drift composition (Claude): limit section (engineering figure, annotated). Left: plan at equal scale (site x decreasing to the right,
# as the near camera looks -x; +y up = screen left of the near view). Right: longitudinal section at y = 0, vertical x3. Each panel is drawn on
# its own canvas (clipped). Marks: mother-rock slices, equipment footprints, the far opening rim, the candidate zone, star rays and the first
# occluding roof point, installed lamp spots, route, near-camera sight lines through the opening.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import g1_scene as G
S = G.scene(); C = G.cameras(); cam = C['approach-near']; LIM = json.load(open(os.path.join(HERE, 'limit.json'))); RIM = np.array(json.load(open(os.path.join(HERE, 'hole_rim.json')))['points'])
FT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 15); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 12)
E = cam['eye']; Fp = 640 / np.tan(np.radians(26)); Bm = cam['basis']; sd = np.array(LIM['star']); zl, zh = np.array(LIM['zone']['box'][0]), np.array(LIM['zone']['box'][1]); rc = LIM['routeClearance']
def slice_plane(T, axis, val):
    d = T[..., axis] - val; segs = []
    for t, dd in zip(T, d):
        if (dd > 0).all() or (dd < 0).all(): continue
        pts = [t[a] + (t[b] - t[a]) * (dd[a] / (dd[a] - dd[b])) for a, b in ((0, 1), (1, 2), (2, 0)) if (dd[a] > 0) != (dd[b] > 0)]
        if len(pts) == 2: segs.append(pts)
    return segs
def ray(sx, sy): d = Bm[0] + Bm[1] * ((sx - 640) / Fp) - Bm[2] * ((sy - 360) / Fp); return d / np.linalg.norm(d)
# ---------------- plan
XA, XB, YA, YB, K = 420.0, -440.0, 175.0, -175.0, 0.95
pw, ph = int((XA - XB) * K), int((YA - YB) * K); pl = Image.new('RGB', (pw, ph), (252, 252, 250)); d1 = ImageDraw.Draw(pl)
P = lambda x, y: ((XA - x) * K, (YA - y) * K)
for z, col in ((5, (200, 165, 125)), (40, (140, 100, 70))):
    for a, b in slice_plane(S['foundation574/rock00'], 2, z): d1.line([P(a[0], a[1]), P(b[0], b[1])], fill=col, width=1)
for k, lab in (('000', '门架 000'), ('reuse02', '吊机 reuse02'), ('reuse00', '红端盖 reuse00'), ('010', '矿仓 010–012'), ('011', ''), ('012', ''), ('north-wall624', '北壁廊架 624')):
    Q = S[k].reshape(-1, 3); lo, hi = Q.min(0), Q.max(0); d1.rectangle([P(hi[0], hi[1]), P(lo[0], lo[1])], outline=(60, 90, 170)); d1.text((P(hi[0], hi[1])[0], P(hi[0], hi[1])[1] - 15), lab, fill=(60, 90, 170), font=FS) if lab else None
d1.line([P(420, 0), P(300, 0)], fill=(210, 0, 0), width=3); d1.line([P(300, 0), P(0, 0)], fill=(210, 0, 0), width=2); x, y = P(0, 0); d1.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(210, 0, 0))
d1.text(P(410, -6), '航路：入港弦线（X 50 km→300 m）→ 靠泊至泊位原点', fill=(210, 0, 0), font=FS)
d1.rectangle([P(zh[0], zh[1]), P(zl[0], zl[1])], outline=(0, 150, 0), width=2); d1.text(P(-62, -88), '候选采切面区 x −60…−200', fill=(0, 130, 0), font=FS)
for p in RIM: d1.point(P(p[0], p[1]), fill=(0, 0, 0))
d1.text(P(-250, -100), '后方洞口沿 x −315…−392', fill=(0, 0, 0), font=FS)
for sx in (706, 932):
    r = ray(sx, 140); t = (XB - E[0]) / r[0]; Q = E + r * t; d1.line([P(E[0], E[1]), P(Q[0], Q[1])], fill=(110, 110, 230))
d1.text(P(400, 60), '近景视线（洞口左右缘）↓', fill=(110, 110, 230), font=FS)
for (cx, cy, r, lab) in ((-174, 111.5, 14, '北壁侧灯光斑（被红端盖、门架挡住）'), (74, -91, 25, 'L1 光斑'), (-8, 108, 24, 'L2 光斑')):
    d1.ellipse([P(cx + r, cy + r), P(cx - r, cy - r)], outline=(235, 150, 0), width=2); d1.text(P(cx - r - 2, cy + r), lab, fill=(205, 120, 0), font=FS)
d1.line([P(*rc['routePoint'][:2]), P(*rc['zonePoint'][:2])], fill=(0, 0, 0), width=3); d1.text(P(-8, 14), '最近 %.1f m（扣船体半长后 %.1f m）' % (rc['centreLineM'], rc['minusHullExtentM']), fill=(0, 0, 0), font=FS)
for gx in range(-400, 401, 100): d1.text(P(gx, -172), str(gx), fill=(150, 150, 150), font=FS)
# ---------------- section y = 0, vertical x3
ZA, ZB, VZ = 150.0, -20.0, 3.0; sw, sh = pw, int((ZA - ZB) * K * VZ); se = Image.new('RGB', (sw, sh), (252, 252, 250)); d2 = ImageDraw.Draw(se)
Q2 = lambda x, z: ((XA - x) * K, (ZA - z) * K * VZ)
for yy, col in ((0.0, (140, 100, 70)), (-60.0, (205, 180, 150))):
    for a, b in slice_plane(S['foundation574/rock00'], 1, yy): d2.line([Q2(a[0], a[2]), Q2(b[0], b[2])], fill=col, width=2 if yy == 0 else 1)
d2.line([Q2(420, 0), Q2(300, 0)], fill=(210, 0, 0), width=3); d2.line([Q2(300, 0), Q2(0, -1.65)], fill=(210, 0, 0), width=2); d2.text(Q2(410, 8), '航路', fill=(210, 0, 0), font=FS)
d2.rectangle([Q2(zh[0], zh[2]), Q2(zl[0], zl[2])], outline=(0, 150, 0), width=2); d2.text(Q2(-62, 70), '候选区：恒星光全被挡', fill=(0, 130, 0), font=FS)
for pr in LIM['probes']:
    if abs(pr['point'][1]) > 25: continue
    p = np.array(pr['point']); h = np.array(pr['hitSite']) if pr['hitSite'] else p + sd * 400
    d2.line([Q2(p[0], p[2]), Q2(h[0], h[2])], fill=(250, 200, 0) if pr['lit'] else (240, 120, 0), width=1)
h = LIM['firstLimit']['hitSite']; x, y = Q2(h[0], h[2]); d2.ellipse([x - 7, y - 7, x + 7, y + 7], outline=(220, 0, 0), width=3)
d2.text((x + 10, y - 22), '第一限制：母岩洞顶挡住恒星光 (151, −64, 98) m', fill=(220, 0, 0), font=FT)
for sy in (90, 184):
    r = ray(820, sy); t = (XB - E[0]) / r[0]; Qp = E + r * t; d2.line([Q2(E[0], E[2]), Q2(Qp[0], Qp[2])], fill=(110, 110, 230))
d2.text(Q2(260, 30), '恒星光线（仰角 20°，自 +X 射入；橙=被挡，黄=照到）', fill=(220, 110, 0), font=FS)
d2.text(Q2(400, 145), '母岩截线：深色 y=0，浅色 y=−60；竖向放大 3 倍', fill=(140, 100, 70), font=FS)
# ---------------- sheet
Wt = pw + 40; Ht = 60 + ph + 50 + sh + 90; im = Image.new('RGB', (Wt, Ht), (240, 240, 236)); dr = ImageDraw.Draw(im)
dr.text((20, 12), '砾环矿站 · 近景黑区背后的采切岩壁 · 限制剖面（工程图，含标注；坐标为站点米）', fill=(0, 0, 0), font=FT)
dr.text((20, 36), '平面（等比例；x 向右递减，与进港镜头朝 −X 一致；+Y 在近景画面左侧）', fill=(0, 0, 0), font=FS)
im.paste(pl, (20, 58)); dr.rectangle([20, 58, 20 + pw, 58 + ph], outline=(120, 120, 120))
dr.text((20, 64 + ph), '纵剖面 y = 0（x 同上，竖向 ×3）', fill=(0, 0, 0), font=FS); im.paste(se, (20, 84 + ph)); dr.rectangle([20, 84 + ph, 20 + pw, 84 + ph + sh], outline=(120, 120, 120))
yy = 92 + ph + sh
for line in ('读法：近景黑区背后 x ≤ −100 m 一带全部落在洞顶投下的恒星阴影里；现装 L1、L2 照不到这里，北壁侧灯的光斑被红端盖和门架挡住。',
             '新岩面放在这里只会和四周阴影岩一样近黑（实拍中阴影岩亮度中位 11/255，受光岩 117/255），近景读不出两层岩面和转折。',
             '航路不是限制：候选区离航路中心线 60.0 m，扣船体最大半长后 43.2 m。要成立需在此补光或改动洞顶，超出本轮范围。',
             '数据：data/limit.json、data/light-probe.json、data/hole-rim.json。'):
    dr.text((20, yy), line, fill=(40, 40, 40), font=FS); yy += 22
im.save(os.path.join(HERE, 'limit-section.png')); print('saved', im.size)
