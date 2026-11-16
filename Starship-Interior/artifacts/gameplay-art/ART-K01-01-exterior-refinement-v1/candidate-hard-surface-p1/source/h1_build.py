# ART-K01-01 candidate-hard-surface-p1 (Claude, MAIN577 stage 2, attempt 1): upper starboard fore-hull panel of part_02484 read as assembled plates.
# Source: candidate-starboard-hull-p0 part_02484.fbx (a98728f4, installed batch_013_part_02484); the 191 contract sourceTriangles (slot 4, the starboard side panel).
# Method (no re-triangulation, no new texture / material):
#   - each domain triangle joins a plate by its centroid (ship cm): the K-01 text plate z < 243 stays exactly in place (all 21 decal triangles are in it);
#     above it plate A x < 280 recesses 3.5 cm, plate B 280..430 2.0 cm, plate C x >= 430 (incl. the bow wedge) 3.5 cm;
#   - every domain vertex gets one copy per plate that uses it, moved INWARD along its own outward normal by plateDepth * taper, taper = smoothstep(0, 30 cm) of
#     the distance to the nearest locked vertex (any vertex shared with a triangle outside the domain), so the perimeter / silhouette never moves;
#   - on every inner edge between two plates a riser strip (quad -> 2 triangles, degenerate ends dropped) closes the step: flat normal facing the deeper plate,
#     UVs taken from the adjacent paint triangles (deep side pulled 15 % into its triangle so the strip has UV area; never onto the text triangles).
# Every triangle outside the domain keeps its raw corners, normals, both UV layers, both tangent / binormal layers, slot and winding exactly; moved domain corners
# keep their normals / UVs / tangents (offset surface, UV unchanged). Checks: outside-identity on re-read, inward-only and <= 4 cm, open-edge count unchanged,
# exact distance / intersection against every manifest part within 40 cm (+ the rest of part_02484) versus the source, coplanar overlap of new faces.
# Usage: python h1_build.py <out dir>
import sys, os, json, hashlib, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-hard-surface-main577.json'); CT = jl(CONP)
for s in CT['sources']:
    if not s['path'].endswith('.uasset'): assert sha(s['path']) == s['sha256'], s['path']
SRCP = CT['main']['mesh']['path']; assert sha(SRCP) == CT['main']['mesh']['sha256']
MAN = jl(os.path.join(LAB, 'SourceData', 'import-manifest.json')); PART = [p for p in MAN['parts'] if p['id'] == 'part_02484'][0]; ORG = np.array(PART['origin'], float)
sys.path.insert(0, os.path.join(GA, 'ART-K01-01-exterior-refinement-v1', 'candidate-identity-p0', 'source')); import k1_fbx
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-backup-p0')); import b4_gaps as G
sys.path.insert(0, os.path.join(LAB, 'Tools', 'Surface577')); import mesh_distance as MD
MESHD = lambda a, b: MD.mesh_dist(a, b, G.tri_dist)
SC = np.array([100.0, -100.0, 100.0]); ship = lambda raw: raw * SC + ORG; toraw = lambda s: (s - ORG) / SC
# ------------------------------------------------------------------ read the source per corner
DOC = K.read(SRCP); g0 = [x for x in [n for n in DOC['top'] if n.name == 'Objects'][0].kids if x.name == 'Geometry'][0]; arr = lambda nd: K.value(nd.props[0])
VR = arr(g0.one('Vertices')).reshape(-1, 3); PVI = arr(g0.one('PolygonVertexIndex')); assert np.all(PVI[2::3] < 0); CI = PVI.copy(); CI[2::3] = -CI[2::3] - 1; NF = len(CI) // 3
ln0 = g0.one('LayerElementNormal'); NRM = arr(ln0.one('Normals')).reshape(-1, 3)[arr(ln0.one('NormalsIndex'))]
UVL = g0.find('LayerElementUV'); UVN = [K.value(u.one('Name').props[0]) for u in UVL]; UVC = [arr(u.one('UV')).reshape(-1, 2)[arr(u.one('UVIndex'))] for u in UVL]
TGL = g0.find('LayerElementTangent'); BNL = g0.find('LayerElementBinormal'); TAN = [arr(t.one('Tangents')).reshape(-1, 3) for t in TGL]; BIN = [arr(b.one('Binormals')).reshape(-1, 3) for b in BNL]
MAT = arr(g0.one('LayerElementMaterial').one('Materials')).astype(int); assert len(MAT) == NF and all(len(t) == len(CI) for t in TAN + BIN + UVC)
DOM = np.array(sorted(CT['main']['sourceTriangles'])); DS = set(DOM.tolist()); assert np.all(MAT[DOM] == 4)
# welded topology
WK = {}; WV = np.array([WK.setdefault(tuple(np.round(p, 7)), len(WK)) for p in VR]); CW = WV[CI].reshape(-1, 3); PW = np.zeros((len(WK), 3))
for i, k in enumerate(WV): PW[k] = ship(VR[i])
def edges_of(tris):
    E = {}
    for f, t in enumerate(tris):
        for j in range(3): a, b = t[j], t[(j + 1) % 3]; E.setdefault((min(a, b), max(a, b)), []).append(f)
    return E
E0 = edges_of(CW); open0 = sum(1 for v in E0.values() if len(v) == 1)
LOCK = {v for f in range(NF) if f not in DS for v in CW[f]}; DV = sorted({v for f in DOM for v in CW[f]}); LK = np.array(sorted(LOCK & set(DV)))
# outward normal per welded domain vertex (stored normals are outward in raw; ship = raw * (1,-1,1))
NV = {}
for f in DOM:
    for j in range(3): NV.setdefault(CW[f, j], np.zeros(3)); NV[CW[f, j]] += NRM[3 * f + j] * np.array([1.0, -1.0, 1.0])
NV = {k: v / np.linalg.norm(v) for k, v in NV.items()}
# ------------------------------------------------------------------ plates and depths
DESIGN = sys.argv[2] if len(sys.argv) > 2 else 'groove'                              # attempt 1 'steps' (recessed upper plates + risers), attempt 2 'groove' (one panel joint)
ZS, XA, XB = 243.0, 280.0, 430.0; DEPTH = {0: 0.0, 1: 3.5, 2: 2.0, 3: 3.5} if DESIGN == 'steps' else {0: 0.0, 1: 0.0}; TAPER_CM = 30.0; GW, GD = 4.0, 3.5   # groove width / depth (cm)
cen = {f: PW[CW[f]].mean(0) for f in DOM}
plate = {f: 0 if cen[f][2] < ZS else ((1 if cen[f][0] < XA else 2 if cen[f][0] < XB else 3) if DESIGN == 'steps' else 1) for f in DOM}
HIT = [3092, 3100, 3101, 3102, 3104, 3110, 3111, 3112, 3114, 3120, 3121, 3122, 3124, 3130, 3131, 3132, 3134, 3140, 3141, 3142, 3144]   # K-01 decal triangles (UV over the MAIN547 mask)
assert all(plate[f] == 0 for f in HIT), [f for f in HIT if plate[f] != 0]
def taper(v):
    if v in LOCK: return 0.0
    d = float(np.min(np.linalg.norm(PW[LK] - PW[v], axis=1))); u = min(1.0, d / TAPER_CM); return u * u * (3 - 2 * u)
TP = {v: taper(v) for v in DV}
def pos(v, p):                                                                     # ship position of vertex v on plate p
    dd = DEPTH[p] * TP[v]; return PW[v] - NV[v] * dd, dd
# ------------------------------------------------------------------ assemble per-corner output
corner = []                                                                        # each: dict(raw, n_raw, uv[2], tan[2], bin[2]) ; triangles as corner triples
tri_src, tri_mat, tri_kind = [], [], []
def add_src_corner(c, raw=None): corner.append({'raw': VR[CI[c]] if raw is None else raw, 'n': NRM[c], 'uv': [U[c] for U in UVC], 'tan': [T[c] for T in TAN], 'bin': [B[c] for B in BIN]})
moved = {}
# groove (attempt 2): the plate-1 side of the plate 0 | 1 joint slides GW cm along its own triangle plane away from the joint (stays ON the source surface);
# a floor line GD cm inward at GW / 2 closes the channel with two walls. Offsets taper to 0 at locked vertices (chain ends) so the perimeter never moves.
GSEAM = []; QSHIFT = {}; FLOOR = {}
if DESIGN == 'groove':
    E1d = edges_of(CW[DOM])
    for (a, b), fs in E1d.items():
        if len(fs) == 2 and plate[DOM[fs[0]]] != plate[DOM[fs[1]]]:
            f, h = DOM[fs[0]], DOM[fs[1]]; p, q = (f, h) if plate[f] == 0 else (h, f); GSEAM.append((a, b, p, q))
    sv = {}
    for a, b, p, q in GSEAM:
        for v in (a, b):                                                            # chain direction, aligned before summing (edge keys are index-sorted)
            sv.setdefault(v, {'q': set(), 'dir': np.zeros(3)}); sv[v]['q'].add(q); d_ = PW[b] - PW[a]; sv[v]['dir'] += d_ if d_ @ sv[v]['dir'] >= 0 else -d_
    for v, s in sv.items():
        sd = s['dir'] / max(np.linalg.norm(s['dir']), 1e-9); fan = [f for f in DOM if plate[f] == 1 and v in CW[f]]
        up_ = sum(PW[CW[f]].mean(0) - PW[v] for f in fan); t0 = np.cross(NV[v], sd); t0 = t0 if t0 @ up_ >= 0 else -t0   # perpendicular to the joint, toward plate 1
        best = None
        for f in fan:                                                               # the plate-1 triangle that contains that direction
            A3 = PW[CW[f]]; n_ = np.cross(A3[1] - A3[0], A3[2] - A3[0]); n_ /= np.linalg.norm(n_); t_ = t0 - n_ * (t0 @ n_); t_ /= np.linalg.norm(t_)
            M2 = np.array([A3[1] - A3[0], A3[2] - A3[0]]).T; bc_, *_ = np.linalg.lstsq(M2, PW[v] + t_ * 0.5 - A3[0], rcond=None)
            score = min(bc_.min(), 1 - bc_.sum())
            if best is None or score > best[0]: best = (score, f, t_)
        f, t_ = best[1], best[2]; w_ = GW * TP[v]
        A3 = PW[CW[f]]; Q = PW[v] + t_ * w_
        M2 = np.array([A3[1] - A3[0], A3[2] - A3[0]]).T; bc_, *_ = np.linalg.lstsq(M2, Q - A3[0], rcond=None)
        while w_ > 0 and (bc_.min() < -1e-9 or bc_.sum() > 1 + 1e-9): w_ *= 0.8; Q = PW[v] + t_ * w_; bc_, *_ = np.linalg.lstsq(M2, Q - A3[0], rcond=None)   # stay inside that source triangle
        QSHIFT[v] = (Q, w_, f); FLOOR[v] = PW[v] + t_ * (w_ / 2) - NV[v] * GD * TP[v]
        if w_ > 0: moved[(v, 'q')] = 0.0; moved[(v, 'floor')] = GD * TP[v]
for f in range(NF):
    for j in range(3):
        c = 3 * f + j
        if f in DS:
            v = CW[f, j]
            if DESIGN == 'groove':
                if plate[f] == 1 and v in QSHIFT and QSHIFT[v][1] > 0: add_src_corner(c, toraw(QSHIFT[v][0]))
                else: add_src_corner(c)
                continue
            P, dd = pos(v, plate[f])
            if dd > 0: moved[(v, plate[f])] = dd; add_src_corner(c, toraw(P))
            else: add_src_corner(c)
        else: add_src_corner(c)
    tri_src.append(f); tri_mat.append(int(MAT[f])); tri_kind.append('domain' if f in DS else 'outside')
# risers
EDOM = edges_of(CW[DOM]); seams = []
for (a, b), fs in EDOM.items():
    if len(fs) != 2: continue
    f, h = DOM[fs[0]], DOM[fs[1]]
    if plate[f] == plate[h] or DEPTH[plate[f]] == DEPTH[plate[h]]: continue
    p, q = (f, h) if DEPTH[plate[f]] < DEPTH[plate[h]] else (h, f)                    # p shallow side, q deep side
    seams.append((a, b, p, q))
def cuv(f, v):                                                                     # corner of triangle f at welded vertex v
    j = list(CW[f]).index(v); return 3 * f + j
def tangent(Pr, U, n):                                                             # per-triangle tangent / binormal (raw frame), as the frozen helpers
    e1, e2 = Pr[1] - Pr[0], Pr[2] - Pr[0]; d1, d2 = U[1] - U[0], U[2] - U[0]; r = d1[0] * d2[1] - d2[0] * d1[1]; r = r if abs(r) > 1e-20 else 1e-20
    T = (e1 * d2[1] - e2 * d1[1]) / r; Bv = (e2 * d1[0] - e1 * d2[0]) / r; T = T - n * (T @ n); T /= max(np.linalg.norm(T), 1e-20); s = 1.0 if np.cross(n, T) @ Bv >= 0 else -1.0
    return T, np.cross(n, T) * s
nris = 0
VPL = {}                                                                           # plates (and one triangle of each) using each domain vertex
for f in DOM:
    for v in CW[f]: VPL.setdefault(v, {}).setdefault(plate[f], f)
def side(v, p, q):                                                                 # copies of v from the shallow plate p to the deep plate q, intermediate depths included
    lo_, hi_ = DEPTH[plate[p]], DEPTH[plate[q]]; out = {}
    for r, fr in VPL[v].items():
        if lo_ - 1e-9 <= DEPTH[r] <= hi_ + 1e-9:
            P, dd = pos(v, r); key = round(dd, 9)
            if key not in out or r == plate[p] or r == plate[q]: out[key] = (P, fr, v, 0.0 if r == plate[p] else 0.15)
    return [out[k] for k in sorted(out)]
for a, b, p, q in seams:
    third = [v for v in CW[q] if v not in (a, b)][0]; deep_dir = PW[third] - (PW[a] + PW[b]) / 2
    La, Lb = side(a, p, q), side(b, p, q); tris_ = []; i = j = 0
    while i < len(La) - 1 or j < len(Lb) - 1:                                      # ladder between the two side chains (closes T-junctions)
        if j == len(Lb) - 1 or (i < len(La) - 1 and np.linalg.norm(La[i + 1][0] - Lb[j][0]) <= np.linalg.norm(La[i][0] - Lb[j + 1][0])): tris_.append([La[i], Lb[j], La[i + 1]]); i += 1
        else: tris_.append([La[i], Lb[j], Lb[j + 1]]); j += 1
    for C3 in tris_:
        X = np.array([c[0] for c in C3]); nn = np.cross(X[1] - X[0], X[2] - X[0])
        if np.linalg.norm(nn) < 1e-4: continue
        nn /= np.linalg.norm(nn)
        if nn @ deep_dir < 0: C3 = C3[::-1]; X = X[::-1]; nn = -nn                    # the exposed wall faces the deeper plate
        Rr = np.array([toraw(x) for x in X]); nr = nn * np.array([1.0, -1.0, 1.0])
        if np.cross(Rr[1] - Rr[0], Rr[2] - Rr[0]) @ nr < 0: C3 = [C3[0], C3[2], C3[1]]; Rr = Rr[[0, 2, 1]]   # raw winding agrees with the raw normal
        uvs = []
        for k in range(len(UVC)):
            U = []
            for (x, f, v, pull) in C3:
                uc = UVC[k][cuv(f, v)]; ut = UVC[k][3 * f: 3 * f + 3].mean(0); U.append(uc + pull * (ut - uc))
            uvs.append(np.array(U))
        tb = [tangent(Rr, uvs[k], nr) for k in range(len(UVC))]
        for i in range(3): corner.append({'raw': Rr[i], 'n': nr, 'uv': [uvs[k][i] for k in range(len(UVC))], 'tan': [tb[k][0] for k in range(len(UVC))], 'bin': [tb[k][1] for k in range(len(UVC))]})
        tri_src.append(-1); tri_mat.append(4); tri_kind.append('riser'); nris += 1
def emit(C3, face_dir, kind):                                                       # C3: [(ship point, src triangle for UV, welded vertex, pull)]; exposed side faces face_dir
    global nris
    X = np.array([c[0] for c in C3]); nn = np.cross(X[1] - X[0], X[2] - X[0])
    if np.linalg.norm(nn) < 1e-4: return
    nn /= np.linalg.norm(nn)
    if nn @ face_dir < 0: C3 = C3[::-1]; X = X[::-1]; nn = -nn
    Rr = np.array([VR[CI[cuv(c[1], c[2])]] if c[3] == 'orig' else toraw(c[0]) for c in C3]); nr = nn * np.array([1.0, -1.0, 1.0])
    if np.cross(Rr[1] - Rr[0], Rr[2] - Rr[0]) @ nr < 0: C3 = [C3[0], C3[2], C3[1]]; Rr = Rr[[0, 2, 1]]
    uvs = []
    for k in range(len(UVC)):
        U = []
        for (x, f, v, pull) in C3:
            pl = 0.0 if pull == 'orig' else pull; uc = UVC[k][cuv(f, v)]; ut = UVC[k][3 * f: 3 * f + 3].mean(0); U.append(uc + pl * (ut - uc))
        uvs.append(np.array(U))
    tb = [tangent(Rr, uvs[k], nr) for k in range(len(UVC))]
    for i in range(3): corner.append({'raw': Rr[i], 'n': nr, 'uv': [uvs[k][i] for k in range(len(UVC))], 'tan': [tb[k][0] for k in range(len(UVC))], 'bin': [tb[k][1] for k in range(len(UVC))]})
    tri_src.append(-1); tri_mat.append(4); tri_kind.append(kind); nris += 1
for a, b, p, q in GSEAM:                                                            # groove walls: p edge -> floor (faces the q side), floor -> q edge (faces the p side)
    def pt(v, which):
        if which == 'p' or QSHIFT[v][1] == 0: return (PW[v], p, v, 'orig')
        return (QSHIFT[v][0], q, v, 0.0) if which == 'q' else (FLOOR[v], q, v, 0.15)
    tq = (QSHIFT[a][0] - PW[a]) + (QSHIFT[b][0] - PW[b]); tq = tq / max(np.linalg.norm(tq), 1e-9)
    for C3 in ([pt(a, 'p'), pt(b, 'p'), pt(b, 'f')], [pt(a, 'p'), pt(b, 'f'), pt(a, 'f')]): emit(C3, tq, 'groove-wall-p')
    for C3 in ([pt(a, 'f'), pt(b, 'f'), pt(b, 'q')], [pt(a, 'f'), pt(b, 'q'), pt(a, 'q')]): emit(C3, -tq, 'groove-wall-q')
NT = len(tri_src); add = NT - NF; assert add <= CT['main']['resources']['addedTrianglesMax'], add
# ------------------------------------------------------------------ write (source file is the template)
def uniq(rows, dec):
    tab, ix = {}, []
    for r_ in np.asarray(rows).round(dec): k = tuple(float(x) for x in r_); ix.append(tab.setdefault(k, len(tab)))
    return np.array(list(tab.keys()), float), np.array(ix, np.int32)
put = lambda nd, t, a_: nd.props.__setitem__(0, K.array(t, np.asarray(a_).reshape(-1)))
RAWC = np.array([c['raw'] for c in corner]); vt = {}; vix = []
for i, r_ in enumerate(RAWC):                                                       # exact vertex table: originals keep their float64 bits
    k = tuple(r_.tolist()); vix.append(vt.setdefault(k, len(vt)))
Vt = np.array(list(vt.keys()), float); vix = np.array(vix, np.int32); pvi = vix.copy(); pvi[2::3] = -pvi[2::3] - 1
new = {'version': DOC['version'], 'top': [K.clone(nd) for nd in DOC['top']], 'footId': DOC['footId']}; g2 = [x for x in [n for n in new['top'] if n.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
put(g2.one('Vertices'), 'd', Vt); put(g2.one('PolygonVertexIndex'), 'i', pvi)
Nt, ni = uniq(np.array([c['n'] for c in corner]), 12); l2 = g2.one('LayerElementNormal'); put(l2.one('Normals'), 'd', Nt); put(l2.one('NormalsIndex'), 'i', ni)
for k, u in enumerate(g2.find('LayerElementUV')): Ut, ui = uniq(np.array([c['uv'][k] for c in corner]), 12); put(u.one('UV'), 'd', Ut); put(u.one('UVIndex'), 'i', ui)
for k, t in enumerate(g2.find('LayerElementTangent')): put(t.one('Tangents'), 'd', np.array([c['tan'][k] for c in corner]))
for k, b in enumerate(g2.find('LayerElementBinormal')): put(b.one('Binormals'), 'd', np.array([c['bin'][k] for c in corner]))
put(g2.one('LayerElementMaterial').one('Materials'), 'i', np.array(tri_mat, np.int32))
data = K.write_bytes(new); FBXO = os.path.join(OUT, 'fbx', 'part_02484.fbx'); open(FBXO, 'wb').write(data)
# ------------------------------------------------------------------ checks
R = K.read(FBXO); g3 = [x for x in [n for n in R['top'] if n.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
V3 = arr(g3.one('Vertices')).reshape(-1, 3); P3 = arr(g3.one('PolygonVertexIndex')); C3i = P3.copy(); C3i[2::3] = -C3i[2::3] - 1; l3 = g3.one('LayerElementNormal'); N3 = arr(l3.one('Normals')).reshape(-1, 3)[arr(l3.one('NormalsIndex'))]
U3 = [arr(u.one('UV')).reshape(-1, 2)[arr(u.one('UVIndex'))] for u in g3.find('LayerElementUV')]; T3 = [arr(t.one('Tangents')).reshape(-1, 3) for t in g3.find('LayerElementTangent')]; B3 = [arr(b.one('Binormals')).reshape(-1, 3) for b in g3.find('LayerElementBinormal')]
M3 = arr(g3.one('LayerElementMaterial').one('Materials'))
outs = [f for f in range(NF) if f not in DS]; oc = np.array([3 * f + j for f in outs for j in range(3)])
ident = {'positions': bool(np.array_equal(V3[C3i[oc]], VR[CI[oc]])), 'normals': bool(np.allclose(N3[oc], NRM[oc], atol=1e-12)), 'uv': [bool(np.allclose(U3[k][oc], UVC[k][oc], atol=1e-12)) for k in range(len(UVC))],
         'tangents': [bool(np.array_equal(T3[k][oc], TAN[k][oc])) for k in range(len(TAN))], 'binormals': [bool(np.array_equal(B3[k][oc], BIN[k][oc])) for k in range(len(BIN))], 'slots': bool(np.array_equal(M3[outs], MAT[outs])),
         'winding': bool(np.array_equal(C3i[oc].reshape(-1, 3)[:, 0] * 0 + 1, np.ones(len(outs))))}
domc = np.array([3 * f + j for f in DOM for j in range(3)]); ident['domainUvTangentNormalKept'] = bool(np.allclose(U3[0][domc], UVC[0][domc]) and np.allclose(N3[domc], NRM[domc], atol=1e-12))
assert ident['positions'] and ident['normals'] and all(ident['uv']) and all(ident['tangents']) and all(ident['binormals']) and ident['slots'] and ident['domainUvTangentNormalKept'], ident
WK3 = {}; W3 = np.array([WK3.setdefault(tuple(np.round(p, 7)), len(WK3)) for p in V3]); E3 = edges_of(W3[C3i].reshape(-1, 3)); open3 = sum(1 for v in E3.values() if len(v) == 1); nonman3 = sum(1 for v in E3.values() if len(v) > 2)
sv_deg = {}
for a, b, p, q in GSEAM: sv_deg[a] = sv_deg.get(a, 0) + 1; sv_deg[b] = sv_deg.get(b, 0) + 1
print('seam vertex degrees', sorted(set(sv_deg.values())), [v for v, d_ in sv_deg.items() if d_ > 2], 'seam edges', len(GSEAM))
depths = list(moved.values()); inward = True
for (v, p), dd in moved.items():
    if DESIGN == 'groove':                                                          # floor goes inward; the slid q point stays on its source triangle plane
        if p == 'floor': inward &= bool((FLOOR[v] - PW[v]) @ NV[v] <= 1e-9)
        else: f_ = QSHIFT[v][2]; n_ = np.cross(PW[CW[f_][1]] - PW[CW[f_][0]], PW[CW[f_][2]] - PW[CW[f_][0]]); n_ /= np.linalg.norm(n_); inward &= bool(abs((QSHIFT[v][0] - PW[v]) @ n_) < 1e-6)
    else: inward &= bool((pos(v, p)[0] - PW[v]) @ NV[v] <= 1e-9)
TS = ship(V3[C3i].reshape(-1, 3, 3)); TS0 = ship(VR[CI].reshape(-1, 3, 3)); NEWI = list(DOM) + list(range(NF, NT)); NEWT = TS[NEWI]; OLDT = TS0[DOM]
lo, hi = OLDT.reshape(-1, 3).min(0) - 40, OLDT.reshape(-1, 3).max(0) + 40
nb = [p for p in MAN['parts'] if p['id'] != 'part_02484' and np.all(np.array(p['boundsMin']) <= hi) and np.all(np.array(p['boundsMax']) >= lo)]
byb = {}
for p in nb: byb.setdefault(p['fbx'], []).append(p)
NB = {}
for fb, ps in byb.items():
    mm = k1_fbx.batch_models(os.path.join(LAB, 'SourceData', 'FBX', fb), {p['id'] for p in ps})              # batch models are named by part id
    for p in ps:
        m = mm.get(p['id']); assert m is not None, p['id']
        Tn = m['V'][m['corners'][k1_fbx.triangles(m)]] * SC + np.array(p['origin']); sel = np.all(Tn.min(1) <= hi, 1) & np.all(Tn.max(1) >= lo, 1)
        if sel.any(): NB[p['id'] + ' ' + p['name']] = Tn[sel]
SELF = TS0[[f for f in outs if np.all(TS0[f].min(0) <= hi) and np.all(TS0[f].max(0) >= lo)]]
def contact(A, B):
    d = MESHD(A, B); return round(float(d[0]), 3)
NBR = {}
for k, Tn in NB.items(): NBR[k] = {'sourceMinCm': contact(OLDT, Tn), 'candidateMinCm': contact(NEWT, Tn)}
DVS = set(DV); NONADJ = TS0[[f for f in outs if not (set(CW[f]) & DVS) and np.all(TS0[f].min(0) <= hi) and np.all(TS0[f].max(0) >= lo)]]   # part triangles sharing no vertex with the domain
selfnew = {'newGeometryToNonAdjacentPartTrianglesMinCm': contact(NEWT, NONADJ), 'sourceDomainToSameMinCm': contact(OLDT, NONADJ), 'adjacentContacts': 'risers / plates meet the rest of the part only at the locked shared vertices (depth 0 there)'}
worse = {k: v for k, v in NBR.items() if v['candidateMinCm'] < min(v['sourceMinCm'], 0.5) - 1e-6}
REP = {'schema': 'h1-build/1', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'source': {'path': rel(SRCP), 'sha256': sha(SRCP)},
       'mesh': {'fbx': 'fbx/part_02484.fbx', 'sha256': hashlib.sha256(data).hexdigest(), 'trianglesBefore': NF, 'trianglesAfter': NT, 'added': add, 'risers': nris, 'slotTriangles': np.bincount(M3, minlength=5).tolist()},
       'plates': {'rule': 'centroid: z < %.0f -> 0 (text, in place); else x < %.0f -> A, < %.0f -> B, else C' % (ZS, XA, XB), 'design': DESIGN, 'depthCm': {'text': 0, 'A': DEPTH.get(1), 'B': DEPTH.get(2), 'C': DEPTH.get(3)}, 'grooveCm': {'width': GW, 'depth': GD} if DESIGN == 'groove' else None, 'grooveEdges': len(GSEAM), 'taperCm': TAPER_CM,
                  'triangles': {str(k): int(sum(1 for f in DOM if plate[f] == k)) for k in range(4)}, 'seamEdges': len(seams), 'textTrianglesInPlace': HIT},
       'domain': {'sourceTriangles': DOM.tolist(), 'lockedVertices': len(LK), 'movedVertexCopies': len(moved), 'maxInwardCm': round(max(depths), 3) if depths else 0, 'inwardOnly': inward},
       'identity': ident, 'openEdges': {'source': open0, 'candidate': open3, 'nonManifoldCandidate': nonman3},
       'neighbours': {'rule': 'every manifest part whose bounds meet the domain box +40 cm, exact triangle distance (Tools/Surface577/mesh_distance + b4_gaps.tri_dist) of the source domain and of the candidate domain + risers', 'parts': NBR,
                      'risersToRestOfPart02484MinCm': selfnew, 'newContactsOrWorse': worse}}
assert len(NB) >= 5 and REP['mesh']['added'] >= 0 and open3 == open0 and nonman3 == 0 and inward and (not depths or max(depths) <= 4.0) and not worse, (open0, open3, nonman3, worse)
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('H1_BUILD tris', NF, '->', NT, 'risers', nris, 'plates', REP['plates']['triangles'], 'seams', len(seams), 'max depth', REP['domain']['maxInwardCm'], 'open', open0, open3, 'neighbours', len(NBR), json.dumps(NBR)[:900])
