# 砾环 drift composition (Claude): plan section of the design (engineering figure, annotated) + measures:
# start / end points of each new face, the existing rock they attach to (gap to the mother-rock surface), clearance to the current route
# (Environment571 chord + berthing) and to the central buoy lane (belt_mine/020-025, y = +-48), lamp mount / aim / cone.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import g1_scene as G
sys.argv = [sys.argv[0]]
S = G.scene(); PR = json.load(open(os.path.join(HERE, 'design_params.json'))); R = S['foundation574/rock00']
def closest_point_tri(p, t):
    a, b, c = t; ab, ac, ap = b - a, c - a, p - a; d1, d2 = ab @ ap, ac @ ap
    if d1 <= 0 and d2 <= 0: return a
    bp = p - b; d3, d4 = ab @ bp, ac @ bp
    if d3 >= 0 and d4 <= d3: return b
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0: return a + ab * (d1 / (d1 - d3))
    cp = p - c; d5, d6 = ab @ cp, ac @ cp
    if d6 >= 0 and d5 <= d6: return c
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0: return a + ac * (d2 / (d2 - d6))
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0: return b + (c - b) * ((d4 - d3) / ((d4 - d3) + (d5 - d6)))
    den = 1 / (va + vb + vc); return a + ab * vb * den + ac * vc * den
FT = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 15); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 12)
cen = R.mean(1)
def rock_gap(p):
    p = np.array(p, float); near = np.argsort(np.linalg.norm(cen - p, axis=1))[:80]; q = min((closest_point_tri(p, R[i]) for i in near), key=lambda q: np.linalg.norm(q - p)); return float(np.linalg.norm(q - p)), q
def seg_dist(P, a, b):
    e = b - a; t = np.clip(((P - a) @ e) / (e @ e), 0, 1); Q = a + t[:, None] * e; d = np.linalg.norm(P - Q, axis=1); i = d.argmin(); return float(d[i]), P[i], Q[i]
D = np.load(os.path.join(HERE, 'design.npz'))['T'].reshape(-1, 3)
r1 = seg_dist(D, np.array([50000, 0, 0.]), np.array([300, 0, 0.])); r2 = seg_dist(D, np.array([300, 0, 0.]), np.array([0, 0, -1.65])); rb = min(r1, r2, key=lambda q: q[0])
lane = float((-48 - D[:, 1]).min())         # metres south of the buoy line y = -48
faces = {}
for key, lab in (('shoulder', '近侧岩边（肩）'), ('backwall', '后壁')):
    pl = PR[key]['plan']; s, e = pl[0], pl[-1]
    g1, q1 = rock_gap([s[0], s[1], 20.0]); g2, q2 = rock_gap([e[0], e[1], 20.0])
    faces[key] = dict(label=lab, start=[s[0], s[1]], end=[e[0], e[1]], zRange=[PR[key]['z0'], max(PR[key]['ztop'])], thicknessM=PR[key]['depth'],
                      startGapToMotherRockM=round(g1, 1), endGapToMotherRockM=round(g2, 1), attaches='foundation574/rock00 (Foreground660 mother rock), south tunnel wall')
L = PR['lamp']; lg, lq = rock_gap(L['mount'])
meas = dict(faces=faces, routeClearance=dict(centreLineM=round(rb[0], 1), designPoint=np.round(rb[1], 1).tolist(), routePoint=np.round(rb[2], 1).tolist(), minusHullHalfLengthM=round(rb[0] - 16.85, 1),
            route='Environment571/route-and-frame.json: incoming chord site X 50 km -> 300 m, then berthing to the pad origin'),
            buoyLane=dict(edgeY=-48, designSouthOfEdgeM=round(lane, 1), note='central passage marked by belt_mine/020-025 (y +-48 at x -100 / -250 / -400) kept open'),
            lamp=dict(mount=L['mount'], target=L['target'], candela=L['candela'], innerDeg=L['inner'], outerDeg=L['outer'], radiusCm=L['radiusCm'], colour=L['colour'], gapToRockSurfaceM=round(lg, 1)))
json.dump(meas, open(os.path.join(HERE, 'measure.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print(json.dumps(meas, ensure_ascii=False))
# ---- figure
XA, XB, YA, YB, K = 80.0, -430.0, 150.0, -175.0, 1.7
pw, ph = int((XA - XB) * K), int((YA - YB) * K); im = Image.new('RGB', (max(pw + 40, 1240), ph + 190), (244, 244, 240)); dr = ImageDraw.Draw(im)
pl_ = Image.new('RGB', (pw, ph), (252, 252, 250)); d = ImageDraw.Draw(pl_)
P = lambda x, y: ((XA - x) * K, (YA - y) * K)
def slice_plane(T, axis, val):
    dd = T[..., axis] - val; out = []
    for t, q in zip(T, dd):
        if (q > 0).all() or (q < 0).all(): continue
        pts = [t[a] + (t[b] - t[a]) * (q[a] / (q[a] - q[b])) for a, b in ((0, 1), (1, 2), (2, 0)) if (q[a] > 0) != (q[b] > 0)]
        if len(pts) == 2: out.append(pts)
    return out
for z, col in ((20, (150, 110, 80)), (50, (205, 180, 150))):
    for a, b in slice_plane(R, 2, z): d.line([P(a[0], a[1]), P(b[0], b[1])], fill=col, width=1)
d.rectangle([P(-100, 48), P(-430, -48)], outline=(120, 120, 230)); d.text(P(-110, 44), '中央通路（浮标 020–025 标示，y ±48）保持敞开', fill=(90, 90, 200), font=FS)
for k in ('020', '021', '022', '023', '024', '025'):
    c = S[k].reshape(-1, 3).mean(0); x, y = P(c[0], c[1]); d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(60, 60, 200))
for k, lab in (('000', '门架 000'), ('reuse02', '吊机 reuse02'), ('reuse00', '红端盖 reuse00')):
    Q = S[k].reshape(-1, 3); lo, hi = Q.min(0), Q.max(0); d.rectangle([P(hi[0], hi[1]), P(lo[0], lo[1])], outline=(80, 110, 170)); d.text((P(hi[0], hi[1])[0], P(hi[0], hi[1])[1] - 15), lab, fill=(80, 110, 170), font=FS)
for key, col in (('shoulder', (0, 140, 0)), ('backwall', (200, 110, 0))):
    pl = np.array(PR[key]['plan'], float); back = pl + np.array(PR[key]['backDir']) * PR[key]['depth']
    d.line([P(*p) for p in pl], fill=col, width=4); d.line([P(*p) for p in back], fill=col, width=1)
    for p, q in ((pl[0], back[0]), (pl[-1], back[-1])): d.line([P(*p), P(*q)], fill=col, width=1)
    f = faces[key]; x, y = P(*f['start']); d.text((x + 4, y - 4), '起 (%d, %d)' % tuple(f['start']), fill=col, font=FS); x, y = P(*f['end']); d.text((x + 4, y + 2), '止 (%d, %d)' % tuple(f['end']), fill=col, font=FS)
x, y = P(-206, -96); d.text((x + 6, y), '近侧岩边 厚 16 m，接南洞壁', fill=(0, 120, 0), font=FS); x, y = P(-320, -78); d.text((x - 150, y + 10), '后壁 厚 10 m，接南洞壁', fill=(190, 100, 0), font=FS)
m = np.array(L['mount']); t = np.array(L['target']); x, y = P(m[0], m[1]); d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(240, 160, 0)); d.line([P(m[0], m[1]), P(t[0], t[1])], fill=(240, 160, 0), width=2)
ax = (t - m)[:2] / np.linalg.norm((t - m)[:2])
for s in (-1, 1):
    a = np.radians(L['outer']) * s; rot = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]) @ ax; d.line([P(m[0], m[1]), P(*(m[:2] + rot * 170))], fill=(240, 200, 120), width=1)
d.text((x + 8, y - 4), '新增工作灯 %d cd，内/外锥 %d°/%d°（南洞壁高处支架）' % (L['candela'], L['inner'], L['outer']), fill=(200, 120, 0), font=FS)
d.line([P(80, 0), P(0, 0)], fill=(210, 0, 0), width=3); d.text(P(75, -6), '航路 → 泊位原点', fill=(210, 0, 0), font=FS)
dp, rp = rb[1], rb[2]; d.line([P(dp[0], dp[1]), P(rp[0], rp[1])], fill=(0, 0, 0), width=2); x, y = P((dp[0] + rp[0]) / 2, (dp[1] + rp[1]) / 2)
d.text((x - 60, y + 6), '距当前航路 %.1f m（扣船体半长 %.1f m）' % (rb[0], rb[0] - 16.85), fill=(0, 0, 0), font=FS)
for gx in range(-400, 81, 100): d.text(P(gx, -168), 'x ' + str(gx), fill=(150, 150, 150), font=FS)
im.paste(pl_, (20, 50)); dr.rectangle([20, 50, 20 + pw, 50 + ph], outline=(120, 120, 120))
dr.text((20, 14), '砾环矿站 · 后巷采切岩壁构图 · 平剖面（工程图，含标注；站点坐标 m；镜头向 −X，+Y 在近景画面左侧；母岩截线：深色 z=20，浅色 z=50）', fill=(0, 0, 0), font=FT)
yy = 58 + ph
for line in ('新岩面：近侧岩边 起 (%d, %d) 止 (%d, %d)，后壁 起 (%d, %d) 止 (%d, %d)；两者南端都接母岩 Foreground660 南洞壁（离岩面 %.1f / %.1f m，嵌入）。' % (
                 *faces['shoulder']['start'], *faces['shoulder']['end'], *faces['backwall']['start'], *faces['backwall']['end'], faces['shoulder']['startGapToMotherRockM'], faces['backwall']['endGapToMotherRockM']),
             '净距：距当前航路（入港弦线 + 靠泊）最近 %.1f m，扣船体半长后 %.1f m；全部位于中央通路浮标线 y = −48 以南 ≥ %.1f m。' % (rb[0], rb[0] - 16.85, lane),
             '新增灯：位于 %s，指向 %s，%d cd，内/外锥 %d°/%d°，衰减半径 %d m；现有灯不改。' % (L['mount'], L['target'], L['candela'], L['inner'], L['outer'], L['radiusCm'] // 100), '合成图为 CPU 近似：Lambert 加硬阴影，岩材纹理取自同帧受光岩。'):
    dr.text((20, yy), line, fill=(40, 40, 40), font=FS); yy += 22
im.save(os.path.join(HERE, 'plan-section.png')); print('saved', im.size)
