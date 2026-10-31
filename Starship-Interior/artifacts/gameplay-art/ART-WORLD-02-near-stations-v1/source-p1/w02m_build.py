# ART-WORLD-02 P1 (Claude): build every unit (piece / child / chunk) x LOD from w02m_pieces, write the Blender input, the review OBJ
# and the collision proposals. CPU, numpy only.
#   mesh/<unit>_LOD<n>.npz   V (site m), F (triangles, per shell, no welding across shells), slot index per triangle, UV0 per corner
#   obj/<unit>_LOD<n>.obj    site-space triangles (metres, no matrix), usemtl per slot
#   data/build.json          units: station, piece, logical piece, child, chunk, pivot, slots (one ordered list for all LODs), per-LOD
#                            triangle counts / bounds, elements (role, reason, collision ids or the proxy that covers them)
#   data/collision_<st>.json proposals: box (centre / half / axisX / axisZ) or convex (pointsSiteM + hullFaces, exact hull), stable ids
# UV0: box projection in site metres, 4 m per UV unit (the 006A / 006B convention), dominant axis of each triangle's normal.
# Usage: python w02m_build.py <source-p1 dir> <游戏 root> <work dir>
import sys, os, json, math, hashlib
import numpy as np
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w02m_kit as K, w02m_pieces as P, exact_hull as EH
MAIN262 = ('Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-02-near-stations-main262.json', '1e9539d9edc9dc3a8783487540b2f100e5701a3ee728749ffb803517964a03ff')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
if sha(os.path.join(ROOT, MAIN262[0])) != MAIN262[1]:
    raise SystemExit('MAIN262 contract changed')
C262 = json.load(open(os.path.join(ROOT, MAIN262[0]), encoding='utf-8'))
for d in ('mesh', 'obj', 'data'):
    os.makedirs(os.path.join(WORK, d), exist_ok=True)
ORDER = list(P.SLOTS); UVM = 4.0


def unit_name(st, piece, child, chunk, nch):
    return 'SM_W02_%s_%s%s%s' % (st.capitalize(), piece, '_' + child if child else '', '_C%d' % chunk if nch > 1 else '')


def flatten(M, chunk):
    """triangles of one chunk: V, F, slot names, element ids (shell-local indexing, fan triangulation of convex polygons)"""
    V, F, S, E = [], [], [], []
    for s in M.shells:
        if s['C'] != chunk:
            continue
        b = sum(len(v) for v in V); V.append(s['V'])
        for f, sl in zip(s['F'], s['S']):
            for k in range(1, len(f) - 1):
                F.append((b + f[0], b + f[k], b + f[k + 1])); S.append(sl); E.append(s['E'])
    return (np.vstack(V) if V else np.zeros((0, 3))), np.array(F, int).reshape(-1, 3), S, E


def uv_box(V, F):
    T = V[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ax = np.argmax(np.abs(n), axis=1)
    pick = {0: (1, 2), 1: (0, 2), 2: (0, 1)}; UV = np.zeros((len(F), 3, 2))
    for k, (a, b) in pick.items():
        m = ax == k; UV[m, :, 0] = T[m][:, :, a] / UVM; UV[m, :, 1] = T[m][:, :, b] / UVM
    return UV


pivot = {(st, q['id']): q['proposedPivotSiteM'] for st in P.PIECES for q in C262['pieces'][st]}
units, coll = {}, {st: [] for st in P.PIECES}
for st in P.PIECES:
    for piece in P.PIECES[st]:
        logical = P.LOGICAL.get(piece, piece); nch = P.CHUNKS.get((st, piece), 1); built = [P.build(st, piece, lod) for lod in range(3)]
        for child in built[0]:
            for ch in range(nch):
                name = unit_name(st, piece, child, ch, nch); per = []
                for lod in range(3):
                    M = built[lod][child]; V, F, S, E = flatten(M, ch); per.append((V, F, S, E))
                used = sorted({s for _, _, S, _ in per for s in S}, key=ORDER.index)
                rec = units[name] = {'unit': name, 'station': st, 'piece': piece, 'logical': logical, 'child': child, 'chunk': ch if nch > 1 else None,
                                     'pivotSiteM': pivot[(st, logical)], 'slots': [P.SLOTS[s] for s in used], 'slotKeys': used, 'lods': []}
                enames = sorted({e for _, _, _, E in per for e in E})
                for lod, (V, F, S, E) in enumerate(per):
                    si = np.array([used.index(s) for s in S], int); ei = np.array([enames.index(e) for e in E], int); UV = uv_box(V, F); fn = '%s_LOD%d' % (name, lod)
                    np.savez(os.path.join(WORK, 'mesh', fn + '.npz'), V=V, F=F, S=si, E=ei, UV=UV)
                    with open(os.path.join(WORK, 'obj', fn + '.obj'), 'w', encoding='utf-8', newline='\n') as fh:
                        fh.write('# %s - site-space metres (station165), no matrix; triangles in the FBX polygon order; g = element, usemtl = slot\n' % fn)
                        for v in V:
                            fh.write('v %r %r %r\n' % tuple(float(x) for x in v))
                        cur = None
                        for f, e_, k in zip(F, ei, si):                          # same face order as the FBX; g / usemtl only where they change
                            if (e_, k) != cur:
                                fh.write('g %s\nusemtl %s\n' % (enames[e_], rec['slots'][k])); cur = (e_, k)
                            fh.write('f %d %d %d\n' % tuple(int(i) + 1 for i in f))
                    rec['lods'].append({'lod': lod, 'triangles': int(len(F)), 'vertices': int(len(V)), 'boundsSiteM': [V.min(0).tolist(), V.max(0).tolist()],
                                        'slotsUsed': sorted({int(x) for x in si}), 'npz': 'mesh/%s.npz' % fn, 'obj': 'obj/%s.obj' % fn})
                rec['elementNames'] = enames
                M0 = built[0][child]                                     # elements of this unit (LOD0)
                rec['elements'] = []
                for eid, e in M0.elems.items():
                    if not any(s['E'] == eid and s['C'] == ch for s in M0.shells):
                        continue
                    rec['elements'].append({'id': eid, 'role': e['role'], 'reason': e['reason'], 'proxy': e['proxy']})
        # collision proposals of the opaque child, LOD0 descriptors (one LOD-independent set)
        M0 = built[0]['']; prox = K.proxies(M0)
        for eid, plist in prox.items():
            for k, p in enumerate(plist):
                pid = 'W02_%s_%s__%s__%02d' % (st.capitalize(), piece, eid, k); u = unit_name(st, piece, '', p['chunk'], nch)
                row = {'id': pid, 'name': pid, 'partIds': [u], 'piece': piece, 'logical': logical, 'elementId': eid, 'chunk': p['chunk'] if nch > 1 else None,
                       'units': 'm', 'sourceFrame': 'station165'}
                if p['shape'] == 'box':
                    A = np.asarray(p['axes'], float)
                    if np.linalg.det(A) < 0:                             # right-handed axisX / axisY / axisZ (a box is symmetric)
                        A[2] = -A[2]
                    row.update(shape='box', centre=[float(x) for x in p['c']], half=[float(x) for x in p['h']], axisX=[float(x) for x in A[0]], axisZ=[float(x) for x in A[2]])
                else:
                    Pu, Fh, stt = EH.hull(p['points']); used = sorted({i for f in Fh for i in f}); rid = {o: n for n, o in enumerate(used)}
                    row.update(shape='convex', pointsSiteM=[[float(x) for x in Pu[i]] for i in used], hullFaces=[[rid[i] for i in f] for f in Fh],
                               hullVertexCount=len(used), hullCheck=EH.verify(Pu[used], [[rid[i] for i in f] for f in Fh]))
                coll[st].append(row)
for st in P.PIECES:
    json.dump({'station': st, 'sourceFrame': 'station165', 'units': 'm', 'count': len(coll[st]), 'budget': C262['collision']['initialBudgetPerStation'],
               'convexVertexBudget': C262['collision']['convexVertexBudget'], 'proposals': coll[st]},
              open(os.path.join(WORK, 'data', 'collision_%s.json' % st), 'w', encoding='utf-8'), indent=1)
json.dump({'schema': 'w02m-build/1', 'uvMetresPerUnit': UVM, 'slotOrder': [P.SLOTS[k] for k in ORDER], 'units': list(units.values())},
          open(os.path.join(WORK, 'data', 'build.json'), 'w', encoding='utf-8'), indent=1)
tot = {st: [sum(u['lods'][l]['triangles'] for u in units.values() if u['station'] == st) for l in range(3)] for st in P.PIECES}
print('W02M_BUILD units', len(units), 'triangles', tot, 'proposals', {st: len(coll[st]) for st in P.PIECES},
      'max hull vertices', max((r.get('hullVertexCount', 0) for st in coll for r in coll[st])),
      'hull checks ok', all(r['hullCheck']['ok'] for st in coll for r in coll[st] if r['shape'] == 'convex'), flush=True)
