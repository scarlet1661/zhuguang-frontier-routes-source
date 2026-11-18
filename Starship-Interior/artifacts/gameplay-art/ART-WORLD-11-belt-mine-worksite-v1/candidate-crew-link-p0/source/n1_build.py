# ART-WORLD-11 candidate-crew-link-p0 (Claude, MAIN617): a private visual mesh for the dark link of the belt mine (row belt_mine/reuse03).
# Baseline = LOD2 of the shared hangar link (332 triangles, the level the row shows). Every source triangle is copied corner by corner. Added,
# all in MI_AGP006_StructureDark and all inside the bounding box of the link:
#   wall frame   a C-shaped frame on the east wall of the crew module body (site x = -68, y >= 76): a top beam and a bottom beam that start
#                at the corner where the top and the bottom chord of the link pass the wall, and a post where the north chord enters it
#   haunches     two upright triangular webs in the plane of the top and the bottom chord, between each chord and the wall frame
# The link itself (axis, trusses, tube, hatch frame, both ends) is not moved. Plain Python + numpy; the FBX is written into the LOD2 file of
# the contract as template (k6_fbxio), node renamed.
# Usage: python n1_build.py <out dir>
import os, sys, json, math
import numpy as np
sys.dont_write_bytecode = True
from n1_common import *
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True); NAME = 'SM_W11_Mine_CrewLink'
PAR = {'wallFrame': {'x': [-68.05, -67.40], 'y': [76.02, 80.86], 'z': [1.14, 10.86], 'memberM': 0.60}, 'haunch': {'y': [76.10, 76.50], 'xWall': -67.70, 'xTip': -64.00, 'top': {'zChord': 10.00, 'zDeep': 8.40}, 'bottom': {'zChord': 2.00, 'zDeep': 3.60}}}
B = source(); DARK = B.slots.index('MI_AGP006_StructureDark'); assert B.model == 'SM_W02_Meadow_HangarLink_LOD2'; bb = np.array(ROW['boundsUeCm']) / 100.0
QUADS = {}                                                      # sorted corner key -> (corners (4, 3) site, normal site, part); a face met twice is an inner face and is dropped
def face(q, n, part):
    k = tuple(sorted(tuple(np.round(p, 6)) for p in q))
    if k in QUADS: del QUADS[k]
    else: QUADS[k] = (np.array(q, float), np.array(n, float), part)
def box(x, y, z, part):
    (x0, x1), (y0, y1), (z0, z1) = x, y, z
    face([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0), part); face([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0), part); face([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), part)
    face([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0), part); face([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1), part); face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1), part)
F = PAR['wallFrame']; t = F['memberM']; (y0, y1), (z0, z1) = F['y'], F['z']
for ys, zs in (((y0, y1 - t), (z0, z0 + t)), ((y1 - t, y1), (z0, z0 + t)), ((y1 - t, y1), (z0 + t, z1 - t)), ((y1 - t, y1), (z1 - t, z1)), ((y0, y1 - t), (z1 - t, z1))): box(F['x'], ys, zs, 'wall_frame')          # five boxes; shared faces drop out, so the C is one closed solid
NEW = []                                                        # (P (3, 3) site, n site, part)
for q, n, part in QUADS.values(): NEW.append((q[[0, 1, 2]], n, part)); NEW.append((q[[0, 2, 3]], n, part))
Hh = PAR['haunch']; (ha, hb) = Hh['y']
for key in ('top', 'bottom'):
    zc, zd = Hh[key]['zChord'], Hh[key]['zDeep']; T2 = [(Hh['xWall'], zc), (Hh['xTip'], zc), (Hh['xWall'], zd)]; pa = [np.array([x, ha, z]) for x, z in T2]; pb = [np.array([x, hb, z]) for x, z in T2]
    NEW.append((np.array(pa), np.array([0.0, -1.0, 0.0]), 'haunch_' + key)); NEW.append((np.array(pb), np.array([0.0, 1.0, 0.0]), 'haunch_' + key))
    for i in range(3):
        j = (i + 1) % 3; e = pa[j] - pa[i]; n = np.cross(e, np.array([0.0, 1.0, 0.0])); c = (pa[0] + pa[1] + pa[2]) / 3
        if n @ ((pa[i] + pa[j]) / 2 - c) < 0: n = -n
        NEW.append((np.array([pa[i], pa[j], pb[j]]), n, 'haunch_' + key)); NEW.append((np.array([pa[i], pb[j], pb[i]]), n, 'haunch_' + key))
allp = np.array([t_[0] for t_ in NEW]).reshape(-1, 3); assert (allp >= bb[0] - 1e-6).all() and (allp <= bb[1] + 1e-6).all(), 'new geometry leaves the bounding box of the link'
# ---------------------------------------------------------------- raw corners: wound against the raw normal, UV0 = box projection of S at 4 m per unit, tangent frames
def frame(RP, RN, RUV):
    e1 = RP[1] - RP[0]; e2 = RP[2] - RP[0]; d1 = RUV[1] - RUV[0]; d2 = RUV[2] - RUV[0]; det = d1[0] * d2[1] - d2[0] * d1[1]; assert abs(det) > 1e-12
    Tt = (e1 * d2[1] - e2 * d1[1]) / det; Bt = (e2 * d1[0] - e1 * d2[0]) / det; Tc = Tt[None] - (Tt[None] * RN).sum(-1, keepdims=True) * RN; tl = np.linalg.norm(Tc, axis=-1, keepdims=True); assert tl.min() > 1e-9; Tc = Tc / tl
    sg = np.sign((np.cross(RN, Tc) * Bt[None]).sum(-1)); sg[sg == 0] = 1; return Tc, np.cross(RN, Tc) * sg[:, None]
ROWS = [(B.R[i], B.N[i], B.UV[i], B.TAN[i], B.BIN[i], int(B.MAT[i]), B.group[i], '', i) for i in range(len(B.TRI))]
for P, n, part in NEW:
    R = site2raw(P); nr = dir2raw(n / np.linalg.norm(n)); c = np.cross(R[1] - R[0], R[2] - R[0]); assert np.linalg.norm(c) > 1e-3
    if c @ nr < 0: R = R[[0, 2, 1]]
    Sx = R / 100.0 + B.SORG; a, b = [(1, 2), (0, 2), (0, 1)][int(np.argmax(np.abs(nr)))]; uv = Sx[:, [a, b]] / 4.0; N3 = np.repeat(nr[None], 3, 0); T_, B_ = frame(R, N3, uv); ROWS.append((R, N3, uv, T_, B_, DARK, 'link_wall_frame', part, -1))
N = len(ROWS); RP = np.array([r[0] for r in ROWS]); RN = np.array([r[1] for r in ROWS]); RUV = np.array([r[2] for r in ROWS]); TAN = np.array([r[3] for r in ROWS]); BIN = np.array([r[4] for r in ROWS]); MAT = np.array([r[5] for r in ROWS], np.int32); SRCO = [r[8] for r in ROWS]
def exact(rows):
    """index table on the exact values, so every copied corner keeps its source numbers bit for bit"""
    tab = {}; out = []; ix = []
    for r_ in np.asarray(rows, float):
        key = r_.tobytes()
        if key not in tab: tab[key] = len(out); out.append(r_)
        ix.append(tab[key])
    return np.array(out, float), np.array(ix, np.int32)
VT, VI = exact(RP.reshape(-1, 3)); NTb, NIx = exact(RN.reshape(-1, 3)); UTb, UIx = exact(RUV.reshape(-1, 2)); PV = VI.reshape(-1, 3).copy(); assert np.array_equal(VT[PV], RP) and (np.einsum('ij,ij->i', np.cross(RP[:, 1] - RP[:, 0], RP[:, 2] - RP[:, 0]), RN.sum(1)) > 0).all()
def edges_of(tri_):
    seen = set(); out = []
    for f in range(len(tri_)):
        for j in range(3):
            e = (int(tri_[f, j]), int(tri_[f, (j + 1) % 3])); e = (min(e), max(e))
            if e not in seen: seen.add(e); out.append(3 * f + j)
    return np.array(out, np.int32)
edge_rule = bool(np.array_equal(np.sort(edges_of(B.TRI)), np.sort(B.EDG)))
new = {'version': B.doc['version'], 'top': [K.clone(nd) for nd in B.doc['top']], 'footId': B.doc['footId']}; g = geometry(new); put = lambda nd, t_, a_: nd.props.__setitem__(0, K.array(t_, np.asarray(a_).reshape(-1)))
pvi = PV.astype(np.int32).copy(); pvi[:, 2] = -pvi[:, 2] - 1
put(g.one('Vertices'), 'd', VT); put(g.one('PolygonVertexIndex'), 'i', pvi); put(g.one('Edges'), 'i', edges_of(PV)); ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', NTb); put(ln.one('NormalsIndex'), 'i', NIx); lu = g.one('LayerElementUV'); put(lu.one('UV'), 'd', UTb); put(lu.one('UVIndex'), 'i', UIx)
put(g.one('LayerElementTangent').one('Tangents'), 'd', TAN); put(g.one('LayerElementBinormal').one('Binormals'), 'd', BIN); put(g.one('LayerElementMaterial').one('Materials'), 'i', MAT); put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.ones(N, np.int32))
renamed = 0
for nd in [n for n in new['top'] if n.name == 'Objects'][0].kids:
    if nd.name in ('Model', 'Geometry'): old = K.value(nd.props[1]); assert old.startswith(B.model.encode()); nd.props[1] = K.string(NAME.encode() + old[len(B.model):]); renamed += 1
assert renamed == 2; FBXO = os.path.join(OUT, 'fbx', NAME + '.fbx'); open(FBXO, 'wb').write(K.write_bytes(new))
parts = {}
for r in ROWS:
    if r[8] < 0: parts[r[7]] = parts.get(r[7], 0) + 1
cnt = lambda M_: {B.slots[s]: int((M_ == s).sum()) for s in range(len(B.slots))}; box_ = lambda V: [V.reshape(-1, 3).min(0).round(4).tolist(), V.reshape(-1, 3).max(0).round(4).tolist()]; nnew = len(NEW); SN = raw2site(RP[len(B.TRI):])
REP = {'task': 'MAIN617', 'name': NAME, 'kind': 'private visual mesh, first version; the author judges the change not readable at the berth (see the README)', 'candidate': {'fbx': 'fbx/%s.fbx' % NAME, 'sha256': sha(FBXO)},
       'baseline': {'what': 'LOD2 of the shared hangar link (row belt_mine/reuse03 has forcedLod 3)', 'fbx': S_['truss']['path'], 'sha256': S_['truss']['sha256'], 'triangles': int(len(B.TRI))}, 'template': 'the LOD2 FBX: every node kept, 11 geometry arrays replaced, Model and Geometry renamed to ' + NAME,
       'parameters': PAR, 'triangles': {'candidate': N, 'copied': int(len(B.TRI)), 'new': nnew, 'net': nnew, 'bySlot': cnt(MAT), 'bySlotSource': cnt(B.MAT)}, 'slots': B.slots, 'newElement': {'element': 'link_wall_frame', 'slot': B.slots[DARK], 'firstTriangle': int(len(B.TRI)), 'lastTriangle': N - 1, 'parts': parts},
       'sourceOrdinalOfEachTriangle': SRCO, 'boundsSiteM': {'candidate': box_(raw2site(RP)), 'source': box_(raw2site(B.R)), 'rowBoundsOfTheAssembly': bb.tolist(), 'newPart': box_(SN)}, 'boundsRawCm': {'candidate': box_(RP), 'source': box_(B.R)},
       'layers': {'normals': 'copied corners as the source; new faces flat', 'uv0': 'copied corners as the source; new: box projection of the source frame, 4 m per unit', 'smoothing': 1, 'edgesArray': 'exporter rule; the same rule reproduces the source array as a set: %s' % edge_rule}}
json.dump(REP, open(os.path.join(OUT, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('N1_BUILD', REP['candidate']['sha256'][:12], 'tris', N, 'new', nnew, parts, REP['triangles']['bySlot'], 'new part box', REP['boundsSiteM']['newPart'], 'edge rule', edge_rule)
