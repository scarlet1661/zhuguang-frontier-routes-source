# MAIN711 009 ramp (Claude), step 1: read the installed edge. Yellow line pixels in Bench706/baseline/720/berth-wide.png back-projected onto the
# berth pad top (z -1.65); gantry 000 / other rows near the edge x -72..-40, y 55..70; camera = MAIN665 berth-wide.
# Usage: python a1_site.py <site.npz> <base.npy> <out json>
import sys, json, math
import numpy as np
sys.dont_write_bytecode = True
NPZ, BASE, OUT = sys.argv[1:4]
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0))
def proj(p): d = np.asarray(p, float) - E; z = d @ F_; return np.array([640 + f * (d @ R_) / z, 360 - f * (d @ U_) / z])
def ray(x, y): d = F_ + R_ * ((x + .5 - 640) / f) - U_ * ((y + .5 - 360) / f); return d / np.linalg.norm(d)
def onz(x, y, z): d = ray(x, y); t = (z - E[2]) / d[2]; return E + d * t
a = np.load(BASE).astype(float); r, g, b = a[..., 0], a[..., 1], a[..., 2]
ys, xs = np.nonzero((r - b > 12) & (g - b > 6) & (r > 40))
sel = (xs > 500) & (xs < 760) & (ys > 240) & (ys < 300); ys, xs = ys[sel], xs[sel]
pts = np.array([onz(x, y, -1.65) for x, y in zip(xs, ys)])
out = {'yellowPx': int(len(xs)), 'yellowSiteYRange': [round(float(pts[:, 1].min()), 2), round(float(pts[:, 1].max()), 2)], 'yellowSiteYMedian': round(float(np.median(pts[:, 1])), 3),
       'yellowSiteXRange': [round(float(pts[:, 0].min()), 2), round(float(pts[:, 0].max()), 2)]}
# per x bin the y of the yellow centre line
bins = {}
for p in pts: bins.setdefault(int(np.floor(p[0] / 4) * 4), []).append(p[1])
out['yellowYByX4m'] = {k: round(float(np.median(v)), 2) for k, v in sorted(bins.items())}
S = np.load(NPZ); near = {}
for k in S.keys():
    T = S[k].reshape(-1, 3, 3); m = (T[:, :, 0].max(1) > -75) & (T[:, :, 0].min(1) < -38) & (T[:, :, 1].max(1) > 55) & (T[:, :, 1].min(1) < 72) & (T[:, :, 2].min(1) < 3)
    if m.any():
        V = T[m].reshape(-1, 3); near[k] = {'tris': int(m.sum()), 'min': V.min(0).round(3).tolist(), 'max': V.max(0).round(3).tolist()}
out['rowsNearEdge'] = near
# 000 detail in x -50..-40, y 60..70
T = S['000'].reshape(-1, 3, 3); m = (T[:, :, 0].max(1) > -50) & (T[:, :, 0].min(1) < -40) & (T[:, :, 1].min(1) < 70) & (T[:, :, 2].min(1) < 0)
out['gantry000NearEdge'] = [T[i].reshape(-1, 3).min(0).round(3).tolist() + T[i].reshape(-1, 3).max(0).round(3).tolist() for i in np.flatnonzero(m)][:40]
for nm, p in {'edge_-68': (-68, 60, -1.65), 'edge_-56': (-56, 60, -1.65), 'edge_-50': (-50, 60, -1.65), 'edge_-44': (-44, 60, -1.65), 'deck_-50_63.2': (-50, 63.2, -2.05), 'deck_-50_61.8': (-50, 61.8, -2.05), 'deck_-50_68.5': (-50, 68.5, -2.05)}.items():
    out.setdefault('proj', {})[nm] = proj(p).round(2).tolist()
json.dump(out, open(OUT, 'w'), indent=1); print(json.dumps(out)[:3000])
