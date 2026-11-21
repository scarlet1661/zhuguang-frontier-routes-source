# MAIN716 berth-door frame (Claude): industrial-port private 004 display FBX = raw edit of SM_W05_Spine_Walls (staging-p0, af04223a).
# One material slot (MI_W05_GreyWall), smoothing 1 as the source. Faces inside a source triangle keep its normal / tangent frame and
# barycentric UV0; new faces are flat with the source's own world-aligned UV rule (u, v = raw coordinates x 0.0025 / cm on the dominant
# plane; 45 deg reveal faces: u = arc length along the horizontal tangent, v = z), tangents from UV.
# Usage: python f2_fbx.py <built npz> <params.json> <out dir>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import f_common as C
F_ = C.F_; BLT, PRM, OUT = sys.argv[1:4]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); PR = json.load(open(PRM))
arr = lambda nd: F_.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F_.array(t, np.asarray(a_).reshape(-1)))
V0, T0, d, g = C.readfbx(C.SRC['004'])
LU = g.one('LayerElementUV'); UV = arr(LU.one('UV')).reshape(-1, 2); UI = arr(LU.one('UVIndex'))
LN = g.one('LayerElementNormal'); NN = arr(LN.one('Normals')).reshape(-1, 3)
NImap = g.one('LayerElementNormal'); NIdx = None
for k in LN.kids:
    if k.name == 'NormalsIndex': NIdx = arr(k)
NC0 = NN[NIdx] if NIdx is not None else NN
TA = arr(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3); BI = arr(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3)
SM = arr(g.one('LayerElementSmoothing').one('Smoothing')); LM = g.one('LayerElementMaterial'); MT = arr(LM.one('Materials')); MAPM = F_.value(LM.one('MappingInformationType').props[0])
z = np.load(BLT); V, F = z['V'].copy(), z['F']
dd = np.linalg.norm(V[:, None] - V0[None], axis=2); j = dd.argmin(1); snap = dd[np.arange(len(V)), j] < 0.01; V[snap] = V0[j[snap]]
def bary(p, t):
    v0, v1, v2 = t; e1, e2, q = v1 - v0, v2 - v0, p - v0; d00, d01, d11, d20, d21 = e1 @ e1, e1 @ e2, e2 @ e2, q @ e1, q @ e2; den = d00 * d11 - d01 * d01
    b1 = (d11 * d20 - d01 * d21) / den; b2 = (d00 * d21 - d01 * d20) / den; return np.array([1 - b1 - b2, b1, b2])
n0 = np.cross(V0[T0[:, 1]] - V0[T0[:, 0]], V0[T0[:, 2]] - V0[T0[:, 0]]); n0 /= np.linalg.norm(n0, axis=1)[:, None]
cr = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn = cr / np.maximum(np.linalg.norm(cr, axis=1), 1e-12)[:, None]
# source winding vs stored normals (sign) so new flat normals follow the same convention
s0 = np.sign((np.cross(V0[T0[:, 1]] - V0[T0[:, 0]], V0[T0[:, 2]] - V0[T0[:, 0]]) * NC0.reshape(-1, 3, 3).mean(1)).sum(1)).mean()
D = 0.0025
cls, NUV, NNr, NTA, NBI = [], [], [], [], []
for k, f in enumerate(F):
    P = V[f]; cen = P.mean(0); dist = np.abs(((cen - V0[T0[:, 0]]) * n0).sum(1)); best = None
    for i in np.argsort(dist)[:16]:
        if dist[i] > 0.01: break
        if abs(n0[i] @ fn[k]) < 0.999: continue
        if bary(cen, V0[T0[i]]).min() > -1e-5: best = i; break
    if best is not None:
        w = np.array([np.clip(bary(p, V0[T0[best]]), 0, 1) for p in P]); w /= w.sum(1, keepdims=True); cls.append('inside-parent')
        NUV.append(w @ UV[UI[3 * best:3 * best + 3]]); NNr.append(np.repeat(NC0.reshape(-1, 3, 3)[best].mean(0)[None], 3, 0)); NTA.append(np.repeat(TA[3 * best][None], 3, 0)); NBI.append(np.repeat(BI[3 * best][None], 3, 0)); continue
    n = fn[k] * s0; a = np.abs(n)
    if a[2] > 0.9: uv = P[:, [0, 1]] * D
    elif a[0] > 0.9: uv = P[:, [1, 2]] * D
    elif a[1] > 0.9: uv = P[:, [0, 2]] * D
    else:
        h = np.cross([0, 0, 1.0], n); h /= np.linalg.norm(h); uv = np.stack([P @ h, P[:, 2]], 1) * D
    cls.append('new'); NUV.append(uv); NNr.append(np.repeat(n[None], 3, 0))
    e1, e2 = P[1] - P[0], P[2] - P[0]; d1, d2 = uv[1] - uv[0], uv[2] - uv[0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]
    Tt, Bt = ((e1 * d2[1] - e2 * d1[1]) / r_, (e2 * d1[0] - e1 * d2[0]) / r_) if abs(r_) > 1e-18 else (e1, e2)
    tt = Tt - n * (Tt @ n); tt /= np.linalg.norm(tt); sg = 1.0 if np.cross(n, tt) @ Bt >= 0 else -1.0
    NTA.append(np.repeat(tt[None], 3, 0)); NBI.append(np.repeat((np.cross(n, tt) * sg)[None], 3, 0))
cls = np.array(cls); NUV = np.array(NUV); NNr = np.array(NNr); NTA = np.array(NTA); NBI = np.array(NBI)
agree = float(((cr * NNr.mean(1)).sum(1) * s0 > 0).mean())
CI = F.ravel(); PVI = CI.copy(); PVI[2::3] = -PVI[2::3] - 1; first = {}
for c in range(len(CI)):
    f_, jj = divmod(c, 3); a_, b_ = F[f_][jj], F[f_][(jj + 1) % 3]; first.setdefault((min(a_, b_), max(a_, b_)), c)
nc = len(CI)
put(g.one('Vertices'), 'd', V); put(g.one('PolygonVertexIndex'), 'i', PVI.astype(np.int32)); put(g.one('Edges'), 'i', np.array(sorted(first.values()), np.int32))
put(LN.one('Normals'), 'd', NNr.reshape(-1, 3))
if NIdx is not None: put(LN.one('NormalsIndex'), 'i', np.arange(nc, dtype=np.int32))
put(LU.one('UV'), 'd', NUV.reshape(-1, 2)); put(LU.one('UVIndex'), 'i', np.arange(nc, dtype=np.int32))
put(g.one('LayerElementTangent').one('Tangents'), 'd', NTA.reshape(-1, 3)); put(g.one('LayerElementBinormal').one('Binormals'), 'd', NBI.reshape(-1, 3))
put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.ones(len(F), np.int32))
if b'ByPolygon' == MAPM.split(b'\x00')[0] if isinstance(MAPM, bytes) else MAPM == 'ByPolygon': put(LM.one('Materials'), 'i', np.zeros(len(F), np.int32))
NAME = 'SM_W06I_SpineWallsFrame'; data = F_.write_bytes(d); dst = os.path.join(OUT, 'fbx', NAME + '.fbx'); open(dst, 'wb').write(data)
V2, T2, _, _ = C.readfbx(dst); assert np.abs(V2 - V).max() < 1e-9
c2 = (cr ** 2).sum(1); ec = Counter(tuple(sorted((int(a), int(b)))) for t in F for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))); nonman = sum(1 for v_ in ec.values() if v_ != 2)
a_ = F_.read(C.SRC['004']); b_ = F_.read(dst); diff = []
def walk(x, y, path):
    if x.name != y.name or len(x.kids) != len(y.kids): diff.append(path + '/' + x.name + ':structure'); return
    if len(x.props) != len(y.props) or any(not np.array_equal(np.asarray(F_.value(p_)), np.asarray(F_.value(q_))) for p_, q_ in zip(x.props, y.props)): diff.append(path + '/' + x.name)
    for cx_, cy_ in zip(x.kids, y.kids): walk(cx_, cy_, path + '/' + x.name)
for x, y in zip(a_['top'], b_['top']): walk(x, y, '')
np.savez(os.path.join(OUT, 'after_raw.npz'), V=V, F=F, cls=cls, n=NNr)
# clearance check in station cm: nothing inside |x| < 200 below z 135.5 for y in the doorway (9850..9950)
r = C.rows(); Pue = C.to_ue(V, r['004'])
samp = []
for t in F:
    q = Pue[t]
    for a1 in np.linspace(0, 1, 7):
        for b1 in np.linspace(0, 1 - a1, 7): samp.append(q[0] + (q[1] - q[0]) * a1 + (q[2] - q[0]) * b1)
samp = np.array(samp); door = (samp[:, 1] > 9850) & (samp[:, 1] < 9950)
intr = door & (np.abs(samp[:, 0]) < 200 - 1e-3) & (samp[:, 2] < 135.5 - 1e-3) & (samp[:, 2] > -165 + 1e-3)
sign = (samp[:, 0] > -62) & (samp[:, 0] < 62) & (samp[:, 1] > 9902) & (samp[:, 2] > 168)
rep = dict(fbx='fbx/%s.fbx' % NAME, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), source=dict(path='ART-WORLD-05-station-interior-v1/staging-p0/fbx/SM_W05_Spine_Walls.fbx', sha256=hashlib.sha256(open(C.SRC['004'], 'rb').read()).hexdigest()),
           params=PR, triangles=dict(before=int(len(T0)), after=int(len(F)), insideSourceFaces=int((cls == 'inside-parent').sum()), new=int((cls == 'new').sum())),
           checks=dict(nonManifoldEdges=nonman, windingAgreesWithNormals=round(agree, 4), minCross2Cm4=float(c2.min()), ueDegenerateDropped=int((c2 < 1e-8).sum()), snapped='%d/%d' % (int(snap.sum()), len(V)),
                       passageIntrusionSamples=int(intr.sum()), signVolumeSamples=int(sign.sum()), frameBoundsStationCm=[Pue.min(0).round(2).tolist(), Pue.max(0).round(2).tolist()]),
           changedRecords=sorted(set(diff)))
json.dump(rep, open(os.path.join(OUT, 'fbx-report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(rep['sha256'][:8], json.dumps(rep['triangles']), json.dumps(rep['checks']))
