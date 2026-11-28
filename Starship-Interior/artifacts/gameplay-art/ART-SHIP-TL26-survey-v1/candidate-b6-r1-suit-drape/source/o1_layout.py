# ART-SHIP-TL26 TL26-BATCH-05 (Claude): the two equipment stations of the entry vestibule, inside SM_TL26_Interior_Crew.
#   port:      suit locker (01 shell with mouth, lip and inner tub; 02 stowed survey helmet; 03 helmet cradle; 04 shoulder rest and strap; 05 dust tray, feet)
#   starboard: tool rack   (06 open folded frame; 07 rock hammer; 08 sampling scoop; 09 hammer fork and keeper; 10 scoop boot and keeper)
# Only the pieces suit_locker and tool_rack of the base part are replaced; everything stays inside their old boxes (= the collision boxes, which are kept).
# Variant A: the helmet niche is open to the room and to the door side. Variant B = A + a short brow under the header and a cheek plate on the door side.
# Usage: python g5_layout.py <base pieces.npz> <work dir> <A|B>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
from b2_shape import F, capfan, box, cyl, bolt, prism, frame4, ring, annulus, cone, X, Y, Z
BASE, WORK, VAR = sys.argv[1:4]; assert VAR in ('A', 'B'); OPT = set(sys.argv[4].split(',')) if len(sys.argv) > 4 else set()       # option study (previews only): r1A r1B r1C r2A r2B r2C l4A l4B l4C l6A l6B l6C
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); IC = 'SM_TL26_Interior_Crew'; DROP = ['suit_locker', 'tool_rack']; INFO = {}
Q = lambda piece, zone, pts, hint: F(IC, piece, zone, pts, hint)
B = lambda piece, zone, lo, hi, omit=(), zones=None: box(IC, piece, zone, lo, hi, omit, zones)
def grid(piece, zone, us, vs, holes, pt, hint):
    """flat face cut along every us / vs line; cells whose centre lies in a hole (u0, u1, v0, v1) are left out (no T-junction inside the face)"""
    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            cu, cv = (us[i] + us[i + 1]) / 2, (vs[j] + vs[j + 1]) / 2
            if any(h[0] < cu < h[1] and h[2] < cv < h[3] for h in holes): continue
            Q(piece, zone, [pt(us[i], vs[j]), pt(us[i + 1], vs[j]), pt(us[i + 1], vs[j + 1]), pt(us[i], vs[j + 1])], hint)
def inbox(piece, zone, lo, hi, omit=()):
    V = [np.array([x, y, z], float) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]; c = np.mean(V, 0)
    for k, f in G.BOXF.items():
        if k not in omit: G.face(IC, piece, zone, [V[i] for i in f], c, False)
def lathe(piece, zone, cx, cy, secs, seg=8, caps=(True, True)):
    """stack of elliptical rings [(z, rx, ry)] about a vertical axis"""
    R = [[np.array([cx + rx * math.cos(2 * math.pi * k / seg), cy + ry * math.sin(2 * math.pi * k / seg), z]) for k in range(seg)] for z, rx, ry in secs]
    for a, b in zip(R, R[1:]):
        for k in range(seg): m = (a[k] + a[(k + 1) % seg]) / 2; Q(piece, zone, [a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]], (m[0] - cx, m[1] - cy, 0.0))
    for on, r, sg in ((caps[0], R[0], -1.0), (caps[1], R[-1], 1.0)):
        if on:
            c = np.array([cx, cy, r[0][2]])
            for k in range(seg): Q(piece, zone, [c, r[k], r[(k + 1) % seg]], sg * Z)
def sheet_loft(piece, zone, C, secs, t, ox, oy):
    """thick sheet: centre line C [(p, q)] (p along +X, q along +Y) scaled per section [(z, sp, sq)], thickness t; both sides, both edges, both ends"""
    C = np.array(C, float); sg = C[1:] - C[:-1]; ns = np.c_[-sg[:, 1], sg[:, 0]]; ns /= np.linalg.norm(ns, axis=1)[:, None]; nv = np.vstack([ns[:1], ns[:-1] + ns[1:], ns[-1:]]); nv /= np.linalg.norm(nv, axis=1)[:, None]
    Pf, Pb = [], []
    for z, sp, sq in secs: c = C * [sp, sq]; Pf.append([np.array([ox + p[0], oy + p[1], z]) for p in c - nv * t / 2]); Pb.append([np.array([ox + p[0], oy + p[1], z]) for p in c + nv * t / 2])
    n = len(C)
    for k in range(len(secs) - 1):
        for i in range(n - 1):
            h = np.array([ns[i][0], ns[i][1], 0.0]); Q(piece, zone, [Pf[k][i], Pf[k][i + 1], Pf[k + 1][i + 1], Pf[k + 1][i]], -h); Q(piece, zone, [Pb[k][i], Pb[k][i + 1], Pb[k + 1][i + 1], Pb[k + 1][i]], h)
        Q(piece, zone, [Pf[k][0], Pb[k][0], Pb[k + 1][0], Pf[k + 1][0]], (-sg[0][0], -sg[0][1], 0.0)); Q(piece, zone, [Pf[k][-1], Pb[k][-1], Pb[k + 1][-1], Pf[k + 1][-1]], (sg[-1][0], sg[-1][1], 0.0))
    for k, s in ((0, -1.0), (len(secs) - 1, 1.0)):
        for i in range(n - 1): Q(piece, zone, [Pf[k][i], Pf[k][i + 1], Pb[k][i + 1], Pb[k][i]], s * Z)
def loft(piece, zone, secs, seg=12, caps=(True, True)):
    """stack of elliptical rings [(z, cx, cy, rx, ry)]: a soft body that can lean and sag"""
    R = [[np.array([cx + rx * math.cos(2 * math.pi * k / seg), cy + ry * math.sin(2 * math.pi * k / seg), z]) for k in range(seg)] for z, cx, cy, rx, ry in secs]; C = [np.array([s_[1], s_[2], s_[0]]) for s_ in secs]
    for a, b, ca, cb in zip(R, R[1:], C, C[1:]):
        for k in range(seg): m = (a[k] + a[(k + 1) % seg] + b[k] + b[(k + 1) % seg]) / 4 - (ca + cb) / 2; Q(piece, zone, [a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]], (m[0], m[1], 0.0))
    for on, r, c, sg in ((caps[0], R[0], C[0], -1.0), (caps[1], R[-1], C[-1], 1.0)):
        if on:
            for k in range(seg): Q(piece, zone, [c, r[k], r[(k + 1) % seg]], sg * Z)
def hose(piece, zone, pts, rad, seg=8, caps=(True, True)):
    """round tube along a polyline [(x, y, z)] with a radius per point (sleeves, cuffs, grooves)"""
    P = [np.array(p, float) for p in pts]; R = []
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); t /= np.linalg.norm(t); u = np.cross(t, [0.0, 1.0, 0.0]); u /= np.linalg.norm(u); v = np.cross(t, u); R.append([p + rad[i] * (math.cos(2 * math.pi * k / seg) * u + math.sin(2 * math.pi * k / seg) * v) for k in range(seg)])
    for a, b, pa, pb in zip(R, R[1:], P, P[1:]):
        for k in range(seg): m = (a[k] + a[(k + 1) % seg] + b[k] + b[(k + 1) % seg]) / 4 - (pa + pb) / 2; Q(piece, zone, [a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]], m)
    for on, r, p, o in ((caps[0], R[0], P[0], P[0] - P[1]), (caps[1], R[-1], P[-1], P[-1] - P[-2])):
        if on:
            for k in range(seg): Q(piece, zone, [p, r[k], r[(k + 1) % seg]], o)
# ====================================================================================================================== PORT: suit locker
LX0, LX1, LYB, LYF, LZT = 700.0, 736.0, -440.0, -386.0, 185.0                                    # the old box; the mouth faces +Y (the room), the door is on the +X side
J, ST = 3.5, 1.5; ZB, ZS, ZM0, ZM1, ZH = 6.0, 10.0, 124.0, 128.0, 166.0; NYB = -416.0              # lip depth, step to the tub; body bottom, sill, shelf, header; rear edge of the side opening of the niche
XJ0, XJ1, YJ = LX0 + J, LX1 - J, LYF - J; SK, JB, NI = 'suit_locker_skin', 'suit_locker_lip', 'suit_locker_niche'; VS = [ZB, ZS, ZM0, ZM1, ZH, LZT]
# ---- 01 outer skin with the two mouths (suit bay, helmet niche turning the door-side corner)
P8 = 'p8A' in OPT; PZ0, PZ1, PX0, PX1, PYB, BX, BY = 98.0, 122.0, 694.6, 701.4, -392.5, 697.3, -388.3; CZ0, CZ1 = 46.0, 120.0; JN = 'suit_junction'       # p8A (port side, version A): handhold pocket at the junction with the bulkhead; open door-side corner of the suit bay; hung suit
VF = sorted(set(VS) | ({PZ0, PZ1, CZ0, CZ1} if P8 else set()))
grid(SK, 'liner', [LX0] + ([PX1] if P8 else []) + [XJ0, XJ1, LX1], VF, [(XJ0, XJ1, ZS, ZM0), (XJ0, LX1, ZM1, ZH)] + ([(LX0, PX1, PZ0, PZ1), (XJ1, LX1, CZ0, CZ1)] if P8 else []), lambda u, v: (u, LYF, v), Y)
grid(SK, 'liner', [LYB, NYB, LYF], sorted(set(VS) | ({CZ0, CZ1} if P8 else set())), [(NYB, LYF, ZM1, ZH)] + ([(NYB, LYF, CZ0, CZ1)] if P8 else []), lambda u, v: (LX1, u, v), X)
grid(SK, 'liner', [LYB] + ([PYB] if P8 else []) + [LYF], sorted(set(VS) | ({PZ0, PZ1} if P8 else set())), [(PYB, LYF, PZ0, PZ1)] if P8 else [], lambda u, v: (LX0, u, v), -X); grid(SK, 'liner', [LX0, LX1], VS, [], lambda u, v: (u, LYB, v), -Y)
if P8:                                                                                            # the 6 cm gap between bulkhead_duty (X 694) and the locker closed by a post flush with the locker front (let 0.3 cm into the bulkhead and 0.6 into the deck), the handhold pocket cut through post and locker stile
    grid(JN + '_post', 'liner', [693.7, PX0, LX0], [-0.6] + VF, [(PX0, LX0, PZ0, PZ1)], lambda u, v: (u, LYF, v), Y)
    inbox(JN + '_pocket', 'console', (PX0, PYB, PZ0), (PX1, LYF, PZ1), omit=('+y',)); cyl(IC, JN + '_grab_rnd', 'rail', (BX, BY, PZ0 - 0.3), (BX, BY, PZ1 + 0.3), 1.0, 10, caps=(False, False))
grid(SK, 'liner', [LX0, XJ0, XJ1, LX1], [LYB, NYB, LYF], [], lambda u, v: (u, v, LZT), Z); grid(SK, 'gasket', [LX0, XJ0, XJ1, LX1], [LYB, NYB, LYF], [], lambda u, v: (u, v, ZB), -Z)
# ---- 01 suit bay: lip 3.5 cm deep all round, the tub starts 1.5 cm further out behind it
Q(JB, 'liner', [(XJ0, LYF, ZS), (XJ0, YJ, ZS), (XJ0, YJ, ZM0), (XJ0, LYF, ZM0)], X)
for z0_, z1_ in (((ZS, CZ0), (CZ1, ZM0)) if P8 else ((ZS, ZM0),)): Q(JB, 'liner', [(XJ1, LYF, z0_), (XJ1, YJ, z0_), (XJ1, YJ, z1_), (XJ1, LYF, z1_)], -X)
Q(JB, 'liner', [(XJ0, LYF, ZM0), (XJ1, LYF, ZM0), (XJ1, YJ, ZM0), (XJ0, YJ, ZM0)], -Z); Q(JB, 'liner', [(XJ0, LYF, ZS), (XJ1, LYF, ZS), (XJ1, YJ, ZS), (XJ0, YJ, ZS)], Z)
FO, FI = [(XJ0 - ST, ZS - ST), (XJ1 + ST, ZS - ST), (XJ1 + ST, ZM0 + ST), (XJ0 - ST, ZM0 + ST)], [(XJ0, ZS), (XJ1, ZS), (XJ1, ZM0), (XJ0, ZM0)]; fp = lambda x, z: (x, YJ, z)
if P8:                                                                                            # the step behind the lip, its door-side leg interrupted by the open corner
    for k_ in (0, 2, 3): Q(JB, 'liner', [fp(*FO[k_]), fp(*FO[(k_ + 1) % 4]), fp(*FI[(k_ + 1) % 4]), fp(*FI[k_])], -Y)
    Q(JB, 'liner', [fp(XJ1 + ST, ZS - ST), fp(XJ1 + ST, CZ0), fp(XJ1, CZ0), fp(XJ1, ZS)], -Y); Q(JB, 'liner', [fp(XJ1 + ST, CZ1), fp(XJ1 + ST, ZM0 + ST), fp(XJ1, ZM0), fp(XJ1, CZ1)], -Y)
else: frame4(IC, JB, 'liner', FO, FI, fp, -Y)
TYB = -436.0; TXL, TXR, TZF = XJ0 - ST, XJ1 + ST, ZS - ST; TUBZ = 'liner_lab' if 'l4C' in OPT else 'liner_tech'; inbox('suit_locker_tub', TUBZ, (TXL, TYB, TZF), (TXR, YJ, ZM0 + ST), omit=('+y', '+x') if P8 else ('+y',))
if P8:                                                                                            # open door-side corner of the suit bay (Z 46..120, from the mouth back to the rear edge of the niche opening), like the corner of the helmet niche above it
    CN = 'suit_locker_corner'; grid('suit_locker_tub', TUBZ, [TYB, NYB, YJ], [TZF, CZ0, CZ1, ZM0 + ST], [(NYB, YJ, CZ0, CZ1)], lambda u, v: (TXR, u, v), -X)
    for z_, hn_ in ((CZ0, Z), (CZ1, -Z)): Q(CN, 'liner', [(TXR, NYB, z_), (LX1, NYB, z_), (LX1, YJ, z_), (TXR, YJ, z_)], hn_); Q(CN, 'liner', [(XJ1, YJ, z_), (LX1, YJ, z_), (LX1, LYF, z_), (XJ1, LYF, z_)], hn_)
    Q(CN, 'liner', [(TXR, NYB, CZ0), (LX1, NYB, CZ0), (LX1, NYB, CZ1), (TXR, NYB, CZ1)], Y); B(CN + '_post', 'liner', (733.0, -395.5, CZ0 - 0.3), (735.6, -392.5, CZ1 + 0.3), omit=('-z', '+z'))      # slim post that keeps the door-side staple of the strap
# ---- 01 helmet niche: floor = shelf top, lip under the header round the corner, stepped walls
NYL = NYB - ST
grid(NI, 'liner_tech', [TXL, XJ0, XJ1, LX1], [NYL, NYB, YJ, LYF], [(TXL, XJ0, YJ, LYF), (XJ1, LX1, NYL, NYB)], lambda u, v: (u, v, ZM1), Z)
grid(JB, 'liner', [XJ0, XJ1, LX1], [NYB, YJ, LYF], [(XJ0, XJ1, NYB, YJ)], lambda u, v: (u, v, ZH), -Z)
Q(NI, 'liner_tech', [(TXL, NYL, ZH + ST), (XJ1, NYL, ZH + ST), (XJ1, YJ, ZH + ST), (TXL, YJ, ZH + ST)], -Z)
Q(JB, 'liner', [(XJ0, YJ, ZH), (XJ1, YJ, ZH), (XJ1, YJ, ZH + ST), (XJ0, YJ, ZH + ST)], -Y); Q(JB, 'liner', [(XJ1, NYB, ZH), (XJ1, YJ, ZH), (XJ1, YJ, ZH + ST), (XJ1, NYB, ZH + ST)], -X)
Q(JB, 'liner', [(XJ0, LYF, ZM1), (XJ0, YJ, ZM1), (XJ0, YJ, ZH), (XJ0, LYF, ZH)], X); Q(JB, 'liner', [(TXL, YJ, ZM1), (XJ0, YJ, ZM1), (XJ0, YJ, ZH + ST), (TXL, YJ, ZH + ST)], -Y)
Q(NI, 'liner_tech', [(TXL, NYL, ZM1), (TXL, YJ, ZM1), (TXL, YJ, ZH + ST), (TXL, NYL, ZH + ST)], X); Q(NI, 'liner_tech', [(TXL, NYL, ZM1), (XJ1, NYL, ZM1), (XJ1, NYL, ZH + ST), (TXL, NYL, ZH + ST)], Y)
Q(JB, 'liner', [(XJ1, NYB, ZM1), (LX1, NYB, ZM1), (LX1, NYB, ZH), (XJ1, NYB, ZH)], Y); Q(JB, 'liner', [(XJ1, NYL, ZM1), (XJ1, NYB, ZM1), (XJ1, NYB, ZH + ST), (XJ1, NYL, ZH + ST)], -X)
# ---- 05 feet on the deck (pad let 0.6 cm into the deck like the old box) and the dust tray set back in the bay
for fx in (LX0 + 0.3, LX1 - 7.3):
    for fy in (LYB + 0.3, LYF - 7.3): B('suit_locker_foot', 'alloy', (fx, fy, -0.6), (fx + 7, fy + 7, 0.8), omit=('-z',)); B('suit_locker_foot', 'alloy', (fx + 1, fy + 1, 0.8), (fx + 6, fy + 6, ZB), omit=('-z', '+z'))
TR = 'suit_locker_tray'; TX0, TX1, TY0, TY1, TZP, TZ1, TW = XJ0 + 0.7, XJ1 - 0.7, -434.0, YJ - 2.0, TZF + 0.6, 12.5, 0.5; NX0, NX1, NZ = 713.5, 722.5, 10.3; TYI = TY1 - TW
capfan(IC, TR, 'alloy', [(TX0, TY1, TZF), (NX0, TY1, TZF), (NX0, TY1, NZ), (NX0, TY1, TZ1), (TX0, TY1, TZ1)], 0, Y); Q(TR + '_notch', 'rail', [(NX0, TY1, TZF), (NX1, TY1, TZF), (NX1, TY1, NZ), (NX0, TY1, NZ)], Y)
capfan(IC, TR, 'alloy', [(NX1, TY1, TZF), (TX1, TY1, TZF), (TX1, TY1, TZ1), (NX1, TY1, TZ1), (NX1, TY1, NZ)], 1, Y)
capfan(IC, TR, 'alloy', [(TX0 + TW, TYI, TZP), (NX0, TYI, TZP), (NX0, TYI, NZ), (NX0, TYI, TZ1), (TX0 + TW, TYI, TZ1)], 0, -Y); Q(TR + '_notch', 'rail', [(NX0, TYI, TZP), (NX1, TYI, TZP), (NX1, TYI, NZ), (NX0, TYI, NZ)], -Y)
capfan(IC, TR, 'alloy', [(NX1, TYI, TZP), (TX1 - TW, TYI, TZP), (TX1 - TW, TYI, TZ1), (NX1, TYI, TZ1), (NX1, TYI, NZ)], 1, -Y)
Q(TR, 'alloy', [(TX0, TYI, TZ1), (NX0, TYI, TZ1), (NX0, TY1, TZ1), (TX0, TY1, TZ1)], Z); Q(TR, 'alloy', [(NX1, TYI, TZ1), (TX1, TYI, TZ1), (TX1, TY1, TZ1), (NX1, TY1, TZ1)], Z); Q(TR + '_notch', 'rail', [(NX0, TYI, NZ), (NX1, TYI, NZ), (NX1, TY1, NZ), (NX0, TY1, NZ)], Z)
Q(TR + '_notch', 'rail', [(NX0, TYI, NZ), (NX0, TY1, NZ), (NX0, TY1, TZ1), (NX0, TYI, TZ1)], X); Q(TR + '_notch', 'rail', [(NX1, TYI, NZ), (NX1, TY1, NZ), (NX1, TY1, TZ1), (NX1, TYI, TZ1)], -X)
Q(TR, 'alloy', [(TX0, TYI, TZF), (TX0, TY1, TZF), (TX0, TY1, TZ1), (TX0, TYI, TZ1)], -X); Q(TR, 'alloy', [(TX1, TYI, TZF), (TX1, TY1, TZF), (TX1, TY1, TZ1), (TX1, TYI, TZ1)], X)
B(TR, 'alloy', (TX0, TY0, TZF), (TX0 + TW, TYI, TZ1), omit=('-z', '+y')); B(TR, 'alloy', (TX1 - TW, TY0, TZF), (TX1, TYI, TZ1), omit=('-z', '+y')); B(TR, 'alloy', (TX0 + TW, TY0, TZF), (TX1 - TW, TY0 + TW, TZ1), omit=('-z', '-x', '+x'))
Q(TR, 'alloy', [(TX0 + TW, TY0 + TW, TZP), (TX1 - TW, TY0 + TW, TZP), (TX1 - TW, TYI, TZP), (TX0 + TW, TYI, TZP)], Z)
# ---- 04 shoulder rest carried by two gussets from the back of the tub; wide strap round two fixed staples, the tail buckled back on the left
YK = 'suit_locker_yoke'; TOPL = [(706.5, 105.5), (711.0, 109.5), (718.0, 112.0), (725.0, 109.5), (729.5, 105.5)]; CC = [[0, 1, 8, 9], [1, 2, 7, 8], [2, 3, 6, 7], [3, 4, 5, 6]]; YKY = (-402.0, -397.0)
prism(IC, YK, 'alloy', TOPL + [(x, z - 2.2) for x, z in TOPL[::-1]], (0, 0, 0), X, Z, Y, YKY[0], YKY[1], concave_caps=CC)
TOPP = [(705.3, 104.4)] + TOPL[1:4] + [(730.7, 104.4)]; prism(IC, YK + '_rest', 'bunk', [(x, z + 1.6) for x, z in TOPP] + [(x, z - 0.15) for x, z in TOPP[::-1]], (0, 0, 0), X, Z, Y, YKY[0] - 2.0, YKY[1] + 2.0, concave_caps=CC)
HSX, HSY, HSR, HZL = 718.0, -399.5, 0.9, 119.0                                                      # p8A: the rest is a hanger: its stem goes up through the neck of the suit and its head sits on the lips of a channel under the tub ceiling, open to the room
if P8:
    cyl(IC, YK + '_stem_rnd', 'alloy', (HSX, HSY, 111.6), (HSX, HSY, HZL + 0.5), HSR, 10, caps=(False, False)); cyl(IC, YK + '_stem_head_rnd', 'alloy', (HSX, HSY, HZL - 0.05), (HSX, HSY, HZL + 0.95), 1.8, 10)
    HG = 'suit_locker_hanger'; HY0, HY1, HZT = -403.0, -396.0, ZM0 + ST + 0.3
    for sx_ in (-1.0, 1.0):
        xa_, xb_, xd_ = sorted((HSX + sx_ * 2.0, HSX + sx_ * 2.4)), sorted((HSX + sx_ * 1.0, HSX + sx_ * 2.0)), sorted((HSX + sx_ * 1.0, HSX + sx_ * 1.85))
        B(HG + '_cheek', 'console', (xa_[0], HY0, HZL - 0.8), (xa_[1], HY1, HZT), omit=('+z',)); B(HG + '_lip', 'console', (xb_[0], HY0, HZL - 0.8), (xb_[1], HY1, HZL), omit=('-x' if sx_ < 0 else '+x', '-y'))
        B(HG + '_detent', 'alloy', (xd_[0], HY1 - 0.6, HZL), (xd_[1], HY1, HZL + 0.6), omit=('-z',))                   # low bump at the open end: the head has to be lifted over it
    B(HG + '_stop', 'console', (HSX - 2.0, HY0 - 0.4, HZL - 0.8), (HSX + 2.0, HY0, HZT), omit=('+z',))
else:
    for xc in (711.0, 725.0):
        prism(IC, YK + '_arm', 'alloy', [(TYB - 0.3, 88.0), (TYB - 0.3, 107.6), (YKY[1] - 0.3, 107.6), (YKY[1] - 0.3, 105.6), (TYB + 4.0, 88.0)], (0, 0, 0), Y, Z, X, xc - 0.4, xc + 0.4)
        B(YK + '_base', 'alloy', (xc - 3.0, TYB, 85.0), (xc + 3.0, TYB + 0.4, 110.5), omit=('-y',))
        for bx_, bz_ in ((xc - 1.9, 88.0), (xc + 1.9, 88.0), (xc - 1.9, 107.5), (xc + 1.9, 107.5)): bolt(IC, YK + '_bolt', (bx_, TYB + 0.4, bz_), Y, 0.6, 0.35)
SY, SZ0, SZ1 = -394.0, 84.0, 89.0; LB = {}
for xw, sg in ((TXL, 1.0), (733.0 if P8 else TXR, -1.0)):                                           # p8A: the door-side staple sits on the corner post
    xa, xb = xw + 0.4 * sg, xw + 2.8 * sg; LB[sg] = xb; hw_ = 1.5 if (P8 and sg < 0) else 3.0
    B('suit_locker_staple', 'alloy', (min(xw, xa), SY - hw_, SZ0 - 3.0), (max(xw, xa), SY + hw_, SZ1 + 3.0), omit=('-x' if sg > 0 else '+x',))
    for zz in (SZ0 - 2.0, SZ1 + 1.0): B('suit_locker_staple', 'alloy', (min(xa, xb), SY - 0.5, zz), (max(xa, xb), SY + 0.5, zz + 1.0), omit=('-x', '+x'))
    cyl(IC, 'suit_locker_staple_rnd', 'alloy', (xb, SY, SZ0 - 2.3), (xb, SY, SZ1 + 2.3), 0.5, 8)
    for yy in (SY - hw_ * 2 / 3, SY + hw_ * 2 / 3): bolt(IC, 'suit_locker_staple_bolt', (xa, yy, (SZ0 + SZ1) / 2), sg * X, 0.5, 0.3)
xl, xr = LB[1.0], LB[-1.0]; so, si, tk = 1.2, 0.8, 0.4                                            # the strap passes 0.3 cm clear of each bar; outer half width of the loop, inner, thickness
SPF = [(716.0, SY + so), (xl - so, SY + so), (xl - so, SY - so), (xr + so, SY - so), (xr + so, SY + so), (xr - 4.2, SY + so), (xr - 4.2, SY + si), (xr + si, SY + si), (xr + si, SY - si), (xl - si, SY - si), (xl - si, SY + si), (716.0, SY + si)]
prism(IC, 'suit_locker_strap', 'seat', SPF, (0, 0, 0), X, Y, Z, SZ0, SZ1, concave_caps=[[0, 1, 10, 11], [1, 2, 9, 10], [2, 3, 8, 9], [3, 4, 7, 8], [4, 5, 6, 7]])
B('suit_locker_buckle', 'alloy', (711.5, SY - so - 0.4, SZ0 - 0.6), (715.5, SY + so + 0.4, SZ1 + 0.6)); B('suit_locker_buckle_tab', 'rail', (712.3, SY + so + 0.4, SZ0 + 1.0), (714.7, SY + so + 1.0, SZ1 - 1.0), omit=('-y',))
# ---- p8A: gathered survey suit on the shoulder rest, under the strap; legs slumped on the dust tray; left wrist connector towards the mouth
P9 = 'p9A' in OPT; assert P8 or not P9                                                             # p9A: the same suit as draped cloth (wide shoulders over the rest, cinched by the strap, folds, two trouser strands)
if P8 and not P9:
    SU = 'suit_soft'; SUX, NKZ = 718.0, 114.6
    TSEC = [(9.0, SUX, -408.0, 11.0, 11.0), (14.0, SUX, -408.0, 12.2, 12.4), (26.0, SUX + 0.2, -406.0, 12.0, 11.6), (38.0, SUX, -403.5, 10.6, 9.6), (52.0, SUX, -402.0, 9.8, 8.6), (70.0, SUX, -401.8, 10.0, 8.6), (80.0, SUX, -402.2, 9.9, 7.6),
            (83.0, SUX, -402.5, 9.7, 7.6), (90.0, SUX, -402.5, 9.8, 7.6), (95.0, SUX, -402.0, 10.2, 8.2), (100.0, SUX, -401.2, 11.6, 8.4), (104.0, SUX, -400.6, 13.0, 8.0), (108.5, SUX, -400.2, 13.0, 7.2), (112.6, SUX, -400.0, 10.0, 5.8), (NKZ, SUX, -400.0, 6.6, 5.0)]
    loft(SU + '_torso_rnd', 'probe', TSEC, seg=14, caps=(True, False)); loft(SU + '_neck_rnd', 'ring', [(NKZ, SUX, -400.0, 6.9, 5.3), (NKZ + 2.0, SUX, -400.0, 6.9, 5.3)], seg=14, caps=(False, False))
    NO = [np.array([SUX + 6.9 * math.cos(2 * math.pi * k / 14), -400.0 + 5.3 * math.sin(2 * math.pi * k / 14), NKZ + 2.0]) for k in range(14)]; NI_ = [np.array([HSX + (HSR + 0.5) * math.cos(2 * math.pi * k / 14), HSY + (HSR + 0.5) * math.sin(2 * math.pi * k / 14), NKZ + 2.0]) for k in range(14)]
    for k in range(14): Q(SU + '_neck_dam', 'gasket', [NI_[k], NI_[(k + 1) % 14], NO[(k + 1) % 14], NO[k]], Z)                # neck dam round the stem (0.5 cm clear of it)
    # sleeves: out at the shoulder, drawn in to the body where the strap passes (so that they clear the staple bars when the suit is drawn out), out again below; the left wrist comes forward towards the mouth
    LS = [(707.4, -400.4, 108.5), (707.2, -399.6, 98.0), (709.0, -398.8, 91.0), (709.0, -398.4, 80.0), (707.8, -396.6, 72.0), (707.6, -394.4, 66.5)]; RS = [(728.6, -400.4, 108.5), (728.8, -399.9, 98.0), (726.0, -399.4, 91.0), (726.0, -399.2, 80.0), (728.2, -399.0, 72.0), (729.0, -398.7, 62.0)]; SRAD = [3.3, 3.2, 3.0, 3.0, 2.9, 2.8]
    hose(SU + '_sleeve_rnd', 'probe', LS, SRAD, caps=(True, False)); hose(SU + '_sleeve_rnd', 'probe', RS, SRAD, caps=(True, False))
    hose(SU + '_cuff_rnd', 'ring', [LS[-1], (707.9, -393.7, 63.2)], [3.3, 3.3]); hose(SU + '_cuff_rnd', 'ring', [RS[-1], (729.0, -398.6, 58.6)], [3.3, 3.3]); B(SU + '_cuff_tab', 'rail', (705.1, -392.6, 64.0), (706.5, -391.2, 66.4))
    def along(P_, z_):
        for a_, b_ in zip(P_, P_[1:]):
            if b_[2] <= z_ <= a_[2]: t_ = (a_[2] - z_) / (a_[2] - b_[2]); return tuple(a_[i] + (b_[i] - a_[i]) * t_ for i in range(3))
    for P_ in (LS, RS):
        for z_ in (78.0, 75.6, 73.2): hose(SU + '_bellows_rnd', 'gasket', [along(P_, z_), along(P_, z_ - 1.3)], [3.25, 3.25], caps=(False, False))      # three dark grooves at each elbow, below the strap
    cyl(IC, SU + '_port_rnd', 'ring', (712.4, -394.9, 98.2), (712.4, -393.2, 98.2), 1.9, 10, caps=(False, True))
if P9:
    SU = 'suit_soft'; SUX, NKZ, NS = 718.0, 114.6, 28; sstep = lambda a_, b_, v_: 0.0 if v_ <= a_ else (1.0 if v_ >= b_ else (lambda t_: t_ * t_ * (3 - 2 * t_))((v_ - a_) / (b_ - a_)))
    # torso sections (z, centre y, half width, front depth, back depth, superellipse exponent): boxy where the strap presses and where the cloth lies over the rest pad, round elsewhere
    TS9 = [(58.0, -401.5, 8.0, 3.6, 4.4, 2.2), (61.0, -401.5, 9.2, 5.0, 5.8, 2.2), (64.0, -401.5, 10.0, 6.2, 7.0, 2.2), (70.0, -401.3, 10.6, 7.6, 7.8, 2.2), (76.0, -401.2, 10.5, 8.4, 7.9, 2.2), (80.0, -401.6, 10.2, 7.6, 7.8, 2.4), (82.6, -402.2, 9.9, 7.0, 7.6, 3.0),
           (84.0, -402.4, 9.7, 7.3, 7.5, 3.6), (89.0, -402.4, 9.7, 7.3, 7.5, 3.6), (90.4, -402.3, 9.9, 7.1, 7.5, 3.0), (92.0, -401.9, 10.2, 8.2, 7.7, 2.4), (93.5, -401.6, 10.4, 8.8, 7.9, 2.2), (96.5, -401.2, 10.9, 9.0, 8.1, 2.2),
           (100.0, -400.8, 11.8, 8.6, 8.2, 2.4), (102.6, -400.2, 13.4, 6.9, 6.0, 3.4), (103.9, -399.7, 13.9, 6.7, 6.2, 4.5), (106.4, -399.7, 13.9, 6.7, 6.2, 4.5), (106.9, -399.7, 13.72, 6.7, 6.2, 4.5), (107.6, -399.7, 13.2, 6.7, 6.2, 4.5), (108.0, -399.7, 12.7, 6.6, 6.1, 4.5),
           (108.5, -399.7, 11.6, 6.6, 6.1, 4.5), (110.3, -399.7, 9.4, 6.5, 6.0, 4.5), (111.6, -399.8, 7.9, 6.0, 5.7, 4.2), (113.2, -399.9, 7.1, 5.4, 5.3, 3.2), (NKZ, -400.0, 6.6, 5.0, 5.0, 2.2)]
    ZL9 = [58.0, 61.0, 64.0, 68.0, 72.0, 76.0, 79.0, 81.4, 82.6, 84.0, 89.0, 90.4, 92.0, 93.5, 95.0, 96.5, 98.0, 99.5, 101.0, 102.6, 103.9, 106.4, 106.9, 107.6, 108.0, 108.5, 110.3, 111.6, 113.2, NKZ]      # the torso runs down into the two trouser strands and ends inside them: no hem
    def tsec(z_):
        for a_, b_ in zip(TS9, TS9[1:]):
            if a_[0] <= z_ <= b_[0]: t_ = (z_ - a_[0]) / (b_[0] - a_[0]); return [a_[i] + (b_[i] - a_[i]) * t_ for i in range(1, 6)]
    def ridge(x_, z_, x1, z1, x2, z2, A_, w_):
        dx_, dz_ = x2 - x1, z2 - z1; t_ = ((x_ - x1) * dx_ + (z_ - z1) * dz_) / (dx_ * dx_ + dz_ * dz_); tt = min(max(t_, 0.0), 1.0); d_ = math.hypot(x_ - (x1 + tt * dx_), z_ - (z1 + tt * dz_))
        return 0.0 if (t_ < -0.2 or t_ > 1.2) else A_ * math.exp(-(d_ / w_) ** 2) * math.sin(math.pi * (0.08 + 0.84 * tt)) ** 0.5
    FOLDS = [(-5.5, 91.2, 9.4, 103.2, 2.2, 3.1), (3.4, 90.6, 11.0, 97.6, 1.6, 2.4), (-10.4, 101.0, -3.4, 91.4, 1.5, 2.9), (1.2, 93.4, 8.4, 101.8, -1.15, 2.2)]      # three slanted folds above the strap, uneven in width and slope, and the hollow between two of them: (x1, z1, x2, z2, height, half width), x from the centre line
    def fold(x_, z_):
        d_ = sstep(89.9, 92.2, z_) * (1.0 - sstep(101.6, 104.0, z_)) * sum(ridge(x_, z_, *f_) for f_ in FOLDS)
        e_ = (1.0 - sstep(79.5, 83.0, z_)) * sstep(62.0, 69.0, z_)                                 # below the strap the cloth opens again into hanging pleats
        return d_ + e_ * (1.25 * math.exp(-((x_ + 4.2) / 2.3) ** 2) + 1.0 * math.exp(-((x_ - 5.4) / 2.7) ** 2) - 0.7 * math.exp(-((x_ - 0.5) / 2.4) ** 2) - 0.4 * math.exp(-((x_ + 8.6) / 2.0) ** 2))
    def tpoint(th_, z_):
        cy_, a_, bf_, bb_, n_ = tsec(z_); c_, s_ = math.cos(th_), math.sin(th_); x_ = a_ * math.copysign(abs(c_) ** (2.0 / n_), c_); y_ = (bf_ if s_ >= 0 else bb_) * math.copysign(abs(s_) ** (2.0 / n_), s_)
        return np.array([SUX + x_, cy_ + y_ + (fold(x_, z_) * max(0.0, s_) ** 0.6 if s_ > 0 else 0.0), z_])
    def front_y(xr_, z_):
        cy_, a_, bf_, bb_, n_ = tsec(z_); c_ = math.copysign((abs(xr_) / a_) ** (n_ / 2.0), xr_); s_ = math.sqrt(max(0.0, 1.0 - c_ * c_)); return cy_ + bf_ * s_ ** (2.0 / n_) + fold(xr_, z_) * s_ ** 0.6
    TR9 = [[tpoint(2 * math.pi * (k + 0.5) / NS, z_) for k in range(NS)] for z_ in ZL9]
    for ra_, rb_, za_, zb_ in zip(TR9, TR9[1:], ZL9, ZL9[1:]):
        ca_ = np.array([SUX, tsec(za_)[0], za_]); cb_ = np.array([SUX, tsec(zb_)[0], zb_])
        for k in range(NS): q_ = [ra_[k], ra_[(k + 1) % NS], rb_[(k + 1) % NS], rb_[k]]; m_ = np.mean(q_, 0) - (ca_ + cb_) / 2; Q(SU + '_torso_cloth_rnd', 'probe', q_, (m_[0], m_[1], 0.0))
    cb9 = np.array([SUX, tsec(ZL9[0])[0], ZL9[0]])
    for k in range(NS): Q(SU + '_torso_cloth_rnd', 'probe', [cb9, TR9[0][k], TR9[0][(k + 1) % NS]], -Z)       # pieces named *_cloth* are shaded smooth across every edge (b5_build_bl.py): cloth has no hard creases
    loft(SU + '_neck_rnd', 'ring', [(NKZ, SUX, -400.0, 6.9, 5.3), (NKZ + 2.0, SUX, -400.0, 6.9, 5.3)], seg=14, caps=(False, False))
    NO = [np.array([SUX + 6.9 * math.cos(2 * math.pi * k / 14), -400.0 + 5.3 * math.sin(2 * math.pi * k / 14), NKZ + 2.0]) for k in range(14)]; NI_ = [np.array([HSX + (HSR + 0.5) * math.cos(2 * math.pi * k / 14), HSY + (HSR + 0.5) * math.sin(2 * math.pi * k / 14), NKZ + 2.0]) for k in range(14)]
    for k in range(14): Q(SU + '_neck_dam', 'gasket', [NI_[k], NI_[(k + 1) % 14], NO[(k + 1) % 14], NO[k]], Z)
    # sleeves: both hang down; pinned to the body where the strap passes; the bulkhead-side one bends a little at the elbow and brings its wrist ring forward to the mouth, the door-side one hangs straighter
    LS = [(707.5, -400.2, 106.0), (707.1, -399.6, 99.0), (708.8, -399.0, 93.0), (709.0, -398.8, 90.0), (709.0, -398.5, 84.0), (708.6, -398.0, 79.0), (707.9, -396.8, 74.5), (707.6, -395.4, 70.0), (707.6, -394.4, 66.5)]; LR = [3.3, 3.3, 3.1, 3.0, 2.9, 3.25, 2.85, 3.05, 2.8]
    RS = [(728.6, -400.2, 106.0), (728.9, -399.8, 99.0), (726.2, -399.5, 93.0), (726.0, -399.4, 90.0), (726.0, -399.3, 84.0), (726.8, -399.2, 78.0), (728.0, -399.1, 71.0), (728.8, -398.9, 65.0), (729.0, -398.8, 60.5)]; RR = [3.3, 3.3, 3.1, 3.0, 2.9, 3.15, 2.9, 3.0, 2.8]
    hose(SU + '_sleeve_cloth_rnd', 'probe', LS, LR, caps=(True, False)); hose(SU + '_sleeve_cloth_rnd', 'probe', RS, RR, caps=(True, False))
    hose(SU + '_cuff_rnd', 'ring', [LS[-1], (707.9, -393.7, 63.2)], [3.3, 3.3]); hose(SU + '_cuff_rnd', 'ring', [RS[-1], (729.0, -398.7, 57.1)], [3.3, 3.3]); B(SU + '_cuff_tab', 'rail', (705.1, -392.6, 64.0), (706.5, -391.2, 66.4))
    # two strands of trouser cloth, gathered on the floor of the dust tray
    LL = [(712.6, -401.0, 68.0), (712.2, -400.4, 56.0), (712.0, -399.6, 47.0), (712.4, -399.2, 40.0), (713.0, -400.8, 31.0), (713.2, -403.0, 22.0), (712.8, -404.6, 15.5), (712.6, -404.8, 11.5), (712.6, -404.8, 9.0)]; LLR = [5.0, 4.8, 4.5, 4.75, 4.35, 4.9, 5.8, 6.3, 5.6]
    RL = [(723.4, -401.8, 68.0), (723.9, -402.2, 56.0), (724.1, -402.6, 47.0), (723.8, -403.4, 38.0), (723.2, -405.4, 29.0), (722.8, -407.6, 21.0), (723.0, -408.6, 15.0), (723.2, -408.8, 11.5), (723.2, -408.8, 9.0)]; RLR = [5.0, 4.8, 4.6, 4.35, 4.75, 5.0, 5.9, 6.2, 5.5]
    hose(SU + '_leg_cloth_rnd', 'probe', LL, LLR, seg=10); hose(SU + '_leg_cloth_rnd', 'probe', RL, RLR, seg=10)
    PYF = front_y(-5.6, 98.2); cyl(IC, SU + '_port_rnd', 'ring', (712.4, PYF - 0.7, 98.2), (712.4, PYF + 1.0, 98.2), 1.9, 10, caps=(False, True))
# ---- 03 helmet cradle on the shelf: seat ring with a soft seat, rear stop, front keeper with a paddle
HC = np.array([719.5, -400.0, 0.0]); SEG = 24; ZSEAT = ZM1 + 5.0; up = lambda z: HC + [0.0, 0.0, z]; CR = 'suit_locker_cradle'
cone(IC, CR + '_rnd', 'console', up(ZM1), 11.9, up(ZSEAT), 11.9, SEG); cone(IC, CR + '_rnd', 'console', up(ZM1), 9.0, up(ZSEAT), 9.0, SEG, inward=True); annulus(IC, CR + '_rnd', 'console', up(ZSEAT), Z, 9.0, 11.9, SEG, Z)
cone(IC, CR + '_seat_rnd', 'gasket', up(ZSEAT), 11.5, up(ZSEAT + 0.25), 11.5, SEG); cone(IC, CR + '_seat_rnd', 'gasket', up(ZSEAT), 9.4, up(ZSEAT + 0.25), 9.4, SEG, inward=True); annulus(IC, CR + '_seat_rnd', 'gasket', up(ZSEAT + 0.25), Z, 9.4, 11.5, SEG, Z)
arc = lambda r, z, k: HC + [r * math.cos(math.radians(15 * k)), r * math.sin(math.radians(15 * k)), z]; rad = lambda k: np.array([math.cos(math.radians(15 * k)), math.sin(math.radians(15 * k)), 0.0]); SR0, SR1, SZT = 11.7, 13.2, 137.5
for k in range(14, 22):                                                                           # 210..330 degrees = the side away from the mouth
    m = rad(k + 0.5); Q(CR + '_stop_rnd', 'console', [arc(SR1, ZM1, k), arc(SR1, ZM1, k + 1), arc(SR1, SZT, k + 1), arc(SR1, SZT, k)], m); Q(CR + '_stop_rnd', 'console', [arc(SR0, ZSEAT, k), arc(SR0, ZSEAT, k + 1), arc(SR0, SZT, k + 1), arc(SR0, SZT, k)], -m)
    Q(CR + '_stop_rnd', 'console', [arc(SR0, SZT, k), arc(SR0, SZT, k + 1), arc(SR1, SZT, k + 1), arc(SR1, SZT, k)], Z)
for k, s in ((14, 1.0), (22, -1.0)): t_ = rad(k); Q(CR + '_stop', 'console', [arc(SR0, ZM1, k), arc(SR1, ZM1, k), arc(SR1, SZT, k), arc(SR0, SZT, k)], (s * t_[1], -s * t_[0], 0.0))
LZ = 'ring' if 'l6A' in OPT else 'rail'; LW = 1.2 if 'l6B' in OPT else (1.5 if 'l6C' in OPT else 2.5); LC = 719.5
B(CR + '_latch_base', 'console', (LC - LW - 0.8, -388.6, ZM1), (LC + LW + 0.8, -386.4, 131.0), omit=('-z',)); B(CR + '_latch', LZ, (LC - LW, -388.5, 131.0), (LC + LW, -386.6, 136.9), omit=('-z',))
B(CR + '_latch', LZ, (LC - LW + 0.5, -389.3, 135.9), (LC + LW - 0.5, -388.5, 136.9), omit=('+y',)); B(CR + '_latch_paddle', 'rail', (LC - LW - 0.5, -387.6, 136.9), (LC + LW + 0.5, -386.2, 138.4), omit=('-z',))
if 'l6C' in OPT:                                                                                  # two side keepers instead of the one in front: the front of the ring stays clear
    L6 = [f_ for f_ in G.FACES if f_['piece'].startswith(CR + '_latch')]; G.FACES[:] = [f_ for f_ in G.FACES if not f_['piece'].startswith(CR + '_latch')]
    for a_ in (-62.0, 62.0):
        M_ = G.rot_about(HC + [0.0, 0.0, 130.0], Z, a_)
        for f_ in L6: G.FACES.append({**f_, 'pts': G.apply(M_, f_['pts'])})
LAZ = 40.0                                                                                        # revision 2 (l7A): the keeper stands 40 degrees from the front (+Y) towards the bulkhead side (-X) and follows the ring as an arc
def sector(piece, zone, r0, r1, z0, z1, a0, a1, ns, omit=()):
    """solid ring sector about the helmet axis: radii r0 < r1, heights z0 < z1, angles a0 < a1 in degrees from +X; faces 'in', 'out', 'top', 'bottom', 'a0', 'a1' can be left out"""
    A_ = [a0 + (a1 - a0) * k / ns for k in range(ns + 1)]; pt = lambda r, a, z: HC + [r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z]
    for k in range(ns):
        a, b = A_[k], A_[k + 1]; m = math.radians((a + b) / 2); rd = np.array([math.cos(m), math.sin(m), 0.0])
        if 'out' not in omit: Q(piece, zone, [pt(r1, a, z0), pt(r1, b, z0), pt(r1, b, z1), pt(r1, a, z1)], rd)
        if 'in' not in omit: Q(piece, zone, [pt(r0, a, z0), pt(r0, b, z0), pt(r0, b, z1), pt(r0, a, z1)], -rd)
        if 'top' not in omit: Q(piece, zone, [pt(r0, a, z1), pt(r0, b, z1), pt(r1, b, z1), pt(r1, a, z1)], Z)
        if 'bottom' not in omit: Q(piece, zone, [pt(r0, a, z0), pt(r0, b, z0), pt(r1, b, z0), pt(r1, a, z0)], -Z)
    for a, key, sg in ((a0, 'a0', -1.0), (a1, 'a1', 1.0)):
        if key not in omit: t_ = math.radians(a); Q(piece, zone, [pt(r0, a, z0), pt(r1, a, z0), pt(r1, a, z1), pt(r0, a, z1)], (-sg * math.sin(t_), sg * math.cos(t_), 0.0))
KEEP = None
if 'l7A' in OPT:
    G.FACES[:] = [f_ for f_ in G.FACES if not f_['piece'].startswith(CR + '_latch')]; KA = 90.0 + LAZ; KB, KH, KP, KRI, KRO, KNI = 15.0, 11.5, 13.5, 11.55, 13.4, 10.7           # half angles of base / body and nose / paddle; body radii; inner edge of the nose
    sector(CR + '_latch_base', 'console', 11.4, 13.6, ZM1, 131.0, KA - KB, KA + KB, 4, omit=('bottom',)); sector(CR + '_latch', 'ring', KRI, KRO, 131.0, 136.9, KA - KH, KA + KH, 4, omit=('bottom',))
    sector(CR + '_latch', 'ring', KNI, KRI, 135.9, 136.9, KA - KH, KA + KH, 4, omit=('out',)); sector(CR + '_latch_paddle', 'rail', 12.4, 13.8, 136.9, 138.4, KA - KP, KA + KP, 4, omit=('bottom',))
    P_ = np.concatenate([f_['pts'] for f_ in G.FACES if f_['piece'].startswith(CR + '_latch')]); assert P_[:, 0].max() < HC[0] and P_[:, 1].min() > HC[1], 'keeper on the wrong side'
    KEEP = {'centreDegFromTheFrontTowardsTheBulkheadSide': LAZ, 'centreAngleFromPlusXDeg': KA, 'shape': 'ring sectors about the helmet axis (4 segments each)', 'baseHalfAngleDeg': KB, 'bodyAndNoseHalfAngleDeg': KH, 'paddleHalfAngleDeg': KP, 'bodyRadii': [KRI, KRO], 'noseRadii': [KNI, KRI], 'noseZ': [135.9, 136.9], 'paddleRadii': [12.4, 13.8], 'paddleZ': [136.9, 138.4],
            'noseOverTheRingCm': round(11.3 - KNI, 2), 'noseLengthAlongTheRingCm': round(2 * math.radians(KH) * 11.0, 2), 'noseAboveTheRingCm': round(135.9 - (ZM1 + 5.0 + 0.15 + 2.5), 2), 'bodyToTheRingCm': round(KRI - 11.3, 2), 'zones': {'base': 'console', 'body and nose': 'ring', 'paddle': 'rail'}}
# ---- option study, point 4: what the suit bay holds
if 'l4A' in OPT:                                                                                  # stowed soft suit: torso over the shoulder rest, sleeves hanging, the strap across the chest
    SU = 'suit_soft'; UX, UY = 718.0, -404.5
    lathe(SU + '_torso_rnd', 'probe', UX, UY, [(36.0, 8.5, 5.5), (42.0, 9.8, 6.8), (78.0, 10.0, 8.4), (86.5, 10.2, 8.9), (93.0, 10.8, 8.9), (102.0, 12.7, 9.8), (108.5, 12.7, 9.8), (112.6, 9.4, 7.6), (114.6, 6.3, 5.7)], seg=16)
    lathe(SU + '_neck_rnd', 'ring', UX, UY, [(114.6, 6.6, 6.0), (116.4, 6.6, 6.0)], seg=16, caps=(False, True))
    for sx_ in (-1.0, 1.0):
        lathe(SU + '_sleeve_rnd', 'probe', UX + sx_ * 12.6, UY, [(58.0, 2.5, 2.7), (61.0, 2.9, 3.1), (98.0, 3.2, 3.5), (105.0, 2.8, 3.2)], seg=10); lathe(SU + '_cuff_rnd', 'ring', UX + sx_ * 12.6, UY, [(54.5, 2.9, 3.1), (58.0, 2.9, 3.1)], seg=10)
    B(SU + '_chest', 'console', (712.5, -397.4, 92.5), (723.5, -394.9, 101.5), zones={'+y': 'screen'})
if 'l4B' in OPT:                                                                                  # hard life-support pack hung on the rest by its harness, the strap across its face
    PK = 'suit_pack'
    B(PK, 'probe', (707.0, -424.0, 46.0), (729.0, -396.0, 100.0)); B(PK + '_top', 'probe', (709.0, -422.0, 100.0), (727.0, -398.0, 103.0), omit=('-z',)); B(PK + '_panel', 'console', (711.0, -396.0, 60.0), (725.0, -395.5, 78.0), omit=('-y',), zones={'+y': 'screen'})
    B(PK + '_handle', 'rail', (713.0, -396.0, 93.0), (723.0, -394.8, 95.4), omit=('-y',))
    for sx_ in (-1.0, 1.0):
        cyl(IC, PK + '_tank_rnd', 'alloy', (718.0 + sx_ * 13.2, -410.0, 50.0), (718.0 + sx_ * 13.2, -410.0, 92.0), 2.3, 12); B(PK + '_harness', 'seat', (718.0 + sx_ * 7.0 - 1.5, -404.6, 100.0), (718.0 + sx_ * 7.0 + 1.5, -394.5, 113.6), omit=('-z',))
if 'l4C' in OPT:                                                                                  # nothing stowed: light tub and the outline of the suit on the back wall, so the empty place reads as the suit's place
    OL = 'suit_locker_outline'; yb_ = (TYB + 0.02, TYB + 0.22)
    prism(IC, OL, 'liner_tech', [(708.0, 38.0), (728.0, 38.0), (730.5, 96.0), (727.0, 108.0), (709.0, 108.0), (705.5, 96.0)], (0, 0, 0), X, Z, Y, yb_[0], yb_[1])
    prism(IC, OL, 'liner_tech', [(714.0, 108.0), (722.0, 108.0), (722.0, 114.5), (714.0, 114.5)], (0, 0, 0), X, Z, Y, yb_[0], yb_[1])
# ---- 02 survey helmet stowed on the cradle, visor to the room: dome, recessed visor with a rim, pivots, lamp, collar, neck ring
HM = 'suit_helmet'; RH, RNK, RV = 13.0, 10.9, 11.8; ZN0 = ZSEAT + 0.15; ZN1 = ZN0 + 2.5; ZSP = 139.4; ZC = ZSP + math.sqrt(RH * RH - RNK * RNK); THN = math.degrees(math.acos(-(ZC - ZSP) / RH)); TH = [12.0 * i for i in range(10)] + [THN]
sp = lambda th, ps, r=RH: HC + [r * math.sin(math.radians(th)) * math.sin(math.radians(ps)), r * math.sin(math.radians(th)) * math.cos(math.radians(ps)), ZC + r * math.cos(math.radians(th))]; CEN = up(ZC)
VIS = lambda i, k: 4 <= i <= 8 and (k % 24) in (20, 21, 22, 23, 0, 1, 2, 3); VC = sp(78.0, 0.0, RV)
for k in range(24): Q(HM + '_dome_rnd', 'probe', [sp(0, 0), sp(12, 15 * k), sp(12, 15 * (k + 1))], Z)
for i in range(1, 10):
    for k in range(24):
        v = VIS(i, k); r = RV if v else RH; q = [sp(TH[i], 15 * k, r), sp(TH[i], 15 * (k + 1), r), sp(TH[i + 1], 15 * (k + 1), r), sp(TH[i + 1], 15 * k, r)]; Q(HM + ('_visor_rnd' if v else '_dome_rnd'), 'screen' if v else 'probe', q, np.mean(q, 0) - CEN)
        if not v: continue
        for (di, dk, a, b) in ((-1, 0, (TH[i], 15 * k), (TH[i], 15 * (k + 1))), (1, 0, (TH[i + 1], 15 * k), (TH[i + 1], 15 * (k + 1))), (0, -1, (TH[i], 15 * k), (TH[i + 1], 15 * k)), (0, 1, (TH[i], 15 * (k + 1)), (TH[i + 1], 15 * (k + 1)))):
            if not VIS(i + di, k + dk): w = [sp(*a, RH), sp(*b, RH), sp(*b, RV), sp(*a, RV)]; Q(HM + '_visor_rim', 'gasket', w, VC - np.mean(w, 0))
for sx in (-1.0, 1.0): cyl(IC, HM + '_pivot_rnd', 'alloy', CEN + [sx * (RH - 0.4), 0.0, -1.0], CEN + [sx * (RH + 0.9), 0.0, -1.0], 2.4, 12, caps=(False, True))
B(HM + '_lamp', 'console', (717.5, -394.6, 156.2), (721.5, -391.6, 158.6), zones={'+y': 'ring'})
cone(IC, HM + '_collar_rnd', 'gasket', up(ZN1), 10.2, up(ZSP), RNK, SEG); cone(IC, HM + '_neck_ring_rnd', 'ring', up(ZN0), 11.3, up(ZN1), 11.3, SEG); annulus(IC, HM + '_neck_ring_rnd', 'ring', up(ZN1), Z, 10.2, 11.3, SEG, Z); annulus(IC, HM + '_neck_ring_rnd', 'ring', up(ZN0), Z, 9.6, 11.3, SEG, -Z)
cone(IC, HM + '_neck_ring_rnd', 'ring', up(ZN0), 9.6, up(137.0), 9.6, SEG, inward=True); rr = ring(up(137.0), Z, 9.6, SEG)
for k in range(SEG): Q(HM + '_inside', 'gasket', [up(137.0), rr[k], rr[(k + 1) % SEG]], -Z)
# ---- variant B: short brow under the header (front) and a cheek plate on the door side, one hood
BZ, BYS, CKX, CKY = 161.0, -393.0, LX1 - 1.2, -402.0
if VAR == 'B':
    HD = 'suit_locker_hood'
    Q(HD, 'liner', [(XJ0, LYF, BZ), (CKX, LYF, BZ), (CKX, LYF, ZH), (XJ0, LYF, ZH)], Y); Q(HD, 'liner', [(XJ0, LYF - 0.8, BZ), (CKX, LYF - 0.8, BZ), (CKX, LYF, BZ), (XJ0, LYF, BZ)], -Z)
    Q(HD, 'liner', [(XJ0, LYF - 0.8, BZ), (CKX, LYF - 0.8, BZ), (CKX, BYS, ZH), (XJ0, BYS, ZH)], (0.0, -(ZH - BZ), -(LYF - 0.8 - BYS)))
    CK = [(NYB, ZM1), (NYB, ZH), (LYF, ZH), (LYF, BZ), (CKY, ZM1)]                                 # cheek outline (Y, Z): everything behind the raked line from the brow corner down to the shelf
    Q(HD, 'liner', [(LX1, y, z) for y, z in CK], X); Q(HD, 'liner', [(CKX, y, z) for y, z in CK], -X); Q(HD, 'liner', [(CKX, LYF, BZ), (LX1, LYF, BZ), (LX1, LYF, ZH), (CKX, LYF, ZH)], Y)
    Q(HD, 'liner', [(CKX, LYF, BZ), (LX1, LYF, BZ), (LX1, CKY, ZM1), (CKX, CKY, ZM1)], (0.0, BZ - ZM1, -(LYF - CKY)))
# ====================================================================================================================== STARBOARD: tool rack
OX0, OX1, OY0, OY1, OZT = 700.0, 736.0, -152.0, -100.0, 150.0                                    # the old box; tools face -Y (the room), the spine stands on the bulkhead side
RX0, RX1, RY0, RY1, RT, RZT, TRZ, FL = 700.4, 735.6, -151.6, -100.4, 0.6, 149.4, 3.0, 3.0; RXI = RX0 + RT; RXF = RXI + FL; RK = 'tool_rack'; AY0, AY1 = -141.4, -140.8; WY = AY1 + 0.4
BIG = 'r2C' in OPT; SCZ = (80.0, 84.0) if BIG else (73.0, 77.0)                                   # option r2C: both tools 1.2 times larger, the scoop clip and the boot follow
ARMS = {'fork': (727.6, 117.0, 123.6, 108.4), 'hammer_clip': (719.0, 99.5, 103.5, 99.5), 'scoop_clip': (727.6, SCZ[0], SCZ[1], SCZ[0]), 'boot': (733.7 if BIG else 732.5, 37.0, 46.0, 37.0)}                 # reach X, Z of the arm, bottom of its window in the spine
WIN = [(WY, round(WY + (x1 - RXI), 2), zw, z1) for x1, z0, z1, zw in ARMS.values()]               # each arm is a tab cut from the spine and folded out: its window is as long as the arm
BAYS = [(WY, max(w[1] for w in WIN), z0, z1) for z0, z1 in ((8.0, 33.0), (50.0, 69.0), (88.0 if BIG else 81.0, 95.5), (128.0, 144.5))]; NARM = len(WIN); WIN = WIN + BAYS   # open bays between the arm levels: the spine is two uprights and the rungs the arms hang from
ys = sorted({RY0, RY1} | {w[0] for w in WIN} | {w[1] for w in WIN}); zs = sorted({-0.6, RZT} | {w[2] for w in WIN} | {w[3] for w in WIN}); HOL = [(w[0], w[1], w[2], w[3]) for w in WIN]
grid(RK + '_spine', 'console', ys, zs, HOL, lambda u, v: (RX0, u, v), -X); grid(RK + '_spine', 'console', [RY0 + RT] + ys[1:-1] + [RY1 - RT], [0.6] + zs[1:-1] + [RZT - RT], HOL, lambda u, v: (RXI, u, v), X)
for y0, y1, z0, z1 in WIN:
    Q(RK + '_spine', 'console', [(RX0, y0, z0), (RXI, y0, z0), (RXI, y0, z1), (RX0, y0, z1)], Y); Q(RK + '_spine', 'console', [(RX0, y1, z0), (RXI, y1, z0), (RXI, y1, z1), (RX0, y1, z1)], -Y)
    Q(RK + '_spine', 'console', [(RX0, y0, z0), (RXI, y0, z0), (RXI, y1, z0), (RX0, y1, z0)], Z); Q(RK + '_spine', 'console', [(RX0, y0, z1), (RXI, y0, z1), (RXI, y1, z1), (RX0, y1, z1)], -Z)
for ya, yb, hn in ((RY0, RY0 + RT, -1.0), (RY1, RY1 - RT, 1.0)):                                  # return flanges on both upright edges
    Q(RK + '_flange', 'console', [(RX0, ya, TRZ), (RXF, ya, TRZ), (RXF, ya, RZT), (RX0, ya, RZT)], hn * Y); Q(RK + '_flange', 'console', [(RXI, yb, TRZ), (RXF, yb, TRZ), (RXF, yb, RZT - RT), (RXI, yb, RZT - RT)], -hn * Y)
    Q(RK + '_flange', 'console', [(RXF, ya, TRZ), (RXF, yb, TRZ), (RXF, yb, RZT), (RXF, ya, RZT)], X)
Q(RK + '_flange', 'console', [(RXI, RY0 + RT, RZT - RT), (RXF, RY0 + RT, RZT - RT), (RXF, RY1 - RT, RZT - RT), (RXI, RY1 - RT, RZT - RT)], -Z); Q(RK + '_flange', 'console', [(RXF, RY0 + RT, RZT - RT), (RXF, RY1 - RT, RZT - RT), (RXF, RY1 - RT, RZT), (RXF, RY0 + RT, RZT)], X)
Q(RK + '_flange', 'console', [(RX0, RY0, RZT), (RXF, RY0, RZT), (RXF, RY1, RZT), (RX0, RY1, RZT)], Z)
TY_ = RK + '_tray'                                                                                # drip tray: its bulkhead-side wall is the spine itself
Q(TY_, 'gasket', [(RXI, RY0 + RT, 0.6), (RX1 - RT, RY0 + RT, 0.6), (RX1 - RT, RY1 - RT, 0.6), (RXI, RY1 - RT, 0.6)], Z)
for ya, yb, hn in ((RY0, RY0 + RT, -1.0), (RY1, RY1 - RT, 1.0)):
    Q(TY_, 'console', [(RX0, ya, -0.6), (RX1, ya, -0.6), (RX1, ya, TRZ), (RX0, ya, TRZ)], hn * Y); Q(TY_, 'console', [(RXI, yb, 0.6), (RX1 - RT, yb, 0.6), (RX1 - RT, yb, TRZ), (RXI, yb, TRZ)], -hn * Y); Q(TY_, 'console', [(RXF, ya, TRZ), (RX1, ya, TRZ), (RX1, yb, TRZ), (RXF, yb, TRZ)], Z)
Q(TY_, 'console', [(RX1, RY0, -0.6), (RX1, RY1, -0.6), (RX1, RY1, TRZ), (RX1, RY0, TRZ)], X); Q(TY_, 'console', [(RX1 - RT, RY0 + RT, 0.6), (RX1 - RT, RY1 - RT, 0.6), (RX1 - RT, RY1 - RT, TRZ), (RX1 - RT, RY0 + RT, TRZ)], -X)
Q(TY_, 'console', [(RX1 - RT, RY0 + RT, TRZ), (RX1, RY0 + RT, TRZ), (RX1, RY1 - RT, TRZ), (RX1 - RT, RY1 - RT, TRZ)], Z)
for nm, (x1, z0, z1, zw) in ARMS.items(): B(RK + '_arm_' + nm, 'console', (RXI, AY0, z0), (x1, AY1, z1), omit=('-x',))
# ---- 09 hammer fork: the top of the fork arm folded forward into two tines with turned-up tips, soft rests; side clip with a keeper across the grip
FK = RK + '_fork'; FZ0, FZ1, FX = 123.0, 123.6, [707.5, 714.6, 717.4, 727.5]; FYF, FYS = -149.6, -142.0; FH = [(FX[1], FX[2], FYF, FYS)]
grid(FK, 'console', FX, [FYF, FYS, AY0], FH, lambda u, v: (u, v, FZ1), Z); grid(FK, 'console', FX, [FYF, FYS, AY0], FH, lambda u, v: (u, v, FZ0), -Z)
for xa, xb in ((FX[0], FX[1]), (FX[2], FX[3])): Q(FK, 'console', [(xa, FYF, FZ0), (xb, FYF, FZ0), (xb, FYF, FZ1), (xa, FYF, FZ1)], -Y); B(FK + '_tip', 'console', (xa, FYF, FZ1), (xb, FYF + 0.6, FZ1 + 1.4), omit=('-z',))
Q(FK, 'console', [(FX[0], FYF, FZ0), (FX[0], AY0, FZ0), (FX[0], AY0, FZ1), (FX[0], FYF, FZ1)], -X); Q(FK, 'console', [(FX[3], FYF, FZ0), (FX[3], AY0, FZ0), (FX[3], AY0, FZ1), (FX[3], FYF, FZ1)], X)
Q(FK, 'console', [(FX[1], FYF, FZ0), (FX[1], FYS, FZ0), (FX[1], FYS, FZ1), (FX[1], FYF, FZ1)], X); Q(FK, 'console', [(FX[2], FYF, FZ0), (FX[2], FYS, FZ0), (FX[2], FYS, FZ1), (FX[2], FYF, FZ1)], -X); Q(FK, 'console', [(FX[1], FYS, FZ0), (FX[2], FYS, FZ0), (FX[2], FYS, FZ1), (FX[1], FYS, FZ1)], -Y)
for xa, xb in ((708.5, 714.2), (717.8, 721.0)): B(FK + '_rest', 'gasket', (xa, -146.4, FZ1), (xb, -142.0, FZ1 + 0.2), omit=('-z',))
def clip(nm, xc, hg, yf, z0, z1, yback):
    B(RK + '_' + nm + '_rest', 'gasket', (xc - 1.1, yback, z0 + 0.5), (xc + 1.1, AY0, z1 - 0.5), omit=('+y',))
    B(RK + '_' + nm, 'console', (xc - hg - 0.6, yf, z0), (xc - hg, AY0, z1), omit=('+y', '-y')); B(RK + '_' + nm, 'console', (xc + hg, yf, z0), (xc + hg + 0.6, AY0, z1), omit=('+y', '-y'))
    B(RK + '_' + nm + '_keeper', 'ring', (xc - hg - 0.6, yf - 0.6, z0 + 0.8), (xc + hg + 1.6, yf, z1 - 0.8), omit=('+x',)); B(RK + '_' + nm + '_keeper_tab', 'rail', (xc + hg + 1.6, yf - 0.8, z0 + 0.4), (xc + hg + 3.8, yf + 0.2, z1 - 0.4))
HX, HY = 716.0, -144.0; GRX, GRY = 1.7, 2.1; clip('hammer_clip', HX, 2.2, -146.6, 99.5, 103.5, HY + 0.9 * GRY - 0.12)
# ---- 07 rock hammer: square face towards the spine, pick towards the open side, shank through the fork slot, ribbed grip with a flared end
HZ0 = FZ1 + 0.1; TH_ = 'tool_hammer'
if 'r2A' in OPT:                                                                                  # stylised head: taller eye, big square face, long pick swept down to a chisel edge
    HT = 129.6
    B(TH_ + '_head', 'alloy', (713.2, -146.2, HZ0), (718.8, -142.15, HT)); B(TH_ + '_head', 'alloy', (710.2, -145.5, HZ0 + 0.9), (713.2, -142.5, HT - 0.9), omit=('-x', '+x')); B(TH_ + '_head', 'alloy', (706.4, -146.6, HZ0), (710.2, -141.8, HT + 0.5))
    G.hexa(IC, TH_ + '_head', 'alloy', [np.array(p, float) for p in ((718.8, -145.7, HZ0 + 0.3), (718.8, -145.7, HT - 0.3), (718.8, -142.5, HZ0 + 0.3), (718.8, -142.5, HT - 0.3), (730.8, -145.3, HZ0 + 0.05), (730.8, -145.3, HZ0 + 0.75), (730.8, -142.9, HZ0 + 0.05), (730.8, -142.9, HZ0 + 0.75))], omit=('-x',))
else:
    B(TH_ + '_head', 'alloy', (713.4, -145.8, HZ0), (718.6, -142.2, 127.5)); B(TH_ + '_head', 'alloy', (709.8, -145.4, HZ0 + 0.4), (713.4, -142.6, 127.1), omit=('-x', '+x')); B(TH_ + '_head', 'alloy', (708.0, -145.9, HZ0), (709.8, -142.1, 127.5))
    G.hexa(IC, TH_ + '_head', 'alloy', [np.array(p, float) for p in ((718.6, -145.4, HZ0), (718.6, -145.4, 127.1), (718.6, -142.6, HZ0), (718.6, -142.6, 127.1), (728.5, -144.4, 124.5), (728.5, -144.4, 125.3), (728.5, -143.6, 124.5), (728.5, -143.6, 125.3))], omit=('-x',))
B(TH_ + '_neck', 'alloy', (HX - 0.9, HY - 1.5, 115.5), (HX + 0.9, HY + 1.5, HZ0), omit=('-z', '+z'))
GS = [(116.0, 0.92), (114.5, 1.0), (112.0, 0.9), (109.5, 1.0), (107.0, 0.9), (104.5, 1.0), (102.0, 0.9), (99.5, 1.0), (97.0, 1.22), (95.4, 1.22)]; lathe(TH_ + '_grip_rnd', 'rail', HX, HY, [(z, GRX * s, GRY * s) for z, s in GS[::-1]])
# ---- 10 scoop boot: bottom, two cheeks and a low front lip folded from the boot arm, soft block under the blade; upper clip on the grip
BT = RK + '_boot'; BX0, BX1, BYF = (716.8 if BIG else 718.0), (733.7 if BIG else 732.5), -148.2
B(BT, 'console', (BX0, BYF, 37.0), (BX1, AY0, 37.6), omit=('+y',)); B(BT, 'console', (BX0, BYF, 37.6), (BX0 + 0.6, AY0, 46.0), omit=('+y', '-z')); B(BT, 'console', (BX1 - 0.6, BYF, 37.6), (BX1, AY0, 46.0), omit=('+y', '-z'))
B(BT, 'console', (BX0 + 0.6, BYF, 37.6), (BX1 - 0.6, BYF + 0.6, 41.5), omit=('-z', '-x', '+x')); B(BT + '_rest', 'gasket', (721.0, -147.4, 37.6), (729.0, -142.2, 40.1), omit=('-z',))
SX, SYC = 725.0, -143.7; clip('scoop_clip', SX, 2.5 if BIG else 2.0, -146.6 if BIG else -146.0, SCZ[0], SCZ[1], SYC + 1.5)
# ---- 08 sampling scoop, blade down: dished blade with turned edges, shoulder, shank, short grip
TS = 'tool_scoop'; SC_ = [(-5.9, -0.9), (-5.9, 0.1), (-4.1, 1.6), (-1.5, 2.5), (1.5, 2.5), (4.1, 1.6), (5.9, 0.1), (5.9, -0.9)]; SSEC = [(40.0, 0.25, 0.35), (42.5, 0.62, 0.72), (46.0, 0.92, 0.95), (49.5, 1.0, 1.0), (59.0, 1.0, 1.0), (62.0, 0.58, 0.9), (64.5, 0.25, 0.78)]
if 'r2A' in OPT:                                                                                  # deeper dish with higher turned edges and a round nose instead of a point
    SC_ = [(-5.9, -1.5), (-5.9, 0.1), (-4.4, 2.2), (-1.7, 3.6), (1.7, 3.6), (4.4, 2.2), (5.9, 0.1), (5.9, -1.5)]; SSEC = [(40.0, 0.56, 0.5), (41.4, 0.82, 0.8), (43.6, 0.96, 0.95), (47.0, 1.0, 1.0), (59.0, 1.0, 1.0), (62.0, 0.58, 0.9), (64.5, 0.25, 0.6)]
sheet_loft(TS + '_blade', 'alloy', SC_, SSEC, 0.36, SX, -145.6); cyl(IC, TS + '_shank_rnd', 'alloy', (SX, SYC, 63.5), (SX, SYC, 70.6), 1.1, 8, caps=(False, False))
lathe(TS + '_grip_rnd', 'rail', SX, SYC, [(70.0, 1.5, 1.5), (72.0, 1.75, 1.75), (74.5, 1.52, 1.52), (77.0, 1.75, 1.75), (79.5, 1.58, 1.58), (82.4, 1.95, 1.95), (84.0, 1.95, 1.95)])
# ====================================================================================================================== option study, points 1 and 2 (rack)
if 'r1C' in OPT:                                                                                  # white backing plates behind the two working ends, in the plane of the arms
    B(RK + '_board', 'liner_lab', (RXI, AY1, 110.0), (731.5, AY1 + 0.4, 134.0), omit=('-x',)); B(RK + '_board', 'liner_lab', (RXI, AY1, 35.0), (734.5, AY1 + 0.4, 66.0), omit=('-x',))
for f_ in G.FACES:
    p_ = f_['piece']
    if 'r1A' in OPT and p_.startswith(RK) and f_['zone'] == 'console': f_['zone'] = 'liner'       # the frame in the colour of the hull lining behind it
    if 'r1B' in OPT and p_.startswith((TH_ + '_head', TS + '_blade')): f_['zone'] = 'accent'      # working ends in the ship's sample colour
    if 'r2B' in OPT and p_.startswith(TS): f_['pts'] = G.apply(G.rot_about(np.array([SX, SYC, 40.0]), Z, 35.0), f_['pts'])            # scoop turned 35 degrees about its own axis
    if BIG and p_.startswith(TH_): f_['pts'] = np.array([HX, HY, HZ0]) + (f_['pts'] - np.array([HX, HY, HZ0])) * 1.2
    if BIG and p_.startswith(TS): f_['pts'] = np.array([SX, SYC, 40.0]) + (f_['pts'] - np.array([SX, SYC, 40.0])) * 1.2
# ====================================================================================================================== merge
new = G.FACES; assert {f_['part'] for f_ in new} == {IC}
for f_ in new:
    p = f_['pts']; lo, hi = p.min(0), p.max(0); st = f_['piece'].startswith(('suit_',)); bx = ((LX0, LYB, -0.6), (LX1, LYF, LZT)) if st else ((OX0, OY0, -0.6), (OX1, OY1, OZT))
    if f_['piece'].startswith(JN): bx = ((693.7, LYB, -0.6), (XJ0, LYF, LZT))                     # the junction post stands in the 6 cm gap between the bulkhead and the locker, outside the old box
    assert (lo >= np.array(bx[0]) - 1e-6).all() and (hi <= np.array(bx[1]) + 1e-6).all(), (f_['piece'], lo, hi)
D = np.load(BASE); n0 = D['n']; off = np.r_[0, np.cumsum(n0)]; part0 = D['part'].astype(str); piece0 = D['piece'].astype(str); drop = (part0 == IC) & np.isin(piece0, DROP); assert set(DROP) <= set(piece0[part0 == IC]); keep = np.flatnonzero(~drop)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0[keep], [len(f_['pts']) for f_ in new]], pts=np.r_[np.concatenate([D['pts'][off[i]:off[i + 1]] for i in keep]), np.concatenate([f_['pts'] for f_ in new])],
                    part=np.r_[part0[keep], [f_['part'] for f_ in new]], piece=np.r_[piece0[keep], [f_['piece'] for f_ in new]], zone=np.r_[D['zone'].astype(str)[keep], [f_['zone'] for f_ in new]], isNew=np.r_[np.zeros(len(keep), bool), np.ones(len(new), bool)])
tri = lambda ns: int(sum(v - 2 for v in ns)); grp = {}
for f_ in new: k = f_['piece'].split('_')[0] + '_' + f_['piece'].split('_')[1]; grp[k] = grp.get(k, 0) + len(f_['pts']) - 2
REISSUE = {IC: {'base': 'candidate-b4-g2-helm-console', 'droppedPieces': DROP, 'droppedFaces': int(drop.sum()), 'newFaces': len(new), 'newPieces': sorted({f_['piece'] for f_ in new}), 'trianglesBase': tri(n0[part0 == IC]), 'triangles': tri(n0[(part0 == IC) & ~drop]) + tri([len(f_['pts']) for f_ in new])}}
INFO['locker'] = {'oldBoxUECm': {'min': [LX0, LYB, -0.6], 'max': [LX1, LYF, LZT]}, 'mouthFaces': '+Y (the room); the helmet niche also opens to +X (the door side)', 'lipDepthCm': J, 'stepBehindTheLipCm': ST, 'levelsZ': {'bodyBottom': ZB, 'sill': ZS, 'shelf': [ZM0, ZM1], 'header': [ZH, LZT]},
                  'suitBayMouth': {'x': [XJ0, XJ1], 'z': [ZS, ZM0]}, 'nicheMouth': {'front': {'x': [XJ0, LX1], 'z': [ZM1, ZH]}, 'doorSide': {'y': [NYB, LYF], 'z': [ZM1, ZH]}}, 'tubInnerUECm': {'x': [TXL, TXR], 'y': [TYB, YJ], 'z': [TZF, ZM0 + ST]},
                  'tray': {'outerUECm': {'x': [TX0, TX1], 'y': [TY0, TY1], 'z': [TZF, TZ1]}, 'setBackBehindTheLipCm': YJ - TY1, 'rimAboveTheSillCm': TZ1 - ZS, 'notch': {'x': [NX0, NX1], 'z': NZ}}, 'feet': {'count': 4, 'padCm': 7.0, 'intoDeckCm': 0.6, 'bodyBottomZ': ZB},
                  'yoke': {'topLine': TOPL, 'y': list(YKY), 'restY': [YKY[0] - 2.0, YKY[1] + 2.0], 'gussetsX': [711.0, 725.0], 'carriedBy': 'two gussets from the back of the tub (Y %.1f)' % TYB},
                  'strap': {'z': [SZ0, SZ1], 'barsX': [xl, xr], 'barY': SY, 'clearOfTheBarsCm': si - 0.5, 'tailEndsX': 716.0, 'buckleX': [711.5, 715.5]},
                  'cradle': {'axisUECm': [float(HC[0]), float(HC[1])], 'seatZ': ZSEAT, 'softSeatCm': 0.25, 'seatRadii': [9.0, 11.9], 'rearStop': {'radii': [SR0, SR1], 'spanDeg': [210, 330], 'topZ': SZT}, 'latch': {'x': [717.0, 722.0], 'noseOverTheRingCm': round((HC[1] + 11.3) + 389.3, 2), 'noseAboveTheRingCm': round(135.9 - ZN1, 2), 'paddleZ': [136.9, 138.4]}},
                  'helmet': {'centreUECm': [float(HC[0]), float(HC[1]), round(ZC, 3)], 'radius': RH, 'visor': {'radius': RV, 'psiDeg': [-60, 60], 'thetaDeg': [48, 108]}, 'neckRing': {'radii': [9.6, 11.3], 'z': [ZN0, ZN1], 'intoTheSoftSeatCm': round(ZSEAT + 0.25 - ZN0, 2)}, 'topZ': round(ZC + RH, 2), 'clearUnderTheHeaderCm': round(ZH - ZC - RH, 2)},
                  'variant': VAR, 'hood': None if VAR == 'A' else {'browZ': [BZ, ZH], 'browUndersideTo': [BYS, ZH], 'cheekX': [CKX, LX1], 'cheekOutlineYZ': [(NYB, ZM1), (NYB, ZH), (LYF, ZH), (LYF, BZ), (CKY, ZM1)]}}
INFO['rack'] = {'oldBoxUECm': {'min': [OX0, OY0, -0.6], 'max': [OX1, OY1, OZT]}, 'toolsFace': '-Y (the room)', 'spine': {'x': [RX0, RXI], 'y': [RY0, RY1], 'z': [-0.6, RZT], 'sheetCm': RT, 'flangeCm': FL}, 'armsPlaneY': [AY0, AY1], 'arms': {k: {'reachX': v[0], 'z': [v[1], v[2]]} for k, v in ARMS.items()},
                'armWindowsYZ': [list(w) for w in WIN[:NARM]], 'openBaysYZ': [list(w) for w in WIN[NARM:]], 'uprightsY': [[RY0, WY], [max(w[1] for w in WIN), RY1]], 'tray': {'x': [RX0, RX1], 'y': [RY0, RY1], 'rimZ': TRZ}, 'fork': {'plateZ': [FZ0, FZ1], 'tinesX': [[FX[0], FX[1]], [FX[2], FX[3]]], 'slotX': [FX[1], FX[2]], 'slotY': [FYF, FYS], 'tipHeightCm': 1.4},
                'hammer': {'axisUECm': [HX, HY], 'headX': [706.4, 730.8] if 'r2A' in OPT else [708.0, 728.5], 'headZ': [HZ0, 130.1] if 'r2A' in OPT else [HZ0, 127.5], 'intoTheRestsCm': round(FZ1 + 0.2 - HZ0, 2), 'gripZ': [95.4, 116.0], 'clipZ': [99.5, 103.5], 'freeGripBetweenForkAndClipCm': round(FZ0 - 103.5, 1)},
                'scoop': {'axisUECm': [SX, SYC], 'bladeZ': [40.0, 59.0], 'bladeWidthCm': 11.8 + 0.36, 'dishDepthCm': round(max(q_ for _, q_ in SC_) - min(q_ for _, q_ in SC_), 2), 'nose': 'round' if 'r2A' in OPT else 'pointed', 'gripZ': [70.0, 84.0], 'clipZ': [73.0, 77.0], 'intoTheBootBlockCm': 0.1, 'bootLipZ': 41.5, 'freeAboveTheGripCm': round(99.5 - 84.0, 1)}}
if P8:
    INFO['portSideA'] = {'junction': {'postUECm': {'x': [693.7, LX0], 'y': LYF, 'z': [-0.6, LZT]}, 'intoTheBulkheadCm': 0.3, 'intoTheDeckCm': 0.6, 'why': 'bulkhead_duty beside the locker is the pocket of the duty door (leaf at X 688..692, 2 cm of skin), so nothing is recessed into it'},
                         'handhold': {'pocketUECm': {'x': [PX0, PX1], 'y': [PYB, LYF], 'z': [PZ0, PZ1]}, 'barAxisUECm': [BX, BY], 'barRadiusCm': 1.0, 'behindTheBarCm': round(BY - 1.0 - PYB, 2), 'besideTheBarOnTheRoomSideCm': round(PX1 - BX - 1.0, 2), 'besideTheBarOnTheBulkheadSideCm': round(BX - 1.0 - PX0, 2)},
                         'openCorner': {'z': [CZ0, CZ1], 'flankOpenY': [NYB, LYF], 'frontOpenX': [XJ1, LX1], 'postUECm': {'x': [733.0, 735.6], 'y': [-395.5, -392.5]}, 'kept': 'cheek below Z 46, lintel Z 120..124 under the shelf, flank behind Y -416'},
                         'rest': {'carriedBy': 'a hanger: stem r %.1f at (%.1f, %.1f) up through the neck of the suit, head r 1.8 on the lips (top Z %.1f) of a channel under the tub ceiling, open to the room, with a 0.6 cm detent at its open end' % (HSR, HSX, HSY, HZL),
                                  'insteadOf': 'the two gussets from the back of the tub: a hung suit would have to hang through them', 'takenOutWith': 'the suit: strap released, lift 1.2 cm over the detent, draw towards the room'},
                         'strap': {'doorSideStaple': 'on the corner post (plate 3 cm wide), bar at X %.1f' % xr},
                         'suit': ({'form': 'draped cloth (p9A)', 'torsoSectionsZCyHalfWidthFrontBackExponent': TS9, 'ringsZ': ZL9, 'segments': NS, 'foldsAboveTheStrapX1Z1X2Z2HeightHalfWidth': FOLDS, 'pleatsBelowTheStrap': 'two ridges (1.25 and 1.0 cm) and two hollows between Z 69 and 80',
                                   'shoulders': 'cap 27.8 cm wide and 12.9 cm deep over the rest pad (25.4 x 9 cm), clear of it all round, rounded over the pad edge and sloping to the collar', 'underTheStrap': 'flat front at Y %.1f between Z 84 and 89, 0.1 cm into the strap; %.1f cm proud of it at Z 96.5' % (-402.4 + 7.3, 395.2 - 392.2),
                                   'sleeves': {'bulkheadSide': LS, 'doorSide': RS, 'note': 'both pinned to the body where the strap passes; the bulkhead-side one bends at the elbow and brings its wrist ring to 8 cm behind the mouth plane'}, 'legs': {'bulkheadSide': LL, 'doorSide': RL, 'note': 'two strands, 3 cm apart at Z 47, gathered on the floor of the dust tray (0.1 cm into it)'},
                                   'kept': 'neck ring Z %.1f..%.1f, neck dam, chest port, both wrist rings, release tab' % (NKZ, NKZ + 2.0), 'chestPortAt': [712.4, round(PYF + 1.0, 2), 98.2]} if P9 else
                                  {'torsoSections': TSEC, 'neckRingZ': [NKZ, NKZ + 2.0], 'onTheTray': 'legs gathered on the dust tray, 0.1 cm into its floor', 'underTheStrap': 'drawn in to Y %.1f at Z 83..90, about 0.1 cm into the strap' % (-402.5 + 7.6 * math.cos(math.pi / 14)),
                                   'leftWrist': {'ringAt': [707.5, -394.0, 64.8], 'ringRadiusCm': 3.3, 'releaseTab': 'yellow, on the bulkhead side', 'behindTheMouthPlaneCm': round(LYF + 394.0, 1)}, 'chestPortAt': [712.4, -393.2, 98.2]})}
INFO['options'] = {'applied': sorted(OPT), 'meaning': {'p9A': 'the hung suit of p8A remade as draped cloth: shoulders over the rest pad, cinched by the strap, folds above it, pleats below, two sleeves, two trouser strands', 'p8A': 'port side, version A: junction post with a recessed handhold, open door-side corner of the suit bay, rest on a stem, hung suit','r1A': 'rack frame in the lining colour (zone liner instead of console)', 'r2A': 'hammer head taller with a big square face and a swept pick; scoop with a deeper dish and a round nose', 'l6A': 'helmet keeper: body and nose in the metal of the neck ring (zone ring), only the paddle stays yellow (zone rail)', 'l7A': 'helmet keeper moved %.0f degrees from the front (+Y) towards the bulkhead side (-X) and rebuilt as ring sectors that follow the neck ring' % LAZ}, 'keeperRevision2': KEEP}
INFO['colourRoles'] = {'liner': 'locker skin and lip' + (', rack frame (spine, flanges, arms, fork, clips, boot, tray walls)' if 'r1A' in OPT else ''), 'liner_tech': 'tub and niche', 'probe': 'helmet dome', 'screen': 'visor', 'ring': 'neck ring, keepers' + (', body of the helmet keeper' if 'l6A' in OPT else ''), 'gasket': 'soft seats, collar, visor rim, tray floors', 'console': 'cradle' if 'r1A' in OPT else 'cradle, rack frame', 'alloy': 'feet, dust tray, yoke, staples, hammer head, scoop blade',
                       'bunk': 'shoulder rest', 'seat': 'strap', 'rail': 'what a gloved hand takes hold of: grips, latch, keeper tabs, buckle tab, tray notch'}
json.dump({'schema': 'tl26-batch05-group/1', 'variant': VAR, 'frame': 'UE cm, +X forward, +Y starboard, +Z up, deck Z 0', 'reissue': REISSUE, 'trianglesByGroup': grp, **INFO}, open(os.path.join(WORK, 'data', 'group.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('G5_LAYOUT', VAR, 'new faces', len(new), 'IC', REISSUE[IC]['trianglesBase'], '->', REISSUE[IC]['triangles'], 'ship', tri(np.r_[n0[keep], [len(f_['pts']) for f_ in new]])); print(grp)
