# ART-WORLD-14 candidate-approach-scarp-p0 (Claude, MAIN610, contract ART-WORLD-14-approach-scarp-main610.json): one irregular scarp with
# an offset bench cut INTO the 59 scoped natural triangles of the MAIN578 mother rock. Plain Python + numpy, raw-preserving FBX edit
# (k6_fbxio): every node, array and corner of the other 9861 triangles is written back as it was read.
# Method
#   1. design triangulation of the whole scoped polygon in the chart: the scarp grid of s6_design.py (depth field) plus an ear-clipped
#      collar between the grid and the 37 locked perimeter edges (depth 0)
#   2. overlay with the 59 source triangles: every design triangle is clipped by every source triangle (convex clip with shared vertex
#      keys, so the result is one conforming mesh). Each piece lies on ONE planar source facet, so where the depth is 0 the surface is
#      exactly the source surface, only re-triangulated
#   3. each vertex = source surface point - depth x source normal (interpolated source corner normal): inward only; a chart sliver that
#      comes out folded over has its apex moved sideways in the surface (3b below, reported as foldRepair)
#   4. shading normals = source normal + (change of the geometric normal caused by the cut), split at the lips and at the wall feet;
#      UV0 = the chart point (MAIN578 metric atlas, 1260 m per unit), so the texture scale is the installed one and it is continuous
#      across the perimeter; tangents by the MAIN578 rule
#   5. the first 59 new triangles take the ordinals of the 59 replaced ones, the rest are appended, so no protected triangle moves
# Usage: python s6_build.py <out dir>
import os, sys, json, math
import numpy as np
sys.dont_write_bytecode = True
from s6_region import *
import s6_design as DS
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
R = Rock(SRC); LOOP = boundary_loop(R); CH = chart_of_vertices(R); NFS = len(R.TRI); FSET = set(FACES)
cc = np.array(list(CH.values())); CU0 = float(cc[:, 0].min()); CVT = float(cc[:, 1].max())
def chart(s, h): return np.array([CU0 + s, CVT - h])
def sh(c): return np.array([c[0] - CU0, CVT - c[1]])
EPS = 1e-7
# ---------------------------------------------------------------- source region in the chart
SV = {v: (CH[v], R.site(R.VR[v]), None) for v in CH}; VN = {}
for f in FACES:
    for j in range(3): VN[int(R.TRI[f, j])] = sdir(R.NT[R.NI[f, j]])
def tri_ccw(f):                                                 # source triangle corners, counter-clockwise in the chart
    v = [int(x) for x in R.TRI[f]]; a, b, c = (CH[x] for x in v); return v if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0 else [v[0], v[2], v[1]]
SRC_T = {f: tri_ccw(f) for f in FACES}
def locate(p):                                                  # source face containing chart point p and its barycentric weights
    best = None
    for f, (a, b, c) in SRC_T.items():
        A, B, C = CH[a], CH[b], CH[c]; den = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]); w1 = ((p[0] - A[0]) * (C[1] - A[1]) - (p[1] - A[1]) * (C[0] - A[0])) / den; w2 = ((B[0] - A[0]) * (p[1] - A[1]) - (B[1] - A[1]) * (p[0] - A[0])) / den; w0 = 1 - w1 - w2; m = min(w0, w1, w2)
        if best is None or m > best[0]: best = (m, f, (a, b, c), (w0, w1, w2))
    assert best[0] > -1e-7, ('point outside the scoped region', sh(p), best[0]); return best
def base_at(p):
    m, f, v, w = locate(p); pos = sum(wi * R.site(R.VR[vi]) for wi, vi in zip(w, v)); n = sum(wi * VN[vi] for wi, vi in zip(w, v)); return pos, n / np.linalg.norm(n), m
BP = np.array([CH[v] for v in LOOP])
def inside_region(p):
    c = False
    for i in range(len(BP)):
        a, b = BP[i], BP[(i + 1) % len(BP)]
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]: c = not c
    return c
def dist_boundary(p):
    best = 1e9
    for i in range(len(BP)):
        a, b = BP[i], BP[(i + 1) % len(BP)]; t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); best = min(best, float(np.linalg.norm(p - (a + t * (b - a)))))
    return best
low = sorted([(sh(CH[v])[0], sh(CH[v])[1]) for v in LOOP if sh(CH[v])[1] < 20.0])
def lower_h(s): return float(np.interp(s, [x[0] for x in low], [x[1] for x in low]))
# ---------------------------------------------------------------- 1. design triangulation
GS, GH, GD, ZONES = DS.build(lower_h); K = len(GS); KEY_XY = {}; KEY_D = {}
for v in LOOP: KEY_XY[('S', v)] = CH[v]; KEY_D[('S', v)] = 0.0
for k in range(K):
    for r in range(8):
        key = ('G', k * 8 + r); KEY_XY[key] = chart(GS[k], GH[k, r]); KEY_D[key] = float(GD[k, r]); assert inside_region(KEY_XY[key]) and dist_boundary(KEY_XY[key]) > 2.0, ('grid leaves the region', GS[k], GH[k, r], dist_boundary(KEY_XY[key]))
def area2(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
def ccw3(k0, k1, k2): return (k0, k1, k2) if area2(KEY_XY[k0], KEY_XY[k1], KEY_XY[k2]) > 0 else (k0, k2, k1)
DT = []                                                         # (keys ccw, zone)
for k in range(K - 1):
    for r in range(7):
        q = [('G', k * 8 + r), ('G', (k + 1) * 8 + r), ('G', (k + 1) * 8 + r + 1), ('G', k * 8 + r + 1)]; x = [KEY_XY[i] for i in q]
        if np.linalg.norm(x[0] - x[2]) <= np.linalg.norm(x[1] - x[3]): tr = [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
        else: tr = [(q[0], q[1], q[3]), (q[1], q[2], q[3])]
        DT += [(ccw3(*t), ZONES[r]) for t in tr]
hole = [('G', k * 8) for k in range(K)] + [('G', (K - 1) * 8 + r) for r in range(1, 8)] + [('G', k * 8 + 7) for k in range(K - 2, -1, -1)] + [('G', r) for r in range(6, 0, -1)]
def poly_area(keys): P = np.array([KEY_XY[k] for k in keys]); return 0.5 * float(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]))
if poly_area(hole) > 0: hole = hole[::-1]                      # the hole runs clockwise
outer = [('S', v) for v in LOOP]; assert poly_area(outer) > 0
def seg_cross(a, b, c, d):
    d1 = area2(c, d, a); d2 = area2(c, d, b); d3 = area2(a, b, c); d4 = area2(a, b, d); return (d1 * d2 < -1e-12) and (d3 * d4 < -1e-12)
def visible(i, j):
    a, b = KEY_XY[outer[i]], KEY_XY[hole[j]]
    for ring in (outer, hole):
        for q in range(len(ring)):
            c, d = ring[q], ring[(q + 1) % len(ring)]
            if c in (outer[i], hole[j]) or d in (outer[i], hole[j]): continue
            if seg_cross(a, b, KEY_XY[c], KEY_XY[d]): return False
    return True
cand = sorted(((float(np.linalg.norm(KEY_XY[outer[i]] - KEY_XY[hole[j]])), i, j) for i in range(len(outer)) for j in range(len(hole))))
_, bi, bj = next(c for c in cand if visible(c[1], c[2])); poly = outer[:bi + 1] + hole[bj:] + hole[:bj + 1] + outer[bi:]
def on_seg(p, a, c): L = np.linalg.norm(c - a); return abs(area2(a, c, p)) / L < 1e-7 and -1e-9 < (p - a) @ (c - a) / (L * L) < 1 + 1e-9
def ear_clip(poly):
    idx = list(range(len(poly))); out = []
    def ptin(p, a, b, c): return area2(a, b, p) > 1e-10 and area2(b, c, p) > 1e-10 and area2(c, a, p) > 1e-10
    while len(idx) > 3:
        best = None
        for q in range(len(idx)):
            i0, i1, i2 = idx[q - 1], idx[q], idx[(q + 1) % len(idx)]; a, b, c = (KEY_XY[poly[i]] for i in (i0, i1, i2)); ar_ = area2(a, b, c)
            if ar_ <= 1e-9: continue
            if any(ptin(KEY_XY[poly[i]], a, b, c) for i in idx if poly[i] not in (poly[i0], poly[i1], poly[i2])): continue
            if any(seg_cross(a, c, KEY_XY[poly[idx[t]]], KEY_XY[poly[idx[(t + 1) % len(idx)]]]) for t in range(len(idx))): continue
            if any(on_seg(KEY_XY[poly[i]], a, c) for i in idx if poly[i] not in (poly[i0], poly[i1], poly[i2])): continue   # a diagonal through another vertex would strand a collinear chain (the straight grid end columns)
            L = [np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c)]; qual = ar_ / (max(L) ** 2)
            if best is None or qual > best[0]: best = (qual, q)
        if best is None:
            print('STALL', len(idx), [(poly[i], np.round(sh(KEY_XY[poly[i]]), 2).tolist()) for i in idx][:40]); raise AssertionError('ear clipping stalled')
        q = best[1]; out.append((poly[idx[q - 1]], poly[idx[q]], poly[idx[(q + 1) % len(idx)]])); idx.pop(q)
    out.append(tuple(poly[i] for i in idx)); return out
COLLAR = [t for t in ear_clip(poly) if len(set(t)) == 3 and area2(*(KEY_XY[k] for k in t)) > 1e-9]; DT += [(ccw3(*t), 'collar') for t in COLLAR]
des_area = sum(area2(*(KEY_XY[k] for k in t)) / 2 for t, _ in DT); assert abs(des_area - poly_area(outer)) < 1e-6 * poly_area(outer), (des_area, poly_area(outer))
# ---------------------------------------------------------------- 2. overlay with the source triangles
XY = dict(KEY_XY); DEP = dict(KEY_D); BASE = {}; XKEY = {}
def gcar(a, b): return ('g',) + tuple(sorted((a, b), key=repr))
def scar(a, b): return ('s', min(a, b), max(a, b))
def cross_point(E, c):
    if E[0] == 's':                                             # two edges of one source triangle meet in a source vertex
        v = (set(E[1:]) & set(c[1:])); assert len(v) == 1, (E, c); key = ('S', v.pop()); XY.setdefault(key, CH[key[1]]); return key
    key = ('X', E, c)
    if key not in XY:
        a, b = KEY_XY[E[1]], KEY_XY[E[2]]; p, q = CH[c[1]], CH[c[2]]; den = (b[0] - a[0]) * (q[1] - p[1]) - (b[1] - a[1]) * (q[0] - p[0]); t = ((p[0] - a[0]) * (q[1] - p[1]) - (p[1] - a[1]) * (q[0] - p[0])) / den; u = ((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) / den
        # u may leave 0..1 while clipping against the edge LINE; such points are cut off by the next edge and never used
        assert -1e-9 <= t <= 1 + 1e-9, (key, t, u); XY[key] = a + t * (b - a); DEP[key] = KEY_D[E[1]] + t * (KEY_D[E[2]] - KEY_D[E[1]])
        pos = R.site(R.VR[c[1]]) + u * (R.site(R.VR[c[2]]) - R.site(R.VR[c[1]])); n = VN[c[1]] + u * (VN[c[2]] - VN[c[1]]); BASE[key] = (pos, n / np.linalg.norm(n))
    return key
PIECES = []                                                     # (key triple ccw, zone, source face)
for (ka, kb, kc), zone in DT:
    tri = [ka, kb, kc]; txy = np.array([KEY_XY[k] for k in tri]); lo, hi = txy.min(0), txy.max(0)
    for f, (a, b, c) in SRC_T.items():
        sxy = np.array([CH[a], CH[b], CH[c]])
        if (sxy.min(0) > hi + 1e-6).any() or (sxy.max(0) < lo - 1e-6).any(): continue
        pol = [(tri[i], gcar(tri[i], tri[(i + 1) % 3])) for i in range(3)]
        for p, q in ((a, b), (b, c), (c, a)):
            cl = scar(p, q); P0, P1 = CH[p], CH[q]; nrm = np.linalg.norm(P1 - P0); dd = [area2(P0, P1, XY[k]) / nrm for k, _ in pol]; new = []
            for i in range(len(pol)):
                (kc_, ec), dc, dn = pol[i], dd[i], dd[(i + 1) % len(pol)]; inc, inn = dc >= -EPS, dn >= -EPS
                if inc and inn: new.append((kc_, ec))
                elif inc and not inn:
                    if abs(dc) <= EPS: new.append((kc_, cl))
                    else: new.append((kc_, ec)); new.append((cross_point(ec, cl), cl))
                elif (not inc) and inn:
                    if abs(dn) > EPS: new.append((cross_point(ec, cl), ec))
            pol = [x for i, x in enumerate(new) if x[0] != new[i - 1][0]] if len(new) > 1 else new
            if len(pol) < 3: break
        if len(pol) < 3: continue
        ks = [k for k, _ in pol]; pa = poly_area_xy = 0.5 * sum(XY[ks[i]][0] * XY[ks[(i + 1) % len(ks)]][1] - XY[ks[(i + 1) % len(ks)]][0] * XY[ks[i]][1] for i in range(len(ks)))
        if pa < 1e-9: continue
        for k in ks:
            if k[0] == 'S' and k not in DEP:                    # interior source vertex: depth of the design triangle it lies in
                A, B, C = (KEY_XY[x] for x in tri); den = area2(A, B, C); w1 = area2(A, XY[k], C) / den; w2 = area2(A, B, XY[k]) / den; DEP[k] = (1 - w1 - w2) * KEY_D[ka] + w1 * KEY_D[kb] + w2 * KEY_D[kc]
        for i in range(1, len(ks) - 1):
            if area2(XY[ks[0]], XY[ks[i]], XY[ks[i + 1]]) > 1e-9: PIECES.append(((ks[0], ks[i], ks[i + 1]), zone, f))
ov_area = sum(area2(*(XY[k] for k in t)) / 2 for t, _, _ in PIECES); assert abs(ov_area - poly_area(outer)) < 1e-6 * poly_area(outer), (ov_area, poly_area(outer))
# conforming: every chart edge is used by exactly two pieces, or by one piece when it is a locked perimeter edge
EC = {}
for t, _, _ in PIECES:
    for i in range(3): e = tuple(sorted((t[i], t[(i + 1) % 3]), key=repr)); EC[e] = EC.get(e, 0) + 1
locked = {tuple(sorted((('S', a), ('S', b)), key=repr)) for a, b in SCOPE['lockedBoundaryEdges']}; once = {e for e, n in EC.items() if n == 1}
assert once == locked and all(n <= 2 for n in EC.values()), (len(once), len(locked), sorted(once ^ locked, key=repr)[:4], max(EC.values()))
# ---------------------------------------------------------------- 3. positions
KEYS = sorted({k for t, _, _ in PIECES for k in t}, key=repr); POS = {}; NB = {}; P0 = {}
for k in KEYS:
    if k[0] == 'S': pos, n = R.site(R.VR[k[1]]), VN[k[1]] / np.linalg.norm(VN[k[1]])
    elif k[0] == 'G': pos, n, _ = base_at(XY[k])
    else: pos, n = BASE[k]
    d = DEP[k]; assert d >= -1e-12; P0[k] = pos; NB[k] = n; POS[k] = pos - d * n
GROUP = {'collar': 'M', 'apron': 'M', 'wallA': 'WA', 'bench': 'BN', 'wallB': 'WB', 'rear': 'RF', 'ramp': 'RP'}
# winding of the written triangles: the source convention of these 59 faces in the raw frame
rawp = lambda p: np.array([p[1], p[0], p[2]]) * 100.0; rawd = lambda n: np.array([n[1], n[0], n[2]])
sg = [float(np.cross(R.VR[R.TRI[f, 1]] - R.VR[R.TRI[f, 0]], R.VR[R.TRI[f, 2]] - R.VR[R.TRI[f, 0]]) @ R.NT[R.NI[f]].mean(0)) for f in FACES]; SIGN = 1.0 if all(x > 0 for x in sg) else -1.0; assert all(x * SIGN > 0 for x in sg)
TRIS = []
for t, zone, f in PIECES:
    a, b, c = (rawp(P0[k]) for k in t); n0 = np.cross(b - a, c - a); t2 = t if (n0 @ rawd(NB[t[0]] + NB[t[1]] + NB[t[2]])) * SIGN > 0 else (t[0], t[2], t[1]); TRIS.append((t2, GROUP[zone], zone, f))
# 3b. fold repair. Inside one piece the depth is linear but the source normal is not, so the displaced piece is slightly curved; a piece
# that is a sliver in the chart (apex a few millimetres off its long edge) can come out folded over. Such an apex is moved sideways, in
# the surface, across its long edge to the height it has in the chart. Nothing else moves; the count and the largest move are reported.
REPAIR = []
def facing(t): a, b, c = (rawp(POS[k]) for k in t); return float(np.cross(b - a, c - a) @ rawd(NB[t[0]] + NB[t[1]] + NB[t[2]])) * SIGN
for _round in range(4):
    bad = [t for t, _, _, _ in TRIS if facing(t) <= 0.0]
    if not bad: break
    for t in bad:
        if facing(t) > 0.0: continue
        hc = [abs(area2(XY[t[(i + 1) % 3]], XY[t[(i + 2) % 3]], XY[t[i]])) / np.linalg.norm(XY[t[(i + 2) % 3]] - XY[t[(i + 1) % 3]]) for i in range(3)]; i = int(np.argmin(hc)); kb, ka, kc = t[i], t[(i + 1) % 3], t[(i + 2) % 3]; assert DEP[kb] > 0.0, (t, 'the apex of a folded piece is a locked vertex')
        m = NB[ka] + NB[kb] + NB[kc]; m /= np.linalg.norm(m); q = np.cross(POS[kc] - POS[ka], m); q /= np.linalg.norm(q); h = float((POS[kb] - POS[ka]) @ q); s_ = 1.0 if np.cross(POS[kb] + (1.0 - h) * q - POS[ka], POS[kc] - POS[ka]) @ np.cross(P0[kb] - P0[ka], P0[kc] - P0[ka]) > 0 else -1.0
        move = (s_ * max(hc[i], 0.002) - h) * q; POS[kb] = POS[kb] + move; REPAIR.append({'apex': repr(kb), 'chartHeightM': round(float(hc[i]), 4), 'movedM': round(float(np.linalg.norm(move)), 4)})
assert all(facing(t) > 0.0 for t, _, _, _ in TRIS), 'folded pieces remain'
# ---------------------------------------------------------------- 4. shading normals, UV, tangents (raw frame)
accA, accB, accT, accBt = {}, {}, {}, {}
def fnorm(pa, pb, pc): return np.cross(pb - pa, pc - pa) * SIGN
for t, g, zone, f in TRIS:
    A = fnorm(*(rawp(POS[k]) for k in t)); B = fnorm(*(rawp(P0[k]) for k in t)); Pr = [rawp(POS[k]) for k in t]; U = [XY[k] / S_M for k in t]
    e1, e2 = Pr[1] - Pr[0], Pr[2] - Pr[0]; d1, d2 = U[1] - U[0], U[2] - U[0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]; assert abs(r_) > 1e-16, t
    Tt = (e1 * d2[1] - e2 * d1[1]) / r_; Bt = (e2 * d1[0] - e1 * d2[0]) / r_
    for k in t:
        accA[(k, g)] = accA.get((k, g), 0) + A; accB[(k, g)] = accB.get((k, g), 0) + B; accT[(k, g)] = accT.get((k, g), 0) + Tt; accBt[(k, g)] = accBt.get((k, g), 0) + Bt
NRM = {}
for (k, g), A in accA.items():
    B = accB[(k, g)]; n = rawd(NB[k]) + A / np.linalg.norm(A) - B / np.linalg.norm(B); NRM[(k, g)] = n / np.linalg.norm(n)
# ---------------------------------------------------------------- 5. write back
NEWV = {}; vadd = []
for k in KEYS:
    if k[0] == 'S' and DEP[k] == 0.0: NEWV[k] = k[1]
    else: NEWV[k] = len(R.VR) + len(vadd); vadd.append(rawp(POS[k]))
in_uvi = {int(R.TRI[f, j]): int(R.UI[f, j]) for f in FACES for j in range(3)}; in_ni = {int(R.TRI[f, j]): int(R.NI[f, j]) for f in FACES for j in range(3)}
UVX = {}; uadd = []
for k in KEYS:
    if k[0] == 'S': UVX[k] = in_uvi[k[1]]
    else: UVX[k] = len(R.UT) + len(uadd); uadd.append(XY[k] / S_M)
NIX = {}; nadd = []
for (k, g), n in NRM.items():
    if k[0] == 'S' and DEP[k] == 0.0 and g == 'M': NIX[(k, g)] = in_ni[k[1]]
    else: NIX[(k, g)] = len(R.NT) + len(nadd); nadd.append(n)
N = len(TRIS); NFN = NFS - 59 + N; ordn = FACES + list(range(NFS, NFS + N - 59)); assert N >= 59 and NFN <= CON['budgets']['lod0TrianglesMax'], (N, NFN)
ext = lambda a, shape: np.concatenate([a, np.zeros((N - 59,) + shape, a.dtype)])
PV = ext(R.TRI.copy(), (3,)); NI2 = ext(R.NI.copy(), (3,)); UI2 = ext(R.UI.copy(), (3,)); TAN2 = ext(R.TAN.copy(), (3, 3)); BIN2 = ext(R.BIN.copy(), (3, 3)); MAT2 = ext(R.MAT.copy(), ()); SMO2 = ext(R.SMO.copy(), ())
for i, (t, g, zone, f) in enumerate(TRIS):
    o = ordn[i]; PV[o] = [NEWV[k] for k in t]; UI2[o] = [UVX[k] for k in t]; NI2[o] = [NIX[(k, g)] for k in t]; MAT2[o] = 0; SMO2[o] = 1
    for j, k in enumerate(t):
        n = NRM[(k, g)] if not (k[0] == 'S' and DEP[k] == 0.0 and g == 'M') else R.NT[in_ni[k[1]]]; n = n / np.linalg.norm(n); Ta, Ba = accT[(k, g)], accBt[(k, g)]; tt = Ta - n * (Ta @ n); tt /= np.linalg.norm(tt); sgn = 1.0 if np.cross(n, tt) @ Ba >= 0 else -1.0; TAN2[o, j] = tt; BIN2[o, j] = np.cross(n, tt) * sgn
def edges_of(tri):                                              # exporter rule: first corner that starts each undirected edge
    seen = set(); out = []
    for f in range(len(tri)):
        for j in range(3):
            e = (int(tri[f, j]), int(tri[f, (j + 1) % 3])); e = (min(e), max(e))
            if e not in seen: seen.add(e); out.append(3 * f + j)
    return np.array(out, np.int32)
edge_rule_matches_source = bool(np.array_equal(np.sort(edges_of(R.TRI)), np.sort(R.EDG)))
new = {'version': R.doc['version'], 'top': [F.clone(nd) for nd in R.doc['top']], 'footId': R.doc['footId']}; g = geometry(new); put = lambda nd, t, a_: nd.props.__setitem__(0, F.array(t, np.asarray(a_).reshape(-1)))
pvi = PV.astype(np.int32).copy(); pvi[:, 2] = -pvi[:, 2] - 1
put(g.one('Vertices'), 'd', np.concatenate([R.VR, np.array(vadd).reshape(-1, 3)])); put(g.one('PolygonVertexIndex'), 'i', pvi); put(g.one('Edges'), 'i', edges_of(PV))
ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', np.concatenate([R.NT, np.array(nadd).reshape(-1, 3)])); put(ln.one('NormalsIndex'), 'i', NI2.astype(np.int32))
lu = g.one('LayerElementUV'); put(lu.one('UV'), 'd', np.concatenate([R.UT, np.array(uadd).reshape(-1, 2)])); put(lu.one('UVIndex'), 'i', UI2.astype(np.int32))
put(g.one('LayerElementTangent').one('Tangents'), 'd', TAN2); put(g.one('LayerElementBinormal').one('Binormals'), 'd', BIN2); put(g.one('LayerElementMaterial').one('Materials'), 'i', MAT2.astype(np.int32)); put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', SMO2.astype(np.int32))
FBXO = os.path.join(OUT, 'fbx', 'SM_W14_MotherRock.fbx'); open(FBXO, 'wb').write(F.write_bytes(new))
# ---------------------------------------------------------------- report
dmax = max(DEP[k] for k in KEYS); areas = np.array([np.linalg.norm(np.cross(POS[t[1]] - POS[t[0]], POS[t[2]] - POS[t[0]])) / 2 for t, _, _, _ in TRIS])
orph = sorted(v for v in SCOPE['interiorSourceVertexIds'] if not (('S', v) in NEWV and NEWV[('S', v)] == v)); zc = {}
for _, g_, zone, _ in TRIS: zc[zone] = zc.get(zone, 0) + 1
depth_rows = [{'s': round(float(GS[k]), 2), 'rowsH': [round(float(x), 2) for x in GH[k]], 'depthM': [round(float(x), 2) for x in GD[k]]} for k in range(K)]
REP = {'task': 'MAIN610', 'source': {'path': os.path.relpath(SRC, GAME).replace(os.sep, '/'), 'sha256': sha(SRC)}, 'candidate': {'fbx': 'fbx/SM_W14_MotherRock.fbx', 'sha256': sha(FBXO)},
       'triangles': {'source': NFS, 'candidate': NFN, 'budget': CON['budgets']['lod0TrianglesMax'], 'replacedSourceTriangles': 59, 'newTriangles': N, 'byZone': zc},
       'ordinals': {'replacedInPlace': CON['sourceFaceRangesInclusive'], 'appendedRangeInclusive': [NFS, NFS + N - 60], 'rule': 'the first 59 new triangles take the ordinals of the 59 replaced ones; every protected triangle keeps its ordinal'},
       'vertices': {'source': len(R.VR), 'candidate': len(R.VR) + len(vadd), 'added': len(vadd), 'sourceVertexIdsKept': 'all 4962 (array prefix identical)', 'interiorSourceVerticesNoLongerReferenced': orph},
       'perimeter': {'lockedEdges': 37, 'lockedEdgesPresentOnceInTheNewRegion': len(once), 'lockedVertices': len(LOOP), 'lockedVertexPositions': 'source vertex ids reused, positions untouched', 'normalsAtLockedVertices': 'source normal index reused', 'uvAtLockedVertices': 'source UV index reused'},
       'design': {'chartAxes': 's = metres along the flank from the screen-right end of the scope, h = metres above the lower perimeter', 'columns': K, 'faceRunPerMetreDepth': {'A': DS.WALL, 'B': DS.WALL_B, 'ramp': DS.RAMP}, 'columnsScaledForRoom': int(sum(1 for q in DS.build.scale if q < 1.0)), 'maxDepthM': round(dmax, 3), 'rows': ['apron top', 'lip', 'foot of face A', 'outer edge of the bench', 'foot of face B', 'middle of the rear face', 'foot of the rear face', 'bottom of the ramp'], 'lip': {'fromS': DS.LIP[0][0], 'toS': DS.LIP[-1][0]}, 'benchFromS': 136.0, 'benchToS': 84.0, 'wallAMaxDepthM': round(float(GD[:, 2].max()), 2), 'wallBMaxStepM': round(float((GD[:, 4] - GD[:, 3]).max()), 2), 'benchMaxWidthM': round(float((GH[:, 2] - GH[:, 3]).max()), 2), 'rearFootMaxDepthM': round(float(GD[:, 6].max()), 2),
                  'gridColumns': depth_rows, 'collarTriangles': len(COLLAR), 'minGridDistanceToPerimeterM': round(min(dist_boundary(KEY_XY[k]) for k in hole), 2)},
       'surface': {'rule': 'vertex = source surface point - depth x interpolated source normal; depth >= 0 everywhere, 0 on the collar and the apron', 'areaWithDepthOverHalfMetreM2': round(float(sum(a for a, (t, _, _, _) in zip(areas, TRIS) if min(DEP[k] for k in t) > 0.5)), 1), 'regionAreaChartM2': round(poly_area(outer), 1),
                   'minTriangleAreaM2': float('%.3g' % areas.min()), 'trianglesUnder1cm2': int((areas < 1e-4).sum()),
                   'foldRepair': {'rule': 'a piece that is a sliver in the chart and came out folded over has its apex moved sideways in the surface to its chart height above the long edge', 'apexesMoved': REPAIR}},
       'layers': {'normals': 'source + cut-induced change, split at the lip, the wall feet, the bench edge and the ramp (groups M, WA, BN, WB, RF, RP)', 'uv0': 'chart point / 1260 (MAIN578 metric atlas): unchanged scale, continuous at the perimeter', 'tangents': 'MAIN578 rule per (vertex, group), orthonormal to the corner normal', 'slot': 0, 'smoothing': 1,
                  'edgesArray': 'regenerated by the exporter rule (first corner of each undirected edge); the same rule reproduces the source array as a set: %s' % edge_rule_matches_source}}
json.dump(REP, open(os.path.join(OUT, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
json.dump({'task': 'MAIN610', 'indices': 'zero-based triangle ordinals of the FBX PolygonVertexIndex', 'replacedSourceTriangles': FACES, 'newTriangles': [{'ordinal': int(ordn[i]), 'zone': zone, 'onSourceTriangle': int(f)} for i, (t, g_, zone, f) in enumerate(TRIS)],
           'lockedPerimeterEdges': SCOPE['lockedBoundaryEdges'], 'lockedPerimeterVertexLoop': LOOP, 'interiorSourceVerticesNoLongerReferenced': orph},
          open(os.path.join(OUT, 'data', 'changed-faces.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False)
np.savez_compressed(os.path.join(OUT, 'data', 'scarp-mesh.npz'), pos=np.array([[POS[k] for k in t] for t, _, _, _ in TRIS]), depth=np.array([[DEP[k] for k in t] for t, _, _, _ in TRIS]), chart=np.array([[XY[k] for k in t] for t, _, _, _ in TRIS]), zone=np.array([z for _, _, z, _ in TRIS]))
print('S6_BUILD', REP['candidate']['sha256'][:12], 'tris', NFN, 'new', N, zc, 'verts +', len(vadd), 'max depth', round(dmax, 2), 'min area m2', REP['surface']['minTriangleAreaM2'], 'orphans', orph, 'edge rule', edge_rule_matches_source, 'columns', K, 'collar', len(COLLAR))
