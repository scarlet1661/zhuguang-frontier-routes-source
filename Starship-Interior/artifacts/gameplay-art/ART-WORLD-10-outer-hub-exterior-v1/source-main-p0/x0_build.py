# ART-WORLD-10 candidate-main-p0 (Claude, MAIN561): 北辰 exterior outer_hub 002-006, 009-011 (8 instances / 6 meshes).
#   REBUILT (geometry inside each original component solid): SM_W04_Hub_SupplyArm (002), _Spine (004), _Connector (005), _CargoBay (009-011).
#     The frozen ART-WORLD-04 staging-p0 w04_sites.py is imported read-only; every original span / beam of these pieces is re-emitted and checked against
#     the frozen FBX bounds, then replaced INSIDE itself: building walls -> profile (proud 240 cm plinth, panel field recessed 15 cm, proud 80 cm cornice) on
#     the visible sides (not on the cargo-bay door side, so the door panel stays seated); the supply-arm beam -> chamfered section (30 cm top, 12 cm bottom);
#     dark parts -> small chamfered prisms; thin roof slabs stay boxes.
#   UV-ONLY (raw FBX swap of UV / UVIndex / Tangents / Binormals, every other record byte-identical): SM_W04_Hub_Tower (003) and SM_W04_Hub_Terminal (006,
#     the INSTALLED Station434 window shell = ART-WORLD-05 candidate-window-p1 2c314b36, never the stale World428 solid shell).
#   The glass / lamp-face slot MI_W04_GreyGlass keeps its original UV0 everywhere. Raw FBX = (UE.y, UE.x, UE.z) piece-local cm. Usage: python x0_build.py <out dir>
import sys, os, json, hashlib, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-10-outer-hub-exterior-main561.json'); CT = jl(CONP); LAY = jl(os.path.join(HERE, 'x0_layout.json')); N = LAY['page']; ST = LAY['strips']; GEO = LAY['geometry']
REVP = CT['reuse'][1]['path']; assert sha(REVP) == CT['reuse'][1]['sha256']; REV = {e['id']: e for e in jl(REVP)['sites']['outer_hub']}
ASMP = CT['currentAssembly']['path']; assert sha(ASMP) == CT['currentAssembly']['sha256']; ASM = {r['id']: r for r in jl(ASMP)['pieces']}           # World428 table: 'pieces' = placed rows
W04 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0'); sys.path.insert(1, os.path.join(W04, 'source')); import w04_sites as W4          # frozen, read-only
HUB = W4.outer_hub(); PIECES = {p.name: p for p in HUB['unique']}; PIECES['SM_W04_Hub_CargoBay'] = W4.shared()['SM_W04_Hub_CargoBay']
STR, DRK, GLS = W4.STR, W4.DRK, 'MI_W04_GreyGlass'
SCOPE = CT['scope']['main']; PART = {}
for iid in SCOPE:
    e = REV[iid]; name = e['activeAsset'].rsplit('/', 1)[1]; assert sha(e['source']['path']) == e['source']['sha256'], iid
    PART.setdefault(name, {'instances': [], 'source': e['source'], 'native': e['native'], 'activeAsset': e['activeAsset'], 'tableAsset': e['tableAsset']})['instances'].append({'id': iid, 'assembly': ASM[iid]})
assert PART['SM_W04_Hub_Terminal']['source']['sha256'].startswith('2c314b36')                                                                   # installed window shell
# ---------------------------------------------------------------- geometry kit (piece-local UE cm; faces = (polygon, outward normal, tag))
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
    return F, len(poly)
def box6(lo, hi):
    F = []
    for a in range(3):
        b, c = [k for k in range(3) if k != a]
        for sg, val in ((-1, lo[a]), (1, hi[a])):
            q = []
            for ib, jc in ((0, 0), (1, 0), (1, 1), (0, 1)):
                v = np.zeros(3); v[a] = val; v[b] = (lo, hi)[ib][b]; v[c] = (lo, hi)[jc][c]; q.append(v)
            n = np.zeros(3); n[a] = sg; F.append((np.array(q), n, 'box'))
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
# ---------------------------------------------------------------- UV0 on the page
def px(col, row): return np.array([col / N, 1.0 - row / N])
def swatch(name, P):
    s = LAY['swatches'][name] + LAY['swatchWidth'] / 2; r0 = (LAY['swatchRow'][0] + LAY['swatchRow'][1]) / 2; d = P - P.mean(0); a = np.argsort(-np.abs(d).max(0))[:2]
    return np.array([px(s + 0.002 * q[a[0]], r0 + 0.002 * q[a[1]]) for q in d])
def stripT(Ps, n, z0, z1):
    S = ST['T']; t = np.array([-n[1], n[0], 0.0]); t = t / max(np.linalg.norm(t), 1e-9); h = S['rows'][1] - S['rows'][0] + 1; cpx = max(S['heightCm'], z1 - z0) / h
    return np.array([[(p @ t) / S['periodCm'], 1.0 - (S['rows'][1] + 1 - (p[2] - z0) / cpx) / N] for p in Ps])
def stripR(Ps, y0, y1):
    S = ST['R']; h = S['rows'][1] - S['rows'][0] + 1; cpx = max(S['heightCm'], y1 - y0) / h
    return np.array([[p[0] / S['periodCm'], 1.0 - (S['rows'][0] + (p[1] - y0) / cpx) / N] for p in Ps])
def strip_along(key, P, axis):
    S = ST[key]; r0, r1 = S['rows']; h = r1 - r0; ax = max([k for k in range(3) if k != axis], key=lambda k: np.ptp(P[:, k])); a0, a1 = P[:, ax].min(), P[:, ax].max(); t = (P[:, ax] - a0) / max(a1 - a0, 1e-6)
    return np.array([[p[axis] / S['periodCm'], 1.0 - (r0 + 0.5 + tt * (h - 1)) / N] for p, tt in zip(P, t)])
def stripA(Ps, P, axis):
    S = ST['A']; r0, r1 = S['rows']; h = r1 - r0; ax = max([k for k in range(3) if k != axis], key=lambda k: np.ptp(P[:, k])); a0, a1 = P[:, ax].min(), P[:, ax].max(); t = (P[:, ax] - a0) / max(a1 - a0, 1e-6)
    return np.array([[(p[0] - S['xMinCm']) / (S['xMaxCm'] - S['xMinCm']), 1.0 - (r0 + 0.5 + tt * (h - 1)) / N] for p, tt in zip(Ps, t)])
def doorO(P):
    S = ST['O']; h = S['rows'][1] - S['rows'][0] + 1; cpx = (S['zTopCm'] - S['zBottomCm']) / h
    return np.array([[(p[0] + S['widthCm'] / 2) / S['widthCm'], 1.0 - (S['rows'][0] + (S['zTopCm'] - p[2]) / cpx) / N] for p in P])
def darkbox(Ps, n, z0, z1):
    S = ST['D']; r0, r1 = S['rows']; t = np.array([-n[1], n[0], 0.0]); t = t / max(np.linalg.norm(t), 1e-9); h = r1 - r0
    return np.array([[(p @ t) / S['periodCm'], 1.0 - (r0 + 0.5 + np.clip((p[2] - z0) / max(z1 - z0, 1e-6), 0, 1) * (h - 1)) / N] for p in Ps])
# ---------------------------------------------------------------- FBX helpers
def tangent_frame(Pr, uv, nrm):
    e1, e2 = Pr[1] - Pr[0], Pr[2] - Pr[0]; d1, d2 = uv[1] - uv[0], uv[2] - uv[0]; det = d1[0] * d2[1] - d2[0] * d1[1]
    if abs(det) < 1e-14: T = np.cross(nrm, [0, 0, 1.0]) if abs(nrm[2]) < .9 else np.cross(nrm, [1.0, 0, 0]); B = np.cross(nrm, T)
    else: T = (e1 * d2[1] - e2 * d1[1]) / det; B = (e2 * d1[0] - e1 * d2[0]) / det
    T = T - nrm * (T @ nrm); T /= np.linalg.norm(T); B = B - nrm * (B @ nrm) - T * (B @ T); B /= np.linalg.norm(B); return T, B
def tangent_corners(V, corner, uv, NC):
    """MAIN495 i6_common / MAIN500 g0_common tangent frame (reproduces the frozen exporter's layers from UV0) - used for the UV-only swaps"""
    n = len(corner) // 3; P = V[corner].reshape(n, 3, 3); U = uv.reshape(n, 3, 2); e1 = P[:, 1] - P[:, 0]; e2 = P[:, 2] - P[:, 0]; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]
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
REP = {'schema': 'x0-build/1', 'contract': sha(CONP), 'layout': sha(os.path.join(HERE, 'x0_layout.json')), 'w04Sites': sha(os.path.join(W04, 'source', 'w04_sites.py')), 'pieces': {}}
RT, RU, RS, RP = [], [], [], []
def boxes_of(p, piv):
    out = []
    for Vs, S in zip(p.V, p.S):
        U = np.asarray(Vs)[:, [1, 0, 2]]
        if len(U) == 8 and all(len(np.unique(U[:, k].round(6))) == 2 for k in range(3)): out.append((U.min(0) - piv, U.max(0) - piv, p.slots[int(S[0])]))
        else: out.append((None, U - piv, p.slots[int(S[0])]))
    return out
# ================================================================ rebuilt pieces
for name in LAY['rebuilt']:
    part = PART[name]; src = part['source']['path']; p = PIECES[name]; piv = np.zeros(3) if name == 'SM_W04_Hub_CargoBay' else p.pivot
    if name != 'SM_W04_Hub_CargoBay': assert np.allclose(piv, part['instances'][0]['assembly']['locationUeCm']), (name, piv)
    BX = boxes_of(p, piv); assert all(b[0] is not None for b in BX), name
    doc = K.read(src); g = geom(doc); V0 = K.value(g.one('Vertices').props[0]).reshape(-1, 3); slots = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in [nd for nd in doc['top'] if nd.name == 'Objects'][0].kids if x.name == 'Material']
    tri0 = int((K.value(g.one('PolygonVertexIndex').props[0]) < 0).sum()); assert tri0 == 12 * len(BX), (name, tri0)
    lo_all = np.min([b[0] for b in BX], 0); hi_all = np.max([b[1] for b in BX], 0); assert slots == p.slots and np.allclose(V0.min(0)[[1, 0, 2]], lo_all) and np.allclose(V0.max(0)[[1, 0, 2]], hi_all), name
    faces, kinds = [], {}
    for bi, (lo, hi, slot) in enumerate(BX):
        ext = hi - lo; lo_s = lo + piv
        if slot == DRK:
            ax = int(np.argmax(ext)); cr = sorted(ext[[k for k in range(3) if k != ax]]); ch = min(GEO['chamferDarkMaxCm'], GEO['chamferDarkFraction'] * cr[0])
            door = name == 'SM_W04_Hub_CargoBay' and ext[1] < 20 and ext[0] > 1000
            F = prism(lo, hi, ax, [ch] * 4); kind = 'door' if door else 'dark'; meta = {'axis': 'xyz'[ax], 'chamfer': round(ch, 3)}
        elif name == 'SM_W04_Hub_SupplyArm':
            F = prism(lo, hi, 0, [GEO['armChamferBottomCm'], GEO['armChamferBottomCm'], GEO['armChamferTopCm'], GEO['armChamferTopCm']]); kind = 'arm'; meta = {'chamfersCm': [GEO['armChamferBottomCm'], GEO['armChamferTopCm']]}
        elif ext[2] <= 60 and ext[2] < min(ext[0], ext[1]):
            F = box6(lo, hi); kind = 'roofslab'; meta = {}
        else:
            thin = 0 if ext[0] < ext[1] else 1; tall = ext[2] >= GEO['plinthCm'] + GEO['corniceCm'] + 200
            st = [(lo[2], 0.0), (lo[2] + GEO['plinthCm'], GEO['fieldRecessCm']), (hi[2] - GEO['corniceCm'], 0.0)] if tall else [(lo[2], 0.0)]
            if name == 'SM_W04_Hub_CargoBay': sl, sh = [(lo[2], 0.0)], st                                         # door side (-y) stays flat: the door panel keeps its seat
            else: sl, sh = st, st
            F, npf = profile(lo, hi, thin, sl, sh); kind = 'wall'; meta = {'thinAxis': 'xy'[thin], 'stepLo': len(sl) > 1, 'stepHi': len(sh) > 1, 'profilePoints': npf}
        kinds[bi] = {'slot': slot, 'kind': kind, 'loLocal': lo.round(3).tolist(), 'hiLocal': hi.round(3).tolist(), **meta}
        for poly, n, tag in F: faces.append((poly, n, tag, slot, kind, bi, lo, hi))
    tris, nrm, uvs, sl_, own = [], [], [], [], []
    for poly, n, tag, slot, kind, bi, lo, hi in faces:
        Ps = poly + piv; lo_s, hi_s = lo + piv, hi + piv
        if kind in ('wall', 'roofslab'):
            U = stripT(Ps, n, lo_s[2], hi_s[2]) if abs(n[2]) < 0.7 else stripR(Ps, lo_s[1], hi_s[1]) if n[2] > 0.7 else swatch('paintplain', poly)
        elif kind == 'arm': U = swatch('dark', poly) if tag == 'cap' else stripA(Ps, poly, 0)
        elif kind == 'door' and n[1] < -0.99: U = doorO(poly)
        else:
            ax = int(np.argmax(hi - lo)); U = swatch('dark', poly) if tag == 'cap' else strip_along('M' if tag == 'chamfer' else 'D', poly, ax)
        for a, b, c in triangulate(poly, n): tris.append(poly[[a, b, c]]); nrm.append(n); uvs.append(U[[a, b, c]]); sl_.append(p.slots.index(slot)); own.append(bi)
    TR = np.array(tris); NR = np.array(nrm); UV = np.array(uvs); SL = np.array(sl_); OW = np.array(own)
    viol = max(float(max(0, (BX[b][0] - t).max(), (t - BX[b][1]).max())) for t, b in zip(TR, OW)); open_edges = 0
    for b in set(OW.tolist()):
        E = {}
        for t in TR[OW == b]:
            for i in range(3): k = tuple(sorted((tuple(t[i].round(6)), tuple(t[(i + 1) % 3].round(6))))); E[k] = E.get(k, 0) + 1
        open_edges += sum(1 for v in E.values() if v != 2)
    RAW = TR[:, :, [1, 0, 2]].copy(); NRAW = NR[:, [1, 0, 2]]; flips = 0
    for f in range(len(RAW)):
        if np.cross(RAW[f, 1] - RAW[f, 0], RAW[f, 2] - RAW[f, 0]) @ NRAW[f] < 0: RAW[f, [1, 2]] = RAW[f, [2, 1]]; UV[f, [1, 2]] = UV[f, [2, 1]]; TR[f, [1, 2]] = TR[f, [2, 1]]; flips += 1
    vol = sum(float(np.dot(t[0], np.cross(t[1], t[2]))) for t in RAW) / 6.0
    Vt, vi = uniq(RAW.reshape(-1, 3)); pvi = vi.copy(); pvi[2::3] = -pvi[2::3] - 1; seen, edges = set(), []
    for f in range(len(RAW)):
        for i in range(3):
            a, b = int(vi[3 * f + i]), int(vi[3 * f + (i + 1) % 3]); k = (min(a, b), max(a, b))
            if k not in seen: seen.add(k); edges.append(3 * f + i)
    Nt, ni = uniq(np.repeat(NRAW, 3, 0)); U0, u0i = uniq(UV.reshape(-1, 2)); TA, BA = [], []
    for f in range(len(RAW)): t_, b_ = tangent_frame(RAW[f], UV[f], NRAW[f]); TA += [t_] * 3; BA += [b_] * 3
    new = {'version': doc['version'], 'top': [K.clone(nd) for nd in doc['top']], 'footId': doc['footId']}; g = geom(new); smooth0 = int(np.asarray(K.value(g.one('LayerElementSmoothing').one('Smoothing').props[0]))[0])
    put(g.one('Vertices'), 'd', Vt); put(g.one('PolygonVertexIndex'), 'i', pvi)
    if g.one('Edges') is not None: put(g.one('Edges'), 'i', np.array(edges, np.int32))
    put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.full(len(RAW), smooth0, np.int32)); ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', Nt); put(ln.one('NormalsIndex'), 'i', ni)
    uvl = g.find('LayerElementUV'); assert len(uvl) == 1 and K.value(uvl[0].one('Name').props[0]) == b'UV0'; put(uvl[0].one('UV'), 'd', U0); put(uvl[0].one('UVIndex'), 'i', u0i)
    put(g.one('LayerElementTangent').one('Tangents'), 'd', np.array(TA)); put(g.one('LayerElementBinormal').one('Binormals'), 'd', np.array(BA))
    lm = g.one('LayerElementMaterial'); mt = K.value(lm.one('MappingInformationType').props[0])
    if mt == b'AllSame': assert (SL == 0).all()
    else: put(lm.one('Materials'), 'i', SL.astype(np.int32))
    dst = os.path.join(OUT, 'fbx', name + '.fbx'); data = K.write_bytes(new); open(dst, 'wb').write(data); V2 = K.value(geom(K.read(dst)).one('Vertices').props[0]).reshape(-1, 3)
    bErr = float(max(np.abs(V2.min(0)[[1, 0, 2]] - lo_all).max(), np.abs(V2.max(0)[[1, 0, 2]] - hi_all).max()))
    REP['pieces'][name] = {'mode': 'rebuilt', 'instances': [i['id'] for i in part['instances']], 'fbx': 'fbx/%s.fbx' % name, 'sha256': hashlib.sha256(data).hexdigest(), 'source': part['source'], 'native': part['native'], 'activeAsset': part['activeAsset'],
                           'slots': slots, 'uvLayers': ['UV0'], 'trianglesBefore': tri0, 'trianglesAfter': int(len(RAW)), 'boxes': len(BX),
                           'kinds': {k: sum(1 for v in kinds.values() if v['kind'] == k) for k in sorted({v['kind'] for v in kinds.values()})}, 'insideOwnBoxMaxViolationCm': round(viol, 6), 'openEdges': open_edges,
                           'signedVolumeRawCm3': round(vol, 1), 'outerBoundsErrCm': round(bErr, 5), 'uv0Range': [U0.min(0).round(4).tolist(), U0.max(0).round(4).tolist()], 'boxDetail': kinds}
    RT.append(TR); RU.append(UV); RS += [p.slots[s] for s in SL]; RP += [name] * len(TR)
# ================================================================ UV-only pieces (raw swap)
for name in LAY['uvOnly']:
    part = PART[name]; src = part['source']['path']; piv = np.array(part['instances'][0]['assembly']['locationUeCm'], float)
    doc = K.read(src); assert K.write_bytes(doc) == doc['bytes']; g = geom(doc); objs = [nd for nd in doc['top'] if nd.name == 'Objects'][0]
    slots = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in objs.kids if x.name == 'Material']
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); assert (PVI[2::3] < 0).all(); cor = np.where(PVI < 0, -PVI - 1, PVI); nt = len(cor) // 3
    MI = np.asarray(K.value(g.one('LayerElementMaterial').one('Materials').props[0])).astype(int); L = g.one('LayerElementUV'); uv_old = K.value(L.one('UV').props[0]).reshape(-1, 2)[K.value(L.one('UVIndex').props[0])]
    ln = g.one('LayerElementNormal'); NN = K.value(ln.one('Normals').props[0]).reshape(-1, 3); NC = NN[K.value(ln.one('NormalsIndex').props[0])]
    par = list(range(len(V)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for t in range(nt):
        a, b, c = cor[3 * t:3 * t + 3]; ra = find(a); par[find(b)] = ra; par[find(c)] = ra
    comp = np.array([find(cor[3 * t]) for t in range(nt)]); Wsite = V[cor].reshape(-1, 3, 3)[:, :, [1, 0, 2]] + piv; Nue = NC.reshape(-1, 3, 3).mean(1)[:, [1, 0, 2]]
    cz = {c: (Wsite[comp == c][:, :, 2].min(), Wsite[comp == c][:, :, 2].max(), Wsite[comp == c][:, :, 1].min(), Wsite[comp == c][:, :, 1].max()) for c in set(comp.tolist())}
    uv = uv_old.reshape(nt, 3, 2).copy(); cls = []
    for t in range(nt):
        s = slots[MI[t]]; n = Nue[t] / np.linalg.norm(Nue[t]); z0, z1, y0, y1 = cz[comp[t]]; P = Wsite[t]
        if s == GLS: cls.append('glass-kept'); continue
        if s == STR: uv[t] = stripT(P, n, z0, z1) if abs(n[2]) < 0.7 else stripR(P, y0, y1) if n[2] > 0.7 else swatch('paintplain', P - piv); cls.append('paint')
        else: uv[t] = darkbox(P, n, z0, z1) if abs(n[2]) < 0.7 else swatch('dark', P - piv); cls.append('dark')
    uvf = uv.reshape(-1, 2); Tn, Bn = tangent_corners(V, cor, uvf, NC)
    new = {'version': doc['version'], 'top': [K.clone(nd) for nd in doc['top']], 'footId': doc['footId']}; g2 = geom(new); L2 = g2.one('LayerElementUV')
    vals, inv = np.unique(uvf, axis=0, return_inverse=True); L2.one('UV').props[0] = K.array(chr(L2.one('UV').props[0][0]), vals.reshape(-1)); L2.one('UVIndex').props[0] = K.array(chr(L2.one('UVIndex').props[0][0]), inv.reshape(-1))
    tg = g2.one('LayerElementTangent').one('Tangents'); bn = g2.one('LayerElementBinormal').one('Binormals'); tg.props[0] = K.array(chr(tg.props[0][0]), Tn.reshape(-1)); bn.props[0] = K.array(chr(bn.props[0][0]), Bn.reshape(-1))
    data = K.write_bytes(new); dst = os.path.join(OUT, 'fbx', name + '.fbx'); open(dst, 'wb').write(data)
    pa = dict(K.walk(doc['top'])); pb = dict(K.walk(K.read(dst)['top'])); assert list(pa) == list(pb)
    diff = sorted(q for q in pa if pa[q].props != pb[q].props); want = sorted(q for q in pa if q.startswith('Objects[0]/Geometry[0]/') and q.rsplit('/', 1)[1] in ('UV[0]', 'UVIndex[0]', 'Tangents[0]', 'Binormals[0]')); assert diff == want and len(want) == 4, (diff, want)
    glass_same = bool(np.allclose(uv.reshape(nt, 3, 2)[[t for t in range(nt) if cls[t] == 'glass-kept']], uv_old.reshape(nt, 3, 2)[[t for t in range(nt) if cls[t] == 'glass-kept']]))
    REP['pieces'][name] = {'mode': 'uv-only', 'instances': [i['id'] for i in part['instances']], 'fbx': 'fbx/%s.fbx' % name, 'sha256': hashlib.sha256(data).hexdigest(), 'source': part['source'], 'native': part['native'], 'activeAsset': part['activeAsset'],
                           'tableAsset': part['tableAsset'], 'slots': slots, 'uvLayers': ['UV0'], 'trianglesBefore': nt, 'trianglesAfter': nt, 'changedProperties': want, 'unchangedNodes': len(pa) - 4,
                           'faceClasses': {k: cls.count(k) for k in sorted(set(cls))}, 'glassUv0Unchanged': glass_same, 'components': len(cz), 'uv0Range': [vals.min(0).round(4).tolist(), vals.max(0).round(4).tolist()]}
    assert glass_same
    RT.append(Wsite - piv); RU.append(uv); RS += [slots[m] for m in MI]; RP += [name] * nt
TOT = {'trianglesBefore': sum(v['trianglesBefore'] for v in REP['pieces'].values()), 'trianglesAfter': sum(v['trianglesAfter'] for v in REP['pieces'].values())}; TOT['netAddedUnique'] = TOT['trianglesAfter'] - TOT['trianglesBefore']; REP['totals'] = TOT
assert TOT['netAddedUnique'] <= CT['limits']['main']['maxNetAddedTriangles']
assert all(v['insideOwnBoxMaxViolationCm'] < 1e-6 and v['openEdges'] == 0 and v['signedVolumeRawCm3'] > 0 and v['outerBoundsErrCm'] < 1e-6 for v in REP['pieces'].values() if v['mode'] == 'rebuilt')
np.savez_compressed(os.path.join(OUT, 'candidate-render.npz'), tris=np.concatenate(RT), uv=np.concatenate(RU), slot=np.array(RS), piece=np.array(RP))
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k, v in REP['pieces'].items(): print(k, v['mode'], v['trianglesBefore'], '->', v['trianglesAfter'], v.get('kinds', v.get('faceClasses')), 'viol', v.get('insideOwnBoxMaxViolationCm'), 'open', v.get('openEdges'), 'bErr', v.get('outerBoundsErrCm'), v['uv0Range'])
print('TOTAL', TOT)
