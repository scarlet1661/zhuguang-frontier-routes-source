# convex blocks (half-space sets) -> closed polytopes for Blender; also exports the base mesh npz from the N1-N3 model output
# Usage: python w10_poly.py <params json> <blocks npz> [<m3_out npz> <base npz>]
import sys, itertools, json
sys.dont_write_bytecode = True
import numpy as np
PR = json.load(open(sys.argv[1])); CV, CF, CB, KIND = [], [], [], []
HULL = []
for bi, c in enumerate(PR['blocks']):
    if 'points' in c:                       # convex hull built in Blender from the point set
        pts = np.array(c['points'], float); CV.append(pts); KIND.append(c['kind']); HULL.append(bi); print(c['name'], 'hull of', len(pts), 'points', pts.min(0), pts.max(0)); continue
    n = np.array([p[:3] for p in c['planes']], float); dd = np.array([p[3] for p in c['planes']], float); L = np.linalg.norm(n, axis=1); n /= L[:, None]; dd /= L
    pts = []
    for i, j, k in itertools.combinations(range(len(n)), 3):
        A = n[[i, j, k]]
        if abs(np.linalg.det(A)) < 1e-9: continue
        x = np.linalg.solve(A, dd[[i, j, k]])
        if (n @ x <= dd + 1e-6).all(): pts.append(x)
    pts = np.unique(np.round(np.array(pts), 6), axis=0); base = sum(len(v) for v in CV); nf = 0
    for k in range(len(n)):
        on = np.flatnonzero(np.abs(pts @ n[k] - dd[k]) < 1e-5)
        if len(on) < 3: continue
        Q = pts[on]; cq = Q.mean(0); u = Q[0] - cq; u /= np.linalg.norm(u); v = np.cross(n[k], u)
        CF.append((on[np.argsort(np.arctan2((Q - cq) @ v, (Q - cq) @ u))] + base).tolist()); CB.append(bi); nf += 1
    CV.append(pts); KIND.append(c['kind']); print(c['name'], c['kind'], len(pts), 'verts', nf, 'faces', 'bbox', pts.min(0).round(1), pts.max(0).round(1))
offs = np.cumsum([0] + [len(v) for v in CV]); HV = {bi: (int(offs[bi]), int(offs[bi + 1])) for bi in HULL}
np.savez(sys.argv[2], CV=np.vstack(CV), CF=np.concatenate([np.array(f) for f in CF]) if CF else np.zeros(0, int), CL=np.array([len(f) for f in CF], int), CB=np.array(CB, int), KIND=np.array(KIND),
         HULL=np.array([[bi, *HV[bi]] for bi in HULL], int).reshape(-1, 3))
if len(sys.argv) > 4:
    R = np.load(sys.argv[3]); V, F = R['V'], R['F']; UV, N = R['UV'].copy(), R['N'].copy(); new = R['CF'] > 0
    ns = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ns /= np.linalg.norm(ns, axis=1)[:, None]
    for k in np.flatnonzero(new):          # same as m5_fbx (delivered N1-N3 model): template slot-0 box UV, flat normal
        ax = np.argmax(np.abs(ns[k])); pl = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]; UV[k] = V[F[k]][:, pl] / 1260.0; N[k] = ns[k]
    np.savez(sys.argv[4], V=V, F=F, UV=UV, N=N, M=np.where(new, 0, R['M']), SM=np.where(new, 0, R['SM']))
    print('base', len(R['F']), 'tris')
