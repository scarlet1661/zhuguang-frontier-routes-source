# ART-K01-01 candidate-large-panels-p2 (Claude, MAIN577 stage 2 large panels, contract ART-K01-01-large-panels-main577.json, the one approved version):
# two coherent recessed panel zones with broad 45-degree returns in the 191 listed upper starboard fore-hull triangles of part_02484, re-cut inside the domain.
#   frame : 2D panel coordinates (U, V) = ship cm projected on the domain's mean-normal plane (U ~ ship x, V ~ up the panel); projection is affine per triangle.
#   zones : convex quads O (outer outline, depth 0) with inner quads I = O inset by the return width w (depth D); between them four trapezoid returns whose
#           depth ramps linearly 0 -> D (bisector diagonals at the corners). A: above the K-01 text / ochre band, D 12 cm, w 12 cm; B: bow wedge, D 8, w 8.
#           Every O edge keeps >= 5 cm from the K-01 / ochre triangles (untouched) and >= 6 cm from the locked perimeter, so the perimeter, silhouette and every
#           shared vertex with the rest of the part stay exactly in place.
#   re-cut: each domain triangle touching an O is split ONLY inside itself: clipped against the field and the four returns (Sutherland-Hodgman) and the rest
#           (triangle minus O, Weiler-Atherton walk + ear clipping). Points are symbolic - original vertex, (original edge x zone line) computed canonically on
#           the sorted edge, or a zone corner - so both triangles of a shared edge get bit-identical cut points (no T-junction, no crack).
#   values: every new point is a barycentric point of its own source triangle: position on the source plane, both UV layers (exact source UV, same island),
#           smooth normal / tangents; then moved INWARD by depth along the welded smooth vertex normal (canonical on shared edges). Field and depth-0 pieces keep
#           the interpolated source shading normal; returns get their flat face normal (crisp light / dark returns).
# Checks (any failure aborts): outside + untouched domain triangles corner-identical, open edges = source, no non-manifold edge, inward only, depth <= 12,
# no flipped piece, budget, changed-face map, exact distances to every manifest part within 40 cm (no new contact / no part sitting on a recessed area), to the
# non-adjacent rest of part_02484, and coplanar overlap of the recessed faces.
# Usage: python l2_build.py <out dir>
import sys, os, json, hashlib, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K; import k1_fbx
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-large-panels-main577.json'); CT = jl(CONP); MAIN = CT['main']
for s in CT['sources']: assert sha(s['path']) == s['sha256'], s['path']
SRCP = MAIN['mesh']['path']; assert sha(SRCP) == MAIN['mesh']['sha256']
MAN = jl(os.path.join(LAB, 'SourceData', 'import-manifest.json')); PART = [p for p in MAN['parts'] if p['id'] == 'part_02484'][0]; ORG = np.array(PART['origin'], float)
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-backup-p0')); import b4_gaps as G
sys.path.insert(0, os.path.join(LAB, 'Tools', 'Surface577')); import mesh_distance as MD
MESHD = lambda a, b: MD.mesh_dist(a, b, G.tri_dist)
SC = np.array([100.0, -100.0, 100.0]); ship = lambda raw: raw * SC + ORG; toraw = lambda s: (s - ORG) / SC; DIRF = np.array([1.0, -1.0, 1.0])
# ------------------------------------------------------------------ read the source per corner
DOC = K.read(SRCP); g0 = [x for x in [n for n in DOC['top'] if n.name == 'Objects'][0].kids if x.name == 'Geometry'][0]; arr = lambda nd: K.value(nd.props[0])
VR = arr(g0.one('Vertices')).reshape(-1, 3); PVI = arr(g0.one('PolygonVertexIndex')); assert np.all(PVI[2::3] < 0); CI = PVI.copy(); CI[2::3] = -CI[2::3] - 1; NF = len(CI) // 3
ln0 = g0.one('LayerElementNormal'); NRM = arr(ln0.one('Normals')).reshape(-1, 3)[arr(ln0.one('NormalsIndex'))]
UVL = g0.find('LayerElementUV'); UVN = [K.value(u.one('Name').props[0]) for u in UVL]; UVC = [arr(u.one('UV')).reshape(-1, 2)[arr(u.one('UVIndex'))] for u in UVL]
TGL = g0.find('LayerElementTangent'); BNL = g0.find('LayerElementBinormal'); TAN = [arr(t.one('Tangents')).reshape(-1, 3) for t in TGL]; BIN = [arr(b.one('Binormals')).reshape(-1, 3) for b in BNL]
MAT = arr(g0.one('LayerElementMaterial').one('Materials')).astype(int); assert len(MAT) == NF and all(len(t) == len(CI) for t in TAN + BIN + UVC)
DOM = np.array(sorted(MAIN['sourceTriangles'])); DS = set(DOM.tolist()); assert np.all(MAT[DOM] == 4) and len(DOM) == 191
WK = {}; WV = np.array([WK.setdefault(tuple(np.round(p, 7)), len(WK)) for p in VR]); CW = WV[CI].reshape(-1, 3); PW = np.zeros((len(WK), 3))
for i, k in enumerate(WV): PW[k] = ship(VR[i])
def edges_of(tris):
    E = {}
    for f, t in enumerate(tris):
        for j in range(3): a, b = t[j], t[(j + 1) % 3]; E.setdefault((min(a, b), max(a, b)), []).append(f)
    return E
E0 = edges_of(CW); open0 = sum(1 for v in E0.values() if len(v) == 1)
LOCK = {v for f in range(NF) if f not in DS for v in CW[f]}
NV = {}
for f in DOM:
    for j in range(3): NV.setdefault(CW[f, j], np.zeros(3)); NV[CW[f, j]] += NRM[3 * f + j] * DIRF
NV = {k: v / np.linalg.norm(v) for k, v in NV.items()}
HIT = [3092, 3100, 3101, 3102, 3104, 3110, 3111, 3112, 3114, 3120, 3121, 3122, 3124, 3130, 3131, 3132, 3134, 3140, 3141, 3142, 3144]   # MAIN550 K-01 text + ochre band (UV over the MAIN547 changed mask)
# ------------------------------------------------------------------ 2D panel frame
n0 = np.mean([NV[v] for v in NV], 0); n0 /= np.linalg.norm(n0); ua = np.array([1.0, 0, 0]); ua -= n0 * (ua @ n0); ua /= np.linalg.norm(ua); va = np.cross(ua, n0)
if va[2] < 0: va = -va
Q2 = {k: np.array([PW[k] @ ua, PW[k] @ va]) for k in NV}
ZONES = {'A': {'O': [(172.0, 24.0), (386.0, 24.0), (386.0, 84.0), (172.0, 84.0)], 'D': 12.0, 'w': 12.0, 'what': 'upper band above the K-01 text / ochre band, into the rounded top'},
         'B': {'O': [(402.0, 46.0), (500.0, 57.0), (500.0, 76.0), (402.0, 84.0)], 'D': 8.0, 'w': 8.0, 'what': 'bow wedge'}}
def inset(O, w):
    O = [np.array(p, float) for p in O]; n = len(O); L = []
    for k in range(n):
        a, b = O[k], O[(k + 1) % n]; e = (b - a) / np.linalg.norm(b - a); nin = np.array([-e[1], e[0]]); L.append((a + nin * w, e))
    I = []
    for k in range(n):
        (p1, d1), (p2, d2) = L[k - 1], L[k]; A2 = np.array([d1, -d2]).T; t = np.linalg.solve(A2, p2 - p1); I.append(p1 + d1 * t[0])
    return I
LINES = {}                                                                          # line id -> (point, direction) in 2D
for z, Z in ZONES.items():
    O = [np.array(p, float) for p in Z['O']]; I = inset(O, Z['w']); Z['Oc'] = O; Z['Ic'] = I
    assert sum(O[k - 1][0] * O[k][1] - O[k][0] * O[k - 1][1] for k in range(4)) > 0
    for k in range(4):
        LINES[(z, 'O', k)] = (O[k], O[(k + 1) % 4] - O[k]); LINES[(z, 'I', k)] = (I[k], I[(k + 1) % 4] - I[k]); LINES[(z, 'D', k)] = (O[k], I[k] - O[k])
    Z['corner'] = {}
    for k in range(4):
        for pair in ((('O', k - 1 if k else 3), ('O', k)), (('O', k - 1 if k else 3), ('D', k)), (('O', k), ('D', k))): Z['corner'][frozenset([(z,) + pair[0], (z,) + pair[1]])] = (z, 'Oc', k)
        for pair in ((('I', k - 1 if k else 3), ('I', k)), (('I', k - 1 if k else 3), ('D', k)), (('I', k), ('D', k))): Z['corner'][frozenset([(z,) + pair[0], (z,) + pair[1]])] = (z, 'Ic', k)
    Z['regions'] = [('field', [((z, 'I', k), 1) for k in range(4)])] + [('ret%d' % k, [((z, 'O', k), 1), ((z, 'D', (k + 1) % 4), 1), ((z, 'I', k), -1), ((z, 'D', k), -1)]) for k in range(4)]   # (line, keep sign)
def side_of(L, p):                                                                   # > 0 = left of the directed line (inside for CCW polygons)
    a, d = LINES[L]; return d[0] * (p[1] - a[1]) - d[1] * (p[0] - a[0])
def depth2(p):
    for z, Z in ZONES.items():
        dmin = min(side_of((z, 'O', k), p) / np.linalg.norm(LINES[(z, 'O', k)][1]) for k in range(4))
        if dmin > 0: return Z['D'] * min(1.0, dmin / Z['w'])
    return 0.0
# ------------------------------------------------------------------ symbolic points
XY = {}                                                                              # key -> 2D
def kV(a): k = ('V', int(a)); XY.setdefault(k, Q2[a]); return k
def kE(a, b, L):                                                                     # original edge (a, b) x zone line L, canonical on the sorted edge
    a, b = min(a, b), max(a, b); k = ('E', int(a), int(b), L)
    if k not in XY:
        pa, pb = Q2[a], Q2[b]; sa, sb = side_of(L, pa), side_of(L, pb); t = sa / (sa - sb); assert 1e-9 < t < 1 - 1e-9, ('cut too close to a vertex', k, t); XY[k] = pa + t * (pb - pa); EPAR[k] = t
    return k
EPAR = {}
def kC(z, which, k): key = ('C', z, which, k); XY.setdefault(key, ZONES[z][which][k]); return key
def kX(L1, L2):                                                                      # zone line x zone line: a known corner, else a transient point
    for z, Z in ZONES.items():
        c = Z['corner'].get(frozenset([L1, L2]))
        if c: return kC(*c)
    key = ('X',) + tuple(sorted([L1, L2], key=str))
    if key not in XY:
        (p1, d1), (p2, d2) = LINES[L1], LINES[L2]; t = np.linalg.solve(np.array([d1, -d2]).T, p2 - p1); XY[key] = p1 + d1 * t[0]
    return key
def cross_key(sup, L):                                                               # crossing of a working edge (support sup) with line L
    return kE(sup[1], sup[2], L) if sup[0] == 'orig' else kX(sup[1], L)
def clip_poly(poly, L, sg):                                                          # poly: [(key, support of the edge key -> next)], keep sg * side_of(L) >= 0
    out = []; n = len(poly)
    for i in range(n):
        (pk, ps), (qk, qs) = poly[i], poly[(i + 1) % n]; ip, iq = sg * side_of(L, XY[pk]) >= 0, sg * side_of(L, XY[qk]) >= 0
        if ip: out.append((pk, ps))
        if ip and not iq: out.append((cross_key(ps, L), ('line', L)))                       # leaving: the edge from the crossing runs along L
        elif iq and not ip: out.append((cross_key(ps, L), ps))                            # entering: the crossing continues along the old support
    ded = []
    for k, s in out:
        if ded and ded[-1][0] == k: ded[-1] = (k, s); continue
        ded.append((k, s))
    if len(ded) > 1 and ded[0][0] == ded[-1][0]: ded.pop()
    return ded
def clip_region(tri_poly, lines):
    P = tri_poly
    for L, sg in lines:
        if not P: break
        P = clip_poly(P, L, sg)
    return P
# ------------------------------------------------------------------ triangle minus convex O (Weiler-Atherton walk)
def minus_O(f, a3, z):                                                              # a3: the source triangle's welded vertices in CCW (U, V) order
    Oc = ZONES[z]['Oc']; T = [(kV(a3[i]), ('orig', a3[i], a3[(i + 1) % 3])) for i in range(3)]
    tl = []                                                                          # T boundary with crossings
    cross = []
    for i in range(3):
        pk, ps = T[i]; qk = T[(i + 1) % 3][0]; P0, P1 = XY[pk], XY[qk]; tl.append(('v', pk)); hits = []
        for k in range(4):
            L = (z, 'O', k); s0, s1 = side_of(L, P0), side_of(L, P1)
            if (s0 > 0) == (s1 > 0): continue
            ck = kE(ps[1], ps[2], L); X = XY[ck]; a, d = LINES[L]; u = (X - a) @ d / (d @ d)
            if not (1e-9 < u < 1 - 1e-9): continue
            t = np.linalg.norm(X - P0) / np.linalg.norm(P1 - P0); hits.append((t, ck, 'in' if s0 < 0 else 'out', k, u))
        for h in sorted(hits): tl.append(('x', h[1], h[2])); cross.append((h[3], h[4], h[1]))
    if not cross:
        inside = all(side_of((z, 'O', k), (XY[T[0][0]] + XY[T[1][0]] + XY[T[2][0]]) / 3) > 0 for k in range(4))
        ocin = [all(side_of_tri(f, c)) for c in Oc]
        assert not any(ocin), ('zone fully inside one triangle', f)
        return [] if inside else [[T[0][0], T[1][0], T[2][0]]]
    ol = []                                                                          # O boundary with crossings, CCW
    for k in range(4):
        ol.append(('c', kC(z, 'Oc', k)))
        for u, ck in sorted([(c[1], c[2]) for c in cross if c[0] == k]): ol.append(('x', ck))
    polys, used = [], set()
    tix = {e[1]: i for i, e in enumerate(tl) if e[0] == 'x'}; oix = {e[1]: i for i, e in enumerate(ol) if e[0] == 'x'}
    for i0, e in enumerate(tl):
        if e[0] != 'x' or e[2] != 'out' or e[1] in used: continue
        start = e[1]; poly = [start]; used.add(start); i = i0
        for _ in range(100):
            i = (i + 1) % len(tl); e2 = tl[i]
            if e2[0] == 'v': poly.append(e2[1]); continue
            assert e2[2] == 'in', ('crossings do not alternate', f)
            poly.append(e2[1]); used.add(e2[1]); j = oix[e2[1]]
            while True:                                                             # follow O clockwise (the outside of O stays on the left)
                j = (j - 1) % len(ol); o = ol[j]
                if o[0] == 'c': poly.append(o[1]); continue
                break
            if o[1] == start: break
            assert o[1] in tix, ('O crossing not on T', f); poly.append(o[1]); used.add(o[1]); i = tix[o[1]]
        polys.append(poly)
    assert all(e[1] in used for e in tl if e[0] == 'x'), ('unvisited crossing', f)
    return polys
def side_of_tri(f, p):
    A = [Q2[v] for v in CW[f]]; res = []
    sgn = np.sign((A[1][0] - A[0][0]) * (A[2][1] - A[0][1]) - (A[1][1] - A[0][1]) * (A[2][0] - A[0][0]))
    for i in range(3):
        a, b = A[i], A[(i + 1) % 3]; res.append(sgn * ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) > 0)
    return res
def area2(pts): return 0.5 * sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts)))
def earclip(keys):
    idx = list(range(len(keys))); P = [XY[k] for k in keys]; tris = []
    if area2(P) < 0: idx = idx[::-1]
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1; done = False
        for ii in range(len(idx)):
            i0, i1, i2 = idx[ii - 1], idx[ii], idx[(ii + 1) % len(idx)]; a, b, c = P[i0], P[i1], P[i2]
            cr = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if cr <= 1e-9: continue
            ok = True
            for j in idx:
                if j in (i0, i1, i2): continue
                p = P[j]; d1 = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]); d2 = (c[0] - b[0]) * (p[1] - b[1]) - (c[1] - b[1]) * (p[0] - b[0]); d3 = (a[0] - c[0]) * (p[1] - c[1]) - (a[1] - c[1]) * (p[0] - c[0])
                if d1 >= -1e-9 and d2 >= -1e-9 and d3 >= -1e-9: ok = False; break
            if ok: tris.append((keys[i0], keys[i1], keys[i2])); idx.pop(ii); done = True; break
        assert done, ('ear clipping stalled', keys)
    tris.append(tuple(keys[i] for i in idx)); return tris
def fan(keys):
    best = None
    for s in range(len(keys)):
        ks = keys[s:] + keys[:s]; tr = [(ks[0], ks[i], ks[i + 1]) for i in range(1, len(ks) - 1)]; m = min(abs(area2([XY[k] for k in t])) for t in tr)
        if best is None or m > best[0]: best = (m, tr)
    return best[1]
# ------------------------------------------------------------------ split every domain triangle that meets a zone
def tri_box_hits(f, z):
    A = np.array([Q2[v] for v in CW[f]]); O = np.array(ZONES[z]['Oc']); return A[:, 0].min() < O[:, 0].max() and A[:, 0].max() > O[:, 0].min() and A[:, 1].min() < O[:, 1].max() and A[:, 1].max() > O[:, 1].min()
SPLIT = {}                                                                           # f -> list of (triangle keys, tag, zone)
for f in DOM:
    zs = [z for z in ZONES if tri_box_hits(f, z)]
    if not zs: continue
    assert len(zs) == 1, (f, zs); z = zs[0]; assert f not in HIT, ('zone reaches the K-01 / ochre triangles', f)
    a3 = list(CW[f]); A2 = [Q2[v] for v in a3]
    if area2(A2) < 0: a3 = [a3[0], a3[2], a3[1]]
    T = [(kV(a3[i]), ('orig', a3[i], a3[(i + 1) % 3])) for i in range(3)]; pieces = []
    for tag, lines in ZONES[z]['regions']:
        Pp = clip_region(T, lines)
        if len(Pp) >= 3 and abs(area2([XY[k] for k, _ in Pp])) > 1e-6: pieces += [(t, tag) for t in fan([k for k, _ in Pp])]
    for poly in minus_O(f, a3, z):
        if len(poly) >= 3 and abs(area2([XY[k] for k in poly])) > 1e-6: pieces += [(t, 'flat0') for t in earclip(poly)]
    a_src = abs(area2(A2)); a_sum = sum(abs(area2([XY[k] for k in t])) for t, _ in pieces); assert abs(a_src - a_sum) < 1e-4 * max(a_src, 1), ('area', f, a_src, a_sum)
    if all(tag == 'flat0' for _, tag in pieces) and len(pieces) == 1: continue
    SPLIT[int(f)] = [(t, tag, z) for t, tag in pieces]
for k in XY: assert k[0] != 'X' or not any(k in t for f in SPLIT for t, _, _ in SPLIT[f]), ('transient point left in output', k)
ZN = {}
for z in ZONES:                                                                      # zone inward direction = mean smooth normal of the split triangles' vertices
    vs = {v for f in SPLIT if SPLIT[f][0][2] == z for v in CW[f]}; n = np.mean([NV[v] for v in vs], 0); ZN[z] = n / np.linalg.norm(n)
    ZONES[z]['minCosToLocalNormal'] = round(float(min(ZN[z] @ NV[v] for v in vs)), 4)
# ------------------------------------------------------------------ per-point values
def bary(f, p):
    A = [Q2[v] for v in CW[f]]; M = np.array([[A[1][0] - A[0][0], A[2][0] - A[0][0]], [A[1][1] - A[0][1], A[2][1] - A[0][1]]]); s, t = np.linalg.solve(M, p - A[0]); return np.array([1 - s - t, s, t])
def corner_of(f, v): return 3 * f + list(CW[f]).index(v)
def surf(f, key):                                                                    # (surface ship point, displacement normal) - canonical on shared edges
    if key[0] == 'V': return PW[key[1]], NV[key[1]]
    if key[0] == 'E':
        a, b = key[1], key[2]; t = EPAR[key]; n = NV[a] * (1 - t) + NV[b] * t; return PW[a] + t * (PW[b] - PW[a]), n / np.linalg.norm(n)
    w = bary(f, XY[key]); vs = CW[f]; n = sum(w[i] * NV[vs[i]] for i in range(3)); return sum(w[i] * PW[vs[i]] for i in range(3)), n / np.linalg.norm(n)
def attrs(f, key):                                                                   # per-corner UVs / normal / tangents of source triangle f at this point
    if key[0] == 'V': c = corner_of(f, key[1]); return [U[c] for U in UVC], NRM[c], [T[c] for T in TAN], [B[c] for B in BIN], c
    w = bary(f, XY[key]); cs = [3 * f + i for i in range(3)]; comb = lambda A: sum(w[i] * A[cs[i]] for i in range(3))
    return [comb(U) for U in UVC], comb(NRM), [comb(T) for T in TAN], [comb(B) for B in BIN], None
def tangent(Pr, U, n):
    e1, e2 = Pr[1] - Pr[0], Pr[2] - Pr[0]; d1, d2 = U[1] - U[0], U[2] - U[0]; r = d1[0] * d2[1] - d2[0] * d1[1]; r = r if abs(r) > 1e-20 else 1e-20
    T = (e1 * d2[1] - e2 * d1[1]) / r; Bv = (e2 * d1[0] - e1 * d2[0]) / r; T = T - n * (T @ n); T /= max(np.linalg.norm(T), 1e-20); s = 1.0 if np.cross(n, T) @ Bv >= 0 else -1.0
    return T, np.cross(n, T) * s
def ortho(n, T, B):
    n = n / np.linalg.norm(n); T = T - n * (T @ n); T /= max(np.linalg.norm(T), 1e-20); B = B - n * (B @ n) - T * (B @ T); B /= max(np.linalg.norm(B), 1e-20); return T, B
# ------------------------------------------------------------------ assemble
corner, tri_mat, tri_src, tri_tag = [], [], [], []
def add_src(c): corner.append({'raw': VR[CI[c]], 'n': NRM[c], 'uv': [U[c] for U in UVC], 'tan': [T[c] for T in TAN], 'bin': [B[c] for B in BIN]})
maxd, inward, flipped = 0.0, True, 0; CHANGE = {}; DEPTHS = {}; FLIPS = []
for f in range(NF):
    if f not in SPLIT:
        for j in range(3): add_src(3 * f + j)
        tri_mat.append(int(MAT[f])); tri_src.append(f); tri_tag.append('source'); continue
    CHANGE[f] = []
    for keys, tag, z in SPLIT[f]:
        S3, Pd, dd = [], [], []
        for k in keys:                                                              # one inward direction per zone (a pure translation of the field: no sliver can flip)
            s, n = surf(f, k); d = depth2(XY[k]); S3.append(s); Pd.append(s - ZN[z] * d); dd.append(d); dl = float(-(Pd[-1] - s) @ n); maxd = max(maxd, dl); inward &= bool(dl >= -1e-9)
        Pd = np.array(Pd); S3 = np.array(S3); fn = np.cross(Pd[1] - Pd[0], Pd[2] - Pd[0]); fs = np.cross(S3[1] - S3[0], S3[2] - S3[0]); fs_n = fs / np.linalg.norm(fs)
        if np.linalg.norm(fn) < 1e-6: continue
        fn_n = fn / np.linalg.norm(fn)
        if fn_n @ fs_n < (0.3 if tag.startswith('ret') else 0.8): flipped += 1; FLIPS.append((f, tag, z, round(float(fn_n @ fs_n), 3), [round(x, 2) for x in dd], round(float(np.linalg.norm(fs)) / 2, 2), [XY[k].round(1).tolist() for k in keys]))
        A = [attrs(f, k) for k in keys]; Rr = np.array([toraw(p) for p in Pd])
        if tag.startswith('ret'):
            nn = fn_n if fn_n @ fs_n > 0 else -fn_n; nr = nn * DIRF; ns = [nr, nr, nr]
        else: ns = [a[1] / np.linalg.norm(a[1]) for a in A]
        order = [0, 1, 2]
        if np.cross(Rr[1] - Rr[0], Rr[2] - Rr[0]) @ sum(ns) < 0: order = [0, 2, 1]                     # raw winding agrees with the raw normal
        uvs = [np.array([A[i][0][l] for i in order]) for l in range(len(UVC))]; Ro = Rr[order]
        if tag.startswith('ret'): tb = [tangent(Ro, uvs[l], ns[0]) for l in range(len(UVC))]
        for jj, i in enumerate(order):
            if A[i][4] is not None and dd[i] == 0.0 and not tag.startswith('ret'):
                corner.append({'raw': VR[CI[A[i][4]]], 'n': NRM[A[i][4]], 'uv': [U[A[i][4]] for U in UVC], 'tan': [T[A[i][4]] for T in TAN], 'bin': [B[A[i][4]] for B in BIN]})      # original corner, bit-exact
                continue
            if tag.startswith('ret'): t_, b_ = [x[0] for x in tb], [x[1] for x in tb]
            else: tb2 = [ortho(ns[i], A[i][2][l], A[i][3][l]) for l in range(len(TAN))]; t_, b_ = [x[0] for x in tb2], [x[1] for x in tb2]
            corner.append({'raw': VR[CI[A[i][4]]] if (A[i][4] is not None and dd[i] == 0.0) else Rr[i], 'n': ns[i], 'uv': [A[i][0][l] for l in range(len(UVC))], 'tan': t_, 'bin': b_})
        tri_mat.append(4); tri_src.append(f); tri_tag.append(tag + ':' + z); CHANGE[f].append(tag + ':' + z)
        for i in range(3): DEPTHS[keys[i]] = dd[i]
NT = len(tri_mat); add = NT - NF; R = MAIN['resources']; assert add <= R['addedTrianglesMax'] and flipped == 0 and inward and maxd <= MAIN['maximumInwardDepthCm'] + 1e-9, (add, flipped, inward, maxd)
# ------------------------------------------------------------------ write (source file as template)
def uniq(rows, dec):
    tab, ix = {}, []
    for r_ in np.asarray(rows).round(dec): k = tuple(float(x) for x in r_); ix.append(tab.setdefault(k, len(tab)))
    return np.array(list(tab.keys()), float), np.array(ix, np.int32)
put = lambda nd, t, a_: nd.props.__setitem__(0, K.array(t, np.asarray(a_).reshape(-1)))
RAWC = np.array([c['raw'] for c in corner]); vt = {}; vix = []
for r_ in RAWC: vix.append(vt.setdefault(tuple(r_.tolist()), len(vt)))
Vt = np.array(list(vt.keys()), float); vix = np.array(vix, np.int32); pvi = vix.copy(); pvi[2::3] = -pvi[2::3] - 1
new = {'version': DOC['version'], 'top': [K.clone(nd) for nd in DOC['top']], 'footId': DOC['footId']}; g2 = [x for x in [n for n in new['top'] if n.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
put(g2.one('Vertices'), 'd', Vt); put(g2.one('PolygonVertexIndex'), 'i', pvi)
Nt, ni = uniq(np.array([c['n'] for c in corner]), 12); l2 = g2.one('LayerElementNormal'); put(l2.one('Normals'), 'd', Nt); put(l2.one('NormalsIndex'), 'i', ni)
for k, u in enumerate(g2.find('LayerElementUV')): Ut, ui = uniq(np.array([c['uv'][k] for c in corner]), 12); put(u.one('UV'), 'd', Ut); put(u.one('UVIndex'), 'i', ui)
for k, t in enumerate(g2.find('LayerElementTangent')): put(t.one('Tangents'), 'd', np.array([c['tan'][k] for c in corner]))
for k, b in enumerate(g2.find('LayerElementBinormal')): put(b.one('Binormals'), 'd', np.array([c['bin'][k] for c in corner]))
put(g2.one('LayerElementMaterial').one('Materials'), 'i', np.array(tri_mat, np.int32))
data = K.write_bytes(new); FBXO = os.path.join(OUT, 'fbx', 'part_02484.fbx'); open(FBXO, 'wb').write(data)
# ------------------------------------------------------------------ checks on the re-read file
Rd = K.read(FBXO); g3 = [x for x in [n for n in Rd['top'] if n.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
V3 = arr(g3.one('Vertices')).reshape(-1, 3); P3 = arr(g3.one('PolygonVertexIndex')); C3i = P3.copy(); C3i[2::3] = -C3i[2::3] - 1; l3 = g3.one('LayerElementNormal'); N3 = arr(l3.one('Normals')).reshape(-1, 3)[arr(l3.one('NormalsIndex'))]
U3 = [arr(u.one('UV')).reshape(-1, 2)[arr(u.one('UVIndex'))] for u in g3.find('LayerElementUV')]; T3 = [arr(t.one('Tangents')).reshape(-1, 3) for t in g3.find('LayerElementTangent')]; B3 = [arr(b.one('Binormals')).reshape(-1, 3) for b in g3.find('LayerElementBinormal')]
M3 = arr(g3.one('LayerElementMaterial').one('Materials'))
keep = [i for i, s in enumerate(tri_tag) if s == 'source']; kc = np.array([3 * i + j for i in keep for j in range(3)]); sc = np.array([3 * tri_src[i] + j for i in keep for j in range(3)])
ident = {'trianglesKept': len(keep), 'positions': bool(np.array_equal(V3[C3i[kc]], VR[CI[sc]])), 'normals': bool(np.allclose(N3[kc], NRM[sc], atol=1e-12)), 'uv': [bool(np.allclose(U3[l][kc], UVC[l][sc], atol=1e-12)) for l in range(len(UVC))],
         'tangents': [bool(np.array_equal(T3[l][kc], TAN[l][sc])) for l in range(len(TAN))], 'binormals': [bool(np.array_equal(B3[l][kc], BIN[l][sc])) for l in range(len(BIN))], 'slots': bool(np.array_equal(M3[keep], MAT[[tri_src[i] for i in keep]])),
         'orderAndWinding': bool(np.array_equal(C3i[kc], np.array([vix[i] for i in kc])))}
outside_kept = all(f in [tri_src[i] for i in keep] for f in range(NF) if f not in DS); ident['allOutsideTrianglesKept'] = outside_kept
assert all(v for k, v in ident.items() if isinstance(v, bool)) and all(ident['uv']) and all(ident['tangents']) and all(ident['binormals']), ident
WK3 = {}; W3 = np.array([WK3.setdefault(tuple(np.round(p, 7)), len(WK3)) for p in V3]); E3 = edges_of(W3[C3i].reshape(-1, 3)); open3 = sum(1 for v in E3.values() if len(v) == 1); nonman3 = sum(1 for v in E3.values() if len(v) > 2)
assert open3 == open0 and nonman3 == 0, (open0, open3, nonman3)
TS = ship(V3[C3i].reshape(-1, 3, 3)); TS0 = ship(VR[CI].reshape(-1, 3, 3)); chg = sorted(SPLIT); newi = [i for i, s in enumerate(tri_tag) if s != 'source']; NEWT = TS[newi]; OLDT = TS0[chg]
RECESS = np.array([i for i in newi if not tri_tag[i].startswith('flat0')]); RT = TS[RECESS]
lo, hi = TS0[DOM].reshape(-1, 3).min(0) - 40, TS0[DOM].reshape(-1, 3).max(0) + 40
nb = [p for p in MAN['parts'] if p['id'] != 'part_02484' and np.all(np.array(p['boundsMin']) <= hi) and np.all(np.array(p['boundsMax']) >= lo)]
byb = {}
for p in nb: byb.setdefault(p['fbx'], []).append(p)
NB, NBSHA = {}, {}
for fb, ps in byb.items():
    fp = os.path.join(LAB, 'SourceData', 'FBX', fb); mm = k1_fbx.batch_models(fp, {p['id'] for p in ps}); hsh = sha(fp)
    for p in ps:
        m = mm.get(p['id']); assert m is not None, p['id']
        Tn = m['V'][m['corners'][k1_fbx.triangles(m)]] * SC + np.array(p['origin']); sel = np.all(Tn.min(1) <= hi, 1) & np.all(Tn.max(1) >= lo, 1)
        if sel.any(): NB[p['id'] + ' ' + p['name']] = Tn[sel]; NBSHA[p['id'] + ' ' + p['name']] = {'batch': fb, 'sha256': hsh}
# source area that is now recessed (depth > 0 pieces, on the source surface) - a neighbour sitting on it would be left floating
AFF = []
for f in chg:
    for keys, tag, z in SPLIT[f]:
        if tag != 'flat0': AFF.append([surf(f, k)[0] for k in keys])
AFF = np.array(AFF)
c3 = lambda A, B: round(float(MESHD(A, B)[0]), 3)
NBR = {}
for k, Tn in NB.items(): NBR[k] = {'batch': NBSHA[k], 'sourceDomainMinCm': c3(TS0[DOM], Tn), 'candidateDomainMinCm': c3(TS[[i for i in range(NT) if tri_src[i] in DS]], Tn), 'toRecessedSourceAreaMinCm': c3(AFF, Tn), 'candidateRecessedFacesMinCm': c3(RT, Tn)}
DVS = {v for f in DOM for v in CW[f]}; NONADJ = TS0[[f for f in range(NF) if f not in DS and not (set(CW[f]) & DVS) and np.all(TS0[f].min(0) <= hi) and np.all(TS0[f].max(0) >= lo)]]
selfd = {'recessedFacesToNonAdjacentPartTrianglesMinCm': c3(RT, NONADJ), 'sourceDomainToSameMinCm': c3(TS0[DOM], NONADJ)}
worse = {k: v for k, v in NBR.items() if v['candidateDomainMinCm'] < min(v['sourceDomainMinCm'], 0.5) - 1e-6}
floating = {k: v for k, v in NBR.items() if v['toRecessedSourceAreaMinCm'] < 1.0}
assert len(NB) >= 5 and not worse and not floating and selfd['recessedFacesToNonAdjacentPartTrianglesMinCm'] > 0.5, (worse, floating, selfd)
# coplanar overlap: recessed faces vs every nearby triangle (part + neighbours)
def nrm_(Tt): n = np.cross(Tt[:, 1] - Tt[:, 0], Tt[:, 2] - Tt[:, 0]); a = np.linalg.norm(n, axis=1); return n / np.maximum(a, 1e-12)[:, None]
def clip2(Pp, Qq):
    out = Pp
    for i in range(len(Qq)):
        a, b = Qq[i], Qq[(i + 1) % len(Qq)]; inp, out = out, []
        if not inp: break
        sd = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]; sp_, sq_ = sd(p), sd(q)
            if sp_ >= 0: out.append(p)
            if (sp_ >= 0) != (sq_ >= 0): t = sp_ / (sp_ - sq_); out.append(p + t * (q - p))
    return out
ccw = lambda Pp: Pp if area2(Pp) > 0 else Pp[::-1]
OTH = np.concatenate([TS[[i for i in range(NT) if i not in set(RECESS.tolist())]]] + list(NB.values())); on = nrm_(OTH); olo, ohi = OTH.min(1), OTH.max(1); rn = nrm_(RT); cop = []
for i, t in enumerate(RT):
    n = rn[i]; lo_, hi_ = t.min(0) - 0.5, t.max(0) + 0.5; cand = np.where(np.all(olo <= hi_, 1) & np.all(ohi >= lo_, 1) & (np.abs(on @ n) > 0.99996) & (np.abs((OTH[:, 0] - t[0]) @ n) < 0.5))[0]
    uu = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0]); uu /= np.linalg.norm(uu); vv = np.cross(n, uu); Pp = ccw([np.array([p @ uu, p @ vv]) for p in t])
    for j in cand:
        Cc = clip2(Pp, ccw([np.array([p @ uu, p @ vv]) for p in OTH[j]])); a = abs(area2(Cc)) if len(Cc) >= 3 else 0.0
        if a > 0.01: cop.append({'faceCentreCm': t.mean(0).round(1).tolist(), 'cm2': round(a, 3)})
assert not cop, cop[:5]
# ------------------------------------------------------------------ report
def zone_report(z):
    Z = ZONES[z]; corners = lambda pts: [(ua * p[0] + va * p[1]).round(2).tolist() for p in pts]
    tri = [t for t in tri_tag if t.endswith(':' + z)]
    return {'what': Z['what'], 'depthCm': Z['D'], 'returnWidthCm': Z['w'], 'outline2D': [list(map(float, p)) for p in Z['O']], 'field2D': [np.round(p, 3).tolist() for p in Z['Ic']],
            'trianglesByPart': {k: sum(1 for t in tri if t.startswith(k)) for k in ('field', 'ret', 'flat0')}, 'sourceTrianglesSplit': sum(1 for f in SPLIT if SPLIT[f][0][2] == z)}
REP = {'schema': 'l2-build/1', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'source': {'path': rel(SRCP), 'sha256': sha(SRCP)},
       'frame2D': {'normal': n0.round(6).tolist(), 'U': ua.round(6).tolist(), 'V': va.round(6).tolist(), 'note': 'U, V = ship cm . axis; projection affine per triangle, every new point is a barycentric point of its own source triangle'},
       'zones': {z: zone_report(z) for z in ZONES}, 'protected': {'textAndOchreTriangles': HIT, 'untouched': True, 'minClearanceRule': 'zone outlines >= 5 cm from the K-01 / ochre triangles, >= 6 cm from locked perimeter vertices'},
       'mesh': {'fbx': 'fbx/part_02484.fbx', 'sha256': hashlib.sha256(data).hexdigest(), 'trianglesBefore': NF, 'trianglesAfter': NT, 'added': add, 'limit': R['addedTrianglesMax'], 'slotTriangles': np.bincount(M3, minlength=5).tolist(), 'newTextures': 0, 'newMaterials': 0},
       'domain': {'sourceTrianglesSplit': len(SPLIT), 'maxInwardCm': round(maxd, 4), 'inwardOnly': inward, 'flippedPieces': flipped, 'lockedPerimeterVertices': len(LOCK & DVS)},
       'identity': ident, 'openEdges': {'source': open0, 'candidate': open3, 'nonManifoldCandidate': nonman3},
       'neighbours': {'rule': 'every manifest part whose bounds meet the domain box +40 cm; exact triangle distances (Tools/Surface577/mesh_distance + b4_gaps.tri_dist); toRecessedSourceArea < 1 cm would mean a part sits on a recessed area', 'parts': NBR, 'self': selfd, 'newContactsOrWorse': worse, 'partsOnRecessedArea': floating},
       'coplanar': {'rule': 'recessed / return faces vs every other part_02484 face and neighbour face: |n1.n2| > 0.99996, offset < 0.5 cm, overlap > 1 mm2', 'overlaps': 0},
       'limits': 'exact distances between the listed triangle sets; continuous native clearance, shadows and mips are for engineering'}
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
CM = {'schema': 'l2-change-map/1', 'source': REP['source'], 'candidate': REP['mesh']['sha256'], 'unchangedSourceTriangles': 'every triangle not listed keeps its corners, normals, both UV / tangent layers, slot and winding exactly, in source order',
      'changed': [{'sourceTriangle': f, 'replacedBy': [{'candidateTriangle': i, 'part': tri_tag[i]} for i in range(NT) if tri_src[i] == f and tri_tag[i] != 'source']} for f in sorted(SPLIT)]}
json.dump(CM, open(os.path.join(OUT, 'change-map.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
np.savez_compressed(os.path.join(OUT, 'recess.npz'), recessed=RT, affected=AFF)
print('L2_BUILD tris', NF, '->', NT, '(+%d)' % add, 'split', len(SPLIT), 'max depth', round(maxd, 3), 'open', open0, open3, 'zones', {z: REP['zones'][z]['trianglesByPart'] for z in ZONES}, 'self', selfd)
for k, v in sorted(NBR.items(), key=lambda kv: kv[1]['toRecessedSourceAreaMinCm'])[:8]: print('  NB', k, v['sourceDomainMinCm'], v['candidateDomainMinCm'], 'recessed area', v['toRecessedSourceAreaMinCm'], v['candidateRecessedFacesMinCm'])
