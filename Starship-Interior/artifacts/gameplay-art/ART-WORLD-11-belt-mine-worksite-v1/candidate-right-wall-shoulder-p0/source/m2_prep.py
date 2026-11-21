# 砾环右壁 N1-N3 model (Claude): inputs for the Blender carve.
#  - template mother rock Foreground660 (ca628594) in site metres: V, T, per-corner UV0 and normals (site axes), material, smoothing per triangle
#  - the selected design cutters (design-right-wall-shoulder-p0 data/design-params.json) as closed convex polytopes (vertices + CCW-outward faces)
# Usage: python m2_prep.py <design-params.json> <out npz>
import sys, os, json, itertools
sys.dont_write_bytecode = True
import numpy as np
D = r'C:\Users\A\AppData\Local\Temp\claude\d9eb69a47ed69959\ef1f76eb-c338-4706-8628-34724748c675\scratchpad\drift'; sys.path.insert(0, D); import g1_scene as G
K = G.K; SRC = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Foreground660\SM_MineRock_Foreground.fbx'
arr = lambda nd: K.value(nd.props[0])
d = K.read(SRC); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
Vr = np.asarray(arr(g.one('Vertices'))).reshape(-1, 3); P = np.asarray(arr(g.one('PolygonVertexIndex'))).copy(); P[2::3] = -P[2::3] - 1; T = P.reshape(-1, 3)
def corner(layer, data, index):
    L = g.one(layer); a = np.asarray(arr(L.one(data)))
    try: a = a.reshape(-1, 2 if data == 'UV' else 3)[np.asarray(arr(L.one(index)))]
    except Exception: a = a.reshape(-1, 2 if data == 'UV' else 3)
    return a
N = corner('LayerElementNormal', 'Normals', 'NormalsIndex'); UV = corner('LayerElementUV', 'UV', 'UVIndex')
M = np.asarray(arr(g.one('LayerElementMaterial').one('Materials'))); SM = np.asarray(arr(g.one('LayerElementSmoothing').one('Smoothing')))
Vs = Vr[:, [1, 0, 2]] / 100.0; Ns = N[:, [1, 0, 2]]
# template winding: raw cross . raw normal sign
cr = np.cross(Vr[T[:, 1]] - Vr[T[:, 0]], Vr[T[:, 2]] - Vr[T[:, 0]]); conv = float(np.sign((cr * N.reshape(-1, 3, 3).mean(1)).sum(1)).mean())
# site-frame outward orientation: the x/y swap mirrors, so site winding = reversed raw winding when conv > 0
Ts = T[:, [0, 2, 1]] if conv > 0 else T.copy()
cs = np.cross(Vs[Ts[:, 1]] - Vs[Ts[:, 0]], Vs[Ts[:, 2]] - Vs[Ts[:, 0]]); agree = float((np.sign((cs * Ns.reshape(-1, 3, 3).mean(1)).sum(1)) > 0).mean())
vol = np.einsum('ij,ij->i', Vs[Ts[:, 0]], np.cross(Vs[Ts[:, 1]], Vs[Ts[:, 2]])).sum() / 6
print('template conv %.3f, site winding agrees with normals %.4f, signed volume m3 %.0f' % (conv, agree, vol))
UVc = UV.reshape(-1, 3, 2); Nc = Ns.reshape(-1, 3, 3)
if conv > 0: UVc = UVc[:, [0, 2, 1]]; Nc = Nc[:, [0, 2, 1]]
# cutters -> polytopes
PR = json.load(open(sys.argv[1]))
CV, CF, CN = [], [], []
for ci, c in enumerate(PR['cutters']):
    n = np.array([p[:3] for p in c['planes']], float); dd = np.array([p[3] for p in c['planes']], float); L = np.linalg.norm(n, axis=1); n /= L[:, None]; dd /= L
    pts = []
    for i, j, k in itertools.combinations(range(len(n)), 3):
        A = n[[i, j, k]]
        if abs(np.linalg.det(A)) < 1e-9: continue
        x = np.linalg.solve(A, dd[[i, j, k]])
        if (n @ x <= dd + 1e-6).all(): pts.append(x)
    pts = np.unique(np.round(np.array(pts), 6), axis=0); base = sum(len(v) for v in CV); faces = []
    for k in range(len(n)):
        on = np.flatnonzero(np.abs(pts @ n[k] - dd[k]) < 1e-5)
        if len(on) < 3: continue
        Q = pts[on]; cq = Q.mean(0); u = Q[0] - cq; u /= np.linalg.norm(u); v = np.cross(n[k], u)
        ang = np.arctan2((Q - cq) @ v, (Q - cq) @ u); order = on[np.argsort(ang)]      # CCW about the outward normal n
        faces.append((order + base).tolist())
    CV.append(pts); CF += faces; CN += [ci] * len(faces)
    print('cutter', c['name'], len(pts), 'verts', len(faces), 'faces')
CVa = np.vstack(CV); lens = np.array([len(f) for f in CF]); flat = np.concatenate([np.array(f) for f in CF])
np.savez(sys.argv[2], V=Vs, T=Ts, UV=UVc, N=Nc, M=M, SM=SM, CV=CVa, CF=flat, CL=lens, CC=np.array(CN), conv=conv)
print('saved; rock bounds', Vs.min(0).round(3), Vs.max(0).round(3))
