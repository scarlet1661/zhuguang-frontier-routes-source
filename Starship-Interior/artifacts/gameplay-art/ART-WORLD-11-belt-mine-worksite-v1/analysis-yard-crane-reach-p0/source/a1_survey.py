# Yard crane reach (Claude, user request after MAIN701): survey of the installed 砾环 south yard (belt_mine/reuse02 = staging-p1
# SM_W02_Meadow_StorageYard_LOD2): connected parts with material, bounds, top z; crane turret centre, rope position and radius.
# Usage: python a1_survey.py <MAIN701 source dir> <out json>
import sys, os, json
import numpy as np
SRC, OUT = sys.argv[1:3]; sys.dont_write_bytecode = True; sys.path.insert(0, SRC); import c0_common as C
Y = C.Yard(); T = Y.TRI; n = len(Y.V)
par = list(range(n))
def f(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
key = {}
for i, p in enumerate(np.round(Y.V, 3)):                                                                     # weld coincident vertices
    k = tuple(p)
    if k in key: par[f(i)] = f(key[k])
    else: key[k] = i
for t in T:
    for a, b in ((t[0], t[1]), (t[1], t[2])): par[f(a)] = f(b)
comp = {}
for fi, t in enumerate(T): comp.setdefault(f(t[0]), []).append(fi)
names = {0: 'StructureDark', 1: 'HazardAmber', 2: 'PaintGreen', 3: 'RustPaint'}
parts = []
for k, fs in comp.items():
    P = Y.P[fs].reshape(-1, 3); mats = sorted(set(int(Y.MAT[i]) for i in fs))
    parts.append({'faces': [int(min(fs)), int(max(fs))], 'n': len(fs), 'mat': [names[m] for m in mats], 'min': P.min(0).round(2).tolist(), 'max': P.max(0).round(2).tolist()})
parts.sort(key=lambda p: p['faces'][0])
turret = Y.P[444:468].reshape(-1, 3); rope = Y.P[480:492].reshape(-1, 3); hook = Y.P[492:504].reshape(-1, 3)
tc = (turret.min(0) + turret.max(0)) / 2; rc = (rope.min(0) + rope.max(0)) / 2
rep = {'turretCentreSiteM': tc.round(3).tolist(), 'ropeCentreSiteM': rc.round(3).tolist(), 'radiusM': round(float(np.hypot(*(rc - tc)[:2])), 3),
       'ropeZ': [round(float(rope[:, 2].min()), 2), round(float(rope[:, 2].max()), 2)], 'hookZ': [round(float(hook[:, 2].min()), 2), round(float(hook[:, 2].max()), 2)],
       'boomAzimuthDeg': round(float(np.degrees(np.arctan2(*(rc - tc)[[1, 0]]))), 2), 'parts': parts}
json.dump(rep, open(OUT, 'w'), indent=1)
print({k: v for k, v in rep.items() if k != 'parts'})
for p in parts: print(p)
