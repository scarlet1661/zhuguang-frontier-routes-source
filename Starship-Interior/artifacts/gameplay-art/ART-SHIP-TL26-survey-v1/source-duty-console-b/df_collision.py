# TL26 duty console B (side frame), formal (Claude): per-element collision proposal over candidate-lab-stool-a (164 boxes).
#   Old box 'duty_console' goes; 'duty_screen' (the kept screen), 'duty_seat' and 'duty_seat_back' stay unchanged.
#   Fixed boxes (furniture, all in SM_TL26_Interior_Crew):
#     the bent side frame split where the plate changes role (boxes from its own corner points, so no box spans an empty bay):
#       duty_frame_leg    leg web + its edge flanges + the two grip posts (y <= -146)
#       duty_frame_web    upper web from the leg to the back edge + sloped bottom flange + shelf flange (y >= -150.9, z 52..78)
#       duty_frame_tower  screen tower at the back (y >= -116, z >= 78)
#     duty_frame_foot (foot plate + bolts), duty_frame_grip (bar + sleeve), duty_cable_run (strip + gland), duty_top, duty_stringer (+ tab), duty_end_strut,
#     duty_apron, duty_arm_pad, duty_log_holder (guides, back stop, catch block, pawl, paddle), duty_log_board (board, sheet, clip, lever), duty_screen_mount (hub, cheek, lip, cradle)
# Route margins: plan distance from each staging-p0 route to the nearest box minus the capsule radius 32; rule >= min(old, 3).
# Usage: python -B df_collision.py <work dir> <base collision-proposal.json> <staging-p0 layout.json>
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
FR = verts(sel(['duty_frame_web', 'duty_frame_flange', 'duty_frame_shelf'])); y, z = FR[:, 1], FR[:, 2]
FIX = [box('duty_frame_foot', verts(sel(['duty_frame_foot', 'duty_frame_bolt_rnd']))),
       box('duty_frame_leg', FR[y <= -146.0 + 1e-6]),
       box('duty_frame_web', FR[(y >= -150.9 - 1e-6) & (z >= 52.0) & (z <= 78.0 + 1e-6)]),
       box('duty_frame_tower', FR[(y >= -116.0 - 1e-6) & (z >= 78.0 - 1e-6)]),
       box('duty_frame_grip', verts(sel(['duty_frame_grip', 'duty_frame_grip_sleeve']))),
       box('duty_cable_run', verts(sel(['duty_cable_strip', 'duty_cable_gland_rnd']))),
       box('duty_top', verts(sel(['duty_top']))),
       box('duty_stringer', verts(sel(['duty_stringer', 'duty_stringer_tab']))),
       box('duty_end_strut', verts(sel(['duty_end_strut']))),
       box('duty_apron', verts(sel(['duty_apron']))),
       box('duty_arm_pad', verts(sel(['duty_arm_pad_rnd']))),
       box('duty_log_holder', verts(sel(['duty_log_guide', 'duty_log_stop', 'duty_log_catch_block', 'duty_log_catch_pawl', 'duty_log_catch_paddle']))),
       box('duty_log_board', verts(sel(['duty_log_board', 'duty_log_sheet', 'duty_log_clip', 'duty_log_clip_lever']))),
       box('duty_screen_mount', verts(sel(['duty_screen_hub_rnd', 'duty_screen_cheek', 'duty_screen_lip', 'duty_screen_cradle'])))]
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
OLDN = ['duty_console']; OLD = [b for b in CB['furniture'] if b['name'] in OLDN]; assert [b['name'] for b in OLD] == OLDN
marg = lambda boxes: {r: min(dseg(b, R) for b in boxes) for r, R in sorted(ROUTES.items())}
RM = {'old': marg(OLD), 'fixed': marg(FIX)}; PER = {b['name']: min(dseg(b, R) for R in ROUTES.values()) for b in FIX}
ROK = {'fixed': {r: RM['fixed'][r] >= min(RM['old'][r], 3.0) - 1e-6 for r in RM['fixed']}}
def ov(a, b): return all(min(a['max'][k], b['max'][k]) - max(a['min'][k], b['min'][k]) > 1e-6 for k in range(3))
OTHER = [(cat, b) for cat in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior') for b in CB[cat] if b['name'] not in OLDN]
OVL = {'fixed': sorted({'%s/%s' % (c, o['name']) for b in FIX for c, o in OTHER if ov(b, o)})}
NEWC = copy.deepcopy(CB); fu = CB['furniture']; i = [b['name'] for b in fu].index(OLDN[0])
NEWC['furniture'] = fu[:i] + FIX + fu[i + 1:]
NEWC['counts'] = {k: len(NEWC[k]) for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')}; NEWC['counts']['total'] = sum(NEWC['counts'].values())
NEWC['revision'] = 'TL26 duty console B (Claude): over candidate-lab-stool-a; duty_console replaced by %d fixed per-element boxes (side frame foot / leg / web / tower, grip, cable run, top, stringer, end strut, apron, arm pad, clipboard holder, clipboard, screen mount); duty_screen, duty_seat and duty_seat_back unchanged' % len(FIX)
json.dump(NEWC, open(j(W, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
DIFF = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-lab-stool-a/data/collision-proposal.json', 'baseCounts': CB['counts'], 'counts': NEWC['counts'], 'removed': OLD, 'added': FIX, 'addedMoving': [], 'changed': [],
        'noBox': {}, 'coverage': {'newFaces': int(ISNEW.sum()), 'uncovered': {'fixed': miss}}, 'overlapsWithOtherBoxes': OVL,
        'routeMarginCm': dict(RM, perNewBox=PER, exemptions={}, ok=ROK, note='plan distance from each route polyline (staging-p0 layout, plan only) to the nearest box minus the capsule radius 32; rule >= min(old, 3)'),
        'note': 'per-element boxes, no group box; the side frame is one bent plate, boxed in three parts (leg, web, tower) from its own corner points so no box spans the open bay above the top'}
json.dump(DIFF, open(j(W, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('BOXES', len(FIX), NEWC['counts'])
for b in FIX: print(' F', b['name'], b['min'], b['max'])
print('old', RM['old']); print('fixed', RM['fixed'], 'ok', all(ROK['fixed'].values())); print('uncovered', miss); print('overlaps', OVL)
