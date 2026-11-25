# ART-SHIP-TL26 TL26-BATCH-02 group 3 (Claude): checks. Exact triangle tests per pose (b2_kit); the pose is sampled where stated.
#  neck       the four leaves at every 1 cm of their 51 cm slide against the rest of the ship: crossings 0 (base: through the tunnel wall), distance
#  platform   the whole probe arm (turret, upper, forearm, head) against the new platform pieces through the P0 sequence; service door against them
#  envelopes  sensor height and footprint, nozzle / radiator / aft thruster envelopes inside those of the base (stern silhouette kept)
#  sight      pilot's 81 zone points point by point; first-hit rays from the P0 whole-ship cameras and from near eyes
#  routes, collision boxes, mesh rules, raw FBX against the base files
# Usage: python g3_check.py <staging-p0 dir> <base pieces.npz> <group 1 package dir> <work dir>
import sys, os, json, math, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
P0, BASE, G1, WORK = sys.argv[1:5]; jl = B.jl; GJ = jl(os.path.join(WORK, 'data', 'group.json')); MECH = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}; LAY = jl(os.path.join(P0, 'data', 'layout.json'))
C = B.Pieces(os.path.join(WORK, 'data', 'pieces.npz')); B0 = B.Pieces(BASE); res = collections.OrderedDict(); info = {}; NK, PLT, HS, HC = 'SM_TL26_Neck', 'SM_TL26_ServicePlatform', 'SM_TL26_Hull_Sample', 'SM_TL26_Hull_Crew'
grp = lambda S, o: S.part[o] + '/' + S.piece[o]
def nearest_group(S, T, T2, O2, d):
    nb = B._near(T, T2, d + 1.0).any(0); best = (1e9, None)
    for g in sorted({grp(S, o) for o in O2[nb]}):
        m = nb & np.array([grp(S, o) == g for o in O2]); dd = B.tri_dist(T, T2[m])
        if dd < best[0]: best = (dd, g)
    return best[1]
# ---------------------------------------------------------------- 09 neck leaves
LEAVES = {k: v['movingParts'][0] for k, v in MECH.items() if k.startswith('door_neck_')}
def slide(S, mid):
    part = LEAVES[mid]; leaf = S.part_tris(part); sl = np.array(MECH[mid]['slideUECm']); N = int(round(np.linalg.norm(sl))); T2, O2 = S.tris(np.isin(S.part, [NK, HS, HC, 'SM_TL26_Interior_Crew', 'SM_TL26_Interior_Sample']) | (np.isin(S.part, list(LEAVES.values())) & (S.part != part)))
    cross = 0; worst = (1e9, None, None); first = None
    for k in range(N + 1):
        T = leaf + sl * k / N; c = B.crossings(T, T2); cross += c
        if c and first is None: first = k
        lo, hi = T.reshape(-1, 3).min(0) - 15, T.reshape(-1, 3).max(0) + 15; near = ((T2.max(1) >= lo) & (T2.min(1) <= hi)).all(1); d = B.tri_dist(T, T2[near])
        if d < worst[0]: worst = (d, nearest_group(S, T, T2[near], O2[near], d), k)
    return {'slideCm': float(np.linalg.norm(sl)), 'positions': N + 1, 'crossings': int(cross), 'firstCrossingAtCm': first, 'minDistanceCm': round(worst[0], 3), 'against': worst[1], 'atCm': worst[2]}
NKS = {nm: {mid: slide(S, mid) for mid in sorted(LEAVES)} for nm, S in (('candidate', C), ('base', B0))}
info['neckLeaves'] = {'method': 'each leaf at every 1 cm of its P0 slide against both hulls, both interiors, the neck and the other three leaves (closed); exact triangle tests per position', **NKS, 'doorOpeningsUECm': {k: LAY['doors'][k]['opening'] for k in sorted(LEAVES)}}
res['09 neck: the four leaves slide their 51 cm into real pockets without crossing anything (base: through the tunnel side walls), clearance >= 0.15 cm'] = all(v['crossings'] == 0 and v['minDistanceCm'] >= 0.15 for v in NKS['candidate'].values()) and all(v['crossings'] > 0 for v in NKS['base'].values())
tw = lambda S: S.tris((S.part == NK) & (S.piece == 'tunnel_wall'))[0]; a0 = float(np.linalg.norm(np.cross(tw(B0)[:, 1] - tw(B0)[:, 0], tw(B0)[:, 2] - tw(B0)[:, 0]), axis=1).sum() / 2); a1 = float(np.linalg.norm(np.cross(tw(C)[:, 1] - tw(C)[:, 0], tw(C)[:, 2] - tw(C)[:, 0]), axis=1).sum() / 2)
info['neckWalls'] = {'tunnelWallAreaBaseCm2': round(a0, 1), 'tunnelWallAreaCandidateCm2': round(a1, 1), 'slotAreaCm2': round(a0 - a1, 1), 'expectedSlotAreaCm2': round(2 * (5.2 + 4.4) * (tw(C)[:, :, 2].max() - tw(C)[:, :, 2].min()), 1)}
res['09 neck: the side walls keep their outline; only the four leaf slots (5.2 and 4.4 cm wide) are cut out'] = abs((a0 - a1) - info['neckWalls']['expectedSlotAreaCm2']) < 1.0
# ---------------------------------------------------------------- 10 platform: probe arm and service door against the new pieces
PR = MECH['probe']; POS = {k: np.array(v['angles']) for k, v in PR['poses'].items()}; SEQ = PR['sequence']; SLEW = np.array(PR['slewAxisUECm']); J1Z = PR['shoulderZ']; L1, L2, L3 = PR['linksCm']; ARM = ['SM_TL26_Probe_Turret', 'SM_TL26_Probe_Upper', 'SM_TL26_Probe_Fore', 'SM_TL26_Probe_Head']
def frames(psi, a1, a2, a3):
    e = np.array([math.cos(math.radians(psi)), math.sin(math.radians(psi)), 0.0]); z = np.array([0, 0, 1.0]); n = np.cross(e, z); d = lambda a: e * math.cos(math.radians(a)) + z * math.sin(math.radians(a))
    def FR(o, x): M = np.eye(4); M[:3, 0] = x; M[:3, 1] = n; M[:3, 2] = np.cross(x, n); M[:3, 3] = o; return M
    J1 = np.array([SLEW[0], SLEW[1], J1Z]); J2 = J1 + L1 * d(a1); J3 = J2 + L2 * d(a2); return dict(zip(ARM, (FR(np.array([SLEW[0], SLEW[1], 100.0]), e), FR(J1, d(a1)), FR(J2, d(a2)), FR(J3, d(a3)))))
INV0 = {k: np.linalg.inv(v) for k, v in frames(*POS['stowed']).items()}; arm = {p: C.part_tris(p) for p in ARM}; TP, OP = C.tris(C.new & (C.part == PLT)); legs = []
for a, b in zip(SEQ, SEQ[1:]):
    lw = (1e9, None, None)
    for s in np.linspace(0, 1, 31):
        fr = frames(*(POS[a] + (POS[b] - POS[a]) * s)); T = np.concatenate([B.xform(arm[p], fr[p] @ INV0[p]) for p in ARM]); d = B.tri_dist(T, TP)
        if d < lw[0]: lw = (d, T, round(float(s), 2))
    legs.append({'from': a, 'to': b, 'minDistanceCm': round(lw[0], 2), 'against': nearest_group(C, lw[1], TP, OP, lw[0]), 'at': lw[2]})
sd = MECH['service_door']; door = C.part_tris('SM_TL26_ServiceDoor'); m_mid = np.array(sd['tMid']['SM_TL26_ServiceDoor']); m_end = np.array(sd['partTransforms']['SM_TL26_ServiceDoor']['t1']); dmin = 1e9
for s in np.linspace(0, 1, 21): dmin = min(dmin, B.tri_dist(B.xform(door, np.eye(4) + (m_mid - np.eye(4)) * s), TP), B.tri_dist(B.xform(door, m_mid + (m_end - m_mid) * s), TP))
info['platform'] = {'probeSweep': {'method': 'turret + upper link + forearm + head against the new platform pieces, exact triangle distance at 31 joint-interpolated poses per leg of the P0 sequence', 'legs': legs, 'worstCm': min(l['minDistanceCm'] for l in legs)},
                    'serviceDoorToNewPiecesCm': round(dmin, 2), 'r4StandPoint': {'uECm': [838.0, 224.0], 'note': 'the standing area of the P0 reach check is unchanged: toe boards and post feet lie on the rail lines, the hanger is outside the deck (Y 276-280 beyond the edge at 262.5)'}}
res['10 platform: the whole probe arm keeps at least 10 cm from the new platform pieces through the sequence; service door clear'] = info['platform']['probeSweep']['worstCm'] >= 10 and dmin >= 10
# ---------------------------------------------------------------- 11 / 12 envelopes
EV = GJ['envelopes']; inside = lambda e: all(c >= p - 1e-6 for c, p in zip(e['candidate'][0], e['p0'][0])) and all(c <= p + 1e-6 for c, p in zip(e['candidate'][1], e['p0'][1]))
sp = np.concatenate([C.pts[C.off[f]:C.off[f + 1]] for f in np.flatnonzero((C.part == HS) & np.array([p.startswith('sensor_') for p in C.piece]))]); sc = GJ['sensor']['centreUECm']; rad = float(np.hypot(sp[:, 0] - sc[0], sp[:, 1] - sc[1]).max())
info['envelopes'] = {**EV, 'sensor': {**EV['sensor'], 'topZ': float(sp[:, 2].max()), 'p0TopZ': EV['sensor']['p0'][1][2], 'maxRadiusCm': round(rad, 2), 'p0RadiusCm': 46.0}}
res['11 sensor: same top height as P0 (Z 413) and nothing beyond the P0 footprint radius of 46 cm'] = abs(float(sp[:, 2].max()) - EV['sensor']['p0'][1][2]) < 1e-6 and rad <= 46.0 + 1e-6
res['12 stern: nozzles, radiators and aft thruster blocks stay inside their P0 envelopes (silhouette kept)'] = all(inside(EV[k]) for k in ('nozzles', 'radiators', 'aftThrusters'))
# ---------------------------------------------------------------- sight
v1, b1, tip1 = B.pilot_zone_sight(C, MECH, LAY); v0, b0, tip0 = B.pilot_zone_sight(B0, MECH, LAY); info['pilotSight'] = {'baseVisible': int(v0.sum()), 'candidateVisible': int(v1.sum()), 'lostPoints': int((v0 & ~v1).sum()), 'candidateBlockers': b1, 'probeTipSeen': tip1}
res['pilot sight: the 77 sampling-zone points are still seen with the new platform pieces (point by point)'] = int(v1.sum()) == 77 and int((v0 & ~v1).sum()) == 0 and tip1
S_, N_, R_ = GJ['sensor'], GJ['nozzles'], GJ['radiators']; FRONT = (2600.0, 2700.0, 1300.0); REAR = (-2800.0, -2600.0, 1250.0); LAND = {'boarding_ramp': 't1'}; ribf = [C.pts[C.off[f]:C.off[f + 1]] for f in np.flatnonzero(C.piece == 'radiator_rib_port')]; ribf = [p for p in ribf if abs(p[:, 0].mean() + 640.0) < 30.0]; ribc = min(ribf, key=lambda p: p[:, 1].mean()).mean(0) + [0.6, 0.0, 9.0]; GX = GJ['nozzles']['heatGap']['x']
SIGHT = [('11 P0 whole-ship camera, front starboard', FRONT, LAND, [S_['window']['centreUECm'][0], S_['window']['centreUECm'][1] + 4.0, S_['window']['centreUECm'][2] + 2.0], 'sensor_window'),
         ('12 P0 whole-ship camera, rear port', REAR, LAND, ribc.tolist(), 'radiator_rib_port'), ('12 P0 whole-ship camera, rear port', REAR, LAND, [N_['innerLip']['x'][0], N_['axesY'][0] + 50.0, 85.0 - 8.0], 'nozzle_0_inner_lip'),
         ('12 P0 whole-ship camera, rear port', REAR, LAND, [(GX[0] + GX[1]) / 2 + 1.0, N_['axesY'][0] - 46.0 * 0.7, 85.0 + 46.0 * 0.714], 'nozzle_0'),
         ('09 lobby eye (P0 camera neck_from_lobby), crew leaves open', (250.0, -290.0, 162.0), {'door_neck_crew_a': 't1', 'door_neck_crew_b': 't1'}, [262.0, -52.0 + 3.3, 1.2], 'threshold_crew'),
         ('09 walking through the neck (250, 10, 162), sample leaves closed', (250.0, 10.0, 162.0), {}, [230.0, 78.0 - 3.3, 1.2], 'threshold_sample'),
         ('10 from the ground below the fork (1010, 330, -60)', (1010.0, 330.0, -60.0), LAND, [860.0, 278.0, 30.0], 'beam_hanger'), ('10 from the ground below the fork (1010, 330, -60)', (1010.0, 330.0, -60.0), LAND, [863.0, -74.0, -50.0], 'knee_strut'),
         ('10 on the ground at the ladder foot (640, 82, -43)', (640.0, 82.0, -43.0), LAND, [708.0, 61.5, 90.6], 'ladder_grab')]
SG = []
for who, eye, st, tgt, want in SIGHT: p, off_ = B.hit_piece(C, MECH, st, eye, tgt); SG.append({'eye': who, 'eyeUECm': list(eye), 'target': want, 'targetUECm': [round(float(v), 2) for v in tgt], 'firstHit': p, 'seen': bool(p is not None and p.startswith(want) and off_ < 4.0)})
info['sight'] = SG; res['sight: sensor window, radiator ribs, nozzle lip and heat gap, thresholds, hanger, knee strut and ladder grab are the first thing hit from their viewpoints'] = all(s['seen'] for s in SG)
# ---------------------------------------------------------------- routes, collision
RT = B.route_margins(C, LAY, ['R1_analyst', 'R4_probe_service'], [NK, PLT], ignore=('threshold', 'landing_nosing', 'rail_post_foot', 'knee_', 'beam_hanger_tie', 'end_ring_bolt', 'pocket_cover')); info['routes'] = {'method': 'P0 route polylines (capsule radius 32) against the plan bounding box of every new piece that stands in walking height; thresholds (1.2 cm), post feet (1.4 cm) and the nosing are walked over, the struts are under the deck, ring bolts and pocket covers are on the outside of the neck tube', **RT}
res['routes: R1 through the neck and R4 on the platform keep at least 3 cm to everything new that stands in walking height'] = all(v['marginToCapsuleCm'] >= 3 for v in RT.values())
CN = jl(os.path.join(WORK, 'data', 'collision-proposal.json')); CD = jl(os.path.join(WORK, 'data', 'collision-diff.json')); EX = {b['name']: b for b in CN['exterior']}; cov = {}
for name, pre in (('platform_hanger', 'beam_hanger'), ('ladder_grab_0', 'ladder_grab'), ('ladder_grab_1', 'ladder_grab')):
    P = np.concatenate([C.pts[C.off[f]:C.off[f + 1]] for f in np.flatnonzero(C.new & np.array([p.startswith(pre) for p in C.piece]))]); b = EX[name]
    if name.startswith('ladder'): P = P[np.abs(P[:, 1] - (b['min'][1] + b['max'][1]) / 2) < 3.0]
    cov[name] = bool((P >= np.array(b['min']) - 1e-6).all() and (P <= np.array(b['max']) + 1e-6).all())
info['collision'] = {'counts': CN['counts'], 'added': [b['name'] for b in CD['added']], 'newGeometryInsideItsBox': cov}; res['collision: 85 boxes (three exterior boxes added); hanger and grab loops lie inside their boxes'] = CN['counts']['total'] == 85 and all(cov.values())
# ---------------------------------------------------------------- mesh, fbx
mc, cop = B.mesh_checks(C); info['minCross2Cm4New'] = mc; info['coplanar'] = cop; res['mesh: no new triangle below the UE degenerate limit (|cross|^2 >= 1e-8 cm4)'] = mc >= 1e-8; res['mesh: no coplanar overlap above 1 mm2 between a new triangle and any triangle of the ship (all parts at t0)'] = cop['maxOverlapMm2'] <= 1.0
FB, okf = B.fbx_checks(C, GJ['reissue'], WORK, lambda part: G1 if part == HS else P0); info['fbx'] = FB
res['fbx: %d files - node, slot, UV layers and settings as the base; triangle counts and bounds equal the layout; every polygon outside the changed pieces equals its base (position, normal, UV0, UV1)' % len(FB)] = okf
res = collections.OrderedDict((k, bool(v)) for k, v in res.items()); rep = {'checks': res, 'passed': int(sum(res.values())), 'total': len(res), 'info': info}
json.dump(rep, open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: bool(o) if isinstance(o, np.bool_) else (o.decode('latin-1') if isinstance(o, bytes) else float(o)))
for k, v in res.items(): print('PASS' if v else 'FAIL', k)
jd = lambda o: json.dumps(o, ensure_ascii=False, default=lambda v: bool(v) if isinstance(v, np.bool_) else float(v))
print(jd(NKS)); print(jd(info['neckWalls'])); print(jd(legs), dmin); print(jd(info['envelopes']['sensor'])); print(jd(info['pilotSight'])); print(jd([(s['target'], s['firstHit'], s['seen']) for s in SG])); print(jd(RT), jd(cov)); print(jd(cop), mc); print(jd({k: (v['polygonsEqualToBase'], v['polygonsRemoved'], v['polygonsAdded'], v['candidate']['triangles']) for k, v in FB.items()}))
