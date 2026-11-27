# ART-SHIP-TL26 TL26-BATCH-04 group 1, rework of the upper flight (Claude): the COMPLETE upper flight against the original hull.
# Exact triangle tests per pose (b2_kit.crossings = the count engineering reported: 28 at 0 deg for the base part); the pose is sampled.
#  kept      mechanism data, tread plane, every polygon outside the two ends
#  closed    door closed: crossings, distance to each face of the opening, no vertex beyond a leaning face
#  fold      0 .. 134.0255 deg: every degree like engineering, every 0.25 deg, and once more with the vertices rounded to float32 (Unreal buffers)
#  lower     the unchanged lower flight: nest, fold with both flights, travel 0 .. 107.5 cm
#  mesh, raw FBX against the group 1 file
# Usage: python u1_check.py <staging-p0 dir> <group 1 package dir> <group 1a package dir> <work dir>
import sys, os, json, math, collections, copy
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
from b4_common import *
P0, G1, G1A, WORK = sys.argv[1:5]; jl = B.jl; GJ = jl(os.path.join(WORK, 'data', 'group.json')); MM = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}['boarding_ramp']; MP = jl(os.path.join(G1A, 'data', 'mechanism-proposal.json'))
C = B.Pieces(os.path.join(WORK, 'data', 'pieces.npz')); B0 = B.Pieces(os.path.join(G1, 'data', 'pieces.npz')); res = collections.OrderedDict(); info = {}; grp = lambda S, o: S.part[o] + '/' + S.piece[o]; GAP = GJ['gapCm']; HULL, REV = 'SM_TL26_Hull_Crew', 'reveal_boarding_door'
PIV, AXS, ANG = np.array(MM['pivotUECm']), MM['axisUE'], MM['angleDeg']; Mr = np.array(MM['tMid'][P_RAMP]); cdw = Mr[:3, :3] @ CD; TRAVEL = 107.5; A1 = abs(ANG)
assert np.abs(B.rot_about(PIV, AXS, ANG) - Mr).max() < 2e-3
def statics(S):
    T, O = S.tris(~np.isin(S.part, (P_RAMP, P_REXT, 'SM_TL26_Glass'))); lo, hi = T.min(1), T.max(1); m = (hi[:, 0] > 715) & (lo[:, 0] < 865) & (lo[:, 1] < -385) & (hi[:, 1] > -775); return T[m], O[m]
ST, SO = statics(C); up, uo = C.tris(C.part == P_RAMP); up0, uo0 = B0.tris(B0.part == P_RAMP); lw, lwo = C.tris(C.part == P_REXT); isrev = np.array([grp(C, o) == HULL + '/' + REV for o in SO]); RV, RO = ST[isrev], SO[isrev]
rot = lambda a: B.rot_about(PIV, AXS, math.copysign(a, ANG)); upn = C.new[uo]
# ---------------------------------------------------------------- kept
same = [f for f in np.flatnonzero(C.part == P_RAMP) if not C.new[f]]; eq = all(np.array_equal(C.pts[C.off[f]:C.off[f + 1]], B0.pts[B0.off[f]:B0.off[f + 1]]) for f in same) and np.array_equal(C.n, B0.n) and np.array_equal(C.piece, B0.piece) and np.array_equal(C.zone, B0.zone)
oth = np.flatnonzero(C.part != P_RAMP); eq_o = all(np.array_equal(C.pts[C.off[f]:C.off[f + 1]], B0.pts[B0.off[f]:B0.off[f + 1]]) for f in oth); tf = rloc(np.concatenate([C.pts[C.off[f]:C.off[f + 1]] for f in np.flatnonzero((C.part == P_RAMP) & (C.piece == 'tread_face'))]))
tf0 = rloc(np.concatenate([B0.pts[B0.off[f]:B0.off[f + 1]] for f in np.flatnonzero((B0.part == P_RAMP) & (B0.piece == 'tread_face'))])); sk = lambda S: [np.cross(t[1] - t[0], t[2] - t[0]) / np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) for t in S.tris((S.part == P_RAMP) & (S.piece == 'outer_skin'))[0]]
info['kept'] = {'mechanism': {'pivotUECm': MM['pivotUECm'], 'angleDeg': ANG, 'slopeDeg': round(math.degrees(math.atan2(-cdw[2], -cdw[1])), 2), 'file': 'staging-p0/data/mechanisms.json and candidate-b4-g1a-ramp-touchdown/data/mechanism-proposal.json, read only'},
                'polygonsOfThePartEqualGroup1': len(same), 'polygonsChanged': int(C.new.sum()), 'restOfTheShipEqual': bool(eq_o), 'treadPlaneV': [round(float(tf0[:, 2].min()), 6), round(float(tf[:, 2].min()), 6), round(float(tf[:, 2].max()), 6)], 'treadX': [round(float(tf[:, 0].min()), 3), round(float(tf[:, 0].max()), 3)],
                'treadS': {'group1': [round(float(tf0[:, 1].min()), 3), round(float(tf0[:, 1].max()), 3)], 'now': [round(float(tf[:, 1].min()), 3), round(float(tf[:, 1].max()), 3)]}, 'outerSkinNormalsMaxChange': float(max(np.abs(a - b).max() for a, b in zip(sk(C), sk(B0))))}
res['kept: pivot, 134.03 deg, 38 deg slope (mechanism data untouched); tread plane at v 2.0 and its width as before; every polygon of the part outside the 15 end polygons, and the rest of the ship, equal to group 1; outer skin panels keep their planes'] = \
    eq and eq_o and len(same) + int(C.new.sum()) == int((C.part == P_RAMP).sum()) and int(C.new.sum()) == 15 and abs(tf[:, 2] - TREAD_V).max() < 1e-9 and info['kept']['treadX'] == [RX0, RX1] and info['kept']['outerSkinNormalsMaxChange'] < 1e-9 and abs(info['kept']['mechanism']['slopeDeg'] - 38.0) < 0.01
# ---------------------------------------------------------------- the opening: its four faces as planes, signed distance of the door towards the opening
FACES = {}
for f in sorted(set(RO.tolist())):
    P = C.pts[C.off[f]:C.off[f + 1]]; L = rloc(P)
    if np.ptp(L[:, 0]) > 50: FACES.setdefault('sill' if L[:, 1].min() < RAMP_L / 2 else 'head', []).append(f)
    else: FACES.setdefault('aft side' if L[:, 0].mean() < 790 else 'forward side', []).append(f)
def recess(T, end):
    """deepest point of the triangles T behind the leaning face of the opening (0 = none), measured along the normal of that face, inside its outline"""
    P = C.pts[C.off[FACES[end][0]]:C.off[FACES[end][0] + 1]]; L = rloc(P); a = L[np.argmin(L[:, 2])][1:]; b = L[np.argmax(L[:, 2])][1:]; d = (b - a) / np.linalg.norm(b - a); nr = np.array([d[1], -d[0]]) * (1.0 if end == 'sill' else -1.0); Q = rloc(T.reshape(-1, 3))
    along = (Q[:, 1:] - a) @ d; dist = (Q[:, 1:] - a) @ nr; m = (along > 1e-6) & (along < np.linalg.norm(b - a) - 1e-6) & (Q[:, 0] > L[:, 0].min()) & (Q[:, 0] < L[:, 0].max()); return float(max(0.0, -dist[m].min())) if m.any() else 0.0, (float(dist[m].min()) if m.any() else None)
def face_dist(T): return {k: round(B.tri_dist(T, C.tris(np.isin(np.arange(len(C.n)), v))[0]), 4) for k, v in FACES.items()}
closed = {'crossingsVsShip': B.crossings(up, ST), 'crossingsVsReveal': B.crossings(up, RV), 'nearestToShipCm': round(B.tri_dist(up, ST), 4), 'distanceToEachFaceOfTheOpeningCm': face_dist(up), 'deepestBehindLeaningFaceCm': {e: round(recess(up, e)[0], 6) for e in ('sill', 'head')},
          'nearestVertexInFrontOfLeaningFaceCm': {e: round(recess(up, e)[1], 4) for e in ('sill', 'head')},
          'group1': {'crossingsVsShip': B.crossings(up0, ST), 'byPiece': dict(collections.Counter()), 'deepestBehindLeaningFaceCm': {e: round(recess(up0, e)[0], 6) for e in ('sill', 'head')}}}
for pc in sorted(set(B0.piece[uo0])):
    c = B.crossings(up0[B0.piece[uo0] == pc], ST)
    if c: closed['group1']['byPiece'][pc] = c
info['closed'] = closed
res['door closed: the complete upper flight crosses nothing (group 1: 28, as engineering counted); no point behind the leaning faces at sill and head (group 1: 1.052 cm); %.1f cm from all four faces of the opening' % GAP] = \
    closed['crossingsVsShip'] == 0 and closed['group1']['crossingsVsShip'] == 28 and max(closed['deepestBehindLeaningFaceCm'].values()) == 0.0 and abs(max(closed['group1']['deepestBehindLeaningFaceCm'].values()) - 1.0517) < 1e-3 and all(abs(v - GAP) < 1e-3 for v in closed['distanceToEachFaceOfTheOpeningCm'].values())
# ---------------------------------------------------------------- fold
def sweep(T, angles, dist_every=None, S=ST):
    tot = 0; per = []; near = (1e9, None)
    for k, a in enumerate(angles):
        Tm = B.xform(T, rot(a)); c = B.crossings(Tm, S); tot += c
        if c: per.append([round(float(a), 4), c])
        if dist_every and (k % dist_every == 0 or a == angles[-1]):
            dd = B.tri_dist(Tm, S)
            if dd < near[0]: near = (dd, round(float(a), 4))
    return tot, per, near
DEG = np.r_[np.arange(0.0, A1, 1.0), A1]; FINE = np.r_[np.arange(0.0, A1, 0.25), A1]; f32 = lambda T: T.astype(np.float32).astype(float)
c1, p1, n1 = sweep(up, DEG, 1); c0, p0_, _ = sweep(up0, DEG); cf, pf, _ = sweep(up, FINE); c32, p32, _ = sweep(f32(up), DEG, S=f32(ST)); nrv = (1e9, None); zones = {'sill': 0.0, 'head': 0.0}; first31 = 1e9
for a in DEG:
    Tm = B.xform(up, rot(a)); dd = B.tri_dist(Tm, RV)
    if dd < nrv[0]: nrv = (dd, float(a))
    if a <= 31.0: first31 = min(first31, dd); zones = {e: max(zones[e], recess(Tm, e)[0]) for e in zones}
fold = {'poses': len(DEG), 'crossingsVsShip': c1, 'anglesWithCrossings': p1, 'nearestToShipCm': round(n1[0], 4), 'nearestAtDeg': n1[1], 'nearestToRevealCm': round(nrv[0], 4), 'nearestToRevealAtDeg': nrv[1], 'nearestToRevealIn0to31DegCm': round(first31, 4),
        'deepestBehindLeaningFaceIn0to31DegCm': {e: round(v, 6) for e, v in zones.items()}, 'fine': {'stepDeg': 0.25, 'poses': len(FINE), 'crossingsVsShip': cf, 'anglesWithCrossings': pf}, 'float32': {'poses': len(DEG), 'crossingsVsShip': c32, 'anglesWithCrossings': p32, 'what': 'vertices of ramp and ship rounded to float32 first, as in Unreal buffers'},
        'group1': {'crossingsVsShip': c0, 'anglesWithCrossings': [p[0] for p in p0_], 'countAt0Deg': p0_[0][1] if p0_ else 0, 'note': 'engineering counted 648 over 0..31 deg from the reopened float32 buffers (28 at 0 deg, 20 at each of 1..31 deg); the same part here in float64'},
        'method': 'the complete upper flight (840 triangles) against hull, interior, landing feet and service platform near the door; door 0 .. %.4f deg' % A1}
Te = B.xform(up, rot(n1[1])); nbm = B._near(Te, ST, n1[0] + 0.05).any(0); gd = {g: B.tri_dist(Te, ST[nbm & np.array([grp(C, o) == g for o in SO])]) for g in sorted({grp(C, o) for o in SO[nbm]})}; fold['nearestAgainst'] = min(gd, key=gd.get)
ue = np.unique(Te[upn].reshape(-1, 3).round(6), axis=0); fold['nearestIsAChangedCorner'] = bool(abs(B.tri_dist(Te[upn], ST) - n1[0]) < 1e-6); info['fold'] = fold
res['fold 0..134.03 deg: the complete upper flight crosses nothing at any of the 136 poses of the engineering sweep, at 0.25 deg steps, or with float32 vertices; nothing behind the leaning faces in 0..31 deg'] = \
    c1 == 0 and cf == 0 and c32 == 0 and c0 >= 28 and max(zones.values()) == 0.0 and fold['nearestToRevealCm'] >= GAP - 1e-3
# ---------------------------------------------------------------- the unchanged lower flight
pmk = lambda S, part, pre: (S.part == part) & np.array([p.startswith(tuple(pre)) for p in S.piece]); both = np.concatenate([up, lw]); cb, pb, nb = sweep(both, DEG, 6)
nest = {'crossingsUpperVsLower': B.crossings(up, lw), 'nearestCm': round(B.tri_dist(up, lw), 4), 'lowerVsShipClosed': B.crossings(lw, ST), 'foldBothFlightsCrossingsVsShip': cb, 'foldBothNearestToShipCm': round(nb[0], 4)}
upD = B.xform(up, Mr); tv = {'crossingsVsUpper': 0, 'crossingsVsShip': 0, 'nearestToUpperCm': 1e9, 'poses': 0}
for d in np.r_[np.arange(0.0, TRAVEL, 0.5), TRAVEL]:
    T = B.xform(lw, trans(cdw * d) @ Mr); tv['crossingsVsUpper'] += B.crossings(T, upD); tv['crossingsVsShip'] += B.crossings(T, ST); tv['poses'] += 1
    if round(d * 2) % 12 == 0 or d == TRAVEL: tv['nearestToUpperCm'] = min(tv['nearestToUpperCm'], B.tri_dist(T, upD))
rl = rloc(C.tris(pmk(C, P_REXT, ['lower_rail']))[0].reshape(-1, 3)); ch = rloc(C.tris(pmk(C, P_RAMP, ['side_lip']))[0].reshape(-1, 3)); lwD = B.xform(lw, trans(cdw * TRAVEL) @ Mr)
tv.update({'nearestToUpperCm': round(tv['nearestToUpperCm'], 4), 'railUnderLipAtFullTravelCm': round(float(ch[:, 1].max() - (rl[:, 1].min() + TRAVEL)), 2), 'tipOverGroundCm': round(float(lwD[:, :, 2].min() - GROUND), 4), 'travelCm': TRAVEL, 'proposalExtendCm': MP['change'][0]['to'] if isinstance(MP.get('change'), list) else None,
           'lowerFlightFile': 'candidate-b4-g1-boarding-ramp/fbx/SM_TL26_BoardingRampLower.fbx, unchanged', 'treadUnderTheNoseStowed': 'the wear shoe of the stowed lower flight ends at s 218.4; the tread now ends at s %.2f' % tf[:, 1].max()})
info['lower'] = {'nest': nest, 'travel': tv}
res['lower flight (unchanged file): nest and fold with both flights cross nothing; travel 0..107.5 cm crossings 0, 0.19 cm over the upper tread, rails 41 cm under the lips'] = \
    nest['crossingsUpperVsLower'] == 0 and nest['lowerVsShipClosed'] == 0 and cb == 0 and tv['crossingsVsUpper'] == 0 and tv['crossingsVsShip'] == 0 and abs(tv['nearestToUpperCm'] - 0.1887) < 2e-3 and abs(tv['railUnderLipAtFullTravelCm'] - 41.04) < 0.02
# ---------------------------------------------------------------- mesh, fbx
def placed(xf):
    S = copy.copy(C); S.pts = C.pts.copy()
    for f in range(len(C.n)):
        M = xf.get(C.part[f])
        if M is not None: S.pts[S.off[f]:S.off[f + 1]] = C.pts[C.off[f]:C.off[f + 1]] @ M[:3, :3].T + M[:3, 3]
    return S
mc, cop = B.mesh_checks(C); info['minCross2Cm4New'] = mc; info['coplanar'] = {'doorClosed': cop, 'rampDownLowerOut': B.mesh_checks(placed({P_RAMP: Mr, P_REXT: trans(cdw * TRAVEL) @ Mr}))[1]}
res['mesh: no changed triangle below the UE degenerate limit; no coplanar overlap above 1 mm2 between a changed triangle and any triangle of the ship (door closed, ramp down)'] = mc >= 1e-8 and all(v['maxOverlapMm2'] <= 1.0 for v in info['coplanar'].values())
NOFBX = bool(os.environ.get('B4_NOFBX')); FB, okf = ({}, False) if NOFBX else B.fbx_checks(C, GJ['reissue'], WORK, lambda part: G1); info['fbx'] = FB
if not NOFBX:
    lowf = os.path.join(G1, 'fbx', P_REXT + '.fbx'); info['lowerFlightFbx'] = {'file': 'candidate-b4-g1-boarding-ramp/fbx/%s.fbx' % P_REXT, 'sha256': B.sha(lowf)}
res['fbx: 1 file over the group 1 file - node, slot, UV layers and settings as the base; 840 triangles; 15 polygons replaced, every other polygon equal corner for corner (position, normal, UV0, UV1)'] = \
    okf and FB[P_RAMP]['polygonsRemoved'] == 15 and FB[P_RAMP]['polygonsAdded'] == 15 and FB[P_RAMP]['candidate']['triangles'] == 840 and FB[P_RAMP]['polygonsEqualToBase'] == FB[P_RAMP]['base']['polygons'] - 15
res = collections.OrderedDict((k, bool(v)) for k, v in res.items()); rep = {'checks': res, 'passed': int(sum(res.values())), 'total': len(res), 'info': info}
jd = lambda o: json.dumps(o, ensure_ascii=False, default=lambda v: bool(v) if isinstance(v, np.bool_) else (v.decode('latin-1') if isinstance(v, bytes) else float(v)))
json.dump(json.loads(jd(rep)), open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for k, v in res.items(): print('PASS' if v else 'FAIL', k)
for k in ('kept', 'closed', 'fold', 'lower'): print(k, jd(info[k]))
print('coplanar', jd({k: (v['maxOverlapMm2'], v['where'], v['pairsAbove1mm2']) for k, v in info['coplanar'].items()})); print(jd({k: (v.get('polygonsEqualToBase'), v.get('polygonsRemoved'), v.get('polygonsAdded'), v['candidate']['triangles'], v['base']['polygons']) for k, v in FB.items()}))
