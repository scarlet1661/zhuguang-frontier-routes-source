# ART-K01-01 shading probe (Claude, user request 2026-11-10): read-only edge scan of the exterior parts for the two classic sources of "unnatural creases":
#   A  a HARD edge (the two faces do not share their corner normals) across a nearly flat fold: a shading line where the surface has no real edge;
#   B  a SMOOTH edge (shared corner normals) across a strong fold between large faces: the turn is smeared over both faces as a wedge-shaped gradient.
# Lengths in metres of the file. numpy only; writes one report. Usage: python k11_edgescan.py <游戏 root> <views json with installedBase> <out json> [path filter]
import sys, os, json, time
import numpy as np
G, VIEWS, OUT = sys.argv[1:4]; FILT = sys.argv[4] if len(sys.argv) > 4 else 'Exterior'; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData'); MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8')); BASE = json.load(open(VIEWS, encoding='utf-8'))['installedBase']['parts']
def unit(a): return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-30)
def angd(a, b): return np.degrees(np.arccos(np.clip((unit(a) * unit(b)).sum(-1), -1, 1)))
def scan(mm, origin):
    tri = mm['sizes'] == 3; st = mm['starts'][tri]; nT = len(st); CI = st[:, None] + np.arange(3)[None, :]; P = mm['V'][mm['corners'][CI]].astype(np.float64); CN = mm['N'][CI].astype(np.float64)
    cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); AR = np.linalg.norm(cr, axis=1) / 2; ok = AR > 1e-10; FN = cr / np.maximum(2 * AR, 1e-30)[:, None]
    vid = np.unique(np.round(P.reshape(-1, 3) / 1e-5).astype(np.int64), axis=0, return_inverse=True)[1].reshape(nT, 3); E = {}
    for f in np.nonzero(ok)[0]:
        for c in range(3): a, b = int(vid[f, c]), int(vid[f, (c + 1) % 3]); E.setdefault((min(a, b), max(a, b)), []).append((int(f), c))
    rows = []
    for k, fs in E.items():
        if len(fs) != 2: continue
        (f1, c1), (f2, c2) = fs; fold = float(angd(FN[f1], FN[f2])); L = float(np.linalg.norm(P[f1, c1] - P[f1, (c1 + 1) % 3]))
        # the edge runs a -> b on face 1 and b -> a on face 2 when both faces are wound alike
        same = vid[f1, c1] == vid[f2, (c2 + 1) % 3]; n1a, n1b = CN[f1, c1], CN[f1, (c1 + 1) % 3]; n2a, n2b = (CN[f2, (c2 + 1) % 3], CN[f2, c2]) if same else (CN[f2, c2], CN[f2, (c2 + 1) % 3])
        split = max(float(angd(n1a, n2a)), float(angd(n1b, n2b))); rows.append((f1, f2, fold, split, L, min(AR[f1], AR[f2]), float(angd((n1a + n1b) / 2, FN[f1])), float(angd((n2a + n2b) / 2, FN[f2]))))
    R = np.array(rows) if rows else np.zeros((0, 8)); fold, split, L, amin = R[:, 2], R[:, 3], R[:, 4], R[:, 5]; hard = split > 2.0
    mid = np.array([(P[int(r[0])].mean(0) * np.array([100, -100, 100]) + np.array(origin)) for r in rows]) if rows else np.zeros((0, 3))
    cls = {'hardFlatUnder3': hard & (fold < 3), 'hard3to8': hard & (fold >= 3) & (fold < 8), 'hard8to20': hard & (fold >= 8) & (fold < 20), 'hardOver20': hard & (fold >= 20),
           'smoothUnder8': ~hard & (fold < 8), 'smooth8to20': ~hard & (fold >= 8) & (fold < 20), 'smooth20to35': ~hard & (fold >= 20) & (fold < 35), 'smoothOver35': ~hard & (fold >= 35)}
    out = {k: {'edges': int(m.sum()), 'lengthM': round(float(L[m].sum()), 2)} for k, m in cls.items()}
    out['smoothStrongLargeFaces'] = {'edges': int((~hard & (fold >= 12) & (amin >= 0.05)).sum()), 'lengthM': round(float(L[~hard & (fold >= 12) & (amin >= 0.05)].sum()), 2)}
    def top(m, n=6): o = np.nonzero(m)[0]; o = o[np.argsort(-L[o])][:n]; return [{'faces': [int(R[i, 0]), int(R[i, 1])], 'foldDeg': round(float(fold[i]), 1), 'splitDeg': round(float(split[i]), 1), 'lengthCm': round(float(L[i]) * 100), 'atUeCm': [round(float(x)) for x in mid[i]]} for i in o]
    out['examples'] = {'hardFlatUnder3': top(cls['hardFlatUnder3']), 'hard3to8': top(cls['hard3to8']), 'smoothStrongLargeFaces': top(~hard & (fold >= 12) & (amin >= 0.05))}
    return out
byb = {}
for p in MAN['parts']:
    if FILT in p['sourcePath']: byb.setdefault(p['fbx'], []).append(p)
res = []
for fb, plist in sorted(byb.items()):
    models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
    for p in plist:
        mm = models[p['id']]; src = 'source'
        if p['id'] in BASE: mm = k1_fbx.batch_models(os.path.join(G, BASE[p['id']]['fbx'].replace('/', os.sep)), wanted={p['id']})[p['id']]; src = 'installed candidate'
        res.append(dict(scan(mm, p['origin']), id=p['id'], name=p['name'], path=p['sourcePath'], file=src, triangles=int((mm['sizes'] == 3).sum())))
res.sort(key=lambda r: -(r['hardFlatUnder3']['lengthM'] + r['hard3to8']['lengthM'] + r['smoothStrongLargeFaces']['lengthM']))
json.dump({'rule': 'see the header of k11_edgescan.py; hard = corner normals differ by more than 2 deg across the edge at either end', 'parts': res}, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)
print('K11_EDGESCAN_OK parts', len(res))
for r in res[:26]: print('%s %-24s tris %5d | hard: flat<3 %3d/%5.1fm  3-8 %3d/%5.1fm  8-20 %3d/%5.1fm  >20 %4d/%6.1fm | smooth: <8 %4d  8-20 %3d/%5.1fm  20-35 %3d/%5.1fm  >35 %3d/%5.1fm | smoothStrongLarge %3d/%5.1fm' % (
    r['id'], r['name'][:24], r['triangles'], r['hardFlatUnder3']['edges'], r['hardFlatUnder3']['lengthM'], r['hard3to8']['edges'], r['hard3to8']['lengthM'], r['hard8to20']['edges'], r['hard8to20']['lengthM'], r['hardOver20']['edges'], r['hardOver20']['lengthM'],
    r['smoothUnder8']['edges'], r['smooth8to20']['edges'], r['smooth8to20']['lengthM'], r['smooth20to35']['edges'], r['smooth20to35']['lengthM'], r['smoothOver35']['edges'], r['smoothOver35']['lengthM'], r['smoothStrongLargeFaces']['edges'], r['smoothStrongLargeFaces']['lengthM']))
