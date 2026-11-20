# MAIN713 C02 shoulder (Claude): private C02 display FBX = raw edit of the P2 C02 FBX (1a8c3ea5).
# 1. snap boolean vertices within 0.5 cm back to the P2 vertices (Blender float32 drift);
# 2. faces inside a P2 triangle keep that parent's normals / UV0 (barycentric) and its smoothing value; P2 triangles untouched by the cut
#    come out verbatim;
# 3. new faces (shoulder floors, risers, ends) are flat, smoothing 0, and get UV0 as in k10_uvfix: region-grown plane groups (<= 25 deg),
#    one planar projection per group in the raw frame, image-up = local +Z, at the installed RockB texel, placed whole inside an inscribed
#    rectangle of the installed charts on the shared 2048 page (RockB first, rotated so groups differ from each other and from the P2 groups);
# 4. tangents / binormals from the UVs (k9_fbx construction); checks: closed 2-manifold, winding, UE degenerate rule, re-read, round trip.
# Usage: python k11_fbx.py <build npz> <chart dir> <out dir>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
from collections import Counter, defaultdict
BLD, CH, OUT = sys.argv[1:4]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); import k8_attr as K8
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as F_
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-13-belt-mine-rocks-v1'
P2 = GA + r'\uv0fix-c00-cluster-p2\fbx\SM_W04_Mine_RockB_C02RidgeFront713UV.fbx'; NAME = 'SM_W04_Mine_RockB_C02RidgeFront713S'
arr = lambda nd: F_.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F_.array(t, np.asarray(a_).reshape(-1)))
S = json.load(open(os.path.join(os.path.dirname(HERE), 'r5', 'survey.json'), encoding='utf-8')); row = S['instances']['C02']['row']
AX = np.array([row[k + 'AxisUe'] for k in 'xyz']); LC = np.array(row['locationUeCm']); SCL = row['scale']; IAX = np.linalg.inv(AX)
toraw = lambda X: (((np.asarray(X) * 100.0 - LC) @ IAX) / SCL)[..., [1, 0, 2]]; nraw = lambda N: (np.asarray(N) @ IAX)[..., [1, 0, 2]]
# --- P2 source
d = F_.read(P2); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
V0 = arr(g.one('Vertices')).reshape(-1, 3); P_ = arr(g.one('PolygonVertexIndex')).copy(); P_[2::3] = -P_[2::3] - 1; T0 = P_.reshape(-1, 3)
U0 = arr(g.one('LayerElementUV').one('UV')).reshape(-1, 2).reshape(-1, 3, 2); N0r = arr(g.one('LayerElementNormal').one('Normals')).reshape(-1, 3, 3)
SM0 = arr(g.one('LayerElementSmoothing').one('Smoothing')); TA0 = arr(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3, 3); BI0 = arr(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3, 3)
W0 = (LC + V0[:, [1, 0, 2]] * SCL @ AX) / 100.0
# --- boolean result, snapped
z = np.load(BLD); V, F, L = z['V'].copy(), z['F'], z['LAB']
dd = np.linalg.norm(V[:, None] - W0[None], axis=2); j = dd.argmin(1); snap = dd[np.arange(len(V)), j] < 0.005; V[snap] = W0[j[snap]]
print('snapped', int(snap.sum()), '/', len(V), 'max cm %.4f' % (dd[np.arange(len(V)), j][snap].max() * 100))
# --- parents (coplanar P2 triangle containing the centroid)
n0 = np.cross(W0[T0[:, 1]] - W0[T0[:, 0]], W0[T0[:, 2]] - W0[T0[:, 0]]); n0 /= np.linalg.norm(n0, axis=1)[:, None]
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
parent = np.full(len(F), -1)
for k in range(len(F)):
    if L[k] != 0: continue
    cen = V[F[k]].mean(0); dist = np.abs(((cen - W0[T0[:, 0]]) * n0).sum(1))
    for i in np.argsort(dist)[:16]:
        if dist[i] > 0.02: break
        if abs(n0[i] @ fn[k]) < 0.999: continue
        if K8.bary(cen, W0[T0[i]]).min() > -1e-4: parent[k] = i; break
print('faces', len(F), 'kept', int((parent >= 0).sum()), 'new', int((parent < 0).sum()), 'labels', dict(Counter(L.tolist())))
Vr = toraw(V); same = {tuple(np.round(w, 6)): jj for jj, w in enumerate(W0)}
for i, v in enumerate(V):
    jj = same.get(tuple(np.round(v, 6)))
    if jj is not None: Vr[i] = V0[jj]
# winding: P2 raw winding vs normals; match it
Fc = F.copy()
cr = np.cross(Vr[Fc[:, 1]] - Vr[Fc[:, 0]], Vr[Fc[:, 2]] - Vr[Fc[:, 0]])
cr0 = np.cross(V0[T0[:, 1]] - V0[T0[:, 0]], V0[T0[:, 2]] - V0[T0[:, 0]]); sgn0 = np.sign(((cr0 * N0r.mean(1)).sum(1)).mean())
# outward reference in raw: volume sign of P2 vs ours
vol = lambda X, T: np.einsum('ij,ij->i', X[T[:, 0]], np.cross(X[T[:, 1]], X[T[:, 2]])).sum()
if np.sign(vol(Vr, Fc)) != np.sign(vol(V0, T0)): Fc = Fc[:, [0, 2, 1]]
cr = np.cross(Vr[Fc[:, 1]] - Vr[Fc[:, 0]], Vr[Fc[:, 2]] - Vr[Fc[:, 0]]); fnr = cr / np.maximum(np.linalg.norm(cr, axis=1), 1e-12)[:, None]
NC = np.zeros((len(Fc), 3, 3)); UV = np.zeros((len(Fc), 3, 2)); SMO = np.zeros(len(Fc), np.int32)
for k, t in enumerate(Fc):
    p = parent[k]
    if p < 0: NC[k] = fnr[k] * sgn0; continue
    for jj in range(3):
        wv = np.clip(K8.bary(Vr[t[jj]], V0[T0[p]]), 0, 1); wv /= wv.sum()
        nn = (N0r[p] * wv[:, None]).sum(0); NC[k, jj] = nn / np.linalg.norm(nn); UV[k, jj] = (U0[p] * wv[:, None]).sum(0)
    SMO[k] = SM0[p]
new = np.flatnonzero(parent < 0)
# --- UV for new faces (k10_uvfix method)
N = 2048; ERODE = 4
def erode(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1): out &= np.roll(np.roll(m, dy, 0), dx, 1)
    return out
def largest_rect(m):
    H, W = m.shape; h = np.zeros(W, int); best = (0, 0, 0, 0, 0)
    for y in range(H):
        h = np.where(m[y], h + 1, 0); st = []
        for x in range(W + 1):
            cur = h[x] if x < W else 0; start = x
            while st and st[-1][1] >= cur:
                s, hh = st.pop(); a = hh * (x - s)
                if a > best[0]: best = (a, s, y - hh + 1, x - s, hh)
                start = s
            st.append((start, cur))
    return best[1:]
rects = []
m = erode(np.load(os.path.join(CH, 'charts_RockB.npy')), ERODE)[::2, ::2]
for _ in range(8):
    x0, y0, w, h = largest_rect(m)
    if w * h < 16: break
    rects.append((2 * int(x0), 2 * int(y0), 2 * int(w), 2 * int(h))); m[y0:y0 + h, x0:x0 + w] = False
# rectangles used by P2's own groups (from its uvfix report) are skipped first so the floors read as different stone
p2rep = json.load(open(GA + r'\uv0fix-c00-cluster-p2\data\uvfix-report.json', encoding='utf-8'))
used_p2 = [tuple(gq['rect']) for gq in p2rep['instances']['C02']['planeGroups']] if 'C02' in p2rep.get('instances', {}) else []
order = [r for r in rects if r not in used_p2] + [r for r in rects if r in used_p2]
srcm = K8.unpack(os.path.join(GA, 'candidate-rocks-p0', 'fbx', 'SM_W04_Mine_RockB.fbx')); sT = srcm['tris']
dens = float(np.median(np.linalg.norm(srcm['uv'][:, 1] - srcm['uv'][:, 0], axis=1) * N / np.maximum(np.linalg.norm(sT[:, 1] - sT[:, 0], axis=1), 1e-9)))
adj = defaultdict(list)
for f in new:
    for jj in range(3): adj[(min(Fc[f, jj], Fc[f, (jj + 1) % 3]), max(Fc[f, jj], Fc[f, (jj + 1) % 3]))].append(f)
nb = defaultdict(list)
for fs in adj.values():
    if len(fs) == 2: nb[fs[0]].append(fs[1]); nb[fs[1]].append(fs[0])
area = 0.5 * np.linalg.norm(cr, axis=1); groups = []; done = set(); COS = np.cos(np.radians(25)); newset = set(new.tolist())
for seed in sorted(new, key=lambda f: -area[f]):
    if seed in done: continue
    gf = [seed]; done.add(seed); acc = fnr[seed] * area[seed]; front = [seed]
    while front:
        f = front.pop()
        for h_ in nb[f]:
            if h_ in done or h_ not in newset: continue
            if fnr[h_] @ (acc / np.linalg.norm(acc)) >= COS: done.add(h_); gf.append(h_); acc = acc + fnr[h_] * area[h_]; front.append(h_)
    groups.append(dict(n=acc / np.linalg.norm(acc), f=gf))
grep = []; ui = 0
for gr in sorted(groups, key=lambda q: -sum(area[f] for f in q['f'])):
    nvec = gr['n']; up = np.array([0, 0, 1.0]); w = up - nvec * (up @ nvec)
    if np.linalg.norm(w) < 0.2: w = np.array([1.0, 0, 0]) - nvec * nvec[0]
    w /= np.linalg.norm(w); q = np.cross(w, nvec)
    Pv = Vr[np.unique(Fc[gr['f']])]; a = Pv @ q * dens; b = Pv @ w * dens; ext = np.array([max(a.max() - a.min(), 1e-6), max(b.max() - b.min(), 1e-6)])
    fit = [rc for rc in order if rc[2] >= ext[0] and rc[3] >= ext[1]]
    if fit: rc = fit[ui % len(fit)]; ui += 1; s = 1.0
    else: rc = max(order, key=lambda r: min(r[2] / ext[0], r[3] / ext[1])); s = min(rc[2] / ext[0], rc[3] / ext[1])
    cx, cy = rc[0] + rc[2] / 2, rc[1] + rc[3] / 2
    for f in gr['f']:
        for jj in range(3):
            p = Vr[Fc[f, jj]]; px = cx + ((p @ q) * dens - (a.min() + a.max()) / 2) * s; py = cy - ((p @ w) * dens - (b.min() + b.max()) / 2) * s
            UV[f, jj] = (px / N, 1 - py / N)
    dev = float(np.degrees(np.arccos(np.clip(min(fnr[f] @ nvec for f in gr['f']), -1, 1))))
    grep.append(dict(triangles=len(gr['f']), areaM2=round(float(sum(area[f] for f in gr['f'])) * SCL * SCL / 1e4, 1), maxNormalDeviationDeg=round(dev, 1), extentPx=np.round(ext, 1).tolist(),
                     rect=list(rc), scale=round(float(s), 3), texelCmSite=round(float(SCL / (dens * s)), 1)))
# --- tangents / binormals (k9_fbx construction)
TA, BI = np.zeros((len(Fc), 3, 3)), np.zeros((len(Fc), 3, 3))
for k, t in enumerate(Fc):
    p = Vr[t]; e1, e2 = p[1] - p[0], p[2] - p[0]; d1, d2 = UV[k, 1] - UV[k, 0], UV[k, 2] - UV[k, 0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]
    Tt, Bt = ((e1 * d2[1] - e2 * d1[1]) / r_, (e2 * d1[0] - e1 * d2[0]) / r_) if abs(r_) > 1e-14 else (e1, e2)
    for jj in range(3):
        nn = NC[k, jj]; tt = Tt - nn * (Tt @ nn); tt = tt / max(np.linalg.norm(tt), 1e-12); sg = 1.0 if np.cross(nn, tt) @ Bt >= 0 else -1.0; TA[k, jj] = tt; BI[k, jj] = np.cross(nn, tt) * sg
# verbatim P2 triangles: copy P2 tangent frames exactly for faces that are whole P2 triangles
whole = 0
key0 = {tuple(sorted(map(tuple, np.round(V0[t], 6)))): i for i, t in enumerate(T0)}
for k, t in enumerate(Fc):
    i = key0.get(tuple(sorted(map(tuple, np.round(Vr[t], 6)))))
    if i is None or parent[k] != i: continue
    # align corner order
    for rot in range(3):
        tt = np.roll(T0[i], -rot)
        if np.allclose(V0[tt], Vr[t]): NC[k] = np.roll(N0r[i], -rot, 0); UV[k] = np.roll(U0[i], -rot, 0); TA[k] = np.roll(TA0[i], -rot, 0); BI[k] = np.roll(BI0[i], -rot, 0); whole += 1; break
agree = float(((cr * NC.mean(1)).sum(1) * sgn0 > 0).mean()); c2 = (cr ** 2).sum(1)
ec = Counter(tuple(sorted((int(a), int(b)))) for t in Fc for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))); nonman = sum(1 for v in ec.values() if v != 2)
CI = Fc.ravel(); PVI = CI.copy(); PVI[2::3] = -PVI[2::3] - 1; first = {}
for c in range(len(CI)):
    f, jj = divmod(c, 3); a, b = Fc[f][jj], Fc[f][(jj + 1) % 3]; first.setdefault((min(a, b), max(a, b)), c)
LN = g.one('LayerElementNormal'); LU = g.one('LayerElementUV'); nc = len(CI)
put(g.one('Vertices'), 'd', Vr); put(g.one('PolygonVertexIndex'), 'i', PVI.astype(np.int32)); put(g.one('Edges'), 'i', np.array(sorted(first.values()), np.int32))
put(LN.one('Normals'), 'd', NC.reshape(-1, 3)); put(LN.one('NormalsIndex'), 'i', np.arange(nc, dtype=np.int32)); put(LU.one('UV'), 'd', UV.reshape(-1, 2)); put(LU.one('UVIndex'), 'i', np.arange(nc, dtype=np.int32))
put(g.one('LayerElementTangent').one('Tangents'), 'd', TA.reshape(-1, 3)); put(g.one('LayerElementBinormal').one('Binormals'), 'd', BI.reshape(-1, 3))
put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', SMO)
data = F_.write_bytes(d); dst = os.path.join(OUT, 'fbx', NAME + '.fbx'); open(dst, 'wb').write(data)
d2 = F_.read(dst); g2 = [n for n in [n for n in d2['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; assert np.abs(arr(g2.one('Vertices')).reshape(-1, 3) - Vr).max() < 1e-9
m2 = K8.unpack(dst); Wb = (LC + m2['vertices'][:, [1, 0, 2]] * SCL @ AX) / 100.0; rt = float(np.abs(np.sort(Wb, 0) - np.sort(V, 0)).max())
# changed records vs P2
a_ = F_.read(P2); b_ = F_.read(dst); diff = []
def walk(x, y, path):
    if x.name != y.name or len(x.kids) != len(y.kids): diff.append(path + '/' + x.name + ':structure'); return
    if len(x.props) != len(y.props) or any(not np.array_equal(np.asarray(F_.value(p)), np.asarray(F_.value(q))) for p, q in zip(x.props, y.props)): diff.append(path + '/' + x.name)
    for cx_, cy_ in zip(x.kids, y.kids): walk(cx_, cy_, path + '/' + x.name)
for x, y in zip(a_['top'], b_['top']): walk(x, y, '')
np.savez_compressed(os.path.join(OUT, 'c02_s_site.npz'), V=V, F=Fc if np.sign(vol(V, Fc)) == np.sign(vol(V, F)) else F, parent=parent, LAB=L, new=new)
untouched = sorted(set(range(len(T0))) - set(parent[parent >= 0].tolist())); split = sorted(set(i for i in parent[parent >= 0].tolist()) - set())
rep = dict(fbx='fbx/%s.fbx' % NAME, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), source=dict(path='uv0fix-c00-cluster-p2/fbx/SM_W04_Mine_RockB_C02RidgeFront713UV.fbx', sha256=hashlib.sha256(open(P2, 'rb').read()).hexdigest()),
           triangles=dict(p2=int(len(T0)), shoulder=int(len(Fc)), keptInsideP2Parent=int((parent >= 0).sum()), wholeP2Verbatim=whole, new=int(len(new))),
           p2TrianglesRemovedOrSplit=sorted(set(range(len(T0))) - set(int(parent[k]) for k in range(len(Fc)) if parent[k] >= 0 and k in set())),
           checks=dict(nonManifoldEdges=nonman, windingAgreesWithNormals=round(agree, 4), minCross2Cm4=float(c2.min()), ueDegenerateDropped=int((c2 < 1e-8).sum()), roundTripMaxMm=round(rt * 1000, 4),
                       snapped='%d/%d' % (int(snap.sum()), len(V))),
           uvGroups=grep, installedTexelCmSite=round(float(SCL / dens), 1), changedRecords=sorted(set(diff)))
json.dump(rep, open(os.path.join(OUT, 'fbx-report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(rep['sha256'][:8], json.dumps(rep['triangles']), json.dumps(rep['checks'])); print('uv groups', [(q['triangles'], q['areaM2'], q['rect'], q['scale'], q['texelCmSite']) for q in grep]); print('changed', rep['changedRecords'])
