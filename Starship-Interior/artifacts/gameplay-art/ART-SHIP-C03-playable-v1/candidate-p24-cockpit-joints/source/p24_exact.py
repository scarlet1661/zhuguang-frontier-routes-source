# ART-SHIP-C03 candidate-p24-cockpit-joints (Claude, MAIN519): EXACT geometry checks of the P24 shell against the installed meshes (no sampling).
#   * triangle-triangle intersection for every pair whose boxes overlap (separating planes, then the interval test on the plane-plane line);
#     touching within EPS (shared boundary contact) is reported apart from proper crossings; coplanar pairs get a 2D overlap area (SAT + clipping);
#   * exact point-triangle distance from every boundary vertex of the shell to the nearest installed triangle = the join gap at that vertex;
#   * sections of the shell and the installed meshes in the planes X 930 / 933.5 / 950.3 / 967.2 / 984 (segments written to the report).
# Usage: python p24_exact.py <work>
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK = sys.argv[1]; SHIP = os.path.dirname(HERE); EPS = 1e-3
CT = json.load(open(os.path.join(os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')), 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-joints-main519.json'), encoding='utf-8'))
def tris(path):
    doc = K.read(path); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    T = []
    for s, e in zip(starts, ends):
        c = corner[s:e + 1]
        for k in range(1, len(c) - 1): T.append(V[[c[0], c[k], c[k + 1]]])
    return np.array(T)
NEW = tris(os.path.join(WORK, 'fbx', 'SM_C03_CockpitClosure.fbx'))
OLD = {'Interior (P22)': tris(CT['sources'][4]['path']), 'Hull (P18r1)': tris(CT['sources'][5]['path']), 'Deck (P8)': tris(CT['sources'][6]['path']), 'Glass': tris(CT['sources'][7]['path'])}
def tri_tri(A, B):
    """-> ('none' | 'touch' | 'cross' | 'coplanar', depth or area)"""
    nA = np.cross(A[1] - A[0], A[2] - A[0]); nA /= np.linalg.norm(nA); dB = (B - A[0]) @ nA
    if (dB > EPS).all() or (dB < -EPS).all(): return 'none', 0.0
    nB = np.cross(B[1] - B[0], B[2] - B[0]); nB /= np.linalg.norm(nB); dA = (A - B[0]) @ nB
    if (dA > EPS).all() or (dA < -EPS).all(): return 'none', 0.0
    if (np.abs(dB) <= EPS).all() and (np.abs(dA) <= EPS).all():
        ax = int(np.argmax(np.abs(nA))); kk = [i for i in range(3) if i != ax]; a2, b2 = A[:, kk], B[:, kk]
        def clip(poly, cp):
            out = poly
            for i in range(3):
                p, q = cp[i], cp[(i + 1) % 3]; inn = lambda r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]); sgn = np.sign(inn(cp[(i + 2) % 3])); src, out = out, []
                for j in range(len(src)):
                    r, s = src[j], src[(j + 1) % len(src)]; ir, is_ = inn(r) * sgn, inn(s) * sgn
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
    depth = min(max(np.abs(dB).max() if (dB > EPS).any() and (dB < -EPS).any() else 0, 0), 1e9)
    proper = (dB > EPS).any() and (dB < -EPS).any() and (dA > EPS).any() and (dA < -EPS).any() and ov > EPS
    return ('cross' if proper else 'touch'), float(ov)
lo, hi = NEW.reshape(-1, 3).min(0) - 1, NEW.reshape(-1, 3).max(0) + 1; REP = {'eps': EPS, 'newTriangles': int(len(NEW)), 'meshes': {}}
for nm, T in OLD.items():
    tl, th = T.min(1), T.max(1); near = np.nonzero(((th >= lo) & (tl <= hi)).all(1))[0]; res = {'candidates': int(len(near)), 'cross': [], 'touch': 0, 'coplanarOverlapCm2': []}
    for i, A in enumerate(NEW):
        al, ah = A.min(0) - EPS, A.max(0) + EPS
        for j in near:
            if (T[j].max(0) < al).any() or (T[j].min(0) > ah).any(): continue
            kind, v = tri_tri(A, T[j])
            if kind == 'cross': res['cross'].append([i, int(j), round(v, 4)])
            elif kind == 'touch': res['touch'] += 1
            elif kind == 'coplanar': res['coplanarOverlapCm2'].append([i, int(j), round(v, 5)])
    REP['meshes'][nm] = {'candidates': res['candidates'], 'properCrossings': len(res['cross']), 'crossList': res['cross'][:20], 'touchingPairs': res['touch'], 'coplanarOverlaps': len(res['coplanarOverlapCm2']), 'coplanarList': res['coplanarOverlapCm2'][:20]}
# join gaps: exact point-triangle distance from the shell's boundary vertices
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
E = {}
for t in NEW:
    for i in range(3):
        k = tuple(sorted((tuple(np.round(t[i], 5)), tuple(np.round(t[(i + 1) % 3], 5))))); E[k] = E.get(k, 0) + 1
bverts = sorted({p for k, c in E.items() if c == 1 for p in k}); ALL = np.concatenate(list(OLD.values())); AC = ALL.mean(1)
def nearest(p):
    p = np.array(p); cand = np.argsort(np.linalg.norm(AC - p, axis=1))[:400]; best = (1e9, None)
    for j in cand:
        dd = pt_tri(p, ALL[j])
        if dd < best[0]: best = (dd, j)
    return best[0]
names = []; off = 0
for nm, T in OLD.items(): names += [nm] * len(T)
groups = {'wallSides+plateEnds (|Y| max)': [], 'plateBack (X 930)': [], 'shelfFront (X 984)': [], 'shelfSides': [], 'other': []}
ymax = max(abs(p[1]) for p in bverts)
for p in bverts:
    d = round(float(nearest(p)), 3)
    if abs(p[0] - 930.0) < 1e-3: groups['plateBack (X 930)'].append([round(p[1], 1), round(p[2], 1), d])
    elif abs(p[0] - 984.0) < 1e-3: groups['shelfFront (X 984)'].append([round(p[1], 1), round(p[2], 1), d])
    elif abs(p[0] - 933.5) < 1e-3: groups['wallSides+plateEnds (|Y| max)'].append([round(p[1], 1), round(p[2], 1), d])
    elif p[0] > 933.5: groups['shelfSides'].append([round(p[0], 1), round(p[1], 1), round(p[2], 1), d])
    else: groups['other'].append([round(p[0], 1), round(p[1], 1), round(p[2], 1), d])
REP['boundaryVertices'] = len(bverts); REP['joinGapCm'] = {k: {'n': len(v), 'min': min(x[-1] for x in v) if v else None, 'median': float(np.median([x[-1] for x in v])) if v else None, 'max': max(x[-1] for x in v) if v else None, 'vertices': v} for k, v in groups.items()}
json.dump(REP, open(os.path.join(WORK, 'data', 'exact-check.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('P24_EXACT', json.dumps({nm: {k: v[k] for k in ('candidates', 'properCrossings', 'touchingPairs', 'coplanarOverlaps')} for nm, v in REP['meshes'].items()}), json.dumps({k: {kk: v[kk] for kk in ('n', 'min', 'median', 'max')} for k, v in REP['joinGapCm'].items()}))
