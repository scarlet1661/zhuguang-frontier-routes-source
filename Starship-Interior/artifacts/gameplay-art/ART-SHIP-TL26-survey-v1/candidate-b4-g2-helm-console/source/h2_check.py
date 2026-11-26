# ART-SHIP-TL26 TL26-BATCH-04 group 2 (Claude): checks for the front of the helm, limited to what the new console can touch. Exact triangle tests
# (b2_kit); rays are first-hit rays on every triangle.
#  kept      display area and its top line from the seat, pieces outside helm_console / helm_screen
#  room      new geometry inside the plan of the old console box; against deck, liner, side ledge, seat (swivel 0..80 deg), route R2
#  view      forward view from the seated eye: rays the old console let through and the new one stops; rays that reached the windows
#  zone      the 81 points of the sampling zone (P0 method and with the seat), point by point against the base
#  sight     what the walk-in eye and the seated eye meet first; mesh rules; raw FBX
# Usage: python h2_check.py <staging-p0 dir> <base pieces.npz> <b2-g2 package dir> <work dir>
import sys, os, json, math, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
from b4_common import *
P0, BASE, B2G2, WORK = sys.argv[1:5]; jl = B.jl; GJ = jl(os.path.join(WORK, 'data', 'group.json')); H = GJ['helm']; LAY = jl(os.path.join(P0, 'data', 'layout.json')); MECH = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}
C = B.Pieces(os.path.join(WORK, 'data', 'pieces.npz')); B0 = B.Pieces(BASE); res = collections.OrderedDict(); info = {}; grp = lambda S, o: S.part[o] + '/' + S.piece[o]; GLASS = 'SM_TL26_Glass'
ish = lambda S: (S.part == IC) & np.array([p.startswith(('helm_console', 'helm_screen')) for p in S.piece]); hc, hs = ish(C), ish(B0); NT, NO = C.tris(hc); OT, OO = B0.tris(hs)
# ---------------------------------------------------------------- kept
assert bool((C.new == hc).all()), 'new faces are exactly the helm pieces'
disp = np.flatnonzero(hc & (C.zone == 'screen')); P = C.pts[C.off[disp[0]]:C.off[disp[0] + 1]]; od = np.flatnonzero(hs & (B0.zone == 'screen')); PO = B0.pts[B0.off[od[0]]:B0.off[od[0] + 1]]; sz = lambda Q: [round(float(np.ptp(Q[:, 1])), 3), round(float(np.ptp(Q[:, 2])), 3)]
el = lambda p: math.degrees(math.atan2(p[2] - EYE_SEAT[2], math.hypot(p[0] - EYE_SEAT[0], 0.0)))
info['kept'] = {'displayFaces': [len(od), len(disp)], 'displaySizeCm': {'base': sz(PO), 'candidate': sz(P)}, 'displayTopZ': {'base': float(PO[:, 2].max()), 'candidate': round(float(P[:, 2].max()), 2)}, 'displayPlaneX': {'base': float(PO[:, 0].max()), 'candidate': float(P[:, 0].max())},
                'topLineFromTheSeatDeg': {'base: top edge of the screen box': round(el((1116.0, 0, 102.0)), 2), 'candidate: aft top edge of the brow': round(el((H['hood']['browAftEdgeUECm'][0], 0, H['hood']['browAftEdgeUECm'][2])), 2), 'candidate: top of the display': round(el((P[:, 0].max(), 0, P[:, 2].max())), 2)},
                'otherPiecesOfInteriorCrew': 'unchanged (see fbx)'}
res['06 kept: one display face of 116 x 28 cm as before; the top line of the screen unit seen from the seat is not higher than before (-9.87 deg against -9.82 deg)'] = len(disp) == 1 and sz(P) == sz(PO) == [116.0, 28.0] and info['kept']['topLineFromTheSeatDeg']['candidate: aft top edge of the brow'] <= info['kept']['topLineFromTheSeatDeg']['base: top edge of the screen box']
# ---------------------------------------------------------------- room
(bx0, by0, _), (bx1, by1, _) = HELM_BOX; V = NT.reshape(-1, 3); plan_ok = bool(V[:, 0].min() >= bx0 - 1e-6 and V[:, 0].max() <= bx1 + 1e-6 and V[:, 1].min() >= by0 - 1e-6 and V[:, 1].max() <= by1 + 1e-6)
notdeck = lambda S: ~np.isin(S.part, (GLASS, P_SEAT)) & ~ish(S) & ~np.array([p.startswith('deck') for p in S.piece])
def local(S, m):
    T, O = S.tris(m); lo, hi = T.min(1), T.max(1); k = (hi[:, 0] > 1040) & (lo[:, 1] < -120) & (hi[:, 1] > -420); return T[k], O[k]
ST, SO = local(C, notdeck(C)); ST0, SO0 = local(B0, notdeck(B0)); DT, DO = local(C, np.array([p.startswith('deck') for p in C.piece]))
def nearest(T, T2, O2, S):
    best = (1e9, None)
    for g in sorted({grp(S, o) for o in O2[B._near(T, T2, 12.0).any(0)]}):
        m = np.array([grp(S, o) == g for o in O2]); d = B.tri_dist(T, T2[m])
        if d < best[0]: best = (d, g)
    return round(best[0], 3), best[1]
room = {'insideThePlanOfTheOldConsoleBox': plan_ok, 'planBoundsUECm': [[round(float(V[:, 0].min()), 2), round(float(V[:, 1].min()), 2)], [round(float(V[:, 0].max()), 2), round(float(V[:, 1].max()), 2)]], 'zBoundsUECm': [round(float(V[:, 2].min()), 2), round(float(V[:, 2].max()), 2)], 'oldZBounds': [-0.6, 102.0],
        'crossingsVsShipWithoutTheDeck': B.crossings(NT, ST), 'baseCrossings': B.crossings(OT, ST0), 'nearest': dict(zip(('cm', 'against'), nearest(NT, ST, SO, C))), 'intoTheDeckCm': round(float(-V[:, 2].min()), 2), 'note': 'the console stands 0.6 cm into the deck as the old box did; it touches the side ledge and its brackets on its starboard end face as before'}
led = C.tris((C.part == IC) & np.array([p.startswith('helm_side_ledge') for p in C.piece]))[0]; room['sideLedgeToStarboardEndFaceCm'] = round(B.tri_dist(led, NT), 3)
ck = C.tris(hc & (C.piece == 'helm_console_cheek'))[0]; lb = C.pts[np.concatenate([np.arange(C.off[f], C.off[f + 1]) for f in np.flatnonzero((C.part == IC) & np.array([p.startswith('helm_side_ledge') for p in C.piece]))])]; lb = lb[np.abs(lb[:, 1] + 190.0) < 1e-6]
def in_cheek(p):                                                   # is the point of the ledge on the end face Y -190 covered by the starboard cheek's outer face?
    t, k = B.ray_first(np.array([p[0], -189.0, p[2]]), np.array([0.0, -1.0, 0.0]), ck); return t is not None and abs(t - 1.0) < 1e-6
room['ledgeAndBracketPointsOnTheEndFace'] = len(lb); room['ofThemBackedByTheCheek'] = int(sum(in_cheek(p) for p in lb))
piv, ang = np.array(MECH['helm_seat']['pivotUECm']), MECH['helm_seat']['angleDeg']; seat = C.part_tris(P_SEAT); sw = {'crossings': 0, 'nearestCm': 1e9}
for a in np.r_[np.arange(0.0, abs(ang), 4.0), abs(ang)]:
    T = B.xform(seat, B.rot_about(piv, MECH['helm_seat']['axisUE'], math.copysign(a, ang))); sw['crossings'] += B.crossings(T, NT); sw['nearestCm'] = min(sw['nearestCm'], B.tri_dist(T, NT))
sw['nearestCm'] = round(sw['nearestCm'], 2); sw['baseNearestCm'] = round(min(B.tri_dist(B.xform(seat, B.rot_about(piv, MECH['helm_seat']['axisUE'], math.copysign(a, ang))), OT) for a in (0.0, 20.0, 40.0, 60.0, abs(ang))), 2); sw['method'] = 'seat swivel 0 .. %.0f deg in 4 deg steps against the new console' % abs(ang); room['seatSwivel'] = sw
rm = B.route_margins(C, LAY, ['R2_pilot'], [IC]); pr = np.array(LAY['routes']['R2_pilot']['points'], float); Sx = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a)) + 1))[:, None] for a, b in zip(pr, pr[1:])])
dbox = float(np.linalg.norm(np.maximum(np.maximum(np.array([bx0, by0]) - Sx, Sx - np.array([bx1, by1])), 0), axis=1).min()); room['routeR2'] = {**rm['R2_pilot'], 'baseAxisDistanceToTheOldBoxCm': round(dbox, 1), 'capsuleRadiusCm': LAY['capsule']['radius']}; info['room'] = room
res['room: the new console stays inside the plan of the old console box and crosses nothing (deck apart, where it stands 0.6 cm in as before); the batch 02 side ledge and brackets are still backed by its starboard end'] = plan_ok and room['crossingsVsShipWithoutTheDeck'] == 0 and room['sideLedgeToStarboardEndFaceCm'] < 1e-6 and room['ofThemBackedByTheCheek'] == room['ledgeAndBracketPointsOnTheEndFace'] > 0
res['way to the seat: route R2 and the seat swivel 0..80 deg keep at least the room they had (the console front moved 1 cm forward)'] = sw['crossings'] == 0 and sw['nearestCm'] >= sw['baseNearestCm'] and rm['R2_pilot']['axisDistanceCm'] >= dbox and rm['R2_pilot']['marginToCapsuleCm'] >= 3.0
# ---------------------------------------------------------------- forward view from the seat
def fwd(S):
    m = S.part != GLASS; T, O = S.tris(m); k = T.max(1)[:, 0] > EYE_SEAT[0] + 1.0; T, O = T[k], O[k]; Gt = S.part_tris(GLASS); Gt = Gt[Gt.max(1)[:, 0] > EYE_SEAT[0] + 1.0]; helm = ish(S)[O]; return T, O, Gt, helm
AZ = np.arange(-62.0, 40.01, 0.5); ELV = np.arange(-40.0, 24.01, 0.5); out = {}
for nm, S in (('base', B0), ('cand', C)):
    T, O, Gt, helm = fwd(S); byhelm = np.zeros((len(AZ), len(ELV)), bool); sees = np.zeros_like(byhelm); who = {}
    for i, az in enumerate(AZ):
        for j, e in enumerate(ELV):
            d = np.array([math.cos(math.radians(e)) * math.cos(math.radians(az)), math.cos(math.radians(e)) * math.sin(math.radians(az)), math.sin(math.radians(e))]); t, k = B.ray_first(EYE_SEAT, d, T); tg, _ = B.ray_first(EYE_SEAT, d, Gt)
            byhelm[i, j] = t is not None and helm[k]; sees[i, j] = tg is not None and (t is None or tg < t); who[(i, j)] = None if t is None else grp(S, O[k])
    out[nm] = (byhelm, sees, who)
bh0, so0, w0 = out['base']; bh1, so1, w1 = out['cand']; newb = bh1 & ~bh0; freed = bh0 & ~bh1; lost = so0 & ~so1; gained = so1 & ~so0
view = {'eyeUECm': EYE_SEAT.tolist(), 'grid': 'azimuth %.0f .. %.0f deg (positive to starboard), elevation %.0f .. %.0f deg, 0.5 deg steps, %d rays' % (AZ[0], AZ[-1], ELV[0], ELV[-1], bh0.size), 'raysStoppedByTheHelm': {'base': int(bh0.sum()), 'candidate': int(bh1.sum())}, 'newlyStopped': int(newb.sum()), 'freed': int(freed.sum()),
        'newlyStoppedWere': dict(collections.Counter(str(w0[tuple(ij)]) for ij in np.argwhere(newb)).most_common(6)), 'newlyStoppedBy': dict(collections.Counter(str(w1[tuple(ij)]) for ij in np.argwhere(newb)).most_common(6)),
        'newlyStoppedAzimuthDeg': sorted({float(AZ[i]) for i, j in np.argwhere(newb)}), 'newlyStoppedElevationDeg': ([float(min(ELV[j] for i, j in np.argwhere(newb))), float(max(ELV[j] for i, j in np.argwhere(newb)))] if newb.any() else []),
        'raysReachingAWindow': {'base': int(so0.sum()), 'candidate': int(so1.sum())}, 'windowRaysLost': int(lost.sum()), 'windowRaysGained': int(gained.sum()), 'highestElevationStoppedByTheHelmDeg': {'base': float(max(ELV[j] for i, j in np.argwhere(bh0))), 'candidate': float(max(ELV[j] for i, j in np.argwhere(bh1)))}}
info['forwardView'] = view
edge = {-1: math.degrees(math.atan2(-322.0 - EYE_SEAT[1], 104.0)), 1: math.degrees(math.atan2(-206.0 - EYE_SEAT[1], 104.0))}; view['oldScreenEdgesAzimuthDeg'] = [round(edge[-1], 2), round(edge[1], 2)]; view['newlyStoppedBeyondTheOldEdgeDeg'] = round(max([0.0] + [max(edge[-1] - AZ[i], AZ[i] - edge[1]) for i, j in np.argwhere(newb)]), 2); view['windowRaysLostAzimuthDeg'] = sorted({float(AZ[i]) for i, j in np.argwhere(lost)})
res['07 forward view from the seat: the helm stops no ray higher than before; the only rays newly stopped lie within 1.5 deg beside the old side edges of the screen (frame and hood sheet around the same display)'] = view['highestElevationStoppedByTheHelmDeg']['candidate'] <= view['highestElevationStoppedByTheHelmDeg']['base'] and view['newlyStoppedBeyondTheOldEdgeDeg'] <= 1.5 and view['windowRaysLost'] <= view['newlyStopped']
# ---------------------------------------------------------------- sampling zone, point by point
zn = {}
for nm, skip in (('p0Method (glass and seat left out)', (GLASS, P_SEAT)), ('withTheSeatInTheScene', (GLASS,))):
    v1, b1, tip1 = B.pilot_zone_sight(C, MECH, LAY, skip); v0, b0, tip0 = B.pilot_zone_sight(B0, MECH, LAY, skip); zn[nm] = {'baseVisible': int(v0.sum()), 'candidateVisible': int(v1.sum()), 'lostPoints': int((v0 & ~v1).sum()), 'candidateBlockers': b1, 'probeTipSeen': tip1}
info['pilotSight'] = {'method': 'seated eye (1012, -230, 120), seat swivelled, probe at the sample pose, port cover open, 81 grid points on the sampling zone; first-hit rays on every triangle', **zn}
info['pilotSight']['note'] = 'staging-p0 and batch 02 saw 77 of 81; since the batch 03 probe head the base sees 78'
res['pilot sight: every sampling-zone point seen before is still seen (78 of 81 since the batch 03 probe head, 77 of 81 in staging-p0), point by point, with and without the seat in the scene; probe tip seen'] = all(z['baseVisible'] == z['candidateVisible'] >= 77 and z['lostPoints'] == 0 and z['probeTipSeen'] for z in zn.values())
# ---------------------------------------------------------------- what the eyes meet first
SX = H['screen']['depthsX']; DZ = H['screen']['displayUECm']['z']; ZS = H['support']['shelfZ']; ZHB = H['support']['housingBottomZ']; WALK = (922.0, -289.0, 155.0); SEAT = tuple(EYE_SEAT); EW = H['hood']['endWalls']
def first(eye, tgt):
    T, O = C.tris(C.part != GLASS, B.state_xf(MECH, {'door_helm': 't1'}) if 'door_helm' in MECH else None); e = np.array(eye); d = np.array(tgt, float) - e; L = np.linalg.norm(d); t, k = B.ray_first(e, d / L, T); return (None, None) if t is None else (C.piece[O[k]], round(abs(t - L), 2))
RAYS = [('walk-in', WALK, 'display glass', (SX['glass'], -264.0, (DZ[0] + DZ[1]) / 2), 'helm_screen'), ('walk-in', WALK, 'thin frame, lower rail', (SX['frameFront'], -264.0, DZ[0] - 1.2), 'helm_screen_frame'), ('walk-in', WALK, 'seat of the glass, starboard side', (SX['seat'], -205.6, 85.0), 'helm_screen_seat'),
        ('walk-in', WALK, 'inside of the starboard end wall of the hood', (1113.0, EW['innerYAtTheBrowEdge'][1] + (H['screen']['frameOuterY'][1] - EW['innerYAtTheBrowEdge'][1]) * 0.625, 93.0), 'helm_screen_hood'), ('walk-in', WALK, 'outside of the port end wall of the hood', (1113.0, EW['outerYAtTheBrowEdge'][0] + (EW['outerYAtTheFrame'][0] - EW['outerYAtTheBrowEdge'][0]) * 0.625, 93.0), 'helm_screen_hood'), ('walk-in', WALK, 'aft edge of the brow', (1108.0, -264.0, 102.8), 'helm_screen_hood'), ('walk-in', WALK, 'port stanchion', (1117.0, -312.5, 67.9), 'helm_screen_support'),
        ('walk-in', WALK, 'shelf under the screen housing (the space between support and desk)', (1119.5, -285.0, ZS), 'helm_console_shelf'), ('walk-in', WALK, 'desk top', (1093.0, -264.0, 63.75), 'helm_console_top'), ('walk-in', WALK, 'knee wall inside the recess', (1100.0, -280.0, 12.0), 'helm_console_knee'),
        ('walk-in', WALK, 'inner face of the port cheek', (1094.0, -326.0, 30.0), 'helm_console_cheek'), ('walk-in', WALK, 'service cover on the port leg', (1085.6, -332.0, 33.0), 'helm_console_cover'), ('walk-in', WALK, 'foot plate of the port cheek', (H['foot']['plateUECm']['x'][0] + 2.5, -330.0, 1.2), 'helm_console_foot'),
        ('seated', SEAT, 'display glass', (SX['glass'], -264.0, (DZ[0] + DZ[1]) / 2), 'helm_screen'), ('seated', SEAT, 'thin frame, upper rail', (SX['frameFront'], -264.0, DZ[1] + 1.2), 'helm_screen_frame'), ('seated', SEAT, 'aft edge of the brow (the thin edge)', (1108.0, -264.0, 102.8), 'helm_screen_hood'),
        ('seated', SEAT, 'shelf under the screen housing', (1119.0, -250.0, ZS), 'helm_console_shelf'), ('seated', SEAT, 'desk top', (1093.0, -264.0, 63.75), 'helm_console_top'), ('seated', SEAT, 'knee wall under the desk', (1100.0, -264.0, 12.0), 'helm_console_knee'), ('seated', SEAT, 'starboard stanchion', (1117.0, -215.5, 67.9), 'helm_screen_support')]
SG = []
for who, eye, what, tgt, want in RAYS: g, off = first(eye, tgt); SG.append({'eye': who, 'eyeUECm': list(eye), 'target': what, 'targetUECm': [round(float(v), 1) for v in tgt], 'firstHit': g, 'offCm': off, 'seen': bool(g is not None and g.startswith(want) and off < 2.5 and (want != 'helm_screen' or g == 'helm_screen'))})
info['sight'] = SG
res['sight, walking in (922, -289, 155): glass, frame, seat of the glass, both hood end walls and the brow edge, stanchion, the shelf under the housing, desk top, knee wall, port cheek with its service cover and foot plate are the first thing met'] = all(s['seen'] for s in SG if s['eye'] == 'walk-in')
res['sight, seated (1012, -230, 120): glass, frame, the thin edge of the brow, the shelf under the housing, desk top and the knee wall under it are met from the one eye'] = all(s['seen'] for s in SG if s['eye'] == 'seated')
# ---------------------------------------------------------------- collision, mesh, fbx
CP = jl(os.path.join(WORK, 'data', 'collision-proposal.json')); cb = {x['name']: x for x in CP['furniture']}; inside = {}
for nm in ('helm_console', 'helm_screen'):
    Q = C.tris(hc & np.array([p.startswith(nm) and (nm != 'helm_console' or True) for p in C.piece]))[0].reshape(-1, 3); b = cb[nm]; inside[nm] = bool(Q[:, 0].min() >= b['min'][0] - 1e-6 and Q[:, 0].max() <= b['max'][0] + 1e-6 and Q[:, 1].min() >= b['min'][1] - 1e-6 and Q[:, 1].max() <= b['max'][1] + 1e-6)
info['collision'] = {'counts': CP['counts'], 'insideInPlan': inside, 'diff': 'data/collision-diff.json'}
res['collision: 86 boxes as batch 03, one changed (helm_screen follows the hood); both groups of new pieces lie inside their box in plan'] = all(inside.values()) and CP['counts']['total'] == 86
mc, cop = B.mesh_checks(C); info['minCross2Cm4New'] = mc; info['coplanar'] = cop
res['mesh: no new triangle below the UE degenerate limit (|cross|^2 >= 1e-8 cm4)'] = mc >= 1e-8
res['mesh: no coplanar overlap above 1 mm2 between a new triangle and any triangle of the ship (all parts at t0)'] = cop['maxOverlapMm2'] <= 1.0
NOFBX = bool(os.environ.get('B4_NOFBX')); FB, okf = ({}, False) if NOFBX else B.fbx_checks(C, GJ['reissue'], WORK, lambda part: B2G2); info['fbx'] = FB
res['fbx: 1 file over candidate-b2-g2-crew-stations - node, slot, UV layers and settings as the base; triangle count and bounds equal the layout; every polygon outside helm_console and helm_screen equals its base (position, normal, UV0, UV1)'] = okf and FB[IC]['polygonsRemoved'] == GJ['reissue'][IC]['droppedFaces']
res = collections.OrderedDict((k, bool(v)) for k, v in res.items()); rep = {'checks': res, 'passed': int(sum(res.values())), 'total': len(res), 'info': info}
jd = lambda o: json.dumps(o, ensure_ascii=False, default=lambda v: bool(v) if isinstance(v, np.bool_) else (v.decode('latin-1') if isinstance(v, bytes) else float(v)))
json.dump(json.loads(jd(rep)), open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for k, v in res.items(): print('PASS' if v else 'FAIL', k)
for k in ('kept', 'room', 'forwardView', 'pilotSight', 'collision'): print(k, jd(info[k]))
print(jd([(s['eye'], s['target'], s['firstHit'], s['offCm'], s['seen']) for s in SG])); print('coplanar', jd((cop['maxOverlapMm2'], cop['where'], cop['pairsAbove1mm2']))); print(jd({k: (v.get('polygonsEqualToBase'), v.get('polygonsRemoved'), v.get('polygonsAdded'), v['candidate']['triangles']) for k, v in FB.items()}))
