# ART-WORLD-14 candidate-cut-channel-p0 (Claude, MAIN612): the one private mask of the cut-channel material, T_W14_CutChannel_M.png (1024 x 1024
# RGB, linear), and its report. Plain Python + numpy + PIL, seeded, no photo source.
#   R  cut bands, LAYOUT mapping (one copy over the terrace, x along the cut): passes 6.5 - 12 m wide running along +X, each made of two or
#      three lanes; every pass is cut in runs of 45 - 130 m whose ends are staggered from pass to pass; a run fades darker over its last metres
#      and stops at a short cross scarp; dark kerf lines between passes, faint ones between lanes. 0.5 = neutral rock.
#   G  fine tool scores, TILING (48 m along the cut x 12 m across): thin dark streaks 3 - 28 m long, all along +X. 1 = no score.
#   B  dust and break-out, LAYOUT mapping: broad irregular patches, and a rim of rough break-out along the edge of the cut footprint where the
#      bands fade out. 0 = clean.
# The footprint of the cut faces (slot 1 of the mother rock) is rasterised into the layout so the bands fade at its real edge.
# Also writes the preview stand-ins used by c1_render.py (Cycles has no mip selection; see the render report).
# Usage: python c1_mask.py <out dir>
import os, sys, json, math
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
from c1_common import *
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'textures'), exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True); os.makedirs(os.path.join(OUT, 'preview'), exist_ok=True)
N = 1024; L = REC['layout']; SEED = 612; rng = np.random.default_rng(SEED)
xm = (L['x0'] + (np.arange(N) + 0.5) / N * L['lx']) / 100.0; ym = (L['y0'] + (np.arange(N) + 0.5) / N * L['ly']) / 100.0; DX, DY = L['lx'] / N / 100.0, L['ly'] / N / 100.0          # metres; column = x, row = y
# ---------------------------------------------------------------- footprint of the cut faces in the layout grid
T, UV, NC, MAT = rock(); CUT = T[MAT == 1] / 100.0; INS = np.zeros((N, N), bool)
for t in CUT:
    c = (t[:, 0] * 100.0 - L['x0']) / L['lx'] * N - 0.5; r = (t[:, 1] * 100.0 - L['y0']) / L['ly'] * N - 0.5; c0, c1 = max(0, int(math.floor(c.min()))), min(N - 1, int(math.ceil(c.max()))); r0, r1 = max(0, int(math.floor(r.min()))), min(N - 1, int(math.ceil(r.max())))
    if c1 < c0 or r1 < r0: continue
    gc, gr = np.meshgrid(np.arange(c0, c1 + 1), np.arange(r0, r1 + 1)); e = lambda a, b: (c[b] - c[a]) * (gr - r[a]) - (r[b] - r[a]) * (gc - c[a]); w0, w1, w2 = e(0, 1), e(1, 2), e(2, 0)
    INS[r0:r1 + 1, c0:c1 + 1] |= ((w0 >= 0) & (w1 >= 0) & (w2 >= 0)) | ((w0 <= 0) & (w1 <= 0) & (w2 <= 0))
assert INS.mean() > 0.3, INS.mean()
DIST = np.where(INS, 1e9, 0.0); dd = math.hypot(DX, DY)                                       # chamfer distance (m) from each inside texel to the nearest outside texel
for _ in range(64):
    P = np.pad(DIST, 1, constant_values=0.0)
    DIST = np.minimum.reduce([DIST, P[1:-1, :-2] + DX, P[1:-1, 2:] + DX, P[:-2, 1:-1] + DY, P[2:, 1:-1] + DY, P[:-2, :-2] + dd, P[:-2, 2:] + dd, P[2:, :-2] + dd, P[2:, 2:] + dd])
DIST = np.minimum(DIST, 64.0)
# ---------------------------------------------------------------- value noise helpers
def vnoise(shape, cells, rng_, wrap=False):
    gy, gx = cells; g = rng_.random((gy + (0 if wrap else 1), gx + (0 if wrap else 1))); yy = np.linspace(0, gy, shape[0], endpoint=False); xx = np.linspace(0, gx, shape[1], endpoint=False); y0 = np.floor(yy).astype(int); x0 = np.floor(xx).astype(int); fy = yy - y0; fx = xx - x0
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx); y1 = (y0 + 1) % gy if wrap else y0 + 1; x1 = (x0 + 1) % gx if wrap else x0 + 1
    return (g[np.ix_(y0, x0)] * (1 - fy)[:, None] * (1 - fx)[None] + g[np.ix_(y0, x1)] * (1 - fy)[:, None] * fx[None] + g[np.ix_(y1, x0)] * fy[:, None] * (1 - fx)[None] + g[np.ix_(y1, x1)] * fy[:, None] * fx[None])
smooth = lambda a, lo, hi: np.clip((a - lo) / (hi - lo), 0, 1) ** 2 * (3 - 2 * np.clip((a - lo) / (hi - lo), 0, 1))
# ---------------------------------------------------------------- R: passes, lanes, staggered runs
R = np.full((N, N), 0.5); KERF = np.zeros((N, N)); passes = []; y = ym[0] - DY / 2; sign = 1.0
while y < ym[-1]:
    wdt = float(rng.uniform(6.5, 12.0)); nl = 3 if wdt > 9.0 else 2; cuts = np.sort(rng.uniform(0.3, 0.7, nl - 1)) if nl == 2 else np.array([rng.uniform(0.27, 0.38), rng.uniform(0.62, 0.73)]); lanes = np.concatenate([[0.0], cuts, [1.0]]) * wdt + y
    passes.append({'y0': y, 'y1': y + wdt, 'lanes': lanes.tolist(), 'sign': sign}); y += wdt; sign = -sign
runs_total = 0
for p_ in passes:
    rows = np.nonzero((ym >= p_['y0']) & (ym < p_['y1']))[0]
    if not len(rows): continue
    x = xm[0] - float(rng.uniform(0, 110)); ends = []
    while x < xm[-1]: ln_ = float(rng.uniform(45.0, 130.0)); ends.append((x, x + ln_)); x += ln_
    for li in range(len(p_['lanes']) - 1):
        lrows = rows[(ym[rows] >= p_['lanes'][li]) & (ym[rows] < p_['lanes'][li + 1])]
        if not len(lrows): continue
        lane_off = float(rng.uniform(-0.05, 0.05)); stag = float(rng.uniform(-7.0, 7.0))                    # each lane ends a few metres before or after its pass
        for (a, b) in ends:
            a2, b2 = a + stag, b + stag; cols = np.nonzero((xm >= a2) & (xm < b2))[0]
            if not len(cols): continue
            if li == 0: p_.setdefault('tones', {})[a] = 0.5 + p_['sign'] * float(rng.uniform(0.10, 0.24)) + float(rng.uniform(-0.07, 0.07)); runs_total += 1
            tone = p_['tones'][a] + lane_off; tail = float(rng.uniform(8.0, 16.0)); fade = smooth(b2 - xm[cols], 0.0, tail)                 # the +X end of a run: the last metres fade darker ...
            row_vals = tone - 0.16 * (1.0 - fade); R[np.ix_(lrows, cols)] = row_vals[None, :]
            KERF[np.ix_(lrows, cols[xm[cols] >= b2 - 1.5 * DX])] = np.maximum(KERF[np.ix_(lrows, cols[xm[cols] >= b2 - 1.5 * DX])], 0.8)   # ... and stop at a cross scarp
    r_edge = np.argmin(np.abs(ym - p_['y1'])); KERF[max(0, r_edge - 1):r_edge + 1, :] = np.maximum(KERF[max(0, r_edge - 1):r_edge + 1, :], 1.0)             # kerf between passes (two texels, about 0.66 m)
    for yl in p_['lanes'][1:-1]: r_l = int(np.argmin(np.abs(ym - yl))); KERF[r_l, :] = np.maximum(KERF[r_l, :], 0.45)                                       # faint kerf between lanes
R = np.where(KERF > 0, R * (1 - KERF) + 0.08 * KERF, R)
# ---------------------------------------------------------------- B: dust patches + break-out rim; the bands fade at the rim
nz = 0.55 * vnoise((N, N), (6, 10), rng) + 0.30 * vnoise((N, N), (14, 24), rng) + 0.15 * vnoise((N, N), (34, 58), rng); patch = smooth(nz, 0.50, 0.68)
rim = 1.0 - smooth(DIST, 2.0, 14.0 + 10.0 * vnoise((N, N), (20, 34), rng)); B = np.clip(0.55 * patch + 0.9 * rim, 0, 1) * INS
R = 0.5 + (R - 0.5) * (1.0 - 0.85 * rim) * (1.0 - 0.35 * patch); R = np.where(INS, R, 0.5)
# ---------------------------------------------------------------- G: fine scores (tiles)
G = np.ones((N, N)); F_ = REC['fine']; fx_m, fy_m = F_['px'] / N / 100.0, F_['py'] / N / 100.0; cols = np.arange(N)
for _ in range(300):
    r0 = int(rng.integers(0, N)); th = int(rng.integers(2, 8)); c0 = int(rng.integers(0, N)); ln_ = int(rng.uniform(3.0, 28.0) / fx_m); dep = float(rng.uniform(0.3, 1.0)); drift = float(rng.uniform(-3.0, 3.0))
    t = np.arange(ln_) / max(ln_ - 1, 1); env = np.minimum(1.0, np.minimum(t, 1 - t) / 0.12) * dep; cc = (c0 + np.arange(ln_)) % N; rc = r0 + drift * t
    for k in range(th):
        prof = math.sin(math.pi * (k + 0.5) / th); rr = np.round(rc + k).astype(int) % N; G[rr, cc] = np.minimum(G[rr, cc], 1.0 - env * prof)
G = np.clip(G * (0.94 + 0.06 * vnoise((N, N), (128, 128), rng, wrap=True)), 0, 1)
# ---------------------------------------------------------------- write
q = lambda a: np.round(np.clip(a, 0, 1) * 255).astype(np.uint8); IMG = np.dstack([q(R), q(G), q(B)]); TEX = os.path.join(OUT, 'textures', 'T_W14_CutChannel_M.png'); Image.fromarray(IMG, 'RGB').save(TEX)
# preview stand-ins (not part of the material): what a mip-mapped sampler would return at each view
def box(a, k):                                                   # periodic box mean of k x k texels
    c = np.cumsum(np.cumsum(np.pad(a, ((k, k), (k, k)), mode='wrap'), 0), 1); h = k // 2; n = a.shape[0]; i0 = k - h; return (c[i0 + k:i0 + k + n, i0 + k:i0 + k + n] - c[i0:i0 + n, i0 + k:i0 + k + n] - c[i0 + k:i0 + k + n, i0:i0 + n] + c[i0:i0 + n, i0:i0 + n]) / (k * k)
def boxxy(a, kx, ky):
    c = np.cumsum(np.pad(a, ((0, 0), (kx, kx)), mode='edge'), 1); a2 = (c[:, 2 * kx - kx // 2:2 * kx - kx // 2 + a.shape[1]] - c[:, kx - kx // 2:kx - kx // 2 + a.shape[1]]) / kx
    c = np.cumsum(np.pad(a2, ((ky, ky), (0, 0)), mode='edge'), 0); return (c[2 * ky - ky // 2:2 * ky - ky // 2 + a.shape[0]] - c[ky - ky // 2:ky - ky // 2 + a.shape[0]]) / ky
PRE = {}
for view, blur_m in (('near-exterior', 3.2), ('berth-wide', 0.0)):
    if blur_m > 0: kx, ky = max(1, int(round(blur_m / DX))), max(1, int(round(blur_m / DY))); Rv, Bv = boxxy(R, kx, ky), boxxy(B, kx, ky); Gv = np.full((N, N), G.mean())
    else: Rv, Bv = R, B; Gv = box(G, 8)
    fn = 'mask_%s.png' % view; Image.fromarray(np.dstack([q(Rv), q(Gv), q(Bv)]), 'RGB').save(os.path.join(OUT, 'preview', fn)); PRE[view] = {'file': fn, 'layoutBoxBlurM': blur_m, 'fine': 'constant mean' if blur_m > 0 else '8 x 8 texel box mean'}
ins = INS; REP = {'task': 'MAIN612', 'texture': {'file': 'textures/T_W14_CutChannel_M.png', 'sha256': sha(TEX), 'size': [N, N], 'channels': 'RGB 8 bit, linear (no sRGB)'}, 'seed': SEED,
                  'layout': {'x0Cm': L['x0'], 'y0Cm': L['y0'], 'lxCm': L['lx'], 'lyCm': L['ly'], 'texelCm': [round(DX * 100, 2), round(DY * 100, 2)], 'column': 'x', 'row': 'y (row 0 = y0)', 'footprintShareOfTexture': round(float(ins.mean()), 3)},
                  'fine': {'pxCm': F_['px'], 'pyCm': F_['py'], 'texelCm': [round(fx_m * 100, 2), round(fy_m * 100, 2)], 'scores': 300},
                  'R': {'passes': len(passes), 'passWidthM': [round(min(p['y1'] - p['y0'] for p in passes), 2), round(max(p['y1'] - p['y0'] for p in passes), 2)], 'runs': runs_total, 'insideFootprint': {'mean': round(float(R[ins].mean()), 3), 'p5': round(float(np.percentile(R[ins], 5)), 3), 'p95': round(float(np.percentile(R[ins], 95)), 3)}},
                  'G': {'mean': round(float(G.mean()), 3), 'p5': round(float(np.percentile(G, 5)), 3), 'shareBelow0.8': round(float((G < 0.8).mean()), 3), 'tiles': True},
                  'B': {'insideFootprint': {'mean': round(float(B[ins].mean()), 3), 'shareOver0.5': round(float((B[ins] > 0.5).mean()), 3)}},
                  'previewStandIns': PRE}
json.dump(REP, open(os.path.join(OUT, 'data', 'mask-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
Image.fromarray(IMG, 'RGB').resize((512, 512), Image.LANCZOS).save(os.path.join(OUT, 'preview', 'mask_peek.png')); print('C1_MASK', REP['texture']['sha256'][:12], 'passes', len(passes), 'runs', runs_total, 'R', REP['R']['insideFootprint'], 'G', REP['G'], 'B', REP['B'], 'footprint', REP['layout']['footprintShareOfTexture'])
