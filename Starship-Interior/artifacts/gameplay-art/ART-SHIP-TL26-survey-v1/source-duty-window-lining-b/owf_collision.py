# TL26 duty observation-window lining B, formal (Claude): per-element collision proposal over candidate-duty-seat-b (191 boxes). Nothing is removed.
#   Elements = connected pieces of the new faces: 10 clamp-frame segments (sill aft / fore, head aft / fore, jamb aft / fore x lower / mid / upper, each with its gasket strip),
#   4 corner blocks, the cover panel under the sill; every screw / quarter-turn goes with the element it is let into.
#   An element whose points all lie inside the existing hull box crew_wall_starboard gets no box (that box already stands there). Every other element gets its own boxes from its own
#   faces, cut into z slabs of <= SLAB cm where it runs up a slanted wall facet (polygons clipped to the slab, so no box spans more than its own slab of the element).
# Route margins: plan distance from each staging-p0 route to the nearest new box minus the capsule radius 32; rule >= min(base margin of the bulkhead + furniture boxes, 3).
# Usage: python -B owf_collision.py <work dir> <base collision-proposal.json> <staging-p0 layout.json>
import sys, os, json, copy, math
import numpy as np
sys.dont_write_bytecode = True
W, BASEC, P0L = sys.argv[1:4]; j = os.path.join
D = dict(np.load(j(W, 'data', 'pieces.npz'))); n = D['n']; off = np.r_[0, np.cumsum(n)]; P = D['pts']; PC = D['piece'].astype(str); ISNEW = D['isNew'].astype(bool)
CB = json.load(open(BASEC, encoding='utf-8')); L0 = json.load(open(P0L, encoding='utf-8'))
ROUTES = {k: np.array([list(p)[:2] for p in v['points']], float) for k, v in L0['routes'].items()}
SLAB, E = 8.0, 1e-6
HOSTP, FASTP = ['ow_b_bar_rnd', 'ow_b_seal', 'ow_b_corner', 'ow_b_panel'], ['ow_b_screw_rnd', 'ow_b_qturn_rnd']
NEWF = np.flatnonzero(ISNEW); assert set(PC[NEWF]) == set(HOSTP + FASTP), set(PC[NEWF])
V = lambda f: P[off[f]:off[f + 1]]
def components(F):
    par = {f: f for f in F}
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    seen = {}
    for f in F:
        for q in V(f):
            k = tuple(np.round(q, 3))
            if k in seen: a, b = find(f), find(seen[k]); par[a] = b
            else: seen[k] = f
    G = {}
    for f in F: G.setdefault(find(f), []).append(f)
    return list(G.values())
def bb(F): Q = np.concatenate([V(f) for f in F]); return Q.min(0), Q.max(0)
def bbdist(a, b): return float(np.linalg.norm(np.maximum(0, np.maximum(a[0] - b[1], b[0] - a[1]))))
host = [f for f in NEWF if PC[f] in HOSTP]; fast = [f for f in NEWF if PC[f] in FASTP]
HC = components(host)
main = [c for c in HC if not all(PC[f] == 'ow_b_seal' for f in c)]; seals = [c for c in HC if all(PC[f] == 'ow_b_seal' for f in c)]
for c in seals:                                   # a gasket strip that does not share a vertex with its leg goes with the nearest bar
    bars = [m for m in main if any(PC[f] == 'ow_b_bar_rnd' for f in m)]; k = min(range(len(bars)), key=lambda i: bbdist(bb(c), bb(bars[i]))); bars[k].extend(c)
for c in components(fast):                        # each screw / quarter-turn goes with the element it is let into
    cb = bb(c); ctr = (cb[0] + cb[1]) / 2; k = min(range(len(main)), key=lambda i: bbdist((ctr, ctr), bb(main[i]))); main[k].extend(c)
def name(c):
    kinds = {PC[f] for f in c}; lo, hi = bb(c); cx, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
    if 'ow_b_panel' in kinds: return 'duty_window_cover_panel'
    if 'ow_b_corner' in kinds: return 'duty_window_corner_%s_%s' % ('aft' if cx < 520 else 'fore', 'sill' if cz < 110 else 'head')
    if hi[2] - lo[2] < 15: return 'duty_window_%s_%s' % ('sill' if cz < 110 else 'head', 'aft' if cx < 520 else 'fore')
    return 'duty_window_jamb_%s_%s' % ('aft' if cx < 520 else 'fore', 'lower' if cz < 85 else ('mid' if cz < 135.73 else 'upper'))
EL = sorted(((name(c), c) for c in main), key=lambda t: t[0]); NAMES = [t[0] for t in EL]
assert len(EL) == 15 and len(set(NAMES)) == 15, NAMES
assert sorted(f for _, c in EL for f in c) == sorted(NEWF.tolist())
HB = [b for b in CB['hull'] if b['name'] == 'crew_wall_starboard' and b['min'][0] <= 434.0 and b['max'][0] >= 606.0]; assert len(HB) == 1; HB = HB[0]   # the name repeats per x span; this is the x 300..740 one
inside = lambda p, b: np.all(p >= np.array(b['min']) - E, axis=-1) & np.all(p <= np.array(b['max']) + E, axis=-1)
def clipz(poly, z0, z1):
    for zc, s in ((z0, 1.0), (z1, -1.0)):
        out = []
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]; da, db = s * (a[2] - zc), s * (b[2] - zc)
            if da >= 0: out.append(a)
            if (da >= 0) != (db >= 0): out.append(a + (b - a) * (da / (da - db)))
        poly = out
        if len(poly) < 3: return []
    return poly
fl, ce = lambda v: float(math.floor(v * 10 + 1e-9) / 10), lambda v: float(math.ceil(v * 10 - 1e-9) / 10)
FIX, NOBOX, ELEMS = [], {}, {}
for nm, c in EL:
    Q = np.concatenate([V(f) for f in c]); lo, hi = Q.min(0), Q.max(0)
    ELEMS[nm] = {'faces': len(c), 'pieces': {p: sum(1 for f in c if PC[f] == p) for p in sorted({PC[f] for f in c})}, 'min': lo.round(2).tolist(), 'max': hi.round(2).tolist()}
    if inside(Q, HB).all(): NOBOX[nm] = 'all points inside hull box crew_wall_starboard (y >= -93.39): the wall box already stands there'; continue
    k = max(1, int(math.ceil((hi[2] - lo[2]) / SLAB - 1e-9))) if hi[2] - lo[2] > 12.0 else 1
    zs = np.linspace(lo[2], hi[2], k + 1)
    for i in range(k):
        pts = [q for f in c for q in (clipz(list(V(f)), zs[i], zs[i + 1]) if k > 1 else list(V(f)))]
        A = np.array(pts); b = {'name': nm + ('_s%d' % (i + 1) if k > 1 else ''), 'min': [fl(v) for v in A.min(0)], 'max': [ce(v) for v in A.max(0)]}; FIX.append(b)
    ELEMS[nm]['boxes'] = k
ALLB = FIX + [HB]; miss = {}
for nm, c in EL:
    for f in c:
        Vv = V(f); ok = np.zeros(len(Vv), bool)
        for b in ALLB: ok |= inside(Vv, b)
        if not ok.all(): miss[nm] = miss.get(nm, 0) + 1
def dseg(b, R):
    best = 1e9
    for a, c in zip(R[:-1], R[1:]):
        for t in np.linspace(0, 1, 401):
            p = a + (c - a) * t; q = np.clip(p, b['min'][:2], b['max'][:2]); best = min(best, float(np.linalg.norm(p - q)))
    return round(best - 32.0, 1)
BASEB = CB['bulkheads'] + CB['furniture']
marg = lambda boxes: {r: min(dseg(b, R) for b in boxes) for r, R in sorted(ROUTES.items())}
RM = {'base': marg(BASEB), 'fixed': marg(FIX)}; PER = {b['name']: min(dseg(b, R) for R in ROUTES.values()) for b in FIX}
ROK = {'fixed': {r: RM['fixed'][r] >= min(RM['base'][r], 3.0) - 1e-6 for r in RM['fixed']}}
def ov(a, b): return all(min(a['max'][k], b['max'][k]) - max(a['min'][k], b['min'][k]) > 1e-6 for k in range(3))
OTHER = [(cat, b) for cat in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior') for b in CB[cat]]
OVL = {'fixed': sorted({'%s/%s' % (c, o['name']) for b in FIX for c, o in OTHER if ov(b, o)})}
names_all = {b['name'] for cat in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving') for b in CB[cat]}; assert not names_all & {b['name'] for b in FIX}
NEWC = copy.deepcopy(CB); fu = CB['furniture']; i = max(k for k, b in enumerate(fu) if b['name'].startswith('duty_'))
NEWC['furniture'] = fu[:i + 1] + FIX + fu[i + 1:]
NEWC['counts'] = {k: len(NEWC[k]) for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')}; NEWC['counts']['total'] = sum(NEWC['counts'].values())
NEWC['revision'] = 'TL26 duty window lining B (Claude): over candidate-duty-seat-b; %d fixed per-element boxes added for the clamp-frame elements that reach into the room past hull box crew_wall_starboard (slanted runs cut into z slabs <= %g cm); nothing removed' % (len(FIX), SLAB)
json.dump(NEWC, open(j(W, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
DIFF = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-duty-seat-b/data/collision-proposal.json', 'baseCounts': CB['counts'], 'counts': NEWC['counts'], 'removed': [], 'added': FIX, 'addedMoving': [], 'changed': [],
        'elements': ELEMS, 'noBox': NOBOX, 'coverage': {'newFaces': int(ISNEW.sum()), 'boxesUsed': 'new boxes + hull/crew_wall_starboard', 'uncovered': {'fixed': miss}}, 'overlapsWithOtherBoxes': OVL,
        'routeMarginCm': dict(RM, perNewBox=PER, exemptions={}, ok=ROK, note='plan distance from each route polyline (staging-p0 layout, plan only) to the nearest box minus the capsule radius 32; base = existing bulkhead + furniture boxes; rule new >= min(base, 3)'),
        'note': 'per-element boxes, no group box: each clamp-frame segment, corner block and the cover panel is boxed from its own faces; slanted runs (jambs on the upper wall facet, the cover panel) are cut into z slabs so the box follows the wall; '
                'elements wholly inside crew_wall_starboard get none. Screws, quarter-turns and gasket strips are inside the box of their element.'}
json.dump(DIFF, open(j(W, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('BOXES', len(FIX), NEWC['counts'])
for nm in NAMES: print(' E', nm, ELEMS[nm]['faces'], ELEMS[nm].get('boxes', 'noBox'), ELEMS[nm]['min'], ELEMS[nm]['max'])
for b in FIX: print(' F', b['name'], b['min'], b['max'])
print('base', RM['base']); print('fixed', RM['fixed'], 'ok', all(ROK['fixed'].values())); print('uncovered', miss); print('overlaps', OVL)
