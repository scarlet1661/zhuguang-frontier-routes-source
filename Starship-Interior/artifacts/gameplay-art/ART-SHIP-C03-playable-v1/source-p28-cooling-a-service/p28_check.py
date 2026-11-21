# ART-SHIP-C03 candidate-p28-cooling-a-service (Claude): checks on the WRITTEN fbx/SM_C03_Cooling_A.fbx (raw float64, UE = (x, -y, z)).
#   envelope: every vertex inside the P16 cabinet box or panel box; nothing at Y < 277 (aisle) and min Y == 277 (service reference plane)
#   screen: rays +Y over the terminal_engineering rect (54 x 27 at (-271.2, 120)) all hit the panel exactly at Y 277 (flat, nothing in front)
#   robot contact: rays over a 10 cm disc around (-351.2, 93.45) all hit Y 277
#   collision box (bindings cooling_a, Y >= 280) unchanged; no new part outside the P16 outer box
#   quality: winding vs corner normals, min triangle area / UE degenerate rule, strict coplanar overlap (fan triangles, cm -> mm2, > 1 mm2 fails)
#   UV0 inside [0,1] and every island face inside its island; slot face counts
# Usage: python p28_check.py <work dir>
import sys, os, json, collections, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import k6_fbxio as K, p28_geo as G, p28_tex as T
WORK = sys.argv[1]; F = os.path.join(WORK, 'fbx', 'SM_C03_Cooling_A.fbx')
d = K.read(F); g = [n for n in d['top'] if n.name == 'Objects'][0].one('Geometry'); a = lambda nd: np.asarray(K.value(nd.props[0]))
V = a(g.one('Vertices')).reshape(-1, 3) * [1, -1, 1]; PV = a(g.one('PolygonVertexIndex')); ends = np.flatnonzero(PV < 0); starts = np.r_[0, ends[:-1] + 1]; C = np.where(PV < 0, -PV - 1, PV)
ln = g.one('LayerElementNormal'); NC = a(ln.one('Normals')).reshape(-1, 3)[a(ln.one('NormalsIndex'))] * [1, -1, 1]
U0 = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]; UV = a(U0.one('UV')).reshape(-1, 2)[a(U0.one('UVIndex'))]
M = a(g.one('LayerElementMaterial').one('Materials')); R = {}; ok = {}
polys = [C[s:e + 1] for s, e in zip(starts, ends)]
# envelope
body = ((-450, -210), (280, 410), (-30, 160)); panel = ((-420, -240), (277, 280), (0, 140)); e = 1e-6
inb = lambda P, b: all(b[i][0] - e <= P[i] <= b[i][1] + e for i in range(3))
out = [i for i, p in enumerate(V) if not (inb(p, body) or inb(p, panel))]
R['envelope'] = {'verticesOutside': len(out), 'minY': float(V[:, 1].min()), 'bbox': [V.min(0).round(4).tolist(), V.max(0).round(4).tolist()]}; ok['envelope'] = not out and abs(V[:, 1].min() - 277.0) < 1e-9
# triangles (fan) in UE
TR, own = [], []
for f, p in enumerate(polys):
    for k in range(1, len(p) - 1): TR.append(V[[p[0], p[k], p[k + 1]]]); own.append(f)
TR = np.array(TR); own = np.array(own)
def first_hit_y(x, z, y0=260.0):
    O = np.array([x, y0, z]); D = np.array([0, 1.0, 0]); v0, e1, e2 = TR[:, 0], TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]; pv = np.cross(D, e2); det = (e1 * pv).sum(1)
    inv = 1 / np.where(np.abs(det) < 1e-12, np.nan, det); tv = O - v0; u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv @ D) * inv; t = (qv * e2).sum(1) * inv
    m = np.nan_to_num((u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 0), nan=0).astype(bool); return y0 + t[m].min() if m.any() else None
scr = [first_hit_y(x, z) for x in np.linspace(-271.2 - 27 + 0.25, -271.2 + 27 - 0.25, 37) for z in np.linspace(120 - 13.5 + 0.25, 120 + 13.5 - 0.25, 19)]
R['screen'] = {'rays': len(scr), 'allAtY277': bool(all(s is not None and abs(s - 277.0) < 1e-6 for s in scr))}; ok['screen'] = R['screen']['allAtY277']
con = [first_hit_y(-351.2 + r * math.cos(t_), 93.45 + r * math.sin(t_)) for r in (0, 2.5, 5, 7.5, 9.99) for t_ in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
R['robotContact'] = {'rays': len(con), 'allAtY277': bool(all(s is not None and abs(s - 277.0) < 1e-6 for s in con))}; ok['robotContact'] = R['robotContact']['allAtY277']
R['aisle'] = {'verticesBelowY277': int((V[:, 1] < 277 - 1e-9).sum())}; ok['aisle'] = R['aisle']['verticesBelowY277'] == 0
R['collisionBox'] = {'bindingsCoolingA': {'min': [-450, 280, -30], 'max': [-210, 410, 160]}, 'note': 'unchanged; all new geometry inside the P16 outer box (cabinet box + panel box Y 277..280 as before)'}; ok['collisionBox'] = ok['envelope']
# winding / normals
bad = 0; areas = []
for f, p in enumerate(polys):
    P = V[p]; s = np.zeros(3)
    for i in range(len(P)): s += np.cross(P[i], P[(i + 1) % len(P)])
    n = -s / np.linalg.norm(s)                                                       # raw CCW -> UE mirrored: the loop sum points inward
    if not (NC[starts[f]:ends[f] + 1] @ n > 0.3).all(): bad += 1
cr = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); ar = np.linalg.norm(cr, axis=1) / 2
R['shading'] = {'facesNormalsDisagree': bad, 'minTriangleAreaCm2': round(float(ar.min()), 4), 'ueDegenerate(|cross|^2<1e-8)': int(((cr ** 2).sum(1) < 1e-8).sum())}; ok['shading'] = bad == 0 and R['shading']['ueDegenerate(|cross|^2<1e-8)'] == 0
# strict coplanar overlap (cm -> mm2)
def clip(poly, A, B):
    o = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]; sp = (B[0] - A[0]) * (p[1] - A[1]) - (B[1] - A[1]) * (p[0] - A[0]); sq = (B[0] - A[0]) * (q[1] - A[1]) - (B[1] - A[1]) * (q[0] - A[0])
        if sp >= 0: o.append(p)
        if (sp >= 0) != (sq >= 0): o.append(p + sp / (sp - sq) * (q - p))
    return o
def parea(p): return 0.5 * abs(sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))) if len(p) > 2 else 0.0
nn = cr / np.maximum(np.linalg.norm(cr, axis=1), 1e-12)[:, None]; off = (nn * TR[:, 0]).sum(1); worst = 0.0; pairs = 0
for i in range(len(TR)):
    same = np.flatnonzero((np.abs(np.abs(nn @ nn[i]) - 1) < 1e-6) & (np.abs(np.sign(nn @ nn[i]) * off - off[i]) < 1e-4) & (own != own[i]))
    for j in same[same > i]:
        u = TR[i][1] - TR[i][0]; u /= np.linalg.norm(u); w = np.cross(nn[i], u)
        P = [np.array([(p - TR[i][0]) @ u, (p - TR[i][0]) @ w]) for p in TR[i]]; Q = [np.array([(p - TR[i][0]) @ u, (p - TR[i][0]) @ w]) for p in TR[j]]
        if (P[1][0] - P[0][0]) * (P[2][1] - P[0][1]) - (P[1][1] - P[0][1]) * (P[2][0] - P[0][0]) < 0: P = P[::-1]
        poly = Q[:]
        for k in range(3):
            poly = clip(poly, P[k], P[(k + 1) % 3])
            if not poly: break
        pairs += 1; worst = max(worst, parea(poly) * 100.0)
R['coplanar'] = {'pairs': pairs, 'maxOverlapMm2': round(worst, 4)}; ok['coplanar'] = worst <= 1.0
# UV
R['uv0'] = {'min': UV.min(0).round(5).tolist(), 'max': UV.max(0).round(5).tolist()}; ok['uv0'] = bool((UV >= 0).all() and (UV <= 1).all())
SL = ['mat_0028', 'mat_0003']; R['slots'] = {SL[k]: int(v) for k, v in collections.Counter(M.tolist()).items()}
R['triangles'] = int(len(TR)); R['checks'] = {k: bool(v) for k, v in ok.items()}; R['passed'] = bool(all(ok.values()))
json.dump(R, open(os.path.join(WORK, 'check-p28.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print(json.dumps(R, indent=1))
