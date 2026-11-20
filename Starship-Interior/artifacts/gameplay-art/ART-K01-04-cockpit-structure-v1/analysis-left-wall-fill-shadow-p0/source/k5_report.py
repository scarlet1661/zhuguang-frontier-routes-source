# ART-K01-04 analysis-left-wall-fill-shadow-p0 (Claude, MAIN712 follow-up): summary of the left-wall hard edge from existing files only.
# Inputs: k5_fill_fit.py results (two-sided fit2 / one-sided fitO, trims excluded fitOA, trims + shell rims excluded fitOB), the MAIN603 /
# MAIN606 / MAIN608 / MAIN633 ordinary or diagnostic 720p originals. Writes data/analysis.json and two engineering figures.
# Usage: python k5_report.py <fit dir> <package dir>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from collections import Counter
FIT, PKG = sys.argv[1:3]
E = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def ref(p): return {'path': p, 'sha256': sha(p)}
def luma(p):
    a = np.asarray(Image.open(p).convert('RGB')).astype(float); return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
IMG = {'MAIN603 left-after': E + r'\Console603\terminal\shipping\720\left-after.png', 'MAIN606 left-baseline': E + r'\Cabin606\720\left-baseline.png',
       'MAIN608 left-before': E + r'\Cabin608\terminal\shipping\720\left-before.png', 'MAIN608 left-after': E + r'\Cabin608\terminal\shipping\720\left-after.png',
       'MAIN633 left-baseline': E + r'\Cabin633\720\left-baseline.png', 'MAIN633 left-fill-off': E + r'\Cabin633\720\left-fill-off.png', 'MAIN633 left-star-off': E + r'\Cabin633\720\left-star-off.png'}
Y = {k: luma(p) for k, p in IMG.items()}
def med(y, x, r): return float(np.median(y[r - 3:r + 4, x - 3:x + 4]))
P606 = [(400, 220), (440, 290), (600, 250)]; PAIRS = [((390, 234), (390, 246)), ((400, 239), (400, 251)), ((410, 244), (410, 256))]
vis = {k: {'image': ref(IMG[k]), 'main606Points': [round(med(Y[k], x, y), 2) for x, y in P606], 'main633Pairs': [round(med(Y[k], *a) - med(Y[k], *b), 2) for a, b in PAIRS]} for k in IMG}
for k in vis: vis[k]['contrast606FirstMinusSecond'] = round(vis[k]['main606Points'][0] - vis[k]['main606Points'][1], 2)
# edge width on the MAIN608 frame: 10-90 % rise across the edge, columns 400-470 (vertical profiles, 3-column mean)
y8 = Y['MAIN608 left-after']; widths = []
for c in range(400, 471, 10):
    col = y8[150:330, c - 1:c + 2].mean(1); d = np.diff(col); i = int(np.argmin(d)); lo, hi = col[i + 4:i + 8].mean(), col[i - 6:i - 2].mean()
    seg = col[i - 6:i + 8]; t10, t90 = hi - 0.1 * (hi - lo), lo + 0.1 * (hi - lo); widths.append(int(((seg < t10) & (seg > t90)).sum()))
L = np.array([0.5566704209457899, -0.6634139342608664, 0.49999999427255587]); L /= np.linalg.norm(L)   # raw frame (UE y negated)
def load(n):
    f = np.load(os.path.join(FIT, n)); lit = (f['part'] >= 0) & (f['ndl'] > 0) & (f['occ'] < 0); return f, lit
f2, l2 = load('fit2.npz'); fO, lO = load('fitO.npz'); fA, lA = load('fitOA.npz'); fB, lB = load('fitOB.npz'); S = int(fO['step']); names = json.loads(str(fO['names']))
def half(y): return y.reshape(720 // S, S, 1280 // S, S).mean((1, 3))
diff = half(Y['MAIN633 left-baseline']) - half(Y['MAIN633 left-fill-off'])
def agree(f, lit, box=None):
    ol, od = diff > 20, diff < 6; m = (f['part'] >= 0) & (ol | od); a = (lit == ol) & m
    if box: x0, x1, y0, y1 = box; r = (slice(y0 // S, y1 // S), slice(x0 // S, x1 // S)); return round(float(a[r].sum() / m[r].sum()), 4), int(m[r].sum())
    return round(float(a.sum() / m.sum()), 4), int(m.sum())
ROI = (280, 660, 120, 340)
fit = {'observedFill': 'MAIN633 left-baseline minus left-fill-off (Rec.709 luma, 2x2 mean); lit > 20, dark < 6, between ignored',
       'twoSidedCasting': dict(zip(('agreement', 'pixels'), agree(f2, l2))), 'twoSidedCastingRoi': dict(zip(('agreement', 'pixels'), agree(f2, l2, ROI))),
       'oneSidedCasting': dict(zip(('agreement', 'pixels'), agree(fO, lO))), 'oneSidedCastingRoi': dict(zip(('agreement', 'pixels'), agree(fO, lO, ROI))), 'roi': ROI}
rim = {i for i, n in enumerate(names) if n.split()[0] in ('part_01838', 'part_01839', 'part_02460', 'part_02462')}
nb = np.zeros_like(lO)
for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): nb |= np.roll(np.roll(lO, dy, 0), dx, 1)
band = (~lO) & nb & (fO['part'] >= 0) & (fO['ndl'] > 0) & (fO['occ'] >= 0)
rband = band & np.isin(fO['occ'], list(rim))
chain = json.loads(str(fO['chain']))
def casters(x0, x1, y0, y1):
    ys, xs = np.nonzero(band); sel = [(x, y) for x, y in zip(xs, ys) if x0 <= x * S < x1 and y0 <= y * S < y1]; c = Counter(); co = Counter(); rc = Counter()
    for x, y in sel:
        h = chain['%d,%d' % (x, y)]; c[names[h[0][0]].split()[0]] += 1; rc[names[fO['part'][y, x]].split()[0]] += 1
        co['+'.join(sorted(set(names[a].split()[0] for a, _, d in h if d < h[0][2] + 0.10)))] += 1
    return {'boundaryPixels': len(sel), 'firstHit': dict(c.most_common(8)), 'blockersWithin10cmOfFirstHit': dict(co.most_common(8)), 'receivers': dict(rc.most_common(5))}
cast = {'coverDiagonal_x320-520_y150-300': casters(320, 520, 150, 300), 'rightOfCover_x520-640_y200-300': casters(520, 640, 200, 300), 'leftWallBars_x0-320_y180-340': casters(0, 320, 180, 340)}
# rim hit points (caster location) for the cover diagonal
hp = []
ys, xs = np.nonzero(rband)
for x, y in zip(xs, ys):
    if 320 <= x * S < 640 and 140 <= y * S < 310: h = chain['%d,%d' % (x, y)][0]; hp.append(fO['pos'][y, x] + L * h[2])
hp = np.array(hp) * [100, -100, 100]
pairs = {}
for n, (f, lit) in {'oneSided': (fO, lO), 'oneSidedTrimsNoShadow': (fA, lA), 'oneSidedTrimsAndShellRimsNoShadow': (fB, lB), 'twoSided': (f2, l2)}.items():
    nm = json.loads(str(f['names'])); row = []
    for a, b in PAIRS:
        for x, y in (a, b):
            X, Yy = x // S, y // S; o = int(f['occ'][Yy, X]); row.append({'px': [x, y], 'lit': bool(lit[Yy, X]), 'firstBlocker': None if lit[Yy, X] or o < 0 else nm[o].split()[0], 'distanceM': None if lit[Yy, X] or o < 0 else round(float(f['occd'][Yy, X]), 3)})
    pairs[n] = row
def change(lit1, box):
    x0, x1, y0, y1 = box; r = (slice(y0 // S, y1 // S), slice(x0 // S, x1 // S)); ch = lit1 != lO
    return {'newlyLit': int((ch & lit1)[r].sum()), 'newlyDark': int((ch & ~lit1)[r].sum()), 'pixels': int((fO['part'][r] >= 0).sum())}
boxes = {'cover_x320-640_y150-300': (320, 640, 150, 300), 'leftWall_x0-320_y180-340': (0, 320, 180, 340), 'consoleAndScreens_x600-1280_y100-720': (600, 1280, 100, 720)}
variants = {'trimsNoShadow (01838, 01839)': {k: change(lA, b) for k, b in boxes.items()}, 'trimsAndShellRimsNoShadow (01838, 01839, 02460, 02462)': {k: change(lB, b) for k, b in boxes.items()}}
# observed contrast across the predicted rim boundary on MAIN608
ys, xs = np.nonzero(rband); up, dn = [], []
for x, y in zip(xs, ys):
    X, Yy = int((x + .5) * S), int((y + .5) * S)
    if 320 <= X < 640 and 140 <= Yy < 310: up.append(np.median(y8[Yy - 9:Yy - 4, X - 1:X + 2])); dn.append(np.median(y8[Yy + 4:Yy + 9, X - 1:X + 2]))
up, dn = np.array(up), np.array(dn)
out = {'task': 'MAIN712 follow-up · Kestrel seated left bulkhead hard shadow', 'author': 'Claude', 'date': '2026-11-20',
       'visibility': {'representativeCapture': vis['MAIN608 left-after']['image'], 'version': 'desktop MAIN608 ordinary Shipping client (exe c7648da8..., baseVersion 608), 720p, Beichen berth, seated left view P -26.017714 Y -56.413354, FOV 76, fixed exposure min = max = bias = 1',
                      'samples': vis, 'edgeWidth10to90Px': widths, 'screenPosition720': 'from about (330, 185) at the left frame of the square service cover, down-right across the cover to about (480, 285), then up-right along the lower part of the window-return panel to about (610, 240); bright side upper-left (luma ~118), dark side lower-right (~34)',
                      'observedAcrossPredictedRimBoundary608': {'pixels': int(len(up)), 'medianAbove': round(float(np.median(up)), 1), 'medianBelow': round(float(np.median(dn)), 1), 'medianAbsDiff': round(float(np.median(np.abs(up - dn))), 1), 'shareAbove30': round(float(np.mean(np.abs(up - dn) > 30)), 3)}},
       'cpuFillFit': fit, 'casters': cast, 'rimHitPointsUeCm': {'n': int(len(hp)), 'min': np.round(hp.min(0), 1).tolist(), 'max': np.round(hp.max(0), 1).tolist()}, 'main633Pairs': pairs, 'casterVariants': variants}
os.makedirs(os.path.join(PKG, 'data'), exist_ok=True); json.dump(out, open(os.path.join(PKG, 'data', 'analysis.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# ---- figures (engineering, annotated) ----
os.makedirs(os.path.join(PKG, 'figures'), exist_ok=True)
font = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18); small = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 15)
import math
Pd, Yd = math.radians(-26.017714), math.radians(-56.413354)
def raw(a): return np.array([a[0], -a[1], a[2]])
F = raw((math.cos(Pd) * math.cos(Yd), math.cos(Pd) * math.sin(Yd), math.sin(Pd))); R = raw((-math.sin(Yd), math.cos(Yd), 0)); U = raw((-math.sin(Pd) * math.cos(Yd), -math.sin(Pd) * math.sin(Yd), math.cos(Pd)))
EYE = np.array([7.25, 0, 1.87]); FOC = 640 / math.tan(math.radians(38))
def proj(pr): v = pr - EYE; z = v @ F; return 640 + FOC * (v @ R) / z, 360 - FOC * (v @ U) / z
im = Image.open(IMG['MAIN608 left-after']).convert('RGB'); d = ImageDraw.Draw(im)
for x, y in zip(xs, ys):
    X, Yy = (x + .5) * S, (y + .5) * S
    if 300 <= X < 660 and 130 <= Yy < 320: d.rectangle((X - 1, Yy - 1, X, Yy), fill=(255, 0, 200))
rp = [proj(p * [0.01, -0.01, 0.01]) for p in hp]
for x, y in rp:
    if 0 <= x < 1280 and 0 <= y < 720: d.point((x, y), fill=(0, 255, 255))
for a, b in PAIRS:
    for (x, y), c in ((a, (255, 230, 0)), (b, (255, 120, 0))): d.rectangle((x - 3, y - 3, x + 3, y + 3), outline=c)
cx, cy = np.mean([p[0] for p in rp]), np.mean([p[1] for p in rp])
d.rectangle((652, 326, 1272, 430), fill=(0, 0, 0))
d.text((660, 330), '品红：风挡框补光投影边界（CPU 预测，单面投影）', font=font, fill=(255, 0, 200), stroke_width=2, stroke_fill=(0, 0, 0))
d.text((660, 356), '青点：挡光位置（内饰框 01838 / 密封圈 01839，外壳 02460 / 02462 同位）', font=small, fill=(0, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
d.text((660, 380), '黄 / 橙框：MAIN633 三对固定像素（亮侧 / 暗侧）', font=small, fill=(255, 230, 0), stroke_width=2, stroke_fill=(0, 0, 0))
d.text((660, 404), 'MAIN608 普通客户端 720p 原图 left-after.png，补光 DirectionalLight_1', font=small, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
im.save(os.path.join(PKG, 'figures', 'edge-and-casters-608-left-720.png'))
g = np.clip(diff * 2, 0, 255).astype(np.uint8); rgb = np.stack([g, g, g], -1)
e = lO & ~np.roll(lO, 1, 0) | lO & ~np.roll(lO, -1, 0) | lO & ~np.roll(lO, 1, 1) | lO & ~np.roll(lO, -1, 1)
rgb[e] = (0, 255, 90)
fig = Image.fromarray(rgb).resize((1280, 720), Image.NEAREST); d = ImageDraw.Draw(fig)
d.text((20, 660), '灰：MAIN633 补光贡献 = 两灯全开 − 只关补光（×2）；绿线：CPU 预测补光受光区边界（风挡开口、单面投影）', font=small, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
d.text((20, 684), '一致率 %.1f%%（整幅 %d 像素），盖板区 %.1f%%' % (fit['oneSidedCasting']['agreement'] * 100, fit['oneSidedCasting']['pixels'], fit['oneSidedCastingRoi']['agreement'] * 100), font=small, fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
fig.save(os.path.join(PKG, 'figures', 'cpu-fill-fit-vs-main633.png'))
print(json.dumps({k: out['visibility'][k] for k in ('edgeWidth10to90Px', 'observedAcrossPredictedRimBoundary608')}), json.dumps(fit), json.dumps(out['rimHitPointsUeCm']), (round(cx), round(cy)))
