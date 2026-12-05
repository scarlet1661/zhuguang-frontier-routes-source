# TL26 machinery-room loaded-cart return, A lift-up yoke, formal (Claude): checks. Only the NEW parts, the reissued cart and the NEW travels are verified; the docks, the latch, the lift and
# the 32.3 cm transfer accepted in candidate-machinery-handover-b are replayed (the accepted states must come out matrix for matrix) and swept only to see the pump pass the new parts.
#   geo   (before Blender)  -> data/check-geometry.json
#     replay  every accepted cart state: old parts equal to the base placements
#     joins   crossings between a new triangle and an existing piece (authored pose), grouped; UE degenerate limit; coplanar overlap > 1 mm2
#     sweep   yoke travel, floor lock, pedal beside the lock, accepted transfer with the yoke lowered, undocking, every castor through a full circle at both docks, the 19 demo frames:
#             moving parts against the fixed room and against each other (bearings excepted and listed)
#     hold    what the yoke touches and with what play; castor clearances; hands / foot; wheel contact line against the accepted centroid figures
#     route   route/route.json (formal body, castors as the squares round their swivel circles) against the chosen study's route; exact triangle distances at the demo frames
#   fbx   (after the export) -> data/check.json
#     SM_TL26_ServiceCart against the base file polygon by polygon; six new parts: node / slot / UV / export settings as SM_TL26_Interior_Crew, triangles, bounds
#     collision proposal over the base's 280 boxes -> data/collision-proposal.json + collision-diff.json
# Usage: python -B mrf_check.py <work dir (wMRF)> geo|fbx
import sys, os, json, math, collections, time, copy
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
W, MODE = sys.argv[1:3]; j = os.path.join; LO = B.jl(j(W, 'data', 'layout.json')); PL = B.jl(j(W, 'data', 'placements.json')); DM = B.jl(j(W, 'data', 'demo.json')); SP = B.jl(j(W, 'data', 'split.json')); BASE = LO['base']; PRE = LO['study']
BP = B.jl(j(BASE, 'data', 'placements.json')); ST = {k: {p: np.array(M, float) for p, M in v.items()} for k, v in PL['states'].items()}; BST = {k: {p: np.array(M, float) for p, M in v.items()} for k, v in BP['states'].items()}
FP = LO['formalParts']; CART, YOKE, FLOCK, CAS, RIDE = FP['cart'], FP['yoke'], FP['floorLock'], FP['castors'], FP['ride']; GROUP = LO['cart']['group']; LAT = LO['cart']['latch']; MOD = LO['module']['part']; HKL, HKR = LO['module']['hooks']
IC = 'SM_TL26_Interior_Crew'; STR, SHF, SHR, LNK = 'SM_TL26_CartLiftStrips', 'SM_TL26_CartLiftShaftF', 'SM_TL26_CartLiftShaftR', 'SM_TL26_CartLiftLink'; NEWP = [YOKE, FLOCK] + CAS; PARTS = [CART] + NEWP
PP = np.array(LO['cart']['parkTransform'], float); PI = np.linalg.inv(PP); V = LO['cart']['B']; LF = LO['cart']['lift']; ACC = LO['accepted']; I4 = np.eye(4)
TRAVEL = ACC['travel']; ZS = LF['shaftZ']; CAM_L, CAM_T = LF['camHalf']; YC1 = LF['rearShaftY']; YC2 = V['camShafts']['frontY']; SL = V['slide']; LP = V['dock']['latch']['pivot']; LR = V['dock']['latch']['release']
YST = LO['yoke']['stroke']; FLD = LO['floorLock']['drop']; AXB = LO['castor']['axisBay']; REL = np.linalg.inv(BST['cart_stop'][MOD]) @ BST['cart_stop'][HKL]; OLD = GROUP + [MOD, HKL, HKR]; movers = tuple(GROUP + [MOD, HKL, HKR] + RIDE)
def tr(dx, dy, dz): M = np.eye(4); M[:3, 3] = (dx, dy, dz); return M
def rot_x(deg, cy, cz): return B.rot_about((0.0, cy, cz), (1, 0, 0), deg)
def rot_z(deg, cx, cy): return B.rot_about((cx, cy, 0.0), (0, 0, 1), deg)
def state(T=PP, theta=0.0, latch=0.0, mod=None, yoke=0.0, lock=0.0, cas=None):
    """as mrf_states.py: T bay -> world of the cart; lift lever 0..90; latch 0..LR; mod None or (dy beyond the stop, hooks released); yoke 0..28 raised; lock 0 set .. FLD released; cas {castor: deg}"""
    off = CAM_L * math.sin(math.radians(theta)) + CAM_T * math.cos(math.radians(theta)) - CAM_T; own = {p: I4 for p in GROUP + RIDE}
    own[STR] = tr(0, 0, off); own[SHF] = rot_x(-theta, YC2, ZS); own[SHR] = rot_x(-theta, YC1, ZS); own[LNK] = tr(0, -3.0 * math.sin(math.radians(theta)), 3.0 * (1 - math.cos(math.radians(theta)))); own[LAT] = rot_x(latch, LP[0], LP[1])
    own[YOKE] = tr(0, 0, yoke); own[FLOCK] = tr(0, 0, lock)
    for c, a in (cas or {}).items(): own[c] = rot_z(a, *AXB[c])
    st = {p: T @ M @ PI for p, M in own.items()}
    if mod is not None: M = T @ tr(0, TRAVEL + mod[0], off); st[MOD] = M; st[HKL] = st[HKR] = (M @ REL if mod[1] else M)
    return st
same = lambda a, b, parts: all(np.allclose(a.get(p, I4), b.get(p, I4), atol=1e-6) for p in parts)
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
C = B.Pieces(j(W, 'data', 'pieces.npz')); tri = lambda part: int(sum(C.n[f] - 2 for f in np.flatnonzero(C.part == part))); R2 = lambda v: round(float(v), 2) + 0.0
if MODE == 'geo':
    t0 = time.time(); REP = collections.OrderedDict(); REP['note'] = 'CPU checks (numpy, exact triangle tests); flags installed / unrealVerified / gpuVerified false'
    # ---- replay of the accepted states
    names = ('cart_docked', 'cart_stop', 'cart_lifted', 'cart_out', 'cart_seated', 'cart_rolled', 'cart_landed'); mism = [k for k in names if not same(ST[k], BST[k], OLD)] + [k for k in BST if k not in names and not same(ST[k], BST[k], OLD + ['SM_TL26_IsoHandle'])]
    REP['replayOfAcceptedStates'] = {'states': list(names), 'mismatch': mism, 'rule': 'ServiceCart, CartLatch, the four lift parts, ServiceModule and both hooks stand in the formal placements exactly as in candidate-machinery-handover-b'}
    print('replay', REP['replayOfAcceptedStates'], flush=True)
    # ---- joins and mesh (authored pose)
    TN, ON = C.tris(C.new); TE, OE = C.tris(~C.new); near = box_sel(TE, TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0), 1.0); groups = {}
    for g in sorted({C.part[o] + '/' + C.piece[o] for o in OE[near]}):
        m = near & np.array([C.part[o] + '/' + C.piece[o] == g for o in OE]); c = cross_local(TN, TE[m])
        if c: groups[g] = {pcn: cross_local(TN[C.piece[ON] == pcn], TE[m]) for pcn in sorted(set(C.piece[ON]))}; groups[g] = {k: v for k, v in groups[g].items() if v}
    keep = C.new | np.isin(np.arange(len(C.n)), OE[near])
    class Sub: pass
    S2 = Sub(); idx = np.flatnonzero(keep); S2.n = C.n[idx]; S2.off = np.r_[0, np.cumsum(S2.n)]; S2.pts = np.concatenate([C.pts[C.off[f]:C.off[f + 1]] for f in idx]); S2.part = C.part[idx]; S2.piece = C.piece[idx]; S2.new = C.new[idx]
    S2.tris = lambda mask, xf=None, S2=S2: B.Pieces.tris(S2, mask, xf)
    mc, cop = B.mesh_checks(S2); ALLOW = {CART + '/mh_b_post': 'sleeve standoffs let 0.1 into the pedal-end posts', CART + '/mh_b_base': 'floor-lock guide let 0.1 into the pedal-end base tube; the four castor king pins run 0.25 into the base tubes (bearings)'}
    bad = [g for g in groups if g not in ALLOW]; REP['newTriangles'] = int(len(TN)); REP['byPart'] = {p: int((C.part[ON] == p).sum()) for p in PARTS}; REP['crossingsWithExisting'] = groups; REP['allowedJoins'] = {g: ALLOW[g] for g in groups if g in ALLOW}; REP['unexpectedJoins'] = bad
    REP['minCross2Cm4New'] = mc; REP['coplanar'] = cop; print('joins', groups, 'mesh', mc, cop, round(time.time() - t0, 1), flush=True)
    # ---- sweep machinery
    ROOM = (np.array([-402.0, -445.0, -5.0]), np.array([-190.0, -100.0, 240.0])); TFa, OFa = C.tris(~np.isin(C.part, movers)); TF = TFa[box_sel(TFa, ROOM[0], ROOM[1], 0.0)]; TFW = TF[TF.max(1)[:, 2] > 1.0]       # TFW: without the deck plates
    SKIP = {frozenset((MOD, HKL)), frozenset((MOD, HKR))}; PMASK = {frozenset((YOKE, CART)): ('mr_a_pin',), frozenset((FLOCK, CART)): ('mr_a_lock_rod',), **{frozenset((c, CART)): ('mrf_c_kingpin',) for c in CAS}}
    def step(xf):
        Tm, Om = C.tris(np.isin(C.part, movers), xf); pp = C.part[Om]; pc = C.piece[Om]; nf = cross_local(Tm, TF); npair = 0; who = {}
        if nf:
            for p in sorted(set(pp)):
                for pcn in sorted(set(pc[pp == p])):
                    c = cross_local(Tm[(pp == p) & (pc == pcn)], TF)
                    if c: who['%s/%s x fixed' % (p.split('_')[-1], pcn)] = c
        parts = [p for p in movers if (pp == p).any()]
        for i in range(len(parts)):
            for k in range(i + 1, len(parts)):
                a, b = parts[i], parts[k]; fs = frozenset((a, b))
                if fs in SKIP: continue
                ma, mb = pp == a, pp == b
                if CART in (a, b): ma &= pc != 'mh_l_shaft'; mb &= pc != 'mh_l_shaft'                                    # bearing: the cam shafts run through the inner beam walls
                if LAT in (a, b): ma &= pc != 'mh_b_latch_pin'; mb &= pc != 'mh_b_latch_pin'                             # bearing: the latch pivot pin
                for pcn in PMASK.get(fs, ()): ma &= pc != pcn; mb &= pc != pcn
                c = cross_local(Tm[ma], Tm[mb])
                if c: npair += c; who['%s x %s' % (a.split('_')[-1], b.split('_')[-1])] = c
        return nf, npair, who
    phases = collections.OrderedDict()
    def run(name, steps):
        rows = {}
        for lab, xf in steps:
            nf, npair, who = step(xf); rows[lab] = {'fixed': nf, 'pairs': npair, **({'who': who} if who else {})}
        phases[name] = {'steps': rows, 'clean': all(v['fixed'] == 0 and v['pairs'] == 0 for v in rows.values())}; print(name, 'clean' if phases[name]['clean'] else json.dumps(rows), round(time.time() - t0, 1), flush=True)
    LOADED = (SL, False); allc = lambda a: {c: float(a) for c in CAS}; DBK = DM['route']['backOffCm']
    run('yoke up over the seated pump (0..%.0f cm)' % YST, [('%.0f' % z, state(I4, mod=LOADED, lock=FLD, yoke=float(z))) for z in (0, 4, 8, 12, 16, 20, 24, 26, 27, 28)])
    run('yoke on the empty cart at the bay dock and on the end-wall dock (0..%.0f cm)' % YST, [('bay %.0f' % z, state(I4, lock=FLD, yoke=float(z))) for z in (0, 14, 28)] + [('end wall %.0f' % z, state(PP, yoke=float(z))) for z in (0, 14, 28)])
    transfer = [('stop', state(I4, 0.0, mod=(0.0, True), lock=FLD))] + [('lift %d' % th, state(I4, float(th), mod=(0.0, True), lock=FLD)) for th in (30, 60, 90)] + [('slide %.1f' % s_, state(I4, 90.0, mod=(float(s_), True), lock=FLD)) for s_ in np.linspace(0, SL, 8)[1:]] \
               + [('lower %d' % th, state(I4, float(th), mod=(SL, True), lock=FLD)) for th in (60, 30, 0)] + [('seated, hooks dropped', state(I4, mod=LOADED, lock=FLD))]
    run('accepted transfer with the yoke lowered (stop, lift, slide %.0f, lower, hooks dropped)' % SL, transfer)
    run('undock with the pump in the yoke (latch 0..%.0f deg, then +0..%.0f cm, castors turned half round)' % (LR, DBK), [('latch %d' % a, state(I4, latch=float(a), mod=LOADED, lock=FLD, yoke=YST)) for a in (0, -6, -12)]
        + [('%d' % y, state(tr(0, float(y), 0), latch=LR, mod=LOADED, lock=FLD, yoke=YST, cas=allc(180))) for y in (2, 5, 10, 15, 20, int(DBK))])
    run('floor lock (released %.1f..0 = set), loaded on the end-wall dock and empty on it' % FLD, [('loaded %.1f' % z, state(PP, mod=LOADED, yoke=YST, lock=z)) for z in (FLD, 1.2, 0.0)] + [('empty %.1f' % z, state(PP, lock=z)) for z in (FLD, 1.2, 0.0)])
    run('latch pedal pressed beside the floor lock (latch %.0f deg; lock set and released), both docks' % LR, [('bay set', state(I4, latch=LR, mod=LOADED, yoke=YST)), ('bay released', state(I4, latch=LR, mod=LOADED, yoke=YST, lock=FLD)), ('end wall set', state(PP, latch=LR)), ('end wall released', state(PP, latch=LR, lock=FLD))])
    ANG = list(range(0, 360, 15))
    run('four castors through a full circle (15 deg steps): empty on the end-wall dock, yoke lowered, lock set', [('%d' % a, state(PP, cas=allc(a))) for a in ANG])
    run('four castors through a full circle: at the bay dock, yoke lowered, lock released', [('%d' % a, state(I4, lock=FLD, cas=allc(a))) for a in ANG])
    run('four castors through a full circle: loaded on the end-wall dock, yoke raised, lock set', [('%d' % a, state(PP, mod=LOADED, yoke=YST, cas=allc(a))) for a in ANG[::2]])
    demo = []
    for d in DM['frames']:
        xf = {p: ST[d['state']].get(p, I4) for p in movers}; demo.append((('%02d %s' % (d['i'], d['phase'])), xf))
    run('the %d frames of the demonstration (fetch, dock, transfer, secure, return, lock)' % len(demo), demo)
    REP['sweep'] = {'bearingsExcepted': ['cam shafts through the inner beam walls', 'latch pivot pin through the latch arm', 'hook pivot pins in the module cheeks (all three accepted in the base)', 'spring-pin knobs on the sleeves (mr_a_pin x CartYoke)',
                                         'floor-lock plunger through its guide (mr_a_lock_rod x ServiceCart)', 'castor king pins in the base tubes (mrf_c_kingpin x ServiceCart)'], 'phases': phases, 'clean': all(v['clean'] for v in phases.values())}
    # ---- hold, castors, hands
    Tp = lambda parts, xf: C.tris(np.isin(C.part, parts), xf)[0]; Tmod = lambda xf: Tp((MOD, HKL, HKR), xf); xs = state(I4, mod=LOADED, lock=FLD, yoke=YST); op = np.array(DM['route']['operatorBay'], float)
    cas_room = {}; cas_yoke = 1e9; cas_cart = 1e9
    for nm, T, kw in (('bayDock', I4, {'lock': FLD}), ('endWallDock', PP, {})):
        best = (1e9, None)
        for a in ANG:
            xf = state(T, cas=allc(a), **kw); Tc = Tp(CAS, xf); dd = float(dist_local(Tc, TFW, 12.0))
            if dd < best[0]: best = (dd, a)
            cas_yoke = min(cas_yoke, float(dist_local(Tc, Tp((YOKE, FLOCK), xf), 12.0))); cas_cart = min(cas_cart, float(dist_local(C.tris(np.isin(C.part, CAS) & (C.piece != 'mrf_c_kingpin') & (C.piece != 'mrf_c_swivel'), xf)[0], Tp(GROUP, xf), 12.0)))
        cas_room[nm] = {'minCm': R2(best[0]), 'atOwnDeg': best[1]}
    BK =B.jl(j(BASE, 'data', 'check.json'))['study']['load']; cst = BK['atStop']['centroidY']; wy = V['wheels']['y']; trl = LO['castor']['trail']
    hold = collections.OrderedDict([
        ('grips', 'two forks under the pump pull handle and round its front bar: carries the top of the pump against tipping either way and against sliding towards the operator; the stop lugs between the keeper tabs still hold the tray fore and aft'),
        ('doesNot', 'hold the tray down: a straight lift of the pump is only resisted by its weight'), ('yokeToModuleSecuredCm', R2(dist_local(Tp((YOKE,), xs), Tmod(xs), 10.0))),
        ('yokeLoweredToModuleDuringTransferMinCm', R2(min(float(dist_local(C.tris(np.isin(C.part, (YOKE,)) | ((C.part == CART) & np.char.startswith(C.piece, 'mr_a_')), xf)[0], Tmod(xf), 20.0)) for _, xf in transfer))),
        ('fixingEnds', {'upper': 'fork pads and prongs on the pump pull handle (z 90..94) at x %.0f / %.0f' % tuple(LO['yoke']['forksX']), 'lower': 'spring pins on the two sleeves at z %.0f; %.0f cm of each upright stay in its sleeve' % (LO['yoke']['pinZ'], LO['yoke']['engagedRaisedCm'])}),
        ('hands', {'on': 'the yoke push bar (on the cart frame, not on the pump)', 'heightCm': LO['yoke']['pushBar']['zRaised'], 'fromCapsuleAxisCm': R2(op[1] - LO['yoke']['pushBar']['y']), 'gripWidthCm': R2(LO['yoke']['pushBar']['x'][1] - LO['yoke']['pushBar']['x'][0]),
                   'loadPath': 'push bar -> uprights -> sleeves -> standoffs -> pedal-end posts -> base tubes -> castors'}),
        ('foot', {'on': 'the floor-lock foot plate', 'at': LO['floorLock']['at'], 'fromCapsuleAxisCm': R2(np.hypot(LO['floorLock']['at'][0] - op[0], LO['floorLock']['at'][1] - op[1])), 'padToDeckSetCm': LO['floorLock']['padZ']['set'][0]}),
        ('castors', {'toFixedRoomOverFullCircleCm': cas_room, 'toYokeAndFloorLockOverFullCircleMinCm': R2(cas_yoke), 'forkAndWheelToCartFrameOverFullCircleMinCm': R2(cas_cart), 'loweredUprightBottomZ': LO['yoke']['uprightZLowered'][0], 'castorTopZ': LO['castor']['top'],
                     'note': 'the swivel disc sits 0.15 under the base tube and the king pin runs into it (bearing), so those two pieces are left out of the frame distance'}),
        ('wheelContactLine', {'acceptedFixedWheelsY': wy, 'castorContactY': {'trailingTowardsPedalEnd (after pushing in)': [R2(wy[0] + trl), R2(wy[1] + trl)], 'trailingTowardsDock (after pulling away)': [R2(wy[0] - trl), R2(wy[1] - trl)]},
                              'centroidAtStopY': cst, 'centroidInsideDockEndWheelsAtStopCm': {'accepted': BK['path']['centroidAtStopInsideRearWheelsCm'], 'castorsTrailingIn': R2(cst - (wy[0] + trl))},
                              'centroidAtSeatY': BK['seat']['centroidY'], 'centroidFromContactLinesAtSeatCm': {'worstDockEnd': R2(BK['seat']['centroidY'] - (wy[0] + trl)), 'worstPedalEnd': R2((wy[1] - trl) - BK['seat']['centroidY'])},
                              'note': 'equal-density estimate as accepted (no mass defined). The trail moves the contact line by +-%.1f cm; at the stop the margin inside the dock-end line shrinks, so the rule stays: dock and latch BEFORE the pump is pulled (cones and latch hold the cart while docked)' % trl})])
    REP['hold'] = hold; print('hold', json.dumps(hold, ensure_ascii=False), round(time.time() - t0, 1), flush=True)
    # ---- route: formal analysis against the study's, exact distances at the demo frames
    RT = B.jl(j(W, 'route', 'data', 'route.json')); RC = B.jl(j(W, 'route', 'data', 'route_closed.json')); RS = B.jl(j(PRE, 'data', 'route.json')); a, s_ = RT['versions']['A'], RS['versions']['A']; keys = ('operatorOffsetCm', 'backOffCm', 'pivotWorld', 'afterTurnCentre', 'finalStraightVector')
    frames = collections.OrderedDict()
    for d in DM['frames']:
        xf = {p: ST[d['state']].get(p, I4) for p in movers}; Tm = Tp(movers, xf); moving = d['motion'] is not None and d['state'] not in ('demo_07', 'demo_18', 'demo_19')
        Td = Tm if d['loaded'] else Tp(tuple(GROUP + RIDE), xf)                                                          # empty cart: the pump is still latched in its bay and is not part of the rolling body
        frames[d['state']] = {'phase': d['phase'], 'cartPose': d['cartPose'], 'crossingsWithRoom': cross_local(Tm, TF), 'toRoomCm': R2(dist_local(Td, TFW, 30.0)) if moving else None,
                              'operatorToRoomCm': R2(min(max(float(np.hypot(*np.maximum(np.maximum(np.array(o['min'][:2]) - d['operatorWorld'], np.array(d['operatorWorld']) - o['max'][:2]), 0.0))) - 32.0, -99.0) for o in RT['obstacles'] if o['min'][2] < 178.0 and o['max'][2] > 0.3))}
    REP['route'] = {'formal': {k: a['simplePivot'][k] for k in keys}, 'study': {k: s_['simplePivot'][k] for k in keys}, 'sameManoeuvreAsStudy': all(a['simplePivot'][k] == s_['simplePivot'][k] for k in keys),
                    'narrowestCm': {'formal': a['simplePivot']['narrowest']['clearanceCm'], 'study': s_['simplePivot']['narrowest']['clearanceCm'], 'is': a['simplePivot']['narrowest']['is'], 'cart': a['simplePivot']['narrowest']['cart'], 'operator': a['simplePivot']['narrowest']['operator']},
                    'widestPossibleCm': a['widestPath']['narrowest']['clearanceCm'], 'doorClosed': {'narrowestCm': RC['versions']['A']['simplePivot']['narrowest']['clearanceCm'], **{k: RC['versions']['A']['simplePivot'][k] for k in keys}},
                    'twoFixedCastors': {k: (v['best'] or {}).get('cm') for k, v in a['twoFixedCastors'].items()}, 'body': {k: a['body'][k] for k in ('lengthCm', 'depthCm', 'withOperatorDepthCm', 'heightCm', 'extreme')},
                    'castorModel': 'each castor = the square round its swivel circle (r %.2f), z 0.19..9.25' % LO['castor']['sweptRadius'], 'demoFrames': frames,
                    'note': 'toRoomCm = exact triangle distance of the cart group, pump and new parts (castors at the frame heading) to the fixed room without the deck plates; frames standing in a dock are the accepted dock positions. '
                            'operatorToRoomCm = capsule r 32 at the frame stance against the route obstacles; negative at demo_03 / demo_16 = the stance reaches into the open door opening'}
    print('route', json.dumps({k: REP['route'][k] for k in ('formal', 'sameManoeuvreAsStudy', 'narrowestCm', 'doorClosed', 'twoFixedCastors')}), flush=True); print('frames', json.dumps(frames, ensure_ascii=False), flush=True)
    ok = (not mism and not bad and not cop['pairsAbove1mm2'] and mc > 1e-8 and REP['sweep']['clean'] and hold['yokeToModuleSecuredCm'] > 0 and hold['yokeLoweredToModuleDuringTransferMinCm'] > 0 and all(v['minCm'] > 0 for v in cas_room.values()) and cas_yoke > 0 and cas_cart > 0
          and all(v['crossingsWithRoom'] == 0 for v in frames.values()) and a['presented'] == 'simplePivot' and a['simplePivot']['narrowest']['clearanceCm'] > 0)
    REP['verdict'] = {'pass': bool(ok), 'seconds': round(time.time() - t0, 1)}
    json.dump(REP, open(j(W, 'data', 'check-geometry.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else float(o)); print('MRF_CHECK geo', REP['verdict'])
    sys.exit(0)
# ====================================================================== fbx mode
GE = B.jl(j(W, 'data', 'check-geometry.json')); BR = B.jl(j(W, 'data', 'build-report.json'))['files']; sha = B.sha
RV = {CART: {'droppedPieces': SP['dropped'][CART]['pieces'], 'droppedFaces': SP['dropped'][CART]['faces'], 'newFaces': SP['parts'][CART]['newFaces'], 'triangles': tri(CART)}}
FB, okF = B.fbx_checks(C, RV, W, lambda part: BASE); fb = FB[CART]
okF &= (fb['polygonsRemoved'] == SP['dropped'][CART]['faces'] and fb['polygonsAdded'] == SP['parts'][CART]['newFaces'] and fb['polygonsEqualToBase'] == fb['base']['polygons'] - fb['polygonsRemoved'] and fb['slot'] == 'MI_TL26_Surface' and fb['uvLayers'] == ['UVMap', 'UV1']
        and fb['candidate']['triangles'] == SP['parts'][CART]['triangles'] == fb['base']['triangles'] - SP['dropped'][CART]['triangles'] + SP['parts'][CART]['newTriangles'])
ZN = np.load(j(W, 'data', 'pieces_now.npz')); ZB = set(ZN['zone'].astype(str)[ZN['part'].astype(str) == CART]); fb['newZonesNotOnBasePart'] = sorted(set(C.zone[C.new & (C.part == CART)]) - ZB); fb['newPieces'] = sorted(set(C.piece[C.new & (C.part == CART)]))
pa, ma, Va = B.read_fbx(j(BASE, 'fbx', IC + '.fbx')); NP = {}
for part in NEWP:
    fc = j(W, 'fbx', part + '.fbx'); pc, mc, Vc = B.read_fbx(fc); idx = np.flatnonzero(C.part == part); Q = np.concatenate([C.pts[C.off[i]:C.off[i + 1]] for i in idx]); ue = Vc * [1, -1, 1]
    dev = float(max(np.abs(ue.min(0) - Q.min(0)).max(), np.abs(ue.max(0) - Q.max(0)).max())); meta = {k: ma[k] == mc[k] for k in ma if k != 'modelName'}
    NP[part] = {'candidate': {'sha256': sha(fc), 'polygons': len(pc), 'triangles': int(sum(len(q) - 2 for q in pc)), 'vertices': int(len(Vc))}, 'scene': {'faces': int(len(idx)), 'triangles': tri(part)}, 'node': mc['modelName'].split(b'\x00')[0].decode(),
                'slot': mc['materialName'].split(b'\x00')[0].decode(), 'uvLayers': mc['uvLayers'], 'metaEqualToInteriorCrewBase': meta, 'boundsDeviationCm': round(dev, 5), 'boundsUECm': [[R2(v) for v in Q.min(0)], [R2(v) for v in Q.max(0)]],
                'buildReportTriangles': BR[part]['triangles'], 'zones': sorted(set(C.zone[idx])), 'pieces': sorted(set(C.piece[idx]))}
    ok_p = all(meta.values()) and NP[part]['node'] == part and NP[part]['slot'] == 'MI_TL26_Surface' and mc['uvLayers'] == ['UVMap', 'UV1'] and NP[part]['candidate']['triangles'] == tri(part) == BR[part]['triangles'] and dev < 0.01 and len(pc) == len(idx)
    NP[part]['ok'] = bool(ok_p); okF &= ok_p
okF &= all(BR[q]['triangles'] == tri(q) for q in PARTS) and sorted(BR) == sorted(PARTS) and sum(tri(q) for q in PARTS) - fb['base']['triangles'] == SP['triangleDelta']
SM = ('shell', 'liner', 'nozzle', 'port_tube', 'port_collar', 'pad_', 'pedestal', 'cover', 'door', 'sampler', 'canister', 'hub', 'lab_stool', 'helm_seat_pedestal', 'mess_table_leg', 'outer_skin', 'leaf', '_rnd')
NP['smoothKeyPieces'] = sorted({pcn for pcn in set(C.piece[C.new]) if any(pcn.startswith(s) or s in pcn for s in SM)})
# ---------------------------------------------------------------- collision: over the base's 280 boxes
CB = B.jl(j(BASE, 'data', 'collision-proposal.json')); CATS = ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving'); NEWC = copy.deepcopy(CB)
def bx(m, M=None):
    P = np.concatenate([C.pts[C.off[f]:C.off[f + 1]] for f in np.flatnonzero(m)]).astype(float)
    if M is not None: P = P @ np.asarray(M)[:3, :3].T + np.asarray(M)[:3, 3]
    return {'min': [R2(v) for v in P.min(0)], 'max': [R2(v) for v in P.max(0)]}
cen = np.array([(C.pts[C.off[f]:C.off[f + 1]].astype(float) @ PI[:3, :3].T + PI[:3, 3]).mean(0) for f in range(len(C.n))]); far, lev, dock, ped = cen[:, 0] < -300.0, cen[:, 0] > -300.0, cen[:, 1] < -322.0, cen[:, 1] > -322.0; pcm = lambda part, *nm: (C.part == part) & np.isin(C.piece, nm)
REM = [x for x in CB['moving'] if x['name'].startswith('cart_wheel_')]; assert len(REM) == 4; CHG = []; keepm = []
for x in NEWC['moving']:
    if x['name'].startswith('cart_wheel_'): continue
    if x['name'].startswith('cart_leg_'):
        m = pcm(CART, 'mh_b_post') & (dock if '_dock_' in x['name'] else ped) & (far if x['name'].endswith('_far') else lev); t0b, t1b = bx(m), bx(m, PI); old = {'t0': x['states']['t0'], 't1': x['states']['t1']}
        x.update({'min': t0b['min'], 'max': t0b['max'], 'states': {'t0': t0b, 't1': t1b}, 'note': x['note'].replace('post + castor stem', 'post (the fixed castor stem under it is gone; the swivel castor has its own box)')}); CHG.append({'name': x['name'], 'changed': 'bottom z 6.9 -> 11.9 (stem removed)', 'was': old, 'now': x['states']})
    keepm.append(x)
ADD = []
for c in CAS:
    m = C.part == c; t0b, t1b = bx(m), bx(m, PI); ax = LO['castor']['axisAuthored'][c]
    ADD.append({'name': 'cart_castor_' + c.replace('SM_TL26_CartCastor', '').lower(), 'min': t0b['min'], 'max': t0b['max'], 'part': c, 'mechanism': 'service_cart', 'states': {'t0': t0b, 't1': t1b},
                'swivel': {'mechanism': 'cart_castor_' + c.replace('SM_TL26_CartCastor', '').lower(), 'axisUECm': [ax[0], ax[1]], 'sweptRadiusCm': LO['castor']['sweptRadius'], 'z': [0.19, 9.25]},
                'note': 'swivel castor (wheel r 3.6, fork, swivel head): box as authored (trailing away from the end wall); it turns about the vertical axis inside the swept radius, an engine proxy may be a vertical cylinder of that radius'})
for nm, m, note in (('cart_sleeve_far', pcm(CART, 'mr_a_sleeve') & far, 'yoke sleeve on the pedal-end post, far side (z 12..56)'), ('cart_sleeve_lever', pcm(CART, 'mr_a_sleeve') & lev, 'yoke sleeve on the pedal-end post, lever side (z 12..56)')):
    t0b, t1b = bx(m), bx(m, PI); ADD.append({'name': nm, 'min': t0b['min'], 'max': t0b['max'], 'part': CART, 'mechanism': 'service_cart', 'states': {'t0': t0b, 't1': t1b}, 'note': note})
UP = tr(0, 0, YST)
for nm, m, note in (('cart_yoke_push_bar', pcm(YOKE, 'mr_a_pushbar'), 'push bar of the yoke (r 1.3, 102 long): the hand point'), ('cart_yoke_cross_bar', pcm(YOKE, 'mr_a_cross'), 'cross bar of the yoke that carries the two forks'),
                    ('cart_yoke_upright_far', pcm(YOKE, 'mr_a_upright') & far, 'yoke upright, far side'), ('cart_yoke_upright_lever', pcm(YOKE, 'mr_a_upright') & lev, 'yoke upright, lever side')):
    t0b, t1b = bx(m), bx(m, UP); ADD.append({'name': nm, 'min': t0b['min'], 'max': t0b['max'], 'part': YOKE, 'mechanism': 'cart_yoke', 'states': {'t0': t0b, 't1': t1b}, 'onDockedCart': {'t0': bx(m, PI), 't1': bx(m, PI @ UP)},
                                             'note': note + '; t0 lowered (authored) / t1 raised %.0f cm, both on the parked cart; onDockedCart = the same two poses with the cart at the bay dock (service_cart t1)' % YST})
NOBOX = []
for part, pcs, note in ((CART, ['mr_a_standoff'], 'standoffs between the sleeves and the pedal-end posts'), (CART, ['mr_a_pin'], 'spring-pin knobs on the sleeves (hand-operated)'), (CART, ['mr_a_lock_body'], 'floor-lock guide on the pedal-end base tube'),
                        (YOKE, ['mr_a_fork_arm', 'mr_a_fork_pad', 'mr_a_fork_prong'], 'the two forks: they close round the pump handle with 0.3..0.4 cm play, a box would touch the handle and front-bar boxes of the module'),
                        (FLOCK, ['mr_a_lock_rod', 'mr_a_lock_pad', 'mr_a_lock_plate'], 'floor-lock plunger, pad and foot plate (foot-operated; the pad meets the deck)')):
    m = pcm(part, *pcs); assert m.any(), (part, pcs); b_ = bx(m); NOBOX.append({'part': part, 'pieces': pcs, 'min': b_['min'], 'max': b_['max'], 'note': note, 'box': 'none (graphics)'})
NEWC['moving'] = keepm + ADD; NEWC['counts'] = {c: len(NEWC[c]) for c in CATS}; NEWC['counts']['total'] = sum(NEWC['counts'].values())
NEWC['revision'] = ('candidate-machinery-cart-return-a over candidate-machinery-handover-b: no fixed box changed; on the cart the 4 fixed-wheel boxes are replaced by 4 swivel-castor boxes (each with its swivel axis and swept radius), the 4 leg boxes lose the castor stem (bottom z 11.9), '
                    '2 sleeve boxes and 4 yoke boxes (push bar, cross bar, 2 uprights; t0 lowered / t1 raised) are added; standoffs, pin knobs, lock guide, forks, plunger, pad and foot plate are graphics')
json.dump(NEWC, open(j(W, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
ovl = lambda a, c: all(min(a['max'][k], c['max'][k]) - max(a['min'][k], c['min'][k]) > 1e-6 for k in range(3)); none = lambda A, Bx: not any(ovl(a, c) for a in A for c in Bx); hit = lambda A, Bx: sorted({c.get('name', '?') for a in A for c in Bx if ovl(a, c)})
FIXED = [x for c in CATS[:5] for x in CB[c]]; ROOMB = {'min': [-400.0, -345.0, 0.0], 'max': [-204.0, -195.0, 230.0]}; DOORB = {'min': [-204.0, -315.0, 0.0], 'max': [-196.0, -225.0, 230.0]}; inside = lambda x, b_: all(x['min'][k] >= b_['min'][k] - 1e-6 and x['max'][k] <= b_['max'][k] + 1e-6 for k in range(3))
MODB = [x for x in NEWC['moving'] if x.get('mechanism') == 'service_module']; MST, MSE, MLA = [x['states']['t1'] for x in MODB], [x['handover']['seated'] for x in MODB], [x['handover']['landed'] for x in MODB]
CARTB = [x for x in NEWC['moving'] if x.get('mechanism') == 'service_cart']; c0, c1 = [x['states']['t0'] for x in CARTB], [x['states']['t1'] for x in CARTB]; YB = [x for x in ADD if x['mechanism'] == 'cart_yoke']
y0p, y1p, y0d, y1d = [x['states']['t0'] for x in YB], [x['states']['t1'] for x in YB], [x['onDockedCart']['t0'] for x in YB], [x['onDockedCart']['t1'] for x in YB]
OTHER = [q for x in NEWC['moving'] if x.get('mechanism') not in ('service_cart', 'service_module', 'cart_yoke') for q in (list(x['states'].values()) if x.get('states') else [x])]
SWZ = 8.85                                                                                          # top of the swivel head: what turns about the axis; the kingpin above it (z 8.8..9.25) is on the axis and runs 0.25 into the base tube as the bearing
def swept(x, st):                                                                                   # the castor box grown to its swivel square, in the given cart state
    a = np.array(x['swivel']['axisUECm'], float); a = a if st == 't0' else (PI @ np.array([a[0], a[1], 0.0, 1.0]))[:2]; r = x['swivel']['sweptRadiusCm']; return {'name': x['name'], 'min': [R2(a[0] - r), R2(a[1] - r), 0.19], 'max': [R2(a[0] + r), R2(a[1] + r), SWZ]}
SW0, SW1 = [swept(x, 't0') for x in ADD if 'swivel' in x], [swept(x, 't1') for x in ADD if 'swivel' in x]; notc = [x for x in CARTB if 'swivel' not in x]
rules = {'cartParkedDisjointFromFixed': none(c0, FIXED), 'cartDockedDisjointFromFixed': none(c1, FIXED), 'cartParkedInsideRoom': all(inside(a, ROOMB) for a in c0), 'cartDockedInsideRoom': all(inside(a, ROOMB) for a in c1),
         'castorSwivelSquaresDisjointFromFixedBothDocks': none(SW0 + SW1, FIXED), 'castorSwivelSquaresInsideRoomBothDocks': all(inside(a, ROOMB) for a in SW0 + SW1),
         'castorSwivelSquaresDisjointFromOtherCartBoxes': none(SW0, [x['states']['t0'] for x in notc]) and none(SW1, [x['states']['t1'] for x in notc]), 'castorSwivelSquaresDisjointFromYokeLowered': none(SW0, y0p) and none(SW1, y0d),
         'castorBoxesMeetOnlyTheBaseFrameTubesAtTheKingpin': all(set(hit([x['states']['t0']], [{'name': q['name'], **q['states']['t0']} for q in notc])) <= {'cart_base_dock_end', 'cart_base_pedal_end', 'cart_tie_far', 'cart_tie_lever'} for x in ADD if 'swivel' in x) and min(q['states']['t0']['min'][2] for q in notc if q['name'] in ('cart_base_dock_end', 'cart_base_pedal_end', 'cart_tie_far', 'cart_tie_lever')) >= 9.0 - 1e-6,
         'yokeDisjointFromFixedAllPoses': none(y0p + y1p + y0d + y1d, FIXED), 'yokeInsideRoomAllPoses': all(inside(a, ROOMB) for a in y0p + y1p + y0d + y1d), 'yokeDisjointFromOtherCartBoxes': none(y0p + y1p, [x['states']['t0'] for x in CARTB if x['name'] not in ('cart_sleeve_far', 'cart_sleeve_lever')]),
         'yokeUprightsRunInsideTheSleeveBoxes': bool(hit(y0p + y1p, [{'name': x['name'], **x['states']['t0']} for x in CARTB if x['name'].startswith('cart_sleeve_')])),
         'yokeLoweredDisjointFromModuleAtStopAndSeated': none(y0d, MST + MSE), 'yokeRaisedDisjointFromModuleSeatedAndLanded': none(y1d, MSE) and none(y1p, MLA), 'newBoxesDisjointFromOtherMoving': none(c0 + c1 + y0p + y1p + y0d + y1d, OTHER),
         'noBoxInDoorOpening': none(c0 + c1 + y0p + y1p + y0d + y1d, [DOORB]), 'noFixedBoxChanged': all(NEWC[c] == CB[c] for c in CATS[:5]), 'moduleBoxesUnchanged': [x for x in CB['moving'] if x.get('mechanism') == 'service_module'] == MODB}
boxed = sum(int(m_.sum()) for m_ in ([C.part == c for c in CAS] + [pcm(CART, 'mr_a_sleeve'), pcm(YOKE, 'mr_a_pushbar', 'mr_a_cross', 'mr_a_upright')])); nbf = sum(int(pcm(x['part'], *x['pieces']).sum()) for x in NOBOX)
rules['everyNewFaceBoxedOrListed'] = boxed + nbf == int(C.new.sum())
okC = all(v is True for v in rules.values()) and NEWC['counts']['total'] == CB['counts']['total'] - 4 + len(ADD) == 286 and len(CHG) == 4
CD = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-machinery-handover-b/data/collision-proposal.json', 'baseSha256': sha(j(BASE, 'data', 'collision-proposal.json')), 'baseCounts': CB['counts'], 'counts': NEWC['counts'], 'removed': REM, 'added': [], 'addedMoving': ADD, 'changed': CHG,
      'newPiecesWithoutBox': NOBOX, 'rules': rules, 'overlapNames': {'castorBoxVsCart': hit([x['states']['t0'] for x in ADD if 'swivel' in x], [{'name': q['name'], **q['states']['t0']} for q in notc]), 'yokeVsSleeves': hit(y0p + y1p, [{'name': x['name'], **x['states']['t0']} for x in CARTB if x['name'].startswith('cart_sleeve_')])},
      'clearances': {'pushBarRaisedZ': [y1p[0]['min'][2], y1p[0]['max'][2]], 'pushBarLoweredZ': [y0p[0]['min'][2], y0p[0]['max'][2]], 'castorBoxesZ': [min(a['min'][2] for a in SW0), max(a['max'][2] for a in SW0)], 'castorSwivelSquareToEndWallCm': R2(min(a['min'][0] for a in SW0) + 400.0),
                     'castorSwivelSquareToCabinetFaceCm': R2(min(a['min'][1] for a in SW1) + 345.0)},
      'note': 'the yoke uprights slide inside the sleeves, so each upright box overlaps its sleeve box by design (same body in the engine sense: give the pair one proxy or ignore the pair). The castor boxes are the authored pose and include the kingpin, which runs 0.25 cm into the base frame corner (end tube + tie tube, bottoms at z 9.0) as the bearing (the only overlap with the cart boxes); rules use the swivel squares up to the top of the swivel head (z 8.85). '
              'The yoke boxes ride on the cart: states are on the parked cart, onDockedCart on the cart at the bay. Module boxes are unchanged.'}
json.dump(CD, open(j(W, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
EXP = sorted(os.listdir(j(W, 'fbx'))); BLN = sorted(os.listdir(j(W, 'blend')))
RES = {'geometry': GE, 'geometryOk': bool(GE['verdict']['pass']), 'split': SP, 'fbx': FB, 'newParts': NP, 'fbxOk': bool(okF), 'exported': EXP, 'blend': BLN, 'buildReport': BR, 'collision': CD, 'collisionOk': bool(okC),
       'mechanisms': [m['id'] for m in PL['mechanisms']], 'states': sorted(PL['states']), 'aliases': PL['aliases']}
RES['allPassed'] = bool(GE['verdict']['pass'] and okF and okC and EXP == sorted(q + '.fbx' for q in PARTS) and BLN == ['TL26_machinery_cart_return_a.blend'])
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('MRF_CHECK fbx', RES['allPassed'], 'geo', GE['verdict']['pass'], 'fbx', okF, 'coll', okC, EXP, BLN)
print(CART, json.dumps({k: v for k, v in fb.items() if k != 'metaEqual'}), 'meta', all(fb['metaEqual'].values()))
for q in NEWP: print(q, json.dumps({k: v for k, v in NP[q].items() if k not in ('metaEqualToInteriorCrewBase', 'pieces')}), 'meta', all(NP[q]['metaEqualToInteriorCrewBase'].values()))
print('smooth', NP['smoothKeyPieces']); print('coll', json.dumps(rules), NEWC['counts'], json.dumps(CD['overlapNames']), json.dumps(CD['clearances']), 'boxed', boxed, 'noBox', nbf, 'new', int(C.new.sum()))
