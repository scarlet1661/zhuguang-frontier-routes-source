# ART-SHIP-TL26 TL26-BATCH-04 group 1c (Claude): a fixed cover lip on the inboard side of the sill of the port boarding door.
# Engineering found (Evidence/TL26Batch04RampG1b: review/sill_inside.jpg, review/standing-sill.jpg, review/sill-rays.json) that with the door closed the
# 0.5 cm running gap of candidate-b4-g1b between the sill end of the upper flight and the leaning sill face of the hull opening can be looked through
# from inside the vestibule. The upper flight, the four 0.5 cm gaps, the lower flight, its 107.5 cm travel and the collision set stay as they are.
# One private part is added: SM_TL26_BoardingSillLip, a low bar on the leaning sill face of SM_TL26_Hull_Crew / reveal_boarding_door, static, authored
# in the ship frame (identity mount, rides with the hull). It is placed from two things measured here on the geometry itself:
#   the swept envelope of both flights about the hinge line (the fold only moves door points AWAY from the sill face, so the closed pose is its boundary)
#   the wedge of lines that pass through the gap (steepest: from the outer edge of the hull opening over the tread corner of the door)
# Frame of the sill face: t along the face from the hinge line inboard (0 .. 14 cm), n off the face into the opening, x along the ship.
# Usage: python w1_layout.py <staging-p0 dir> <candidate-b4-g1b/data/pieces.npz> <work dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
import b2_kit as B
from b2_shape import F
from b4_common import *
P0, BASE, WORK = sys.argv[1:4]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); P_LIP = 'SM_TL26_BoardingSillLip'; HULL, REV = 'SM_TL26_Hull_Crew', 'reveal_boarding_door'; r4 = lambda a: [round(float(v), 4) for v in a]
T0, H, TOPW, T1, EMB, CLEAR_MIN = 4.6, 1.4, 0.6, 6.8, 0.3, 0.5        # outboard face at t, height off the face, width of the top, foot of the back slope, how far the root and the ends are let into the hull, least running clearance wanted
C = B.Pieces(BASE); MM = {m['id']: m for m in B.jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}['boarding_ramp']; PIV, AXS, ANG = np.array(MM['pivotUECm']), MM['axisUE'], MM['angleDeg']
# ---------------------------------------------------------------- the leaning sill face, measured on the hull
face = None
for f in np.flatnonzero((C.part == HULL) & (C.piece == REV)):
    L = rloc(C.pts[C.off[f]:C.off[f + 1]])
    if np.ptp(L[:, 0]) > 50 and L[:, 1].min() < RAMP_L / 2: face = L
a = face[np.argmin(face[:, 2])][1:]; b = face[np.argmax(face[:, 2])][1:]; FL = float(np.linalg.norm(b - a)); d = (b - a) / FL; nr = np.array([d[1], -d[0]]); FX = (float(face[:, 0].min()), float(face[:, 0].max()))
assert np.abs(a).max() < 1e-6 and abs(FL - 14.0) < 1e-6 and FX == (740.0, 840.0)                 # the face starts on the hinge line and is 14 cm deep
U3 = d[0] * CD + d[1] * CIN; N3 = nr[0] * CD + nr[1] * CIN                                        # ship-frame directions of t and n
def tn(P): L = rloc(np.asarray(P, float).reshape(-1, 3)); return np.c_[L[:, 0], (L[:, 1:] - a) @ d, (L[:, 1:] - a) @ nr]
def pt(x, t, n): return np.array([x, 0.0, 0.0]) + SILL + t * U3 + n * N3
# ---------------------------------------------------------------- envelope of the two flights (closed pose) and the direction of the fold
up, uo = C.tris(C.part == P_RAMP); lw, lo = C.tris(C.part == P_REXT); mv = np.concatenate([up, lw]); own = np.r_[uo, lo]; samp, sown = [], []
for t, o in zip(mv, own):
    if rloc(t)[:, 1].min() > 30: continue
    for i in range(3):
        A, Bq = t[i], t[(i + 1) % 3]; k = max(2, int(np.linalg.norm(Bq - A) / 0.05)); samp.append(A + (Bq - A) * np.linspace(0, 1, k)[:, None]); sown += [o] * k
S = tn(np.concatenate(samp)); sown = np.array(sown); rr = np.hypot(S[:, 1], S[:, 2]); psi = np.degrees(np.arctan2(S[:, 2], S[:, 1])); assert S[:, 2].min() > 0.49                # every point of both flights is on the door side of the sill face
R1 = B.rot_about(PIV, AXS, math.copysign(1.0, ANG)); q0 = pt(790.0, 5.0, 2.0)[None]; q1 = B.xform(q0, R1); dpsi = float(np.degrees(np.arctan2(tn(q1)[0, 2], tn(q1)[0, 1]) - np.arctan2(2.0, 5.0)))
assert abs(dpsi - 1.0) < 2e-3 and psi.max() + abs(ANG) < 360.0, (dpsi, psi.max())                 # opening turns every door point by +1 deg per degree away from the face, and never round to it again (the pivot of the mechanism data is the hinge line rounded to 1e-3 cm)
ENV = []
for r0 in np.arange(0.5, 14.01, 0.5):
    k = np.flatnonzero(np.abs(rr - r0) < 0.06)
    if len(k): j = k[np.argmin(psi[k])]; ENV.append({'radiusCm': float(r0), 'angleOffTheFaceDeg': round(float(psi[j]), 2), 'arcCm': round(float(math.radians(psi[j]) * r0), 3), 'by': C.part[sown[j]].replace('SM_TL26_', '') + '/' + C.piece[sown[j]], 'x': round(float(S[j, 0]), 2), 't': round(float(S[j, 1]), 3), 'n': round(float(S[j, 2]), 3)})
LOW = []
for t0 in np.arange(2.5, 12.01, 0.5):
    k = np.flatnonzero(np.abs(S[:, 1] - t0) < 0.26); j = k[np.argmin(S[k, 2])]; LOW.append({'t': float(t0), 'lowestNCm': round(float(S[j, 2]), 3), 'by': C.part[sown[j]].replace('SM_TL26_', '') + '/' + C.piece[sown[j]], 'x': round(float(S[j, 0]), 2)})
# ---------------------------------------------------------------- the gap as a sight slot: its walls are the sill face (n = 0) and the end face of the door (n = gap)
se = tn(np.concatenate([C.pts[C.off[f]:C.off[f + 1]] for f in np.flatnonzero((C.part == P_RAMP) & (C.piece == 'sill_edge'))])); GAP = float(se[:, 2].min()); TC = float(se[:, 1].max()); TO = float(se[:, 1].min()); assert abs(GAP - 0.5) < 1e-3 and abs(se[:, 2].max() - GAP) < 1e-6
KMAX = GAP / TC                                                                                    # steepest line through the slot: from the outer edge of the hull opening (t 0, n 0) over the tread corner of the door (t TC, n GAP)
# ---------------------------------------------------------------- the lip: outboard face, top, back slope; root and ends let EMB cm into the hull (no bottom, no end caps - both lie inside the hull)
back = np.array([T1 - (T0 + TOPW), -H]); PROF = [(T0, -EMB), (T0, H), (T0 + TOPW, H), tuple(np.array([T1, 0.0]) + back * (EMB / H))]; X0, X1 = FX[0] - EMB, FX[1] + EMB
quad = lambda p, q: [pt(X0, *p), pt(X1, *p), pt(X1, *q), pt(X0, *q)]
# one colour, the gasket swatch of the sill face it stands on: through the two side joints of the door a little of the top can be glimpsed from outside
# (a first version with an alloy top showed there as a light speck), and inside a light bar would sit exactly where the bright line was
ZL = 'gasket'
F(P_LIP, 'sill_lip_face', ZL, quad(PROF[0], PROF[1]), -U3)                                        # faces the gap
F(P_LIP, 'sill_lip_top', ZL, quad(PROF[1], PROF[2]), N3)
F(P_LIP, 'sill_lip_back', ZL, quad(PROF[2], PROF[3]), U3 * H + N3 * (T1 - T0 - TOPW))
new = G.FACES; assert len(new) == 3
# ---------------------------------------------------------------- numbers that decided the position: clearance to the closed outline of the flights, margin over the steepest line
LT = np.concatenate([np.array([f_['pts'][0], f_['pts'][i], f_['pts'][i + 1]])[None] for f_ in new for i in (1, 2)]); near = mv[rloc(mv.reshape(-1, 3))[:, 1].reshape(-1, 3).min(1) < 30]; clear = float(B.tri_dist(LT, near)); margin = H - KMAX * T0
assert clear >= CLEAR_MIN and margin >= CLEAR_MIN, (clear, margin)
n0 = C.n; D = np.load(BASE)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0, [len(f_['pts']) for f_ in new]], pts=np.r_[D['pts'], np.concatenate([f_['pts'] for f_ in new])], part=np.r_[C.part, [f_['part'] for f_ in new]], piece=np.r_[C.piece, [f_['piece'] for f_ in new]],
                    zone=np.r_[C.zone, [f_['zone'] for f_ in new]], isNew=np.r_[np.zeros(len(n0), bool), np.ones(len(new), bool)])
tri = lambda nn: int(sum(v - 2 for v in nn)); I4 = [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]]
INFO = {'schema': 'tl26-batch04-addition/1', 'part': P_LIP, 'base': 'candidate-b4-g1b-ramp-reveal-clearance (upper flight) + candidate-b4-g1-boarding-ramp (lower flight) + candidate-b4-g1a-ramp-touchdown (travel 107.5 cm)',
        'why': 'Evidence/TL26Batch04RampG1b: door closed, the 0.5 cm gap between the sill end of the upper flight and the leaning sill face of the hull opening can be looked through from inside (sill_inside 720p / 1080p, standing-sill 1080p; 14 of 15 review rays leave the ship)',
        'frame': {'what': 'frame of the leaning sill face of %s / %s: t along the face from the hinge line inboard, n off the face into the opening, x along the ship; ueCm = ship frame' % (HULL, REV), 'originUECm': r4(SILL + np.array([790.0, 0, 0])), 'tAxisUE': r4(U3), 'nAxisUE': r4(N3),
                  'faceDepthCm': round(FL, 4), 'faceX': list(FX), 'faceRisesInboardDeg': round(math.degrees(math.atan2(U3[2], U3[1])), 2)},
        'slot': {'gapCm': round(GAP, 4), 'fromT': round(TO, 4), 'toT': round(TC, 4), 'lengthCm': round(TC - TO, 4), 'steepestLineNPerT': round(KMAX, 5), 'steepestLineDeg': round(math.degrees(math.atan(KMAX)), 2),
                 'note': 'a line of sight through the gap stays between the sill face (n 0) and the end face of the door (n gap) from the outer edge to t %.3f; the steepest one runs from the outer edge of the hull opening over the tread corner of the door' % TC},
        'envelope': {'rule': 'opening turns every point of both flights about the hinge line away from the sill face (+1 deg off the face per degree of fold, at most 134.03 deg), so the closed pose bounds the swept volume on this side', 'polar': ENV, 'lowestOverTheFace': LOW},
        'lip': {'profileTN': [r4(p) for p in PROF], 'outboardFaceAtT': T0, 'heightOffTheFaceCm': H, 'topWidthCm': TOPW, 'footOfTheBackSlopeAtT': T1, 'letIntoTheHullCm': EMB, 'x': [X0, X1], 'heightAboveTheSteepestLineCm': round(margin, 4), 'clearToBothFlightsClosedCm': round(clear, 4),
                'profileAtX790UECm': [r4(pt(790.0, *p)) for p in PROF], 'pieces': {'sill_lip_face': 'the face towards the gap', 'sill_lip_top': 'top', 'sill_lip_back': 'slope towards the room'}, 'swatch': ZL + ' on all three faces, the swatch of the sill face of the hull opening',
                'open': 'no bottom and no end caps: the root lies %.1f cm inside the sill face, the two ends %.1f cm inside the side faces of the opening' % (EMB, EMB), 'triangles': tri([len(f_['pts']) for f_ in new])},
        'mount': {'part': P_LIP, 'file': 'fbx/%s.fbx' % P_LIP, 'parent': 'ship root, static; rides with SM_TL26_Hull_Crew (not a member of the mechanism boarding_ramp)', 'transformRows': I4, 'convention': 'authored in the UE cm ship frame like every part of the ship; 4x4 rows as partTransforms in staging-p0/data/mechanisms.json',
                  'slot': 'MI_TL26_Surface', 'collision': 'none (no box added; the set stays at 86 boxes)'},
        'kept': {'everyPolygonOfTheShip': int(len(n0)), 'upperFlight': 'candidate-b4-g1b-ramp-reveal-clearance/fbx/SM_TL26_BoardingRamp.fbx', 'lowerFlight': 'candidate-b4-g1-boarding-ramp/fbx/SM_TL26_BoardingRampLower.fbx', 'mechanism': 'untouched', 'collision': 'untouched'},
        'add': {P_LIP: {'newFaces': len(new), 'triangles': tri([len(f_['pts']) for f_ in new])}}, 'shipTriangles': {'before': tri(n0), 'after': tri(n0) + tri([len(f_['pts']) for f_ in new])}, 'shipParts': {'before': len(set(C.part.tolist())), 'after': len(set(C.part.tolist())) + 1}}
json.dump(INFO, open(os.path.join(WORK, 'data', 'group.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('W1_LAYOUT', P_LIP, 'triangles', INFO['lip']['triangles'], 'ship', INFO['shipTriangles'], 'parts', INFO['shipParts']); print('slot', json.dumps(INFO['slot'])); print('lip', json.dumps({k: v for k, v in INFO['lip'].items() if k != 'pieces'}))
for e in ENV[4:14]: print('  env', e)
