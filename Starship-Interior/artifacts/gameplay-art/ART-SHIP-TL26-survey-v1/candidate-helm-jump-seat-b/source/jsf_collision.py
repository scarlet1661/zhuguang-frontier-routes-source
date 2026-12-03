# TL26 helm jump seat B, formal (Claude): per-element collision proposal for the folding jump seat.
# The old boxes helm_jump_seat (x 930..975, y -404..-356, z -0.6..45) and helm_jump_back (y -411.4..-404, z 45..105) go. New boxes, one per element (no group box):
#   furniture (fixed, SM_TL26_Interior_Crew)
#     helm_jump_mount_plate           the wall plate with its plate bolts and the hinge-seat bolts (heads 0.6 proud)
#     helm_jump_mount_hood            the hood from the plate top back to the port liner (its back 0.2 into the liner)
#     helm_jump_hinge_seat_port/_stbd the two hinge seats
#     helm_jump_hinge_tube            the hinge tube
#     helm_jump_back_pad              the fixed back pad
#     helm_jump_catch_port/_stbd      the two yellow catches
#   moving (SM_TL26_JumpSeatPan, mechanism helm_jump_seat; min / max = down as authored, states t0 / t1 give both poses; a 90 deg turn about x keeps a box a box)
#     helm_jump_pan_tray              the tray
#     helm_jump_pan_cushion           the cushion
#     helm_jump_arm_port/_stbd        each arm with its tip stud and its two bolts
# Writes <out>/collision-proposal.json and <out>/collision-diff.json; prints coverage (down and stowed) and the route margins (down and stowed).
# Usage: python -B jsf_collision.py <work dir (data/pieces.npz, data/pieces_stowed.npz, data/placements.json)> <base collision-proposal.json> <staging-p0 layout.json>
import sys, os, json, copy
import numpy as np
sys.dont_write_bytecode = True
W, BASEC, P0L = sys.argv[1:4]; j = os.path.join
D = np.load(j(W, 'data', 'pieces.npz')); Du = np.load(j(W, 'data', 'pieces_stowed.npz')); n = D['n']; off = np.r_[0, np.cumsum(n)]; P = D['pts']; PU = Du['pts']
PC = D['piece'].astype(str); PT = D['part'].astype(str); ISNEW = D['isNew'].astype(bool)
PL = json.load(open(j(W, 'data', 'placements.json'), encoding='utf-8')); T1 = np.array(PL['mechanisms'][0]['states']['t1'])
CB = json.load(open(BASEC, encoding='utf-8')); PN = 'SM_TL26_JumpSeatPan'
sel = lambda part, pred: [f for f in np.flatnonzero((PT == part) & ISNEW) if pred(PC[f], f)]
pts = lambda F, Q=P: np.concatenate([Q[off[f]:off[f + 1]] for f in F])
ctr = lambda f: P[off[f]:off[f + 1]].mean(0)
def aabb(name, F, Q=P):
    assert F, name; V = pts(F, Q); lo, hi = V.min(0), V.max(0)
    return {'name': name, 'min': [float(np.floor(v * 10) / 10) for v in lo], 'max': [float(np.ceil(v * 10) / 10) for v in hi]}
port = lambda f: ctr(f)[0] < 952.5
IC = 'SM_TL26_Interior_Crew'
FIX = [aabb('helm_jump_mount_plate', sel(IC, lambda p, f: p == 'helm_jump_mount_plate' or (p == 'helm_jump_bolt_rnd'))),
       aabb('helm_jump_mount_hood', sel(IC, lambda p, f: p == 'helm_jump_mount_hood')),
       aabb('helm_jump_hinge_seat_port', sel(IC, lambda p, f: p == 'helm_jump_hinge_seat' and port(f))), aabb('helm_jump_hinge_seat_stbd', sel(IC, lambda p, f: p == 'helm_jump_hinge_seat' and not port(f))),
       aabb('helm_jump_hinge_tube', sel(IC, lambda p, f: p == 'helm_jump_hinge_tube_rnd')),
       aabb('helm_jump_back_pad', sel(IC, lambda p, f: p == 'helm_jump_back_pad')),
       aabb('helm_jump_catch_port', sel(IC, lambda p, f: p == 'helm_jump_catch' and port(f))), aabb('helm_jump_catch_stbd', sel(IC, lambda p, f: p == 'helm_jump_catch' and not port(f)))]
ARMP = ('helm_jump_arm', 'helm_jump_arm_stud_rnd', 'helm_jump_bolt_rnd')
MG = [('helm_jump_pan_tray', sel(PN, lambda p, f: p == 'helm_jump_tray')), ('helm_jump_pan_cushion', sel(PN, lambda p, f: p == 'helm_jump_cushion')),
      ('helm_jump_arm_port', sel(PN, lambda p, f: p in ARMP and port(f))), ('helm_jump_arm_stbd', sel(PN, lambda p, f: p in ARMP and not port(f)))]
assert sum(len(F) for _, F in MG) == int((PT == PN).sum())
def xbox(b, M):
    C = np.array([[x, y, z] for x in (b['min'][0], b['max'][0]) for y in (b['min'][1], b['max'][1]) for z in (b['min'][2], b['max'][2])]) @ M[:3, :3].T + M[:3, 3]
    return {'min': [round(float(v), 4) + 0.0 for v in C.min(0)], 'max': [round(float(v), 4) + 0.0 for v in C.max(0)]}
MOVB = []
for nm, F in MG:
    b = aabb(nm, F); bu = xbox(b, T1); V = pts(F, PU)
    assert np.all(V >= np.array(bu['min']) - 1e-6) and np.all(V <= np.array(bu['max']) + 1e-6), nm      # the turned box still holds the stowed faces
    MOVB.append(dict(b, part=PN, mechanism='helm_jump_seat', states={'t0': {'min': b['min'], 'max': b['max']}, 't1': bu}))
inside = lambda p, b: np.all(p >= np.array(b['min']) - 1e-6, axis=-1) & np.all(p <= np.array(b['max']) + 1e-6, axis=-1)
def cover(Q, boxes, faces):
    miss = {}
    for f in faces:
        V = Q[off[f]:off[f + 1]]; ok = np.zeros(len(V), bool)
        for b in boxes: ok |= inside(V, b)
        if not ok.all(): miss[PC[f]] = miss.get(PC[f], 0) + 1
    return miss
NEWF = list(np.flatnonzero(ISNEW)); DOWN = FIX + [{'min': b['states']['t0']['min'], 'max': b['states']['t0']['max'], 'name': b['name']} for b in MOVB]
UP = FIX + [{'min': b['states']['t1']['min'], 'max': b['states']['t1']['max'], 'name': b['name']} for b in MOVB]
missD, missU = cover(P, DOWN, NEWF), cover(PU, UP, NEWF)
L0 = json.load(open(P0L, encoding='utf-8')); ROUTES = {k: np.array([list(p)[:2] for p in v['points']], float) for k, v in L0['routes'].items()}
def dseg(b, R):
    best = 1e9
    for a, c in zip(R[:-1], R[1:]):
        for t in np.linspace(0, 1, 401):
            p = a + (c - a) * t; q = np.clip(p, b['min'][:2], b['max'][:2]); best = min(best, float(np.linalg.norm(p - q)))
    return round(best - 32.0, 1)
OLD = [b for b in CB['furniture'] if b['name'] in ('helm_jump_seat', 'helm_jump_back')]; assert [b['name'] for b in OLD] == ['helm_jump_seat', 'helm_jump_back']
marg = lambda boxes: {r: min(dseg(b, R) for b in boxes) for r, R in sorted(ROUTES.items())}
mD, mU, mOld = marg(DOWN), marg(UP), marg(OLD)
perD = {b['name']: min(dseg(b, R) for R in ROUTES.values()) for b in DOWN}; perU = {b['name']: min(dseg(b, R) for R in ROUTES.values()) for b in UP}
# overlaps of the new boxes with the other boxes of the proposal (information: mount presses 0.1 into the locker, hood into the locker top and behind the liner face)
def ov(a, b): return all(min(a['max'][k], b['max'][k]) - max(a['min'][k], b['min'][k]) > 1e-6 for k in range(3))
OTHER = [(cat, b) for cat in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior') for b in CB[cat] if b['name'] not in ('helm_jump_seat', 'helm_jump_back')]
OVL = {s: sorted({'%s/%s' % (c, o['name']) for b in boxes for c, o in OTHER if ov(b, o)}) for s, boxes in (('down', DOWN), ('stowed', UP))}
NEWC = copy.deepcopy(CB); fu = CB['furniture']; i = [b['name'] for b in fu].index('helm_jump_seat'); assert fu[i + 1]['name'] == 'helm_jump_back'
NEWC['furniture'] = fu[:i] + FIX + fu[i + 2:]; NEWC['moving'] = CB['moving'] + MOVB
NEWC['counts'] = {k: len(NEWC[k]) for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')}; NEWC['counts']['total'] = sum(NEWC['counts'].values())
NEWC['revision'] = 'TL26 helm jump seat B (Claude): over candidate-rest-wash-cell-b; helm_jump_seat and helm_jump_back replaced by %d fixed per-element boxes (mount plate, hood, two hinge seats, hinge tube, back pad, two catches) and %d moving boxes on SM_TL26_JumpSeatPan (tray, cushion, two arms; states t0 down / t1 stowed of mechanism helm_jump_seat in data/placements.json)' % (len(FIX), len(MOVB))
OUT = j(W, 'data')
json.dump(NEWC, open(j(OUT, 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
DIFF = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-rest-wash-cell-b/data/collision-proposal.json', 'baseCounts': CB['counts'], 'counts': NEWC['counts'], 'removed': OLD, 'added': FIX, 'addedMoving': MOVB, 'changed': [],
        'noBox': {}, 'coverage': {'newFaces': len(NEWF), 'uncoveredDown': missD, 'uncoveredStowed': missU},
        'overlapsWithOtherBoxes': OVL,
        'routeMarginCm': {'down': mD, 'stowed': mU, 'old': mOld, 'perNewBoxDown': perD, 'perNewBoxStowed': perU, 'note': 'plan distance from each route polyline (staging-p0 layout, plan only) to the nearest box minus the capsule radius 32'},
        'note': 'per-element boxes; the moving boxes ride on SM_TL26_JumpSeatPan (apply the mechanism transform of the state); under the pan the floor is open in both states'}
json.dump(DIFF, open(j(OUT, 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('BOXES', len(FIX), len(MOVB), NEWC['counts'])
for b in FIX: print(' F', b['name'], b['min'], b['max'], 'route', perD[b['name']])
for b in MOVB: print(' M', b['name'], b['states']['t0'], b['states']['t1'], 'route', perD[b['name']], perU[b['name']])
print('down', mD); print('stowed', mU); print('old', mOld); print('uncovered', missD, missU); print('overlaps', OVL)
