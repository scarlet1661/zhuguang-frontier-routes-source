# ART-SHIP-TL26 TL26-BATCH-04 group 1 (Claude): checks for the boarding ramp, limited to what the new edges can touch. Exact triangle tests per pose
# (b2_kit); the pose is sampled.
#  kept      tread plane, cleat places and step, lower tread height against staging-p0
#  stowed    door closed: both flights against hull and interior, the two flights against each other
#  fold      door 0 .. 134.03 deg in 1 deg steps with the lower flight in
#  travel    lower flight 0 .. 102.3 cm in 1 cm steps with the door down: against the upper flight, the ship and the ground
#  rays from the foot of the ramp, mesh rules, raw FBX
# Usage: python r1_check.py <staging-p0 dir> <base pieces.npz> <work dir>
import sys, os, json, math, collections, copy
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
from b4_common import *
P0, BASE, WORK = sys.argv[1:4]; jl = B.jl; GJ = jl(os.path.join(WORK, 'data', 'group.json')); MM = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}['boarding_ramp']
PLJ = jl(os.path.join(WORK, 'data', 'placements.json')); STA = {k: {p: np.array(M) for p, M in v.items()} for k, v in PLJ['states'].items()}
C = B.Pieces(os.path.join(WORK, 'data', 'pieces.npz')); B0 = B.Pieces(BASE); res = collections.OrderedDict(); info = {}; grp = lambda S, o: S.part[o] + '/' + S.piece[o]
def pm(S, part, pre=None): m = S.part == part; return m if pre is None else m & np.array([p.startswith(tuple(pre)) for p in S.piece])
def near_group(S, T, T2, O2, d):
    nb = B._near(T, T2, d + 1.0).any(0); best = (1e9, None)
    for g in sorted({grp(S, o) for o in O2[nb]}):
        m = nb & np.array([grp(S, o) == g for o in O2]); dd = B.tri_dist(T, T2[m])
        if dd < best[0]: best = (dd, g)
    return best[1]
PIV, AXS, ANG = np.array(MM['pivotUECm']), MM['axisUE'], MM['angleDeg']; Mr = np.array(MM['tMid'][P_RAMP]); cdw = Mr[:3, :3] @ CD
assert np.abs(B.rot_about(PIV, AXS, ANG) - Mr).max() < 2e-3 and np.abs(np.array(MM['partTransforms'][P_REXT]['t1']) - trans(cdw * EXT_TRAVEL) @ Mr).max() < 2e-3
def statics(S):
    T, O = S.tris(~np.isin(S.part, (P_RAMP, P_REXT, 'SM_TL26_Glass'))); lo, hi = T.min(1), T.max(1); m = (hi[:, 0] > 715) & (lo[:, 0] < 865) & (lo[:, 1] < -385) & (hi[:, 1] > -775); return T[m], O[m]
ST, SO = statics(C); up, uo = C.tris(C.part == P_RAMP); lw, lwo = C.tris(C.part == P_REXT); upn = C.new[uo]; up0 = B0.part_tris(P_RAMP); lw0 = B0.part_tris(P_REXT); ST0, SO0 = statics(B0)
# ---------------------------------------------------------------- kept
def cl(S): P = rloc(np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero((S.part == P_RAMP) & (S.piece == 'cleat'))])); s = np.sort(np.unique(P[:, 1].round(3))); return sorted({float(a) for a in s if any(abs(a - (22 + 29 * k)) < 1e-6 for k in range(7))}), round(float(P[:, 2].max()), 3), round(float(P[:, 1].max()), 3)
c1, c0 = cl(C), cl(B0); tf = lambda S: np.round(np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero((S.part == P_RAMP) & (S.piece == 'tread_face'))]), 5)
lt = rloc(lw.reshape(-1, 3)); lt0 = rloc(lw0.reshape(-1, 3))
info['kept'] = {'mechanism': {'pivotUECm': MM['pivotUECm'], 'angleDeg': ANG, 'slopeDeg': round(math.degrees(math.atan2(-cdw[2], -cdw[1])), 2), 'travelCm': MM['extendCm'], 'file': 'staging-p0/data/mechanisms.json, read only'}, 'upperTreadFaceEqualBase': bool(np.array_equal(tf(C), tf(B0))),
                'cleats': {'startsS': c1[0], 'baseStartsS': c0[0], 'topV': c1[1], 'baseTopV': c0[1], 'lastEndS': c1[2], 'baseLastEndS': c0[2]}, 'lowerTreadTopV': [round(float(lt0[:, 2].max()), 3), round(float(lt[:, 2].max()), 3)], 'outerSkinCheeksSillHeadPolygons': 'unchanged (see fbx)'}
res['kept: pivot, 38 deg slope and 102.3 cm travel (mechanisms.json untouched); upper tread face, the seven cleat places with their 2.2 cm step and the lower tread height as staging-p0'] = info['kept']['upperTreadFaceEqualBase'] and c1 == c0 and abs(lt[:, 2].max() - lt0[:, 2].max()) < 1e-6 and abs(info['kept']['mechanism']['slopeDeg'] - 38.0) < 0.01
# ---------------------------------------------------------------- stowed, door closed
nest = {'crossingsUpperVsLower': B.crossings(up, lw), 'nearestCm': round(B.tri_dist(up, lw), 3)}
for nm, a_pre, b_pre in (('railToWeb', ['lower_rail'], ['side_web']), ('railToLip', ['lower_rail'], ['side_lip']), ('railToCleatShoesAndBolts', ['lower_rail'], ['cleat_shoe']), ('wearShoeAndNoseToTread', ['lower_wear_shoe', 'lower_rail'], ['tread_face']), ('tailRampToCleats', ['lower_tail'], ['cleat']), ('ribsToCleats', ['lower_rib'], ['cleat'])):
    nest[nm + 'Cm'] = round(B.tri_dist(C.tris(pm(C, P_REXT, a_pre))[0], C.tris(pm(C, P_RAMP, b_pre))[0]), 3)
closed = {'crossingsVsShip': B.crossings(np.concatenate([up[upn], lw]), ST), 'nearestNewEdgesToShipCm': round(B.tri_dist(np.concatenate([up[upn], lw]), ST), 3), 'base': {'lowerFlightCrossingsVsShip': B.crossings(lw0, ST0), 'lowerFlightNearestCm': round(B.tri_dist(lw0, ST0), 3)}}
closed['against'] = near_group(C, np.concatenate([up[upn], lw]), ST, SO, closed['nearestNewEdgesToShipCm']); newl = rloc(np.concatenate([up[upn], lw]).reshape(-1, 3)); closed['maxVOfNewGeometryCm'] = round(float(newl[:, 2].max()), 2); closed['revealDepthCm'] = 11.91
info['stowed'] = {'nest': nest, 'doorClosed': closed}
res['03 stowed: the lower flight nests in the upper one - crossings 0; rails 0.7 cm from the webs and 0.4 cm under the lips, wear shoe 0.2 cm over the tread'] = nest['crossingsUpperVsLower'] == 0 and 0.15 <= nest['nearestCm'] <= 0.25 and abs(nest['railToWebCm'] - 0.7) < 0.02 and abs(nest['railToLipCm'] - 0.4) < 0.02 and nest['railToCleatShoesAndBoltsCm'] >= 0.5
res['door closed: every new edge stays inside the depth of the hull opening, crossings 0 against hull and interior (staging-p0: the lower flight crossed the head of the opening)'] = closed['crossingsVsShip'] == 0 and closed['nearestNewEdgesToShipCm'] >= 0.15 and closed['maxVOfNewGeometryCm'] < closed['revealDepthCm']
# ---------------------------------------------------------------- fold down
fold = {'crossings': 0, 'nearestNewEdgesCm': 1e9, 'baseCrossings': 0}; mov = np.concatenate([up[upn], lw]); mov0 = np.concatenate([up0, lw0])
for a in np.r_[np.arange(0.0, abs(ANG), 1.0), abs(ANG)]:
    M = B.rot_about(PIV, AXS, math.copysign(a, ANG)); T = B.xform(mov, M); fold['crossings'] += B.crossings(T, ST)
    if round(a) % 6 == 0: fold['nearestNewEdgesCm'] = min(fold['nearestNewEdgesCm'], B.tri_dist(T, ST))
    if round(a) % 10 == 0: fold['baseCrossings'] += B.crossings(B.xform(lw0, M), ST0)
fold['nearestNewEdgesCm'] = round(fold['nearestNewEdgesCm'], 3); fold['method'] = 'door 0 .. %.2f deg in 1 deg steps, lower flight in; new faces of the upper flight and the whole lower flight against hull, interior, landing feet and service platform near the door' % abs(ANG); info['fold'] = fold
res['fold: door 0..134 deg with the lower flight in - new edges cross nothing'] = fold['crossings'] == 0 and fold['nearestNewEdgesCm'] >= 0.15
# ---------------------------------------------------------------- travel with the door down
upD = B.xform(up, Mr); tv = {'crossingsVsUpper': 0, 'crossingsVsShip': 0, 'nearestToUpperCm': 1e9, 'nearestToShipCm': 1e9, 'lowestZ': 1e9}; worst = None
for d in np.r_[np.arange(0.0, EXT_TRAVEL, 1.0), EXT_TRAVEL]:
    T = B.xform(lw, trans(cdw * d) @ Mr); tv['crossingsVsUpper'] += B.crossings(T, upD); tv['crossingsVsShip'] += B.crossings(T, ST); tv['lowestZ'] = min(tv['lowestZ'], float(T[:, :, 2].min()))
    if round(d) % 6 == 0 or d == EXT_TRAVEL:
        tv['nearestToUpperCm'] = min(tv['nearestToUpperCm'], B.tri_dist(T, upD)); ds = B.tri_dist(T, ST)
        if ds < tv['nearestToShipCm']: tv['nearestToShipCm'] = ds; worst = (T, float(d))
lwD = B.xform(lw, trans(cdw * EXT_TRAVEL) @ Mr); lw0D = B.xform(lw0, trans(cdw * EXT_TRAVEL) @ Mr); railD = B.xform(C.tris(pm(C, P_REXT, ['lower_rail']))[0], trans(cdw * EXT_TRAVEL) @ Mr); rl = rloc(B.xform(railD, np.linalg.inv(Mr)).reshape(-1, 3)); ch = rloc(C.tris(pm(C, P_RAMP, ['side_lip']))[0].reshape(-1, 3))
tv.update({'nearestToUpperCm': round(tv['nearestToUpperCm'], 3), 'nearestToShipCm': round(tv['nearestToShipCm'], 2), 'againstShip': near_group(C, worst[0], ST, SO, tv['nearestToShipCm']), 'atTravelCm': worst[1], 'lowestZ': round(tv['lowestZ'], 2), 'clearOfGroundAtFullTravelCm': round(float(lwD[:, :, 2].min() - GROUND), 2),
           'baseClearOfGroundCm': round(float(lw0D[:, :, 2].min() - GROUND), 2), 'railUnderLipAtFullTravelCm': round(float(ch[:, 1].max() - rl[:, 1].min()), 1), 'baseLengthLeftOnUpperCm': round(float(RAMP_L - (rloc(lw0.reshape(-1, 3))[:, 1].min() + EXT_TRAVEL)), 1),
           'method': 'lower flight 0 .. 102.3 cm in 1 cm steps, door down; distances every 6 cm'}); info['travel'] = tv
res['03 travel 0..102.3 cm: crossings 0 against the upper flight and the ship; the rails stay 46 cm under the lips at full travel (staging-p0: 9.7 cm left on the upper flight)'] = tv['crossingsVsUpper'] == 0 and tv['crossingsVsShip'] == 0 and 0.15 <= tv['nearestToUpperCm'] <= 0.25 and tv['railUnderLipAtFullTravelCm'] >= 45.0
res['04 landing end: never below the ground; at full travel its wear shoe stands 3.2 cm clear (staging-p0: 6.1 cm)'] = tv['lowestZ'] >= GROUND and 3.0 <= tv['clearOfGroundAtFullTravelCm'] <= 3.4 and tv['baseClearOfGroundCm'] > 6.0
# ---------------------------------------------------------------- what the eye at the foot of the ramp meets first
EYE = (893.99994, -895.53076, -50.0); DOWN = {P_RAMP: Mr, P_REXT: trans(cdw * EXT_TRAVEL) @ Mr}
def first(tgt):
    T, O = C.tris(C.part != 'SM_TL26_Glass', DOWN); e = np.array(EYE); d = np.array(tgt, float) - e; L = np.linalg.norm(d); t, k = B.ray_first(e, d / L, T); return (None, None) if t is None else (grp(C, O[k]), round(abs(t - L), 2))
wu = lambda x, s, v: Mr[:3, :3] @ rpt(x, s, v) + Mr[:3, 3]; wl = lambda x, s, v: DOWN[P_REXT][:3, :3] @ rpt(x, s, v) + DOWN[P_REXT][:3, 3]
RAYS = [('flange of the far channel', wu(RX0 + 4.0, 120.0, 9.6), P_RAMP + '/side_flange'), ('lip of the far channel', wu(RX0 + 5.6, 150.0, 8.5), P_RAMP + '/side_lip'), ('outside of the near channel', wu(RX1 - 2.0, 150.0, 6.0), P_RAMP + '/side_web'), ('fourth cleat', wu(790.0, 110.5, 4.2), P_RAMP + '/cleat'),
        ('end shoe of the fourth cleat, far side', wu(746.2, 109.6, 3.4), P_RAMP + '/cleat_shoe'), ('rail of the lower flight coming out of the far channel', wl(745.2, 125.0, 7.8), P_REXT + '/lower_rail'), ('tail ramp of the lower flight', wl(790.0, 101.0, 5.9), P_REXT + '/lower_tail'),
        ('tapered tread of the nose', wl(790.0, 200.0, 5.03), P_REXT + '/lower_tread'), ('wear shoe at the tip', wl(790.0, 218.4, 2.6), P_REXT + '/lower_wear_shoe'), ('threshold strip at the hinge line', wu(790.0, 5.0, 2.5), P_RAMP + '/threshold_strip')]
SG = []
for what, tgt, want in RAYS: g, off = first(tgt); SG.append({'target': what, 'targetUECm': [round(float(v), 1) for v in tgt], 'firstHit': g, 'offCm': off, 'seen': bool(g is not None and g.startswith(want) and off < 2.5)})
info['sight'] = {'eyeUECm': list(EYE), 'what': 'engineering eye r2-ramp-foot; ramp down, lower flight out', 'rays': SG}
res['sight from the foot of the ramp: channel web, flange and lip, a cleat with its end shoe, the rail leaving the channel, tail ramp, tapered nose and wear shoe are the first thing met'] = all(s['seen'] for s in SG if 'threshold' not in s['target'])
# ---------------------------------------------------------------- mesh, fbx
def placed(xf):
    S = copy.copy(C); S.pts = C.pts.copy()
    for f in range(len(C.n)):
        M = xf.get(C.part[f])
        if M is not None: S.pts[S.off[f]:S.off[f + 1]] = C.pts[C.off[f]:C.off[f + 1]] @ M[:3, :3].T + M[:3, 3]
    return S
mc, cop = B.mesh_checks(C); info['minCross2Cm4New'] = mc; info['coplanar'] = {'doorClosed': cop, 'rampDownLowerOut': B.mesh_checks(placed(DOWN))[1], 'rampDownLowerHalf': B.mesh_checks(placed(STA['ramp_down_lower_half']))[1]}
res['mesh: no new triangle below the UE degenerate limit (|cross|^2 >= 1e-8 cm4)'] = mc >= 1e-8
res['mesh: no coplanar overlap above 1 mm2 between a new triangle and any triangle of the ship - door closed, ramp down with the lower flight out and half out'] = all(v['maxOverlapMm2'] <= 1.0 for v in info['coplanar'].values())
NOFBX = bool(os.environ.get('B4_NOFBX'))                         # geometry-only run while Blender is busy; never used for the packaged check.json
RE = dict(GJ['reissue']); RE[P_REXT] = {**RE[P_REXT], 'droppedPieces': 'whole part'}; FB, okf = ({}, False) if NOFBX else B.fbx_checks(C, RE, WORK, lambda part: P0); info['fbx'] = FB
res['fbx: 2 files over staging-p0 - node, slot, UV layers and settings as the base; triangle counts and bounds equal the layout; upper flight: outer skin, cheeks, sill and head edges and the tread face equal the base polygon for polygon'] = okf and FB[P_RAMP]['polygonsEqualToBase'] == 24
res = collections.OrderedDict((k, bool(v)) for k, v in res.items()); rep = {'checks': res, 'passed': int(sum(res.values())), 'total': len(res), 'info': info}
jd = lambda o: json.dumps(o, ensure_ascii=False, default=lambda v: bool(v) if isinstance(v, np.bool_) else (v.decode('latin-1') if isinstance(v, bytes) else float(v)))
json.dump(json.loads(jd(rep)), open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for k, v in res.items(): print('PASS' if v else 'FAIL', k)
for k in ('kept', 'stowed', 'fold', 'travel'): print(k, jd(info[k]))
print(jd([(s['target'], s['firstHit'], s['offCm'], s['seen']) for s in SG])); print('coplanar', jd({k: (v['maxOverlapMm2'], v['where'], v['pairsAbove1mm2']) for k, v in info['coplanar'].items()})); print(jd({k: (v.get('polygonsEqualToBase'), v.get('polygonsRemoved'), v.get('polygonsAdded'), v['candidate']['triangles']) for k, v in FB.items()}))
