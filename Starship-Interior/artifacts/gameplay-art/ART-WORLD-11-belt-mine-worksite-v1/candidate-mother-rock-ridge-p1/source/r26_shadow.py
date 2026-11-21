# which rock geometry shadows the berth in the engineering berth-wide pair: pixels that went dark (stock - candidate luminance > 20) are
# back-projected (CPU raster of the candidate scene, same camera), then a ray toward the star (MAIN714 fit) is tested against the installed 660
# rock, the 721 stage and 721W; for 721W the first blocking triangle's block group is reported.
# Usage: python r26_shadow.py <pairs.json> <view key> <w1 cam name> <721 stage tris npz> <721W out npz> <params json>
import os, sys, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import r1_cams as R; G = R.G
PJ = json.load(open(sys.argv[1], encoding='utf-8'))['pairs'][sys.argv[2]]; cam = G.cameras()[sys.argv[3]]
a = np.asarray(Image.open(PJ['stock']).convert('RGB'), float) @ [.2126, .7152, .0722]; b = np.asarray(Image.open(PJ['candidate']).convert('RGB'), float) @ [.2126, .7152, .0722]
S = R.scene(); names = list(S); KR = names.index('foundation574/rock00'); T660 = S['foundation574/rock00']; T721 = np.load(sys.argv[4])['T']; O = np.load(sys.argv[5]); TW = O['V'][O['F']]; BK = O['BK']
BL = json.load(open(sys.argv[6]))['blocks']; S['foundation574/rock00'] = TW
d, o, t = G.raster(cam, [S[k] for k in names]); dark = (a - b > 20) & (o >= 0); ys, xs = np.nonzero(dark)
print('darkened px', len(ys), 'bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'objects', {names[k]: int((o[dark] == k).sum()) for k in np.unique(o[dark])})
rng = np.random.default_rng(3); i = rng.choice(len(ys), min(1500, len(ys)), replace=False); ys, xs = ys[i], xs[i]
FO = 640 / np.tan(np.radians(cam['fov'] / 2)); E, Bm = cam['eye'], cam['basis']
Dv = Bm[0][None] + Bm[1][None] * ((xs[:, None] + .5 - 640) / FO) - Bm[2][None] * ((ys[:, None] + .5 - 360) / FO); P = E + Dv * d[ys, xs][:, None]
SD = np.array([0.925, -0.163, 0.342]); SD /= np.linalg.norm(SD); P = P + SD * 0.05
def first_hit(T, Pp):
    v0, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; pv = np.cross(SD, e2); det = (e1 * pv).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    best = np.full(len(Pp), np.inf); idx = np.full(len(Pp), -1)
    for s in range(0, len(Pp), 100):
        tv = Pp[s:s + 100, None] - v0[None]; u = (tv * pv[None]).sum(-1) * inv[None]; qv = np.cross(tv, e1[None]); v = (qv @ SD) * inv[None]; tt = (qv * e2[None]).sum(-1) * inv[None]
        h = (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 0.01) & ok[None]; tt = np.where(h, tt, np.inf); j = tt.argmin(1); best[s:s + 100] = tt[np.arange(len(j)), j]; idx[s:s + 100] = np.where(np.isfinite(best[s:s + 100]), j, -1)
    return best, idx
print('samples', len(P), 'site pos pct 5/50/95', np.percentile(P, [5, 50, 95], axis=0).round(1).tolist())
for nm, T in (('installed660', T660), ('stage721', T721), ('candidate721W', TW)):
    bt, bi = first_hit(T, P); print(nm, 'star-blocked fraction %.3f' % np.isfinite(bt).mean())
    if nm == 'candidate721W':
        g = np.where(BK[bi] >= 1000, BK[bi] // 1000, np.where(BK[bi] > 0, 99, 0)); g = np.where(bi >= 0, g, -1)
        for v in np.unique(g):
            m = g == v; lab = 'not blocked' if v < 0 else ('721 base geometry' if v == 0 else ('cut face (removal)' if v == 99 else BL[v - 1]['name']))
            hp = P[m] + SD * bt[m][:, None] if v >= 0 else None
            print('  %-28s %5d  %s' % (lab, m.sum(), '' if hp is None else 'hit pts min %s max %s' % (hp.min(0).round(0).tolist(), hp.max(0).round(0).tolist())))
