# ART-SHIP-TL26 TL26-BATCH-04 group 1d (Claude): a fixed cover lip on the inboard side of the HEAD of the port boarding door (user, 2026-11-26: "the head too",
# after the observation in candidate-b4-g1c that the 0.5 cm gap of candidate-b4-g1b at the head can be looked through from the head_inside camera as well).
# The sill lip of g1c is a bar standing on the sill face, because near the hinge the fold turns the door away from that face. The head is 220 cm from the hinge:
# there the fold carries every door point outboard (down in v) and along the leaning head face, so a bar standing on the face next to the gap would be swept.
# What the door never reaches is the room side of its own inner plane. So the head lip is a door-stop rebate: a flat return hanging from the head face of
# SM_TL26_Hull_Crew / reveal_boarding_door, parallel to the tread plane, inboard of the highest point of both flights (v 9.6, the side channels), and long
# enough to stand across the steepest line the gap lets through.
# Frames: ramp frame (b4_common: s from the hinge line to the head, v = normal of the tread, into the room) and the frame of the head face
# (t along the face from its outer edge inboard, n off the face into the opening).
# Usage: python w2_layout.py <staging-p0 dir> <candidate-b4-g1c/data/pieces.npz> <work dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
import b2_kit as B
from b2_shape import F
from b4_common import *
P0, BASE, WORK = sys.argv[1:4]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); P_LIP = 'SM_TL26_BoardingHeadLip'; HULL, REV = 'SM_TL26_Hull_Crew', 'reveal_boarding_door'; r4 = lambda a: [round(float(v), 4) for v in a]
V0, BEYOND, OFFL, EMB, CLEAR_MIN = 10.2, 0.53, 0.15, 0.3, 0.5        # plane of the face towards the door (parallel to the tread), reach beyond the steepest line, how far the room side stays inside the wall liner (in v), root and ends let so far into the hull, least running clearance wanted
C = B.Pieces(BASE); MM = {m['id']: m for m in B.jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}['boarding_ramp']; PIV, AXS, ANG = np.array(MM['pivotUECm']), MM['axisUE'], MM['angleDeg']
# ---------------------------------------------------------------- the leaning head face, measured on the hull
face = None
for f in np.flatnonzero((C.part == HULL) & (C.piece == REV)):
    L = rloc(C.pts[C.off[f]:C.off[f + 1]])
    if np.ptp(L[:, 0]) > 50 and L[:, 1].min() > RAMP_L / 2: face = L
a = face[np.argmin(face[:, 2])][1:]; b = face[np.argmax(face[:, 2])][1:]; FL = float(np.linalg.norm(b - a)); d = (b - a) / FL; nr = np.array([-d[1], d[0]]); FX = (float(face[:, 0].min()), float(face[:, 0].max()))
assert abs(a[0] - RAMP_L) < 1e-5 and abs(a[1]) < 1e-6 and abs(FL - 14.0) < 1e-6 and FX == (740.0, 840.0) and nr[0] < 0      # the face starts on the outer edge of the opening, is 14 cm deep, and n points down the door
U3 = d[0] * CD + d[1] * CIN; N3 = nr[0] * CD + nr[1] * CIN; ORG = SILL + a[0] * CD + a[1] * CIN
def tn(P): L = rloc(np.asarray(P, float).reshape(-1, 3)); return np.c_[L[:, 0], (L[:, 1:] - a) @ d, (L[:, 1:] - a) @ nr]
sface = lambda v: a[0] + (b[0] - a[0]) * v / b[1]                                                  # s of the head face at the height v
# ---------------------------------------------------------------- both flights near the head, door closed
up, uo = C.tris(C.part == P_RAMP); lw, lo = C.tris(C.part == P_REXT); mv = np.concatenate([up, lw]); own = np.r_[uo, lo]; samp, sown = [], []
for t, o in zip(mv, own):
    if rloc(t)[:, 1].max() < RAMP_L - 30: continue
    for i in range(3):
        A, Bq = t[i], t[(i + 1) % 3]; k = max(2, int(np.linalg.norm(Bq - A) / 0.05)); samp.append(A + (Bq - A) * np.linspace(0, 1, k)[:, None]); sown += [o] * k
SP = np.concatenate(samp); sown = np.array(sown); S = tn(SP); LV = rloc(SP); nm = lambda o: C.part[o].replace('SM_TL26_', '') + '/' + C.piece[o]; assert S[:, 2].min() > 0.49
hi = np.flatnonzero(LV[:, 1] > RAMP_L - 30); jv = hi[np.argmax(LV[hi, 2])]; VMAX = float(LV[jv, 2])                         # the highest point of the flights towards the room, within 30 cm of the head
LOW = []
for t0 in np.arange(2.5, 13.51, 0.5):
    k = np.flatnonzero(np.abs(S[:, 1] - t0) < 0.26)
    if len(k): j = k[np.argmin(S[k, 2])]; LOW.append({'t': float(t0), 'lowestNCm': round(float(S[j, 2]), 3), 'by': nm(sown[j]), 'x': round(float(S[j, 0]), 2), 'v': round(float(LV[j, 2]), 3)})
# how the fold moves a point at the head: per degree, in the ramp frame and in the frame of the face
R1 = B.rot_about(PIV, AXS, math.copysign(1.0, ANG)); q0 = rpt(790.0, 214.0, VMAX)[None]; q1 = B.xform(q0, R1); dv = float(rloc(q1)[0, 2] - VMAX); dtn = tn(q1)[0, 1:] - tn(q0)[0, 1:]
assert dv < -3.0 and dtn[1] > 1.0 and dtn[0] < -1.0                                                # one degree of fold: more than 3 cm outboard, away from the face, and outboard along it
# ---------------------------------------------------------------- the gap as a sight slot
he = np.concatenate([C.pts[C.off[f]:C.off[f + 1]] for f in np.flatnonzero((C.part == P_RAMP) & (C.piece == 'head_edge'))]); hs = tn(he); GAP = float(hs[:, 2].min()); TC = float(hs[:, 1].max()); TO = float(hs[:, 1].min()); assert abs(GAP - 0.5) < 1e-3 and abs(hs[:, 2].max() - GAP) < 1e-6
KMAX = GAP / TC; hl = rloc(he); corner = hl[np.argmax(hl[:, 2])][1:]; assert abs(corner[1] - TREAD_V) < 1e-6      # the tread corner of the door at the head; the steepest line through the gap runs from the outer edge of the opening over it
ssteep = lambda v: a[0] + (corner[0] - a[0]) * v / corner[1]
# ---------------------------------------------------------------- the wall liner beside the head of the door: the room side of the lip stays inside it, so that nothing stands proud of the wall and the two ends are hidden in it
def liner_line(x0):
    T, O = C.tris((C.part == 'SM_TL26_Interior_Crew') & (C.piece == 'liner')); m = (T[:, :, 0].min(1) <= x0) & (T[:, :, 0].max(1) >= x0); best = None
    for t in T[m]:
        p = [t[i] + (t[j] - t[i]) * (x0 - t[i][0]) / (t[j][0] - t[i][0]) for i, j in ((0, 1), (1, 2), (2, 0)) if (t[i][0] - x0) * (t[j][0] - x0) < 0]
        if len(p) != 2: continue
        L = rloc(np.array(p))[:, 1:]; L = L[np.argsort(L[:, 0])]
        if L[0, 0] < b[0] - 8.0 and abs(L[1, 0] - b[0]) < 0.5 and abs(L[1, 1] - b[1]) < 0.5: best = L                # the facet that runs down the door from the inner edge of the head face
    k = (best[1, 1] - best[0, 1]) / (best[1, 0] - best[0, 0]); return k, best[1, 1] - k * best[1, 0]
(KL, CL), (KL2, CL2) = liner_line(739.0), liner_line(841.0); assert abs(KL - KL2) < 1e-3 and abs(CL - CL2) < 2e-2; vliner = lambda s: min(KL * s + CL, KL2 * s + CL2)
# ---------------------------------------------------------------- the return: face towards the door, free edge, face towards the room; root and ends let into the hull (no root face, no end caps)
S_TIP = round(float(ssteep(V0)) - BEYOND, 2); VB = float(vliner(S_TIP)) - OFFL; rs = EMB / abs(nr[0]); root = lambda v: sface(v) + rs
sr = (a[0] + rs - (b[0] - a[0]) / b[1] * (KL * S_TIP - VB)) / (1.0 - (b[0] - a[0]) / b[1] * KL); vr = VB + KL * (sr - S_TIP); assert abs(root(vr) - sr) < 1e-9                    # where the room side, running parallel to the liner, reaches the plane EMB behind the head face
PROF = [(root(V0), V0), (S_TIP, V0), (S_TIP, VB), (sr, vr)]; X0, X1 = FX[0] - EMB, FX[1] + EMB; ZL = 'gasket'
quad = lambda p, q: [rpt(X0, *p), rpt(X1, *p), rpt(X1, *q), rpt(X0, *q)]
F(P_LIP, 'head_lip_face', ZL, quad(PROF[0], PROF[1]), -CIN)                                        # faces the door and the gap
F(P_LIP, 'head_lip_edge', ZL, quad(PROF[1], PROF[2]), -CD)                                         # the free edge, looking down the door
F(P_LIP, 'head_lip_back', ZL, quad(PROF[2], PROF[3]), CIN - KL * CD)                               # faces the room, parallel to the wall liner beside the door
new = G.FACES; assert len(new) == 3
LT = np.concatenate([np.array([f_['pts'][0], f_['pts'][i], f_['pts'][i + 1]])[None] for f_ in new for i in (1, 2)]); near = mv[rloc(mv.reshape(-1, 3))[:, 1].reshape(-1, 3).max(1) > RAMP_L - 30]; clear = float(B.tri_dist(LT, near)); beyond = ssteep(V0) - S_TIP
assert clear >= CLEAR_MIN and beyond >= CLEAR_MIN and V0 - VMAX >= CLEAR_MIN and VB - V0 > 0.2, (clear, beyond, VMAX, VB)
n0 = C.n; D = np.load(BASE)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0, [len(f_['pts']) for f_ in new]], pts=np.r_[D['pts'], np.concatenate([f_['pts'] for f_ in new])], part=np.r_[C.part, [f_['part'] for f_ in new]], piece=np.r_[C.piece, [f_['piece'] for f_ in new]],
                    zone=np.r_[C.zone, [f_['zone'] for f_ in new]], isNew=np.r_[np.zeros(len(n0), bool), np.ones(len(new), bool)])
tri = lambda nn: int(sum(v - 2 for v in nn)); I4 = [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]]; ptn = lambda p: r4(tn(rpt(790.0, *p))[0, 1:])
INFO = {'schema': 'tl26-batch04-addition/1', 'part': P_LIP, 'base': 'candidate-b4-g1c-sill-cover-lip (the ship with the sill lip) = candidate-b4-g1b upper flight + candidate-b4-g1 lower flight + candidate-b4-g1a travel 107.5 cm',
        'why': 'user, 2026-11-26, after the observation of candidate-b4-g1c: door closed, the 0.5 cm gap of candidate-b4-g1b between the head end of the upper flight and the leaning head face of the hull opening can be looked through from the head_inside camera of Evidence/TL26Batch04RampG1b',
        'frame': {'what': 'frame of the leaning head face of %s / %s: t along the face from the outer edge of the opening inboard, n off the face into the opening (down the door), x along the ship; ueCm = ship frame. The ramp frame (s from the hinge line, v = normal of the tread) is given beside it' % (HULL, REV),
                  'originUECm': r4(ORG + np.array([790.0, 0, 0])), 'tAxisUE': r4(U3), 'nAxisUE': r4(N3), 'rampOriginUECm': r4(SILL + np.array([790.0, 0, 0])), 'sAxisUE': r4(CD), 'vAxisUE': r4(CIN), 'faceDepthCm': round(FL, 4), 'faceX': list(FX), 'faceSV': [r4(a), r4(b)],
                  'faceFallsInboardDeg': round(math.degrees(math.atan2(-U3[2], U3[1])), 2)},
        'slot': {'gapCm': round(GAP, 4), 'fromT': round(TO, 4), 'toT': round(TC, 4), 'lengthCm': round(TC - TO, 4), 'steepestLineNPerT': round(KMAX, 5), 'steepestLineDeg': round(math.degrees(math.atan(KMAX)), 2), 'treadCornerSV': r4(corner),
                 'note': 'a line of sight through the gap stays between the head face (n 0) and the end face of the door (n gap); the steepest one runs from the outer edge of the hull opening over the tread corner of the door'},
        'envelope': {'rule': 'at the head one degree of fold carries a door point %.2f cm outboard (v), %.2f cm away from the head face and %.2f cm outboard along it: the flights leave the room side of their own inner plane at once and never come back to it' % (-dv, dtn[1], -dtn[0]),
                     'highestPointOfTheFlightsNearTheHeadV': round(VMAX, 4), 'by': nm(sown[jv]), 'atSV': r4(LV[jv, 1:]), 'x': round(float(LV[jv, 0]), 2), 'lowestOverTheFace': LOW,
                     'whyNotABarOnTheFace': 'beside the gap the closed flights stand %.2f cm off the head face (%s); a bar high enough to stop the steepest line would have less than the running clearance there and lies in the path of everything inboard of it' % (min(e['lowestNCm'] for e in LOW if e['t'] >= 3.0), [e['by'] for e in LOW if e['t'] >= 3.0][int(np.argmin([e['lowestNCm'] for e in LOW if e['t'] >= 3.0]))])},
        'lip': {'profileSV': [r4(p) for p in PROF], 'profileTN': [ptn(p) for p in PROF], 'faceTowardsTheDoorAtV': V0, 'freeEdgeAtS': S_TIP, 'freeEdgeThicknessCm': round(VB - V0, 4), 'hangsBelowTheFaceCm': round(sface(V0) - S_TIP, 4), 'letIntoTheHullCm': EMB, 'x': [X0, X1],
                'steepestLineMeetsItsPlaneAtS': round(ssteep(V0), 4), 'reachesBeyondTheSteepestLineCm': round(beyond, 4), 'aboveTheHighestPointOfTheFlightsCm': round(V0 - VMAX, 4), 'clearToBothFlightsClosedCm': round(clear, 4), 'faceInnerEdgeV': round(float(b[1]), 4),
                'wallLiner': {'besideTheDoorVOfS': [round(float(KL), 5), round(float(CL), 4)], 'roomSideStaysInsideItByV': OFFL, 'roomSideStaysInsideItNormalCm': round(OFFL / math.hypot(1.0, KL), 4), 'atTheFreeEdgeLinerV': round(float(vliner(S_TIP)), 4)},
                'profileAtX790UECm': [r4(rpt(790.0, *p)) for p in PROF], 'freeEdgeUEZ': round(float(rpt(790.0, S_TIP, VB)[2]), 3), 'pieces': {'head_lip_face': 'the face towards the door and the gap', 'head_lip_edge': 'the free edge', 'head_lip_back': 'the face towards the room, parallel to the wall liner'},
                'swatch': ZL + ' on all three faces, the swatch of the head face of the hull opening', 'open': 'no root face and no end caps: the root lies %.1f cm inside the head face, the two ends %.1f cm inside the side faces of the opening' % (EMB, EMB), 'triangles': tri([len(f_['pts']) for f_ in new])},
        'mount': {'part': P_LIP, 'file': 'fbx/%s.fbx' % P_LIP, 'parent': 'ship root, static; rides with SM_TL26_Hull_Crew (not a member of the mechanism boarding_ramp)', 'transformRows': I4, 'convention': 'authored in the UE cm ship frame like every part of the ship; 4x4 rows as partTransforms in staging-p0/data/mechanisms.json',
                  'slot': 'MI_TL26_Surface', 'collision': 'none (no box added; the set stays at 86 boxes)'},
        'kept': {'everyPolygonOfTheShip': int(len(n0)), 'upperFlight': 'candidate-b4-g1b-ramp-reveal-clearance/fbx/SM_TL26_BoardingRamp.fbx', 'lowerFlight': 'candidate-b4-g1-boarding-ramp/fbx/SM_TL26_BoardingRampLower.fbx', 'sillLip': 'candidate-b4-g1c-sill-cover-lip/fbx/SM_TL26_BoardingSillLip.fbx', 'mechanism': 'untouched', 'collision': 'untouched'},
        'add': {P_LIP: {'newFaces': len(new), 'triangles': tri([len(f_['pts']) for f_ in new])}}, 'shipTriangles': {'before': tri(n0), 'after': tri(n0) + tri([len(f_['pts']) for f_ in new])}, 'shipParts': {'before': len(set(C.part.tolist())), 'after': len(set(C.part.tolist())) + 1}}
json.dump(INFO, open(os.path.join(WORK, 'data', 'group.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('W2_LAYOUT', P_LIP, 'triangles', INFO['lip']['triangles'], 'ship', INFO['shipTriangles'], 'parts', INFO['shipParts']); print('frame', json.dumps(INFO['frame'])); print('slot', json.dumps(INFO['slot'])); print('env', INFO['envelope']['rule'], INFO['envelope']['highestPointOfTheFlightsNearTheHeadV'], INFO['envelope']['by'], INFO['envelope']['atSV'])
print('lip', json.dumps({k: v for k, v in INFO['lip'].items() if k != 'pieces'}))
for e in LOW: print('  low', e)
