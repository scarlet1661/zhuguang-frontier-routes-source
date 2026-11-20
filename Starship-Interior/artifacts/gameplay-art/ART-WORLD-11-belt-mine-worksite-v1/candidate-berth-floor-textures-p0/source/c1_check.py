# MAIN711 floor panels (Claude): native read checks on the design frame vs the installed frame (full pad pixels, near field footprint < 0.45 m).
# d = luminance / local 9 x 9 median - 1. (1) seam darkness vs distance to the nearest joint line: installed seams (x = 2 mod 6, y = 0 mod 6)
# in the installed frame vs the new joints in the design frame; (2) residual of the old seams in the design (pixels >= 1.5 m from any new joint);
# (3) pixels changed outside the visible pad (must be 0).
# Usage: python c1_check.py <installed png> <design png> <maps.npz> <layout.json> <out json>
import sys, json, math
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
B, D, MAPS, LJ, OUT = sys.argv[1:6]; LAY = json.load(open(LJ, encoding='utf-8'))
lum = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float) @ [0.2126, 0.7152, 0.0722]
LB, LD = lum(B), lum(D); M = np.load(MAPS); full = (M['cnt'] >= 16) & ~M['masked']
def med9(L):
    st = np.stack([np.roll(np.roll(L, dy, 0), dx, 1) for dy in range(-4, 5) for dx in range(-4, 5)], 0); return np.median(st, 0)
dB, dD = LB / np.maximum(med9(LB), 1e-3) - 1, LD / np.maximum(med9(LD), 1e-3) - 1
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0))
ys, xs = np.nonzero(full); d = F_[None] + R_[None] * ((xs + .5 - 640) / f)[:, None] - U_[None] * ((ys + .5 - 360) / f)[:, None]; d /= np.linalg.norm(d, axis=1)[:, None]
t = (-1.65 - E[2]) / d[:, 2]; p = E[None] + d * t[:, None]; foot = t / f / np.abs(d[:, 2]); near = foot < 0.45
x, y = p[:, 0], p[:, 1]
old = np.minimum(np.abs(((x - 2) + 3) % 6 - 3), np.abs((y + 3) % 6 - 3))
XJ = np.array(LAY['bearing']['xJoints']); YJ = np.array(LAY['bearing']['yJoints']); SX = np.array(LAY['service']['xJoints']); YB = LAY['service']['innerEdgeY']; sp = LAY['splice']
svc = np.abs(y) >= YB
dx = np.where(svc, np.min(np.abs(x[:, None] - SX[None]), 1), np.min(np.abs(x[:, None] - XJ[None]), 1))
dy = np.where(svc, np.minimum(np.abs(np.abs(y) - YB), np.abs(np.abs(y) - 60)), np.minimum(np.min(np.abs(y[:, None] - YJ[None]), 1), np.abs(np.abs(y) - YB)))
dstrap = np.minimum(np.abs(x - (sp['x'] - sp['halfWidth'])), np.abs(x - (sp['x'] + sp['halfWidth'])))
new = np.minimum(np.minimum(dx, dy), dstrap)
bins = np.arange(0, 0.61, 0.05)
def prof(dist, dv, m):
    out = []
    for a, b in zip(bins[:-1], bins[1:]):
        k = m & (dist >= a) & (dist < b); out.append(round(float(dv[ys[k], xs[k]].mean()), 4) if k.any() else None)
    return out
rep = {'nearPixels': int(near.sum()), 'binsM': bins.round(2).tolist(),
       'installedSeamProfile': prof(old, dB, near), 'designNewJointProfile': prof(new, dD, near),
       'designAtOldSeamsAwayFromNew': prof(old, dD, near & (new >= 1.5)), 'installedAtOldSeamsSameMask': prof(old, dB, near & (new >= 1.5))}
ca = np.asarray(Image.open(B).convert('RGB')); cd = np.asarray(Image.open(D).convert('RGB')); chg = np.any(ca != cd, axis=2)
rep['changedOutsidePad'] = int((chg & (M['cnt'] == 0)).sum()); rep['changedInsideMask'] = int((chg & M['masked']).sum()); rep['changedTotal'] = int(chg.sum())
json.dump(rep, open(OUT, 'w'), indent=1); print(json.dumps(rep))
