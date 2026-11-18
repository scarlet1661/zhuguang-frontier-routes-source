# ART-WORLD-11 candidate-crew-module-p0 (Claude, MAIN616): a private visual mesh for the crew module of the belt mine (row belt_mine/reuse00).
# Baseline = LOD0 of the shared service module (1372 triangles), the level the engineering capture mounted-720/berth-wide.png shows: the round
# tank wall and its two bands are already seen there and are KEPT. Every triangle is copied corner by corner except the flat front of the
# port tank (end cap, bevel, the first metre of wall, the front face of the first band: 168 triangles). Added:
#   head         a shallow dished end in SignalRed (half ellipse 1.6 m deep, base radius 6.75 m) from the first band to the old end plane x = 88
#   ring face    the front face of the first band (StructureDark) drawn in to the head, so the head sits in the band with a 0.5 m lip
#   saddle       a StructureDark cradle under the rear of the tank, from just behind the second band to the body: front face cut to the
#                tank wall, two cheeks on the wall's -15 / -165 degree vertex lines, a level top across the old 2 m gap, a bottom
#   mount pad    a HullPanel plate on the end wall of the body that the saddle lands on
# The head stays inside the tank envelope of LOD0 (radius 7.25 m, x >= 88). Saddle and pad lie under the tank, inside the bounding box of
# the module. 24 segments as LOD0; the four slots and their order are kept; no new texture, no emissive. UV0 of the new faces = box
# projection at 4 m per unit in the source frame (the rule of the source mesh). Plain Python + numpy; the FBX is written into the LOD0
# file of the contract as template (k6_fbxio), node renamed.
# Usage: python m1_build.py <out dir>
import os, sys, json, math
import numpy as np
sys.dont_write_bytecode = True
from m1_common import *
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True); os.makedirs(os.path.join(OUT, 'obj'), exist_ok=True); NAME = 'SM_W11_Mine_CrewModule'
PAR = {'segments': 24, 'envelopeRadiusM': 7.25, 'headApexX': 88.0, 'head': {'baseX': 89.6, 'baseRadiusM': 6.75, 'rings': 4}, 'firstBand': {'frontX': 89.6, 'radiusM': 7.25},
       'saddle': {'frontX': 94.45, 'cheekAngleDeg': 15.0, 'wallRadiusM': 7.0, 'bottomZ': 31.75, 'topFromX': 95.4}, 'mountPad': {'x': [97.7, 98.0], 'halfWidthM': 7.0, 'z': [31.0, 38.4]}}
B = source(0); SEG = PAR['segments']; ANG = np.radians(np.arange(SEG) * 360.0 / SEG); assert B.model == 'SM_W02_Relay_ServiceModule_LOD0'
rad = lambda a: np.array([0.0, math.cos(a), math.sin(a)]); pt = lambda x, r, a: np.array([x, AXIS_Y, AXIS_Z]) + r * rad(a)
# ---------------------------------------------------------------- which source triangles go: the flat front of the port tank up to the first band
FB = PAR['firstBand']; xmax = B.P[..., 0].max(1); REMOVE = [i for i, g_ in enumerate(B.group) if g_ == 'tank_port' and xmax[i] <= FB['frontX'] + 1e-6]; kinds = {}
for i in REMOVE: r = np.hypot(B.P[i][:, 1] - AXIS_Y, B.P[i][:, 2] - AXIS_Z); k = 'front face of the first band' if B.MAT[i] == DARK else ('end cap' if r.max() < 5.6 else 'bevel' if r.min() < 6.9 else 'first metre of wall'); kinds[k] = kinds.get(k, 0) + 1
assert kinds == {'end cap': 24, 'bevel': 48, 'first metre of wall': 48, 'front face of the first band': 48}, kinds; RSET = set(REMOVE)
NEW = {'head': [], 'saddle': []}                                # place -> [(P (3, 3) S metres, N (3, 3), slot, element, part)]
def tri(place, p, n, slot, element, part):
    p = np.array(p, float); n = np.array(n, float); n = n / np.linalg.norm(n, axis=1)[:, None]; c = np.cross(p[1] - p[0], p[2] - p[0]); assert np.linalg.norm(c) > 1e-6, (element, part)
    if c @ n.sum(0) < 0: p = p[[0, 2, 1]]; n = n[[0, 2, 1]]
    NEW[place].append((p, n, slot, element, part))
def quad(place, q, n, slot, element, part): tri(place, [q[0], q[1], q[2]], [n] * 3, slot, element, part); tri(place, [q[0], q[2], q[3]], [n] * 3, slot, element, part)
def band(x1, r1, n1, x2, r2, n2, slot, element, part):
    """surface of revolution between two rings; n1, n2 = (axial, radial) components of the shading normal on each ring (smooth round the axis)"""
    nm = lambda n, a: np.array([n[0], 0.0, 0.0]) + n[1] * rad(a)
    for j in range(SEG):
        a, b = ANG[j], ANG[(j + 1) % SEG]; q = [pt(x1, r1, a), pt(x1, r1, b), pt(x2, r2, b), pt(x2, r2, a)]; m = [nm(n1, a), nm(n1, b), nm(n2, b), nm(n2, a)]
        if r1 > 1e-9: tri('head', [q[0], q[1], q[2]], [m[0], m[1], m[2]], slot, element, part)
        tri('head', [q[0], q[2], q[3]], [m[0], m[2], m[3]], slot, element, part)
H = PAR['head']; dep = H['baseX'] - PAR['headApexX']; hb = H['baseRadiusM']; ts = [math.radians(90.0 * i / H['rings']) for i in range(H['rings'] + 1)]; hp = lambda t: (H['baseX'] - dep * math.cos(t), hb * math.sin(t)); hn = lambda t: (-math.cos(t) / dep, math.sin(t) / hb)
for i in range(H['rings']): band(*hp(ts[i]), hn(ts[i]), *hp(ts[i + 1]), hn(ts[i + 1]), RED, 'tank_port', 'head')
band(FB['frontX'], hb, (-1, 0), FB['frontX'], FB['radiusM'], (-1, 0), DARK, 'tank_port', 'ring_face')
SD = PAR['saddle']; ca = math.radians(SD['cheekAngleDeg']); rw = SD['wallRadiusM']; dy = rw * math.cos(ca); zt = AXIS_Z - rw * math.sin(ca); zb = SD['bottomZ']; xf = SD['frontX']; MP = PAR['mountPad']; xp = MP['x'][0]; S3 = lambda x, y, z: np.array([x, AXIS_Y + y, z])
arc = [math.radians(-SD['cheekAngleDeg'] - 15.0 * k) for k in range(int(round((180.0 - 2 * SD['cheekAngleDeg']) / 15.0)) + 1)]; assert abs(math.degrees(arc[-1]) + 180.0 - SD['cheekAngleDeg']) < 1e-9          # the wall vertices from one cheek to the other
for a, b in zip(arc[:-1], arc[1:]): pa, pb = pt(xf, rw, a), pt(xf, rw, b); quad('saddle', [pa, pb, np.array([xf, pb[1], zb]), np.array([xf, pa[1], zb])], [-1.0, 0.0, 0.0], DARK, 'tank_port_saddle', 'saddle_front')
for sg in (1.0, -1.0): quad('saddle', [S3(xf, sg * dy, zb), S3(xp, sg * dy, zb), S3(xp, sg * dy, zt), S3(xf, sg * dy, zt)], [0.0, sg, 0.0], DARK, 'tank_port_saddle', 'saddle_cheek')
quad('saddle', [S3(xf, -dy, zb), S3(xp, -dy, zb), S3(xp, dy, zb), S3(xf, dy, zb)], [0.0, 0.0, -1.0], DARK, 'tank_port_saddle', 'saddle_bottom')
quad('saddle', [S3(SD['topFromX'], -dy, zt), S3(xp, -dy, zt), S3(xp, dy, zt), S3(SD['topFromX'], dy, zt)], [0.0, 0.0, 1.0], DARK, 'tank_port_saddle', 'saddle_top')
hw = MP['halfWidthM']; z0, z1 = MP['z']; x1 = MP['x'][1]; assert hw > dy and z0 < zb and z1 > zt
quad('saddle', [S3(xp, -hw, z0), S3(xp, hw, z0), S3(xp, hw, z1), S3(xp, -hw, z1)], [-1.0, 0.0, 0.0], HULL, 'body_mount_pad', 'mount_pad')
for sg in (1.0, -1.0): quad('saddle', [S3(xp, sg * hw, z0), S3(x1, sg * hw, z0), S3(x1, sg * hw, z1), S3(xp, sg * hw, z1)], [0.0, sg, 0.0], HULL, 'body_mount_pad', 'mount_pad')
quad('saddle', [S3(xp, -hw, z1), S3(x1, -hw, z1), S3(x1, hw, z1), S3(xp, hw, z1)], [0.0, 0.0, 1.0], HULL, 'body_mount_pad', 'mount_pad'); quad('saddle', [S3(xp, -hw, z0), S3(x1, -hw, z0), S3(x1, hw, z0), S3(xp, hw, z0)], [0.0, 0.0, -1.0], HULL, 'body_mount_pad', 'mount_pad')
# ---------------------------------------------------------------- weld to the source, UV0 (box projection, 4 m per unit, as the source), tangent frames
KV = np.unique(B.VR[B.TRI[[i for i in range(len(B.TRI)) if i not in RSET]]].reshape(-1, 3), axis=0); welded = 0
def to_raw(P):
    """raw cm; a new corner that lies on a kept source vertex takes that vertex's numbers, so shared edges have no crack"""
    global welded
    R = s2raw(P)
    for k in range(3):
        d = np.abs(KV - R[k]).max(1); j = int(np.argmin(d))
        if d[j] < 1e-3: R[k] = KV[j]; welded += 1
    return R
def box_uv(P): n = np.cross(P[1] - P[0], P[2] - P[0]); a, b = [(1, 2), (0, 2), (0, 1)][int(np.argmax(np.abs(n)))]; return P[:, [a, b]] / 4.0
def frame(RP, RN, RUV):
    e1 = RP[1] - RP[0]; e2 = RP[2] - RP[0]; d1 = RUV[1] - RUV[0]; d2 = RUV[2] - RUV[0]; det = d1[0] * d2[1] - d2[0] * d1[1]; assert abs(det) > 1e-12
    Tt = (e1 * d2[1] - e2 * d1[1]) / det; Bt = (e2 * d1[0] - e1 * d2[0]) / det; Tc = Tt[None] - (Tt[None] * RN).sum(-1, keepdims=True) * RN; tl = np.linalg.norm(Tc, axis=-1, keepdims=True); assert tl.min() > 1e-9; Tc = Tc / tl
    sg = np.sign((np.cross(RN, Tc) * Bt[None]).sum(-1)); sg[sg == 0] = 1; return Tc, np.cross(RN, Tc) * sg[:, None]
ROWS = []                                                       # per triangle: raw P, N, UV, TAN, BIN, slot, element, part, source ordinal or -1
def keep(i): ROWS.append((B.VR[B.TRI[i]], B.N[i], B.UV[i], B.TAN[i], B.BIN[i], int(B.MAT[i]), B.group[i], '', i))
def emit(place):
    for p, n, slot, element, part in NEW[place]: R = to_raw(p); uv = box_uv(p); T_, B_ = frame(R, n, uv); ROWS.append((R, n, uv, T_, B_, slot, element, part, -1))
last_pipe = max(i for i, g_ in enumerate(B.group) if g_ == 'tank_port_pipe'); assert B.group[last_pipe + 1] == 'tank_stbd'
for i in range(len(B.TRI)):
    if i == REMOVE[0]: emit('head')
    if i not in RSET: keep(i)
    if i == last_pipe: emit('saddle')
N = len(ROWS); RP = np.array([r[0] for r in ROWS]); RN = np.array([r[1] for r in ROWS]); RUV = np.array([r[2] for r in ROWS]); TAN = np.array([r[3] for r in ROWS]); BIN = np.array([r[4] for r in ROWS]); MAT = np.array([r[5] for r in ROWS], np.int32); SRCO = [r[8] for r in ROWS]
def exact(rows):
    """index table on the exact values, so every copied corner keeps its source numbers bit for bit"""
    tab = {}; out = []; ix = []
    for r_ in np.asarray(rows, float):
        key = r_.tobytes()
        if key not in tab: tab[key] = len(out); out.append(r_)
        ix.append(tab[key])
    return np.array(out, float), np.array(ix, np.int32)
VT, VI = exact(RP.reshape(-1, 3)); NTb, NIx = exact(RN.reshape(-1, 3)); UTb, UIx = exact(RUV.reshape(-1, 2)); PV = VI.reshape(-1, 3).copy()
assert np.array_equal(VT[PV], RP) and (np.einsum('ij,ij->i', np.cross(RP[:, 1] - RP[:, 0], RP[:, 2] - RP[:, 0]), RN.sum(1)) > 0).all()
def edges_of(tri_):
    seen = set(); out = []
    for f in range(len(tri_)):
        for j in range(3):
            e = (int(tri_[f, j]), int(tri_[f, (j + 1) % 3])); e = (min(e), max(e))
            if e not in seen: seen.add(e); out.append(3 * f + j)
    return np.array(out, np.int32)
edge_rule = bool(np.array_equal(np.sort(edges_of(B.TRI)), np.sort(B.EDG)))
new = {'version': B.doc['version'], 'top': [K.clone(nd) for nd in B.doc['top']], 'footId': B.doc['footId']}; g = geometry(new); put = lambda nd, t, a_: nd.props.__setitem__(0, K.array(t, np.asarray(a_).reshape(-1)))
pvi = PV.astype(np.int32).copy(); pvi[:, 2] = -pvi[:, 2] - 1
put(g.one('Vertices'), 'd', VT); put(g.one('PolygonVertexIndex'), 'i', pvi); put(g.one('Edges'), 'i', edges_of(PV)); ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', NTb); put(ln.one('NormalsIndex'), 'i', NIx); lu = g.one('LayerElementUV'); put(lu.one('UV'), 'd', UTb); put(lu.one('UVIndex'), 'i', UIx)
put(g.one('LayerElementTangent').one('Tangents'), 'd', TAN); put(g.one('LayerElementBinormal').one('Binormals'), 'd', BIN); put(g.one('LayerElementMaterial').one('Materials'), 'i', MAT); put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.ones(N, np.int32))
renamed = 0
for nd in [n for n in new['top'] if n.name == 'Objects'][0].kids:
    if nd.name in ('Model', 'Geometry'): old = K.value(nd.props[1]); assert old.startswith(B.model.encode()); nd.props[1] = K.string(NAME.encode() + old[len(B.model):]); renamed += 1
assert renamed == 2; FBXO = os.path.join(OUT, 'fbx', NAME + '.fbx'); open(FBXO, 'wb').write(K.write_bytes(new))
# ---------------------------------------------------------------- OBJ in the source frame (g = element, usemtl = slot, triangles in the FBX polygon order) and the report
SP = raw2s(RP); vt, vi = exact(SP.reshape(-1, 3).round(6)); L = ['# %s - site-space metres (station165, the frame of the source OBJ), no matrix; triangles in the FBX polygon order; g = element, usemtl = slot' % NAME] + ['v %s %s %s' % tuple(repr(float(c)) for c in v) for v in vt]; cur = (None, None)
for i in range(N):
    k = (ROWS[i][6], SLOTS[MAT[i]])
    if k[0] != cur[0]: L.append('g ' + k[0])
    if k != cur: L.append('usemtl ' + k[1])
    cur = k; L.append('f %d %d %d' % tuple(int(x) + 1 for x in vi[3 * i:3 * i + 3]))
OBJO = os.path.join(OUT, 'obj', NAME + '.obj'); open(OBJO, 'w', encoding='utf-8', newline='\n').write('\n'.join(L) + '\n')
def runs(key):
    out = []; s = 0
    for i in range(1, N + 1):
        if i == N or key(i) != key(s): out.append((key(s), s, i - 1)); s = i
    return out
elem = [{'element': k[0], 'kind': 'new' if k[1] else 'copied from LOD0', 'firstTriangle': a, 'lastTriangle': b, 'triangles': b - a + 1, **({} if k[1] else {'lod0Ordinals': [SRCO[a], SRCO[b]]})} for k, a, b in runs(lambda i: (ROWS[i][6], SRCO[i] < 0, 0 if SRCO[i] < 0 else SRCO[i] - i))]
for e in elem: assert e['kind'] == 'new' or e['lod0Ordinals'][1] - e['lod0Ordinals'][0] == e['triangles'] - 1
parts = {}
for r in ROWS:
    if r[8] < 0: d = parts.setdefault(r[7], {'element': r[6], 'slot': SLOTS[r[5]], 'triangles': 0}); d['triangles'] += 1
cnt = lambda M_: {SLOTS[s]: int((M_ == s).sum()) for s in range(4)}; box = lambda V: [V.reshape(-1, 3).min(0).round(4).tolist(), V.reshape(-1, 3).max(0).round(4).tolist()]; nnew = sum(o < 0 for o in SRCO)
REP = {'task': 'MAIN616', 'name': NAME, 'candidate': {'fbx': 'fbx/%s.fbx' % NAME, 'sha256': sha(FBXO), 'obj': 'obj/%s.obj' % NAME, 'objSha256': sha(OBJO)},
       'baseline': {'what': 'LOD0 of the shared service module, the level of the engineering capture CutFace616/service-lod/mounted-720/berth-wide.png (ArtRequests MAIN616, supplement of 22:48)', 'fbx': S_['fbx0']['path'], 'sha256': S_['fbx0']['sha256'], 'triangles': int(len(B.TRI))},
       'template': 'the LOD0 FBX: every node kept, 11 geometry arrays replaced, Model and Geometry renamed to ' + NAME, 'parameters': PAR,
       'triangles': {'candidate': N, 'copiedFromLOD0': N - nnew, 'new': nnew, 'removedFromLOD0': len(REMOVE), 'netAgainstLOD0': N - len(B.TRI), 'bySlot': cnt(MAT), 'bySlotLOD0': cnt(B.MAT)},
       'vertices': {'positions': int(len(VT)), 'normals': int(len(NTb)), 'uvs': int(len(UTb)), 'newCornersWeldedToSourceVertices': welded}, 'slots': SLOTS, 'elements': elem, 'newParts': parts,
       'removedSourceTriangles': {'element': 'tank_port', 'lod0Ordinals': REMOVE, 'what': kinds}, 'sourceOrdinalOfEachTriangle': SRCO,
       'boundsSMetres': {'candidate': box(SP), 'lod0': box(B.P)}, 'boundsRawCm': {'candidate': box(RP), 'lod0': box(B.VR[B.TRI])},
       'layers': {'normals': 'copied corners as the source; new: head smooth, every other new face flat', 'uv0': 'copied corners as the source; new: box projection, 4 m per unit, source frame', 'smoothing': 1, 'edgesArray': 'exporter rule; the same rule reproduces the source array as a set: %s' % edge_rule}}
json.dump(REP, open(os.path.join(OUT, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('M1_BUILD', REP['candidate']['sha256'][:12], 'tris', N, 'new', nnew, 'copied', N - nnew, 'removed', len(REMOVE), 'net vs LOD0', N - len(B.TRI), REP['triangles']['bySlot'], 'parts', {k: v['triangles'] for k, v in parts.items()}, 'welded', welded, 'bounds', REP['boundsSMetres']['candidate'], 'edge rule', edge_rule)
