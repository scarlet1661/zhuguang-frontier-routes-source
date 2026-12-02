# TL26 lobby lockers B, formal (Claude): per-element collision proposal for the junction lockers with the quick-grab niche.
# The old lobby_lockers box (x 190..320, y -446..-402, z -0.6..150) goes. New boxes, one per element (no group box), clipped at the face of crew_wall_port (y -446.61);
# the parts behind that face (end panel / top / divider / floor backs pressed into the curved liner) are inside crew_wall_port, below z 0 inside crew_deck:
#   lobby_lockers_end_aft / _fore     the two 2 cm end panels (toe notch included)
#   lobby_lockers_top                 2.5 cm top meeting the wall
#   lobby_lockers_bottom              bottom panel z 10.2..12 (front strip under the doors)
#   lobby_lockers_kick                graphite kick plate in the toe recess
#   lobby_lockers_door_niche / _mid / _fore   the three flush doors (the niche door is the short one under the niche)
#   lobby_lockers_divider_aft / _fore graphite dividers (the aft one is the fore side wall of the niche)
#   lobby_lockers_niche_floor / _back / _lip  the niche shelf, its back panel and the alloy sill
#   lobby_duty_bag                    the duty bag with its grab loop (static here; if gameplay makes it a pickup it moves to its own actor with this box)
# No box of its own: the pull folds and backers (inside the closed cabinet, behind the door boxes, between end / top / bottom boxes; not reachable).
# Writes <out>/collision-proposal.json (the whole revised proposal) and <out>/collision-diff.json; prints the coverage and the route margins.
# Usage: python llf_collision.py <pieces.npz> <base collision-proposal.json> <staging-p0 layout.json> <out dir>
import sys, os, json, copy
import numpy as np
sys.dont_write_bytecode = True
NPZ, BASEC, P0L, OUT = sys.argv[1:5]
D = np.load(NPZ); n = D['n']; off = np.r_[0, np.cumsum(n)]; P = D['pts']; PC = D['piece'].astype(str); PT = D['part'].astype(str); ISNEW = D['isNew'].astype(bool)
CB = json.load(open(BASEC, encoding='utf-8')); WALL = [b for b in CB['hull'] if b['name'] == 'crew_wall_port' and b['min'][0] <= 190 and b['max'][0] >= 320][0]; YW = WALL['max'][1]
DECK = [b for b in CB['decks'] if b['name'] == 'crew_deck'][0]
sel = lambda pred: [f for f in np.flatnonzero((PT == 'SM_TL26_Interior_Crew') & ISNEW) if pred(PC[f])]
pts = lambda F: np.concatenate([P[off[f]:off[f + 1]] for f in F])
ctr = lambda f: P[off[f]:off[f + 1]].mean(0)
def aabb(name, F):
    assert F, name
    Q = pts(F); lo, hi = Q.min(0), Q.max(0); lo[1] = max(lo[1], YW); lo[2] = max(lo[2], 0.0); assert hi[1] > lo[1], name
    return {'name': name, 'min': [float(np.floor(v * 10) / 10) for v in lo], 'max': [float(np.ceil(v * 10) / 10) for v in hi]}
by = lambda nm: sel(lambda p: p == nm)
END, DOOR, DIV = by('lobby_lockers_end'), by('lobby_lockers_door'), by('lobby_lockers_divider')
BOX = [aabb('lobby_lockers_end_aft', [f for f in END if ctr(f)[0] < 255]), aabb('lobby_lockers_end_fore', [f for f in END if ctr(f)[0] > 255]),
       aabb('lobby_lockers_top', by('lobby_lockers_top_rnd')), aabb('lobby_lockers_bottom', by('lobby_lockers_bottom')), aabb('lobby_lockers_kick', by('lobby_lockers_kick')),
       aabb('lobby_lockers_door_niche', [f for f in DOOR if ctr(f)[0] < 234]), aabb('lobby_lockers_door_mid', [f for f in DOOR if 234 < ctr(f)[0] < 276]),
       aabb('lobby_lockers_door_fore', [f for f in DOOR if ctr(f)[0] > 276]),
       aabb('lobby_lockers_divider_aft', [f for f in DIV if ctr(f)[0] < 255]), aabb('lobby_lockers_divider_fore', [f for f in DIV if ctr(f)[0] > 255]),
       aabb('lobby_lockers_niche_floor', by('lobby_lockers_niche_floor')), aabb('lobby_lockers_niche_back', by('lobby_lockers_niche_back')),
       aabb('lobby_lockers_niche_lip', by('lobby_lockers_niche_lip_rnd')), aabb('lobby_duty_bag', by('lobby_duty_bag_rnd') + by('lobby_duty_bag_loop'))]
inside = lambda p, b: np.all(p >= np.array(b['min']) - 1e-6, axis=-1) & np.all(p <= np.array(b['max']) + 1e-6, axis=-1)
ENCL = {'lo': [190.0, YW, 10.2], 'hi': [320.0, -402.0, 148.0]}                       # the closed cabinet cavity (behind the doors, inside end / top / bottom)
EXEMPT = {}
for nm in ('lobby_lockers_pull_fold', 'lobby_lockers_pull_backer'):
    Q = pts(by(nm)); assert inside(Q, {'min': ENCL['lo'], 'max': ENCL['hi']}).all(), nm
    EXEMPT[nm] = 'inside the closed cabinet behind the door boxes (y %.1f..%.1f, z %.1f..%.1f), not reachable' % (Q[:, 1].min(), Q[:, 1].max(), Q[:, 2].min(), Q[:, 2].max())
KEEP = [WALL, DECK]; ALLB = BOX + KEEP
NEW = sel(lambda p: p not in EXEMPT); miss = {}
for f in NEW:
    Q = P[off[f]:off[f + 1]]; ok = np.zeros(len(Q), bool)
    for b in ALLB: ok |= inside(Q, b)
    if not ok.all(): miss[PC[f]] = miss.get(PC[f], 0) + 1
L0 = json.load(open(P0L, encoding='utf-8')); ROUTES = {k: np.array([list(p)[:2] for p in v['points']], float) for k, v in L0['routes'].items()}
def dseg(b, R):
    best = 1e9
    for a, c in zip(R[:-1], R[1:]):
        for t in np.linspace(0, 1, 401):
            p = a + (c - a) * t; q = np.clip(p, b['min'][:2], b['max'][:2]); best = min(best, float(np.linalg.norm(p - q)))
    return round(best - 32.0, 1)
OLD = [b for b in CB['furniture'] if b['name'] == 'lobby_lockers']; assert len(OLD) == 1
marg = lambda boxes: {r: min(dseg(b, R) for b in boxes) for r, R in sorted(ROUTES.items())}
mNew, mOld = marg(BOX), marg(OLD); perBox = {b['name']: min(dseg(b, R) for R in ROUTES.values()) for b in BOX}
NEWC = copy.deepcopy(CB); fu = CB['furniture']; i = [b['name'] for b in fu].index('lobby_lockers')
NEWC['furniture'] = fu[:i] + BOX + fu[i + 1:]
NEWC['counts'] = {k: len(NEWC[k]) for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')}; NEWC['counts']['total'] = sum(NEWC['counts'].values())
NEWC['revision'] = 'TL26 lobby lockers B (Claude): over candidate-mess-bench-b; lobby_lockers replaced by %d per-element boxes (end panels, top, bottom, kick, three doors, two dividers, niche floor / back / lip, duty bag); pull folds and backers enclosed' % len(BOX)
os.makedirs(OUT, exist_ok=True)
json.dump(NEWC, open(os.path.join(OUT, 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
DIFF = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-mess-bench-b/data/collision-proposal.json', 'baseCounts': CB['counts'], 'counts': NEWC['counts'], 'removed': OLD, 'added': BOX, 'changed': [],
        'noBox': EXEMPT, 'coverage': {'newFaces': len(NEW), 'uncoveredOutsideExempt': miss, 'alsoCountedAsCover': ['crew_wall_port (backs pressed into the curved liner behind its face at y %.2f)' % YW, 'crew_deck (end panel / kick feet 0.5 into the deck)']},
        'routeMarginCm': {'new': mNew, 'old': mOld, 'perNewBox': perBox, 'note': 'plan distance from each route polyline (staging-p0 layout, plan only) to the nearest box minus the capsule radius 32'},
        'note': 'per-element boxes; the toe recess under the doors is open between the kick box (y <= -410.3) and the door boxes (z >= 12.4)'}
json.dump(DIFF, open(os.path.join(OUT, 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('BOXES', len(BOX), NEWC['counts']); [print(' ', b['name'], b['min'], b['max'], 'route', perBox[b['name']]) for b in BOX]; print('new', mNew); print('old', mOld); print('uncovered', miss, 'exempt', EXEMPT)
