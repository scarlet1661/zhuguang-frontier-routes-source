# ART-WORLD-14 candidate-rim-p0 (Claude, MAIN619, contract ART-WORLD-14-mine-mouth-rim-main619.json): the two clusters of fan-shaped spikes at the
# upper rim of the mine mouth, repaired on the installed mother rock (14272 triangles). Raw-preserving FBX edit (k6_fbxio).
# Cause (see the diagnosis): the rock is a grid of 71 profiles x 100 stations. Where a steep step of the surface runs along a profile, the station
# numbers of two neighbouring profiles are shifted against each other (by up to 12 stations, 200 m), and the quads that join EQUAL station numbers
# are sheared and twisted: each splits into two long triangles that face different ways.
# Stage 1, re-join: every sheared run that is seen in a scope rectangle of the contract is triangulated again between its two vertex chains, each
#                   new edge joining near points of the two chains (least sum of squared edge lengths). No vertex is added or removed and the number
#                   of triangles is the same, so every new triangle takes the ordinal of an old one.
# Stage 2, beds:    (optional, parameter file) inside chosen stretches of a re-joined strip the face is set back INTO the rock as two rock beds of
#                   different depth, block by block; new vertices lie only inside the strip, its two boundary chains stay.
# Usage: python r2_build.py <trace npz of the installed rock> <out dir> [<beds json>]
import os, sys, json, math
import numpy as np
sys.dont_write_bytecode = True
from q1_common import *
NPZ, OUT = sys.argv[1:3]; BEDF = sys.argv[3] if len(sys.argv) > 3 else None; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-mine-mouth-rim-main619.json'); CON = jl(CONP); assert sha(SRC) == CON['sources'][0]['sha256']
PAR = {'grid': {'profiles': 71, 'stations': 100}, 'shearedQuad': {'triangleAltitudeOverLongest': 0.15, 'orLongestEdgeM': 50.0}, 'stationsBeyondTheSeenPart': 2, 'wholeRunWhenShareAbove': 0.7, 'frameGapMerged': 3, 'shiftSearchStations': 25, 'smoothingAngleDeg': 28.0, 'uvMetresPerUnit': {'0': 1260.0, '1': 16.0},
       'beds': jl(BEDF) if BEDF else None}
R = Rock(SRC); NC, NS = PAR['grid']['profiles'], PAR['grid']['stations']; NG = NC * NS; Z = np.load(NPZ); ID = Z['fid']; RECTS = CON['scope720']; vid = lambda s, c: (s % NS) * NC + (c % NC); asp = R.altitude / R.longest; NT0 = len(R.TRI); NV0 = len(R.VR)
assert sorted(n.name for n in R.g.kids if n.name.startswith('LayerElement')) == ['LayerElementBinormal', 'LayerElementMaterial', 'LayerElementNormal', 'LayerElementSmoothing', 'LayerElementTangent', 'LayerElementUV'] and len(R.SMO) == NT0 and len(R.MAT) == NT0
quad = {}                                                       # (station, profile) -> its two triangles; the quad joins stations s, s + 1 on profiles c, c + 1
for f, t in enumerate(R.TRI):
    if t.max() >= NG: continue
    ss = sorted(set(int(v) // NC for v in t)); cs = sorted(set(int(v) % NC for v in t))
    if len(ss) == 2 and len(cs) == 2 and (ss[1] - ss[0] in (1, NS - 1)) and (cs[1] - cs[0] in (1, NC - 1)): quad.setdefault((ss[0] if ss[1] - ss[0] == 1 else ss[1], cs[0] if cs[1] - cs[0] == 1 else cs[1]), []).append(f)
whole = lambda s, c: (s % NS, c) in quad and len(quad[(s % NS, c)]) == 2
bad = lambda s, c: whole(s, c) and any(asp[f] < PAR['shearedQuad']['triangleAltitudeOverLongest'] or R.longest[f] > PAR['shearedQuad']['orLongestEdgeM'] for f in quad[(s % NS, c)])
seen = [set(np.unique(ID[b:d, a:c][ID[b:d, a:c] >= 0]).tolist()) for a, b, c, d in RECTS]; frame = set(np.unique(ID[ID >= 0]).tolist())
def shift(s, c):
    """station shift of profile c + 1 against profile c at station s: the vertex of c + 1 nearest to vertex (s, c), searched within a window"""
    W = PAR['shiftSearchStations']; d = [float(np.linalg.norm(R.V[vid(s, c)] - R.V[vid(s + k, c + 1)])) for k in range(-W, W + 1)]; k = int(np.argmin(d)); return k - W, d[k]
RUNS = []
for c in range(NC - 1):
    flags = [bad(s, c) for s in range(NS)]
    if not any(flags): continue
    inrect = lambda k: any(f in sr for f in quad[(k % NS, c)] for sr in seen); inframe = lambda k: any(f in frame for f in quad[(k % NS, c)])
    if all(flags):                                              # the strip is sheared all round the loop: unroll it from the middle of its longest stretch outside the frame
        out = [not inframe(k) for k in range(NS)]; best = (0, 0)
        for s in range(NS):
            if out[s] and not out[s - 1]:
                e = s
                while out[(e + 1) % NS] and e - s < NS: e += 1
                best = max(best, (e - s + 1, (s + e) // 2 + 1))
        spans = [(best[1], best[1] + NS - 1, True)]
    else:
        s0 = next(s for s in range(NS) if flags[s] and not flags[s - 1]); s = s0; spans = []
        while s < s0 + NS:
            if flags[s % NS]:
                e = s
                while flags[(e + 1) % NS]: e += 1
                spans.append((s, e, False)); s = e + 1
            else: s += 1
    for (s, e, loop) in spans:
        ks = [k for k in range(s, e + 1) if inrect(k)]
        if not ks: continue
        F = [k for k in range(s, e + 1) if inframe(k)]; iv = []
        for k in F:                                             # stretches of the run that are in the frame (small gaps merged)
            if iv and k - iv[-1][1] <= PAR['frameGapMerged'] + 1: iv[-1][1] = k
            else: iv.append([k, k])
        iv = [v for v in iv if any(v[0] <= k <= v[1] for k in ks)]; cut = []
        for f0, f1 in iv:                                       # room for the transition at a cut end: the shift at that station, plus a margin
            a = max(s, f0 - PAR['stationsBeyondTheSeenPart'] - abs(shift(f0, c)[0])); b = min(e, f1 + PAR['stationsBeyondTheSeenPart'] + abs(shift(f1, c)[0]))
            if cut and a <= cut[-1][1] + 1: cut[-1][1] = max(cut[-1][1], b)
            else: cut.append([a, b])
        share = sum(b - a + 1 for a, b in cut) / (e - s + 1)
        if share >= PAR['wholeRunWhenShareAbove']: cut = [[s, e]]
        hit = [sum(f in sr for k in range(s, e + 1) for f in quad[(k % NS, c)]) for sr in seen]
        for a, b in cut: RUNS.append({'profile': c, 'stations': [int(a), int(b)], 'wholeShearedRun': [int(s), int(e)], 'wholeLoop': bool(loop and a == s and b == e), 'cluster': 'left' if hit[0] >= hit[1] else 'right', 'stationsSeenInTheScope': [int(min(ks)), int(max(ks))]})
# ---------------------------------------------------------------- stage 1: re-join each run between its two vertex chains
def dp_path(PA, PB):
    na, nb = len(PA) - 1, len(PB) - 1; INF = 1e30; cost = np.full((na + 1, nb + 1), INF); back = np.zeros((na + 1, nb + 1), np.int8); cost[0, 0] = 0.0; d2 = ((PA[:, None] - PB[None]) ** 2).sum(-1)
    for i in range(na + 1):
        for j in range(nb + 1):
            if i == 0 and j == 0: continue
            ca = cost[i - 1, j] + d2[i, j] if i > 0 else INF; cb = cost[i, j - 1] + d2[i, j] if j > 0 else INF; cost[i, j], back[i, j] = (ca, 1) if ca <= cb else (cb, 2)
    i, j = na, nb; path = [(i, j)]
    while (i, j) != (0, 0):
        if back[i, j] == 1: i -= 1
        else: j -= 1
        path.append((i, j))
    return path[::-1]
NEWT = {}; rep = []; STRIPS = []                                # old ordinal -> new vertex triple; per run: chains, path, winding
for run in RUNS:
    c = run['profile']; a, b = run['stations']
    if run['wholeLoop']:                                        # closed strip: start at the station where the two chains are nearest, with its partner on the other chain
        cand = [(shift(s, c)[1], s, shift(s, c)[0]) for s in range(NS)]; _, s0, k0 = min(cand); A = [vid(s0 + i, c) for i in range(NS + 1)]; Bc = [vid(s0 + k0 + i, c + 1) for i in range(NS + 1)]; old = [f for s in range(NS) for f in quad[(s, c)]]; run['loopStart'] = {'station': int(s0), 'partnerStationOnTheNextProfile': int((s0 + k0) % NS)}
    else: A = [vid(s, c) for s in range(a, b + 2)]; Bc = [vid(s, c + 1) for s in range(a, b + 2)]; old = [f for s in range(a, b + 1) for f in quad[(s % NS, c)]]
    n = len(A) - 1; assert len(old) == 2 * n and not (set(old) & set(NEWT)); path = dp_path(R.V[A], R.V[Bc]); assert len(path) == 2 * n + 1
    Aset = {(A[i], A[i + 1]) for i in range(n)}; fwd = sum(1 for f in old for q in range(3) if (int(R.TRI[f, q]), int(R.TRI[f, (q + 1) % 3])) in Aset); rev = sum(1 for f in old for q in range(3) if (int(R.TRI[f, (q + 1) % 3]), int(R.TRI[f, q])) in Aset); assert (fwd == n and rev == 0) or (rev == n and fwd == 0), (c, fwd, rev)
    out = []
    for (i0, j0), (i1, j1) in zip(path[:-1], path[1:]):
        if i1 > i0: t = (A[i0], A[i1], Bc[j0]); out.append(t if fwd else (t[1], t[0], t[2]))
        else: t = (A[i0], Bc[j0], Bc[j1]); out.append((t[0], t[2], t[1]) if fwd else t)
    for f, t in zip(old, out): NEWT[f] = t
    olen = [float(np.linalg.norm(R.V[vid(s, c)] - R.V[vid(s, c + 1)])) for s in (range(NS) if run['wholeLoop'] else range(a, b + 2))]; nlen = [float(np.linalg.norm(R.V[A[i]] - R.V[Bc[j]])) for i, j in path]
    run.update({'triangles': len(old), 'meanCrossEdgeOldM': round(float(np.mean(olen)), 1), 'meanCrossEdgeNewM': round(float(np.mean(nlen)), 1), 'longestCrossEdgeNewM': round(max(nlen), 1), 'ordinals': [int(x) for x in old]}); rep.append(run); STRIPS.append({'run': run, 'A': A, 'B': Bc, 'path': path, 'fwd': bool(fwd), 'old': old})
json.dump([{'profile': S_['run']['profile'], 'stations': S_['run']['stations'], 'A': [int(v) for v in S_['A']], 'B': [int(v) for v in S_['B']], 'path': [[int(i), int(j)] for i, j in S_['path']], 'fwd': S_['fwd'], 'old': [int(f) for f in S_['old']]} for S_ in STRIPS], open(os.path.join(OUT, 'data', 'strips.json'), 'w'))
CH = sorted(NEWT); TRI = [tuple(int(v) for v in t) for t in R.TRI]
for f in CH: TRI[f] = tuple(int(v) for v in NEWT[f])
VS = [tuple(p) for p in R.V]; MAT = [int(x) for x in R.MAT]; SMO = [int(x) for x in R.SMO]; KIND = {f: 'rejoined' for f in CH}; BEDREP = None
# ---------------------------------------------------------------- stage 2: rock beds (optional)
if PAR['beds']:
    import r2_beds; BEDREP = r2_beds.apply(PAR['beds'], R, STRIPS, TRI, VS, MAT, SMO, KIND, NEWT)
TRI = np.array(TRI, np.int64); VS = np.array(VS, float); MAT = np.array(MAT, np.int32); SMO = np.array(SMO, np.int32); NTN = len(TRI)
# closedness with the new triangles: every directed edge once and its reverse once
eu = {}
for f in range(NTN):
    for q in range(3): k = (int(TRI[f, q]), int(TRI[f, (q + 1) % 3])); eu[k] = eu.get(k, 0) + 1
assert all(v == 1 for v in eu.values()) and all((b_, a_) in eu for a_, b_ in eu), 'not closed / not consistently wound'
P = VS[TRI]; fnr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); far = np.linalg.norm(fnr, axis=1) / 2; fnr = fnr / np.linalg.norm(fnr, axis=1)[:, None]
sg0 = np.sign(np.einsum('ij,ij->i', np.cross(R.P[:, 1] - R.P[:, 0], R.P[:, 2] - R.P[:, 0]), R.FN)); assert (sg0 == sg0[0]).all(); fnr = fnr * sg0[0]     # outward
VF = {}
for f in range(NTN):
    for v in TRI[f]: VF.setdefault(int(v), []).append(f)
# corner layers are computed again on the changed and new triangles and on every triangle that shares a vertex with one (their smoothing partners changed)
CHG = sorted(KIND); cv = {int(v) for f in CHG for v in TRI[f]}; RING = sorted({f for v in cv for f in VF[v]} - set(CHG)); TOUCH = CHG + RING; cos_t = math.cos(math.radians(PAR['smoothingAngleDeg']))
def corner_normal(f, q):
    fs = np.array(VF[int(TRI[f, q])]); m = (fnr[fs] @ fnr[f] > cos_t) & (MAT[fs] == MAT[f]); nn = (fnr[fs[m]] * far[fs[m], None]).sum(0); return nn / np.linalg.norm(nn)
UVM = {int(k): v for k, v in PAR['uvMetresPerUnit'].items()}
def corner_uv(f):
    ax = int(np.argmax(np.abs(fnr[f]))); ia, ib = [(1, 2), (0, 2), (0, 1)][ax]; uv = P[f][:, [ia, ib]] / UVM[int(MAT[f])]
    return uv - np.floor(uv.min(0)) if MAT[f] == 1 else uv
# proof of the two rules on triangles this build does not touch (a sample of 1500): stored corner normals and stored UV0
rng = np.random.RandomState(619); samp = rng.choice(sorted(set(range(NT0)) - set(TOUCH)), 1500, replace=False); dn = []; du = []
for f in samp:
    dn.append(max(float(np.degrees(np.arccos(np.clip(corner_normal(f, q) @ R.CN[f, q], -1, 1)))) for q in range(3))); du.append(float(np.abs(corner_uv(f) - R.UT[R.UI[f]]).max()))
RULES = {'sample': 1500, 'cornerNormalLargestDifferenceDeg': round(max(dn), 4), 'cornerNormalShareWithin0.01Deg': round(float(np.mean(np.array(dn) < 0.01)), 4), 'uv0LargestDifference': float('%.3g' % max(du)), 'uv0ShareWithin1e-6': round(float(np.mean(np.array(du) < 1e-6)), 4)}
# ---------------------------------------------------------------- write back (raw = site (y, x, z) cm; raw winding = stored order)
raw = lambda p: np.asarray(p)[..., [1, 0, 2]] * 100.0; rawd = lambda d: np.asarray(d)[..., [1, 0, 2]]; VR = np.concatenate([R.VR, raw(VS[NV0:])]) if len(VS) > NV0 else R.VR.copy(); assert np.array_equal(VR[:NV0], R.VR)
NT = list(map(tuple, R.NT)); UT = list(map(tuple, R.UT)); ntab = {}; utab = {}; ext = NTN - NT0; NI = np.concatenate([R.NI, np.zeros((ext, 3), R.NI.dtype)]); UI = np.concatenate([R.UI, np.zeros((ext, 3), R.UI.dtype)]); TAN = np.concatenate([R.TAN, np.zeros((ext, 3, 3))]); BIN = np.concatenate([R.BIN, np.zeros((ext, 3, 3))])
def nidx(n):
    k = tuple(np.round(rawd(n), 9) + 0.0)
    if k not in ntab: ntab[k] = len(NT); NT.append(k)
    return ntab[k]
def uidx(u):
    k = tuple(np.round(u, 9) + 0.0)
    if k not in utab: utab[k] = len(UT); UT.append(k)
    return utab[k]
for f in TOUCH:
    isnew = f in KIND; uvf = corner_uv(f) if isnew else None
    for q in range(3):
        if int(TRI[f, q]) in cv: NI[f, q] = nidx(corner_normal(f, q))
        if isnew: UI[f, q] = uidx(uvf[q])
    RP = VR[TRI[f]]; RN = np.array([NT[NI[f, q]] for q in range(3)]); RUV = np.array([UT[UI[f, q]] for q in range(3)]); e1, e2 = RP[1] - RP[0], RP[2] - RP[0]; d1, d2_ = RUV[1] - RUV[0], RUV[2] - RUV[0]; det = d1[0] * d2_[1] - d2_[0] * d1[1]; det = det if abs(det) > 1e-20 else 1e-20
    Tt = (e1 * d2_[1] - e2 * d1[1]) / det; Bt = (e2 * d1[0] - e1 * d2_[0]) / det; Tc = Tt[None] - (Tt[None] * RN).sum(-1, keepdims=True) * RN; Tc = Tc / np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20); s_ = np.sign((np.cross(RN, Tc) * Bt[None]).sum(-1)); s_[s_ == 0] = 1; TAN[f] = Tc; BIN[f] = np.cross(RN, Tc) * s_[:, None]
def edges_of(tri_):
    seen_ = set(); out_ = []
    for f in range(len(tri_)):
        for j in range(3):
            e = (int(tri_[f, j]), int(tri_[f, (j + 1) % 3])); e = (min(e), max(e))
            if e not in seen_: seen_.add(e); out_.append(3 * f + j)
    return np.array(out_, np.int32)
edge_rule = bool(np.array_equal(np.sort(edges_of(R.TRI)), np.sort(R.EDG)))
new = {'version': R.doc['version'], 'top': [K.clone(nd) for nd in R.doc['top']], 'footId': R.doc['footId']}; g = geometry(new); put = lambda nd, t, a_: nd.props.__setitem__(0, K.array(t, np.asarray(a_).reshape(-1)))
pvi = TRI.astype(np.int32).copy(); pvi[:, 2] = -pvi[:, 2] - 1
if len(VS) > NV0: put(g.one('Vertices'), 'd', VR)
put(g.one('PolygonVertexIndex'), 'i', pvi); put(g.one('Edges'), 'i', edges_of(TRI)); ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', np.array(NT, float)); put(ln.one('NormalsIndex'), 'i', NI.astype(np.int32)); put(g.one('LayerElementUV').one('UV'), 'd', np.array(UT, float)); put(g.one('LayerElementUV').one('UVIndex'), 'i', UI.astype(np.int32))
put(g.one('LayerElementTangent').one('Tangents'), 'd', TAN); put(g.one('LayerElementBinormal').one('Binormals'), 'd', BIN)
if ext: put(g.one('LayerElementMaterial').one('Materials'), 'i', MAT); put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', SMO)
FBXO = os.path.join(OUT, 'fbx', 'SM_W14_MotherRock.fbx'); open(FBXO, 'wb').write(K.write_bytes(new))
lng = lambda Pp: np.stack([np.linalg.norm(Pp[:, (j + 1) % 3] - Pp[:, j], axis=1) for j in range(3)], 1).max(1); alt = lambda Pp: np.linalg.norm(np.cross(Pp[:, 1] - Pp[:, 0], Pp[:, 2] - Pp[:, 0]), axis=1) / lng(Pp); kinds = {}
for f, k in KIND.items(): kinds.setdefault(k, []).append(int(f))
REP = {'task': 'MAIN619', 'source': {'path': rel(SRC), 'sha256': sha(SRC), 'triangles': NT0, 'vertices': NV0}, 'candidate': {'fbx': 'fbx/SM_W14_MotherRock.fbx', 'sha256': sha(FBXO), 'triangles': int(NTN), 'vertices': int(len(VR))}, 'parameters': PAR, 'runs': rep,
       'changedTriangles': {'rule': 'a re-joined triangle takes the ordinal of an old triangle of the same run; triangles of the beds that do not fit an old ordinal are appended after ordinal %d' % (NT0 - 1), 'byKind': {k: {'count': len(v), 'ordinals': sorted(v)} for k, v in sorted(kinds.items())}, 'left': int(sum(r['triangles'] for r in rep if r['cluster'] == 'left')), 'right': int(sum(r['triangles'] for r in rep if r['cluster'] == 'right'))},
       'neighbourTrianglesWithRecomputedCornerNormals': {'count': len(RING), 'ordinals': [int(x) for x in RING], 'note': 'same vertices, same UV0; only the stored corner normal and tangent follow the changed smoothing partners'},
       'addedVertices': {'count': int(len(VS) - NV0), 'firstId': NV0}, 'beds': BEDREP, 'rulesProvedOnUntouchedTriangles': RULES,
       'shape': {'old': {'altitudeOverLongestMedian': round(float(np.median(asp[CH])), 4), 'longestEdgeMedianM': round(float(np.median(R.longest[CH])), 1), 'longestEdgeMaxM': round(float(R.longest[CH].max()), 1)},
                 'new': {'altitudeOverLongestMedian': round(float(np.median((alt(P[CHG]) / lng(P[CHG])))), 4), 'longestEdgeMedianM': round(float(np.median(lng(P[CHG]))), 1), 'longestEdgeMaxM': round(float(lng(P[CHG]).max()), 1), 'smallestAreaM2': round(float(far[CHG].min()), 3)}},
       'layers': {'normals': 'recomputed by the rule of the mesh (area-weighted, smooth inside %s degrees, same slot)' % PAR['smoothingAngleDeg'], 'uv0': 'changed and new triangles: the rule of the mesh (box projection by the dominant axis of the face normal, 1260 m per unit natural, 16 m cut); new values appended to the table', 'materials': 'new triangles take the slot of the triangle they replace', 'smoothing': 'new triangles take the value of the triangle they replace', 'edgesArray': 'exporter rule; the same rule reproduces the source array as a set: %s' % edge_rule}}
json.dump(REP, open(os.path.join(OUT, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('R2_BUILD', REP['candidate']['sha256'][:12], 'tris', NTN, 'verts', len(VR), 'runs', len(rep), {k: len(v) for k, v in kinds.items()}, 'ring', len(RING), 'rules', RULES, 'shape', REP['shape'], 'edge rule', edge_rule)
for r in rep: print('  ', {k: v for k, v in r.items() if k != 'ordinals'})
if BEDREP: print('   beds', {k: v for k, v in BEDREP.items() if k not in ('blocks', 'vertices')})
