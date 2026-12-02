# TL26 mess bench B, formal (Claude): per-element collision proposal for the cantilever bench.
# The old mess_bench box (x 430..570, y -446..-412, z -0.6..45, down to the deck) goes. New boxes, one per element (no group box), clipped at the face of crew_wall_port:
#   mess_bench_cushion          seat cushion (overhangs the pan by 2 cm)
#   mess_bench_pan              folded alloy pan with its turned-down lip
#   mess_bench_bracket_aft / _fore   each 2.4 cm plate bracket (x 452 / 548)
# No box of its own (inside crew_wall_port, whose face at y -446.61 stands in front of the curved liner): the back pad (y -465..-455.5), the two wall plates and their
# bolts (y -458..-447). The floor under the bench stays free: nothing reaches below z 6.
# Writes <out>/collision-proposal.json (the whole revised proposal) and <out>/collision-diff.json; prints the coverage and the route margins.
# Usage: python mbf_collision.py <pieces.npz> <base collision-proposal.json> <staging-p0 layout.json> <out dir>
import sys, os, json, copy
import numpy as np
sys.dont_write_bytecode = True
NPZ, BASEC, P0L, OUT = sys.argv[1:5]
D = np.load(NPZ); n = D['n']; off = np.r_[0, np.cumsum(n)]; P = D['pts']; PC = D['piece'].astype(str); PT = D['part'].astype(str); ISNEW = D['isNew'].astype(bool)
CB = json.load(open(BASEC, encoding='utf-8')); WALL = [b for b in CB['hull'] if b['name'] == 'crew_wall_port'][0]; YW = WALL['max'][1]; DECK = [b for b in CB['decks'] if b['name'] == 'crew_deck'][0]
sel = lambda pred: [f for f in np.flatnonzero((PT == 'SM_TL26_Interior_Crew') & ISNEW) if pred(PC[f])]
pts = lambda F: np.concatenate([P[off[f]:off[f + 1]] for f in F])
ctr = lambda f: P[off[f]:off[f + 1]].mean(0)
def aabb(name, F):
    Q = pts(F); lo, hi = Q.min(0), Q.max(0); lo[1] = max(lo[1], YW); assert hi[1] > lo[1], name
    return {'name': name, 'min': [float(np.floor(v * 10) / 10) for v in lo], 'max': [float(np.ceil(v * 10) / 10) for v in hi]}
BR = sel(lambda p: p == 'mess_bench_bracket')
BOX = [aabb('mess_bench_cushion', sel(lambda p: p == 'mess_bench_cushion_rnd')), aabb('mess_bench_pan', sel(lambda p: p == 'mess_bench_pan_rnd')),
       aabb('mess_bench_bracket_aft', [f for f in BR if ctr(f)[0] < 500]), aabb('mess_bench_bracket_fore', [f for f in BR if ctr(f)[0] > 500])]
inside = lambda p, b: np.all(p >= np.array(b['min']) - 1e-6, axis=-1) & np.all(p <= np.array(b['max']) + 1e-6, axis=-1)
EXEMPT = {}
for nm in ('mess_bench_back_rnd', 'mess_bench_wall_plate', 'mess_bench_bolt_rnd'):
    Q = pts(sel(lambda p: p == nm)); assert inside(Q, WALL).all(), nm
    EXEMPT[nm] = 'inside crew_wall_port (y %.1f..%.1f behind its face at %.2f)' % (Q[:, 1].min(), Q[:, 1].max(), YW)
KEEP = [WALL, DECK]; ALLB = BOX + KEEP
NEW = sel(lambda p: True); miss = {}
for f in NEW:
    Q = P[off[f]:off[f + 1]]; ok = np.zeros(len(Q), bool)
    for b in ALLB: ok |= inside(Q, b)
    if not ok.all(): miss[PC[f]] = miss.get(PC[f], 0) + 1
uncovered = dict(miss)
L0 = json.load(open(P0L, encoding='utf-8')); ROUTES = {k: np.array([list(p)[:2] for p in v['points']], float) for k, v in L0['routes'].items()}
def dseg(b, R):
    best = 1e9
    for a, c in zip(R[:-1], R[1:]):
        for t in np.linspace(0, 1, 401):
            p = a + (c - a) * t; q = np.clip(p, b['min'][:2], b['max'][:2]); best = min(best, float(np.linalg.norm(p - q)))
    return round(best - 32.0, 1)
OLD = [b for b in CB['furniture'] if b['name'] == 'mess_bench']; assert len(OLD) == 1
marg = lambda boxes: {r: min(dseg(b, R) for b in boxes) for r, R in sorted(ROUTES.items())}
mNew, mOld = marg(BOX), marg(OLD); perBox = {b['name']: min(dseg(b, R) for R in ROUTES.values()) for b in BOX}
NEWC = copy.deepcopy(CB); fu = CB['furniture']; i = [b['name'] for b in fu].index('mess_bench')
NEWC['furniture'] = fu[:i] + BOX + fu[i + 1:]
NEWC['counts'] = {k: len(NEWC[k]) for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')}; NEWC['counts']['total'] = sum(NEWC['counts'].values())
NEWC['revision'] = 'TL26 mess bench B (Claude): over candidate-mess-galley-a; mess_bench replaced by %d per-element boxes (cushion, pan, two brackets); back pad and wall plates inside crew_wall_port' % len(BOX)
os.makedirs(OUT, exist_ok=True)
json.dump(NEWC, open(os.path.join(OUT, 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
DIFF = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-mess-galley-a/data/collision-proposal.json', 'baseCounts': CB['counts'], 'counts': NEWC['counts'], 'removed': OLD, 'added': BOX, 'changed': [],
        'noBox': EXEMPT, 'coverage': {'newFaces': len(NEW), 'facesWithPointsOutside': miss, 'uncoveredOutsideExempt': uncovered, 'alsoCountedAsCover': ['crew_wall_port (back pad, wall plates and bolts sit behind its face, on the curved liner)', 'crew_deck']},
        'routeMarginCm': {'new': mNew, 'old': mOld, 'perNewBox': perBox, 'note': 'plan distance from each route polyline (staging-p0 layout, plan only) to the nearest box minus the capsule radius 32'},
        'note': 'per-element boxes; the floor under the cantilever bench is free (lowest box z %.1f, bracket bottoms at the wall)' % min(b['min'][2] for b in BOX)}
json.dump(DIFF, open(os.path.join(OUT, 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('BOXES', len(BOX), NEWC['counts']); [print(' ', b['name'], b['min'], b['max'], 'route', perBox[b['name']]) for b in BOX]; print('new', mNew); print('old', mOld); print('uncovered', uncovered, 'exempt', EXEMPT)
