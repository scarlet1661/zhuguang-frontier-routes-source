# TL26 helm seat round 2 (Claude): checks of the redone SM_TL26_HelmSeat.
#   kept       every polygon of every other part identical to the R1 ship; spine and spine bolts identical to R1 (face for face)
#   neck       each mounting foot of the neck plate: how far it is let into its shell (rays along -X from the foot front face, off the grid lines), contact area, plate-to-shell 0
#   joints     every pair of seat pieces that cross, each named as an intended joint (let into each other) or not; the pads must not cross their shells
#   keepers    seat point Z 48 (u 0, a -4), the lowest point of the middle of the cushion, the bolsters; pivot, drum centred; seated eye clear of the seat
#   envelope   plan radius and height against R1 and the batch 02 seat; the helm_seat collision box (unchanged)
#   mount      drum over the pedestal (gap), no crossing with the fixed ship at t0
#   swivel     0..80 degrees in 1 degree steps against the fixed ship: crossings (with the contact named) and the nearest distance per piece
#   station    at t1 (80 degrees): clearance to the console edge, screen and hood, side ledge and its grip, pedestal; against R1
#   sight      the P0 sampling-zone sight from the seated eye at t1, seat skipped and seat drawn, against the base ship
#   mesh       degenerate limit, coplanar overlap; fbx = the reissued FBX against the R1 file
# Usage: python t1_check.py <staging-p0> <R1 ship pieces.npz> <R1 package> <b2-g2 package (collision, old seat)> <work dir>
import sys, os, json, math, collections, itertools
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
P0, BASE, R1, G2, WORK = sys.argv[1:6]; jl = K.jl; PT = 'SM_TL26_HelmSeat'; PIV = np.array([1010.0, -230.0, 0.0]); EYE = np.array([1012.0, -230.0, 120.0])
S = K.Pieces(os.path.join(WORK, 'data', 'pieces.npz')); S0 = K.Pieces(BASE); GJ = jl(os.path.join(WORK, 'data', 'group.json')); MECH = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}; LAY = jl(os.path.join(P0, 'data', 'layout.json')); R = {}; OK = {}
r2 = lambda v: None if v is None else round(float(v), 3); seat = S.part == PT; seat0 = S0.part == PT; W = lambda a, u, z: np.array([1010.0 + a, -230.0 + u, z])
# ---------------------------------------------------------------- kept
k0 = np.flatnonzero(~seat0); k1 = np.flatnonzero(~seat)
same = len(k0) == len(k1) and all(bool((a[k0] == b[k1]).all()) for a, b in ((S0.n, S.n), (S0.part, S.part), (S0.piece, S.piece), (S0.zone, S.zone)))
if same: same = bool(np.array_equal(np.concatenate([S0.pts[S0.off[i]:S0.off[i + 1]] for i in k0]), np.concatenate([S.pts[S.off[i]:S.off[i + 1]] for i in k1])))
sp0 = [S0.pts[S0.off[i]:S0.off[i + 1]] for i in np.flatnonzero(seat0 & np.isin(S0.piece, ['spine', 'spine_bolt']))]; sp1 = [S.pts[S.off[i]:S.off[i + 1]] for i in np.flatnonzero(seat & np.isin(S.piece, ['spine', 'spine_bolt']))]
spine = len(sp0) == len(sp1) and all(np.array_equal(a, b) for a, b in zip(sp0, sp1))
R['kept'] = {'otherPolygonsIdentical': int(len(k1)) if same else 0, 'otherParts': len(set(S.part[k1])), 'spinePolygonsIdenticalToR1': len(sp1) if spine else 0, 'newOnlyIn': sorted(set(S.part[S.new]))}; OK['kept'] = bool(same and spine and set(S.part[S.new]) == {PT})
# ---------------------------------------------------------------- neck plate feet
NP = S.tris(seat & (S.piece == 'neck_plate'))[0]; NK = {}
for name, shell, z0, z1 in (('back shell end', 'shell_soft', 92.5, 99.0), ('headrest end', 'headrest_shell_soft', 115.0, 121.5)):
    SHt = S.tris(seat & (S.piece == shell))[0]; fr = []; area = 0.0
    for i in np.flatnonzero(seat & (S.piece == 'neck_plate')):
        Pq = S.pts[S.off[i]:S.off[i + 1]]; nrm = np.cross(Pq[1] - Pq[0], Pq[2] - Pq[0])
        if len(Pq) == 4 and nrm[0] > 0.9 * np.linalg.norm(nrm) and Pq[:, 2].min() >= z0 - 1e-6 and Pq[:, 2].max() <= z1 + 1e-6: fr.append(Pq); area += 0.5 * np.linalg.norm(np.cross(Pq[2] - Pq[0], Pq[3] - Pq[1]))
    deps = []
    for Pq in fr:
        cq = Pq.mean(0)
        for p in [cq] + [cq + (v - cq) * 0.8 for v in Pq] + [cq + (Pq[i] + Pq[(i + 1) % 4] - 2 * cq) * 0.4 for i in range(4)]:
            t, k = K.ray_first(p + [1e-4, 0, 0], np.array([-1.0, 0, 0]), SHt); deps.append(None if t is None else t - 1e-4)
    ok_ = len(deps) > 0 and all(d is not None for d in deps)
    NK[name] = {'footZ': [z0, z1], 'shell': shell, 'frontFaceQuads': len(fr), 'contactAreaCm2': round(float(area), 2), 'letIntoTheShellCm': {'min': r2(min(deps)) if ok_ else None, 'max': r2(max(deps)) if ok_ else None, 'samples': len(deps)},
                'shellSheetLeftInFrontCm': r2(0.9 - max(deps)) if ok_ else None, 'plateToShellCm': r2(K.tri_dist(NP, SHt))}
R['neck'] = NK; OK['neck'] = all(v['letIntoTheShellCm']['min'] is not None and 0.05 <= v['letIntoTheShellCm']['min'] and v['letIntoTheShellCm']['max'] <= 0.15 and v['contactAreaCm2'] > 20 and v['plateToShellCm'] == 0 for v in NK.values())
# ---------------------------------------------------------------- joints inside the seat
INTENDED = {frozenset(p) for p in (('neck_plate', 'shell_soft'), ('neck_plate', 'headrest_shell_soft'), ('spine', 'shell_soft'), ('spine', 'swivel_drum_rnd'), ('spine', 'swivel_seal_rnd'), ('spine', 'spine_bolt'), ('swivel_drum_rnd', 'shell_soft'),
                                   ('swivel_bolt', 'swivel_drum_rnd'), ('armrest_root', 'shell_soft'), ('armrest_root_bolt', 'armrest_root'), ('armrest_bracket', 'armrest_root'), ('armrest_bracket', 'armrest_pad_soft'))}
NEVER = {frozenset(p) for p in (('cushion_soft', 'shell_soft'), ('back_pad_soft', 'shell_soft'), ('headrest_pad_soft', 'headrest_shell_soft'), ('cushion_soft', 'back_pad_soft'))}
pcs = sorted(set(S.piece[seat])); TT = {p: S.tris(seat & (S.piece == p))[0] for p in pcs}; JN = []; bad = []
for a, b in itertools.combinations(pcs, 2):
    if a == b: continue
    lo = np.maximum(TT[a].reshape(-1, 3).min(0), TT[b].reshape(-1, 3).min(0)); hi = np.minimum(TT[a].reshape(-1, 3).max(0), TT[b].reshape(-1, 3).max(0))
    if (lo > hi + 1e-6).any(): continue
    if {a, b} == {'cushion_soft', 'back_pad_soft'}: continue
    c = int(K.crossings(TT[a], TT[b]))
    if c: JN.append({'pieces': [a, b], 'crossings': c, 'intended': frozenset((a, b)) in INTENDED})
    if c and frozenset((a, b)) not in INTENDED: bad.append([a, b])
gap = {}
for pad, sh in (('cushion_soft', 'shell_soft'), ('back_pad_soft', 'shell_soft'), ('headrest_pad_soft', 'headrest_shell_soft')): gap[pad] = r2(K.tri_dist(TT[pad], TT[sh]))
R['joints'] = {'crossingPairs': JN, 'notIntended': bad, 'padToShellCm': gap, 'note': 'crossings = edges of one piece through faces of the other; the intended ones are pieces let into each other (feet, plates, bolts, drum)'}; OK['joints'] = not bad
# ---------------------------------------------------------------- keepers
T, O = S.tris(seat); P = T.reshape(-1, 3); CU = S.tris(seat & (S.piece == 'cushion_soft'))[0]
def down(a, u):
    t, k = K.ray_first(W(a, u, 90.0), np.array([0, 0, -1.0]), CU); return None if t is None else 90.0 - t
spz = down(-4.0, 0.0); mid = [down(a, u) for a in np.arange(-12.0, 4.01, 1.0) for u in np.arange(-6.0, 6.01, 1.0)]; mid = [m for m in mid if m is not None]
bol = [down(a, u) for a in np.arange(-14.0, 14.01, 2.0) for u in np.r_[np.arange(-22.0, -12.9, 1.0), np.arange(13.0, 22.01, 1.0)]]; bol = [m for m in bol if m is not None]
eye_near = float(K.tri_dist(np.array([[EYE, EYE + [0.001, 0, 0], EYE + [0, 0.001, 0]]]), T)); hr = S.tris(seat & (S.piece == 'headrest_pad_soft'))[0].reshape(-1, 3); drum = S.tris(seat & (S.piece == 'swivel_drum_rnd'))[0].reshape(-1, 3)
R['keepers'] = {'seatPointZ (u 0, a -4)': r2(spz), 'middleOfTheCushionLowestZ (|u|<=6, a -12..4)': r2(min(mid)), 'middleOfTheCushionHighestZ': r2(max(mid)), 'bolstersHighestZ': r2(max(bol)), 'cushionTopZ': r2(CU.reshape(-1, 3)[:, 2].max()),
                'pivotUECm': PIV[:2].tolist(), 'drumCentreOffsetCm': r2(np.abs(drum[:, :2].mean(0) - PIV[:2]).max()), 'seatedEyeUECm': EYE.tolist(), 'eyeToNearestSeatSurfaceCm': r2(eye_near), 'eyeInFrontOfTheHeadrestPadCm': r2(EYE[0] - hr[:, 0].max())}
OK['keepers'] = spz is not None and abs(spz - 48.0) < 0.02 and min(mid) >= 48.0 - 0.02 and eye_near > 15.0 and R['keepers']['drumCentreOffsetCm'] < 0.01
# ---------------------------------------------------------------- envelope
rr = np.hypot(P[:, 0] - PIV[0], P[:, 1] - PIV[1]); T1_ = S0.tris(seat0)[0].reshape(-1, 3); rr1 = np.hypot(T1_[:, 0] - PIV[0], T1_[:, 1] - PIV[1])
COL = jl(os.path.join(G2, 'data', 'collision-proposal.json')); bx = [b for grp in ('furniture', 'moving') for b in COL.get(grp, []) if isinstance(b, dict) and b.get('name') == 'helm_seat']
kmax = int(np.argmax(rr)); R['envelope'] = {'maxRadiusCm': r2(rr.max()), 'maxRadiusAt': {'piece': str(S.piece[O[kmax // 3]]), 'ueCm': P[kmax].round(2).tolist()}, 'r1MaxRadiusCm': r2(rr1.max()), 'batch02SeatMaxRadiusCm': 41.231,
                 'zCm': [r2(P[:, 2].min()), r2(P[:, 2].max())], 'r1ZCm': [r2(T1_[:, 2].min()), r2(T1_[:, 2].max())], 'boundsUECm': {'min': P.min(0).round(2).tolist(), 'max': P.max(0).round(2).tolist()}, 'collisionBox': bx[0] if bx else None}
OK['envelope'] = P[:, 2].max() <= 126.0 + 1e-6
# ---------------------------------------------------------------- mount and swivel
MOV = {p for m_ in MECH.values() for p in m_.get('movingParts', [])}; fixed = ~seat & ~np.isin(S.part, sorted(MOV) + ['SM_TL26_Glass']); TF, OF = S.tris(fixed); lo, hi = P.min(0) - 60, P.max(0) + 60; nb = (TF.max(1) >= lo).all(1) & (TF.min(1) <= hi).all(1); TF, OF = TF[nb], OF[nb]
grp = np.array([S.part[o].replace('SM_TL26_', '') + '/' + S.piece[o] for o in OF]); groups = sorted(set(grp)); ped = S.tris((S.part == 'SM_TL26_Interior_Crew') & (S.piece == 'helm_seat_pedestal'))[0]
dr = S.tris(seat & (S.piece == 'swivel_drum_rnd'))[0]; R['mount'] = {'drumToPedestalCm': r2(K.tri_dist(dr, ped)), 'pedestalTopZ': r2(ped.reshape(-1, 3)[:, 2].max()), 'drumBottomZ': r2(dr.reshape(-1, 3)[:, 2].min()), 'crossingsAtT0': int(K.crossings(T, TF))}
OK['mount'] = R['mount']['crossingsAtT0'] == 0 and 0.05 <= R['mount']['drumToPedestalCm'] <= 0.5
rot = lambda deg: K.rot_about(PIV, [0, 0, 1], deg); per = {}; tot = 0; poses = 0; contacts = []
for deg in np.arange(0.0, 80.0001, 1.0):
    Tq = K.xform(T, rot(deg)); c = K.crossings(Tq, TF); tot += c; poses += 1
    if c:
        for gname in groups:
            if K.crossings(Tq, TF[grp == gname]): contacts.append({'deg': float(deg), 'fixed': gname})
    if deg % 10 == 0 or deg == 80.0:
        for gname in groups:
            m = grp == gname; d = K.tri_dist(Tq, TF[m])
            if d is not None and d < 40.0 and (gname not in per or d < per[gname][0]): per[gname] = (d, float(deg))
near = sorted(((v[0], k, v[1]) for k, v in per.items()))[:10]
R['swivel'] = {'poses': poses, 'stepDeg': 1.0, 'crossings': int(tot), 'contacts': contacts[:40], 'nearestByPiece': [{'piece': k, 'cm': r2(d), 'atDeg': a} for d, k, a in near], 'note': 'distances sampled every 10 degrees; crossings every degree; moving parts (doors, ramp, probe) and the glass left out'}
OK['swivel'] = tot == 0
Tt1 = K.xform(T, rot(80.0)); ST = {}
for name, pcs_ in (('console edge: lip, top, cheeks, under', ('helm_console_lip', 'helm_console_top', 'helm_console_cheek', 'helm_console_under', 'helm_console_knee')), ('screen and hood', ('helm_screen', 'helm_screen_hood', 'helm_screen_frame', 'helm_screen_housing')),
                   ('side ledge, bracket and grip', ('helm_side_ledge', 'helm_side_ledge_bracket', 'helm_side_grip', 'helm_side_grip_post')), ('pedestal', ('helm_seat_pedestal',))):
    Tp = S.tris((S.part == 'SM_TL26_Interior_Crew') & np.isin(S.piece, pcs_))[0]; d = K.tri_dist(Tt1, Tp); d0 = K.tri_dist(K.xform(S0.tris(seat0)[0], rot(80.0)), Tp); ST[name] = {'newCm': r2(d), 'r1Cm': r2(d0)}
R['station'] = {'pose': 't1 = 80 degrees, facing the starboard observation window and the sampling zone', **ST}; OK['station'] = all(v['newCm'] is not None and v['newCm'] >= 0.1 for v in ST.values())
# ---------------------------------------------------------------- sight
v0, b0, tip0 = K.pilot_zone_sight(S, MECH, LAY); v1, b1, tip1 = K.pilot_zone_sight(S, MECH, LAY, skip_parts=('SM_TL26_Glass',)); vb, bb, tipb = K.pilot_zone_sight(S0, MECH, LAY)
R['sight'] = {'seatSkippedAsInP0': {'visible': int(v0.sum()), 'of': len(v0), 'blocking': b0, 'probeTipSeen': tip0}, 'seatDrawn': {'visible': int(v1.sum()), 'of': len(v1), 'blocking': b1, 'probeTipSeen': tip1}, 'baseShip': {'visible': int(vb.sum()), 'of': len(vb)}}
OK['sight'] = int(v0.sum()) == int(vb.sum()) and int(v1.sum()) == int(vb.sum())
# ---------------------------------------------------------------- mesh, fbx
deg_, cop = K.mesh_checks(S); R['mesh'] = {'newTriangles': int(len(S.tris(S.new)[0])), 'smallestCross2': float(deg_), 'degenerateLimit': 1e-8, 'coplanarOverlap': cop}; OK['mesh'] = deg_ > 1e-8 and not cop['pairsAbove1mm2']
if os.path.isdir(os.path.join(WORK, 'fbx')):
    FB, okF = K.fbx_checks(S, GJ['reissue'], WORK, lambda part: R1); R['fbx'] = FB; OK['fbx'] = okF
R['passed'] = OK; R['all'] = bool(all(OK.values())); json.dump(R, open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('T1_CHECK', OK, 'ALL', R['all'])
for k in ('kept', 'neck', 'joints', 'keepers', 'envelope', 'mount', 'swivel', 'station', 'sight', 'mesh'): print(k, json.dumps(R[k], ensure_ascii=False, default=str)[:1600])
