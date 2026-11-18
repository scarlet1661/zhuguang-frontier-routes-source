# ART-WORLD-14 candidate-forecourt-ledges-p0 (Claude, MAIN614, contract ART-WORLD-14-cavern-forecourt-main614.json): inside the 70 scoped natural
# faces at the right front of the mouth, 58 are rebuilt as one oblique fault with offset rock benches on its two sides; the 12 thin faces of
# the comb at the north and south ends of the scope (an existing rock shelf and its fingers) are left as they are. Plain Python + numpy,
# raw-preserving FBX edit (k6_fbxio): every node, array and corner of the triangles that are not rebuilt is written back as it was read.
# Method
#   1. chart = the front view (y, z). The edges round the 58 faces (locked edges of the scope and edges against the 12 faces left alone)
#      enclose a simple polygon there; it is ear-clipped and the design points are inserted one by one (constrained Delaunay insertion), so
#      the perimeter edges and their corners stay exactly as they are. The design points are a lattice of level rows and of columns PARALLEL
#      TO THE FAULT TRACE; the insertion runs in the sheared chart (s, z), s = y - yFault(z), where that lattice is rectangular, so every
#      bench edge and both edges of the fault scarp are edges of the mesh (no saw teeth)
#   2. the new surface is a height field x = X(y, z):  X = old surface - blend x clip(old - design, 0, cap).  It never comes out in front of
#      the old surface. Lattice points stay 5 m clear of the perimeter (blend 0.93 - 1 there); the strip between the perimeter and the
#      lattice is closed by plain triangles, so the creases of the old faces are not copied into the new surface
#   3. design, working with the masses the old surface already had (a buttress in the south, a hollow in the middle, a smooth belly below):
#      - fault trace just south of the old buttress wall, running down and north; the south block stays proud, the scarp between the two
#        blocks is a ramp 8 m wide (lattice columns s = -4 and s = +4) that looks north: away from the sun, towards the approach camera
#      - north block: the back wall of the hollow as one leaning plane, a level bench, a lip 8 m thick, a recess under the lip, a second
#        bench that ends on the old belly (so the lower bench stands in front of the upper lip); a second break parallel to the fault
#        drops the northern part 3 m and sets it 3.5 m back
#      - south block: the top of the buttress set back to a level bench, a lip 13 m thick, a 7 m recess, a lower bench; all at other
#        heights than on the north block
#   4. benches and undersides are carried by pairs of rows 6 cm apart, so they are level and their scarps stand up
#   5. corner normals smooth inside 28 degrees (as the base mesh), UV0 box projection at 1260 m per unit (the scale of the base mesh),
#      slot 0 (the natural slot); the first 58 new triangles take the 58 replaced ordinals, the rest are appended
# Usage: python h1_build.py <out dir>
import os, sys, json, math
import numpy as np
sys.dont_write_bytecode = True
from h1_common import *
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
PAR = {'maxSetBackM': 45.0, 'blendM': 6.0, 'keepFromBoundaryM': 5.0, 'pairGapM': 0.06,
       'scopedFacesLeftAsTheyAre': [13071, 13212, 13213, 13214, 13356, 13498, 13640, 13782, 13925, 13770, 13914, 13916],     # the comb of thin faces at the north and south ends of the scope (an existing rock shelf and its fingers)
       'fault': {'throughYZ': [-96.0, -53.0], 'dyPerDz': -0.40, 'scarpHalfWidthM': 4.0},                    # trace y = -96 - 0.40 (z + 53)
       'north': {'wallX': 291.5, 'wallDxPerDz': 0.30, 'wallFromZ': -18.0, 'bench1Z': -64.5, 'lipX': 294.0, 'lipDxPerS': 0.10, 'undersideZ': -72.5, 'recessX': 276.0, 'recessDxPerS': -0.06, 'bench2Z': -86.0,
                 'joint': {'betweenS': [18.0, 20.0], 'dropM': 3.0, 'backM': 3.5}},                            # a second break parallel to the fault: the part north of it sits 3 m lower and 3.5 m further back
       'south': {'topX': 311.0, 'topDxPerS': 0.15, 'bench1Z': -47.0, 'undersideZ': -60.0, 'recessM': 7.0, 'bench2Z': -78.0},
       'rowsZ': [-20.0, -25.0, -30.0, -35.0, -41.0, -53.5, -70.0, -82.0, -93.0, -97.0, -101.0, -106.0], 'columnsS': [-46.0, -39.0, -32.0, -25.0, -18.0, -11.0, -4.0, 4.0, 11.0, 18.0, 20.0, 27.0, 34.0, 41.0, 48.0, 55.0, 62.0, 69.0, 76.0]}
yf = lambda z: PAR['fault']['throughYZ'][0] + PAR['fault']['dyPerDz'] * (np.asarray(z) - PAR['fault']['throughYZ'][1])
shear = lambda q: np.stack([np.asarray(q)[..., 0] - yf(np.asarray(q)[..., 1]), np.asarray(q)[..., 1]], -1)
R = Rock(SRC); NFS = len(R.TRI); KEEP = list(PAR['scopedFacesLeftAsTheyAre']); assert set(KEEP) <= set(FACES); REPF = [f for f in FACES if f not in KEEP]; NR = len(REPF); FSET = set(REPF); FA = np.array(REPF); assert (R.MAT[FA] == 0).all()
def perimeter(faces):
    """edges used once by the faces, as one vertex cycle, counter-clockwise in the (y, z) chart"""
    cnt = {}
    for f in faces:
        t = [int(v) for v in R.TRI[f]]
        for j in range(3): e = frozenset((t[j], t[(j + 1) % 3])); cnt[e] = cnt.get(e, 0) + 1
    assert max(cnt.values()) == 2; nb = {}
    for e, c in cnt.items():
        if c == 1: a, b = tuple(e); nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
    assert all(len(v) == 2 for v in nb.values()); a0 = min(nb); loop = [a0, nb[a0][0]]
    while len(loop) < len(nb): loop.append([x for x in nb[loop[-1]] if x != loop[-2]][0])
    assert loop[0] in nb[loop[-1]] and len(set(loop)) == len(nb); P = R.V[loop][:, [1, 2]]; area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]); return loop if area > 0 else loop[::-1]
LOOP = perimeter(REPF); PERIM = {frozenset((LOOP[i], LOOP[(i + 1) % len(LOOP)])) for i in range(len(LOOP))}; LOCKSET = {frozenset(e) for e in LOCK}; LOCK_ON = sorted(tuple(sorted(e)) for e in PERIM & LOCKSET); INNER = sorted(tuple(sorted(e)) for e in PERIM - LOCKSET)
kept_e = set()
for f in KEEP:
    t = [int(v) for v in R.TRI[f]]; kept_e |= {frozenset((t[j], t[(j + 1) % 3])) for j in range(3)}
assert LOCKSET <= (PERIM | kept_e) and all(frozenset(e) in kept_e for e in INNER)          # every locked edge is on the rebuilt perimeter or on a face left as it is; the rest of the perimeter borders such a face
T3 = R.V[R.TRI[FA]]; FN = R.fnormal(FA)
# ---------------------------------------------------------------- old front surface over the chart
P2 = T3[:, :, [1, 2]]; d00 = (P2[:, 1, 0] - P2[:, 0, 0]) * (P2[:, 2, 1] - P2[:, 0, 1]) - (P2[:, 2, 0] - P2[:, 0, 0]) * (P2[:, 1, 1] - P2[:, 0, 1]); OKF = np.abs(d00) > 1e-6
def old_front(q):
    """frontmost x of the rebuilt old faces on the line through chart points q (N, 2); nan where no face is met"""
    q = np.asarray(q, float).reshape(-1, 2); a, b, c = P2[:, 0][None], P2[:, 1][None], P2[:, 2][None]; p = q[:, None, :]
    w1 = ((p[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (c[..., 0] - a[..., 0]) * (p[..., 1] - a[..., 1])) / np.where(OKF, d00, 1.0)[None]
    w2 = ((b[..., 0] - a[..., 0]) * (p[..., 1] - a[..., 1]) - (p[..., 0] - a[..., 0]) * (b[..., 1] - a[..., 1])) / np.where(OKF, d00, 1.0)[None]; w0 = 1 - w1 - w2
    ins = OKF[None] & (w0 >= -1e-9) & (w1 >= -1e-9) & (w2 >= -1e-9); x = w0 * T3[:, 0, 0][None] + w1 * T3[:, 1, 0][None] + w2 * T3[:, 2, 0][None]; x = np.where(ins, x, -np.inf).max(1); return np.where(np.isfinite(x), x, np.nan)
LP = R.V[LOOP]; LQ = LP[:, [1, 2]]; NLP = len(LOOP)
def inside_poly(q):
    q = np.asarray(q, float).reshape(-1, 2); n = np.zeros(len(q), int)
    for i in range(NLP):
        a, b = LQ[i], LQ[(i + 1) % NLP]; cond = (a[1] > q[:, 1]) != (b[1] > q[:, 1]); xi = a[0] + (q[:, 1] - a[1]) / np.where(b[1] != a[1], b[1] - a[1], 1.0) * (b[0] - a[0]); n += cond & (q[:, 0] < xi)
    return n % 2 == 1
def dist_boundary(q):
    q = np.asarray(q, float).reshape(-1, 2); d = np.full(len(q), 1e9)
    for i in range(NLP):
        a, b = LQ[i], LQ[(i + 1) % NLP]; ab = b - a; t = np.clip(((q - a) @ ab) / (ab @ ab), 0, 1); d = np.minimum(d, np.linalg.norm(q - (a + t[:, None] * ab), axis=1))
    return d
# ---------------------------------------------------------------- design
def design(q, xo):
    """target x of the two blocks at chart points q (np.inf = keep the old surface) and the flag 'south block'"""
    y, z = q[:, 0], q[:, 1]; s = y - yf(z); N_, S_ = PAR['north'], PAR['south']; J = N_['joint']; far = s > (J['betweenS'][0] + J['betweenS'][1]) / 2; zz = z + np.where(far, J['dropM'], 0.0); sr = s - 30.0
    xn = np.where(zz > N_['bench1Z'], N_['wallX'] + N_['wallDxPerDz'] * (zz - N_['wallFromZ']), np.where(zz > N_['undersideZ'], N_['lipX'] + N_['lipDxPerS'] * sr, np.where(zz > N_['bench2Z'], N_['recessX'] + N_['recessDxPerS'] * sr, np.inf))) - np.where(far, J['backM'], 0.0)
    xs = np.where(z > S_['bench1Z'], S_['topX'] + S_['topDxPerS'] * (s + 25.0), np.where((z < S_['undersideZ']) & (z > S_['bench2Z']), xo - S_['recessM'], np.inf)); return np.where(s < 0, xs, xn), s < 0
def new_x(q):
    q = np.asarray(q, float).reshape(-1, 2); xo = old_front(q); xd, _ = design(q, xo); w = np.clip(dist_boundary(q) / PAR['blendM'], 0.0, 1.0); w = w * w * (3 - 2 * w); return xo - w * np.clip(xo - xd, 0.0, PAR['maxSetBackM']), xo
# ---------------------------------------------------------------- design points: level rows x columns parallel to the fault trace
e_ = PAR['pairGapM'] / 2; zs = list(PAR['rowsZ'])
for lv in [PAR['north'][k] - d_ for k in ('bench1Z', 'undersideZ', 'bench2Z') for d_ in (0.0, PAR['north']['joint']['dropM'])] + [PAR['south'][k] for k in ('bench1Z', 'undersideZ', 'bench2Z')]: zs += [lv - e_, lv + e_]
zs = sorted(zs); assert min(np.diff(zs)) > 0.05; PTS = np.array([(s_ + float(yf(z)), z) for z in zs for s_ in PAR['columnsS']])
keep = inside_poly(PTS) & (dist_boundary(PTS) > PAR['keepFromBoundaryM']) & np.isfinite(old_front(PTS)); PTS = PTS[keep]
# ---------------------------------------------------------------- triangulation in the sheared chart: ear clipping of the perimeter, then Delaunay insertion
XY = {('S', v): shear(LQ[i]) for i, v in enumerate(LOOP)}
for i, p in enumerate(PTS): XY[('N', i)] = shear(p)
area2 = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
def ear_clip(poly):
    poly = list(poly); out = []
    def inside(m, a, b, c): return area2(a, b, m) > -1e-9 and area2(b, c, m) > -1e-9 and area2(c, a, m) > -1e-9
    while len(poly) > 3:
        best = None
        for i in range(len(poly)):
            p, v, q = poly[i - 1], poly[i], poly[(i + 1) % len(poly)]; a, b, c = XY[p], XY[v], XY[q]
            if area2(a, b, c) <= 1e-9: continue
            if any(inside(XY[m], a, b, c) for m in poly if m not in (p, v, q)): continue
            best = i; break
        assert best is not None, 'ear clipping stalled'; i = best; out.append((poly[i - 1], poly[i], poly[(i + 1) % len(poly)])); poly.pop(i)
    out.append(tuple(poly)); return out
TRIS = set(ear_clip([('S', v) for v in LOOP])); BEDGE = {frozenset((('S', LOOP[i]), ('S', LOOP[(i + 1) % NLP]))) for i in range(NLP)}
def incircle(a, b, c, p):
    ax, ay = a[0] - p[0], a[1] - p[1]; bx, by = b[0] - p[0], b[1] - p[1]; cx, cy = c[0] - p[0], c[1] - p[1]
    return (ax * ax + ay * ay) * (bx * cy - cx * by) - (bx * bx + by * by) * (ax * cy - cx * ay) + (cx * cx + cy * cy) * (ax * by - bx * ay) > 1e-7
def contains(t, p): a, b, c = (XY[k] for k in t); return area2(a, b, p) >= -1e-10 and area2(b, c, p) >= -1e-10 and area2(c, a, p) >= -1e-10
for i in range(len(PTS)):
    key = ('N', i); p = XY[key]; seed = [t for t in TRIS if contains(t, p)]; assert seed, (i, p); cav = {seed[0]}; stack = [seed[0]]; EM = {}
    for t in TRIS:
        for j in range(3): EM.setdefault(frozenset((t[j], t[(j + 1) % 3])), []).append(t)
    while stack:
        t = stack.pop()
        for j in range(3):
            e = frozenset((t[j], t[(j + 1) % 3]))
            if e in BEDGE: continue
            for u in EM[e]:
                if u not in cav and incircle(XY[u[0]], XY[u[1]], XY[u[2]], p): cav.add(u); stack.append(u)
    cnt = {}
    for t in cav:
        for j in range(3): d = (t[j], t[(j + 1) % 3]); cnt[frozenset(d)] = cnt.get(frozenset(d), []) + [d]
    TRIS -= cav
    for e, ds in cnt.items():
        if len(ds) == 1:
            a, b = ds[0]
            if abs(area2(XY[a], XY[b], p)) > 1e-12: assert area2(XY[a], XY[b], p) > 0, 'cavity not star-shaped'; TRIS.add((a, b, key))
TRIS = sorted(TRIS, key=repr); assert all(area2(XY[a], XY[b], XY[c]) > 1e-9 for a, b, c in TRIS); tot = sum(area2(XY[a], XY[b], XY[c]) for a, b, c in TRIS) / 2; pa = 0.5 * float(np.sum(LQ[:, 0] * np.roll(LQ[:, 1], -1) - np.roll(LQ[:, 0], -1) * LQ[:, 1])); assert abs(tot - pa) < 1e-6 * pa, (tot, pa)
# ---------------------------------------------------------------- positions: never in front of the old surface, also inside the triangles
POS = {('S', v): LP[i].copy() for i, v in enumerate(LOOP)}; xn, xo = new_x(PTS); SOUTH = design(PTS, xo)[1]
for i, p in enumerate(PTS): POS[('N', i)] = np.array([xn[i], p[0], p[1]])
BARY = np.array([[1 / 3, 1 / 3, 1 / 3], [0.6, 0.2, 0.2], [0.2, 0.6, 0.2], [0.2, 0.2, 0.6], [0.5, 0.5, 0.0], [0.0, 0.5, 0.5], [0.5, 0.0, 0.5]]); pushed = 0.0; PUSH = {}
for it in range(12):
    viol = {}
    for t in TRIS:
        P = np.array([POS[k] for k in t]); S = BARY @ P; xo_s = old_front(S[:, [1, 2]]); v = np.nanmax(S[:, 0] - xo_s) if np.isfinite(xo_s).any() else 0.0
        if v > 0.02:
            for k in t:
                if k[0] == 'N': viol[k] = max(viol.get(k, 0.0), v)
    if not viol: break
    for k, v in viol.items(): POS[k][0] -= v + 0.05; pushed = max(pushed, v); PUSH[k] = PUSH.get(k, 0.0) + v + 0.05
REM = 0.0
for t in TRIS:
    P = np.array([POS[k] for k in t]); S = BARY @ P; xo_s = old_front(S[:, [1, 2]])
    if np.isfinite(xo_s).any(): REM = max(REM, float(np.nanmax(S[:, 0] - xo_s)))
# ---------------------------------------------------------------- faces: outward (towards +x in the chart), corner normals, UV0, tangents
KT = [t for t in TRIS]; PP = np.array([[POS[k] for k in t] for t in KT]); fn = np.cross(PP[:, 1] - PP[:, 0], PP[:, 2] - PP[:, 0]); assert (fn[:, 0] > 0).all(), 'a new face does not look to the front'; fa = np.linalg.norm(fn, axis=1) / 2; fn /= np.linalg.norm(fn, axis=1)[:, None]
from collections import defaultdict
VF = defaultdict(list)
for f, t in enumerate(KT):
    for k in t: VF[k].append(f)
# protected faces round the locked corners take part in the smoothing, so the shading does not break at the perimeter where it did not before
EXT = defaultdict(list); lockset = set(LOOP); prot = np.array([f for f in range(NFS) if f not in FSET]); pn = R.fnormal(prot); pa_ = np.linalg.norm(np.cross(R.V[R.TRI[prot, 1]] - R.V[R.TRI[prot, 0]], R.V[R.TRI[prot, 2]] - R.V[R.TRI[prot, 0]]), axis=1) / 2
for i, f in enumerate(prot):
    if R.MAT[f] != 0: continue
    for v in R.TRI[f]:
        if int(v) in lockset: EXT[('S', int(v))].append((pn[i], pa_[i]))
cos_t = math.cos(math.radians(28.0)); NRM = np.zeros((len(KT), 3, 3))
for f, t in enumerate(KT):
    for c, k in enumerate(t):
        acc = np.zeros(3)
        for g in VF[k]:
            if fn[g] @ fn[f] > cos_t: acc += fn[g] * fa[g]
        for n_, a_ in EXT.get(k, []):
            if n_ @ fn[f] > cos_t: acc += n_ * a_
        NRM[f, c] = acc / np.linalg.norm(acc)
UV = np.zeros((len(KT), 3, 2))
for f in range(len(KT)): ax = int(np.argmax(np.abs(fn[f]))); a, b = [(1, 2), (0, 2), (0, 1)][ax]; UV[f] = PP[f][:, [a, b]] / 1260.0
# ---------------------------------------------------------------- write back (raw frame: (y, x, z) cm; the axis swap mirrors, so corners are reversed)
raw = lambda p: np.asarray(p)[..., [1, 0, 2]] * 100.0; rawd = lambda d: np.asarray(d)[..., [1, 0, 2]]
KR = [(t[0], t[2], t[1]) for t in KT]; RP = raw(PP)[:, [0, 2, 1]]; RN = rawd(NRM)[:, [0, 2, 1]]; RUV = UV[:, [0, 2, 1]]; assert (np.einsum('ij,ij->i', np.cross(RP[:, 1] - RP[:, 0], RP[:, 2] - RP[:, 0]), RN.sum(1)) > 0).all() and (R.sign[FA] > 0).all()
NEWV = {}; vadd = []
for k in sorted(POS, key=repr):
    if k[0] == 'S': NEWV[k] = k[1]; assert np.abs(R.V[k[1]] - POS[k]).max() == 0.0
    else: NEWV[k] = len(R.VR) + len(vadd); vadd.append(raw(POS[k]))
def table(base, rows, dec):
    tab = {}; add_ = []; ix = []
    for r_ in np.asarray(rows).round(dec):
        key = tuple(float(x) + 0.0 for x in r_)
        if key not in tab: tab[key] = len(base) + len(add_); add_.append(key)
        ix.append(tab[key])
    return np.array(add_, float).reshape(-1, np.asarray(rows).shape[1]), np.array(ix, np.int64)
nadd, nix = table(R.NT, RN.reshape(-1, 3), 9); uadd, uix = table(R.UT, RUV.reshape(-1, 2), 9)
e1 = RP[:, 1] - RP[:, 0]; e2 = RP[:, 2] - RP[:, 0]; d1 = RUV[:, 1] - RUV[:, 0]; d2 = RUV[:, 2] - RUV[:, 0]; det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; assert np.abs(det).min() > 1e-18
Tt = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det[:, None]; Bt = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det[:, None]; Tc = np.repeat(Tt[:, None], 3, 1); Tc = Tc - (Tc * RN).sum(-1, keepdims=True) * RN; tl = np.linalg.norm(Tc, axis=-1, keepdims=True)
Tc = np.where(tl > 1e-9, Tc / np.maximum(tl, 1e-30), np.cross(RN, np.array([0.0, 0.0, 1.0]))); sg = np.sign((np.cross(RN, Tc) * np.repeat(Bt[:, None], 3, 1)).sum(-1)); sg[sg == 0] = 1; Bc = np.cross(RN, Tc) * sg[..., None]
N = len(KR); NFN = NFS - NR + N; ordn = REPF + list(range(NFS, NFS + N - NR)); assert N >= NR; ext = lambda a, shape: np.concatenate([a, np.zeros((N - NR,) + shape, a.dtype)])
PV = ext(R.TRI.copy(), (3,)); NI2 = ext(R.NI.copy(), (3,)); UI2 = ext(R.UI.copy(), (3,)); TAN2 = ext(R.TAN.copy(), (3, 3)); BIN2 = ext(R.BIN.copy(), (3, 3)); MAT2 = ext(R.MAT.copy(), ()); SMO2 = ext(R.SMO.copy(), ())
for i in range(N): o = ordn[i]; PV[o] = [NEWV[k] for k in KR[i]]; NI2[o] = nix[3 * i:3 * i + 3]; UI2[o] = uix[3 * i:3 * i + 3]; TAN2[o] = Tc[i]; BIN2[o] = Bc[i]; MAT2[o] = 0; SMO2[o] = 1
def edges_of(tri):
    seen = set(); out = []
    for f in range(len(tri)):
        for j in range(3):
            e = (int(tri[f, j]), int(tri[f, (j + 1) % 3])); e = (min(e), max(e))
            if e not in seen: seen.add(e); out.append(3 * f + j)
    return np.array(out, np.int32)
edge_rule = bool(np.array_equal(np.sort(edges_of(R.TRI)), np.sort(R.EDG)))
new = {'version': R.doc['version'], 'top': [K.clone(nd) for nd in R.doc['top']], 'footId': R.doc['footId']}; g = geometry(new); put = lambda nd, t, a_: nd.props.__setitem__(0, K.array(t, np.asarray(a_).reshape(-1)))
pvi = PV.astype(np.int32).copy(); pvi[:, 2] = -pvi[:, 2] - 1
put(g.one('Vertices'), 'd', np.concatenate([R.VR, np.array(vadd).reshape(-1, 3)])); put(g.one('PolygonVertexIndex'), 'i', pvi); put(g.one('Edges'), 'i', edges_of(PV))
ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', np.concatenate([R.NT, nadd])); put(ln.one('NormalsIndex'), 'i', NI2.astype(np.int32)); lu = g.one('LayerElementUV'); put(lu.one('UV'), 'd', np.concatenate([R.UT, uadd])); put(lu.one('UVIndex'), 'i', UI2.astype(np.int32))
put(g.one('LayerElementTangent').one('Tangents'), 'd', TAN2); put(g.one('LayerElementBinormal').one('Binormals'), 'd', BIN2); put(g.one('LayerElementMaterial').one('Materials'), 'i', MAT2.astype(np.int32)); put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', SMO2.astype(np.int32))
FBXO = os.path.join(OUT, 'fbx', 'SM_W14_MotherRock.fbx'); open(FBXO, 'wb').write(K.write_bytes(new))
# ---------------------------------------------------------------- report
rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/'); back_all = np.array([xo[i] - POS[('N', i)][0] for i in range(len(PTS))]); orph = sorted(set(R.TRI[FA].reshape(-1).tolist()) - set(LOOP)); assert not (set(orph) & set(R.TRI[[f for f in range(NFS) if f not in FSET]].reshape(-1).tolist()))
zone = []
for t in KT:
    ks = [k for k in t if k[0] == 'N']; zone.append('margin' if len(ks) < 3 else ('south-block' if SOUTH[[k[1] for k in ks]].all() else 'north-block' if (~SOUTH[[k[1] for k in ks]]).all() else 'fault'))
REP = {'task': 'MAIN614', 'source': {'path': rel(SRC), 'sha256': sha(SRC)}, 'candidate': {'fbx': 'fbx/SM_W14_MotherRock.fbx', 'sha256': sha(FBXO)}, 'parameters': PAR,
       'triangles': {'source': NFS, 'candidate': NFN, 'scoped': 70, 'replaced': NR, 'scopedLeftAsTheyAre': len(KEEP), 'new': N, 'added': N - NR, 'byZone': {z: zone.count(z) for z in sorted(set(zone))}}, 'vertices': {'source': len(R.VR), 'candidate': len(R.VR) + len(vadd), 'added': len(vadd), 'interiorSourceVerticesNoLongerReferenced': orph},
       'ordinals': {'replacedInPlace': REPF, 'scopedLeftAsTheyAre': KEEP, 'appendedRangeInclusive': [NFS, NFS + N - NR - 1], 'rule': 'the first %d new triangles take the ordinals of the %d replaced ones; every other triangle keeps its ordinal' % (NR, NR)},
       'perimeter': {'lockedEdgesOfTheScope': 32, 'ofThemOnTheRebuiltPerimeter': LOCK_ON, 'ofThemOnFacesLeftAsTheyAre': 32 - len(LOCK_ON), 'rebuiltPerimeterVertexLoop': LOOP, 'perimeterEdgesAgainstScopedFacesLeftAsTheyAre': INNER, 'positions': 'source vertex ids reused, positions untouched'},
       'surface': {'chart': 'front view (y, z); x = old surface - blend x clip(old - design, 0, cap); triangulated in the sheared chart (y - yFault(z), z)', 'designPoints': int(len(PTS)),
                   'setBackBehindTheOldSurfaceM': {'max': round(float(back_all.max()), 2), 'median': round(float(np.median(back_all)), 2), 'min': round(float(back_all.min()), 3)}, 'largestPushToStayBehindTheOldSurfaceM': round(pushed, 3), 'remainingProudOfTheOldSurfaceAtSamplesM': round(REM, 4),
                   'minTriangleAreaM2': float('%.3g' % fa.min())},
       'layers': {'normals': 'smooth inside 28 degrees; natural protected faces round the locked corners take part', 'uv0': 'box projection, 1260 m per unit', 'slot': 'MI_W13_RockMass', 'smoothing': 1, 'edgesArray': 'regenerated by the exporter rule; the same rule reproduces the source array as a set: %s' % edge_rule}}
json.dump(REP, open(os.path.join(OUT, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
json.dump({'task': 'MAIN614', 'indices': 'zero-based triangle ordinals of the FBX PolygonVertexIndex', 'scopedSourceTriangles': FACES, 'replacedSourceTriangles': REPF, 'scopedTrianglesLeftAsTheyAre': KEEP, 'newTriangles': [{'ordinal': int(ordn[i]), 'zone': zone[i]} for i in range(N)], 'lockedBoundaryVertexEdges': [list(e) for e in LOCK], 'rebuiltPerimeterVertexLoop': LOOP,
           'mapping': 'the new triangles replace the 58 rebuilt source triangles as one surface over the front-view chart; they are not cut along the old triangles'}, open(os.path.join(OUT, 'data', 'changed-faces.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False)
print('H1_BUILD', REP['candidate']['sha256'][:12], 'tris', NFN, 'new', N, REP['triangles']['byZone'], 'points', len(PTS), 'set back', REP['surface']['setBackBehindTheOldSurfaceM'], 'pushed', round(pushed, 3), 'remaining proud', round(REM, 4), 'min area', REP['surface']['minTriangleAreaM2'], 'edge rule', edge_rule)
