# ART-WORLD-11 candidate-connections-p1 (Claude, MAIN577 backup): visible joints of the north conveyor (belt_mine/001) and crusher (belt_mine/002), added INSIDE
# each piece's original envelope to the installed Finish563 meshes (WORLD11 candidate-main-p0 FBX, contract-locked; every original corner, normal, UV0 and slot kept).
#   crusher: a ring girder under the house tying the four legs (+ the house underside), ground ties between the legs, eight knee braces leg -> girder, leg pads,
#            a flange plate where the roof hopper meets the roof;
#   conveyor: the transfer hood (MineShell) where the gallery enters the crusher house's south wall, a flange collar round the gallery just outside it (in the
#            gallery's own frame), two cross ties + an X brace (on opposite leg faces, no coplanar overlap) on each A-frame, and foot plates.
# Members are chamfered prisms as in the frozen m1_build.py; UV0 uses the installed T_W11 page exactly as m1 did (dark: D strip / M chamfer / dark swatch;
# shell: S strip / U strip / plain swatch) - no new texture, no new MI (slot 0 MI_W11_MineShell, slot 1 MI_W11_MineFrame).
# Usage: python j5_build.py <m1 dir> <out dir>
import sys, os, json, hashlib, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
M1, OUT = sys.argv[1:3]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-surface-readability-main577.json'); CT = jl(CONP); BK = CT['backup']
LAY = jl(os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1', 'source-main-p0', 'm1_layout.json')); N = LAY['page']; ST = LAY['strips']
Z = np.load(os.path.join(M1, 'scene', 'scene.npz'), allow_pickle=True)
# ---------------------------------------------------------------- generators (m1_build.prism, frozen logic re-used)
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
def member(c, A, hh, slot, name, ch=None):                                          # chamfered box: centre c, columns of A = local axes, half extents hh (piece-local UE cm)
    ax = int(np.argmax(hh)); cr = sorted([2 * hh[q] for q in range(3) if q != ax]); ch = min(8.0, 0.2 * cr[0]) if ch is None else ch
    return {'name': name, 'slot': slot, 'c': np.array(c, float), 'A': np.array(A, float), 'hh': np.array(hh, float), 'faces': prism(-np.array(hh, float), np.array(hh, float), ax, [ch] * 4), 'axis': ax}
I3 = np.eye(3)
def strut(a, b, w, t, slot, name, up=(0, 0, 1.0), ext=20.0):                         # member from point a to b (extended ext cm into both ends), section w x t
    a, b = np.array(a, float), np.array(b, float); u = (b - a) / np.linalg.norm(b - a); v = np.cross(up, u); v = v / np.linalg.norm(v) if np.linalg.norm(v) > 1e-6 else np.array([0, 1.0, 0]); wv = np.cross(u, v)
    return member((a + b) / 2, np.stack([u, v, wv], 1), [np.linalg.norm(b - a) / 2 + ext, w / 2, t / 2], slot, name)
# ---------------------------------------------------------------- UV0 on the installed page (m1_build functions, frozen logic)
def px(col, row): return np.array([col / N, 1.0 - row / N])
def swatch(name, P):
    s = LAY['swatches'][name] + LAY['swatchWidth'] / 2; r0 = (LAY['swatchRow'][0] + LAY['swatchRow'][1]) / 2; d = P - P.mean(0); a = np.argsort(-np.abs(d).max(0))[:2]
    return np.array([px(s + 0.002 * q[a[0]], r0 + 0.002 * q[a[1]]) for q in d])
def vrow_bottom(key, z, z0, z1):
    S = ST[key]; h = S['rows'][1] - S['rows'][0] + 1; cpx = max(S['heightCm'], z1 - z0) / h; return S['rows'][1] + 1 - (z - z0) / cpx
def stripS(Ps, n, z0, z1):
    t = np.array([-n[1], n[0], 0.0]); t = t / max(np.linalg.norm(t), 1e-9); return np.array([[(p @ t) / ST['S']['periodCm'], 1.0 - vrow_bottom('S', p[2], z0, z1) / N] for p in Ps])
def stripU(Ps, y0, y1):
    S = ST['U']; h = S['rows'][1] - S['rows'][0] + 1; cpx = max(S['heightCm'], y1 - y0) / h; return np.array([[p[0] / S['periodCm'], 1.0 - (S['rows'][0] + (p[1] - y0) / cpx) / N] for p in Ps])
def strip_local(key, Ploc, axis):
    S = ST[key]; r0, r1 = S['rows']; h = r1 - r0; ax = max([k for k in range(3) if k != axis], key=lambda k: np.ptp(Ploc[:, k])); a0, a1 = Ploc[:, ax].min(), Ploc[:, ax].max(); t = (Ploc[:, ax] - a0) / max(a1 - a0, 1e-6)
    return np.array([[p[axis] / S['periodCm'], 1.0 - (r0 + 0.5 + tt * (h - 1)) / N] for p, tt in zip(Ploc, t)])
# ---------------------------------------------------------------- parts (piece-local UE cm; slot 0 = MI_W04_GreyStructure -> MineShell, 1 = MI_W04_GreyDark -> MineFrame)
SH, DK = 0, 1
CR = []                                                                             # crusher 002: legs at x +-1100, y -750 / 850 (200 x 200, z -10..925), house x +-1250, y -900..1000, z 905..3105
for y in (-750.0, 850.0): CR.append(member((0, y, 875), I3, [1020, 45, 45], DK, 'girder-x%+d' % y))               # ring girder z 830..920 (into the house underside); y +-45 keeps the north one 5 cm off cut face 004
for x in (-1100.0, 1100.0): CR.append(member((x, 50, 870), I3, [60, 820, 42], DK, 'girder-y%+d' % x))                 # top / bottom offset from the x girders: no coplanar corner
for y in (-750.0, 850.0): CR.append(member((0, y, 36), I3, [1020, 45, 40], DK, 'tie-x%+d' % y))                    # ground ties z -4..76: bedded 4 cm into deck 009 (never flush with its top)
for x in (-1100.0, 1100.0): CR.append(member((x, 50, 36), I3, [50, 820, 38], DK, 'tie-y%+d' % x))                    # z -2..74
for x in (-1100.0, 1100.0):
    for y in (-750.0, 850.0):
        sx, sy = -np.sign(x), (1 if y < 0 else -1)
        CR.append(strut((x + sx * 100, y, 430), (x + sx * 420, y, 840), 70, 70, DK, 'brace-x(%+d,%+d)' % (x, y), up=(0, 1.0, 0)))   # in the leg's x-plane
        CR.append(strut((x, y + sy * 100, 430), (x, y + sy * 420, 840), 70, 70, DK, 'brace-y(%+d,%+d)' % (x, y), up=(1.0, 0, 0)))   # in the leg's y-plane
        CR.append(member((x, y, 15), I3, [160, 160, 21], DK, 'pad(%+d,%+d)' % (x, y), ch=6) if y < 0 else member((x, 791.5, 15), I3, [160, 101.5, 21], DK, 'pad(%+d,%+d)' % (x, y), ch=6))   # leg pad z -6..36 (bedded 6 cm); north pads stop 7 cm short of cut face 004 (2 cm off the tie face)
CR.append(member((0, 915, 3108), I3, [760, 375, 28], DK, 'hopper-flange', ch=6))                                                     # roof hopper base plate (hopper x +-700, y 600..1300; flange y 540..1290)
CV = []                                                                             # conveyor 001: gallery centre (0, 175, 3105), axes u (long), x, n; A-frames at y 800 / -300
GU, GX, GN = np.array([0, -0.9602, 0.2793]), np.array([-1.0, 0, 0]), np.array([0, 0.2793, 0.9602]); GU /= np.linalg.norm(GU); GN /= np.linalg.norm(GN); GC = np.array([0, 175.0, 3105.0])
s_wall = (175.0 - 1450.0) / 0.9602                                                  # gallery station where y = 1450 (just south of the house wall at y 1500)
CV.append(member(GC + GU * (s_wall - 10), np.stack([GU, GX, GN], 1), [70, 320, 270], SH, 'transfer-hood', ch=12))                  # hood round the gallery at the wall
cg = GC + GU * (s_wall + 110)
for k, (o, h) in enumerate(((GN * 225, [22, 275, 18]), (-GN * 225, [22, 275, 18]), (GX * 268, [24, 20, 256]), (-GX * 268, [24, 20, 256]))):   # bars bite 2-3 cm into the gallery
    CV.append(member(cg + o, np.stack([GU, GX, GN], 1), h, DK, 'collar-%d' % k, ch=4))                                               # flange collar outside the hood
LEG = {800.0: (1397.5, 0.1407 / 0.9901), -300.0: (1562.5, 0.1262 / 0.992)}           # A-frame legs: x(z) = +-(320 + (z - zc) * k)
for yf, (zc, kk) in LEG.items():
    xz = lambda z, zc=zc, kk=kk: 320.0 - (z - zc) * kk                             # the legs splay outward going down
    zs = (700.0, 1700.0) if yf > 0 else (800.0, 1900.0)
    for z in zs: CV.append(strut((-xz(z), yf, z), (xz(z), yf, z), 60, 60, DK, 'tie(%+d,%d)' % (yf, z), up=(0, 0, 1.0), ext=25))
    za, zb = zs; CV.append(strut((-xz(za), yf - 40, za), (xz(zb), yf - 40, zb), 50, 30, DK, 'xbrace-a(%+d)' % yf, up=(0, 1.0, 0), ext=15))     # front face
    CV.append(strut((xz(za), yf + 40, za), (-xz(zb), yf + 40, zb), 50, 30, DK, 'xbrace-b(%+d)' % yf, up=(0, 1.0, 0), ext=15))                 # back face
    for sx in (-1, 1): CV.append(member((sx * 505.0, yf, -4), I3, [55, 80, 12], DK, 'foot(%+d,%+d)' % (yf, sx), ch=4))
PARTS = {'belt_mine/001': ('SM_W04_Mine_Conveyor', CV, np.array([0, 9300.0, -205.0])), 'belt_mine/002': ('SM_W04_Mine_Crusher', CR, np.array([0, 11700.0, -205.0]))}
# ---------------------------------------------------------------- build each mesh: source corners + new members
geom = lambda doc: [x for x in [nd for nd in doc['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
def tangent_corners(V, uv, NC):
    n = len(V) // 3; P = V.reshape(n, 3, 3); U = uv.reshape(n, 3, 2); e1 = P[:, 1] - P[:, 0]; e2 = P[:, 2] - P[:, 0]; d1 = U[:, 1] - U[:, 0]; d2 = U[:, 2] - U[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; r = np.where(np.abs(r) < 1e-20, 1e-20, r); T = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / r[:, None]; Bv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / r[:, None]
    Nn = NC.reshape(n, 3, 3); Tc = np.repeat(T[:, None], 3, 1); Tc = Tc - (Tc * Nn).sum(-1, keepdims=True) * Nn; Tc /= np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20)
    sgn = np.sign((np.cross(Nn, Tc) * np.repeat(Bv[:, None], 3, 1)).sum(-1)); sgn[sgn == 0] = 1; return Tc.reshape(-1, 3), (np.cross(Nn, Tc) * sgn[..., None]).reshape(-1, 3)
def uniq(rows, dec=9):
    tab, ix = {}, []
    for r_ in np.asarray(rows).round(dec): k = tuple(float(x) for x in r_); ix.append(tab.setdefault(k, len(tab)))
    return np.array(list(tab.keys()), float), np.array(ix, np.int32)
put = lambda nd, t, a: nd.props.__setitem__(0, K.array(t, np.asarray(a).reshape(-1)))
SRCF = {p['row']: p for p in BK['parts']}; REP = {'schema': 'j5-build/1', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'pieces': {}}; RENDER = {}
for row, (name, parts, piv) in PARTS.items():
    sp = SRCF[row]['source']; assert sha(sp['path']) == sp['sha256'], row
    doc = K.read(sp['path']); g = geom(doc); arr = lambda nd: K.value(nd.props[0])
    VR = arr(g.one('Vertices')).reshape(-1, 3); PVI = arr(g.one('PolygonVertexIndex')); IDX = PVI.copy(); IDX[2::3] = -IDX[2::3] - 1; IDX = IDX.reshape(-1, 3); nf0 = len(IDX)
    assert nf0 == SRCF[row]['triangles'], (row, nf0)
    ln0 = g.one('LayerElementNormal'); NR0 = arr(ln0.one('Normals')).reshape(-1, 3)[arr(ln0.one('NormalsIndex'))].reshape(-1, 3, 3)
    lu0 = g.one('LayerElementUV'); UV0 = arr(lu0.one('UV')).reshape(-1, 2)[arr(lu0.one('UVIndex'))].reshape(-1, 3, 2); MAT0 = arr(g.one('LayerElementMaterial').one('Materials')).astype(int)
    smooth0 = int(arr(g.one('LayerElementSmoothing').one('Smoothing'))[0]); RAW0 = VR[IDX]                                  # raw corners (UE.y, UE.x, UE.z), piece-local
    LO, HI = VR[:, [1, 0, 2]].min(0), VR[:, [1, 0, 2]].max(0)                                                             # original envelope, piece-local UE
    tri, nrm, uv, sl, own, viol = [], [], [], [], [], 0.0
    for pi, m in enumerate(parts):
        corners = (m['c'] + (m['A'] @ (np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) * m['hh']).T).T)
        viol = max(viol, float(np.maximum(LO - corners, 0).max()), float(np.maximum(corners - HI, 0).max()))
        z0, z1 = (corners[:, 2] + piv[2]).min(), (corners[:, 2] + piv[2]).max(); y0, y1 = (corners[:, 1] + piv[1]).min(), (corners[:, 1] + piv[1]).max()
        for poly, n_l, tag in m['faces']:
            Pw = m['c'] + poly @ m['A'].T; n = m['A'] @ n_l; Ps = Pw + piv
            if m['slot'] == SH: U = stripS(Ps, n, z0, z1) if abs(n[2]) < 0.7 else stripU(Ps, y0, y1) if n[2] > 0.7 else swatch('shellplain', Pw)
            elif tag == 'cap': U = swatch('dark', Pw)
            else: U = strip_local('M' if tag == 'chamfer' else 'D', poly, m['axis'])
            for k in range(1, len(poly) - 1):
                a, b, c = 0, k, k + 1; t3 = Pw[[a, b, c]]
                if np.cross(t3[1] - t3[0], t3[2] - t3[0]) @ n < 0: b, c = c, b
                tri.append(Pw[[a, b, c]]); nrm.append(np.array([n, n, n])); uv.append(U[[a, b, c]]); sl.append(m['slot']); own.append(pi)
    TRn = np.array(tri); NRn = np.array(nrm); UVn = np.array(uv); SLn = np.array(sl); OWn = np.array(own)
    UVn[:, :, 0] -= np.floor(UVn[:, :, 0].min(1))[:, None]                                                                  # as m1: drop whole-number u offsets
    open_e = 0
    for pi in range(len(parts)):
        Ed = {}
        for t in TRn[OWn == pi]:
            for i in range(3): kk = tuple(sorted((tuple(t[i].round(4)), tuple(t[(i + 1) % 3].round(4))))); Ed[kk] = Ed.get(kk, 0) + 1
        open_e += sum(1 for v in Ed.values() if v != 2)
    RAWn = TRn[:, :, [1, 0, 2]]; NRWn = NRn[:, :, [1, 0, 2]]
    for f in range(len(RAWn)):                                                                                              # raw winding follows the raw normal (UE->raw mirrors)
        if np.cross(RAWn[f, 1] - RAWn[f, 0], RAWn[f, 2] - RAWn[f, 0]) @ NRWn[f, 0] < 0: RAWn[f, [1, 2]] = RAWn[f, [2, 1]]; UVn[f, [1, 2]] = UVn[f, [2, 1]]
    RAW = np.concatenate([RAW0, RAWn]); NRW = np.concatenate([NR0, NRWn]); UVA = np.concatenate([UV0, UVn]); SLA = np.concatenate([MAT0, SLn])
    Vt, vi = uniq(RAW.reshape(-1, 3)); pvi = vi.copy(); pvi[2::3] = -pvi[2::3] - 1; seen, edges = set(), []
    for f in range(len(RAW)):
        for i in range(3):
            a, b = int(vi[3 * f + i]), int(vi[3 * f + (i + 1) % 3]); kk = (min(a, b), max(a, b))
            if kk not in seen: seen.add(kk); edges.append(3 * f + i)
    Nt, ni = uniq(NRW.reshape(-1, 3)); Ut, ui = uniq(UVA.reshape(-1, 2)); TA, BA = tangent_corners(RAW.reshape(-1, 3), UVA.reshape(-1, 2), NRW.reshape(-1, 3))
    new = {'version': doc['version'], 'top': [K.clone(nd) for nd in doc['top']], 'footId': doc['footId']}; g2 = geom(new)
    put(g2.one('Vertices'), 'd', Vt); put(g2.one('PolygonVertexIndex'), 'i', pvi)
    if g2.one('Edges') is not None: put(g2.one('Edges'), 'i', np.array(edges, np.int32))
    put(g2.one('LayerElementSmoothing').one('Smoothing'), 'i', np.full(len(RAW), smooth0, np.int32)); l2 = g2.one('LayerElementNormal'); put(l2.one('Normals'), 'd', Nt); put(l2.one('NormalsIndex'), 'i', ni)
    put(g2.one('LayerElementUV').one('UV'), 'd', Ut); put(g2.one('LayerElementUV').one('UVIndex'), 'i', ui); put(g2.one('LayerElementTangent').one('Tangents'), 'd', TA); put(g2.one('LayerElementBinormal').one('Binormals'), 'd', BA)
    put(g2.one('LayerElementMaterial').one('Materials'), 'i', SLA.astype(np.int32)); data = K.write_bytes(new); dst = os.path.join(OUT, 'fbx', name + '.fbx'); open(dst, 'wb').write(data)
    # re-read: the first nf0 polygons must be the source corners / normals / UV exactly
    g3 = geom(K.read(dst)); V3 = arr(g3.one('Vertices')).reshape(-1, 3); P3 = arr(g3.one('PolygonVertexIndex')); I3_ = P3.copy(); I3_[2::3] = -I3_[2::3] - 1; I3_ = I3_.reshape(-1, 3)
    l3 = g3.one('LayerElementNormal'); N3 = arr(l3.one('Normals')).reshape(-1, 3)[arr(l3.one('NormalsIndex'))].reshape(-1, 3, 3); u3 = g3.one('LayerElementUV'); U3 = arr(u3.one('UV')).reshape(-1, 2)[arr(u3.one('UVIndex'))].reshape(-1, 3, 2)
    keep = bool(np.array_equal(V3[I3_[:nf0]], RAW0) and np.allclose(N3[:nf0], NR0, atol=1e-9) and np.allclose(U3[:nf0], UV0, atol=1e-9) and np.array_equal(arr(g3.one('LayerElementMaterial').one('Materials'))[:nf0], MAT0))
    REP['pieces'][row] = {'mesh': name, 'fbx': 'fbx/%s.fbx' % name, 'sha256': hashlib.sha256(data).hexdigest(), 'source': {'path': rel(sp['path']), 'sha256': sp['sha256']}, 'installedAsset': SRCF[row]['installedAsset'],
                          'trianglesBefore': nf0, 'trianglesAfter': int(len(RAW)), 'added': int(len(RAWn)), 'members': [{'name': m['name'], 'slot': ['MineShell', 'MineFrame'][m['slot']], 'halfExtentsCm': m['hh'].round(1).tolist()} for m in parts],
                          'envelopeCm': [LO.round(1).tolist(), HI.round(1).tolist()], 'outsideEnvelopeMaxCm': round(viol, 4), 'openEdgesNew': open_e, 'sourcePolygonsKeptExactly': keep}
    RENDER[row] = {'tris': TRn + piv, 'uv': UVn, 'slot': np.array(['W11:MI_W04_GreyStructure', 'W11:MI_W04_GreyDark'])[SLn]}
    assert viol < 1e-6 and open_e == 0 and keep, (row, viol, open_e, keep)
add = sum(p['added'] for p in REP['pieces'].values()); REP['totals'] = {'addedTriangles': add, 'limit': BK['limits']['extraTrianglesTotalMax'], 'newTextures': 0, 'privateMaterialInstances': 0}
assert add <= BK['limits']['extraTrianglesTotalMax'], add
# ---------------------------------------------------------------- coplanar overlap: new faces vs every installed face of the scene and vs each other (> 1 mm2 fails)
ALL = [(Z['a_tris'][i], 'a:' + str(Z['a_inst'][i])) for i in range(len(Z['a_tris']))] + [(Z['b_tris'][i], 'b:' + str(Z['b_inst'][i])) for i in range(len(Z['b_tris']))]
OT = np.array([t for t, _ in ALL], float); OI = [k for _, k in ALL]
NEWT = np.concatenate([RENDER[r]['tris'] for r in RENDER]); NEWI = sum([[r] * len(RENDER[r]['tris']) for r in RENDER], [])
def nrm_(T): n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(n, axis=1); return n / np.maximum(a, 1e-12)[:, None]
def clip(P, Q):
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
CMP = np.concatenate([OT, NEWT]); CMI = OI + ['new:' + r for r in NEWI]; cn = nrm_(CMP); lo_c, hi_c = CMP.min(1), CMP.max(1); nn = nrm_(NEWT); hits = []; pairs = 0
for i, t in enumerate(NEWT):
    lo, hi = t.min(0) - 0.5, t.max(0) + 0.5; self_i = len(OT) + i
    cand = np.where(np.all(lo_c <= hi, 1) & np.all(hi_c >= lo, 1) & (np.abs(cn @ nn[i]) > 0.99996) & (np.abs((CMP[:, 0] - t[0]) @ nn[i]) < 0.5))[0]
    n = nn[i]; u = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0]); u /= np.linalg.norm(u); v = np.cross(n, u); P = ccw([np.array([p @ u, p @ v]) for p in t])
    for j in cand:
        if j == self_i or (j >= len(OT) and j - len(OT) < i): continue
        pairs += 1; Q = ccw([np.array([p @ u, p @ v]) for p in CMP[j]]); a = 0.5 * abs(area2(clip(P, Q))) if len(clip(P, Q)) >= 3 else 0.0
        same_part = j >= len(OT) and NEWI[j - len(OT)] == NEWI[i]
        if a > 0.01 and not (same_part and a > 0 and False): hits.append({'new': NEWI[i], 'other': CMI[j], 'cm2': round(float(a), 3), 'atCm': t.mean(0).round(1).tolist(), 'normal': nn[i].round(3).tolist()})
JOINT_OK = {'belt_mine/001': {'a:belt_mine/001', 'b:belt_mine/001', 'a:belt_mine/002', 'b:belt_mine/002', 'b:belt_mine/009'}, 'belt_mine/002': {'a:belt_mine/002', 'b:belt_mine/002', 'b:belt_mine/009'}}   # own piece; hood / collar into the crusher wall; bedding in deck 009
joints, stray = [], []
for row, (name, parts, piv) in PARTS.items():
    for m in parts:
        cs = m['c'] + (m['A'] @ (np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) * m['hh']).T).T + piv; lo, hi = cs.min(0), cs.max(0)
        touch = sorted({OI[j] for j in np.where(np.all(OT.min(1) <= hi, 1) & np.all(OT.max(1) >= lo, 1))[0]})
        joints.append({'piece': row, 'member': m['name'], 'boxTouches': touch}); stray += [(row, m['name'], k) for k in touch if k not in JOINT_OK[row]]
REP['joints'] = {'rule': 'rows whose triangles enter each new member box; intended = own piece, the crusher house for the conveyor hood / collar, deck 009 for bedded ties / pads', 'members': joints, 'unexpected': stray}
assert not stray, stray
REP['coplanar'] = {'rule': 'new triangle vs every installed scene face and every other new triangle: |n1.n2| > 0.99996, offset < 0.5 cm, overlap > 1 mm2', 'pairsTested': pairs, 'overlapsOver1mm2': len(hits), 'hits': hits[:30]}
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
np.savez_compressed(os.path.join(OUT, 'candidate-render.npz'), **{('%s_%s' % (r.replace('/', '_'), k)): v for r in RENDER for k, v in RENDER[r].items()})
print('J5_BUILD', {r: (p['trianglesBefore'], p['added']) for r, p in REP['pieces'].items()}, 'total added', add, 'coplanar', len(hits), hits[:5])
