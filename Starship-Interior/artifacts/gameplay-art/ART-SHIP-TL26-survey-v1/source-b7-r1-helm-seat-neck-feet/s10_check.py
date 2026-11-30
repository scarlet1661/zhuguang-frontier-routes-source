# TL26 helm swivel seat, version A (Claude): checks of the reissued SM_TL26_HelmSeat.
#   kept      every polygon of every other part identical to the base ship (B6-R1); the two grips identical to the old ones
#   keepers   seat top Z 48, pivot, seated eye clear of the seat, grips where they were
#   envelope  plan radius and height against the old seat; the collision box of the old seat (helm_seat)
#   mount     the swivel disc over the pedestal (gap, centred), nothing of the seat crossing the fixed ship at t0
#   swivel    0..80 degrees in 1 degree steps against the fixed ship (pedestal, console, side ledge, hull, deck ...): crossings and nearest distance per piece
#   station   at t1 (80 degrees, turned to the observation window and the sampling zone): clearance to the console edge (lip, top, screen hood) and to the side ledge and its grip
#   sight     the P0 sampling-zone sight from the seated eye at t1 (81 points), with the seat skipped as in P0 and with the seat drawn
#   mesh      degenerate limit, coplanar overlap; fbx = the reissued FBX against its base file (only when <work>/fbx exists)
# Usage: python s10_check.py <staging-p0> <base pieces.npz (B6-R1)> <b2-g2 package> <work dir>
import sys, os, json, math, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
P0, BASE, G2, WORK = sys.argv[1:5]; jl = K.jl; PT = 'SM_TL26_HelmSeat'; PIV = np.array([1010.0, -230.0, 0.0]); EYE = np.array([1012.0, -230.0, 120.0])
S = K.Pieces(os.path.join(WORK, 'data', 'pieces.npz')); S0 = K.Pieces(BASE); GJ = jl(os.path.join(WORK, 'data', 'group.json')); MECH = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}; LAY = jl(os.path.join(P0, 'data', 'layout.json')); R = {}; OK = {}
r2 = lambda v: None if v is None else round(float(v), 3); seat = S.part == PT
# ---------------------------------------------------------------- kept
k0 = np.flatnonzero(S0.part != PT); k1 = np.flatnonzero(S.part != PT)
same = len(k0) == len(k1) and all(bool((a[k0] == b[k1]).all()) for a, b in ((S0.n, S.n), (S0.part, S.part), (S0.piece, S.piece), (S0.zone, S.zone)))
if same: same = bool(np.array_equal(np.concatenate([S0.pts[S0.off[i]:S0.off[i + 1]] for i in k0]), np.concatenate([S.pts[S.off[i]:S.off[i + 1]] for i in k1])))
g0 = [S0.pts[S0.off[i]:S0.off[i + 1]] for i in np.flatnonzero((S0.part == PT) & (S0.piece == 'armrest_grip'))]; g1 = [S.pts[S.off[i]:S.off[i + 1]] for i in np.flatnonzero(seat & (S.piece == 'armrest_grip'))]
grips = len(g0) == len(g1) and all(np.array_equal(a, b) for a, b in zip(g0, g1))
R['kept'] = {'otherPolygonsIdentical': int(len(k1)) if same else 0, 'otherParts': len(set(S.part[k1])), 'gripPolygonsIdentical': len(g1) if grips else 0, 'newOnlyIn': sorted(set(S.part[S.new]))}; OK['kept'] = bool(same and grips and set(S.part[S.new]) == {PT})
# ---------------------------------------------------------------- keepers
T, O = S.tris(seat); P = T.reshape(-1, 3); cushion = S.tris(seat & np.array([p.startswith('cushion') for p in S.piece]))[0].reshape(-1, 3)
eye_near = float(K.tri_dist(np.array([[EYE, EYE + [0.001, 0, 0], EYE + [0, 0.001, 0]]]), T))
hr = S.tris(seat & np.array([p.startswith('headrest_pad') for p in S.piece]))[0].reshape(-1, 3)
R['keepers'] = {'seatTopZ': r2(cushion[:, 2].max()), 'pivotUECm': PIV[:2].tolist(), 'swivelDiscCentre': r2(np.abs(S.tris(seat & (S.piece == 'swivel_disc_rnd'))[0].reshape(-1, 3)[:, :2].mean(0) - PIV[:2]).max()), 'seatedEyeUECm': EYE.tolist(), 'eyeToNearestSeatSurfaceCm': r2(eye_near),
                'eyeInFrontOfTheHeadrestPadCm': r2(EYE[0] - hr[:, 0].max()), 'grips': 'face for face (kept check)'}
OK['keepers'] = abs(cushion[:, 2].max() - 48.0) < 1e-6 and eye_near > 15.0 and R['keepers']['swivelDiscCentre'] < 0.01
# ---------------------------------------------------------------- envelope
rr = np.hypot(P[:, 0] - PIV[0], P[:, 1] - PIV[1]); T0 = S0.tris(S0.part == PT)[0].reshape(-1, 3); rr0 = np.hypot(T0[:, 0] - PIV[0], T0[:, 1] - PIV[1])
COL = jl(os.path.join(G2, 'data', 'collision-proposal.json')); bx = [b for grp in ('furniture', 'moving') for b in COL.get(grp, []) if isinstance(b, dict) and b.get('name') == 'helm_seat']
R['envelope'] = {'maxRadiusCm': r2(rr.max()), 'oldMaxRadiusCm': r2(rr0.max()), 'zCm': [r2(P[:, 2].min()), r2(P[:, 2].max())], 'oldZCm': [r2(T0[:, 2].min()), r2(T0[:, 2].max())], 'boundsUECm': {'min': P.min(0).round(2).tolist(), 'max': P.max(0).round(2).tolist()},
                 'oldBoundsUECm': {'min': T0.min(0).round(2).tolist(), 'max': T0.max(0).round(2).tolist()}, 'collisionBox': bx[0] if bx else None,
                 'note': 'the collision proposal keeps its helm_seat box; like the old seat, the back and the headrest stand behind its aft face (old back X >= 976, new X >= %.1f)' % P[:, 0].min()}
OK['envelope'] = rr.max() <= rr0.max() + 1e-6 and P[:, 2].max() <= T0[:, 2].max() + 1e-6
# ---------------------------------------------------------------- mount and swivel
MOV = {p for m_ in MECH.values() for p in m_.get('movingParts', [])}; fixed = ~seat & ~np.isin(S.part, sorted(MOV) + ['SM_TL26_Glass']); TF, OF = S.tris(fixed); lo, hi = P.min(0) - 60, P.max(0) + 60; nb = (TF.max(1) >= lo).all(1) & (TF.min(1) <= hi).all(1); TF, OF = TF[nb], OF[nb]
grp = np.array([S.part[o].replace('SM_TL26_', '') + '/' + S.piece[o] for o in OF]); groups = sorted(set(grp)); ped = S.tris((S.part == 'SM_TL26_Interior_Crew') & (S.piece == 'helm_seat_pedestal'))[0]
disc = S.tris(seat & (S.piece == 'swivel_disc_rnd'))[0]; R['mount'] = {'discToPedestalCm': r2(K.tri_dist(disc, ped)), 'pedestalTopZ': r2(ped.reshape(-1, 3)[:, 2].max()), 'discBottomZ': r2(disc.reshape(-1, 3)[:, 2].min()), 'crossingsAtT0': int(K.crossings(T, TF))}
OK['mount'] = R['mount']['crossingsAtT0'] == 0 and 0.05 <= R['mount']['discToPedestalCm'] <= 0.5
rot = lambda deg: K.rot_about(PIV, [0, 0, 1], deg); per = {}; tot = 0; poses = 0
for deg in np.arange(0.0, 80.0001, 1.0):
    Tq = K.xform(T, rot(deg)); c = K.crossings(Tq, TF); tot += c; poses += 1
    if deg % 10 == 0 or deg == 80.0:
        for gname in groups:
            m = grp == gname; d = K.tri_dist(Tq, TF[m])
            if d is not None and d < 40.0 and (gname not in per or d < per[gname][0]): per[gname] = (d, float(deg))
near = sorted(((v[0], k, v[1]) for k, v in per.items()))[:10]
R['swivel'] = {'poses': poses, 'stepDeg': 1.0, 'crossings': int(tot), 'nearestByPiece': [{'piece': k, 'cm': r2(d), 'atDeg': a} for d, k, a in near], 'note': 'distances sampled every 10 degrees; crossings every degree; moving parts (doors, ramp, probe) and the glass left out'}
OK['swivel'] = tot == 0
Tt1 = K.xform(T, rot(80.0)); ST = {}
for name, pcs in (('console edge: lip, top, cheeks, under', ('helm_console_lip', 'helm_console_top', 'helm_console_cheek', 'helm_console_under', 'helm_console_knee')), ('screen and hood', ('helm_screen', 'helm_screen_hood', 'helm_screen_frame', 'helm_screen_housing')),
                  ('side ledge, bracket and grip', ('helm_side_ledge', 'helm_side_ledge_bracket', 'helm_side_grip', 'helm_side_grip_post')), ('pedestal', ('helm_seat_pedestal',))):
    Tp = S.tris((S.part == 'SM_TL26_Interior_Crew') & np.isin(S.piece, pcs))[0]; d = K.tri_dist(Tt1, Tp); d0 = K.tri_dist(K.xform(S0.tris(S0.part == PT)[0], rot(80.0)), Tp); ST[name] = {'newCm': r2(d), 'oldSeatCm': r2(d0)}
R['station'] = {'pose': 't1 = 80 degrees, facing the starboard observation window and the sampling zone', **ST}; OK['station'] = all(v['newCm'] is not None and v['newCm'] >= 0.1 for v in ST.values())
# ---------------------------------------------------------------- sight
v0, b0, tip0 = K.pilot_zone_sight(S, MECH, LAY); v1, b1, tip1 = K.pilot_zone_sight(S, MECH, LAY, skip_parts=('SM_TL26_Glass',)); vb, bb, tipb = K.pilot_zone_sight(S0, MECH, LAY)
R['sight'] = {'seatSkippedAsInP0': {'visible': int(v0.sum()), 'of': len(v0), 'blocking': b0, 'probeTipSeen': tip0}, 'seatDrawn': {'visible': int(v1.sum()), 'of': len(v1), 'blocking': b1, 'probeTipSeen': tip1}, 'baseShip': {'visible': int(vb.sum()), 'of': len(vb)}}
OK['sight'] = int(v0.sum()) == int(vb.sum()) and int(v1.sum()) == int(vb.sum())
# ---------------------------------------------------------------- mesh, fbx
deg_, cop = K.mesh_checks(S); R['mesh'] = {'newTriangles': int(len(S.tris(S.new)[0])), 'smallestCross2': float(deg_), 'degenerateLimit': 1e-8, 'coplanarOverlap': cop}; OK['mesh'] = deg_ > 1e-8 and not cop['pairsAbove1mm2']
if os.path.isdir(os.path.join(WORK, 'fbx')):
    FB, okF = K.fbx_checks(S, GJ['reissue'], WORK, lambda part: G2); R['fbx'] = FB; OK['fbx'] = okF
R['passed'] = OK; R['all'] = bool(all(OK.values())); json.dump(R, open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('S10_CHECK', OK, 'ALL', R['all'])
for k in ('kept', 'keepers', 'envelope', 'mount', 'swivel', 'station', 'sight', 'mesh'): print(k, json.dumps(R[k], ensure_ascii=False, default=str)[:1400])
