# TL26 machinery-room loaded-cart return study (Claude): checks of the two fixing options on the candidate-machinery-handover-b cart.
#   A  lift-up yoke on the pedal end (forks under the pump handle, push bar, floor lock)      B  two hold-down arms over the tray (pull pins), pump handle as push handle, pedal prop
# Only the NEW parts and the NEW travels are verified; the dock, lift and slide accepted in candidate-machinery-handover-b are replayed only to see the module pass the new parts.
#  joins   crossings between a new triangle and an existing piece (authored pose), grouped; mesh: UE degenerate limit and coplanar overlap > 1 mm2
#  sweep   each new travel in steps, and the accepted transfer with the fixing open: moving parts against the fixed room and against each other; bearings excepted and listed
#  route   the route poses written by mr_route.py (narrowest, mid turn) and the landed pose: exact triangle distance of the loaded cart to the fixed room (cross-check of the box analysis)
#  hold    what each option touches on the module and with what play; hand and foot points against the operator capsule
# Usage: python -B mr_check.py <work dir> [tags, default A,B]
import sys, os, json, math, collections, time
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
WORK = sys.argv[1]; TAGS = sys.argv[2].split(',') if len(sys.argv) > 2 else ['A', 'B']; j = os.path.join
LO = B.jl(j(WORK, 'data', 'layout.json')); PL = B.jl(j(WORK, 'data', 'placements.json')); ST = {k: {p: np.array(M, float) for p, M in v.items()} for k, v in PL['states'].items()}; RT = B.jl(j(WORK, 'data', 'route.json'))
IC = 'SM_TL26_Interior_Crew'; MOD = LO['module']['part']; HKL, HKR = LO['module']['hooks']; ACC = LO['accepted']; CART = LO['cart']['part']; LAT = LO['cart']['latch']; GROUP = tuple(LO['cart']['group']); V = LO['cart']['B']; LF = LO['cart']['lift']
STR, SHF, SHR, LNK = 'SM_TL26_CartLiftStrips', 'SM_TL26_CartLiftShaftF', 'SM_TL26_CartLiftShaftR', 'SM_TL26_CartLiftLink'
TRAVEL = ACC['travel']; ZS = LF['shaftZ']; CAM_L, CAM_T = LF['camHalf']; YC1 = LF['rearShaftY']; YC2 = V['camShafts']['frontY']; SL = V['slide']; LP = V['dock']['latch']['pivot']; LR = V['dock']['latch']['release']
PP = np.array(LO['cart']['parkTransform'], float); WD0 = ST['cart_docked'][CART]; CAP_R = 32.0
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
def tr(dx, dy, dz): return np.array([[1, 0, 0, dx], [0, 1, 0, dy], [0, 0, 1, dz], [0, 0, 0, 1]], float)
I4 = np.eye(4); _m = ST['cart_stop'][MOD]; REL = np.linalg.inv(_m) @ ST['cart_stop'][HKL]                      # accepted hook release, in the module's own frame
def cart(theta=0.0, latch=0.0, pre=I4):
    """the accepted cart mechanisms: lift lever angle (0..90), dock latch angle (0..-12); pre = bay coordinates -> where the cart stands"""
    off = CAM_L * math.sin(math.radians(theta)) + CAM_T * math.cos(math.radians(theta)) - CAM_T; d = {p: pre @ WD0 for p in GROUP}
    d[STR] = pre @ tr(0, 0, off) @ WD0; d[SHF] = pre @ rot_x(-theta, YC2, ZS) @ WD0; d[SHR] = pre @ rot_x(-theta, YC1, ZS) @ WD0; d[LNK] = pre @ tr(0, -3.0 * math.sin(math.radians(theta)), 3.0 * (1 - math.cos(math.radians(theta)))) @ WD0
    d[LAT] = pre @ rot_x(latch, LP[0], LP[1]) @ WD0; return off, d
def module(dy, dz, released, pre=I4): M = pre @ tr(0, dy, dz); H = M @ REL if released else M; return {MOD: M, HKL: H, HKR: H}
def selftest():
    bad = []
    def cmp(name, xf):
        for p, M in ST[name].items():
            if p in xf and not np.allclose(xf[p], M, atol=1e-6): bad.append('%s/%s' % (name, p.replace('SM_TL26_', '')))
    o, d = cart(0.0); d.update(module(TRAVEL, 0.0, True)); cmp('cart_stop', d); o, d = cart(90.0); d.update(module(TRAVEL, o, True)); cmp('cart_lifted', d); o, d = cart(90.0); d.update(module(TRAVEL + SL, o, True)); cmp('cart_out', d)
    o, d = cart(0.0); d.update(module(TRAVEL + SL, 0.0, False)); cmp('cart_seated', d); o, d = cart(0.0, 0.0, PP); d.update(module(TRAVEL + SL, 0.0, False, PP)); cmp('cart_landed', {k: v for k, v in d.items() if k in ST['cart_landed']})
    return bad
ROOM = (np.array([-402.0, -445.0, -5.0]), np.array([-190.0, -100.0, 240.0]))
REP = {'note': 'CPU preview checks (numpy, exact tri-tri tests); flags installed / unrealVerified / gpuVerified false', 'base': LO['base'], 'replayOfAcceptedStates': {'mismatch': selftest()}, 'versions': {}}
print('replay of the accepted states', REP['replayOfAcceptedStates'], flush=True)
for tag in TAGS:
    t0 = time.time(); C = B.Pieces(j(WORK, 'data', 'pieces_%s.npz' % tag)); P = LO['parts'][tag]; INFO = LO[tag]; OWN = {k: {p: np.array(M, float) for p, M in v.items()} for k, v in LO['own'][tag].items()}; RIDE = tuple(LO['ride'][tag]); FIX = P['fixed']
    movers = GROUP + (MOD, HKL, HKR) + RIDE; low = tag.lower()
    def ride(own=(), pre=I4, scale=None):
        """the option's own parts riding on the cart: own = names of OWN poses applied in full, scale = {part: matrix} overrides for intermediate steps"""
        mot = {}
        for k in own: mot.update(OWN[k])
        if scale: mot.update(scale)
        return {p: pre @ mot.get(p, I4) @ WD0 for p in RIDE}
    out = collections.OrderedDict(); TN, ON = C.tris(C.new); TE, OE = C.tris(~C.new); out['newTriangles'] = int(len(TN)); out['byPart'] = {p: int((C.part[ON] == p).sum()) for p in sorted(set(C.part[ON]))}
    # ---- joins with existing pieces (authored pose: cart parked empty, fixing closed) and mesh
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
    TFa, OFa = C.tris(~np.isin(C.part, movers)); inroom = box_sel(TFa, ROOM[0], ROOM[1], 0.0); TF = TFa[inroom]
    SKIP = {frozenset((MOD, HKL)), frozenset((MOD, HKR)), frozenset((CART, FIX))}             # accepted joint (hook pivot pins in the cheeks); the option's fixed part is welded to the cart body (see joins)
    if tag == 'A': YOKE, FLOCK = P['yoke'], P['floorLock']; PMASK = {frozenset((YOKE, FIX)): ('mr_a_pin',), frozenset((FLOCK, FIX)): ('mr_a_lock_rod',)}
    else: ARML, ARMR = P['arms']; PINL, PINR = P['pins']; PROP = P['prop']; PMASK = {frozenset((ARML, FIX)): ('mr_b_pivot',), frozenset((ARMR, FIX)): ('mr_b_pivot',), frozenset((PROP, FIX)): ('mr_b_prop_pivot',), frozenset((PINL, FIX)): None, frozenset((PINR, FIX)): None}
    def step(xf, skip=()):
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
                if fs in SKIP or fs in skip or (fs in PMASK and PMASK[fs] is None): continue
                ma, mb = pp == a, pp == b
                if CART in (a, b): ma &= pc != 'mh_l_shaft'; mb &= pc != 'mh_l_shaft'                                    # bearing: the cam shafts run through the inner beam walls
                if LAT in (a, b): ma &= pc != 'mh_b_latch_pin'; mb &= pc != 'mh_b_latch_pin'                             # bearing: the latch pivot pin
                for pcn in PMASK.get(fs) or (): ma &= pc != pcn; mb &= pc != pcn
                c = cross_local(Tm[ma], Tm[mb])
                if c: npair += c; who['%s x %s' % (a.split('_')[-1], b.split('_')[-1])] = c
        return nf, npair, who
    phases = collections.OrderedDict()
    def run(name, steps, skip=()):
        rows = {}
        for lab, xf in steps:
            nf, npair, who = step(xf, skip); rows[lab] = {'fixed': nf, 'pairs': npair, **({'who': who} if who else {})}
        phases[name] = {'steps': rows, 'clean': all(v['fixed'] == 0 and v['pairs'] == 0 for v in rows.values())}; print(tag, name, 'clean' if phases[name]['clean'] else json.dumps(rows), round(time.time() - t0, 1), flush=True)
    def scene(theta=0.0, latch=0.0, mod=None, pre=I4, own=(), scale=None):
        """mod = None (module latched in the bay) or (dy beyond the stop, released hooks)"""
        off, d = cart(theta, latch, pre); d.update(ride(own, pre, scale))
        if mod is not None: d.update(module(TRAVEL + mod[0], off, mod[1], pre))
        return d
    def transfer(own):
        return [('stop', scene(0.0, 0.0, (0.0, True), own=own))] + [('lift %d' % th, scene(float(th), 0.0, (0.0, True), own=own)) for th in (30, 60, 90)] + [('slide %.1f' % s_, scene(90.0, 0.0, (float(s_), True), own=own)) for s_ in np.linspace(0, SL, 8)[1:]] \
               + [('lower %d' % th, scene(float(th), 0.0, (SL, True), own=own)) for th in (60, 30, 0)] + [('seated, hooks dropped', scene(0.0, 0.0, (SL, False), own=own))]
    seated = (SL, False); hold = collections.OrderedDict(); Tmod = lambda xf: C.tris(np.isin(C.part, (MOD, HKL, HKR)), xf)[0]; Tp = lambda parts, xf: C.tris(np.isin(C.part, parts), xf)[0]
    op = np.array(RT['versions'][tag]['body']['operatorBay']); reach = lambda y: round(float(y - op[1]) * -1.0, 1)
    if tag == 'A':
        ST_Y = INFO['yoke']['stroke']; yk = lambda z: {YOKE: tr(0, 0, -z)}
        run('yoke up over the seated pump (lowered %.0f..0 cm)' % ST_Y, [('%.0f' % z, scene(mod=seated, scale=yk(z))) for z in (28, 24, 20, 16, 12, 8, 4, 2, 1, 0)])
        run('yoke on the empty docked cart (lowered %.0f..0 cm; module latched in the bay)' % ST_Y, [('%.0f' % z, scene(scale=yk(z))) for z in (28, 14, 0)])
        run('accepted transfer with the yoke lowered (stop, lift, slide %.0f, lower, hooks dropped)' % SL, transfer(('open',)))
        run('undock with the pump in the yoke (latch 0..%.0f deg, then +0..30 cm)' % LR, [('latch %d' % a, scene(0.0, float(a), seated)) for a in (0, -6, -12)] + [('%d' % y, scene(0.0, LR, seated, tr(0, float(y), 0))) for y in (2, 5, 10, 20, 30)])
        run('floor lock set on the end-wall dock (plunger 0..%.1f cm), loaded' % INFO['floorLock']['drop'], [('%.1f' % z, scene(mod=seated, pre=PP, scale={FLOCK: tr(0, 0, -z)})) for z in (0.0, 1.0, INFO['floorLock']['drop'])])
        run('latch pedal pressed beside the floor lock (latch %.0f deg; plunger up and down)' % LR, [('up', scene(0.0, LR, seated)), ('down', scene(0.0, LR, seated, own=('locked',)))])
        xs = scene(mod=seated); xo = scene(mod=seated, own=('open',)); Ty = Tp((YOKE,), xs); Thandle = C.tris((C.part == MOD) & np.isin(C.piece, [q for q in sorted(set(C.piece[C.part == MOD])) if 'handle' in q or 'pull' in q or 'bar' in q]), xs)[0]
        hold.update({'grips': 'two forks under the pump pull handle and round its front bar: carries the top of the pump against tipping either way and against sliding towards the operator; the stop lugs between the keeper tabs still hold the tray fore and aft',
                     'doesNot': 'hold the tray down: a straight lift of the pump is only resisted by its weight', 'yokeToModuleSecuredCm': round(float(dist_local(Ty, Tmod(xs), 10.0)), 2),
                     'yokeLoweredToModuleDuringTransferMinCm': round(min(float(dist_local(Tp((YOKE, FIX), xf), Tmod(xf), 20.0)) for _, xf in transfer(('open',))), 2), 'modulePiecesNearForks': sorted({C.piece[o] for o in C.tris(C.part == MOD, xs)[1][box_sel(C.tris(C.part == MOD, xs)[0], Ty.reshape(-1, 3).min(0), Ty.reshape(-1, 3).max(0), 1.0)]}),
                     'hands': {'on': 'the yoke push bar (on the cart frame)', 'heightCm': INFO['yoke']['pushBar']['zRaised'], 'fromCapsuleAxisCm': reach(INFO['yoke']['pushBar']['y']), 'gripWidthCm': round(INFO['yoke']['pushBar']['x'][1] - INFO['yoke']['pushBar']['x'][0], 1)},
                     'foot': {'on': 'the floor-lock foot plate', 'at': INFO['floorLock']['at'], 'fromCapsuleAxisCm': round(float(np.hypot(INFO['floorLock']['at'][0] - op[0], INFO['floorLock']['at'][1] - op[1])), 1), 'padToDeckSetCm': INFO['floorLock']['padZ']['down'][0]},
                     'pushBarLoweredZ': INFO['yoke']['pushBar']['zLowered'], 'yokeBox': {'raised': [[round(float(v), 2) for v in Ty.reshape(-1, 3).min(0)], [round(float(v), 2) for v in Ty.reshape(-1, 3).max(0)]]}})
    else:
        AR = INFO['arms']['release']; PV = INFO['arms']['pivot']; PRL = INFO['prop']['release']; PPV = INFO['prop']['pivot']; pull = {PINL: OWN['open'][PINL], PINR: OWN['open'][PINR]}
        arms = lambda a: {ARML: rot_x(a, PV[0], PV[1]), ARMR: rot_x(a, PV[0], PV[1]), **pull}
        c_, s_ = math.cos(math.radians(1.0)), math.sin(math.radians(1.0))
        def rot_y(deg, cx, cz): c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg)); return np.array([[c, 0, s, cx - c * cx - s * cz], [0, 1, 0, 0], [-s, 0, c, cz + s * cx - c * cz], [0, 0, 0, 1]])
        assert np.allclose(rot_x(AR, PV[0], PV[1]), OWN['open'][ARML], atol=1e-9) and np.allclose(rot_y(PRL, PPV[0], PPV[1]), OWN['unlocked'][PROP], atol=1e-9)
        PA = {frozenset((PINL, ARML)), frozenset((PINR, ARMR))}                                # the pin through the arm: a joint only while it is pushed home
        run('arms down over the seated pump (%.0f..0 deg, pins pulled)' % AR, [('%d' % a, scene(mod=seated, scale=arms(float(a)))) for a in (-100, -80, -60, -40, -20, -10, -5, -2, 0)])
        run('pins home through ear and arm (pulled 3..0 cm), arms down', [('%.1f' % x, scene(mod=seated, scale={PINL: tr(x, 0, 0), PINR: tr(-x, 0, 0)})) for x in (3.0, 1.5, 0.0)], skip=PA)
        run('arms on the empty docked cart (%.0f..0 deg; module latched in the bay)' % AR, [('%d' % a, scene(scale=arms(float(a)))) for a in (-100, -50, 0)])
        run('accepted transfer with the arms up (stop, lift, slide %.0f, lower, hooks dropped)' % SL, transfer(('open',)))
        run('pedal prop swung clear (0..%.0f deg), then the latch pedal pressed (latch 0..%.0f deg)' % (PRL, LR), [('prop %d' % a, scene(mod=seated, scale={PROP: rot_y(float(a), PPV[0], PPV[1])})) for a in (0, -10, -25, -50)]
            + [('latch %d' % a, scene(0.0, float(a), seated, own=('unlocked',))) for a in (-6, -12)], skip=PA)
        run('undock with the pump under the arms (prop clear, latch %.0f deg, +0..30 cm)' % LR, [('%d' % y, scene(0.0, LR, seated, tr(0, float(y), 0), own=('unlocked',))) for y in (0, 2, 5, 10, 20, 30)], skip=PA)
        xs = scene(mod=seated); Ta = Tp((ARML, ARMR), xs); Tla = lambda a: C.tris(C.part == LAT, scene(0.0, a, seated))[0]; Tprop = Tp((PROP,), xs)
        nf, npair, who = step(scene(0.0, -3.0, seated), PA)                                    # the pedal pressed against the prop: it must jam
        hold.update({'grips': 'two arms lie over the tray top from the front edge to the rear edge and hook down behind the rear edge: holds the tray down and against sliding towards the dock; each arm is pinned to its ear on the beam',
                     'doesNot': 'touch the pump above the tray: the handle is free and is what the hands push', 'armsToModuleSecuredCm': round(float(dist_local(Ta, Tmod(xs), 10.0)), 2),
                     'armsUpToModuleDuringTransferMinCm': round(min(float(dist_local(Tp((ARML, ARMR, PINL, PINR, FIX), xf), Tmod(xf), 20.0)) for _, xf in transfer(('open',))), 2),
                     'pinPulledToArmCm': round(float(dist_local(Tp((PINL, PINR), scene(mod=seated, own=('open',))), Tp((ARML, ARMR), scene(mod=seated, own=('open',))), 5.0)), 2),
                     'propUnderPedalCm': round(float(dist_local(Tprop, Tla(0.0), 5.0)), 2), 'pedalPressed3DegAgainstProp': {'crossings': npair, 'who': who, 'reads': 'blocked' if npair else 'NOT blocked'},
                     'hands': {'on': "the pump's own pull handle (the push goes through the pump into the arms)", 'heightCm': INFO['hands']['z'], 'fromCapsuleAxisCm': reach(INFO['hands']['y'])},
                     'foot': {'on': 'toe swings the yellow prop clear, then the latch pedal as before', 'propPivotX': PPV[0], 'pedalY': V['dock']['latch']['pedalY']}})
    out['sweep'] = {'bearingsExcepted': ['cam shafts through the inner beam walls', 'latch pivot pin through the latch arm', 'hook pivot pins in the module cheeks (all three accepted in the base)'] +
                    (['spring pins through sleeve and upright (mr_a_pin x CartYoke)', 'floor-lock plunger through its guide (mr_a_lock_rod x CartFixA)'] if tag == 'A' else
                     ['arm pivot pins through the arms (mr_b_pivot x HoldArm)', 'pull pins through ear and arm while pushed home', 'prop pivot pin through the prop (mr_b_prop_pivot x PedalProp)']), 'phases': phases, 'clean': all(v['clean'] for v in phases.values())}
    out['hold'] = hold; print(tag, 'hold', json.dumps(hold, ensure_ascii=False), flush=True)
    # ---- route poses: exact distance of the loaded cart to the fixed room
    rp = collections.OrderedDict()
    for nm, lab in ((low + '_turn', 'narrowest pose of the manoeuvre'), (low + '_mid', 'mid turn (45 deg)'), (low + '_landed', 'landed on the end-wall dock, lock set')):
        xf = dict(ST[nm]); xf.update({p: xf.get(p, I4) for p in movers}); Tm = Tp(movers, xf); nf = cross_local(Tm, TF)
        lowp = Tm.reshape(-1, 3)[:, 2].min(); rp[nm] = {'what': lab, 'crossingsWithRoom': nf, 'toRoomCm': round(float(dist_local(Tm, TF[TF.max(1)[:, 2] > 1.0], 30.0)), 2) if 'landed' not in nm else None, 'lowestZ': round(float(lowp), 2)}
    vr = RT['versions'][tag]; rp['boxAnalysis'] = {'presented': vr['presented'], 'narrowestCm': vr[vr['presented']]['narrowest']['clearanceCm'], 'cartCm': vr[vr['presented']]['narrowest']['cart']['cm']}
    rp['note'] = 'toRoomCm = exact triangle distance of the loaded cart to the fixed room without the deck plates: at least the box figure for the cart; the landed pose is the accepted dock position'
    out['routePoses'] = rp; print(tag, 'route poses', json.dumps(rp), round(time.time() - t0, 1), flush=True)
    REP['versions'][tag] = out
ALLOW = {'A': {CART + '/mh_b_post': 'sleeve standoffs let into the pedal-end posts', CART + '/mh_b_base': 'floor-lock guide let into the pedal-end base tube'},
         'B': {CART + '/mh_b_base': 'prop bracket let into the pedal-end base tube', CART + '/mh_b_beam_wall': 'arm ears let into the inboard face of the inner beam walls'}}
verdict = {}
for tag in TAGS:
    o = REP['versions'][tag]; bad = [g for g in o['crossingsWithExisting'] if g not in ALLOW[tag]]; rp = o['routePoses']
    ok = (not bad) and not o['coplanar']['pairsAbove1mm2'] and o['minCross2Cm4New'] > 1e-8 and o['sweep']['clean'] and all(v['crossingsWithRoom'] == 0 for k, v in rp.items() if isinstance(v, dict) and 'crossingsWithRoom' in v) and not REP['replayOfAcceptedStates']['mismatch']
    ok = ok and (o['hold']['yokeToModuleSecuredCm'] > 0 if tag == 'A' else (o['hold']['armsToModuleSecuredCm'] > 0 and o['hold']['pinPulledToArmCm'] > 0 and o['hold']['pedalPressed3DegAgainstProp']['crossings'] > 0))
    verdict[tag] = {'pass': bool(ok), 'unexpectedJoins': bad, 'allowedJoins': {g: ALLOW[tag][g] for g in o['crossingsWithExisting'] if g in ALLOW[tag]}}
REP['verdict'] = verdict
json.dump(REP, open(j(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else float(o))
print('VERDICT', json.dumps(verdict))
