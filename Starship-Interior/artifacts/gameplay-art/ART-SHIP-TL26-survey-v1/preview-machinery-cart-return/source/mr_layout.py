# TL26 machinery-room loaded-cart return study (Claude): securing the pump on the service cart, pushing it from the bay to the end wall and locking it there. Base = candidate-machinery-handover-b
# data/pieces.npz (read only; the cart group is authored parked on the end-wall dock) + its placements. The operator can only stand at the pedal (aisle) end of the cart: docked at the bay the
# dock end is 5 cm from the cabinet face, so every fixing must be worked from the pedal end.
#   A  lift-up yoke: two uprights slide in sleeves on the pedal-end posts; raised 28 cm, two forks cradle the pump's own pull handle and front bar from below (prongs in front of the handle
#      and behind the bar), spring pins on the sleeves hold it; the yoke's top bar is the push bar (hands on the cart). Parking: a foot-set floor lock beside the latch pedal.
#   B  two hold-down arms: each pivots on an ear on a runner beam in front of the tray, swings down over the tray top and hooks its nose behind the tray's rear edge; a pull pin through ear and
#      arm locks it. Hands push on the pump's own pull handle. Parking: a prop under the latch pedal blocks the release while docked.
# All new pieces are written in bay coordinates (cart docked) and saved in the authored frame (parked) through the base's park transform. Preview parts SM_TL26_PV_*.
# Writes <work>/data/pieces_now.npz, pieces_A.npz, pieces_B.npz, placements.json (base states + a_* / b_*), layout.json.
# Usage: python -B mr_layout.py <candidate-machinery-handover-b dir> <work dir> [tags]
import sys, os, math, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
BASED, WORK = sys.argv[1:3]; TAGS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['A', 'B']; j = os.path.join; os.makedirs(j(WORK, 'data'), exist_ok=True)
D = np.load(j(BASED, 'data', 'pieces.npz')); KEYS = ('n', 'pts', 'part', 'piece', 'zone'); S0 = {k: D[k] for k in KEYS}; S0['isNew'] = np.zeros(len(D['n']), bool)
if not os.path.exists(j(WORK, 'data', 'pieces_now.npz')): np.savez_compressed(j(WORK, 'data', 'pieces_now.npz'), **S0)
n0 = S0['n']; part0 = S0['part'].astype(str); piece0 = S0['piece'].astype(str); zone0 = S0['zone'].astype(str); ZONES = set(zone0)
BP = B.jl(j(BASED, 'data', 'placements.json')); BL = B.jl(j(BASED, 'data', 'layout.json')); PP = np.array(BL['formal']['parkTransform'], float); PI = np.linalg.inv(PP)
IC, MOD, HKL, HKR = 'SM_TL26_Interior_Crew', 'SM_TL26_ServiceModule', 'SM_TL26_ServiceHookL', 'SM_TL26_ServiceHookR'; GROUP = BL['formalParts']['group']; CART = BL['formalParts']['cart']; LAT = BL['formalParts']['latch']
FIXA, YOKE, FLOCK = ('SM_TL26_PV_' + s for s in ('CartFixA', 'CartYoke', 'FloorLock'))
FIXB, ARML, ARMR, PINL, PINR, PROP = ('SM_TL26_PV_' + s for s in ('CartFixB', 'HoldArmL', 'HoldArmR', 'ArmPinL', 'ArmPinR', 'PedalProp'))
C_S = ((-350.0, 1.0), (-250.0, -1.0)); SEAT = BL['accepted']['travel'] + BL['B']['slide']                  # runner centre x, inner side; seated travel 32.3
# ------------------------------------------------------------------ solid helpers (as mh_layout.py)
def newell(V): return sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V)))
def orient(F):
    vol = 0.0
    for V in F:
        for i in range(1, len(V) - 1): vol += np.dot(V[0], np.cross(V[i], V[i + 1])) / 6.0
    return [V[::-1].copy() for V in F] if vol < 0 else F
def box(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); assert (hi > lo).all(), (lo, hi); F = []
    for ax in range(3):
        o = [k for k in range(3) if k != ax]
        for sgn, v in ((-1, lo[ax]), (1, hi[ax])):
            V = []
            for a, b in ((lo[o[0]], lo[o[1]]), (hi[o[0]], lo[o[1]]), (hi[o[0]], hi[o[1]]), (lo[o[0]], hi[o[1]])):
                p = np.zeros(3); p[ax] = v; p[o[0]] = a; p[o[1]] = b; V.append(p)
            V = np.array(V); h = np.zeros(3); h[ax] = sgn
            if newell(V) @ h < 0: V = V[::-1]
            F.append(V)
    return F
def frame(c0, c1):
    c0, c1 = np.asarray(c0, float), np.asarray(c1, float); ax = (c1 - c0) / np.linalg.norm(c1 - c0); a = np.cross(ax, [0, 0, 1] if abs(ax[2]) < 0.9 else [1, 0, 0]); a /= np.linalg.norm(a); return c0, c1, ax, a, np.cross(ax, a)
def cyl(c0, c1, r, nseg=12, phase=0.0):
    c0, c1, ax, a, b = frame(c0, c1)
    R0 = [c0 + r * (math.cos(t) * a + math.sin(t) * b) for t in phase + np.linspace(0, 2 * math.pi, nseg + 1)[:-1]]; R1 = [p + (c1 - c0) for p in R0]
    return orient([np.array([R0[i], R0[(i + 1) % nseg], R1[(i + 1) % nseg], R1[i]]) for i in range(nseg)] + [np.array(R0[::-1]), np.array(R1)])
def tube(c0, c1, ro, ri, nseg=12):
    c0, c1, ax, a, b = frame(c0, c1); T = np.linspace(0, 2 * math.pi, nseg + 1)[:-1]
    O0 = [c0 + ro * (math.cos(t) * a + math.sin(t) * b) for t in T]; I0 = [c0 + ri * (math.cos(t) * a + math.sin(t) * b) for t in T]; d = c1 - c0; F = []
    for i in range(nseg):
        k = (i + 1) % nseg
        F.append(np.array([O0[i], O0[k], O0[k] + d, O0[i] + d])); F.append(np.array([I0[k], I0[i], I0[i] + d, I0[k] + d]))
        F.append(np.array([O0[k], O0[i], I0[i], I0[k]])); F.append(np.array([O0[i] + d, O0[k] + d, I0[k] + d, I0[i] + d]))
    out = []; L = np.linalg.norm(d)
    for V in F:
        c = V.mean(0); nrm = newell(V); t = (c - c0) @ ax; radial = c - (c0 + ax * t); rr = np.linalg.norm(radial)
        if abs(nrm @ ax) > 0.5 * np.linalg.norm(nrm): want = ax * (1.0 if t > L / 2 else -1.0)
        else: want = radial / rr * (1.0 if rr > (ro + ri) / 2 else -1.0)
        if nrm @ want < 0: V = V[::-1].copy()
        out.append(V)
    return out
def earclip(Q):
    idx = list(range(len(Q))); T = []
    cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    def inside(p, a, b, c): return cross(a, b, p) >= -1e-12 and cross(b, c, p) >= -1e-12 and cross(c, a, p) >= -1e-12
    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]; a, b, c = Q[i0], Q[i1], Q[i2]
            if cross(a, b, c) <= 1e-12: continue
            if any(inside(Q[q], a, b, c) for q in idx if q not in (i0, i1, i2)): continue
            T.append((i0, i1, i2)); idx.pop(k); break
    T.append(tuple(idx)); return T
def prism_x(prof, x0, x1):
    Q = np.asarray(prof, float); a = 0.5 * np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1])
    if a < 0: Q = Q[::-1]
    F = [np.array([(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)]) for (ya, za), (yb, zb) in zip(Q, np.roll(Q, -1, 0))]
    for t in earclip(Q): F.append(np.array([(x1, Q[k][0], Q[k][1]) for k in t])); F.append(np.array([(x0, Q[k][0], Q[k][1]) for k in t]))
    return orient(F)
NEW = []
def emit(pc, F, zn, part):
    assert zn in ZONES, zn
    NEW.extend((part, pc, np.asarray(V, float), zn) for V in F)
# ------------------------------------------------------------------ A: lift-up yoke + floor lock (bay coordinates)
UY, YSTROKE, FORKX = -299.0, 28.0, (-337.0, -263.0); FLX, FLY, FLDROP = -290.0, -301.9, 2.3     # forks 0.95 inboard of the handle posts (x -343.5..-338.5 / -261.5..-256.5), 1.4 from the motor cap
def version_A():
    for c, s in C_S:
        o = -s
        emit('mr_a_sleeve', tube((c, UY, 12.0), (c, UY, 50.0), 1.4, 1.05, 12), 'enamel_dark', FIXA)
        for z0, z1 in ((14.0, 17.0), (26.0, 29.0)): emit('mr_a_standoff', box((c - 1.1, -303.1, z0), (c + 1.1, -300.2, z1)), 'enamel_dark', FIXA)      # let 0.1 into the pedal-end post
        emit('mr_a_pin', cyl((c + o * 1.2, UY, 46.0), (c + o * 2.6, UY, 46.0), 0.6, 10), 'rail', FIXA)                                               # spring pin knob on the sleeve
        emit('mr_a_upright', cyl((c, UY, 30.0), (c, UY, 104.6), 0.9, 12), 'alloy', YOKE)
    emit('mr_a_pushbar', cyl((-351.2, UY, 104.0), (-248.8, UY, 104.0), 1.3, 12), 'rail', YOKE)
    emit('mr_a_cross', box((-350.6, UY - 0.9, 85.7), (-249.4, UY + 0.9, 87.7)), 'alloy', YOKE)
    for xf in FORKX:
        emit('mr_a_fork_arm', box((xf - 0.6, -314.8, 85.75), (xf + 0.6, UY - 0.8, 87.65)), 'alloy', YOKE)
        emit('mr_a_fork_pad', box((xf - 0.55, -311.0, 87.6), (xf + 0.55, -307.6, 90.0)), 'gasket', YOKE)                                             # under the handle tube (bottom 90.29)
        emit('mr_a_fork_prong', box((xf - 0.5, -307.2, 87.62), (xf + 0.5, -306.4, 93.6)), 'alloy', YOKE)                                             # in front of the handle tube
        emit('mr_a_fork_prong', box((xf - 0.5, -314.75, 87.62), (xf + 0.5, -314.1, 93.6)), 'alloy', YOKE)                                            # behind the front bar
    emit('mr_a_lock_body', box((FLX - 2.0, -303.2, 9.6), (FLX + 2.0, -300.6, 23.0)), 'enamel_dark', FIXA)                                            # on the pedal-end base tube, let 0.1 in
    emit('mr_a_lock_rod', cyl((FLX, FLY, 2.6), (FLX, FLY, 25.6), 0.7, 10), 'alloy', FLOCK)
    emit('mr_a_lock_pad', cyl((FLX, FLY, 2.5), (FLX, FLY, 3.7), 2.0, 12), 'gasket', FLOCK)
    emit('mr_a_lock_plate', box((FLX - 2.4, -303.0, 25.5), (FLX + 2.4, -298.4, 26.3)), 'rail', FLOCK)
    return {'yoke': {'uprightsX': [c for c, _ in C_S], 'uprightY': UY, 'stroke': YSTROKE, 'pushBar': {'y': UY, 'zRaised': 104.0, 'zLowered': 104.0 - YSTROKE, 'x': [-351.2, -248.8], 'r': 1.3},
                     'forksX': list(FORKX), 'forkGrips': 'the pump pull handle (tube r 1.8 at y %.1f, z 92) and the front bar behind it: pad 0.29 under the tube, front prong 0.3 in front of the tube, rear prong 0.4 behind the bar' % (-341.6 + SEAT),
                     'sleeves': 'tube r 1.4 / 1.05, z 12..50, on two standoffs from each pedal-end post', 'lock': 'spring pin on each sleeve (knob only; holes not modelled)'},
            'floorLock': {'at': [FLX, FLY], 'drop': FLDROP, 'padZ': {'up': [2.5, 3.7], 'down': [2.5 - FLDROP, 3.7 - FLDROP]}, 'plate': 'yellow foot plate on the plunger, beside the latch pedal (x -304..-296)'},
            'hands': {'on': 'push bar of the yoke', 'y': UY, 'z': 104.0}}
# ------------------------------------------------------------------ B: two hold-down arms + pedal prop (bay coordinates)
PIV = (-315.2, 36.4); ARM_REL = -100.0; PINYZ = (-316.2, 36.3); PIN_PULL = 3.0; PRX, PRZ, PROP_REL = -302.8, 12.9, -50.0
PROF = [(-314.2, 35.4), (-316.2, 35.4), (-317.3, 37.2), (-317.3, 40.9), (-335.8, 40.9), (-335.8, 39.3), (-336.4, 39.3), (-336.4, 42.3), (-316.2, 42.3), (-314.2, 40.0)]   # arm (y, z), engaged
def version_B():
    for (c, s), arm, pin in zip(C_S, (ARML, ARMR), (PINL, PINR)):
        i = s                                                                                                                                       # inboard: the lift link, cranks and lever run outside the right-hand beam
        assert abs((c + i * 2.3) - (-347.7 if c < -300 else -252.3)) < 1e-6, (c, i)                                                                # inboard face of the inner beam wall (x c +- 1.9..2.3)
        xa, xb = sorted((c + i * 2.2, c + i * 3.0)); emit('mr_b_ear', box((xa, -317.2, 33.0), (xb, -313.6, 37.6)), 'alloy', FIXB)                    # on the inboard face of the inner beam wall, let 0.1 in
        emit('mr_b_pivot', cyl((c + i * 2.5, PIV[0], PIV[1]), (c + i * 4.3, PIV[0], PIV[1]), 0.45, 10), 'alloy', FIXB)
        xa, xb = sorted((c + i * 3.2, c + i * 4.2)); emit('mr_b_arm', prism_x(PROF, xa, xb), 'alloy', arm)
        emit('mr_b_grip', cyl((c + i * 2.7, -318.5, 42.6), (c + i * 4.7, -318.5, 42.6), 0.9, 10), 'rail', arm)
        emit('mr_b_pin', cyl((c + i * 2.45, PINYZ[0], PINYZ[1]), (c + i * 4.4, PINYZ[0], PINYZ[1]), 0.3, 8), 'alloy', pin)
        emit('mr_b_pin_knob', cyl((c + i * 4.35, PINYZ[0], PINYZ[1]), (c + i * 5.1, PINYZ[0], PINYZ[1]), 0.9, 10), 'rail', pin)
    emit('mr_b_prop_web', box((-303.8, -303.18, 10.5), (-301.8, -300.45, 11.3)), 'enamel_dark', FIXB)                                                # on the pedal-end base tube, let 0.08 in
    emit('mr_b_prop_plate', box((-303.75, -303.2, 11.2), (-301.85, -302.6, 14.0)), 'enamel_dark', FIXB); emit('mr_b_prop_plate', box((-303.75, -301.0, 11.2), (-301.85, -300.4, 14.0)), 'enamel_dark', FIXB)
    emit('mr_b_prop_pivot', cyl((PRX, -303.25, PRZ), (PRX, -300.35, PRZ), 0.4, 8), 'alloy', FIXB)
    emit('mr_b_prop', box((PRX - 0.6, -302.4, 12.2), (PRX + 0.6, -301.2, 24.2)), 'rail', PROP)                                                       # top 0.3 under the latch pedal (bottom 24.5)
    return {'arms': {'pivot': list(PIV), 'x': [sorted((c + s * 3.2, c + s * 4.2)) for c, s in C_S], 'release': ARM_REL, 'profileYZ': PROF,
                     'onTray': 'arm bottom 0.2 over the tray top (40.7) from the front edge to the rear edge; nose 1.4 down the rear face, 0.6 behind it', 'pin': {'yz': list(PINYZ), 'pull': PIN_PULL, 'pullTowards': 'the middle of the cart', 'through': 'ear + arm'},
                     'ears': 'on the inboard face of each inner beam wall in front of the tray (y -317.2..-313.6): the lift link, cranks and lever run outside the right-hand beam, so both arms sit between the beams'},
            'prop': {'pivot': [PRX, PRZ], 'release': PROP_REL, 'top': 24.2, 'pedalBottom': 24.5, 'blocks': 'the latch pedal cannot go down, so the dock latch cannot be released'},
            'hands': {'on': 'the pump module\'s own pull handle', 'y': -341.6 + SEAT, 'z': 92.0}}
# ------------------------------------------------------------------ states (4x4 on the parts as authored = cart parked; new parts authored secured)
def tr(dx, dy, dz): M = np.eye(4); M[:3, 3] = (dx, dy, dz); return M
def rot_x(deg, cy, cz): return B.rot_about((0.0, cy, cz), (1, 0, 0), deg)
def rot_y(deg, cx, cz): return B.rot_about((cx, 0.0, cz), (0, 1, 0), deg)
OWN = {'A': {'open': {YOKE: tr(0, 0, -YSTROKE)}, 'locked': {FLOCK: tr(0, 0, -FLDROP)}},
       'B': {'open': {ARML: rot_x(ARM_REL, *PIV), ARMR: rot_x(ARM_REL, *PIV), PINL: tr(PIN_PULL, 0, 0), PINR: tr(-PIN_PULL, 0, 0)}, 'unlocked': {PROP: rot_y(PROP_REL, PRX, PRZ)}}}
RIDE = {'A': [FIXA, YOKE, FLOCK], 'B': [FIXB, ARML, ARMR, PINL, PINR, PROP]}
BST = {k: {p: np.array(M, float) for p, M in v.items()} for k, v in BP['states'].items()}
def state(base, tag, own=()):
    """base state of the accepted placements + the tag's riding parts: world = (bay -> world of the cart in that state) x own motion (bay coordinates) x (authored -> bay)"""
    st = dict(BST[base]); Wd = st.get(CART, np.eye(4)) @ PP; mot = {}
    for k in own: mot.update(OWN[tag][k])
    for p in RIDE[tag]:
        M = Wd @ mot.get(p, np.eye(4)) @ PI
        if not np.allclose(M, np.eye(4), atol=1e-9): st[p] = M
    return st
STATES = dict(BST)
STATES.update({'a_open': state('cart_seated', 'A', ('open',)), 'a_secured': state('cart_seated', 'A'), 'a_landed': state('cart_landed', 'A', ('locked',)), 'a_empty_docked': state('cart_docked', 'A', ('open',)),
               'b_open': state('cart_seated', 'B', ('open',)), 'b_secured': state('cart_seated', 'B', ('unlocked',)), 'b_landed': state('cart_landed', 'B'), 'b_empty_docked': state('cart_docked', 'B', ('open',))})
STATES = {k: {p: np.asarray(M, float).round(9).tolist() for p, M in v.items()} for k, v in STATES.items()}
# ------------------------------------------------------------------ build
REP = {}
for tag in TAGS:
    NEW = []; info = version_A() if tag == 'A' else version_B(); NN = len(NEW); PTS = [V @ PP[:3, :3].T + PP[:3, 3] for _, _, V, _ in NEW]                    # bay -> authored (parked)
    out = {'n': np.r_[n0, [len(V) for V in PTS]].astype(n0.dtype), 'pts': np.concatenate([S0['pts']] + PTS).astype(S0['pts'].dtype), 'part': np.r_[part0, [p for p, _, _, _ in NEW]],
           'piece': np.r_[piece0, [pc for _, pc, _, _ in NEW]], 'zone': np.r_[zone0, [zn for _, _, _, zn in NEW]], 'isNew': np.r_[np.zeros(len(n0), bool), np.ones(NN, bool)]}
    np.savez_compressed(j(WORK, 'data', 'pieces_%s.npz' % tag), **out); cnt = {}
    for p, pc, V, zn in NEW: k = p + '/' + pc; cnt.setdefault(k, [0, 0, zn]); cnt[k][0] += 1; cnt[k][1] += len(V) - 2
    REP[tag] = {'newFaces': NN, 'newTris': int(sum(len(V) - 2 for _, _, V, _ in NEW)), 'byPart': {p: int(sum(len(V) - 2 for q, _, V, _ in NEW if q == p)) for p in sorted({p for p, _, _, _ in NEW})}, 'pieces': cnt, 'info': info}
OLD = B.jl(j(WORK, 'data', 'layout.json')) if os.path.exists(j(WORK, 'data', 'layout.json')) else {}
for k in ('A', 'B'):
    if k not in REP and k in OLD.get('rep', {}): REP[k] = OLD['rep'][k]
PL = {'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame', 'convention': BP['convention'] + '; the study parts SM_TL26_PV_* ride on the cart and are authored secured on the parked cart (A: yoke raised, floor lock up; B: arms down, pins in, prop under the pedal)',
      'follow': BP['follow'], 'mechanisms': BP['mechanisms'], 'aliases': BP.get('aliases', {}),
      'study': {'A': 'yoke: translate -%.0f Z = lowered (open); floor lock: translate -%.1f Z = set on the deck' % (YSTROKE, FLDROP),
                'B': 'arms: hinge %.0f deg about X through (y %.1f, z %.1f) at the bay = swung up towards the operator (open); pins: pulled %.0f cm towards the middle of the cart; prop: hinge %.0f deg about Y through (x %.1f, z %.1f) = swung clear of the pedal' % (ARM_REL, *PIV, PIN_PULL, PROP_REL, PRX, PRZ),
                'states': {'a_open / b_open': 'cart docked at the bay, module seated (cart_seated), fixing open', 'a_secured / b_secured': 'the same, fixing closed (B: prop swung clear, ready to step on the pedal)',
                           'a_landed / b_landed': 'cart with the module on the end-wall dock (cart_landed), fixing closed, parking lock set', 'a_turn / b_turn': 'written by mr_route.py: the loaded cart at the narrowest pose of the route'}},
      'states': STATES}
json.dump(PL, open(j(WORK, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
LAY = {'base': BASED, 'room': BL['room'], 'accepted': BL['accepted'], 'cart': {'B': BL['B'], 'lift': BL['lift'], 'parkTransform': PP.tolist(), 'group': GROUP, 'part': CART, 'latch': LAT}, 'module': {'part': MOD, 'hooks': [HKL, HKR], 'seatTravel': SEAT},
       'A': REP.get('A', {}).get('info'), 'B': REP.get('B', {}).get('info'), 'rep': REP, 'ride': RIDE,
       'parts': {'A': {'fixed': FIXA, 'yoke': YOKE, 'floorLock': FLOCK}, 'B': {'fixed': FIXB, 'arms': [ARML, ARMR], 'pins': [PINL, PINR], 'prop': PROP}},
       'own': {t: {k: {p: np.asarray(M).tolist() for p, M in v.items()} for k, v in OWN[t].items()} for t in OWN}, 'frameNote': 'A / B / own are in bay coordinates (cart docked); the saved pieces are in the authored frame (parked): authored = parkTransform x bay'}
json.dump(LAY, open(j(WORK, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('MR_LAYOUT', json.dumps({t: {k: v for k, v in REP[t].items() if k not in ('info', 'pieces')} for t in REP}))
