# TL26 helm side locker study (Claude): A (flush side-hinged service door on the exposed front, equipment sled on bottom rails pulled out +y) and
#   B (end-pull tool box through the fore end, on bottom rails pulled out +x, clear of the jump-seat wall mount), over candidate-duty-window-lining-b.
#   The locker envelope stays x 900..1060, y -446..-412, z -0.6..58; only the face that gets the opening is dropped (A: the front y -412, B: the fore end x 1060) and rebuilt as a
#   frame with folded returns; top, back and aft end are kept face for face, so the jump-seat mount plate (pressed 0.1 into the front) and the hood (resting on the top) keep their contacts.
#   Sheet / panel 1.2 cm; doors and the box end are folded pans 2.0 deep; gaps 0.3 round moving faces. Moving parts get their own part names (formal step: own FBX + mechanism).
#   Visible side of every polygon = right-hand Newell normal in UE coordinates (emitters orient by an outward hint).
# Writes <work>/<tag>/data/pieces.npz for now, A, A_open, B, B_open (base faces isNew False, new faces at the end) and <work>/layout.json.
# Usage: python -B hl_layout.py <base pieces.npz (candidate-duty-window-lining-b)> <work dir>
import sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
BASE, W = sys.argv[1:3]; j = os.path.join
KEYS = ('n', 'pts', 'part', 'piece', 'zone', 'isNew'); IC = 'SM_TL26_Interior_Crew'
D0 = {k: np.load(BASE)[k] for k in KEYS}; off0 = np.r_[0, np.cumsum(D0['n'])]
X0, X1, Y0, Y1, Z0, Z1 = 900.0, 1060.0, -446.0, -412.0, -0.6, 58.0; TP = 1.2; G = 0.3
pc0 = D0['piece'].astype(str); LK = np.flatnonzero(pc0 == 'helm_side_locker'); assert len(LK) == 5
def face_of(axis, val):
    for f in LK:
        V = D0['pts'][off0[f]:off0[f + 1]]
        if np.allclose(V[:, axis], val): return int(f)
    raise KeyError((axis, val))
F_FRONT, F_FORE = face_of(1, Y1), face_of(0, X1)
def newell(V): return sum(np.cross(V[i], V[(i + 1) % len(V)]) for i in range(len(V)))
class Out:
    def __init__(s): s.F = []
    def poly(s, V, hint, part, piece, zone):
        V = np.asarray(V, float); nv = newell(V)
        assert np.linalg.norm(nv) > 1e-9, (piece, V)
        if nv @ np.asarray(hint, float) < 0: V = V[::-1]
        s.F.append((V, part, piece, zone))
    def rect(s, axis, val, a0, a1, b0, b1, sgn, part, piece, zone):
        """axis-aligned rectangle in plane axis = val over the two other axes (in x, y, z order), facing sgn along axis"""
        o = [k for k in range(3) if k != axis]; V = []
        for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1)):
            p = [0.0, 0.0, 0.0]; p[axis] = val; p[o[0]] = a; p[o[1]] = b; V.append(p)
        h = [0.0, 0.0, 0.0]; h[axis] = sgn; s.poly(V, h, part, piece, zone)
    def box(s, lo, hi, part, piece, zone, skip=()):
        for ax in range(3):
            o = [k for k in range(3) if k != ax]
            for sgn, v in ((-1, lo[ax]), (1, hi[ax])):
                if (ax, sgn) in skip: continue
                s.rect(ax, v, lo[o[0]], hi[o[0]], lo[o[1]], hi[o[1]], sgn, part, piece, zone)
    def ring(s, axis, val, outer, hole, sgn, part, piece, zone):
        """rectangle (a0, a1, b0, b1) minus an inner rectangle, as four strips"""
        a0, a1, b0, b1 = outer; c0, c1, d0, d1 = hole
        for r in ((a0, a1, b0, d0), (a0, a1, d1, b1), (a0, c0, d0, d1), (c1, a1, d0, d1)):
            if r[1] - r[0] > 1e-6 and r[3] - r[2] > 1e-6: s.rect(axis, val, *r, sgn, part, piece, zone)
    def pocket(s, axis, val, inward, a0, a1, b0, b1, depth, part, piece, zone):
        """recessed finger pocket in plane axis = val, sunk 'depth' toward inward (+1 / -1): floor faces out, four walls face into the pocket"""
        o = [k for k in range(3) if k != axis]; v1 = val + inward * depth; lo_, hi_ = min(val, v1), max(val, v1)
        s.rect(axis, v1, a0, a1, b0, b1, -inward, part, piece, zone)
        for oi, (c0, c1, cx0, cx1) in ((0, (a0, a1, b0, b1)), (1, (b0, b1, a0, a1))):
            ax_ = o[oi]; other = o[1 - oi]; rng = {axis: (lo_, hi_), other: (cx0, cx1)}
            for v, sg in ((c0, 1), (c1, -1)):
                kk = [k for k in range(3) if k != ax_]; s.rect(ax_, v, *rng[kk[0]], *rng[kk[1]], sg, part, piece, zone)
    def cyl(s, c, axis, r, h0, h1, part, piece, zone, k=10):
        o = [q for q in range(3) if q != axis]; ring_ = []
        for t in np.linspace(0, 2 * math.pi, k, endpoint=False):
            p = [0.0, 0.0, 0.0]; p[o[0]] = c[0] + r * math.cos(t); p[o[1]] = c[1] + r * math.sin(t); ring_.append(p)
        R = np.array(ring_); A = R.copy(); A[:, axis] = h0; B = R.copy(); B[:, axis] = h1; ctr = np.zeros(3); ctr[o[0]], ctr[o[1]] = c; hA = np.zeros(3); hA[axis] = -1
        s.poly(A, hA, part, piece, zone); s.poly(B, -hA, part, piece, zone)
        for i in range(k):
            q = [A[i], A[(i + 1) % k], B[(i + 1) % k], B[i]]; m = (A[i] + A[(i + 1) % k]) / 2; hint = m.copy(); hint[axis] = 0; cc = ctr.copy(); cc[axis] = 0
            s.poly(q, hint - cc, part, piece, zone)
def cavity(o, lo, hi, skip, piece='hl_cavity', zone='liner_tech'):
    """inside of a compartment: faces looking inward"""
    for ax in range(3):
        oo = [k for k in range(3) if k != ax]
        for sgn, v in ((1, lo[ax]), (-1, hi[ax])):
            if (ax, -sgn) in skip: continue
            o.rect(ax, v, lo[oo[0]], hi[oo[0]], lo[oo[1]], hi[oo[1]], sgn, IC, piece, zone)
def fixings(o):
    """carcass to the ship: two foot angles on the front kick (bolted into the deck and the carcass) + two wall brackets from the top back to the port wall frame (hidden, let 0.1 into the liner)"""
    for xa in (1004.0, 1032.0):
        o.box((xa, -412.1, 0.2), (xa + 8.0, -411.7, 3.0), IC, 'hl_fix_foot', 'alloy')          # upright leg, 0.1 into the front panel
        o.box((xa - 0.1, -411.8, -0.1), (xa + 8.1, -409.5, 0.3), IC, 'hl_fix_foot', 'alloy')   # floor leg, 0.1 into the deck
        o.cyl((xa + 4.0, -410.6), 2, 0.55, 0.2, 0.75, IC, 'hl_fix_bolt_rnd', 'gasket', 8)
        o.cyl((xa + 4.0, 1.7), 1, 0.55, -411.8, -411.25, IC, 'hl_fix_bolt_rnd', 'gasket', 8)
    yl = lambda z: -459.32 + (z - 34.27) / (85.0 - 34.27) * (-466.0 + 459.32)               # port liner facet z 34.27..85
    for xb in (940.0, 1040.0):
        V = [(xb, -446.0 + 0.1, 48.0), (xb, yl(48.0) - 0.1, 48.0), (xb, yl(52.0) - 0.1, 52.0), (xb, -446.0 + 0.1, 52.0)]
        Q = np.array(V); Q2 = Q.copy(); Q2[:, 0] += 2.0
        o.poly(Q, (-1, 0, 0), IC, 'hl_fix_wall_bracket', 'alloy'); o.poly(Q2, (1, 0, 0), IC, 'hl_fix_wall_bracket', 'alloy')
        for i in range(4):
            q = [Q[i], Q[(i + 1) % 4], Q2[(i + 1) % 4], Q2[i]]; m = (Q[i] + Q[(i + 1) % 4]) / 2 - Q.mean(0); m[0] = 0; o.poly(q, m, IC, 'hl_fix_wall_bracket', 'alloy')
def build(tag):
    o = Out(); A = tag.startswith('A'); B = tag.startswith('B'); info = {}
    if A:
        # compartment floor raised to the sill (z 6.0): the kick below stays solid carcass, so the rails run out over the sill, not through the front panel
        OX0, OX1, OZ0, OZ1 = 984.0, 1056.0, 6.0, 52.0; CV = (982.8, -444.8, 6.0), (1058.8, -413.2, 56.8)
        o.ring(1, Y1, (X0, X1, Z0, Z1), (OX0, OX1, OZ0, OZ1), 1, IC, 'hl_front_frame', 'liner')
        o.rect(0, OX0, Y1 - TP, Y1, OZ0, OZ1, 1, IC, 'hl_front_return', 'liner'); o.rect(0, OX1, Y1 - TP, Y1, OZ0, OZ1, -1, IC, 'hl_front_return', 'liner')
        o.rect(2, OZ0, OX0, OX1, Y1 - TP, Y1, 1, IC, 'hl_front_return', 'liner'); o.rect(2, OZ1, OX0, OX1, Y1 - TP, Y1, -1, IC, 'hl_front_return', 'liner')
        o.ring(1, Y1 - TP, (CV[0][0], CV[1][0], CV[0][2], CV[1][2]), (OX0, OX1, OZ0, OZ1), -1, IC, 'hl_cavity', 'liner_tech')
        cavity(o, CV[0], CV[1], skip={(1, 1)})
        # door: folded pan, outer face flush at y -412, finger pocket at the free (aft) edge
        DX0, DX1, DZ0, DZ1, DT = OX0 + G, OX1 - G, OZ0 + G, OZ1 - G, 2.0; DP = 'SM_TL26_HelmLockerDoor'; PX0, PX1, PZ0, PZ1, PD = DX0 + 2.2, DX0 + 5.4, 30.0, 44.0, 1.5
        o.ring(1, Y1, (DX0, DX1, DZ0, DZ1), (PX0, PX1, PZ0, PZ1), 1, DP, 'hl_a_door', 'liner')
        o.pocket(1, Y1, -1, PX0, PX1, PZ0, PZ1, PD, DP, 'hl_a_door_pull', 'graphite')
        o.rect(0, DX0, Y1 - DT, Y1, DZ0, DZ1, -1, DP, 'hl_a_door', 'liner'); o.rect(0, DX1, Y1 - DT, Y1, DZ0, DZ1, 1, DP, 'hl_a_door', 'liner')
        o.rect(2, DZ0, DX0, DX1, Y1 - DT, Y1, -1, DP, 'hl_a_door', 'liner'); o.rect(2, DZ1, DX0, DX1, Y1 - DT, Y1, 1, DP, 'hl_a_door', 'liner')
        o.rect(1, Y1 - DT, DX0, DX1, DZ0, DZ1, -1, DP, 'hl_a_door_back', 'liner_tech')
        # surface piano hinge on the fore edge: axis over the 0.3 gap at (1055.85, -411.2), vertical; knuckles r 0.8 (tangent to the face plane) alternating door / frame,
        #   leaves 0.5 thick let 0.1 into the door face (ending 0.1 short of the door edge) and into the stile (starting 0.1 past the stile edge)
        AX, AY, RK = OX1 - 0.15, -411.2, 0.8
        for k, (z0, z1) in enumerate(((7.0, 18.0), (18.1, 29.0), (29.1, 40.0), (40.1, 51.0))):
            prt = DP if k % 2 == 0 else IC; pce = 'hl_a_hinge_knuckle_door_rnd' if k % 2 == 0 else 'hl_a_hinge_knuckle_rnd'
            o.cyl((AX, AY), 2, RK, z0, z1, prt, pce, 'alloy', 10)
            if k % 2 == 0: o.box((DX1 - 2.4, Y1 - 0.1, z0 + 0.5), (DX1 - 0.1, Y1 + 0.4, z1 - 0.5), DP, 'hl_a_hinge_leaf_door', 'alloy')
            else: o.box((OX1 + 0.1, Y1 - 0.1, z0 + 0.5), (OX1 + 2.4, Y1 + 0.4, z1 - 0.5), IC, 'hl_a_hinge_leaf', 'alloy')
        # opening stop: tab on the lowest door knuckle at PHI from +x; swings down onto the stile face (y -412) at the 95 deg stop
        L, PHI = 1.75, math.radians(float(os.environ.get('HL_STOP_PHI', '76.2'))); tip = (AX + L * math.cos(PHI), AY + L * math.sin(PHI))
        Tq = np.array([[AX + 0.5 * math.cos(PHI) - 0.25 * math.sin(PHI), AY + 0.5 * math.sin(PHI) + 0.25 * math.cos(PHI)], [tip[0] - 0.25 * math.sin(PHI), tip[1] + 0.25 * math.cos(PHI)],
                       [tip[0] + 0.25 * math.sin(PHI), tip[1] - 0.25 * math.cos(PHI)], [AX + 0.5 * math.cos(PHI) + 0.25 * math.sin(PHI), AY + 0.5 * math.sin(PHI) - 0.25 * math.cos(PHI)]])
        Pa = np.c_[Tq, np.full(4, 9.0)]; Pb = np.c_[Tq, np.full(4, 12.0)]
        o.poly(Pa, (0, 0, -1), DP, 'hl_a_door_stop_tab', 'graphite'); o.poly(Pb, (0, 0, 1), DP, 'hl_a_door_stop_tab', 'graphite')
        for i in range(4):
            q = [Pa[i], Pa[(i + 1) % 4], Pb[(i + 1) % 4], Pb[i]]; m = (Pa[i] + Pa[(i + 1) % 4]) / 2 - Pa.mean(0); m[2] = 0; o.poly(q, m, DP, 'hl_a_door_stop_tab', 'graphite')
        # equipment sled on two three-member rails screwed to the compartment floor (pull +y, travel 25): fixed let 0.1 into the floor, mid and inner ride 0.3 / 0.6 above the sill;
        #   closed: the tray back rests 0.1 off a rubber bumper on the back wall; open: a tab under the tray meets a floor block 4 cm inside the opening
        SP = 'SM_TL26_HelmLockerSled'; MP = 'SM_TL26_HelmLockerRailMid'
        for cx in (992.0, 1042.0):
            for nm, w0, w1, zz0, zz1, a0, a1, prt in (('fixed', 0.0, 1.1, 5.9, 7.7, -443.5, -414.5, IC), ('mid', 1.2, 2.1, 6.3, 7.6, -443.0, -415.0, MP), ('inner', 2.2, 3.1, 6.6, 8.0, -442.5, -415.5, SP)):
                o.box((cx + w0, a0, zz0), (cx + w1, a1, zz1), prt, 'hl_a_rail_%s' % nm, 'alloy')
        o.box((986.1, -443.3, 7.9), (1049.9, -417.5, 8.9), SP, 'hl_a_sled_tray', 'alloy')
        o.box((986.0, -417.6, 7.8), (1050.0, -416.6, 34.0), SP, 'hl_a_sled_front', 'liner_tech')
        o.box((1004.0, -416.7, 28.0), (1006.0, -415.6, 31.0), SP, 'hl_a_sled_pull', 'rail'); o.box((1032.0, -416.7, 28.0), (1034.0, -415.6, 31.0), SP, 'hl_a_sled_pull', 'rail')
        o.box((1003.9, -415.7, 28.2), (1034.1, -414.7, 30.8), SP, 'hl_a_sled_pull', 'rail')
        o.box((990.0, -442.0, 8.8), (1046.0, -419.0, 38.0), SP, 'hl_a_module', 'console')
        for zz in (12.0, 16.0, 20.0): o.box((996.0, -419.1, zz), (1042.0, -418.9, zz + 1.2), SP, 'hl_a_module_vent', 'graphite')
        o.box((1018.0, -443.2, 6.5), (1020.0, -442.2, 8.0), SP, 'hl_a_sled_stop_tab', 'graphite')
        o.box((1017.0, -417.2, 5.9), (1021.0, -416.2, 7.6), IC, 'hl_a_sled_stop_block', 'graphite')
        o.box((1016.0, -444.9, 7.6), (1022.0, -443.4, 10.2), IC, 'hl_a_sled_bumper', 'gasket')
        info = {'opening': {'x': [OX0, OX1], 'z': [OZ0, OZ1], 'face': 'front y -412'}, 'cavity': CV, 'door': {'x': [DX0, DX1], 'z': [DZ0, DZ1], 'panDepth': DT, 'hingeAxis': [AX, AY], 'openDeg': 95.0},
                'pull': {'x': [PX0, PX1], 'z': [PZ0, PZ1], 'depth': PD}, 'sled': {'x': [986.0, 1050.0], 'travelY': 25.0, 'midTravelY': 12.5}}
    if B:
        OY0, OY1, OZ0, OZ1 = -443.0, -415.0, 1.2, 50.0; CV = (990.0, -444.8, 1.2), (1058.8, -413.2, 56.8)
        o.rect(0, X1, Y0, Y1, OZ1, Z1, 1, IC, 'hl_end_frame', 'liner'); o.rect(0, X1, Y0, OY0, Z0, OZ1, 1, IC, 'hl_end_frame', 'liner'); o.rect(0, X1, OY1, Y1, Z0, OZ1, 1, IC, 'hl_end_frame', 'liner')
        o.rect(0, X1, OY0, OY1, Z0, OZ0, 1, IC, 'hl_end_frame', 'liner')                      # floor sill edge
        o.rect(2, OZ1, X1 - TP, X1, OY0, OY1, -1, IC, 'hl_end_return', 'liner'); o.rect(1, OY0, X1 - TP, X1, OZ0, OZ1, 1, IC, 'hl_end_return', 'liner'); o.rect(1, OY1, X1 - TP, X1, OZ0, OZ1, -1, IC, 'hl_end_return', 'liner')
        o.rect(0, X1 - TP, CV[0][1], CV[1][1], OZ1, CV[1][2], -1, IC, 'hl_cavity', 'liner_tech'); o.rect(0, X1 - TP, CV[0][1], OY0, OZ0, OZ1, -1, IC, 'hl_cavity', 'liner_tech'); o.rect(0, X1 - TP, OY1, CV[1][1], OZ0, OZ1, -1, IC, 'hl_cavity', 'liner_tech')
        cavity(o, CV[0], (X1, CV[1][1], CV[1][2]), skip={(0, 1)})
        BP = 'SM_TL26_HelmToolBox'; MP = 'SM_TL26_HelmToolBoxRailMid'; EY0, EY1, EZ0, EZ1, ET = OY0 + G, OY1 - G, OZ0 + G, OZ1 - G, 2.0
        PY0, PY1, PZ0, PZ1, PD = -435.0, -423.0, 41.0, 45.0, 1.5
        o.ring(0, X1, (EY0, EY1, EZ0, EZ1), (PY0, PY1, PZ0, PZ1), 1, BP, 'hl_b_box_end', 'liner')
        o.pocket(0, X1, -1, PY0, PY1, PZ0, PZ1, PD, BP, 'hl_b_box_pull', 'graphite')
        o.rect(1, EY0, X1 - ET, X1, EZ0, EZ1, -1, BP, 'hl_b_box_end', 'liner'); o.rect(1, EY1, X1 - ET, X1, EZ0, EZ1, 1, BP, 'hl_b_box_end', 'liner')
        o.rect(2, EZ0, X1 - ET, X1, EY0, EY1, -1, BP, 'hl_b_box_end', 'liner'); o.rect(2, EZ1, X1 - ET, X1, EY0, EY1, 1, BP, 'hl_b_box_end', 'liner')
        o.rect(0, X1 - ET, EY0, EY1, EZ0, EZ1, -1, BP, 'hl_b_box_end_back', 'liner_tech')
        # open-top tray behind the end plate, two cross dividers, three tools
        TX0, TX1, TY0, TY1, TZ0, TZ1, ST = 996.0, X1 - ET + 0.1, -441.8, -416.2, 3.1, 36.0, 0.8; TT = TZ0 + ST
        o.box((TX0, TY0, TZ0), (TX1, TY1, TT), BP, 'hl_b_box_tray', 'liner_tech')
        o.box((TX0 + 0.1, TY0 + 0.1, TT - 0.1), (TX1 - 0.05, TY0 + ST + 0.1, TZ1), BP, 'hl_b_box_tray', 'liner_tech')
        o.box((TX0 + 0.1, TY1 - ST - 0.1, TT - 0.1), (TX1 - 0.05, TY1 - 0.1, TZ1), BP, 'hl_b_box_tray', 'liner_tech')
        o.box((TX0 + 0.15, TY0 + ST, TT - 0.05), (TX0 + ST + 0.15, TY1 - ST, TZ1 - 0.1), BP, 'hl_b_box_tray', 'liner_tech')
        for xd in (1018.0, 1038.0): o.box((xd, TY0 + ST, TT - 0.07), (xd + 0.6, TY1 - ST, 28.0), BP, 'hl_b_box_divider', 'liner_tech')
        o.box((999.0, -437.0, TT - 0.1), (1015.0, -421.0, 12.0), BP, 'hl_b_tool_case', 'graphite')
        o.box((1020.0, -432.0, TT - 0.1), (1036.0, -429.0, 6.0), BP, 'hl_b_tool_wrench', 'alloy'); o.box((1020.1, -433.5, 5.9), (1023.0, -427.5, 7.2), BP, 'hl_b_tool_wrench', 'alloy')
        o.cyl((-424.0, TT + 4.0 - 0.1), 0, 4.0, 1040.0, 1055.0, BP, 'hl_b_tool_cartridge_rnd', 'rail', 12)
        for cy in (-439.5, -419.6):
            for nm, w0, w1, zz0, zz1, a0, a1, prt in (('fixed', 0.0, 1.1, 1.1, 2.9, 993.0, 1057.5, IC), ('mid', 1.2, 2.1, 1.4, 2.8, 993.5, 1057.0, MP), ('inner', 2.2, 3.1, 1.6, 3.2, 994.0, 1056.5, BP)):
                o.box((a0, cy + w0, zz0), (a1, cy + w1, zz1), prt, 'hl_b_rail_%s' % nm, 'alloy')
        o.box((996.8, -428.0, 2.3), (997.8, -426.0, 3.4), BP, 'hl_b_box_stop_tab', 'graphite')
        o.box((1043.8, -429.0, 1.1), (1044.8, -425.0, 3.0), IC, 'hl_b_box_stop_block', 'graphite')
        o.box((CV[0][0] - 0.1, -430.0, 10.0), (995.9, -424.0, 14.0), IC, 'hl_b_box_bumper', 'gasket')
        info = {'opening': {'y': [OY0, OY1], 'z': [OZ0, OZ1], 'face': 'fore end x 1060'}, 'cavity': CV, 'end': {'y': [EY0, EY1], 'z': [EZ0, EZ1], 'panDepth': ET},
                'pull': {'y': [PY0, PY1], 'z': [PZ0, PZ1], 'depth': PD}, 'box': {'x': [TX0, X1], 'y': [TY0, TY1], 'z': [TZ0, EZ1]}, 'travelX': 46.0, 'midTravelX': 23.0,
                'mountClearCm': round(CV[0][0] - 979.0, 1)}
    fixings(o)
    return o, info
def rotz(V, ax, ay, deg):
    t = math.radians(deg); c, s = math.cos(t), math.sin(t); d = V[:, :2] - (ax, ay); R = V.copy(); R[:, 0] = ax + d[:, 0] * c - d[:, 1] * s; R[:, 1] = ay + d[:, 0] * s + d[:, 1] * c; return R
def pose(o, tag):
    """the _open tags: A door 95 deg open (rotation -95 about the hinge axis) + sled half out (12.5, rails mid 6.25); B box half out (23, mid 11.5)"""
    F = []
    for V, part, piece, zone in o.F:
        V = V.copy()
        if tag == 'A_open':
            if part == 'SM_TL26_HelmLockerDoor': V = rotz(V, 1055.85, -411.2, -95.0)
            if part == 'SM_TL26_HelmLockerSled': V[:, 1] += 12.5
            if part == 'SM_TL26_HelmLockerRailMid': V[:, 1] += 6.25
        if tag == 'B_open':
            if part == 'SM_TL26_HelmToolBox': V[:, 0] += 23.0
            if part == 'SM_TL26_HelmToolBoxRailMid': V[:, 0] += 11.5
        F.append((V, part, piece, zone))
    return F
def write(tag, F, drop):
    keep = np.ones(len(D0['n']), bool)
    if drop is not None: keep[drop] = False
    idx = np.flatnonzero(keep); oo = off0
    n = np.r_[D0['n'][idx], [len(V) for V, *_ in F]].astype(D0['n'].dtype)
    pts = np.concatenate([D0['pts'][oo[f]:oo[f + 1]] for f in idx] + [V for V, *_ in F]) if F else np.concatenate([D0['pts'][oo[f]:oo[f + 1]] for f in idx])
    out = {'n': n, 'pts': pts, 'part': np.r_[D0['part'].astype(str)[idx], [p for _, p, _, _ in F]], 'piece': np.r_[D0['piece'].astype(str)[idx], [p for _, _, p, _ in F]],
           'zone': np.r_[D0['zone'].astype(str)[idx], [z for _, _, _, z in F]], 'isNew': np.r_[np.zeros(len(idx), bool), np.ones(len(F), bool)]}
    os.makedirs(j(W, tag, 'data'), exist_ok=True); np.savez_compressed(j(W, tag, 'data', 'pieces.npz'), **out)
    return {'faces': int(len(F)), 'tris': int(sum(len(V) - 2 for V, *_ in F)), 'dropped': [] if drop is None else [int(drop)]}
LAY = {'locker': {'x': [X0, X1], 'y': [Y0, Y1], 'z': [Z0, Z1], 'panel': TP, 'gap': G, 'keptFaces': 'top, back, aft end (and the face without an opening)'},
       'jumpSeat': {'mountPlate': 'x 926..979, y -412.1..-409.4, z 20..118 (pressed 0.1 into the front)', 'hood': 'x 926..979, z 57.9..140 (rests on the top)'}, 'tags': {}}
LAY['tags']['now'] = write('now', [], None)
for tag in ('A', 'B'):
    o, info = build(tag); drop = F_FRONT if tag == 'A' else F_FORE
    LAY[tag] = info; LAY['tags'][tag] = write(tag, o.F, drop); LAY['tags'][tag + '_open'] = write(tag + '_open', pose(o, tag + '_open'), drop)
    pcs = {}
    for V, part, piece, zone in o.F: pcs.setdefault(part, {}).setdefault(piece, 0); pcs[part][piece] += 1
    LAY[tag]['pieces'] = pcs
json.dump(LAY, open(j(W, 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('HL_LAYOUT', json.dumps(LAY['tags']))
