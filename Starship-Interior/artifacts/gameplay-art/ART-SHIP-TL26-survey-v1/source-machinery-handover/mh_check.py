# TL26 machinery-room pump-group handover study (Claude): checks of A (fold-out support frame) / B (low service cart with dock) on the candidate-machinery-starboard-b cabin.
# Only the NEW handover motions are verified; the accepted isolator, hooks and the 18.3 cm pull are reused as they are (the pull is re-run only to see the tray pass over the new strips).
#  joins     crossings between a new triangle and an existing piece (authored pose), grouped; mesh: UE degenerate limit and coplanar overlap > 1 mm2
#  sweep     every phase of the handover in steps: moving parts (support group, module, hooks) against the fixed scene of the room and against each other; bearings excepted and listed
#  load      where the weight is at the stop, at the lift and at the seat (volume centroid of the module, equal density: an estimate; no mass is defined anywhere)
#  space     aisle, lane to the door, footprints stowed / deployed / parked / landed, turning circle, door passage, standing points (capsule r 32 and "shins against the support"), reach to the handle
# Usage: python -B mh_check.py <work dir> [tags, default A,B]
import sys, os, json, math, collections, time
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
WORK = sys.argv[1]; TAGS = sys.argv[2].split(',') if len(sys.argv) > 2 else ['A', 'B']
LO = json.load(open(os.path.join(WORK, 'data', 'layout.json'), encoding='utf-8')); PL = json.load(open(os.path.join(WORK, 'data', 'placements.json'), encoding='utf-8')); ST = {k: {p: np.array(M, float) for p, M in v.items()} for k, v in PL['states'].items()}
IC = 'SM_TL26_Interior_Crew'; MOD = LO['module']['part']; HKL, HKR = LO['module']['hooks']; ACC = LO['accepted']; LF = LO['lift']
TRAVEL = ACC['travel']; ZS = LF['shaftZ']; CAM_L, CAM_T = LF['camHalf']; LIFT = LF['lift']; YC1 = LF['rearShaftY']; LIP_Y = ACC['lip']; FACE_Y = ACC['face']; SB_LIP = LO['room']['aisleBetweenLipsY'][1]
DOOR_Y = (-315.0, -225.0); CAP_R = 32.0; SHIN = 15.0
_s = ST['a_stop'][HKL].copy(); _s[1, 3] -= TRAVEL; REL = _s                                   # accepted hook release (-40 deg about its pivot), taken back out of the stop state
def box_sel(T, lo, hi, pad): return ((T.max(1) >= lo - pad) & (T.min(1) <= hi + pad)).all(1)
def cross_local(A, Bt):
    n = 0
    if not len(A) or not len(Bt): return 0
    for s0 in range(0, len(A), 1500):
        ch = A[s0:s0 + 1500]; mm = box_sel(Bt, ch.reshape(-1, 3).min(0), ch.reshape(-1, 3).max(0), 1e-6)
        if mm.any(): n += B.crossings(ch, Bt[mm])
    return n
def dist_local(A, Bt, pad=40.0):
    if not len(A) or not len(Bt): return None
    m = box_sel(Bt, A.reshape(-1, 3).min(0), A.reshape(-1, 3).max(0), pad)
    if not m.any(): return 1e9
    B2 = Bt[m]; m2 = box_sel(A, B2.reshape(-1, 3).min(0), B2.reshape(-1, 3).max(0), pad); A2 = A[m2]; best = 1e9
    for s0 in range(0, len(A2), 1500):
        ch = A2[s0:s0 + 1500]; mm = box_sel(B2, ch.reshape(-1, 3).min(0), ch.reshape(-1, 3).max(0), min(best, pad))
        if mm.any():
            d = B.tri_dist(ch, B2[mm]); best = min(best, d)
            if best == 0.0: return 0.0
    return best
def rot_x(deg, cy, cz):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[1, 0, 0, 0], [0, c, -s, cy - c * cy + s * cz], [0, s, c, cz - s * cy - c * cz], [0, 0, 0, 1]])
def rot_y(deg, cx, cz):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, 0, s, cx - c * cx - s * cz], [0, 1, 0, 0], [-s, 0, c, cz + s * cx - c * cz], [0, 0, 0, 1]])
def tr(dx, dy, dz): return np.array([[1, 0, 0, dx], [0, 1, 0, dy], [0, 0, 1, dz], [0, 0, 0, 1]], float)
def cap_dist(T, cx, cy, r, z0=0.0, z1=178.0):
    best = 1e9
    for a, b in ((T[:, 0], T[:, 1]), (T[:, 1], T[:, 2]), (T[:, 2], T[:, 0])):
        for s in np.linspace(0, 1, 9):
            Q = a + (b - a) * s; m = (Q[:, 2] > z0) & (Q[:, 2] < z1)
            if m.any(): best = min(best, float(np.hypot(Q[m, 0] - cx, Q[m, 1] - cy).min()) - r)
    return best
def vol_centroid(T):
    v = np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])) / 6.0; c = (T[:, 0] + T[:, 1] + T[:, 2]) / 4.0; return float(v.sum()), (v[:, None] * c).sum(0) / v.sum()
def bb(T): P = T.reshape(-1, 3); return [[round(float(v), 2) for v in P.min(0)], [round(float(v), 2) for v in P.max(0)]]
def module(dy, dz, released, pre=None):
    M = tr(0, dy, dz); H = M @ REL if released else M
    if pre is not None: M = pre @ M; H = pre @ H
    return {MOD: M, HKL: H, HKR: H}
def lift_xf(P, theta, yc2):
    off = CAM_L * math.sin(math.radians(theta)) + CAM_T * math.cos(math.radians(theta)) - CAM_T
    return off, {P['strips']: tr(0, 0, off), P['shaftFront']: rot_x(-theta, yc2, ZS), P['shaftRear']: rot_x(-theta, YC1, ZS), P['link']: tr(0, -3.0 * math.sin(math.radians(theta)), 3.0 * (1 - math.cos(math.radians(theta))))}
ROOM = (np.array([-402.0, -445.0, -5.0]), np.array([-190.0, -100.0, 240.0]))
REP = {'note': 'CPU preview checks (numpy, exact tri-tri tests); flags installed / unrealVerified / gpuVerified false', 'base': LO['base'], 'versions': {}}
for tag in TAGS:
    t0 = time.time(); C = B.Pieces(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag)); P = LO['parts'][tag]; V = LO[tag]; yc2 = V['camShafts']['frontY']; SL = V['slide']; body = P['body']
    group = tuple(P['group']) + tuple(P.get('legs', ())); movers = group + (MOD, HKL, HKR)
    out = collections.OrderedDict(); TN, ON = C.tris(C.new); TE, OE = C.tris(~C.new); out['newTriangles'] = int(len(TN)); out['byPart'] = {p: int((C.part[ON] == p).sum()) for p in sorted(set(C.part[ON]))}
    # ---- joins with existing pieces (authored pose) and mesh
    near = box_sel(TE, TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0), 1.0); groups = {}
    for g in sorted({C.part[o] + '/' + C.piece[o] for o in OE[near]}):
        m = near & np.array([C.part[o] + '/' + C.piece[o] == g for o in OE]); c = cross_local(TN, TE[m])
        if c: groups[g] = {pcn: cross_local(TN[C.piece[ON] == pcn], TE[m]) for pcn in sorted(set(C.piece[ON]))}; groups[g] = {k: v for k, v in groups[g].items() if v}
    out['crossingsWithExisting'] = groups
    keep = C.new | np.isin(np.arange(len(C.n)), OE[near])
    class Sub: pass
    S2 = Sub(); idx = np.flatnonzero(keep); S2.n = C.n[idx]; S2.off = np.r_[0, np.cumsum(S2.n)]; S2.pts = np.concatenate([C.pts[C.off[f]:C.off[f + 1]] for f in idx]); S2.part = C.part[idx]; S2.piece = C.piece[idx]; S2.new = C.new[idx]
    S2.tris = lambda mask, xf=None, S2=S2: B.Pieces.tris(S2, mask, xf)
    mc, cop = B.mesh_checks(S2); out['minCross2Cm4New'] = mc; out['coplanar'] = cop; print(tag, 'joins', groups, 'mesh', mc, cop, round(time.time() - t0, 1), flush=True)
    # ---- sweep machinery
    TFa, OFa = C.tris(~np.isin(C.part, movers)); inroom = box_sel(TFa, ROOM[0], ROOM[1], 0.0); TF = TFa[inroom]; OF = OFa[inroom]
    SKIP = {frozenset((MOD, HKL)), frozenset((MOD, HKR))}                                   # accepted joint: the hook pivot pins are let into the module cheeks
    def step(xf, detail=False):
        Tm, Om = C.tris(np.isin(C.part, movers), xf); pp = C.part[Om]; pc = C.piece[Om]; nf = cross_local(Tm, TF); npair = 0; who = {}
        if nf and detail:
            for p in sorted(set(pp)):
                for pcn in sorted(set(pc[pp == p])):
                    c = cross_local(Tm[(pp == p) & (pc == pcn)], TF)
                    if c: who['%s/%s x fixed' % (p.split('_')[-1], pcn)] = c
        parts = [p for p in movers if (pp == p).any()]
        for i in range(len(parts)):
            for j in range(i + 1, len(parts)):
                a, b = parts[i], parts[j]
                if frozenset((a, b)) in SKIP: continue
                ma, mb = pp == a, pp == b
                if body in (a, b): ma &= pc != 'mh_l_shaft'; mb &= pc != 'mh_l_shaft'                               # bearing: the cam shafts run through the inner beam walls
                if P.get('latch') in (a, b): ma &= pc != 'mh_b_latch_pin'; mb &= pc != 'mh_b_latch_pin'              # bearing: the latch pivot pin
                c = cross_local(Tm[ma], Tm[mb])
                if c: npair += c; who['%s x %s' % (a.split('_')[-1], b.split('_')[-1])] = c
        return nf, npair, who
    phases = collections.OrderedDict()
    def run(name, steps):
        rows = {}
        for lab, xf in steps:
            nf, npair, who = step(xf, True); rows[lab] = {'fixed': nf, 'pairs': npair, **({'who': who} if who else {})}
        phases[name] = {'steps': rows, 'clean': all(v['fixed'] == 0 and v['pairs'] == 0 for v in rows.values())}; print(tag, name, 'clean' if phases[name]['clean'] else json.dumps(rows), round(time.time() - t0, 1), flush=True)
    def lifted(theta, dy, released=True, pre=None):
        off, xf = lift_xf(P, theta, yc2); xf = xf if pre is None else {k: pre @ v for k, v in xf.items()}; xf.update(module(TRAVEL + dy, off, released, pre)); return xf
    if tag == 'A':
        YH, ZHI = V['hinge']['y'], V['hinge']['z']; LEGL, LEGR = P['legs']; cL, cR = V['legs']['x']
        def fold(a, f): RF = rot_x(a, YH, ZHI); d = {p: RF for p in P['group']}; d[LEGL] = RF @ rot_y(-90.0 * f, cL, ZHI); d[LEGR] = RF @ rot_y(90.0 * f, cR, ZHI); return d
        run('fold out (frame -90..0 deg, legs folded; module latched)', [('%d' % a, fold(float(a), 1.0)) for a in range(-90, 1, 10)])
        run('legs down (90..0 deg; frame out)', [('%d' % round(90 * f), fold(0.0, f)) for f in (1.0, 0.8, 0.6, 0.4, 0.2, 0.0)])
    else:
        PP = np.array(V['park']['transform'], float); LAT = P['latch']; LP = V['dock']['latch']['pivot']; LR = V['dock']['latch']['release']
        def cart(dy, latch_deg, pre=None, with_module=None):
            M = tr(0, dy, 0) if pre is None else pre; d = {p: M for p in P['group']}; d[LAT] = M @ rot_x(latch_deg, LP[0], LP[1])
            if with_module is not None: d.update(module(TRAVEL + SL, 0.0, False, M) if with_module else {})
            return d
        run('parked on the end wall (empty; module latched)', [('parked', cart(0, 0.0, PP)), ('parked, latch released', cart(0, LR, PP))])
        run('docking approach (+30..0 cm, latch released; module latched)', [('%d' % y, cart(float(y), LR)) for y in (30, 20, 10, 5, 2, 0)] + [('latch %d' % a, cart(0.0, float(a))) for a in (-12, -6, 0)])
    run('pull to the stop over the strips (accepted travel 0..18.3; hooks released)', [('%.1f' % t, module(t, 0.0, True)) for t in np.linspace(0, TRAVEL, 7)])
    run('lift (lever 0..90 deg; module rides on the strips)', [('%d' % th, lifted(float(th), 0.0)) for th in (0, 15, 30, 45, 60, 74, 90)])
    run('slide out on the raised strips (0..%.0f cm beyond the stop)' % SL, [('%.1f' % s, lifted(90.0, float(s))) for s in np.linspace(0, SL, 8)])
    run('lower at the seat (lever 90..0 deg), hooks dropped', [('%d' % th, lifted(float(th), SL)) for th in (90, 60, 30, 0)] + [('seated', module(TRAVEL + SL, 0.0, False))])
    if tag == 'B':
        run('undock with the module (latch 0..-12 deg, then +0..30 cm)', [('latch %d' % a, cart(0.0, float(a), None, True)) for a in (0, -6, -12)] + [('%d' % y, cart(float(y), LR, None, True)) for y in (2, 5, 10, 20, 30)])
        run('landed on the end-wall dock with the module', [('landed', cart(0, 0.0, PP, True)), ('landed, latch released', cart(0, LR, PP, True))])
    out['sweep'] = {'bearingsExcepted': ['cam shafts through the inner beam walls (mh_l_shaft x beam_wall)'] + (['latch pivot pin through the latch arm (mh_b_latch_pin x CartLatch)'] if tag == 'B' else []) + ['hook pivot pins in the module cheeks (accepted in candidate-machinery-module-b)'],
                    'phases': phases, 'clean': all(v['clean'] for v in phases.values())}
    # ---- load: where the weight is
    Tmod, _ = C.tris(C.part == MOD); vol, cen = vol_centroid(Tmod); cy_stop = float(cen[1] + TRAVEL); cy_seat = cy_stop + SL; tray = ACC['trayLatched']; lug = ACC['lugLatched']; strip_y = V['strip']['y']
    Tlug = lambda xf: C.tris((C.part == MOD) & (C.piece == 'mq_m_stop_lug'), xf)[0]; Tblk, _ = C.tris(C.piece == 'mq_b_stop_block'); Tlip, _ = C.tris(C.piece == 'mq_lip'); Tsup = lambda xf: C.tris(np.isin(C.part, group), xf)[0]
    xl = lifted(90.0, 0.0); xo = lifted(90.0, SL); xs = module(TRAVEL + SL, 0.0, False)
    lug_min = min(float(dist_local(Tlug(lifted(90.0, float(s))), np.concatenate([TF, Tsup(lifted(90.0, float(s)))]), 10.0)) for s in np.linspace(0, SL, 15))
    load = {'moduleVolumeCm3': round(vol, 0), 'volumeCentroidLatched': [round(float(v), 2) for v in cen], 'centroidNote': 'equal-density volume centroid of the module solids: an estimate, the P0 source defines no mass',
            'atStop': {'trayY': [tray[0] + TRAVEL, tray[1] + TRAVEL], 'trayOnRailsCm': round(ACC['railEndY'] - (tray[0] + TRAVEL), 2), 'centroidY': round(cy_stop, 2), 'centroidBeyondRailEndsCm': round(cy_stop - ACC['railEndY'], 2),
                       'trayOnStripsY': [max(tray[0] + TRAVEL, strip_y[0]), min(tray[1] + TRAVEL, strip_y[1])], 'centroidOverStrips': bool(strip_y[0] < cy_stop < min(tray[1] + TRAVEL, strip_y[1])),
                       'withoutSupport': 'the tray lies on the rail ends for %.1f cm and the centroid is %.1f cm beyond them: the module tips out unless a hand or a support carries it' % (ACC['railEndY'] - (tray[0] + TRAVEL), cy_stop - ACC['railEndY'])},
            'lift': {'camShaftsY': [YC1, yc2], 'centroidBetweenCamShaftsAtStop': bool(YC1 - CAM_T < cy_stop < yc2 + CAM_T), 'centroidFromRearCamCm': round(cy_stop - YC1, 2), 'liftCm': LIFT, 'lugBottomRaised': lug[2] + LIFT, 'stopBlockTop': ACC['stopBlockTop'],
                     'lugOverStopBlockCm': round(lug[2] + LIFT - ACC['stopBlockTop'], 2), 'lugToStopBlockMeasured': round(float(dist_local(Tlug(xl), Tblk, 10.0)), 2), 'lugToAnythingDuringSlideMinCm': round(lug_min, 2),
                     'trayToStripsCm': round(float(dist_local(C.tris((C.part == MOD) & (C.piece == 'mq_m_tray'), xl)[0], C.tris(C.part == P['strips'], xl)[0], 5.0)), 2)},
            'seat': {'slideBeyondStopCm': SL, 'totalTravelCm': TRAVEL + SL, 'trayY': [tray[0] + TRAVEL + SL, tray[1] + TRAVEL + SL], 'centroidY': round(cy_seat, 2), 'centroidBetweenCamShafts': bool(YC1 < cy_seat < yc2),
                     'lugToKeeperTabsCm': round(float(dist_local(Tlug(xs), C.tris(C.piece == 'mh_%s_keeper_tab' % tag.lower())[0], 5.0)), 2), 'trayRearOutOfLipCm': round(tray[0] + TRAVEL + SL - LIP_Y, 2),
                     'moduleRearToLipCm': round(float(C.tris(C.part == MOD, xs)[0].reshape(-1, 3)[:, 1].min()) - LIP_Y, 2)}}
    if tag == 'A':
        legy = sum(V['legs']['y']) / 2; hy = V['hinge']['y']
        load['path'] = {'bearingPoints': ['two hinge brackets on the cabinet face under the sill (y %.1f, z %.1f)' % (hy, V['hinge']['z']), 'two legs on the deck (y %.1f)' % legy], 'centroidAtStopFromHingeCm': round(cy_stop - hy, 2), 'centroidAtSeatFromHingeCm': round(cy_seat - hy, 2),
                        'spanCm': round(legy - hy, 2), 'shareOnLegsAtStop': round((cy_stop - hy) / (legy - hy), 2), 'shareOnLegsAtSeat': round((cy_seat - hy) / (legy - hy), 2), 'centroidInsideAtStop': bool(hy < cy_stop < legy), 'centroidInsideAtSeat': bool(hy < cy_seat < legy)}
    else:
        wy = V['wheels']['y']; wx = V['wheels']['x']; zc = float(cen[2])
        load['path'] = {'bearingPoints': ['four castors on the deck (y %.1f / %.1f, x %.0f / %.0f)' % (wy[0], wy[1], wx[0], wx[1]), 'while docked: two cones in the sockets + latch on the keeper bar hold the cart against rolling and tipping'],
                        'centroidAtStopInsideRearWheelsCm': round(cy_stop - wy[0], 2), 'centroidAtSeatFromRearWheelsCm': round(cy_seat - wy[0], 2), 'centroidAtSeatFromFrontWheelsCm': round(wy[1] - cy_seat, 2), 'centroidHeightCm': round(zc, 1),
                        'tipAngleAcrossDegAtSeat': round(math.degrees(math.atan(min(cy_seat - wy[0], wy[1] - cy_seat) / zc)), 1), 'tipAngleAlongDeg': round(math.degrees(math.atan(min(float(cen[0]) - wx[0], wx[1] - float(cen[0])) / zc)), 1),
                        'centroidInsideAtStop': bool(wy[0] < cy_stop < wy[1]), 'centroidInsideAtSeat': bool(wy[0] < cy_seat < wy[1])}
    out['load'] = load
    # ---- space
    aisle = SB_LIP - LIP_Y; sp = {'aisleBetweenLipsCm': round(aisle, 1), 'doorOpeningY': list(DOOR_Y), 'capsuleR': CAP_R}
    def foot(xf, parts): T = C.tris(np.isin(C.part, parts), xf)[0]; return bb(T)
    ready = foot({}, group); seated_all = foot(xs, movers); outer_ready = ready[1][1]; outer_seat = seated_all[1][1]
    sp['deployed'] = {'supportBox': ready, 'outerEdgeY': outer_ready, 'withModuleSeatedOuterY': outer_seat, 'laneToStarboardLipCm': round(SB_LIP - outer_seat, 1), 'doorOpeningLeftFreeCm': round(DOOR_Y[1] - max(outer_seat, DOOR_Y[0]), 1), 'laneTakesCapsule': bool(SB_LIP - outer_seat >= 2 * CAP_R and DOOR_Y[1] - max(outer_seat, DOOR_Y[0]) >= 2 * CAP_R)}
    hand = np.array([-300.0, -341.6, 92.0]); sx = -300.0; stand = {}
    for nm, sy in (('capsule', outer_seat + CAP_R + 2.0), ('shinsAgainstSupport', outer_ready + SHIN)):
        Tall, _ = C.tris(np.isin(C.part, movers), xs); stand[nm] = {'at': [sx, round(sy, 1)], 'toSupportAndModuleSeated': round(cap_dist(Tall, sx, sy, CAP_R), 1) if nm == 'capsule' else None, 'toStarboardLipCm': round(SB_LIP - (sy + CAP_R), 1),
                     'reachToHandleLatchedCm': round(sy - hand[1], 1), 'reachToHandleAtStopCm': round(sy - hand[1] - TRAVEL, 1), 'reachToHandleAtSeatCm': round(sy - hand[1] - TRAVEL - SL, 1), 'handleHeight': 92.0,
                     'isolatorKnobBehindCm': round(-192.5 - sy, 1)}
    sp['stand'] = stand
    if tag == 'A':
        stw = foot(ST['a_stowed'], group); sp['stowed'] = {'box': stw, 'proudOfFaceCm': round(stw[1][1] - FACE_Y, 1), 'lowestZ': stw[0][2], 'aisleLeftCm': round(SB_LIP - stw[1][1], 1), 'heightBand': [stw[0][2], stw[1][2]],
                                                         'lengthLimit': 'the hinge sits %.1f cm above the deck, so the frame can be at most about %.0f cm long: it brings the module %.0f cm beyond the stop and no further' % (V['hinge']['z'], V['hinge']['z'] - 2.0, SL)}
        sp['limits'] = {'moduleRearToLipAtSeatCm': load['seat']['moduleRearToLipCm'], 'note': 'on the frame the module rear (sockets) stands %.1f cm in front of the lip: the rear of the module and the bay behind it cannot be reached; top, front and both ends can' % load['seat']['moduleRearToLipCm'],
                        'takeAway': 'the frame cannot leave the cabinet: taking the module out of the room still means carrying it'}
    else:
        pk = foot(ST['b_parked'], group); ld = foot(ST['b_landed'], movers); dk = foot(xs, movers); empty = ready
        diag = lambda b_: round(math.hypot(b_[1][0] - b_[0][0], b_[1][1] - b_[0][1]), 1)
        sp['parkedEmpty'] = {'box': pk, 'toPortLipCm': round(pk[0][1] - LIP_Y, 1), 'toStarboardLipCm': round(SB_LIP - pk[1][1], 1), 'aisleTakenFromEndWallCm': round(pk[1][0] + 400.0, 1), 'frontEdgeX': pk[1][0]}
        sp['landedWithModule'] = {'box': ld, 'toPortLipCm': round(ld[0][1] - LIP_Y, 1), 'toStarboardLipCm': round(SB_LIP - ld[1][1], 1), 'aisleTakenFromEndWallCm': round(ld[1][0] + 400.0, 1), 'moduleRearToEndWallCm': round(float(C.tris(C.part == MOD, ST['b_landed'])[0].reshape(-1, 3)[:, 0].min()) + 400.0, 1),
                                  'bayOpeningFreeX': [max(-366.0, ld[1][0]), -234.0], 'aisleLengthLeftToDoorCm': round(-204.0 - ld[1][0], 1)}
        sp['turning'] = {'emptyPlan': [round(empty[1][0] - empty[0][0], 1), round(empty[1][1] - empty[0][1], 1)], 'emptyDiagonalCm': diag(empty), 'loadedPlan': [round(dk[1][0] - dk[0][0], 1), round(dk[1][1] - dk[0][1], 1)], 'loadedDiagonalCm': diag(dk),
                         'aisleBetweenLipsCm': round(aisle, 1), 'marginEachSideLoadedCm': round((aisle - diag(dk)) / 2, 1), 'fits': bool(diag(dk) < aisle)}
        sp['doorPassage'] = {'loadedWidthCm': round(dk[1][1] - dk[0][1], 1), 'loadedLengthCm': round(dk[1][0] - dk[0][0], 1), 'doorClearCm': 90.0, 'restRoomCorridorCm': 172.0, 'passesLengthwise': bool(dk[1][1] - dk[0][1] < 90.0), 'heightCm': round(dk[1][2], 1)}
        sp['limits'] = {'firstGrab': 'the cart is %.0f cm deep: by the capsule rule the first grab of the handle is %.0f cm away (%.0f with the shins against the cart): a long reach, the pull gets shorter as the module comes' % (ready[1][1] - ready[0][1], stand['capsule']['reachToHandleLatchedCm'], stand['shinsAgainstSupport']['reachToHandleLatchedCm']),
                        'turnMargin': 'turning the loaded cart end for end needs a %.0f cm circle in a %.1f cm aisle: %.1f cm each side' % (diag(dk), aisle, (aisle - diag(dk)) / 2), 'noPushHandle': 'the cart has no push handle of its own; it is moved by its frame or the module handle',
                        'holdDown': 'the stop lugs between the keeper tabs hold the module fore and aft; nothing holds it down: a strap is a formal-stage item'}
    out['space'] = sp
    # ---- clearances worth stating
    cl = {'supportToFixedAuthoredCm': round(float(dist_local(Tsup({}), TF, 5.0)), 3), 'supportToModuleLatchedCm': round(float(dist_local(Tsup({}), C.tris(np.isin(C.part, (MOD, HKL, HKR)))[0], 10.0)), 2)}
    if tag == 'A': cl['frameToFixedWhileFoldingMinCm'] = round(min(float(dist_local(C.tris(np.isin(C.part, group), fold(float(a), 1.0))[0], TF, 5.0)) for a in range(-90, 1, 5)), 3); cl['stowedToDeckCm'] = sp['stowed']['lowestZ']
    else:
        Tc, _ = C.tris(C.piece == 'mh_b_cone_rnd'); Tso, _ = C.tris(C.piece == 'mh_b_socket'); Tla, _ = C.tris(C.part == LAT); Tkb, _ = C.tris(C.piece == 'mh_b_keeper_bar'); Tfc, _ = C.tris(C.piece == 'mq_face')
        cl.update({'coneToSocketCm': round(float(dist_local(Tc, Tso, 5.0)), 2), 'latchNoseToKeeperBarCm': round(float(dist_local(Tla, Tkb, 5.0)), 2), 'latchToFaceReleasedCm': round(float(dist_local(C.tris(C.part == LAT, {LAT: rot_x(LR, LP[0], LP[1])})[0], Tfc, 5.0)), 2),
                   'latchNoseOverBarReleasedCm': round(float(dist_local(C.tris(C.part == LAT, {LAT: rot_x(LR, LP[0], LP[1])})[0], Tkb, 5.0)), 2)})
    out['clearances'] = cl
    REP['versions'][tag] = out; print(tag, 'load', json.dumps(load), flush=True); print(tag, 'space', json.dumps(sp), flush=True); print(tag, 'clear', json.dumps(cl), round(time.time() - t0, 1), flush=True)
ALLOW = {IC + '/mq_face': 'the hinge brackets / dock sockets / keeper lugs are let 0.1 cm into the cabinet face sheet', IC + '/machinery_end_wall': 'the parking dock (sockets, keeper lugs) is let 0.1 cm into the end wall', IC + '/liner': 'the parking dock stands on the end wall inside the hull liner outline'}
verdict = {}
for tag in TAGS:
    o = REP['versions'][tag]; bad = [g for g in o['crossingsWithExisting'] if g not in ALLOW]; ld = o['load']; sp = o['space']
    ok = (not bad) and not o['coplanar']['pairsAbove1mm2'] and o['minCross2Cm4New'] > 1e-8 and o['sweep']['clean'] and ld['lift']['lugOverStopBlockCm'] > 0 and ld['lift']['lugToAnythingDuringSlideMinCm'] > 0 and ld['atStop']['centroidOverStrips'] \
         and ld['path']['centroidInsideAtStop'] and ld['path']['centroidInsideAtSeat'] and sp['deployed']['laneTakesCapsule'] and sp['stand']['capsule']['toStarboardLipCm'] > 0
    if tag == 'B': ok = ok and sp['turning']['fits'] and sp['doorPassage']['passesLengthwise'] and sp['parkedEmpty']['toPortLipCm'] > 0 and sp['landedWithModule']['toStarboardLipCm'] > 0
    verdict[tag] = {'pass': bool(ok), 'unexpectedJoins': bad, 'allowedJoins': {g: ALLOW[g] for g in o['crossingsWithExisting'] if g in ALLOW}}
REP['verdict'] = verdict
json.dump(REP, open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else float(o))
print('VERDICT', json.dumps(verdict))
