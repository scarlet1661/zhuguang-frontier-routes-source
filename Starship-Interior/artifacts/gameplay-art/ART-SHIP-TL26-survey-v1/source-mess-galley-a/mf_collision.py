# TL26 mess table + galley A, formal (Claude): per-element collision proposal for the new mess / galley parts.
# The old mess_table, galley and galley_upper boxes go (the old table leg had no box); mess_bench keeps its box. New boxes, one per element (no group box):
#   galley_cabinet        carcass (both side bays and the lowered middle bay) + door fronts + pull channel, clipped at the face of crew_wall_port
#   galley_counter        counter top slab + front lip (the well flange and the meal tray rim lie inside it; the well tub and the tray inside the cabinet box)
#   galley_cup            cup holder ring + arm + cup + lid on the galley end
#   galley_upper          upper cabinet body + doors + pull, clipped at the face of crew_wall_port
#   mess_table            folded top + spider plate + place mat
#   mess_table_pedestal   column;  mess_table_foot  deck plate + bolts;  mess_table_brace_aft / _fore  each knee brace
# Writes <out>/collision-proposal.json (the whole revised proposal) and <out>/collision-diff.json; prints the coverage and the route margins.
# Usage: python mf_collision.py <pieces.npz> <base collision-proposal.json> <staging-p0 layout.json> <out dir>
import sys, os, json, copy
import numpy as np
sys.dont_write_bytecode = True
NPZ, BASEC, P0L, OUT = sys.argv[1:5]
D = np.load(NPZ); n = D['n']; off = np.r_[0, np.cumsum(n)]; P = D['pts']; PC = D['piece'].astype(str); PT = D['part'].astype(str); ISNEW = D['isNew'].astype(bool)
CB = json.load(open(BASEC, encoding='utf-8')); WALL = [b for b in CB['hull'] if b['name'] == 'crew_wall_port'][0]; YW = WALL['max'][1]; DECK = [b for b in CB['decks'] if b['name'] == 'crew_deck'][0]
sel = lambda pred: [f for f in np.flatnonzero((PT == 'SM_TL26_Interior_Crew') & ISNEW) if pred(PC[f])]
pts = lambda F: np.concatenate([P[off[f]:off[f + 1]] for f in F])
ctr = lambda f: P[off[f]:off[f + 1]].mean(0)
def aabb(name, F, wallclip=False):
    Q = pts(F); lo, hi = Q.min(0), Q.max(0)
    if wallclip: lo[1] = max(lo[1], YW)
    return {'name': name, 'min': [float(np.floor(v * 10) / 10) for v in lo], 'max': [float(np.ceil(v * 10) / 10) for v in hi]}
BOX = [aabb('galley_cabinet', sel(lambda p: p in ('galley_carcass', 'galley_carcass_mid', 'galley_door', 'galley_pull')), True),
       aabb('galley_counter', sel(lambda p: p in ('galley_top', 'galley_top_lip_rnd')), True),
       aabb('galley_cup', sel(lambda p: p.startswith('galley_cup'))),
       aabb('galley_upper', sel(lambda p: p.startswith('galley_upper')), True),
       aabb('mess_table', sel(lambda p: p in ('mess_top_rnd', 'mess_spider', 'mess_place_mat'))),
       aabb('mess_table_pedestal', sel(lambda p: p == 'mess_pedestal_rnd')),
       aabb('mess_table_foot', sel(lambda p: p in ('mess_foot_plate', 'mess_foot_bolt')))]
BR = sel(lambda p: p == 'mess_brace')
BOX += [aabb('mess_table_brace_aft', [f for f in BR if ctr(f)[0] < 500]), aabb('mess_table_brace_fore', [f for f in BR if ctr(f)[0] > 500])]
for b in BOX:                                                                                    # nothing reaches into the deck slab box
    b['min'][2] = max(b['min'][2], DECK['max'][2]) if b['name'] in ('galley_cabinet', 'mess_table_foot') else b['min'][2]
EXEMPT = {}
KEEP = [WALL, DECK]; ALLB = BOX + KEEP
inside = lambda p, b: np.all(p >= np.array(b['min']) - 1e-6, axis=-1) & np.all(p <= np.array(b['max']) + 1e-6, axis=-1)
NEW = sel(lambda p: True); miss = {}
for f in NEW:
    Q = P[off[f]:off[f + 1]]; ok = np.zeros(len(Q), bool)
    for b in ALLB: ok |= inside(Q, b)
    if not ok.all(): miss[PC[f]] = miss.get(PC[f], 0) + 1
uncovered = {k: v for k, v in miss.items() if k not in EXEMPT}
L0 = json.load(open(P0L, encoding='utf-8')); ROUTES = {k: np.array([list(p)[:2] for p in v['points']], float) for k, v in L0['routes'].items()}
def dseg(b, R):
    best = 1e9
    for a, c in zip(R[:-1], R[1:]):
        for t in np.linspace(0, 1, 401):
            p = a + (c - a) * t; q = np.clip(p, b['min'][:2], b['max'][:2]); best = min(best, float(np.linalg.norm(p - q)))
    return round(best - 32.0, 1)
OLDN = ('mess_table', 'galley', 'galley_upper'); OLD = [b for b in CB['furniture'] if b['name'] in OLDN]; assert len(OLD) == 3
marg = lambda boxes: {r: min(dseg(b, R) for b in boxes) for r, R in sorted(ROUTES.items())}
mNew, mOld = marg(BOX), marg(OLD); perBox = {b['name']: min(dseg(b, R) for R in ROUTES.values()) for b in BOX}
NEWC = copy.deepcopy(CB); fu = CB['furniture']; i = [b['name'] for b in fu].index('mess_table'); rest = [b for b in fu if b['name'] not in OLDN]; j = [b['name'] for b in rest].index(fu[i - 1]['name']) + 1 if i else 0
NEWC['furniture'] = rest[:j] + BOX + rest[j:]
NEWC['counts'] = {k: len(NEWC[k]) for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')}; NEWC['counts']['total'] = sum(NEWC['counts'].values())
NEWC['revision'] = 'TL26 mess table + galley A (Claude): over candidate-rest-cabin-bunks-a; mess_table, galley and galley_upper replaced by %d per-element boxes, mess_bench kept' % len(BOX)
os.makedirs(OUT, exist_ok=True)
json.dump(NEWC, open(os.path.join(OUT, 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
DIFF = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-rest-cabin-bunks-a/data/collision-proposal.json', 'baseCounts': CB['counts'], 'counts': NEWC['counts'], 'removed': OLD, 'added': BOX, 'changed': [],
        'noBox': EXEMPT, 'coverage': {'newFaces': len(NEW), 'facesWithPointsOutside': miss, 'uncoveredOutsideExempt': uncovered, 'alsoCountedAsCover': ['crew_wall_port (the cabinet backs follow the curved wall behind its face)', 'crew_deck']},
        'routeMarginCm': {'new': mNew, 'old': mOld, 'perNewBox': perBox, 'note': 'plan distance from each route polyline (staging-p0 layout, plan only) to the nearest box minus the capsule radius 32'},
        'note': 'per-element boxes; the diagonal knee braces get one box each (under the table top, outside the bench knee space); the duty door (x 686..694) and the bunks are untouched'}
json.dump(DIFF, open(os.path.join(OUT, 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('BOXES', len(BOX), NEWC['counts']); [print(' ', b['name'], b['min'], b['max'], 'route', perBox[b['name']]) for b in BOX]; print('new', mNew); print('old', mOld); print('uncovered', uncovered, 'miss', miss)
