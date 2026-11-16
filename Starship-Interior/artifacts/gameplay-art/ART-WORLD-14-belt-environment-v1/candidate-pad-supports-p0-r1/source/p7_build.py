# ART-WORLD-14 candidate-pad-supports-p0 (Claude, MAIN577 stage 3 main, contract ART-WORLD-14-pad-supports-main577.json): two low side foundations under the
# runtime central berth pad (bounds x +-70 m, y +-60 m, z -215..-165 cm), one per pad side, each inside its contract volume (x +-65 m, |y| 47..59 m, z -650..-215 cm).
# Each foundation is one closed-member mesh (slot MI_W11_MineFrame on the installed T_W11 page, no new texture / material / light):
#   plinth    a continuous grounded base over the whole footprint: its underside IS the mother-rock top surface (the frozen MAIN576 SM_W14_MotherRock
#             upward triangles clipped to the footprint) lowered 2 cm (the one listed burial contact), vertical walls up to a flat top at PLINTH_TOP;
#   cap       the continuous top bearing beam along x, top face 0.05 cm above the pad underside (the one listed bearing contact, <= 0.1 cm);
#   spine     a longitudinal web under the cap centre line;
#   frames    transverse diaphragms on a 15.8 m pitch, seated 10 cm into the plinth and the cap; the bays between them stay open as structural recesses
#             (closed behind by the spine - no see-through, no front cover over an open gap).
# Members are chamfered prisms (frozen MAIN572 c2_build.py member logic); UV0: long faces on the D strip (16 m period), chamfers on M, end caps on the dark
# swatch, plinth top on the U (settled dust) strip, plinth walls on the dust swatch, buried underside on the dark swatch (m1_layout.json conventions).
# FBX: a copy of the frozen single-slot WORLD-04 template (raw = (UE.y, UE.x, UE.z), Lcl Rotation 0/0/180) with the geometry / layer arrays, mesh name and
# material name (MI_W11_MineFrame) replaced. Instances: identity axes, scale 1, location = the mesh's site anchor; three axis witnesses per mesh.
# Checks (any failure aborts): contract source SHAs, allowed volumes, budgets, closed members, exact triangle distances to the mother rock, the pad box, every
# installed row, the MAIN577 equipment members and the other base (only base-rock and base-pad may touch; seating rock 1-5 cm, pad <= 0.1 cm), keep-clear
# boxes (approach, pad), Y = +-4500 above Z = -500, and coplanar overlap > 1 mm2 (normal within 0.5 deg, offset < 0.5 cm) except the listed bearing face.
# r1 (MAIN577 stage 3 floor correction, ART-WORLD-14-pad-supports-main577-floor.json, no art attempt charged): design 'r1' takes the engineering-measured runtime pad
# (underside -215.50001192, top -165.50001192 from the r4 ordinary receipt) and moves ONLY the cap's top bearing vertices to the corrected -215.45001192 (0.05 cm into
# the measured underside); assembly origin, plinth / rock underside, spine and frames are unchanged. The a1 draft at -214.95 would have buried 0.55 cm.
# Usage: python p7_build.py <m1 dir> <j5 build dir> <out dir> [design: a1 | r1]
import sys, os, json, hashlib, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
M1, J5, OUT = sys.argv[1:4]; DESIGN = sys.argv[4] if len(sys.argv) > 4 else 'a1'; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-pad-supports-main577.json'); CT = jl(CONP); MAIN = CT['main']
for s in CT['sources']: assert sha(s['path']) == s['sha256'], s['path']
SRC = {os.path.basename(s['path']): s['path'] for s in CT['sources']}
PROT = jl(SRC['protection.json']); PADJ = jl(SRC['runtime-pad.json'])
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-backup-p0')); import b4_gaps as G
sys.path.insert(0, os.path.join(LAB, 'Tools', 'Surface577')); import mesh_distance as MD
mdist = lambda a, b: MD.mesh_dist(a, b, G.tri_dist)
SCN, ROWS, GEO = G.load(M1)
W11L = jl(os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1', 'source-main-p0', 'm1_layout.json')); PAGE = W11L['page']; ST = W11L['strips']
TEMPLATE = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0', 'fbx', 'SM_W04_Mine_CutFace.fbx'); assert sha(TEMPLATE) == '0b35b3dd902014ff73d947bf9ae25c22284a012a31e9a4a327ebc4fc1a3ed108'
# ------------------------------------------------------------------ the installed MAIN576 mother rock (frozen candidate-foundation-p0 FBX, assembly row at the site origin, identity)
ROCKP = SRC['SM_W14_MotherRock.fbx']; ASMP = os.path.join(os.path.dirname(os.path.dirname(ROCKP)), 'assembly.json')
assert any(s['path'] == ASMP for s in CT['sources']); ASM = jl(ASMP); RROW = ASM['rows'][0]                     # the frozen foundation assembly (contract source)
assert RROW['locationUeCm'] == [0.0, 0.0, 0.0] and RROW['xAxisUe'] == [1.0, 0.0, 0.0] and RROW['yAxisUe'] == [0.0, 1.0, 0.0] and RROW['zAxisUe'] == [0.0, 0.0, 1.0] and RROW['scale'] == 1.0
geom = lambda doc: [x for x in [nd for nd in doc['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
arr = lambda nd: K.value(nd.props[0])
g0 = geom(K.read(ROCKP)); VR = arr(g0.one('Vertices')).reshape(-1, 3); PVI = arr(g0.one('PolygonVertexIndex')); IDX = PVI.copy(); IDX[2::3] = -IDX[2::3] - 1; IDX = IDX.reshape(-1, 3)
ln0 = g0.one('LayerElementNormal'); NR = arr(ln0.one('Normals')).reshape(-1, 3)[arr(ln0.one('NormalsIndex'))].reshape(-1, 3, 3)
ROCK = VR[:, [1, 0, 2]][IDX]                                                     # site UE cm (the export transform applied once: raw (y, x, z) -> UE, identity row)
RN = NR[:, :, [1, 0, 2]].mean(1); RN /= np.linalg.norm(RN, axis=1)[:, None]     # outward (stored normals)
ROCKID = RROW['id']
# ------------------------------------------------------------------ design
assert DESIGN in ('a1', 'r1'), DESIGN
CORRP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-pad-supports-main577-floor.json'); CORR = jl(CORRP) if DESIGN == 'r1' else None
if CORR: assert CORR['originalContract']['sha256'] == sha(CONP) and sha(CORR['sourceReceipt']['path']) == CORR['sourceReceipt']['sha256'] and CORR['allowedBearingOverlapCm'] == [0, 0.1]
D = {'plinthTop': -470.0, 'cap': (-300.0, CORR['correctedBearingTopCm'] if CORR else -214.95), 'capCh': 10.0, 'web': 120.0, 'webCh': 0.0, 'frames': 9, 'bury': 2.0}
VOL = MAIN['allowedVolumesCm']; PADB = np.array(PADJ['boundsCm'], float)
if CORR: PADB[0][2], PADB[1][2] = CORR['actual']['padBottomCm'], CORR['actual']['padTopCm']          # measured runtime pad (r4 ordinary receipt); x / y extent unchanged
PAD_UNDER = PADB[0][2]
assert abs(D['cap'][1] - PAD_UNDER) <= 0.1 and D['cap'][1] > PAD_UNDER
SIDES = {'N': {'sign': 1.0, 'vol': VOL[1]}, 'S': {'sign': -1.0, 'vol': VOL[0]}}
FOOT_X = (-6450.0, 6450.0); FOOT_Y = (4750.0, 5850.0); CAP_X = (-6400.0, 6400.0); CAP_Y = (4800.0, 5800.0); FR_Y = (4820.0, 5780.0); SPINE_X = (-6370.0, 6370.0); SPINE_Y = (5240.0, 5360.0)
FR_X = np.linspace(-6320.0, 6320.0, D['frames']); FR_Z = (D['plinthTop'] - 10.0, D['cap'][0] + 10.0); SP_Z = (D['plinthTop'] - 12.0, D['cap'][0] + 8.0)
def frame(axis, side):
    a = axis / np.linalg.norm(axis); s = side - (side @ a) * a; s /= np.linalg.norm(s); u = np.cross(a, s); return a, s, u
def member(p, q, side, w, h, ch=0.0, name=''):
    p, q = np.asarray(p, float), np.asarray(q, float); a, s, u = frame(q - p, np.asarray(side, float)); hw, hh = w / 2, h / 2
    sec = [(hw, -hh + ch), (hw, hh - ch), (hw - ch, hh), (-hw + ch, hh), (-hw, hh - ch), (-hw, -hh + ch), (-hw + ch, -hh), (hw - ch, -hh)] if ch > 0 else [(hw, -hh), (hw, hh), (-hw, hh), (-hw, -hh)]
    P = lambda c, base: base + c[0] * s + c[1] * u; F = []
    for k in range(len(sec)):
        c0, c1 = sec[k], sec[(k + 1) % len(sec)]; n2 = np.array([c1[1] - c0[1], -(c1[0] - c0[0])]); n2 /= np.linalg.norm(n2); n = n2[0] * s + n2[1] * u
        F.append((np.array([P(c0, p), P(c1, p), P(c1, q), P(c0, q)]), n, 'chamfer' if (ch > 0 and k % 2 == 1) else 'long'))
    F.append((np.array([P(c, p) for c in sec[::-1]]), -a, 'cap')); F.append((np.array([P(c, q) for c in sec]), a, 'cap'))
    return {'faces': F, 'axis': a, 'p': p, 'q': q, 'name': name}
def clip_rect(poly, x0, x1, y0, y1):
    out = [np.asarray(p, float) for p in poly]
    for ax, val, keep in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
        inp, out = out, []
        if not inp: break
        for j in range(len(inp)):
            P, Q = inp[j - 1], inp[j]; sp, sq = keep * (P[ax] - val), keep * (Q[ax] - val)
            if sq >= 0:
                if sp < 0: t = sp / (sp - sq); out.append(P + t * (Q - P))
                out.append(Q)
            elif sp >= 0: t = sp / (sp - sq); out.append(P + t * (Q - P))
    ded = []
    for p in out:
        if not ded or np.linalg.norm(p[:2] - ded[-1][:2]) > 1e-6: ded.append(p)
    if len(ded) > 1 and np.linalg.norm(ded[0][:2] - ded[-1][:2]) <= 1e-6: ded.pop()
    return ded
def plinth(sign):
    """closed plinth over the footprint: underside = rock top lowered by bury, vertical walls, flat top; returns member dict + contact record"""
    y0, y1 = sorted((sign * FOOT_Y[0], sign * FOOT_Y[1])); x0, x1 = FOOT_X
    lo, hi = ROCK[:, :, :2].min(1), ROCK[:, :, :2].max(1)
    cand = np.where((RN[:, 2] > 0.05) & (lo[:, 0] <= x1) & (hi[:, 0] >= x0) & (lo[:, 1] <= y1) & (hi[:, 1] >= y0))[0]
    polys, area, used = [], 0.0, []
    for i in cand:
        t = ROCK[i]; n = np.cross(t[1] - t[0], t[2] - t[0])
        if abs(n[2]) < 1e-9: continue
        P = clip_rect(t, x0, x1, y0, y1)
        if len(P) < 3: continue
        a = 0.5 * abs(sum(P[k - 1][0] * P[k][1] - P[k][0] * P[k - 1][1] for k in range(len(P))))
        if a < 1e-6: continue
        polys.append((i, P)); area += a; used.append(int(i))
    full = (x1 - x0) * (y1 - y0); assert abs(area - full) < 1e-3 * full, ('rock top coverage', area, full)       # one rock layer covers the footprint exactly
    key = lambda p: (round(float(p[0]), 3), round(float(p[1]), 3)); VZ = {}
    for i, P in polys:
        for p in P: VZ.setdefault(key(p), []).append(float(p[2]))
    zspread = max(max(v) - min(v) for v in VZ.values()); assert zspread < 1e-3, zspread
    Z = {k: max(v) - D['bury'] for k, v in VZ.items()}; rocktop = max(max(v) for v in VZ.values()); assert rocktop < D['plinthTop'] - 50.0, rocktop
    V = lambda k, z=None: np.array([k[0], k[1], Z[k] if z is None else z])
    F, E = [], {}
    for i, P in polys:
        ks = [key(p) for p in P]
        for j in range(1, len(ks) - 1):
            tri = [ks[0], ks[j + 1], ks[j]]                                       # underside faces down
            pts = np.array([V(k) for k in tri]); n = np.cross(pts[1] - pts[0], pts[2] - pts[0]); L = np.linalg.norm(n)
            if L < 1e-6: continue
            n = n / L
            if n[2] > 0: tri = tri[::-1]; pts = pts[::-1]; n = -n
            F.append((pts, n, 'under'))
            for k in range(3): ee = tuple(sorted((tri[k], tri[(k + 1) % 3]))); E[ee] = E.get(ee, 0) + 1
    assert all(c in (1, 2) for c in E.values())
    bnd = [e for e, c in E.items() if c == 1]; adj = {}
    for a, b in bnd: adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    assert all(len(v) == 2 for v in adj.values())
    loop = [bnd[0][0]]; prev = None
    while True:
        nx = [v for v in adj[loop[-1]] if v != prev][0]
        if nx == loop[0]: break
        prev = loop[-1]; loop.append(nx)
    assert len(loop) == len(adj), 'single boundary loop'
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if sum(loop[k - 1][0] * loop[k][1] - loop[k][0] * loop[k - 1][1] for k in range(len(loop))) < 0: loop = loop[::-1]   # counter-clockwise seen from +z
    top = D['plinthTop']; c = np.array([cx, cy, top])
    for k in range(len(loop)):
        a, b = loop[k], loop[(k + 1) % len(loop)]; ea = np.array([b[0] - a[0], b[1] - a[1]]); n = np.array([ea[1], -ea[0], 0.0]); n /= np.linalg.norm(n)
        F.append((np.array([V(a), V(b), V(b, top), V(a, top)]), n, 'wall'))
        F.append((np.array([c, V(a, top), V(b, top)]), np.array([0, 0, 1.0]), 'top'))
    m = {'faces': F, 'axis': np.array([1.0, 0, 0]), 'p': np.array([x0, y0, top]), 'q': np.array([x1, y0, top]), 'name': 'plinth', 'yspan': (y0, y1)}
    return m, {'rockTriangles': used, 'footprintCm': [[x0, y0], [x1, y1]], 'rockTopZRangeCm': [round(min(min(v) for v in VZ.values()), 2), round(rocktop, 2)], 'buryCm': D['bury'], 'boundaryVertices': len(loop)}
def base(sign):
    sy = lambda a, b: sorted((sign * a, sign * b)); mem, info = [], {}
    pl, info = plinth(sign); mem.append(pl)
    cy = sign * (CAP_Y[0] + CAP_Y[1]) / 2; cz = (D['cap'][0] + D['cap'][1]) / 2
    mem.append(member([CAP_X[0], cy, cz], [CAP_X[1], cy, cz], [0, 1, 0], CAP_Y[1] - CAP_Y[0], D['cap'][1] - D['cap'][0], D['capCh'], 'cap'))
    sz = (SP_Z[0] + SP_Z[1]) / 2; mem.append(member([SPINE_X[0], sign * 5300.0, sz], [SPINE_X[1], sign * 5300.0, sz], [0, 1, 0], SPINE_Y[1] - SPINE_Y[0], SP_Z[1] - SP_Z[0], D['webCh'], 'spine'))
    fz = (FR_Z[0] + FR_Z[1]) / 2; ya, yb = sy(*FR_Y)
    for k, x in enumerate(FR_X): mem.append(member([x, ya, fz], [x, yb, fz], [1, 0, 0], D['web'], FR_Z[1] - FR_Z[0], D['webCh'], 'frame%d' % k))
    return mem, info
# ------------------------------------------------------------------ triangulation, UV, normals (c2_build conventions + plinth tags)
def px(x, row): return (x / PAGE, 1.0 - row / PAGE)
def swatch_uv(poly, n, name):
    c0 = W11L['swatches'][name] + W11L['swatchWidth'] / 2; r0 = (W11L['swatchRow'][0] + W11L['swatchRow'][1]) / 2; d = poly - poly.mean(0); e1 = d[1] - d[0]; e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
    ext = max(np.abs(d @ e1).max(), np.abs(d @ e2).max(), 1.0); k = min(0.05, 40.0 / ext)
    return np.array([px(c0 + k * (q @ e1), r0 + k * (q @ e2)) for q in d])
def face_uv(poly, n, tag, m):
    if tag == 'cap': return swatch_uv(poly, n, 'dark')
    if tag == 'under': return swatch_uv(poly, n, 'dark')
    if tag == 'wall': return swatch_uv(poly, n, 'dust')
    if tag == 'top':
        S = ST['U']; y0, y1 = m['yspan']; h = S['rows'][1] - S['rows'][0] + 1; cpx = max(S['heightCm'], y1 - y0) / h
        return np.array([(q[0] / S['periodCm'], 1.0 - (S['rows'][0] + 0.5 + (q[1] - y0) / cpx) / PAGE) for q in poly])
    S = ST['M' if tag == 'chamfer' else 'D']; r0, r1 = S['rows']; axis = m['axis']; across = np.cross(n, axis); t = (poly - m['p']) @ across; t0, t1 = t.min(), t.max(); f = (t - t0) / max(t1 - t0, 1e-6)
    return np.array([((q - m['p']) @ axis / S['periodCm'], 1.0 - (r0 + 0.5 + ff * (r1 - r0 - 1)) / PAGE) for q, ff in zip(poly, f)])
def mesh_arrays(members):
    TR, NC, UV, OW, TG = [], [], [], [], []
    for mi, m in enumerate(members):
        for poly, n, tag in m['faces']:
            U = face_uv(poly, n, tag, m)
            for j in range(1, len(poly) - 1):
                t = poly[[0, j, j + 1]]; uu = U[[0, j, j + 1]]
                if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) < 1e-6: continue
                if np.cross(t[1] - t[0], t[2] - t[0]) @ n < 0: t = t[[0, 2, 1]]; uu = uu[[0, 2, 1]]
                TR.append(t); NC.append([n, n, n]); UV.append(uu); OW.append(mi); TG.append(tag)
    TR, NC, UV, OW = np.array(TR), np.array(NC), np.array(UV), np.array(OW); UV[:, :, 0] -= np.floor(UV[:, :, 0].min(1))[:, None]; return TR, NC, UV, OW, np.array(TG)
def closed(TR, OW):
    bad = 0
    for b in set(OW.tolist()):
        E = {}
        for t in TR[OW == b]:
            for i in range(3): kk = tuple(sorted((tuple(t[i].round(3)), tuple(t[(i + 1) % 3].round(3))))); E[kk] = E.get(kk, 0) + 1
        bad += sum(1 for v in E.values() if v != 2)
    return bad
def tangent_corners(V, uv, NC):
    n = len(V) // 3; P = V.reshape(n, 3, 3); U = uv.reshape(n, 3, 2); e1 = P[:, 1] - P[:, 0]; e2 = P[:, 2] - P[:, 0]; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(np.abs(r) < 1e-20, 1e-20, r)
    T = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]; Bv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
    Nn = NC.reshape(n, 3, 3); Tc = np.repeat(T[:, None], 3, 1); Tc = Tc - (Tc * Nn).sum(-1, keepdims=True) * Nn; Tc /= np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20)
    sgn = np.sign((np.cross(Nn, Tc) * np.repeat(Bv[:, None], 3, 1)).sum(-1)); sgn[sgn == 0] = 1; Bc = np.cross(Nn, Tc) * sgn[..., None]
    return Tc.reshape(-1, 3), Bc.reshape(-1, 3)
def uniq(rows, dec=6):
    tab, ix = {}, []
    for r_ in np.asarray(rows).round(dec): k = tuple(float(x) for x in r_); ix.append(tab.setdefault(k, len(tab)))
    return np.array(list(tab.keys()), float), np.array(ix, np.int32)
put = lambda nd, t, a: nd.props.__setitem__(0, K.array(t, np.asarray(a).reshape(-1)))
def write_fbx(name, TR, NC, UV):
    doc = K.read(TEMPLATE); new = {'version': doc['version'], 'top': [K.clone(nd) for nd in doc['top']], 'footId': doc['footId']}
    for path, nd in K.walk(new['top']):
        for i, pr in enumerate(nd.props):
            if chr(pr[0]) == 'S':
                v = K.value(pr)
                if b'SM_W04_Mine_CutFace' in v or b'MI_W04_GreyDark' in v: nd.props[i] = K.string(v.replace(b'SM_W04_Mine_CutFace', name.encode()).replace(b'MI_W04_GreyDark', b'MI_W11_MineFrame'))
    RAW = TR[:, :, [1, 0, 2]].copy(); NRAW = NC[:, :, [1, 0, 2]].copy(); U = UV.copy()
    for f in range(len(RAW)):                                                                                   # the swizzle mirrors: raw winding re-wound to agree with the raw normal
        if np.cross(RAW[f, 1] - RAW[f, 0], RAW[f, 2] - RAW[f, 0]) @ NRAW[f, 0] < 0: RAW[f, [1, 2]] = RAW[f, [2, 1]]; U[f, [1, 2]] = U[f, [2, 1]]
    Vt, vi = uniq(RAW.reshape(-1, 3)); pvi = vi.copy(); pvi[2::3] = -pvi[2::3] - 1; seen, edges = set(), []
    for f in range(len(RAW)):
        for i in range(3):
            a, b = int(vi[3 * f + i]), int(vi[3 * f + (i + 1) % 3]); kk = (min(a, b), max(a, b))
            if kk not in seen: seen.add(kk); edges.append(3 * f + i)
    Nt, ni = uniq(NRAW.reshape(-1, 3)); U0, u0i = uniq(U.reshape(-1, 2), 9); TA, BA = tangent_corners(RAW.reshape(-1, 3), U.reshape(-1, 2), NRAW.reshape(-1, 3)); g2 = geom(new)
    smooth0 = int(np.asarray(K.value(g2.one('LayerElementSmoothing').one('Smoothing').props[0]))[0])
    put(g2.one('Vertices'), 'd', Vt); put(g2.one('PolygonVertexIndex'), 'i', pvi); put(g2.one('Edges'), 'i', np.array(edges, np.int32)); put(g2.one('LayerElementSmoothing').one('Smoothing'), 'i', np.full(len(RAW), smooth0, np.int32))
    ln = g2.one('LayerElementNormal'); put(ln.one('Normals'), 'd', Nt); put(ln.one('NormalsIndex'), 'i', ni); uvl = g2.one('LayerElementUV'); put(uvl.one('UV'), 'd', U0); put(uvl.one('UVIndex'), 'i', u0i)
    put(g2.one('LayerElementTangent').one('Tangents'), 'd', TA); put(g2.one('LayerElementBinormal').one('Binormals'), 'd', BA)
    data = K.write_bytes(new); dst = os.path.join(OUT, 'fbx', name + '.fbx'); open(dst, 'wb').write(data); back = K.read(dst); gb = geom(back)
    Vb = arr(gb.one('Vertices')).reshape(-1, 3); Pb = arr(gb.one('PolygonVertexIndex')); Ib = Pb.copy(); Ib[2::3] = -Ib[2::3] - 1; Ib = Ib.reshape(-1, 3)
    assert np.allclose(Vb[Ib], np.round(RAW, 6), atol=1e-6) and len(arr(gb.one('LayerElementMaterial').one('Materials'))) in (1, len(RAW))
    names = sorted({K.value(pr) for _, nd in K.walk(back['top']) for pr in nd.props if chr(pr[0]) == 'S' and (b'SM_W' in K.value(pr) or b'MI_W' in K.value(pr))})
    return hashlib.sha256(data).hexdigest(), Vt, U0, [n.decode('utf-8', 'replace') for n in names]
# ------------------------------------------------------------------ build, place
REP = {'schema': 'p7-build/1', 'design': DESIGN, 'designValues': D, 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'sourcesVerified': len(CT['sources']),
       'template': {'path': rel(TEMPLATE), 'sha256': sha(TEMPLATE), 'why': 'frozen single-slot WORLD-04 piece (Lcl Rotation 0/0/180, raw = (UE.y, UE.x, UE.z)) as for every installed W04 row and the MAIN572 connectors'},
       'rock': {'path': rel(ROCKP), 'sha256': sha(ROCKP), 'row': ROCKID, 'transform': 'frozen candidate-foundation-p0 assembly row: location 0, identity axes, scale 1 (applied once)'}, 'meshes': {}, 'instances': [],
       'padBoxUsedCm': PADB.tolist(), 'floorCorrection': {'path': rel(CORRP), 'sha256': sha(CORRP), 'capTopCm': D['cap'][1], 'overlapIntoMeasuredUndersideCm': round(D['cap'][1] - PAD_UNDER, 8)} if CORR else None}
PLACED = {}; RENDER = {'tris': [], 'uv': [], 'nrm': [], 'inst': [], 'tag': []}
for side, cfg in SIDES.items():
    sign = cfg['sign']; name = 'SM_W14_PadBase' + side; iid = 'belt_mine/pad577/base' + side; loc = np.array([0.0, sign * 5300.0, -215.0])
    mem, pinfo = base(sign); TRw, NC, UV, OW, TG = mesh_arrays(mem); ob = closed(TRw, OW); assert ob == 0, (name, ob)
    lo_w, hi_w = TRw.reshape(-1, 3).min(0), TRw.reshape(-1, 3).max(0); vmin, vmax = np.array(cfg['vol']['min'], float), np.array(cfg['vol']['max'], float)
    assert np.all(lo_w >= vmin - 1e-6) and np.all(hi_w <= vmax + np.array([1e-6, 1e-6, 0.1])), (side, lo_w, hi_w)          # z max: the contract's <= 0.1 cm bearing contact above -215
    TR = TRw - loc; h, Vt, U0, names = write_fbx(name, TR, NC, UV)
    wit = []
    for ax, lab in ((0, '+x'), (1, '+y'), (2, '+z')):
        L = TR.reshape(-1, 3); i = int(np.lexsort((L[:, (ax + 2) % 3], L[:, (ax + 1) % 3], -L[:, ax]))[0])
        wit.append({'extremeOfPieceLocalUe': lab, 'rawFbxCm': L[i][[1, 0, 2]].round(3).tolist(), 'pieceLocalUeCm': L[i].round(3).tolist(), 'siteUeCm': (L[i] + loc).round(3).tolist()})
    REP['meshes'][name] = {'fbx': 'fbx/%s.fbx' % name, 'sha256': h, 'triangles': len(TR), 'members': [m['name'] for m in mem], 'trianglesByPart': {t: int((TG == t).sum()) for t in sorted(set(TG.tolist()))},
                           'slot': 'MI_W11_MineFrame', 'fbxNames': names, 'boundsLocalCm': [TR.reshape(-1, 3).min(0).round(3).tolist(), TR.reshape(-1, 3).max(0).round(3).tolist()],
                           'boundsSiteCm': [lo_w.round(3).tolist(), hi_w.round(3).tolist()], 'allowedVolumeCm': cfg['vol'], 'uv0Range': [U0.min(0).round(4).tolist(), U0.max(0).round(4).tolist()], 'openEdges': ob, 'axisWitnesses': wit, 'plinth': pinfo}
    REP['instances'].append({'id': iid, 'mesh': name, 'suggestedAsset': '/Game/World428/Pad577/Meshes/' + name, 'material': MAIN['materials'][0]['asset'], 'locationUeCm': loc.tolist(), 'xAxisUe': [1, 0, 0], 'yAxisUe': [0, 1, 0], 'zAxisUe': [0, 0, 1], 'scale': 1.0,
                             'collision': 'none (visual only, NoCollision); the existing pad UBox and rock / equipment query stay', 'rollback': 'remove this row'})
    PLACED[iid] = (name, TRw, OW, TG); RENDER['tris'].append(TRw); RENDER['uv'].append(UV); RENDER['nrm'].append(NC); RENDER['inst'] += [iid] * len(TRw); RENDER['tag'] += TG.tolist()
tot = sum(v['triangles'] for v in REP['meshes'].values()); B = MAIN['budget']
REP['budget'] = {'meshes': len(REP['meshes']), 'instances': len(REP['instances']), 'triangles': tot, 'newTextures': 0, 'newMaterials': 0, 'newLights': 0, 'limits': B}
assert len(REP['meshes']) <= B['meshesMax'] and len(REP['instances']) <= B['instancesMax'] and tot <= B['trianglesTotalMax'], REP['budget']
# ------------------------------------------------------------------ distances / contacts
def box_tris(a, b):
    V = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]); Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([[V[q[0]], V[q[i]], V[q[i + 1]]] for q in Q for i in (1, 2)])
JN = np.load(os.path.join(J5, 'candidate-render.npz'))
OTHER = {k: v for k, v in GEO.items() if not k.startswith('REF_')}
OTHER[ROCKID] = ROCK; OTHER[PADJ['id']] = box_tris(PADB[0], PADB[1])
for r in ('belt_mine_001', 'belt_mine_002'): OTHER[r.replace('_0', '/0') + '+main577-equipment'] = JN[r + '_tris']
ALL = dict(OTHER); ALL.update({k: v[1] for k, v in PLACED.items()})
JOINTS = {(iid, ROCKID) for iid in PLACED} | {(iid, PADJ['id']) for iid in PLACED}
SEAT = {ROCKID: (1.0, 5.0), PADJ['id']: (0.0, 0.1)}
def aabb(T): return T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
def depth_into(points, T):
    out = []
    for p in points:
        e = p + np.array([0.01, 0.013, 1e7]); h, _ = G.seg_hits_tri(p, e, T); q = G.pt_tri(np.repeat(p[None], len(T), 0), T); d = float(np.linalg.norm(q - p, axis=1).min()); out.append(d if int(h.sum()) % 2 == 1 else -d)
    return np.array(out)
pairs = []; done = set()
for iid, (name, W, OW, TG) in PLACED.items():
    lo, hi = aabb(W)
    for oid, T in ALL.items():
        if oid == iid or frozenset((iid, oid)) in done: continue
        done.add(frozenset((iid, oid))); lo2, hi2 = aabb(T)
        if np.any(lo2 - hi > 3000) or np.any(lo - hi2 > 3000): continue
        d, ia, ib, pa, pb = mdist(W, T); joint = (iid, oid) in JOINTS
        rec = {'a': iid, 'b': oid, 'joint': joint, 'minDistCm': round(float(d), 4), 'pointA': np.round(pa, 2).tolist(), 'pointB': np.round(pb, 2).tolist(), 'triangleA': int(ia), 'triangleB': int(ib)}
        if joint:
            V = np.unique(W.reshape(-1, 3).round(4), axis=0); tlo, thi = aabb(T); V = V[np.all((V >= tlo - 1) & (V <= thi + 1), axis=1)]; dep = depth_into(V, T); ins = V[dep > 0]
            rec['seatingCm'] = round(float(dep.max()), 4) if len(dep) else 0.0; rec['verticesInside'] = int(len(ins))
            rec['contactPointsSiteCm'] = ins[np.linspace(0, len(ins) - 1, min(6, len(ins))).astype(int)].round(2).tolist() if len(ins) else []
            lo_s, hi_s = SEAT[oid]; rec['seatingAllowedCm'] = [lo_s, hi_s]
        pairs.append(rec)
bad = [p for p in pairs if (not p['joint'] and p['minDistCm'] <= 0.0) or (p['joint'] and (p['minDistCm'] > 0.0 or p['seatingCm'] > p['seatingAllowedCm'][1] + 1e-6 or p['seatingCm'] <= p['seatingAllowedCm'][0] - 1e-6 and p['seatingAllowedCm'][0] > 0))]
missing = [j for j in JOINTS if not any({p['a'], p['b']} == set(j) for p in pairs)]
assert not bad and not missing, (bad, missing)
# rock seating per plinth underside vertex: every underside vertex 1-5 cm below the rock surface (vertical), nothing else of the base below the rock
for iid, (name, W, OW, TG) in PLACED.items():
    U = np.unique(W[TG == 'under'].reshape(-1, 3).round(4), axis=0); dep = depth_into(U, ROCK)
    assert dep.min() >= 1.0 - 1e-3 and dep.max() <= 5.0 + 1e-3, (iid, dep.min(), dep.max())
    O = np.unique(W[(TG != 'under') & (TG != 'wall')].reshape(-1, 3).round(4), axis=0); dep2 = depth_into(O, ROCK); assert dep2.max() < 0, (iid, dep2.max())
    REP.setdefault('rockSeating', {})[iid] = {'undersideVertices': len(U), 'depthCmMinMax': [round(float(dep.min()), 4), round(float(dep.max()), 4)], 'otherVerticesInsideRock': 0}
# ------------------------------------------------------------------ keep-clear boxes and the Y = +-4500 above Z = -500 rule
boxes = {}
for k, bb in PROT['originalKeepClearCm'].items():
    a, b = np.array(bb['min'], float), np.array(bb['max'], float); BT = box_tris(a, b); res = {}
    for iid, (name, W, OW, TG) in PLACED.items():
        V = W.reshape(-1, 3); ins = int(np.all((V >= a) & (V <= b), axis=1).sum()); d = mdist(W, BT)[0]; res[iid] = {'verticesInside': ins, 'minDistToBoxSurfaceCm': round(float(d), 3)}
        assert ins == 0 and d > 0, (k, iid, ins, d)
    boxes[k] = res
for iid, (name, W, OW, TG) in PLACED.items():
    V = W.reshape(-1, 3); assert not np.any((np.abs(V[:, 1]) <= 4500) & (V[:, 2] > -500)), iid
# ------------------------------------------------------------------ coplanar overlap (new vs new of another member, new vs joined rock / pad)
def nrm_(T): n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(n, axis=1); return n / np.maximum(a, 1e-12)[:, None]
def clip2(P, Q):
    out = P
    for i in range(len(Q)):
        a, b = Q[i], Q[(i + 1) % len(Q)]; inp, out = out, []
        if not inp: break
        side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]; sp_, sq = side(p), side(q)
            if sp_ >= 0: out.append(p)
            if (sp_ >= 0) != (sq >= 0): t = sp_ / (sp_ - sq); out.append(p + t * (q - p))
    return out
area2 = lambda P: sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
ccw = lambda P: P if area2(P) > 0 else P[::-1]
CT_T, CT_I = [], []
for iid, (name, W, OW, TG) in PLACED.items():
    for t, o in zip(W, OW): CT_T.append(t); CT_I.append('%s#%d' % (iid, o))
nnew = len(CT_T)
for oid in (ROCKID, PADJ['id']):
    for t in OTHER[oid]: CT_T.append(t); CT_I.append(oid)
CT_T = np.array(CT_T, float); cn = nrm_(CT_T); lo_c, hi_c = CT_T.min(1), CT_T.max(1); hits = []; pairsc = 0
for i in range(nnew):
    t = CT_T[i]; n = cn[i]; lo, hi = t.min(0) - 0.5, t.max(0) + 0.5
    cand = np.where(np.all(lo_c <= hi, 1) & np.all(hi_c >= lo, 1) & (np.abs(cn @ n) > 0.99996) & (np.abs((CT_T[:, 0] - t[0]) @ n) < 0.5))[0]
    u = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0]); u /= np.linalg.norm(u); v = np.cross(n, u); P = ccw([np.array([p @ u, p @ v]) for p in t])
    for j in cand:
        if j == i or (j < nnew and j < i) or CT_I[j] == CT_I[i]: continue
        pairsc += 1; Q = ccw([np.array([p @ u, p @ v]) for p in CT_T[j]]); C = clip2(P, Q); a = 0.5 * abs(area2(C)) if len(C) >= 3 else 0.0
        if a > 0.01: hits.append({'a': CT_I[i], 'b': CT_I[j], 'cm2': round(float(a), 3), 'offsetCm': round(float(abs((CT_T[j][0] - t[0]) @ n)), 4), 'atCm': t.mean(0).round(1).tolist(), 'normal': n.round(3).tolist()})
intended = [h for h in hits if h['b'] == PADJ['id'] and h['normal'][2] in (1.0, -1.0) and abs(h['offsetCm'] - (D['cap'][1] - PAD_UNDER)) < 1e-3 and h['a'].endswith('#1')]
stray = [h for h in hits if h not in intended]; assert not stray, stray[:10]
REP.update({'joints': sorted([p for p in pairs if p['joint']], key=lambda p: (p['a'], p['b'])), 'clearances': sorted([p for p in pairs if not p['joint']], key=lambda p: p['minDistCm'])[:40], 'pairsChecked': len(pairs), 'keepClearBoxes': boxes,
            'yRule': 'no vertex with |y| <= 4500 above z -500: pass',
            'coplanar': {'rule': 'new triangle vs every other new member / the joined rock and pad faces: |n1.n2| > 0.99996, offset < 0.5 cm, overlap > 1 mm2', 'pairsTested': pairsc, 'stray': 0,
                         'intendedBearingFace': {'what': 'cap top (z %.8f) against the runtime pad underside (z %.8f): the listed <= 0.1 cm bearing contact; the pad face lies inside the cap, the cap face inside the pad; area summed over both bases' % (D['cap'][1], PAD_UNDER),
                                                 'triangles': len(intended), 'cm2': round(sum(h['cm2'] for h in intended), 1)}}})
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
asm = {'schema': 'p7-assembly/1', 'task': 'MAIN577 stage 3 main', 'contract': REP['contract'], 'frame': 'site-local UE cm; location + (lx xAxis + ly yAxis + lz zAxis) over piece-local UE vertices (raw.y, raw.x, raw.z); engine adds its imported +90 yaw once (as for every installed W04 row)',
       'rows': [dict(r, fbx=REP['meshes'][r['mesh']]['fbx'], fbxSha256=REP['meshes'][r['mesh']]['sha256'], triangles=REP['meshes'][r['mesh']]['triangles'], slots=[{'index': 0, 'slot': 'MI_W11_MineFrame', 'material': MAIN['materials'][0]['asset']}], axisWitnesses=REP['meshes'][r['mesh']]['axisWitnesses']) for r in REP['instances']],
       'rollback': 'remove the two added rows; nothing else changes (rock, pad, query, collision untouched)'}
json.dump(asm, open(os.path.join(OUT, 'assembly.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
np.savez_compressed(os.path.join(OUT, 'candidate-render.npz'), tris=np.concatenate(RENDER['tris']), uv=np.concatenate(RENDER['uv']), nrm=np.concatenate(RENDER['nrm']), inst=np.array(RENDER['inst']), tag=np.array(RENDER['tag']))
for k, v in REP['meshes'].items(): print(k, v['triangles'], v['trianglesByPart'], v['sha256'][:12], v['boundsSiteCm'], v['plinth']['rockTopZRangeCm'], len(v['plinth']['rockTriangles']))
print('BUDGET', REP['budget'])
for p in REP['joints']: print('JOINT', p['a'], p['b'], 'dist', p['minDistCm'], 'seat', p['seatingCm'], 'inside', p['verticesInside'])
for p in REP['clearances'][:8]: print('CLEAR', p['a'], p['b'], p['minDistCm'])
print('BOXES', boxes); print('ROCKSEAT', REP['rockSeating']); print('COPLANAR', REP['coplanar']['pairsTested'], REP['coplanar']['intendedBearingFace'])
