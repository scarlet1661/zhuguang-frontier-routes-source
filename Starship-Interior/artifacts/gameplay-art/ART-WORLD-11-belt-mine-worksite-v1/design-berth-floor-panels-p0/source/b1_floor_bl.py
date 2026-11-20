# MAIN711 central berth floor panels (Claude): same-camera native design comparison on Bench706/baseline/720/berth-wide.png.
# Installed: the belt_mine pad visual is /Engine/BasicShapes/Cube scaled to 140 x 120 x 0.5 m (top z -1.65, no geometric seams) with
# MI_W14_Berth = W10 deck BC / ORM tiled every 24 m (6 m plates, 4 x 4 per tile) -> seams are TEXTURE only.
# Method: the pad top is one plane under one light, so after = frame x albedo_after / albedo_before per sub-sample (linear, albedo = BC x AO).
# The after layout reuses the same W10 plate tones and the measured W10 seam cross-profile (same width / darkness); nothing is brightened.
# Occluders: MAIN711 scene (a0_scene: site rows + Foreground660 rock + north-wall gallery), the bin bridge OBJ, the two runtime yellow
# marking boxes (y +-57, 0.70 m, z -1.65..-1.63). The K-01 and the HUD panels are a hand-traced mask (left as captured).
# Usage: blender -b -P b1_floor_bl.py -- <scene npz> <bridge obj> <W10 BC> <W10 ORM> <base 720> <layout.json> <out dir>
import sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, BOBJ, BCP, ORP, BASE, LJ, OUT = A[:7]; os.makedirs(OUT, exist_ok=True)
LAY = json.load(open(LJ, encoding='utf-8'))
import bpy
def load(p):
    im = bpy.data.images.load(p); a = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[::-1, :, :3]; bpy.data.images.remove(im); return a
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= 0.0031308, l * 12.92, 1.055 * np.clip(l, 0, None) ** (1 / 2.4) - 0.055)
Lw = np.array([0.2126, 0.7152, 0.0722])
BC = load(BCP); ORM = load(ORP); ALBT = lin(BC) @ Lw * ORM[..., 0]          # W10 effective albedo (luminance) per texel, 1024 x 1024, row 0 = top
TN = ALBT.shape[0]
# ---- W10 structure: plate tones (median interior) and the seam cross-profile relative to the neighbouring interior
cells = np.array([[np.median(ALBT[r * 256 + 20:r * 256 + 236, c * 256 + 20:c * 256 + 236]) for c in range(4)] for r in range(4)])
prow = ALBT[100:156, :].mean(0); pcol = ALBT[:, 100:156].mean(1)
offs = np.arange(-12, 13); profU = np.array([prow[(256 + o) % TN] for o in offs]) / np.median(prow[200:240]); profV = np.array([pcol[(256 + o) % TN] for o in offs]) / np.median(pcol[200:240])
PROF = (profU + profV) / 2; TXM = TN / 24.0                                   # texels per metre
def seamf(d):                                                                # relative albedo at distance d (m) from a joint centre line
    o = d * TXM; return np.interp(o, offs.astype(float) - 0.5, PROF, left=1.0, right=1.0)
# ---- installed mapping (cube top UV = (x/140 + .5, y/120 + .5); 24 m tiles); variants tested against the frame
def before(x, y, su, sv):
    u = (su * x + 70.0) / 24.0; v = (sv * y + 60.0) / 24.0
    c = np.floor((u % 1.0) * TN).astype(int) % TN; r = np.floor((v % 1.0) * TN).astype(int) % TN; return cells[(r // 256) % 4, (c // 256) % 4], ALBT[r, c]
# ---- after layout
XJ = np.array(LAY['bearing']['xJoints']); YJ = np.array(LAY['bearing']['yJoints']); SXJ = np.array(LAY['service']['xJoints']); YB = LAY['service']['innerEdgeY']
STRAP = LAY['splice']; TONE = cells.ravel()
def after(x, y):
    ax, ay = np.abs(x), np.abs(y); svc = ay >= YB
    dxb = np.min(np.abs(x[..., None] - XJ[None]), -1); dyb = np.min(np.abs(y[..., None] - YJ[None]), -1)
    dxs = np.min(np.abs(x[..., None] - SXJ[None]), -1); dye = np.minimum(np.abs(ay - YB), np.abs(ay - 60.0))
    dx = np.where(svc, dxs, dxb); dy = np.where(svc, dye, np.minimum(dyb, dye))
    sx0, sx1 = STRAP['x'] - STRAP['halfWidth'], STRAP['x'] + STRAP['halfWidth']; dstrap = np.minimum(np.abs(x - sx0), np.abs(x - sx1)); instrap = (x > sx0) & (x < sx1)
    # plate index -> W10 tone (deterministic spread over the 16 W10 tones)
    ix = np.where(svc, np.searchsorted(SXJ, x), np.searchsorted(XJ, x)); iy = np.where(svc, np.where(y > 0, 7, 8), np.searchsorted(YJ, y))
    tone = TONE[(ix * 5 + iy * 3) % 16]; tone = np.where(instrap, TONE[LAY['splice']['toneIndex']], tone)
    rel = seamf(np.where(instrap, 99.0, dx)) * seamf(dy) * seamf(dstrap)
    return tone, tone * rel
# ---- scene
S = np.load(NPZ); names = list(S.keys()); TS = [S[k].astype(float).reshape(-1, 3, 3) for k in names]
P = []; TR = []
for line in open(BOBJ, encoding='ascii'):
    t = line.split()
    if not t: continue
    if t[0] == 'v': P.append([float(v) for v in t[1:4]])
    elif t[0] == 'f':
        ids = [int(v.split('/')[0]) - 1 for v in t[1:]]
        for j in range(1, len(ids) - 1): TR.append([ids[0], ids[j + 1], ids[j]])
TS.append(np.array(P)[np.array(TR)])
def box(c, h):
    c = np.array(c); h = np.array(h); V = [c + h * np.array(s) for s in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
    F = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]; return np.array([[V[f[0]], V[f[k]], V[f[k + 1]]] for f in F for k in (1, 2)])
for sgn in (-1, 1): TS.append(box([0, sgn * 57.0, -1.64], [68.0, 0.35, 0.01]))
TALL = np.concatenate([t for t in TS if t.size and not (len(t) == 2 and np.allclose(t[..., 2], -1.65))])     # drop the berth quad itself
BV = BVHTree.FromPolygons([tuple(p) for p in TALL.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(TALL))], epsilon=0.0)
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E); ZP = -1.65
def dirs(px, py):
    d = F_[None] + R_[None] * ((px - 640) / f)[:, None] - U_[None] * ((py - 360) / f)[:, None]; return d / np.linalg.norm(d, axis=1)[:, None]
def onpad(d):
    t = (ZP - E[2]) / d[:, 2]; p = E[None] + d * t[:, None]; ok = (t > 0) & (np.abs(p[:, 0]) <= 70) & (np.abs(p[:, 1]) <= 60); return p, t, ok
# hand mask: K-01 hull (left as captured) + HUD panels
SHIP = np.array(LAY['mask']['k01Polygon'], float); HUD = LAY['mask']['hudRects']
def inpoly(px, py, poly):
    n = len(poly); ins = np.zeros(len(px), bool); j = n - 1
    for i in range(n):
        xi, yi = poly[i]; xj, yj = poly[j]
        c = ((yi > py) != (yj > py)) & (px < (xj - xi) * (py - yi) / (yj - yi + 1e-12) + xi); ins ^= c; j = i
    return ins
H, W = 720, 1280; yy, xx = np.mgrid[0:H, 0:W]; cx = xx.ravel() + 0.5; cy = yy.ravel() + 0.5
d0 = dirs(cx, cy); p0, t0, ok0 = onpad(d0)
masked = inpoly(cx, cy, SHIP)
for r in HUD: masked |= (cx >= r[0]) & (cx <= r[2]) & (cy >= r[1]) & (cy <= r[3])
cand = np.flatnonzero(ok0 & ~masked)
vis0 = np.zeros(H * W, bool)
for i in cand:
    h = BV.ray_cast(ev, Vector(d0[i]), float(t0[i]) - 0.02); vis0[i] = h[0] is None
V2 = vis0.reshape(H, W); nb = np.zeros_like(V2, int)
for dy_ in (-1, 0, 1):
    for dx_ in (-1, 0, 1): nb += np.roll(np.roll(V2, dy_, 0), dx_, 1)
interior = (V2 & (nb == 9)).ravel(); boundary = np.flatnonzero((ok0 & ~masked) & ~interior & (nb.ravel() > 0))
# ---- per-pixel sums: interior pixels 8 x 8 analytic sub-samples; boundary pixels 4 x 4 with ray visibility
def subs(idx, n):
    o = (np.arange(n) + 0.5) / n; ox, oy = np.meshgrid(o, o); ox = ox.ravel(); oy = oy.ravel()
    px = (xx.ravel()[idx][:, None] + ox[None]).ravel(); py = (yy.ravel()[idx][:, None] + oy[None]).ravel(); return px, py
VARS = [(1, 1), (1, -1), (-1, 1), (-1, -1)]; frame = load(BASE); FL = lin(frame); LUM = FL @ Lw
sumB = {v: np.zeros(H * W) for v in VARS}; tonB = {v: np.zeros(H * W) for v in VARS}; sumA = np.zeros(H * W); tonA = np.zeros(H * W); cnt = np.zeros(H * W)
idx = np.flatnonzero(interior); n = 8
for k0 in range(0, len(idx), 20000):
    ii = idx[k0:k0 + 20000]; px, py = subs(ii, n); p, t, ok = onpad(dirs(px, py)); ok = ok.reshape(len(ii), n * n)
    for v in VARS:
        tb, b = before(p[:, 0], p[:, 1], *v); sumB[v][ii] = (b.reshape(len(ii), -1) * ok).sum(1); tonB[v][ii] = (tb.reshape(len(ii), -1) * ok).sum(1)
    ta, a = after(p[:, 0], p[:, 1]); sumA[ii] = (a.reshape(len(ii), -1) * ok).sum(1); tonA[ii] = (ta.reshape(len(ii), -1) * ok).sum(1); cnt[ii] = ok.sum(1) / (n * n) * 16
n = 4; nOther = np.zeros(H * W)
for i in boundary:
    px, py = subs(np.array([i]), n); d = dirs(px, py); p, t, ok = onpad(d)
    for k in range(n * n):
        if ok[k]:
            h = BV.ray_cast(ev, Vector(d[k]), float(t[k]) - 0.02); ok[k] = h[0] is None
    if not ok.any(): continue
    for v in VARS:
        tb, b = before(p[ok, 0], p[ok, 1], *v); sumB[v][i] = b.sum() * 4; tonB[v][i] = tb.sum() * 4
    ta, a = after(p[ok, 0], p[ok, 1]); sumA[i] = a.sum() * 4; tonA[i] = ta.sum() * 4; cnt[i] = ok.sum(); nOther[i] = n * n - ok.sum()
padpx = cnt > 0
# ---- orientation check: high-pass correlation of predicted 'before' with the frame on full pad pixels
def boxf(img, r):
    c = np.pad(img, ((r + 1, r), (r + 1, r)), mode='edge').cumsum(0).cumsum(1); n = 2 * r + 1
    return (c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) / (n * n)
full = (cnt >= 16).reshape(H, W).astype(float); in7 = boxf(full, 3) > 0.9999; in41 = boxf(full, 20) > 0.9999; corr = {}
lf = np.log(np.maximum(LUM, 1e-5))
for v in VARS:
    pb = np.where(padpx, sumB[v] / np.maximum(cnt, 1) / 4, 1e-3).reshape(H, W); lp = np.log(np.maximum(pb, 1e-5))
    seam = float(np.corrcoef((lf - boxf(lf, 3))[in7], (lp - boxf(lp, 3))[in7])[0, 1])
    tone = float(np.corrcoef((boxf(lf, 4) - boxf(lf, 20))[in41], (boxf(lp, 4) - boxf(lp, 20))[in41])[0, 1])
    corr['%d,%d' % v] = {'seam7': round(seam, 4), 'tone9_41': round(tone, 4), 'px7': int(in7.sum()), 'px41': int(in41.sum())}
best = max(corr, key=lambda k_: corr[k_]['seam7'] + corr[k_]['tone9_41']); vb = tuple(int(s) for s in best.split(','))
# ---- seam contrast as rendered: eff = tone - k (tone - albedo); k fitted per footprint band (metres per pixel) on full pad pixels
foot = (t0 / f / np.maximum(np.abs(d0[:, 2]), 1e-6)).reshape(H, W); fb = foot[in7]; qs = np.quantile(fb, [0, .2, .4, .6, .8, 1.0])
Tm = (tonB[vb] / np.maximum(cnt, 1) / 4).reshape(H, W); Am = (sumB[vb] / np.maximum(cnt, 1) / 4).reshape(H, W); yv = LUM / np.maximum(boxf(LUM, 3), 1e-6)
KS = np.arange(0.0, 1.31, 0.02); BM = [in7 & (foot >= qs[b]) & (foot <= qs[b + 1]) for b in range(5)]; ERR = np.zeros((len(KS), 5))
for j, k in enumerate(KS):
    eff = np.where(full > 0, Tm - k * (Tm - Am), Tm); sq = (yv - eff / np.maximum(boxf(eff, 3), 1e-6)) ** 2
    for b in range(5): ERR[j, b] = sq[BM[b]].mean()
kband = [float(KS[int(np.argmin(ERR[:, b]))]) for b in range(5)]; cen = [float(np.median(foot[BM[b]])) for b in range(5)]
kpx = np.interp(foot.ravel(), cen, kband)
effB = tonB[vb] - kpx * (tonB[vb] - sumB[vb]); effA = tonA - kpx * (tonA - sumA)
# ---- compose: after = frame x ratio on pad sub-samples, other sub-samples of a boundary pixel unchanged
meanAlb = float(np.median((sumB[vb] / np.maximum(cnt, 1) / 4)[cnt >= 16]))
num = nOther * meanAlb + effA / 4; den = nOther * meanAlb + effB / 4
ratio = np.where(padpx, num / np.maximum(den, 1e-9), 1.0)
OUTL = FL * ratio.reshape(H, W)[..., None]
# full pad pixels: lighting field = 5 x 5 median of frame / effective albedo (removes the 1-2 px old seam lines, keeps shadow steps)
fullpx = ((cnt >= 16) & (nOther == 0)).reshape(H, W); eB = (effB / np.maximum(cnt, 1) / 4).reshape(H, W); eT = (tonA / np.maximum(cnt, 1) / 4).reshape(H, W)
# new joints drawn with the INSTALLED seam look measured on this frame: d = L / median9(L) - 1 as a function of the screen distance (px) to the
# line and the line's projected width (px), separately for lines of constant x and constant y (the texture filtering is anisotropic)
X = p0[:, 0].reshape(H, W); Y = p0[:, 1].reshape(H, W)
gX = np.hypot(np.gradient(X, axis=1), np.gradient(X, axis=0)); gY = np.hypot(np.gradient(Y, axis=1), np.gradient(Y, axis=0))
SW_ = 10.0 / TXM                                                              # installed seam width (m): 10 dark+bevel texels
st = [np.roll(np.roll(LUM, dy_, 0), dx_, 1) for dy_ in range(-4, 5) for dx_ in range(-4, 5)]; dfr = LUM / np.maximum(np.median(np.stack(st, 0), 0), 1e-6) - 1; del st
oldx = np.abs(((X - 2) + 3) % 6 - 3) / np.maximum(gX, 1e-6); oldy = np.abs((Y + 3) % 6 - 3) / np.maximum(gY, 1e-6)
WB = [0, 0.35, 0.5, 0.7, 1.0, 9]; DB = np.arange(0, 3.01, 0.25); TAB = {}
for nm, dist, other, g in (('x', oldx, oldy, gX), ('y', oldy, oldx, gY)):
    wpx = SW_ / np.maximum(g, 1e-6); tab = np.zeros((len(WB) - 1, len(DB) - 1)); m0 = fullpx & in7 & (other > 3.0)
    for i in range(len(WB) - 1):
        for j in range(len(DB) - 1):
            m = m0 & (wpx >= WB[i]) & (wpx < WB[i + 1]) & (dist >= DB[j]) & (dist < DB[j + 1]); tab[i, j] = float(dfr[m].mean()) if m.sum() > 20 else 0.0
    tab -= np.median(tab[:, -3:], axis=1, keepdims=True)                    # zero far from the line
    TAB[nm] = tab
def lookup(nm, dist, g):
    wpx = SW_ / np.maximum(g, 1e-6); i = np.clip(np.searchsorted(WB, wpx) - 1, 0, len(WB) - 2); j = np.clip(np.floor(dist / 0.25).astype(int), 0, len(DB) - 2)
    return np.where(dist < 3.0, TAB[nm][i, j], 0.0)
svcM = np.abs(Y) >= YB
nxl = np.where(svcM, np.min(np.abs(X[..., None] - SXJ), -1), np.min(np.abs(X[..., None] - XJ), -1))
nxl = np.minimum(nxl, np.min(np.abs(X[..., None] - np.array([STRAP['x'] - STRAP['halfWidth'], STRAP['x'] + STRAP['halfWidth']])), -1))
nyl = np.where(svcM, np.minimum(np.abs(np.abs(Y) - YB), np.abs(np.abs(Y) - 60.0)), np.minimum(np.min(np.abs(Y[..., None] - YJ), -1), np.abs(np.abs(Y) - YB)))
instrapM = np.abs(X - STRAP['x']) < STRAP['halfWidth']
nyl = np.where(instrapM, 99.0, nyl)                                           # the strap runs through: no cross joints inside it
fac = (1 + lookup('x', nxl / np.maximum(gX, 1e-6), gX)) * (1 + lookup('y', nyl / np.maximum(gY, 1e-6), gY))
for ch in range(3):
    Lc = np.where(fullpx, FL[..., ch] / np.maximum(eB, 1e-6), np.nan).astype(np.float32); st = []
    for dy_ in range(-2, 3):
        for dx_ in range(-2, 3): st.append(np.roll(np.roll(Lc, dy_, 0), dx_, 1))
    Lm = np.nanmedian(np.stack(st, 0), 0); del st
    OUTL[..., ch] = np.where(fullpx & np.isfinite(Lm), Lm * eT * fac, OUTL[..., ch])
out = srgb(OUTL); out = np.clip(out, 0, 1)
out8 = np.round(out * 255).astype(np.uint8); fr8 = np.round(frame * 255).astype(np.uint8)
# safety lines stay exactly as captured: pixels whose centre ray meets the marking strips (z -1.63, |y| 57 +- 0.35, |x| <= 68), dilated 1 px
tm = (-1.63 - E[2]) / d0[:, 2]; pm = E[None] + d0 * tm[:, None]
mk_ = ((tm > 0) & (np.abs(pm[:, 0]) <= 68.0) & (np.abs(np.abs(pm[:, 1]) - 57.0) <= 0.35)).reshape(H, W); mkd = mk_.copy()
for dy_ in (-1, 0, 1):
    for dx_ in (-1, 0, 1): mkd |= np.roll(np.roll(mk_, dy_, 0), dx_, 1)
out8[mkd] = fr8[mkd]
changed = np.any(out8 != fr8, axis=2)
def save(arr, path):
    im = bpy.data.images.new('o', W, H, alpha=False); im.pixels[:] = np.concatenate([arr[::-1], np.ones((H, W, 1))], axis=2).ravel().tolist(); im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
save(out8 / 255.0, os.path.join(OUT, 'design-720.png'))
np.savez_compressed(os.path.join(OUT, 'maps.npz'), ratio=ratio.reshape(H, W).astype(np.float32), cnt=cnt.reshape(H, W).astype(np.uint8), masked=masked.reshape(H, W))
ys_, xs_ = np.nonzero(changed)
rep = {'installedSeamsFrom': 'texture (W10 deck BC/ORM tiled 24 m on the Engine Cube top; the cube has no seam geometry)',
       'uvOrientationCorrelation': corr, 'uvOrientationUsed': best, 'seamContrastK': {'footprintBandCentresM': [round(c_, 3) for c_ in cen], 'k': kband}, 'installedSeamLookFromFrame': {'widthBandsPx': WB, 'distBinsPx': DB.tolist(), 'xLines': TAB['x'].round(4).tolist(), 'yLines': TAB['y'].round(4).tolist()}, 'w10': {'plateTonesLinear': cells.round(4).tolist(), 'seamProfileRel': PROF.round(3).tolist(), 'seamOffsetsTexels': offs.tolist(), 'texelsPerMetre': TXM},
       'pixels': {'padVisible': int(padpx.sum()), 'padFull16': int((cnt >= 16).sum()), 'boundary': int(len(boundary)), 'masked': int(masked.sum()), 'changed': int(changed.sum()),
                  'changedBox': [int(xs_.min()), int(ys_.min()), int(xs_.max()), int(ys_.max())] if len(xs_) else None},
       'ratio': {'p1': float(np.percentile(ratio[padpx], 1)), 'median': float(np.median(ratio[padpx])), 'p99': float(np.percentile(ratio[padpx], 99))},
       'meanLumaBeforeAfterPad': [float((fr8.reshape(-1, 3) @ Lw)[padpx].mean()), float((out8.reshape(-1, 3) @ Lw)[padpx].mean())]}
json.dump(rep, open(os.path.join(OUT, 'floor.json'), 'w'), indent=1); print('FLOOR_OK', json.dumps(rep))
