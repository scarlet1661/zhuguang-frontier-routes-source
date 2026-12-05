# TL26 machinery-room pump-group handover study (Claude): from the accepted stop (module pulled +Y 18.3 cm, couplings parted, stop lugs against the stop blocks) to the module off the
# rails and seated on a support. Base = candidate-machinery-starboard-b data/pieces.npz (cumulative cabin; module + hooks of candidate-machinery-module-b, unchanged).
# Facts the design starts from (mh_probe.py): at the stop the tray lies on the rail ends for 3.2 cm only and the module's volume centroid is 8.6 cm beyond them; the stop lugs
# (bottom z 36.0) stand behind the stop blocks (top z 37.8), so the module must rise at least 1.8 cm before it can travel on; the bay sill is 35 cm above the deck; aisle 147.5 between the lips.
#   shared  two runner beams continuing the cabinet rails (x -350 / -250), each with a wear strip level with the rail tops; under each strip two flat cam bars on two cross shafts
#           (rear / front), coupled by cranks and a link, turned 90 deg by one yellow lever on the front shaft: the strips rise 3.0 cm (lugs 1.2 over the stop blocks); the module then
#           slides on along the raised strips to a tab, the lever is laid back and the stop lugs drop between keeper tabs on the beams (the seat).
#   A       fold-out support frame: the two beams + two cross tubes hinge on two brackets under the bay sill (axis y -342.0 / z 31.6) and hang flat on the cabinet face when stowed;
#           two legs at the outer corners fold along the front cross tube and swing down to the deck. Load path: hinge brackets on the cabinet + two legs on the deck.
#   B       low service cart, runner beams at the same height on four posts, base frame and four castors; two cones on the rear posts enter two sockets under the sill, a see-saw latch
#           hooks behind a keeper bar (pedal at the front to release). Load path: four castors on the deck; the dock holds it while the module comes across. A second dock (two sockets
#           + keeper bar) on the end wall takes the cart when it is parked, empty or carrying the module (bay then free).
# Preview moving parts: A SM_TL26_PV_HandFrame / HandLegL / HandLegR / LiftStripsA / LiftShaftFA / LiftShaftRA / LiftLinkA; B SM_TL26_PV_ServiceCart / LiftStripsB / LiftShaftFB /
# LiftShaftRB / LiftLinkB / CartLatch. States in data/placements.json (a_* / b_*). Writes <work>/data/pieces_now.npz, pieces_A.npz, pieces_B.npz, placements.json, layout.json.
# Usage: python -B mh_layout.py <base pieces.npz> <base placements.json> <work dir>
import sys, os, math, json
import numpy as np
sys.dont_write_bytecode = True
BASE, BPL, WORK = sys.argv[1:4]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
D = np.load(BASE); KEYS = ('n', 'pts', 'part', 'piece', 'zone')
S0 = {k: D[k] for k in KEYS}; S0['isNew'] = np.zeros(len(D['n']), bool); np.savez_compressed(os.path.join(WORK, 'data', 'pieces_now.npz'), **S0)
n0 = S0['n']; off0 = np.r_[0, np.cumsum(n0)]; part0 = S0['part'].astype(str); piece0 = S0['piece'].astype(str); zone0 = S0['zone'].astype(str); ZONES = set(zone0)
IC = 'SM_TL26_Interior_Crew'; MOD, HKL, HKR = 'SM_TL26_ServiceModule', 'SM_TL26_ServiceHookL', 'SM_TL26_ServiceHookR'
FR, LEGL, LEGR, STRA, SHFA, SHRA, LNKA = ('SM_TL26_PV_' + s for s in ('HandFrame', 'HandLegL', 'HandLegR', 'LiftStripsA', 'LiftShaftFA', 'LiftShaftRA', 'LiftLinkA'))
CART, STRB, SHFB, SHRB, LNKB, LAT = ('SM_TL26_PV_' + s for s in ('ServiceCart', 'LiftStripsB', 'LiftShaftFB', 'LiftShaftRB', 'LiftLinkB', 'CartLatch'))
RUB = 'gasket' if 'gasket' in ZONES else 'enamel_dark'
# ------------------------------------------------------------------ accepted geometry the handover starts from
FACE_Y, LIP_Y, SILL_Z = -345.0, -343.5, 35.0                                   # port cabinet face, lip front, bay floor
RAIL_END, RAIL_TOP = -346.0, 38.0; TRAVEL = 18.3                               # rails end 1 cm inside the face; accepted pull-out travel to the stop
TRAY = (-367.5, -350.0, 38.2, 40.7); LUG = (-367.3, -365.3, 36.0, 38.4); STOP_TOP = 37.8   # latched tray y0 y1 z0 z1; stop lug y0 y1 z0 z1 (x -347..-345 / -255..-253); stop block top
C_S = ((-350.0, 1.0), (-250.0, -1.0))                                         # runner centre x, direction towards the ship centre line of the bay (inner side, where the lugs run)
# ------------------------------------------------------------------ the lift shared by A and B
ZS, CAM_L, CAM_T, LIFT = 35.7, 4.2, 1.2, 3.0                                   # shaft axis height; cam bar half length / half thickness; lift = CAM_L - CAM_T
XLEV, XCRK, XLNK, LEVL = (-238.2, -237.0), (-246.6, -245.8), (-245.7, -244.9), 22.0
Y0B, Y0S, YC1 = -342.8, -343.0, -338.6                                        # beam rear end, strip rear end (0.5 in front of the lip), rear cam shaft
YH, ZHI = -342.0, 31.6                                                         # A hinge axis (along X)
Y1A, YC2A, DA = -315.0, -320.0, 12.0                                          # A: beam front end, front cam shaft, slide beyond the stop
Y1B, YC2B, DB = -301.0, -308.0, 14.0                                          # B
# ------------------------------------------------------------------ solid helpers (faces oriented outward by signed volume)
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
    """hollow tube: outer and inner walls + two ring ends (inner wall looks inward)"""
    c0, c1, ax, a, b = frame(c0, c1); T = np.linspace(0, 2 * math.pi, nseg + 1)[:-1]
    O0 = [c0 + ro * (math.cos(t) * a + math.sin(t) * b) for t in T]; I0 = [c0 + ri * (math.cos(t) * a + math.sin(t) * b) for t in T]; d = c1 - c0; F = []
    for i in range(nseg):
        j = (i + 1) % nseg
        F.append(np.array([O0[i], O0[j], O0[j] + d, O0[i] + d])); F.append(np.array([I0[j], I0[i], I0[i] + d, I0[j] + d]))
        F.append(np.array([O0[j], O0[i], I0[i], I0[j]])); F.append(np.array([O0[i] + d, O0[j] + d, I0[j] + d, I0[i] + d]))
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
            if any(inside(Q[j], a, b, c) for j in idx if j not in (i0, i1, i2)): continue
            T.append((i0, i1, i2)); idx.pop(k); break
    T.append(tuple(idx)); return T
def prism_x(prof, x0, x1):
    """profile (y, z) closed polygon (any winding), extruded from x0 to x1; caps ear-clipped"""
    Q = np.asarray(prof, float); a = 0.5 * np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1])
    if a < 0: Q = Q[::-1]
    F = [np.array([(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)]) for (ya, za), (yb, zb) in zip(Q, np.roll(Q, -1, 0))]
    for t in earclip(Q): F.append(np.array([(x1, Q[k][0], Q[k][1]) for k in t])); F.append(np.array([(x0, Q[k][0], Q[k][1]) for k in t]))
    return orient(F)
# ------------------------------------------------------------------ pieces
NEW = []
def emit(pc, F, zn, part=IC):
    assert zn in ZONES, zn
    NEW.extend((part, pc, np.asarray(V, float), zn) for V in F)
def lift_set(pre, body, strips, shf, shr, lnk, y1, yc2, slide):
    """two runner beams (floor + inner wall + front end plate), wear strips with a travel tab, two cam shafts with cranks, link and the lever; keeper tabs for the stop lugs at the seat"""
    lug0, lug1 = LUG[0] + TRAVEL + slide, LUG[1] + TRAVEL + slide; ytab = TRAY[1] + TRAVEL + slide + 0.2
    for c, s in C_S:
        emit(pre + 'beam_floor', box((c - 2.4, Y0B, 30.6), (c + 2.4, y1 - 0.1, 31.2)), 'alloy', body)
        xa, xb = sorted((c + s * 1.9, c + s * 2.3)); emit(pre + 'beam_wall', box((xa, Y0B + 0.1, 31.1), (xb, y1 - 0.2, 37.4)), 'alloy', body)
        emit(pre + 'beam_end', box((c - 2.2, y1 - 0.5, 30.7), (c + 2.2, y1, 37.3)), 'alloy', body)
        xa, xb = sorted((c + s * 2.2, c + s * 5.4))                                                                              # keeper tabs behind / in front of the lug at the seat (0.4 clear each side)
        emit(pre + 'keeper_tab', box((xa, lug0 - 1.3, 36.7), (xb, lug0 - 0.4, 37.9)), 'alloy', body); emit(pre + 'keeper_tab', box((xa, lug1 + 0.4, 36.7), (xb, lug1 + 1.3, 37.9)), 'alloy', body)
        emit('mh_l_strip', box((c - 1.3, Y0S, 37.0), (c + 1.3, y1 - 0.7, 38.0)), 'enamel_dark', strips)
        emit('mh_l_strip_tab', box((c - 1.2, ytab, 37.9), (c + 1.2, ytab + 0.8, 39.4)), 'alloy', strips)
        for yc, prt in ((YC1, shr), (yc2, shf)): emit('mh_l_cam', box((c - 1.2, yc - CAM_L, ZS - CAM_T), (c + 1.2, yc + CAM_L, ZS + CAM_T)), 'alloy', prt)
    emit('mh_l_shaft', cyl((-352.3, YC1, ZS), (XCRK[1] - 0.1, YC1, ZS), 0.8, 10), 'alloy', shr); emit('mh_l_shaft', cyl((-352.3, yc2, ZS), (XLEV[1] + 0.1, yc2, ZS), 0.8, 10), 'alloy', shf)
    for yc, prt in ((YC1, shr), (yc2, shf)): emit('mh_l_crank', box((XCRK[0], yc - 0.7, ZS - 3.5), (XCRK[1], yc + 0.7, ZS + 0.5)), 'alloy', prt)
    emit('mh_l_lever', box((XLEV[0], yc2 - LEVL, ZS - 0.8), (XLEV[1], yc2 + 0.8, ZS + 0.8)), 'rail', shf)
    emit('mh_l_grip', cyl((XLEV[0] - 1.2, yc2 - LEVL + 1.0, ZS), (XLEV[1] + 1.2, yc2 - LEVL + 1.0, ZS), 1.3, 10), 'rail', shf)
    emit('mh_l_link', box((XLNK[0], YC1 - 0.8, ZS - 3.8), (XLNK[1], yc2 + 0.8, ZS - 2.2)), 'alloy', lnk)
    return {'strip': {'x': [[c - 1.3, c + 1.3] for c, _ in C_S], 'y': [Y0S, y1 - 0.7], 'topLowered': 38.0, 'topRaised': 38.0 + LIFT}, 'camShafts': {'rearY': YC1, 'frontY': yc2, 'z': ZS, 'camBar': [2 * CAM_L, 2 * CAM_T], 'turn': -90.0},
            'lever': {'x': list(XLEV), 'onShaft': 'front', 'length': LEVL, 'lowered': 'lying towards the cabinet', 'raised': 'upright'}, 'slide': slide, 'travelTabY': ytab, 'lugSeatY': [lug0, lug1], 'keeperTabGap': 0.4}
BRK = [(-345.1, 22.0), (-343.6, 22.0), (-343.6, 28.0), (-340.9, 28.0), (-340.9, 32.7), (-343.3, 32.7), (-343.3, 31.0), (-345.1, 31.0)]     # hinge bracket (y, z): plate on the face under the lip + ear in front of the lip
def version_A():
    pre = 'mh_a_'; info = lift_set(pre, FR, STRA, SHFA, SHRA, LNKA, Y1A, YC2A, DA)
    for y0, y1 in ((-336.3, -333.8), (-318.2, -315.7)): emit(pre + 'cross', box((-347.9, y0, 30.7), (-252.1, y1, 32.7)), 'alloy', FR)
    for (c, s), leg, fold in zip(C_S, (LEGL, LEGR), (-90.0, 90.0)):
        emit(pre + 'knuckle', cyl((c - 2.2, YH, ZHI), (c + 2.2, YH, ZHI), 0.9, 12), 'alloy', FR)
        xa, xb = sorted((c + s * 2.5, c + s * 4.1)); emit(pre + 'hinge_bracket', prism_x(BRK, xa, xb), 'alloy')
        emit(pre + 'hinge_pin', cyl((c + s * 2.45, YH, ZHI), (c + s * 4.4, YH, ZHI), 0.5, 8), 'alloy')
        emit(pre + 'leg', box((c - 1.15, -314.9, 0.9), (c + 1.15, -312.6, 32.8)), 'alloy', leg)
        emit(pre + 'leg_foot', box((c - 2.0, -314.85, 0.1), (c + 2.0, -312.4, 1.0)), 'enamel_dark', leg)
        emit(pre + 'leg_bolt', cyl((c, -312.7, ZHI), (c, -312.2, ZHI), 0.8, 8), 'alloy', leg)
    info.update({'hinge': {'axis': 'X through (y %.1f, z %.1f)' % (YH, ZHI), 'y': YH, 'z': ZHI, 'fold': -90.0, 'brackets': 'two, on the face under the sill lip beside the inner beam walls'},
                 'legs': {'y': [-314.9, -312.6], 'x': [c for c, _ in C_S], 'pivotZ': ZHI, 'fold': {'L': -90.0, 'R': 90.0}, 'footZ': 0.1, 'folded': 'along the front cross tube towards the centre'},
                 'beamsY': [Y0B, Y1A], 'outerEdgeY': -312.4})
    return info
P_PARK = [[0, 1, 0, -55.0], [-1, 0, 0, -570.0], [0, 0, 1, 0], [0, 0, 0, 1]]                                            # docked -> parked on the end wall: (x, y) -> (y - 55, -x - 570)
LATP = (-331.0, 23.9); LAT_REL = -12.0
def version_B():
    pre = 'mh_b_'; info = lift_set(pre, CART, STRB, SHFB, SHRB, LNKB, Y1B, YC2B, DB); YP = (-339.5, -304.5)
    for yp in YP:
        emit(pre + 'base', box((-353.0, yp - 1.4, 9.0), (-247.0, yp + 1.4, 12.0)), 'enamel_dark', CART)
        for c, _ in C_S:
            emit(pre + 'post', box((c - 1.5, yp - 1.5, 11.9), (c + 1.5, yp + 1.5, 30.7)), 'enamel_dark', CART)
            emit(pre + 'stem', box((c - 1.2, yp - 1.2, 6.9), (c + 1.2, yp + 1.2, 9.1)), 'alloy', CART)
            emit(pre + 'wheel_rnd', cyl((c - 1.0, yp, 3.7), (c + 1.0, yp, 3.7), 3.6, 14), RUB, CART)
    for x in (-350.0, -300.0, -250.0): emit(pre + 'tie', box((x - 1.3, YP[0] + 1.3, 9.2), (x + 1.3, YP[1] - 1.3, 11.8)), 'enamel_dark', CART)
    for c, _ in C_S:
        emit(pre + 'cone_rnd', cyl((c, YP[0] - 1.4, 22.0), (c, -344.2, 22.0), 1.6, 12), 'alloy', CART); emit(pre + 'cone_rnd', cyl((c, -344.1, 22.0), (c, -344.8, 22.0), 1.0, 12), 'alloy', CART)
        emit(pre + 'socket', tube((c, FACE_Y - 0.1, 22.0), (c, -342.2, 22.0), 3.0, 1.9, 12), 'alloy')                                # dock on the cabinet face under the sill
        yq = -c - 570.0; emit(pre + 'park_socket', tube((-400.1, yq, 22.0), (-397.2, yq, 22.0), 3.0, 1.9, 12), 'alloy')            # the same dock on the end wall (parking)
    emit(pre + 'keeper_bar', cyl((-304.0, -342.0, 22.0), (-296.0, -342.0, 22.0), 0.7, 10), 'alloy'); emit(pre + 'park_keeper_bar', cyl((-397.0, -274.0, 22.0), (-397.0, -266.0, 22.0), 0.7, 10), 'alloy')
    for xa, xb in ((-304.9, -303.7), (-296.3, -295.1)):
        emit(pre + 'keeper_lug', box((xa, FACE_Y - 0.1, 20.6), (xb, -341.1, 23.4)), 'alloy'); emit(pre + 'park_keeper_lug', box((-400.1, -xb - 570.0, 20.6), (-396.1, -xa - 570.0, 23.4)), 'alloy')
    for xa, xb in ((-301.7, -301.1), (-298.9, -298.3)): emit(pre + 'latch_plate', box((xa, LATP[0] - 1.6, 11.7), (xb, LATP[0] + 1.6, 25.6)), 'enamel_dark', CART)
    emit(pre + 'latch_pin', cyl((-301.9, LATP[0], LATP[1]), (-298.1, LATP[0], LATP[1]), 0.6, 8), 'alloy', CART)
    emit(pre + 'latch', prism_x([(-343.9, 20.6), (-343.0, 20.6), (-343.0, 23.2), (-299.5, 23.2), (-299.5, 24.6), (-343.9, 24.6)], -300.9, -299.1), 'alloy', LAT)
    emit(pre + 'pedal', box((-304.0, -302.6, 24.5), (-296.0, -297.6, 25.3)), 'rail', LAT)
    info.update({'wheels': {'x': [c for c, _ in C_S], 'y': list(YP), 'r': 3.6}, 'beamsY': [Y0B, Y1B], 'outerEdgeY': -297.6, 'dock': {'cones': [[c, 22.0] for c, _ in C_S], 'sockets': 'tube r 3.0 / 1.9 on the face, 2.8 proud', 'keeperBar': [-300.0, -342.0, 22.0],
                 'latch': {'pivot': list(LATP), 'release': LAT_REL, 'pedalY': [-302.6, -297.6]}}, 'park': {'transform': P_PARK, 'sockets': [[-400.0, -220.0, 22.0], [-400.0, -320.0, 22.0]], 'keeperBar': [-397.0, -270.0, 22.0]}})
    return info
# ------------------------------------------------------------------ transforms and states
def rot_x(deg, cy, cz):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[1, 0, 0, 0], [0, c, -s, cy - c * cy + s * cz], [0, s, c, cz - s * cy - c * cz], [0, 0, 0, 1]])
def rot_y(deg, cx, cz):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, 0, s, cx - c * cx - s * cz], [0, 1, 0, 0], [-s, 0, c, cz + s * cx - c * cz], [0, 0, 0, 1]])
def tr(dx, dy, dz): return np.array([[1, 0, 0, dx], [0, 1, 0, dy], [0, 0, 1, dz], [0, 0, 0, 1]], float)
BP = json.load(open(BPL, encoding='utf-8')); BST = BP['states']; REL = np.array(BST['released'][HKL], float); assert np.allclose(REL, np.array(BST['released'][HKR], float))
assert np.allclose(np.array(BST['pulled'][MOD], float), tr(0, TRAVEL, 0))
def module(dy, dz, released, pre=None):
    M = tr(0, dy, dz); H = M @ REL if released else M
    if pre is not None: M = pre @ M; H = pre @ H
    return {MOD: M, HKL: H, HKR: H}
def lift_up(strips, shf, shr, lnk, yc2, pre=None):
    d = {strips: tr(0, 0, LIFT), shf: rot_x(-90.0, yc2, ZS), shr: rot_x(-90.0, YC1, ZS), lnk: tr(0, -3.0, 3.0)}
    return d if pre is None else {k: pre @ v for k, v in d.items()}
RF = rot_x(-90.0, YH, ZHI); GA = (FR, STRA, SHFA, SHRA, LNKA); GB = (CART, STRB, SHFB, SHRB, LNKB, LAT); PP = np.array(P_PARK, float)
STATES = {'pulled': BST['pulled'], 'latched': {},
          'a_stowed': {**{p: RF for p in GA}, LEGL: RF @ rot_y(-90.0, C_S[0][0], ZHI), LEGR: RF @ rot_y(90.0, C_S[1][0], ZHI)},
          'a_ready': {}, 'a_stop': module(TRAVEL, 0, True), 'a_lifted': {**module(TRAVEL, LIFT, True), **lift_up(STRA, SHFA, SHRA, LNKA, YC2A)},
          'a_out': {**module(TRAVEL + DA, LIFT, True), **lift_up(STRA, SHFA, SHRA, LNKA, YC2A)}, 'a_seated': module(TRAVEL + DA, 0, False),
          'b_parked': {p: PP for p in GB}, 'b_ready': {}, 'b_stop': module(TRAVEL, 0, True), 'b_lifted': {**module(TRAVEL, LIFT, True), **lift_up(STRB, SHFB, SHRB, LNKB, YC2B)},
          'b_out': {**module(TRAVEL + DB, LIFT, True), **lift_up(STRB, SHFB, SHRB, LNKB, YC2B)}, 'b_seated': module(TRAVEL + DB, 0, False),
          'b_rolled': {**{p: tr(0, 30.0, 0) for p in GB}, **module(TRAVEL + DB, 0, False, tr(0, 30.0, 0))}, 'b_landed': {**{p: PP for p in GB}, **module(TRAVEL + DB, 0, False, PP)}}
STATES = {k: {p: np.asarray(M, float).round(9).tolist() for p, M in v.items()} for k, v in STATES.items()}
# ------------------------------------------------------------------ build
def build(tag):
    global NEW
    NEW = []; info = version_A() if tag == 'A' else version_B(); NN = len(NEW)
    out = {'n': np.r_[n0, [len(V) for _, _, V, _ in NEW]].astype(n0.dtype), 'pts': np.concatenate([S0['pts']] + [V for _, _, V, _ in NEW]), 'part': np.r_[part0, [p for p, _, _, _ in NEW]],
           'piece': np.r_[piece0, [pc for _, pc, _, _ in NEW]], 'zone': np.r_[zone0, [zn for _, _, _, zn in NEW]], 'isNew': np.r_[np.zeros(len(n0), bool), np.ones(NN, bool)]}
    np.savez_compressed(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag), **out)
    cnt = {}
    for p, pc, V, zn in NEW: k = p + '/' + pc; cnt.setdefault(k, [0, 0, zn]); cnt[k][0] += 1; cnt[k][1] += len(V) - 2
    return {'droppedFaces': 0, 'newFaces': NN, 'newTris': int(sum(len(V) - 2 for _, _, V, _ in NEW)), 'byPart': {p: int(sum(len(V) - 2 for q, _, V, _ in NEW if q == p)) for p in sorted({p for p, _, _, _ in NEW})}, 'pieces': cnt, 'info': info}
REP = {t: build(t) for t in ('A', 'B')}
json.dump({'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame', 'convention': '4x4 rows; applied to the part as authored (module latched; A frame folded out with legs down and lift lowered; B cart docked and latched with lift lowered); a part not named in a state stays as authored',
           'mechanism': {'accepted': 'service_hook_l / r, service_module (0..18.3 to the stop) and iso_handle as in candidate-machinery-starboard-b; not changed',
                         'lift': 'both versions: the lever on the front cam shaft turns both shafts -90 deg about X through (y, z %.1f) (rear y %.1f; front A %.1f / B %.1f), the link translates (0, -3, +3), the strips rise %.1f; the module rides on the strips' % (ZS, YC1, YC2A, YC2B, LIFT),
                         'A': 'frame group (frame, strips, shafts, link) folds -90 deg about X through (y %.1f, z %.1f); legs turn 90 deg about Y through their corner pivots (x -350 / -250, z %.1f)' % (YH, ZHI, ZHI),
                         'B': 'cart group (cart, strips, shafts, link, latch) rolls; the latch releases %.0f deg about X through (y %.1f, z %.1f); parked / landed = docked pose mapped by (x, y) -> (y - 55, -x - 570) on to the end-wall dock' % (LAT_REL, *LATP)},
           'sequence': {'A': ['a_stowed', 'a_ready', 'a_stop', 'a_lifted', 'a_out', 'a_seated'], 'B': ['b_parked', 'b_ready', 'b_stop', 'b_lifted', 'b_out', 'b_seated', 'b_rolled', 'b_landed']},
           'states': STATES}, open(os.path.join(WORK, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
LAY = {'base': BASE, 'room': {'x': [-400.0, -204.0], 'aisleBetweenFacesY': [-345.0, -195.0], 'aisleBetweenLipsY': [LIP_Y, -196.0], 'door': 'x -204..-196, opening y -315..-225, leaf slides -93 Y (to port)', 'restRoomCorridorY': [-362.0, -190.0], 'light': 'preview room point light (-300, -270, 240)'},
       'accepted': {'face': FACE_Y, 'lip': LIP_Y, 'sill': SILL_Z, 'railEndY': RAIL_END, 'railTop': RAIL_TOP, 'travel': TRAVEL, 'trayLatched': list(TRAY), 'lugLatched': list(LUG), 'lugX': [[-347.0, -345.0], [-255.0, -253.0]], 'stopBlockTop': STOP_TOP,
                    'hookRelease': -40.0, 'isolator': 'SM_TL26_IsoHandle in the starboard niche (x -335..-265, z 88..150), shaft (x -315, z 118)'},
       'lift': {'shaftZ': ZS, 'camHalf': [CAM_L, CAM_T], 'lift': LIFT, 'offsetAt': 'strip offset(theta) = %.1f sin(theta) + %.1f cos(theta) - %.1f' % (CAM_L, CAM_T, CAM_T), 'rearShaftY': YC1},
       'A': REP['A']['info'], 'B': REP['B']['info'], 'counts': {t: {k: v for k, v in REP[t].items() if k not in ('info', 'pieces')} for t in REP}, 'pieces': {t: REP[t]['pieces'] for t in REP},
       'parts': {'A': {'group': list(GA), 'legs': [LEGL, LEGR], 'strips': STRA, 'shaftFront': SHFA, 'shaftRear': SHRA, 'link': LNKA, 'body': FR}, 'B': {'group': list(GB), 'strips': STRB, 'shaftFront': SHFB, 'shaftRear': SHRB, 'link': LNKB, 'body': CART, 'latch': LAT}},
       'module': {'part': MOD, 'hooks': [HKL, HKR]}}
json.dump(LAY, open(os.path.join(WORK, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('MH_LAYOUT', json.dumps({t: {k: v for k, v in REP[t].items() if k not in ('info', 'pieces')} for t in REP}), 'zones', sorted(ZONES))
