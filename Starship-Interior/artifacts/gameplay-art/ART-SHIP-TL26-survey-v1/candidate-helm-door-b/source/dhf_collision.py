# TL26 helm door B, formal (Claude): per-element collision proposal for the new door frame.
# Base: candidate-helm-side-locker-a data/collision-proposal.json (rule: "no box closes a doorway"; bulkhead_helm = two boxes x 876..884 beside the opening, y -471..-315 and -225..-69, z 0..230).
#   Inside those two boxes already (no new box): jamb lips, wall pocket lining, receiving channel + fins, mouth wipers, floor guide posts (all within x 876..884 and outside y -315..-225),
#   and the leaf at t1 (in the pocket). Over the doorway above z 200 (head channel, track rail, head lips): left open like the old header, nothing below z 200 there.
#   New boxes (bulkheads, one per element): the proud casing (1.2 x 5.0) on each face, per face two legs + the head strip (a U-shaped group box would close the doorway).
#   Moving parts SM_TL26_DoorHelm / SM_TL26_DoorHelmGlass: no box, by the base rule (no door of the ship has a box; engineering builds the door collision); listed in noBox.
# Writes <work>/data/collision-proposal.json and collision-diff.json; prints coverage and route margins.
# Usage: python -B dhf_collision.py <work dir (data/pieces.npz, pieces_open.npz)> <base collision-proposal.json> <staging-p0 layout.json>
import sys, os, json, copy
import numpy as np
sys.dont_write_bytecode = True
W, BASEC, P0L = sys.argv[1:4]; j = os.path.join
D = np.load(j(W, 'data', 'pieces.npz')); Do = np.load(j(W, 'data', 'pieces_open.npz')); n = D['n']; off = np.r_[0, np.cumsum(n)]; P = D['pts']; PO = Do['pts']
PC = D['piece'].astype(str); PT = D['part'].astype(str); ISNEW = D['isNew'].astype(bool); CB = json.load(open(BASEC, encoding='utf-8'))
IC, DH, DG = 'SM_TL26_Interior_Crew', 'SM_TL26_DoorHelm', 'SM_TL26_DoorHelmGlass'
r1 = lambda v, fn: [round(float(fn(x * 10) / 10), 1) + 0.0 for x in v]
def aabb(name, F):
    assert F, name; V = np.concatenate([P[off[f]:off[f + 1]] for f in F]); return {'name': name, 'min': r1(V.min(0), np.floor), 'max': r1(V.max(0), np.ceil)}
cas = [f for f in np.flatnonzero(ISNEW & (PC == 'dh_b_casing'))]; ctr = lambda f: P[off[f]:off[f + 1]].mean(0)
NEW = []
def grp(f):
    """by the plan position of the casing face centre: legs at y <= -315 / y >= -225 (their inner faces lie on those planes), the head strip between"""
    c = ctr(f); s = 'vestibule' if c[0] < 880.0 else 'helm'
    e = 'pocket_leg' if c[1] <= -315.0 + 1e-6 else ('receiving_leg' if c[1] >= -225.0 - 1e-6 else 'head')
    return s, e
G = {}
for f in cas: G.setdefault(grp(f), []).append(f)
assert len(G) == 6 and sum(len(v) for v in G.values()) == len(cas), {k: len(v) for k, v in G.items()}
for (s, e) in sorted(G): NEW.append(aabb('helm_door_casing_%s_%s' % (s, e), G[(s, e)]))
BH = [b for b in CB['bulkheads'] if b['name'] == 'bulkhead_helm']; assert len(BH) == 2 and [b['max'][1] for b in BH] == [-315.0, -69.0], BH
inside = lambda p, b: np.all(p >= np.array(b['min']) - 1e-6, axis=-1) & np.all(p <= np.array(b['max']) + 1e-6, axis=-1)
def cover(Q, boxes, faces):
    miss = {}
    for f in faces:
        V = Q[off[f]:off[f + 1]]; ok = np.zeros(len(V), bool)
        for b in boxes: ok |= inside(V, b)
        if not ok.all(): miss[PC[f]] = miss.get(PC[f], 0) + 1
    return miss
FIXF = list(np.flatnonzero(ISNEW & (PT == IC))); HEADP = ('dh_head_channel', 'dh_track_rail')
below = [f for f in FIXF if not (PC[f] in HEADP or (PC[f] == 'dh_jamb_lip' and P[off[f]:off[f + 1]][:, 2].min() >= 200.0 - 1e-6))]
over = [f for f in FIXF if f not in below]
missFixed = cover(P, BH + NEW, below)
overInfo = {'faces': len(over), 'pieces': sorted(set(PC[over].tolist())), 'zMin': float(min(P[off[f]:off[f + 1]][:, 2].min() for f in over)), 'note': 'over the doorway at z >= 200: no box, like the old header'}
leafOpen = cover(PO, BH, list(np.flatnonzero(np.isin(PT, (DH, DG)))))
L0 = json.load(open(P0L, encoding='utf-8')); ROUTES = {k: np.array([list(p)[:2] for p in v['points']], float) for k, v in L0['routes'].items()}
def dseg(b, R):
    best = 1e9
    for a, c in zip(R[:-1], R[1:]):
        for t in np.linspace(0, 1, 401):
            p = a + (c - a) * t; q = np.clip(p, b['min'][:2], b['max'][:2]); best = min(best, float(np.linalg.norm(p - q)))
    return round(best - 32.0, 1)
lowz = lambda B_: [b for b in B_ if b['min'][2] < 178.0]
OLDB = BH; marg = lambda boxes: {r: min(dseg(b, R) for b in lowz(boxes)) for r, R in sorted(ROUTES.items())}
mOld, mNew = marg(OLDB), marg(OLDB + NEW); perNew = {b['name']: (min(dseg(b, R) for R in ROUTES.values()) if b['min'][2] < 178.0 else 'above the capsule (z >= 178)') for b in NEW}
def ov(a, b): return all(min(a['max'][k], b['max'][k]) - max(a['min'][k], b['min'][k]) > 1e-6 for k in range(3))
OTHER = [(cat, b) for cat in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving') for b in CB[cat]]
OVL = sorted({'%s~%s/%s' % (b['name'], c, o['name']) for b in NEW for c, o in OTHER if ov(b, o)})
NEWC = copy.deepcopy(CB); bh = CB['bulkheads']; i = max(k for k, b in enumerate(bh) if b['name'] == 'bulkhead_helm')
NEWC['bulkheads'] = bh[:i + 1] + NEW + bh[i + 1:]
NEWC['counts'] = {k: len(NEWC[k]) for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')}; NEWC['counts']['total'] = sum(NEWC['counts'].values())
NEWC['revision'] = ('TL26 helm door B (Claude): over candidate-helm-side-locker-a; %d bulkhead boxes added for the proud door casing (per face two legs + the head strip, after bulkhead_helm); '
                    'the new jamb lips, pocket, receiving channel, wipers and floor guides lie inside the two bulkhead_helm boxes; the leaf and its pane have no box (no box closes a doorway)') % len(NEW)
json.dump(NEWC, open(j(W, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
DIFF = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-helm-side-locker-a/data/collision-proposal.json', 'baseCounts': CB['counts'], 'counts': NEWC['counts'], 'removed': [], 'added': NEW, 'addedMoving': [], 'changed': [],
        'noBox': {DH: 'door leaf: base rule "no box closes a doorway" (staging-p0 doors have none); at t1 it lies in the wall pocket inside bulkhead_helm', DG: 'window pane, rides with the leaf: same as the leaf',
                  'overDoorway': overInfo},
        'coverage': {'fixedNewFacesBelowHead': len(below), 'uncoveredFixed': missFixed, 'leafAndPaneAtT1OutsideBulkheadBoxes': leafOpen},
        'overlapsWithOtherBoxes': OVL,
        'routeMarginCm': {'new': mNew, 'old': mOld, 'perNewBox': perNew, 'note': 'plan distance from each route polyline (staging-p0 layout, plan only) to the nearest box reaching below z 178, minus the capsule radius 32'},
        'note': 'per-element boxes; the casing legs stand on the deck beside the opening (z 0..205), the head strips span the opening at z 200..205 (above the 178 capsule, the clear opening z 0..200 stays free)'}
json.dump(DIFF, open(j(W, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('BOXES', len(NEW), NEWC['counts']); [print(' ', b['name'], b['min'], b['max'], perNew[b['name']]) for b in NEW]
print('old', mOld); print('new', mNew); print('uncovered', missFixed, 'leaf open outside', leafOpen); print('over', overInfo); print('overlaps', OVL)
