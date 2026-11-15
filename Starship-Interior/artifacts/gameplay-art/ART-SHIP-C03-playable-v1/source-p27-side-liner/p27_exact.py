# ART-SHIP-C03 candidate-p27-side-liner (Claude, MAIN527): EXACT geometry checks of SM_C03_StarboardLiner against the installed meshes and the
# delivered P26 forward liner (no sampling). Copied from p26_exact.py.
#   * triangle-triangle test for every pair whose boxes overlap (copied from p24_exact.py): proper crossings, touching within EPS (shared boundary
#     contact), coplanar pairs with their 2D overlap area;
#   * GLOBAL exact point-triangle distance (MAIN522 lesson): triangles are visited in order of their box distance, which is a lower bound, and the
#     search stops only when that bound exceeds the best distance found, so the result is the true minimum over every installed triangle;
#     reported for every liner vertex against the hull (inset) and for the open-edge vertices against all installed meshes (join gaps).
# Usage: python p27_exact.py <work>
import sys, os, json
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK = sys.argv[1]; SHIP = os.path.dirname(HERE); EPS = 1e-3
CT = json.load(open(os.path.join(os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')), 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-side-liner-main527.json'), encoding='utf-8'))
def tris(path, alt=False):
    """fan triangles; alt=True adds the fan from the second corner too (a non-planar quad may be split on either diagonal by the importer)"""
    doc = K.read(path); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    T = []
    for s, e in zip(starts, ends):
        c = corner[s:e + 1]
        for k in range(1, len(c) - 1): T.append(V[[c[0], c[k], c[k + 1]]])
        if alt and len(c) > 3:
            c2 = np.roll(c, -1)
            for k in range(1, len(c2) - 1): T.append(V[[c2[0], c2[k], c2[k + 1]]])
    return np.array(T)
NEW = tris(os.path.join(WORK, 'fbx', 'SM_C03_StarboardLiner.fbx'))
src = {os.path.basename(s['path']): s['path'] for s in CT['sources']}
OLD = {'Closure (P24)': tris(src['SM_C03_CockpitClosure.fbx']), 'ForwardLiner (P26)': tris(src['SM_C03_ForwardLiner.fbx']), 'Interior (P22)': tris(src['SM_C03_Interior.fbx']), 'Hull (P18r1, both quad diagonals)': tris(src['SM_C03_Hull.fbx'], alt=True),
       'Deck (P8)': tris(os.path.join(SHIP, 'candidate-p8-interior-material', 'fbx', 'SM_C03_Deck.fbx')), 'Glass': tris(src['SM_C03_Glass.fbx'])}
def tri_tri(A, B):
    nA = np.cross(A[1] - A[0], A[2] - A[0]); nA /= np.linalg.norm(nA); dB = (B - A[0]) @ nA
    if (dB > EPS).all() or (dB < -EPS).all(): return 'none', 0.0
    nB = np.cross(B[1] - B[0], B[2] - B[0]); nB /= np.linalg.norm(nB); dA = (A - B[0]) @ nB
    if (dA > EPS).all() or (dA < -EPS).all(): return 'none', 0.0
    if (np.abs(dB) <= EPS).all() and (np.abs(dA) <= EPS).all():
        ax = int(np.argmax(np.abs(nA))); kk = [i for i in range(3) if i != ax]; a2, b2 = A[:, kk], B[:, kk]
        def clip(poly, cp):
            out = poly
            for i in range(3):
                p, q = cp[i], cp[(i + 1) % 3]; inn = lambda r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]); sgn = np.sign(inn(cp[(i + 2) % 3])); src_, out = out, []
                for j in range(len(src_)):
                    r, s = src_[j], src_[(j + 1) % len(src_)]; ir, is_ = inn(r) * sgn, inn(s) * sgn
                    if ir >= 0: out.append(r)
                    if (ir >= 0) != (is_ >= 0): t = ir / (ir - is_); out.append(r + t * (s - r))
                if not out: return []
            return out
        P = clip([a2[0], a2[1], a2[2]], b2); area = 0.0
        for i in range(len(P)): area += P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1]
        return ('coplanar', abs(area) / 2) if abs(area) / 2 > 1e-4 else ('touch', 0.0)
    d = np.cross(nA, nB)
    if np.linalg.norm(d) < 1e-12: return 'none', 0.0
    def interval(T, dist):
        ts = []
        for i in range(3):
            p, q = T[i], T[(i + 1) % 3]; dp, dq = dist[i], dist[(i + 1) % 3]
            if abs(dp) <= EPS: ts.append(p @ d)
            if (dp > EPS and dq < -EPS) or (dp < -EPS and dq > EPS): x = p + dp / (dp - dq) * (q - p); ts.append(x @ d)
        return (min(ts), max(ts)) if ts else None
    ia, ib = interval(A, dA), interval(B, dB)
    if ia is None or ib is None: return 'none', 0.0
    ov = min(ia[1], ib[1]) - max(ia[0], ib[0])
    if ov < -EPS: return 'none', 0.0
    proper = (dB > EPS).any() and (dB < -EPS).any() and (dA > EPS).any() and (dA < -EPS).any() and ov > EPS
    return ('cross' if proper else 'touch'), float(ov)
lo, hi = NEW.reshape(-1, 3).min(0) - 1, NEW.reshape(-1, 3).max(0) + 1; REP = {'eps': EPS, 'newTriangles': int(len(NEW)), 'meshes': {}}
for nm, T in OLD.items():
    tl, th = T.min(1), T.max(1); near = np.nonzero(((th >= lo) & (tl <= hi)).all(1))[0]; res = {'cross': [], 'touch': 0, 'cop': []}
    for i, A in enumerate(NEW):
        al, ah = A.min(0) - EPS, A.max(0) + EPS
        for j in near:
            if (T[j].max(0) < al).any() or (T[j].min(0) > ah).any(): continue
            kind, v = tri_tri(A, T[j])
            if kind == 'cross': res['cross'].append([i, int(j), round(v, 4)])
            elif kind == 'touch': res['touch'] += 1
            elif kind == 'coplanar': res['cop'].append([i, int(j), round(v, 5)])
    REP['meshes'][nm] = {'candidates': int(len(near)), 'properCrossings': len(res['cross']), 'crossList': res['cross'][:20], 'touchingPairs': res['touch'], 'coplanarOverlaps': len(res['cop']), 'coplanarList': res['cop'][:20]}
def pt_tri(p, T):
    a, b, c = T; ab, ac, ap = b - a, c - a, p - a; d1, d2 = ab @ ap, ac @ ap
    if d1 <= 0 and d2 <= 0: return np.linalg.norm(p - a)
    bp = p - b; d3, d4 = ab @ bp, ac @ bp
    if d3 >= 0 and d4 <= d3: return np.linalg.norm(p - b)
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0: v = d1 / (d1 - d3); return np.linalg.norm(p - (a + v * ab))
    cp = p - c; d5, d6 = ab @ cp, ac @ cp
    if d6 >= 0 and d5 <= d6: return np.linalg.norm(p - c)
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0: w = d2 / (d2 - d6); return np.linalg.norm(p - (a + w * ac))
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0: w = (d4 - d3) / ((d4 - d3) + (d5 - d6)); return np.linalg.norm(p - (b + w * (c - b)))
    den = 1 / (va + vb + vc); v, w = vb * den, vc * den; return np.linalg.norm(p - (a + ab * v + ac * w))
def nearest(p, T, TL, TH):
    """complete: box distance is a lower bound of the triangle distance; visit in that order, stop when the bound exceeds the best"""
    lb = np.linalg.norm(np.maximum(0, np.maximum(TL - p, p - TH)), axis=1); order = np.argsort(lb); best = (np.inf, -1); visited = 0
    for j in order:
        if lb[j] > best[0]: break
        dd = pt_tri(p, T[j]); visited += 1
        if dd < best[0]: best = (dd, int(j))
    return best[0], best[1], visited
HT = OLD['Hull (P18r1, both quad diagonals)']; HL, HH = HT.min(1), HT.max(1)
VS = np.unique(np.round(NEW.reshape(-1, 3), 6), axis=0)
dh = np.array([nearest(p, HT, HL, HH)[0] for p in VS]); REP['vertexToHullCm'] = {'vertices': int(len(VS)), 'min': round(float(dh.min()), 4), 'median': round(float(np.median(dh)), 4), 'max': round(float(dh.max()), 4)}
E = {}
for t in NEW:
    for i in range(3):
        k = tuple(sorted((tuple(np.round(t[i], 5)), tuple(np.round(t[(i + 1) % 3], 5))))); E[k] = E.get(k, 0) + 1
bverts = sorted({p for k, c in E.items() if c == 1 for p in k}); ALL = np.concatenate(list(OLD.values())); AL, AH = ALL.min(1), ALL.max(1); names = sum(([nm] * len(T) for nm, T in OLD.items()), [])
groups = {'aft end X 933.5 (P24 wall plane)': [], 'forward end X 965 (bound, open)': [], 'bottom edge (on the P24 shelf top)': [], 'top edge (under the sill)': []}
for p in bverts:
    d, j, n = nearest(np.array(p), ALL, AL, AH); row = [round(p[0], 2), round(p[1], 2), round(p[2], 2), round(float(d), 3), names[j]]
    k = 'aft end X 933.5 (P24 wall plane)' if abs(p[0] - 933.5) < 1e-3 else 'forward end X 965 (bound, open)' if abs(p[0] - 965) < 1e-3 else 'bottom edge (on the P24 shelf top)' if p[2] < 140 else 'top edge (under the sill)'
    groups[k].append(row)
REP['openEdgeVertices'] = len(bverts); REP['joinGapCm'] = {k: {'n': len(v), 'min': min(x[3] for x in v) if v else None, 'max': max(x[3] for x in v) if v else None, 'vertices': v} for k, v in groups.items()}
json.dump(REP, open(os.path.join(WORK, 'data', 'exact-check.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('P27_EXACT', json.dumps({nm: {k: v[k] for k in ('candidates', 'properCrossings', 'touchingPairs', 'coplanarOverlaps')} for nm, v in REP['meshes'].items()}), json.dumps(REP['vertexToHullCm']), json.dumps({k: {kk: v[kk] for kk in ('n', 'min', 'max')} for k, v in REP['joinGapCm'].items()}))
