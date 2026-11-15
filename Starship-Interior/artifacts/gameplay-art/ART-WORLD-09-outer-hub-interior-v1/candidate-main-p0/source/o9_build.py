# ART-WORLD-09 candidate-main-p0 (Claude, MAIN559): 北辰 outer_hub interior 002-007, 009, 010, 018/019 -> 9 candidate FBX (the two floors 000 / 001 reuse the
# MAIN430 UV0-only floor FBX by SHA - see o9_floor_check.py). Source = the FROZEN ART-WORLD-05 staging-p0: its own w05_layout.py is imported read-only and
# re-emits every original box (span) of every piece; each box is checked against the frozen FBX bounds, then replaced by a closed solid INSIDE that box:
#   wall slabs   -> a profile (thickness x height) extruded along the wall: the dark lower band (z < -70) stays on the original face, the painted panels above
#                   are recessed 1.5 cm behind it with a 45 deg step, on every side that faces a room; slabs with no lower band keep a plain rectangle;
#   ceilings     -> the same box with its faces split at y = 100 + 200k (one UV band per 200 cm panel row, no T-junctions);
#   counter body -> profile along X: proud top band z 84-100, front panel recessed 1 cm below it;
#   structure    -> (DARK / ACCENT boxes) chamfered prisms along their longest axis (chamfer = min(2 cm, 0.2 x the smaller cross size)).
# Node, pivot, Lcl Rotation, slot names / order, the one UV layer "UV0" and the layer set (smoothing, normal, binormal, tangent, UV, material) are kept
# from each frozen FBX; only geometry arrays and UV0 are rewritten. Raw FBX = (UE.y, UE.x, UE.z) piece-local cm (ART-WORLD-04 convention), faces outward.
# Usage: python o9_build.py <out dir>
import sys, os, json, hashlib, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-09-outer-hub-interior-main559.json'); CT = jl(CONP); LAY = jl(os.path.join(HERE, 'o9_layout.json')); N = LAY['page']; ST = LAY['strips']; GEO = LAY['geometry']
W05 = os.path.join(GA, 'ART-WORLD-05-station-interior-v1', 'staging-p0'); sys.path.insert(1, os.path.join(W05, 'source')); import w05_layout as W5        # frozen, read-only
LAYOUT = W5.build(); PIECES = {p.name: p for p in LAYOUT['unique']}; PIECES['SM_W05_Counter'] = W5.shared()['SM_W05_Counter']
FLOORS = ('SM_W05_Floor_Connector', 'SM_W05_Floor_Interior'); WALL, DARK, ACC = W5.WALL, W5.DARK, W5.ACC
ZD = GEO['dadoTopCm']
# ---------------------------------------------------------------- face generators (piece-local UE cm; every face = (polygon, outward normal, tag))
def grid_box(lo, hi, ysplits=()):
    br = [[lo[0], hi[0]], sorted({lo[1], hi[1], *[y for y in ysplits if lo[1] < y < hi[1]]}), [lo[2], hi[2]]]; F = []
    for a in range(3):
        b, c = [k for k in range(3) if k != a]
        for side, val in ((-1, lo[a]), (1, hi[a])):
            for i in range(len(br[b]) - 1):
                for j in range(len(br[c]) - 1):
                    q = []
                    for (ib, jc) in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        v = np.zeros(3); v[a] = val; v[b] = br[b][ib]; v[c] = br[c][jc]; q.append(v)
                    n = np.zeros(3); n[a] = side; F.append((np.array(q), n, 'box'))
    return F
def prism(lo, hi, axis, ch):
    i, j = [k for k in range(3) if k != axis]; c = [(lo[i], lo[j]), (hi[i], lo[j]), (hi[i], hi[j]), (lo[i], hi[j])]; poly, tags = [], []
    for k in range(4):
        P = np.array(c[k]); a = np.array(c[k - 1]); b = np.array(c[(k + 1) % 4])
        poly += [P + ch * (a - P) / np.linalg.norm(a - P), P + ch * (b - P) / np.linalg.norm(b - P)]
    def pt(q, s): v = np.zeros(3); v[i], v[j], v[axis] = q[0], q[1], s; return v
    F = []; cen = np.mean(poly, 0)
    for k in range(len(poly)):
        a, b = poly[k], poly[(k + 1) % len(poly)]; m = (a + b) / 2 - cen; e = b - a; n2 = np.array([e[1], -e[0]]); n2 = n2 / np.linalg.norm(n2); n2 = n2 if n2 @ m > 0 else -n2
        n = np.zeros(3); n[i], n[j] = n2
        F.append((np.array([pt(a, lo[axis]), pt(b, lo[axis]), pt(b, hi[axis]), pt(a, hi[axis])]), n, 'chamfer' if (abs(n2[0]) > 1e-6 and abs(n2[1]) > 1e-6) else 'main'))
    for s, sg in ((lo[axis], -1), (hi[axis], 1)):
        n = np.zeros(3); n[axis] = sg; F.append((np.array([pt(q, s) for q in poly]), n, 'cap'))
    return F
def side_pts(z0, z1, segs):
    """segs = [(z_start, inset), ...] ascending, first z_start <= z0; returns (inset, z) points going up with 45 deg bevels between insets"""
    segs = [s for s in segs if s[0] < z1]; pts = [(segs[0][1], z0)]
    for (za, ia), (zb, ib) in zip(segs, segs[1:]):
        if zb <= z0: pts = [(ib, z0)]; continue
        pts += [(ia, zb), (ib, zb + abs(ib - ia))]
    pts.append((segs[-1][1], z1)); out = []
    for p in pts:
        if not out or (abs(p[0] - out[-1][0]) > 1e-9 or abs(p[1] - out[-1][1]) > 1e-9): out.append(p)
    return out
def profile(lo, hi, thin, segs_lo, segs_hi):
    """closed solid: rectangle [lo, hi] whose two faces normal to `thin` carry inset profiles; extruded along the other horizontal axis"""
    L = 1 - thin if thin in (0, 1) else None; T = hi[thin] - lo[thin]; z0, z1 = lo[2], hi[2]
    R = [(T - i, z) for i, z in side_pts(z0, z1, segs_hi)]; Lf = [(i, z) for i, z in side_pts(z0, z1, segs_lo)]
    poly = R + Lf[::-1]; clean = []
    for p in poly:
        if not clean or np.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-9: clean.append(p)
    if np.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 1e-9: clean.pop()
    poly = [np.array(p, float) for p in clean]; area = 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])); assert area > 0, 'profile must be CCW'
    def pt(q, s): v = np.zeros(3); v[thin] = lo[thin] + q[0]; v[2] = q[1]; v[L] = s; return v
    F = []
    for k in range(len(poly)):
        a, b = poly[k], poly[(k + 1) % len(poly)]; e = b - a; n2 = np.array([e[1], -e[0]]) / np.linalg.norm(e); n = np.zeros(3); n[thin], n[2] = n2
        F.append((np.array([pt(a, lo[L]), pt(b, lo[L]), pt(b, hi[L]), pt(a, hi[L])]), n, 'side'))
    for s, sg in ((lo[L], -1), (hi[L], 1)):
        n = np.zeros(3); n[L] = sg; F.append((np.array([pt(q, s) for q in poly]), n, 'cap'))
    return F, len(poly)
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
    ar = 0.5 * sum(P2[k - 1][0] * P2[k][1] - P2[k][0] * P2[k - 1][1] for k in range(len(P2)))
    if ar < 0: P2 = P2[::-1]; order = list(range(len(poly)))[::-1]
    else: order = list(range(len(poly)))
    return [(order[i], order[j], order[k]) for i, j, k in earclip([tuple(p) for p in P2])]
# ---------------------------------------------------------------- UV0 (trim page)
def px(col, row): return np.array([col / N, 1.0 - row / N])
def swatch(name, P):
    s = LAY['swatches'][name] + LAY['swatchWidth'] / 2; r0 = (LAY['swatchRow'][0] + LAY['swatchRow'][1]) / 2; d = P - P.mean(0); a = np.argsort(-np.abs(d).max(0))[:2]
    return np.array([px(s + 0.02 * q[a[0]], r0 + 0.02 * q[a[1]]) for q in d])
def wallW(Psite, n):
    W = ST['W']; t = np.array([-n[1], n[0], 0.0]); t = t / max(np.linalg.norm(t), 1e-9); s = Psite @ t
    return np.array([[(si - W['seamOffsetCm']) / W['periodCm'], 1.0 - (W['rows'][0] + (W['zTopCm'] - p[2]) / ((W['zTopCm'] - W['zBottomCm']) / (W['rows'][1] - W['rows'][0] + 1))) / N] for si, p in zip(s, Psite)])
def ceilC(Psite):
    C = ST['C']; yc = Psite[:, 1].mean(); yb = C['seamOffsetCm'] + C['bandCm'] * math.floor((yc - C['seamOffsetCm']) / C['bandCm']); h = C['rows'][1] - C['rows'][0] + 1
    return np.array([[(p[0] - C['seamOffsetCm']) / C['periodCm'], 1.0 - (C['rows'][0] + (p[1] - yb) / C['bandCm'] * h) / N] for p in Psite])
def strip_along(key, P, n, axis):
    S = ST[key]; r0, r1 = S['rows']; h = r1 - r0; ax = max([k for k in range(3) if k != axis], key=lambda k: np.ptp(P[:, k]))      # the face's own across direction
    a0, a1 = P[:, ax].min(), P[:, ax].max(); t = (P[:, ax] - a0) / max(a1 - a0, 1e-6)
    return np.array([[(p[axis]) / S['periodCm'], 1.0 - (r0 + 0.5 + tt * (h - 1)) / N] for p, tt in zip(P, t)])
def counterK(P):
    S = ST['K']; h = S['rows'][1] - S['rows'][0] + 1; cpx = (S['zTopCm'] - S['zBottomCm']) / h
    return np.array([[(p[0] + 300.0) / S['periodCm'], 1.0 - (S['rows'][0] + (S['zTopCm'] - p[2]) / cpx) / N] for p in P])
def boardA(P):
    S = ST['A']; h = S['rows'][1] - S['rows'][0] + 1; cpx = (S['zTopCm'] - S['zBottomCm']) / h
    return np.array([[(p[0] + S['widthCm'] / 2) / S['widthCm'], 1.0 - (S['rows'][0] + (S['zTopCm'] - p[2]) / cpx) / N] for p in P])
# ---------------------------------------------------------------- per-piece rebuild
P0FBX = {p['name']: p for p in CT['main']['parts']}; PIV = {}
for part in CT['main']['parts']: PIV.setdefault(part['name'], np.array(part['assembly']['locationUeCm'], float) if part['name'] != 'SM_W05_Counter' else np.zeros(3))
def boxes_of(p):
    out = []
    for Vs, S in zip(p.V, p.S):
        assert len(Vs) == 8; U = np.asarray(Vs)[:, [1, 0, 2]]; out.append((U.min(0) - p.pivot, U.max(0) - p.pivot, p.slots[int(S[0])]))
    return out
def tangent_frame(Pr, uv, nrm):
    e1, e2 = Pr[1] - Pr[0], Pr[2] - Pr[0]; d1, d2 = uv[1] - uv[0], uv[2] - uv[0]; det = d1[0] * d2[1] - d2[0] * d1[1]
    if abs(det) < 1e-14: T = np.cross(nrm, [0, 0, 1.0]) if abs(nrm[2]) < .9 else np.cross(nrm, [1.0, 0, 0]); B = np.cross(nrm, T)
    else: T = (e1 * d2[1] - e2 * d1[1]) / det; B = (e2 * d1[0] - e1 * d2[0]) / det
    T = T - nrm * (T @ nrm); T /= np.linalg.norm(T); B = B - nrm * (B @ nrm) - T * (B @ T); B /= np.linalg.norm(B); return T, B
def uniq(rows, dec=9):
    tab, ix = {}, []
    for r_ in np.asarray(rows).round(dec): k = tuple(float(x) for x in r_); ix.append(tab.setdefault(k, len(tab)))
    return np.array(list(tab.keys()), float), np.array(ix, np.int32)
put = lambda nd, t, a: nd.props.__setitem__(0, K.array(t, np.asarray(a).reshape(-1)))
REP = {'schema': 'o9-build/1', 'contract': sha(CONP), 'layout': sha(os.path.join(HERE, 'o9_layout.json')), 'w05Layout': sha(os.path.join(W05, 'source', 'w05_layout.py')), 'pieces': {}}
RT, RU, RS, RP = [], [], [], []
for name in [n for n in dict.fromkeys(p['name'] for p in CT['main']['parts']) if n not in FLOORS]:
    part = P0FBX[name]; src = part['sourceFbx']['path']; assert sha(src) == part['sourceFbx']['sha256'], name
    p = PIECES[name]; assert p.slots == part['slots'], (name, p.slots); piv = PIV[name]; assert np.allclose(p.pivot, piv) or name == 'SM_W05_Counter', (name, p.pivot, piv)
    BX = boxes_of(p); lo_all = np.min([b[0] for b in BX], 0); hi_all = np.max([b[1] for b in BX], 0)
    assert np.allclose(lo_all, part['boundsPieceLocalUeCm'][0]) and np.allclose(hi_all, part['boundsPieceLocalUeCm'][1]), (name, lo_all, hi_all, part['boundsPieceLocalUeCm'])
    doc = K.read(src); g = [x for x in [nd for nd in doc['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    V0 = K.value(g.one('Vertices').props[0]).reshape(-1, 3); assert len(BX) * 12 == part['triangles'] and np.allclose(V0.min(0)[[1, 0, 2]], lo_all) and np.allclose(V0.max(0)[[1, 0, 2]], hi_all)
    rooms = [np.array(r, float) for r in LAY['rooms'].get(name, [])]; faces = []; kinds = {}
    for bi, (lo, hi, slot) in enumerate(BX):
        ext = hi - lo; lo_s, hi_s = lo + piv, hi + piv
        if slot in (DARK, ACC):
            ax = int(np.argmax(ext)); cr = sorted(ext[[k for k in range(3) if k != ax]]); ch = min(GEO['chamferDarkMaxCm'], GEO['chamferDarkFraction'] * cr[0])
            F = prism(lo, hi, ax, ch); kind = 'prism'; meta = {'axis': ax, 'chamfer': round(ch, 3)}
        elif name == 'SM_W05_Counter':
            ztop = GEO['counterPanelTopCm']; F, npf = profile(lo, hi, 1, [(lo[2], GEO['counterRecessCm']), (ztop, 0.0)], [(lo[2], 0.0)]); kind = 'counter'; meta = {'profilePoints': npf}
        elif ext[2] <= 30 and ext[2] < min(ext[0], ext[1]):
            ys = [y - piv[1] for y in np.arange(ST['C']['seamOffsetCm'] - 20000, 20000, ST['C']['bandCm'])]; F = grid_box(lo, hi, ys); kind = 'ceiling'; meta = {}
        else:
            thin = 0 if ext[0] < ext[1] else 1; segs = {}
            for side, c, sg in (('lo', lo_s[thin], -1), ('hi', hi_s[thin], 1)):
                vis = any((r[thin] - c) * sg > 0 and abs(r[thin] - c) < 2500 for r in rooms)
                step = vis and lo_s[2] < ZD and hi_s[2] - ZD >= GEO['minUpperForStepCm']
                segs[side] = [(lo[2], 0.0), (ZD - piv[2], GEO['panelRecessCm'])] if step else [(lo[2], 0.0)]
            F, npf = profile(lo, hi, thin, segs['lo'], segs['hi']); kind = 'wall'; meta = {'thinAxis': 'xy'[thin], 'stepLo': len(segs['lo']) > 1, 'stepHi': len(segs['hi']) > 1, 'profilePoints': npf}
        kinds[bi] = {'slot': slot, 'kind': kind, 'loLocal': lo.round(3).tolist(), 'hiLocal': hi.round(3).tolist(), **meta}
        for poly, n, tag in F: faces.append((poly, n, tag, slot, kind, bi, lo, hi))
    tris, nrm, uvs, sl, tags, own = [], [], [], [], [], []
    for poly, n, tag, slot, kind, bi, lo, hi in faces:
        Ps = poly + piv
        if kind == 'wall': U = wallW(Ps, n) if abs(n[2]) < 0.9 else swatch('wallplain', poly)
        elif kind == 'ceiling': U = ceilC(Ps) if n[2] < -0.9 else swatch('ceiling', poly)
        elif kind == 'counter': U = counterK(poly) if (abs(n[2]) < 0.9 and abs(n[1]) > 0.5) else swatch('counterplain', poly)
        else:
            ax = int(np.argmax(hi - lo))
            if slot == ACC: U = boardA(poly) if (n[1] < -0.99) else swatch('warm', poly)
            elif tag == 'cap': U = swatch('dark', poly)
            else: U = strip_along('M' if tag == 'chamfer' else 'D', poly, n, ax)
        for a, b, c in triangulate(poly, n):
            tris.append(poly[[a, b, c]]); nrm.append(n); uvs.append(U[[a, b, c]]); sl.append(p.slots.index(slot)); tags.append(kind + ':' + tag); own.append(bi)
    TR = np.array(tris); NR = np.array(nrm); UV = np.array(uvs); SL = np.array(sl); OW = np.array(own)
    # containment: every new vertex inside its own original box; closed solids (each undirected edge used twice per box)
    viol = max(float(max(0, (BX[b][0] - t).max(), (t - BX[b][1]).max())) for t, b in zip(TR, OW)); open_edges = 0
    for b in set(OW.tolist()):
        E = {}
        for t in TR[OW == b]:
            for i in range(3):
                k = tuple(sorted((tuple(t[i].round(6)), tuple(t[(i + 1) % 3].round(6))))); E[k] = E.get(k, 0) + 1
        open_edges += sum(1 for v in E.values() if v != 2)
    # raw frame + outward winding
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
    new = {'version': doc['version'], 'top': [K.clone(nd) for nd in doc['top']], 'footId': doc['footId']}; g = [x for x in [nd for nd in new['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    smooth0 = int(np.asarray(K.value(g.one('LayerElementSmoothing').one('Smoothing').props[0]))[0])
    put(g.one('Vertices'), 'd', Vt); put(g.one('PolygonVertexIndex'), 'i', pvi)
    if g.one('Edges') is not None: put(g.one('Edges'), 'i', np.array(edges, np.int32))
    put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.full(len(RAW), smooth0, np.int32))
    ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', Nt); put(ln.one('NormalsIndex'), 'i', ni)
    uvl = g.find('LayerElementUV'); assert len(uvl) == 1 and K.value(uvl[0].one('Name').props[0]) == b'UV0'; put(uvl[0].one('UV'), 'd', U0); put(uvl[0].one('UVIndex'), 'i', u0i)
    put(g.one('LayerElementTangent').one('Tangents'), 'd', np.array(TA)); put(g.one('LayerElementBinormal').one('Binormals'), 'd', np.array(BA))
    lm = g.one('LayerElementMaterial'); mt = K.value(lm.one('MappingInformationType').props[0])
    if mt == b'AllSame': assert (SL == 0).all()
    else: assert mt == b'ByPolygon'; put(lm.one('Materials'), 'i', SL.astype(np.int32))
    dst = os.path.join(OUT, 'fbx', name + '.fbx'); data = K.write_bytes(new); open(dst, 'wb').write(data)
    R2 = K.read(dst); g2 = [x for x in [nd for nd in R2['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]; V2 = K.value(g2.one('Vertices').props[0]).reshape(-1, 3)
    mdl = [x for x in [nd for nd in R2['top'] if nd.name == 'Objects'][0].kids if x.name == 'Model'][0]; mats = [K.value(x.props[1]).split(b'\x00')[0].decode() for x in [nd for nd in R2['top'] if nd.name == 'Objects'][0].kids if x.name == 'Material']
    bErr = float(max(np.abs(V2.min(0)[[1, 0, 2]] - lo_all).max(), np.abs(V2.max(0)[[1, 0, 2]] - hi_all).max()))
    REP['pieces'][name] = {'instances': [q['id'] for q in CT['main']['parts'] if q['name'] == name], 'fbx': 'fbx/%s.fbx' % name, 'sha256': hashlib.sha256(data).hexdigest(), 'sourceFbx': part['sourceFbx'], 'nativeAsset': part['nativeAsset'],
                           'node': K.value(mdl.props[1]).split(b'\x00')[0].decode(), 'slots': mats, 'uvLayers': ['UV0'], 'trianglesBefore': part['triangles'], 'trianglesAfter': int(len(RAW)), 'boxes': len(BX),
                           'kinds': {k: sum(1 for v in kinds.values() if v['kind'] == k) for k in sorted({v['kind'] for v in kinds.values()})}, 'insideOwnBoxMaxViolationCm': round(viol, 6), 'openEdges': open_edges,
                           'signedVolumeRawCm3': round(vol, 1), 'windingFlips': flips, 'outerBoundsErrCm': round(bErr, 5), 'uv0Range': [U0.min(0).round(4).tolist(), U0.max(0).round(4).tolist()], 'boxDetail': kinds}
    RT.append(TR); RU.append(UV); RS += [p.slots[s] for s in SL]; RP += [name] * len(TR)
TOT = {'trianglesBefore': sum(v['trianglesBefore'] for v in REP['pieces'].values()), 'trianglesAfter': sum(v['trianglesAfter'] for v in REP['pieces'].values())}; TOT['netAddedUnique'] = TOT['trianglesAfter'] - TOT['trianglesBefore']; REP['totals'] = TOT
assert TOT['netAddedUnique'] <= CT['main']['limits']['netAdditionalUniqueTriangles']
assert all(v['insideOwnBoxMaxViolationCm'] < 1e-6 and v['openEdges'] == 0 and v['signedVolumeRawCm3'] > 0 and v['outerBoundsErrCm'] < 1e-6 for v in REP['pieces'].values()), {k: (v['insideOwnBoxMaxViolationCm'], v['openEdges'], v['signedVolumeRawCm3'], v['outerBoundsErrCm']) for k, v in REP['pieces'].items()}
np.savez_compressed(os.path.join(OUT, 'candidate-render.npz'), tris=np.concatenate(RT), uv=np.concatenate(RU), slot=np.array(RS), piece=np.array(RP))
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k, v in REP['pieces'].items(): print(k, v['trianglesBefore'], '->', v['trianglesAfter'], v['kinds'], 'viol', v['insideOwnBoxMaxViolationCm'], 'open', v['openEdges'], 'vol', v['signedVolumeRawCm3'], 'bErr', v['outerBoundsErrCm'], v['uv0Range'])
print('TOTAL', TOT)
