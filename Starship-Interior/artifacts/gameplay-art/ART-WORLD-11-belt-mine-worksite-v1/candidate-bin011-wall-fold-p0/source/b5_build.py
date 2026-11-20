# 砾环 011 bin wall fold (Claude): 011-only display FBX = raw edit of the installed OreBin611 FBX (candidate-ore-bin-roof-p0, 7a4c194e).
# Only the -45 deg wall facet (FBX faces 115 / 116) is re-triangulated: a wide shallow pressed stiffener (trapezoid recess with mitred
# slopes) inside the facet; facet corners, outline, every other face and record unchanged.
#   facet frame: s along the facet from corner A (az -30) to B (az -60), z = site height; inward = -n.
#   outer outline (fold-in lines)  s in [S0, W-S0], z in [Z0, Z3];  inner flat (recess)  s in [S1, W-S1], z in [Z1, Z2];  depth D.
# Attributes: UV0 = the facet's own affine map of (s, z) (texture continues through the fold); normals = facet's interpolated (cylindrical)
# corner normal + the face's geometric deviation from the facet plane (flat parts identical to before, slopes tilted); tangents from UV.
# Usage: python b5_build.py <params.json> <out dir>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as F_
SRC = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-11-belt-mine-worksite-v1\candidate-ore-bin-roof-p0\fbx\SM_W04_Mine_OreBin.fbx'
PR = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
arr = lambda nd: F_.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F_.array(t, np.asarray(a_).reshape(-1)))
d = F_.read(SRC); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
V = arr(g.one('Vertices')).reshape(-1, 3); P = arr(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1; T = P.reshape(-1, 3)
LU = g.one('LayerElementUV'); UV = arr(LU.one('UV')).reshape(-1, 2); UI = arr(LU.one('UVIndex')).copy()
LN = g.one('LayerElementNormal'); NN = arr(LN.one('Normals')).reshape(-1, 3); NI = arr(LN.one('NormalsIndex')).copy()
TA = arr(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3).copy(); BI = arr(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3).copy()
SM = arr(g.one('LayerElementSmoothing').one('Smoothing')).copy(); MT = arr(g.one('LayerElementMaterial').one('Materials')).copy()
FACES = [115, 116]
# facet corners (raw cm): A = (-500, 866), B = (-866, 500); z raw 520..2820 (site z = raw/100 - 2.15)
_fv = np.unique(V[T[FACES]].reshape(-1, 3), axis=0); A = _fv[np.argmin(np.abs(_fv[:, 0] + 500))][:2]; B_ = _fv[np.argmin(np.abs(_fv[:, 0] + 866))][:2]
W = np.linalg.norm(B_ - A); tq = (B_ - A) / W
nA, nB = np.array([-0.5, 0.866, 0.0]), np.array([-0.866, 0.5, 0.0])
cid = {}
for f in FACES:
    for j in range(3):
        c = 3 * f + j; p = V[T[f, j]]; key = (round(float(np.dot(p[:2] - A, tq)), 1), round(float(p[2]), 1)); cid[key] = (UV[UI[c]].copy(), NN[NI[c]].copy())
uA, uB = cid[(0.0, 520.0)][0][0], cid[(round(W, 1), 520.0)][0][0]; v0, v1 = cid[(0.0, 520.0)][0][1], cid[(0.0, 2820.0)][0][1]
fn0 = np.cross(np.append(tq, 0), [0, 0, 1.0]); fn0 = fn0 if np.dot(fn0[:2], (A + B_) / 2) > 0 else -fn0         # outward facet normal (raw)
def zraw(zsite): return (zsite + 2.15) * 100.0
def pt(s, z, dep=0.0): q = A + tq * s; return np.array([q[0], q[1], z]) - fn0 * dep
def uvof(s, z): return np.array([uA + (uB - uA) * s / W, v0 + (v1 - v0) * (z - 520.0) / 2300.0])
def ncyl(s): n = nA * (1 - s / W) + nB * (s / W); return n / np.linalg.norm(n)
S0, S1 = PR['s0'] * 100, PR['s1'] * 100; Z0, Z1, Z2, Z3 = [zraw(PR[k]) for k in ('z0', 'z1', 'z2', 'z3')]; D = PR['depth'] * 100
assert 0 < S0 < S1 < W / 2 and 520 < Z0 < Z1 < Z2 < Z3 < 2820
# polygons (in (s, z, depth) facet coords), each listed counter-clockwise seen from outside
c4 = lambda s, z: (s, z)
corners = dict(A0=(0, 520), B0=(W, 520), B1=(W, 2820), A1=(0, 2820))
o = dict(LL=(S0, Z0), LR=(W - S0, Z0), UR=(W - S0, Z3), UL=(S0, Z3))
i_ = dict(LL=(S1, Z1), LR=(W - S1, Z1), UR=(W - S1, Z2), UL=(S1, Z2))
tris = []
# outer frame (depth 0): facet rectangle minus the outer outline, 8 triangles
fr = [('A0', 'B0', 'oLL'), ('B0', 'oLR', 'oLL'), ('B0', 'B1', 'oLR'), ('B1', 'oUR', 'oLR'), ('B1', 'A1', 'oUR'), ('A1', 'oUL', 'oUR'), ('A1', 'A0', 'oUL'), ('A0', 'oLL', 'oUL')]
for t in fr: tris.append(('frame', t))
for side, (a, b) in dict(bottom=('LL', 'LR'), right=('LR', 'UR'), top=('UR', 'UL'), left=('UL', 'LL')).items():
    tris.append(('slope_' + side, ('o' + a, 'o' + b, 'i' + b))); tris.append(('slope_' + side, ('o' + a, 'i' + b, 'i' + a)))
tris.append(('recess', ('iLL', 'iLR', 'iUR'))); tris.append(('recess', ('iLL', 'iUR', 'iUL')))
def sz(name):
    if name in corners: s, z = corners[name]; return s, z, 0.0
    if name[0] == 'o': s, z = o[name[1:]]; return s, z, 0.0
    s, z = i_[name[1:]]; return s, z, D
# orientation: facet coords (s right-to-left seen from outside?) -> fix winding against the outward facet normal
newV = {}; base = len(V); addV = []
def vidx(name):
    if name in ('A0', 'B0', 'B1', 'A1'):
        s, z, _ = sz(name); p = pt(s, z); j = int(np.argmin(np.linalg.norm(V - p, axis=1))); assert np.linalg.norm(V[j] - p) < 1e-3, name; return j
    if name not in newV: s, z, dp = sz(name); newV[name] = base + len(addV); addV.append(pt(s, z, dp))
    return newV[name]
Vn = None; faces = []
for kind, t in tris:
    ids = [vidx(nm) for nm in t]; faces.append((kind, t, ids))
Vn = np.vstack([V, np.array(addV)])
# winding: same sense as the replaced faces (cross . outward facet normal sign)
ref = np.sign(np.dot(np.cross(V[T[116, 1]] - V[T[116, 0]], V[T[116, 2]] - V[T[116, 0]]), fn0))
NEWT, KIND, NC, UC = [], [], [], []
for kind, t, ids in faces:
    c = np.cross(Vn[ids[1]] - Vn[ids[0]], Vn[ids[2]] - Vn[ids[0]])
    if np.sign(np.dot(c, fn0)) != ref: ids = [ids[0], ids[2], ids[1]]; t = (t[0], t[2], t[1])
    gn = np.cross(Vn[ids[1]] - Vn[ids[0]], Vn[ids[2]] - Vn[ids[0]]); gn = gn / np.linalg.norm(gn) * (1 if np.dot(gn, fn0) > 0 else -1)   # outward geometric normal
    dev = gn - fn0
    ncs, ucs = [], []
    for nm in t:
        s, z, _ = sz(nm)
        if nm in corners: n = (cid[(round(float(s), 1), round(float(z), 1))][1]); n = n + dev       # original corner normal (exact for frame faces: dev = 0)
        else: n = ncyl(s) + dev
        ncs.append(n / np.linalg.norm(n)); ucs.append(uvof(s, z))
    NEWT.append(ids); KIND.append(kind); NC.append(ncs); UC.append(ucs)
NEWT = np.array(NEWT); NC = np.array(NC); UC = np.array(UC)
# assemble: faces 115,116 slots get the first two new faces; the rest appended
order = list(range(len(T))); Tn = T.copy().tolist(); slot = {115: 0, 116: 1}
for f, k in slot.items(): Tn[f] = NEWT[k].tolist()
Tn += NEWT[2:].tolist(); Tn = np.array(Tn)
newfaces = {115: 0, 116: 1}; newfaces.update({len(T) + i: 2 + i for i in range(len(NEWT) - 2)})
nUV, nN = UV.copy(), NN.copy(); UIn = np.concatenate([UI, np.zeros(3 * (len(NEWT) - 2), UI.dtype)]); NIn = np.concatenate([NI, np.zeros(3 * (len(NEWT) - 2), NI.dtype)])
TAn = np.vstack([TA, np.zeros((3 * (len(NEWT) - 2), 3))]); BIn = np.vstack([BI, np.zeros((3 * (len(NEWT) - 2), 3))])
SMn = np.concatenate([SM, np.ones(len(NEWT) - 2, SM.dtype)]); MTn = np.concatenate([MT, np.zeros(len(NEWT) - 2, MT.dtype)])
addUV, addN = [], []
for f, k in newfaces.items():
    p = Vn[Tn[f]]; e1, e2 = p[1] - p[0], p[2] - p[0]; d1, d2 = UC[k][1] - UC[k][0], UC[k][2] - UC[k][0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]
    Tt, Bt = ((e1 * d2[1] - e2 * d1[1]) / r_, (e2 * d1[0] - e1 * d2[0]) / r_)
    for j in range(3):
        c = 3 * f + j; UIn[c] = len(UV) + len(addUV); addUV.append(UC[k][j]); NIn[c] = len(NN) + len(addN); addN.append(NC[k][j])
        nn = NC[k][j]; tt = Tt - nn * (Tt @ nn); tt /= np.linalg.norm(tt); sg = 1.0 if np.cross(nn, tt) @ Bt >= 0 else -1.0; TAn[c] = tt; BIn[c] = np.cross(nn, tt) * sg
    SMn[f] = SM[115]; MTn[f] = MT[115]
nUV = np.vstack([UV, np.array(addUV)]); nN = np.vstack([NN, np.array(addN)])
# check: our tangent construction reproduces the stored frame of an untouched wall face (113)
f = 113; p = V[T[f]]; uv = UV[UI[3 * f:3 * f + 3]]; e1, e2 = p[1] - p[0], p[2] - p[0]; d1, d2 = uv[1] - uv[0], uv[2] - uv[0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]
Tt = (e1 * d2[1] - e2 * d1[1]) / r_; nn = NN[NI[3 * f]]; tt = Tt - nn * (Tt @ nn); tt /= np.linalg.norm(tt); tanCheck = float(np.abs(tt - TA[3 * f]).max())
CI = Tn.ravel(); PVI = CI.copy(); PVI[2::3] = -PVI[2::3] - 1; first = {}
for c in range(len(CI)):
    f_, j = divmod(c, 3); a, b = Tn[f_][j], Tn[f_][(j + 1) % 3]; first.setdefault((min(a, b), max(a, b)), c)
put(g.one('Vertices'), 'd', Vn); put(g.one('PolygonVertexIndex'), 'i', PVI.astype(np.int32)); put(g.one('Edges'), 'i', np.array(sorted(first.values()), np.int32))
put(LN.one('Normals'), 'd', nN); put(LN.one('NormalsIndex'), 'i', NIn.astype(np.int32)); put(LU.one('UV'), 'd', nUV); put(LU.one('UVIndex'), 'i', UIn.astype(np.int32))
put(g.one('LayerElementTangent').one('Tangents'), 'd', TAn); put(g.one('LayerElementBinormal').one('Binormals'), 'd', BIn)
put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', SMn.astype(np.int32)); put(g.one('LayerElementMaterial').one('Materials'), 'i', MTn.astype(np.int32))
NAME = 'SM_W04_Mine_OreBin011Fold'; data = F_.write_bytes(d); dst = os.path.join(OUT, 'fbx', NAME + '.fbx'); open(dst, 'wb').write(data)
# checks
ec = Counter(tuple(sorted((int(a), int(b)))) for t in Tn for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])))
ec0 = Counter(tuple(sorted((int(a), int(b)))) for t in T for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])))
bad = {k: v for k, v in ec.items() if v != ec0.get(k, 2) and v != 2}
cr = np.cross(Vn[Tn[:, 1]] - Vn[Tn[:, 0]], Vn[Tn[:, 2]] - Vn[Tn[:, 0]]); c2 = (cr ** 2).sum(1)
nf = np.array([nN[NIn[3 * f_:3 * f_ + 3]].mean(0) for f_ in range(len(Tn))]); agree = float(((cr * nf).sum(1) > 0).mean())
area = lambda X, TT: 0.5 * np.linalg.norm(np.cross(X[TT[:, 1]] - X[TT[:, 0]], X[TT[:, 2]] - X[TT[:, 0]]), axis=1)
facetArea0 = float(area(V, T[FACES]).sum()); newProj = 0.0
for f_ in newfaces: q = Vn[Tn[f_]]; qq = q + fn0 * ((q - Vn[Tn[115][0]]) @ fn0 * -1)[:, None]; newProj += 0.5 * np.linalg.norm(np.cross(qq[1] - qq[0], qq[2] - qq[0]))
d2_ = F_.read(dst); g2 = [n for n in [n for n in d2_['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; assert np.abs(arr(g2.one('Vertices')).reshape(-1, 3) - Vn).max() < 1e-9
a_ = F_.read(SRC); b_ = F_.read(dst); diff = []
def walk(x, y, path):
    if x.name != y.name or len(x.kids) != len(y.kids): diff.append(path + '/' + x.name + ':structure'); return
    if len(x.props) != len(y.props) or any(not np.array_equal(np.asarray(F_.value(p_)), np.asarray(F_.value(q_))) for p_, q_ in zip(x.props, y.props)): diff.append(path + '/' + x.name)
    for cx_, cy_ in zip(x.kids, y.kids): walk(cx_, cy_, path + '/' + x.name)
for x, y in zip(a_['top'], b_['top']): walk(x, y, '')
# unchanged-face verification: every face other than 115/116 keeps its corners' positions, UV, normals, tangent frame, smoothing, material
same = all(np.array_equal(Vn[Tn[f_]], V[T[f_]]) and np.array_equal(nUV[UIn[3 * f_:3 * f_ + 3]], UV[UI[3 * f_:3 * f_ + 3]]) and np.array_equal(nN[NIn[3 * f_:3 * f_ + 3]], NN[NI[3 * f_:3 * f_ + 3]])
           and np.array_equal(TAn[3 * f_:3 * f_ + 3], TA[3 * f_:3 * f_ + 3]) and SMn[f_] == SM[f_] and MTn[f_] == MT[f_] for f_ in range(len(T)) if f_ not in FACES)
toSite = lambda X: np.stack([X[..., 1] / 100 + 70, X[..., 0] / 100 - 90, X[..., 2] / 100 - 2.15], -1)
np.savez_compressed(os.path.join(OUT, 'bin011_site.npz'), T=toSite(Vn[Tn]), N=np.stack([nN[NIn].reshape(-1, 3, 3)[..., 1], nN[NIn].reshape(-1, 3, 3)[..., 0], nN[NIn].reshape(-1, 3, 3)[..., 2]], -1),
                    UV=nUV[UIn].reshape(-1, 3, 2), kind=np.array([''] * len(Tn), dtype=object), newfaces=np.array(sorted(newfaces)))
kinds = {int(f_): KIND[k] for f_, k in newfaces.items()}
rep = dict(fbx='fbx/%s.fbx' % NAME, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), source=dict(path='candidate-ore-bin-roof-p0/fbx/SM_W04_Mine_OreBin.fbx', sha256=hashlib.sha256(open(SRC, 'rb').read()).hexdigest()),
           params=PR, triangles=dict(before=int(len(T)), after=int(len(Tn)), replaced=FACES, appended=[int(len(T)), int(len(Tn) - 1)]), verticesAdded=len(addV), faceKinds=kinds,
           checks=dict(edgeUseChanged=len(bad), windingAgreesWithNormals=round(agree, 4), minCross2Cm4=float(c2.min()), ueDegenerateDropped=int((c2 < 1e-8).sum()), otherFacesIdentical=bool(same),
                       facetProjectedAreaCm2=[round(facetArea0, 1), round(newProj, 1)], tangentRebuildMatchesStored=round(tanCheck, 6)), changedRecords=sorted(set(diff)))
json.dump(rep, open(os.path.join(OUT, 'fbx-report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(rep['sha256'][:8], json.dumps(rep['triangles']), json.dumps(rep['checks'])); print('changed', rep['changedRecords'])
