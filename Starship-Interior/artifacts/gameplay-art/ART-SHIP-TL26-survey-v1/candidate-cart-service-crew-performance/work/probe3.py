# -*- coding: utf-8 -*-
import sys, os, json
import numpy as np
ART = sys.argv[1]; OUT = os.path.join(ART, 'candidate-cart-service-crew-performance')
D = np.load(os.path.join(OUT, 'work', 'engineer_dump.npz'), allow_pickle=False); NB = [str(b) for b in D['bones']]; bi = NB.index; S3 = np.array([1.0, -1.0, 1.0])
V0 = D['v0'].astype(float) * S3; TRI = D['tri0'].astype(int); W = D['w0'].astype(float); W = W / W.sum(1, keepdims=True)
H = {b: D['restM'][i][:3, 3] * S3 for i, b in enumerate(NB)}; TL = {b: D['restTail'][i] * S3 for i, b in enumerate(NB)}; nz = lambda v: v / np.linalg.norm(v)
s = 'r'; a = nz(TL['hand_r'] - H['hand_r']); nn = np.array([0, -.70710678, -.70710678]); nn = nz(nn - (nn @ a) * a); lat = np.cross(a, nn)
X = (V0 - H['hand_r']) @ np.stack([a, nn, lat], 1); m = (W[:, bi('hand_r')][TRI] > 0.3).any(1); T = X[TRI[m]]
print('hand tris', m.sum(), 'bbox', np.round(T.reshape(-1, 3).min(0), 2), np.round(T.reshape(-1, 3).max(0), 2))
def inside_map(n0, a0, a1, l0, l1, st):
    # points (axis, lat) inside the hand solid at normal = n0: count crossings of a ray along +normal... use ray along normal from the point: parity of triangle hits with normal coordinate > n0
    A = np.arange(a0, a1 + 1e-9, st); L = np.arange(l1, l0 - 1e-9, -st); rows = []
    for l in L:
        row = ''
        for x in A:
            p = np.array([x, l]); v0 = T[:, 0][:, [0, 2]] - p; v1 = T[:, 1][:, [0, 2]] - p; v2 = T[:, 2][:, [0, 2]] - p
            d0 = v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]; d1 = v1[:, 0] * v2[:, 1] - v1[:, 1] * v2[:, 0]; d2 = v2[:, 0] * v0[:, 1] - v2[:, 1] * v0[:, 0]; hit = ((d0 > 0) & (d1 > 0) & (d2 > 0)) | ((d0 < 0) & (d1 < 0) & (d2 < 0))
            if not hit.any(): row += ' .'; continue
            s_ = d0 + d1 + d2; zz = (d1 * T[:, 0, 1] + d2 * T[:, 1, 1] + d0 * T[:, 2, 1])[hit] / s_[hit]; row += ' #' if (int((zz > n0).sum()) % 2 == 1) else ' .'
        rows.append('%6.2f %s' % (l, row))
    print('normal slice', n0, 'cols axis', a0, '..', a1, 'step', st); print('\n'.join(rows))
for n0 in (0.0, 0.7, 1.3): inside_map(n0, 2.0, 11.0, -9.0, -2.5, 0.25)
# thickness (normal extent) along the thumb and along the mitt edge
for nm, (x, l) in (('thumb tip', (8.5, -7.2)), ('thumb mid', (7.0, -6.3)), ('thumb root', (5.5, -5.0)), ('mitt edge', (8.0, -3.6)), ('mitt centre', (8.0, 0.0)), ('finger end', (15.5, 0.0)), ('finger end2', (16.2, 0.0)), ('heel', (1.5, 0.0)), ('little side', (8.0, 3.8))):
    p = np.array([x, l]); v0 = T[:, 0][:, [0, 2]] - p; v1 = T[:, 1][:, [0, 2]] - p; v2 = T[:, 2][:, [0, 2]] - p
    d0 = v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]; d1 = v1[:, 0] * v2[:, 1] - v1[:, 1] * v2[:, 0]; d2 = v2[:, 0] * v0[:, 1] - v2[:, 1] * v0[:, 0]; hit = ((d0 > 0) & (d1 > 0) & (d2 > 0)) | ((d0 < 0) & (d1 < 0) & (d2 < 0)); s_ = d0 + d1 + d2
    print(nm, x, l, np.round(np.sort((d1 * T[:, 0, 1] + d2 * T[:, 1, 1] + d0 * T[:, 2, 1])[hit] / s_[hit]), 2))
# wrist blend: weights near the wrist
print('LOD0 verts by dominant bone', {b: int((W.argmax(1) == bi(b)).sum()) for b in NB})
print('zones', np.bincount(D['zone0']).tolist(), 'polys', len(D['polyStart0']), 'loops', len(D['loopV0']))
hz = D['zone0']; ps = D['polyStart0']; lv = D['loopV0']; pe = np.r_[ps[1:], len(lv)]
for z in sorted(set(hz.tolist())):
    vs = np.unique(np.concatenate([lv[ps[i]:pe[i]] for i in np.flatnonzero(hz == z)])); P = V0[vs]; print('zone', z, 'faces', int((hz == z).sum()), 'bbox', np.round(P.min(0), 1), np.round(P.max(0), 1), 'bones', sorted({NB[j] for j in W[vs].argmax(1)}))
