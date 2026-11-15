# ART-WORLD-12 candidate-main-p0 (Claude, MAIN565): 寂静中继 silent_relay 000, 002-006, 004/restored (4 meshes).
#   REBUILT from the frozen ART-WORLD-04 staging-p0 w04_sites.py primitives (read-only): SM_W04_Relay_RecoveryCradle (000) and SM_W04_Relay_SpineSegment (002 / 003):
#     every box / beam (any orientation) rebuilt INSIDE itself in its own frame (chord chamfers 12 cm, dark members <= 8 cm); the cradle's core prism keeps
#     its original triangles and normals (UV only).
#   UV-ONLY raw swaps (UV, UVIndex, Tangents, Binormals; every other record byte-identical): SM_W04_Relay_TornPanel (004 / 005 / 006, one shared mesh -> all three
#     stay equally worn) and SM_W06_Relay_ArrayRestored (the Online visual of 004, ART-WORLD-06 candidate-p0): their plates map to the WORN / REST regions.
# Usage: python r2_build.py <out dir>
import sys, os, json, hashlib, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-12-silent-relay-surfaces-main565.json'); CT = jl(CONP); LAY = jl(os.path.join(HERE, 'r2_layout.json')); N = LAY['page']; ST = LAY['strips']; GEO = LAY['geometry']
W04 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0'); sys.path.insert(1, os.path.join(W04, 'source')); import w04_sites as W4          # frozen, read-only
SITE = W4.silent_relay(); PIECES = {p.name: p for p in SITE['unique']}; PIECES['SM_W04_Relay_SpineSegment'] = W4.shared()['SM_W04_Relay_SpineSegment']; STR, DRK, PNL = W4.STR, W4.DRK, 'MI_W04_GreyPanel'
PART = {}
for q in CT['scope']['parts']:
    if q['group'] != 'main': continue
    name = q['activeAsset'].rsplit('/', 1)[1] if 'activeAsset' in q else q['source']['path'].rsplit('\\', 1)[1][:-4]; assert sha(q['source']['path']) == q['source']['sha256'], q['id']
    PART.setdefault(name, {'instances': [], 'source': q['source'], 'installed': q.get('installed'), 'activeAsset': q.get('activeAsset'), 'slots': q['slots'], 'triangles': q['triangles']})['instances'].append({'id': q['id'], 'assembly': q['assembly']})
REBUILT = ['SM_W04_Relay_RecoveryCradle', 'SM_W04_Relay_SpineSegment']; UVONLY = {'SM_W04_Relay_TornPanel': 'WORN', 'SM_W06_Relay_ArrayRestored': 'REST'}
assert set(PART) == set(REBUILT) | set(UVONLY), sorted(PART)
def prism(lo, hi, axis, chs):
    i, j = [k for k in range(3) if k != axis]; c = [(lo[i], lo[j]), (hi[i], lo[j]), (hi[i], hi[j]), (lo[i], hi[j])]; poly = []
    for k in range(4):
        P = np.array(c[k]); a = np.array(c[k - 1]); b = np.array(c[(k + 1) % 4]); ch = chs[k]
        poly += [P + ch * (a - P) / np.linalg.norm(a - P), P + ch * (b - P) / np.linalg.norm(b - P)] if ch > 0 else [P]
    def pt(q, s): v = np.zeros(3); v[i], v[j], v[axis] = q[0], q[1], s; return v
    F = []; cen = np.mean(poly, 0)
    for k in range(len(poly)):
        a, b = poly[k], poly[(k + 1) % len(poly)]; m = (a + b) / 2 - cen; e = b - a; n2 = np.array([e[1], -e[0]]); n2 = n2 / np.linalg.norm(n2); n2 = n2 if n2 @ m > 0 else -n2
        n = np.zeros(3); n[i], n[j] = n2; F.append((np.array([pt(a, lo[axis]), pt(b, lo[axis]), pt(b, hi[axis]), pt(a, hi[axis])]), n, 'chamfer' if (abs(n2[0]) > 1e-6 and abs(n2[1]) > 1e-6) else 'main'))
    for s, sg in ((lo[axis], -1), (hi[axis], 1)):
        n = np.zeros(3); n[axis] = sg; F.append((np.array([pt(q, s) for q in poly]), n, 'cap'))
    return F
def fan(poly): return [(0, k, k + 1) for k in range(1, len(poly) - 1)]                  # every face here is convex
def px(col, row): return np.array([col / N, 1.0 - row / N])
def swatch(name, P):
    s = LAY['swatches'][name] + LAY['swatchWidth'] / 2; r0 = (LAY['swatchRow'][0] + LAY['swatchRow'][1]) / 2; d = P - P.mean(0); a = np.argsort(-np.abs(d).max(0))[:2]
    return np.array([px(s + 0.002 * q[a[0]], r0 + 0.002 * q[a[1]]) for q in d])
def strip_local(key, Ploc, axis, across):
    S = ST[key]; r0, r1 = S['rows']; h = r1 - r0; a0, a1 = Ploc[:, across].min(), Ploc[:, across].max(); t = (Ploc[:, across] - a0) / max(a1 - a0, 1e-6)
    return np.array([[p[axis] / S['periodCm'], 1.0 - (r0 + 0.5 + tt * (h - 1)) / N] for p, tt in zip(Ploc, t)])
def region(key, P):
    R_ = ST[key]; c0, c1 = R_['cols']; r0, r1 = R_['rows']; W, H = c1 - c0 + 1, r1 - r0 + 1
    return np.array([px(c0 + (p[0] + R_['widthCm'] / 2) / R_['widthCm'] * W, r0 + (R_['heightCm'] / 2 - p[2]) / R_['heightCm'] * H) for p in P])
def core(P, ctr, z0, z1):
    R_ = ST['CORE']; c0, c1 = R_['cols']; r0, r1 = R_['rows']; th = np.arctan2(P[:, 1] - ctr[1], P[:, 0] - ctr[0]) % (2 * math.pi)
    if th.max() - th.min() > math.pi: th = np.where(th < math.pi, th + 2 * math.pi, th)
    th = np.minimum(th, 2 * math.pi)
    return np.array([px(c0 + 0.5 + t_ / (2 * math.pi) * (c1 - c0), r0 + 0.5 + (z1 - p[2]) / max(z1 - z0, 1e-6) * (r1 - r0)) for t_, p in zip(th, P)])
def tangent_corners(V, uv, NC):
    n = len(V) // 3; P = V.reshape(n, 3, 3); U = uv.reshape(n, 3, 2); e1 = P[:, 1] - P[:, 0]; e2 = P[:, 2] - P[:, 0]; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(np.abs(r) < 1e-20, 1e-20, r)
    T = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]; Bv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
    Nn = NC.reshape(n, 3, 3); Tc = np.repeat(T[:, None], 3, 1); Tc = Tc - (Tc * Nn).sum(-1, keepdims=True) * Nn; Tc /= np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20)
    sgn = np.sign((np.cross(Nn, Tc) * np.repeat(Bv[:, None], 3, 1)).sum(-1)); sgn[sgn == 0] = 1; Bc = np.cross(Nn, Tc) * sgn[..., None]
    return Tc.reshape(-1, 3), Bc.reshape(-1, 3)
def uniq(rows, dec=9):
    tab, ix = {}, []
    for r_ in np.asarray(rows).round(dec): k = tuple(float(x) for x in r_); ix.append(tab.setdefault(k, len(tab)))
    return np.array(list(tab.keys()), float), np.array(ix, np.int32)
put = lambda nd, t, a: nd.props.__setitem__(0, K.array(t, np.asarray(a).reshape(-1)))
geom = lambda doc: [x for x in [nd for nd in doc['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
tkey = lambda C3: tuple(sorted(tuple(np.round(v, 2)) for v in C3))
REP = {'schema': 'r2-build/1', 'contract': sha(CONP), 'layout': sha(os.path.join(HERE, 'r2_layout.json')), 'w04Sites': sha(os.path.join(W04, 'source', 'w04_sites.py')), 'pieces': {}}; RT, RU, RS, RP = [], [], [], []
# ================================================================ rebuilt
for name in REBUILT:
    part = PART[name]; p = PIECES[name]; piv = np.zeros(3) if name == 'SM_W04_Relay_SpineSegment' else p.pivot
    if name != 'SM_W04_Relay_SpineSegment': assert np.allclose(piv, part['instances'][0]['assembly']['locationUeCm']), name
    doc = K.read(part['source']['path']); g = geom(doc); slots = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in [nd for nd in doc['top'] if nd.name == 'Objects'][0].kids if x.name == 'Material']; assert slots == p.slots == part['slots']
    V0 = K.value(g.one('Vertices').props[0]).reshape(-1, 3); P0 = K.value(g.one('PolygonVertexIndex').props[0]); c0 = np.where(P0 < 0, -P0 - 1, P0); tri0 = len(c0) // 3; assert tri0 == part['triangles']
    ln0 = g.one('LayerElementNormal'); NC0 = K.value(ln0.one('Normals').props[0]).reshape(-1, 3)[K.value(ln0.one('NormalsIndex').props[0])].reshape(-1, 3, 3); M0 = np.asarray(K.value(g.one('LayerElementMaterial').one('Materials').props[0])).astype(int)
    RAW0 = V0[c0].reshape(-1, 3, 3); LOOK = {tkey(t): f for f, t in enumerate(RAW0)}; used0 = set(); pivS = piv[[1, 0, 2]]; starts = np.cumsum([0] + [len(v) for v in p.V])
    BLO, BHI = V0.min(0)[[1, 0, 2]], V0.max(0)[[1, 0, 2]]                                       # the piece's outer bounds (piece-local UE)
    tris, ncs, uvs, sl_, own, wrapu, contain, kinds = [], [], [], [], [], [], [], {}
    for k, (Vs, Fk, Sk) in enumerate(zip(p.V, p.F, p.S)):
        Vs = np.asarray(Vs); slot = p.slots[int(Sk[0])]; rawP = Vs - pivS; ue = Vs[:, [1, 0, 2]] - piv
        if len(Vs) == 8:
            E = [ue[4] - ue[0], ue[2] - ue[0], ue[1] - ue[0]]; hh = np.array([np.linalg.norm(e) / 2 for e in E]); A = np.stack([e / np.linalg.norm(e) for e in E], 1); c = ue.mean(0); assert np.allclose(A.T @ A, np.eye(3), atol=1e-6)
            ax = int(np.argmax(hh)); cr = sorted([2 * hh[q] for q in range(3) if q != ax])
            ch = min(GEO['chordChamferCm'] if slot == STR else GEO['chamferDarkMaxCm'], GEO['chamferDarkFraction'] * cr[0])
            oblique = not np.allclose(np.abs(A), np.round(np.abs(A)), atol=1e-6); onBounds = bool(((np.abs(ue - BLO) < 0.01) | (np.abs(ue - BHI) < 0.01)).any())
            if oblique and onBounds: ch = 0.0                                                     # an oblique member that sets the piece's outer bounds keeps its edges (bounds preserved)
            F = prism(-hh, hh, ax, [ch] * 4); kinds[k] = {'slot': slot, 'kind': 'chord' if slot == STR else 'dark', 'chamfer': round(ch, 3), 'obliqueOnBounds': oblique and onBounds}
            for poly, n_l, tag in F:
                Pw = c + poly @ A.T; n = A @ n_l
                if tag == 'cap': U = swatch('paint' if slot == STR else 'dark', Pw); wr = False
                else:
                    across = max([q for q in range(3) if q != ax and abs(n_l[q]) < 0.5] or [q for q in range(3) if q != ax], key=lambda q: np.ptp(poly[:, q]))
                    U = strip_local('M' if tag == 'chamfer' else ('S' if slot == STR else 'D'), poly, ax, across); wr = True
                for a, b, cc in fan(poly): tris.append(Pw[[a, b, cc]]); ncs.append(np.array([n, n, n])); uvs.append(U[[a, b, cc]]); sl_.append(p.slots.index(slot)); own.append(k); wrapu.append(wr); contain.append(float(max(0, (np.abs(poly[[a, b, cc]]) - hh).max())))
        else:
            ctr = ue.mean(0); z0, z1 = ue[:, 2].min(), ue[:, 2].max(); kinds[k] = {'slot': slot, 'kind': 'prism-kept'}
            for f in np.asarray(Fk) - starts[k]:
                key = tkey(rawP[f]); assert key in LOOK, (name, k); fi = LOOK[key]; used0.add(fi); C3 = RAW0[fi][:, [1, 0, 2]]; Nc = NC0[fi][:, [1, 0, 2]]; n = Nc.mean(0); n = n / np.linalg.norm(n)
                U = core(C3, ctr, z0, z1) if abs(n[2]) < 0.9 else swatch('core', C3); assert p.slots[M0[fi]] == slot
                tris.append(C3); ncs.append(Nc); uvs.append(U); sl_.append(p.slots.index(slot)); own.append(-1 - k); wrapu.append(False); contain.append(0.0)
    TR = np.array(tris); NCs = np.array(ncs); UV = np.array(uvs); SL = np.array(sl_); OW = np.array(own); WR = np.array(wrapu)
    UV[WR, :, 0] -= np.floor(UV[WR, :, 0].min(1))[:, None]                                   # small |u| on the u-periodic strips (MAIN564 lesson)
    open_edges = 0
    for b in set(o for o in OW.tolist() if o >= 0):
        Ed = {}
        for t in TR[OW == b]:
            for i in range(3): kk = tuple(sorted((tuple(t[i].round(5)), tuple(t[(i + 1) % 3].round(5))))); Ed[kk] = Ed.get(kk, 0) + 1
        open_edges += sum(1 for v in Ed.values() if v != 2)
    RAW = TR[:, :, [1, 0, 2]].copy(); NRAW = NCs[:, :, [1, 0, 2]]
    for f in range(len(RAW)):
        if OW[f] >= 0 and np.cross(RAW[f, 1] - RAW[f, 0], RAW[f, 2] - RAW[f, 0]) @ NRAW[f, 0] < 0: RAW[f, [1, 2]] = RAW[f, [2, 1]]; UV[f, [1, 2]] = UV[f, [2, 1]]; TR[f, [1, 2]] = TR[f, [2, 1]]
    Vt, vi = uniq(RAW.reshape(-1, 3)); pvi = vi.copy(); pvi[2::3] = -pvi[2::3] - 1; seen, edges = set(), []
    for f in range(len(RAW)):
        for i in range(3):
            a, b = int(vi[3 * f + i]), int(vi[3 * f + (i + 1) % 3]); kk = (min(a, b), max(a, b))
            if kk not in seen: seen.add(kk); edges.append(3 * f + i)
    Nt, ni = uniq(NRAW.reshape(-1, 3)); U0, u0i = uniq(UV.reshape(-1, 2)); TA, BA = tangent_corners(RAW.reshape(-1, 3), UV.reshape(-1, 2), NRAW.reshape(-1, 3))
    new = {'version': doc['version'], 'top': [K.clone(nd) for nd in doc['top']], 'footId': doc['footId']}; g2 = geom(new); smooth0 = int(np.asarray(K.value(g2.one('LayerElementSmoothing').one('Smoothing').props[0]))[0])
    put(g2.one('Vertices'), 'd', Vt); put(g2.one('PolygonVertexIndex'), 'i', pvi)
    if g2.one('Edges') is not None: put(g2.one('Edges'), 'i', np.array(edges, np.int32))
    put(g2.one('LayerElementSmoothing').one('Smoothing'), 'i', np.full(len(RAW), smooth0, np.int32)); ln = g2.one('LayerElementNormal'); put(ln.one('Normals'), 'd', Nt); put(ln.one('NormalsIndex'), 'i', ni)
    uvl = g2.find('LayerElementUV'); assert len(uvl) == 1 and K.value(uvl[0].one('Name').props[0]) == b'UV0'; put(uvl[0].one('UV'), 'd', U0); put(uvl[0].one('UVIndex'), 'i', u0i)
    put(g2.one('LayerElementTangent').one('Tangents'), 'd', TA); put(g2.one('LayerElementBinormal').one('Binormals'), 'd', BA); put(g2.one('LayerElementMaterial').one('Materials'), 'i', SL.astype(np.int32))
    dst = os.path.join(OUT, 'fbx', name + '.fbx'); data = K.write_bytes(new); open(dst, 'wb').write(data); V2 = K.value(geom(K.read(dst)).one('Vertices').props[0]).reshape(-1, 3)
    bErr = float(max(np.abs(V2.min(0) - V0.min(0)).max(), np.abs(V2.max(0) - V0.max(0)).max()))
    REP['pieces'][name] = {'mode': 'rebuilt', 'instances': [i['id'] for i in part['instances']], 'fbx': 'fbx/%s.fbx' % name, 'sha256': hashlib.sha256(data).hexdigest(), 'source': part['source'], 'installed': part['installed'], 'activeAsset': part['activeAsset'],
                           'slots': slots, 'uvLayers': ['UV0'], 'trianglesBefore': tri0, 'trianglesAfter': int(len(RAW)), 'primitives': len(p.V), 'keptPrismTriangles': len(used0),
                           'kinds': {kk: sum(1 for v in kinds.values() if v['kind'] == kk) for kk in sorted({v['kind'] for v in kinds.values()})}, 'insideOwnSolidMaxViolationCm': round(max(contain), 6), 'openEdgesRebuilt': open_edges,
                           'outerBoundsErrCm': round(bErr, 5), 'uv0Range': [U0.min(0).round(4).tolist(), U0.max(0).round(4).tolist()]}
    RT.append(TR); RU.append(UV); RS += [p.slots[s] for s in SL]; RP += [name] * len(TR)
# ================================================================ UV-only
for name, reg in UVONLY.items():
    part = PART[name]; doc = K.read(part['source']['path']); assert K.write_bytes(doc) == doc['bytes']; g = geom(doc); objs = [nd for nd in doc['top'] if nd.name == 'Objects'][0]
    slots = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in objs.kids if x.name == 'Material']; assert slots == part['slots']
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); assert (PVI[2::3] < 0).all(); cor = np.where(PVI < 0, -PVI - 1, PVI); nt = len(cor) // 3
    MI = np.asarray(K.value(g.one('LayerElementMaterial').one('Materials').props[0])).astype(int); ln = g.one('LayerElementNormal'); NC = K.value(ln.one('Normals').props[0]).reshape(-1, 3)[K.value(ln.one('NormalsIndex').props[0])]
    par = list(range(len(V)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for t in range(nt):
        a, b, cc = cor[3 * t:3 * t + 3]; ra = find(a); par[find(b)] = ra; par[find(cc)] = ra
    comp = np.array([find(cor[3 * t]) for t in range(nt)]); L3 = V[cor].reshape(-1, 3, 3)[:, :, [1, 0, 2]]; Nue = NC.reshape(-1, 3, 3).mean(1)[:, [1, 0, 2]]
    box = {c_: (L3[comp == c_].reshape(-1, 3).min(0), L3[comp == c_].reshape(-1, 3).max(0)) for c_ in set(comp.tolist())}; uv = np.zeros((nt, 3, 2)); cls = []; WRu = np.zeros(nt, bool)
    for t in range(nt):
        s = slots[MI[t]]; n = Nue[t] / np.linalg.norm(Nue[t]); P = L3[t]
        if s == PNL: uv[t] = region(reg, P) if abs(n[1]) > 0.9 else swatch('arrayedge', P); cls.append('plate' if abs(n[1]) > 0.9 else 'plate-edge')
        else:
            lo, hi = box[comp[t]]; ext = hi - lo; ax = int(np.argmax(ext)); nax = int(np.argmax(np.abs(n)))
            if nax == ax: uv[t] = swatch('dark', P); cls.append('bar-end')
            else:
                across = [q for q in range(3) if q not in (ax, nax)][0]; uv[t] = strip_local('D', P - lo, ax, across); WRu[t] = True; cls.append('bar')
    uv[WRu, :, 0] -= np.floor(uv[WRu, :, 0].min(1))[:, None]
    uvf = uv.reshape(-1, 2); Tn, Bn = tangent_corners(V[cor], uvf, NC)
    new = {'version': doc['version'], 'top': [K.clone(nd) for nd in doc['top']], 'footId': doc['footId']}; g2 = geom(new); L2 = g2.one('LayerElementUV')
    vals, inv = np.unique(uvf, axis=0, return_inverse=True); L2.one('UV').props[0] = K.array(chr(L2.one('UV').props[0][0]), vals.reshape(-1)); L2.one('UVIndex').props[0] = K.array(chr(L2.one('UVIndex').props[0][0]), inv.reshape(-1))
    tg = g2.one('LayerElementTangent').one('Tangents'); bn = g2.one('LayerElementBinormal').one('Binormals'); tg.props[0] = K.array(chr(tg.props[0][0]), Tn.reshape(-1)); bn.props[0] = K.array(chr(bn.props[0][0]), Bn.reshape(-1))
    data = K.write_bytes(new); dst = os.path.join(OUT, 'fbx', name + '.fbx'); open(dst, 'wb').write(data)
    pa = dict(K.walk(doc['top'])); pb = dict(K.walk(K.read(dst)['top'])); assert list(pa) == list(pb)
    diff = sorted(x for x in pa if pa[x].props != pb[x].props); want = sorted(x for x in pa if x.startswith('Objects[0]/Geometry[0]/') and x.rsplit('/', 1)[1] in ('UV[0]', 'UVIndex[0]', 'Tangents[0]', 'Binormals[0]')); assert diff == want and len(want) == 4, (diff, want)
    REP['pieces'][name] = {'mode': 'uv-only', 'region': reg, 'instances': [i['id'] for i in part['instances']], 'fbx': 'fbx/%s.fbx' % name, 'sha256': hashlib.sha256(data).hexdigest(), 'source': part['source'], 'installed': part['installed'], 'activeAsset': part['activeAsset'],
                           'slots': slots, 'uvLayers': ['UV0'], 'trianglesBefore': nt, 'trianglesAfter': nt, 'changedProperties': want, 'unchangedNodes': len(pa) - 4, 'faceClasses': {k: cls.count(k) for k in sorted(set(cls))},
                           'uv0Range': [vals.min(0).round(4).tolist(), vals.max(0).round(4).tolist()]}
    RT.append(L3); RU.append(uv); RS += [slots[m] for m in MI]; RP += [name] * nt
TOT = {'trianglesBefore': sum(v['trianglesBefore'] for v in REP['pieces'].values()), 'trianglesAfter': sum(v['trianglesAfter'] for v in REP['pieces'].values())}; TOT['netAddedUnique'] = TOT['trianglesAfter'] - TOT['trianglesBefore']
TOT['netAddedPerInstance'] = sum((v['trianglesAfter'] - v['trianglesBefore']) * len(v['instances']) for v in REP['pieces'].values()); REP['totals'] = TOT
assert TOT['netAddedPerInstance'] <= CT['limits']['main']['maxNetAddedTriangles'], TOT
assert all(v['insideOwnSolidMaxViolationCm'] < 1e-6 and v['openEdgesRebuilt'] == 0 and v['outerBoundsErrCm'] < 1e-3 for v in REP['pieces'].values() if v['mode'] == 'rebuilt'), {k: (v.get('insideOwnSolidMaxViolationCm'), v.get('openEdgesRebuilt'), v.get('outerBoundsErrCm')) for k, v in REP['pieces'].items()}
np.savez_compressed(os.path.join(OUT, 'candidate-render.npz'), tris=np.concatenate(RT), uv=np.concatenate(RU), slot=np.array(RS), piece=np.array(RP))
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k, v in REP['pieces'].items(): print(k, v['mode'], v['trianglesBefore'], '->', v['trianglesAfter'], v.get('kinds', v.get('faceClasses')), 'viol', v.get('insideOwnSolidMaxViolationCm'), 'open', v.get('openEdgesRebuilt'), 'bErr', v.get('outerBoundsErrCm'), v['uv0Range'])
print('TOTAL', TOT)
