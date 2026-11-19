# MAIN659 plan + unfolded section of the R2 feed link (site metres, x right, +y UP = north up): installed object footprints from the height study,
# the route (galleries, towers, supports, pickup, head), coordinates and the narrowest clearances; section = belt line along the route distance with
# the floor / deck below and the objects crossed.   Usage: python c2_plan.py <scene dir> <build dir> <routes dir> <out dir>
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SC, BD, RT, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True); F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
H = np.load(os.path.join(SC, 'heights.npz'), allow_pickle=True); xs, ys, FL, OB, ON = H['xs'], H['ys'], H['floor'], H['obj'], H['objn']; G = float(xs[1] - xs[0])
L = json.load(open(os.path.join(BD, 'layout.json'), encoding='utf-8')); CK = json.load(open(os.path.join(BD, 'check.json'), encoding='utf-8')); R = json.load(open(os.path.join(RT, 'routes.json'), encoding='utf-8'))
R2 = [r for r in R['routes'] if r['name'].startswith('R2')][0]; PTS = R2['points']
S = 7.0; X0, X1, Y0, Y1 = -172.0, 12.0, 52.0, 142.0; W, Hh = int((X1 - X0) * S), int((Y1 - Y0) * S); P = lambda x, y: ((x - X0) * S, (Y1 - y) * S)
im = Image.new('RGB', (W, Hh), (26, 30, 34)); d = ImageDraw.Draw(im, 'RGBA')
fl = np.where(FL > -1e8, FL, np.nan); ob = np.where((OB > -1e8) & ~((OB > -1e8) & (OB < -1.0)), OB, np.nan)
for i in range(0, len(xs)):
    x = xs[i]
    if not (X0 <= x <= X1): continue
    for j in range(0, len(ys)):
        y = ys[j]
        if not (Y0 <= y <= Y1): continue
        o = ob[i, j]; f = fl[i, j]
        if not np.isnan(o) and o > (f if not np.isnan(f) else -4) + 0.5: c = (110, 84, 60)
        elif not np.isnan(f) and f > 1.0: c = (70, 78, 90)
        else: c = (44, 50, 56) if (OB[i, j] > -1e8 and OB[i, j] < -1.0) else (36, 40, 44)
        d.rectangle([P(x - G / 2, y + G / 2), P(x + G / 2, y - G / 2)], fill=c)
lab = {'reuse00 值班舱 (≤25.9)': (-92, 100), 'reuse03 连廊 (≤10.9)': (-69, 76.5), '000 门架腿+桅杆 (≤47.2)': (-44, 86), '000 门架横梁 21.5–39': (-20, 66), '002 破碎机 / 料仓': (-14, 113), '003 井架 (≤68.5)': (-41, 139.5), '004 采面（W04）': (10 - 30, 134),
       '001 出料廊（破碎机→门架）': (6, 95), '009 北甲板 −2.05': (-60, 56), '北墙台阶（MAIN622）': (-168, 124), '岩体地面 ≈ −4.1': (-168, 60)}
for t, (x, y) in lab.items(): d.text(P(x, y), t, font=F(14), fill=(255, 235, 170))
# route
pts3 = [(PTS[0][0], PTS[0][1])] + [(p[0], p[1]) for p in PTS[1:]]
for k in range(len(pts3) - 1): d.line([P(*pts3[k]), P(*pts3[k + 1])], fill=(255, 170, 40), width=int(3.2 * S))
for k in range(len(pts3) - 1): d.line([P(*pts3[k]), P(*pts3[k + 1])], fill=(40, 30, 20), width=2)
for s in L['supports']:
    if 'feet' in s: x, y = s['at']; d.rectangle([P(x - 1.0, y + 1.0), P(x + 1.0, y - 1.0)], outline=(30, 30, 30), width=3)
for tw in L['towers']:
    x, y = tw['at']; d.rectangle([P(x - 3, y + 3), P(x + 3, y - 3)], fill=(255, 205, 60), outline=(30, 30, 30), width=2)
    d.text(P(x + 3.6, y + 6.2), '%s (%.1f, %.1f)' % (tw['name'], x, y), font=F(15), fill=(255, 255, 255)); d.text(P(x + 3.6, y + 3.4), '高 %.1f m，带 %.1f→%.1f' % (tw['heightM'], tw['beltIn'], tw['beltOut']), font=F(13), fill=(230, 230, 230))
px_, py_ = L['pickup']['at']; d.rectangle([P(px_ - 3.6, py_ + 5.1), P(px_ + 3.6, py_ - 2.1)], fill=(255, 205, 60), outline=(30, 30, 30), width=2); d.text(P(px_ - 10, py_ + 9.5), '取料斗 (%.1f, %.1f)' % (px_, py_), font=F(15), fill=(255, 255, 255)); d.text(P(px_ - 10, py_ + 7.0), '地面 %.2f，台阶落料面下' % L['pickup']['floorZ'], font=F(13), fill=(230, 230, 230))
hx, hy = L['head']['at']; d.ellipse([P(hx - 2.2, hy + 2.2), P(hx + 2.2, hy - 2.2)], outline=(255, 70, 70), width=4); d.text(P(hx - 26, hy + 7), '出料口 → 顶斗 (0, 126.5, 35)', font=F(15), fill=(255, 140, 140))
for k, lg in enumerate(L['legs']):
    a, b = np.array(lg['from']), np.array(lg['to']); m = (a + b) / 2; d.text(P(m[0] + 1.5, m[1] - 1.5), '廊道 %d：%.1f m，%.1f°' % (k + 1, lg['planM'], lg['slopeDeg']), font=F(13), fill=(255, 200, 120))
nar = CK['narrowest']
for c, (dx, dy) in zip(nar[:5], [(2, -6), (2, -5), (-14, -6), (2, 5), (4, 4)]):
    x, y = c['at'][:2]; d.ellipse([P(x - 1.2, y + 1.2), P(x + 1.2, y - 1.2)], outline=(255, 90, 200), width=3); d.text(P(x + dx, y + dy), '%.2f m：%s 与 %s' % (c['minM'], c['part'], c['object']), font=F(13), fill=(255, 150, 220))
for x in range(-170, 11, 10): d.text(P(x + 0.3, Y0 + 2.2), str(x), font=F(12), fill=(200, 200, 200))
for y in range(60, 141, 10): d.text(P(X0 + 0.4, y + 1.0), str(y), font=F(12), fill=(200, 200, 200))
d.line([P(X0 + 4, Y1 - 4), P(X0 + 24, Y1 - 4)], fill=(255, 255, 255), width=3); d.text(P(X0 + 4, Y1 - 1.5), '20 m', font=F(13), fill=(255, 255, 255)); d.text(P(X1 - 14, Y1 - 2), '北 +y ↑', font=F(14), fill=(255, 255, 255))
PLAN = im
# ---------------------------------------------------------------- unfolded section along the route
segs = []; dist = 0.0
for k in range(len(PTS) - 1):
    a, b = PTS[k], PTS[k + 1]; Lp = math.hypot(b[0] - a[0], b[1] - a[1]); segs.append((dist, dist + Lp, a, b)); dist += Lp
SX, SZ = 4.0, 9.0; W2, H2 = int(dist * SX) + 120, int(56 * SZ) + 60; sec = Image.new('RGB', (W2, H2), (26, 30, 34)); e = ImageDraw.Draw(sec, 'RGBA'); Q = lambda s_, z: (60 + s_ * SX, H2 - 30 - (z + 6) * SZ)
def fl_at(x, y):
    i, j = int((x - xs[0]) / G + 0.5), int((y - ys[0]) / G + 0.5); f = FL[i, j]; o = OB[i, j]; f = max(f if f > -1e8 else -4.05, -4.05); return max(f, o) if -1e8 < o < -1.0 else f, (o if o > f + 0.5 else None), ON[i, j]
prev = None
for s0, s1, a, b in segs:
    for t in np.linspace(0, 1, int((s1 - s0) / 0.5) + 2):
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t; sd = s0 + (s1 - s0) * t; f, o, on = fl_at(x, y)
        e.line([Q(sd, -6), Q(sd, f)], fill=(70, 74, 80), width=3)
        if o is not None: e.line([Q(sd, f), Q(sd, o)], fill=(140, 105, 70), width=3)
for s0, s1, a, b in segs:
    e.line([Q(s0, a[3]), Q(s1, b[2])], fill=(255, 170, 40), width=5); e.line([Q(s0, a[3] - 2.0), Q(s1, b[2] - 2.0)], fill=(255, 170, 40, 120), width=2)
for k, (s0, s1, a, b) in enumerate(segs):
    if 0 < k: e.line([Q(s0, a[2]), Q(s0, a[3] + 2)], fill=(255, 205, 60), width=8); e.text(Q(s0 + 1, a[3] + 5), '塔%d' % (k - 1), font=F(14), fill=(255, 255, 255))
e.text(Q(1, PTS[0][3] + 4), '取料斗', font=F(14), fill=(255, 255, 255)); e.text(Q(dist - 30, 45), '顶斗 z 35 / 带 38.6', font=F(14), fill=(255, 140, 140)); e.line([Q(dist - 4, 35), Q(dist + 4, 35)], fill=(255, 70, 70), width=3)
for z in range(0, 51, 10): e.text((8, Q(0, z)[1] - 8), str(z), font=F(12), fill=(200, 200, 200)); e.line([Q(0, z), Q(dist, z)], fill=(60, 60, 64), width=1)
for s_ in range(0, int(dist) + 1, 20): e.text((Q(s_, 0)[0] - 8, H2 - 24), '%d' % s_, font=F(12), fill=(200, 200, 200))
e.text((60, 6), '展开剖面（沿路线平距，m；竖向放大 2.25 倍）· 橙 = 带面线 / 廊道底；褐 = 路线下方现装物件顶；灰 = 地面 / 甲板', font=F(15), fill=(240, 240, 240))
sheet = Image.new('RGB', (max(W, W2) + 40, Hh + H2 + 170), (18, 22, 26)); g = ImageDraw.Draw(sheet); sheet.paste(PLAN, (20, 70)); sheet.paste(sec, (20, Hh + 110))
g.text((20, 12), 'MAIN659 R2 运料连接灰模 · 平面（站点 UE 米，北 +y 向上，1 m = 7 px）与展开剖面', font=F(24), fill=(240, 240, 240))
g.text((20, 44), '采面脚取料斗 → 廊道1 → 塔0（值班舱西南）→ 廊道2 → 塔1（参考点旁）→ 廊道3（越连廊）→ 塔2（门架北侧）→ 廊道4 → 顶斗。灰模，非安装；装配位置 (0, 0, 0)。', font=F(16), fill=(200, 205, 210))
sheet.save(os.path.join(OUT, 'feed-link-plan-section.png')); print('ok', sheet.size, round(dist, 1))
