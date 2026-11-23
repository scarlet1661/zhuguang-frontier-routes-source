# ART-WORLD-06 candidate-sample-cassette-p1 (Claude; the p0 writer unchanged): write the static assembly FBX SM_W06I_SampleCassetteRack from the Blender arrays.
# Template = the installed counter FBX SM_W06I_Counter (candidate-counter-material-p0, b8cc71d1): same binary layout, cm (UnitScaleFactor 1),
# Lcl Rotation (0,0,180), one UV0 layer with tangent / binormal, smoothing, two material slots. Geometry, layers and the names are replaced:
#   slot 0 "MI_W06_Industrial_Frame"  -> /Game/Industrial495/Materials/MI_W06_Industrial_Frame (installed; T_W06_Industrial atlas flat patches:
#                                        dark structure 41,42,43 for wall feet / rail / V-blocks / pull pockets; trim steel 65,65,62 for the
#                                        cassette interiors, hems and bolt heads; warm plate 128,125,115 for the cassette sheet, tabs, pull rims
#                                        and (p1) the clevis riser - the patches the installed counters use)
#   slot 1 "MI_mat_0003"              -> /Game/Wayfarer/Materials/Instances/MI_mat_0003 (installed metal, 0.52/0.56/0.55, metallic 0.8, rough 0.59;
#                                        the shaft and the clevis)
# Mount (industrial piece convention, identity row axes): UE = L + (raw_y, raw_x, raw_z), L = (-316, 11200, -40) = mid of the wall zone at the wall face.
# Usage: python r2_fbx.py <build dir with rack_ue.npz> <out dir>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k6_fbxio as F_     # copy of ART-WORLD-14 source-material-rebuild-p0/k6_fbxio.py
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-06-industrial-port-v1'
TPL = GA + r'\candidate-counter-material-p0\fbx\SM_W06I_Counter.fbx'; PATCHES = json.load(open(GA + r'\candidate-counter-material-p0\data\build-report.json', encoding='utf-8'))['patches']
BLD, OUT = sys.argv[1:3]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
L = np.array([-316.0, 11200.0, -40.0]); NAME = 'SM_W06I_SampleCassetteRack'
arr = lambda nd: F_.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F_.array(t, np.asarray(a_).reshape(-1)))
z = np.load(os.path.join(BLD, 'rack_ue.npz')); VU, F, ZN, NU, PART = z['V'], z['F'].copy(), z['zone'], z['N'], z['part']
toraw = lambda P: np.stack([P[..., 1] - L[1], P[..., 0] - L[0], P[..., 2] - L[2]], -1)        # inverse of UE = L + (raw_y, raw_x, raw_z)
V = toraw(VU); N = NU[..., [1, 0, 2]]                                                           # normals: same axis swap
d = F_.read(TPL); objs = [n for n in d['top'] if n.name == 'Objects'][0]; g = [n for n in objs.kids if n.name == 'Geometry'][0]
# template winding convention: cross(raw edges) vs stored normals
V0 = arr(g.one('Vertices')).reshape(-1, 3); P0 = arr(g.one('PolygonVertexIndex')).copy(); P0[2::3] = -P0[2::3] - 1; T0 = P0.reshape(-1, 3)
N0 = arr(g.one('LayerElementNormal').one('Normals')).reshape(-1, 3)[arr(g.one('LayerElementNormal').one('NormalsIndex'))].reshape(-1, 3, 3).mean(1)
c0 = np.cross(V0[T0[:, 1]] - V0[T0[:, 0]], V0[T0[:, 2]] - V0[T0[:, 0]]); tplAgree = float(((c0 * N0).sum(1) > 0).mean())
fnr = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); agree = (fnr * N.mean(1)).sum(1) > 0
want = tplAgree > 0.5; flip = agree != want; F[flip] = F[flip][:, ::-1]; N[flip] = N[flip][:, ::-1]
fnr = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fa = np.linalg.norm(fnr, axis=1); fn = fnr / np.maximum(fa, 1e-12)[:, None]
if not want: fn = -fn
CEN = {0: np.array(PATCHES['dark']['uv']), 1: np.array(PATCHES['top']['uv']), 2: np.array([0.5, 0.5]), 3: np.array(PATCHES['plate']['uv'])}; SLOT = {0: 0, 1: 0, 2: 1, 3: 0}
UV = np.zeros((len(F), 3, 2)); TA = np.zeros((len(F), 3, 3)); BI = np.zeros((len(F), 3, 3))
for k, f in enumerate(F):
    P = V[f]; n = fn[k]; q = np.cross(n, [0, 0, 1.0] if abs(n[2]) < 0.9 else [1.0, 0, 0]); q /= np.linalg.norm(q); w2 = np.cross(n, q)
    st = np.stack([P @ q, P @ w2], 1) * 5.0e-6; uv = CEN[int(ZN[k])] + st - st.mean(0); UV[k] = uv          # <= about 1 texel spread on a flat patch
    e1, e2 = P[1] - P[0], P[2] - P[0]; d1, d2 = uv[1] - uv[0], uv[2] - uv[0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]
    Tt, Bt = ((e1 * d2[1] - e2 * d1[1]) / r_, (e2 * d1[0] - e1 * d2[0]) / r_) if abs(r_) > 1e-24 else (e1, e2)
    tt = Tt - n * (Tt @ n); tt /= np.linalg.norm(tt); sg = 1.0 if np.cross(n, tt) @ Bt >= 0 else -1.0; TA[k] = tt; BI[k] = np.cross(n, tt) * sg
CI = F.ravel(); PVI = CI.copy(); PVI[2::3] = -PVI[2::3] - 1; first = {}
for c in range(len(CI)):
    f_, jj = divmod(c, 3); a, b = F[f_][jj], F[f_][(jj + 1) % 3]; first.setdefault((min(a, b), max(a, b)), c)
nc = len(CI); LN = g.one('LayerElementNormal'); LU = g.one('LayerElementUV')
put(g.one('Vertices'), 'd', V); put(g.one('PolygonVertexIndex'), 'i', PVI.astype(np.int32)); put(g.one('Edges'), 'i', np.array(sorted(first.values()), np.int32))
put(LN.one('Normals'), 'd', N.reshape(-1, 3)); put(LN.one('NormalsIndex'), 'i', np.arange(nc, dtype=np.int32)); put(LU.one('UV'), 'd', UV.reshape(-1, 2)); put(LU.one('UVIndex'), 'i', np.arange(nc, dtype=np.int32))
put(g.one('LayerElementTangent').one('Tangents'), 'd', TA.reshape(-1, 3))
put(g.one('LayerElementBinormal').one('Binormals'), 'd', BI.reshape(-1, 3))
put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.zeros(len(F), np.int32)); put(g.one('LayerElementMaterial').one('Materials'), 'i', np.array([SLOT[int(s)] for s in ZN], np.int32))
# names: model, geometry, the two materials (binary FBX name = b'<name>\x00\x01<Class>')
RENAME = {b'SM_W05_Counter': NAME.encode(), b'MI_W05_GreyWall': b'MI_W06_Industrial_Frame', b'MI_W05_GreyDark': b'MI_mat_0003'}
renamed = []
for n in objs.kids:
    if n.name in ('Model', 'Geometry', 'Material') and len(n.props) > 1:
        raw = F_.value(n.props[1]); nm, _, cls = raw.partition(b'\x00\x01')
        if nm in RENAME: n.props[1] = F_.string(RENAME[nm] + b'\x00\x01' + cls); renamed.append([n.name, nm.decode(), RENAME[nm].decode()])
data = F_.write_bytes(d); dst = os.path.join(OUT, 'fbx', NAME + '.fbx'); open(dst, 'wb').write(data)
# read back + checks
d2 = F_.read(dst); g2 = [n for n in [n for n in d2['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; V2 = arr(g2.one('Vertices')).reshape(-1, 3); assert np.abs(V2 - V).max() < 1e-9
c2 = (fnr ** 2).sum(1); ec = Counter(tuple(sorted((int(a), int(b)))) for t in F for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))); nonman = sum(1 for v_ in ec.values() if v_ != 2)
ue = L + V[:, [1, 0, 2]]
np.savez(os.path.join(OUT, 'rack_render.npz'), T=VU[F], zone=ZN, part=PART, Nc=N[..., [1, 0, 2]])
rep = dict(fbx='fbx/%s.fbx' % NAME, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), template=dict(path='candidate-counter-material-p0/fbx/SM_W06I_Counter.fbx', sha256=hashlib.sha256(open(TPL, 'rb').read()).hexdigest()),
           triangles=int(len(F)), byZone={z_: int((ZN == i).sum()) for i, z_ in enumerate(('dark', 'trim', 'metal', 'plate'))}, byPart={p: int((PART == p).sum()) for p in sorted(set(PART.tolist()))},
           renamed=renamed, mount=dict(locationUeCm=L.tolist(), xAxisUe=[1.0, 0, 0], yAxisUe=[0, 1.0, 0], zAxisUe=[0, 0, 1.0], rule='UE = location + (raw_y, raw_x, raw_z)'),
           ueBounds=[ue.min(0).round(3).tolist(), ue.max(0).round(3).tolist()], rawBounds=[V.min(0).round(3).tolist(), V.max(0).round(3).tolist()],
           checks=dict(nonManifoldEdges=nonman, templateWindingAgree=tplAgree, flippedToTemplate=int(flip.sum()), minCross2Cm4=float(c2.min()), ueDegenerateDropped=int((c2 < 1e-8).sum())),
           uv0=dict(dark=PATCHES['dark']['uv'], trim=PATCHES['top']['uv'], plate=PATCHES['plate']['uv'], metal=[0.5, 0.5], spread='5e-6 UV per cm around the patch centre'))
json.dump(rep, open(os.path.join(OUT, 'fbx-report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('R2_FBX_OK', rep['sha256'][:8], rep['triangles'], json.dumps(rep['checks']), json.dumps(rep['ueBounds']), json.dumps(renamed))
