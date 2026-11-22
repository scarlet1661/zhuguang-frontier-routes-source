# ART-SHIP-C03 candidate-p29-cargo-door-aft-edge (Claude, 2026-11-21, ArtRequests "雪鸮后货门装卸视角…" + user brief): aft cargo door free-edge return,
# corner closures and hinge clevis lugs, carved inside the installed Inspection514 door (P7 FBX 84b09925, 21 hexahedral cells = 7 columns x 3 rows).
# Method (P19): every cell is carved in its own trilinear (s, t, r) frame on a cell grid, so every new face lies inside the OLD cell. With the unchanged
# mechanism matrices the swept volume at every t is inside the old swept volume (exact containment, not sampling) - outline, pivot, motion envelope and the
# closing seam stay; the outer skin (r = 1) is never carved and keeps its source corners and its source UV0 byte for byte (paint, markings, chips).
# Door frame: X along the hinge, T up the slab from the free edge (0) to the hinge edge (Tmax), D depth from the outer skin (0) to the inner face (8).
#   edge return  : the skin folds back as a C channel round the three free edges - outer lip D 0..LIP, groove D LIP..8-RET cut GROOVE deep, inner return
#                  flange D 8-RET..8 (the inner face is not touched)
#   corner closure: the two free-edge corners stay solid for CORNER cm along both edges (the channels end in a closed corner box)
#   hinge lugs   : on both side edges the channel ends FIT cm below the hinge edge in a solid lug; a clevis slot (D SLOT, T top-30..top-6) shows where the hinge
#                  strap enters - load path skin -> channel -> corner box / lug -> hinge axis
# Faces between two solid cells (back-to-back internal faces of the source) are dropped. UV0 = source affine map of the closest-normal face of the same cell
# (outer skin = source UV0 copied); UV1 = source rule; one slot mat_0028.
# Usage: python p29_build.py <work dir> <source fbx> [variant json]
import sys, os, json, hashlib, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import k6_fbxio as K
WORK, SRCF = sys.argv[1], sys.argv[2]; os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True)
P = dict(LIP=1.5, RET=1.5, GROOVE=4.0, CORNER=14.0, FIT=36.0, SLOT=(3.0, 5.0), SLOT_T=(30.0, 6.0), SLOT_DEPTH=6.0)
if len(sys.argv) > 3: P.update(json.load(open(sys.argv[3], encoding='utf-8')))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
UE = lambda a: np.asarray(a, float) * [1, -1, 1]
NAME = 'SM_C03_CargoDoor_Aft'; SRC_SHA = '84b09925020fbe6e2f206285ecd451ddf5af8a86dd5693c580f17804265630b1'
assert sha(SRCF) == SRC_SHA, 'installed Inspection514 aft door source (P7 FBX) changed'


def uvl(g, nm): return [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == nm][0]


def faces_of(g):
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; st = np.r_[0, ends[:-1] + 1]
    ln = g.one('LayerElementNormal'); Nraw = K.value(ln.one('Normals').props[0]).reshape(-1, 3)
    ni = [k for k in ln.kids if k.name == 'NormalsIndex']; NC = Nraw[K.value(ni[0].props[0])] if ni else Nraw
    U0, U1 = uvl(g, b'UVMap'), uvl(g, b'UV1'); uv0 = K.value(U0.one('UV').props[0]).reshape(-1, 2)[K.value(U0.one('UVIndex').props[0])]; uv1 = K.value(U1.one('UV').props[0]).reshape(-1, 2)[K.value(U1.one('UVIndex').props[0])]
    return [(V[cor[a:b + 1]], NC[a:b + 1], uv0[a:b + 1], uv1[a:b + 1], 0) for f, (a, b) in enumerate(zip(st, ends))]


def raw_loop(Pts):
    a = np.zeros(3)
    for i in range(len(Pts)): a += np.cross(Pts[i], Pts[(i + 1) % len(Pts)])
    return a


def uv1_rule(Praw, nraw): ax = int(np.argmax(np.abs(nraw))); keep = [a for a in range(3) if a != ax]; return np.asarray(Praw, float)[:, keep] / 100.0


AX = ((1, 0, 0), (0, 0, 1), (0, -1, 0))                     # s = +X along the hinge, t = up the slab, r = towards the outer skin (r = 1 outer)


def cell_corners(Pts):
    s_ax, t_ax, r_ax = (np.array(a, float) for a in AX); c = Pts.mean(0); C8 = {}; grp = collections.defaultdict(list)
    for p in Pts: grp[(int((p - c) @ s_ax > 0), int((p - c) @ t_ax > 0))].append(p)
    assert sorted(grp) == [(0, 0), (0, 1), (1, 0), (1, 1)] and all(len(v) == 2 for v in grp.values()), 'not a hexahedral cell'
    for (s, t), ps in grp.items():
        a, b = sorted(ps, key=lambda p: p @ r_ax); C8[(s, t, 0)], C8[(s, t, 1)] = a, b
    return C8


def tri(C8, s, t, r):
    return sum(C8[(i, j, k)] * (s if i else 1 - s) * (t if j else 1 - t) * (r if k else 1 - r) for i in (0, 1) for j in (0, 1) for k in (0, 1))


doc = K.read(SRCF); assert K.write_bytes(doc) == doc['bytes']; g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry'); F = faces_of(g)
assert len(F) == 126 and all(len(f[0]) == 4 for f in F)
rule_ok = all(np.allclose(f[3], uv1_rule(f[0], raw_loop(f[0])), atol=1e-6) for f in F)
cells = []
for k in range(len(F) // 6):
    fs = F[6 * k:6 * k + 6]; ex = {}
    for p in np.concatenate([UE(f[0]) for f in fs]): ex.setdefault(tuple(np.round(p, 4)), p)        # keep the EXACT source value of each corner
    Pt = np.array(list(ex.values())); assert len(Pt) == 8, (k, len(Pt))
    cells.append({'faces': list(range(6 * k, 6 * k + 6)), 'C8': cell_corners(Pt)})
# ---------------------------------------------------------------- the door frame (X, T, D) from the source corners
ALL = np.concatenate([np.array(list(c['C8'].values())) for c in cells])
c0 = min(cells, key=lambda c: c['C8'][(0, 0, 1)][0] + c['C8'][(0, 0, 1)][2])['C8']
O = c0[(0, 0, 1)]                                                    # outer skin, free edge, aft end (X -900)
u = c0[(0, 1, 1)] - c0[(0, 0, 1)]; u /= np.linalg.norm(u)          # up the slab
nin = c0[(0, 0, 0)] - c0[(0, 0, 1)]; THK = float(np.linalg.norm(nin)); nin /= THK  # into the door (outer -> inner)
X0, X1 = float(ALL[:, 0].min()), float(ALL[:, 0].max())
def frame(p): q = np.asarray(p, float) - O; return float(p[0]), float(q @ u), float(q @ nin)
Tmax = max(frame(p)[1] for p in ALL); FR = {'O': O.tolist(), 'up': u.tolist(), 'in': nin.tolist(), 'thickness': THK, 'X': [X0, X1], 'Tmax': Tmax}
# every cell must be an axis box of the frame (so its trilinear map is affine and global breaks are exact)
DEV = 0.0                                                            # float32 source: corners sit up to ~0.02 cm off the ideal box; the carve stays per cell (trilinear)
for c in cells:
    for (i, j, kk), p in c['C8'].items():
        x, t, d = frame(p); DEV = max(DEV, abs(d - (0 if kk else THK))); assert abs(d - (0 if kk else THK)) < 0.2, (x, t, d)
    c['X'] = (c['C8'][(0, 0, 0)][0], c['C8'][(1, 0, 0)][0]); c['T'] = (frame(c['C8'][(0, 0, 1)])[1], frame(c['C8'][(0, 1, 1)])[1])
    DEV = max(DEV, abs(frame(c['C8'][(1, 1, 0)])[1] - c['T'][1])); assert abs(frame(c['C8'][(1, 1, 0)])[1] - c['T'][1]) < 0.2 and abs(c['C8'][(1, 1, 1)][0] - c['X'][1]) < 1e-6
FR['boxDeviationCm'] = DEV
# one T range per row (mean of its cells): the same break fraction in every cell of a row, so the vertices on a shared cell edge coincide exactly
ROWS = collections.defaultdict(list)
for c in cells: ROWS[round(c['T'][0])].append(c)
for rc in ROWS.values():
    ta, tb = float(np.mean([c['T'][0] for c in rc])), float(np.mean([c['T'][1] for c in rc]))
    for c in rc: c['T'] = (ta, tb)
FR['rows'] = sorted([[round(rc[0]['T'][0], 3), round(rc[0]['T'][1], 3), len(rc)] for rc in ROWS.values()])
LIP, RET, GR, CO, FIT = P['LIP'], P['RET'], P['GROOVE'], P['CORNER'], P['FIT']; SL0, SL1 = P['SLOT']; ST0, ST1 = Tmax - P['SLOT_T'][0], Tmax - P['SLOT_T'][1]; SD = P['SLOT_DEPTH']


def empty(x, t, d):
    """True where the carved door is empty (inside the old slab)"""
    gro = LIP < d < THK - RET
    if gro and (x > X1 - GR or x < X0 + GR) and CO < t < Tmax - FIT: return True          # side channels (both ends)
    if gro and t < GR and X0 + CO < x < X1 - CO: return True                              # free-edge channel
    if SL0 < d < SL1 and (x > X1 - SD or x < X0 + SD) and ST0 < t < ST1: return True     # clevis slots in the hinge lugs
    return False


XB = [X0, X1, X0 + GR, X1 - GR, X0 + CO, X1 - CO, X0 + SD, X1 - SD]; TB = [0, Tmax, GR, CO, Tmax - FIT, ST0, ST1]; DB = [0, THK, LIP, THK - RET, SL0, SL1]


def neighbour(cell, ax, sign):
    """is there a door cell across this boundary? (by the cell layout, not by coordinates: the slab is float32 and not an exact box)"""
    if ax == 2: return False                                            # inner face / outer skin: outside the door
    for c in cells:
        if c is cell: continue
        if ax == 0 and abs(c['T'][0] - cell['T'][0]) < 1e-6 and abs((c['X'][0] if sign > 0 else c['X'][1]) - (cell['X'][1] if sign > 0 else cell['X'][0])) < 1e-6: return True
        if ax == 1 and abs(c['X'][0] - cell['X'][0]) < 1e-6 and abs((c['T'][0] if sign > 0 else c['T'][1]) - (cell['T'][1] if sign > 0 else cell['T'][0])) < 0.5: return True
    return False


def carve_cell(cell):
    xa, xb = cell['X']; ta, tb = cell['T']
    bs = sorted({0.0, 1.0} | {(x - xa) / (xb - xa) for x in XB if xa < x < xb}); bt = sorted({0.0, 1.0} | {(t - ta) / (tb - ta) for t in TB if ta < t < tb}); br = sorted({0.0, 1.0} | {1 - d / THK for d in DB if 0 < d < THK})
    G = [np.array(bs), np.array(bt), np.array(br)]; Nn = [len(q) - 1 for q in G]; mid = [(q[1:] + q[:-1]) / 2 for q in G]
    glob = lambda s, t, r: (xa + s * (xb - xa), ta + t * (tb - ta), (1 - r) * THK)
    L = np.ones(Nn, bool)
    for i in range(Nn[0]):
        for j in range(Nn[1]):
            for l in range(Nn[2]): L[i, j, l] = not empty(*glob(mid[0][i], mid[1][j], mid[2][l]))
    quads = []
    for ax in range(3):
        uu, vv = [a for a in range(3) if a != ax]
        for sidx in range(Nn[ax] + 1):
            for sign in (1, -1):
                ins = sidx - 1 if sign > 0 else sidx; oth = sidx if sign > 0 else sidx - 1
                if ins < 0 or ins >= Nn[ax]: continue
                A = np.take(L, ins, axis=ax)
                if 0 <= oth < Nn[ax]: B = np.take(L, oth, axis=ax)
                else:                                                          # across the cell boundary: solid neighbour cell of the same door?
                    B = np.zeros_like(A); eps = 1e-4 * sign; nb = neighbour(cell, ax, sign)
                    for a_ in range(Nn[uu] if nb else 0):
                        for b_ in range(Nn[vv]):
                            q = [0.0] * 3; q[ax] = G[ax][sidx] + eps; q[uu] = mid[uu][a_]; q[vv] = mid[vv][b_]
                            x, t, d = glob(*q); B[a_, b_] = not empty(x, t, d)
                M = A & ~B
                for a0, b0 in np.argwhere(M):                                  # one quad per grid rectangle (no merging): every edge is shared vertex
                    a1, b1 = a0, b0; Q = []                                    # for vertex with its neighbours, so there are no T-junctions
                    for ua, vb in ((a0, b0), (a1 + 1, b0), (a1 + 1, b1 + 1), (a0, b1 + 1)):
                        q = [0.0] * 3; q[ax] = G[ax][sidx]; q[uu] = G[uu][ua]; q[vv] = G[vv][vb]; Q.append(q)
                    n = np.cross(np.subtract(Q[1], Q[0]), np.subtract(Q[2], Q[0])); quads.append((Q if n[ax] * sign > 0 else Q[::-1], ax, sign, G[ax][sidx]))
    return quads


maps = []
for f in F:
    Pp = UE(f[0]); n = raw_loop(f[0]) * [1, -1, 1]; n = n / np.linalg.norm(n)
    t1 = Pp[1] - Pp[0]; t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1); o = Pp[0]; A = np.c_[(Pp - o) @ t1, (Pp - o) @ t2, np.ones(4)]; X, *_ = np.linalg.lstsq(A, f[2], rcond=None)
    maps.append({'n': n, 'o': o, 't1': t1, 't2': t2, 'X': X, 'res': float(np.abs(A @ X - f[2]).max() * 2048), 'P': Pp, 'uv': f[2]})
out = []; outer_kept = 0; outer_exact = True; classes = collections.Counter()
for k, cell in enumerate(cells):
    C8 = cell['C8']; Jd = np.linalg.det(np.array([C8[(1, 0, 0)] - C8[(0, 0, 0)], C8[(0, 1, 0)] - C8[(0, 0, 0)], C8[(0, 0, 1)] - C8[(0, 0, 0)]]))
    for Q, ax, sign, val in carve_cell(cell):
        Pq = np.array([tri(C8, *q) for q in Q]); Pq = Pq if Jd > 0 else Pq[::-1]
        n = np.cross(Pq[1] - Pq[0], Pq[2] - Pq[0]) + np.cross(Pq[2] - Pq[0], Pq[3] - Pq[0]); n /= np.linalg.norm(n)
        m = max((maps[f] for f in cell['faces']), key=lambda m: m['n'] @ n); q = Pq - np.outer((Pq - m['o']) @ m['n'], m['n'])
        uv = np.c_[(q - m['o']) @ m['t1'], (q - m['o']) @ m['t2'], np.ones(4)] @ m['X']
        if ax == 2 and sign > 0 and abs(val - 1) < 1e-12:                                  # outer skin: pieces of the old face, on its plane, UV0 = its affine map
            onplane = float(np.abs((Pq - m['o']) @ m['n']).max()); outer_exact &= bool(onplane < 1e-3 and m['n'] @ n > 0.99999); outer_kept += 1; FR['skinOffPlaneMaxCm'] = max(FR.get('skinOffPlaneMaxCm', 0.0), onplane)
            m.setdefault('skinArea', 0.0); m['skinArea'] += 0.5 * np.linalg.norm(np.cross(Pq[2] - Pq[0], Pq[3] - Pq[1]))
            cls = 'outer skin'
        else:
            gx = [frame(p) for p in Pq]; xs = [a[0] for a in gx]; ts = [a[1] for a in gx]; ds = [a[2] for a in gx]
            cls = 'inner face' if ax == 2 and sign < 0 and abs(val) < 1e-12 else 'edge / carved'
        classes[cls] += 1
        Pr = (Pq * [1, -1, 1])[::-1]; Nr = np.tile(n * [1, -1, 1], (4, 1)); out.append((Pr, Nr, uv[::-1], uv1_rule(Pr, raw_loop(Pr)), 0, (k, ax, sign, val), cls))


def uniq(rows):
    tab, idx = {}, []
    for rr in rows: kk = tuple(float(x) for x in rr); idx.append(tab.setdefault(kk, len(tab)))
    return np.array(list(tab.keys()), float), np.array(idx, np.int32)


Vt, vi = uniq(np.concatenate([f[0] for f in out])); pvi = vi.copy(); ends = np.cumsum([len(f[0]) for f in out]) - 1; pvi[ends] = -pvi[ends] - 1
seen = set(); edges = []; s0 = 0
for f in out:
    for i in range(4):
        a, b = int(vi[s0 + i]), int(vi[s0 + (i + 1) % 4]); kk = (min(a, b), max(a, b))
        if kk not in seen: seen.add(kk); edges.append(s0 + i)
    s0 += 4
Nt, ni = uniq(np.concatenate([f[1] for f in out])); U0t, u0i = uniq(np.concatenate([f[2] for f in out])); U1t, u1i = uniq(np.concatenate([f[3] for f in out]))
new = {'version': doc['version'], 'top': [K.clone(n_) for n_ in doc['top']], 'footId': doc['footId']}; g2 = [n_ for n_ in new['top'] if n_.name == 'Objects'][0].one('Geometry')
def put(node, t_, a_): node.props[0] = K.array(t_, np.asarray(a_).reshape(-1))
put(g2.one('Vertices'), 'd', Vt); put(g2.one('PolygonVertexIndex'), 'i', pvi); put(g2.one('Edges'), 'i', edges)
ln = g2.one('LayerElementNormal'); nik = [k for k in ln.kids if k.name == 'NormalsIndex']
if nik: put(ln.one('Normals'), 'd', Nt); put(nik[0], 'i', ni)
else: put(ln.one('Normals'), 'd', np.concatenate([f[1] for f in out]))
for nm_, (T_, I_) in ((b'UVMap', (U0t, u0i)), (b'UV1', (U1t, u1i))): L_ = uvl(g2, nm_); put(L_.one('UV'), 'd', T_); put(L_.one('UVIndex'), 'i', I_)
ob = K.write_bytes(new); dst = os.path.join(WORK, 'fbx', NAME + '.fbx'); open(dst, 'wb').write(ob)
A_ = K.read(dst); pa = dict(K.walk(doc['top'])); pb = dict(K.walk(A_['top'])); assert list(pa) == list(pb)
diff = sorted(p for p in pa if pa[p].props != pb[p].props)
back = faces_of([n_ for n_ in A_['top'] if n_.name == 'Objects'][0].one('Geometry')); assert len(back) == len(out)
for a_, b_ in zip(back, out):
    for i in range(4): assert np.array_equal(a_[i], b_[i])
def inside(C8, p):                                                   # invert the trilinear map numerically: parameters in [0, 1] = inside the old cell
    x = np.array([.5, .5, .5])
    for _ in range(30):
        f0 = tri(C8, *x) - p; Jm = np.array([(tri(C8, *(x + e)) - tri(C8, *(x - e))) / 2e-6 for e in np.eye(3) * 1e-6]).T; x = x - np.linalg.solve(Jm, f0)
    return bool((x >= -1e-6).all() and (x <= 1 + 1e-6).all())
contained = all(inside(cells[f[5][0]]['C8'], qq) for f in out for qq in UE(f[0]))
tri0 = sum(len(f[0]) - 2 for f in F); tri1 = sum(len(f[0]) - 2 for f in out)
# ---- topology / surface checks on the written geometry (UE frame)
def quad_area(Q): return 0.5 * float(np.linalg.norm(np.cross(Q[2] - Q[0], Q[3] - Q[1])))
skin = [abs(m['skinArea'] - quad_area(m['P'])) / quad_area(m['P']) for m in maps if 'skinArea' in m]
VU = UE(Vt); FQ = [vi[4 * i:4 * i + 4] for i in range(len(out))]
ec = collections.Counter()
for q in FQ:
    for i in range(4): a, b = int(q[i]), int(q[(i + 1) % 4]); ec[(min(a, b), max(a, b))] += 1
edge_use = collections.Counter(ec.values())
tj = 0
for (a, b) in ec:
    pa, pb = VU[a], VU[b]; d_ = pb - pa; L2 = d_ @ d_
    w = (VU - pa) @ d_ / L2; perp = np.linalg.norm(VU - pa - np.outer(w, d_), axis=1)
    tj += int(((w > 1e-6) & (w < 1 - 1e-6) & (perp < 1e-5)).sum())
def clip(poly, a, b):                                                  # Sutherland-Hodgman, keep the left of a->b (2D, CCW)
    res = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]; sp = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]); sq = (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        if sp >= 0: res.append(p)
        if (sp >= 0) != (sq >= 0): t_ = sp / (sp - sq); res.append((p[0] + t_ * (q[0] - p[0]), p[1] + t_ * (q[1] - p[1])))
    return res
def area2(poly): return 0.5 * abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly))))
PL = []
for q in FQ:
    Pq_ = VU[q]; n_ = np.cross(Pq_[2] - Pq_[0], Pq_[3] - Pq_[1]); n_ /= np.linalg.norm(n_); PL.append((n_, float(n_ @ Pq_[0]), Pq_))
cop = 0.0
for i in range(len(PL)):
    for j in range(i + 1, len(PL)):
        ni_, di_, Pi = PL[i]; nj_, dj_, Pj = PL[j]
        if abs(ni_ @ nj_) < 0.999999 or abs(di_ - (ni_ @ nj_) * dj_) > 1e-4: continue
        e1 = Pi[1] - Pi[0]; e1 /= np.linalg.norm(e1); e2 = np.cross(ni_, e1)
        A2 = [((p - Pi[0]) @ e1, (p - Pi[0]) @ e2) for p in Pi]; B2 = [((p - Pi[0]) @ e1, (p - Pi[0]) @ e2) for p in Pj]
        if (A2[1][0] - A2[0][0]) * (A2[2][1] - A2[0][1]) - (A2[1][1] - A2[0][1]) * (A2[2][0] - A2[0][0]) < 0: A2 = A2[::-1]
        if (B2[1][0] - B2[0][0]) * (B2[2][1] - B2[0][1]) - (B2[1][1] - B2[0][1]) * (B2[2][0] - B2[0][0]) < 0: B2 = B2[::-1]
        poly = B2
        for k_ in range(4):
            poly = clip(poly, A2[k_], A2[(k_ + 1) % 4])
            if not poly: break
        if poly: cop = max(cop, area2(poly))
OLDT = []
for f in F: Pp = UE(f[0]); OLDT += [(Pp[0], Pp[1], Pp[2]), (Pp[0], Pp[2], Pp[3])]          # the old surface as UE triangulates a quad (fan from corner 0)
def d_tri(p, a, b, c):
    ab, ac, ap = b - a, c - a, p - a; den = (ab @ ab) * (ac @ ac) - (ab @ ac) ** 2
    v = ((ac @ ac) * (ab @ ap) - (ab @ ac) * (ac @ ap)) / den; w = ((ab @ ab) * (ac @ ap) - (ab @ ac) * (ab @ ap)) / den
    if v >= -1e-9 and w >= -1e-9 and v + w <= 1 + 1e-9: n = np.cross(ab, ac); return abs(ap @ n) / np.linalg.norm(n)
    return 1e9
onsurf = [min(d_tri(p, *t) for t in OLDT) for p in VU]; onsurf = [x for x in onsurf if x < 0.1]
nonplan = max(abs((UE(f[0])[3] - UE(f[0])[0]) @ (np.cross(UE(f[0])[1] - UE(f[0])[0], UE(f[0])[2] - UE(f[0])[0]) / np.linalg.norm(np.cross(UE(f[0])[1] - UE(f[0])[0], UE(f[0])[2] - UE(f[0])[0])))) for f in F)
TOPO0 = {'sourceQuadNonPlanarityMaxCm': round(float(nonplan), 4), 'verticesOnOldSurface': len(onsurf), 'maxDistanceToOldTrianglesCm': round(float(max(onsurf)), 5)}
TOPO = {**TOPO0, 'edgeUseHistogram': {str(k): v for k, v in sorted(edge_use.items())}, 'tJunctionVertices': tj, 'maxCoplanarOverlapCm2': round(cop, 6), 'outerSkinAreaRelDiffMax': max(skin) if skin else None, 'outerSkinFacesCovered': len(skin)}
REP = {'source': {'path': SRCF, 'sha256': SRC_SHA}, 'fbx': dst, 'sha256': hashlib.sha256(ob).hexdigest(), 'triangles': [tri0, tri1], 'net': tri1 - tri0, 'cells': len(cells), 'frame': FR, 'params': P,
       'faceClasses': dict(classes), 'outerSkinQuads': outer_kept, 'outerSkinExact': outer_exact, 'uvSourceResidualTexel': round(max(m['res'] for m in maps), 4), 'uv1RuleOnSource': rule_ok, 'containedInOldSlab': contained,
       'changedNodes': diff, 'vertices': len(Vt), 'topology': TOPO}
json.dump(REP, open(os.path.join(WORK, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False, default=float)
print('P29_BUILD', REP['triangles'], REP['net'], 'outer', outer_kept, outer_exact, 'contained', contained, 'uv1', rule_ok, 'res', REP['uvSourceResidualTexel'], dict(classes), REP['sha256'][:12], TOPO)
if os.environ.get('P29_DEBUG'):
    for (a, b), cnt in ec.items():
        if cnt == 1: print('open edge', [round(v, 3) for v in frame(VU[a])], [round(v, 3) for v in frame(VU[b])])
    print('outer onplane max', max(float(np.abs((VU[q] - maps[0]['o']) @ maps[0]['n']).max()) for q in FQ[:0]) if False else '')
