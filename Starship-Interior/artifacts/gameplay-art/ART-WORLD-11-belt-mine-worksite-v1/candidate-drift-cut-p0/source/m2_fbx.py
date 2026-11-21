# 砾环 drift cut faces (Claude): private display FBX written on the installed mother-rock FBX as template (Foreground660 SM_MineRock_Foreground,
# ca628594): same two material slots (0 MI_W13_RockMass -> MI_CavernNaturalPhoto, 1 MI_W11_CutFace -> MI_CavernCut), same raw frame
# (raw cm = site m [y, x, z] x 100, row at the origin with identity axes as foundation574/rock00) and the template's winding / normal convention.
# UV0 at the template's own densities: cut faces 0.0625 / m (16 m tile), rock mass 0.0008 / m. Flat normals, tangents from UV.
# Usage: python m2_fbx.py <slabs npz> <out dir>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import g1_scene as G
K = G.K; SRC = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Foreground660\SM_MineRock_Foreground.fbx'
NPZ, OUT = sys.argv[1:3]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
arr = lambda nd: K.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, K.array(t, np.asarray(a_).reshape(-1)))
d = K.read(SRC); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
# template convention: sign of (raw cross . raw normal)
V0 = np.asarray(arr(g.one('Vertices'))).reshape(-1, 3); P0 = np.asarray(arr(g.one('PolygonVertexIndex'))).copy(); P0[2::3] = -P0[2::3] - 1; T0 = P0.reshape(-1, 3)
LN = g.one('LayerElementNormal'); N0 = np.asarray(arr(LN.one('Normals'))).reshape(-1, 3); NI0 = None
for k in LN.kids:
    if k.name == 'NormalsIndex': NI0 = np.asarray(arr(k))
NC0 = (N0[NI0] if NI0 is not None else N0).reshape(-1, 3, 3).mean(1)
conv = np.sign((np.cross(V0[T0[:, 1]] - V0[T0[:, 0]], V0[T0[:, 2]] - V0[T0[:, 0]]) * NC0).sum(1)).mean()
print('template winding.normal sign', round(float(conv), 3))
z = np.load(NPZ); Vs, Fs, CLS, PART = z['V'], z['F'], z['CLS'], z['PART']        # site m, outward winding
Vr = Vs[:, [1, 0, 2]] * 100.0                                                      # raw cm (x/y swap = mirror)
ns = np.cross(Vs[Fs[:, 1]] - Vs[Fs[:, 0]], Vs[Fs[:, 2]] - Vs[Fs[:, 0]]); ns /= np.linalg.norm(ns, axis=1)[:, None]      # outward, site
nr = ns[:, [1, 0, 2]]                                                              # outward, raw
Fr = Fs.copy(); cr = np.cross(Vr[Fr[:, 1]] - Vr[Fr[:, 0]], Vr[Fr[:, 2]] - Vr[Fr[:, 0]])
flip = np.sign((cr * nr).sum(1)) != np.sign(conv); Fr[flip] = Fr[flip][:, [0, 2, 1]]
slot = np.where(np.isin(CLS, [0, 4]), 1, 0)                                        # front / cap -> cut face
UV = np.zeros((len(Fr), 3, 2)); TA = np.zeros((len(Fr), 3, 3)); BI = np.zeros((len(Fr), 3, 3))
for k, t in enumerate(Fr):
    P = Vs[t]; n = ns[k]
    if slot[k] == 1 and abs(n[2]) < 0.8:
        h = np.cross([0, 0, 1.0], n); h /= np.linalg.norm(h); uv = np.stack([P @ h, P[:, 2]], 1) * 0.0625
    else:
        a = np.abs(n); ax = int(np.argmax(a)); pl = [i for i in range(3) if i != ax]; uv = P[:, pl] * (0.0625 if slot[k] == 1 else 0.0008)
    UV[k] = uv; Pr = Vr[t]; e1, e2 = Pr[1] - Pr[0], Pr[2] - Pr[0]; d1, d2 = uv[1] - uv[0], uv[2] - uv[0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]
    Tt, Bt = ((e1 * d2[1] - e2 * d1[1]) / r_, (e2 * d1[0] - e1 * d2[0]) / r_) if abs(r_) > 1e-18 else (e1, e2)
    nn = nr[k]; tt = Tt - nn * (Tt @ nn); tt /= max(np.linalg.norm(tt), 1e-12); sg = 1.0 if np.cross(nn, tt) @ Bt >= 0 else -1.0
    TA[k] = tt; BI[k] = np.cross(nn, tt) * sg
CI = Fr.ravel(); PVI = CI.copy(); PVI[2::3] = -PVI[2::3] - 1; first = {}
for c in range(len(CI)):
    f_, j = divmod(c, 3); a_, b_ = Fr[f_][j], Fr[f_][(j + 1) % 3]; first.setdefault((min(a_, b_), max(a_, b_)), c)
nc = len(CI); NC = np.repeat(nr[:, None], 3, 1)
put(g.one('Vertices'), 'd', Vr); put(g.one('PolygonVertexIndex'), 'i', PVI.astype(np.int32)); put(g.one('Edges'), 'i', np.array(sorted(first.values()), np.int32))
put(LN.one('Normals'), 'd', NC.reshape(-1, 3))
if NI0 is not None: put(LN.one('NormalsIndex'), 'i', np.arange(nc, dtype=np.int32))
LU = g.one('LayerElementUV'); put(LU.one('UV'), 'd', UV.reshape(-1, 2)); put(LU.one('UVIndex'), 'i', np.arange(nc, dtype=np.int32))
put(g.one('LayerElementTangent').one('Tangents'), 'd', TA.reshape(-1, 3)); put(g.one('LayerElementBinormal').one('Binormals'), 'd', BI.reshape(-1, 3))
put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.zeros(len(Fr), np.int32)); put(g.one('LayerElementMaterial').one('Materials'), 'i', slot.astype(np.int32))
NAME = 'SM_MineDriftCut717'; data = K.write_bytes(d); dst = os.path.join(OUT, 'fbx', NAME + '.fbx'); open(dst, 'wb').write(data)
# re-read + checks
T2 = G.loadfbx(dst); assert np.abs(np.sort(T2.reshape(-1, 3), 0) - np.sort(Vs[Fs].reshape(-1, 3), 0)).max() < 1e-6
c2 = (cr ** 2).sum(1); ec = Counter(tuple(sorted((int(a), int(b)))) for t in Fr for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))); nonman = sum(1 for v in ec.values() if v != 2)
agree = float(((np.cross(Vr[Fr[:, 1]] - Vr[Fr[:, 0]], Vr[Fr[:, 2]] - Vr[Fr[:, 0]]) * nr).sum(1) * conv > 0).mean())
np.savez(os.path.join(OUT, 'final_site.npz'), T=Vs[Fs], N=ns, slot=slot, part=PART, cls=CLS)
rep = dict(fbx='fbx/%s.fbx' % NAME, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), template=dict(path='Automation/Evidence/Foreground660/SM_MineRock_Foreground.fbx', sha256=hashlib.sha256(open(SRC, 'rb').read()).hexdigest(), note='structure / slots / raw frame only; its geometry is replaced'),
           triangles=int(len(Fr)), parts=dict(shoulder=int((PART == 0).sum()), backwall=int((PART == 1).sum())), slots=dict(cutFace=int((slot == 1).sum()), rockMass=int((slot == 0).sum())),
           checks=dict(nonManifoldEdges=nonman, windingMatchesTemplateConvention=round(agree, 4), minCross2Cm4=float(c2.min()), ueDegenerateDropped=int((c2 < 1e-8).sum()), roundTrip='ok'),
           uv=dict(cutFacePerMetre=0.0625, rockMassPerMetre=0.0008))
json.dump(rep, open(os.path.join(OUT, 'fbx-report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print(rep['sha256'][:8], json.dumps(rep['checks']), rep['slots'])
