# ART-SHIP-TL26 TL26-BATCH-02 group 1 (Claude): checks. Exact triangle tests per pose (b2_kit); what is sampled is the pose (stated per check).
#  wrist      forearm part against head part over the whole wrist range of the pose table, every 0.25 degree: surface crossings (edge through face)
#             must be 0; pin inside the sleeve bore = the one designed fit, real clearance reported
#  probe      forearm + head against every other part of the ship (port cover open, as the P0 check) through the P0 sequence, 31 poses per leg
#  doors      inner port door every 1 degree, both pass-window lids every 1 degree, tray every 1 cm of its 66 cm travel: crossings 0, nearest distance
#  collision  the 1 cm sample sphere of the engineering review along its two centre lines against the proposal boxes (P0 boxes: hit; new boxes: free)
#  sight      first-hit rays from standing eyes to the grips, seats and pads
#  routes     affected walking routes of P0 against the footprints of everything new below capsule height
#  mesh/fbx   degenerate, coplanar overlap, raw FBX against its base file
# Usage: python g1_check.py <staging-p0 dir> <base pieces.npz> <p1 package dir> <work dir>
import sys, os, json, math, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
P0, BASE, P1, WORK = sys.argv[1:5]; jl = B.jl; GJ = jl(os.path.join(WORK, 'data', 'group.json')); MECH = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}; LAY = jl(os.path.join(P0, 'data', 'layout.json'))
C = B.Pieces(os.path.join(WORK, 'data', 'pieces.npz')); B0 = B.Pieces(BASE); res = collections.OrderedDict(); info = {}
IS, P_FO, P_HD, P_UP, P_TU = 'SM_TL26_Interior_Sample', 'SM_TL26_Probe_Fore', 'SM_TL26_Probe_Head', 'SM_TL26_Probe_Upper', 'SM_TL26_Probe_Turret'
def pcs(S, part, prefixes=None, exclude=()): m = S.part == part; return m if prefixes is None and not exclude else m & np.array([(prefixes is None or p.startswith(tuple(prefixes))) and not p.startswith(tuple(exclude)) if exclude else (prefixes is None or p.startswith(tuple(prefixes))) for p in S.piece])
def group_of(S, o): return S.part[o] + '/' + S.piece[o]
def nearest_group(S, T, T2, O2, d):
    """which part / piece of T2 is at the distance d from T: exact distance per piece among the triangles whose boxes are within d + 1 cm"""
    nb = B._near(T, T2, d + 1.0).any(0); best = (1e9, None)
    for g in sorted({group_of(S, o) for o in O2[nb]}):
        m = nb & np.array([group_of(S, o) == g for o in O2]); dd = B.tri_dist(T, T2[m])
        if dd < best[0]: best = (dd, g)
    return best[1]
# ---------------------------------------------------------------- probe kinematics (as tl_layout.py)
PR = MECH['probe']; SLEW = np.array(PR['slewAxisUECm']); J1Z = PR['shoulderZ']; L1, L2, L3 = PR['linksCm']; POS = {k: np.array(v['angles']) for k, v in PR['poses'].items()}; SEQ = PR['sequence']
def frames(psi, a1, a2, a3):
    e = np.array([math.cos(math.radians(psi)), math.sin(math.radians(psi)), 0.0]); z = np.array([0, 0, 1.0]); n = np.cross(e, z); d = lambda a: e * math.cos(math.radians(a)) + z * math.sin(math.radians(a))
    def FR(o, x): M = np.eye(4); M[:3, 0] = x; M[:3, 1] = n; M[:3, 2] = np.cross(x, n); M[:3, 3] = o; return M
    J1 = np.array([SLEW[0], SLEW[1], J1Z]); J2 = J1 + L1 * d(a1); J3 = J2 + L2 * d(a2); return {P_TU: FR(np.array([SLEW[0], SLEW[1], 100.0]), e), P_UP: FR(J1, d(a1)), P_FO: FR(J2, d(a2)), P_HD: FR(J3, d(a3))}
F0 = frames(*POS['stowed']); INV0 = {k: np.linalg.inv(v) for k, v in F0.items()}
def xf_of(ang): fr = frames(*ang); return {k: fr[k] @ INV0[k] for k in fr}
for k, v in PR['poses'].items():                                 # the pose table of P0 is reproduced (its angles are stored to 4 decimals)
    for p, M in v['partTransforms'].items(): assert np.abs(xf_of(POS[k])[p] - np.array(M)).max() < 5e-3, (k, p)
# ---------------------------------------------------------------- wrist: forearm against head over the whole wrist range
# sense of the wrist rotation about the joint axis: decided from the pose table (pose 'transit' against the direct transforms)
def rel_sign():
    hd = C.part_tris(P_HD); x = xf_of(POS['transit']); want = B.xform(hd, np.linalg.inv(x[P_FO]) @ x[P_HD]); J3 = F0[P_HD][:3, 3]; nax = F0[P_HD][:3, 1]; a = (POS['transit'][3] - POS['transit'][2]) - (POS['stowed'][3] - POS['stowed'][2])
    return 1.0 if np.abs(B.xform(hd, B.rot_about(J3, nax, a)) - want).max() < np.abs(B.xform(hd, B.rot_about(J3, nax, -a)) - want).max() else -1.0
SGN = rel_sign(); _rot = B.rot_about
def wrist_scan2(S, step=0.25):
    fo, ofo = S.tris(S.part == P_FO); hd, ohd = S.tris(S.part == P_HD); pin = np.array([S.piece[o].startswith('wrist_pin') for o in ofo]); slv = np.array([S.piece[o].startswith('wrist_sleeve') for o in ohd])
    rel0 = POS['stowed'][3] - POS['stowed'][2]; rel = [POS[k][3] - POS[k][2] for k in POS]; lo, hi = min(rel), max(rel); A = np.arange(lo, hi + 1e-9, step); cross = 0; worst = (0, None); dmin = 1e9; dpin = 1e9; J3 = F0[P_HD][:3, 3]; nax = F0[P_HD][:3, 1]
    for i, a in enumerate(A):
        T = B.xform(hd, _rot(J3, nax, SGN * (a - rel0))); c = B.crossings(fo, T); cross += c
        if c > worst[0]: worst = (c, float(a))
        if i % 20 == 0 or i == len(A) - 1:
            if (~pin).any(): dmin = min(dmin, B.tri_dist(fo[~pin], T))
            if pin.any() and slv.any(): dpin = min(dpin, B.tri_dist(fo[pin], T[slv]))
    return {'wristAngleRangeDeg': [float(lo), float(hi)], 'stepDeg': step, 'poses': len(A), 'crossings': int(cross), 'worstPose': {'crossings': worst[0], 'wristAngleDeg': worst[1]}, 'minDistanceLinkAndHubToHeadCm': round(dmin, 3), 'minDistancePinToSleeveCm': None if dpin > 1e8 else round(dpin, 3)}
W1 = wrist_scan2(C); W0 = wrist_scan2(B0, 2.0); gp = GJ['probe']['wrist']
info['wrist'] = {'method': 'the relative pose of head and forearm depends only on the wrist angle a3 - a2: the whole range used by the pose table is scanned, exact edge-through-face test at every pose', 'candidate': W1, 'p0': {k: W0[k] for k in ('stepDeg', 'poses', 'crossings', 'worstPose')},
                 'designedFit': gp['pinFit'], 'separation': GJ['probe']['separation']}
res['01 wrist: forearm and head surfaces do not cross at any wrist angle of the pose table (P0: they do)'] = W1['crossings'] == 0 and W0['crossings'] > 0
res['01 wrist: head keeps at least 0.4 cm from link and hub; the pin runs in the sleeve bore with real clearance'] = W1['minDistanceLinkAndHubToHeadCm'] >= 0.4 and W1['minDistancePinToSleeveCm'] >= 0.3
can = lambda S: np.unique(np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero((S.part == P_HD) & (S.piece == 'canister'))]).round(6), axis=0)
info['samplingEnd'] = {'canisterVerticesEqualP0': bool(np.array_equal(can(C), can(B0))), 'note': 'the sample canister (tip, axis offset 17.3 cm, radius) is the P0 piece vertex for vertex, so the sampling point, the port alignment and the pose table are unchanged'}
res['01 sampling end: canister identical to P0 (same tip and delivery axis)'] = info['samplingEnd']['canisterVerticesEqualP0']
# ---------------------------------------------------------------- probe against the rest of the ship through the sequence
cover = {'SM_TL26_PortCover': MECH['port_cover']['partTransforms']['SM_TL26_PortCover']['t1']}; rest_mask = ~np.isin(C.part, [P_FO, P_HD, P_UP, P_TU, 'SM_TL26_Glass']); TS, OS = C.tris(rest_mask, cover); slo, shi = TS.min(1), TS.max(1)
fo = C.part_tris(P_FO); hd = C.part_tris(P_HD); up = C.part_tris(P_UP); tu = C.part_tris(P_TU); legs = []; gmin = (1e9, None); hmin = (1e9, None)
for a, b in zip(SEQ, SEQ[1:]):
    lw = (1e9, None, None); lg = 1e9; lh = 1e9
    for s in np.linspace(0, 1, 31):
        x = xf_of(POS[a] + (POS[b] - POS[a]) * s); T = np.concatenate([B.xform(fo, x[P_FO]), B.xform(hd, x[P_HD])]); lo, hi = T.reshape(-1, 3).min(0) - 45, T.reshape(-1, 3).max(0) + 45; near = ((shi >= lo) & (slo <= hi)).all(1)
        if not near.any(): lo, hi = lo - 400, hi + 400; near = ((shi >= lo) & (slo <= hi)).all(1)
        if near.any():
            d = B.tri_dist(T, TS[near])
            if d < lw[0]:
                lw = (d, (T, TS[near], OS[near]), round(float(s), 2))
        lg = min(lg, float(T[:, :, 2].min() - LAY['groundZ'])); lh = min(lh, B.tri_dist(B.xform(hd, x[P_HD]), np.concatenate([B.xform(up, x[P_UP]), B.xform(tu, x[P_TU])])))
    legs.append({'from': a, 'to': b, 'minDistanceCm': round(lw[0], 2), 'against': nearest_group(C, *lw[1], lw[0]), 'at': lw[2], 'aboveGroundCm': round(lg, 2), 'headToUpperLinkAndTurretCm': round(lh, 2)})
info['probeSweep'] = {'method': 'forearm + head triangles against every other part (port cover open, glass left out), exact triangle distance at 31 joint-interpolated poses per leg of the P0 sequence (sampled in pose); the nearest piece is found by the same exact distance per piece', 'legs': legs,
                      'worstCm': min(l['minDistanceCm'] for l in legs), 'worstAboveGroundCm': min(l['aboveGroundCm'] for l in legs), 'worstHeadToUpperOrTurretCm': min(l['headToUpperLinkAndTurretCm'] for l in legs)}
res['01 probe: forearm and head keep at least 3 cm from every other part and from the ground through the whole sequence'] = info['probeSweep']['worstCm'] >= 3 and info['probeSweep']['worstAboveGroundCm'] >= 3 and info['probeSweep']['worstHeadToUpperOrTurretCm'] >= 1
# ---------------------------------------------------------------- doors, lids, tray
def swing(S, mid, part, others_mask, xf=None, step=1.0):
    m = MECH[mid]; base = S.part_tris(part); T2, O2 = S.tris(others_mask, xf); steps = int(round(abs(m['angleDeg']) / step)); assert np.abs(B.rot_about(m['pivotUECm'], m['axisUE'], m['angleDeg']) - np.array(m['partTransforms'][part]['t1'])).max() < 1e-6
    cross = 0; worst = (1e9, None, None); first = None
    for k in range(steps + 1):
        T = B.xform(base, B.rot_about(m['pivotUECm'], m['axisUE'], m['angleDeg'] * k / steps)); c = B.crossings(T, T2); cross += c
        if c and first is None: first = round(m['angleDeg'] * k / steps, 1)
        lo, hi = T.reshape(-1, 3).min(0) - 30, T.reshape(-1, 3).max(0) + 30; near = ((T2.max(1) >= lo) & (T2.min(1) <= hi)).all(1)
        if near.any():
            d = B.tri_dist(T, T2[near])
            if d < worst[0]: worst = (d, nearest_group(S, T, T2[near], O2[near], d), round(m['angleDeg'] * k / steps, 1))
    return {'swingDeg': m['angleDeg'], 'poses': steps + 1, 'crossings': int(cross), 'firstCrossingAtDeg': first, 'minDistanceCm': round(worst[0], 3), 'against': worst[1], 'atDeg': worst[2]}
TRAY = 'SM_TL26_PassTray'; t1 = lambda mid, part: {part: MECH[mid]['partTransforms'][part]['t1']}; movers = ['SM_TL26_PortInnerDoor', 'SM_TL26_PassLid_Prep', 'SM_TL26_PassLid_Lab', TRAY]
room = lambda S: np.isin(S.part, [IS, TRAY]); DW = collections.OrderedDict()
for nm, S in (('candidate', C), ('p0', B0)):
    DW[nm] = {'port_inner_door': swing(S, 'port_inner_door', 'SM_TL26_PortInnerDoor', S.part == IS), 'pass_lid_prep (tray parked on the prep side)': swing(S, 'pass_lid_prep', 'SM_TL26_PassLid_Prep', room(S)),
              'pass_lid_lab (tray arrived on the lab side)': swing(S, 'pass_lid_lab', 'SM_TL26_PassLid_Lab', room(S), t1('pass_tray', TRAY))}
info['swings'] = {'method': 'exact triangle tests at every 1 degree of the P0 swing (sampled in angle) against the whole sample-hull interior part and the tray', **DW}
res['02 / 04 inner port door: swings clear of bench, landing tray and glovebox (P0: through the glovebox)'] = DW['candidate']['port_inner_door']['crossings'] == 0 and DW['p0']['port_inner_door']['crossings'] > 0 and DW['candidate']['port_inner_door']['minDistanceCm'] >= 0.3
res['03 pass lids: both swing clear of tray, rails, stops, frames and wall (P0: through tray and rails)'] = all(DW['candidate'][k]['crossings'] == 0 and DW['candidate'][k]['minDistanceCm'] >= 0.15 for k in DW['candidate'] if k.startswith('pass')) and all(DW['p0'][k]['crossings'] > 0 for k in DW['p0'] if k.startswith('pass'))
tray = C.part_tris(TRAY); sl = np.array(MECH['pass_tray']['slideUECm']); lids = {**t1('pass_lid_prep', 'SM_TL26_PassLid_Prep'), **t1('pass_lid_lab', 'SM_TL26_PassLid_Lab')}; T2, O2 = C.tris(np.isin(C.part, [IS, 'SM_TL26_PassLid_Prep', 'SM_TL26_PassLid_Lab']), lids)
cross = 0; worst = (1e9, None, None); N = int(round(np.linalg.norm(sl)))
for k in range(N + 1):
    T = tray + sl * k / N; cross += B.crossings(T, T2); lo, hi = T.reshape(-1, 3).min(0) - 20, T.reshape(-1, 3).max(0) + 20; near = ((T2.max(1) >= lo) & (T2.min(1) <= hi)).all(1); d = B.tri_dist(T, T2[near])
    if d < worst[0]: worst = (d, nearest_group(C, T, T2[near], O2[near], d), k)
closed = {'prepLidClosedToTrayAtT0Cm': round(B.tri_dist(C.part_tris('SM_TL26_PassLid_Prep'), tray), 3), 'labLidClosedToTrayAtT1Cm': round(B.tri_dist(C.part_tris('SM_TL26_PassLid_Lab'), tray + sl), 3)}
mic = C.tris(pcs(C, IS, ['microscope']))[0]; ana = C.tris(pcs(C, IS, ['analyser']))[0]; lab_lid = C.part_tris('SM_TL26_PassLid_Lab'); ml = MECH['pass_lid_lab']
info['trayTravel'] = {'travelCm': float(np.linalg.norm(sl)), 'positions': N + 1, 'method': 'tray at every 1 cm with both lids open, exact triangle tests against the interior part and the open lids', 'crossings': int(cross), 'minDistanceCm': round(worst[0], 3), 'against': worst[1], 'atTravelCm': worst[2], **closed,
                      'toP1Instruments': {'traySweepToMicroscopeCm': round(min(B.tri_dist(tray + sl * k / N, mic) for k in range(0, N + 1, 6)), 2), 'traySweepToAnalyserCm': round(min(B.tri_dist(tray + sl * k / N, ana) for k in range(0, N + 1, 6)), 2),
                                          'labLidSwingToMicroscopeCm': round(min(B.tri_dist(B.xform(lab_lid, B.rot_about(ml['pivotUECm'], ml['axisUE'], ml['angleDeg'] * k / 20)), mic) for k in range(21)), 2)}}
res['03 tray: runs its full 66 cm between rails, cheeks and through the wall without touching (clearance >= 0.3 cm), P1 instruments >= 10 cm away'] = cross == 0 and worst[0] >= 0.3 and min(info['trayTravel']['toP1Instruments'].values()) >= 10
# ---------------------------------------------------------------- collision proposal: the review's sample sphere
CD = jl(os.path.join(WORK, 'data', 'collision-diff.json')); CN = jl(os.path.join(WORK, 'data', 'collision-proposal.json')); CO = jl(os.path.join(P0, 'data', 'collision-proposal.json')); GRP = ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')
def sphere_hits(Cj, line, r):
    a, b = np.array(line[0]), np.array(line[1]); P = a + (b - a) * np.linspace(0, 1, 200)[:, None]; hits = []
    for g in GRP:
        for bxx in Cj[g]:
            d = np.linalg.norm(np.maximum(np.maximum(np.array(bxx['min']) - P, P - np.array(bxx['max'])), 0), axis=1).min()
            if d < r: hits.append(bxx['name'])
    return hits
SW = [{'wall': s['wall'], 'p0Hits': sphere_hits(CO, s['centreLine'], s['radiusCm']), 'newHits': sphere_hits(CN, s['centreLine'], s['radiusCm'])} for s in CD['sampleSweeps']]
ER = jl(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(P0))))), 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'TL26SurveyP0', 'collision-repair.json')); want = {b['name']: (b['min'], b['max']) for r in ER['replacements'] for b in r['insert']}
same = all(any(b['name'] == k and np.allclose(b['min'], v[0]) and np.allclose(b['max'], v[1]) for b in CN['bulkheads']) for k, v in want.items())
info['collision'] = {'counts': CN['counts'], 'p0Total': sum(len(CO[g]) for g in GRP), 'sweeps': SW, 'splitBoxesEqualTheIsolatedHost': bool(same), 'changedBoxes': CD['changed']}
res['02 / 03 collision: both walls split round their openings as the isolated host verified; the 1 cm sample sphere passes both'] = same and all(s['p0Hits'] and not s['newHits'] for s in SW) and CN['counts']['total'] == 82
# ---------------------------------------------------------------- sight
def hit_piece(S, state, eye, target, skip_glass=True):
    xf = {}
    for mid, st in state.items(): xf.update({p: v[st] for p, v in MECH[mid]['partTransforms'].items()})
    T, O = S.tris(S.part != 'SM_TL26_Glass' if skip_glass else np.ones(len(S.n), bool), xf); eye = np.array(eye, float); d = np.array(target, float) - eye; L = np.linalg.norm(d); t, k = B.ray_first(eye, d / L, T)
    return (None if t is None else S.piece[O[k]]), (None if t is None else round(float(abs(t - L)), 2))
gb, pw, pb = GJ['glovebox'], GJ['passWindow'], GJ['probe']; OPEN = {'pass_lid_prep': 't1', 'pass_lid_lab': 't1'}
SIGHT = [('service point of route R4, eye 156', (838.0, 224.0, 156.0), {}, pb['head']['gripCentreStowedUECm'], 'cartridge_grip'), ('service point of route R4, eye 156', (838.0, 224.0, 156.0), {}, pb['head']['pinGripStowedUECm'], 'wrist_pin_grip'),
         ('prep operator at the forward bench, eye 162', (545.0, 322.0, 162.0), {}, [626.0, 297.5, 90.5], 'prep_landing_pad'), ('prep operator at the forward bench, eye 162', (545.0, 322.0, 162.0), {}, gb['parkingPad']['centreUECm'], 'prep_glovebox_pad_rnd'), ('working at the glovebox (capsule against the bench), eye 162', (560.0, 381.5, 162.0), {}, gb['parkingPad']['centreUECm'], 'prep_glovebox_pad_rnd'),
         ('prep operator at the forward bench, eye 162', (545.0, 322.0, 162.0), {}, gb['sideHatch']['gripUECm'], 'prep_glovebox_hatch_grip'), ('prep operator at the forward bench, eye 162', (545.0, 322.0, 162.0), {}, GJ['port']['inside']['latchUECm'], 'port_inner_latch'),
         ('prep side of the pass window (P0 camera), eye 162', (545.0, 300.0, 162.0), OPEN, [433.0, 155.0, pw['tray']['seat']['floorZ']], 'tray_seat'), ('lab side of the pass window (P0 camera), eye 162', (296.0, 215.0, 162.0), {**OPEN, 'pass_tray': 't1'}, [367.0, 155.0, pw['tray']['seat']['floorZ']], 'tray_seat')]
SG = []
for who, eye, st, tgt, want_p in SIGHT: p, off = hit_piece(C, st, eye, tgt); SG.append({'eye': who, 'eyeUECm': list(eye), 'target': want_p, 'targetUECm': [round(float(v), 2) for v in tgt], 'firstHit': p, 'seen': bool(p is not None and p.startswith(want_p) and off < 2.5)})
info['sight'] = SG; res['sight: grips, seats and pads are the first thing hit from the standing eyes that use them'] = all(s['seen'] for s in SG)
# ---------------------------------------------------------------- pilot's view of the sampling zone (the head grew: straps, latches, handle)
v1, b1, tip1 = B.pilot_zone_sight(C, MECH, LAY); v0, b0, tip0 = B.pilot_zone_sight(B0, MECH, LAY)
info['pilotSight'] = {'method': 'the P0 check: seated eye, seat swivelled, probe at the sample pose, 81 grid points on the sampling zone, glass and seat left out', 'p0Visible': int(v0.sum()), 'candidateVisible': int(v1.sum()), 'points': len(v0), 'lostPoints': int((v0 & ~v1).sum()), 'gainedPoints': int((~v0 & v1).sum()),
                      'p0Blockers': b0, 'candidateBlockers': b1, 'probeTipSeen': {'p0': tip0, 'candidate': tip1}}
res['01 pilot sight: every sampling-zone point seen in P0 is still seen with the new head (P0 77 / 81), probe tip seen'] = int(v0.sum()) == 77 and int((v0 & ~v1).sum()) == 0 and tip1
# ---------------------------------------------------------------- routes of P0 against the new footprints
R = LAY['capsule']['radius']; newm = C.new & np.isin(C.part, [IS, TRAY, 'SM_TL26_PassLid_Prep', 'SM_TL26_PassLid_Lab']); foot = collections.defaultdict(list)
for f in np.flatnonzero(newm):
    P = C.pts[C.off[f]:C.off[f + 1]]
    if P[:, 2].min() < 178: foot[C.piece[f]].append(P[:, :2])
RT = {}
for rid in ('R1_prep_operator', 'R1_analyst'):
    pts_ = np.array(LAY['routes'][rid]['points'], float); S_ = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a)) + 1))[:, None] for a, b in zip(pts_, pts_[1:])]); worst = (1e9, None)
    for pc_, L in foot.items():
        Q = np.concatenate(L); lo, hi = Q.min(0), Q.max(0); d = np.linalg.norm(np.maximum(np.maximum(lo - S_, S_ - hi), 0), axis=1).min()
        if d < worst[0]: worst = (float(d), pc_)
    RT[rid] = {'nearestNewPiece': worst[1], 'axisDistanceCm': round(worst[0], 1), 'marginToCapsuleCm': round(worst[0] - R, 1)}
info['routes'] = {'method': 'P0 route polylines (capsule radius 32) against the plan bounding box of every new piece below 178 cm; the P0 obstacles themselves (benches, walls) are unchanged', **RT}
res['routes: nothing new comes within 3 cm of the capsule on the two affected P0 routes (the P0 walk records stay valid)'] = all(v['marginToCapsuleCm'] >= 3 for v in RT.values())
# ---------------------------------------------------------------- mesh: degenerate, coplanar overlap (new against everything at t0)
TALL, OALL = C.tris(np.ones(len(C.n), bool)); isnew = C.new[OALL]; cr = np.cross(TALL[:, 1] - TALL[:, 0], TALL[:, 2] - TALL[:, 0]); c2 = (cr ** 2).sum(1); info['minCross2Cm4New'] = float(c2[isnew].min()); res['mesh: no new triangle below the UE degenerate limit (|cross|^2 >= 1e-8 cm4)'] = bool(c2[isnew].min() >= 1e-8)
nrm = cr / np.sqrt(c2)[:, None]; sgn = np.sign(nrm[np.arange(len(nrm)), np.argmax(np.abs(nrm), 1)]); nc = nrm * sgn[:, None]; offp = (nc * TALL[:, 0]).sum(1); lo_all, hi_all = TALL.min(1), TALL.max(1)
def clip2(poly, a, b):
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]; sp = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]); sq = (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        if sp >= 0: out.append(p)
        if (sp >= 0) != (sq >= 0): t = sp / (sp - sq); out.append(p + t * (q - p))
    return out
area2 = lambda poly: 0.5 * abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) if len(poly) > 2 else 0.0
worstc, wherec, pairs, bad = 0.0, None, 0, collections.Counter()
for i in np.flatnonzero(isnew):
    cand = np.flatnonzero((np.abs(nc - nc[i]).max(1) < 1e-6) & (np.abs(offp - offp[i]) < 1e-3) & (lo_all <= hi_all[i] + 1e-6).all(1) & (hi_all >= lo_all[i] - 1e-6).all(1))
    for j in cand:
        if OALL[j] == OALL[i] or (isnew[j] and j < i): continue
        u = TALL[i][1] - TALL[i][0]; u /= np.linalg.norm(u); w = np.cross(nrm[i], u); Pp = [np.array([(p - TALL[i][0]) @ u, (p - TALL[i][0]) @ w]) for p in TALL[i]]; Q = [np.array([(p - TALL[i][0]) @ u, (p - TALL[i][0]) @ w]) for p in TALL[j]]
        if (Pp[1][0] - Pp[0][0]) * (Pp[2][1] - Pp[0][1]) - (Pp[1][1] - Pp[0][1]) * (Pp[2][0] - Pp[0][0]) < 0: Pp = Pp[::-1]
        poly = Q[:]
        for k in range(3):
            poly = clip2(poly, Pp[k], Pp[(k + 1) % 3])
            if not poly: break
        a = area2(poly) * 100.0 if poly else 0.0; pairs += 1
        if a > 1.0: bad[(group_of(C, OALL[i]), group_of(C, OALL[j]))] += 1
        if a > worstc: worstc, wherec = a, [group_of(C, OALL[i]), group_of(C, OALL[j])]
info['coplanar'] = {'pairsTested': pairs, 'maxOverlapMm2': round(worstc, 4), 'where': wherec, 'pairsAbove1mm2': {' | '.join(k): v for k, v in bad.most_common(20)}}
res['mesh: no coplanar overlap above 1 mm2 between a new triangle and any triangle of the ship (all parts at t0)'] = worstc <= 1.0
# ---------------------------------------------------------------- fbx against the base files
FB = {}; okf = True
for part, rv in GJ['reissue'].items():
    fb = os.path.join(P1 if part == IS else P0, 'fbx', part + '.fbx'); fc = os.path.join(WORK, 'fbx', part + '.fbx'); pa, ma, Va = B.read_fbx(fb); pb_, mb, Vb = B.read_fbx(fc); ka = collections.Counter(B.sig(p) for p in pa); kb = collections.Counter(B.sig(p) for p in pb_)
    rem = sum((ka - kb).values()); add = sum((kb - ka).values()); idx = np.flatnonzero(C.part == part); Q = np.concatenate([C.pts[C.off[i]:C.off[i + 1]] for i in idx]); ue = Vb * [1, -1, 1]; dev = float(max(np.abs(ue.min(0) - Q.min(0)).max(), np.abs(ue.max(0) - Q.max(0)).max()))
    tri = int(sum(len(p) - 2 for p in pb_)); meta = {k: ma[k] == mb[k] for k in ma}; whole = rv['droppedPieces'] == 'whole part'
    FB[part] = {'base': {'file': ('candidate-p1-lab-instruments' if part == IS else 'staging-p0') + '/fbx/%s.fbx' % part, 'sha256': B.sha(fb), 'polygons': len(pa), 'triangles': int(sum(len(p) - 2 for p in pa))}, 'candidate': {'sha256': B.sha(fc), 'polygons': len(pb_), 'triangles': tri},
                'polygonsEqualToBase': int(sum((ka & kb).values())), 'polygonsRemoved': int(rem), 'polygonsAdded': int(add), 'layout': {'droppedFaces': rv['droppedFaces'], 'newFaces': rv['newFaces'], 'triangles': rv['triangles']}, 'metaEqual': meta, 'boundsDeviationCm': round(dev, 5),
                'slot': mb['materialName'].split(b'\x00')[0].decode(), 'uvLayers': mb['uvLayers']}
    okf &= all(meta.values()) and tri == rv['triangles'] and dev < 0.01 and (whole or (rem == rv['droppedFaces'] and add == rv['newFaces']))
info['fbx'] = FB; res['fbx: %d files - node, slot, UV layers and settings as the base; triangle counts and bounds equal the layout; in the partly changed parts every other polygon equals its base (position, normal, UV0, UV1)' % len(FB)] = bool(okf)
res = collections.OrderedDict((k, bool(v)) for k, v in res.items()); rep = {'checks': res, 'passed': int(sum(res.values())), 'total': len(res), 'info': info}
json.dump(rep, open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: bool(o) if isinstance(o, np.bool_) else (o.decode('latin-1') if isinstance(o, bytes) else float(o)))
for k, v in res.items(): print('PASS' if v else 'FAIL', k)
jd = lambda o: json.dumps(o, ensure_ascii=False, default=lambda v: bool(v) if isinstance(v, np.bool_) else float(v))
print(jd(info['wrist']['candidate']), jd(info['wrist']['p0'])); print(jd(legs)); print(jd(DW)); print(jd(info['trayTravel'])); print(jd(SW), jd(SG)); print(jd(info['pilotSight'])); print(jd(RT), jd(info['coplanar']), info['minCross2Cm4New']); print(jd({k: (v['polygonsEqualToBase'], v['polygonsRemoved'], v['polygonsAdded'], v['candidate']['triangles']) for k, v in FB.items()}))
