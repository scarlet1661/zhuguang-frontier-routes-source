# TL26 rest cabin bunks A, formal (Claude): per-element collision proposal for the new bunk parts.
# The old bunk_lower / bunk_upper boxes go; bunk_lower_base keeps its box. New boxes, one per element (no group box):
#   bunk_lower        lower mattress + blanket + cuff
#   bunk_upper        upper deck + fascia + upper mattress + blanket + cuff
#   bunk_upper_beam_<k>_wall / _aisle   each tapered beam in two halves (from the face of crew_wall_port to the mid point, mid point to the end cap), so the box
#                     follows the rising underside; the root plates lie inside crew_wall_port and get no box
#   bunk_ladder_stile_<k>  stile + its foot and head bracket;  bunk_ladder_tread_<k>  per tread;  bunk_ladder_grab_<seg>  per straight run of the grab
# Pillows (soft, on the mattress) and the wall pads get no box: the lower pad lies inside crew_wall_port, the upper pad is a soft lining <= 2.9 cm on the liner.
# Writes <out>/collision-proposal.json (the whole revised proposal) and <out>/collision-diff.json; prints the coverage and R3 margins.
# Usage: python r4_collision.py <pieces.npz> <base collision-proposal.json> <out dir>
import sys, os, json, copy
import numpy as np
sys.dont_write_bytecode = True
NPZ, BASEC, OUT = sys.argv[1:4]
D = np.load(NPZ); n = D['n']; off = np.r_[0, np.cumsum(n)]; P = D['pts']; PC = D['piece'].astype(str); PT = D['part'].astype(str)
CB = json.load(open(BASEC, encoding='utf-8')); WALL = [b for b in CB['hull'] if b['name'] == 'crew_wall_port'][0]; YW = WALL['max'][1]
sel = lambda names: [f for f in np.flatnonzero(PT == 'SM_TL26_Interior_Crew') if PC[f] in names]
ctr = lambda f: P[off[f]:off[f + 1]].mean(0)
pts = lambda F: np.concatenate([P[off[f]:off[f + 1]] for f in F])
def aabb(name, F, clip=None):
    Q = pts(F); lo, hi = Q.min(0), Q.max(0)
    if clip: lo = np.maximum(lo, clip[0]); hi = np.minimum(hi, clip[1])
    return {'name': name, 'min': [float(np.floor(v * 10) / 10) for v in lo], 'max': [float(np.ceil(v * 10) / 10) for v in hi]}
BOX = []
BOX.append(aabb('bunk_lower', sel(['bunk_lower_mattress_rnd', 'bunk_lower_blanket', 'bunk_lower_blanket_cuff'])))
BOX.append(aabb('bunk_upper', sel(['bunk_upper_deck', 'bunk_upper_fascia', 'bunk_upper_mattress_rnd', 'bunk_upper_blanket', 'bunk_upper_blanket_cuff'])))
BEAMS = sel(['bunk_upper_beam', 'bunk_upper_beam_end'])
for k, xc in enumerate((-122.0, -50.0, 22.0), 1):
    F = [f for f in BEAMS if abs(ctr(f)[0] - xc) < 10]; Q = pts(F); FB = [f for f in F if PC[f] == 'bunk_upper_beam']; QB = pts(FB)
    yw = QB[:, 1].min(); za = QB[np.argmin(QB[:, 1]), 2]; low = QB[QB[:, 2] < QB[:, 2].min() + 0.01]                    # underside: from the wall point (min z) to the aisle end
    ya = QB[:, 1].max(); zb = QB[(QB[:, 1] > ya - 0.01)][:, 2].min()
    zu = lambda y: za + (zb - za) * (y - yw) / (ya - yw); ym = 0.5 * (YW + Q[:, 1].max())
    x0, x1 = float(np.floor(Q[:, 0].min() * 10) / 10), float(np.ceil(Q[:, 0].max() * 10) / 10); ztop = float(np.ceil(QB[:, 2].max() * 10) / 10)
    BOX.append({'name': 'bunk_upper_beam_%d_wall' % k, 'min': [x0, round(YW, 2), float(np.floor(zu(YW) * 10) / 10)], 'max': [x1, round(ym, 1), ztop]})
    BOX.append({'name': 'bunk_upper_beam_%d_aisle' % k, 'min': [x0, round(ym, 1), float(np.floor(min(zu(ym), pts([f for f in F if PC[f] == 'bunk_upper_beam_end'])[:, 2].min()) * 10) / 10)], 'max': [x1, float(np.ceil(Q[:, 1].max() * 10) / 10), ztop]})
ST = sel(['bunk_ladder_stile', 'bunk_ladder_foot_bracket', 'bunk_ladder_head_bracket'])
for k, (nm, cond) in enumerate((('aisle', lambda y: y > -381), ('inner', lambda y: y <= -381)), 1): BOX.append(aabb('bunk_ladder_stile_%s' % nm, [f for f in ST if cond(ctr(f)[1])]))
TR = sel(['bunk_ladder_tread'])
for nm, cond in (('low', lambda z: z < 70), ('high', lambda z: z >= 70)): BOX.append(aabb('bunk_ladder_tread_%s' % nm, [f for f in TR if cond(ctr(f)[2])]))
GR = sel(['bunk_ladder_grab_rnd'])
segs = (('rise', lambda c: c[0] > 45 and c[2] < 180), ('top', lambda c: c[2] >= 178), ('drop', lambda c: c[0] < 35 and c[2] < 180))
for nm, cond in segs: BOX.append(aabb('bunk_ladder_grab_%s' % nm, [f for f in GR if cond(ctr(f))]))
EXEMPT = {'bunk_lower_pillow_rnd': 'soft pillow lying on the mattress', 'bunk_upper_pillow_rnd': 'soft pillow lying on the mattress', 'bunk_lower_wall_pad': 'soft wall lining, inside crew_wall_port', 'bunk_upper_wall_pad': 'soft wall lining <= 2.9 cm on the liner', 'bunk_upper_beam_root': 'wall plates, inside crew_wall_port'}
# coverage: every point of every new bunk face lies in a new box, the kept base box or crew_wall_port (exempt pieces listed apart)
KEEP = [b for b in CB['furniture'] if b['name'] == 'bunk_lower_base'] + [WALL]; ALLB = BOX + KEEP
inside = lambda p, b: np.all(p >= np.array(b['min']) - 1e-6, axis=-1) & np.all(p <= np.array(b['max']) + 1e-6, axis=-1)
NEW = [f for f in np.flatnonzero((PT == 'SM_TL26_Interior_Crew') & D['isNew'].astype(bool))]
miss = {}
for f in NEW:
    Q = P[off[f]:off[f + 1]]; ok = np.zeros(len(Q), bool)
    for b in ALLB: ok |= inside(Q, b)
    if not ok.all(): miss[PC[f]] = miss.get(PC[f], 0) + 1
uncovered = {k: v for k, v in miss.items() if k not in EXEMPT}
# R3 margin per box (plan distance from the route polyline, capsule radius 32)
R3 = np.array([(-50, -305), (110, -270), (170, -270), (250, -262), (420, -268), (520, -278)], float)
def dseg(b):
    best = 1e9
    for a, c in zip(R3[:-1], R3[1:]):
        for t in np.linspace(0, 1, 401):
            p = a + (c - a) * t; q = np.clip(p, b['min'][:2], b['max'][:2]); best = min(best, float(np.linalg.norm(p - q)))
    return round(best - 32.0, 1)
OLD = {b['name']: b for b in CB['furniture'] if b['name'] in ('bunk_lower', 'bunk_upper')}
margins = {b['name']: dseg(b) for b in BOX}; oldm = {k: dseg(b) for k, b in OLD.items()}
NEWC = copy.deepcopy(CB); fu = [b for b in NEWC['furniture'] if b['name'] not in OLD]; i = [b['name'] for b in fu].index('bunk_lower_base') + 1; NEWC['furniture'] = fu[:i] + BOX + fu[i:]
NEWC['counts'] = {k: len(NEWC[k]) for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')}; NEWC['counts']['total'] = sum(NEWC['counts'].values())
NEWC['revision'] = 'TL26 rest cabin bunks A (Claude): over candidate-b4-g2-helm-console; bunk_lower and bunk_upper replaced by %d per-element boxes, bunk_lower_base kept' % len(BOX)
os.makedirs(OUT, exist_ok=True)
json.dump(NEWC, open(os.path.join(OUT, 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
DIFF = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-b4-g2-helm-console/data/collision-proposal.json', 'baseCounts': CB['counts'], 'counts': NEWC['counts'], 'removed': list(OLD.values()), 'added': BOX, 'changed': [],
        'noBox': EXEMPT, 'coverage': {'newFaces': len(NEW), 'facesWithPointsOutside': miss, 'uncoveredOutsideExempt': uncovered},
        'r3MarginCm': {'new': margins, 'old': oldm, 'note': 'plan distance from the R3_rest_to_watch polyline minus the capsule radius 32'},
        'note': 'per-element boxes; the beams are split in two halves so the box follows the rising underside (largest gap under a half: see underGapCm); nothing closes the rest cabin door (x 167.5..172.5)'}
DIFF['underGapCm'] = {}
for k, xc in enumerate((-122.0, -50.0, 22.0), 1):
    FB = [f for f in BEAMS if abs(ctr(f)[0] - xc) < 10 and PC[f] == 'bunk_upper_beam']; QB = pts(FB); yw = QB[:, 1].min(); za = QB[np.argmin(QB[:, 1]), 2]; ya = QB[:, 1].max(); zb = QB[(QB[:, 1] > ya - 0.01)][:, 2].min()
    for h in ('wall', 'aisle'):
        b = [x for x in BOX if x['name'] == 'bunk_upper_beam_%d_%s' % (k, h)][0]; y1 = min(b['max'][1], ya); zt = za + (zb - za) * (y1 - yw) / (ya - yw); DIFF['underGapCm'][b['name']] = round(zt - b['min'][2], 1)
json.dump(DIFF, open(os.path.join(OUT, 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('BOXES', len(BOX), NEWC['counts']); [print(' ', b['name'], b['min'], b['max'], 'r3', margins[b['name']]) for b in BOX]; print('old r3', oldm); print('uncovered', uncovered, 'miss', miss); print('underGap', DIFF['underGapCm'])
