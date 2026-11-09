# ART-K01-01 (Claude, MAIN406): read-only geometry survey of the MAIN406 parts (no Blender). The source meshes are split at hard edges (duplicate
# vertices), so topology is rebuilt by welding equal positions (1e-6 m): a welded edge used by two faces whose corner normals differ is HARD,
# one face only is a true boundary. Reports hard-edge counts by dihedral / length (chamfer budget), boundaries, UV0 / UV1 facts (UV0 is a
# per-face 0..1 tile, UV1 'SourceProjection' runs ~0.01 per metre on the hull), writes work/data/analysis.json.
# Usage: python k1_analyse.py <游戏 root> <source dir> <work dir>
import sys, os, json
from collections import defaultdict
import numpy as np
G, SRC, WORK = sys.argv[1:4]; sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData')
IDX = json.load(open(os.path.join(G, 'Starship-Unreal-Lab/Automation/Evidence/Exterior406/source-index.json'), encoding='utf-8'))
M = k1_fbx.batch_models(os.path.join(SD, 'FBX', 'batch_013.fbx'), wanted={p['id'] for p in IDX['parts']})


def weld(V, tol=1e-6):
    key = np.round(V / tol).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); return inv.ravel()


def survey(mm):
    V = mm['V'] * 100.0; T = k1_fbx.triangles(mm); vi = mm['corners'][T]; W = weld(mm['V']); wi = W[vi]; P = V[vi]
    fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); area = np.linalg.norm(fn, axis=1) / 2; fn = fn / np.maximum(1e-12, 2 * area)[:, None]
    N = mm['N'][T]; E = defaultdict(list)
    for t in range(len(T)):
        for k in range(3):
            a, b = wi[t, k], wi[t, (k + 1) % 3]; E[(min(a, b), max(a, b))].append((t, k, (k + 1) % 3))
    rows, bound, nonman = [], 0, 0
    for (a, b), uses in E.items():
        if len(uses) == 1: bound += 1; continue
        if len(uses) > 2: nonman += 1; continue
        (t1, i1, j1), (t2, i2, j2) = uses
        n1 = {wi[t1, i1]: N[t1, i1], wi[t1, j1]: N[t1, j1]}; n2 = {wi[t2, i2]: N[t2, i2], wi[t2, j2]: N[t2, j2]}
        split = max(np.linalg.norm(n1[a] - n2[a]), np.linalg.norm(n1[b] - n2[b]))
        dih = float(np.degrees(np.arccos(np.clip(fn[t1] @ fn[t2], -1, 1)))); L = float(np.linalg.norm(V[W == a][0] - V[W == b][0]))
        rows.append((split > 1e-3, dih, L))
    R = np.array(rows, float) if rows else np.zeros((0, 3)); hard = R[R[:, 0] > 0]; soft = R[R[:, 0] == 0]
    cnt = lambda d, l: int(((hard[:, 1] > d) & (hard[:, 2] > l)).sum())
    return {'tris': int(len(T)), 'weldedVerts': int(W.max() + 1), 'areaM2': round(float(area.sum()) / 1e4, 2), 'boundaryEdges': bound, 'nonManifold': nonman,
            'hard': int(len(hard)), 'soft': int(len(soft)), 'hardLenM': round(float(hard[:, 2].sum()) / 100, 1),
            'hardBy': {'d>10': cnt(10, 0), 'd>20': cnt(20, 0), 'd>30': cnt(30, 0), 'd>45': cnt(45, 0), 'd>20,L>20cm': cnt(20, 20), 'd>30,L>20cm': cnt(30, 20)},
            'hardDihedralP': np.percentile(hard[:, 1], [10, 50, 90]).round(1).tolist() if len(hard) else [], 'softDihedralP95': float(np.percentile(soft[:, 1], 95).round(1)) if len(soft) else None,
            'microTris(<1mm2)': int((area < 0.01).sum())}


OUT = {}
for p in IDX['parts']:
    mm = M[p['id']]; s = survey(mm); T = k1_fbx.triangles(mm)
    u1 = mm['UV']['SourceProjection'][T]; a1 = np.abs((u1[:, 1, 0] - u1[:, 0, 0]) * (u1[:, 2, 1] - u1[:, 0, 1]) - (u1[:, 2, 0] - u1[:, 0, 0]) * (u1[:, 1, 1] - u1[:, 0, 1])).sum() / 2
    s.update({'name': p['name'], 'phase': p['phase'], 'slots': mm['slots'], 'slotTris': {x: int((mm['mat'] == i).sum()) for i, x in enumerate(mm['slots'])},
              'uv0': 'per-face 0..1 tile (area sum %.1f = tris / 2)' % (np.abs(((lambda U: (U[:, 1, 0] - U[:, 0, 0]) * (U[:, 2, 1] - U[:, 0, 1]) - (U[:, 2, 0] - U[:, 0, 0]) * (U[:, 1, 1] - U[:, 0, 1]))(mm['UV']['UVMap'][T]))).sum() / 2),
              'uv1PerMetre': round(float(np.sqrt(a1 / (s['areaM2']))), 4)})
    OUT[p['id']] = s; print(p['id'], json.dumps(s, ensure_ascii=False))
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); json.dump(OUT, open(os.path.join(WORK, 'data', 'analysis.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
