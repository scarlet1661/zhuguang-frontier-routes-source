# TL26 rest cabin wash cell B, formal (Claude): per-element collision proposal for the one-piece shallow basin with side splash boards.
# The old wash_cell box (x -194.4..-100, y -190..-97, z -0.6..200) goes. New boxes, one per element (no group box), clipped at the face of crew_wall_starboard
# (y -93.39), at the face of bulkhead_machinery (x -196) and at the deck (z 0); the parts behind those faces (chase / cheek pressed into the curved liner and the
# bulkhead) are inside those boxes:
#   wash_chase                      the wet-wall chase behind the basin
#   wash_basin                      the moulded basin (bowl volume included; the drain ring and grate lie inside it)
#   wash_splash_board_port / _stbd  the two splash boards
#   wash_cheek                      the panel between the starboard board and the curved wall
#   wash_cabinet                    the cabinet under the basin
#   wash_kick                       graphite kick plate in the toe recess
#   wash_spout                      the spout with its nozzle
#   wash_valve                      the push valve
# No box of its own: the drain ring / grate (inside the basin box) and the stand pad (0.8 cm floor plate, below any step height; the floor stays walkable).
# Writes <out>/collision-proposal.json (the whole revised proposal) and <out>/collision-diff.json; prints the coverage and the route margins.
# Usage: python -B wcf_collision.py <pieces.npz> <base collision-proposal.json> <staging-p0 layout.json> <out dir>
import sys, os, json, copy
import numpy as np
sys.dont_write_bytecode = True
NPZ, BASEC, P0L, OUT = sys.argv[1:5]
D = np.load(NPZ); n = D['n']; off = np.r_[0, np.cumsum(n)]; P = D['pts']; PC = D['piece'].astype(str); PT = D['part'].astype(str); ISNEW = D['isNew'].astype(bool)
CB = json.load(open(BASEC, encoding='utf-8')); WALL = [b for b in CB['hull'] if b['name'] == 'crew_wall_starboard'][0]; YW = WALL['min'][1]
BULK = [b for b in CB['bulkheads'] if b['name'] == 'bulkhead_machinery' and b['min'][1] <= -190 and b['max'][1] >= -97][0]; XB = BULK['max'][0]
DECK = [b for b in CB['decks'] if b['name'] == 'crew_deck'][0]
sel = lambda pred: [f for f in np.flatnonzero((PT == 'SM_TL26_Interior_Crew') & ISNEW) if pred(PC[f])]
pts = lambda F: np.concatenate([P[off[f]:off[f + 1]] for f in F])
ctr = lambda f: P[off[f]:off[f + 1]].mean(0)
def aabb(name, F):
    assert F, name
    Q = pts(F); lo, hi = Q.min(0), Q.max(0); hi[1] = min(hi[1], YW); lo[0] = max(lo[0], XB); lo[2] = max(lo[2], 0.0); assert hi[1] > lo[1] and hi[0] > lo[0], name
    return {'name': name, 'min': [float(np.floor(v * 10) / 10) for v in lo], 'max': [float(np.ceil(v * 10) / 10) for v in hi]}
by = lambda nm: sel(lambda p: p == nm)
BRD = by('wash_splash_board')
BOX = [aabb('wash_chase', by('wash_chase')), aabb('wash_basin', by('wash_basin_rnd')),
       aabb('wash_splash_board_port', [f for f in BRD if ctr(f)[1] < -140]), aabb('wash_splash_board_stbd', [f for f in BRD if ctr(f)[1] > -140]),
       aabb('wash_cheek', by('wash_cheek')), aabb('wash_cabinet', by('wash_cabinet')), aabb('wash_kick', by('wash_kick')),
       aabb('wash_spout', by('wash_spout_rnd') + by('wash_spout_nozzle_rnd')), aabb('wash_valve', by('wash_valve_rnd'))]
inside = lambda p, b: np.all(p >= np.array(b['min']) - 1e-6, axis=-1) & np.all(p <= np.array(b['max']) + 1e-6, axis=-1)
bb = {b['name']: b for b in BOX}; EXEMPT = {}
for nm in ('wash_drain_ring_rnd', 'wash_drain_grate_rnd'):
    Q = pts(by(nm)); assert inside(Q, bb['wash_basin']).all(), nm; EXEMPT[nm] = 'inside the wash_basin box (bowl floor z %.2f..%.2f)' % (Q[:, 2].min(), Q[:, 2].max())
Q = pts(by('wash_stand_pad')); EXEMPT['wash_stand_pad'] = 'floor plate %.1f cm above the deck (x %.1f..%.1f, y %.1f..%.1f), below any step height; the player walks onto it' % (Q[:, 2].max(), Q[:, 0].min(), Q[:, 0].max(), Q[:, 1].min(), Q[:, 1].max())
KEEP = [WALL, BULK, DECK]; ALLB = BOX + KEEP
NEW = sel(lambda p: p not in EXEMPT); miss = {}
for f in NEW:
    Qf = P[off[f]:off[f + 1]]; ok = np.zeros(len(Qf), bool)
    for b in ALLB: ok |= inside(Qf, b)
    if not ok.all(): miss[PC[f]] = miss.get(PC[f], 0) + 1
L0 = json.load(open(P0L, encoding='utf-8')); ROUTES = {k: np.array([list(p)[:2] for p in v['points']], float) for k, v in L0['routes'].items()}
def dseg(b, R):
    best = 1e9
    for a, c in zip(R[:-1], R[1:]):
        for t in np.linspace(0, 1, 401):
            p = a + (c - a) * t; q = np.clip(p, b['min'][:2], b['max'][:2]); best = min(best, float(np.linalg.norm(p - q)))
    return round(best - 32.0, 1)
OLD = [b for b in CB['furniture'] if b['name'] == 'wash_cell']; assert len(OLD) == 1
marg = lambda boxes: {r: min(dseg(b, R) for b in boxes) for r, R in sorted(ROUTES.items())}
mNew, mOld = marg(BOX), marg(OLD); perBox = {b['name']: min(dseg(b, R) for R in ROUTES.values()) for b in BOX}
NEWC = copy.deepcopy(CB); fu = CB['furniture']; i = [b['name'] for b in fu].index('wash_cell')
NEWC['furniture'] = fu[:i] + BOX + fu[i + 1:]
NEWC['counts'] = {k: len(NEWC[k]) for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')}; NEWC['counts']['total'] = sum(NEWC['counts'].values())
NEWC['revision'] = 'TL26 rest wash cell B (Claude): over candidate-lobby-lockers-b; wash_cell replaced by %d per-element boxes (chase, basin, two splash boards, cheek, cabinet, kick, spout, valve); drain inside the basin box, stand pad is a floor plate' % len(BOX)
os.makedirs(OUT, exist_ok=True)
json.dump(NEWC, open(os.path.join(OUT, 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
DIFF = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-lobby-lockers-b/data/collision-proposal.json', 'baseCounts': CB['counts'], 'counts': NEWC['counts'], 'removed': OLD, 'added': BOX, 'changed': [],
        'noBox': EXEMPT, 'coverage': {'newFaces': len(NEW), 'uncoveredOutsideExempt': miss,
                                      'alsoCountedAsCover': ['crew_wall_starboard (chase / cheek pressed into the curved liner behind its face at y %.2f)' % YW, 'bulkhead_machinery (chase back 0.1 into the bulkhead behind x %.1f)' % XB, 'crew_deck (feet below z 0)']},
        'routeMarginCm': {'new': mNew, 'old': mOld, 'perNewBox': perBox, 'note': 'plan distance from each route polyline (staging-p0 layout, plan only) to the nearest box minus the capsule radius 32'},
        'note': 'per-element boxes; the toe recess under the cabinet is open between the kick box (x <= -112) and the cabinet box (z >= 10)'}
json.dump(DIFF, open(os.path.join(OUT, 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('BOXES', len(BOX), NEWC['counts']); [print(' ', b['name'], b['min'], b['max'], 'route', perBox[b['name']]) for b in BOX]; print('new', mNew); print('old', mOld); print('uncovered', miss, 'exempt', EXEMPT)
