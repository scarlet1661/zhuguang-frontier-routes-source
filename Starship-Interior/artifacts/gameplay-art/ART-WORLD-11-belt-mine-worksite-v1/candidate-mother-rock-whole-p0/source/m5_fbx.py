# 砾环右壁 N1-N3 model (Claude): private display FBX of the carved mother rock, written on the installed Foreground660 FBX (ca628594) as template:
# same raw frame (raw cm = site m [y, x, z] x 100), same two material nodes, same layer layout and winding convention.
#  - original faces (incl. faces the boolean split): UV0, corner normals, smoothing and slot carried from the template (interpolated)
#  - new faces: slot 0 MI_W13_RockMass (natural rock, as the design), flat normals, UV0 by the template's own box rule for slot 0
#    (site metres / 1260 on the two axes other than the dominant normal axis; rule verified on the template below)
# Usage: python m5_fbx.py <m3_out.npz> <out dir> <name>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
from collections import Counter
D = r'C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\drift'; sys.path.insert(0, D); import g1_scene as G
K = G.K; SRC = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Foreground660\SM_MineRock_Foreground.fbx'
R = np.load(sys.argv[1]); OUT = sys.argv[2]; NAME = sys.argv[3]; os.makedirs(OUT, exist_ok=True)
arr = lambda nd: K.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, K.array(t, np.asarray(a_).reshape(-1)))
d = K.read(SRC); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
# --- verify the slot-0 box rule on the template
V0 = np.asarray(arr(g.one('Vertices'))).reshape(-1, 3); P0 = np.asarray(arr(g.one('PolygonVertexIndex'))).copy(); P0[2::3] = -P0[2::3] - 1; T0 = P0.reshape(-1, 3)
LU0 = g.one('LayerElementUV'); UV0 = np.asarray(arr(LU0.one('UV'))).reshape(-1, 2)[np.asarray(arr(LU0.one('UVIndex')))].reshape(-1, 3, 2)
M0 = np.asarray(arr(g.one('LayerElementMaterial').one('Materials'))); Vs0 = V0[:, [1, 0, 2]] / 100
fn0 = np.cross(Vs0[T0[:, 1]] - Vs0[T0[:, 0]], Vs0[T0[:, 2]] - Vs0[T0[:, 0]]); KU = 1 / 1260.0
def box_uv(P, n):
    ax = np.argmax(np.abs(n)); pl = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]; return P[:, pl] * KU
s0 = np.flatnonzero(M0 == 0); err = np.array([np.abs(box_uv(Vs0[T0[k]], fn0[k]) - UV0[k]).max() for k in s0])
rule = dict(templateSlot0Tris=int(len(s0)), maxAbsUvError=float(err.max()), fracBelow1e5=float((err < 1e-5).mean())); print('box rule check', rule)
# --- carved mesh (site, outward winding) -> raw
V, F, M, UV, N, SM, CF = R['V'], R['F'], R['M'], R['UV'], R['N'], R['SM'], R['CF']
new = CF > 0; ns = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ns /= np.linalg.norm(ns, axis=1)[:, None]
UVs = UV.copy(); Nn = N.copy()
for k in np.flatnonzero(new): UVs[k] = box_uv(V[F[k]], ns[k]); Nn[k] = ns[k]
Nn /= np.linalg.norm(Nn, axis=2)[:, :, None]
slot = np.where(new, 0, M).astype(np.int32); smooth = np.where(new, 0, SM).astype(np.int32)
Vr = V[:, [1, 0, 2]] * 100.0; Fr = F[:, [0, 2, 1]]; UVr = UVs[:, [0, 2, 1]]; Nr = Nn[:, [0, 2, 1]][:, :, [1, 0, 2]]
# tangents / binormals from UV per face (raw frame)
TA = np.zeros((len(Fr), 3, 3)); BI = np.zeros((len(Fr), 3, 3))
for k, t in enumerate(Fr):
    Pr = Vr[t]; uv = UVr[k]; e1, e2 = Pr[1] - Pr[0], Pr[2] - Pr[0]; d1, d2 = uv[1] - uv[0], uv[2] - uv[0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]
    Tt, Bt = ((e1 * d2[1] - e2 * d1[1]) / r_, (e2 * d1[0] - e1 * d2[0]) / r_) if abs(r_) > 1e-18 else (e1, e2)
    for j in range(3):
        nn = Nr[k, j]; tt = Tt - nn * (Tt @ nn); tt /= max(np.linalg.norm(tt), 1e-12); sg = 1.0 if np.cross(nn, tt) @ Bt >= 0 else -1.0
        TA[k, j] = tt; BI[k, j] = np.cross(nn, tt) * sg
CI = Fr.ravel(); PVI = CI.copy(); PVI[2::3] = -PVI[2::3] - 1; first = {}
for c in range(len(CI)):
    f_, j = divmod(c, 3); a_, b_ = Fr[f_][j], Fr[f_][(j + 1) % 3]; first.setdefault((min(a_, b_), max(a_, b_)), c)
nc = len(CI); LN = g.one('LayerElementNormal'); LU = g.one('LayerElementUV')
put(g.one('Vertices'), 'd', Vr); put(g.one('PolygonVertexIndex'), 'i', PVI.astype(np.int32)); put(g.one('Edges'), 'i', np.array(sorted(first.values()), np.int32))
put(LN.one('Normals'), 'd', Nr.reshape(-1, 3)); put(LN.one('NormalsIndex'), 'i', np.arange(nc, dtype=np.int32))
put(LU.one('UV'), 'd', UVr.reshape(-1, 2)); put(LU.one('UVIndex'), 'i', np.arange(nc, dtype=np.int32))
put(g.one('LayerElementTangent').one('Tangents'), 'd', TA.reshape(-1, 3)); put(g.one('LayerElementBinormal').one('Binormals'), 'd', BI.reshape(-1, 3))
put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', smooth); put(g.one('LayerElementMaterial').one('Materials'), 'i', slot)
data = K.write_bytes(d); dst = os.path.join(OUT, NAME + '.fbx'); open(dst, 'wb').write(data)
# --- re-read and checks
T2 = G.loadfbx(dst); exp = V[F]
assert np.abs(np.sort(T2.reshape(-1, 3), 0) - np.sort(exp.reshape(-1, 3), 0)).max() < 1e-6, 'round trip'
cr = np.cross(Vr[Fr[:, 1]] - Vr[Fr[:, 0]], Vr[Fr[:, 2]] - Vr[Fr[:, 0]]); agree = float(((cr * Nr.mean(1)).sum(1) > 0).mean())
ec = Counter(tuple(sorted((int(a), int(b)))) for t in Fr for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))); nonman = sum(1 for v in ec.values() if v != 2)
# UV seam continuity on new faces: new faces sharing an edge with the same dominant axis share UVs exactly (box rule)
rep = dict(fbx=NAME + '.fbx', sha256=hashlib.sha256(data).hexdigest(), bytes=len(data),
           template=dict(path='Starship-Unreal-Lab/Automation/Evidence/Foreground660/SM_MineRock_Foreground.fbx', sha256=hashlib.sha256(open(SRC, 'rb').read()).hexdigest()),
           triangles=int(len(Fr)), vertices=int(len(Vr)), newFaces=int(new.sum()), slots=dict(rockMass=int((slot == 0).sum()), cutFace=int((slot == 1).sum())),
           boxRuleCheckOnTemplate=rule, checks=dict(nonManifoldEdges=nonman, windingMatchesNormals=round(agree, 4), minCross2Cm4=float((cr ** 2).sum(1).min()), ueDegenerate=int(((cr ** 2).sum(1) < 1e-8).sum()), roundTrip='ok'),
           rawBoundsCm=dict(min=Vr.min(0).round(3).tolist(), max=Vr.max(0).round(3).tolist()))
json.dump(rep, open(os.path.join(OUT, NAME + '-report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print(json.dumps(rep, indent=1))
np.savez(os.path.join(OUT, NAME + '_site.npz'), T=V[F], N=Nn, slot=slot, new=new)
