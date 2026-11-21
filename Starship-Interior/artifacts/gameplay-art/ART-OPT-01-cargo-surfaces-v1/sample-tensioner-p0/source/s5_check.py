# interference check of the tensioner sample (prototype-local UE cm): convex cells = each metal piece, each webbing sweep segment (8 corners);
# every vertex / face centroid / edge midpoint of OTHER cells must not lie inside a cell by more than 0.05 mm; new geometry must not enter the
# kept case parts (shell as rounded box, rims, label plates) and must stay inside the original prototype envelope.
# Same-material contacts inside the buckle (pin through flanges / knuckle / cam, bar into flanges, teeth into the cam block) are by design
# and listed separately. Usage: python s5_check.py <geom npz> <parts npz> <out json>
import sys, json, itertools
import numpy as np
G = np.load(sys.argv[1]); V, F, MAT, PIECE = G['V'], G['F'], G['MAT'], G['PIECE']; P0 = np.load(sys.argv[2])
def halfspaces(pts):
    pts = np.unique(np.round(pts, 9), axis=0); H = []
    for a, b, c in itertools.combinations(range(len(pts)), 3):
        n = np.cross(pts[b] - pts[a], pts[c] - pts[a]); l = np.linalg.norm(n)
        if l < 1e-9: continue
        n = n / l; d = n @ pts[a]; s = pts @ n - d
        if (s <= 1e-7).all(): H.append((n, d))
        elif (s >= -1e-7).all(): H.append((-n, -d))
    U = []
    for n, d in H:
        if not any(np.allclose(n, m, atol=1e-7) and abs(d - e) < 1e-7 for m, e in U): U.append((n, d))
    return U
cells = []                                                   # (piece, cell index, halfspaces, sample points)
for pc in np.unique(PIECE):
    m = PIECE == pc; T = V[F[m]]
    if pc.startswith('webbing'):
        # each sweep segment = 4 side quads (8 tris) between ring i and i+1: rebuild rings from the face order (8 tris per segment, caps last)
        nseg = (m.sum() - 4) // 8
        for i in range(nseg):
            pts = T[i * 8:(i + 1) * 8].reshape(-1, 3); cells.append((pc, i, halfspaces(pts), None))
    else:
        cells.append((pc, 0, halfspaces(T.reshape(-1, 3)), None))
samples = {}
for pc in np.unique(PIECE):
    m = PIECE == pc; T = V[F[m]]; S = np.concatenate([T.reshape(-1, 3), T.mean(1), 0.5 * (T[:, 0] + T[:, 1]), 0.5 * (T[:, 1] + T[:, 2]), 0.5 * (T[:, 2] + T[:, 0])]); samples[pc] = S
DESIGN = {frozenset(p) for p in [('hinge pin', 'flange -x'), ('hinge pin', 'flange +x'), ('hinge pin', 'lever knuckle'), ('hinge pin', 'cam block'), ('hinge pin', 'pin head -x'),
          ('hinge pin', 'pin head +x'), ('anchor bar', 'flange -x'), ('anchor bar', 'flange +x'), ('lever knuckle', 'cam block'), ('lever plate', 'lever skirt -x'),
          ('lever plate', 'lever skirt +x'), ('lever plate', 'lever knuckle'), ('lever plate', 'lever finger lip'), ('lever finger lip', 'lever skirt -x'), ('lever finger lip', 'lever skirt +x'),
          ('back plate', 'flange -x'), ('back plate', 'flange +x'), ('back plate foot', 'flange -x'), ('back plate foot', 'flange +x'), ('back plate', 'back plate foot'),
          ('lever skirt -x', 'lever knuckle'), ('lever skirt +x', 'lever knuckle'), ('hinge pin', 'lever skirt -x'), ('hinge pin', 'lever skirt +x'),
          ('lever knuckle', 'flange -x'), ('lever knuckle', 'flange +x'), ('cam block', 'flange -x'), ('cam block', 'flange +x')] + [('cam tooth %d' % k, 'cam block') for k in range(3)] + [('pin head -x', 'flange -x'), ('pin head +x', 'flange +x')]}
bad, design = [], {}
for pc, ci, H, _ in cells:
    if not H: continue
    N = np.array([h[0] for h in H]); D = np.array([h[1] for h in H])
    for qc, S in samples.items():
        if qc == pc: continue
        depth = -(S @ N.T - D).max(1)                         # > 0 = inside by that much
        k = depth > 0.005
        if k.any():
            key = frozenset((pc, qc))
            if key in DESIGN: design[' / '.join(sorted(key))] = max(design.get(' / '.join(sorted(key)), 0), float(depth[k].max()))
            else: bad.append(dict(cell=pc, seg=ci, other=qc, n=int(k.sum()), maxDepthCm=round(float(depth[k].max()), 4), at=S[k][0].round(3).tolist()))
# kept case parts
case = {}
allp = V[np.unique(F.ravel())]
sh = (np.abs(allp[:, 0]) < 25 - 0.005) & (np.abs(allp[:, 1]) < 27 - 0.005) & (allp[:, 2] > 0.005) & (allp[:, 2] < 50 - 0.005); case['shell'] = int(sh.sum())
for pid in ('cpart_00464', 'cpart_00465', 'cpart_00466', 'cpart_00467', 'cpart_00468', 'cpart_00469'):
    B = P0[pid + '_V']; lo, hi = B.min(0) + 0.005, B.max(0) - 0.005; case[pid] = int(((allp > lo) & (allp < hi)).all(1).sum())
env = dict(min=V.min(0).round(3).tolist(), max=V.max(0).round(3).tolist(), inside=bool((V.min(0) >= [-25, -28.5, 0]).all() and (V.max(0) <= [25, 28.5, 51.4]).all()))
res = dict(tris=int(len(F)), cells=len(cells), interference=bad, designedMetalContactsMaxDepthCm={k: round(v, 3) for k, v in design.items()}, caseParts=case, envelope=env)
json.dump(res, open(sys.argv[3], 'w'), indent=1); print(json.dumps(dict(n_bad=len(bad), bad=bad[:8], case=case, env=env), indent=0))
