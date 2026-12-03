# TL26 duty watch seat B (bent tube), formal (Claude): per-element collision proposal over candidate-duty-console-b (177 boxes).
#   Old boxes 'duty_seat' (solid seat box) and 'duty_seat_back' (back slab) go; every other box stays as it is.
#   Fixed boxes (furniture, all in SM_TL26_Interior_Crew), from the new faces' own points; side suffix _lobby = the -x frame (x < 520), _helm = the +x frame:
#     duty_seat_post_<side>       back post of the bent tube above the rail top (z >= 40.1) + the two board clamps on it
#     duty_seat_rail_<side>       the rail under the seat (z 36.7..40.1, y <= -190) incl. the lower half of the back bend + the two pad clips
#     duty_seat_front_leg_<side>  front bend + front leg (y >= -194)
#     duty_seat_rear_leg_<side>   the welded rear leg
#     duty_seat_foot_<front|rear>_<side>  foot plate + socket + two bolts
#     duty_seat_cross_front / duty_seat_cross_rear  the two cross tubes
#     duty_seat_pad               seat board + seat cushion;  duty_seat_back_pad  back board + back cushion
# Route margins: plan distance from each staging-p0 route to the nearest box minus the capsule radius 32; rule >= min(old, 3).
# Usage: python -B wsf_collision.py <work dir> <base collision-proposal.json> <staging-p0 layout.json>
import sys, os, json, copy
import numpy as np
sys.dont_write_bytecode = True
W, BASEC, P0L = sys.argv[1:4]; j = os.path.join
D = dict(np.load(j(W, 'data', 'pieces.npz'))); n = D['n']; off = np.r_[0, np.cumsum(n)]; P = D['pts']; PC = D['piece'].astype(str); ISNEW = D['isNew'].astype(bool)
CB = json.load(open(BASEC, encoding='utf-8')); L0 = json.load(open(P0L, encoding='utf-8'))
ROUTES = {k: np.array([list(p)[:2] for p in v['points']], float) for k, v in L0['routes'].items()}
def sel(pieces): F = [f for f in np.flatnonzero(ISNEW & np.isin(PC, pieces))]; assert len(F), pieces; return F
def verts(F): return np.concatenate([P[off[f]:off[f + 1]] for f in F])
def box(name, V):
    assert len(V), name; lo, hi = V.min(0), V.max(0); return {'name': name, 'min': [float(np.floor(v * 10) / 10) for v in lo], 'max': [float(np.ceil(v * 10) / 10) for v in hi]}
E = 1e-6; FIX = []
FR, LG, CL, CP_, FT = (verts(sel([p])) for p in ('duty_seat_frame_rnd', 'duty_seat_leg_rnd', 'duty_seat_clip', 'duty_seat_clamp', 'duty_seat_foot'))
SO, BO = verts(sel(['duty_seat_socket_rnd'])), verts(sel(['duty_seat_bolt_rnd']))
for side, xm in (('lobby', lambda V: V[:, 0] < 520.0), ('helm', lambda V: V[:, 0] > 520.0)):
    f = FR[xm(FR)]; y, z = f[:, 1], f[:, 2]
    FIX.append(box('duty_seat_post_' + side, np.r_[f[z >= 40.1 - E], CP_[xm(CP_)]]))
    FIX.append(box('duty_seat_rail_' + side, np.r_[f[(z >= 36.7) & (z <= 40.1 + E) & (y <= -190.0)], CL[xm(CL)]]))
    FIX.append(box('duty_seat_front_leg_' + side, f[y >= -194.0 - E]))
    FIX.append(box('duty_seat_rear_leg_' + side, LG[xm(LG)]))
    for nm, ym in (('front', lambda V: V[:, 1] > -210.0), ('rear', lambda V: V[:, 1] < -210.0)):
        V = np.r_[FT, SO, BO]; FIX.append(box('duty_seat_foot_%s_%s' % (nm, side), V[xm(V) & ym(V)]))
CR = verts(sel(['duty_seat_cross_rnd']))
FIX.append(box('duty_seat_cross_front', CR[CR[:, 1] > -210.0])); FIX.append(box('duty_seat_cross_rear', CR[CR[:, 1] < -210.0]))
FIX.append(box('duty_seat_pad', verts(sel(['duty_seat_board', 'duty_seat_cushion_rnd']))))
FIX.append(box('duty_seat_back_pad', verts(sel(['duty_seat_back_board', 'duty_seat_back_pad_rnd']))))
inside = lambda p, b: np.all(p >= np.array(b['min']) - 1e-6, axis=-1) & np.all(p <= np.array(b['max']) + 1e-6, axis=-1)
miss = {}
for f in np.flatnonzero(ISNEW):
    V = P[off[f]:off[f + 1]]; ok = np.zeros(len(V), bool)
    for b in FIX: ok |= inside(V, b)
    if not ok.all(): miss[PC[f]] = miss.get(PC[f], 0) + 1
def dseg(b, R):
    best = 1e9
    for a, c in zip(R[:-1], R[1:]):
        for t in np.linspace(0, 1, 401):
            p = a + (c - a) * t; q = np.clip(p, b['min'][:2], b['max'][:2]); best = min(best, float(np.linalg.norm(p - q)))
    return round(best - 32.0, 1)
OLDN = ['duty_seat', 'duty_seat_back']; OLD = [b for b in CB['furniture'] if b['name'] in OLDN]; assert [b['name'] for b in OLD] == OLDN
marg = lambda boxes: {r: min(dseg(b, R) for b in boxes) for r, R in sorted(ROUTES.items())}
RM = {'old': marg(OLD), 'fixed': marg(FIX)}; PER = {b['name']: min(dseg(b, R) for R in ROUTES.values()) for b in FIX}
ROK = {'fixed': {r: RM['fixed'][r] >= min(RM['old'][r], 3.0) - 1e-6 for r in RM['fixed']}}
def ov(a, b): return all(min(a['max'][k], b['max'][k]) - max(a['min'][k], b['min'][k]) > 1e-6 for k in range(3))
OTHER = [(cat, b) for cat in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior') for b in CB[cat] if b['name'] not in OLDN]
OVL = {'fixed': sorted({'%s/%s' % (c, o['name']) for b in FIX for c, o in OTHER if ov(b, o)})}
NEWC = copy.deepcopy(CB); fu = CB['furniture']; i = [b['name'] for b in fu].index(OLDN[0]); assert fu[i + 1]['name'] == OLDN[1]
NEWC['furniture'] = fu[:i] + FIX + fu[i + 2:]
NEWC['counts'] = {k: len(NEWC[k]) for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')}; NEWC['counts']['total'] = sum(NEWC['counts'].values())
NEWC['revision'] = 'TL26 duty watch seat B (Claude): over candidate-duty-console-b; duty_seat and duty_seat_back replaced by %d fixed per-element boxes (per side: back post, rail, front leg, rear leg, two feet; two cross tubes, seat pad, back pad)' % len(FIX)
json.dump(NEWC, open(j(W, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
DIFF = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-duty-console-b/data/collision-proposal.json', 'baseCounts': CB['counts'], 'counts': NEWC['counts'], 'removed': OLD, 'added': FIX, 'addedMoving': [], 'changed': [],
        'noBox': {}, 'coverage': {'newFaces': int(ISNEW.sum()), 'uncovered': {'fixed': miss}}, 'overlapsWithOtherBoxes': OVL,
        'routeMarginCm': dict(RM, perNewBox=PER, exemptions={}, ok=ROK, note='plan distance from each route polyline (staging-p0 layout, plan only) to the nearest box minus the capsule radius 32; rule >= min(old, 3)'),
        'note': 'per-element boxes, no group box: each bent tube is boxed in its three runs (post, rail, front leg) from its own points, so no box spans the open space under the seat or between the pads'}
json.dump(DIFF, open(j(W, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('BOXES', len(FIX), NEWC['counts'])
for b in FIX: print(' F', b['name'], b['min'], b['max'])
print('old', RM['old']); print('fixed', RM['fixed'], 'ok', all(ROK['fixed'].values())); print('uncovered', miss); print('overlaps', OVL)
