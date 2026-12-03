# TL26 helm side locker A, formal (Claude): per-element collision proposal for the flush service door and the equipment sled.
# The old box helm_side_locker (x 900..1060, y -446..-412, z -0.6..58) goes. New boxes, one per element (no group box):
#   furniture (fixed, SM_TL26_Interior_Crew)
#     helm_locker_body_aft            the closed aft section x 900..982.8 (old ends / top / back + the front frame there), seat mount side
#     helm_locker_floor / _top / _back / _end_fore   the compartment walls round the cavity (x 982.8..1060)
#     helm_locker_header / _stile_aft / _stile_fore  the front frame round the opening (with the returns)
#     helm_locker_hinge_frame         the two frame knuckles and the frame leaf
#     helm_locker_rail_fixed_aft/_fore, helm_locker_sled_stop_block, helm_locker_sled_bumper
#     helm_locker_foot_aft/_fore      the floor angles with their bolts
#     helm_locker_wall_bracket_aft/_fore
#   moving (min / max = closed as authored; states t0 / t1 give both poses, t1 = the tight box of the faces in that pose)
#     SM_TL26_HelmLockerDoor  (helm_locker_door):  helm_locker_door_panel (pan, back, finger pocket), helm_locker_door_hinge (door knuckles, door leaf, stop tab)
#     SM_TL26_HelmLockerSled  (helm_locker_sled):  helm_locker_sled_tray (with the stop tab), helm_locker_sled_front (with the pull bar), helm_locker_sled_module (with vents),
#                                                  helm_locker_rail_inner_aft/_fore
#     SM_TL26_HelmLockerRailMid (helm_locker_sled, half travel): helm_locker_rail_mid_aft/_fore
# Writes <work>/data/collision-proposal.json and collision-diff.json; prints coverage (closed and open) and the route margins (closed, open, old).
# Usage: python -B hlf_collision.py <work dir (data/pieces.npz, pieces_open.npz, placements.json)> <base collision-proposal.json> <staging-p0 layout.json>
import sys, os, json, copy
import numpy as np
sys.dont_write_bytecode = True
W, BASEC, P0L = sys.argv[1:4]; j = os.path.join
D = np.load(j(W, 'data', 'pieces.npz')); Do = np.load(j(W, 'data', 'pieces_open.npz')); n = D['n']; off = np.r_[0, np.cumsum(n)]; P = D['pts']; PO = Do['pts']
PC = D['piece'].astype(str); PT = D['part'].astype(str); ISNEW = D['isNew'].astype(bool)
PL = json.load(open(j(W, 'data', 'placements.json'), encoding='utf-8')); OPEN = {k: np.array(v) for k, v in PL['states']['locker_open'].items()}
CB = json.load(open(BASEC, encoding='utf-8'))
IC, DP, SP, MP = 'SM_TL26_Interior_Crew', 'SM_TL26_HelmLockerDoor', 'SM_TL26_HelmLockerSled', 'SM_TL26_HelmLockerRailMid'
MECH = {DP: 'helm_locker_door', SP: 'helm_locker_sled', MP: 'helm_locker_sled'}
sel = lambda part, pred: [f for f in np.flatnonzero((PT == part) & ISNEW) if pred(PC[f], f)]
pts = lambda F, Q=P: np.concatenate([Q[off[f]:off[f + 1]] for f in F])
ctr = lambda f: P[off[f]:off[f + 1]].mean(0)
r1 = lambda v, fn: [round(float(fn(x * 10) / 10), 1) + 0.0 for x in v]
def aabb(name, F, Q=P):
    assert F, name; V = pts(F, Q); return {'name': name, 'min': r1(V.min(0), np.floor), 'max': r1(V.max(0), np.ceil)}
box = lambda name, lo, hi: {'name': name, 'min': [float(v) for v in lo], 'max': [float(v) for v in hi]}
aft = lambda xs: (lambda p, f: ctr(f)[0] < xs)
fore = lambda xs: (lambda p, f: ctr(f)[0] >= xs)
# the fixed carcass: the old faces (ends, back, top) and the new front frame / cavity / returns are thin shells; the proposal keeps them as solid per-element blocks
CX0, CX1, CY0, CY1, CZ0, CZ1 = 982.8, 1058.8, -444.8, -413.2, 6.0, 56.8      # cavity
OX0, OX1, OZ0, OZ1 = 984.0, 1056.0, 6.0, 52.0                                # opening (returns)
FIX = [box('helm_locker_body_aft', (900.0, -446.0, -0.6), (CX0, -412.0, 58.0)),
       box('helm_locker_floor', (CX0, -446.0, -0.6), (1060.0, -412.0, CZ0)), box('helm_locker_top', (CX0, -446.0, CZ1), (1060.0, -412.0, 58.0)),
       box('helm_locker_back', (CX0, -446.0, CZ0), (1060.0, CY0, CZ1)), box('helm_locker_end_fore', (CX1, CY0, CZ0), (1060.0, -412.0, CZ1)),
       box('helm_locker_header', (CX0, CY1, OZ1), (CX1, -412.0, CZ1)), box('helm_locker_stile_aft', (CX0, CY1, OZ0), (OX0, -412.0, OZ1)),
       box('helm_locker_stile_fore', (OX1, CY1, OZ0), (CX1, -412.0, OZ1)),
       aabb('helm_locker_hinge_frame', sel(IC, lambda p, f: p in ('hl_a_hinge_knuckle_rnd', 'hl_a_hinge_leaf'))),
       aabb('helm_locker_rail_fixed_aft', sel(IC, lambda p, f: p == 'hl_a_rail_fixed' and aft(1017)(p, f))), aabb('helm_locker_rail_fixed_fore', sel(IC, lambda p, f: p == 'hl_a_rail_fixed' and fore(1017)(p, f))),
       aabb('helm_locker_sled_stop_block', sel(IC, lambda p, f: p == 'hl_a_sled_stop_block')), aabb('helm_locker_sled_bumper', sel(IC, lambda p, f: p == 'hl_a_sled_bumper')),
       aabb('helm_locker_foot_aft', sel(IC, lambda p, f: p in ('hl_fix_foot', 'hl_fix_bolt_rnd') and aft(1022)(p, f))), aabb('helm_locker_foot_fore', sel(IC, lambda p, f: p in ('hl_fix_foot', 'hl_fix_bolt_rnd') and fore(1022)(p, f))),
       aabb('helm_locker_wall_bracket_aft', sel(IC, lambda p, f: p == 'hl_fix_wall_bracket' and aft(990)(p, f))), aabb('helm_locker_wall_bracket_fore', sel(IC, lambda p, f: p == 'hl_fix_wall_bracket' and fore(990)(p, f)))]
MG = [(DP, 'helm_locker_door_panel', sel(DP, lambda p, f: p in ('hl_a_door', 'hl_a_door_back', 'hl_a_door_pull'))),
      (DP, 'helm_locker_door_hinge', sel(DP, lambda p, f: p in ('hl_a_hinge_knuckle_door_rnd', 'hl_a_hinge_leaf_door', 'hl_a_door_stop_tab'))),
      (SP, 'helm_locker_sled_tray', sel(SP, lambda p, f: p == 'hl_a_sled_tray')), (SP, 'helm_locker_sled_stop_tab', sel(SP, lambda p, f: p == 'hl_a_sled_stop_tab')),
      (SP, 'helm_locker_sled_front', sel(SP, lambda p, f: p in ('hl_a_sled_front', 'hl_a_sled_pull'))),
      (SP, 'helm_locker_sled_module', sel(SP, lambda p, f: p in ('hl_a_module', 'hl_a_module_vent'))),
      (SP, 'helm_locker_rail_inner_aft', sel(SP, lambda p, f: p == 'hl_a_rail_inner' and aft(1017)(p, f))), (SP, 'helm_locker_rail_inner_fore', sel(SP, lambda p, f: p == 'hl_a_rail_inner' and fore(1017)(p, f))),
      (MP, 'helm_locker_rail_mid_aft', sel(MP, lambda p, f: aft(1017)(p, f))), (MP, 'helm_locker_rail_mid_fore', sel(MP, lambda p, f: fore(1017)(p, f)))]
for pt in (DP, SP, MP): assert sum(len(F) for p, _, F in MG if p == pt) == int((PT == pt).sum()), pt
FXF = list(np.flatnonzero(ISNEW & (PT == IC))); assert sum(len(sel(IC, lambda p, f: True)) for _ in [0]) == len(FXF)
MOVB = []; PLDEV = {}
for pt, nm, F in MG:
    b = aabb(nm, F); bo = aabb(nm, F, PO)
    V = pts(F, P) @ OPEN[pt][:3, :3].T + OPEN[pt][:3, 3]; PLDEV[nm] = float(np.abs(V - pts(F, PO)).max()); assert PLDEV[nm] < 1e-3, (nm, PLDEV[nm])   # the 6-decimal placement reproduces pieces_open
    assert np.all(V >= np.array(bo['min']) - 1e-3) and np.all(V <= np.array(bo['max']) + 1e-3), nm
    MOVB.append(dict(b, part=pt, mechanism=MECH[pt], states={'t0': {'min': b['min'], 'max': b['max']}, 't1': {'min': bo['min'], 'max': bo['max']}}))
inside = lambda p, b: np.all(p >= np.array(b['min']) - 1e-6, axis=-1) & np.all(p <= np.array(b['max']) + 1e-6, axis=-1)
def cover(Q, boxes, faces):
    miss = {}
    for f in faces:
        V = Q[off[f]:off[f + 1]]; ok = np.zeros(len(V), bool)
        for b in boxes: ok |= inside(V, b)
        if not ok.all(): miss[PC[f]] = miss.get(PC[f], 0) + 1
    return miss
OLDF = list(np.flatnonzero(PC == 'helm_side_locker')); NEWF = list(np.flatnonzero(ISNEW))
CLOSED = FIX + [{'min': b['states']['t0']['min'], 'max': b['states']['t0']['max'], 'name': b['name']} for b in MOVB]
OPENB = FIX + [{'min': b['states']['t1']['min'], 'max': b['states']['t1']['max'], 'name': b['name']} for b in MOVB]
missC, missO = cover(P, CLOSED, NEWF + OLDF), cover(PO, OPENB, NEWF + OLDF)
L0 = json.load(open(P0L, encoding='utf-8')); ROUTES = {k: np.array([list(p)[:2] for p in v['points']], float) for k, v in L0['routes'].items()}
def dseg(b, R):
    best = 1e9
    for a, c in zip(R[:-1], R[1:]):
        for t in np.linspace(0, 1, 401):
            p = a + (c - a) * t; q = np.clip(p, b['min'][:2], b['max'][:2]); best = min(best, float(np.linalg.norm(p - q)))
    return round(best - 32.0, 1)
OLD = [b for b in CB['furniture'] if b['name'] == 'helm_side_locker']; assert len(OLD) == 1 and OLD[0]['min'] == [900.0, -446.0, -0.6] and OLD[0]['max'] == [1060.0, -412.0, 58.0], OLD
marg = lambda boxes: {r: min(dseg(b, R) for b in boxes) for r, R in sorted(ROUTES.items())}
mC, mO, mOld = marg(CLOSED), marg(OPENB), marg(OLD)
perC = {b['name']: min(dseg(b, R) for R in ROUTES.values()) for b in CLOSED}; perO = {b['name']: min(dseg(b, R) for R in ROUTES.values()) for b in OPENB}
def ov(a, b): return all(min(a['max'][k], b['max'][k]) - max(a['min'][k], b['min'][k]) > 1e-6 for k in range(3))
OTHER = [(cat, b) for cat in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior') for b in CB[cat] if b['name'] != 'helm_side_locker'] + [('moving', b) for b in CB['moving']]
OVL = {s: sorted({'%s/%s' % (c, o['name']) for b in boxes for c, o in OTHER if ov(b, o)}) for s, boxes in (('closed', CLOSED), ('open', OPENB))}
# the moving boxes against the fixed boxes of this locker in the open pose (information: the door hinge box shares the hinge column with the frame knuckles)
OVSELF = {s: sorted({'%s~%s' % (m['name'], f['name']) for m in boxes[len(FIX):] for f in FIX if ov(m, f)}) for s, boxes in (('closed', CLOSED), ('open', OPENB))}
NEWC = copy.deepcopy(CB); fu = CB['furniture']; i = [b['name'] for b in fu].index('helm_side_locker')
NEWC['furniture'] = fu[:i] + FIX + fu[i + 1:]; NEWC['moving'] = CB['moving'] + MOVB
NEWC['counts'] = {k: len(NEWC[k]) for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')}; NEWC['counts']['total'] = sum(NEWC['counts'].values())
NEWC['revision'] = ('TL26 helm side locker A (Claude): over candidate-duty-window-lining-b; helm_side_locker replaced by %d fixed per-element boxes (aft body, compartment floor / top / back / fore end, '
                    'front header and stiles, frame hinge, two fixed rails, sled stop block and bumper, two floor angles, two wall brackets) and %d moving boxes on SM_TL26_HelmLockerDoor, '
                    'SM_TL26_HelmLockerSled and SM_TL26_HelmLockerRailMid (states t0 closed / t1 open of mechanisms helm_locker_door and helm_locker_sled in data/placements.json)') % (len(FIX), len(MOVB))
OUT = j(W, 'data')
json.dump(NEWC, open(j(OUT, 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
DIFF = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-duty-window-lining-b/data/collision-proposal.json', 'baseCounts': CB['counts'], 'counts': NEWC['counts'], 'removed': OLD, 'added': FIX, 'addedMoving': MOVB, 'changed': [],
        'noBox': {}, 'coverage': {'newFaces': len(NEWF), 'keptLockerFaces': len(OLDF), 'uncoveredClosed': missC, 'uncoveredOpen': missO},
        'overlapsWithOtherBoxes': OVL, 'movingOverFixedOfThisLocker': OVSELF, 'placementRoundingMaxDevCm': max(PLDEV.values()),
        'routeMarginCm': {'closed': mC, 'open': mO, 'old': mOld, 'perNewBoxClosed': perC, 'perNewBoxOpen': perO, 'note': 'plan distance from each route polyline (staging-p0 layout, plan only) to the nearest box minus the capsule radius 32'},
        'note': 'per-element boxes; the moving boxes ride on their parts (apply the mechanism transform of the state); the compartment is open behind the door, so with the door at t1 the cavity x 984..1056, y -444.8..-413.2, z 6..52 is free except for the rails and the sled'}
json.dump(DIFF, open(j(OUT, 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('BOXES', len(FIX), len(MOVB), NEWC['counts'])
for b in FIX: print(' F', b['name'], b['min'], b['max'], 'route', perC[b['name']])
for b in MOVB: print(' M', b['name'], b['states']['t0'], b['states']['t1'], 'route', perC[b['name']], perO[b['name']])
print('closed', mC); print('open', mO); print('old', mOld); print('uncovered', missC, missO); print('overlaps', OVL); print('self', OVSELF)
