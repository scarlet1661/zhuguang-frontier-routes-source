# ART-K01-01 shading repair (Claude, user request 2026-11-10): give coplanar corners that meet at one vertex one normal. numpy only, no Blender, no
# re-export: the base FBX is edited as a node tree (k6_fbxio) and only the normal layer changes; positions, topology, UVs, tangents, materials keep the base bytes.
# DEFECT: in the installed port / starboard candidates the soft creases were blended per face corner (a corner took the directions of the faces across ITS OWN
# hard edges). Two faces of one flat strip that meet at a crease vertex then carry different normals: the strip is shaded as a row of wedges, one per
# triangle, and where two creases meet the wedge runs across the flat face. The source parts have almost none of these edges.
# RULE: at every welded vertex the corners are grouped by (a) equal stored normal (the existing smooth groups) and (b) "flat fan": faces that share an edge at
# this vertex and fold by less than flatDeg. A group whose stored normals disagree by more than splitDeg is a split group; all its corners get one normal,
# the corner-angle-weighted average of the group's face normals (for a straight soft crease this is the bisector the blend already uses on its neighbours).
# Every group without a split keeps its stored normals.
# GUARDS (group left as it is, counted): a stored normal more than authoredDeg off its own face (authored twisted corners); every corner on a triangle that is
# identical to the source and still carries the source normal (a source state, not ours to change); a wide face (width over wideCm) that is flat now and
# would be tilted by more than wideTiltDeg (no new smear across a panel); a new normal more than maxBendDeg off a face of its group.
# Usage: python k12_fans.py <游戏 root> <params json> <out dir>
import sys, os, json, hashlib, math, time
import numpy as np
G, PARAMS, OUT = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx, k6_fbxio as fx
T0 = time.time(); PR = json.load(open(PARAMS, encoding='utf-8')); RU = PR['rule']
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
for d in ('fbx', 'data'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData'); MAN = {p['id']: p for p in json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8'))['parts']}
key = lambda v: tuple(np.round(v / 1e-5).astype(np.int64))
def ang(a, b): return math.degrees(math.acos(max(-1.0, min(1.0, float(a @ b) / max(float(np.linalg.norm(a) * np.linalg.norm(b)), 1e-30)))))
def tris(mm):
    assert (mm['sizes'] == 3).all(); nT = len(mm['starts']); CI = mm['starts'][:, None] + np.arange(3)[None, :]; P = mm['V'][mm['corners'][CI]].astype(np.float64); CN = mm['N'][CI].astype(np.float64)
    cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); AR = np.linalg.norm(cr, axis=1) / 2; FN = cr / np.maximum(2 * AR, 1e-30)[:, None]; return nT, CI, P, CN, AR, FN
def edge_measure(P, CN, AR, FN, VK):
    E = {}; ok = AR > 1e-10
    for f in np.nonzero(ok)[0]:
        for c in range(3): a, b = VK[f][c], VK[f][(c + 1) % 3]; E.setdefault((min(a, b), max(a, b)), []).append((int(f), c))
    out = {'hardFlatUnder3': [0, 0.0], 'hard3to8': [0, 0.0], 'worstSplitOnFlatDeg': 0.0}
    for k, fs in E.items():
        if len(fs) != 2: continue
        (f1, c1), (f2, c2) = fs; fold = ang(FN[f1], FN[f2])
        if fold >= 8: continue
        same = VK[f1][c1] == VK[f2][(c2 + 1) % 3]; n2a, n2b = (CN[f2, (c2 + 1) % 3], CN[f2, c2]) if same else (CN[f2, c2], CN[f2, (c2 + 1) % 3]); split = max(ang(CN[f1, c1], n2a), ang(CN[f1, (c1 + 1) % 3], n2b))
        if split > 2.0:
            r = out['hardFlatUnder3' if fold < 3 else 'hard3to8']; r[0] += 1; r[1] += float(np.linalg.norm(P[f1, c1] - P[f1, (c1 + 1) % 3]))
            if fold < 3: out['worstSplitOnFlatDeg'] = max(out['worstSplitOnFlatDeg'], split)
    return {'hardFlatUnder3': {'edges': out['hardFlatUnder3'][0], 'lengthM': round(out['hardFlatUnder3'][1], 2)}, 'hard3to8': {'edges': out['hard3to8'][0], 'lengthM': round(out['hard3to8'][1], 2)}, 'worstSplitOnFlatDeg': round(out['worstSplitOnFlatDeg'], 1)}
RES = {}
for PID, spec in PR['parts'].items():
    BASEP = gp(spec['fbx']); assert sha(BASEP) == spec['sha256'], PID; B = k1_fbx.batch_models(BASEP)[PID]; nT, CI, P, CN, AR, FN = tris(B); OKF = AR > 1e-10
    S = k1_fbx.batch_models(os.path.join(SD, 'FBX', MAN[PID]['fbx']), wanted={PID})[PID]; sT, sCI, sP, sCN, sAR, sFN = tris(S)
    VK = [[key(P[f, c]) for c in range(3)] for f in range(nT)]; SRCT = {}
    for f in range(sT): SRCT[tuple(sorted(key(v) for v in sP[f]))] = f
    SRCN = np.zeros(nT * 3, bool).reshape(nT, 3)                                       # corner on a source-identical triangle that still carries the source normal
    for f in range(nT):
        sf = SRCT.get(tuple(sorted(VK[f])))
        if sf is None: continue
        sk = [key(v) for v in sP[sf]]
        for c in range(3): SRCN[f, c] = ang(sCN[sf, sk.index(VK[f][c])], CN[f, c]) < 0.1
    LONG = np.maximum(np.maximum(np.linalg.norm(P[:, 1] - P[:, 0], axis=1), np.linalg.norm(P[:, 2] - P[:, 1], axis=1)), np.linalg.norm(P[:, 0] - P[:, 2], axis=1)); WID = 2 * AR / np.maximum(LONG, 1e-30) * 100   # cm
    def cang(f, c):
        a = P[f, (c + 1) % 3] - P[f, c]; b = P[f, (c + 2) % 3] - P[f, c]; return math.acos(max(-1.0, min(1.0, float(a @ b) / max(float(np.linalg.norm(a) * np.linalg.norm(b)), 1e-30))))
    VERT = {}
    for f in range(nT):
        for c in range(3): VERT.setdefault(VK[f][c], []).append((f, c))
    NEWN = CN.copy(); st = {'vertices': len(VERT), 'splitGroups': 0, 'repaired': 0, 'keptAuthored': 0, 'keptSource': 0, 'keptWide': 0, 'keptBend': 0}; moves = []; keptw = []
    for k, fc in VERT.items():
        fc = [(f, c) for f, c in fc if OKF[f]]; n = len(fc)
        if n < 2: continue
        par = list(range(n))
        def find(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        for i in range(n):
            fi, ci = fc[i]; oi = {VK[fi][(ci + 1) % 3], VK[fi][(ci + 2) % 3]}
            for j in range(i + 1, n):
                fj, cj = fc[j]
                if ang(CN[fi, ci], CN[fj, cj]) < RU['sameNormalDeg'] or ((oi & {VK[fj][(cj + 1) % 3], VK[fj][(cj + 2) % 3]}) and ang(FN[fi], FN[fj]) < RU['flatDeg']): par[find(i)] = find(j)
        groups = {}
        for i in range(n): groups.setdefault(find(i), []).append(fc[i])
        for g in groups.values():
            if len(g) < 2 or max(ang(CN[f, c], CN[g[0][0], g[0][1]]) for f, c in g) <= RU['splitDeg']: continue
            st['splitGroups'] += 1
            if max(ang(CN[f, c], FN[f]) for f, c in g) > RU['authoredDeg']: st['keptAuthored'] += 1; continue
            if all(SRCN[f, c] for f, c in g): st['keptSource'] += 1; continue
            nn = sum(FN[f] * cang(f, c) for f, c in g); nn = nn / np.linalg.norm(nn); nn = nn.astype(np.float32).astype(np.float64)
            if max(ang(nn, FN[f]) for f, c in g) > RU['maxBendDeg']: st['keptBend'] += 1; continue
            wide = [(f, c) for f, c in g if WID[f] > RU['wideCm'] and ang(CN[f, c], FN[f]) < 2.0 and ang(nn, FN[f]) > RU['wideTiltDeg']]
            if wide: st['keptWide'] += 1; keptw.append([int(wide[0][0]), int(wide[0][1]), round(float(WID[wide[0][0]]), 1), round(ang(nn, FN[wide[0][0]]), 1)]); continue
            st['repaired'] += 1
            for f, c in g: moves.append(ang(CN[f, c], nn)); NEWN[f, c] = nn
    chg = (np.abs(NEWN - CN).max(-1) > 0); moves = np.array(moves) if moves else np.zeros(1)
    doc = fx.read(BASEP); assert fx.write_bytes(doc) == doc['bytes']; geo = next(n for n in doc['top'] if n.name == 'Objects').one('Geometry'); ln = geo.one('LayerElementNormal')
    assert fx.value(ln.one('MappingInformationType').props[0]) == b'ByPolygonVertex'; direct = fx.value(ln.one('ReferenceInformationType').props[0]) == b'Direct'
    nv = fx.value(ln.one('Normals').props[0]).reshape(-1, 3)
    if direct:
        assert len(nv) == len(B['corners']) and np.array_equal(nv, B['N']); nv2 = nv.copy()
        for f, c in zip(*np.nonzero(chg)): nv2[CI[f, c]] = NEWN[f, c]
        ln.one('Normals').props[0] = fx.array('d', nv2.ravel()); rec = ['LayerElementNormal/Normals']
    else:
        ni = fx.value(ln.one('NormalsIndex').props[0]); assert len(ni) == len(B['corners']) and np.array_equal(nv[ni].reshape(-1, 3), B['N']); add = {}; lst = []; ni2 = ni.copy()
        for f, c in zip(*np.nonzero(chg)):
            t = tuple(NEWN[f, c].tolist())
            if t not in add: add[t] = len(nv) + len(lst); lst.append(NEWN[f, c])
            ni2[CI[f, c]] = add[t]
        ln.one('Normals').props[0] = fx.array('d', np.concatenate([nv.ravel(), np.asarray(lst).ravel()])); ln.one('NormalsIndex').props[0] = fx.array('i', ni2); rec = ['LayerElementNormal/Normals', 'LayerElementNormal/NormalsIndex']
    FBXP = os.path.join(OUT, 'fbx', PID + '.fbx'); tmp = FBXP + '.tmp'; open(tmp, 'wb').write(fx.write_bytes(doc)); os.replace(tmp, FBXP)
    C2 = k1_fbx.batch_models(FBXP)[PID]; assert np.array_equal(C2['N'], NEWN.reshape(-1, 3)) and np.array_equal(C2['V'], B['V']) and np.array_equal(C2['corners'], B['corners']) and np.array_equal(C2['mat'], B['mat'])
    assert all(np.array_equal(C2['UV'][u], B['UV'][u]) for u in B['UV']) and C2['slots'] == B['slots']
    RES[PID] = {'name': MAN[PID]['name'], 'base': spec, 'triangles': nT, 'counts': dict(st, changedCorners=int(chg.sum()), facesWithAChangedCorner=int(chg.any(1).sum())),
                'normalMoveDeg': {'median': round(float(np.median(moves)), 2), 'p90': round(float(np.percentile(moves, 90)), 2), 'max': round(float(moves.max()), 2)}, 'keptWideExamples': keptw[:12],
                'source': edge_measure(sP, sCN, sAR, sFN, [[key(sP[f, c]) for c in range(3)] for f in range(sT)]), 'before': edge_measure(P, CN, AR, FN, VK), 'after': edge_measure(P, NEWN, AR, FN, VK),
                'fbx': {'path': 'fbx/%s.fbx' % PID, 'sha256': sha(FBXP), 'bytes': os.path.getsize(FBXP), 'changedRecords': rec}}
    json.dump({'rule': 'corner = [triangle, corner 0..2]; old / new = unit normals in the file frame', 'part': PID, 'columns': ['triangle', 'corner', 'oldX', 'oldY', 'oldZ', 'newX', 'newY', 'newZ', 'moveDeg'],
               'corners': [[int(f), int(c)] + [round(float(x), 6) for x in CN[f, c]] + [round(float(x), 6) for x in NEWN[f, c]] + [round(ang(CN[f, c], NEWN[f, c]), 2)] for f, c in zip(*np.nonzero(chg))]},
              open(os.path.join(OUT, 'data', 'normal-delta-%s.json' % PID), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False)
    r = RES[PID]; print(PID, r['name'], json.dumps(r['counts']), 'move', r['normalMoveDeg'], '\n    source', r['source'], '\n    before', r['before'], '\n    after ', r['after'])
json.dump({'task': PR['task'], 'rule': RU, 'parts': RES, 'seconds': round(time.time() - T0, 1)}, open(os.path.join(OUT, 'data', 'fans-log.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('K12_FANS_OK', round(time.time() - T0, 1))
