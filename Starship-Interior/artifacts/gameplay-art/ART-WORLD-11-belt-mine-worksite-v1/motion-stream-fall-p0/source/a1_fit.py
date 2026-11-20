# Feeder711 stream fall sample (Claude), step 1: recover the R2 discharge trajectory from the existing 'stream' lumps of the engineering OBJ.
# R2 c1_compose_bl.py built them as: for k in 0..: tt = 0.02 + 0.02 k; centre = LIP + ec * v0 * tt - Z * 9.81 tt^2 / 2; on even k two lumps at
# lateral offsets pc * (+-0.25 + jitter); lump() = 8-face octahedron with per-vertex random scale (the +z / -z tips share the centre's x, y; the
# +-x tips share its y, z). Here: exact centres from those tips, fit LIP / ec / v0 by least squares with tt from the lump order, report residuals.
# Usage: python a1_fit.py <obj> <out json>
import sys, json, hashlib
import numpy as np
sys.dont_write_bytecode = True
OBJ, OUT = sys.argv[1:3]
P = []; TRI = []; GR = []; g = None
for line in open(OBJ, encoding='ascii'):
    t = line.split()
    if not t: continue
    if t[0] == 'v': P.append([float(x) for x in t[1:4]])
    elif t[0] == 'g': g = t[1]
    elif t[0] == 'f':
        ids = [int(x.split('/')[0]) - 1 for x in t[1:]]
        for j in range(1, len(ids) - 1): TRI.append([ids[0], ids[j + 1], ids[j]]); GR.append(g)
P = np.array(P); TRI = np.array(TRI); GR = np.array(GR)
S = np.flatnonzero(GR == 'stream'); assert len(S) % 8 == 0 and np.all(np.diff(S) == 1); nL = len(S) // 8
cen = []; rad = []
for i in range(nL):
    V = np.unique(P[TRI[S[8 * i:8 * i + 8]]].reshape(-1, 3), axis=0); assert len(V) == 6, len(V)
    top = V[np.argmax(V[:, 2])]; xs = V[np.argsort(V[:, 0])][[0, -1]]
    c = np.array([top[0], top[1], xs[:, 2].mean()]); cen.append(c); rad.append(float(np.abs(V - c).max()))
cen = np.array(cen)
tt = 0.02 + 0.04 * (np.arange(nL) // 2); side = np.where(np.arange(nL) % 2 == 0, -1.0, 1.0)
# model: cen = LIP + D * tt + pc * w + Z * (-4.905 tt^2); D horizontal (v0 * ec), w = side * 0.25 + jitter -> fit LIP (3), D (2) on pair means
pm = cen.reshape(-1, 2, 3).mean(1); tp = tt[::2]
A = np.c_[np.ones_like(tp), tp]; res = {}
cx = np.linalg.lstsq(A, pm[:, 0], rcond=None)[0]; cy = np.linalg.lstsq(A, pm[:, 1], rcond=None)[0]
zc = pm[:, 2] + 4.905 * tp ** 2; cz = np.linalg.lstsq(A, zc, rcond=None)[0]
LIP = np.array([cx[0], cy[0], cz[0]]); Dh = np.array([cx[1], cy[1]]); v0 = float(np.linalg.norm(Dh)); ec = np.r_[Dh / v0, 0.0]; vz0 = float(cz[1])
pc = np.cross([0, 0, 1.0], ec)
pred = LIP[None] + np.c_[Dh[None] * tp[:, None], vz0 * tp - 4.905 * tp ** 2]
w = (cen - (LIP[None] + np.c_[Dh[None] * tt[:, None], vz0 * tt - 4.905 * tt ** 2])) @ pc
out = {'obj': {'sha256': hashlib.sha256(open(OBJ, 'rb').read()).hexdigest(), 'streamTriangles': [int(S[0]), int(S[-1]) + 1], 'lumps': nL, 'trianglesPerLump': 8},
       'fit': {'lipSiteM': LIP.round(4).tolist(), 'v0': round(v0, 4), 'vz0': round(vz0, 4), 'ec': ec.round(5).tolist(), 'pc': pc.round(5).tolist(),
               'pairMeanResidualM': float(np.abs(pm - pred).max()), 'lateralOffsetM': w.round(3).tolist()},
       'lumps': [{'i': i, 'tri0': int(S[8 * i]), 'tt': round(float(tt[i]), 3), 'centre': cen[i].round(4).tolist(), 'radius': round(rad[i], 3)} for i in range(nL)]}
json.dump(out, open(OUT, 'w'), indent=1); print('FIT_OK', json.dumps(out['fit']))
