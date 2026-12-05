# TL26 machinery-room service equipment study (Claude): a pump group on the inboard face (y -345) of the port machine block (SM_TL26_Interior_Crew piece machine_port,
# x -390..-215 / y -430..-345 / z 0..170), seen from the machinery door (x -200) and from the aisle. The P0 source defines NO pumps, valves or pipes anywhere in the
# room (two plain graphite blocks + the liner_tech end wall): the group below is a design suggestion for the drive-section coolant loop.
# Shared by A and B: a service bay cut into the face (x -366..-234, z 35..151, 35 deep, liner_tech walls, alloy lip 1.5 proud), the supply main entering through the
# bay's -X (end wall) side at z 72 and the return leaving through the +X (door) side at z 128, both with wall flanges.
#   A  fixed pump on a bedplate: supply main -> gate valve (handwheel) -> axial suction eye of the volute casing (axis X); discharge leaves the volute tangentially at the
#      top -> riser -> lever valve + gauge -> return run at z 128 back towards the door side. Motor on the +X side of the casing, coupling guard, feet, drain cock.
#   B  pull-out service module: fixed seat = two floor rails (+Y travel), a rear manifold block with two spigots (supply z 72, return z 104) fed by the same wall
#      flanges, two keeper pins on the bay side walls, two stop blocks at the rail front ends. Module (preview part SM_TL26_PV_ServiceModule) = tray on the rails,
#      two cheeks, front cross bar + U handle, the pump on the tray, suction elbow + discharge elbow ending in two socket tubes that slide over the spigots; two hooks
#      (SM_TL26_PV_ModuleHookL / R, pivot on the cheeks) whose noses sit behind the keeper pins; push the levers back 55 deg to lift the noses, pull +Y 18.5 cm to the
#      stop lugs (module front then 23 cm out of the face, couplings parted), lift off the rails to take it away.
# Writes <work>/data/pieces_now.npz (base, isNew cleared), pieces_A.npz, pieces_B.npz (latched pose), pieces_Bp.npz (pulled pose, for the close-up only),
# placements.json (states latched / released / pulled) and layout.json. Usage: python -B mq_layout.py <base pieces.npz> <work dir>
import sys, os, math, json
import numpy as np
sys.dont_write_bytecode = True
BASE, WORK = sys.argv[1:3]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
D = np.load(BASE); KEYS = ('n', 'pts', 'part', 'piece', 'zone')
S0 = {k: D[k] for k in KEYS}; S0['isNew'] = np.zeros(len(D['n']), bool); np.savez_compressed(os.path.join(WORK, 'data', 'pieces_now.npz'), **S0)
n0 = S0['n']; off0 = np.r_[0, np.cumsum(n0)]; part0 = S0['part'].astype(str); piece0 = S0['piece'].astype(str); zone0 = S0['zone'].astype(str)
IC = 'SM_TL26_Interior_Crew'; MOD = 'SM_TL26_PV_ServiceModule'; HOOKL, HOOKR = 'SM_TL26_PV_ModuleHookL', 'SM_TL26_PV_ModuleHookR'
# ------------------------------------------------------------------ the block and the bay
FX, FY, FZ0, FZ1 = (-390.0, -215.0), -345.0, -0.6, 170.0                     # machine_port face plane y -345
BX0, BX1, BZ0, BZ1, BYB = -366.0, -234.0, 35.0, 151.0, -380.0                 # bay opening and back wall
LIP, LPR, LIN = 3.5, 1.5, 0.3                                                 # lip width, proud of the face, inset of its inner edge from the bay walls
ZS, ZR = 72.0, 128.0                                                          # supply main / return run heights (wall flanges)
FLY = -374.0                                                                  # y of the runs along the bay back (pipes r 5 / 4 stay 1 cm off the back wall y -380)
PUMP_Y_A = -364.0; PUMP_Y_B = -355.5; RC, RM = 11.0, 9.5                      # pump axis y per version; casing / motor radius (B: split ring r 12 stays 0.2 off the manifold front)
# ------------------------------------------------------------------ solid helpers (faces oriented outward by signed volume)
def newell(V): return sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V)))
def orient(F):
    vol = 0.0
    for V in F:
        for i in range(1, len(V) - 1): vol += np.dot(V[0], np.cross(V[i], V[i + 1])) / 6.0
    return [V[::-1].copy() for V in F] if vol < 0 else F
def box(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); F = []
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
def tube(c0, c1, ro, ri, nseg=16):
    """hollow tube: outer and inner walls + two ring ends (inner wall looks inward)"""
    c0, c1, ax, a, b = frame(c0, c1); T = np.linspace(0, 2 * math.pi, nseg + 1)[:-1]
    O0 = [c0 + ro * (math.cos(t) * a + math.sin(t) * b) for t in T]; I0 = [c0 + ri * (math.cos(t) * a + math.sin(t) * b) for t in T]; d = c1 - c0; F = []
    for i in range(nseg):
        j = (i + 1) % nseg
        F.append(np.array([O0[i], O0[j], O0[j] + d, O0[i] + d])); F.append(np.array([I0[j], I0[i], I0[i] + d, I0[j] + d]))
        F.append(np.array([O0[j], O0[i], I0[i], I0[j]])); F.append(np.array([O0[i] + d, O0[j] + d, I0[j] + d, I0[i] + d]))
    # orientation: ring faces (normal along the axis) point away from the tube's middle; wall faces point radially outward (outer wall) or inward (inner wall)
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
def quad(P): return [np.asarray(P, float)]
# ------------------------------------------------------------------ pieces
NEW = []
def emit(pc, F, zn, part=IC): NEW.extend((part, pc, np.asarray(V, float), zn) for V in F)
def bay():
    """the opening in the face, the bay walls, the lip and the two wall flanges with pipe stubs (shared by A and B)"""
    x0, x1 = FX; yf = FY
    # face sheet with the hole: four quads looking +y (above / below / each side), oriented like the old face
    emit('mq_face', quad([(x0, yf, BZ1), (x0, yf, FZ1), (x1, yf, FZ1), (x1, yf, BZ1)]), 'graphite')
    emit('mq_face', quad([(x0, yf, FZ0), (x0, yf, BZ0), (x1, yf, BZ0), (x1, yf, FZ0)]), 'graphite')
    emit('mq_face', quad([(x0, yf, BZ0), (x0, yf, BZ1), (BX0, yf, BZ1), (BX0, yf, BZ0)]), 'graphite')
    emit('mq_face', quad([(BX1, yf, BZ0), (BX1, yf, BZ1), (x1, yf, BZ1), (x1, yf, BZ0)]), 'graphite')
    for V in NEW[-4:]:
        if newell(V[2])[1] < 0: V[2][:] = V[2][::-1]
    # bay walls (single faces looking into the bay)
    emit('mq_bay_back', quad([(BX0, BYB, BZ0), (BX1, BYB, BZ0), (BX1, BYB, BZ1), (BX0, BYB, BZ1)]), 'liner_tech')
    emit('mq_bay_floor', quad([(BX0, BYB, BZ0), (BX0, yf, BZ0), (BX1, yf, BZ0), (BX1, BYB, BZ0)]), 'liner_tech')
    emit('mq_bay_ceiling', quad([(BX0, BYB, BZ1), (BX1, BYB, BZ1), (BX1, yf, BZ1), (BX0, yf, BZ1)]), 'liner_tech')
    emit('mq_bay_side', quad([(BX0, BYB, BZ0), (BX0, BYB, BZ1), (BX0, yf, BZ1), (BX0, yf, BZ0)]), 'liner_tech')
    emit('mq_bay_side', quad([(BX1, BYB, BZ0), (BX1, yf, BZ0), (BX1, yf, BZ1), (BX1, BYB, BZ1)]), 'liner_tech')
    for V in NEW[-5:]:
        nm = newell(V[2]); c = V[2].mean(0); want = np.array([(BX0 + BX1) / 2, (BYB + yf) / 2, (BZ0 + BZ1) / 2]) - c
        if nm @ want < 0: V[2][:] = V[2][::-1]
    # lip: four strips round the opening, 0.1 into the face, 1.5 proud, inner edge 0.3 off the bay walls, side strips 0.1 clear of the end strips
    ya, yb = yf - 0.1, yf + LPR; ix0, ix1, iz0, iz1 = BX0 - LIN, BX1 + LIN, BZ0 - LIN, BZ1 + LIN
    emit('mq_lip', box((ix0 - LIP, ya, iz1), (ix1 + LIP, yb, iz1 + LIP)), 'alloy'); emit('mq_lip', box((ix0 - LIP, ya, iz0 - LIP), (ix1 + LIP, yb, iz0)), 'alloy')
    emit('mq_lip', box((ix0 - LIP, ya, iz0 + 0.1), (ix0, yb, iz1 - 0.1)), 'alloy'); emit('mq_lip', box((ix1, ya, iz0 + 0.1), (ix1 + LIP, yb, iz1 - 0.1)), 'alloy')
    # wall flanges + pipe stubs: supply on the -X wall at z 72, return on the +X wall at z 128 (pipe stubs end 0.1 inside the flanges; the version pipes start there)
    emit('mq_flange_supply', cyl((BX0 - 0.1, FLY, ZS), (BX0 + 1.6, FLY, ZS), 8.5, 16), 'alloy')
    emit('mq_flange_return', cyl((BX1 + 0.1, FLY, ZR), (BX1 - 1.6, FLY, ZR), 7.5, 16), 'alloy')
    for k in range(6):
        t = 2 * math.pi * k / 6
        emit('mq_flange_bolt', cyl((BX0 + 1.5, FLY + 6.8 * math.cos(t), ZS + 6.8 * math.sin(t)), (BX0 + 2.6, FLY + 6.8 * math.cos(t), ZS + 6.8 * math.sin(t)), 0.9, 6), 'alloy')
        emit('mq_flange_bolt', cyl((BX1 - 1.5, FLY + 5.9 * math.cos(t), ZR + 5.9 * math.sin(t)), (BX1 - 2.6, FLY + 5.9 * math.cos(t), ZR + 5.9 * math.sin(t)), 0.9, 6), 'alloy')
def pump(pre, x_c, yc, zc, part=IC):
    """volute pump + motor, axis +X at (yc, zc): casing r RC x x_c-12..x_c+4 (suction eye on -X), split ring, coupling guard, motor r RM, terminal box, drain cock.
    returns the suction flange x (pipe from -X ends 0.1 inside it) and the discharge nozzle top (riser starts 0.1 inside it)"""
    xs0, xs1 = x_c - 12.0, x_c + 4.0
    emit(pre + 'casing', cyl((xs0, yc, zc), (xs1, yc, zc), RC, 16, math.pi / 16), 'enamel', part)
    emit(pre + 'casing_ring', cyl((xs0 + 6.0, yc, zc), (xs0 + 8.4, yc, zc), RC + 1.0, 16, math.pi / 16), 'alloy', part)
    emit(pre + 'suction_nozzle', cyl((xs0 - 2.6, yc, zc), (xs0 + 0.1, yc, zc), 6.5, 12), 'enamel', part)
    emit(pre + 'suction_flange', cyl((xs0 - 5.0, yc, zc), (xs0 - 2.5, yc, zc), 8.5, 16), 'alloy', part)
    emit(pre + 'coupling_guard', cyl((xs1 - 0.1, yc, zc), (xs1 + 3.1, yc, zc), 6.0, 12), 'alloy', part)
    emit(pre + 'motor', cyl((xs1 + 3.0, yc, zc), (xs1 + 40.0, yc, zc), RM, 16, math.pi / 16), 'graphite', part)
    emit(pre + 'motor_cap', cyl((xs1 + 39.9, yc, zc), (xs1 + 43.0, yc, zc), RM - 1.5, 16, math.pi / 16), 'alloy', part)
    emit(pre + 'terminal_box', box((xs1 + 14.0, yc - 5.0, zc + RM - 1.5), (xs1 + 26.0, yc + 5.0, zc + RM + 5.5)), 'enamel_dark', part)
    emit(pre + 'volute_nozzle', box((x_c - 8.0, yc - 4.0, zc + RC - 3.0), (x_c, yc + 4.0, zc + RC + 9.0)), 'enamel', part)      # tangential outlet at the top
    emit(pre + 'drain_cock', cyl((x_c - 4.0, yc, zc - RC + 0.5), (x_c - 4.0, yc, zc - RC - 5.5), 1.4, 8), 'alloy', part)
    emit(pre + 'drain_cock', box((x_c - 4.7, yc - 0.7, zc - RC - 6.0), (x_c + 1.5, yc + 0.7, zc - RC - 4.6)), 'rail', part)
    return xs0 - 5.0, zc + RC + 9.0, (x_c - 4.0)
def feet(pre, x_c, yc, zc, zbed, part=IC):
    """casing foot and two motor feet from the bodies down to 0.2 into the bed at zbed"""
    xs1 = x_c + 4.0
    emit(pre + 'foot', box((x_c - 10.0, yc - 8.0, zbed - 0.2), (x_c + 2.0, yc + 8.0, zc - RC + 1.0)), 'enamel', part)
    for xa in (xs1 + 6.0, xs1 + 32.0): emit(pre + 'foot', box((xa, yc - 7.0, zbed - 0.2), (xa + 6.0, yc + 7.0, zc - RM + 1.0)), 'graphite', part)
def handwheel(pre, x, yc, z_body, part=IC):
    """gate valve body r 7 on a pipe along X at height ZS: bonnet up, handwheel (rail) at z_body + 18"""
    emit(pre + 'valve_body', cyl((x - 4.5, yc, z_body), (x + 4.5, yc, z_body), 7.0, 12), 'enamel_dark', part)
    emit(pre + 'valve_bonnet', cyl((x, yc, z_body + 6.9), (x, yc, z_body + 18.3), 2.6, 10), 'alloy', part)
    emit(pre + 'handwheel', cyl((x, yc, z_body + 18.0), (x, yc, z_body + 19.6), 7.0, 16), 'rail', part)
    emit(pre + 'handwheel_hub', cyl((x, yc, z_body + 18.5), (x, yc, z_body + 21.0), 2.2, 10), 'alloy', part)
def lever_valve(pre, x, yc, zc, part=IC):
    """ball valve body r 5.5 on a pipe along X, lever (rail) lying along +X on top"""
    emit(pre + 'valve_body', cyl((x - 4.0, yc, zc), (x + 4.0, yc, zc), 5.5, 12), 'enamel_dark', part)
    emit(pre + 'valve_stem', cyl((x, yc, zc + 5.4), (x, yc, zc + 8.1), 1.4, 8), 'alloy', part)
    emit(pre + 'lever', box((x - 1.0, yc - 1.0, zc + 7.9), (x + 16.0, yc + 1.0, zc + 9.7)), 'rail', part)
def gauge(pre, x, yc, zc, part=IC):
    emit(pre + 'gauge_stem', cyl((x, yc, zc), (x, yc + 9.1, zc), 1.2, 8), 'alloy', part)
    emit(pre + 'gauge_rim', cyl((x, yc + 9.0, zc), (x, yc + 11.0, zc), 4.5, 16), 'enamel_dark', part)
    emit(pre + 'gauge_face', cyl((x, yc + 10.9, zc), (x, yc + 11.3, zc), 3.8, 16), 'ceramic', part)
def version_A():
    pre = 'mq_a_'; yc, zc = PUMP_Y_A, ZS; xc = -306.0
    emit(pre + 'bedplate', box((-352.0, yc - 14.0, BZ0 - 0.2), (-258.0, yc + 14.0, BZ0 + 3.8)), 'alloy')
    xsf, znz, xr = pump(pre, xc, yc, zc); feet(pre, xc, yc, zc, BZ0 + 3.8)
    # supply main: from the wall flange (ends 0.1 inside it) along +X into the suction flange; gate valve in the run
    emit(pre + 'supply_main', cyl((BX0 + 1.5, FLY, ZS), (-348.0, FLY, ZS), 5.0, 12), 'alloy')
    emit(pre + 'supply_elbow', box((-353.0, FLY - 5.0, ZS - 5.0), (-343.0, yc + 5.0, ZS + 5.0)), 'alloy')                              # header block: turns from the back run into the pump plane
    emit(pre + 'supply_main', cyl((-343.1, yc, ZS), (xsf + 0.1, yc, ZS), 5.0, 12), 'alloy')
    handwheel(pre, -334.0, yc, ZS)
    # discharge: riser from the volute nozzle, elbow, run back along +X at ZR through a lever valve and a gauge into the return flange
    emit(pre + 'riser', cyl((xr, yc, znz - 0.1), (xr, yc, ZR - 3.9), 4.0, 12), 'alloy')
    emit(pre + 'return_elbow', box((xr - 4.0, yc - 4.0, ZR - 4.0), (xr + 4.0, yc + 4.0, ZR + 4.0)), 'alloy')
    emit(pre + 'return_run', cyl((xr + 3.9, yc, ZR), (-262.0, yc, ZR), 4.0, 12), 'alloy')
    emit(pre + 'return_elbow', box((-266.0, FLY - 4.0, ZR - 4.0), (-258.0, yc + 4.0, ZR + 4.0)), 'alloy')                              # return block: turns from the pump plane into the back run
    emit(pre + 'return_run', cyl((-258.1, FLY, ZR), (BX1 - 1.5, FLY, ZR), 4.0, 12), 'alloy')
    lever_valve(pre, -288.0, yc, ZR); gauge(pre, -300.0, yc, ZR)
    return {'bay': 'x -366..-234, z 35..151, 35 deep', 'pumpAxis': [yc, zc], 'reach': {'handwheel': [-334.0, yc, ZS + 19.0], 'lever': [-280.0, yc, ZR + 9.0], 'drain': [-310.0, yc, ZS - RC - 5.0]}}
# ---- B
RAILX = (-350.0, -250.0); TRAVEL = 18.3; HOOK_DEG = -40.0
MX0, MX1 = -360.0, -240.0; TY0, TY1 = -367.5, -350.0; TZ0 = BZ0 + 3.2; TZ1 = TZ0 + 2.5                 # tray x / y / z (0.2 above the rail tops)
CHX = ((MX0 + 0.2, MX0 + 2.2), (MX1 - 2.2, MX1 - 0.2)); CHY0 = TY0 + 0.2; CHY1 = -344.0; CHZ1 = 112.0  # cheeks 0.2 inside the tray ends and rear (no shared planes)
PIV = (-347.0, 104.0); PIN = (-350.0, 100.0)                                                     # hook pivot (y, z) at the bay mouth above the keeper pin axis (y, z); both along X
# hook plate profile (y, z): nose y -353.5..-351.5 hanging from z 99 to the arm, arm y -353.5..-345.5 at z 102.5..105.5 passing 1.3 over the pin, lever y -348.5..-345.5 up to z 120.
# The nose face sits 0.3 behind the pin; pulling the lever towards the aisle (-40 deg about +X through the pivot) lifts the nose up and back over the pin.
HOOK_PROF = [(-353.5, 99.0), (-351.5, 99.0), (-351.5, 102.5), (-345.5, 102.5), (-345.5, 120.0), (-348.5, 120.0), (-348.5, 105.5), (-353.5, 105.5)]
def version_B():
    pre = 'mq_b_'; yc, zc = PUMP_Y_B, ZS; xc = -312.0
    # fixed seat
    for xr_ in RAILX: emit(pre + 'rail', box((xr_ - 2.0, BYB + 0.1, BZ0 - 0.2), (xr_ + 2.0, -346.0, BZ0 + 3.0)), 'alloy')
    emit(pre + 'manifold', box((-352.0, BYB - 0.1, 50.0), (-258.0, -368.0, 140.0)), 'enamel_dark')
    emit(pre + 'supply_feed', cyl((BX0 + 1.5, FLY, ZS), (-351.9, FLY, ZS), 5.0, 12), 'alloy')
    emit(pre + 'return_feed', cyl((-258.1, FLY, ZR), (BX1 - 1.5, FLY, ZR), 4.0, 12), 'alloy')
    emit(pre + 'spigot_supply', cyl((-338.0, -368.1, ZS), (-338.0, -363.0, ZS), 5.0, 12), 'alloy')
    emit(pre + 'spigot_return', cyl((-308.0, -368.1, 104.0), (-308.0, -363.0, 104.0), 4.0, 12), 'alloy')
    for x0_, x1_, sg in ((BX0, BX0 + 1.6, 1), (BX1, BX1 - 1.6, -1)):
        emit(pre + 'keeper_boss', cyl((x0_ - 0.1 * sg, PIN[0], PIN[1]), (x1_, PIN[0], PIN[1]), 3.0, 12), 'alloy')
        emit(pre + 'keeper_pin', cyl((x1_ - 0.1 * sg, PIN[0], PIN[1]), (x0_ + 5.7 * sg, PIN[0], PIN[1]), 1.2, 10), 'alloy')              # ends 0.5 off the cheek
    for xl in (MX0 + 14.0, MX1 - 14.0): emit(pre + 'stop_block', box((xl - 1.5, -347.0, BZ0 - 0.2), (xl + 1.5, -345.3, BZ0 + 2.8)), 'alloy')
    # module (authored latched)
    m = 'mq_m_'
    emit(m + 'tray', box((MX0, TY0, TZ0), (MX1, TY1, TZ1)), 'alloy', MOD)
    for xl in (MX0 + 14.0, MX1 - 14.0): emit(m + 'stop_lug', box((xl - 1.0, TY0 + 0.2, TZ0 - 2.2), (xl + 1.0, TY0 + 2.2, TZ0 + 0.2)), 'alloy', MOD)
    for x0_, x1_ in CHX: emit(m + 'cheek', box((x0_, CHY0, TZ1 - 0.2), (x1_, CHY1, CHZ1)), 'graphite', MOD)
    emit(m + 'front_bar', box((CHX[0][1] - 0.1, -346.0, 88.0), (CHX[1][0] + 0.1, -344.2, 96.0)), 'alloy', MOD)
    emit(m + 'rear_bar', box((CHX[0][1] - 0.1, CHY0 + 0.2, 85.0), (CHX[1][0] + 0.1, CHY0 + 2.2, 93.0)), 'alloy', MOD)
    for xh in (-341.0, -259.0): emit(m + 'handle_post', box((xh - 2.5, -344.1, 90.0), (xh + 2.5, -339.5, 94.0)), 'alloy', MOD)
    emit(m + 'handle', cyl((-340.9, -341.6, 92.0), (-259.1, -341.6, 92.0), 1.8, 10), 'rail', MOD)
    xsf, znz, xr = pump(m, xc, yc, zc, MOD); feet(m, xc, yc, zc, TZ1, MOD)
    # suction: socket tube over the supply spigot -> short run +Y -> elbow -> run +X into the suction flange
    emit(m + 'socket_supply', tube((-338.0, -367.8, ZS), (-338.0, -361.9, ZS), 6.4, 5.4, 16), 'alloy', MOD)
    emit(m + 'suction_elbow', box((-343.0, -362.0, ZS - 5.0), (-333.0, yc + 5.0, ZS + 5.0)), 'alloy', MOD)                            # one block from the socket to the pump plane
    emit(m + 'suction_run', cyl((-333.1, yc, ZS), (xsf + 0.1, yc, ZS), 5.0, 12), 'alloy', MOD)
    # discharge: riser from the volute -> elbow block at z 104 -> run -Y into the return socket over the return spigot
    emit(m + 'riser', cyl((xr, yc, znz - 0.1), (xr, yc, 100.1), 4.0, 12), 'alloy', MOD)
    emit(m + 'discharge_elbow', box((xr - 4.0, yc - 4.0, 100.0), (-304.0, yc + 4.0, 108.0)), 'alloy', MOD)
    emit(m + 'discharge_run', cyl((-308.0, yc - 3.9, 104.0), (-308.0, -361.9, 104.0), 4.0, 12), 'alloy', MOD)
    emit(m + 'socket_return', tube((-308.0, -367.8, 104.0), (-308.0, -361.8, 104.0), 5.4, 4.4, 16), 'alloy', MOD)
    # hooks: plate 1.5 thick 0.2 off the cheek outer face, pivot pin r 2 let 0.1 into the cheek, grip tube at the lever top (starts inside the plate)
    py, pz = PIV
    for part, (x0_, x1_), sg in ((HOOKL, CHX[0], -1), (HOOKR, CHX[1], 1)):
        xo = x0_ if sg < 0 else x1_                                                       # cheek outer face
        emit('mq_h_plate', prism_x(HOOK_PROF, xo + sg * 0.2, xo + sg * 1.7), 'rail', part)
        emit('mq_h_pin', cyl((xo - sg * 0.1, py, pz), (xo + sg * 2.0, py, pz), 2.0, 12), 'alloy', part)
        emit('mq_h_grip', cyl((xo + sg * 1.0, py, 118.0), (xo + sg * 4.5, py, 118.0), 1.6, 10), 'rail', part)
    return {'module': {'x': [MX0, MX1], 'y': [TY0, CHY1], 'z': [TZ0 - 2.2, CHZ1], 'travel': TRAVEL, 'hookRelease': HOOK_DEG, 'hookPivot': list(PIV), 'keeperPin': list(PIN) + [1.2], 'hookProfile': HOOK_PROF}, 'pumpAxis': [yc, zc],
            'reach': {'handle': [-300.0, -341.6, 92.0], 'hookL': [MX0 - 2.0, py, 118.0], 'hookR': [MX1 + 2.0, py, 118.0]}}
# ------------------------------------------------------------------ transforms for the B states
def rot_x(deg, cy, cz):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [[1, 0, 0, 0], [0, c, -s, cy - c * cy + s * cz], [0, s, c, cz - s * cy - c * cz], [0, 0, 0, 1]]
def ty(t): return [[1, 0, 0, 0], [0, 1, 0, t], [0, 0, 1, 0], [0, 0, 0, 1]]
R = np.array(rot_x(HOOK_DEG, PIV[0], PIV[1])); T = np.array(ty(TRAVEL)); RT = (T @ R).tolist()
STATES = {'latched': {}, 'released': {HOOKL: rot_x(HOOK_DEG, *PIV), HOOKR: rot_x(HOOK_DEG, *PIV)}, 'pulled': {MOD: ty(TRAVEL), HOOKL: RT, HOOKR: RT}}
# ------------------------------------------------------------------ build
def build(tag):
    global NEW
    NEW = []
    drop = np.zeros(len(n0), bool)
    for i in np.flatnonzero((part0 == IC) & (piece0 == 'machine_port')):
        if newell(S0['pts'][off0[i]:off0[i + 1]])[1] > 0: drop[i] = True                  # only the inboard (+Y) face is replaced
    assert drop.sum() == 1
    idx = np.flatnonzero(~drop); n = n0[idx]; pts = np.concatenate([S0['pts'][off0[i]:off0[i + 1]] for i in idx]); part, piece, zone = part0[idx].copy(), piece0[idx].copy(), zone0[idx].copy()
    bay(); info = version_A() if tag == 'A' else version_B()
    NN = len(NEW)
    out = {'n': np.r_[n, [len(V) for _, _, V, _ in NEW]].astype(n0.dtype), 'pts': np.concatenate([pts] + [V for _, _, V, _ in NEW]), 'part': np.r_[part, [p for p, _, _, _ in NEW]],
           'piece': np.r_[piece, [pc for _, pc, _, _ in NEW]], 'zone': np.r_[zone, [zn for _, _, _, zn in NEW]], 'isNew': np.r_[np.zeros(len(n), bool), np.ones(NN, bool)]}
    np.savez_compressed(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag), **out)
    if tag == 'B':                                                                          # pulled pose as its own scene (close-up render + check)
        o2 = {k: v.copy() for k, v in out.items()}; offn = np.r_[0, np.cumsum(o2['n'])]
        for p, M in STATES['pulled'].items():
            M = np.asarray(M, float)
            for f in np.flatnonzero(o2['part'].astype(str) == p): o2['pts'][offn[f]:offn[f + 1]] = o2['pts'][offn[f]:offn[f + 1]] @ M[:3, :3].T + M[:3, 3]
        np.savez_compressed(os.path.join(WORK, 'data', 'pieces_Bp.npz'), **o2)
    cnt = {}
    for p, pc, V, zn in NEW: k = p + '/' + pc; cnt.setdefault(k, [0, 0, zn]); cnt[k][0] += 1; cnt[k][1] += len(V) - 2
    return {'droppedFaces': int(drop.sum()), 'newFaces': NN, 'newTris': int(sum(len(V) - 2 for _, _, V, _ in NEW)), 'byPart': {p: int(sum(len(V) - 2 for q, _, V, _ in NEW if q == p)) for p in sorted({p for p, _, _, _ in NEW})}, 'pieces': cnt, 'info': info}
REP = {t: build(t) for t in ('A', 'B')}
json.dump({'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame', 'convention': '4x4 rows; applied to the part as authored (module latched in the bay); a part not named in a state stays as authored',
           'mechanism': {'module': {'part': MOD, 'travel': '+Y %.1f cm on the two floor rails to the stop lugs, then lift off' % TRAVEL, 'hooks': 'SM_TL26_PV_ModuleHookL / R rotate %.0f deg about +X through (y %.1f, z %.1f) on the cheeks: pull the grips towards the aisle to lift the noses up and back over the keeper pins' % (HOOK_DEG, *PIV)}},
           'states': STATES}, open(os.path.join(WORK, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
LAY = {'base': BASE, 'room': {'x': [-400.0, -204.0], 'aisle_y': [-345.0, -115.0], 'door': 'x -204..-196, y -315..-225, slides -93 Y (to port)', 'light': 'preview room point light (-300, -270, 240)'},
       'now': {'machine_port': 'graphite box x -390..-215 / y -430..-345 / z -0.6..170 (5 faces, no bottom)', 'machine_starboard': 'graphite box x -390..-215 / y -195..-115 / z -0.6..170', 'end_wall': 'machinery_end_wall x -400 (liner_tech)',
               'equipment': 'none: the P0 source (tl_layout.py "# machinery") defines the two blocks only; no pump, valve or pipe exists anywhere in the room'},
       'dropped': {'faces': 1, 'what': 'the +Y (inboard) face of machine_port; its other four faces are kept'},
       'bay': {'opening': [BX0, BX1, BZ0, BZ1], 'depth': FY - BYB, 'lip': 'alloy %.1f wide, %.1f proud, 0.1 into the face, inner edge %.1f off the bay walls' % (LIP, LPR, LIN), 'supplyFlange': [BX0, -376.0, ZS], 'returnFlange': [BX1, -376.0, ZR],
               'useSuggested': 'drive-section coolant loop: supply main from the end-wall side, return towards the door side; design suggestion, nothing is defined in the P0 source'},
       'A': REP['A']['info'], 'B': REP['B']['info'], 'counts': {t: {k: v for k, v in REP[t].items() if k not in ('info', 'pieces')} for t in REP}, 'pieces': {t: REP[t]['pieces'] for t in REP},
       'service': {'A': 'stands in the aisle at about (-305, -300) facing -Y (the bay); handwheel at z 91 near the end-wall side, valve lever and gauge at z 137 near the door side, drain cock under the casing; nothing to move',
                   'B': 'stands at about (-300, -300) facing -Y: pulls both yellow grips towards the aisle (%.0f deg; the noses lift up and back over the keeper pins), pulls the handle +Y %.1f cm to the stops (front bar then %.1f cm out of the face), lifts the module off the rails' % (-HOOK_DEG, TRAVEL, TRAVEL + 1.0)}}
json.dump(LAY, open(os.path.join(WORK, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('MQ_LAYOUT', json.dumps({t: {k: v for k, v in REP[t].items() if k not in ('info', 'pieces')} for t in REP}))
