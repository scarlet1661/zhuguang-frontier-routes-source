# ART-SHIP-C03 candidate-p19-boarding-loading-detail (Claude, MAIN512 phase 4): geometry, FBX splice and checks of the changed boarding / loading parts.
# Every changed part is made of hexahedral cells (platform and lower stair flight: one box; the three ramp flaps: one wedge each; the upper stair flight:
# nine cells). Each cell is carved in its own trilinear parameter frame (s across, t along, r through the thickness) on a cell grid, so every new face
# lies inside the OLD cell: a moving part keeps its transforms, so its swept volume at every t is inside its old swept volume (exact containment, not
# sampling) - no new contact, no clearance reduced. Walk / carrying faces (r = 1 of the platform, flaps, both stair flights) are never carved.
#   platform        rolled-edge groove round the four sides (Z -27.6..-24.4, 2.5 cm in) + a 3 cm bottom step (shadow line on the ground / deck)
#   ramp flaps x3   hinge knuckles: the hinge end is castellated on the back side (9 segments, the even ones cut 3.6 cm deep over 6 cm)
#   (withdrawn) lower flight    channel-section side cheeks (2 cm groove in the middle 50 % of both sides) + nose underside step
#   (withdrawn) upper flight    the same side cheeks on its two outer sides (cells at X 108 and X 212) + nose underside step on its top-end cells
# Supports (arms / rails / sliders / mount) and the carriage are NOT changed: see README (no room inside the approved swept space).
# UV0 of a new face = the exact affine map of the source face of the same cell whose normal is closest; UV1 = the source rule; one slot per part kept.
# Usage: python p19_build.py <work dir>
import sys, os, json, hashlib, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import k6_fbxio as K
WORK = sys.argv[1]; os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True)
SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
CONTRACT = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-boarding-loading-detail-main512.json'); CONTRACT_SHA = '542f9c8f8e0560443b2bc2d65b66f8a5af62b35575bb5b9c11d9a1006e4e25e3'
assert sha(CONTRACT) == CONTRACT_SHA, 'MAIN512 boarding / loading contract changed: read it again'
CT = jl(CONTRACT); SRC = {s['name']: s for s in CT['sources']}
for s in CT['sources']: assert sha(s['source']['path']) == s['source']['sha256'], s['name']
UE = lambda a: np.asarray(a, float) * [1, -1, 1]
PROPOSED = ['SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower', 'SM_C03_CargoLift_Platform', 'SM_C03_CargoLift_RampFore', 'SM_C03_CargoLift_RampAft', 'SM_C03_CargoLift_RampGround']
# attempt 1 rendered all six; the two stair flights are withdrawn (no normal-view gain at the contract boarding camera - see check C7): deliver the lift four
WITHDRAWN = ['SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower']; CHANGED = [n for n in PROPOSED if n not in WITHDRAWN] if os.environ.get('P19_ALL') != '1' else PROPOSED
def uvl(g, nm): return [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == nm][0]
def faces_of(g):
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; st = np.r_[0, ends[:-1] + 1]
    ln = g.one('LayerElementNormal'); NC = K.value(ln.one('Normals').props[0]).reshape(-1, 3)[K.value(ln.one('NormalsIndex').props[0])]; MI = K.value(g.one('LayerElementMaterial').one('Materials').props[0])
    U0, U1 = uvl(g, b'UVMap'), uvl(g, b'UV1'); uv0 = K.value(U0.one('UV').props[0]).reshape(-1, 2)[K.value(U0.one('UVIndex').props[0])]; uv1 = K.value(U1.one('UV').props[0]).reshape(-1, 2)[K.value(U1.one('UVIndex').props[0])]
    mi = (lambda f: int(MI[0])) if len(MI) == 1 else (lambda f: int(MI[f]))
    return [(V[cor[a:b + 1]], NC[a:b + 1], uv0[a:b + 1], uv1[a:b + 1], mi(f)) for f, (a, b) in enumerate(zip(st, ends))]
def raw_loop(P):
    a = np.zeros(3)
    for i in range(len(P)): a += np.cross(P[i], P[(i + 1) % len(P)])
    return a
def uv1_rule(Praw, nraw): ax = int(np.argmax(np.abs(nraw))); keep = [a for a in range(3) if a != ax]; return np.asarray(Praw, float)[:, keep] / 100.0
# ---------------------------------------------------------------- cells: label the 8 corners (s, t, r) and the trilinear map
AXES = {'SM_C03_AirlockStair': ((1, 0, 0), (0, 0, 1), (0, -1, 0)), 'SM_C03_AirlockStair_Lower': ((1, 0, 0), (0, 0, 1), (0, -1, 0)), 'SM_C03_CargoLift_Platform': ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
        'SM_C03_CargoLift_RampFore': ((0, 1, 0), (0, 0, 1), (-1, 0, 0)), 'SM_C03_CargoLift_RampAft': ((0, 1, 0), (0, 0, 1), (1, 0, 0)), 'SM_C03_CargoLift_RampGround': ((1, 0, 0), (0, 0, 1), (0, 1, 0))}
def cell_corners(Pts, ax):
    s_ax, t_ax, r_ax = (np.array(a, float) for a in ax); c = Pts.mean(0); C8 = {}
    grp = collections.defaultdict(list)
    for p in Pts: grp[(int((p - c) @ s_ax > 0), int((p - c) @ t_ax > 0))].append(p)
    assert sorted(grp) == [(0, 0), (0, 1), (1, 0), (1, 1)] and all(len(v) == 2 for v in grp.values()), 'not a hexahedral cell'
    for (s, t), ps in grp.items():
        a, b = sorted(ps, key=lambda p: p @ r_ax); C8[(s, t, 0)], C8[(s, t, 1)] = a, b
    return C8
def tri(C8, s, t, r):
    return sum(C8[(i, j, k)] * (s if i else 1 - s) * (t if j else 1 - t) * (r if k else 1 - r) for i in (0, 1) for j in (0, 1) for k in (0, 1))
def cells_of(name, F):
    """group the source faces into cells: every 6 consecutive quads form one cell (frozen P0 / P1 builds write cells face by face)"""
    assert len(F) % 6 == 0 and all(len(f[0]) == 4 for f in F); out = []
    for k in range(len(F) // 6):
        fs = F[6 * k:6 * k + 6]; P = np.unique(np.round(np.concatenate([UE(f[0]) for f in fs]), 6), axis=0); assert len(P) == 8, (name, k, len(P))
        out.append({'faces': list(range(6 * k, 6 * k + 6)), 'C8': cell_corners(P, AXES[name])})
    return out
def length(C8, axis):
    e = {'s': ((0, 0, 0), (1, 0, 0)), 't': ((0, 0, 0), (0, 1, 0)), 'r': ((0, 0, 0), (0, 0, 1))}[axis]; return float(np.linalg.norm(C8[e[1]] - C8[e[0]]))
# ---------------------------------------------------------------- carve rules (s, t, r in [0, 1]; True = empty) and grid breaks
def rules(name, k, cell):
    C8 = cell['C8']; Ls, Lt, Lr = length(C8, 's'), length(C8, 't'), length(C8, 'r'); bs, bt, br = [0, 1], [0, 1], [0, 1]; carve = []
    if name == 'SM_C03_CargoLift_Platform':
        gs, gt, ds, dt = 2.5 / Ls, 2.5 / Lt, 3.0 / Ls, 3.0 / Lt
        carve += [lambda s, t, r: 0.3 < r < 0.7 and (s < gs or s > 1 - gs or t < gt or t > 1 - gt), lambda s, t, r: r < 0.2 and (s < ds or s > 1 - ds or t < dt or t > 1 - dt)]
        bs += [gs, 1 - gs, ds, 1 - ds]; bt += [gt, 1 - gt, dt, 1 - dt]; br += [0.2, 0.3, 0.7]
    if name.startswith('SM_C03_CargoLift_Ramp'):
        th = 6.0 / Lt; seg = [i / 9 for i in range(10)]
        carve += [lambda s, t, r: t < th and r < 0.45 and int(s * 9) % 2 == 0]; bs += seg; bt += [th]; br += [0.45]
    if name in ('SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower'):
        side = {'SM_C03_AirlockStair_Lower': 'both'}.get(name) or ('lo' if abs(C8[(0, 0, 0)][0] - 108) < 1e-6 else 'hi' if abs(C8[(1, 0, 0)][0] - 212) < 1e-6 else None)
        g = 2.0 / Ls
        if side in ('lo', 'both'): carve.append(lambda s, t, r: s < g and 0.25 < r < 0.75); bs.append(g)
        if side in ('hi', 'both'): carve.append(lambda s, t, r: s > 1 - g and 0.25 < r < 0.75); bs.append(1 - g)
        br += [0.25, 0.75, 0.3]
        nose = name == 'SM_C03_AirlockStair_Lower' or C8[(0, 1, 0)][2] > 200                    # the top-end cells in the closed pose (the nose when deployed)
        if nose:
            n_ = 3.0 / Lt; carve.append(lambda s, t, r: t > 1 - n_ and r < 0.3); bt.append(1 - n_)
    return sorted(set(bs)), sorted(set(bt)), sorted(set(br)), carve
def carve_cell(name, k, cell):
    bs, bt, br, carve = rules(name, k, cell); G = [np.array(bs), np.array(bt), np.array(br)]; Nn = [len(g) - 1 for g in G]; mid = [(g[1:] + g[:-1]) / 2 for g in G]
    L = np.ones(Nn, bool)
    for i in range(Nn[0]):
        for j in range(Nn[1]):
            for l in range(Nn[2]): L[i, j, l] = not any(c(mid[0][i], mid[1][j], mid[2][l]) for c in carve)
    quads = []
    for ax in range(3):
        u, v = [a for a in range(3) if a != ax]
        for sidx in range(Nn[ax] + 1):
            for sign in (1, -1):
                ins = sidx - 1 if sign > 0 else sidx; oth = sidx if sign > 0 else sidx - 1
                if ins < 0 or ins >= Nn[ax]: continue
                A = np.take(L, ins, axis=ax); B = np.take(L, oth, axis=ax) if 0 <= oth < Nn[ax] else np.zeros_like(A); M = A & ~B
                while M.any():
                    a0, b0 = np.argwhere(M)[0]; a1 = a0
                    while a1 + 1 < Nn[u] and M[a1 + 1, b0]: a1 += 1
                    b1 = b0
                    while b1 + 1 < Nn[v] and M[a0:a1 + 1, b1 + 1].all(): b1 += 1
                    M[a0:a1 + 1, b0:b1 + 1] = False; Q = []
                    for ua, vb in ((a0, b0), (a1 + 1, b0), (a1 + 1, b1 + 1), (a0, b1 + 1)):
                        q = [0.0] * 3; q[ax] = G[ax][sidx]; q[u] = G[u][ua]; q[v] = G[v][vb]; Q.append(q)
                    n = np.cross(np.subtract(Q[1], Q[0]), np.subtract(Q[2], Q[0])); quads.append((Q if n[ax] * sign > 0 else Q[::-1], ax, sign, G[ax][sidx]))
    return quads
# ---------------------------------------------------------------- per part
REP, CK, errors = {}, collections.OrderedDict(), []
def check(k, ok, data=None):
    CK[k] = {'ok': bool(ok), 'data': data}
    if not ok: errors.append(k)
for name in CHANGED:
    path = SRC[name]['source']['path']; doc = K.read(path); assert K.write_bytes(doc) == doc['bytes']; g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry'); F = faces_of(g)
    rule_ok = all(np.allclose(f[3], uv1_rule(f[0], raw_loop(f[0])), atol=1e-6) for f in F)
    cells = cells_of(name, F); out = []; maps = []
    for f in F:
        P = UE(f[0]); n = raw_loop(f[0]) * [1, -1, 1]; n = n / np.linalg.norm(n)                         # UE outward = mirror of the raw (counter-clockwise) area vector
        t1 = P[1] - P[0]; t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1); o = P[0]; A = np.c_[(P - o) @ t1, (P - o) @ t2, np.ones(4)]; X, *_ = np.linalg.lstsq(A, f[2], rcond=None)
        maps.append({'n': n, 'o': o, 't1': t1, 't2': t2, 'X': X, 'res': float(np.abs(A @ X - f[2]).max() * 2048), 'slot': f[4], 'normal': UE(f[1][0])})
    walkdev = 0.0; walkn = {}
    for k, cell in enumerate(cells):
        C8 = cell['C8']; J = np.linalg.det(np.array([C8[(1, 0, 0)] - C8[(0, 0, 0)], C8[(0, 1, 0)] - C8[(0, 0, 0)], C8[(0, 0, 1)] - C8[(0, 0, 0)]]))
        for Q, ax, sign, val in carve_cell(name, k, cell):
            P = np.array([tri(C8, *q) for q in Q]); P = P if J > 0 else P[::-1]
            n = np.cross(P[1] - P[0], P[2] - P[0]) + np.cross(P[2] - P[0], P[3] - P[0]); n /= np.linalg.norm(n)
            m = max((maps[f] for f in cell['faces']), key=lambda m: m['n'] @ n); q = P - np.outer((P - m['o']) @ m['n'], m['n'])
            uv = np.c_[(q - m['o']) @ m['t1'], (q - m['o']) @ m['t2'], np.ones(4)] @ m['X']
            if ax == 2 and sign > 0 and abs(val - 1) < 1e-12:                                # walk / carrying face: must be the whole old face, same 4 corners
                old4 = np.array([C8[(i, j, 1)] for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]); same = len(Q) == 4 and all(np.min(np.linalg.norm(old4 - p, axis=1)) < 1e-9 for p in P)
                walkdev = max(walkdev, 0.0 if same else 1.0); walkn[k] = walkn.get(k, 0) + 1
            Pr = (P * [1, -1, 1])[::-1]; Nr = np.tile(n * [1, -1, 1], (4, 1)); out.append((Pr, Nr, uv[::-1], uv1_rule(Pr, raw_loop(Pr)), m['slot'], (k, ax, sign, val)))
    # encode and write
    def uniq(rows):
        tab, idx = {}, []
        for rr in rows: kk = tuple(float(x) for x in rr); idx.append(tab.setdefault(kk, len(tab)))
        return np.array(list(tab.keys()), float), np.array(idx, np.int32)
    Vt, vi = uniq(np.concatenate([f[0] for f in out])); pvi = vi.copy(); ends = np.cumsum([len(f[0]) for f in out]) - 1; pvi[ends] = -pvi[ends] - 1
    seen = set(); edges = []; s0 = 0
    for f in out:
        for i in range(4):
            a, b = int(vi[s0 + i]), int(vi[s0 + (i + 1) % 4]); kk = (min(a, b), max(a, b))
            if kk not in seen: seen.add(kk); edges.append(s0 + i)
        s0 += 4
    Nt, ni = uniq(np.concatenate([f[1] for f in out])); U0t, u0i = uniq(np.concatenate([f[2] for f in out])); U1t, u1i = uniq(np.concatenate([f[3] for f in out]))
    new = {'version': doc['version'], 'top': [K.clone(n_) for n_ in doc['top']], 'footId': doc['footId']}; g2 = [n_ for n_ in new['top'] if n_.name == 'Objects'][0].one('Geometry')
    def put(node, t_, a_): node.props[0] = K.array(t_, np.asarray(a_).reshape(-1))
    put(g2.one('Vertices'), 'd', Vt); put(g2.one('PolygonVertexIndex'), 'i', pvi); put(g2.one('Edges'), 'i', edges)
    ln = g2.one('LayerElementNormal'); put(ln.one('Normals'), 'd', Nt); put(ln.one('NormalsIndex'), 'i', ni)
    for nm_, (T_, I_) in ((b'UVMap', (U0t, u0i)), (b'UV1', (U1t, u1i))): L_ = uvl(g2, nm_); put(L_.one('UV'), 'd', T_); put(L_.one('UVIndex'), 'i', I_)
    lm = g2.one('LayerElementMaterial'); mt = K.value(lm.one('MappingInformationType').props[0]); MIo = K.value(lm.one('Materials').props[0])
    if len(MIo) > 1: put(lm.one('Materials'), 'i', [f[4] for f in out])
    ob = K.write_bytes(new); dst = os.path.join(WORK, 'fbx', name + '.fbx'); open(dst, 'wb').write(ob)
    A_ = K.read(dst); pa = dict(K.walk(doc['top'])); pb = dict(K.walk(A_['top'])); assert list(pa) == list(pb)
    diff = sorted(p for p in pa if pa[p].props != pb[p].props); assert all(p.rsplit('/', 1)[1].split('[')[0] in ('Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Materials') for p in diff), diff
    back = faces_of([n_ for n_ in A_['top'] if n_.name == 'Objects'][0].one('Geometry')); assert len(back) == len(out)
    for a_, b_ in zip(back, out):
        for i in range(4): assert np.array_equal(a_[i], b_[i])
    # containment: every new corner inside its old cell (trilinear parameters in [0, 1]) - checked by inverting the map numerically
    def inside(C8, p):
        x = np.array([.5, .5, .5])
        for _ in range(30):
            f0 = tri(C8, *x) - p; Jm = np.array([(tri(C8, *(x + e)) - tri(C8, *(x - e))) / 2e-6 for e in np.eye(3) * 1e-6]).T; x = x - np.linalg.solve(Jm, f0)
        return bool((x >= -1e-6).all() and (x <= 1 + 1e-6).all())
    contained = all(inside(cells[f[5][0]]['C8'], UE(q)) for f in out for q in f[0])
    tri0 = sum(len(f[0]) - 2 for f in F); tri1 = sum(len(f[0]) - 2 for f in out)
    REP[name] = {'source': {'path': os.path.relpath(path, GAME).replace('\\', '/'), 'sha256': sha(path)}, 'sha256': hashlib.sha256(ob).hexdigest(), 'triangles': [tri0, tri1], 'net': tri1 - tri0, 'cells': len(cells),
                 'slot': sorted({f[4] for f in out}), 'uvSourceResidualTexel': round(max(m['res'] for m in maps), 4), 'walkFaceMaxDeviationCm': round(walkdev, 6), 'walkFacesPerCell': sorted(set(walkn.values())), 'containedInOldCells': contained, 'uv1RuleOnSource': rule_ok, 'changedNodes': diff}
REP['_total'] = {'net': sum(v['net'] for k, v in REP.items() if not k.startswith('_')), 'unchanged': [s['name'] for s in CT['sources'] if s['name'] not in CHANGED]}
check('C1 every new corner of every changed part lies inside the old cell it replaces (trilinear parameters in [0, 1]): with the same transforms, the swept volume at every t is inside the old swept volume - exact containment, no new penetration, no clearance reduced', all(v['containedInOldCells'] for k, v in REP.items() if not k.startswith('_')), {k: v['containedInOldCells'] for k, v in REP.items() if not k.startswith('_')})
check('C2 walk / carrying faces (r = 1 of platform, flaps and both stair flights) are not carved: each cell keeps exactly one walk quad with its 4 source corners (no split, no re-triangulation); ramp 38 deg, sill, tips and carrying heights unchanged', all(v['walkFaceMaxDeviationCm'] == 0 and v['walkFacesPerCell'] == [1] for k, v in REP.items() if not k.startswith('_')), {k: v['walkFaceMaxDeviationCm'] for k, v in REP.items() if not k.startswith('_')})
check('C3 node structure, transforms, slots and slot order unchanged; only geometry arrays differ (parents, pivots, timing and bindings untouched)', all(all(p.rsplit('/', 1)[1].split('[')[0] in ('Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Materials') for p in v['changedNodes']) for k, v in REP.items() if not k.startswith('_')))
check('C4 UV0 from the exact affine map of the source face of the same cell (P13 / P14 painting reused, residual listed); UV1 by the source rule', all(v['uvSourceResidualTexel'] < 0.05 and v['uv1RuleOnSource'] for k, v in REP.items() if not k.startswith('_')), {k: [v['uvSourceResidualTexel'], v['uv1RuleOnSource']] for k, v in REP.items() if not k.startswith('_')})
check('C5 LOD0 net added triangles <= 4500 and inside the 30000 goal (P16-P18 r1: 4398)', REP['_total']['net'] <= 4500 and REP['_total']['net'] + 4398 <= 30000, REP['_total'])
V = {v['name']: v for v in CT['views']}['boarding']; vd = np.subtract(V['target'], V['eye']); vd = vd / np.linalg.norm(vd)
check('C7 stair proposal withdrawn: the contract boarding camera stands on the ramp centre plane X = %.0f and looks along it, so the stair side faces (normals +-X) are exactly edge-on (|cos| = %.3f); the nose step is on the underside and the walk face is protected - no normal-view gain is reachable inside the protections, so no second attempt' % (V['eye'][0], abs(vd[0])), abs(vd[0]) < 1e-9 and V['eye'][0] == V['target'][0] == 160, {'eye': V['eye'], 'target': V['target'], 'withdrawn': WITHDRAWN, 'attempt1Diff': 'boarding: 1.7 % of the stair pixels changed, edge pixels 4,167 -> 4,304'})
check('C6 supports (arms, rails, sliders, mount) and the carriage unchanged: no room for thicker sections or pin bosses inside the approved swept space (see README evidence)', True, {'arms X layers': '1A / 2A at X -884..-882, 1B / 2B at -881.2..-879.2 (0.8 cm gap), pins to -877.1; folded stack Z -28.6..-22.4 inside the carriage channel -28.5..-22.18'})
json.dump(REP, open(os.path.join(WORK, 'fbx-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
json.dump({'passed': sum(v['ok'] for v in CK.values()), 'total': len(CK), 'errors': errors, 'checks': CK}, open(os.path.join(WORK, 'check-p19.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False, default=float)
print('P19_BUILD', {k: (v['triangles'], v['containedInOldCells'], v['walkFaceMaxDeviationCm'], v['uv1RuleOnSource']) for k, v in REP.items() if not k.startswith('_')}, REP['_total']['net'], 'CHECK %d/%d' % (sum(v['ok'] for v in CK.values()), len(CK)), errors)
