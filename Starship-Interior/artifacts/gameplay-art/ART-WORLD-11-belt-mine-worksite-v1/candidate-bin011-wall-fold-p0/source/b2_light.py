# 砾环 011 bin wall fold (Claude): light model of the 011 shell walls on the real berth-wide frame.
# Installed L1 ServiceLamp (WayfarerOuterArt.cpp :398): mount (100,-122,84.94) m -> target (74,-91,25), 30000 cd, inner 18 / outer 32 deg,
# attenuation radius 114 m, inverse-square, shadows on. Per pixel of the 011 wall facets: surface point by ray-plane, irradiance
# E = cd * cone(theta) * window(d) * max(0, n.l) / d^2 * visible(lamp), shadow rays against 011 + ladder691 + bridge637.
# Fit (paint assumed uniform per channel): lin = alpha_c * (E + A)  ->  ratio model for relighting: S(n) = E(n) + A.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import b1_survey as B
LMP = B.L1; MT = LMP['mount']; AX = (LMP['target'] - MT) / np.linalg.norm(LMP['target'] - MT)
ci, co = np.cos(np.radians(LMP['inner'])), np.cos(np.radians(LMP['outer']))
def irr(Pts, N, occ=None):
    lv = MT - Pts; d = np.linalg.norm(lv, axis=-1); l = lv / d[..., None]
    ct = (-l) @ AX; cone = np.clip((ct - co) / (ci - co), 0, 1) ** 2; win = np.clip(1 - (d / LMP['rng']) ** 4, 0, 1) ** 2
    E = LMP['cd'] * cone * win * np.maximum(0, (N * l).sum(-1)) / d ** 2
    if occ is not None: E = E * (1 - occ)
    return E
def shadow(Pts, tris, eps=0.02, chunk=4000):
    """1 where the segment point->lamp hits any triangle (Moller-Trumbore, vectorised over triangles)."""
    v0, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]; out = np.zeros(len(Pts))
    for s in range(0, len(Pts), 64):
        O = Pts[s:s + 64]; D = MT - O; dl = np.linalg.norm(D, axis=1); D = D / dl[:, None]; O = O + D * eps
        hit = np.zeros(len(O), bool)
        for c in range(0, len(tris), chunk):
            a, b1, b2 = v0[c:c + chunk], e1[c:c + chunk], e2[c:c + chunk]
            pv = np.cross(D[:, None], b2[None]); det = (b1[None] * pv).sum(-1); inv = 1 / np.where(np.abs(det) < 1e-12, np.nan, det)
            tv = O[:, None] - a[None]; u = (tv * pv).sum(-1) * inv; qv = np.cross(tv, b1[None]); v = (D[:, None] * qv).sum(-1) * inv; t = (b2[None] * qv).sum(-1) * inv
            h = (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < dl[:, None] - eps); hit |= np.nan_to_num(h, nan=0).astype(bool).any(1)
        out[s:s + 64] = hit
    return out
def ray(x, y):
    x = np.asarray(x, float)[..., None]; y = np.asarray(y, float)[..., None]
    r = B.FW + B.RT * ((x - 640) / B.FOC) - B.UP * ((y - 360) / B.FOC); return r / np.linalg.norm(r, axis=-1)[..., None]
if __name__ == '__main__':
    objs = B.scene(); ib = np.load(os.path.join(HERE, 'idbuf.npz')); names = json.loads(str(ib['names'])); oid, tri = ib['oid'], ib['tri']
    T = objs['011']; fn = -np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fn /= np.linalg.norm(fn, axis=1)[:, None]      # outward (site soup winding is inward)
    walls = [i for i in range(len(T)) if abs(fn[i, 2]) < 1e-6 and T[i][:, 2].min() < 4 and T[i][:, 2].max() > 25]
    k = names.index('011'); m = (oid == k) & np.isin(tri, walls)
    # HUD and frame-edge exclusion; interior pixels only (not next to a face edge)
    inner = m.copy(); inner[1:] &= tri[1:] == tri[:-1]; inner[:-1] &= tri[:-1] == tri[1:]; inner[:, 1:] &= tri[:, 1:] == tri[:, :-1]; inner[:, :-1] &= tri[:, :-1] == tri[:, 1:]
    inner[616:693, 415:866] = False
    ys, xs = np.nonzero(inner); sel = (ys % 2 == 0) & (xs % 2 == 0); ys, xs = ys[sel], xs[sel]; F = tri[ys, xs]
    r = ray(xs + .5, ys + .5); n = fn[F]; p0 = T[F, 0]; t = ((p0 - B.EYE) * n).sum(1) / (r * n).sum(1); Pts = B.EYE + r * t[:, None]
    occl = np.concatenate([T, objs['ladder691'], objs['bridge637']])
    sh = shadow(Pts, occl)
    E = irr(Pts, n, sh)
    img = np.asarray(Image.open(B.IMG).convert('RGB'), np.float64) / 255.0; lin = img ** 2.2; Lin = lin[ys, xs]
    res = {}
    lum = Lin @ np.array([0.2126, 0.7152, 0.0722])
    X = np.stack([E, np.ones_like(E)], 1); co_, *_ = np.linalg.lstsq(X, lum, rcond=None); pred = X @ co_; r2 = 1 - ((pred - lum) ** 2).mean() / lum.var()
    A = co_[1] / co_[0]
    per = {}
    for f_ in sorted(set(F.tolist())):
        q = F == f_; per[int(f_)] = dict(az=round(float(np.degrees(np.arctan2(fn[f_, 1], fn[f_, 0]))), 1), n=int(q.sum()), meanE=round(float(E[q].mean()), 3), shadowFrac=round(float(sh[q].mean()), 3),
                                        meanLum=round(float(lum[q].mean()), 4), predLum=round(float(pred[q].mean()), 4))
    res = dict(model='lum_lin = alpha * (E + A), E in lux from L1 (cone, inverse-square window, n.l, shadow)', alpha=float(co_[0]), A_lux=float(A), r2=float(r2), samples=int(len(E)), perFace=per,
               channelAlpha=[float(np.linalg.lstsq(X, Lin[:, c], rcond=None)[0][0]) for c in range(3)], channelA=[float((lambda cc: cc[1] / cc[0])(np.linalg.lstsq(X, Lin[:, c], rcond=None)[0])) for c in range(3)])
    json.dump(res, open(os.path.join(HERE, 'lightfit.json'), 'w'), indent=1); print(json.dumps(res, indent=1))
