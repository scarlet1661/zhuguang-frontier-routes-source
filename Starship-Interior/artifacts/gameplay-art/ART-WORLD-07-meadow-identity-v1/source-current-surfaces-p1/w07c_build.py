# ART-WORLD-07 candidate-current-surfaces-p0 (Claude, MAIN531): the one selected segment - FreightCore wpart_01464 (world/meadow/FreightCore,
# batch_008.fbx node wpart_01464, slot wmat_0001) - and its texture-only change.
#   1. selection.json is written FIRST (ids, source / native SHA, why the adjoining parts are out);
#   2. new UV0 ('UVMap' UV + UVIndex): per-face box projection on the dominant raw-normal axis in metres, 12 m per UV unit (wrap), so every face shares
#      one texel density (85 px/m at 1024) and seams line up across faces on the same plane; tangents / binormals of the 'UVMap' layers recomputed per
#      corner from that mapping (orthonormal to the existing normal). Every other record of batch_008.fbx - vertices, normals, the SourceProjection UV
#      and its tangents, other nodes, slots, hierarchy - is left byte-identical (proved in fbx-diff.json);
#   3. one 1024 BaseColor (sRGB) / ORM (linear) pair: layered coated wall in the ORIGINAL palette (texel mean = wmat_0001 colour), 4 m panels with a
#      10 cm recessed seam, a 28 cm dark structural rib every 12 m, very low-frequency coating variation; no text, no scratches, no false equipment;
#   4. one private MI spec on M_C03_Exterior (neutral Tint / RoughnessScale / MetallicScale, FlatNormal).
# Usage: python w07c_build.py <work> <attempt>
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK, ATTEMPT = sys.argv[1], int(sys.argv[2]); GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-07-visible-surfaces-main531.json'); CON_SHA = 'ac1cf7c7ccd4d6ea4c81e2ac171c706c3313b1c042c716ce62493c044832c3a4'; assert sha(CON) == CON_SHA
CT = jl(CON); POOL = {p['id']: p for p in jl(os.path.join(GAME, *CT['main']['allowedPool']['path'].split('/')))['parts']}
SEL = ['wpart_01464']; P = POOL[SEL[0]]
FBX = os.path.join(GAME, *P['fbx']['path'].split('/')); assert sha(FBX) == P['fbx']['sha256']; NATF = os.path.join(GAME, *P['nativeFile']['path'].split('/')); assert sha(NATF) == P['nativeFile']['sha256']
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
VIS = json.load(open(os.path.join(WORK, 'visibility.json'), encoding='utf-8'))
sel = {'schema': 'w07c-selection/1', 'contract': CON_SHA, 'recordedBeforeEdits': True, 'selected': [{'id': P['id'], 'sourceId': P['sourceId'], 'name': P['name'], 'sourceMesh': P['sourceMesh'], 'fbx': P['fbx'], 'fbxNode': P['fbxNode'],
        'nativeAsset': P['nativeAsset'], 'nativeFile': P['nativeFile'], 'slots': P['slots'], 'triangles': P['triangles'], 'visiblePx': {f: VIS['frames'][f]['parts'].get(P['id'], {}).get('px', 0) for f in VIS['frames']},
        'exposedFaces': {f: VIS['frames'][f]['parts'].get(P['id'], {}).get('faces', 0) for f in VIS['frames']}}],
       'notSelected': {'wpart_01480 / 01481 / 01483 / 01475 (wmat_0004, same colour)': 'two-triangle 9.8 x 13 m tilted slabs against the core of unknown function - possibly bay doors / shutters (doors are protected); not touched',
                       'wpart_01477 / 01471 (wmat_0002 dark plates)': 'add < 3.5k px and would need a second palette inside the one allowed texture pair',
                       'wmat_0003 posts and frames': '< 900 px each', 'FreightHangar parts': 'outside scope (shared hangar)'}}
json.dump(sel, open(os.path.join(WORK, 'data', 'selection.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
# ------------------------------------------------------------------ UV0 + tangents on a copy of batch_008.fbx
doc = K.read(FBX); assert K.write_bytes(doc) == doc['bytes']
new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}
objs = [n for n in new['top'] if n.name == 'Objects'][0]; con = [n for n in new['top'] if n.name == 'Connections'][0]; nm = lambda n: K.value(n.props[1]).split(b'\x00')[0].decode('utf-8', 'replace')
models = {K.value(m.props[0]): nm(m) for m in objs.kids if m.name == 'Model'}; geos = {K.value(g.props[0]): g for g in objs.kids if g.name == 'Geometry'}
g = [geos[K.value(c.props[1])] for c in con.kids if K.value(c.props[1]) in geos and K.value(c.props[2]) in models and models[K.value(c.props[2])] == P['fbxNode']][0]
V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
ln = g.one('LayerElementNormal'); NRM = K.value(ln.one('Normals').props[0]).reshape(-1, 3); NI = K.value(ln.one('NormalsIndex').props[0]); Ncorner = NRM[NI]
TILE = 12.0                                                                                   # metres per UV unit (raw FBX units are metres; UnitScaleFactor 100)
uv = np.zeros((len(cor), 2)); tan = np.zeros((len(cor), 3)); bin_ = np.zeros((len(cor), 3)); faces = []
for s, e in zip(starts, ends):
    idx = np.arange(s, e + 1); Pc = V[cor[idx]]; n = np.cross(Pc[1] - Pc[0], Pc[2] - Pc[0]); nn = n / (np.linalg.norm(n) + 1e-12); ax = int(np.argmax(np.abs(nn)))
    if ax == 2: U, Vv = Pc[:, 0], Pc[:, 1] * (1 if nn[2] > 0 else -1)                          # top / bottom
    elif ax == 0: U, Vv = Pc[:, 1] * (1 if nn[0] > 0 else -1), Pc[:, 2]                          # +-X walls
    else: U, Vv = Pc[:, 0] * (-1 if nn[1] > 0 else 1), Pc[:, 2]                                 # +-Y walls
    uv[idx] = np.c_[U / TILE, Vv / TILE]
    e1, e2 = Pc[1] - Pc[0], Pc[2] - Pc[0]; du1, dv1 = uv[idx[1]] - uv[idx[0]]; du2, dv2 = uv[idx[2]] - uv[idx[0]]; r = du1 * dv2 - du2 * dv1
    T = (e1 * dv2 - e2 * dv1) / r if abs(r) > 1e-12 else np.array([1.0, 0, 0]); B = (e2 * du1 - e1 * du2) / r if abs(r) > 1e-12 else np.array([0, 0, 1.0])
    for k in idx:
        nk = Ncorner[k] / np.linalg.norm(Ncorner[k]); t = T - nk * (nk @ T); t /= np.linalg.norm(t); b = np.cross(nk, t); b = b if b @ B >= 0 else -b
        tan[k], bin_[k] = t, b
    faces.append(ax)
put = lambda node, t, a: node.props.__setitem__(0, K.array(t, np.asarray(a).reshape(-1)))
L0 = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]; put(L0.one('UV'), 'd', uv); put(L0.one('UVIndex'), 'i', np.arange(len(cor), dtype=np.int32))
LT = [k for k in g.kids if k.name == 'LayerElementTangent' and K.value(k.one('Name').props[0]) == b'UVMap'][0]; put(LT.one('Tangents'), 'd', tan)
LB = [k for k in g.kids if k.name == 'LayerElementBinormal' and K.value(k.one('Name').props[0]) == b'UVMap'][0]; put(LB.one('Binormals'), 'd', bin_)
out = K.write_bytes(new); os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); dst = os.path.join(WORK, 'fbx', 'batch_008.fbx'); open(dst, 'wb').write(out)
A, Bd = dict(K.walk(doc['top'])), dict(K.walk(K.read(dst)['top'])); assert list(A) == list(Bd)
diff = [p for p in A if A[p].props != Bd[p].props]
allowed = all(any(x in p for x in ('LayerElementUV', 'LayerElementTangent', 'LayerElementBinormal')) for p in diff)
fd = {'original': {'path': P['fbx']['path'], 'sha256': P['fbx']['sha256']}, 'candidate': {'file': 'fbx/batch_008.fbx', 'sha256': hashlib.sha256(out).hexdigest()}, 'changedRecords': diff, 'onlyUVMapLayers': allowed,
      'recordsCompared': len(A), 'node': P['fbxNode'], 'unchanged': 'vertices, polygon indices, edges, normals, SourceProjection UV + tangents, materials, every other node and record'}
assert allowed and len(diff) <= 4, diff
json.dump(fd, open(os.path.join(WORK, 'data', 'fbx-diff.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
# ------------------------------------------------------------------ textures (1024, 12 m tile = 85.3 px / m)
N = 1024; PXM = N / TILE; rng = np.random.default_rng(531)
col = P['materialInputs']['wmat_0001']['color']; base = np.array([col['r'], col['g'], col['b']]) * 255.0           # original palette (sRGB bytes)
y, x = np.mgrid[0:N, 0:N] + .5
def band(coord, period_m, width_m):
    d = np.mod(coord / PXM, period_m); d = np.minimum(d, period_m - d); return np.clip(1 - d / (width_m / 2), 0, 1)
seam = np.maximum(band(x, 4.0, 0.10), band(y, 4.0, 0.10)); rib = np.maximum(band(x, 12.0, 0.28), band(y, 12.0, 0.28))
pi, pj = (x // (4 * PXM)).astype(int), (y // (4 * PXM)).astype(int); panel = rng.normal(0, 1, (3, 3))[pi, pj] * 0.025          # restrained per-panel tone (+-2.5 %)
def low(scale):
    g0 = rng.normal(0, 1, (scale + 1, scale + 1)); gi, gj = x / N * scale, y / N * scale; i0, j0 = gi.astype(int) % (scale + 1), gj.astype(int) % (scale + 1); i1, j1 = (i0 + 1) % (scale + 1), (j0 + 1) % (scale + 1)
    fx, fy = gi - np.floor(gi), gj - np.floor(gj); sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    return (g0[j0, i0] * (1 - sx) + g0[j0, i1] * sx) * (1 - sy) + (g0[j1, i0] * (1 - sx) + g0[j1, i1] * sx) * sy
coat = low(4) * 0.02 + low(12) * 0.01                                                          # tileable (period = texture) coating variation, very soft
# attempt 1: seam -30 %, rib -45 % -> in the lit band of the 95 m frame the seams were only ~10 / 255 below the panel (benefit.json). Attempt 2 keeps the
# pattern, palette mean and scale, and deepens the seam (-55 %, 14 cm) and rib (-65 %) and the panel tone (+-4 %) so the 4 m rhythm reads at ~80 m.
SEAMK, RIBK, PANK, SEAMW = (0.30, 0.45, 0.025, 0.10) if ATTEMPT == 1 else (0.55, 0.65, 0.04, 0.14)
if ATTEMPT != 1:
    seam = np.maximum(band(x, 4.0, SEAMW), band(y, 4.0, SEAMW)); panel = panel / 0.025 * PANK
lum = 1 + panel + coat - SEAMK * seam - RIBK * rib; lum[:, -1] = lum[:, 0]; lum[-1, :] = lum[0, :]
BC = np.clip(base[None, None, :] * lum[..., None], 0, 255)
BC *= (base / BC.reshape(-1, 3).mean(0))[None, None, :]                                       # texel mean == the original colour
BC = np.clip(BC, 0, 255).astype(np.uint8)
AO = np.clip(1 - 0.25 * seam - 0.20 * rib, 0, 1); RO = np.clip(0.70 + 0.04 * coat / 0.03 + 0.06 * seam - 0.10 * rib, 0.4, 0.9); ME = np.zeros_like(AO)
ORM = (np.stack([AO, RO, ME], -1) * 255).round().astype(np.uint8)
os.makedirs(os.path.join(WORK, 'textures'), exist_ok=True)
Image.fromarray(BC, 'RGB').save(os.path.join(WORK, 'textures', 'T_W07_FreightCore_BC.png')); Image.fromarray(ORM, 'RGB').save(os.path.join(WORK, 'textures', 'T_W07_FreightCore_ORM.png'))
mi = {'schema': 'w07c-materials/1', 'instances': [{'name': 'MI_W07_Meadow_FreightCore', 'parent': CT['main']['material']['parent'], 'bindsTo': {'asset': P['nativeAsset'], 'slot': 'wmat_0001 (slot 0)', 'scope': 'this meadow mesh only'},
       'textures': {'BaseColor': {'file': 'textures/T_W07_FreightCore_BC.png', 'sRGB': True}, 'ORM': {'file': 'textures/T_W07_FreightCore_ORM.png', 'sRGB': False}, 'Normal': '/Engine/EngineMaterials/FlatNormal'},
       'scalars': {'Tint': [1, 1, 1, 1], 'RoughnessScale': 1.0, 'MetallicScale': 1.0}}], 'privateMI': 1, 'textures': 2, 'textureMiBApprox': round(2 * 1024 * 1024 * 4 * 4 / 3 / 2 ** 20 / 4, 3)}
json.dump(mi, open(os.path.join(WORK, 'data', 'materials.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
rep = {'attempt': ATTEMPT, 'contract': CON_SHA, 'selected': SEL, 'tileM': TILE, 'pxPerMetre': round(PXM, 2), 'faces': len(faces), 'axisCounts': {str(a): faces.count(a) for a in (0, 1, 2)}, 'uvRange': [uv.min(0).round(3).tolist(), uv.max(0).round(3).tolist()],
       'bcMeanSRGB': BC.reshape(-1, 3).mean(0).round(2).tolist(), 'originalSRGB': base.round(2).tolist(), 'ormMean': (ORM.reshape(-1, 3).mean(0) / 255).round(3).tolist(), 'fbx': fd['candidate'], 'triangles': int(len(faces)), 'newTriangles': 0}
np.save(os.path.join(WORK, 'data', 'uv0_corners.npy'), uv.reshape(-1, 3, 2))                   # per triangle corner, FBX polygon order (render input)
json.dump(rep, open(os.path.join(WORK, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('W07C_BUILD', json.dumps(rep), 'diff', diff)
