# ART-WORLD-13 texture read of reshape-c00-cluster-p1 (Claude): UV0 diagnosis of the P1 private displays against the installed page layout.
# For each P1 FBX: new faces (smoothing 0 = no parent source triangle) vs kept faces; on new faces: share of UV area whose texel lies outside
# the mesh's own chart mask on the 2048 page (charts rasterised from the installed source UV0), UV jumps across shared edges between
# coplanar new triangles (> 1 texel), texel size in cm. Writes the chart masks for the fix.
# Usage: python k10_uvdiag.py <p1 package dir> <out dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from collections import defaultdict
P1, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k8_attr as KA
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as F_
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-13-belt-mine-rocks-v1'
M = json.load(open(os.path.join(P1, 'data', 'mapping.json'), encoding='utf-8')); N = 2048
def chart_mask(uv):
    m = np.zeros((N, N), bool)
    for t in uv:
        p = np.stack([t[:, 0] * N, (1 - t[:, 1]) * N], 1); x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int)
        yy, xx = np.mgrid[max(y0, 0):min(y1, N), max(x0, 0):min(x1, N)]; a, b, c = p; u, v = b - a, c - a; det = u[0] * v[1] - u[1] * v[0]
        if abs(det) < 1e-12: continue
        px, py = xx + .5 - a[0], yy + .5 - a[1]; s = (px * v[1] - py * v[0]) / det; tt = (u[0] * py - u[1] * px) / det
        m[yy[(s >= -1e-3) & (tt >= -1e-3) & (s + tt <= 1 + 1e-3)], xx[(s >= -1e-3) & (tt >= -1e-3) & (s + tt <= 1 + 1e-3)]] = True
    return m
masks = {}; rep = {}
for iid, r in M['instances'].items():
    kind = r['row']['asset'].split('_')[-1]; src = KA.unpack(os.path.join(GA, 'candidate-rocks-p0', 'fbx', 'SM_W04_Mine_%s.fbx' % kind))
    if kind not in masks: masks[kind] = chart_mask(src['uv']); np.save(os.path.join(OUT, 'charts_%s.npy' % kind), masks[kind])
    mk = masks[kind]; fbx = os.path.join(P1, r['proposedDisplay']['fbx']); m = KA.unpack(fbx)
    d = F_.read(fbx); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; sm = F_.value(g.one('LayerElementSmoothing').one('Smoothing').props[0])
    new = sm == 0; T = m['tris']; U = m['uv']
    # texel size: 3D edge length (mesh-local cm x row scale) per UV texel
    e3 = np.linalg.norm(T[:, 1] - T[:, 0], axis=1) * r['row']['scale']; eu = np.linalg.norm(U[:, 1] - U[:, 0], axis=1) * N
    tex = np.median((e3 / np.maximum(eu, 1e-9))[new]) if new.any() else None
    srcT = src['tris']; tex0 = np.median(np.linalg.norm(srcT[:, 1] - srcT[:, 0], axis=1) * r['row']['scale'] / np.maximum(np.linalg.norm(src['uv'][:, 1] - src['uv'][:, 0], axis=1) * N, 1e-9))
    # outside own charts: sample UV inside each new triangle
    G = np.array([(i / 4, j / 4) for i in range(5) for j in range(5 - i)]); out = []
    for t in U[new]:
        q = t[0] + G[:, :1] * (t[1] - t[0]) + G[:, 1:] * (t[2] - t[0]); x = np.floor((q[:, 0] % 1) * N).astype(int) % N; y = np.floor((1 - q[:, 1] % 1) * N).astype(int) % N; out.append(~mk[y, x])
    outside = float(np.concatenate(out).mean()) if out else 0.0
    # UV jumps across shared edges of coplanar new triangles
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
    edges = defaultdict(list)
    for f in np.flatnonzero(new):
        for j in range(3):
            a, b = m['indices'][f][j], m['indices'][f][(j + 1) % 3]; edges[(min(a, b), max(a, b))].append((f, j))
    jumps = total = 0
    for (a, b), lst in edges.items():
        if len(lst) != 2: continue
        (f1, j1), (f2, j2) = lst
        if nrm[f1] @ nrm[f2] < 0.9999: continue
        total += 1
        ua = {m['indices'][f1][j1]: U[f1, j1], m['indices'][f1][(j1 + 1) % 3]: U[f1, (j1 + 1) % 3]}; ub = {m['indices'][f2][j2]: U[f2, j2], m['indices'][f2][(j2 + 1) % 3]: U[f2, (j2 + 1) % 3]}
        if max(np.abs(ua[a] - ub[a]).max(), np.abs(ua[b] - ub[b]).max()) * N > 1: jumps += 1
    rep[iid] = dict(kind=kind, triangles=int(len(T)), newTriangles=int(new.sum()), newUvOutsideOwnCharts=round(outside, 3), coplanarSharedEdges=total, uvJumpsOver1Texel=jumps,
                    texelCmNew=round(float(tex), 1) if tex is not None else None, texelCmInstalled=round(float(tex0), 1), pageCoverageOwnCharts=round(float(mk.mean()), 3))
    print(iid, rep[iid])
json.dump(rep, open(os.path.join(OUT, 'uv-diagnosis.json'), 'w'), indent=1)
