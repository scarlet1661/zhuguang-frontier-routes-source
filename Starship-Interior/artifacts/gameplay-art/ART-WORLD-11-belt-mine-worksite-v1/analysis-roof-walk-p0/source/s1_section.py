# MAIN698 (Claude): scaled section of the roof walk (ladder top -> bridge deck), its plan on the 2 cm grid, and the part visible in the MAIN665
# berth-wide photo (id map with bridge + MAIN691 ladder). Usage: python s1_section.py <path.json> <walk.npz> <idmap1.npz> <photo.png> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
PJ, WN, IM, PH, OUT = sys.argv[1:6]; R = json.load(open(PJ)); W = np.load(WN); M = np.load(IM)
F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 16); FS = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 13)
P = R['profile']; s = np.array([p[0] for p in P]); X = np.array([p[1] for p in P]); Y = np.array([p[2] for p in P]); Z = np.array([p[3] for p in P]); on = np.array([p[4] for p in P]) == 1
LW = np.array([p[5] for p in P]); RW = np.array([p[7] for p in P])
# ---- visibility of each sample (point 2 cm above the walking surface)
ID, HP, names = M['id'], M['hit'], list(M['names']); E, F_, R_, U_, fpx = M['eye'], M['fwd'], M['right'], M['up'], float(M['fpx'])
HUD = np.zeros(ID.shape, bool); HUD[:52, :] = True; HUD[612:695, 412:868] = True
def proj(p): d = np.asarray(p) - E; z = float(np.dot(d, F_)); return 640 + fpx * np.dot(d, R_) / z, 360 - fpx * np.dot(d, U_) / z
vis, uv = [], []
for x, y, z in zip(X, Y, Z):
    p = np.array([x, y, z + 0.02]); u, v = proj(p); uv.append((u, v)); xi, yi = int(u), int(v)
    if not (0 <= xi < 1280 and 0 <= yi < 720): vis.append('out of frame'); continue
    if HUD[yi, xi]: vis.append('under HUD'); continue
    n = names[ID[yi, xi]]; vis.append('visible' if np.linalg.norm(HP[yi, xi] - p) < 0.12 else 'hidden by ' + ('ladder' if n == 'extra1' else n))
uv = np.array(uv); vs = np.array([v == 'visible' for v in vis])
runs = []; k = 0
while k < len(s):
    j = k
    while j + 1 < len(s) and vis[j + 1] == vis[k]: j += 1
    runs.append({'from': round(float(s[k]), 2), 'to': round(float(s[j]), 2), 'state': vis[k]}); k = j + 1
# ---- slope segments
sl = np.array([math.degrees(math.atan2(Z[min(k + 1, len(s) - 1)] - Z[max(k - 1, 0)], s[min(k + 1, len(s) - 1)] - s[max(k - 1, 0)])) for k in range(len(s))])
segs = []; k = 0
while k < len(s) - 1:
    j = k
    while j + 1 < len(s) - 1 and abs(sl[j + 1] - sl[k]) < 2.5 and on[j + 1] == on[k]: j += 1
    if s[j + 1] - s[k] >= 0.15: segs.append({'from': round(float(s[k]), 2), 'to': round(float(s[j + 1]), 2), 'rise': round(float(Z[j + 1] - Z[k]), 3), 'slopeDeg': round(math.degrees(math.atan2(Z[j + 1] - Z[k], s[j + 1] - s[k])), 1), 'on': 'roof' if on[k] else 'bridge'})
    k = j + 1
gm = np.array([78.8266, -90.7087]); tip = np.array([76.15, -87.0]); chord = float(np.linalg.norm(gm - tip))
extra = {'visibilityRuns': runs, 'visibleShare': round(float(vs.mean()), 3), 'slopeSegments': segs, 'chordGooseneckMidToRampTipM': round(chord, 2)}
R.update(extra); R.pop('alongSlopeDeg', None); json.dump(R, open(os.path.join(OUT, 'roof-walk.json'), 'w'), indent=1)
# ---- section figure (1 m = 120 px, true scale both axes)
k_ = 120; W0, H0 = 1000, 500; z0 = 25.70
im = Image.new('RGB', (W0, H0), (247, 247, 244)); d = ImageDraw.Draw(im)
pt = lambda a, b: (60 + a * k_, 400 - (b - z0) * k_)
for zz in np.arange(26.0, 27.51, 0.5): d.line([pt(0, zz), pt(7.2, zz)], fill=(225, 225, 220)); d.text((8, pt(0, zz)[1] - 8), '%.1f' % zz, fill=(110, 110, 110), font=FS)
for ss_ in range(0, 8): d.line([pt(ss_, z0), pt(ss_, z0 + 0.06)], fill=(90, 90, 90)); d.text((pt(ss_, z0)[0] - 4, pt(ss_, z0)[1] + 4), str(ss_), fill=(90, 90, 90), font=FS)
d.text((pt(6.8, z0)[0], pt(6.8, z0)[1] + 4), 's / m', fill=(90, 90, 90), font=FS)
poly = [pt(a, b) for a, b in zip(s, Z)]
d.polygon(poly + [pt(s[-1], z0), pt(0, z0)], fill=(232, 214, 160)); d.line(poly, fill=(60, 60, 60), width=3)
for a, b, v in zip(s, Z, vs):
    if v: d.line([pt(a - .05, b + .06), pt(a + .05, b + .06)], fill=(30, 150, 60), width=4)
kb = int(np.argmax(~on)); d.line([pt(s[kb], 26.0), pt(s[kb], 27.6)], fill=(120, 120, 120), width=1)
d.text((pt(s[kb], 27.62)[0] - 40, pt(s[kb], 27.62)[1] - 6), '桥坡尖', fill=(60, 60, 60), font=F)
kr = int(np.argmin(np.abs(X - 76.97) + np.abs(Y + 87.04) * 0 + (~(~on)) * 99));
d.text((pt(0, 26.05)[0] - 4, pt(0, 26.05)[1] - 70), '梯顶出口\n仓檐 26.05', fill=(170, 20, 20), font=F)
d.text((pt(6.0, 27.25)[0] - 30, pt(6.0, 27.25)[1] - 46), '桥面 27.25', fill=(170, 20, 20), font=F)
for g in segs:
    m_ = (g['from'] + g['to']) / 2; zz = float(np.interp(m_, s, Z)); d.text((pt(m_, zz)[0] - 30, pt(m_, zz)[1] - 34), '%.1f°' % g['slopeDeg'], fill=(20, 60, 160), font=F)
kt = int(np.argmin(np.abs(s - R['turn']['atS']))); d.ellipse([pt(s[kt], Z[kt])[0] - 7, pt(s[kt], Z[kt])[1] - 7, pt(s[kt], Z[kt])[0] + 7, pt(s[kt], Z[kt])[1] + 7], outline=(200, 30, 30), width=3)
d.text((pt(s[kt], Z[kt])[0] - 380, pt(s[kt], Z[kt])[1] - 60), '转身处 s %.1f：转 %.0f°，可用宽 %.1f m' % (s[kt], R['turn']['turnDegOver1m'], R['turn']['clearWidthThere']), fill=(170, 20, 20), font=F)
for a in (0.6, 1.5, 2.5, 3.5, 4.2, 5.3, 6.2):
    kk = int(np.argmin(np.abs(s - a))); d.text((pt(a, z0)[0] - 18, pt(a, z0)[1] + 24), '%.2f' % (LW[kk] + RW[kk]), fill=(100, 70, 20), font=FS)
d.text((60, 452), '底行数字：该点垂直于路线的净宽 m（到檐口、台面边、桥件或梯件为止，单侧上限 3 m）；绿短线：泊位原图里看得到的段', fill=(100, 70, 20), font=FS)
d.text((60, 472), '剖面沿实际行走路线展开，横竖同比例 1 m = 120 px；高程为站点 m', fill=(60, 60, 60), font=FS)
d.text((60, 8), '屋面步行段剖面：梯顶出口 → 桥面（长 %.2f m，升 %.2f m；直线弦长 %.2f m）' % (R['pathLengthM'], R['riseM']['startToDeck'], chord), fill=(20, 20, 20), font=F)
im.save(os.path.join(OUT, 'roof-walk-section.png'))
# ---- plan on the grid (x 74..81, y -92..-85), 70 px / m
x, y, S, K, HD = W['x'], W['y'], W['surf'], W['kind'], W['head']; sc = 70; PW = int(7 * sc) + 80; PHt = int(7 * sc) + 60
pl = Image.new('RGB', (PW, PHt), (247, 247, 244)); dp = ImageDraw.Draw(pl); px = lambda a, b: (40 + (a - 74) * sc, 30 + (-85 - b) * sc)
arr = np.zeros((len(y), len(x), 3), np.uint8) + 247
zz = np.where(np.isfinite(S), S, np.nan); norm = np.clip((zz - 25.9) / 1.6, 0, 1)
base = np.stack([200 + 40 * norm, 185 + 40 * norm, 120 + 60 * norm], -1); arr[np.isfinite(S)] = base[np.isfinite(S)].astype(np.uint8)
arr[(K == 2)] = [150, 158, 160]; arr[np.isfinite(S) & (HD < 1.9)] = [70, 70, 70]
tile = Image.fromarray(arr[::-1]).resize((int(7 * sc), int(7 * sc)), Image.NEAREST); pl.paste(tile, (40, 30))
dp.line([px(a, b) for a, b in zip(X, Y)], fill=(200, 30, 30), width=3); dp.ellipse([px(X[kt], Y[kt])[0] - 6, px(X[kt], Y[kt])[1] - 6, px(X[kt], Y[kt])[0] + 6, px(X[kt], Y[kt])[1] + 6], outline=(200, 30, 30), width=3)
for gx in range(74, 82): dp.text((px(gx, -92)[0] - 8, px(gx, -92)[1] + 4), str(gx), fill=(90, 90, 90), font=FS)
for gy in range(-92, -84): dp.text((4, px(74, gy)[1] - 8), str(gy), fill=(90, 90, 90), font=FS)
dp.text((40, 6), '平面（站点 m）：黄=011 仓顶（越亮越高），灰=桥面/坡道，深灰=头顶 < 1.9 m 的桥件、梯件', fill=(20, 20, 20), font=FS)
pl.save(os.path.join(OUT, 'roof-walk-plan.png'))
# ---- photo with the visible part (review only)
ph = Image.open(PH).convert('RGB'); dd = ImageDraw.Draw(ph)
for k in range(len(s) - 1):
    col = (40, 220, 90) if vs[k] and vs[k + 1] else (255, 60, 60)
    dd.line([tuple(uv[k]), tuple(uv[k + 1])], fill=col, width=3)
crop = ph.crop((780, 400, 940, 560)).resize((480, 480), Image.NEAREST); crop.save(os.path.join(OUT, 'berth-wide_walk_3x.png')); ph.save(os.path.join(OUT, 'berth-wide_walk_720.png'))
print('SECTION_OK', json.dumps(extra), uv.min(0).round(0).tolist(), uv.max(0).round(0).tolist())
