# TL26 machinery-room starboard cabinet study (Claude): a power isolation station for the port pump group on the aisle-side face (y -195) of the starboard machine block
# (SM_TL26_Interior_Crew piece machine_starboard, graphite box x -390..-215 / y -195..-115 / z -0.6..170). Base = candidate-machinery-module-b data/pieces.npz (module latched).
#   shared  the block's -Y face replaced by a face sheet with an opening; the recess / niche walls (liner_tech) behind it
#   A       flush isolation panel: 0.4 sheet with 2.5 folded returns seated flush in a 6 cm recess on four corner standoffs (4 screw heads); shaft boss + hub + yellow lever with knob,
#           crank pin at r 4; coupler link (alloy) in front of the lever plane to the pointer crank pin; pointer boss + hub + arm + yellow needle over a ceramic quadrant scale with
#           two dark end marks: a parallelogram linkage, so the needle turns with the lever (OFF = down, ON = towards the end wall, -X)
#   B       recessed operating niche 70 x 62 x 20 with an alloy lip; one folded plate (back 0.4 + hood + shelf + two side flanges) on four spacer bosses with screw heads; the isolator
#           body on the plate with boss + hub + yellow lever + knob inside a flat guard ring on three posts; the harness (dark tube) leaves the body gland downwards along the plate,
#           under a saddle clamp with two screws, into a 90 deg conduit elbow whose horizontal leg enters the plate through a gland nut just above the shelf (where it enters the cabinet)
# Moving preview parts: A SM_TL26_PV_IsoHandle / SM_TL26_PV_IsoLink / SM_TL26_PV_IsoPointer, B SM_TL26_PV_IsoHandleB; states off (authored) / on (+90 deg about +Y through the shaft);
# pulled = the port module states of the base (copied) for the standing check.
# Writes <work>/data/pieces_now.npz (base, isNew cleared), pieces_A.npz, pieces_B.npz, placements.json, layout.json. Usage: python -B ms_layout.py <base pieces.npz> <base placements.json> <work dir>
import sys, os, math, json
import numpy as np
sys.dont_write_bytecode = True
BASE, BPL, WORK = sys.argv[1:4]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
D = np.load(BASE); KEYS = ('n', 'pts', 'part', 'piece', 'zone')
S0 = {k: D[k] for k in KEYS}; S0['isNew'] = np.zeros(len(D['n']), bool); np.savez_compressed(os.path.join(WORK, 'data', 'pieces_now.npz'), **S0)
n0 = S0['n']; off0 = np.r_[0, np.cumsum(n0)]; part0 = S0['part'].astype(str); piece0 = S0['piece'].astype(str); zone0 = S0['zone'].astype(str)
IC = 'SM_TL26_Interior_Crew'; HAND, LINK, PTR, HANDB = 'SM_TL26_PV_IsoHandle', 'SM_TL26_PV_IsoLink', 'SM_TL26_PV_IsoPointer', 'SM_TL26_PV_IsoHandleB'
# ------------------------------------------------------------------ the block and the operating face
FX, FY, FZ0, FZ1 = (-390.0, -215.0), -195.0, -0.6, 170.0                     # machine_starboard face plane y -195 (looks -Y, into the aisle); +Y goes into the cabinet
XH, ZH = -315.0, 118.0                                                        # isolator shaft axis (along Y) for both versions: A handle / B handle
XP, ZP = -290.0, 118.0                                                        # A pointer axis
CR = 4.0                                                                      # A crank radius (handle pin and pointer pin)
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
def prism(prof, axis, a0, a1):
    """closed 2-D profile (any winding) in the plane normal to `axis` (0 x, 1 y, 2 z; profile coords = the other two axes in order), extruded from a0 to a1; caps ear-clipped"""
    o = [k for k in range(3) if k != axis]; Q = np.asarray(prof, float); a = 0.5 * np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1])
    if a < 0: Q = Q[::-1]
    def P(u, v, w): p = np.zeros(3); p[o[0]] = u; p[o[1]] = v; p[axis] = w; return p
    F = [np.array([P(ua, va, a0), P(ua, va, a1), P(ub, vb, a1), P(ub, vb, a0)]) for (ua, va), (ub, vb) in zip(Q, np.roll(Q, -1, 0))]
    for t in earclip(Q): F.append(np.array([P(Q[k][0], Q[k][1], a1) for k in t])); F.append(np.array([P(Q[k][0], Q[k][1], a0) for k in t]))
    return orient(F)
def quad(P): return [np.asarray(P, float)]
def ring(cx, cz, r0, r1, y0, y1, nseg=32):
    """closed annular band (rectangular cross-section) about an axis along Y through (cx, cz): four quad bands, no caps"""
    T = np.linspace(0, 2 * math.pi, nseg + 1)[:-1]; F = []
    P = lambda r, t, y: np.array([cx + r * math.cos(t), y, cz + r * math.sin(t)])
    for i in range(nseg):
        t0, t1 = T[i], T[(i + 1) % nseg]
        F.append(np.array([P(r1, t0, y0), P(r1, t1, y0), P(r1, t1, y1), P(r1, t0, y1)]))          # outer
        F.append(np.array([P(r0, t0, y0), P(r0, t0, y1), P(r0, t1, y1), P(r0, t1, y0)]))          # inner
        F.append(np.array([P(r1, t0, y0), P(r0, t0, y0), P(r0, t1, y0), P(r1, t1, y0)]))          # y0 face
        F.append(np.array([P(r1, t0, y1), P(r1, t1, y1), P(r0, t1, y1), P(r0, t0, y1)]))          # y1 face
    return orient(F)
def sector(cx, cz, r0, r1, deg0, deg1, nseg):
    """annular sector profile (x, z) from deg0 to deg1 (degrees in the x-z plane, 0 = +X, 90 = +Z)"""
    T = np.radians(np.linspace(deg0, deg1, nseg + 1)); outer = [(cx + r1 * math.cos(t), cz + r1 * math.sin(t)) for t in T]; inner = [(cx + r0 * math.cos(t), cz + r0 * math.sin(t)) for t in T[::-1]]; return outer + inner
# ------------------------------------------------------------------ pieces
NEW = []
def emit(pc, F, zn, part=IC): NEW.extend((part, pc, np.asarray(V, float), zn) for V in F)
def screw(pc, c, axis, r=0.9, h=0.3, into=0.1, part=IC):
    """screw head r on a surface: axis = outward unit vector; the head stands h proud and is let `into` the surface"""
    c = np.asarray(c, float); a = np.asarray(axis, float); emit(pc, cyl(c - a * into, c + a * h, r, 8), 'alloy', part)
def face_with_hole(x0, x1, z0, z1):
    """the block's -Y face as four quads round the opening x0..x1 / z0..z1 (looking -Y, like the old face)"""
    xa, xb = FX; yf = FY
    for Vq in (quad([(xa, yf, z1), (xa, yf, FZ1), (xb, yf, FZ1), (xb, yf, z1)]), quad([(xa, yf, FZ0), (xa, yf, z0), (xb, yf, z0), (xb, yf, FZ0)]),
               quad([(xa, yf, z0), (xa, yf, z1), (x0, yf, z1), (x0, yf, z0)]), quad([(x1, yf, z0), (x1, yf, z1), (xb, yf, z1), (xb, yf, z0)])):
        V = Vq[0]
        if newell(V)[1] > 0: V = V[::-1].copy()
        emit('ms_face', [V], 'graphite')
def recess(x0, x1, z0, z1, yb, pc='ms_recess'):
    """recess walls behind the opening: back wall at yb (looking -Y) and four side walls looking inward"""
    c = np.array([(x0 + x1) / 2, (FY + yb) / 2, (z0 + z1) / 2])
    for Vq in (quad([(x0, yb, z0), (x1, yb, z0), (x1, yb, z1), (x0, yb, z1)]), quad([(x0, yb, z0), (x0, FY, z0), (x1, FY, z0), (x1, yb, z0)]), quad([(x0, yb, z1), (x1, yb, z1), (x1, FY, z1), (x0, FY, z1)]),
               quad([(x0, yb, z0), (x0, yb, z1), (x0, FY, z1), (x0, FY, z0)]), quad([(x1, yb, z0), (x1, FY, z0), (x1, FY, z1), (x1, yb, z1)])):
        V = Vq[0]
        if newell(V) @ (c - V.mean(0)) < 0: V = V[::-1].copy()
        emit(pc, [V], 'liner_tech')
def iso_handle(part, xh, zh, y_hub0, length, knob_r=1.7, with_pin=False, pc='ms_'):
    """hub (alloy r 2.6, 2.1 long from y_hub0 towards -Y), yellow lever 2.4 x 1.2 down to zh - length, knob at the end; optional crank pin at r CR (A)"""
    emit(pc + 'hub', cyl((xh, y_hub0, zh), (xh, y_hub0 - 2.1, zh), 2.6, 12), 'alloy', part)
    yl0 = y_hub0 - 2.0; emit(pc + 'lever', box((xh - 1.2, yl0 - 1.2, zh - length), (xh + 1.2, yl0, zh + 1.0)), 'rail', part)
    emit(pc + 'knob', cyl((xh, yl0 - 1.1, zh - length + 1.0), (xh, yl0 - 3.6, zh - length + 1.0), knob_r, 12), 'rail', part)
    if with_pin: emit(pc + 'crank_pin', cyl((xh, yl0 - 1.1, zh - CR), (xh, yl0 - 3.7, zh - CR), 0.7, 8), 'alloy', part)
    return yl0 - 1.2                                                                           # lever front plane
# ---- A: flush isolation panel
A_X0, A_X1, A_Z0, A_Z1 = -332.0, -268.0, 92.0, 146.0; A_DEPTH = 6.0; A_SHEET = 0.4; A_RET = 2.5
def version_A():
    pre = 'ms_a_'; yb = FY + A_DEPTH
    face_with_hole(A_X0, A_X1, A_Z0, A_Z1); recess(A_X0, A_X1, A_Z0, A_Z1, yb)
    px0, px1, pz0, pz1 = A_X0 + 0.5, A_X1 - 0.5, A_Z0 + 0.5, A_Z1 - 0.5                                   # panel 63 x 53 in the 64 x 54 cut (0.5 gap)
    emit(pre + 'panel', box((px0, FY, pz0), (px1, FY + A_SHEET, pz1)), 'enamel_dark')                   # front sheet, flush with the face
    yr0, yr1 = FY + A_SHEET - 0.1, FY + A_SHEET + A_RET                                                   # folded returns, 0.1 into the sheet
    emit(pre + 'panel_return', box((px0 + 0.1, yr0, pz1 - A_SHEET - 0.1), (px1 - 0.1, yr1, pz1 - 0.1)), 'enamel_dark'); emit(pre + 'panel_return', box((px0 + 0.1, yr0, pz0 + 0.1), (px1 - 0.1, yr1, pz0 + A_SHEET + 0.1)), 'enamel_dark')
    emit(pre + 'panel_return', box((px0 + 0.1, yr0, pz0 + A_SHEET + 0.2), (px0 + A_SHEET + 0.1, yr1, pz1 - A_SHEET - 0.2)), 'enamel_dark'); emit(pre + 'panel_return', box((px1 - A_SHEET - 0.1, yr0, pz0 + A_SHEET + 0.2), (px1 - 0.1, yr1, pz1 - A_SHEET - 0.2)), 'enamel_dark')
    for xs_ in (px0 + 3.0, px1 - 3.0):
        for zs_ in (pz0 + 3.0, pz1 - 3.0):
            emit(pre + 'standoff', cyl((xs_, yb + 0.1, zs_), (xs_, FY + A_SHEET + 0.1, zs_), 1.5, 8), 'alloy')                 # corner standoffs from the recess back to the sheet
            screw(pre + 'screw', (xs_, FY, zs_), (0, -1, 0))
    # shaft boss on the sheet, hub, lever, knob, crank pin (handle part); the pointer station; the coupler link in front of both
    emit(pre + 'boss', cyl((XH, FY + 0.1, ZH), (XH, FY - 2.0, ZH), 3.5, 12), 'alloy')
    yfront = iso_handle(HAND, XH, ZH, FY - 1.9, 15.0, with_pin=True, pc='ms_a_')
    emit(pre + 'ptr_boss', cyl((XP, FY + 0.1, ZP), (XP, FY - 1.8, ZP), 2.4, 12), 'alloy')
    emit(pre + 'ptr_hub', cyl((XP, FY - 1.7, ZP), (XP, FY - 3.8, ZP), 1.8, 10), 'alloy', PTR)
    emit(pre + 'ptr_arm', box((XP - 0.7, FY - 4.5, ZP - CR - 0.7), (XP + 0.7, FY - 3.7, ZP + 0.5)), 'alloy', PTR)                # crank arm to the pin
    emit(pre + 'needle', box((XP - 0.3, FY - 5.0, ZP - 0.5), (XP + 10.0, FY - 4.4, ZP + 0.4)), 'rail', PTR)                        # yellow needle over the scale: OFF towards the door (+X), ON down (opposite the crank, clear of the link)
    emit(pre + 'ptr_pin', cyl((XP, FY - 4.6, ZP - CR), (XP, FY - 7.6, ZP - CR), 0.7, 8), 'alloy', PTR)
    emit(pre + 'link', box((XH - 0.9, FY - 6.8, ZH - CR - 0.9), (XP + 0.9, FY - 6.0, ZH - CR + 0.9)), 'alloy', LINK)              # coupler, 0.9 in front of the lever plane
    emit(pre + 'scale', prism(sector(XP, ZP, 6.5, 10.5, 270.0, 360.0, 12), 1, FY + 0.1, FY - 0.6), 'ceramic')                       # quadrant from down (ON) to +X (OFF), on the door side of the pointer
    for ang, nm in ((0.0, 'mark_off'), (270.0, 'mark_on')):
        t = math.radians(ang); c0 = np.array([XP + 7.0 * math.cos(t), 0, ZP + 7.0 * math.sin(t)]); c1 = np.array([XP + 10.0 * math.cos(t), 0, ZP + 10.0 * math.sin(t)])
        w = np.array([-math.sin(t), 0, math.cos(t)]) * 0.5; P4 = [c0 - w, c1 - w, c1 + w, c0 + w]
        emit(pre + nm, prism([(p[0], p[2]) for p in P4], 1, FY - 0.5, FY - 0.9), 'enamel_dark')
    return {'panel': [px0, px1, pz0, pz1], 'recessDepth': A_DEPTH, 'sheet': A_SHEET, 'returns': A_RET, 'shaft': [XH, ZH], 'pointer': [XP, ZP], 'crankRadius': CR, 'leverLength': 15.0, 'leverFrontY': yfront,
            'linkY': [FY - 6.8, FY - 6.0], 'needle': 'OFF horizontal towards the door (+X), ON down; scale quadrant r 6.5..10.5 from +X to -Z with enamel_dark marks', 'reach': {'knob': [XH, FY - 5.0, ZH - 14.0], 'pointer': [XP + 5.0, FY - 4.7, ZP]}}
# ---- B: recessed operating niche with a folded plate
B_X0, B_X1, B_Z0, B_Z1 = -335.0, -265.0, 88.0, 150.0; B_DEPTH = 20.0; B_PLY = FY + 15.0; B_T = 0.4; LIP, LPR, LIN = 2.5, 1.0, 0.3
def version_B():
    pre = 'ms_b_'; yb = FY + B_DEPTH
    face_with_hole(B_X0, B_X1, B_Z0, B_Z1); recess(B_X0, B_X1, B_Z0, B_Z1, yb, 'ms_niche')
    ya, yb_ = FY + 0.1, FY - LPR; ix0, ix1, iz0, iz1 = B_X0 - LIN, B_X1 + LIN, B_Z0 - LIN, B_Z1 + LIN
    emit(pre + 'lip', box((ix0 - LIP, yb_, iz1), (ix1 + LIP, ya, iz1 + LIP)), 'alloy'); emit(pre + 'lip', box((ix0 - LIP, yb_, iz0 - LIP), (ix1 + LIP, ya, iz0)), 'alloy')
    emit(pre + 'lip', box((ix0 - LIP, yb_, iz0 + 0.1), (ix0, ya, iz1 - 0.1)), 'alloy'); emit(pre + 'lip', box((ix1, yb_, iz0 + 0.1), (ix1 + LIP, ya, iz1 - 0.1)), 'alloy')
    # folded plate: back panel + hood + shelf + two side flanges (each 0.4, let 0.1 into the back panel; hood / shelf 0.1 below / above the panel edges, flanges 0.1 inside them)
    plx0, plx1, plz0, plz1 = B_X0 + 2.0, B_X1 - 2.0, B_Z0 + 2.0, B_Z1 - 2.0; yp0, yp1 = B_PLY, B_PLY + B_T; yf_ = FY + 2.0                      # plate front at y -182, folds forward to y -193
    emit(pre + 'plate_back', box((plx0, yp0, plz0), (plx1, yp1, plz1)), 'alloy')
    emit(pre + 'plate_hood', box((plx0 + 0.1, yf_, plz1 - B_T - 0.1), (plx1 - 0.1, yp0 + 0.1, plz1 - 0.1)), 'alloy'); emit(pre + 'plate_shelf', box((plx0 + 0.1, yf_, plz0 + 0.1), (plx1 - 0.1, yp0 + 0.1, plz0 + B_T + 0.1)), 'alloy')
    emit(pre + 'plate_flange', box((plx0 + 0.1, yf_, plz0 + B_T + 0.2), (plx0 + B_T + 0.1, yp0 + 0.1, plz1 - B_T - 0.2)), 'alloy'); emit(pre + 'plate_flange', box((plx1 - B_T - 0.1, yf_, plz0 + B_T + 0.2), (plx1 - 0.1, yp0 + 0.1, plz1 - B_T - 0.2)), 'alloy')
    for xw, xf_, sg in ((B_X0, plx0 + 0.1, 1), (B_X1, plx1 - 0.1, -1)):                                                                     # spacer bosses wall -> flange, screw heads on the flange inside
        for zs_ in (plz0 + 10.0, plz1 - 10.0):
            ys_ = FY + 7.0; emit(pre + 'spacer', cyl((xw - 0.1 * sg, ys_, zs_), (xf_ + 0.1 * sg, ys_, zs_), 1.2, 8), 'alloy'); screw(pre + 'screw', (xf_ + B_T * sg, ys_, zs_), (sg, 0, 0), r=0.8)
    # isolator body on the plate, boss, hub, lever, knob; flat guard ring on three posts
    bx0, bx1, bz0, bz1 = XH - 8.0, XH + 8.0, ZH - 9.0, ZH + 10.0; ybody = yp0 - 6.5
    emit(pre + 'body', box((bx0, ybody, bz0), (bx1, yp0 + 0.1, bz1)), 'enamel_dark')
    emit(pre + 'boss', cyl((XH, ybody + 0.1, ZH), (XH, ybody - 1.6, ZH), 3.5, 12), 'alloy')
    yfront = iso_handle(HANDB, XH, ZH, ybody - 1.5, 10.0, pc='ms_b_')
    yring = yfront - 2.6; RING = 13.0                                                                                                      # ring plane just in front of the knob (knob 2.4 proud of the lever), r 12.3..13.7
    emit(pre + 'guard_ring', ring(XH, ZH, RING - 0.7, RING + 0.7, yring, yring - 1.0, 32), 'alloy')
    for ang in (90.0, 215.0, 325.0):
        t = math.radians(ang); emit(pre + 'guard_post', cyl((XH + RING * math.cos(t), yp0 + 0.1, ZH + RING * math.sin(t)), (XH + RING * math.cos(t), yring + 0.1, ZH + RING * math.sin(t)), 0.9, 8), 'alloy')
    # harness: gland under the body -> dark tube down the plate -> saddle clamp -> conduit elbow -> horizontal leg into the plate through a gland nut above the shelf
    xh_, yh_ = XH, yp0 - 4.0                                                                                                               # harness axis 4 in front of the plate
    emit(pre + 'gland', cyl((xh_, yh_, bz0 + 0.1), (xh_, yh_, bz0 - 2.6), 2.3, 10), 'alloy')
    ze = plz0 + 4.5                                                                                                                        # elbow centre
    emit(pre + 'harness', cyl((xh_, yh_, bz0 - 2.5), (xh_, yh_, ze + 2.0), 1.6, 10), 'enamel_dark')                                        # dark tube down into the elbow collar
    zc = plz0 + 12.0; emit(pre + 'clamp', box((xh_ - 2.6, yh_ - 2.0, zc - 0.8), (xh_ + 2.6, yh_ - 1.4, zc + 0.8)), 'alloy')                     # saddle strip over the tube (0.2 into it)
    emit(pre + 'clamp', box((xh_ - 2.5, yh_ - 1.5, zc - 0.7), (xh_ - 1.4, yp0 + 0.1, zc + 0.7)), 'alloy'); emit(pre + 'clamp', box((xh_ + 1.4, yh_ - 1.5, zc - 0.7), (xh_ + 2.5, yp0 + 0.1, zc + 0.7)), 'alloy')
    for xs_ in (xh_ - 2.0, xh_ + 2.0): screw(pre + 'clamp_screw', (xs_, yh_ - 2.0, zc), (0, -1, 0), r=0.6, h=0.3)
    emit(pre + 'elbow', box((xh_ - 2.5, yh_ - 2.5, ze - 2.5), (xh_ + 2.5, yh_ + 2.5, ze + 2.5)), 'alloy')                                   # elbow corner block
    emit(pre + 'elbow', cyl((xh_, yh_, ze + 2.4), (xh_, yh_, ze + 4.5), 2.4, 10), 'alloy')                                                   # collar taking the harness
    emit(pre + 'elbow', cyl((xh_, yh_ + 2.4, ze), (xh_, yp0 - 0.5, ze), 2.4, 10), 'alloy')                                                   # horizontal leg into the gland nut
    emit(pre + 'gland_nut', cyl((xh_, yp0 - 1.0, ze), (xh_, yp0 + 0.1, ze), 3.0, 6), 'alloy')                                                 # hex nut on the plate = where the harness enters the cabinet
    return {'niche': [B_X0, B_X1, B_Z0, B_Z1], 'depth': B_DEPTH, 'lip': 'alloy %.1f wide, %.1f proud' % (LIP, LPR), 'plate': {'x': [plx0, plx1], 'z': [plz0, plz1], 'backY': [yp0, yp1], 'foldsTo': yf_, 'thickness': B_T},
            'body': [bx0, bx1, bz0, bz1], 'shaft': [XH, ZH], 'leverLength': 10.0, 'guardRing': {'radius': RING, 'y': yring}, 'harness': {'axisX': xh_, 'y': yh_, 'glandZ': bz0, 'clampZ': zc, 'elbowZ': ze, 'entersPlateAt': [xh_, yp0, ze]},
            'reach': {'knob': [XH, yfront - 2.5, ZH - 9.0], 'clamp': [xh_, yh_ - 2.4, zc]}}
# ------------------------------------------------------------------ transforms
def rot_y(deg, cx, cz):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [[c, 0, s, cx - c * cx - s * cz], [0, 1, 0, 0], [-s, 0, c, cz + s * cx - c * cz], [0, 0, 0, 1]]
def tr(dx, dy, dz): return [[1, 0, 0, dx], [0, 1, 0, dy], [0, 0, 1, dz], [0, 0, 0, 1]]
ON_DEG = 90.0; RY = rot_y(ON_DEG, XH, ZH); RP = rot_y(ON_DEG, XP, ZP); LT = tr(-CR * math.sin(math.radians(ON_DEG)), 0.0, CR * (1 - math.cos(math.radians(ON_DEG))))
BP = json.load(open(BPL, encoding='utf-8'))['states']
STATES = {'off': {}, 'on': {HAND: RY, PTR: RP, LINK: LT, HANDB: RY}, 'pulled': BP['pulled'], 'pulled_on': {**BP['pulled'], HAND: RY, PTR: RP, LINK: LT, HANDB: RY}}
# ------------------------------------------------------------------ build
def build(tag):
    global NEW
    NEW = []
    drop = np.zeros(len(n0), bool)
    for i in np.flatnonzero((part0 == IC) & (piece0 == 'machine_starboard')):
        if newell(S0['pts'][off0[i]:off0[i + 1]])[1] < 0: drop[i] = True                  # only the aisle-side (-Y) face is replaced
    assert drop.sum() == 1
    idx = np.flatnonzero(~drop); n = n0[idx]; pts = np.concatenate([S0['pts'][off0[i]:off0[i + 1]] for i in idx]); part, piece, zone = part0[idx].copy(), piece0[idx].copy(), zone0[idx].copy()
    info = version_A() if tag == 'A' else version_B()
    NN = len(NEW)
    out = {'n': np.r_[n, [len(V) for _, _, V, _ in NEW]].astype(n0.dtype), 'pts': np.concatenate([pts] + [V for _, _, V, _ in NEW]), 'part': np.r_[part, [p for p, _, _, _ in NEW]],
           'piece': np.r_[piece, [pc for _, pc, _, _ in NEW]], 'zone': np.r_[zone, [zn for _, _, _, zn in NEW]], 'isNew': np.r_[np.zeros(len(n), bool), np.ones(NN, bool)]}
    np.savez_compressed(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag), **out)
    cnt = {}
    for p, pc, V, zn in NEW: k = p + '/' + pc; cnt.setdefault(k, [0, 0, zn]); cnt[k][0] += 1; cnt[k][1] += len(V) - 2
    return {'droppedFaces': int(drop.sum()), 'newFaces': NN, 'newTris': int(sum(len(V) - 2 for _, _, V, _ in NEW)), 'byPart': {p: int(sum(len(V) - 2 for q, _, V, _ in NEW if q == p)) for p in sorted({p for p, _, _, _ in NEW})}, 'pieces': cnt, 'info': info}
TAGS = sys.argv[4].split(',') if len(sys.argv) > 4 else ['A', 'B']                     # rebuild only the named versions (the others' files stay as they are)
REP = {t: build(t) for t in TAGS}
if len(TAGS) < 2:                                                                     # keep the other version's layout entries
    OLD = json.load(open(os.path.join(WORK, 'data', 'layout.json'), encoding='utf-8'))
    for t in ('A', 'B'):
        if t not in REP: REP[t] = {'info': OLD[t], 'pieces': OLD['pieces'][t], **OLD['counts'][t]}
json.dump({'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame', 'convention': '4x4 rows; applied to the part as authored (isolator OFF, port module latched); a part not named in a state stays as authored',
           'mechanism': {'isolator': {'A': 'SM_TL26_PV_IsoHandle turns +%.0f deg about +Y through (x %.1f, z %.1f): OFF lever down, ON lever towards the end wall (-X); SM_TL26_PV_IsoPointer turns the same about (x %.1f, z %.1f) and SM_TL26_PV_IsoLink translates by (%.2f, 0, %.2f) (parallelogram coupler)' % (ON_DEG, XH, ZH, XP, ZP, LT[0][3], LT[2][3]),
                                      'B': 'SM_TL26_PV_IsoHandleB turns +%.0f deg about +Y through (x %.1f, z %.1f) inside the guard ring' % (ON_DEG, XH, ZH)}, 'portModule': 'states pulled / pulled_on copy the base candidate-machinery-module-b pulled state (module + hooks)'},
           'states': STATES}, open(os.path.join(WORK, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
LAY = {'base': BASE, 'room': {'x': [-400.0, -204.0], 'aisle_y': [-345.0, -115.0], 'aisle_y_modulePulled': [-317.3, -115.0], 'door': 'x -204..-196, y -315..-225, slides -93 Y (to port)', 'light': 'preview room point light (-300, -270, 240)'},
       'now': {'machine_starboard': 'graphite box x -390..-215 / y -195..-115 / z -0.6..170 (5 faces, no bottom); nothing on it', 'doorSees': 'from the door eye (-150, -270, 162) the jamb at x -204 / y -225 hides the face for x > -240; the face x -390..-240 is seen at 2-2.5 px/cm'},
       'dropped': {'faces': 1, 'what': 'the -Y (aisle-side) face of machine_starboard; its other four faces are kept'},
       'A': REP['A']['info'], 'B': REP['B']['info'], 'counts': {t: {k: v for k, v in REP[t].items() if k not in ('info', 'pieces')} for t in REP}, 'pieces': {t: REP[t]['pieces'] for t in REP},
       'stations': {'door': 'eye (-150, -270, 162) -> (-340, -210, 95) hfov 76, door open', 'oblique': 'eye (-245, -255, 162) -> (-305, -195, 118) hfov 60: standing in the aisle turned to starboard', 'close': 'eye (-250, -222, 150) -> (-303, -195, 112) hfov 60, grey',
                    'stand': 'eye (-396, -235, 205) -> (-240, -255, 75) hfov 80: from the end wall corner high up along the aisle towards the door, port module pulled on the left, station on the right, person capsule at the operating point between them'},
       'service': {'standing': [-300.0, -250.0], 'facing': '+Y (the starboard cabinet)', 'capsuleR': 32.0, 'portModulePulledFrontY': -317.3,
                   'note': 'the operator stands in the aisle 55 cm from the face; with the port module pulled to its stops (front at y -317.3) the capsule (y -282..-218) still clears it by 35.3 cm; knob clearances are measured in check.json'}}
json.dump(LAY, open(os.path.join(WORK, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('MS_LAYOUT', json.dumps({t: {k: v for k, v in REP[t].items() if k not in ('info', 'pieces')} for t in REP}))
