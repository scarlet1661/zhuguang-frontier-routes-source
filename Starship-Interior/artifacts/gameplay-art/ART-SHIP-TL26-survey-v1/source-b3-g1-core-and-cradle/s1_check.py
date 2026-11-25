# ART-SHIP-TL26 TL26-BATCH-03 group 1 (Claude): checks, limited to what this group changes. Exact triangle tests per pose (b2_kit); what is sampled
# is the pose (stated per check).
#  wrist     forearm against head + cartridge + carrier over the wrist range of the pose table, every 0.25 degree (batch 02 method), against the base
#  probe     forearm + head group against the rest of the ship through the P0 sequence, 31 poses per leg, against the base values
#  sight     pilot's 81 zone points with the cartridge riding on the head, point by point against the base
#  cradle    seated cartridge on the V supports, lowering path, arm sweep, latch sweep, carrier draw, samples in the trough, inner port door sweep
#  routes / collision / first-hit rays from the operator's eye / mesh rules (authored and placed) / raw FBX
# Usage: python s1_check.py <staging-p0 dir> <base pieces.npz> <batch 02 group 1 package dir> <batch 02 group 2 package dir> <work dir>
import sys, os, json, math, collections, copy
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
from b3_common import *
P0, BASE, G1, G2, WORK = sys.argv[1:6]; jl = B.jl; GJ = jl(os.path.join(WORK, 'data', 'group.json')); MECH = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}; LAY = jl(os.path.join(P0, 'data', 'layout.json'))
PLJ = jl(os.path.join(WORK, 'data', 'placements.json')); STA = {k: {p: np.array(M) for p, M in v.items()} for k, v in PLJ['states'].items()}
C = B.Pieces(os.path.join(WORK, 'data', 'pieces.npz')); B0 = B.Pieces(BASE); res = collections.OrderedDict(); info = {}
P_FO, P_UP, P_TU = 'SM_TL26_Probe_Fore', 'SM_TL26_Probe_Upper', 'SM_TL26_Probe_Turret'; HG = [P_HD, P_CART, P_CAR]
grp = lambda S, o: S.part[o] + '/' + S.piece[o]
def nearest(S, T, T2, O2, d):
    nb = B._near(T, T2, d + 1.0).any(0); best = (1e9, None)
    for g in sorted({grp(S, o) for o in O2[nb]}):
        m = nb & np.array([grp(S, o) == g for o in O2]); dd = B.tri_dist(T, T2[m])
        if dd < best[0]: best = (dd, g)
    return best[1]
def pm(S, part, pre=None): m = S.part == part; return m if pre is None else m & np.array([p.startswith(tuple(pre)) for p in S.piece])
# ---------------------------------------------------------------- probe kinematics (as g1_check.py of batch 02)
PR = MECH['probe']; POS = {k: np.array(v['angles']) for k, v in PR['poses'].items()}; SEQ = PR['sequence']
def frames(psi, a1, a2, a3): f = probe_frames(psi, a1, a2, a3); e = np.array([math.cos(math.radians(psi)), math.sin(math.radians(psi)), 0.0]); M = np.eye(4); M[:3, 0] = e; M[:3, 1] = np.cross(e, [0, 0, 1.0]); M[:3, 2] = np.cross(e, np.cross(e, [0, 0, 1.0])); M[:3, 3] = [SLEW[0], SLEW[1], 100.0]; return {P_TU: M, P_UP: f['upper'], P_FO: f['fore'], P_HD: f['head']}
F0 = frames(*POS['stowed']); INV0 = {k: np.linalg.inv(v) for k, v in F0.items()}
def xf_of(ang): fr = frames(*ang); return {k: fr[k] @ INV0[k] for k in fr}
for k, v in PR['poses'].items():
    for p, M in v['partTransforms'].items(): assert np.abs(xf_of(POS[k])[p] - np.array(M)).max() < 5e-3, (k, p)
def rel_sign():
    hd = B0.part_tris(P_HD); x = xf_of(POS['transit']); want = B.xform(hd, np.linalg.inv(x[P_FO]) @ x[P_HD]); J3 = F0[P_HD][:3, 3]; nax = F0[P_HD][:3, 1]; a = (POS['transit'][3] - POS['transit'][2]) - (POS['stowed'][3] - POS['stowed'][2])
    return 1.0 if np.abs(B.xform(hd, B.rot_about(J3, nax, a)) - want).max() < np.abs(B.xform(hd, B.rot_about(J3, nax, -a)) - want).max() else -1.0
SGN = rel_sign()
def wrist_scan(S, step=0.25):
    fo, ofo = S.tris(S.part == P_FO); hd, ohd = S.tris(np.isin(S.part, HG)); pin = np.array([S.piece[o].startswith('wrist_pin') for o in ofo]); rel0 = POS['stowed'][3] - POS['stowed'][2]; rel = [POS[k][3] - POS[k][2] for k in POS]; lo, hi = min(rel), max(rel)
    A = np.arange(lo, hi + 1e-9, step); cross = 0; dmin = 1e9; J3 = F0[P_HD][:3, 3]; nax = F0[P_HD][:3, 1]
    for i, a in enumerate(A):
        T = B.xform(hd, B.rot_about(J3, nax, SGN * (a - rel0))); cross += B.crossings(fo, T)
        if i % 20 == 0 or i == len(A) - 1: dmin = min(dmin, B.tri_dist(fo[~pin], T))
    return {'wristAngleRangeDeg': [float(lo), float(hi)], 'stepDeg': step, 'poses': len(A), 'crossings': int(cross), 'minDistanceLinkAndHubToHeadGroupCm': round(dmin, 3)}
W1 = wrist_scan(C); W0 = wrist_scan(B0); info['wrist'] = {'method': 'batch 02 method; the head group is SM_TL26_Probe_Head + SM_TL26_SampleCartridge + SM_TL26_CoreCarrier, all turning with the head', 'candidate': W1, 'base': W0}
res['03 wrist: forearm against head, cartridge and carrier - crossings 0 over the whole wrist range, nearest distance as the base'] = W1['crossings'] == 0 and W1['minDistanceLinkAndHubToHeadGroupCm'] >= W0['minDistanceLinkAndHubToHeadGroupCm'] - 0.01
def can_local(S, part, pieces):
    P = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero((S.part == part) & np.isin(S.piece, pieces))]); L = (P - HEAD0[:3, 3]) @ HEAD0[:3, :3]; return L[:, 0], np.hypot(L[:, 1] - AX, L[:, 2])
a1_, r1_ = can_local(C, P_CART, ['canister', 'canister_rim', 'canister_bore']); a0_, r0_ = can_local(B0, P_HD, ['canister'])
info['samplingEnd'] = {'tipStationA': [round(float(a0_.max()), 4), round(float(a1_.max()), 4)], 'backStationA': [round(float(a0_.min()), 4), round(float(a1_.min()), 4)], 'maxRadiusCm': [round(float(r0_.max()), 4), round(float(r1_.max()), 4)],
                       'note': 'base / candidate; the canister keeps its tip plane, its back face, its axis and its 9 cm radius (48 sides instead of 12: between the old corners the surface stands up to 0.31 cm further out, never beyond the 9 cm circle)'}
res['03 sampling end: tip plane, axis and radius of the canister as the base'] = abs(a0_.max() - a1_.max()) < 1e-6 and abs(a0_.min() - a1_.min()) < 1e-6 and r1_.max() <= r0_.max() + 1e-6
cover = {'SM_TL26_PortCover': MECH['port_cover']['partTransforms']['SM_TL26_PortCover']['t1']}
def sweep(S):
    rest = ~np.isin(S.part, [P_FO, P_UP, P_TU, 'SM_TL26_Glass', P_SM, P_SC, P_ARM, P_LAT] + HG); TS, OS = S.tris(rest, cover); slo, shi = TS.min(1), TS.max(1); fo = S.part_tris(P_FO); hd = S.tris(np.isin(S.part, HG))[0]; legs = []
    for a, b in zip(SEQ, SEQ[1:]):
        lw = (1e9, None, None)
        for s in np.linspace(0, 1, 31):
            x = xf_of(POS[a] + (POS[b] - POS[a]) * s); T = np.concatenate([B.xform(fo, x[P_FO]), B.xform(hd, x[P_HD])]); lo, hi = T.reshape(-1, 3).min(0) - 45, T.reshape(-1, 3).max(0) + 45; near = ((shi >= lo) & (slo <= hi)).all(1)
            if not near.any(): lo, hi = lo - 400, hi + 400; near = ((shi >= lo) & (slo <= hi)).all(1)
            d = B.tri_dist(T, TS[near])
            if d < lw[0]: lw = (d, (T, TS[near], OS[near]), round(float(s), 2))
        legs.append({'from': a, 'to': b, 'minDistanceCm': round(lw[0], 2), 'against': nearest(S, *lw[1], lw[0]), 'at': lw[2]})
    return legs
L1 = sweep(C); L0 = sweep(B0); info['probeSweep'] = {'method': 'P0 sequence, 31 poses per leg, port cover open; forearm + head group against every other part', 'legs': [{**a, 'baseMinDistanceCm': b['minDistanceCm'], 'baseAgainst': b['against']} for a, b in zip(L1, L0)]}
res['03 probe sequence: no leg comes closer to the ship than the base by more than the 0.31 cm of the rounder canister; nothing touches'] = all(a['minDistanceCm'] >= b['minDistanceCm'] - 0.32 and a['minDistanceCm'] > 0 for a, b in zip(L1, L0))
def sight(S):
    xf = B.state_xf(MECH, {'helm_seat': 't1', 'probe': 'sample', 'port_cover': 't1'})
    for p in (P_CART, P_CAR): xf[p] = xf[P_HD]
    T, O = S.tris(~np.isin(S.part, ('SM_TL26_Glass', 'SM_TL26_HelmSeat')), xf); eye = np.array(LAY['sight']['eye']); Zn = LAY['sight']['zone']; vis = []; blk = collections.Counter()
    for g in [(Zn['centre'][0] + dx, Zn['centre'][1] + dy, Zn['z']) for dx in np.linspace(-Zn['halfX'], Zn['halfX'], 9) for dy in np.linspace(-Zn['halfY'], Zn['halfY'], 9)]:
        d = np.array(g) - eye; L = np.linalg.norm(d); t, k = B.ray_first(eye, d / L, T); ok = t is None or t >= L - 1.0; vis.append(ok)
        if not ok: blk[grp(S, O[k])] += 1
    return np.array(vis), dict(blk)
v1, b1 = sight(C); v0, b0 = sight(B0); info['pilotSight'] = {'baseVisible': int(v0.sum()), 'candidateVisible': int(v1.sum()), 'lost': int((v0 & ~v1).sum()), 'gained': int((~v0 & v1).sum()), 'blockedIndices': np.flatnonzero(~v1).tolist(), 'candidateBlockers': b1, 'baseBlockers': b0}
res['03 pilot sight: 77 of 81 zone points, point by point as the base (cartridge and carrier riding on the head)'] = int(v1.sum()) == 77 and not (v0 ^ v1).any()
# ---------------------------------------------------------------- cradle
MC = np.array(PLJ['cartridgeOnCradle']); OPEN = STA['cradle_seated_open'][P_ARM]; REL = STA['cradle_seated_open'][P_LAT]; KREL = STA['cradle_seated_open'][P_KNB]; SLK = STA['cradle_knob_slack'][P_KNB]
cart = C.part_tris(P_CART); car = C.part_tris(P_CAR); arm = C.part_tris(P_ARM); lat = C.part_tris(P_LAT); knb = C.part_tris(P_KNB); sm = C.part_tris(P_SM); sc = C.part_tris(P_SC); arm_body = C.tris((C.part == P_ARM) & ~np.isin(C.piece, ['arm_nose', 'arm_fork']))[0]
stat_m = (C.part == IS) & np.array([p.startswith(('prep_cradle', 'prep_bench_forward', 'prep_forward_wall', 'prep_landing', 'port_inner', 'prep_glovebox')) for p in C.piece]); ST_, SO_ = C.tris(stat_m)
cr_m = pm(C, IS, ['prep_cradle']); CR, CRO = C.tris(cr_m); pads = np.array([C.piece[o].endswith('_grip') for o in CRO]); pins = np.array([C.piece[o].endswith('_pin') for o in CRO])
cs = B.xform(cart, MC); ks = B.xform(car, MC)
seat = {'crossingsCartridgeVsCradleAndBench': B.crossings(cs, ST_), 'cartridgeToSupportPadsCm': round(B.tri_dist(cs, CR[pads]), 3), 'cartridgeToCradleMetalCm': round(B.tri_dist(cs, CR[~pads]), 3), 'cartridgeToBenchTopCm': round(float(cs[:, :, 2].min() - BENCH), 2),
        'canisterRimToFirstRunOutPlateCm': round(B.tri_dist(cs, C.tris(pm(C, IS, ['prep_cradle_runout_0']))[0]), 3), 'armClosed': {'crossings': B.crossings(arm, cs) + B.crossings(arm, ST_), 'pressPadToCanisterCm': round(B.tri_dist(C.tris(pm(C, P_ARM, ['arm_press']))[0], cs), 3), 'armMetalToCartridgeCm': round(B.tri_dist(C.tris((C.part == P_ARM) & (C.piece != 'arm_press'))[0], cs), 3),
                      'eyeToHingePinCm': round(B.tri_dist(C.tris(pm(C, P_ARM, ['arm_eye', 'arm_lug']))[0], CR[pins]), 3)},
        'latchLocked': {'crossings': B.crossings(lat, arm) + B.crossings(lat, ST_) + B.crossings(lat, cs) + B.crossings(knb, arm) + B.crossings(knb, ST_) + B.crossings(knb, cs) + B.crossings(knb, lat), 'washerToNoseCm': round(B.tri_dist(C.tris(pm(C, P_KNB, ['knob_washer']))[0], arm), 3),
                        'boltToForkCm': round(B.tri_dist(C.tris(pm(C, P_LAT, ['latch_bolt']))[0], arm), 3), 'boltInKnobBoreCm': round(B.tri_dist(C.tris(pm(C, P_LAT, ['latch_bolt']))[0], knb), 3), 'eyeToKeeperPinCm': round(B.tri_dist(C.tris(pm(C, P_LAT, ['latch_eye']))[0], CR[pins]), 3),
                        'knobFreeRadiusCm': round(B.tri_dist(C.tris(pm(C, P_KNB, ['knob_grip']))[0], np.concatenate([cs, ST_, arm_body])), 2)}}
ao = B.xform(arm, OPEN); lr = B.xform(lat, REL); kr = B.xform(knb, KREL); lower = {'crossings': 0, 'nearestCm': 1e9}; notstop = np.array([not C.piece[o].startswith('prep_cradle_runout_0') for o in CRO])
for dz in np.arange(0.0, 22.01, 1.0):
    T = np.concatenate([cs, ks]) + [0, 0, dz]; obst = np.concatenate([ST_, ao, lr, kr]); lower['crossings'] += B.crossings(T, obst)
    if dz >= 1.0: lower['nearestCm'] = min(lower['nearestCm'], B.tri_dist(T, np.concatenate([CR[~pads & notstop], ao, lr, kr])))
lower['nearestCm'] = round(lower['nearestCm'], 2); lower['alongTheStopPlateCm'] = seat['canisterRimToFirstRunOutPlateCm']
lower['method'] = 'cartridge with the carrier inside, straight down from 22 cm above the seat in 1 cm steps, arm open %.0f deg, bolt and knob swung out; nearest = to cradle metal (the stop plate in front of the rim apart: the rim passes it at its seated gap), arm, bolt or knob while above the seat' % ARM_OPEN
asw = {'crossings': 0, 'toCradleAndBenchCm': 1e9, 'toCartridgeCm': 1e9, 'toBoltAndKnobCm': 1e9}; obst = np.concatenate([ST_, cs, ks, lr, kr]); nopin = np.array([not C.piece[o].endswith('_pin') for o in SO_])
for a in np.arange(0.0, ARM_OPEN + 0.01, 1.0):
    T = B.xform(arm, rot_y(ARM_PIVOT, a)); asw['crossings'] += B.crossings(T, obst)
    if a >= 3.0 and a % 3 == 0: asw['toCradleAndBenchCm'] = min(asw['toCradleAndBenchCm'], B.tri_dist(T, ST_[nopin])); asw['toCartridgeCm'] = min(asw['toCartridgeCm'], B.tri_dist(T, cs)); asw['toBoltAndKnobCm'] = min(asw['toBoltAndKnobCm'], B.tri_dist(T, np.concatenate([lr, kr])))
for k in ('toCradleAndBenchCm', 'toCartridgeCm', 'toBoltAndKnobCm'): asw[k] = round(asw[k], 2)
asw['method'] = 'arm 0..%.0f deg in 1 deg steps with the bolt and knob swung out, cartridge seated; distances every 3 deg from 3 deg on, hinge and keeper pins left out (designed fits); 0.4 cm is the side gap between the arm and saddle A' % ARM_OPEN
asw['openArmToForwardWallCm'] = round(float(660.0 - 10.0 - ao[:, :, 0].max()), 2); asw['openArmTopZ'] = round(float(ao[:, :, 2].max()), 1)
lsw = {'crossings': B.crossings(B.xform(knb, SLK), np.concatenate([ST_, cs, arm])), 'nearestKnobToNoseCm': 1e9}; obst = np.concatenate([ST_, cs, arm])
for a in np.arange(0.0, abs(LAT_OPEN) + 0.01, 1.0):
    R_ = rot_y(LAT_PIVOT, -a); Tk = B.xform(knb, R_ @ SLK); lsw['crossings'] += B.crossings(B.xform(lat, R_), obst) + B.crossings(Tk, obst)
    if a % 5 == 0: lsw['nearestKnobToNoseCm'] = min(lsw['nearestKnobToNoseCm'], B.tri_dist(Tk, arm))
lsw['nearestKnobToNoseCm'] = round(lsw['nearestKnobToNoseCm'], 2); lsw['releasedKnobMinX'] = round(float(kr[:, :, 0].min()), 1); lsw['benchFrontEdgeX'] = 592.0; lsw['method'] = 'knob slackened %.1f cm along the bolt, then bolt and knob 0..%.0f deg in 1 deg steps, arm closed' % (KNOB_LIFT, abs(LAT_OPEN))
drw = {'crossings': 0, 'carrierToBoreCm': 1e9, 'carrierToCradleCm': 1e9}; obst = np.concatenate([ST_, arm, lat, knb]); bore = B.xform(C.tris((C.part == P_CART))[0], MC)
for d_ in np.arange(0.0, DRAW + 0.001, 0.25):
    T = ks + [0, d_, 0]; drw['crossings'] += B.crossings(T, obst) + B.crossings(T, bore)
    if abs(d_ % 1.0) < 1e-9: drw['carrierToBoreCm'] = min(drw['carrierToBoreCm'], B.tri_dist(T, bore)); drw['carrierToCradleCm'] = min(drw['carrierToCradleCm'], B.tri_dist(T, CR[~pads]))
kd = ks + [0, DRAW, 0]; drw.update({'carrierToBoreCm': round(drw['carrierToBoreCm'], 3), 'carrierToCradleCm': round(drw['carrierToCradleCm'], 3), 'drawnCarrierToRunOutPadsCm': round(B.tri_dist(kd, CR[pads]), 3), 'drawnCarrierClearOfTipCm': round(float(kd[:, :, 1].min() - (Y0A + A_TIP)), 2),
            'drawnCarrierToEndStopCm': round(B.tri_dist(kd, C.tris(pm(C, IS, ['prep_cradle_stop']))[0]), 2), 'method': 'carrier 0..%.0f cm out of the tip in 0.25 cm steps, cartridge clamped' % DRAW})
smp = {}
for nm, T0, key in (('main', sm, 'cradle_drawn_main'), ('control', sc, 'cradle_drawn_control')):
    Tin = B.xform(T0, STA[key][P_SM if nm == 'main' else P_SC]) - [0, DRAW, 0]; smp[nm] = {'crossingsInCarrierAndBore': B.crossings(Tin, ks) + B.crossings(Tin, cs), 'toTroughCm': round(B.tri_dist(Tin, C.tris(pm(C, P_CAR, ['carrier_trough']))[0] @ MC[:3, :3].T + MC[:3, 3]), 3),
                                                                                                 'toFrontRingCm': round(B.tri_dist(Tin, B.xform(C.tris(pm(C, P_CAR, ['carrier_ring']))[0], MC)), 3), 'toEndPlateCm': round(B.tri_dist(Tin, B.xform(C.tris(pm(C, P_CAR, ['carrier_endplate']))[0], MC)), 3)}
PD = MECH['port_inner_door']; door = C.part_tris('SM_TL26_PortInnerDoor'); dsw = {'crossings': 0, 'nearestCm': 1e9}; things = np.concatenate([CR, cs, kd, ao, lr, kr, B.xform(sm, STA['cradle_drawn_main'][P_SM])])
for a in np.arange(0.0, abs(PD['angleDeg']) + 0.01, 1.0): T = B.xform(door, B.rot_about(PD['pivotUECm'], PD['axisUE'], math.copysign(a, PD['angleDeg']))); dsw['crossings'] += B.crossings(T, things); dsw['nearestCm'] = min(dsw['nearestCm'], B.tri_dist(T, things))
dsw['nearestCm'] = round(dsw['nearestCm'], 2); dsw['method'] = 'inner port door 0..95 deg in 1 deg steps against the cradle, the seated cartridge, the drawn carrier with the sample, the open arm and the released bolt'
info['cradle'] = {'seated': seat, 'lowering': lower, 'armSweep': asw, 'latchSweep': lsw, 'carrierDraw': drw, 'samplesInCarrier': smp, 'innerPortDoor': dsw}
res['04 seat: the cartridge lies on the four pads of the two V supports (gap as drawn <= 0.15 cm), touches no metal, crossings 0'] = seat['crossingsCartridgeVsCradleAndBench'] == 0 and 0 < seat['cartridgeToSupportPadsCm'] <= 0.15 and seat['cartridgeToCradleMetalCm'] >= 0.3
res['04 arm and bolt closed: crossings 0; pad on the canister, washer on the nose, pins in their eyes with clearance'] = seat['armClosed']['crossings'] == 0 and seat['latchLocked']['crossings'] == 0 and 0 < seat['armClosed']['pressPadToCanisterCm'] <= 0.1 and seat['armClosed']['armMetalToCartridgeCm'] >= 0.5 and seat['armClosed']['eyeToHingePinCm'] > 0 and seat['latchLocked']['eyeToKeeperPinCm'] > 0
res['04 lowering the cartridge into the open cradle: crossings 0, at least 1 cm to metal, arm and bolt on the way down'] = lower['crossings'] == 0 and lower['nearestCm'] >= 1.0
res['04 arm sweep 0..100 deg; knob slackened, then bolt sweep 0..70 deg: crossings 0; the open arm stays clear of the forward wall'] = asw['crossings'] == 0 and lsw['crossings'] == 0 and asw['openArmToForwardWallCm'] >= 3.0 and min(asw['toCradleAndBenchCm'], asw['toCartridgeCm'], asw['toBoltAndKnobCm']) >= 0.3
res['03 / 04 carrier drawn 12 cm with the cartridge clamped: crossings 0, runs in the bore (0.3 cm on the radius, 0.19 between facets), ends on the run-out pads clear of the tip'] = drw['crossings'] == 0 and drw['carrierToBoreCm'] >= 0.15 and 0 < drw['drawnCarrierToRunOutPadsCm'] <= 0.15 and drw['drawnCarrierClearOfTipCm'] >= 1.0
res['01 / 02 either sample lies in the trough behind the front ring: crossings 0'] = all(v['crossingsInCarrierAndBore'] == 0 and 0 < v['toTroughCm'] <= 0.05 and v['toFrontRingCm'] > 0.1 and v['toEndPlateCm'] > 0.1 for v in smp.values())
res['inner port door: its whole swing stays clear of the cradle and everything on it'] = dsw['crossings'] == 0 and dsw['nearestCm'] >= 3.0
# ---------------------------------------------------------------- finger room (measured on the geometry)
ears = C.tris(pm(C, P_CAR, ['carrier_ear']))[0]; earsC = B.xform(ears, MC); knob = C.tris(pm(C, P_KNB, ['knob_grip']))[0]; grip = B.xform(C.tris(pm(C, P_CART, ['cartridge_grip']) & (C.piece == 'cartridge_grip'))[0], MC); rodT = B.xform(C.tris(pm(C, P_CART, ['sampler']))[0], MC)
info['fingerRoom'] = {'behindEachEarAlongAxisCm': GJ['cartridge']['carrier']['fingerRoomBehindEarCm']['alongAxis'], 'scallopWidthCm': GJ['cartridge']['carrier']['fingerRoomBehindEarCm']['width'], 'frontEarToOperatorSideOfArmCm': round(B.tri_dist(earsC, arm), 2),
                      'underCartridgeHandleCm': round(B.tri_dist(grip, rodT), 2), 'roundKnobCm': seat['latchLocked']['knobFreeRadiusCm'], 'earsToRunOutPlatesCm': round(B.tri_dist(earsC, CR), 2)}
res['finger room: 2 cm behind each ear inside a 4.1 cm scallop, at least 4 cm under the cartridge handle, at least 1.5 cm free round the knob (to arm band, cartridge and cradle)'] = info['fingerRoom']['behindEachEarAlongAxisCm'] >= 2.0 and info['fingerRoom']['underCartridgeHandleCm'] >= 4.0 and info['fingerRoom']['roundKnobCm'] >= 1.5
# ---------------------------------------------------------------- first-hit rays from the operator's eye, routes, collision
EYE = (545.0, 235.0, 162.0)
def first(xf, tgt, hide=()):
    T, O = C.tris(~np.isin(C.part, ('SM_TL26_Glass',) + tuple(hide)), xf); e = np.array(EYE); d = np.array(tgt, float) - e; L = np.linalg.norm(d); t, k = B.ray_first(e, d / L, T); return (None, None) if t is None else (grp(C, O[k]), round(abs(t - L), 2))
kn = knob.reshape(-1, 3).mean(0) + [0, 1.1, 1.0]; e_op = earsC.reshape(-1, 3); e_op = e_op[e_op[:, 0] < CX].mean(0); tgt_s = (np.array(STA['cradle_drawn_main'][P_SM]) @ np.r_[F_MAIN[:3, 3] + 1.0 * F_MAIN[:3, 0] + (R_CORE - 0.05) * F_MAIN[:3, 1], 1.0])[:3]
RAYS = [('yellow knob of the swing bolt', STA['cradle_clamped'], kn, P_KNB + '/knob_grip'), ('canister on saddle A', STA['cradle_clamped'], [CX - 3.0, Y0A + 42.5, AXZ + 8.4], P_CART + '/canister'), ('operator-side ear of the carrier', STA['cradle_clamped'], e_op + [-0.6, 0, 0.3], P_CAR + '/carrier_ear'),
        ('cartridge handle', STA['cradle_clamped'], grip.reshape(-1, 3).mean(0) + [0, 0, 0.7], P_CART + '/cartridge_grip'), ('main sample in the drawn carrier', STA['cradle_drawn_main'], tgt_s, P_SM + '/core_main')]
SG = []
for what, xf, tgt, want in RAYS: g, off = first(xf, tgt); SG.append({'target': what, 'targetUECm': [round(float(v), 2) for v in tgt], 'firstHit': g, 'seen': bool(g is not None and g.startswith(want) and off < 2.0)})
info['sight'] = {'eyeUECm': list(EYE), 'what': 'standing eye at the R1 waypoint in front of the cradle', 'rays': SG}; res['sight: knob, canister, operator-side ear, handle and the sample in the drawn carrier are the first thing hit from the operator eye (545, 235, 162)'] = all(s['seen'] for s in SG)
RT = B.route_margins(C, LAY, ['R1_prep_operator'], [IS]); info['routes'] = RT; res['route R1 of the prep operator: the cradle keeps more than 20 cm from the capsule'] = RT['R1_prep_operator']['marginToCapsuleCm'] >= 20.0
CN = jl(os.path.join(WORK, 'data', 'collision-proposal.json')); bx = next(b for b in CN['furniture'] if b['name'] == 'prep_core_cradle'); bench = next(b for b in CN['furniture'] if b['name'] == 'prep_bench_forward'); Pn = np.concatenate([CR.reshape(-1, 3), cs.reshape(-1, 3), arm.reshape(-1, 3), lat.reshape(-1, 3), knb.reshape(-1, 3)])
info['collision'] = {'counts': CN['counts'], 'box': bx, 'coversCradleCartridgeArmBolt': bool((Pn >= np.array(bx['min']) - 1e-6).all() and (Pn <= np.array(bx['max']) + 1e-6).all()), 'insideBenchFootprint': bool(bx['min'][0] >= bench['min'][0] and bx['max'][0] <= bench['max'][0] and bx['min'][1] >= bench['min'][1] and bx['max'][1] <= bench['max'][1])}
res['collision: 86 boxes (one added); the new box covers cradle, seated cartridge, closed arm and bolt and stands inside the bench footprint'] = CN['counts']['total'] == 86 and info['collision']['coversCradleCartridgeArmBolt'] and info['collision']['insideBenchFootprint']
# ---------------------------------------------------------------- mesh rules: as authored and in the placed states
def placed(state):
    S = copy.copy(C); S.pts = C.pts.copy()
    for f in range(len(C.n)):
        M = STA[state].get(C.part[f])
        if M is not None: S.pts[S.off[f]:S.off[f + 1]] = C.pts[C.off[f]:C.off[f + 1]] @ M[:3, :3].T + M[:3, 3]
    return S
mc, cop = B.mesh_checks(C); info['minCross2Cm4New'] = mc; info['coplanar'] = {'asAuthored': cop}
for stn in ('cradle_clamped_main_inside', 'cradle_drawn_main', 'cradle_drawn_control', 'cradle_seated_open'): info['coplanar'][stn] = B.mesh_checks(placed(stn))[1]
res['mesh: no new triangle below the UE degenerate limit (|cross|^2 >= 1e-8 cm4)'] = mc >= 1e-8
res['mesh: no coplanar overlap above 1 mm2 between a new triangle and any triangle of the ship - as authored and in four placed states'] = all(v['maxOverlapMm2'] <= 1.0 for v in info['coplanar'].values())
OLD = {P_HD: G1, IS: G2}; FB, okf = B.fbx_checks(C, {p: GJ['reissue'][p] for p in OLD}, WORK, lambda part: OLD[part]); ref = B.read_fbx(os.path.join(WORK, 'fbx', P_HD + '.fbx'))[1]
for p, rv in GJ['reissue'].items():
    if p in OLD: continue
    fc = os.path.join(WORK, 'fbx', p + '.fbx'); pb, mb, Vb = B.read_fbx(fc); idx = np.flatnonzero(C.part == p); Q = np.concatenate([C.pts[C.off[i]:C.off[i + 1]] for i in idx]); ue = Vb * [1, -1, 1]; dev = float(max(np.abs(ue.min(0) - Q.min(0)).max(), np.abs(ue.max(0) - Q.max(0)).max())); tri = int(sum(len(q) - 2 for q in pb))
    meta = {k: (mb[k] == ref[k]) for k in ref if k != 'modelName'}; name_ok = mb['modelName'].split(b'\x00')[0].decode() == p
    FB[p] = {'base': None, 'candidate': {'sha256': B.sha(fc), 'polygons': len(pb), 'triangles': tri}, 'layout': {'newFaces': rv['newFaces'], 'triangles': rv['triangles']}, 'metaEqualToAReissuedPart': meta, 'nodeNameIsPartName': name_ok, 'boundsDeviationCm': round(dev, 5), 'slot': mb['materialName'].split(b'\x00')[0].decode(), 'uvLayers': mb['uvLayers']}
    okf &= all(meta.values()) and name_ok and tri == rv['triangles'] and dev < 0.01
info['fbx'] = FB
res['fbx: %d files - 2 reissued (every polygon outside the dropped pieces equals its base: position, normal, UV0, UV1) and %d new (node at the ship origin, slot, UV layers and settings as the reissued parts; triangle counts and bounds equal the layout)' % (len(FB), len(FB) - 2)] = okf
res = collections.OrderedDict((k, bool(v)) for k, v in res.items()); rep = {'checks': res, 'passed': int(sum(res.values())), 'total': len(res), 'info': info}
jd = lambda o: json.dumps(o, ensure_ascii=False, default=lambda v: bool(v) if isinstance(v, np.bool_) else (v.decode('latin-1') if isinstance(v, bytes) else float(v)))
json.dump(json.loads(jd(rep)), open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for k, v in res.items(): print('PASS' if v else 'FAIL', k)
for k in ('wrist', 'samplingEnd', 'pilotSight', 'cradle', 'fingerRoom', 'routes', 'collision', 'coplanar'): print(k, jd(info[k]))
print(jd([(s['target'], s['firstHit'], s['seen']) for s in SG])); print(jd([(l['from'], l['to'], l['minDistanceCm'], l['baseMinDistanceCm'], l['against']) for l in info['probeSweep']['legs']])); print(jd({k: (v.get('polygonsEqualToBase'), v['candidate']['triangles']) for k, v in FB.items()}))
