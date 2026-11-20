# MAIN713 C02 shoulder (Claude): survey the bright face of the P2 C02 display at the approach-far camera.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); import k8_attr as KA
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-13-belt-mine-rocks-v1'
P2 = GA + r'\uv0fix-c00-cluster-p2\fbx\SM_W04_Mine_RockB_C02RidgeFront713UV.fbx'
S = json.load(open(os.path.join(os.path.dirname(HERE), 'r5', 'survey.json'), encoding='utf-8')); cam = S['camera']; E = np.array(cam['eyeCm']) / 100.0; BAS = np.array(cam['basis'])
SD = np.array(S['light']['towardsLightUe']); SD /= np.linalg.norm(SD)
row = S['instances']['C02']['row']; AX = np.array([row[k + 'AxisUe'] for k in 'xyz'])
m = KA.unpack(P2); W = (np.array(row['locationUeCm']) + m['vertices'][:, [1, 0, 2]] * row['scale'] @ AX) / 100.0; T = m['indices']
fn = np.cross(W[T[:, 1]] - W[T[:, 0]], W[T[:, 2]] - W[T[:, 0]]); ar = 0.5 * np.linalg.norm(fn, axis=1); fn /= np.maximum(2 * ar, 1e-12)[:, None]
cen = W[T].mean(1); tocam = E - cen; dist = np.linalg.norm(tocam, axis=1); tocam /= dist[:, None]
f = 640 / np.tan(np.radians(cam['fov'] / 2))
def proj(P):
    c = (P - E) @ BAS.T; return np.stack([640 + f * c[..., 1] / c[..., 0], 360 - f * c[..., 2] / c[..., 0]], -1)
np.savez(os.path.join(HERE, 'c02_p2_site.npz'), V=W, F=T)
seed = [8, 6, 7, 5]
print('verts', len(W), 'tris', len(T), 'smoothing', None)
for i in seed + [21, 26, 39, 41, 20, 2]:
    print(i, 'area m2 %.0f' % ar[i], 'n', np.round(fn[i], 3), 'n.s %.3f' % (fn[i] @ SD), 'n.v %.3f' % (fn[i] @ tocam[i]), 'dist %.0f' % dist[i], 'scr', np.round(proj(W[T[i]]), 1).tolist())
# coplanar-ish region grow from the seeds over shared edges (angle <= 12 deg to seed mean)
from collections import defaultdict
ed = defaultdict(list)
for k, t in enumerate(T):
    for j in range(3): ed[(min(t[j], t[(j + 1) % 3]), max(t[j], t[(j + 1) % 3]))].append(k)
nb = defaultdict(set)
for v in ed.values():
    for a in v:
        for b in v:
            if a != b: nb[a].add(b)
mn = (fn[seed] * ar[seed, None]).sum(0); mn /= np.linalg.norm(mn)
for ang in (8, 15, 25):
    grp = set(seed); fr = list(seed)
    while fr:
        k = fr.pop()
        for h in nb[k]:
            if h not in grp and fn[h] @ mn >= np.cos(np.radians(ang)): grp.add(h); fr.append(h)
    print('grow', ang, sorted(grp), 'area %.0f' % ar[list(grp)].sum())
print('mean n', np.round(mn, 4), 'n.s %.3f' % (mn @ SD), 'n.v %.3f' % (mn @ tocam[seed].mean(0)))
# grey brightness model
print('L grey', 27 + 147.5 * max(0, mn @ SD))
# screen silhouette of C02 polygon: bounding box of all projected verts
p = proj(W); print('C02 screen bbox', p.min(0).round(1), p.max(0).round(1))
# per-edge info for seed group boundary
json.dump(dict(mean_n=mn.tolist(), seed=seed), open(os.path.join(HERE, 'face.json'), 'w'))
