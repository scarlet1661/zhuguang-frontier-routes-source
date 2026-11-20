# Industrial port trade counter slot (Claude): private display FBX = raw edit of the installed SM_W06I_Counter (candidate-counter-material-p0,
# b8cc71d1). Faces of untouched shells keep every record; faces of the three cut shells that lie inside a source triangle keep that parent's
# material slot, smoothing, normal, tangent frame and (barycentric) UV0; new faces are flat:
#   support floor + rear fold -> slot 0 (MI_W06_Industrial_Hull) on the ochre patch (same flat atlas area as the cabinet panels);
#   lip remnant top, inner front fold, side flares, and anything else new -> slot 1 (MI_W06_Industrial_Frame) on the 'top' steel patch.
# Usage: python d2_fbx.py <built npz> <params.json> <out dir>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import c1_cam as C
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as F_
BLT, PRM, OUT = sys.argv[1:4]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); PR = json.load(open(PRM))
arr = lambda nd: F_.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F_.array(t, np.asarray(a_).reshape(-1)))
V0, T0, d, g = C.readfbx(C.CTR)
LU = g.one('LayerElementUV'); UV = arr(LU.one('UV')).reshape(-1, 2); UI = arr(LU.one('UVIndex'))
LN = g.one('LayerElementNormal'); NN = arr(LN.one('Normals')).reshape(-1, 3); NI = arr(LN.one('NormalsIndex'))
TA = arr(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3); BI = arr(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3)
SM = arr(g.one('LayerElementSmoothing').one('Smoothing')); MT = arr(g.one('LayerElementMaterial').one('Materials'))
z = np.load(BLT); V, F, SRC = z['V'].copy(), z['F'], z['SRC']
# snap boolean float32 drift back to source vertices
dd = np.linalg.norm(V[:, None] - V0[None], axis=2); j = dd.argmin(1); snap = dd[np.arange(len(V)), j] < 0.01; V[snap] = V0[j[snap]]
def bary(p, t):
    v0, v1, v2 = t; e1, e2, q = v1 - v0, v2 - v0, p - v0; d00, d01, d11, d20, d21 = e1 @ e1, e1 @ e2, e2 @ e2, q @ e1, q @ e2; den = d00 * d11 - d01 * d01
    b1 = (d11 * d20 - d01 * d21) / den; b2 = (d00 * d21 - d01 * d20) / den; return np.array([1 - b1 - b2, b1, b2])
n0 = np.cross(V0[T0[:, 1]] - V0[T0[:, 0]], V0[T0[:, 2]] - V0[T0[:, 0]]); n0 /= np.linalg.norm(n0, axis=1)[:, None]
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fa = np.linalg.norm(fn, axis=1); fn /= np.maximum(fa, 1e-12)[:, None]
TOPUV = np.array([0.990478515625, 1 - 0.441650390625 + 0.0]); TOPUV = np.array([0.9905, 0.4402]); OCHUV = np.array([0.6501, 0.9166])
ZF = PR['zFloor']; XR = PR['xFloorRear']
cls, parent = [], np.full(len(F), -1)
NUV, NNr, NTA, NBI, NSM, NMT = [], [], [], [], [], []
for k, f in enumerate(F):
    P = V[f]
    if SRC[k] >= 0:                                    # untouched shell: copy the source face verbatim (corner order checked)
        s = SRC[k]; assert np.array_equal(P, V0[T0[s]]); parent[k] = s; cls.append('kept')
        NUV.append(UV[UI[3 * s:3 * s + 3]]); NNr.append(NN[NI[3 * s:3 * s + 3]]); NTA.append(TA[3 * s:3 * s + 3]); NBI.append(BI[3 * s:3 * s + 3]); NSM.append(SM[s]); NMT.append(MT[s]); continue
    cen = P.mean(0); dist = np.abs(((cen - V0[T0[:, 0]]) * n0).sum(1)); best = None
    for i in np.argsort(dist)[:24]:
        if dist[i] > 0.01: break
        if n0[i] @ fn[k] < 0.999: continue
        if bary(cen, V0[T0[i]]).min() > -1e-5: best = i; break
    if best is not None:
        parent[k] = best; cls.append('inside-parent'); w = np.array([np.clip(bary(p, V0[T0[best]]), 0, 1) for p in P]); w /= w.sum(1, keepdims=True)
        NUV.append(w @ UV[UI[3 * best:3 * best + 3]]); NNr.append(np.repeat(NN[NI[3 * best]][None], 3, 0)); NTA.append(np.repeat(TA[3 * best][None], 3, 0)); NBI.append(np.repeat(BI[3 * best][None], 3, 0))
        NSM.append(SM[best]); NMT.append(MT[best]); continue
    floor = abs(fn[k] @ [0, 0, 1] - 1) < 1e-4 and np.abs(P[:, 2] - ZF).max() < 0.02
    rear = abs(fn[k] @ np.array([-1, 0, 1]) / np.sqrt(2) - 1) < 1e-4 and P[:, 0].min() >= XR - 0.02
    c = 'support' if (floor or rear) else 'fold'; cls.append(c)
    q = np.cross(fn[k], [0, 0, 1.0] if abs(fn[k][2]) < 0.9 else [1.0, 0, 0]); q /= np.linalg.norm(q); w2 = np.cross(fn[k], q)
    centre, slot = (OCHUV, 0) if c == 'support' else (TOPUV, 1)
    uv = centre + np.stack([P @ q, P @ w2], 1) * 2.0e-5; uv -= (np.stack([P @ q, P @ w2], 1).mean(0) * 2.0e-5)   # <= 1 texel spread on a flat patch
    NUV.append(uv); NNr.append(np.repeat(fn[k][None], 3, 0))
    e1, e2 = P[1] - P[0], P[2] - P[0]; d1, d2 = uv[1] - uv[0], uv[2] - uv[0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]
    Tt, Bt = ((e1 * d2[1] - e2 * d1[1]) / r_, (e2 * d1[0] - e1 * d2[0]) / r_) if abs(r_) > 1e-18 else (e1, e2)
    tt = Tt - fn[k] * (Tt @ fn[k]); tt /= np.linalg.norm(tt); sg = 1.0 if np.cross(fn[k], tt) @ Bt >= 0 else -1.0
    NTA.append(np.repeat(tt[None], 3, 0)); NBI.append(np.repeat((np.cross(fn[k], tt) * sg)[None], 3, 0)); NSM.append(0); NMT.append(slot)
cls = np.array(cls); NUV = np.array(NUV); NNr = np.array(NNr); NTA = np.array(NTA); NBI = np.array(NBI)
# winding vs normals (source convention)
cr = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); agree = float(((cr * NNr.mean(1)).sum(1) > 0).mean())
CI = F.ravel(); PVI = CI.copy(); PVI[2::3] = -PVI[2::3] - 1; first = {}
for c in range(len(CI)):
    f_, jj = divmod(c, 3); a, b = F[f_][jj], F[f_][(jj + 1) % 3]; first.setdefault((min(a, b), max(a, b)), c)
nc = len(CI)
put(g.one('Vertices'), 'd', V); put(g.one('PolygonVertexIndex'), 'i', PVI.astype(np.int32)); put(g.one('Edges'), 'i', np.array(sorted(first.values()), np.int32))
put(LN.one('Normals'), 'd', NNr.reshape(-1, 3)); put(LN.one('NormalsIndex'), 'i', np.arange(nc, dtype=np.int32)); put(LU.one('UV'), 'd', NUV.reshape(-1, 2)); put(LU.one('UVIndex'), 'i', np.arange(nc, dtype=np.int32))
put(g.one('LayerElementTangent').one('Tangents'), 'd', NTA.reshape(-1, 3)); put(g.one('LayerElementBinormal').one('Binormals'), 'd', NBI.reshape(-1, 3))
put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.array(NSM, np.int32)); put(g.one('LayerElementMaterial').one('Materials'), 'i', np.array(NMT, np.int32))
NAME = 'SM_W06I_CounterHandoff'; data = F_.write_bytes(d); dst = os.path.join(OUT, 'fbx', NAME + '.fbx'); open(dst, 'wb').write(data)
V2, T2, _, _ = C.readfbx(dst); assert np.abs(V2 - V).max() < 1e-9
c2 = (cr ** 2).sum(1); ec = Counter(tuple(sorted((int(a), int(b)))) for t in F for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))); nonman = sum(1 for v_ in ec.values() if v_ != 2)
a_ = F_.read(C.CTR); b_ = F_.read(dst); diff = []
def walk(x, y, path):
    if x.name != y.name or len(x.kids) != len(y.kids): diff.append(path + '/' + x.name + ':structure'); return
    if len(x.props) != len(y.props) or any(not np.array_equal(np.asarray(F_.value(p_)), np.asarray(F_.value(q_))) for p_, q_ in zip(x.props, y.props)): diff.append(path + '/' + x.name)
    for cx_, cy_ in zip(x.kids, y.kids): walk(cx_, cy_, path + '/' + x.name)
for x, y in zip(a_['top'], b_['top']): walk(x, y, '')
cutsrc = sorted(set(range(len(T0))) - set(SRC[SRC >= 0].tolist()))
np.savez(os.path.join(OUT, 'counter_after_raw.npz'), V=V, F=F, cls=cls, slot=np.array(NMT), uv=NUV, n=NNr)
rep = dict(fbx='fbx/%s.fbx' % NAME, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), source=dict(path='candidate-counter-material-p0/fbx/SM_W06I_Counter.fbx', sha256=hashlib.sha256(open(C.CTR, 'rb').read()).hexdigest()),
           params=PR, triangles=dict(before=int(len(T0)), after=int(len(F)), keptVerbatim=int((cls == 'kept').sum()), insideParent=int((cls == 'inside-parent').sum()),
                                     newSupport=int((cls == 'support').sum()), newFold=int((cls == 'fold').sum())),
           sourceFacesReplaced=cutsrc, shellsCut=['lower slab x -39..38.5 z 95.5-100.3', 'front lip x -47..-40 z 96.5-105', 'top slab x -40.4..35.4 z 99.2-104.4'],
           checks=dict(nonManifoldEdges=nonman, windingAgreesWithNormals=round(agree, 4), minCross2Cm4=float(c2.min()), ueDegenerateDropped=int((c2 < 1e-8).sum()), snapped='%d/%d' % (int(snap.sum()), len(V))),
           changedRecords=sorted(set(diff)))
json.dump(rep, open(os.path.join(OUT, 'fbx-report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(rep['sha256'][:8], json.dumps(rep['triangles']), json.dumps(rep['checks']), 'replaced src', len(cutsrc))
