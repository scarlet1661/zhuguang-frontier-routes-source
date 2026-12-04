# TL26 probe service position study (Claude): checks of A / B against the current ship (pieces_now = candidate-canopy-inner-frame-a, isNew cleared).
#  joins     crossings between the new triangles and the ship, by piece pair (allowed: let into the mount beam / pedestal, knuckles half in the saddle block); joins inside the version
#  rest      distance from the fixed new pieces (ProbeMount) to the parked head, forearm, cartridge and straps (the designed contacts)
#  turret    fixed new pieces vs the turret sweep rule (r 21 above z 100.4 about the slew axis)
#  probe     turret, links, head (+ knuckles), cartridge, straps (+ levers) through the whole P0 sequence (31 poses per leg) against the fixed new pieces; the stowed contact reported apart
#  strap     straps (+ latch pins; B: thrown levers riding on them) swung 0 -> -90 deg about the hinge every 2 deg against everything that stays
#  lever     B: levers thrown 0 -> -90 deg about their pins every 5 deg against the head, cartridge, straps, wrist
#  lift      cartridge lifted 16 cm then drawn 10 cm towards the player (straps open) against everything that stays
#  stand     R4 route capsule margins; the standing capsule at the R4 end against the fixed new pieces and the clamped assembly; hand reach from the standing point
#  sight     pilot's 81 sampling-zone points (now 78 / 81), point by point, straps and levers riding on the head
#  mesh      UE degenerate limit, coplanar overlap > 1 mm2 between a new triangle and any triangle of the ship
# Usage: python -B pr_check.py <staging-p0 dir> <work dir> [tags, default A,B]   (the formal B run: tag B on the formal pieces_B.npz; a strap piece named *_barrel is coaxial
#        with the hinge and half let into the saddle block like the knuckles, so it is reported apart from the strap sweep instead of being swung)
import sys, os, json, math, collections, time
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
P0, WORK = sys.argv[1:3]; TAGS = tuple(sys.argv[3].split(',')) if len(sys.argv) > 3 else ('A', 'B')
MECH = {m['id']: m for m in B.jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}; LAY = B.jl(os.path.join(P0, 'data', 'layout.json')); LO = B.jl(os.path.join(WORK, 'data', 'layout.json'))
PL = B.jl(os.path.join(WORK, 'data', 'placements.json'))['states']
HEAD, STRAP, MOUNT, CART, FORE, PLT = 'SM_TL26_Probe_Head', 'SM_TL26_ProbeStrap', 'SM_TL26_ProbeMount', 'SM_TL26_SampleCartridge', 'SM_TL26_Probe_Fore', 'SM_TL26_ServicePlatform'
CARR = 'SM_TL26_CoreCarrier'                                                           # B3: rides inside the canister, always takes the cartridge's transform
UNDER = {'A': [], 'B': ['pr_b_foot']}                                                  # fixed new pieces under the turret (top <= the pedestal top): reported apart from the sweep
LEVERS = LO['leverParts']; HX, HZ = 882.7, 127.3; PINS = LO['pins']; SLEW = np.array(LO['turretSweep'].get('axis', [900.0, 280.0]))
grp = lambda S, o: S.part[o] + '/' + S.piece[o]
def box_sel(T, lo, hi, pad): return ((T.max(1) >= lo - pad) & (T.min(1) <= hi + pad)).all(1)
def dist_local(A, Bt, pad=40.0):
    if not len(A) or not len(Bt): return None
    m = box_sel(Bt, A.reshape(-1, 3).min(0), A.reshape(-1, 3).max(0), pad)
    if not m.any(): return 1e9
    B2 = Bt[m]; m2 = box_sel(A, B2.reshape(-1, 3).min(0), B2.reshape(-1, 3).max(0), pad); A2 = A[m2]; best = 1e9
    for s0 in range(0, len(A2), 1500):
        ch = A2[s0:s0 + 1500]; mm = box_sel(B2, ch.reshape(-1, 3).min(0), ch.reshape(-1, 3).max(0), min(best, pad))
        if mm.any():
            best = min(best, B.tri_dist(ch, B2[mm]))
            if best == 0.0: return 0.0
    return best
def nearest(S, A, Bt, Ob, d):
    m = box_sel(Bt, A.reshape(-1, 3).min(0), A.reshape(-1, 3).max(0), d + 1.0); best = (1e9, None)
    for g in sorted({grp(S, o) for o in Ob[m]}):
        mm = m & np.array([grp(S, o) == g for o in Ob]); dd = dist_local(A, Bt[mm], d + 1.0)
        if dd is not None and dd < best[0]: best = (dd, g)
    return best[1]
def cross_by(S, A, OA, T, OT):
    out = collections.Counter()
    for pc in sorted(set(S.piece[OA])):
        a = A[S.piece[OA] == pc]; m = box_sel(T, a.reshape(-1, 3).min(0), a.reshape(-1, 3).max(0), 1e-6)
        for g in sorted({grp(S, o) for o in OT[m]}):
            mm = m & np.array([grp(S, o) == g for o in OT]); n = 0
            for s0 in range(0, len(a), 600):
                ch = a[s0:s0 + 600]; k = box_sel(T[mm], ch.reshape(-1, 3).min(0), ch.reshape(-1, 3).max(0), 1e-6)
                if k.any(): n += B.crossings(ch, T[mm][k])
            if n: out[(pc, g)] += n
    return out
def dist_by(S, A, T, OT, pad=12.0, top=8):
    best = {}; m = box_sel(T, A.reshape(-1, 3).min(0), A.reshape(-1, 3).max(0), pad)
    for g in sorted({grp(S, o) for o in OT[m]}):
        mm = m & np.array([grp(S, o) == g for o in OT]); d = dist_local(A, T[mm], pad); best[g] = round(float(d), 2)
    return dict(sorted(best.items(), key=lambda kv: kv[1])[:top])
# probe frames (as sx_check / g3_check)
PR = MECH['probe']; POS = {k: np.array(v['angles']) for k, v in PR['poses'].items()}; SEQ = PR['sequence']; SLEW = np.array(PR['slewAxisUECm']); J1Z = PR['shoulderZ']; L1, L2, L3 = PR['linksCm']
ARM = ['SM_TL26_Probe_Turret', 'SM_TL26_Probe_Upper', FORE, HEAD]
def frames(psi, a1, a2, a3):
    e = np.array([math.cos(math.radians(psi)), math.sin(math.radians(psi)), 0.0]); z = np.array([0, 0, 1.0]); n = np.cross(e, z)
    d = lambda a: e * math.cos(math.radians(a)) + z * math.sin(math.radians(a))
    def FR(o, x):
        M = np.eye(4); M[:3, 0] = x; M[:3, 1] = n; M[:3, 2] = np.cross(x, n); M[:3, 3] = o; return M
    J1 = np.array([SLEW[0], SLEW[1], J1Z]); J2 = J1 + L1 * d(a1); J3 = J2 + L2 * d(a2)
    return dict(zip(ARM, (FR(np.array([SLEW[0], SLEW[1], 100.0]), e), FR(J1, d(a1)), FR(J2, d(a2)), FR(J3, d(a3)))))
INV0 = {k: np.linalg.inv(v) for k, v in frames(*POS['stowed']).items()}
NOW = B.Pieces(os.path.join(WORK, 'data', 'pieces_now.npz'))
REP = {'note': 'CPU preview checks; flags installed / unrealVerified / gpuVerified false; nothing exported', 'base': LO['base'], 'versions': {}}
v_now, b_now, tip_now = B.pilot_zone_sight(NOW, MECH, LAY)
REP['sightNow'] = {'visible': int(v_now.sum()), 'of': len(v_now), 'blockers': b_now, 'probeTipSeen': tip_now, 'state': 'helm_seat t1 (80 deg), probe sample, port_cover t1'}
print('now sight', int(v_now.sum()), b_now, flush=True)
STAND = np.array(LO['station']['standing'] + [LO['station']['deckZ']]); CAPR, CAPH = LAY['capsule']['radius'], LAY['capsule']['height']
def cap_margin(T):
    """plan distance from the standing axis to triangles below the capsule top, minus the radius"""
    m = T[:, :, 2].min(1) < STAND[2] + CAPH
    if not m.any(): return 1e9
    P = T[m].reshape(-1, 3)[:, :2]; return round(float(np.linalg.norm(P - STAND[:2], axis=1).min() - CAPR), 1)          # vertex-based (edges are short here)
ALLOWED = {'A': {MOUNT + '/beam', HEAD + '/carrier_saddle'}, 'B': {MOUNT + '/beam', MOUNT + '/pedestal', HEAD + '/carrier_saddle', STRAP + '/carrier_strap'}}   # STRAP/carrier_strap: the formal hinge barrel round the hoop end
SHOULDER = np.array([STAND[0], STAND[1], 134.0]); REACH_OK = 75.0
for tag in TAGS:
    t0 = time.time(); S = B.Pieces(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag)); R = collections.OrderedDict()
    A, OA = S.tris(S.new); T, OT = S.tris(~S.new); R['newFaces'] = int(S.new.sum()); R['newTris'] = int(len(A)); R['pieces'] = {k: int(v) for k, v in collections.Counter(S.part[S.new] + '/' + S.piece[S.new]).items()}
    cr = cross_by(S, A, OA, T, OT); R['joinsWithShip'] = {'%s x %s' % k: v for k, v in sorted(cr.items())}; R['unintendedJoins'] = {'%s x %s' % k: v for k, v in sorted(cr.items()) if k[1] not in ALLOWED[tag]}
    inner = collections.Counter(); pcs = sorted(set(S.piece[OA]))
    for i, p1 in enumerate(pcs):
        a = A[S.piece[OA] == p1]
        for p2 in pcs[i + 1:]:
            b = A[S.piece[OA] == p2]; m = box_sel(b, a.reshape(-1, 3).min(0), a.reshape(-1, 3).max(0), 1e-6)
            if m.any():
                n = B.crossings(a, b[m])
                if n: inner[(p1, p2)] += n
    R['joinsInside'] = {'%s x %s' % k: v for k, v in sorted(inner.items())}
    print(tag, 'joins', R['joinsWithShip'], '| inside', R['joinsInside'], round(time.time() - t0, 1), flush=True)
    # ------------------------------------------------ rest contacts: fixed new pieces vs the parked assembly
    FIX = A[S.part[OA] == MOUNT]; OF = OA[S.part[OA] == MOUNT]; mov_parts = ARM + [CART, CARR, STRAP] + LEVERS
    R['restContactsCm'] = dist_by(S, FIX, T, OT, 12.0, 10)
    newhead = A[S.part[OA] == HEAD]; R['knucklesCm'] = dist_by(S, newhead, T, OT, 4.0, 6) if len(newhead) else {}
    # ------------------------------------------------ turret rule
    P = FIX.reshape(-1, 3); hi = P[P[:, 2] > 100.4]; rmin = float(np.linalg.norm(hi[:, :2] - SLEW, axis=1).min()) if len(hi) else 1e9
    R['turretRule'] = {'minRadiusAboveZ100Cm': round(rmin, 1), 'ruleCm': 21.0, 'ok': rmin >= 21.0}
    # ------------------------------------------------ probe sweep
    mov_mask = np.isin(S.part, mov_parts); keepF = ~np.isin(S.piece[OF], UNDER[tag]); FIXs, OFs = FIX[keepF], OF[keepF]
    def moving(fr):
        M3 = fr[HEAD] @ INV0[HEAD]; xf = {p: fr[p] @ INV0[p] for p in ARM}; xf.update({p: M3 for p in [CART, CARR, STRAP] + LEVERS}); return S.tris(mov_mask, xf)
    legs = []; stowed = None
    for a_, b_ in zip(SEQ, SEQ[1:]):
        lw = (1e9, None, None, None)
        for s in np.linspace(0, 1, 31):
            fr = frames(*(POS[a_] + (POS[b_] - POS[a_]) * s)); Tm, Om = moving(fr); d = dist_local(Tm, FIXs, 30.0)
            at_stowed = (a_ == 'stowed' and s == 0) or (b_ == 'stowed' and s == 1)
            if at_stowed:
                if stowed is None: stowed = {'distanceCm': round(d, 2), 'fixed': nearest(S, Tm, FIXs, OFs, d), 'moving': nearest(S, FIXs, Tm, Om, d)}
                continue
            if d < lw[0]: lw = (d, Tm, Om, round(float(s), 3))
        legs.append({'from': a_, 'to': b_, 'minDistanceCm': round(lw[0], 2), 'fixed': nearest(S, lw[1], FIXs, OFs, lw[0]) if lw[0] < 30 else None, 'moving': nearest(S, FIXs, lw[1], lw[2], lw[0]) if lw[0] < 30 else None, 'at': lw[3]})
    R['probeSweep'] = {'method': 'turret, links, head with knuckles, cartridge with core carrier, straps%s on the head frame vs the fixed new pieces (%s); 31 joint-interpolated poses per leg of the P0 sequence; the stowed pose itself reported apart'
                       % (' and levers' if tag == 'B' else '', 'all' if not UNDER[tag] else 'without ' + ', '.join(UNDER[tag])), 'stowedPose': stowed, 'legs': legs, 'worstMovingCm': min(l['minDistanceCm'] for l in legs)}
    if UNDER[tag]:
        uf = FIX[~keepF]; yb = S.part_tris('SM_TL26_Probe_Turret'); R['probeSweep']['underTurret'] = {'pieces': UNDER[tag], 'topZ': round(float(uf[:, :, 2].max()), 2), 'yokeBaseBottomZ': round(float(yb[:, :, 2].min()), 2),
                                                                                                        'gapCm': round(float(yb[:, :, 2].min() - uf[:, :, 2].max()), 2), 'note': 'flat top under the yoke base, like the pedestal top; the gap holds at every slew angle'}
    print(tag, 'probe', R['probeSweep']['stowedPose'], R['probeSweep']['worstMovingCm'], R['probeSweep'].get('underTurret'), round(time.time() - t0, 1), flush=True)
    # ------------------------------------------------ strap sweep (0 -> -90 every 2 deg) vs everything that stays (the ship without strap / levers / cartridge, plus the fixed new pieces); cartridge apart
    stay_m = ~np.isin(S.part, [STRAP, CART, CARR] + LEVERS); TS, OS = S.tris(stay_m); cart = np.concatenate([S.part_tris(CART), S.part_tris(CARR)])
    isbar = (S.part == STRAP) & np.char.endswith(S.piece.astype('U'), '_barrel'); strap_all = S.part_tris(STRAP); strap = S.tris((S.part == STRAP) & ~isbar)[0]; barrel = S.tris(isbar)[0] if isbar.any() else None
    lev = {p: S.part_tris(p) for p in LEVERS if (S.part == p).any()}; RPIN = {p: np.array(PL['levers_thrown'][p]) for p in lev}
    sad = TS[np.array([grp(S, o) == HEAD + '/carrier_saddle' for o in OS])]; sw = []
    for a in np.arange(0.0, -90.0 - 1e-6, -2.0):
        RHa = B.rot_about((HX, 0.0, HZ), (0, 1, 0), a); Tm = np.concatenate([B.xform(strap, RHa)] + [B.xform(lev[p], RHa @ RPIN[p]) for p in lev])
        sw.append((float(a), dist_local(Tm, TS, 20.0), dist_local(Tm, cart, 20.0), Tm, int(B.crossings(Tm, sad)), int(B.crossings(Tm, cart))))
    body = [v for v in sw if v[0] <= -4.0]; w1 = min(body, key=lambda v: v[1]); w2 = min(body, key=lambda v: v[2])
    R['strapSweep'] = {'method': 'straps and latch pins%s rotated about the hinge 0 to -90 deg every 2 deg; exact triangle distance to what stays and to the cartridge; the hoop end at the hinge rubs the saddle block by design (0 to 0.2 cm) and the hoop top leaves the rod tangentially, so crossings with the block and the cartridge are counted at every step' % (' with the thrown levers' if tag == 'B' else ''),
                       'startCm': {'stays': round(sw[0][1], 2), 'cartridge': round(sw[0][2], 2)}, 'minToStaysCm': round(w1[1], 2), 'atDeg': w1[0], 'nearestStay': nearest(S, w1[3], TS, OS, w1[1]) if w1[1] < 20 else None,
                       'saddleBlockCrossings': int(sum(v[4] for v in sw)), 'cartridgeCrossingsByDeg': {str(int(v[0])): v[5] for v in sw if v[5]}, 'cartridgeCrossingsFrom4Deg': int(sum(v[5] for v in body)),
                       'minToCartridgeCm': round(w2[2], 2), 'atDegCartridge': w2[0],
                       'cartridgeCmByDeg': {str(int(v[0])): round(v[2], 2) for v in sw if int(v[0]) in (-4, -10, -20, -30, -45, -60, -90)}, 'openCm': {'stays': round(sw[-1][1], 2), 'cartridge': round(sw[-1][2], 2)}}
    if barrel is not None:
        R['strapSweep']['barrel'] = {'pieces': sorted(set(S.piece[isbar])), 'faces': int(isbar.sum()), 'toCartridgeCm': round(dist_local(barrel, cart, 5.0), 2), 'saddleBlockCrossings': int(B.crossings(barrel, sad)),
                                     'note': 'coaxial with the hinge, half let into the saddle block like the knuckles; it turns in place, so it is left out of the swing above and counted here'}
    print(tag, 'strap', {k: v for k, v in R['strapSweep'].items() if k != 'method'}, round(time.time() - t0, 1), flush=True)
    # ------------------------------------------------ lever throw (B): vs everything but the levers and their own latch pins (the boss sits 0.1 off the pin end at every angle)
    if lev:
        lw = (1e9, None, None); TL, OL = S.tris(~np.isin(S.part, LEVERS) & ~((S.part == STRAP) & (S.piece == 'carrier_latch')))
        for a in np.arange(0.0, -90.0 - 1e-6, -5.0):
            Tm = np.concatenate([B.xform(lev[p], B.rot_about((0.0, yc, 135.0), (1, 0, 0), a)) for p, yc in zip(LEVERS, PINS)]); d = dist_local(Tm, TL, 15.0)
            if d < lw[0]: lw = (d, Tm, float(a))
        R['leverThrow'] = {'method': 'both levers rotated about their pins 0 to -90 deg every 5 deg vs everything but their own latch pins', 'minCm': round(lw[0], 2), 'atDeg': lw[2], 'nearest': nearest(S, lw[1], TL, OL, lw[0]) if lw[0] < 15 else None}
        print(tag, 'lever', R['leverThrow'], flush=True)
    # ------------------------------------------------ take-off path (straps open, levers thrown): the rod slides -X out of the half-round saddle cut over the knuckles and the open straps, then lifts
    RH = np.array(PL['taken_off'][STRAP]); openT = np.concatenate([B.xform(strap_all, RH)] + [B.xform(lev[p], RH @ RPIN[p]) for p in lev]); stay2 = np.concatenate([TS, openT])
    TT = np.array(PL['taken_off'][CART])[:3, 3]; path = [(TT[0] * s, 0.0, 0.0) for s in np.linspace(0, 1, 9)] + [(TT[0], 0.0, TT[2] * s) for s in np.linspace(0, 1, 6)[1:]]; lp = []
    for dx, dy, dz in path:
        M = np.eye(4); M[:3, 3] = [dx, dy, dz]; Tm = B.xform(cart, M); lp.append(((dx, dy, dz), dist_local(Tm, stay2, 20.0), Tm, int(sum(B.crossings(Tm[s0:s0 + 600], stay2[box_sel(stay2, Tm.reshape(-1, 3).min(0), Tm.reshape(-1, 3).max(0), 1e-6)]) for s0 in range(0, len(Tm), 600)))))
    body = lp[1:]; w = min(body, key=lambda v: v[1])
    R['takeOffPath'] = {'method': 'cartridge with core carrier drawn 0..%g cm towards the player (9 steps) then lifted 0..%g cm (5 steps), straps open%s; exact distance and crossings against everything that stays' % (-TT[0], TT[2], ', levers thrown' if lev else ''),
                        'seatedCm': round(lp[0][1], 2), 'minAlongPathCm': round(w[1], 2), 'atCm': [float(v) for v in w[0]], 'nearest': (nearest(S, w[2], TS, OS, w[1]) if w[1] < 20 else None), 'crossingsAlongPath': int(sum(v[3] for v in lp[1:])), 'endCm': round(lp[-1][1], 2)}
    print(tag, 'takeoff', {k: v for k, v in R['takeOffPath'].items() if k != 'method'}, round(time.time() - t0, 1), flush=True)
    # ------------------------------------------------ standing: route margins, capsule, reach
    R['routes'] = B.route_margins(S, LAY, ['R4_probe_service'], [MOUNT] + LEVERS)
    clamped = np.concatenate([S.part_tris(p) for p in mov_parts if (S.part == p).any()])
    R['standingCapsule'] = {'standing': STAND.tolist(), 'radius': CAPR, 'fixedNewMarginCm': cap_margin(FIX), 'clampedAssemblyMarginCm': cap_margin(clamped), 'railMarginCm': cap_margin(S.part_tris(PLT)),
                            'takenOffCartridgeMarginCm': cap_margin(B.xform(cart, np.array(PL['taken_off'][CART]))), 'note': 'the taken-off cartridge is held, so a negative margin there means it sits inside the body proxy, not a clearance fault'}
    tg = {'latch pin front': (874.5, PINS[0], 135.0), 'latch pin rear': (874.5, PINS[1], 135.0), 'cartridge grip': (882.7, 252.5, 146.5), 'wrist pin grip': (876.9, 270.0, 135.0)}
    if tag == 'A': tg.update({'hinge pin cap front': (HX, 241.3, HZ), 'hinge pin cap rear': (HX, 263.7, HZ)})
    else: tg.update({'lever paddle front': (872.5, PINS[0], 145.0), 'lever paddle rear': (872.5, PINS[1], 145.0)})
    R['reach'] = {'from': SHOULDER.tolist(), 'limitCm': REACH_OK, 'targetsCm': {k: round(float(np.linalg.norm(np.array(v) - SHOULDER)), 1) for k, v in tg.items()}}
    R['reach']['allWithin'] = all(v <= REACH_OK for v in R['reach']['targetsCm'].values())
    print(tag, 'stand', R['routes'], R['standingCapsule'], R['reach']['targetsCm'], flush=True)
    # ------------------------------------------------ sight (straps / levers ride on the head: rename for the kit)
    class Sub: pass
    S2 = Sub(); S2.n, S2.off, S2.pts, S2.piece, S2.new, S2.zone = S.n, S.off, S.pts, S.piece, S.new, S.zone; S2.part = np.where(np.isin(S.part, [STRAP] + LEVERS), HEAD, S.part); S2.tris = lambda mask, xf=None, S2=S2: B.Pieces.tris(S2, mask, xf)
    v, b, tip = B.pilot_zone_sight(S2, MECH, LAY); R['sight'] = {'visible': int(v.sum()), 'of': len(v), 'blockers': b, 'probeTipSeen': tip, 'samePointsAsNow': bool((v == v_now).all()), 'newlyBlocked': int((v_now & ~v).sum())}
    deg, ov = B.mesh_checks(S); R['minCross2'] = deg; R['ueDegenerateOk'] = deg >= 1e-8; R['coplanar'] = ov
    R['criteria'] = {'no unintended join with the ship': not R['unintendedJoins'], 'fixed pieces outside r 21 above z 100.4': R['turretRule']['ok'], 'probe sequence >= 2 cm from the fixed pieces away from the stowed pose': R['probeSweep']['worstMovingCm'] >= 2.0,
                     'strap swing: no crossing with the saddle block at any step, none with the cartridge from -4 deg on (the hoop sits on the rod at 0 deg); >= 1 cm from the cartridge when open': R['strapSweep']['saddleBlockCrossings'] == 0 and R['strapSweep']['cartridgeCrossingsFrom4Deg'] == 0 and R['strapSweep']['openCm']['cartridge'] >= 1.0,
                     'take-off path: no crossing, >= 0.1 cm from what stays': R['takeOffPath']['crossingsAlongPath'] == 0 and R['takeOffPath']['minAlongPathCm'] >= 0.1,
                     'R4 route capsule margin >= 3 cm; standing capsule >= 3 cm from the fixed pieces': all(x['marginToCapsuleCm'] >= 3 for x in R['routes'].values()) and R['standingCapsule']['fixedNewMarginCm'] >= 3,
                     'every handle within 75 cm of the shoulder point': R['reach']['allWithin'], 'pilot sight: no newly blocked point': R['sight']['newlyBlocked'] == 0,
                     'mesh: UE degenerate limit, no coplanar overlap > 1 mm2': R['ueDegenerateOk'] and not ov['pairsAbove1mm2']}
    if lev: R['criteria']['lever throw >= 1 cm from everything but its pin'] = R['leverThrow']['minCm'] >= 1.0
    R['passed'] = all(bool(v) for v in R['criteria'].values())
    R['seconds'] = round(time.time() - t0, 1); REP['versions'][tag] = R
    print(tag, json.dumps({k: R[k] for k in ('newTris', 'unintendedJoins', 'turretRule', 'sight', 'minCross2', 'passed')}), '| coplanar', ov, '| rest', R['restContactsCm'], '| FAILED', [k for k, v in R['criteria'].items() if not v], flush=True)
REP['allPassed'] = all(v['passed'] for v in REP['versions'].values())
json.dump(REP, open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
print('PR_CHECK allPassed', REP['allPassed'])
