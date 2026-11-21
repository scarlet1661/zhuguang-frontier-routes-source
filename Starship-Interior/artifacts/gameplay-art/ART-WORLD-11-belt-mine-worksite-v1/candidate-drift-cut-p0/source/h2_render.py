# 砾环 drift composition (Claude): CPU composite of the design (two cut-face layers + drift floor) and the added work light into the real
# approach frames. Unchanged pixels keep the real frame bit-for-bit.
#   design samples : lin = albedo_rock * texmod * K * E_lamp * colour + AMB      (rock texture modulation from a lit rock patch of the same frame)
#   scene samples  : lin = real + albedo_rock * K * E_lamp * colour               (the new lamp also lights what it reaches)
#   void samples   : real
# K (lux -> linear) from the MAIN711 calibration (crusher shell under L2: lum_lin = 0.1422 x lux), scaled to rock by the frame's lit-rock /
# shell ratio; AMB = the frame's star-shadowed rock level. Lamp: spot, inverse square, smooth cone, attenuation window, hard shadows from the
# design + scene. Usage: python h2_render.py <params.json> <view: approach-near|approach-far> <ss> <out png> [crop x0 y0 x1 y1]
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import g1_scene as G
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'bin011'))
PR = json.load(open(sys.argv[1])); VIEW = sys.argv[2]; SS = int(sys.argv[3]); OUT = sys.argv[4]
S = G.scene(); C = G.cameras(); cam = C[VIEW]; names = list(S); D = np.load(os.path.join(HERE, 'design.npz')); TD = D['T']
L = PR['lamp']; LM = np.array(L['mount'], float); LT = np.array(L['target'], float); AX = (LT - LM) / np.linalg.norm(LT - LM)
ci, co = np.cos(np.radians(L['inner'])), np.cos(np.radians(L['outer'])); RNG = L['radiusCm'] / 100.0; COL = np.array(L['colour'], float)
K = 0.12; AMB = 0.0012
img = np.asarray(Image.open(cam['image']).convert('RGB'), float) / 255.0; LIN = img ** 2.2
# rock albedo colour and texture modulation from lit rock of the near frame (bottom-left lit rock)
NEAR = np.asarray(Image.open(C['approach-near']['image']).convert('RGB'), float) / 255.0 ** 1; NL = (NEAR) ** 2.2
patch = NL[330:600, 120:420]; pl = patch @ [.2126, .7152, .0722]
from numpy.lib.stride_tricks import sliding_window_view as swv
pad = np.pad(pl, 12, mode='reflect'); blur = swv(pad, (25, 25)).mean((-1, -2)); TEX = np.clip(pl / np.maximum(blur, 1e-4), 0.6, 1.5)
ALBC = patch.reshape(-1, 3).mean(0); ALBC = ALBC / ALBC.mean()            # colour tint of the rock (mean 1)
def tex(P, n):
    a = np.abs(n); ax = np.argmax(a, 1); u = np.where(ax == 0, P[:, 1], P[:, 0]); v = np.where(ax == 2, P[:, 1], P[:, 2])
    iu = (np.floor(u / 0.5) % TEX.shape[1]).astype(int); iv = (np.floor(v / 0.5) % TEX.shape[0]).astype(int); return TEX[iv, iu]
def lamp_E(P, N):
    lv = LM - P; d = np.linalg.norm(lv, axis=1); l = lv / d[:, None]; ct = (-l) @ AX; cone = np.clip((ct - co) / (ci - co), 0, 1) ** 2
    win = np.clip(1 - (d / RNG) ** 4, 0, 1) ** 2; return L['candela'] * cone * win * np.maximum(0, (N * l).sum(1)) / d ** 2
def occluded(P, tris, chunk=3000):
    v0, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]; out = np.zeros(len(P), bool)
    for s in range(0, len(P), 256):
        O = P[s:s + 256]; Dv = LM - O; dl = np.linalg.norm(Dv, axis=1); Dv /= dl[:, None]; O = O + Dv * 0.3; hit = np.zeros(len(O), bool)
        for c in range(0, len(tris), chunk):
            a, b1, b2 = v0[c:c + chunk], e1[c:c + chunk], e2[c:c + chunk]
            pv = np.cross(Dv[:, None], b2[None]); det = (b1[None] * pv).sum(-1); inv = 1 / np.where(np.abs(det) < 1e-12, np.nan, det)
            tv = O[:, None] - a[None]; u = (tv * pv).sum(-1) * inv; qv = np.cross(tv, b1[None]); v = (Dv[:, None] * qv).sum(-1) * inv; t = (b2[None] * qv).sum(-1) * inv
            h = (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < dl[:, None] - 0.6); hit |= np.nan_to_num(h, nan=0).astype(bool).any(1)
        out[s:s + 256] = hit
    return out
objs = [S[k] for k in names] + [TD]; KD = len(names)
depth, oid, tri = G.raster(cam, objs, ss=SS)
W, H = 1280 * SS, 720 * SS; FO = 640 / np.tan(np.radians(cam['fov'] / 2)) * SS; E, Bm = cam['eye'], cam['basis']
hit = oid >= 0; ys, xs = np.nonzero(hit)
dirs = Bm[0][None] + Bm[1][None] * ((xs[:, None] + .5 - W / 2) / FO) - Bm[2][None] * ((ys[:, None] + .5 - H / 2) / FO)
P = E + dirs * (depth[ys, xs])[:, None]
Tall = [objs[k] for k in range(len(objs))]; Tsel = np.array([Tall[o][t] for o, t in zip(oid[ys, xs], tri[ys, xs])])
n = np.cross(Tsel[:, 1] - Tsel[:, 0], Tsel[:, 2] - Tsel[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]; n *= np.sign(((E - P) * n).sum(1))[:, None]
Eл = lamp_E(P, n); act = Eл > 1e-4
# shadow blockers: design + scene triangles near the lamp-to-target corridor
allT = np.concatenate(objs); lo = np.minimum(LM, np.array([-420, -120, -20.0])) - 5; hi = np.maximum(LM, np.array([-60, 140, 120.0])) + 5
bb = (allT.max(1) >= lo).all(1) & (allT.min(1) <= hi).all(1); blk = allT[bb]
occ = np.zeros(len(P), bool); idx = np.flatnonzero(act); occ[idx] = occluded(P[idx], blk); Eл = np.where(occ, 0, Eл)
isD = oid[ys, xs] == KD
sub = np.zeros((H, W, 3)); sub[:] = np.repeat(np.repeat(LIN, SS, 0), SS, 1)
add = (ALBC[None] * COL[None]) * (K * Eл)[:, None]
sub[ys[~isD], xs[~isD]] += add[~isD]
tm = tex(P[isD], n[isD]); sub[ys[isD], xs[isD]] = add[isD] * tm[:, None] + AMB * ALBC[None]
aft = sub.reshape(720, SS, 1280, SS, 3).mean((1, 3))
changed = np.zeros((H, W), bool); changed[ys[isD], xs[isD]] = True; changed[ys[~isD], xs[~isD]] |= Eл[~isD] > 1e-6
chg = changed.reshape(720, SS, 1280, SS).any((1, 3))
outl = np.where(chg[..., None], aft, LIN); disp = (np.clip(outl, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)
im = Image.fromarray(disp)
if len(sys.argv) > 8: im = im.crop(tuple(int(a) for a in sys.argv[5:9]))
im.save(OUT)
real8 = (np.clip(LIN, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8); dd = np.abs(disp.astype(int) - real8.astype(int)).sum(2); yy, xx = np.nonzero(dd > 3)
dmask = np.zeros((H, W)); dmask[ys[isD], xs[isD]] = 1; dpx = dmask.reshape(720, SS, 1280, SS).mean((1, 3)) > 0.5
lum = disp.astype(float) @ [.2126, .7152, .0722]
tags = D['tags']; kind = np.full((H, W), '', dtype=object); kind[ys[isD], xs[isD]] = [t.split(':')[0] for t in tags[tri[ys[isD], xs[isD]]]]
rep = dict(view=VIEW, changedPx=int((dd > 3).sum()), bbox=[int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())] if len(xx) else None, designPx=int(dpx.sum()),
           lampShadowedFrac=float(occ[idx].mean()) if len(idx) else None)
for kname in ('N', 'B', 'F'):
    m = (kind == kname).reshape(720, SS, 1280, SS).mean((1, 3)) > 0.5
    if m.any(): rep[kname] = dict(px=int(m.sum()), lumMedian=round(float(np.median(lum[m])), 1), lumP10P90=np.percentile(lum[m], [10, 90]).round(1).tolist(), xRange=[int(np.nonzero(m)[1].min()), int(np.nonzero(m)[1].max())])
json.dump(rep, open(OUT[:-4] + '.json', 'w'), indent=1); print(json.dumps(rep))
np.savez_compressed(OUT[:-4] + '_kind.npz', kind=np.array([[{'': 0, 'N': 1, 'B': 2, 'F': 3}[k] for k in row] for row in kind[::SS, ::SS]], np.int8))
