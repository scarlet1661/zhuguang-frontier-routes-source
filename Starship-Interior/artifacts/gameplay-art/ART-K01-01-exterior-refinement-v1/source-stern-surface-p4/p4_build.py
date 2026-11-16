# ART-K01-01 candidate-stern-surface-p4 (Claude, MAIN577 stern surface, contract ART-K01-01-stern-surface-main577.json): material sample on the 160 listed
# faces of part_02484 (the stern closure face, x = -1145 cm), on the engineering-corrected r7 FBX (Surface577/large-panels/corrected, the r8 installed geometry).
#   slot : one private slot mat_k01stern appended after the existing five (Material node cloned from mat_k01starboardhull, its OO connection placed after the five
#          existing material connections so the slot order is 0..4 unchanged + 5 new); only the 160 faces move to slot 5.
#   UV0  : the 160 faces get a planar UV of their own plane (ship y, z) into one 1024 atlas at ~2.04 px/cm (32 px margin); every other corner keeps its UV0 value
#          and UV index; the UV table is extended (existing entries untouched). UVMap tangents / binormals are recomputed for those 480 corners only.
#   atlas: inside the face-set outline (the set's own boundary edges): a 13.5 cm process border band and a quiet dark-grey coated field with restrained
#          large-scale value variation (a few smooth 1-2 m blobs, +-3 %); antialiased 2-texel transition, no painted bevel light / shadow; texels outside the outline
#          are filled with the border colour (no bleed into the panel). Both nonmetal (coatingMetallic 0), ORM R = 1 (AO), G roughness, B metallic.
# Everything else (positions, index order / winding, edges, normals, UV1 + its tangents, the other 7283 faces' slots, Model node, other materials) is copied from the
# source file unchanged and checked per array / per corner on re-read.
# Usage: python p4_build.py <out dir> [design]
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as F; import k1_fbx
OUT = sys.argv[1]; DESIGN = sys.argv[2] if len(sys.argv) > 2 else 'v1'; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'textures'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); shab = lambda b: hashlib.sha256(b).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-stern-surface-main577.json'); CT = jl(CONP)
for s in CT['sources']: assert sha(s['path']) == s['sha256'], s['path']
SRCP = CT['sources'][0]['path']; assert SRCP.endswith(os.path.join('corrected', 'part_02484.fbx'))
FS = list(CT['faceSet']['sourcePolygons']); assert len(FS) == 160 == CT['faceSet']['triangles']
MAN = jl(os.path.join(LAB, 'SourceData', 'import-manifest.json')); PART = [p for p in MAN['parts'] if p['id'] == 'part_02484'][0]; ORG = np.array(PART['origin'], float); SC = np.array([100.0, -100.0, 100.0])
# ------------------------------------------------------------------ design (sRGB colours, roughness)
D = {'v1': {'field': (64, 70, 72), 'border': (118, 122, 122), 'roughField': 0.62, 'roughBorder': 0.42, 'borderCm': 13.5, 'variation': 0.03},
     'v2': {'field': (64, 70, 72), 'border': (134, 138, 138), 'roughField': 0.62, 'roughBorder': 0.38, 'borderCm': 15.0, 'variation': 0.03}}[DESIGN]   # attempt 2: border at the 15 cm limit, a step lighter
N = 1024; MARGIN = 32
arr = lambda nd: F.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F.array(t, np.asarray(a_).reshape(-1)))
DOC = F.read(SRCP); new = {'version': DOC['version'], 'top': [F.clone(nd) for nd in DOC['top']], 'footId': DOC['footId']}
obj = [n for n in new['top'] if n.name == 'Objects'][0]; con = [n for n in new['top'] if n.name == 'Connections'][0]; g = [n for n in obj.kids if n.name == 'Geometry'][0]
model = [n for n in obj.kids if n.name == 'Model'][0]; mid = F.value(model.props[0]); mats = [n for n in obj.kids if n.name == 'Material']
names = [F.value(m.props[1]).split(b'\x00')[0].decode() for m in mats]; assert names == CT['sourceSlots'], names
# ------------------------------------------------------------------ append the private material slot
ids = {F.value(n.props[0]) for n in obj.kids}; nid = int(hashlib.sha256(b'mat_k01stern|MAIN577').hexdigest()[:8], 16)
while nid in ids: nid += 1
nm = F.clone(mats[-1]); nm.props[0] = F.scalar('L', nid); nm.props[1] = F.string(b'mat_k01stern\x00\x01Material'); obj.kids.insert(obj.kids.index(mats[-1]) + 1, nm)
last = max(i for i, c in enumerate(con.kids) if F.value(c.props[2]) == mid and F.value(c.props[1]) in {F.value(m.props[0]) for m in mats})
nc = F.clone(con.kids[last]); nc.props[1] = F.scalar('L', nid); con.kids.insert(last + 1, nc)
defs = [n for n in new['top'] if n.name == 'Definitions'][0]
for k in defs.kids:
    if k.name == 'Count': k.props[0] = F.scalar(chr(k.props[0][0]), arr(k) + 1)
    if k.name == 'ObjectType' and F.value(k.props[0]) == b'Material':
        for c in k.kids:
            if c.name == 'Count': c.props[0] = F.scalar(chr(c.props[0][0]), arr(c) + 1)
# ------------------------------------------------------------------ geometry arrays
VR = arr(g.one('Vertices')).reshape(-1, 3); PVI = arr(g.one('PolygonVertexIndex')); assert np.all(PVI[2::3] < 0); CI = PVI.copy(); CI[2::3] = -CI[2::3] - 1; NF = len(CI) // 3; assert NF == CT['sourceTriangles']
ln = g.one('LayerElementNormal'); NRM = arr(ln.one('Normals')).reshape(-1, 3)[arr(ln.one('NormalsIndex'))]
U0L = [u for u in g.find('LayerElementUV') if F.value(u.one('Name').props[0]) == b'UVMap'][0]; T0L = [t for t in g.find('LayerElementTangent') if F.value(t.one('Name').props[0]) == b'UVMap'][0]; B0L = [b for b in g.find('LayerElementBinormal') if F.value(b.one('Name').props[0]) == b'UVMap'][0]
UVT = arr(U0L.one('UV')).reshape(-1, 2); UVI = arr(U0L.one('UVIndex')).astype(np.int64); TAN = arr(T0L.one('Tangents')).reshape(-1, 3).copy(); BIN = arr(B0L.one('Binormals')).reshape(-1, 3).copy()
MATL = g.one('LayerElementMaterial'); MAT = arr(MATL.one('Materials')).astype(np.int32).copy(); assert len(MAT) == NF and np.all(MAT[FS] == 0), 'the 160 faces are on mat_0237'
W = VR[CI].reshape(-1, 3, 3) * SC + ORG; TF = W[FS]; assert np.allclose(TF[..., 0], CT['faceSet']['boundsShipCm'][0][0], atol=0.2), 'stern plane x'
# plane coordinates (ship y, z) and the face-set outline
Q = TF[..., 1:3]; y0, z0 = Q[..., 0].min(), Q[..., 1].min(); y1, z1 = Q[..., 0].max(), Q[..., 1].max(); CM_PX = (N - 2 * MARGIN) / max(y1 - y0, z1 - z0)
uvq = lambda p: np.stack([(MARGIN + (p[..., 0] - y0) * CM_PX) / N, 1.0 - (MARGIN + (z1 - p[..., 1]) * CM_PX) / N], -1)          # FBX v up, image rows top-down
key = lambda p: (round(float(p[0]), 4), round(float(p[1]), 4)); E = {}
for f in range(len(TF)):
    for j in range(3): a, b = key(Q[f, j]), key(Q[f, (j + 1) % 3]); E[tuple(sorted((a, b)))] = E.get(tuple(sorted((a, b))), 0) + 1
BND = [e for e, c in E.items() if c == 1]
# ------------------------------------------------------------------ atlas
ys = y0 + (np.arange(N) + 0.5 - MARGIN) / CM_PX; zs = z1 - (np.arange(N) + 0.5 - MARGIN) / CM_PX; YY, ZZ = np.meshgrid(ys, zs)
mask = Image.new('L', (N, N), 0); dr = ImageDraw.Draw(mask)
for f in range(len(TF)): dr.polygon([tuple(((MARGIN + (p[0] - y0) * CM_PX), (MARGIN + (z1 - p[1]) * CM_PX))) for p in Q[f]], fill=255)
inside = np.asarray(mask) > 0
dist = np.full((N, N), np.inf)
for (a, b) in BND:                                                                    # distance (cm) of each texel to the outline segments
    a, b = np.array(a), np.array(b); ab = b - a; L2 = ab @ ab; t = np.clip(((YY - a[0]) * ab[0] + (ZZ - a[1]) * ab[1]) / max(L2, 1e-12), 0, 1)
    dist = np.minimum(dist, np.hypot(YY - (a[0] + t * ab[0]), ZZ - (a[1] + t * ab[1])))
px = 1.0 / CM_PX; wB = np.clip((dist - D['borderCm']) / (2 * px) + 0.5, 0, 1)                  # 0 = border, 1 = field; ~2-texel antialiased transition
rng = np.random.RandomState(577); var = np.zeros((N, N))
for _ in range(6):                                                                     # restrained broad variation: smooth 1-2 m blobs
    cy, cz, r_, s_ = rng.uniform(y0, y1), rng.uniform(z0, z1), rng.uniform(100, 200), rng.uniform(-1, 1); var += s_ * np.exp(-((YY - cy) ** 2 + (ZZ - cz) ** 2) / (2 * r_ ** 2))
var = var / max(np.abs(var).max(), 1e-9) * D['variation']
field = np.array(D['field'], float)[None, None] * (1 + var[..., None]); border = np.array(D['border'], float)[None, None] * np.ones((N, N, 1))
w3 = np.where(inside, wB, 0.0)[..., None]; bc = border * (1 - w3) + field * w3
ro = D['roughBorder'] * (1 - w3[..., 0]) + D['roughField'] * w3[..., 0]
orm = np.stack([np.full((N, N), 255.0), ro * 255, np.zeros((N, N))], -1)
pb, po = os.path.join(OUT, 'textures', 'T_K01Stern_BC.png'), os.path.join(OUT, 'textures', 'T_K01Stern_ORM.png')
Image.fromarray(np.clip(np.round(bc), 0, 255).astype(np.uint8), 'RGB').save(pb); Image.fromarray(np.clip(np.round(orm), 0, 255).astype(np.uint8), 'RGB').save(po)
# ------------------------------------------------------------------ UV0 / tangents / slot for the 160 faces
corners = np.array([3 * f + j for f in FS for j in range(3)]); newuv = uvq(Q.reshape(-1, 2))
UVT2 = np.concatenate([UVT, newuv]); UVI2 = UVI.copy(); UVI2[corners] = len(UVT) + np.arange(len(corners))
RAW = VR[CI].reshape(-1, 3, 3)
for i, f in enumerate(FS):
    Pr = RAW[f]; U = newuv[3 * i: 3 * i + 3]; e1, e2 = Pr[1] - Pr[0], Pr[2] - Pr[0]; d1, d2 = U[1] - U[0], U[2] - U[0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]; assert abs(r_) > 1e-12
    Tt = (e1 * d2[1] - e2 * d1[1]) / r_; Bt = (e2 * d1[0] - e1 * d2[0]) / r_
    for j in range(3):
        c = 3 * f + j; n = NRM[c] / np.linalg.norm(NRM[c]); t = Tt - n * (Tt @ n); t /= np.linalg.norm(t); sgn = 1.0 if np.cross(n, t) @ Bt >= 0 else -1.0; TAN[c] = t; BIN[c] = np.cross(n, t) * sgn
MAT[FS] = 5
put(U0L.one('UV'), 'd', UVT2); put(U0L.one('UVIndex'), 'i', UVI2.astype(np.int32)); put(T0L.one('Tangents'), 'd', TAN); put(B0L.one('Binormals'), 'd', BIN); put(MATL.one('Materials'), 'i', MAT)
data = F.write_bytes(new); dst = os.path.join(OUT, 'fbx', 'part_02484.fbx'); open(dst, 'wb').write(data)
# ------------------------------------------------------------------ re-read: array / corner whitelist
def arrays(path):
    d2 = F.read(path); gg = [n for n in [n for n in d2['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; out = {}
    for k in gg.kids:
        if k.name in ('Vertices', 'PolygonVertexIndex', 'Edges'): out[k.name] = np.asarray(arr(k))
        elif k.name.startswith('LayerElement'):
            nmn = F.value(k.one('Name').props[0]).decode() if k.one('Name') is not None else ''
            for c in k.kids:
                if c.props and chr(c.props[0][0]) in 'dfil' and c.name != 'Version': out['%s[%s].%s' % (k.name, nmn, c.name)] = np.asarray(arr(c))
    return out
A0, A1 = arrays(SRCP), arrays(dst); assert set(A0) == set(A1)
diff = {k: {'sourceSha256': shab(np.ascontiguousarray(A0[k]).tobytes()), 'candidateSha256': shab(np.ascontiguousarray(A1[k]).tobytes()), 'changed': not (A0[k].shape == A1[k].shape and np.array_equal(A0[k], A1[k]))} for k in sorted(A0)}
WL = {'LayerElementUV[UVMap].UV', 'LayerElementUV[UVMap].UVIndex', 'LayerElementTangent[UVMap].Tangents', 'LayerElementBinormal[UVMap].Binormals', 'LayerElementMaterial[].Materials'}
changed = {k for k, v in diff.items() if v['changed']}; assert changed <= WL, changed - WL
other = np.setdiff1d(np.arange(NF * 3), corners); ofaces = np.setdiff1d(np.arange(NF), FS)
u0, u1 = A0['LayerElementUV[UVMap].UV'].reshape(-1, 2), A1['LayerElementUV[UVMap].UV'].reshape(-1, 2); i0, i1 = A0['LayerElementUV[UVMap].UVIndex'], A1['LayerElementUV[UVMap].UVIndex']
corner = {'uvTablePrefixIdentical': bool(np.array_equal(u1[:len(u0)], u0)), 'unselectedUvIndexIdentical': bool(np.array_equal(i0[other], i1[other])), 'unselectedUvValuesIdentical': bool(np.array_equal(u0[i0[other]], u1[i1[other]])),
          'unselectedTangentsIdentical': bool(np.array_equal(A0['LayerElementTangent[UVMap].Tangents'].reshape(-1, 3)[other], A1['LayerElementTangent[UVMap].Tangents'].reshape(-1, 3)[other])),
          'unselectedBinormalsIdentical': bool(np.array_equal(A0['LayerElementBinormal[UVMap].Binormals'].reshape(-1, 3)[other], A1['LayerElementBinormal[UVMap].Binormals'].reshape(-1, 3)[other])),
          'unselectedFaceSlotsIdentical': bool(np.array_equal(A0['LayerElementMaterial[].Materials'][ofaces], A1['LayerElementMaterial[].Materials'][ofaces])), 'selectedFacesOnSlot5': bool(np.all(A1['LayerElementMaterial[].Materials'][FS] == 5))}
assert all(corner.values()), corner
m0 = k1_fbx.batch_models(SRCP, {'part_02484'})['part_02484']; m1 = k1_fbx.batch_models(dst, {'part_02484'})['part_02484']
same = {'V': bool(np.array_equal(m0['V'], m1['V'])), 'corners': bool(np.array_equal(m0['corners'], m1['corners'])), 'N': bool(np.array_equal(m0['N'], m1['N'])), 'UV1': bool(np.array_equal(m0['UV']['SourceProjection'], m1['UV']['SourceProjection'])),
        'slots': m1['slots'] == CT['sourceSlots'] + ['mat_k01stern'], 'lcl': m0['lcl'] == m1['lcl'], 'triangles': int((m1['sizes'] - 2).sum()) == NF}
assert all(same.values()), same
ur = newuv; rows_used = [(1 - ur[:, 1]).min() * N, (1 - ur[:, 1]).max() * N]; cols_used = [ur[:, 0].min() * N, ur[:, 0].max() * N]
REP = {'schema': 'p4-build/1', 'design': DESIGN, 'designValues': D, 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'source': {'path': rel(SRCP), 'sha256': sha(SRCP)},
       'fbx': {'file': 'fbx/part_02484.fbx', 'sha256': shab(data), 'triangles': NF, 'slots': m1['slots'], 'newSlot': {'index': 5, 'name': 'mat_k01stern', 'materialId': nid, 'faces': 160}},
       'faceSet': {'polygons': FS, 'planeXcm': round(float(TF[..., 0].mean()), 3), 'yRangeCm': [round(y0, 2), round(y1, 2)], 'zRangeCm': [round(z0, 2), round(z1, 2)], 'outlineEdges': len(BND)},
       'uv0': {'mapping': 'planar (ship y, z) of the stern plane', 'pxPerCm': round(CM_PX, 4), 'marginPx': MARGIN, 'usedColsPx': [round(c, 1) for c in cols_used], 'usedRowsPx': [round(r, 1) for r in rows_used], 'borderPx': round(D['borderCm'] * CM_PX, 1),
               'outsideOutlineFilledWith': 'border colour (no bleed of other content into the panel at any mip)'},
       'textures': {'bc': {'file': 'textures/T_K01Stern_BC.png', 'sha256': sha(pb), 'size': [N, N], 'settings': CT['textureSettings']['BaseColor']}, 'orm': {'file': 'textures/T_K01Stern_ORM.png', 'sha256': sha(po), 'size': [N, N], 'settings': CT['textureSettings']['ORM']}},
       'arrays': diff, 'changedArrays': sorted(changed), 'cornerChecks': corner, 'unchangedChecks': same, 'materialNode': 'cloned from mat_k01starboardhull, renamed mat_k01stern, OO connection after the five existing material connections; Definitions Material count 6'}
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P4_BUILD', REP['fbx']['sha256'][:12], 'slots', m1['slots'], 'changed', sorted(changed), 'uv', REP['uv0'], 'tex', REP['textures']['bc']['sha256'][:12], REP['textures']['orm']['sha256'][:12])
