# ART-WORLD-14 candidate-surface-p1 (Claude, MAIN577 main): fractured +X natural face of SM_W14_MotherRock, edited from the frozen candidate-foundation-p0 FBX
# (contract-locked source; its polygon order = the source triangle ids).
# Change domain (listed by source triangle id in the report): natural slot 0 triangles whose three corners all have X >= 0, minus the down-facing underside
# (face normal z < -0.45: never seen from the approach or berth cameras) and minus every triangle whose box comes
# within 15 m of an installed row (rock-to-rock joins 005/006/007/015/019, decks 008/009 and all equipment) - those contact zones are protected. Edges shared
# with any triangle outside the domain are never split and their vertices never move ("boundary locked"); every out-of-domain triangle keeps its exact source
# corners and normals (slot 0 outside the domain only gets the new metric UV0; slot 1 cut faces keep everything, UV0 included).
# Inside the domain: interior edges longer than L are split (red-green, at most 5 rounds; L = the smallest that fits the 16000-triangle budget), then every vertex moves
# INWARD along its source smooth normal by delta = taper * min(facet + faults, 9 m), taper = 0 on the locked boundary rising to 1 over 40 m:
#   facets = Voronoi cells (~70 m seeds); each cell is planed toward a plane tilted 10-22 deg off the local surface and sunk 1-3 m, at most 4 m (block faces / breaks);
#   faults = one family of 7 planes crossing the +X face (common strike, dip 60 +- 15 deg); the far side of each recedes 4-8 m over a 3 m ramp, fading out laterally.
# Normals: smooth within each (cell, fault side) region, split between regions (crisp fracture edges), the source normal on locked vertices.
# UV0 (slot 0, all of it): metric planar projection, 40 m per tile of the new 2048 T_W14_RockFace set (51.2 px/m); each domain region gets its own random
# offset and at most +-7 deg of rotation, so the strata keep one direction across the face (seams sit on the crisp region edges, tiling broken up); outside the domain,
# one cylindrical projection about the vertical axis (r 250 m) at the same scale (near-horizontal faces |n.z| > 0.5: plan projection), so no per-triangle axis switching.
# Slot 0 is renamed MI_W14_RockFace (private MI); slot 1 stays MI_W11_CutFace (shared, unchanged).
# Usage: python s5_build.py <m1 dir> <out dir>
import sys, os, json, hashlib, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
M1, OUT = sys.argv[1:3]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-surface-readability-main577.json'); CT = jl(CONP)
for s in CT['sources']:
    if s['path'].endswith(('.fbx', '.json', '.py')) and 'Content' not in s['path'] and 'ArtContracts' not in s['path'] and 'Surface577' not in s['path']: assert sha(s['path']) == s['sha256'], s['path']
SRC = {os.path.basename(s['path']): s['path'] for s in CT['sources']}; PAD = jl(SRC['runtime-pad.json']); PROT = jl(SRC['protection.json']); ENV = jl(SRC['environment571.json'])
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-backup-p0')); import b4_gaps as G
SCN, ROWS, GEO = G.load(M1)
FBXP = CT['main']['mesh']['path']; assert sha(FBXP) == CT['main']['mesh']['sha256']
OLDREP = jl(os.path.join(os.path.dirname(os.path.dirname(FBXP)), 'reports', 'build-report.json'))
# ------------------------------------------------------------------ read the source FBX (raw = (UE.y, UE.x, UE.z))
geom = lambda doc: [x for x in [nd for nd in doc['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
DOC = K.read(FBXP); g0 = geom(DOC); arr = lambda nd: K.value(nd.props[0])
VR = arr(g0.one('Vertices')).reshape(-1, 3); PVI = arr(g0.one('PolygonVertexIndex')); assert len(PVI) % 3 == 0 and np.all(PVI[2::3] < 0) and np.all(PVI[0::3] >= 0) and np.all(PVI[1::3] >= 0)
IDX = PVI.copy(); IDX[2::3] = -IDX[2::3] - 1; IDX = IDX.reshape(-1, 3)
ln0 = g0.one('LayerElementNormal'); NR = arr(ln0.one('Normals')).reshape(-1, 3)[arr(ln0.one('NormalsIndex'))].reshape(-1, 3, 3)
lu0 = g0.one('LayerElementUV'); UV0 = arr(lu0.one('UV')).reshape(-1, 2)[arr(lu0.one('UVIndex'))].reshape(-1, 3, 2)
MAT0 = arr(g0.one('LayerElementMaterial').one('Materials')); SM0 = arr(g0.one('LayerElementSmoothing').one('Smoothing'))
NF = len(IDX); assert NF == OLDREP['mesh']['triangles'] and int((MAT0 == 0).sum()) == OLDREP['mesh']['slotTriangles']['MI_W13_RockMass']
SW = [1, 0, 2]; PU = VR[:, SW]                                                                       # UE positions of the source vertex table (exact swizzle)
TR0 = PU[IDX]; N0C = NR[:, :, SW]                                                                     # source triangles / corner normals in UE
fn0 = np.cross(TR0[:, 1] - TR0[:, 0], TR0[:, 2] - TR0[:, 0]); out0 = np.einsum('ij,ij->i', fn0, N0C.mean(1)) > 0   # UE winding agrees with the normal?
IDXU = np.where(out0[:, None], IDX, IDX[:, [0, 2, 1]]); N0U = np.where(out0[:, None, None], N0C, N0C[:, [0, 2, 1]]); UVU = np.where(out0[:, None, None], UV0, UV0[:, [0, 2, 1]])
fnU = np.cross(PU[IDXU][:, 1] - PU[IDXU][:, 0], PU[IDXU][:, 2] - PU[IDXU][:, 0]); assert np.all(np.einsum('ij,ij->i', fnU, N0U.mean(1)) > 0)
VN0 = np.zeros_like(PU); VN0c = np.zeros(len(PU))                                                     # per-vertex smooth natural normal (source slot 0 corners agree)
for f in np.where(MAT0 == 0)[0]:
    for i in range(3): VN0[IDXU[f, i]] += N0U[f, i]; VN0c[IDXU[f, i]] += 1
VN0 = np.where(VN0c[:, None] > 0, VN0 / np.maximum(np.linalg.norm(VN0, axis=1, keepdims=True), 1e-12), 0)
# ------------------------------------------------------------------ change domain
PROTECT_M = 1500.0
rowbox = {k: (T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)) for k, T in GEO.items()}
tlo, thi = TR0.min(1), TR0.max(1)
fz0 = (fn0 / np.linalg.norm(fn0, axis=1, keepdims=True))[:, 2] * np.where(out0, 1, -1)
cand = (MAT0 == 0) & np.all(TR0[:, :, 0] >= 0, 1); under = cand & (fz0 < -0.45); cand &= ~under                          # down-facing underside: never seen from the approach / berth
excl = {}
dom = cand.copy()
for k, (lo, hi) in rowbox.items():
    hit = cand & np.all(tlo <= hi + PROTECT_M, 1) & np.all(thi >= lo - PROTECT_M, 1)
    if hit.any(): excl[k] = int(hit.sum()); dom &= ~hit
DOM = np.where(dom)[0]
# ------------------------------------------------------------------ refinement (red-green, interior edges only)
P = [p for p in PU.astype(float)]; NV = [n for n in VN0]; LOCK = set()
tris = [list(map(int, t)) for t in IDXU]; isdom = [bool(d) for d in dom]; srcid = list(range(NF))
def edge_owner(tris, isdom):
    own = {}
    for f, t in enumerate(tris):
        for i in range(3): k = (min(t[i], t[(i + 1) % 3]), max(t[i], t[(i + 1) % 3])); own.setdefault(k, []).append(isdom[f])
    return own
own = edge_owner(tris, isdom)
for k, v in own.items():
    if not all(v) and any(v): LOCK.update(k)                                                         # vertices on the domain border never move
def refine(L, rounds=5):                                                                          # capped: a triangle holding a long LOCKED edge would otherwise
    Pp, Nn, tt, dd, ss = [p.copy() for p in P], [n.copy() for n in NV], [t[:] for t in tris], isdom[:], srcid[:]   # be split forever toward it
    for _ in range(rounds):
        own = edge_owner(tt, dd); mid = {}
        for f, t in enumerate(tt):
            if not dd[f]: continue
            for i in range(3):
                a, b = t[i], t[(i + 1) % 3]; k = (min(a, b), max(a, b))
                if k in mid or not all(own[k]): continue
                if np.linalg.norm(Pp[a] - Pp[b]) > L:
                    mid[k] = len(Pp); Pp.append((Pp[a] + Pp[b]) / 2); n = Nn[a] + Nn[b]; Nn.append(n / max(np.linalg.norm(n), 1e-12))
        if not mid: break
        nt, nd, ns = [], [], []
        for f, t in enumerate(tt):
            a, b, c = t; m = [mid.get((min(x, y), max(x, y))) for x, y in ((a, b), (b, c), (c, a))]
            if not dd[f] or all(x is None for x in m): nt.append(t); nd.append(dd[f]); ns.append(ss[f]); continue
            mab, mbc, mca = m; kids = []
            if mab is not None and mbc is not None and mca is not None: kids = [[a, mab, mca], [mab, b, mbc], [mca, mbc, c], [mab, mbc, mca]]
            elif sum(x is not None for x in m) == 1:
                if mab is not None: kids = [[a, mab, c], [mab, b, c]]
                elif mbc is not None: kids = [[a, b, mbc], [a, mbc, c]]
                else: kids = [[a, b, mca], [mca, b, c]]
            else:
                if mca is None: kids = [[mab, b, mbc]] + ([[a, mab, mbc], [a, mbc, c]] if np.linalg.norm(Pp[a] - Pp[mbc]) < np.linalg.norm(Pp[mab] - Pp[c]) else [[a, mab, c], [mab, mbc, c]])
                elif mab is None: kids = [[mbc, c, mca]] + ([[a, b, mbc], [a, mbc, mca]] if np.linalg.norm(Pp[a] - Pp[mbc]) < np.linalg.norm(Pp[b] - Pp[mca]) else [[a, b, mca], [b, mbc, mca]])
                else: kids = [[a, mab, mca]] + ([[mab, b, c], [mab, c, mca]] if np.linalg.norm(Pp[mab] - Pp[c]) < np.linalg.norm(Pp[b] - Pp[mca]) else [[mab, b, mca], [b, c, mca]])
            for k_ in kids: nt.append(k_); nd.append(True); ns.append(ss[f])
        tt, dd, ss = nt, nd, ns
    return Pp, Nn, tt, dd, ss
BUDGET = CT['main']['geometry']['budget']['lod0TrianglesMax'] - 200
for L in (3000.0, 2700.0, 2500.0, 2300.0, 2100.0, 1900.0, 1750.0, 1600.0, 1450.0, 1300.0, 1200.0, 1100.0, 1000.0):
    r = refine(L)
    if len(r[2]) > BUDGET: break
    best = (L, r)
LSEL, (P, NV, tris, isdom, srcid) = best; P = np.array(P); NV = np.array(NV); T = np.array(tris); D = np.array(isdom); S_ID = np.array(srcid)
print('REFINE L', LSEL, 'tris', len(T), 'domain tris', int(D.sum()), 'src domain', len(DOM))
# ------------------------------------------------------------------ inward displacement
rng = np.random.default_rng(577)
dv = np.unique(T[D].reshape(-1)); mov = np.array([v not in LOCK for v in dv]); MV = dv[mov]; LK = np.array(sorted(LOCK))
P0 = P.copy()
def nearest_dist(A, B):
    out = np.empty(len(A))
    for i in range(0, len(A), 512): d = np.linalg.norm(A[i:i + 512, None, :] - B[None, :, :], axis=2); out[i:i + 512] = d.min(1)
    return out
taper = np.zeros(len(P)); dl = nearest_dist(P[MV], P[LK]); u = np.clip(dl / 4000.0, 0, 1); taper[MV] = u * u * (3 - 2 * u)
# facets
order = rng.permutation(MV); seeds = []
for v in order:
    if all(np.linalg.norm(P[v] - P[s]) > 7000.0 for s in seeds): seeds.append(v)
SEED = P[np.array(seeds)]
cell = np.full(len(P), -1); cell[dv] = np.argmin(np.linalg.norm(P[dv][:, None, :] - SEED[None], axis=2), 1)
facet = np.zeros(len(P)); PLANES = []
for c in range(len(seeds)):
    vs = dv[cell[dv] == c]; q = P[vs].mean(0); ns = NV[vs].mean(0); ns /= np.linalg.norm(ns)
    ax = np.cross(ns, rng.normal(size=3)); ax /= np.linalg.norm(ax); ang = math.radians(rng.uniform(10, 22))
    npl = ns * math.cos(ang) + np.cross(ax, ns) * math.sin(ang) + ax * (ax @ ns) * (1 - math.cos(ang)); npl /= np.linalg.norm(npl)
    q0 = q - ns * rng.uniform(100.0, 300.0); PLANES.append({'cell': c, 'seed': P[seeds[c]].round(1).tolist(), 'normal': npl.round(4).tolist(), 'sinkCm': round(float((q - q0) @ ns), 1), 'tiltDeg': round(math.degrees(ang), 1)})
    h = (P[vs] - q0) @ npl; facet[vs] = np.minimum(np.maximum(0, h) / np.maximum(NV[vs] @ npl, 0.5), 400.0)   # planed toward the cell plane, at most 4 m
# faults
front = MV[NV[MV, 0] > 0.5]; FAULTS = []
for k in range(7):                                                                                      # one fault family: common strike, dip ~60 deg +- 15
    c0 = P[rng.choice(front)]; th = math.radians(60.0 + rng.uniform(-15, 15)); nf = np.array([rng.uniform(-0.2, 0.2), math.cos(th), math.sin(th)]); nf /= np.linalg.norm(nf)
    FAULTS.append({'point': c0.round(1).tolist(), 'normal': nf.round(4).tolist(), 'offsetCm': round(float(rng.uniform(400, 800)), 1), 'fadeRadiusCm': round(float(rng.uniform(15000, 25000)), 1)})
fault = np.zeros(len(P)); side = np.zeros((len(P), len(FAULTS)), bool)
for k, fl in enumerate(FAULTS):
    c0, nf = np.array(fl['point']), np.array(fl['normal']); sd = (P[dv] - c0) @ nf; lat = np.linalg.norm((P[dv] - c0) - np.outer(sd, nf), axis=1)
    ramp = np.clip(sd / 300.0, 0, 1); fade = np.clip(1 - (lat - 0.6 * fl['fadeRadiusCm']) / (0.4 * fl['fadeRadiusCm']), 0, 1)
    fault[dv] += fl['offsetCm'] * ramp * ramp * (3 - 2 * ramp) * fade; side[dv, k] = sd > 150.0
delta = taper * np.minimum(facet + fault, 900.0)
RAD = np.full(len(P), 1e9)                                                                              # local radius of curvature: offsetting along normals deeper than
for t_ in T[D]:                                                                                         # it folds the surface (thin rim-lip bands), so cap at half of it
    for i in range(3):
        a, b = t_[i], t_[(i + 1) % 3]; ang = math.acos(min(1.0, max(-1.0, float(NV[a] @ NV[b])))); r_ = float(np.linalg.norm(P0[a] - P0[b])) / max(ang, 1e-3)
        RAD[a] = min(RAD[a], r_); RAD[b] = min(RAD[b], r_)
capped = int((delta > 0.5 * RAD).sum()); delta = np.minimum(delta, 0.5 * RAD)
def facedots(dl):
    Q = P0 - NV * dl[:, None]; TT = Q[T[D]]; nn = np.cross(TT[:, 1] - TT[:, 0], TT[:, 2] - TT[:, 0]); nn /= np.linalg.norm(nn, axis=1, keepdims=True); return np.einsum('ij,ij->i', nn, NV[T[D]].mean(1))
NB = {}
for t_ in T[D]:
    for i in range(3): NB.setdefault(t_[i], set()).update((t_[(i + 1) % 3], t_[(i + 2) % 3]))
FREE = np.array([v for v in NB if v not in LOCK]); NBL = [np.array(sorted(NB[v])) for v in FREE]
def smooth(dl, n_):                                                                                     # Laplacian smoothing of the offsets (locked stay 0): the caps
    for _ in range(n_): dl[FREE] = 0.5 * dl[FREE] + 0.5 * np.array([dl[nb].mean() for nb in NBL])       # and fold fixes act per vertex and would leave a jittered mosaic
    return dl
relax = 0; delta = smooth(delta, 3)
for it in range(20):                                                                                    # any remaining fold: shrink its corners' offsets, re-smooth
    bad = facedots(delta) < 0.3
    if not bad.any(): break
    vs = np.unique(T[D][bad].reshape(-1)); delta[vs] *= 0.6; relax += len(vs); delta = smooth(delta, 1)
P = P0 - NV * delta[:, None]
assert np.all(delta[LK] == 0)
# ------------------------------------------------------------------ regions, normals
TRN = P[T]; fnn = np.cross(TRN[:, 1] - TRN[:, 0], TRN[:, 2] - TRN[:, 0]); ar = np.linalg.norm(fnn, axis=1); assert ar.min() > 1.0, ar.min(); fnn /= ar[:, None]
cen = TRN.mean(1); creg = np.full(len(T), -1)
dt = np.where(D)[0]; cc = np.argmin(np.linalg.norm(cen[dt][:, None, :] - SEED[None], axis=2), 1)
sig = np.array([[((c - np.array(fl['point'])) @ np.array(fl['normal'])) > 150.0 for fl in FAULTS] for c in cen[dt]])
scarp = np.array([np.ptp(fault[T[f]]) > 150.0 for f in dt])
keys = {}
for j, f in enumerate(dt): key = (int(cc[j]),) + tuple(bool(x) for x in sig[j]); creg[f] = keys.setdefault(key, len(keys))   # ramp triangles join the side of their centroid
NC = np.zeros((len(T), 3, 3)); VC = np.zeros((len(T), 3, 3))
outside = np.where(~D)[0]
for f in outside: NC[f] = N0U[S_ID[f]]                                                               # source corner normals, unchanged
acc = {}
for f in dt:
    for i in range(3): acc.setdefault((creg[f], T[f, i]), np.zeros(3)); acc[(creg[f], T[f, i])] += fnn[f] * ar[f]
for f in dt:
    for i in range(3):
        v = T[f, i]
        if v in LOCK: NC[f, i] = VN0[v] if VN0c[v] > 0 else fnn[f]
        else: n = acc[(creg[f], v)]; NC[f, i] = n / np.linalg.norm(n)
fdot = np.array([fnn[f] @ NV[T[f]].mean(0) for f in dt]); flip_min = float(fdot.min()); flip_n = int((fdot < 0.2).sum())
# ------------------------------------------------------------------ UV0
TILE = 4000.0; SLOTN = np.where(D, 0, MAT0[S_ID]); UV = np.zeros((len(T), 3, 2))
for f in outside:
    if MAT0[S_ID[f]] == 1: UV[f] = UVU[S_ID[f]]                                                       # cut faces keep the source UV0 exactly
    else:                                                                                              # outside the domain: one cylindrical mapping about the rock's
        th = np.arctan2(TRN[f][:, 1] + 1000.0, TRN[f][:, 0]); th = np.where(th - th[0] > math.pi, th - 2 * math.pi, np.where(th - th[0] < -math.pi, th + 2 * math.pi, th))   # vertical axis
        UV[f] = np.stack([th * 25000.0 / TILE, TRN[f][:, 2] / TILE], 1)                                 # (no per-triangle axis switching: no mosaic; seam only at -X)
        if abs(fnn[f][2]) > 0.5: UV[f] = np.stack([TRN[f][:, 0] / TILE, TRN[f][:, 1] / TILE], 1)        # near-horizontal faces: plan projection (a cylinder would stretch them and flip tangents)
rbasis = {}
for f in dt:
    r_ = creg[f]
    if r_ not in rbasis:
        sel = dt[creg[dt] == r_]; n = (fnn[sel] * ar[sel][:, None]).sum(0); n /= np.linalg.norm(n); z = np.array([0, 0, 1.0]) - n * n[2]
        if np.linalg.norm(z) < 0.2: z = np.array([1.0, 0, 0]) - n * n[0]
        v_ = z / np.linalg.norm(z); u_ = np.cross(v_, n); a = rng.uniform(-0.12, 0.12); u2, v2 = u_ * math.cos(a) + v_ * math.sin(a), -u_ * math.sin(a) + v_ * math.cos(a); rbasis[r_] = (u2, v2, rng.uniform(0, 1, 2))
    u2, v2, o = rbasis[r_]; UV[f] = np.stack([TRN[f] @ u2 / TILE + o[0], TRN[f] @ v2 / TILE + o[1]], 1)
for f in range(len(T)):                                                                                # keep UVs near the origin (float precision)
    if SLOTN[f] == 0: UV[f] -= np.floor(UV[f].min(0))
# ------------------------------------------------------------------ manifold / identity / inward checks
E = {}
for t in T:
    for i in range(3): k = (min(t[i], t[(i + 1) % 3]), max(t[i], t[(i + 1) % 3])); E[k] = E.get(k, 0) + 1
open_edges = sum(1 for v in E.values() if v != 2)
ident = all(np.array_equal(P[T[f]], PU[IDXU[S_ID[f]]]) for f in outside) and len(outside) == NF - len(DOM)
moved = int((delta > 0).sum()); lo_b, hi_b = P.min(0), P.max(0); OB = np.array(OLDREP['mesh']['boundsCm'])
def vol(TT): return float(np.einsum('ij,ij->i', TT[:, 0], np.cross(TT[:, 1], TT[:, 2])).sum() / 6)
def inside_src(Q):
    res = []
    for q in Q: h, _ = G.seg_hits_tri(q, q + np.array([0.013, 0.017, 1e7]), TR0); res.append(int(h.sum()) % 2 == 1)
    return np.array(res)
mvd = np.where(delta > 50.0)[0]; ins = inside_src(P[mvd]); print('INWARD', int(ins.sum()), '/', len(mvd))
CHK = {'openEdges': open_edges, 'outsideTrianglesIdentical': bool(ident), 'outsideTriangles': int(len(outside)), 'lockedBoundaryVertices': len(LOCK), 'movedVertices': moved,
       'maxInwardCm': round(float(delta.max()), 1), 'curvatureCappedVertices': capped, 'foldRelaxedVertexSteps': relax, 'meanInwardCmMoved': round(float(delta[delta > 0].mean()), 1), 'movedPointsInsideSourceVolume': '%d / %d (moved > 50 cm)' % (int(ins.sum()), len(mvd)),
       'minFaceNormalDotSourceNormal': round(flip_min, 4), 'facesBelow0p2': flip_n, 'boundsCm': [lo_b.round(1).tolist(), hi_b.round(1).tolist()], 'sourceBoundsCm': OB.tolist(),
       'boundsInsideSource': bool(np.all(lo_b >= OB[0] - 0.1) and np.all(hi_b <= OB[1] + 0.1)), 'volumeM3': round(vol(TRN) / 1e6, 1), 'sourceVolumeM3': OLDREP['mesh']['volumeM3']}
assert open_edges == 0 and ident and ins.all() and flip_min > 0.2 and CHK['boundsInsideSource'] and len(T) <= CT['main']['geometry']['budget']['lod0TrianglesMax'], CHK
# ------------------------------------------------------------------ FBX: the source file is the template (same nodes / transform); geometry arrays replaced, slot 0 renamed
def tangent_corners(Vc, uv, Nc):
    n = len(Vc) // 3; Pp = Vc.reshape(n, 3, 3); U = uv.reshape(n, 3, 2); e1 = Pp[:, 1] - Pp[:, 0]; e2 = Pp[:, 2] - Pp[:, 0]; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(np.abs(r) < 1e-20, 1e-20, r); Tt = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]; Bv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
    Nn = Nc.reshape(n, 3, 3); Tc = np.repeat(Tt[:, None], 3, 1); Tc = Tc - (Tc * Nn).sum(-1, keepdims=True) * Nn; Tc /= np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20)
    sgn = np.sign((np.cross(Nn, Tc) * np.repeat(Bv[:, None], 3, 1)).sum(-1)); sgn[sgn == 0] = 1; return Tc.reshape(-1, 3), (np.cross(Nn, Tc) * sgn[..., None]).reshape(-1, 3)
def uniq(rows, dec=6):
    tab, ix = {}, []
    for r_ in np.asarray(rows).round(dec): k = tuple(float(x) for x in r_); ix.append(tab.setdefault(k, len(tab)))
    return np.array(list(tab.keys()), float), np.array(ix, np.int32)
put = lambda nd, t, a: nd.props.__setitem__(0, K.array(t, np.asarray(a).reshape(-1)))
NAME = 'SM_W14_MotherRock'; new = {'version': DOC['version'], 'top': [K.clone(nd) for nd in DOC['top']], 'footId': DOC['footId']}
for _, nd in K.walk(new['top']):
    for i, pr in enumerate(nd.props):
        if chr(pr[0]) == 'S':
            v = K.value(pr); w = v.replace(b'MI_W13_RockMass', b'MI_W14_RockFace')
            if w != v: nd.props[i] = K.string(w)
mats = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in [t for t in new['top'] if t.name == 'Objects'][0].kids if x.name == 'Material']; assert mats == ['MI_W14_RockFace', 'MI_W11_CutFace'], mats
RAW = TRN[:, :, SW].copy(); NRAW = NC[:, :, SW].copy(); U2 = UV.copy()
for f in range(len(RAW)):
    if np.cross(RAW[f, 1] - RAW[f, 0], RAW[f, 2] - RAW[f, 0]) @ NRAW[f].mean(0) < 0: RAW[f, [1, 2]] = RAW[f, [2, 1]]; U2[f, [1, 2]] = U2[f, [2, 1]]; NRAW[f, [1, 2]] = NRAW[f, [2, 1]]
Vt, vi = uniq(RAW.reshape(-1, 3), 9); pvi = vi.copy(); pvi[2::3] = -pvi[2::3] - 1; seen, edges = set(), []
for f in range(len(RAW)):
    for i in range(3):
        a, b = int(vi[3 * f + i]), int(vi[3 * f + (i + 1) % 3]); kk = (min(a, b), max(a, b))
        if kk not in seen: seen.add(kk); edges.append(3 * f + i)
Nt, ni = uniq(NRAW.reshape(-1, 3)); Ut, ui = uniq(U2.reshape(-1, 2), 9); TA, BA = tangent_corners(RAW.reshape(-1, 3), U2.reshape(-1, 2), NRAW.reshape(-1, 3)); g2 = geom(new)
put(g2.one('Vertices'), 'd', Vt); put(g2.one('PolygonVertexIndex'), 'i', pvi); put(g2.one('Edges'), 'i', np.array(edges, np.int32))
put(g2.one('LayerElementSmoothing').one('Smoothing'), 'i', np.where(SLOTN == 1, 0, 1).astype(np.int32)); ln = g2.one('LayerElementNormal'); put(ln.one('Normals'), 'd', Nt); put(ln.one('NormalsIndex'), 'i', ni)
put(g2.one('LayerElementUV').one('UV'), 'd', Ut); put(g2.one('LayerElementUV').one('UVIndex'), 'i', ui); put(g2.one('LayerElementTangent').one('Tangents'), 'd', TA); put(g2.one('LayerElementBinormal').one('Binormals'), 'd', BA)
put(g2.one('LayerElementMaterial').one('Materials'), 'i', SLOTN.astype(np.int32))
data = K.write_bytes(new); open(os.path.join(OUT, 'fbx', NAME + '.fbx'), 'wb').write(data)
# raw corners of untouched triangles must equal the source raw corners bit for bit
rawmap = {tuple(r): i for i, r in enumerate(Vt)}; bad = 0
for f in outside:
    if sorted(map(tuple, RAW[f])) != sorted(map(tuple, VR[IDX[S_ID[f]]])): bad += 1
assert bad == 0, bad
# ------------------------------------------------------------------ protection / installed rows (same rules as f4_build)
def box_tris(a, b):
    W = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]); Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([[W[q[0]], W[q[i]], W[q[i + 1]]] for q in Q for i in (1, 2)])
def near(TT, lo, hi, m): l2, h2_ = TT.min(1), TT.max(1); return np.all(l2 <= hi + m, 1) & np.all(h2_ >= lo - m, 1)
def inside_new(Q):
    res = []
    for q in Q: h, _ = G.seg_hits_tri(q, q + np.array([0.013, 0.017, 1e7]), TRN); res.append(int(h.sum()) % 2 == 1)
    return np.array(res)
boxes = {}
for k, bb in list(PROT['originalKeepClearCm'].items()) + [('runtimePad', {'min': PAD['boundsCm'][0], 'max': PAD['boundsCm'][1]})]:
    a, b = np.array(bb['min'], float), np.array(bb['max'], float); vin = int(np.all((P >= a) & (P <= b), 1).sum()); sub = TRN[near(TRN, a, b, 3000)]
    d = G.mesh_dist(sub, box_tris(a, b))[0] if len(sub) else 1e9; boxes[k] = {'verticesInside': vin, 'minDistToBoxSurfaceCm': round(d, 2), 'boxInsideRock': bool(inside_new([(a + b) / 2])[0]),
                                                                    'sourceMinDistCm': OLDREP['protection'].get(k, {}).get('minDistToBoxSurfaceCm')}
    assert vin == 0 and d > 0 and not boxes[k]['boxInsideRock'], (k, boxes[k])
OLDROWS = {r['row']: r for r in OLDREP['installedRows']}; rows = []
for iid, TT in GEO.items():
    lo, hi = TT.reshape(-1, 3).min(0), TT.reshape(-1, 3).max(0); sub = TRN[near(TRN, lo, hi, 5000)]
    if not len(sub): rows.append({'row': iid, 'kind': 'clear', 'minDistCm': '> 5000', 'source': OLDROWS[iid]['kind']}); continue
    d = G.mesh_dist(sub, TT)[0]; Vr = np.unique(TT.reshape(-1, 3).round(3), axis=0); nin = int(np.sum(inside_new(Vr[np.all((Vr >= lo_b) & (Vr <= hi_b), 1)]))) if d >= 0 else -1
    old = OLDROWS[iid]; same = (d == old['minDistCm'] or (isinstance(old['minDistCm'], (int, float)) and abs(d - old['minDistCm']) < 0.01)) and nin == old.get('rowVerticesInsideRock', 0)
    rows.append({'row': iid, 'kind': old['kind'], 'minDistCm': round(d, 2), 'rowVerticesInsideRock': nin, 'unchangedFromSource': bool(same)})
    assert same, (iid, d, nin, old)
# ------------------------------------------------------------------ report + render data
def ranges(ids):
    out, s = [], None
    for i in list(ids) + [None]:
        if s is None: s = p = i; continue
        if i is not None and i == p + 1: p = i; continue
        out.append([int(s), int(p)] if p != s else [int(s)]); s = p = i
    return out
REP = {'schema': 's5-build/1', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'source': {'path': rel(FBXP), 'sha256': sha(FBXP)},
       'mesh': {'name': NAME, 'fbx': 'fbx/%s.fbx' % NAME, 'sha256': hashlib.sha256(data).hexdigest(), 'triangles': int(len(T)), 'vertices': int(len(Vt)), 'slots': mats,
                'slotTriangles': {'MI_W14_RockFace': int((SLOTN == 0).sum()), 'MI_W11_CutFace': int((SLOTN == 1).sum())}},
       'domain': {'rule': 'source slot 0 (natural) with all three corners X >= 0, minus triangles whose box is within %.0f m of an installed row' % (PROTECT_M / 100), 'sourceTriangleIds': ranges(DOM),
                  'sourceTriangles': int(len(DOM)), 'candidateTriangles': int(len(cand.nonzero()[0])), 'excludedNearRows': excl, 'excludedUndersideDownFacing': int(under.sum()), 'refineMaxEdgeCm': LSEL, 'newTriangles': int(D.sum()),
                  'facets': len(PLANES), 'faults': FAULTS, 'facetPlanes': PLANES, 'regions': len(keys), 'scarpTriangles': int(scarp.sum())},
       'surfaceScale': {'naturalTileM': TILE / 100, 'naturalPxPerM': round(2048 / (TILE / 100), 2), 'cutTileM': 16.0, 'cutPxPerM': 128.0, 'cutUv0': 'source UV0 kept exactly (MI_W11_CutFace unchanged)'},
       'checks': CHK, 'protection': boxes, 'installedRows': rows}
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
np.savez_compressed(os.path.join(OUT, 'candidate-render.npz'), tris=TRN, uv=UV, nrm=NC, slot=SLOTN, region=creg, dom=D)
np.savez_compressed(os.path.join(OUT, 'source-render.npz'), tris=PU[IDXU], uv=UVU, nrm=N0U, slot=MAT0)
print('S5_BUILD', REP['mesh']['triangles'], REP['mesh']['slotTriangles'], 'domain', len(DOM), '->', int(D.sum()), 'regions', len(keys), json.dumps(CHK))
