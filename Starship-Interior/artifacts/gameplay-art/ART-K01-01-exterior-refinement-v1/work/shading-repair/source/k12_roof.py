# ART-K01-01 shading repair, rear-roof step (Claude, user request 2026-11-10): remove the uneven shading streaks ("wrinkles") on the rear roof of Hull_Main without
# touching geometry. numpy only, no Blender, no re-export; the base FBX is edited as a node tree (k6_fbxio) and only the normal layer changes.
# CAUSE: the stored corner normals are smooth normals averaged by TRIANGLE AREA. Along one fold line the average then depends on how each side
# happens to be triangulated, so neighbouring vertices of the same fold carry different normals and a flat panel is shaded with diagonal streaks.
# FIX: for every vertex of the chosen region and every smooth group there (corners that already share one stored normal - the existing hard /
# soft edge layout is kept), the normal becomes the average of the adjacent face normals weighted by the CORNER ANGLE. That average does not
# depend on the triangulation: every vertex inside a straight fold gets the same normal, and a panel shades as one even gradient.
# Guards: a group whose stored normal is not explained by the area average (more than autoTolDeg away: an authored normal) is left alone; a new
# normal must face every face of its group; positions, topology, UVs, tangents, materials and every other record keep the base bytes.
# SCOPE NOTE: the angle rule is right for the roll-off bands of the rear roof (checked in close CPU frames). It is NOT a whole-hull rule: on the port side walls it
# tilts 5-6 m2 panels by up to 7 degrees, and the panel-area variant ('patchAreaAngle') draws the y = +-120 folds on the roof and bends the fore roll. Both stay trials.
# Usage: python k12_roof.py <游戏 root> <params json> <out dir>   (called by k12_build.py with the output of k12_fans.py as its base)
import sys, os, json, hashlib, math, time
import numpy as np
G, PARAMS, OUT = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx, k6_fbxio as fx
T0 = time.time(); PR = json.load(open(PARAMS, encoding='utf-8')); PID = PR['part']
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
for d in ('fbx', 'data'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
BASEP = gp(PR['base']['fbx']); assert sha(BASEP) == PR['base']['sha256']; SCOPE = json.load(open(gp(PR['scope']['path']), encoding='utf-8')); assert sha(gp(PR['scope']['path'])) == PR['scope']['sha256']
B = k1_fbx.batch_models(BASEP)[PID]; nT = len(B['starts']); CI = B['starts'][:, None] + np.arange(3)[None, :]; P = B['V'][B['corners'][CI]]; CN = B['N'][CI]
cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); AR = np.linalg.norm(cr, axis=1) / 2; FN = cr / np.maximum(2 * AR, 1e-30)[:, None]; OKF = AR > 1e-10
GRP = np.full(nT, 'other', object)
for k, v in SCOPE['protectedSets'].items():
    if k != 'notProposed': GRP[v['baseTriangles']] = k
SFB = np.array(SCOPE['mapping']['sourceFaceOfBaseTriangle']); TOF = {int(s): t for t, s in enumerate(SFB) if s >= 0}
for k, v in SCOPE['protectedSets']['notProposed'].items(): GRP[[TOF[s] for s in v['sourceFaces']]] = k
for k, v in SCOPE['blockFaces'].items(): GRP[[r[1] for r in v]] = k
SEL = np.zeros(nT, bool)
for b in PR['region']['blocks']: SEL |= (GRP == b) if b != '*' else True
key = lambda v: tuple(np.round(v / 1e-5).astype(np.int64)); VERT = {}
for f in range(nT):
    for c in range(3): VERT.setdefault(key(P[f, c]), []).append((f, c))
def ang(a, b): return math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b) / max(float(np.linalg.norm(a) * np.linalg.norm(b)), 1e-30)))))
def cang(f, c):
    a = P[f, (c + 1) % 3] - P[f, c]; b = P[f, (c + 2) % 3] - P[f, c]; return math.acos(max(-1.0, min(1.0, float(a @ b) / max(float(np.linalg.norm(a) * np.linalg.norm(b)), 1e-30))))
# ---------------------------------------------------------------- weights. 'angle': corner angle only. 'patchAreaAngle': corner angle x area of the whole flat panel the
# face belongs to (the usual hard-surface rule: a large flat panel keeps its own normal and the small faces beside it carry the turn; unlike the stored triangle-area
# average it does not depend on how the panel is cut into triangles). A panel = faces connected over shared edges whose normals stay within coplanarDeg of the seed face
# (seeds in order of falling area, so the result is deterministic and cannot drift along a curved surface).
WMODE = PR['rule'].get('weight', 'angle'); PATCH = np.full(nT, -1); PA = np.zeros(0)
if WMODE == 'patchAreaAngle':
    VID = {k: i for i, k in enumerate(VERT)}; vid = np.array([[VID[key(P[f, c])] for c in range(3)] for f in range(nT)]); EF = {}
    for f in np.nonzero(OKF)[0]:
        for c in range(3): a, b = int(vid[f, c]), int(vid[f, (c + 1) % 3]); EF.setdefault((min(a, b), max(a, b)), []).append(int(f))
    NB = [[] for _ in range(nT)]
    for fs in EF.values():
        for i in fs: NB[i] += [j for j in fs if j != i]
    CT = math.cos(math.radians(PR['rule']['coplanarDeg'])); pa = []
    for s in np.argsort(-AR, kind='stable'):
        if PATCH[s] >= 0 or not OKF[s]: continue
        PATCH[s] = len(pa); q = [int(s)]; a = 0.0
        while q:
            f = q.pop(); a += float(AR[f])
            for g in NB[f]:
                if PATCH[g] < 0 and float(FN[g] @ FN[s]) > CT: PATCH[g] = len(pa); q.append(g)
        pa.append(a)
    PA = np.array(pa); CAP = float(PR['rule'].get('panelAreaCapM2', 1e30))             # panels above the cap count alike: real panels meet as equals, narrow trim faces count by their size
    def wt(f, c): return cang(f, c) * min(float(PA[PATCH[f]]), CAP)
else:
    assert WMODE == 'angle'
    def wt(f, c): return cang(f, c)
GT = PR['rule']['sameNormalDeg']; AT = PR['rule']['autoTolDeg']; NEWN = CN.copy(); stat = {'vertices': 0, 'groups': 0, 'changedGroups': 0, 'keptAuthored': 0, 'unchangedSmall': 0}; moves = []; kept = []
for k, fc in VERT.items():
    if not any(SEL[f] for f, c in fc): continue
    stat['vertices'] += 1; left = list(fc)
    while left:
        f0, c0 = left[0]; g = [(f, c) for f, c in left if ang(CN[f, c], CN[f0, c0]) < GT]; left = [x for x in left if x not in g]
        if not any(SEL[f] for f, c in g): continue                                   # a group of neighbour faces only (hard edge to the region): not ours
        stat['groups'] += 1; gg = [(f, c) for f, c in g if OKF[f]]
        if not gg: continue
        ns = CN[f0, c0]; n_ar = sum(FN[f] * AR[f] for f, c in gg); a_auto = ang(ns, n_ar)
        if a_auto > AT: stat['keptAuthored'] += 1; kept.append([int(f0), int(c0), round(a_auto, 2)]); continue
        nn = sum(FN[f] * wt(f, c) for f, c in gg); nn = nn / np.linalg.norm(nn); nn = nn.astype(np.float32).astype(np.float64); d = ang(ns, nn)
        bo = max(ang(ns, FN[f]) for f, c in gg); bn = max(ang(nn, FN[f]) for f, c in gg)
        if bn > PR['rule'].get('maxBendDeg', 60.0) and bn > bo: stat['keptSharp'] = stat.get('keptSharp', 0) + 1; continue      # a group over a very sharp fold: no average is good there, so the stored normal stays
        if d < PR['rule']['minChangeDeg']: stat['unchangedSmall'] += 1; continue
        stat['changedGroups'] += 1; moves.append(d)
        for f, c in g: NEWN[f, c] = nn
chg = (np.abs(NEWN - CN).max(-1) > 0); faces_ch = np.nonzero(chg.any(1))[0]; moves = np.array(moves)
# ---------------------------------------------------------------- shading measures on the region, before and after
E = {}
for f in np.nonzero(SEL)[0]:
    for c in range(3): a, b = key(P[f, c]), key(P[f, (c + 1) % 3]); E.setdefault((min(a, b), max(a, b)), []).append((int(f), c))
def measures(N):
    dm = []; sp = []
    for k, fs in E.items():
        if len(fs) == 2 and ang(FN[fs[0][0]], FN[fs[1][0]]) < 0.5:               # a diagonal inside one plane: mid-diagonal normal against the mid of the two opposite corners
            (f1, c1), (f2, c2) = fs; dm.append(abs(ang((N[f1, c1] + N[f1, (c1 + 1) % 3]) / 2, FN[f1]) - ang((N[f1, (c1 + 2) % 3] + N[f2, (c2 + 2) % 3]) / 2, FN[f1])))
    fw = []
    for k, fs in E.items():
        if len(fs) == 2 and ang(FN[fs[0][0]], FN[fs[1][0]]) >= 1.0:              # a fold: the normals at its two ends (same smooth group) should agree when the two planes do not change along it
            (f1, c1), (f2, c2) = fs; fw.append(ang(N[f1, c1], N[f1, (c1 + 1) % 3]))
    dm = np.array(dm); fw = np.array(fw); sf = np.nonzero(SEL & OKF)[0]; bend = np.degrees(np.arccos(np.clip((N[sf] * FN[sf][:, None, :]).sum(-1), -1, 1)))      # corner normal against its own face
    spread = np.degrees(np.arccos(np.clip(np.minimum(np.minimum((N[sf, 0] * N[sf, 1]).sum(-1), (N[sf, 1] * N[sf, 2]).sum(-1)), (N[sf, 2] * N[sf, 0]).sum(-1)), -1, 1))); big = AR[sf] >= 0.25
    return {'faceBendDeg': {'areaMean': round(float((bend.mean(1) * AR[sf]).sum() / AR[sf].sum()), 2), 'largeFacesOver8': int(((bend.max(1) > 8) & big).sum()), 'largeFaces': int(big.sum())},
            'cornerSpreadDeg': {'areaMean': round(float((spread * AR[sf]).sum() / AR[sf].sum()), 2), 'median': round(float(np.median(spread)), 2), 'max': round(float(spread.max()), 2)}, 'planarDiagonals': int(len(dm)), 'diagonalMismatchDeg': {'median': round(float(np.median(dm)), 2), 'p90': round(float(np.percentile(dm, 90)), 2), 'max': round(float(dm.max()), 2), 'over1': int((dm > 1).sum()), 'over2': int((dm > 2).sum())},
            'foldEdges': int(len(fw)), 'normalChangeAlongFoldDeg': {'median': round(float(np.median(fw)), 2), 'p90': round(float(np.percentile(fw, 90)), 2), 'max': round(float(fw.max()), 2), 'over2': int((fw > 2).sum())}}
MB, MA = measures(CN), measures(NEWN)
# ---------------------------------------------------------------- the FBX: only the normal layer
doc = fx.read(BASEP); assert fx.write_bytes(doc) == doc['bytes']; geo = next(n for n in doc['top'] if n.name == 'Objects').one('Geometry'); ln = geo.one('LayerElementNormal')
assert fx.value(ln.one('MappingInformationType').props[0]) == b'ByPolygonVertex' and fx.value(ln.one('ReferenceInformationType').props[0]) == b'IndexToDirect'
nv = fx.value(ln.one('Normals').props[0]).reshape(-1, 3); ni = fx.value(ln.one('NormalsIndex').props[0]); assert len(ni) == len(B['corners']) and np.array_equal(nv[ni].reshape(-1, 3), B['N'])
add = {}; lst = []; ni2 = ni.copy()
for f, c in zip(*np.nonzero(chg)):
    t = tuple(NEWN[f, c].tolist())
    if t not in add: add[t] = len(nv) + len(lst); lst.append(NEWN[f, c])
    ni2[CI[f, c]] = add[t]
ln.one('Normals').props[0] = fx.array('d', np.concatenate([nv.ravel(), np.asarray(lst).ravel()])); ln.one('NormalsIndex').props[0] = fx.array('i', ni2)
FBXP = os.path.join(OUT, 'fbx', PID + '.fbx'); tmp = FBXP + '.tmp'; open(tmp, 'wb').write(fx.write_bytes(doc)); os.replace(tmp, FBXP)
C2 = k1_fbx.batch_models(FBXP)[PID]; assert np.array_equal(C2['N'], NEWN.reshape(-1, 3)) and np.array_equal(C2['V'], B['V']) and np.array_equal(C2['corners'], B['corners']) and np.array_equal(C2['mat'], B['mat'])
assert all(np.array_equal(C2['UV'][k], B['UV'][k]) for k in B['UV']) and C2['slots'] == B['slots']
bygrp = {}
for f in faces_ch: bygrp[GRP[f]] = bygrp.get(GRP[f], 0) + 1
LOG = {'task': PR['task'], 'part': PID, 'base': PR['base'], 'region': PR['region'], 'rule': PR['rule'], 'counts': dict(stat, changedCorners=int(chg.sum()), facesWithAChangedCorner=int(len(faces_ch)), facesByGroup=bygrp, normalEntriesAdded=len(lst)),
       'normalMoveDeg': {'median': round(float(np.median(moves)), 2), 'p90': round(float(np.percentile(moves, 90)), 2), 'max': round(float(moves.max()), 2)}, 'keptAuthoredGroups': kept[:40],
       'before': MB, 'after': MA, 'fbx': {'path': 'fbx/%s.fbx' % PID, 'sha256': sha(FBXP), 'bytes': os.path.getsize(FBXP), 'changedRecords': ['LayerElementNormal/Normals', 'LayerElementNormal/NormalsIndex']}, 'seconds': round(time.time() - T0, 1)}
json.dump(LOG, open(os.path.join(OUT, 'data', 'normals-log.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'rule': 'corner = [baseTriangle, corner 0..2]; old / new = unit normals in the file frame (x forward, -y starboard, z up)', 'part': PID, 'base': PR['base'], 'candidate': LOG['fbx'],
           'columns': ['baseTriangle', 'corner', 'group', 'oldX', 'oldY', 'oldZ', 'newX', 'newY', 'newZ', 'moveDeg'],
           'corners': [[int(f), int(c), GRP[f]] + [round(float(x), 6) for x in CN[f, c]] + [round(float(x), 6) for x in NEWN[f, c]] + [round(ang(CN[f, c], NEWN[f, c]), 2)] for f, c in zip(*np.nonzero(chg))]},
          open(os.path.join(OUT, 'data', 'normal-delta.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False)
print('K12_ROOF_OK', json.dumps({k: LOG[k] for k in ('counts', 'normalMoveDeg', 'before', 'after', 'fbx')}, ensure_ascii=False))
