# ART-SHIP-TL26 TL26-BATCH-03 group 1 (Claude): retrieve and fix. Items 01 main sample, 02 control sample, 03 pull-out core carrier of the existing
# 18 cm canister (real bore, key notch, finger scallops), 04 bench cradle with two supports, press arm and swing-bolt latch.
# Base = the accepted batch 02 composite (candidate-b2-g3-exterior-works/data/pieces.npz). Named pieces are dropped, new faces appended (isNew).
# Colour roles as batch 02: 'accent' = what the sample touches, 'rail' = what a hand grips, 'ring' = bright index / locating metal.
# Usage: python s1_layout.py <staging-p0 dir> <base pieces.npz> <base collision-proposal.json> <work dir>
import sys, os, json, math, copy
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
from b2_shape import F, box, cyl, ring, annulus, cone, tube, bolt, prism, Frame, X, Y, Z
from b3_common import *
P0, BASE, BASEC, WORK = sys.argv[1:5]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); jl = lambda p: json.load(open(p, encoding='utf-8'))
DROP = {P_HD: ['sampler', 'canister', 'cartridge_grip', 'cartridge_grip_post'], IS: [], P_CART: None, P_CAR: None, P_SM: None, P_SC: None, P_ARM: None, P_LAT: None, P_KNB: None}; INFO = {}
h = Frame(HEAD0)
def hp(a, r, th): t = math.radians(th); return h.p(a, AX + r * math.sin(t), -r * math.cos(t))          # th from the handle side (up when stowed and on the cradle) towards +n
rad = lambda th: math.sin(math.radians(th)) * h.n - math.cos(math.radians(th)) * h.k; tan_ = lambda th: math.cos(math.radians(th)) * h.n + math.sin(math.radians(th)) * h.k
axp = lambda a: h.p(a, AX, 0)
# ================================================================== 03 cartridge: rod and handle as batch 02; canister with a real wall, bore, key notch and finger scallops
G.cyl(P_CART, 'sampler', 'alloy', axp(A_ROD0), axp(A_ROD1), R_ROD, 24)                                                                          # same radius and stations as batch 02, 24 sides instead of 12
h.box(P_CART, 'cartridge_grip', 'rail', (13.0, AX - 0.8, -12.3), (22.0, AX + 0.8, -10.7))
for a0 in (13.0, 20.6): h.box(P_CART, 'cartridge_grip_post', 'rail', (a0, AX - 0.7, -10.7), (a0 + 1.4, AX + 0.7, -6.3), omit=('-z', '+z'))
SEG = 48; TH = [360.0 / SEG * j for j in range(SEG)]; SCAL = set(range(10, 14)) | set(range(34, 38))      # scallops 75..105 and 255..285 deg; notch -7.5..7.5 deg
a_end = lambda j: A_NOTCH if j % SEG in (47, 0) else (A_SCAL if j % SEG in SCAL else A_TIP)
for j in range(SEG):
    t0, t1 = TH[j], TH[j] + 360.0 / SEG; m = (t0 + t1) / 2; ae = a_end(j); an = a_end(j + 1)
    F(P_CART, 'canister', 'accent', [hp(A_CAN0, R_CAN, t0), hp(A_CAN0, R_CAN, t1), hp(ae, R_CAN, t1), hp(ae, R_CAN, t0)], rad(m))
    F(P_CART, 'canister_bore', 'accent', [hp(A_FLOOR, R_BORE, t0), hp(A_FLOOR, R_BORE, t1), hp(ae, R_BORE, t1), hp(ae, R_BORE, t0)], -rad(m))
    F(P_CART, 'canister_rim', 'accent', [hp(ae, R_BORE, t0), hp(ae, R_BORE, t1), hp(ae, R_CAN, t1), hp(ae, R_CAN, t0)], h.x)
    if an != ae: lo, hi = min(ae, an), max(ae, an); F(P_CART, 'canister_rim', 'accent', [hp(lo, R_BORE, t1), hp(hi, R_BORE, t1), hp(hi, R_CAN, t1), hp(lo, R_CAN, t1)], (-1.0 if ae < an else 1.0) * tan_(t1))
G.fan(P_CART, 'canister', 'accent', [hp(A_CAN0, R_CAN, t) for t in TH], axp(40.0), True, centre=axp(A_CAN0)); G.fan(P_CART, 'canister_bore', 'accent', [hp(A_FLOOR, R_BORE, t) for t in TH], axp(40.0), False, centre=axp(A_FLOOR))
# carrier: trough under the core, end plate, front ring with the key and the two pull ears
for j in range(12, 36):
    t0, t1 = TH[j], TH[j] + 360.0 / SEG; m = (t0 + t1) / 2
    F(P_CAR, 'carrier_trough_rnd', 'accent', [hp(A_PLATE1, R_CAR_O, t0), hp(A_PLATE1, R_CAR_O, t1), hp(A_RING0, R_CAR_O, t1), hp(A_RING0, R_CAR_O, t0)], rad(m))
    F(P_CAR, 'carrier_trough_rnd', 'accent', [hp(A_PLATE1, R_CAR_I, t0), hp(A_PLATE1, R_CAR_I, t1), hp(A_RING0, R_CAR_I, t1), hp(A_RING0, R_CAR_I, t0)], -rad(m))
for t in (90.0, 270.0): F(P_CAR, 'carrier_trough_edge', 'accent', [hp(A_PLATE1, R_CAR_I, t), hp(A_RING0, R_CAR_I, t), hp(A_RING0, R_CAR_O, t), hp(A_PLATE1, R_CAR_O, t)], -h.k)
G.cyl(P_CAR, 'carrier_endplate_rnd', 'accent', axp(A_CAR0), axp(A_PLATE1), R_CAR_O, SEG); tube(P_CAR, 'carrier_ring_rnd', 'accent', axp(A_RING0), axp(A_CAR1), R_CAR_O, R_RING_I, SEG)
h.box(P_CAR, 'carrier_key', 'ring', (A_RING0 + 0.05, AX - 0.85, -8.85), (A_CAR1 - 0.05, AX + 0.85, -7.6), omit=('+z',))                     # locating key: sits in the notch at the handle side
h.box(P_CAR, 'carrier_ear', 'rail', (43.4, AX + 7.6, -1.5), (A_CAR1 - 0.05, AX + 8.85, 1.5), omit=('-y',)); h.box(P_CAR, 'carrier_ear', 'rail', (43.4, AX - 8.85, -1.5), (A_CAR1 - 0.05, AX - 7.6, 1.5), omit=('+y',))
h.box(P_CAR, 'carrier_index', 'ring', (A_PLATE1, AX - 0.6, -7.5), (A_PLATE1 + 0.25, AX + 0.6, -6.2), omit=('-x',))                           # index bar on the end plate: the handle side (above the core, which lies 0.7 cm low)
INFO['cartridge'] = {'part': P_CART, 'authoredPose': 'on the stowed probe head, exactly where batch 02 had the rod, the canister and the handle (SM_TL26_Probe_Head is reissued without them)',
                     'canister': {'outerRadiusCm': R_CAN, 'stationsA': [A_CAN0, A_TIP], 'boreRadiusCm': R_BORE, 'wallCm': R_CAN - R_BORE, 'backWallCm': round(A_FLOOR - A_CAN0, 2), 'boreDepthCm': round(A_TIP - A_FLOOR, 2), 'sides': SEG,
                                  'keyNotch': {'atDeg': 0, 'widthDeg': 15, 'widthCm': round(2 * R_BORE * math.sin(math.radians(7.5)), 2), 'depthCm': A_TIP - A_NOTCH}, 'fingerScallops': {'atDeg': [90, 270], 'widthDeg': 30, 'widthCm': round(2 * R_BORE * math.sin(math.radians(15)), 2), 'depthCm': A_TIP - A_SCAL},
                                  'tip': 'tip plane a = 45 and the axis as batch 02; the rim stands at the tip plane over 285 of 360 degrees'},
                     'carrier': {'part': P_CAR, 'troughRadiiCm': [R_CAR_I, R_CAR_O], 'radialClearanceInBoreCm': round(R_BORE - R_CAR_O, 2), 'stationsA': [A_CAR0, A_CAR1], 'endPlateCm': round(A_PLATE1 - A_CAR0, 2), 'frontRing': {'a': [A_RING0, A_CAR1], 'boreRadiusCm': R_RING_I, 'coreRadiusCm': R_CORE},
                                 'key': 'bright lug 1.7 x 0.8 cm on the ring at the handle side, in the notch (0.19 cm each side)', 'ears': 'two yellow lugs 3 x 1.2 cm on the ring at 90 and 270 degrees, each in a scallop',
                                 'fingerRoomBehindEarCm': {'alongAxis': round(43.4 - A_SCAL, 2), 'width': round(2 * R_BORE * math.sin(math.radians(15)), 2), 'radial': 'through the wall, 1.25 cm of ear to hook'}, 'coreRoomCm': round(A_RING0 - A_PLATE1, 2),
                                 'retention': 'the core (r 6.5) passes the ring bore (r 6.7) on the axis and then lies 0.7 cm lower in the trough, behind the lower part of the ring'}}
# ================================================================== 01 / 02 the two samples (authored in the archive cassette nests, cassette half out as batch 02 drew it)
PHI = [7.5 + 15.0 * i for i in range(24)]
def SP(Fm, sl, phi): t = math.radians(phi); return Fm[:3, 3] + sl * Fm[:3, 0] + R_CORE * (math.cos(t) * Fm[:3, 1] + math.sin(t) * Fm[:3, 2])
srad = lambda Fm, phi: math.cos(math.radians(phi)) * Fm[:3, 1] + math.sin(math.radians(phi)) * Fm[:3, 2]
HC, DIP, STEP, BAND = 4.7, 25.0, 0.6, 0.9; TD = math.tan(math.radians(DIP)); HM = lambda phi: HC - TD * R_CORE * math.cos(math.radians(phi))      # bedding plane: short on the u side
for i in range(24):                                              # three terraces on the fracture: rock above the band (i outside 7..15), the top of the light band (7..8, 14..15), rock under the band (9..13)
    p0, p1 = PHI[i], PHI[(i + 1) % 24]; m = (p0 + p1) / 2; mid = 7 <= i <= 15; low = 9 <= i <= 13; h0, h1 = HM(p0), HM(p1); t0, t1 = h0 - STEP, h1 - STEP; b0, b1 = t0 - BAND, t1 - BAND; assert min(b0, b1) > 0.1
    F(P_SM, 'core_main_arc_rnd', 'liner_tech', [SP(F_MAIN, 0, p0), SP(F_MAIN, 0, p1), SP(F_MAIN, b1, p1), SP(F_MAIN, b0, p0)], srad(F_MAIN, m))
    if not low: F(P_SM, 'core_main_band_rnd', 'ceramic', [SP(F_MAIN, b0, p0), SP(F_MAIN, b1, p1), SP(F_MAIN, t1, p1), SP(F_MAIN, t0, p0)], srad(F_MAIN, m))
    if not mid: F(P_SM, 'core_main_arc_rnd', 'liner_tech', [SP(F_MAIN, t0, p0), SP(F_MAIN, t1, p1), SP(F_MAIN, h1, p1), SP(F_MAIN, h0, p0)], srad(F_MAIN, m))
UP = [16, 17, 18, 19, 20, 21, 22, 23, 0, 1, 2, 3, 4, 5, 6, 7]; MID = [7, 8, 9, 14, 15, 16]; LO = list(range(9, 15)); hs = lambda i, d=0.0: SP(F_MAIN, HM(PHI[i]) - d, PHI[i])
F(P_SM, 'core_main_fracture', 'bulkhead', [hs(i) for i in UP], F_MAIN[:3, 0]); F(P_SM, 'core_main_fracture_band', 'ceramic', [hs(i, STEP) for i in MID], F_MAIN[:3, 0]); F(P_SM, 'core_main_fracture', 'bulkhead', [hs(i, STEP + BAND) for i in LO], F_MAIN[:3, 0])
F(P_SM, 'core_main_fracture', 'bulkhead', [hs(7, STEP), hs(16, STEP), hs(16), hs(7)], -F_MAIN[:3, 1]); F(P_SM, 'core_main_fracture_band', 'ceramic', [hs(9, STEP + BAND), hs(14, STEP + BAND), hs(14, STEP), hs(9, STEP)], -F_MAIN[:3, 1])
F(P_SM, 'core_main_end', 'liner_tech', [SP(F_MAIN, 0, p) for p in PHI], -F_MAIN[:3, 0])
HR, TA, TB, XR = 7.0, math.tan(math.radians(38.0)), math.tan(math.radians(14.0)), R_CORE * math.cos(math.radians(52.5)); SEAM = [(2.6, 2.85), (3.9, 4.05)]
def HCt(i): x = R_CORE * math.cos(math.radians(PHI[i])); return HR - TA * (x - XR) if (i >= 20 or i <= 3) else HR - TB * (XR - x)
for i in range(24):
    p0, p1 = PHI[i], PHI[(i + 1) % 24]; m = (p0 + p1) / 2; lv = [0.0] + [v for s_ in SEAM for v in s_]
    for k in range(len(lv) - 1): F(P_SC, 'core_ctrl_seam_rnd' if k % 2 else 'core_ctrl_arc_rnd', 'graphite' if k % 2 else 'liner_tech', [SP(F_CTRL, lv[k], p0), SP(F_CTRL, lv[k], p1), SP(F_CTRL, lv[k + 1], p1), SP(F_CTRL, lv[k + 1], p0)], srad(F_CTRL, m))
    F(P_SC, 'core_ctrl_arc_rnd', 'liner_tech', [SP(F_CTRL, lv[-1], p0), SP(F_CTRL, lv[-1], p1), SP(F_CTRL, HCt((i + 1) % 24), p1), SP(F_CTRL, HCt(i), p0)], srad(F_CTRL, m))
F(P_SC, 'core_ctrl_fracture', 'bulkhead', [SP(F_CTRL, HCt(i), PHI[i]) for i in (20, 21, 22, 23, 0, 1, 2, 3)], F_CTRL[:3, 0]); F(P_SC, 'core_ctrl_fracture', 'bulkhead', [SP(F_CTRL, HCt(i), PHI[i]) for i in range(3, 21)], F_CTRL[:3, 0])
F(P_SC, 'core_ctrl_end', 'liner_tech', [SP(F_CTRL, 0, p) for p in PHI], -F_CTRL[:3, 0])
LM = [HM(p) for p in PHI]; LCN = [HCt(i) for i in range(24)]
INFO['samples'] = {'coreRadiusCm': R_CORE, 'gripEnvelopeCm': {'diameter': 2 * R_CORE, 'length': 7.2}, 'frame': 'origin = centre of the flat end, s = core axis towards the fracture, u = the side the fracture faces',
                   'main': {'part': P_SM, 'bedding': 'dips %.0f degrees against the cross-section' % DIP, 'fracture': 'parting along the bedding in three terraces: rock above the band, the top of the light band 0.6 cm lower, rock under the band 0.9 cm lower again; the edge of the band shows as a light riser', 'lightBandCm': {'thickness': BAND, 'underUpperTerrace': STEP},
                            'lengthCm': [round(min(LM), 2), round(max(LM) - STEP - BAND, 2)], 'zones': {'drilledArc': 'liner_tech', 'lightBand': 'ceramic', 'freshFracture': 'bulkhead'}},
                   'control': {'part': P_SC, 'bedding': 'square to the core axis: two thin dark seams at 2.6 and 3.9 cm', 'fracture': 'across the bedding: two facets (38 and 14 degrees) meeting in a ridge off centre', 'lengthCm': [round(min(LCN), 2), round(max(LCN), 2)],
                               'zones': {'drilledArc': 'liner_tech', 'seams': 'graphite', 'freshFracture': 'bulkhead'}},
                   'authoredPose': 'lying in the two nests of the archive cassette, cassette 16 cm out as batch 02 drew it (channel axis Y %.1f, Z %.1f); with batch 02 alone they lie 0.2 cm above the orange floor of that open cassette' % (NEST_Y, NEST_Z),
                   'note': 'colours are stand-ins from the ship swatches (no rock material exists); mineral colour and the finding belong to the game design'}
# ================================================================== 04 cradle on the forward prep bench (static)
BT = 92.2; S2 = math.sqrt(2.0); YA0, YA1, YB0, YB1 = Y0A + 37.4, Y0A + 40.6, Y0A + 15.0, Y0A + 17.4; BY0, BY1 = 203.0, 259.8; RUN = [(243.4, 245.0), (246.4, 255.2)]; ARM_Y = (232.4, 235.0)                # run-out: a stop plate in front of the canister rim, then one V rail under the drawn carrier
for fx, fy in ((608.0, 206.0), (634.0, 206.0), (608.0, 256.8), (634.0, 256.8)): cyl(IS, 'prep_cradle_foot', 'gasket', (fx, fy, BENCH), (fx, fy, 90.8), 1.6, 12, (False, False))
box(IS, 'prep_cradle_base', 'graphite', (605.5, BY0, 90.8), (636.5, BY1, BT), omit=('-z',))
for bx_, by_ in ((608.0, 209.6), (634.0, 209.6), (608.0, 227.0), (634.0, 227.0)): bolt(IS, 'prep_cradle_bolt', (bx_, by_, BT), Z, 1.0, 0.6)
def vee(piece, y0, y1, r, half, top, shoulder, padlen, extra=()):
    """V block for a tube of radius r on the cartridge axis: 90 degree V, rubber pads on both faces (tangent to r), standing on the base plate"""
    zv = AXZ - r * S2 - 0.5 * S2; prof = [(-half, BT), (half, BT), (half, top), (shoulder, top), (shoulder, zv + shoulder), (0.0, zv), (-shoulder, zv + shoulder), (-shoulder, top), (-half, top)]
    prism(IS, piece, 'alloy', prof, (CX, 0, 0), X, Z, Y, y0, y1, skip=(0,), concave_caps=[[1, 2, 3, 4], [0, 1, 5], [1, 4, 5], [0, 5, 6], [0, 6, 7, 8]])
    for sg in (1.0, -1.0):
        o = np.array([CX + sg * r / S2, 0.0, AXZ - r / S2]); t3 = np.array([sg, 0, 1.0]) / S2; n3 = np.array([-sg, 0, 1.0]) / S2
        G.frame_box(IS, piece + '_grip', 'gasket', o, (t3, Y, n3), (-padlen, y0 + 0.3, -0.5), (padlen, y1 - 0.3, -0.03), omit=('-z',))
    return zv
ZVA = vee('prep_cradle_saddle_a', YA0, YA1, R_CAN, 15.0, 109.8, 10.4, 2.5); ZVB = vee('prep_cradle_saddle_b', YB0, YB1, R_ROD, 9.6, 105.2, 8.0, 2.0)
for k, (y0, y1) in enumerate(RUN): vee('prep_cradle_runout_%d' % k, y0, y1, R_CAR_O, 8.4, 102.6, 7.0, 1.8)
box(IS, 'prep_cradle_stop', 'alloy', (CX - 5.0, 258.0, BT), (CX + 5.0, 259.2, 103.6), omit=('-z',), zones={'-y': 'gasket'})
HPIN = (ARM_PIVOT[0], ARM_PIVOT[2]); KPIN = (LAT_PIVOT[0], LAT_PIVOT[2])
cyl(IS, 'prep_cradle_hinge_pin', 'ring', (HPIN[0], 232.0, HPIN[1]), (HPIN[0], YA0, HPIN[1]), 0.8, 12, (False, False)); cyl(IS, 'prep_cradle_hinge_pin', 'ring', (HPIN[0], 231.6, HPIN[1]), (HPIN[0], 232.0, HPIN[1]), 1.3, 12)
cyl(IS, 'prep_cradle_keeper_pin', 'ring', (KPIN[0], 232.4, KPIN[1]), (KPIN[0], YA0, KPIN[1]), 0.6, 12, (False, False)); cyl(IS, 'prep_cradle_keeper_pin', 'ring', (KPIN[0], 232.0, KPIN[1]), (KPIN[0], 232.4, KPIN[1]), 1.0, 12)
# press arm (own part, authored closed): arch over the canister, hinge eye on the wall side, forked nose for the swing bolt on the operator side, press pad on top
R0, R1 = 9.8, 11.2; AL = [15.0 + 15.0 * k for k in range(11)]; ap = lambda r, al, y: np.array([CX + r * math.cos(math.radians(al)), y, AXZ + r * math.sin(math.radians(al))]); arad = lambda al: np.array([math.cos(math.radians(al)), 0, math.sin(math.radians(al))])
for k in range(10):
    a0, a1 = AL[k], AL[k + 1]; m = (a0 + a1) / 2
    F(P_ARM, 'arm_band', 'graphite', [ap(R1, a0, ARM_Y[0]), ap(R1, a1, ARM_Y[0]), ap(R1, a1, ARM_Y[1]), ap(R1, a0, ARM_Y[1])], arad(m)); F(P_ARM, 'arm_band', 'graphite', [ap(R0, a0, ARM_Y[0]), ap(R0, a1, ARM_Y[0]), ap(R0, a1, ARM_Y[1]), ap(R0, a0, ARM_Y[1])], -arad(m))
    for yy, sg in ((ARM_Y[0], -1.0), (ARM_Y[1], 1.0)): F(P_ARM, 'arm_band', 'graphite', [ap(R0, a0, yy), ap(R0, a1, yy), ap(R1, a1, yy), ap(R1, a0, yy)], sg * Y)
box(P_ARM, 'arm_press', 'gasket', (CX - 2.0, ARM_Y[0] + 0.2, AXZ + R_CAN + 0.05), (CX + 2.0, ARM_Y[1] - 0.2, AXZ + 9.74))                           # rubber pad bearing on top of the canister (its top lies inside the band)
A2 = lambda al, r: (r * math.cos(math.radians(al)), AXZ + r * math.sin(math.radians(al)))
prism(P_ARM, 'arm_lug', 'graphite', [A2(15, R0), A2(15, R1), (12.2, 110.2), (10.7, 108.1)], (CX, 0, 0), X, Z, Y, ARM_Y[0], ARM_Y[1], skip=(0,)); tube(P_ARM, 'arm_eye_rnd', 'graphite', (HPIN[0], ARM_Y[0] - 0.1, HPIN[1]), (HPIN[0], ARM_Y[1] + 0.1, HPIN[1]), 1.6, 0.85, 12)
NA, NT = A2(165, R0), (-10.2, 111.25); NB = lambda x: 109.35 + 0.0761 * (-10.6 - x); NX, NTIP = -12.4, -16.0; SLOT = (233.0, 234.4); NY = (ARM_Y[0] + 0.05, ARM_Y[1] - 0.05)       # nose a little narrower than the band (no shared side plane)
prism(P_ARM, 'arm_nose', 'graphite', [NA, NT, (NX, 111.25), (NX, NB(NX)), (-10.6, 109.35)], (CX, 0, 0), X, Z, Y, NY[0], NY[1])
for y0, y1 in ((NY[0], SLOT[0]), (SLOT[1], NY[1])): prism(P_ARM, 'arm_fork', 'graphite', [(NX, 111.25), (NTIP, 111.25), (NTIP, NB(NTIP)), (NX, NB(NX))], (CX, 0, 0), X, Z, Y, y0, y1, skip=(3,))
# latch (own part, authored locked): swing bolt on the keeper pin, standing in the fork of the nose. Knob (own part): washer and yellow knob on the bolt,
# bearing on the nose; it is slackened 1.2 cm along the bolt before the bolt can swing out of the fork.
YL = (SLOT[0] + SLOT[1]) / 2; KX = KPIN[0] - CX
tube(P_LAT, 'latch_eye_rnd', 'alloy', (KPIN[0], YL - 0.6, KPIN[1]), (KPIN[0], YL + 0.6, KPIN[1]), 1.3, 0.65, 12); cyl(P_LAT, 'latch_bolt_rnd', 'alloy', (KPIN[0], YL, KPIN[1] + 1.2), (KPIN[0], YL, 113.6), 0.5, 8, (False, True))
tube(P_KNB, 'knob_washer_rnd', 'ring', (KPIN[0], YL, 111.3), (KPIN[0], YL, 111.6), 1.9, 0.6, 12); tube(P_KNB, 'knob_grip', 'rail', (KPIN[0], YL, 111.65), (KPIN[0], YL, 114.2), 1.6, 0.6, 8)
INFO['cradle'] = {'where': 'forward prep bench, left of the landing tray, in front of the R1 waypoint (545, 235); the operator stands on the -X side', 'axisUECm': {'x': CX, 'z': AXZ, 'tipY': Y0A + A_TIP, 'rodEndY': Y0A + A_ROD0, 'tipTowards': '+Y (the landing tray and the glovebox)'},
                  'loadPath': 'canister on saddle A, rod on saddle B (two V blocks 23 cm apart, rubber pads on both faces of each V) -> base plate -> four rubber feet -> bench top',
                  'saddleA': {'y': [YA0, YA1], 'forRadiusCm': R_CAN, 'padContactUECm': [[round(CX + s_ * R_CAN / S2, 2), round(AXZ - R_CAN / S2, 2)] for s_ in (-1, 1)], 'earsTopZ': 109.8, 'openingBetweenEarsCm': 20.8},
                  'saddleB': {'y': [YB0, YB1], 'forRadiusCm': R_ROD, 'padContactUECm': [[round(CX + s_ * R_ROD / S2, 2), round(AXZ - R_ROD / S2, 2)] for s_ in (-1, 1)]},
                  'base': {'min': [607.0, BY0, 90.8], 'max': [635.0, BY1, BT], 'feet': 4, 'bolts': 4}, 'runOut': {'plates': RUN, 'forRadiusCm': R_CAR_O, 'endStopY': [258.0, 259.2], 'carrierDrawnByCm': DRAW,
                           'note': 'the plate stands 0.4 cm in front of the canister rim: it stops the canister when the carrier is pulled; the drawn carrier rests on the V rail behind it'},
                  'arm': {'part': P_ARM, 'y': list(ARM_Y), 'radiiCm': [R0, R1], 'hingeAxisUECm': {'point': [float(HPIN[0]), 0.0, float(HPIN[1])], 'axis': [0, 1, 0]}, 'openDeg': ARM_OPEN, 'pad': 'rubber block 4 x 2.2 cm on top of the canister, 0.05 cm gap as drawn'},
                  'latch': {'part': P_LAT, 'pivotAxisUECm': {'point': [float(KPIN[0]), 0.0, float(KPIN[1])], 'axis': [0, 1, 0]}, 'releasedDeg': LAT_OPEN, 'slotInNoseCm': {'y': list(SLOT), 'openTowards': '-X (the operator)'}, 'boltTopZ': 113.6},
                  'knob': {'part': P_KNB, 'what': 'bright washer r 1.9 bearing on the two tines of the nose, yellow knob r 1.6 x 2.55 cm on the bolt', 'slackenedByCm': KNOB_LIFT, 'then': 'it swings out with the bolt (same pivot, same angle)'},
                  'sameSide': 'from the operator side: the yellow knob of the swing bolt at X %.1f, the front ear of the carrier at X %.1f; the carrier is drawn to the right along the bench' % (KPIN[0], CX - 8.85)}
# ================================================================== merge
D = np.load(BASE); n0 = D['n']; off = np.r_[0, np.cumsum(n0)]; part0 = D['part'].astype(str); piece0 = D['piece'].astype(str); drop = np.zeros(len(n0), bool)
for p, names in DROP.items():
    if names: assert set(names) <= set(piece0[part0 == p]), (p, names); drop |= (part0 == p) & np.isin(piece0, names)
    elif names is None: assert not (part0 == p).any(), p
keep = np.flatnonzero(~drop); new = G.FACES; assert {f_['part'] for f_ in new} <= set(DROP), {f_['part'] for f_ in new} - set(DROP)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0[keep], [len(f_['pts']) for f_ in new]], pts=np.r_[np.concatenate([D['pts'][off[i]:off[i + 1]] for i in keep]), np.concatenate([f_['pts'] for f_ in new])],
                    part=np.r_[part0[keep], [f_['part'] for f_ in new]], piece=np.r_[piece0[keep], [f_['piece'] for f_ in new]], zone=np.r_[D['zone'].astype(str)[keep], [f_['zone'] for f_ in new]], isNew=np.r_[np.zeros(len(keep), bool), np.ones(len(new), bool)])
tri = lambda mask_n: int(sum(v - 2 for v in mask_n)); REISSUE = {}; BASEOF = {P_HD: 'candidate-b2-g1-sample-path', IS: 'candidate-b2-g2-crew-stations'}
for p in DROP:
    nf = [f_ for f_ in new if f_['part'] == p]; REISSUE[p] = {'base': BASEOF.get(p, 'new part'), 'droppedPieces': 'new part' if DROP[p] is None else DROP[p], 'droppedFaces': int((drop & (part0 == p)).sum()), 'newFaces': len(nf),
                                                             'newPieces': sorted({f_['piece'] for f_ in nf}), 'trianglesBase': tri(n0[part0 == p]), 'triangles': tri(n0[(part0 == p) & ~drop]) + tri([len(f_['pts']) for f_ in nf])}
# placements: 4x4 ship-frame transforms (rows), applied to the part as authored - the convention of partTransforms in mechanisms.json
I4 = np.eye(4); OPEN = rot_y(ARM_PIVOT, ARM_OPEN); REL = rot_y(LAT_PIVOT, LAT_OPEN); SLK = trans((0, 0, KNOB_LIFT)); KREL = REL @ SLK; DR = trans((0, DRAW, 0)) @ M_CR
F_CMP_M = frame4((618.0, 168.0, BENCH + 0.02), (0, 0, 1.0), (-1.0, 0, 0)); F_CMP_C = frame4((618.0, 186.0, BENCH + 0.02), (0, 0, 1.0), (-1.0, 0, 0))     # both standing on the flat end, fracture towards the operator
ST = {'rest': {}, 'cradle_seated_open': {P_CART: M_CR, P_CAR: M_CR, P_ARM: OPEN, P_LAT: REL, P_KNB: KREL}, 'cradle_clamped': {P_CART: M_CR, P_CAR: M_CR}, 'cradle_knob_slack': {P_CART: M_CR, P_CAR: M_CR, P_KNB: SLK},
      'cradle_drawn_main': {P_CART: M_CR, P_CAR: DR, P_SM: place(f_in_carrier(DRAW), F_MAIN)}, 'cradle_drawn_control': {P_CART: M_CR, P_CAR: DR, P_SC: place(f_in_carrier(DRAW), F_CTRL)},
      'cradle_clamped_main_inside': {P_CART: M_CR, P_CAR: M_CR, P_SM: place(f_in_carrier(0.0), F_MAIN)}, 'head_main_inside': {P_SM: place(f_in_carrier(0.0, 'head'), F_MAIN)}, 'head_control_inside': {P_SC: place(f_in_carrier(0.0, 'head'), F_CTRL)},
      'author_exploded': {P_CART: trans((0, 0, 16.0)) @ M_CR, P_CAR: trans((0, 14.0, 16.0)) @ M_CR, P_ARM: OPEN, P_LAT: REL, P_KNB: KREL, P_SM: place(trans((0, 14.0, 27.0)) @ f_in_carrier(0.0), F_MAIN)},
      'author_compare': {P_SM: place(F_CMP_M, F_MAIN), P_SC: place(F_CMP_C, F_CTRL)}}
PL = {'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame', 'convention': '4x4 rows; applied to the part as authored (node at the ship origin), like partTransforms in staging-p0/data/mechanisms.json; a part not named in a state stays as authored',
      'follow': {P_CART: P_HD, P_CAR: P_HD, 'note': 'in every probe pose the cartridge and the carrier take the transform of SM_TL26_Probe_Head; a sample inside the carrier on the head needs head transform x the head_*_inside matrix'},
      'mechanisms': [{'id': 'cradle_arm', 'part': P_ARM, 'type': 'hinge', 'axisPointUECm': ARM_PIVOT.tolist(), 'axis': [0, 1, 0], 'rangeDeg': [0, ARM_OPEN], 'states': {'t0': ml(I4), 't1': ml(OPEN)}, 'needs': 'cradle_latch released first'},
                     {'id': 'cradle_knob', 'part': P_KNB, 'type': 'slide along the bolt (+Z as authored), then rides on cradle_latch', 'travelCm': KNOB_LIFT, 'states': {'t0': ml(I4), 'slack': ml(SLK), 't1': ml(KREL)}, 'order': 'slacken, then swing the bolt; tighten after the bolt is back in the fork'},
                     {'id': 'cradle_latch', 'part': P_LAT, 'type': 'hinge', 'axisPointUECm': LAT_PIVOT.tolist(), 'axis': [0, 1, 0], 'rangeDeg': [0, LAT_OPEN], 'states': {'t0': ml(I4), 't1': ml(REL)}, 'needs': 'cradle_knob slack'},
                     {'id': 'carrier_draw', 'part': P_CAR, 'type': 'slide', 'along': 'the cartridge axis, out of the tip', 'travelCm': DRAW, 'onCradle': {'t0': ml(M_CR), 't1': ml(DR)}, 'note': 'key in the notch: one orientation only'}],
      'cartridgeOnCradle': ml(M_CR), 'states': {k: {p: ml(M) for p, M in v.items()} for k, v in ST.items()},
      'sampleFrames': {'authoredMain': ml(F_MAIN), 'authoredControl': ml(F_CTRL), 'inCarrierOnCradle': ml(f_in_carrier(0.0)), 'note': 'columns: core axis s, facing side u, s x u, origin (centre of the flat end)'}}
json.dump(PL, open(os.path.join(WORK, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# collision proposal: one furniture box for the cradle with the cartridge on it (it stands on the bench, inside the bench footprint)
C = jl(BASEC); C2 = copy.deepcopy(C); nb = {'name': 'prep_core_cradle', 'min': [603.0, BY0, BENCH], 'max': [639.0, BY1, 121.0]}; C2['furniture'].append(nb)
C2['counts'] = {k: len(C2[k]) for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')}; C2['counts']['total'] = sum(C2['counts'].values()); C2['revision'] = 'TL26-BATCH-03 group 1: over batch 02 group 3'
json.dump(C2, open(os.path.join(WORK, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-collision-diff/1', 'base': 'candidate-b2-g3-exterior-works/data/collision-proposal.json', 'baseCounts': C.get('counts'), 'counts': C2['counts'], 'removed': [], 'added': [nb], 'changed': [],
           'note': 'the cradle stands on the forward bench inside the footprint of prep_bench_forward, so walking is unaffected; the box covers the seated cartridge and the closed arm (the open arm reaches Z 136 above the bench)'},
          open(os.path.join(WORK, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-batch03-group/1', 'group': 1, 'items': ['01 main sample', '02 control sample', '03 pull-out core carrier of the existing canister', '04 bench cradle with press arm'], 'frame': 'UE cm, +X forward, +Y starboard, +Z up, deck Z 0', 'reissue': REISSUE,
           'colourRoles': {'accent': 'what the sample touches: canister, bore, carrier', 'rail': 'what a hand grips: cartridge handle, carrier ears, knob of the swing bolt', 'ring': 'bright locating metal: carrier key and index, hinge and keeper pins, washer under the knob'}, **INFO},
          open(os.path.join(WORK, 'data', 'group.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('S1_LAYOUT new faces', len(new)); print({p: (v['trianglesBase'], v['triangles'], v['droppedFaces'], v['newFaces']) for p, v in REISSUE.items()}); print(C2['counts'], 'ship', tri(np.r_[n0[keep], [len(f_['pts']) for f_ in new]]))
