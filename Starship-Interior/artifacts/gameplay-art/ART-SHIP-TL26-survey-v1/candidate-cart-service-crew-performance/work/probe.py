# -*- coding: utf-8 -*-
import sys, os, json, math
import numpy as np
ART = sys.argv[1]; OUT = os.path.join(ART, 'candidate-cart-service-crew-performance')
D = np.load(os.path.join(OUT, 'work', 'engineer_dump.npz'), allow_pickle=False); NB = [str(b) for b in D['bones']]; bi = NB.index; S3 = np.array([1.0, -1.0, 1.0])
V0 = D['v2'].astype(float) * S3; TRI = D['tri2'].astype(int); W = D['w2'].astype(float); W = W / W.sum(1, keepdims=True)
H = {b: D['restM'][i][:3, 3] * S3 for i, b in enumerate(NB)}; TL = {b: D['restTail'][i] * S3 for i, b in enumerate(NB)}
nz = lambda v: v / np.linalg.norm(v)
print('verts', len(V0), 'tris', len(TRI))
for b in NB: print(b, np.round(H[b], 2), np.round(TL[b], 2), int((W[:, bi(b)] > 0.5).sum()))
for s in 'r', 'l':
    a = nz(TL['hand_' + s] - H['hand_' + s]); nn = np.array([0, -.70710678 if s == 'r' else .70710678, -.70710678]); nn = nz(nn - (nn @ a) * a); lat = np.cross(a, nn)
    m = W[:, bi('hand_' + s)] > 0.5; P = V0[m] - H['hand_' + s]; X = np.stack([P @ a, P @ nn, P @ lat], 1)
    print('hand', s, 'axis', np.round(a, 3), 'palmN', np.round(nn, 3), 'lat', np.round(lat, 3), 'n', m.sum(), 'bbox', np.round(X.min(0), 2), np.round(X.max(0), 2))
    # ascii maps: axis (cols) x lateral (rows), value = thickness range along normal
    for nm, (i, j, k) in (('axis-vs-lat (palm thickness)', (0, 2, 1)), ('axis-vs-normal (lat extent)', (0, 1, 2))):
        print(nm)
        a0, a1 = X[:, i].min(), X[:, i].max(); b0, b1 = X[:, j].min(), X[:, j].max()
        for r in np.arange(b1, b0 - 0.5, -0.5):
            row = ''
            for c in np.arange(a0, a1 + 0.5, 0.5):
                q = (abs(X[:, i] - c) < 0.5) & (abs(X[:, j] - r) < 0.5)
                row += ('%5.1f/%-5.1f' % (X[q, k].min(), X[q, k].max())) if q.any() else '     .     '
            print('%6.1f %s' % (r, row))
        print('cols', ' '.join('%.1f' % c for c in np.arange(a0, a1 + 0.5, 0.5)))
    np.save(os.path.join(OUT, 'work', 'hand_%s_local.npy' % s), X)
# parent poses
hp = lambda M, p: M[:3, :3] @ p + M[:3, 3]
for nm, path, key in (('retime', 'candidate-cart-operator-retime/data/cycle_retimed.json', None), ('bodycontact', 'candidate-cart-operator-body-contact/data/operator_body_contact.json', None)):
    C = json.load(open(os.path.join(ART, path), encoding='utf-8'))
    if nm == 'retime': ON = np.array(C['operator']['frames'], float); MN = np.array(C['mechanism']['frames'], float); PARTS = C['mechanism']['parts']; print('keys', list(C.keys()), {k: v for k, v in C.items() if k not in ('mechanism', 'operator', 'frameMap')})
    else: ON = np.array(C['frames'], float); print('bc keys', [k for k in C.keys() if k != 'frames'])
    for n in (76, 90, 100, 108, 110, 112, 114, 136, 145):
        print(nm, n, {b: np.round(hp(ON[n][bi(b)], H[b]), 1).tolist() for b in ('pelvis', 'head', 'upperarm_l', 'upperarm_r', 'hand_l', 'hand_r', 'foot_l', 'foot_r', 'ball_l', 'ball_r')})
    for a, b in ((90, 136), (100, 120), (108, 114)):
        print(nm, 'feet identical', a, b, all(np.array_equal(ON[n][bi(x)], ON[a][bi(x)]) for n in range(a, b + 1) for x in ('foot_l', 'ball_l', 'foot_r', 'ball_r')), 'whole body identical', all(np.array_equal(ON[n], ON[a]) for n in range(a, b + 1)), 'mech identical', all(np.array_equal(MN[n], MN[a]) for n in range(a, b + 1)))
print(PARTS)
