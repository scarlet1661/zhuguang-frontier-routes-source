# ART-WORLD-13 uvfix of reshape-c00-cluster-p1 (Claude): before / after numbers for the UV0 fix.
#  UV: share of new-face UV samples outside every chart of the shared 2048 page (union of the installed RockMain / RockB / Boulder charts),
#   UV jumps > 1 texel across shared edges of coplanar new triangles.
#  picture: on the 720p CPU texture renders, mean luminance gradient and share of pixels with |grad| > 12 inside the new faces of C02 and C00
#   (pixels within 1 px of a geometric crease or silhouette excluded), plus luminance spread (p5-p95) there.
# Usage: python k10_measure.py <p1 package> <fix dir> <chart dir> <p1 tex npz> <fix tex npz> <out json>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from collections import defaultdict
P1, FIX, CH, NA, NB, OUTJ = sys.argv[1:7]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k8_attr as KA
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as F_
N = 2048; union = np.zeros((N, N), bool)
for k in ('RockMain', 'RockB', 'Boulder', 'RockC'):
    p = os.path.join(CH, 'charts_%s.npy' % k)
    if os.path.exists(p): union |= np.load(p)
M = json.load(open(os.path.join(P1, 'data', 'mapping.json'), encoding='utf-8')); R = json.load(open(os.path.join(FIX, 'uvfix-report.json'), encoding='utf-8'))
def uvstats(path):
    m = KA.unpack(path); d = F_.read(path); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
    sm = F_.value(g.one('LayerElementSmoothing').one('Smoothing').props[0]); new = sm == 0; T = m['tris']; U = m['uv']
    G = np.array([(i / 4, j / 4) for i in range(5) for j in range(5 - i)]); out = []
    for t in U[new]:
        q = t[0] + G[:, :1] * (t[1] - t[0]) + G[:, 1:] * (t[2] - t[0]); x = np.floor((q[:, 0] % 1) * N).astype(int) % N; y = np.floor((1 - q[:, 1] % 1) * N).astype(int) % N; out.append(~union[y, x])
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]; edges = defaultdict(list)
    for f in np.flatnonzero(new):
        for j in range(3): a, b = m['indices'][f][j], m['indices'][f][(j + 1) % 3]; edges[(min(a, b), max(a, b))].append((f, j))
    jumps = tot = 0
    for (a, b), lst in edges.items():
        if len(lst) != 2: continue
        (f1, j1), (f2, j2) = lst
        if nrm[f1] @ nrm[f2] < 0.9999: continue
        tot += 1; ua = {m['indices'][f1][j1]: U[f1, j1], m['indices'][f1][(j1 + 1) % 3]: U[f1, (j1 + 1) % 3]}; ub = {m['indices'][f2][j2]: U[f2, j2], m['indices'][f2][(j2 + 1) % 3]: U[f2, (j2 + 1) % 3]}
        jumps += max(np.abs(ua[a] - ub[a]).max(), np.abs(ua[b] - ub[b]).max()) * N > 1
    return dict(newTriangles=int(new.sum()), outsideAllCharts=round(float(np.concatenate(out).mean()), 3), coplanarSharedEdges=tot, uvJumpsOver1Texel=int(jumps)), new
res = {'uv': {}, 'picture': {}}
newsets = {}
for iid, r in M['instances'].items():
    a, newA = uvstats(os.path.join(P1, r['proposedDisplay']['fbx'])); b, _ = uvstats(os.path.join(FIX, R['instances'][iid]['fbx'])); newsets[iid] = newA
    res['uv'][iid] = dict(p1=a, fix=b)
def pic(npz):
    z = np.load(npz); names = json.loads(str(z['names'])); oid, tri, disp = z['oid'], z['tri'], z['disp']
    L = disp @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    gy, gx = np.gradient(L); gm = np.hypot(gx, gy) * 2          # per 1x pixel (render is 2x)
    out = {}
    for iid in ('C02', 'C00'):
        k = names.index(iid); own = (oid == k) & (tri >= 0); isnew = np.zeros_like(own); ys, xs = np.nonzero(own); isnew[ys, xs] = newsets[iid][tri[ys, xs]]
        # exclude pixels within 1 px (2 render px) of a triangle-group / silhouette change
        edge = np.zeros_like(own)
        for dy in (-2, 0, 2):
            for dx in (-2, 0, 2): edge |= np.roll(np.roll(oid, dy, 0), dx, 1) != oid
        m = isnew & ~edge
        out[iid] = dict(pixels1x=round(int(m.sum()) / 4, 1), meanGrad=round(float(gm[m].mean()), 2), shareGradOver12=round(float((gm[m] > 12).mean()), 3),
                        lumP5P95=[round(float(np.percentile(L[m], 5)), 1), round(float(np.percentile(L[m], 95)), 1)])
    return out
res['picture'] = dict(p1=pic(NA), fix=pic(NB))
json.dump(res, open(OUTJ, 'w', encoding='utf-8'), indent=1); print(json.dumps(res, ensure_ascii=False))
