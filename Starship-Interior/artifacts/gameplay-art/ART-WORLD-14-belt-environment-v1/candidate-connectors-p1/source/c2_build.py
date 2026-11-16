# ART-WORLD-14 candidate-connectors-p1 (Claude, MAIN572 main): the minimum connection pieces from the measured MAIN571 plan (candidate-connections-p0 /
# connections.json, by SHA). Four meshes, eight instances, one slot (MI_W04_GreyDark -> the installed /Game/World428/Finish563/MI_W11_MineFrame on the T_W11
# page), no texture, light, text or mechanism:
#   SM_W14_GirderS1   x2  S1a / S1b: a plain Warren truss, centre line x = -80 / +80 m, z = -7 m; chords 35 cm (chamfered), webs / ties 20-26 cm, so no web
#                         face is coplanar with a chord face; 300 cm deep (top -550, bottom -850), 210 cm wide over the chords; it spans y -60..60 m between
#                         the decks and runs 3 m on under each deck so it can be HUNG from the deck underside (it never touches a deck itself)
#   SM_W14_HangerS1   x4  one hanger frame per girder end at y = +-61.5 m (1.5 m inside the deck): a 10 cm plate seated 5 cm into the deck underside, two legs
#                         seated 5 cm into the top chords, one cross tie
#   SM_W14_BearingN1  x1  DeckNorth north face (west of the cut face) -> RockMain: deck plate seated 5 cm, 40 cm strut, rock pad seated 5 cm along the
#   SM_W14_BearingN2  x1  DeckNorth north face at the west corner -> RockB          rock triangle's normal, every pad corner checked inside the rock
# Geometry is built in piece-local UE cm and written into a copy of the frozen single-slot WORLD-04 CutFace FBX (raw = (UE.y, UE.x, UE.z), Lcl Rotation
# 0/0/180 as every installed W04 piece): only the geometry / layer arrays and the Model / Geometry names change. UV0 maps long faces onto the W11 page's D
# strip (16 m period along the member), chamfers onto M, caps onto the dark swatch (MAIN563 m1_layout.json conventions); whole-number u removed per triangle.
# Checks (any failure aborts): budgets, girder envelope, exact full-mesh triangle distances to every installed row (only the listed joint pairs may touch,
# each seated <= 10 cm), every pad / plate contact corner inside its partner, no triangle inside or crossing the original keep-clear boxes, no coplanar
# overlap > 1 mm2 between any two new / joined faces, closed solids. Usage: python c2_build.py <m1 dir> <out dir>
import sys, os, json, hashlib, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
M1, OUT = sys.argv[1], sys.argv[2]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-belt-connections-main572.json'); CT = jl(CONP)
for k, v in list(CT['sources'].items()) + list(CT['engineeringSources'].items()): assert sha(v['path']) == v['sha256'], k
assert sha(CT['frozenConnections']['path']) == CT['frozenConnections']['sha256'] and sha(CT['material']['source']['path']) == CT['material']['source']['sha256']
PLAN = jl(CT['sources']['connections.json']['path']); PROP = {p['id']: p for p in PLAN['proposals']}; S1 = CT['scope']['S1']
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-backup-p0')); import b4_gaps as G                    # frozen MAIN571 exact-distance helpers
SCN, ROWS, GEO = G.load(M1); PROT = G.PROT
W11L = jl(os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1', 'source-main-p0', 'm1_layout.json')); PAGE = W11L['page']; ST = W11L['strips']
TEMPLATE = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0', 'fbx', 'SM_W04_Mine_CutFace.fbx')
# ------------------------------------------------------------------ members (piece-local UE cm)
def frame(axis, side):
    a = axis / np.linalg.norm(axis); s = side - (side @ a) * a; s /= np.linalg.norm(s); u = np.cross(a, s); return a, s, u
def member(p, q, side, w, h, ch=0.0):
    """prism from p to q, section w (along side) x h (along axis x side), optional corner chamfer ch -> list of (poly (n,3), normal, tag)"""
    p, q = np.asarray(p, float), np.asarray(q, float); a, s, u = frame(q - p, np.asarray(side, float)); hw, hh = w / 2, h / 2
    sec = [(hw, -hh + ch), (hw, hh - ch), (hw - ch, hh), (-hw + ch, hh), (-hw, hh - ch), (-hw, -hh + ch), (-hw + ch, -hh), (hw - ch, -hh)] if ch > 0 else [(hw, -hh), (hw, hh), (-hw, hh), (-hw, -hh)]
    P = lambda c, base: base + c[0] * s + c[1] * u; F = []
    for k in range(len(sec)):
        c0, c1 = sec[k], sec[(k + 1) % len(sec)]; n2 = np.array([c1[1] - c0[1], -(c1[0] - c0[0])]); n2 /= np.linalg.norm(n2); n = n2[0] * s + n2[1] * u
        F.append((np.array([P(c0, p), P(c1, p), P(c1, q), P(c0, q)]), n, 'chamfer' if (ch > 0 and k % 2 == 1) else 'long'))
    F.append((np.array([P(c, p) for c in sec[::-1]]), -a, 'cap')); F.append((np.array([P(c, q) for c in sec]), a, 'cap'))
    return {'faces': F, 'axis': a, 'p': p, 'q': q}
def box(c, half, tag_up=2):
    c = np.asarray(c, float); hx, hy, hz = half; return member(c - np.array([0, 0, hz]), c + np.array([0, 0, hz]), [1, 0, 0], 2 * hx, 2 * hy)
def boxx(lo, hi): lo, hi = np.asarray(lo, float), np.asarray(hi, float); c = (lo + hi) / 2; return box(c, (hi - lo) / 2)
# ---- S1 girder (local origin = girder centre line at y = 0, z = -700)
GZ = S1['centerZcm']; TOPZ = S1['maxTopZcm']; DEPTH = S1['maxDepthCm']; CHORD, CHC = 35.0, 4.0; HALFW = (S1['maxWidthCm'] - CHORD) / 2                 # chords at x +-82.5 -> 200 cm overall
Y0, Y1 = S1['yEndpointsCm'][0] - 300.0, S1['yEndpointsCm'][1] + 300.0; PANEL = 420.0                                  # 30 equal panels
zt = TOPZ - CHORD / 2 - GZ; zb = TOPZ - DEPTH + CHORD / 2 - GZ                                              # chord centre lines (local)
girder = []
for x in (-HALFW, HALFW):
    girder.append(member([x, Y0, zt], [x, Y1, zt], [1, 0, 0], CHORD, CHORD, CHC)); girder.append(member([x, Y0, zb], [x, Y1, zb], [1, 0, 0], CHORD, CHORD, CHC))
ys = np.arange(Y0, Y1 + 1e-6, PANEL)
for x in (-HALFW, HALFW):
    for i in range(len(ys) - 1):
        a, b = (zt, zb) if i % 2 == 0 else (zb, zt); wd = 20.0 if i % 2 == 0 else 18.0; girder.append(member([x, ys[i], a], [x, ys[i + 1], b], [1, 0, 0], wd, wd))     # alternate widths: no shared side planes at the nodes
for y in ys[::2]:
    girder.append(member([-HALFW, y, zt - 2.0], [HALFW, y, zt - 2.0], [0, 1, 0], 26.0, 26.0)); girder.append(member([-HALFW, y, zb + 2.0], [HALFW, y, zb + 2.0], [0, 1, 0], 26.0, 26.0))
# ---- hanger frame (local origin = deck underside point above the girder centre line)
DECKB = -420.0; HY = 6150.0; SEAT = 5.0                                                                    # plate z -425..-415 (5 cm into the deck)
hanger = [boxx([-120, -30, -10.0 + SEAT - 0.0], [120, 30, SEAT])]
for x in (-HALFW, HALFW): hanger.append(member([x, 0, -2.0], [x, 0, (TOPZ - SEAT) - DECKB], [1, 0, 0], 24.0, 24.0))                       # leg top inside the plate, bottom 5 cm into the chord
hanger.append(member([-HALFW, 0, -70.0], [HALFW, 0, -70.0], [0, 1, 0], 18.0, 16.0))
# ---- N1 / N2 bearings (local origin = deck plate centre on DeckNorth's north face)
DN = GEO['belt_mine/009']; dlo, dhi = DN.reshape(-1, 3).min(0), DN.reshape(-1, 3).max(0); FACEY = dhi[1]; MIDZ = (dlo[2] + dhi[2]) / 2
def bearing(xc, rock_id):
    start = np.array([xc, FACEY, MIDZ]); T = GEO[rock_id]; q = G.pt_tri(np.repeat(start[None], len(T), 0), T); d = np.linalg.norm(q - start, axis=1); k = int(np.argmin(d)); hit = q[k]; tri = T[k]
    n = np.cross(tri[1] - tri[0], tri[2] - tri[0]); n /= np.linalg.norm(n); n = n if n @ (start - hit) > 0 else -n                       # rock outward normal (towards the deck)
    padc = hit + n * (15.0 / 2 - SEAT)                                                                                                    # pad 15 cm thick, contact face 5 cm inside the rock
    parts = [boxx(start + np.array([-50, -SEAT, -50]) - start, start + np.array([50, 10 - SEAT, 50]) - start)]                        # deck plate: y face-5 .. face+5
    ref = np.array([0, 0, 1.0]) if abs(n[2]) < 0.9 else np.array([1.0, 0, 0]); parts.append(member(padc - start - n * 7.5, padc - start + n * 7.5, ref, 120.0, 120.0))
    node = np.array([0, 10 - SEAT + 50.0, 0]); parts.append(member(np.array([0, 10 - SEAT - 2.0, 0]), node, [0, 0, 1], 40.0, 40.0, 4.0))              # straight stub out of the face
    parts.append(boxx(node - 30.0, node + 30.0))                                                                                         # 60 cm node: the angled strut starts inside it
    parts.append(member(node, padc - start + n * 5.0, [0, 0, 1], 36.0, 36.0, 4.0))
    return parts, {'deckPlateCentre': start.round(2).tolist(), 'rockPoint': hit.round(2).tolist(), 'rockTriangle': {'row': rock_id, 'index': k, 'verticesUeCm': np.round(tri, 2).tolist(), 'outwardNormal': n.round(6).tolist()}, 'gapCm': round(float(d[k]), 2), 'padCentre': padc.round(2).tolist()}
n1_parts, n1_info = bearing(0.5 * (PROP['N1']['stretchXcm'][0] + PROP['N1']['stretchXcm'][1]), 'belt_mine/007')          # middle of the measured stretch west of the cut face
n2_parts, n2_info = bearing(PROP['N2']['endpoints']['deck'][0] + 60.0, 'belt_mine/006')                                         # 60 cm in from the west corner
MESHES = {'SM_W14_GirderS1': {'members': girder, 'instances': [('belt_mine/c572_s1a', [x, 0.0, GZ]) for x in [S1['xCm'][0]]] + [('belt_mine/c572_s1b', [S1['xCm'][1], 0.0, GZ])]},
          'SM_W14_HangerS1': {'members': hanger, 'instances': [('belt_mine/c572_h%d' % i, [x, y, DECKB]) for i, (x, y) in enumerate([(xx, yy) for xx in S1['xCm'] for yy in (-HY, HY)])]},
          'SM_W14_BearingN1': {'members': n1_parts, 'instances': [('belt_mine/c572_n1', n1_info['deckPlateCentre'])], 'info': n1_info},
          'SM_W14_BearingN2': {'members': n2_parts, 'instances': [('belt_mine/c572_n2', n2_info['deckPlateCentre'])], 'info': n2_info}}
# ------------------------------------------------------------------ triangulation, UV, normals
def px(x, row): return (x / PAGE, 1.0 - row / PAGE)
def face_uv(poly, n, tag, axis, p0):
    if tag == 'cap':
        c0 = W11L['swatches']['dark'] + W11L['swatchWidth'] / 2; r0 = (W11L['swatchRow'][0] + W11L['swatchRow'][1]) / 2; d = poly - poly.mean(0); e1 = d[1] - d[0]; e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
        return np.array([px(c0 + 0.05 * (q @ e1), r0 + 0.05 * (q @ e2)) for q in d])
    S = ST['M' if tag == 'chamfer' else 'D']; r0, r1 = S['rows']; across = np.cross(n, axis); t = (poly - p0) @ across; t0, t1 = t.min(), t.max(); f = (t - t0) / max(t1 - t0, 1e-6)
    return np.array([((q - p0) @ axis / S['periodCm'], 1.0 - (r0 + 0.5 + ff * (r1 - r0 - 1)) / PAGE) for q, ff in zip(poly, f)])
def mesh_arrays(members):
    TR, NC, UV, OW = [], [], [], []
    for mi, m in enumerate(members):
        for poly, n, tag in m['faces']:
            U = face_uv(poly, n, tag, m['axis'], m['p'])
            for j in range(1, len(poly) - 1):
                t = poly[[0, j, j + 1]]; uu = U[[0, j, j + 1]]
                if np.cross(t[1] - t[0], t[2] - t[0]) @ n < 0: t = t[[0, 2, 1]]; uu = uu[[0, 2, 1]]
                TR.append(t); NC.append([n, n, n]); UV.append(uu); OW.append(mi)
    TR, NC, UV, OW = np.array(TR), np.array(NC), np.array(UV), np.array(OW); UV[:, :, 0] -= np.floor(UV[:, :, 0].min(1))[:, None]; return TR, NC, UV, OW
def closed(TR, OW):
    bad = 0
    for b in set(OW.tolist()):
        E = {}
        for t in TR[OW == b]:
            for i in range(3): kk = tuple(sorted((tuple(t[i].round(4)), tuple(t[(i + 1) % 3].round(4))))); E[kk] = E.get(kk, 0) + 1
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
geom = lambda doc: [x for x in [nd for nd in doc['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
def write_fbx(name, TR, NC, UV):
    doc = K.read(TEMPLATE); assert sha(TEMPLATE) == '0b35b3dd902014ff73d947bf9ae25c22284a012a31e9a4a327ebc4fc1a3ed108'; new = {'version': doc['version'], 'top': [K.clone(nd) for nd in doc['top']], 'footId': doc['footId']}
    for path, nd in K.walk(new['top']):
        for i, pr in enumerate(nd.props):
            if chr(pr[0]) == 'S' and b'SM_W04_Mine_CutFace' in K.value(pr): nd.props[i] = K.string(K.value(pr).replace(b'SM_W04_Mine_CutFace.001', name.encode() + b'.001').replace(b'SM_W04_Mine_CutFace', name.encode()))
    RAW = TR[:, :, [1, 0, 2]].copy(); NRAW = NC[:, :, [1, 0, 2]].copy(); U = UV.copy()
    for f in range(len(RAW)):                                                                                   # the swizzle mirrors: re-wind so raw winding agrees with the raw normal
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
    data = K.write_bytes(new); dst = os.path.join(OUT, 'fbx', name + '.fbx'); open(dst, 'wb').write(data); back = K.read(dst)
    names = sorted({K.value(pr) for _, nd in K.walk(back['top']) for pr in nd.props if chr(pr[0]) == 'S' and (b'SM_W' in K.value(pr) or b'MI_W' in K.value(pr))})
    return hashlib.sha256(data).hexdigest(), Vt, U0, [n.decode('utf-8', 'replace') for n in names]
# ------------------------------------------------------------------ build, place, check
REP = {'schema': 'c2-build/1', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'plan': {'path': rel(CT['sources']['connections.json']['path']), 'sha256': CT['sources']['connections.json']['sha256']},
       'template': {'path': rel(TEMPLATE), 'sha256': sha(TEMPLATE), 'why': 'frozen single-slot WORLD-04 piece (MI_W04_GreyDark, Lcl Rotation 0/0/180): same raw convention as every installed W04 row'}, 'meshes': {}, 'instances': []}
PLACED = {}; RENDER = {'tris': [], 'uv': [], 'nrm': [], 'inst': []}
for name, M in MESHES.items():
    TR, NC, UV, OW = mesh_arrays(M['members']); ob = closed(TR, OW); assert ob == 0, (name, ob)
    h, Vt, U0, names = write_fbx(name, TR, NC, UV); lo, hi = TR.reshape(-1, 3).min(0), TR.reshape(-1, 3).max(0)
    wit = []
    for ax, lab in ((0, '+x'), (1, '+y'), (2, '+z')):
        L = TR.reshape(-1, 3); i = int(np.lexsort((L[:, (ax + 2) % 3], L[:, (ax + 1) % 3], -L[:, ax]))[0]); wit.append({'extremeOfPieceLocalUe': lab, 'rawFbxCm': L[i][[1, 0, 2]].round(3).tolist(), 'pieceLocalUeCm': L[i].round(3).tolist(),
                                                                                                                                  'siteUeCmOfFirstInstance': (L[i] + np.array(M['instances'][0][1])).round(3).tolist()})
    REP['meshes'][name] = {'fbx': 'fbx/%s.fbx' % name, 'sha256': h, 'triangles': len(TR), 'members': len(M['members']), 'instances': len(M['instances']), 'slot': 'MI_W04_GreyDark', 'fbxNames': names,
                           'boundsLocalCm': [lo.round(2).tolist(), hi.round(2).tolist()], 'uv0Range': [U0.min(0).round(4).tolist(), U0.max(0).round(4).tolist()], 'openEdges': ob, 'axisWitnesses': wit} | ({'attach': M['info']} if 'info' in M else {})
    for iid, loc in M['instances']:
        W = TR + np.array(loc); PLACED[iid] = (name, W, OW); REP['instances'].append({'id': iid, 'mesh': name, 'locationUeCm': np.round(loc, 3).tolist(), 'xAxisUe': [1, 0, 0], 'yAxisUe': [0, 1, 0], 'zAxisUe': [0, 0, 1], 'scale': 1.0,
                                                                              'boundsUeCm': [W.reshape(-1, 3).min(0).round(2).tolist(), W.reshape(-1, 3).max(0).round(2).tolist()]})
        RENDER['tris'].append(W); RENDER['uv'].append(UV); RENDER['nrm'].append(NC); RENDER['inst'] += [iid] * len(W)
tot = sum(v['triangles'] * v['instances'] for v in REP['meshes'].values()); REP['budget'] = {'meshes': len(MESHES), 'instances': len(REP['instances']), 'instanceTriangles': tot, 'limits': {k: CT['scope'][k] for k in ('newMeshesMax', 'newInstancesMax', 'newTrianglesMax')}}
assert len(MESHES) <= CT['scope']['newMeshesMax'] and len(REP['instances']) <= CT['scope']['newInstancesMax'] and tot <= CT['scope']['newTrianglesMax'], REP['budget']
gl = REP['meshes']['SM_W14_GirderS1']['boundsLocalCm']; env = {'depthCm': gl[1][2] - gl[0][2], 'widthCm': gl[1][0] - gl[0][0], 'topZcm': gl[1][2] + GZ, 'yCm': [gl[0][1], gl[1][1]]}
assert env['depthCm'] <= S1['maxDepthCm'] + 1e-6 and env['widthCm'] <= S1['maxWidthCm'] + 1e-6 and env['topZcm'] <= S1['maxTopZcm'] + 1e-6, env; REP['girderEnvelope'] = env
# ---- joints (intended contacts) and every other pair
JOINTS = {('belt_mine/c572_h%d' % i, 'belt_mine/008' if y < 0 else 'belt_mine/009') for i, (x, y) in enumerate([(xx, yy) for xx in S1['xCm'] for yy in (-HY, HY)])}
JOINTS |= {('belt_mine/c572_h%d' % i, 'belt_mine/c572_s1a' if x < 0 else 'belt_mine/c572_s1b') for i, (x, y) in enumerate([(xx, yy) for xx in S1['xCm'] for yy in (-HY, HY)])}
JOINTS |= {('belt_mine/c572_n1', 'belt_mine/009'), ('belt_mine/c572_n1', 'belt_mine/007'), ('belt_mine/c572_n2', 'belt_mine/009'), ('belt_mine/c572_n2', 'belt_mine/006')}
ALL = dict(GEO); ALL.update({k: v[1] for k, v in PLACED.items()})
def aabb(T): return T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
def depth_into(points, T):
    """penetration depth of points into a closed mesh T along the nearest surface (0 when outside): parity of a +z ray + nearest distance"""
    out = []
    for p in points:
        hit = 0; e = p + np.array([0.01, 0.013, 1e7])
        h, _ = G.seg_hits_tri(p, e, T); hit = int(h.sum()); q = G.pt_tri(np.repeat(p[None], len(T), 0), T); d = float(np.linalg.norm(q - p, axis=1).min()); out.append(d if hit % 2 == 1 else -d)
    return np.array(out)
pairs = []
for iid, (name, W, OW) in PLACED.items():
    lo, hi = aabb(W)
    for oid, T in ALL.items():
        if oid == iid or (oid, iid) in {(a, b) for a, b in [(p['a'], p['b']) for p in pairs]}: continue
        lo2, hi2 = aabb(T)
        if np.any(lo2 - hi > 2000) or np.any(lo - hi2 > 2000): continue
        d, ia, ib, pa, pb = G.mesh_dist(W, T); joint = (iid, oid) in JOINTS or (oid, iid) in JOINTS
        rec = {'a': iid, 'b': oid, 'joint': joint, 'minDistCm': round(d, 3), 'pointA': np.round(pa, 2).tolist(), 'pointB': np.round(pb, 2).tolist(), 'triangleA': ia, 'triangleB': ib}
        if joint:                                                                                               # deepest vertex of either side inside the other
            sv = []
            for X, Y in ((W, T), (T, W)):
                ylo, yhi = aabb(Y); V = np.unique(X.reshape(-1, 3).round(4), axis=0); V = V[np.all((V >= ylo - 1) & (V <= yhi + 1), axis=1)]
                if len(V): sv.append(float(depth_into(V, Y).max()))
            rec['seatingCm'] = round(max(sv), 2) if sv else 0.0
        pairs.append(rec)
bad = [p for p in pairs if (not p['joint'] and p['minDistCm'] <= 0.0) or (p['joint'] and (p['minDistCm'] > 0.0 or p['seatingCm'] > 10.0 + 1e-6 or p['seatingCm'] <= 0.0))]
missing = [j for j in JOINTS if not any({p['a'], p['b']} == set(j) for p in pairs)]
assert not bad and not missing, (bad, missing)
# ---- keep-clear boxes: no vertex inside, no triangle crossing a box face
def box_tris(a, b):
    V = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]); Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([[V[q[0]], V[q[i]], V[q[i + 1]]] for q in Q for i in (1, 2)])
boxes = {}
for k, bb in PROT['originalKeepClearCm'].items():
    a, b = np.array(bb['min'], float), np.array(bb['max'], float); BT = box_tris(a, b); res = {}
    for iid, (name, W, OW) in PLACED.items():
        V = W.reshape(-1, 3); ins = int(np.all((V >= a) & (V <= b), axis=1).sum()); d = G.mesh_dist(W, BT)[0]; res[iid] = {'verticesInside': ins, 'minDistToBoxSurfaceCm': round(d, 2)}
        assert ins == 0 and d > 0, (k, iid, ins, d)
    boxes[k] = res
# ---- coplanar overlap between faces of different members / different objects (new + joined installed rows)
def clip(subject, clipper):
    out = subject
    for i in range(len(clipper)):
        A, B = clipper[i - 1], clipper[i]; inp = out; out = []
        if not inp: break
        side = lambda P: (B[0] - A[0]) * (P[1] - A[1]) - (B[1] - A[1]) * (P[0] - A[0])
        for j in range(len(inp)):
            P, Q = inp[j - 1], inp[j]; sp, sq = side(P), side(Q)
            if sq >= 0:
                if sp < 0: t = sp / (sp - sq); out.append((P[0] + t * (Q[0] - P[0]), P[1] + t * (Q[1] - P[1])))
                out.append(Q)
            elif sp >= 0: t = sp / (sp - sq); out.append((P[0] + t * (Q[0] - P[0]), P[1] + t * (Q[1] - P[1])))
    return out
def area2(poly): return 0.5 * abs(sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))) if len(poly) >= 3 else 0.0
cop = []; FACES = []
for iid, (name, W, OW) in PLACED.items():
    for t, o in zip(W, OW): FACES.append((iid + '#%d' % o, t))
for a, b in JOINTS:
    for oid in (a, b):
        if oid in GEO:
            for t in GEO[oid]: FACES.append((oid, t))
buckets = {}
for tag, t in FACES:
    n = np.cross(t[1] - t[0], t[2] - t[0]); L = np.linalg.norm(n)
    if L < 1e-9: continue
    n = n / L; n = n if (n[np.argmax(np.abs(n))] > 0) else -n; key = tuple(np.round(n, 4)) + (round(float(n @ t[0]), 1),); buckets.setdefault(key, []).append((tag, t, n))
for key, lst in buckets.items():
    if len(lst) < 2: continue
    for i in range(len(lst)):
        for j in range(i + 1, len(lst)):
            (ta, A, n), (tb, B, _) = lst[i], lst[j]
            if ta == tb or abs(n @ (B[0] - A[0])) > 0.01: continue
            e1 = A[1] - A[0]; e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1); p2 = lambda T: [((q - A[0]) @ e1, (q - A[0]) @ e2) for q in T]
            pa, pb = p2(A), p2(B)
            if area2(pa) and (pa[1][0] - pa[0][0]) * (pa[2][1] - pa[0][1]) - (pa[1][1] - pa[0][1]) * (pa[2][0] - pa[0][0]) < 0: pa = pa[::-1]
            if (pb[1][0] - pb[0][0]) * (pb[2][1] - pb[0][1]) - (pb[1][1] - pb[0][1]) * (pb[2][0] - pb[0][0]) < 0: pb = pb[::-1]
            ov = area2(clip(pa, pb))
            if ov > 0.01: cop.append({'a': ta, 'b': tb, 'overlapCm2': round(ov, 4)})
assert not cop, cop[:10]
REP.update({'joints': sorted([p for p in pairs if p['joint']], key=lambda p: (p['a'], p['b'])), 'clearances': sorted([p for p in pairs if not p['joint']], key=lambda p: p['minDistCm'])[:40], 'pairsChecked': len(pairs), 'keepClearBoxes': boxes,
            'coplanarOverlapsOver1mm2': 0, 'coplanarBucketsChecked': len(buckets)})
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
np.savez_compressed(os.path.join(OUT, 'candidate-render.npz'), tris=np.concatenate(RENDER['tris']), uv=np.concatenate(RENDER['uv']), nrm=np.concatenate(RENDER['nrm']), inst=np.array(RENDER['inst']))
for k, v in REP['meshes'].items(): print(k, v['triangles'], 'x', v['instances'], v['sha256'][:12], v['boundsLocalCm'])
print('BUDGET', REP['budget']); print('ENVELOPE', env)
for p in REP['joints']: print('JOINT', p['a'], p['b'], 'dist', p['minDistCm'], 'seat', p['seatingCm'])
for p in REP['clearances'][:8]: print('CLEAR', p['a'], p['b'], p['minDistCm'])
