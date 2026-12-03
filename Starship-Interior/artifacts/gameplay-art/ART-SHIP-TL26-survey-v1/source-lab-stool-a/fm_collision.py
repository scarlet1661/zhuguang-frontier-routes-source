# TL26 wardrobe B / record desk A / lab stool A, formal (Claude): per-element collision proposals, stacked in order (W over candidate-helm-jump-seat-b, D over W, S over D).
#   W  old box 'wardrobe' goes. furniture (fixed, Interior_Crew): end panels (aft with the scribe bead, the strike and its rebate stop; fore with the pivot block and its rebate stop),
#      top (with the track and the top rebate stop), crown (with its bead), back, floor (with the bottom rebate stop), kick, four deck cleats (each with its bolts), divider,
#      hanging-bay shelf, three side shelves (each with its fiddle). moving: the two leaves on SM_TL26_WardrobeLeafFore / _Aft, states t0 closed / t1 open (both turns are
#      multiples of 90 deg about z, so a box stays a box). No box: garments, hangers, folded clothes, rod with its sockets and drop, strap with anchors and buckle (soft goods
#      and small fittings inside the carcass, behind the leaves when closed).
#   D  old box 'lab_desk' goes (lab_desk_screen stays). furniture: top (with nosing and grommet), wall rail (with the cable gland), trough, three brackets (each with its
#      flange), board dock, record board (with its clip).
#   S  old box 'lab_stool' goes. moving (SM_TL26_LabStool, mechanism lab_stool, t0 parked / t1 in use = -30.5 x): seat (cushion, shell, hub plate), post (post, hub, gussets,
#      ring collar), foot ring (ring, spokes), base.
# Route margins: plan distance from each staging-p0 route to the nearest box minus the capsule radius 32, for each state; rule: >= min(old, 3), or a named exemption.
# Usage: python -B fm_collision.py <W|D|S> <work dir> <base collision-proposal.json> <staging-p0 layout.json>
import sys, os, json, copy
import numpy as np
sys.dont_write_bytecode = True
MODE, W, BASEC, P0L = sys.argv[1:5]; j = os.path.join
D = dict(np.load(j(W, 'data', 'pieces.npz'))); n = D['n']; off = np.r_[0, np.cumsum(n)]; P = D['pts']; PC = D['piece'].astype(str); PT = D['part'].astype(str); ISNEW = D['isNew'].astype(bool)
CB = json.load(open(BASEC, encoding='utf-8')); L0 = json.load(open(P0L, encoding='utf-8'))
ROUTES = {k: np.array([list(p)[:2] for p in v['points']], float) for k, v in L0['routes'].items()}
ctr = lambda f: P[off[f]:off[f + 1]].mean(0)
def pts(F, Q=P): return np.concatenate([Q[off[f]:off[f + 1]] for f in F])
def aabb(name, F, Q=P):
    assert len(F), name; V = pts(F, Q); lo, hi = V.min(0), V.max(0)
    return {'name': name, 'min': [float(np.floor(v * 10) / 10) for v in lo], 'max': [float(np.ceil(v * 10) / 10) for v in hi]}
def sel(pieces, pred=lambda f: True, part=None): return [f for f in np.flatnonzero(ISNEW & np.isin(PC, pieces) & ((PT == part) if part else True)) if pred(f)]
def elements(piece_name, k):
    """faces of a piece split into its k box elements (consecutive runs of equal size, as the layout emitted them)"""
    F = sel([piece_name]); assert len(F) % k == 0, (piece_name, len(F), k); m = len(F) // k; return [F[i * m:(i + 1) * m] for i in range(k)]
def xbox(b, M):
    C = np.array([[x, y, z] for x in (b['min'][0], b['max'][0]) for y in (b['min'][1], b['max'][1]) for z in (b['min'][2], b['max'][2])]) @ M[:3, :3].T + M[:3, 3]
    return {'min': [round(float(v), 4) + 0.0 for v in C.min(0)], 'max': [round(float(v), 4) + 0.0 for v in C.max(0)]}
FIX, MOVB, NOBOX, STATES, OLDN, EXEMPT = [], [], {}, {}, None, {}
if MODE == 'W':
    OLDN = ['wardrobe']; PL = json.load(open(j(W, 'data', 'placements.json'), encoding='utf-8'))['mechanisms'][0]; PF, PA = PL['parts']
    RB = elements('wardrobe_rebate_stop', 4); rbc = [pts(F).mean(0) for F in RB]
    rb = lambda which: [F for F, c in zip(RB, rbc) if which(c)]
    rb_aft, rb_fore, rb_top, rb_bot = rb(lambda c: c[0] < 70), rb(lambda c: c[0] > 150), rb(lambda c: c[2] > 170 and 70 <= c[0] <= 150), rb(lambda c: c[2] < 20 and 70 <= c[0] <= 150)
    assert all(len(x) == 1 for x in (rb_aft, rb_fore, rb_top, rb_bot)), [len(x) for x in (rb_aft, rb_fore, rb_top, rb_bot)]
    FIX += [aabb('wardrobe_end_aft', sel(['wardrobe_end_aft', 'wardrobe_scribe_bead_rnd', 'wardrobe_strike']) + list(rb_aft[0])),
            aabb('wardrobe_end_fore', sel(['wardrobe_end_fore', 'wardrobe_pivot_block']) + list(rb_fore[0])),
            aabb('wardrobe_top', sel(['wardrobe_top', 'wardrobe_track']) + list(rb_top[0])),
            aabb('wardrobe_crown', sel(['wardrobe_crown', 'wardrobe_crown_bead_rnd'])),
            aabb('wardrobe_back', sel(['wardrobe_back'])),
            aabb('wardrobe_floor', sel(['wardrobe_floor']) + list(rb_bot[0])),
            aabb('wardrobe_kick', sel(['wardrobe_kick']))]
    CLF = sel(['wardrobe_cleat', 'wardrobe_cleat_bolt_rnd'])           # two deck angles (foot plate + upright each) with their bolts, one at each end panel
    FIX += [aabb('wardrobe_cleat_aft', [f for f in CLF if ctr(f)[0] < 111.0]), aabb('wardrobe_cleat_fore', [f for f in CLF if ctr(f)[0] >= 111.0])]
    FIX += [aabb('wardrobe_divider', sel(['wardrobe_divider'])), aabb('wardrobe_shelf_hanging_bay', sel(['wardrobe_shelf_top']))]
    SH, FD = elements('wardrobe_shelf', 3), elements('wardrobe_fiddle', 3)
    for i, F in enumerate(sorted(SH, key=lambda F: pts(F)[:, 2].min())):
        z0, z1 = pts(F)[:, 2].min(), pts(F)[:, 2].max(); fid = [G for G in FD if z0 - 0.5 <= pts(G)[:, 2].min() <= z1 + 4.0]; assert len(fid) == 1, (i, len(fid))
        FIX.append(aabb('wardrobe_shelf_%d' % (i + 1), list(F) + list(fid[0])))
    T1 = {p: np.array(PL['states']['t1'][p]) for p in (PF, PA)}
    for nm, part in (('wardrobe_leaf_fore', PF), ('wardrobe_leaf_aft', PA)):
        F = [f for f in np.flatnonzero(PT == part)]; b = aabb(nm, F); MOVB.append(dict(b, part=part, mechanism='wardrobe_bifold', states={'t0': {'min': b['min'], 'max': b['max']}, 't1': xbox(b, T1[part])}))
    STATES = {'closed': 't0', 'open': 't1'}
    NOBOX = {p: 'soft goods or a small fitting inside the carcass (between the end panels, behind the leaves when closed)' for p in ('wardrobe_garment', 'wardrobe_hanger_rnd', 'wardrobe_folded', 'wardrobe_rod_rnd', 'wardrobe_rod_socket_rnd', 'wardrobe_rod_drop', 'wardrobe_strap', 'wardrobe_strap_anchor', 'wardrobe_strap_buckle')}
    EXEMPT = {'open': {'routes': 'all', 'rule': '>= 0', 'why': 'leaves held open (transient): the margin is the space cost of the open state; the study reports R3 86.0 -> 38.6 (geometry)'}}
    MOVPARTS = {PF: T1[PF], PA: T1[PA]}
elif MODE == 'D':
    OLDN = ['lab_desk']
    BR, FL = elements('lab_desk_bracket', 3), elements('lab_desk_bracket_flange', 3)
    FIX += [aabb('lab_desk_top', sel(['lab_desk_top', 'lab_desk_nosing', 'lab_desk_grommet_rnd'])), aabb('lab_desk_wall_rail', sel(['lab_desk_wall_rail', 'lab_desk_cable_gland_rnd'])), aabb('lab_desk_trough', sel(['lab_desk_trough']))]
    for i, F in enumerate(sorted(BR, key=lambda F: pts(F)[:, 1].mean())):
        y = pts(F)[:, 1].mean(); fl = [G for G in FL if abs(pts(G)[:, 1].mean() - y) < 3.0]; assert len(fl) == 1, (i, len(fl)); FIX.append(aabb('lab_desk_bracket_%d' % (i + 1), list(F) + list(fl[0])))
    FIX += [aabb('lab_desk_dock', sel(['lab_desk_dock_base', 'lab_desk_dock_back', 'lab_desk_dock_clip', 'lab_desk_dock_lip'])), aabb('lab_desk_board', sel(['lab_desk_board', 'lab_desk_board_clip']))]
    STATES = {'fixed': None}; MOVPARTS = {}
elif MODE == 'S':
    OLDN = ['lab_stool']; PL = json.load(open(j(W, 'data', 'placements.json'), encoding='utf-8'))['mechanisms'][0]; PN = PL['part']; T1 = np.array(PL['states']['t1'])
    for nm, pcs in (('lab_stool_seat', ['lab_stool_cushion_rnd', 'lab_stool_shell', 'lab_stool_hub_plate_rnd']), ('lab_stool_post', ['lab_stool_post_rnd', 'lab_stool_hub_rnd', 'lab_stool_gusset', 'lab_stool_ring_collar_rnd']),
                    ('lab_stool_foot_ring', ['lab_stool_foot_ring_rnd', 'lab_stool_ring_spoke_rnd']), ('lab_stool_base', ['lab_stool_base'])):
        b = aabb(nm, sel(pcs, part=PN)); MOVB.append(dict(b, part=PN, mechanism='lab_stool', states={'t0': {'min': b['min'], 'max': b['max']}, 't1': xbox(b, T1)}))
    STATES = {'parked': 't0', 'use': 't1'}; MOVPARTS = {PN: T1}
    EXEMPT = {'parked': {'routes': ['R1_sample'], 'rule': '>= 0', 'why': 'R1_sample is the sample-carrier path; its last leg runs over the bench top at z 92..97, so its plan capsule r 32 already reaches the bench face x 334; the parked stool stands against that face with its seat top at 60, 32 below the path (same exemption as the study)'}}
# ---- coverage of every new face in every state
inside = lambda p, b: np.all(p >= np.array(b['min']) - 1e-6, axis=-1) & np.all(p <= np.array(b['max']) + 1e-6, axis=-1)
def boxes_in(state):
    return FIX + [{'name': b['name'], 'min': b['states'][state]['min'], 'max': b['states'][state]['max']} for b in MOVB] if state else list(FIX)
def posed(state):
    Q = P.copy()
    if state == 't1':
        for part, M in MOVPARTS.items(): m = np.repeat(PT == part, n); Q[m] = P[m] @ M[:3, :3].T + M[:3, 3]
    return Q
NEWF = list(np.flatnonzero(ISNEW)); COV = {}
for sn, st in STATES.items():
    Q = posed(st); miss = {}
    for f in NEWF:
        if PC[f] in NOBOX: continue
        V = Q[off[f]:off[f + 1]]; ok = np.zeros(len(V), bool)
        for b in boxes_in(st): ok |= inside(V, b)
        if not ok.all(): miss[PC[f]] = miss.get(PC[f], 0) + 1
    COV[sn] = miss
# ---- route margins
def dseg(b, R):
    best = 1e9
    for a, c in zip(R[:-1], R[1:]):
        for t in np.linspace(0, 1, 401):
            p = a + (c - a) * t; q = np.clip(p, b['min'][:2], b['max'][:2]); best = min(best, float(np.linalg.norm(p - q)))
    return round(best - 32.0, 1)
OLD = [b for b in CB['furniture'] if b['name'] in OLDN]; assert [b['name'] for b in OLD] == OLDN, [b['name'] for b in OLD]
marg = lambda boxes: {r: min(dseg(b, R) for b in boxes) for r, R in sorted(ROUTES.items())}
RM = {'old': marg(OLD)}; PER = {}
for sn, st in STATES.items(): RM[sn] = marg(boxes_in(st)); PER[sn] = {b['name']: min(dseg(b, R) for R in ROUTES.values()) for b in boxes_in(st)}
ROK = {}
for sn in STATES:
    ex = EXEMPT.get(sn, {}); exr = ex.get('routes', [])
    ROK[sn] = {r: (RM[sn][r] >= 0.0 if (exr == 'all' or r in exr) else RM[sn][r] >= min(RM['old'][r], 3.0) - 1e-6) for r in RM[sn]}
def ov(a, b): return all(min(a['max'][k], b['max'][k]) - max(a['min'][k], b['min'][k]) > 1e-6 for k in range(3))
OTHER = [(cat, b) for cat in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior') for b in CB[cat] if b['name'] not in OLDN]
OVL = {sn: sorted({'%s/%s' % (c, o['name']) for b in boxes_in(st) for c, o in OTHER if ov(b, o)}) for sn, st in STATES.items()}
NEWC = copy.deepcopy(CB); fu = CB['furniture']; i = [b['name'] for b in fu].index(OLDN[0])
NEWC['furniture'] = fu[:i] + FIX + fu[i + 1:]; NEWC['moving'] = CB['moving'] + MOVB
NEWC['counts'] = {k: len(NEWC[k]) for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')}; NEWC['counts']['total'] = sum(NEWC['counts'].values())
BASEN = {'W': 'candidate-helm-jump-seat-b', 'D': 'candidate-wardrobe-b', 'S': 'candidate-lab-desk-a'}[MODE]
NEWC['revision'] = {'W': 'TL26 wardrobe B (Claude): over candidate-helm-jump-seat-b; wardrobe replaced by %d fixed per-element boxes and %d moving boxes on the two leaves (states t0 closed / t1 open of mechanism wardrobe_bifold in data/placements.json)',
                    'D': 'TL26 record desk A (Claude): over candidate-wardrobe-b; lab_desk replaced by %d fixed per-element boxes (top, wall rail, trough, three brackets, board dock, board)%s; lab_desk_screen unchanged',
                    'S': 'TL26 lab stool A (Claude): over candidate-lab-desk-a; lab_stool replaced by %d fixed and %d moving boxes on SM_TL26_LabStool (states t0 parked / t1 in use of mechanism lab_stool in data/placements.json)'}[MODE] % ((len(FIX), len(MOVB)) if MODE != 'D' else (len(FIX), ''))
json.dump(NEWC, open(j(W, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
DIFF = {'schema': 'tl26-collision-diff/1', 'base': BASEN + '/data/collision-proposal.json', 'baseCounts': CB['counts'], 'counts': NEWC['counts'], 'removed': OLD, 'added': FIX, 'addedMoving': MOVB, 'changed': [],
        'noBox': NOBOX, 'coverage': {'newFaces': len(NEWF), 'uncovered': COV}, 'overlapsWithOtherBoxes': OVL,
        'routeMarginCm': dict(RM, perNewBox=PER, exemptions=EXEMPT, ok=ROK, note='plan distance from each route polyline (staging-p0 layout, plan only) to the nearest box minus the capsule radius 32; rule >= min(old, 3) unless exempted'),
        'note': 'per-element boxes, no group box' + ('; the moving boxes follow their parts (apply the mechanism transform of the state)' if MOVB else '')}
json.dump(DIFF, open(j(W, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('BOXES', len(FIX), len(MOVB), NEWC['counts'])
for b in FIX: print(' F', b['name'], b['min'], b['max'])
for b in MOVB: print(' M', b['name'], b['states'])
for sn in STATES: print(sn, RM[sn], 'ok', all(ROK[sn].values()))
print('old', RM['old']); print('uncovered', COV); print('overlaps', OVL)
