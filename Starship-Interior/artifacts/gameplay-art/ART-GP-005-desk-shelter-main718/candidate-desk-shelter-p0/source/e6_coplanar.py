# Qinghe service desk (Claude): strict coplanar overlap check on a raw FBX with n-gon polygons (fan triangulation, float64, metres -> mm2).
# Triangles whose planes coincide (|n.n'| within 1e-6, offset within 1e-5 m) are clipped against each other in the plane; > 1 mm2 fails.
# Reports the source file and the added part separately. Usage: python e6_coplanar.py <fbx> <out json> [first added polygon index]
import sys, json
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
d = K.read(sys.argv[1]); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; a = lambda nd: np.asarray(K.value(nd.props[0]))
V = a(g.one('Vertices')).reshape(-1, 3); PV = a(g.one('PolygonVertexIndex')); ends = np.flatnonzero(PV < 0); starts = np.concatenate([[0], ends[:-1] + 1])
FIRST = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 9
T, owner = [], []
for p, (s, e) in enumerate(zip(starts, ends)):
    idx = np.r_[PV[s:e], -PV[e] - 1]
    for k in range(1, len(idx) - 1): T.append(V[[idx[0], idx[k], idx[k + 1]]]); owner.append(p)
T = np.array(T); owner = np.array(owner)
n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ln = np.linalg.norm(n, axis=1); ok = ln > 1e-12; n[ok] /= ln[ok][:, None]; off = (n * T[:, 0]).sum(1)
def clip(poly, a_, b_):
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]; sp = (b_[0] - a_[0]) * (p[1] - a_[1]) - (b_[1] - a_[1]) * (p[0] - a_[0]); sq = (b_[0] - a_[0]) * (q[1] - a_[1]) - (b_[1] - a_[1]) * (q[0] - a_[0])
        if sp >= 0: out.append(p)
        if (sp >= 0) != (sq >= 0): t = sp / (sp - sq); out.append(p + t * (q - p))
    return out
area = lambda poly: 0.5 * abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) if len(poly) > 2 else 0.0
res = {'source': [0, 0.0], 'involvingAdded': [0, 0.0]}; worst = []
for i in np.flatnonzero(ok):
    same = np.flatnonzero(ok & (np.abs(np.abs(n @ n[i]) - 1) < 1e-6) & (np.abs(np.sign(n @ n[i]) * off - off[i]) < 1e-5))
    for j in same[same > i]:
        if owner[j] == owner[i]: continue
        u = T[i][1] - T[i][0]; u /= np.linalg.norm(u); w = np.cross(n[i], u)
        Pp = [np.array([(p - T[i][0]) @ u, (p - T[i][0]) @ w]) for p in T[i]]; Q = [np.array([(p - T[i][0]) @ u, (p - T[i][0]) @ w]) for p in T[j]]
        if (Pp[1][0] - Pp[0][0]) * (Pp[2][1] - Pp[0][1]) - (Pp[1][1] - Pp[0][1]) * (Pp[2][0] - Pp[0][0]) < 0: Pp = Pp[::-1]
        poly = Q[:]
        for k in range(3):
            poly = clip(poly, Pp[k], Pp[(k + 1) % 3])
            if not poly: break
        ar = area(poly) * 1e6                     # m2 -> mm2
        if ar > 1.0:
            key = 'involvingAdded' if max(owner[i], owner[j]) >= FIRST else 'source'
            res[key][0] += 1; res[key][1] = max(res[key][1], ar); worst.append((int(owner[i]), int(owner[j]), round(ar, 2), np.round(n[i], 3).tolist(), round(float(off[i]), 4)))
out = dict(file=sys.argv[1], pairsOver1mm2=dict(source=res['source'][0], involvingAdded=res['involvingAdded'][0]), maxMm2=dict(source=round(res['source'][1], 2), involvingAdded=round(res['involvingAdded'][1], 2)), examples=[w for w in worst if max(w[0], w[1]) >= FIRST][:20])
json.dump(out, open(sys.argv[2], 'w'), indent=1); print(json.dumps(out))
