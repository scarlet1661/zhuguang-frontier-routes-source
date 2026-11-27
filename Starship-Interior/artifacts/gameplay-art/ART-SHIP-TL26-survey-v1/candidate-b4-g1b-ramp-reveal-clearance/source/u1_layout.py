# ART-SHIP-TL26 TL26-BATCH-04 group 1, rework of the upper flight (Claude): relief of its two ends against the hull opening.
# Engineering found (Evidence/TL26Batch04Ramp/reveal-clearance.json) that with the door closed the square ends of the staging-p0 door body (cheek,
# sill_edge, tread_face; kept as they were in candidate-b4-g1-boarding-ramp) pass 1.052 cm through the leaning faces of the hull opening
# (SM_TL26_Hull_Crew / reveal_boarding_door) at the sill and at the head. Here the four end corners of the door body move on to a plane parallel
# to each reveal face, GAP cm inside the opening - the same 0.5 cm the door already keeps from the two side faces of the opening. Nothing else moves:
# the corner vertices of the existing polygons are replaced in place, the polygon order of the part is kept.
# Local frame of the ramp (b4_common): x along the ship, s from the sill (hinge line) to the head, v = normal of the tread.
# Usage: python u1_layout.py <candidate-b4-g1-boarding-ramp/data/pieces.npz> <work dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from b4_common import *
BASE, WORK = sys.argv[1:3]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); GAP = 0.5; BODY = ('outer_skin', 'cheek', 'sill_edge', 'head_edge', 'tread_face'); HULL, REV = 'SM_TL26_Hull_Crew', 'reveal_boarding_door'
D = np.load(BASE); n = D['n']; off = np.r_[0, np.cumsum(n)]; pts = D['pts'].astype(float).copy(); part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); r3 = lambda a: [round(float(v), 4) for v in a]
# ---------------------------------------------------------------- the two leaning faces of the hull opening, measured on the hull itself
ENDS = {}
for f in np.flatnonzero((part == HULL) & (piece == REV)):
    L = rloc(pts[off[f]:off[f + 1]])
    if np.ptp(L[:, 0]) < 50: continue                                                                    # the side faces of the opening (x 740 / 840)
    a = L[np.argmin(L[:, 2])][1:]; b = L[np.argmax(L[:, 2])][1:]; ENDS['sill' if a[0] < RAMP_L / 2 else 'head'] = (a, b, (float(L[:, 0].min()), float(L[:, 0].max())))
assert set(ENDS) == {'sill', 'head'}
def frame(end):
    a, b, _ = ENDS[end]; d = (b - a) / np.linalg.norm(b - a); nrm = np.array([d[1], -d[0]]) * (1.0 if end == 'sill' else -1.0); return a, d, nrm      # nrm = unit normal of the reveal face towards the door
SKIN = {'sill': None, 'head': None}; pm = (part == P_RAMP) & np.isin(piece, BODY)
sk = np.unique(np.concatenate([rloc(pts[off[f]:off[f + 1]])[:, 1:] for f in np.flatnonzero((part == P_RAMP) & (piece == 'outer_skin'))]).round(6), axis=0); sk = sk[np.argsort(sk[:, 0])]
SKIN['sill'] = sk[1]; SKIN['head'] = sk[-2]; assert np.abs(sk[0]).max() < 1e-5 and abs(sk[-1][0] - RAMP_L) < 1e-5 and abs(sk[-1][1]) < 1e-5     # the outer skin runs from corner to corner of the opening
NEWC = {}
for end in ('sill', 'head'):
    a, d, nrm = frame(end); u = (SKIN[end] - a) / np.linalg.norm(SKIN[end] - a); t = GAP / float(nrm @ u); outer = a + t * u                           # outer corner: slid back along the plane of the last skin panel
    s_t = a[0] + (GAP - nrm[1] * (TREAD_V - a[1])) / nrm[0]; tread = np.array([s_t, TREAD_V]); assert abs(nrm @ (tread - a) - GAP) < 1e-9 and abs(nrm @ (outer - a) - GAP) < 1e-9
    NEWC[end] = {'outer': outer, 'tread': tread, 'old': {'outer': a.copy(), 'tread': np.array([a[0], TREAD_V])}, 'skinTrimCm': t, 'normal': nrm, 'leanSPerV': float(d[0] / d[1])}
# ---------------------------------------------------------------- move the four corners in every polygon of the door body that uses them
isnew = np.zeros(len(n), bool); CH = []
for f in np.flatnonzero(pm):
    P = pts[off[f]:off[f + 1]]; L = rloc(P); hit = []
    for i, (x, s, v) in enumerate(L):
        for end in ('sill', 'head'):
            for k in ('outer', 'tread'):
                o = NEWC[end]['old'][k]
                if abs(s - o[0]) < 1e-5 and abs(v - o[1]) < 1e-5: c = NEWC[end][k]; P[i] = rpt(x, c[0], c[1]); hit.append('%s %s' % (end, k))
    if hit: isnew[f] = True; CH.append((int(f), hit))
PL = np.concatenate([rloc(pts[off[f]:off[f + 1]]) for f in np.flatnonzero(pm)]); assert not ((np.abs(PL[:, 1]) < 1e-5) | (np.abs(PL[:, 1] - RAMP_L) < 1e-5)).any(), 'a square corner is left'
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=n, pts=pts, part=part, piece=piece, zone=zone, isNew=isnew)
# ---------------------------------------------------------------- report: which polygons, which triangles (fan order of the part = polygon order of the FBX), where
idx = np.flatnonzero(part == P_RAMP); t0 = np.r_[0, np.cumsum(n[idx] - 2)]; pos = {int(f): k for k, f in enumerate(idx)}; tri = lambda m: int((n[m] - 2).sum()); LIST = []
for f, hit in CH:
    k = pos[f]; L = rloc(pts[off[f]:off[f + 1]]); LIST.append({'piece': piece[f], 'polygonInPart': k, 'trianglesInPart': [int(t0[k]), int(t0[k + 1] - 1)], 'corners': sorted(set(hit)), 'side': 'x %.1f' % L[0, 0] if np.ptp(L[:, 0]) < 1e-6 else 'x %.1f..%.1f' % (L[:, 0].min(), L[:, 0].max()),
                                                           'localXSV': [r3(p) for p in L], 'ueCm': [r3(p) for p in pts[off[f]:off[f + 1]]]})
cnt = {}
for e in LIST: cnt[e['piece']] = cnt.get(e['piece'], 0) + 1
tot = {pc: int(((part == P_RAMP) & (piece == pc)).sum()) for pc in BODY}; E = {}
for end in ('sill', 'head'):
    c = NEWC[end]; a, d, nrm = frame(end); E[end] = {'revealFaceLocalSV': [r3(ENDS[end][0]), r3(ENDS[end][1])], 'revealLeansSPerV': round(c['leanSPerV'], 4), 'outerCorner': {'from': r3(c['old']['outer']), 'to': r3(c['outer']), 'slidAlongTheSkinPanelCm': round(c['skinTrimCm'], 4)},
              'treadCorner': {'from': r3(c['old']['tread']), 'to': r3(c['tread']), 'treadShortenedCm': round(abs(c['tread'][0] - c['old']['tread'][0]), 4)}, 'endFace': 'one flat face from the outer corner to the tread corner, parallel to the reveal face of the hull, %.1f cm from it' % GAP,
              'ueCm': {'outerCornerAtX790': r3(rpt(790.0, *c['outer'])), 'treadCornerAtX790': r3(rpt(790.0, *c['tread']))}}
INFO = {'schema': 'tl26-batch04-rework/1', 'part': P_RAMP, 'base': 'candidate-b4-g1-boarding-ramp', 'frame': 'local: x along the ship, s from the sill (hinge line) to the head (%.3f cm), v = normal of the tread; ueCm = ship frame, door closed (as authored)' % RAMP_L, 'gapCm': GAP,
        'why': 'Evidence/TL26Batch04Ramp/reveal-clearance.json: door closed, the square ends of the door body passed 1.052 cm through the leaning faces of the hull opening at the sill (0..31 deg) and at the head (0 deg)',
        'rule': 'the four end corners of the door body move on to a plane parallel to each leaning face of the opening, %.1f cm inside it - the gap the door already keeps from the two side faces (door X %.1f..%.1f in an opening X %.1f..%.1f)' % (GAP, RX0, RX1, ENDS['sill'][2][0], ENDS['sill'][2][1]),
        'ends': E, 'changed': {'polygons': len(LIST), 'triangles': tri(isnew), 'byPiece': {pc: '%d of %d' % (cnt.get(pc, 0), tot[pc]) for pc in BODY}, 'list': LIST},
        'kept': {'pivot / fold angle / 38 deg slope / travel': 'mechanism data untouched', 'treadPlaneV': TREAD_V, 'treadX': [RX0, RX1], 'everyOtherPolygonOfThePart': int((part == P_RAMP).sum() - len(LIST)), 'polygonOrder': 'unchanged (corners replaced in place)',
                 'outerSkin': 'the two end panels are only shortened in their own plane; the three panels between them are untouched'},
        'reissue': {P_RAMP: {'base': 'candidate-b4-g1-boarding-ramp', 'droppedPieces': 'the %d polygons of data/changed (corners replaced in place)' % len(LIST), 'droppedFaces': len(LIST), 'newFaces': len(LIST), 'newPieces': sorted(cnt), 'trianglesBase': tri(part == P_RAMP), 'triangles': tri(part == P_RAMP)}},
        'shipTriangles': tri(np.ones(len(n), bool))}
json.dump(INFO, open(os.path.join(WORK, 'data', 'group.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('U1_LAYOUT changed polygons', len(LIST), 'triangles', tri(isnew), INFO['changed']['byPiece']); print(json.dumps(E, ensure_ascii=False)); print('part triangles', tri(part == P_RAMP), 'ship', INFO['shipTriangles'])
