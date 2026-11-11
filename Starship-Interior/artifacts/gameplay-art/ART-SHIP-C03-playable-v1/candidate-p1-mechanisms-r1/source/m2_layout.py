# ART-SHIP-C03 mechanisms repair candidate-p1r1 (Claude, after Codex MAIN454 Vessel454 evidence): the single definition of this repair. Pure Python + numpy.
#   1  SM_C03_Interior: only the inner liner, only below Z -40 cm, cut out over the three gear bays (mains extended aft as measured by Vessel454).
#   2  SM_C03_Gear_Nose_DoorA / DoorB: inner-face relief of at most 0.5 cm on the tiles the pad passes; outer face, hinge and motion unchanged.
# Both are judged by a continuous sweep: real triangles against real triangles (intersection and distance), not sample points.
# Nothing else of staging-p0 (285b7b65) or candidate-p1-mechanisms (eaf6cb6b) changes; both are read only.
# Usage: python m2_layout.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
import numpy as np
ROOT, W = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
P0 = os.path.join(SHIP, 'staging-p0'); P0SHA = '285b7b653796fc5c333f462b52f80d64265f29bd272f60c0dce01c880a1f9fa6'; P1 = os.path.join(SHIP, 'candidate-p1-mechanisms'); P1SHA = 'eaf6cb6bc0d0b5b0f2c308746d4eb89bcac5588b40480f49e5f95609d064f55f'
for pk, want in ((P0, P0SHA), (P1, P1SHA)):
    assert sha(os.path.join(pk, 'SHA256SUMS.txt')) == want
    for l in open(os.path.join(pk, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(pk, f.replace('/', os.sep))) == h, f
L0 = jl(os.path.join(P0, 'data', 'layout.json')); M1 = jl(os.path.join(P1, 'data', 'm1.json')); MECH = jl(os.path.join(P1, 'data', 'mechanisms-p1.json'))['landingGear']
EV = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Vessel454'); EVF = {f: sha(os.path.join(EV, f)) for f in ('liner-intersections.json', 'nose-door-contact.json')}
ZCUT, RELIEF, TARGET, STEPS, NEAR = -40.0, 0.5, 0.2, 400, 6.0
# ------------------------------------------------------------------ kinematics from the frozen interface data, proved against its key matrices
def rodrigues(pivot, axis, deg):
    a = np.array(axis, float); a /= np.linalg.norm(a); t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); R = np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.array(pivot, float) - R @ np.array(pivot, float); return M
clamp = lambda v: max(0.0, min(1.0, v))
def local(g, part, t):
    r = g['parts'][part]; tr = r['travel']
    if 'strokeCm' in tr: lo, hi = tr['during']; M = np.eye(4); M[:3, 3] = np.array(r['axisUE'], float) * tr['strokeCm'] * clamp((t - lo) / (hi - lo)); return M
    if 'openAngleDeg' in tr: lo, hi = tr['closesDuring']; ang = tr['openAngleDeg'] * (1 - clamp((t - lo) / (hi - lo)))
    else: lo, hi = tr['during']; ang = tr['angleDeg'] * clamp((t - lo) / (hi - lo))
    return rodrigues(r['localPivotUECm'], r['axisUE'], -ang)                   # the UE frame mirrors the concept frame, so the documented angle turns the other way about the UE axis
def ship(g, part, t): r = g['parts'][part]; M = local(g, part, t); return M if r['parent'] == 'ship' else ship(g, r['parent'], t) @ M
worst = 0.0
for gid, g in MECH.items():
    for part in g['parts']:
        for k, m in g['shipSpace'][part].items(): worst = max(worst, float(np.abs(ship(g, part, float(k)) - np.array(m)).max()))
assert worst < 2e-3, worst; KIN_ERR = worst
# ------------------------------------------------------------------ triangle kit (vectorised): intersection and distance of triangle sets
def tri_of(V, F, both=False):                                                # both: a quad is tested with either diagonal, because the frozen door tiles are quads whose inner and outer faces are not exactly flat
    V = np.array(V, float); T = [[V[f[0]], V[f[i]], V[f[i + 1]]] for f in F for i in range(1, len(f) - 1)]
    if both: T += [[V[f[1]], V[f[2]], V[f[3]]] for f in F if len(f) == 4] + [[V[f[1]], V[f[3]], V[f[0]]] for f in F if len(f) == 4]
    return np.array(T)
def xform(M, T): return T @ M[:3, :3].T + M[:3, 3]
def seg_seg(p0, p1, q0, q1):
    d1 = p1 - p0; d2 = q1 - q0; r = p0 - q0; a = (d1 * d1).sum(-1); e = (d2 * d2).sum(-1); f = (d2 * r).sum(-1); c = (d1 * r).sum(-1); b = (d1 * d2).sum(-1); den = a * e - b * b
    s = np.where(den > 1e-12, np.clip((b * f - c * e) / np.where(den > 1e-12, den, 1), 0, 1), 0.0); t = np.clip((b * s + f) / np.maximum(e, 1e-12), 0, 1); s = np.clip((b * t - c) / np.maximum(a, 1e-12), 0, 1); t = np.clip((b * s + f) / np.maximum(e, 1e-12), 0, 1)
    return np.linalg.norm(p0 + d1 * s[..., None] - q0 - d2 * t[..., None], axis=-1)
def pt_tri(p, T):                                                             # distance to the plane where the foot lies inside the triangle, else infinity (edges are covered by seg_seg)
    a, b, c = T[..., 0, :], T[..., 1, :], T[..., 2, :]; n = np.cross(b - a, c - a); ln = np.linalg.norm(n, axis=-1); n = n / np.maximum(ln, 1e-12)[..., None]; d = ((p - a) * n).sum(-1); q = p - n * d[..., None]
    ins = ((np.cross(b - a, q - a) * n).sum(-1) >= 0) & ((np.cross(c - b, q - b) * n).sum(-1) >= 0) & ((np.cross(a - c, q - c) * n).sum(-1) >= 0) & (ln > 1e-9); return np.where(ins, np.abs(d), np.inf)
def seg_hits_tri(p0, p1, T):
    a, b, c = T[..., 0, :], T[..., 1, :], T[..., 2, :]; n = np.cross(b - a, c - a); d0 = ((p0 - a) * n).sum(-1); d1 = ((p1 - a) * n).sum(-1); cr = (d0 * d1 < 0); t = d0 / np.where(cr, d0 - d1, 1); q = p0 + (p1 - p0) * t[..., None]
    e = 1e-9; return cr & ((np.cross(b - a, q - a) * n).sum(-1) > e) & ((np.cross(c - b, q - b) * n).sum(-1) > e) & ((np.cross(a - c, q - c) * n).sum(-1) > e)
def pairs(A, B, near=NEAR):
    """A (n,3,3), B (m,3,3): (number of intersecting triangle pairs, min distance over the pairs within `near`, indices of the closest pair, intersecting index pairs)"""
    if not len(A) or not len(B): return 0, near, None, np.zeros((0, 2), int)
    la, ha, lb, hb = A.min(1), A.max(1), B.min(1), B.max(1); gap = np.maximum(la[:, None] - hb[None], lb[None] - ha[:, None]).max(-1); I, J = np.nonzero(gap < near)
    if not len(I): return 0, near, None, np.zeros((0, 2), int)
    a, b = A[I], B[J]; hit = np.zeros(len(I), bool); dist = np.full(len(I), np.inf)
    for i in range(3):
        hit |= seg_hits_tri(a[:, i], a[:, (i + 1) % 3], b) | seg_hits_tri(b[:, i], b[:, (i + 1) % 3], a); dist = np.minimum(dist, np.minimum(pt_tri(a[:, i], b), pt_tri(b[:, i], a)))
        for j in range(3): dist = np.minimum(dist, seg_seg(a[:, i], a[:, (i + 1) % 3], b[:, j], b[:, (j + 1) % 3]))
    dist = np.where(hit, 0.0, dist); k = int(dist.argmin()); return int(hit.sum()), float(min(near, dist[k])), (int(I[k]), int(J[k])), np.stack([I[hit], J[hit]], 1)
# ------------------------------------------------------------------ sources: gear pieces (candidate-p1) and the liner (staging-p0)
PIECES = M1['pieces']; LINER0 = next(p for p in L0['pieces'] if p['file'] == 'SM_C03_Interior' and p['name'] == 'inner_liner'); assert sum(1 for p in L0['pieces'] if p['name'] == 'inner_liner') == 1
BAYS = {gid: (g['bayConceptUECm']['x'][0], g['bayConceptUECm']['x'][1], g['bayConceptUECm']['y'][0], g['bayConceptUECm']['y'][1]) for gid, g in MECH.items()}
CONP = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-mechanisms-repair-main454.json'); CT = jl(CONP); CTSHA = sha(CONP); E1, E2 = CT['repairs']
assert 'Nose X300..500 Y-70..70; main X-1426..-1160 Y260..420 and mirror' in E1['allowedScope'] and 'Z <= -40 cm' in E1['allowedScope'] and '<=0.5 cm' in E2['allowedScope'] and CT['delivery'] == 'candidate-p1-mechanisms-r1' and CT['budget']['changedFbxMax'] == 3
CUTS = {gid: (-1426.0, b[1], b[2], b[3]) if gid.startswith('gear_main') else b for gid, b in BAYS.items()}        # the contract's allowed scope exactly: the concept bays, the mains 26 cm further aft
assert CUTS['gear_nose'] == (300.0, 500.0, -70.0, 70.0) and CUTS['gear_main_right'] == (-1426.0, -1160.0, 260.0, 420.0) and CUTS['gear_main_left'] == (-1426.0, -1160.0, -420.0, -260.0)
def sweep(liner_tris, door_override=None, steps=STEPS):
    """every gear: leg parts and doors against the liner, leg parts against the doors, at steps + 1 positions"""
    out = {}
    for gid, g in MECH.items():
        b = CUTS[gid]; lt = liner_tris[(liner_tris[..., 0].max(1) > b[0] - 80) & (liner_tris[..., 0].min(1) < b[1] + 80) & (liner_tris[..., 1].max(1) > b[2] - 80) & (liner_tris[..., 1].min(1) < b[3] + 80) & (liner_tris[..., 2].min(1) < 0)]
        legs = [(p['name'], p['file'], tri_of(p['V'], p['F'])) for p in PIECES if p['file'] in g['parts'] and 'Door' not in p['file']]
        doors = [(p['name'], p['file'], tri_of((door_override or {}).get(p['name'], p['V']), p['F'], both=True)) for p in PIECES if p['file'] in g['parts'] and 'Door' in p['file']]
        R = {'linerVsLeg': {'hits': 0, 'min': NEAR}, 'linerVsDoor': {'hits': 0, 'min': NEAR}, 'legVsDoor': {'hits': 0, 'min': NEAR}}; hitrows = {}; tile_min = {}; ext = {'lo': [1e9] * 3, 'hi': [-1e9] * 3}
        for i in range(steps + 1):
            t = i / steps; MS = {f: ship(g, f, t) for f in g['parts']}; LG = [(n, xform(MS[f], T)) for n, f, T in legs]; DR = [(n, xform(MS[f], T)) for n, f, T in doors]
            def note(kind, a, b_, res, pos):
                h, d, _, hp = res; r = R[kind]; r['hits'] += h
                if d < r['min']: r['min'] = d; r['at'] = {'t': round(t, 4), 'a': a, 'b': b_}
                if h:
                    k = (kind, a, b_); row = hitrows.setdefault(k, {'kind': kind, 'a': a, 'b': b_, 'tFrom': t, 'tTo': t, 'pairs': 0, 'lo': [1e9] * 3, 'hi': [-1e9] * 3}); row['tTo'] = t; row['pairs'] += h; P = pos(hp)
                    row['lo'] = [min(row['lo'][k2], float(P[..., k2].min())) for k2 in range(3)]; row['hi'] = [max(row['hi'][k2], float(P[..., k2].max())) for k2 in range(3)]
            for n, T in LG:
                res = pairs(T, lt); note('linerVsLeg', n, 'inner_liner', res, lambda hp, T=T: T[hp[:, 0]])
                for dn, DT in DR:
                    res = pairs(T, DT)
                    if res[1] < NEAR: tile_min[(dn, n)] = min(tile_min.get((dn, n), NEAR), res[1])
                    note('legVsDoor', n, dn, res, lambda hp, DT=DT: DT[hp[:, 1]])
            for dn, DT in DR: res = pairs(DT, lt); note('linerVsDoor', dn, 'inner_liner', res, lambda hp, DT=DT: DT[hp[:, 0]])
            for n, T in LG:
                inside = T[T[..., 2].max(1) > -200]
                if len(inside): ext['lo'] = [min(ext['lo'][k], float(inside[..., k].min())) for k in range(3)]; ext['hi'] = [max(ext['hi'][k], float(inside[..., k].max())) for k in range(3)]
        for r in R.values(): r['min'] = round(r['min'], 3)
        out[gid] = {'summary': R, 'intersections': [{**r, 'tFrom': round(r['tFrom'], 4), 'tTo': round(r['tTo'], 4), 'lo': [round(c, 1) for c in r['lo']], 'hi': [round(c, 1) for c in r['hi']]} for r in hitrows.values()],
                    'doorTileMinToLegCm': {dn: round(min(v for (d2, _), v in tile_min.items() if d2 == dn), 3) for dn in sorted({d for d, _ in tile_min})}, 'legExtentAboveZm200': {'min': [round(c, 1) for c in ext['lo']], 'max': [round(c, 1) for c in ext['hi']]}}
    return out
LT0 = tri_of(LINER0['V'], LINER0['F']); BEFORE = sweep(LT0)
for gid, r in BEFORE.items(): print('BEFORE', gid, json.dumps(r['summary']), '| rows', len(r['intersections']), '| leg extent', r['legExtentAboveZm200'])
for r in BEFORE['gear_nose']['intersections'] + BEFORE['gear_main_right']['intersections'] + BEFORE['gear_main_left']['intersections']:
    if r['kind'] != 'linerVsDoor': print('   ', r['kind'], r['a'], r['b'], r['tFrom'], r['tTo'], r['pairs'], r['lo'], r['hi'])
print('   nose tiles', {k: v for k, v in BEFORE['gear_nose']['doorTileMinToLegCm'].items() if v < 1.0}); print('   main tiles', {k: v for k, v in BEFORE['gear_main_right']['doorTileMinToLegCm'].items() if v < 1.0})
# ------------------------------------------------------------------ repair 1: the liner below Z -40 leaves the three bays
def clip_poly(poly, axis, bound, keep_less):
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]; ia = (a[axis] < bound) == keep_less or abs(a[axis] - bound) < 1e-9; ib = (b[axis] < bound) == keep_less or abs(b[axis] - bound) < 1e-9
        if ia: out.append(a)
        if ia != ib and abs(b[axis] - a[axis]) > 1e-12: t = (bound - a[axis]) / (b[axis] - a[axis]); out.append(tuple(a[k] + (b[k] - a[k]) * t for k in range(3)))
    return out
def minus_rect(poly, x0, x1, y0, y1):
    res = []; rest = poly
    for axis, bound, less in ((0, x0, True), (0, x1, False), (1, y0, True), (1, y1, False)):
        part = clip_poly(rest, axis, bound, less); rest = clip_poly(rest, axis, bound, not less)
        if len(part) >= 3: res.append(part)
        if len(rest) < 3: break
    return res
area = lambda P: sum(float(np.linalg.norm(np.cross(np.subtract(P[i], P[0]), np.subtract(P[i + 1], P[0])))) for i in range(1, len(P) - 1)) / 2
NV, NF, touched, removed = [], [], 0, 0.0
for fc in LINER0['F']:
    poly = [tuple(LINER0['V'][i]) for i in fc]; hit = [c for c in CUTS.values() if not (max(v[0] for v in poly) <= c[0] or min(v[0] for v in poly) >= c[1] or max(v[1] for v in poly) <= c[2] or min(v[1] for v in poly) >= c[3] or min(v[2] for v in poly) >= ZCUT)]
    if not hit: b = len(NV); NV += [list(v) for v in poly]; NF.append(list(range(b, b + len(poly)))); continue
    touched += 1; keep = []
    for tri in ([poly[0], poly[i], poly[i + 1]] for i in range(1, len(poly) - 1)):   # a touched face is cut as triangles, so the result does not depend on how an engine splits a quad
        up = clip_poly(tri, 2, ZCUT, False); low = [clip_poly(tri, 2, ZCUT, True)]
        if len(up) >= 3: keep.append(up)
        for c in hit: low = [r for q in low if len(q) >= 3 for r in ([q] if (max(v[0] for v in q) <= c[0] or min(v[0] for v in q) >= c[1] or max(v[1] for v in q) <= c[2] or min(v[1] for v in q) >= c[3]) else minus_rect(q, *c))]
        keep += [q for q in low if len(q) >= 3]; removed += area(tri) - sum(area(q) for q in ([up] if len(up) >= 3 else []) + [q for q in low if len(q) >= 3])
    for q in keep:
        if area(q) < 1e-4: continue
        for i in range(1, len(q) - 1): b = len(NV); NV += [[round(c, 4) for c in v] for v in (q[0], q[i], q[i + 1])]; NF.append([b, b + 1, b + 2])
LINER1 = {k: v for k, v in LINER0.items() if k not in ('V', 'F', 'axisZ', 'smooth')}; LINER1.update({'V': NV, 'F': NF, 'smooth': []}); LT1 = tri_of(NV, NF)
# ------------------------------------------------------------------ repair 2: inner-face relief on the nose door tiles the pad passes
tiles = BEFORE['gear_nose']['doorTileMinToLegCm']; NEED = sorted(k for k, v in tiles.items() if v < TARGET); MUST = ['gear_nose_doorA_4_0', 'gear_nose_doorA_5_0', 'gear_nose_doorB_4_1', 'gear_nose_doorB_5_1']; assert set(MUST) <= set(NEED), NEED
OVER = {}
for p in PIECES:
    if p['name'] in NEED: assert len(p['V']) == 8 and all(abs(p['V'][i + 4][2] - p['V'][i][2] - 3.0) < 1e-6 and p['V'][i + 4][:2] == p['V'][i][:2] for i in range(4)); OVER[p['name']] = [list(v) for v in p['V'][:4]] + [[v[0], v[1], round(v[2] - RELIEF, 4)] for v in p['V'][4:]]
AFTER = sweep(LT1, OVER)
for gid, r in AFTER.items(): print('AFTER ', gid, json.dumps(r['summary']), '| rows', len(r['intersections']))
print('   relieved', NEED, {k: AFTER['gear_nose']['doorTileMinToLegCm'][k] for k in NEED}); print('   nose tiles < 1', {k: v for k, v in AFTER['gear_nose']['doorTileMinToLegCm'].items() if v < 1.0}); print('   liner faces touched', touched, 'removed cm2', round(removed), 'tris', len(LT0), '->', len(LT1))
DOORS = {f: [dict(p, V=OVER.get(p['name'], p['V'])) for p in PIECES if p['file'] == f] for f in ('SM_C03_Gear_Nose_DoorA', 'SM_C03_Gear_Nose_DoorB')}
INTERIOR = [LINER1 if p['name'] == 'inner_liner' else p for p in L0['pieces'] if p['file'] == 'SM_C03_Interior']
D = {'task': 'ART-SHIP-C03 mechanisms repair candidate-p1-mechanisms-r1 (MAIN454 E454-01, E454-02)', 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-mechanisms-repair-main454.json', 'sha256': CTSHA}, 'previous': {'staging-p0': P0SHA, 'candidate-p1-mechanisms': P1SHA}, 'evidenceRead': {'folder': 'Starship-Unreal-Lab/Automation/Evidence/Vessel454', 'sha256': EVF}, 'frame': L0['frame'],
     'method': {'steps': STEPS, 'what': 'every triangle of every leg part and door tile against every liner triangle and against each other at steps + 1 positions; pairs closer than %.0f cm get exact segment / triangle intersection and distance' % NEAR, 'kinematics': 'pivot / axis / travel of mechanisms-p1.json, checked against its key matrices', 'kinematicsMaxMatrixErrorCm': round(KIN_ERR, 6)},
     'liner': {'zBelowCm': ZCUT, 'cutRectsUECm': {g: {'x': [c[0], c[1]], 'y': [c[2], c[3]]} for g, c in CUTS.items()}, 'conceptBaysUECm': {g: {'x': [c[0], c[1]], 'y': [c[2], c[3]]} for g, c in BAYS.items()}, 'facesTouched': touched, 'removedAreaCm2': round(removed, 1), 'trianglesBefore': len(LT0), 'trianglesAfter': len(LT1)},
     'noseDoors': {'reliefCm': RELIEF, 'targetClearanceCm': TARGET, 'tiles': NEED, 'requested': MUST, 'what': 'the four inner-face vertices of each tile move 0.5 cm toward the outer face (tile 3.0 -> 2.5 cm thick); outer face, hinge line and travel unchanged'},
     'before': BEFORE, 'after': AFTER, 'interiorPieces': INTERIOR, 'doorPieces': DOORS}
os.makedirs(W, exist_ok=True); json.dump(D, open(os.path.join(W, 'm2.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':')); print('M2_LAYOUT_OK kin err', KIN_ERR)
