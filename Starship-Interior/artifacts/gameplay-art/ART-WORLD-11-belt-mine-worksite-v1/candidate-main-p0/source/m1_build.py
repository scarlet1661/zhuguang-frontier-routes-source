# ART-WORLD-11 candidate-main-p0 (Claude, MAIN563): 砾环 worksite belt_mine 000-003, 010-012 (7 instances / 5 meshes: LoaderGantry, Conveyor, Crusher,
# Derrick, OreBin x3). The frozen ART-WORLD-04 staging-p0 w04_sites.py is imported read-only; every original primitive of these pieces is re-emitted:
#   boxes / beams (any orientation) -> rebuilt INSIDE themselves in their own local frame: section chamfers on shells and the inclined conveyor gallery,
#                                      a proud dusty skirt / recessed field / proud cornice on the crusher house, small chamfers on supports;
#   prisms (silos, bins, cones)     -> their ORIGINAL triangles and smooth corner normals copied from the frozen FBX (matched by corner positions); UV only.
# Node, pivot, Lcl Rotation, slot names / order, the single UV0 layer and the layer set are kept; geometry arrays, UV0 and tangents are rewritten.
# Raw FBX = (UE.y, UE.x, UE.z) piece-local cm. Outer bounds vs the frozen FBX are allowed 1e-3 cm: the frozen file stores the inclined beams through Blender's
# float32 round trip (seen: 1e-4 cm), the rebuilt corners are the exact kit values. Usage: python m1_build.py <out dir>
import sys, os, json, hashlib, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-11-belt-mine-worksite-main563.json'); CT = jl(CONP); LAY = jl(os.path.join(HERE, 'm1_layout.json')); N = LAY['page']; ST = LAY['strips']; GEO = LAY['geometry']
W04 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0'); sys.path.insert(1, os.path.join(W04, 'source')); import w04_sites as W4          # frozen, read-only
SITE = W4.belt_mine(); PIECES = {p.name: p for p in SITE['unique']}; PIECES['SM_W04_Mine_OreBin'] = W4.shared()['SM_W04_Mine_OreBin']; STR, DRK = W4.STR, W4.DRK
PART = {}
for q in CT['scope']['parts']:
    if q['group'] != 'main': continue
    name = q['activeAsset'].rsplit('/', 1)[1]; assert sha(q['source']['path']) == q['source']['sha256'], q['id']
    PART.setdefault(name, {'instances': [], 'source': q['source'], 'installed': q['installed'], 'activeAsset': q['activeAsset'], 'slots': q['slots'], 'triangles': q['triangles']})['instances'].append({'id': q['id'], 'assembly': q['assembly']})
# ---------------------------------------------------------------- generators in a box's local frame (lo = -hh, hi = +hh)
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
def side_pts(z0, z1, segs):
    segs = [s for s in segs if s[0] < z1]; pts = [(segs[0][1], z0)]
    for (za, ia), (zb, ib) in zip(segs, segs[1:]):
        if zb <= z0: pts = [(ib, z0)]; continue
        pts += [(ia, zb), (ib, zb + abs(ib - ia))]
    pts.append((segs[-1][1], z1)); out = []
    for p in pts:
        if not out or (abs(p[0] - out[-1][0]) > 1e-9 or abs(p[1] - out[-1][1]) > 1e-9): out.append(p)
    return out
def profile(lo, hi, thin, segs_lo, segs_hi):
    L = 1 - thin; T = hi[thin] - lo[thin]; z0, z1 = lo[2], hi[2]
    poly = [(T - i, z) for i, z in side_pts(z0, z1, segs_hi)] + [(i, z) for i, z in side_pts(z0, z1, segs_lo)][::-1]; clean = []
    for p in poly:
        if not clean or np.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-9: clean.append(p)
    if np.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 1e-9: clean.pop()
    poly = [np.array(p, float) for p in clean]; assert 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) > 0
    def pt(q, s): v = np.zeros(3); v[thin] = lo[thin] + q[0]; v[2] = q[1]; v[L] = s; return v
    F = []
    for k in range(len(poly)):
        a, b = poly[k], poly[(k + 1) % len(poly)]; e = b - a; n2 = np.array([e[1], -e[0]]) / np.linalg.norm(e); n = np.zeros(3); n[thin], n[2] = n2
        F.append((np.array([pt(a, lo[L]), pt(b, lo[L]), pt(b, hi[L]), pt(a, hi[L])]), n, 'side'))
    for s, sg in ((lo[L], -1), (hi[L], 1)):
        n = np.zeros(3); n[L] = sg; F.append((np.array([pt(q, s) for q in poly]), n, 'cap'))
    return F
def earclip(P2):
    idx = list(range(len(P2))); tris = []
    def inside(p, a, b, c):
        d = lambda u, v, w: (u[0] - w[0]) * (v[1] - w[1]) - (v[0] - w[0]) * (u[1] - w[1]); s1, s2, s3 = d(p, a, b), d(p, b, c), d(p, c, a)
        return not ((s1 < -1e-12 or s2 < -1e-12 or s3 < -1e-12) and (s1 > 1e-12 or s2 > 1e-12 or s3 > 1e-12))
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]; a, b, c = P2[i0], P2[i1], P2[i2]
            if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) <= 1e-12: continue
            if any(inside(P2[m], a, b, c) for m in idx if m not in (i0, i1, i2)): continue
            tris.append((i0, i1, i2)); idx.pop(k); break
    tris.append(tuple(idx)); return tris
def triangulate(poly, n):
    a = int(np.argmax(np.abs(n))); u, v = [k for k in range(3) if k != a]; P2 = poly[:, [u, v]]
    ar = 0.5 * sum(P2[k - 1][0] * P2[k][1] - P2[k][0] * P2[k - 1][1] for k in range(len(P2))); order = list(range(len(poly)))
    if ar < 0: P2 = P2[::-1]; order = order[::-1]
    return [(order[i], order[j], order[k]) for i, j, k in earclip([tuple(p) for p in P2])]
# ---------------------------------------------------------------- UV0 (site coordinates)
def px(col, row): return np.array([col / N, 1.0 - row / N])
def swatch(name, P):
    s = LAY['swatches'][name] + LAY['swatchWidth'] / 2; r0 = (LAY['swatchRow'][0] + LAY['swatchRow'][1]) / 2; d = P - P.mean(0); a = np.argsort(-np.abs(d).max(0))[:2]
    return np.array([px(s + 0.002 * q[a[0]], r0 + 0.002 * q[a[1]]) for q in d])
def vrow_bottom(key, z, z0, z1):
    S = ST[key]; h = S['rows'][1] - S['rows'][0] + 1; cpx = max(S['heightCm'], z1 - z0) / h; return S['rows'][1] + 1 - (z - z0) / cpx
def stripS(Ps, n, z0, z1):
    t = np.array([-n[1], n[0], 0.0]); t = t / max(np.linalg.norm(t), 1e-9)
    return np.array([[(p @ t) / ST['S']['periodCm'], 1.0 - vrow_bottom('S', p[2], z0, z1) / N] for p in Ps])
def stripS_cyl(Ps, ctr, r, z0, z1, key='S'):
    k = max(1, round(2 * math.pi * r / 400.0)); th = np.arctan2(Ps[:, 1] - ctr[1], Ps[:, 0] - ctr[0]) % (2 * math.pi)
    if th.max() - th.min() > math.pi: th = np.where(th < math.pi, th + 2 * math.pi, th)
    S = ST[key]
    if key == 'S': rows = [vrow_bottom('S', p[2], z0, z1) for p in Ps]
    else: rows = [S['rows'][0] + 0.5 + np.clip((p[2] - z0) / max(z1 - z0, 1e-6), 0, 1) * (S['rows'][1] - S['rows'][0] - 1) for p in Ps]
    return np.array([[t_ / (2 * math.pi) * k * 400.0 / S['periodCm'], 1.0 - rw / N] for t_, rw in zip(th, rows)])
def stripU(Ps, y0, y1):
    S = ST['U']; h = S['rows'][1] - S['rows'][0] + 1; cpx = max(S['heightCm'], y1 - y0) / h
    return np.array([[p[0] / S['periodCm'], 1.0 - (S['rows'][0] + (p[1] - y0) / cpx) / N] for p in Ps])
def strip_local(key, Ploc, axis):
    S = ST[key]; r0, r1 = S['rows']; h = r1 - r0; ax = max([k for k in range(3) if k != axis], key=lambda k: np.ptp(Ploc[:, k])); a0, a1 = Ploc[:, ax].min(), Ploc[:, ax].max(); t = (Ploc[:, ax] - a0) / max(a1 - a0, 1e-6)
    return np.array([[p[axis] / S['periodCm'], 1.0 - (r0 + 0.5 + tt * (h - 1)) / N] for p, tt in zip(Ploc, t)])
# ---------------------------------------------------------------- FBX helpers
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
REP = {'schema': 'm1-build/1', 'contract': sha(CONP), 'layout': sha(os.path.join(HERE, 'm1_layout.json')), 'w04Sites': sha(os.path.join(W04, 'source', 'w04_sites.py')), 'pieces': {}}; RT, RU, RS, RP = [], [], [], []
for name, part in PART.items():
    p = PIECES[name]; piv = np.zeros(3) if name == 'SM_W04_Mine_OreBin' else p.pivot
    if name != 'SM_W04_Mine_OreBin': assert np.allclose(piv, part['instances'][0]['assembly']['locationUeCm']), name
    doc = K.read(part['source']['path']); g = geom(doc); slots = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in [nd for nd in doc['top'] if nd.name == 'Objects'][0].kids if x.name == 'Material']; assert slots == p.slots == part['slots']
    V0 = K.value(g.one('Vertices').props[0]).reshape(-1, 3); P0 = K.value(g.one('PolygonVertexIndex').props[0]); assert (P0[2::3] < 0).all(); c0 = np.where(P0 < 0, -P0 - 1, P0); tri0 = len(c0) // 3; assert tri0 == part['triangles']
    ln0 = g.one('LayerElementNormal'); NC0 = K.value(ln0.one('Normals').props[0]).reshape(-1, 3)[K.value(ln0.one('NormalsIndex').props[0])].reshape(-1, 3, 3); M0 = np.asarray(K.value(g.one('LayerElementMaterial').one('Materials').props[0])).astype(int)
    RAW0 = V0[c0].reshape(-1, 3, 3); LOOK = {tkey(t): f for f, t in enumerate(RAW0)}; used0 = set()
    pivS = piv[[1, 0, 2]]; starts = np.cumsum([0] + [len(v) for v in p.V])
    tris, ncs, uvs, sl_, own, kinds = [], [], [], [], [], {}; contain = []
    for k, (Vs, Fk, Sk) in enumerate(zip(p.V, p.F, p.S)):
        Vs = np.asarray(Vs); slot = p.slots[int(Sk[0])]; rawP = Vs - pivS; ue = Vs[:, [1, 0, 2]] - piv                    # piece-local UE
        if len(Vs) == 8:
            E = [ue[4] - ue[0], ue[2] - ue[0], ue[1] - ue[0]]; hh = np.array([np.linalg.norm(e) / 2 for e in E]); A = np.stack([e / np.linalg.norm(e) for e in E], 1); c = ue.mean(0)
            assert np.allclose(A.T @ A, np.eye(3), atol=1e-6), (name, k)
            lo, hi = -hh, hh; ax = int(np.argmax(hh)); up = int(np.argmax(np.abs(A[2]))); cr = sorted([2 * hh[q] for q in range(3) if q != ax])
            if slot == DRK:
                wear = name == 'SM_W04_Mine_LoaderGantry' and cr[0] >= 250; ch = min(GEO['chamferDarkMaxCm'], GEO['chamferDarkFraction'] * cr[0]); F = prism(lo, hi, ax, [ch] * 4); kind = 'wear' if wear else 'dark'
            elif name == 'SM_W04_Mine_Crusher':
                assert up == 2 and A[2, 2] > 0.99; thin = 0 if hh[0] < hh[1] else 1
                st = [(lo[2], 0.0), (lo[2] + GEO['skirtCm'], GEO['fieldRecessCm']), (hi[2] - GEO['corniceCm'], 0.0)]; F = profile(lo, hi, thin, st, st); kind = 'house'
            elif name == 'SM_W04_Mine_Conveyor':
                i, j = [q for q in range(3) if q != ax]; jb = 0 if A[2, j] > 0 else 1                                                          # which side of axis j is the bottom
                b_, t_ = GEO['galleryChamferBottomCm'], GEO['galleryChamferTopCm']; chs = [b_, b_, t_, t_] if jb == 0 else [t_, t_, b_, b_]
                assert abs(A[2, i]) < 0.1, 'gallery roll'; F = prism(lo, hi, ax, chs); kind = 'gallery'
            else:
                ch = min(GEO['shellChamferCm'], GEO['chamferDarkFraction'] * cr[0]); F = prism(lo, hi, ax, [ch] * 4); kind = 'shell'
            zs = c + (A @ (np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]).T * hh[:, None])).T          # the 8 corners, piece-local UE
            z0, z1 = (zs[:, 2] + piv[2]).min(), (zs[:, 2] + piv[2]).max(); y0, y1 = (zs[:, 1] + piv[1]).min(), (zs[:, 1] + piv[1]).max()
            kinds[k] = {'slot': slot, 'kind': kind, 'halfExtents': hh.round(3).tolist(), 'axisUp': up}
            for poly, n_l, tag in F:
                Pw = c + poly @ A.T; n = A @ n_l; Ps = Pw + piv
                if kind in ('shell', 'gallery', 'house'):
                    U = stripS(Ps, n, z0, z1) if abs(n[2]) < 0.7 else stripU(Ps, y0, y1) if n[2] > 0.7 else swatch('shellplain', Pw)
                elif tag == 'cap': U = swatch('wear' if kind == 'wear' else 'dark', Pw)
                else: U = strip_local('M' if tag == 'chamfer' else ('W' if kind == 'wear' else 'D'), poly, ax)
                for a, b, cc in triangulate(poly, n_l):
                    tris.append(Pw[[a, b, cc]]); ncs.append(np.array([n, n, n])); uvs.append(U[[a, b, cc]]); sl_.append(p.slots.index(slot)); own.append(k)
                    contain.append(float(max(0, (np.abs(poly[[a, b, cc]]) - hh).max())))
        else:
            ctr = ue.mean(0); r = float(np.max(np.hypot(ue[:, 0] - ctr[0], ue[:, 1] - ctr[1]))); z0, z1 = (ue[:, 2] + piv[2]).min(), (ue[:, 2] + piv[2]).max(); y0, y1 = (ue[:, 1] + piv[1]).min(), (ue[:, 1] + piv[1]).max(); kinds[k] = {'slot': slot, 'kind': 'prism-kept', 'radius': round(r, 2)}
            for f in np.asarray(Fk) - starts[k]:
                key = tkey(rawP[f]); assert key in LOOK, (name, k); fi = LOOK[key]; used0.add(fi); C3 = RAW0[fi][:, [1, 0, 2]]; Nc = NC0[fi][:, [1, 0, 2]]; n = Nc.mean(0); n = n / np.linalg.norm(n); Ps = C3 + piv
                if slot == STR: U = stripS_cyl(Ps, ctr + piv, r, z0, z1) if abs(n[2]) < 0.7 else stripU(Ps, y0, y1) if n[2] > 0.7 else swatch('shellplain', C3)
                else: U = stripS_cyl(Ps, ctr + piv, r, z0, z1, key='D') if abs(n[2]) < 0.95 else swatch('dark', C3)
                assert p.slots[M0[fi]] == slot; tris.append(C3); ncs.append(Nc); uvs.append(U); sl_.append(p.slots.index(slot)); own.append(-1 - k); contain.append(0.0)
    TR = np.array(tris); NCs = np.array(ncs); UV = np.array(uvs); SL = np.array(sl_); OW = np.array(own)
    UV[:, :, 0] -= np.floor(UV[:, :, 0].min(1))[:, None]                    # every strip tiles with period 1 in u: drop each triangle's whole-number u offset so
                                                                            # |u| stays small for half-precision UVs (MAIN564 lesson); the sampled texture is identical
    open_edges = 0
    for b in set(o for o in OW.tolist() if o >= 0):
        Ed = {}
        for t in TR[OW == b]:
            for i in range(3): kk = tuple(sorted((tuple(t[i].round(5)), tuple(t[(i + 1) % 3].round(5))))); Ed[kk] = Ed.get(kk, 0) + 1
        open_edges += sum(1 for v in Ed.values() if v != 2)
    RAW = TR[:, :, [1, 0, 2]].copy(); NRAW = NCs[:, :, [1, 0, 2]]; flips = 0
    for f in range(len(RAW)):
        if OW[f] < 0: continue
        if np.cross(RAW[f, 1] - RAW[f, 0], RAW[f, 2] - RAW[f, 0]) @ NRAW[f, 0] < 0: RAW[f, [1, 2]] = RAW[f, [2, 1]]; UV[f, [1, 2]] = UV[f, [2, 1]]; TR[f, [1, 2]] = TR[f, [2, 1]]; flips += 1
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
    bErr = float(max(np.abs(V2.min(0) - V0.min(0)).max(), np.abs(V2.max(0) - V0.max(0)).max())); keptAll = len(used0) == sum(1 for f in range(tri0) if f in used0)
    REP['pieces'][name] = {'instances': [i['id'] for i in part['instances']], 'fbx': 'fbx/%s.fbx' % name, 'sha256': hashlib.sha256(data).hexdigest(), 'source': part['source'], 'installed': part['installed'], 'activeAsset': part['activeAsset'],
                           'slots': slots, 'uvLayers': ['UV0'], 'trianglesBefore': tri0, 'trianglesAfter': int(len(RAW)), 'primitives': len(p.V), 'keptPrismTriangles': len(used0),
                           'kinds': {kk: sum(1 for v in kinds.values() if v['kind'] == kk) for kk in sorted({v['kind'] for v in kinds.values()})}, 'insideOwnSolidMaxViolationCm': round(max(contain), 6), 'openEdgesRebuilt': open_edges,
                           'outerBoundsErrCm': round(bErr, 5), 'uv0Range': [U0.min(0).round(4).tolist(), U0.max(0).round(4).tolist()], 'primitiveDetail': kinds}
    RT.append(TR); RU.append(UV); RS += [p.slots[s] for s in SL]; RP += [name] * len(TR)
TOT = {'trianglesBefore': sum(v['trianglesBefore'] for v in REP['pieces'].values()), 'trianglesAfter': sum(v['trianglesAfter'] for v in REP['pieces'].values())}; TOT['netAddedUnique'] = TOT['trianglesAfter'] - TOT['trianglesBefore']; REP['totals'] = TOT
assert TOT['netAddedUnique'] <= CT['limits']['main']['maxNetAddedTriangles']
assert all(v['insideOwnSolidMaxViolationCm'] < 1e-6 and v['openEdgesRebuilt'] == 0 and v['outerBoundsErrCm'] < 1e-3 for v in REP['pieces'].values()), {k: (v['insideOwnSolidMaxViolationCm'], v['openEdgesRebuilt'], v['outerBoundsErrCm']) for k, v in REP['pieces'].items()}
np.savez_compressed(os.path.join(OUT, 'candidate-render.npz'), tris=np.concatenate(RT), uv=np.concatenate(RU), slot=np.array(RS), piece=np.array(RP))
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k, v in REP['pieces'].items(): print(k, v['trianglesBefore'], '->', v['trianglesAfter'], v['kinds'], 'kept', v['keptPrismTriangles'], 'viol', v['insideOwnSolidMaxViolationCm'], 'open', v['openEdgesRebuilt'], 'bErr', v['outerBoundsErrCm'], v['uv0Range'])
print('TOTAL', TOT)
