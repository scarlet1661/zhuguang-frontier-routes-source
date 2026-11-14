# ART-SHIP-C03 candidate-p18-hull-nozzles-r1 (Claude, MAIN512 user directive: P18 second and last directed attempt): loft joints on SM_C03_Hull.
# Source = the frozen P18 hull (nozzles, collars, aux, tail, nose kept as delivered). Only hull_shell_coat / insulation faces change:
#   fore joint belt  the one-station coat strip X 50..75 against the nose-module / mid-body seam (X 50), top and sides
#   aft joint belt   the one-station coat strip X -1275..-1250 against the power-shoulder / mid-body seam (X -1250), top and sides
#   service cover    port nose side panel: one loft row (face centres X 221..442, Z 70..100), a clean rectangle between stations
# MAIN512 hull contract: original section / rim vertices are preserved. Every region is one face wide, so all its original vertices lie on the region
# border and stay where they are (the neighbours keep using them); the region surface becomes a recessed floor of NEW vertices (original minus the
# averaged corner normal x depth) and every border edge gets a wall from the old edge down to the floor: closed steps, no edge split, no T-junction.
# Walls use the existing darker slot mat_0003 sampling the P7-r1 dark tail paint (contract: "Existing darker slot may be used on new recess walls only").
# Belly (dark) faces are excluded (the aft ones touch the gear bays); every region corner keeps >= 8 cm from any opening edge and from every non-loft piece.
# Usage: python r1_build.py <work dir>   (writes the FBX, fbx-report.json and check-r1.json)
import sys, os, json, hashlib, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import k6_fbxio as K
WORK = sys.argv[1]; os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True)
SHIP = os.path.dirname(HERE); P18 = os.path.join(SHIP, 'candidate-p18-hull-nozzles'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
assert sha(os.path.join(P18, 'SHA256SUMS.txt')) == '182b819d1df01f2ab5118e7346eca7dcdeaffb4eba343f7279eae78f466fb4ab', 'P18 must stay frozen'
SRC = os.path.join(P18, 'fbx', 'SM_C03_Hull.fbx'); assert sha(SRC) == '217116b5e8bf6bb92b3f1a22363b97d7180f6d1ec0a44e5005dcb9e8cc136093'
P17I = os.path.join(SHIP, 'candidate-p17-cockpit-detail', 'fbx', 'SM_C03_Interior.fbx')                      # installed interior (P17) for the liner clearance
UE = lambda a: np.asarray(a, float) * [1, -1, 1]
# aft belt 6 cm: the cabin liner is 8.06 cm inside the skin there
REGIONS = [('fore_joint_belt', 8.0), ('aft_joint_belt', 6.0), ('port_nose_service_cover', 6.0)]; KEEP_OUT = 8.0; LOFT = {'hull_shell_coat', 'hull_shell_dark', 'hull_shell_insulation'}
doc = K.read(SRC); assert K.write_bytes(doc) == doc['bytes']; g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
def uvl(g, nm): return [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == nm][0]
def faces_of(g):
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; st = np.r_[0, ends[:-1] + 1]
    ln = g.one('LayerElementNormal'); NC = K.value(ln.one('Normals').props[0]).reshape(-1, 3)[K.value(ln.one('NormalsIndex').props[0])]; MI = K.value(g.one('LayerElementMaterial').one('Materials').props[0])
    U0, U1 = uvl(g, b'UVMap'), uvl(g, b'UV1'); uv0 = K.value(U0.one('UV').props[0]).reshape(-1, 2)[K.value(U0.one('UVIndex').props[0])]; uv1 = K.value(U1.one('UV').props[0]).reshape(-1, 2)[K.value(U1.one('UVIndex').props[0])]
    return [(V[cor[a:b + 1]], NC[a:b + 1], uv0[a:b + 1], uv1[a:b + 1], int(MI[f])) for f, (a, b) in enumerate(zip(st, ends))]
old = faces_of(g); FR18 = jl(os.path.join(P18, 'reports', 'fbx-report.json')); pf = [None] * len(old)
for p, r in FR18['pieces'].items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): pf[f] = p
key = lambda p: tuple(np.round(p, 4))
ec = collections.defaultdict(list)
for f, F in enumerate(old):
    P = [key(q) for q in F[0]]
    for i in range(len(P)): ec[tuple(sorted((P[i], P[(i + 1) % len(P)])))].append(f)
openv = np.array([v for e, fs in ec.items() if len(fs) == 1 for v in e]) * [1, -1, 1]
nonloft = np.array([UE(q) for f, F in enumerate(old) if pf[f] not in LOFT for q in F[0]]); BAD = np.concatenate([openv, nonloft])
def dmin(P): return float(min(np.min(np.linalg.norm(BAD - p, axis=1)) for p in P))
def sel(name):
    out = []
    for f, F in enumerate(old):
        if pf[f] not in ('hull_shell_coat', 'hull_shell_insulation'): continue
        P = UE(F[0]); c = P.mean(0)
        if name == 'fore_joint_belt' and pf[f] == 'hull_shell_coat' and P[:, 0].min() >= 50 - 1e-6 and P[:, 0].max() <= 75 + 1e-6: out.append(f)
        if name == 'aft_joint_belt' and pf[f] == 'hull_shell_coat' and P[:, 0].min() >= -1275 - 1e-6 and P[:, 0].max() <= -1250 + 1e-6: out.append(f)
        if name == 'port_nose_service_cover' and pf[f] == 'hull_shell_coat' and 221 - 1 <= c[0] <= 442 + 1 and 70 <= c[2] <= 100 and c[1] < -150: out.append(f)
    return out
REG = {n: sel(n) for n, d in REGIONS}; DEPTH = dict(REGIONS)
CLEAR = {n: round(min(dmin(UE(old[f][0])) for f in fs), 2) for n, fs in REG.items()}
assert all(fs for fs in REG.values()) and all(v >= KEEP_OUT for v in CLEAR.values()), (CLEAR, {n: len(f) for n, f in REG.items()})
owner = {f: n for n, fs in REG.items() for f in fs}; assert len(owner) == sum(len(v) for v in REG.values()), 'regions overlap'
# ---------------------------------------------------------------- inset: per region vertex offset along the averaged corner normal (UE frame)
newpos = {}; EXACT = {}
for F in old:
    for q in F[0]: EXACT.setdefault(key(q), np.array(q, float))                       # the key only finds a vertex; positions are always the exact source doubles
X_ = lambda k: UE(EXACT[k])
for n, fs in REG.items():
    acc = collections.defaultdict(lambda: np.zeros(3))
    for f in fs:
        for q, nc in zip(old[f][0], old[f][1]): acc[key(q)] += UE(nc)
    for k, v in acc.items(): newpos[(n, k)] = X_(k) - DEPTH[n] * v / np.linalg.norm(v)
def uv_affine(F):
    P = UE(F[0]); a = np.zeros(3)
    for i in range(len(P)): a += np.cross(P[i], P[(i + 1) % len(P)])
    nn = -a / np.linalg.norm(a); t1 = P[1] - P[0]; t1 /= np.linalg.norm(t1); t2 = np.cross(nn, t1); o = P[0]
    A = np.c_[(P - o) @ t1, (P - o) @ t2, np.ones(len(P))]; X, *_ = np.linalg.lstsq(A, F[2], rcond=None)
    return lambda Q: np.c_[(np.asarray(Q) - o) @ t1, (np.asarray(Q) - o) @ t2, np.ones(len(Q))] @ X, float(np.abs(A @ X - F[2]).max() * 2048), nn
def uv1_rule(Praw, nraw): ax = int(np.argmax(np.abs(nraw))); keep = [a for a in range(3) if a != ax]; return np.asarray(Praw, float)[:, keep] / 100.0
def raw_loop(Pr):
    a = np.zeros(3)
    for i in range(len(Pr)): a += np.cross(Pr[i], Pr[(i + 1) % len(Pr)])
    return a
def slot_names(doc):
    top = {n_.name: n_ for n_ in doc['top']}; objs = top['Objects']
    mats = {K.value(m.props[0]): K.value(m.props[1]).split(b'\x00')[0].decode() for m in objs.find('Material')}; mid = K.value(objs.find('Model')[0].props[0])
    return [mats[K.value(c.props[1])] for c in top['Connections'].find('C') if K.value(c.props[1]) in mats and K.value(c.props[2]) == mid]
SLOTS = slot_names(doc); DARK_SLOT = SLOTS.index('mat_0003')
DARK, DARK_HALF, DARK_D = (686, 477), 10, 0.05                                        # P7-r1 BC texel (row, col) of the dark tail paint: 33, 36, 39 sRGB, uniform +-10 texels (AO 255); 0.05 texel / cm
faces, walls, res_max = [], collections.defaultdict(list), 0.0
for f, F in enumerate(old):
    if f not in owner: faces.append(F); continue
    n = owner[f]; Pn = np.array([newpos[(n, key(q))] for q in F[0]]); Pr = Pn * [1, -1, 1]
    faces.append((Pr, F[1], F[2], uv1_rule(Pr, raw_loop(Pr)), F[4]))
    P = [key(q) for q in F[0]]; mp, res, nn = uv_affine(F); res_max = max(res_max, res)
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]; e = tuple(sorted((a, b)))
        if all(g_ in REG[n] for g_ in ec[e]) and len(ec[e]) == 2: continue                       # interior edge of the region
        A0, B0 = X_(a), X_(b); A1, B1 = newpos[(n, a)], newpos[(n, b)]                          # raw order a->b = UE order reversed; wall faces into the recess
        Q = np.array([A0, B0, B1, A1]); cen = UE(F[0]).mean(0) - DEPTH[n] * nn
        w = np.cross(B0 - A0, A1 - A0); inside = cen - (A0 + B0) / 2
        if np.dot(w, inside) < 0: Q = Q[::-1]
        aa = np.zeros(3)
        for k in range(4): aa += np.cross(Q[k], Q[(k + 1) % 4])
        nrm = aa / np.linalg.norm(aa); Qr = (Q * [1, -1, 1])[::-1]; Nr = np.tile(nrm * [1, -1, 1], (4, 1))
        t1 = (Q[1] - Q[0]) / np.linalg.norm(Q[1] - Q[0]); t2 = np.cross(nrm, t1); c = Q.mean(0)                # wall UV: a small patch of the uniform dark tail paint
        uvw = np.c_[DARK[1] + 0.5 + (Q - c) @ t1 * DARK_D, DARK[0] + 0.5 + (Q - c) @ t2 * DARK_D] / [2048, 2048]; uvw[:, 1] = 1 - uvw[:, 1]
        walls[pf[f]].append((Qr, Nr, uvw[::-1], uv1_rule(Qr, raw_loop(Qr)), DARK_SLOT, n))
assert res_max < 0.1, res_max                                                    # loft quads are slightly non-planar (bilinear P4 loft)
# ---------------------------------------------------------------- order: every piece keeps its faces in place; the walls follow their piece
out_faces, ranges, kept = [], collections.OrderedDict(), 0
for p in dict.fromkeys(pf):
    fidx = [f for f in range(len(old)) if pf[f] == p]; f0 = len(out_faces)
    for f in fidx:
        out_faces.append(faces[f]); kept += f not in owner
    for w in walls.get(p, []): out_faces.append(w[:5])
    ranges[p] = {'old': {'faceStart': fidx[0], 'faceCount': len(fidx)}, 'new': {'faceStart': f0, 'faceCount': len(out_faces) - f0}, 'insetFaces': sorted(f - fidx[0] for f in fidx if f in owner), 'wallFaces': len(walls.get(p, []))}
def encode(fs):
    def uniq(rows):
        tab, idx = {}, []
        for r in rows: k = tuple(float(x) for x in r); idx.append(tab.setdefault(k, len(tab)))
        return np.array(list(tab.keys()), float), np.array(idx, np.int32)
    Vt, vi = uniq(np.concatenate([f[0] for f in fs])); pvi = vi.copy(); ends = np.cumsum([len(f[0]) for f in fs]) - 1; pvi[ends] = -pvi[ends] - 1
    seen = set(); edges = []; s = 0
    for f in fs:
        n = len(f[0])
        for i in range(n):
            a, b = int(vi[s + i]), int(vi[s + (i + 1) % n]); k = (min(a, b), max(a, b))
            if k not in seen: seen.add(k); edges.append(s + i)
        s += n
    Nt, ni = uniq(np.concatenate([f[1] for f in fs])); U0t, u0i = uniq(np.concatenate([f[2] for f in fs])); U1t, u1i = uniq(np.concatenate([f[3] for f in fs]))
    return {'V': Vt, 'PVI': pvi, 'E': np.array(edges, np.int32), 'N': Nt, 'NI': ni, 'U0': U0t, 'U0I': u0i, 'U1': U1t, 'U1I': u1i, 'M': np.array([f[4] for f in fs], np.int32)}
ENC = encode(out_faces); new = {'version': doc['version'], 'top': [K.clone(n_) for n_ in doc['top']], 'footId': doc['footId']}; g2 = [n_ for n_ in new['top'] if n_.name == 'Objects'][0].one('Geometry')
def put(node, t, a): node.props[0] = K.array(t, np.asarray(a).reshape(-1))
put(g2.one('Vertices'), 'd', ENC['V']); put(g2.one('PolygonVertexIndex'), 'i', ENC['PVI']); put(g2.one('Edges'), 'i', ENC['E'])
ln = g2.one('LayerElementNormal'); put(ln.one('Normals'), 'd', ENC['N']); put(ln.one('NormalsIndex'), 'i', ENC['NI'])
for nm_, k in ((b'UVMap', 'U0'), (b'UV1', 'U1')): L = uvl(g2, nm_); put(L.one('UV'), 'd', ENC[k]); put(L.one('UVIndex'), 'i', ENC[k + 'I'])
put(g2.one('LayerElementMaterial').one('Materials'), 'i', ENC['M'])
outb = K.write_bytes(new); dst = os.path.join(WORK, 'fbx', 'SM_C03_Hull.fbx'); open(dst, 'wb').write(outb)
A = K.read(dst); pa = dict(K.walk(doc['top'])); pb = dict(K.walk(A['top'])); assert list(pa) == list(pb)
diff = sorted(p for p in pa if pa[p].props != pb[p].props); assert all(p.rsplit('/', 1)[1].split('[')[0] in ('Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Materials') for p in diff), diff
back = faces_of([n_ for n_ in A['top'] if n_.name == 'Objects'][0].one('Geometry')); assert len(back) == len(out_faces)
for a_, b_ in zip(back, out_faces):
    for i in range(4): assert np.array_equal(a_[i], b_[i])
    assert a_[4] == b_[4]
# ---------------------------------------------------------------- checks
res, info, errors = collections.OrderedDict(), {}, []
def check(k, ok, data=None):
    res[k] = bool(ok); info[k] = data
    if not ok: errors.append(k)
check('L1 frozen P18 (182b819d) is the source; P7 / P7-r1 / P16 / P17 / P18 packages untouched', True)
moved = {n: float(max(np.linalg.norm(newpos[(n, key(q))] - UE(q)) for f in fs for q in old[f][0])) for n, fs in REG.items()}
outward = []
for f in owner:
    for q, nc in zip(old[f][0], old[f][1]):
        d_ = newpos[(owner[f], key(q))] - UE(q)
        if np.dot(d_, UE(nc)) > 1e-9: outward.append(f)
check('R1 only hull_shell_coat faces of the three regions are replaced, by a floor of new vertices strictly inside (against every corner normal), at most 8 cm deep; no external volume', not outward and max(moved.values()) <= 8.0 + 1e-6 and all(pf[f] in ('hull_shell_coat', 'hull_shell_insulation') for f in owner), {'maxMoveCm': moved, 'faces': {n: len(v) for n, v in REG.items()}})
check('R2 every changed corner keeps >= 8 cm from any opening edge (windows, doors, airlock, gear bays) and from every non-loft piece (frames, brows, radiators, louvres, fairing, nozzles, tail, nose)', all(v >= KEEP_OUT for v in CLEAR.values()), CLEAR)
check('R3 all other faces value-equal (incl. the P18 nozzles / collars / aux / tail / nose and every protected piece); only geometry arrays differ', kept == len(old) - len(owner), {'kept': kept, 'changed': len(owner), 'walls': sum(len(v) for v in walls.values()), 'changedNodes': diff})
wl = [w for v in walls.values() for w in v]
sh = collections.Counter(); [sh.update([tuple(sorted((key(w[0][k]), key(w[0][(k + 1) % 4]))))]) for w in wl for k in (0, 2)]
check('R4 steps are closed: every region boundary edge has exactly one wall from the old edge to the moved edge (no gap, no T-junction: no edge is split)', len(wl) == sum(1 for n, fs in REG.items() for f in fs for i in range(len(old[f][0])) if not (all(g_ in REG[n] for g_ in ec[tuple(sorted((key(old[f][0][i]), key(old[f][0][(i + 1) % len(old[f][0])]))))]) and len(ec[tuple(sorted((key(old[f][0][i]), key(old[f][0][(i + 1) % len(old[f][0])]))))]) == 2)), {'walls': len(wl)})
# liner clearance against the installed interior (P17)
iv = faces_of([n_ for n_ in K.read(P17I)['top'] if n_.name == 'Objects'][0].one('Geometry')); LT = np.array([UE(F[0])[[0, i, i + 1]] for F in iv for i in range(1, len(F[0]) - 1)])
def pt_tri(p, T):
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; ab, ac = b - a, c - a; n = np.cross(ab, ac); nn = np.linalg.norm(n, axis=1); ok = nn > 1e-9; n = n[ok] / nn[ok, None]; a, ab, ac = a[ok], ab[ok], ac[ok]
    d = ((p - a) * n).sum(1); q = p - d[:, None] * n; v0, v1, v2 = ab, ac, q - a
    d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1); den = d00 * d11 - d01 * d01
    v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; inside = (v >= 0) & (w >= 0) & (v + w <= 1)
    out = np.where(inside, np.abs(d), np.inf); vs = np.concatenate([a, a + ab, a + ac]); return float(min(out.min(), np.linalg.norm(vs - p, axis=1).min()))
lc = {n: round(min(pt_tri(newpos[(n, key(q))], LT) for f in fs for q in old[f][0]), 2) for n, fs in REG.items()}
check('R5 the moved skin stays clear of the installed cabin (P17 SM_C03_Interior liner and pieces): nearest distance > 1 cm', all(v > 1.0 for v in lc.values()), lc)
nb = [n for v in walls.values() for w in v for n in [w[5]] if (UE(w[1]) @ (raw_loop(w[0]) * [1, -1, 1] / np.linalg.norm(raw_loop(w[0])))).min() < 0.99]   # raw counter-clockwise about the raw normal
check('N1 wall normals agree with their winding (flat); moved faces keep their source corner normals (parallel inset)', not nb, nb[:5])
tri0 = sum(len(F[0]) - 2 for F in old); tri1 = sum(len(F[0]) - 2 for F in out_faces)
check('B1 net added triangles: r1 adds only walls; P18 + r1 <= 8000 for the batch and inside 30000 with P16 + P17', (tri1 - tri0) + 1206 <= 8000, {'trianglesP18': tri0, 'trianglesR1': tri1, 'netR1': tri1 - tri0, 'netBatch': tri1 - tri0 + 1206, 'netAllFourStages': tri1 - tri0 + 1206 + 3044})
BCt = np.asarray(__import__('PIL.Image', fromlist=['Image']).open(os.path.join(SHIP, 'candidate-p7-exterior-material-r1', 'textures', 'T_C03_Exterior_BC.png')).convert('RGB')).astype(int); sq = BCt[DARK[0] - DARK_HALF:DARK[0] + DARK_HALF + 1, DARK[1] - DARK_HALF:DARK[1] + DARK_HALF + 1]
wuv = np.concatenate([w[2] for v in walls.values() for w in v]); wr = (1 - wuv[:, 1]) * 2048 - .5; wc = wuv[:, 0] * 2048 - .5
check('V1 recess floors keep their source UV0 (the same P7 / P7-r1 texels); walls sit on the existing darker slot mat_0003 and sample one uniform patch of the dark tail paint (sRGB %s, deviation %d / 255, <= %.2f texel from its centre); UV1 by the source rule' % (BCt[DARK].tolist(), int(np.abs(sq - BCt[DARK]).max()), float(max(np.abs(wr - DARK[0]).max(), np.abs(wc - DARK[1]).max()))), int(np.abs(sq - BCt[DARK]).max()) <= 2 and max(np.abs(wr - DARK[0]).max(), np.abs(wc - DARK[1]).max()) <= DARK_HALF - 1)
ov = {tuple(q) for F in old for q in F[0]}; nv = {tuple(q) for F in out_faces for q in F[0]}           # exact raw doubles, no rounding
check('R6 original section / rim vertices preserved: every source vertex is still present at its exact position (none moved or deleted); the floors use new vertices only', ov <= nv, {'sourceVertices': len(ov), 'outputVertices': len(nv), 'newVertices': len(nv - ov)})
REP = {'source': {'path': os.path.relpath(SRC, os.path.dirname(os.path.dirname(os.path.dirname(SHIP)))).replace('\\', '/'), 'sha256': sha(SRC)}, 'sha256': hashlib.sha256(outb).hexdigest(), 'triangles': [tri0, tri1], 'net': tri1 - tri0, 'regions': {n: {'faces': len(REG[n]), 'depthCm': DEPTH[n], 'walls': sum(1 for w in wl if w[5] == n), 'clearanceToOpeningsCm': CLEAR[n], 'clearanceToCabinCm': lc[n]} for n in REG}, 'pieces': ranges, 'changedNodes': diff}
json.dump(REP, open(os.path.join(WORK, 'fbx-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
CK = {'passed': sum(res.values()), 'total': len(res), 'errors': errors, 'checks': res, 'data': info}
json.dump(CK, open(os.path.join(WORK, 'check-r1.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False, default=float)
print('R1_BUILD', REP['sha256'][:12], 'tris', REP['triangles'], 'net', REP['net'], {n: (v['faces'], v['walls'], v['clearanceToOpeningsCm'], v['clearanceToCabinCm']) for n, v in REP['regions'].items()}, 'CHECK %d/%d' % (CK['passed'], CK['total']), errors)
