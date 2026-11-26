# ART-SHIP-TL26 TL26-BATCH-03 group 2 (Claude): the glovebox of the prep room, version A "folded shell" (chosen by the user). Items 05 shell,
# 06 viewing window in a rebate, 07 two through glove ports with hanging sleeves, 08 side service opening with a sliding door, latch and work tray.
# Base = group 3 of this batch. Every 'prep_glovebox*' piece of batch 02 and its glass pane are dropped and rebuilt inside the batch 02 envelope
# (X 596.6..646, Y 341.2..418, Z 90..148): same 63 degree window slope, same glove port centres, service opening on the same (-Y) side.
# Usage: python s2_layout.py <staging-p0 dir> <base pieces.npz> <base data dir (placements.json, collision-proposal.json)> <work dir>
import sys, os, json, math, copy
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
from b2_shape import F, box, cyl, ring, annulus, cone, tube, bolt, prism, X, Y, Z
from b3_common import *
P0, BASE, BASED, WORK = sys.argv[1:5]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); jl = lambda p: json.load(open(p, encoding='utf-8'))
D = np.load(BASE); part0 = D['part'].astype(str); piece0 = D['piece'].astype(str); OLDGB = sorted(set(piece0[(part0 == IS) & np.char.startswith(piece0, 'prep_glovebox')].tolist()))
DROP = {IS: OLDGB, GLS: ['pane_glovebox'], P_GD: None, P_GL: None, P_GT: None}; INFO = {}; PG = 'prep_glovebox'
Q = lambda part, piece, zone, pts, hint: F(part, piece, zone, pts, hint)
# ---------------------------------------------------------------- frame of the box
Y0, Y1, T = 347.5, 415.5, 1.0; FX, XBK, ZS, ZTOP, SHC = 598.0, 646.0, 112.0, 148.0, 6.0; ZSH = ZTOP - SHC; YM = (Y0 + Y1) / 2      # body between Y0 and Y1; sheet 1 cm
US = np.array([18.0, 0.0, 36.0]) / math.hypot(18.0, 36.0); NS = np.array([-36.0, 0.0, 18.0]) / math.hypot(18.0, 36.0); SL = math.hypot(18.0, 36.0)       # up the window slope; outward normal
xs = lambda z: FX + (z - ZS) / 2.0; O3 = np.array([FX, 0.0, ZS])
sp = lambda y, s, n=0.0: O3 + np.array([0.0, y, 0.0]) + s * US + n * NS                          # point on / off the slope plane
sn = lambda z, n: (z - ZS - n * NS[2]) / US[2]                                                    # s of the point at height z on the plane at depth n
ZI = ZSH - (math.sqrt(2) - 1) * T; YI = SHC + (math.sqrt(2) - 1) * T                              # inner shoulder corners: (Y0 + T, ZI) and (Y0 + YI, ZTOP - T)
OUTL = [(Y0, ZSH), (Y0 + SHC, ZTOP), (Y1 - SHC, ZTOP), (Y1, ZSH)]; INL = [(Y0 + T, ZI), (Y0 + YI, ZTOP - T), (Y1 - YI, ZTOP - T), (Y1 - T, ZI)]
# ================================================================== 05 the shell: one sheet over both sides, both shoulders and the top; back sheet; bottom edges folded out
HX0, HX1, HZ1, FLR = 605.0, 637.0, 113.0, 90.5                    # service opening in the -Y side; chamber floor
A_, B_, C_, D_, E_, F_, G_, H_, I_ = (FX, 90.0), (HX0, 90.0), (HX0, HZ1), (HX1, HZ1), (HX1, 90.0), (XBK, 90.0), (XBK, ZSH), (xs(ZSH), ZSH), (FX, ZS)
side = lambda yy, pts: [(p[0], yy, p[1]) for p in pts]
for poly in ([A_, B_, C_, I_], [I_, C_, H_], [C_, D_, G_, H_], [D_, E_, F_, G_]): Q(IS, PG + '_body', 'liner_prep', side(Y0, poly), -Y)             # -Y side with the service opening
Q(IS, PG + '_body', 'liner_prep', side(Y1, [A_, F_, G_, H_, I_]), Y)
for (ya, za), (yb, zb), hint in ((OUTL[0], OUTL[1], (0, -1, 1)), (OUTL[1], OUTL[2], (0, 0, 1)), (OUTL[2], OUTL[3], (0, 1, 1))): Q(IS, PG + '_body', 'liner_prep', [(xs(za), ya, za), (XBK, ya, za), (XBK, yb, zb), (xs(zb), yb, zb)], hint)
Q(IS, PG + '_back', 'liner_prep', [(XBK, Y0, 90.0), (XBK, Y1, 90.0), (XBK, *OUTL[3]), (XBK, *OUTL[2]), (XBK, *OUTL[1]), (XBK, *OUTL[0])], X)
# sheet edge at the front: on the plane of the front band (X 598) and on the slope plane
for ya, yb in ((Y0, Y0 + T), (Y1 - T, Y1)): Q(IS, PG + '_rim', 'liner_prep', [(FX, ya, 90.0), (FX, yb, 90.0), (FX, yb, ZS), (FX, ya, ZS)], -X)
RO = [(Y0, ZS)] + OUTL + [(Y1, ZS)]; RI = [(Y0 + T, ZS)] + INL + [(Y1 - T, ZS)]; p3 = lambda yz: np.array([xs(yz[1]), yz[0], yz[1]])
for k in range(5): Q(IS, PG + '_rim', 'liner_prep', [p3(RO[k]), p3(RO[k + 1]), p3(RI[k + 1]), p3(RI[k])], NS)
# inside faces of the sheet (the first 1.2 cm behind the edge is the reveal in front of the recessed front panel), chamber floor
XI = XBK - T; Ai, Bi, Ci, Di, Ei, Fi, Gi, Hi, Ii = (FX, FLR), (HX0, FLR), (HX0, HZ1), (HX1, HZ1), (HX1, FLR), (XI, FLR), (XI, ZI), (xs(ZI), ZI), (FX, ZS)
for poly in ([Ai, Bi, Ci, Ii], [Ii, Ci, Hi], [Ci, Di, Gi, Hi], [Di, Ei, Fi, Gi]): Q(IS, PG + '_chamber', 'ceramic', side(Y0 + T, poly), Y)
Q(IS, PG + '_chamber', 'ceramic', side(Y1 - T, [Ai, Fi, Gi, Hi, Ii]), -Y)
for (ya, za), (yb, zb), hint in ((INL[0], INL[1], (0, 1, -1)), (INL[1], INL[2], (0, 0, -1)), (INL[2], INL[3], (0, -1, -1))): Q(IS, PG + '_chamber', 'ceramic', [(xs(za), ya, za), (XI, ya, za), (XI, yb, zb), (xs(zb), yb, zb)], hint)
Q(IS, PG + '_chamber', 'ceramic', [(XI, Y0 + T, FLR), (XI, Y1 - T, FLR), (XI, *INL[3]), (XI, *INL[2]), (XI, *INL[1]), (XI, *INL[0])], -X)
Q(IS, PG + '_floor', 'alloy', [(600.0, Y0 + T, FLR), (XI, Y0 + T, FLR), (XI, Y1 - T, FLR), (600.0, Y1 - T, FLR)], Z)
for xx, hint in ((HX0, X), (HX1, -X)): Q(IS, PG + '_opening', 'liner_prep', [(xx, Y0, FLR), (xx, Y0 + T, FLR), (xx, Y0 + T, HZ1), (xx, Y0, HZ1)], hint)                # reveal of the service opening: the sheet thickness
Q(IS, PG + '_opening', 'liner_prep', [(HX0, Y0, HZ1), (HX1, Y0, HZ1), (HX1, Y0 + T, HZ1), (HX0, Y0 + T, HZ1)], -Z)
# bottom edges folded outwards on to the bench, bolted
FLG, FLH = 2.5, 0.5
def flange(x0, x1, y0, y1, omit, bolts):
    box(IS, PG + '_flange', 'liner_prep', (x0, y0, 90.0), (x1, y1, 90.0 + FLH), omit=('-z',) + omit)
    for bx_, by_ in bolts: bolt(IS, PG + '_flange_bolt', (bx_, by_, 90.0 + FLH), Z, 0.8, 0.5)
flange(FX, XBK, Y1, Y1 + FLG, ('-y',), [(604.0, Y1 + 1.3), (622.0, Y1 + 1.3), (640.0, Y1 + 1.3)])
flange(FX, 602.2, Y0 - FLG, Y0, ('+y',), [(600.1, Y0 - 1.3)]); flange(639.8, XBK, Y0 - FLG, Y0, ('+y',), [(642.9, Y0 - 1.3)])
# ================================================================== front panel: one sheet, 1.2 cm behind the edge of the shell - band with the two glove ports, folded into the window surround
REC, PT = 1.2, 0.8; BX0, BX1 = FX + REC, FX + REC + PT; SF = (BX0 - FX - (-REC) * NS[0]) / US[0]; ZF = float(sp(0, SF, -REC)[2]); SFB = (BX1 - FX - (-REC - PT) * NS[0]) / US[0]; ZFB = float(sp(0, SFB, -REC - PT)[2])
GP = [(363.5, 101.0), (399.5, 101.0)]; RHOLE = 8.4
for xx, zt, ref_x, pc in ((BX0, ZF, 650.0, PG + '_band'), (BX1, ZFB, 550.0, PG + '_band_back')):
    for (ya, yb), (yc, zc) in zip(((Y0 + T, YM), (YM, Y1 - T)), GP):
        G.zipper(IS, pc, 'liner_prep', [(xx, ya, 90.0), (xx, yb, 90.0), (xx, yb, zt), (xx, ya, zt)], ring((xx, yc, zc), X, RHOLE, 16), (ref_x, (ya + yb) / 2, 101.0), True)
flange(FX - 1.2, BX0, Y0 + T, Y1 - T, ('+x',), [(FX - 0.1, 355.0), (FX - 0.1, YM), (FX - 0.1, 408.0)])
# ================================================================== 06 window: surround, rebate, ledge, gasket, pane, press frame
S142 = (ZSH - ZS) / US[2]; KSH = (SL - S142) / SHC; RC = 8.0
def loop(m, n):
    """outline of the window stack at margin m from the outside of the shell (lower corners rounded about fixed centres, upper corners cut like the shoulders), on the plane at depth n"""
    r = RC - m; pts = [(Y0 + RC + r * math.cos(math.radians(a)), RC + r * math.sin(math.radians(a))) for a in (180, 210, 240, 270)] + [(Y1 - RC + r * math.cos(math.radians(a)), RC + r * math.sin(math.radians(a))) for a in (270, 300, 330, 360)]
    sc = S142 + KSH * m - 1.5 * m; yc_ = SHC + 0.5 * m / KSH; s1 = SL - m; pts += [(Y1 - m, sc), (Y1 - yc_, s1), (Y0 + yc_, s1), (Y0 + m, sc)]; return [sp(y, s, n) for y, s in pts]
WC = sp(YM, SL / 2, 0.0)
def band(piece, zone, m0, n0, m1, n1, hint_sign, part=IS):
    """ring of 12 quads between two outlines; hint_sign +1: faces see the outside (along NS), -1: the chamber; 'in' / 'out': faces see the window centre / away from it"""
    a, b = loop(m0, n0), loop(m1, n1)
    for k in range(12):
        q = [a[k], a[(k + 1) % 12], b[(k + 1) % 12], b[k]]; mid = np.mean(q, 0); c = WC + ((mid - O3) @ NS) * NS
        Q(part, piece, zone, q, NS * hint_sign if hint_sign in (1, -1) else ((c - mid) if hint_sign == 'in' else (mid - c)))
M_REB, M_GAS0, M_GLS, M_PF0, M_PF1, M_GAS1, M_DAY = 2.0, 2.2, 2.3, 2.1, 3.7, 4.2, 4.4; N_SUR, N_LED, N_GAS, N_GLS, N_PF0, N_PF1 = -REC, -2.2, -1.95, -1.8, -1.65, -0.9; RBT = 0.4      # margins from the outside of the shell; depths behind its front edge; sheet of the rebate step
def hexn(n, s_bottom): return [sp(Y0 + T, s_bottom, n), sp(Y1 - T, s_bottom, n), sp(INL[3][0], sn(INL[3][1], n), n), sp(INL[2][0], sn(INL[2][1], n), n), sp(INL[1][0], sn(INL[1][1], n), n), sp(INL[0][0], sn(INL[0][1], n), n)]
G.zipper(IS, PG + '_surround', 'liner_prep', hexn(N_SUR, SF), loop(M_REB, N_SUR), WC - 60.0 * NS, True)                                    # painted sheet round the window, seen from outside
G.zipper(IS, PG + '_surround_back', 'ceramic', hexn(N_SUR - PT, SFB), loop(M_REB - RBT, N_SUR - PT), WC + 60.0 * NS, True)
band(PG + '_rebate', 'liner_prep', M_REB, N_SUR, M_REB, N_LED, 'in'); band(PG + '_rebate', 'liner_prep', M_REB, N_LED, M_DAY, N_LED, 1); band(PG + '_rebate', 'liner_prep', M_DAY, N_LED, M_DAY, N_LED - 0.4, 'in')        # wall of the rebate, its ledge, edge of the ledge
band(PG + '_surround_back', 'ceramic', M_REB - RBT, N_SUR - PT, M_REB - RBT, N_LED - 0.4, 'out'); band(PG + '_surround_back', 'ceramic', M_REB - RBT, N_LED - 0.4, M_DAY, N_LED - 0.4, -1)      # the rebate step seen from the chamber
band(PG + '_window_seal', 'gasket', M_GAS0, N_LED, M_GAS0, N_GAS, 'out'); band(PG + '_window_seal', 'gasket', M_GAS0, N_GAS, M_GAS1, N_GAS, 1); band(PG + '_window_seal', 'gasket', M_GAS1, N_GAS, M_GAS1, N_LED, 'in')    # gasket lying on the ledge
G.fan(GLS, 'pane_glovebox', 'glass', loop(M_GLS, N_GLS), WC - 60.0 * NS, True, centre=sp(YM, SL / 2, N_GLS))
band(PG + '_window_press', 'ring', M_PF0, N_PF0, M_PF0, N_PF1, 'out'); band(PG + '_window_press', 'ring', M_PF0, N_PF1, M_PF1, N_PF1, 1); band(PG + '_window_press', 'ring', M_PF1, N_PF1, M_PF1, N_PF0, 'in')            # press frame on the edge of the pane
MB = (M_PF0 + M_PF1) / 2; PB = [(Y0 + 14.0, MB), (YM, MB), (Y1 - 14.0, MB), (Y0 + MB, 14.0), (Y0 + MB, 25.0), (Y1 - MB, 14.0), (Y1 - MB, 25.0), (Y0 + 16.0, SL - MB), (YM, SL - MB), (Y1 - 16.0, SL - MB)]
for y_, s_ in PB: bolt(IS, PG + '_window_bolt', sp(y_, s_, N_PF1), NS, 0.6, 0.35)
# ================================================================== 07 glove ports: sleeve through the panel, cuff rolled over its mouth, press ring, hollow glove sleeve hanging into the chamber
XM, XPR, R_SL_O, R_SL_I, R_CUFF, R_PR = 597.1, 597.9, 8.4, 7.6, 8.85, 9.9; STN = [(600.0, 101.0, 7.1), (601.8, 100.83, 6.7), (603.4, 100.72, 6.95), (605.2, 100.5, 6.4), (607.0, 100.3, 6.55), (609.3, 100.03, 5.85), (611.2, 99.8, 5.95), (613.4, 99.55, 5.2), (616.2, 99.28, 4.95), (619.0, 99.0, 4.4)]; WALL = 0.25; GSEG = 16; HAND = ((618.4, 98.9, 3.6, 1.9), (633.0, 96.8, 4.6, 1.2))
for yc, zc in GP:
    c_ = lambda x: (x, yc, zc)
    tube(IS, PG + '_port_sleeve_rnd', 'alloy', c_(597.6), c_(601.2), R_SL_O, R_SL_I, 16)
    cone(IS, PG + '_port_press_rnd', 'ring', c_(XPR), R_PR, c_(BX0), R_PR, 16); annulus(IS, PG + '_port_press_rnd', 'ring', c_(XPR), X, R_CUFF + 0.05, R_PR, 16, -X); cone(IS, PG + '_port_press_rnd', 'ring', c_(XPR), R_CUFF + 0.05, c_(BX0), R_CUFF + 0.05, 16, inward=True)
    cone(IS, PG + '_cuff_rnd', 'gasket', c_(XM), R_CUFF, c_(XPR + 0.1), R_CUFF, 16); annulus(IS, PG + '_cuff_rnd', 'gasket', c_(XM), X, STN[0][2] - WALL, R_CUFF, 16, -X)             # cuff bead rolled over the mouth of the sleeve
    inner = [(XM, zc, STN[0][2] - WALL)] + [(x, z, r - WALL) for x, z, r in STN[:-1]] + [(STN[-1][0] - WALL, STN[-1][1], STN[-1][2] - WALL)]; outer = STN
    def rings(st):
        out = []
        for k, (x, z, r) in enumerate(st):
            a = st[max(k - 1, 0)]; b = st[min(k + 1, len(st) - 1)]; ax = X if k == 0 else np.array([b[0] - a[0], 0.0, b[1] - a[1]]); out.append(ring((x, yc, z), ax, r, GSEG))
        return out
    for st, pc, sgn in ((outer, PG + '_glove_rnd', 1.0), (inner, PG + '_glove_in_rnd', -1.0)):
        R_ = rings(st)
        for k in range(len(st) - 1):
            cmid = np.array([(st[k][0] + st[k + 1][0]) / 2, yc, (st[k][1] + st[k + 1][1]) / 2])
            for j in range(GSEG): q = [R_[k][j], R_[k][(j + 1) % GSEG], R_[k + 1][(j + 1) % GSEG], R_[k + 1][j]]; Q(IS, pc, 'gasket', q, sgn * (np.mean(q, 0) - cmid))
        wc_ = np.array([st[-1][0], yc, st[-1][1]]); G.fan(IS, pc, 'gasket', R_[-1], wc_ - sgn * np.array([8.0, 0, 0]), True, centre=wc_)          # the sleeve is closed at the wrist (outer skin: seen from the chamber; inner skin: seen from the mouth)
    sg = 1.0 if yc < YM else -1.0                                   # thumb towards the middle of the chamber
    P8 = [np.array([x, yc + b * hw, z + c * ht]) for x, z, hw, ht in HAND for b in (-1, 1) for c in (-1, 1)]; G.hexa(IS, PG + '_glove_hand', 'gasket', P8)
    box(IS, PG + '_glove_hand', 'gasket', (622.0, min(yc + sg * 3.4, yc + sg * 6.4), 97.0), (628.5, max(yc + sg * 3.4, yc + sg * 6.4), 98.8))
# ================================================================== 08 service opening on the -Y side: gasket frame, two guides, keeper, landing shelf and tray guides (static)
DX0, DX1, DZ0, DZ1, DYO, DYS, DYR = 603.8, 638.2, 90.7, 114.2, 345.9, 346.5, 347.15            # door: X and Z extent, outer face, back of the skin, end of the return edges
for x0_, x1_ in ((604.0, HX0), (HX1, 638.0)): box(IS, PG + '_door_seal', 'gasket', (x0_, 347.2, FLR), (x1_, Y0, HZ1 + 1.0), omit=('+y',))
box(IS, PG + '_door_seal', 'gasket', (HX0, 347.2, HZ1), (HX1, Y0, HZ1 + 1.0), omit=('+y', '-x', '+x'))
GZ1 = 138.0
for leg, lip in (((602.4, 603.4), (603.4, 604.6)), ((638.6, 639.6), (637.4, 638.6))):        # two channel guides: a leg on the wall and a lip over the edge of the door
    box(IS, PG + '_door_guide', 'alloy', (leg[0], 345.3, 90.0), (leg[1], Y0, GZ1), omit=('+y', '-z')); box(IS, PG + '_door_guide', 'alloy', (lip[0], 345.3, 90.0), (lip[1], 345.7, GZ1), omit=(('-x', '-z') if lip[0] > leg[0] else ('+x', '-z')))
KZ = ((92.9, 93.6), (95.9, 96.6))
for z0_, z1_ in KZ: box(IS, PG + '_door_keeper', 'ring', (600.6, 344.5, z0_), (602.2, Y0, z1_), omit=('+y',))
SHY0 = 324.0
Q(IS, PG + '_shelf', 'alloy', [(HX0, SHY0, FLR), (HX1, SHY0, FLR), (HX1, Y0 + T, FLR), (HX0, Y0 + T, FLR)], Z); box(IS, PG + '_shelf', 'alloy', (HX0, SHY0, 90.0), (HX1, Y0, FLR), omit=('-z', '+z', '+y'))
TGX = ((606.2, 606.8), (635.2, 635.8))
for x0_, x1_ in TGX:
    box(IS, PG + '_tray_guide', 'graphite', (x0_, SHY0 + 0.5, FLR), (x1_, 345.0, FLR + 0.6), omit=('-z',)); box(IS, PG + '_tray_guide', 'graphite', (x0_, Y0 + T, FLR), (x1_, 406.0, FLR + 0.6), omit=('-z',))
# door (own part, authored closed): skin, return edges all round, pull handle, the two rails of the latch
box(P_GD, 'hatch_skin', 'alloy', (DX0, DYO, DZ0), (DX1, DYS, DZ1))
for x0_ in (DX0, DX1 - 0.6): box(P_GD, 'hatch_return', 'alloy', (x0_, DYS, DZ0), (x0_ + 0.6, DYR, DZ1), omit=('-y',))
for z0_ in (DZ0, DZ1 - 0.6): box(P_GD, 'hatch_return', 'alloy', (DX0 + 0.6, DYS, z0_), (DX1 - 0.6, DYR, z0_ + 0.6), omit=('-y', '-x', '+x'))
HBY = (341.9, 343.1)
for x0_ in (615.0, 625.8): box(P_GD, 'hatch_grip_post', 'rail', (x0_, HBY[1], 100.5), (x0_ + 1.2, DYO, 101.5), omit=('-y', '+y'))
box(P_GD, 'hatch_grip', 'rail', (615.0, HBY[0], 100.4), (627.0, HBY[1], 101.6))
for z0_, z1_ in ((93.0, 93.8), (95.7, 96.5)): box(P_GD, 'hatch_latch_rail', 'alloy', (604.8, 344.5, z0_), (609.6, DYO, z1_), omit=('+y',))
# latch (own part, authored locked): tongue between the two keeper prongs, yellow thumb piece
box(P_GL, 'latch_tongue', 'ring', (600.9, 344.7, 93.9), (608.6, 345.2, 95.6)); box(P_GL, 'latch_thumb', 'rail', (606.4, 343.5, 94.1), (607.6, 344.7, 95.4), omit=('+y',))
# work tray (own part, authored inside): floor on two skids, rim all round, orange pad, grip bar with room under it at the door end
TX0, TX1, TY0, TY1 = 607.2, 634.8, 352.5, 404.5; TZ0, TZ1, TZR = 90.9, 91.3, 92.5; PADC = (626.0, 381.5); PADR, PADZ = 7.5, 94.0     # the rest stands at the back of the tray, as high as the batch 02 pad, so that it shows over the lower rail of the window
for x0_ in (608.0, 633.0): box(P_GT, 'tray_skid', 'graphite', (x0_, TY0 + 1.0, FLR + 0.05), (x0_ + 1.0, TY1 - 1.0, TZ0), omit=('+z',))
Q(P_GT, 'tray_bottom', 'alloy', [(TX0, TY0, TZ0), (TX1, TY0, TZ0), (TX1, TY1, TZ0), (TX0, TY1, TZ0)], -Z)
Q(P_GT, 'tray_floor', 'alloy', [(TX0 + 0.6, TY0 + 0.6, TZ1), (TX1 - 0.6, TY0 + 0.6, TZ1), (TX1 - 0.6, TY1 - 0.6, TZ1), (TX0 + 0.6, TY1 - 0.6, TZ1)], Z)
O4 = [(TX0, TY0), (TX1, TY0), (TX1, TY1), (TX0, TY1)]; I4 = [(TX0 + 0.6, TY0 + 0.6), (TX1 - 0.6, TY0 + 0.6), (TX1 - 0.6, TY1 - 0.6), (TX0 + 0.6, TY1 - 0.6)]; tc = np.array([(TX0 + TX1) / 2, (TY0 + TY1) / 2, 0.0])
for k in range(4):
    a, b = O4[k], O4[(k + 1) % 4]; m_ = np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.0]); Q(P_GT, 'tray_rim', 'alloy', [(*a, TZ0), (*b, TZ0), (*b, TZR), (*a, TZR)], m_ - tc)
    c, d = I4[k], I4[(k + 1) % 4]; m_ = np.array([(c[0] + d[0]) / 2, (c[1] + d[1]) / 2, 0.0]); Q(P_GT, 'tray_rim', 'alloy', [(*c, TZ1), (*d, TZ1), (*d, TZR), (*c, TZR)], tc - m_)
    Q(P_GT, 'tray_rim', 'alloy', [(*a, TZR), (*b, TZR), (*d, TZR), (*c, TZR)], Z)
cyl(P_GT, 'tray_rest_rnd', 'accent', (*PADC, TZ1), (*PADC, PADZ), PADR, 20, (False, True))
GBZ = (95.0, 96.2)
for x0_ in (613.0, 627.8): box(P_GT, 'tray_grip_post', 'rail', (x0_, TY0, TZR), (x0_ + 1.2, TY0 + 0.6, GBZ[0]), omit=('-z', '+z'))
box(P_GT, 'tray_grip', 'rail', (613.0, TY0 - 0.2, GBZ[0]), (629.0, TY0 + 1.0, GBZ[1]))
INFO['glovebox'] = {'version': 'A - folded shell (chosen by the user 2026-11-25)', 'envelopeUECm': {'min': [596.8, HBY[0], 90.0], 'max': [XBK, Y1 + FLG, ZTOP]}, 'batch02Box': {'min': [596.6, 341.2, 90.0], 'max': [646.0, 418.0, 148.0]},
                    'shell': {'bodyY': [Y0, Y1], 'sheetCm': T, 'what': 'one sheet over the -Y side, a 45 degree shoulder, the top, the other shoulder and the +Y side; back sheet; the bottom edges fold 2.5 cm outwards on to the bench and are bolted (3 + 1 + 1 bolts)', 'shoulderCm': SHC,
                              'frontEdge': 'the sheet edge shows all round the front: 1 cm wide, the front panel sits 1.2 cm behind it', 'windowSlopeDeg': round(math.degrees(math.atan2(36.0, 18.0)), 1)},
                    'frontPanel': {'recessCm': REC, 'sheetCm': PT, 'bandX': [BX0, BX1], 'foldZ': round(ZF, 2), 'what': 'one sheet: vertical band with the two glove ports, folded into the sloped surround of the window; its bottom edge folds 2.4 cm forwards on to the bench (3 bolts)'},
                    'window': {'order from outside': ['press frame (bright), bolted: margin %.1f..%.1f cm, %.2f cm thick' % (M_PF0, M_PF1, N_PF1 - N_PF0), 'pane: margin %.1f cm, single sheet at depth %.2f cm' % (M_GLS, -N_GLS), 'gasket (dark) on the ledge: margin %.1f..%.1f cm, %.2f cm thick' % (M_GAS0, M_GAS1, N_GAS - N_LED),
                                                      'ledge of the rebate: margin %.1f..%.1f cm at depth %.1f cm' % (M_REB, M_DAY, -N_LED), 'daylight opening: margin %.1f cm' % M_DAY], 'checkMarginsCm': {'pressFrame': MB, 'gasketUnderPane': (M_PF1 + M_GAS1) / 2, 'ledge': (M_GAS1 + M_DAY) / 2, 'open': M_DAY + 3.0},
                               'rebateDepthCm': round(N_SUR - N_LED, 2), 'surroundRecessCm': REC, 'daylightCm': [round(Y1 - Y0 - 2 * M_DAY, 1), round(SL - 2 * M_DAY, 1)], 'lowerCornerRadiiCm': {'rebate': RC - M_REB, 'daylight': RC - M_DAY}, 'upperCorners': 'cut parallel to the shoulders of the shell', 'pressFrameBolts': len(PB),
                               'pane': 'pane_glovebox in SM_TL26_Glass (installed two-sided glass slot), 12 corners'},
                    'glovePorts': {'centresUECm': [[BX0, y, z] for y, z in GP], 'spacingCm': GP[1][0] - GP[0][0], 'clearRadiusCm': STN[0][2] - WALL, 'sleeve': {'radiiCm': [R_SL_I, R_SL_O], 'x': [597.6, 601.2]}, 'cuffBead': {'radiusCm': R_CUFF, 'x': [XM, XPR + 0.1]}, 'pressRing': {'radiiCm': [R_CUFF + 0.05, R_PR], 'x': [XPR, BX0]},
                                   'glove': {'wallCm': WALL, 'stations x, z, r': STN, 'dropOfCentreLineCm': round(GP[0][1] - STN[-1][1], 2), 'dropAtFingerTipsCm': round(GP[0][1] - HAND[1][1], 2), 'hand': 'mitten 14.6 cm long behind the wrist, thumb towards the middle of the chamber', 'note': 'hollow from the mouth to the wrist, closed at the wrist: outer and inner skin; each glove hangs from its own port on the front'}},
                    'serviceOpening': {'side': '-Y (towards the landing tray), as batch 02', 'openingUECm': {'x': [HX0, HX1], 'z': [FLR, HZ1]}, 'sheetRevealCm': T, 'seal': 'dark gasket frame round the opening under the return edges of the door',
                                       'door': {'part': P_GD, 'x': [DX0, DX1], 'z': [DZ0, DZ1], 'skinCm': DYS - DYO, 'returnEdgesCm': round(DYR - DYS, 2), 'slidesUpCm': GB_DOOR_UP, 'guides': 'two channels on the wall (leg + lip over the door edge) up to Z 138', 'handle': {'barY': list(HBY), 'roomBehindBarCm': round(DYO - HBY[1], 2), 'lengthCm': 12.0}},
                                       'latch': {'part': P_GL, 'tongueZ': [93.9, 95.6], 'keeperProngsZ': [list(k) for k in KZ], 'drawsBackCm': GB_LATCH_BACK, 'thumbPiece': 'yellow, on the tongue, between the two rails on the door'},
                                       'tray': {'part': P_GT, 'min': [TX0, TY0, FLR + 0.05], 'max': [TX1, TY1, GBZ[1]], 'rimTopZ': TZR, 'rest': {'centreUECm': [*PADC, PADZ], 'diameterCm': 2 * PADR, 'heightOverTrayFloorCm': round(PADZ - TZ1, 2), 'note': 'top at Z 94 like the batch 02 pad; it passes 0.6 cm under the hanging gloves when the tray is drawn'}, 'grip': {'barZ': list(GBZ), 'roomUnderBarCm': GBZ[0] - TZR, 'lengthCm': 16.0}, 'drawnOutCm': GB_TRAY_DRAW,
                                                'path': 'on two skids between two guide strips, through the opening on to a landing shelf on the bench (Y 324..348.5)', 'underside': 'closed bottom, two skids'}},
                    'colourRoles': {'accent': 'rest for the sample on the tray', 'rail': 'door handle, thumb piece of the latch, grip bar of the tray', 'ring': 'press frame of the window, press rings of the ports, latch tongue and keeper', 'gasket': 'window gasket, cuffs, gloves, door seal'}}
# ================================================================== merge
n0 = D['n']; off = np.r_[0, np.cumsum(n0)]; drop = np.zeros(len(n0), bool)
for p, names in DROP.items():
    if names: assert set(names) <= set(piece0[part0 == p]), (p, names); drop |= (part0 == p) & np.isin(piece0, names)
    elif names is None: assert not (part0 == p).any(), p
keep = np.flatnonzero(~drop); new = G.FACES; assert {f_['part'] for f_ in new} <= set(DROP), {f_['part'] for f_ in new} - set(DROP)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0[keep], [len(f_['pts']) for f_ in new]], pts=np.r_[np.concatenate([D['pts'][off[i]:off[i + 1]] for i in keep]), np.concatenate([f_['pts'] for f_ in new])],
                    part=np.r_[part0[keep], [f_['part'] for f_ in new]], piece=np.r_[piece0[keep], [f_['piece'] for f_ in new]], zone=np.r_[D['zone'].astype(str)[keep], [f_['zone'] for f_ in new]], isNew=np.r_[np.zeros(len(keep), bool), np.ones(len(new), bool)])
tri = lambda mask_n: int(sum(v - 2 for v in mask_n)); REISSUE = {}; BASEOF = {IS: 'candidate-b3-g3-read-and-archive', GLS: 'candidate-b2-g1-sample-path'}
for p in DROP:
    nf = [f_ for f_ in new if f_['part'] == p]; REISSUE[p] = {'base': BASEOF.get(p, 'new part'), 'droppedPieces': 'new part' if DROP[p] is None else DROP[p], 'droppedFaces': int((drop & (part0 == p)).sum()), 'newFaces': len(nf),
                                                             'newPieces': sorted({f_['piece'] for f_ in nf}), 'trianglesBase': tri(n0[part0 == p]), 'triangles': tri(n0[(part0 == p) & ~drop]) + tri([len(f_['pts']) for f_ in nf])}
PL = jl(os.path.join(BASED, 'placements.json')); I4_ = np.eye(4); UP = trans((0, 0, GB_DOOR_UP)); BACK = trans((GB_LATCH_BACK, 0, 0)); DRAW_ = trans((0, -GB_TRAY_DRAW, 0))
ST = {'glovebox_latch_back': {P_GL: BACK}, 'glovebox_door_up': {P_GD: UP, P_GL: UP @ BACK}, 'glovebox_tray_drawn': {P_GD: UP, P_GL: UP @ BACK, P_GT: DRAW_},
      'author_glovebox_tray_lifted': {P_GD: UP, P_GL: UP @ BACK, P_GT: trans((0, -GB_TRAY_DRAW - 6.0, 16.0))}}
PL['states'].update({k: {p: ml(M) for p, M in v.items()} for k, v in ST.items()})
PL['mechanisms'] += [{'id': 'glovebox_latch', 'part': P_GL, 'type': 'slide', 'alongUE': [1, 0, 0], 'travelCm': GB_LATCH_BACK, 'states': {'t0': ml(I4_), 'back': ml(BACK), 't1': ml(UP @ BACK)}, 'order': 'draw the tongue back out of the keeper, then it rides on the door'},
                     {'id': 'glovebox_door', 'part': P_GD, 'type': 'slide', 'alongUE': [0, 0, 1], 'travelCm': GB_DOOR_UP, 'states': {'t0': ml(I4_), 't1': ml(UP)}, 'needs': 'glovebox_latch back'},
                     {'id': 'glovebox_tray', 'part': P_GT, 'type': 'slide', 'alongUE': [0, -1, 0], 'travelCm': GB_TRAY_DRAW, 'states': {'t0': ml(I4_), 't1': ml(DRAW_)}, 'needs': 'glovebox_door t1; the inner port door closed'}]
json.dump(PL, open(os.path.join(WORK, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
C = jl(os.path.join(BASED, 'collision-proposal.json')); C['revision'] = 'TL26-BATCH-03 group 2: as groups 1 and 3 (no box added or changed)'
json.dump(C, open(os.path.join(WORK, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-batch03-group/1', 'group': 2, 'items': ['05 glovebox shell, version A (folded shell)', '06 viewing window in a rebate', '07 two through glove ports with hanging sleeves', '08 side service opening, sliding door, latch and work tray'],
           'frame': 'UE cm, +X forward, +Y starboard, +Z up, deck Z 0', 'reissue': REISSUE, **INFO}, open(os.path.join(WORK, 'data', 'group.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('S2_LAYOUT new faces', len(new), 'dropped pieces', OLDGB); print({p: (v['trianglesBase'], v['triangles'], v['droppedFaces'], v['newFaces']) for p, v in REISSUE.items()}); print('ship', tri(np.r_[n0[keep], [len(f_['pts']) for f_ in new]]), 'fold Z', round(ZF, 3), round(ZFB, 3), 'SF', round(SF, 3))
