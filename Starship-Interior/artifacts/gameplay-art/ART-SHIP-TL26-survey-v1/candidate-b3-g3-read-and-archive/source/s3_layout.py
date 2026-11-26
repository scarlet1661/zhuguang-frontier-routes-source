# ART-SHIP-TL26 TL26-BATCH-03 group 3 (Claude): prepare, read and keep. Items 09 thin-section clip on the microscope stage, 10 sample cup and
# locating seat of the analyser, 11 the master archive cassette on telescopic rails with end stops, 12 two-sample insert with hold-down bars.
# Base = group 1 of this batch (pieces.npz). Named pieces are dropped, new faces appended (isNew). The archive rack of batch 02 is rebuilt face for
# face except its slot column 1 / row 1, whose static cassette, runners and stop shoulders give way to the movable master cassette.
# Usage: python s3_layout.py <staging-p0 dir> <base pieces.npz> <base data dir (placements.json, collision-proposal.json)> <work dir>
import sys, os, json, math, copy
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
from b2_shape import F, box, cyl, ring, annulus, cone, tube, bolt, prism, X, Y, Z
from b2_shape import frame4 as rframe
from b3_common import *
P0, BASE, BASED, WORK = sys.argv[1:5]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); jl = lambda p: json.load(open(p, encoding='utf-8'))
DROP = {IS: ['archive_runner', 'archive_stop', 'archive_cassette', 'archive_cassette_seat', 'archive_cassette_grip', 'microscope_stage_rnd', 'analyser_seat_rnd'], P_CAS: None, P_SLD: None, P_BM: None, P_BC: None, P_TS: None, P_CUP: None}; INFO = {}
Q = lambda part, piece, zone, pts, hint: F(part, piece, zone, pts, hint)
# ================================================================== archive rack of batch 02, slot (1, 1) left out
AX0, AX1, AY0, AY1, AZT, ABASE = 200.0, 330.0, 498.0, 539.0, 200.0, 60.0; AYI, AYB = 499.0, 537.0; DIV = [243.3, 285.3]
COLS = [(AX0 + 2, DIV[0]), (DIV[0] + 1.4, DIV[1]), (DIV[1] + 1.4, AX1 - 2)]; ROWS = [ABASE + 4 + 27.0 * k for k in range(5)]; CH = 18.0; MASTER = (1, 1)
for ci, (xa, xb) in enumerate(COLS):
    for ri, z0 in enumerate(ROWS):
        if (ci, ri) == MASTER: continue
        for xr, wall in ((xa, '-x'), (xb - 1.6, '+x')):
            box(IS, 'archive_runner', 'alloy', (xr, AYI + 0.5, z0 - 1.6), (xr + 1.6, AYB - 0.5, z0), omit=(wall,)); box(IS, 'archive_stop', 'alloy', (xr, AYI + 0.5, z0), (xr + 1.6, AYI + 2.0, z0 + 1.0), omit=('-z', wall))
        xc = (xa + xb) / 2; box(IS, 'archive_cassette', 'alloy', (xa + 0.4, 501.4, z0 + 0.2), (xb - 0.4, 535.0, z0 + CH), omit=('-z', '+y')); box(IS, 'archive_cassette_grip', 'rail', (xc - 4.5, 501.4 - 1.8, z0 + 8.0), (xc + 4.5, 501.4, z0 + 10.6), omit=('+y',))
# ================================================================== 11 master cassette: fixed rails (static), intermediate slides, cassette with runners
WL, WR = COLS[MASTER[0]]; Z0 = ROWS[MASTER[1]]; cy = lambda y: y - PULL; sy = lambda y: y - PULL / 2            # authored: cassette 16 cm out, intermediate slides 8 cm out
SIDES = ((1.0, WL), (-1.0, WR)); TABZ = (99.6, 100.8); FY = (503.0, 536.5); IY = (503.2, 536.0); RY = (502.8, 534.0); FSTOP = (520.3, 521.1); RTAB = (518.1, 518.9)        # all three members start behind the front panel (back face Y 502.6)
def dbox(part, piece, zone, sg, W, d0, d1, y0, y1, z0, z1, omit_d=None, extra=()):
    """box given by its distance range from the divider wall W on the side sg; omit_d = 'lo' / 'hi' leaves out the face at d0 / d1"""
    x0, x1 = sorted((W + sg * d0, W + sg * d1)); om = list(extra)
    if omit_d: om.append(('-x' if sg > 0 else '+x') if omit_d == 'lo' else ('+x' if sg > 0 else '-x'))
    box(part, piece, zone, (x0, y0, z0), (x1, y1, z1), omit=tuple(om))
for sg, W in SIDES:
    dbox(IS, 'archive_rail_fixed', 'alloy', sg, W, 0.0, 0.4, FY[0], FY[1], 97.5, 102.5, 'lo')                                          # web bolted to the divider
    for z0_, z1_ in ((97.5, 98.0), (102.0, 102.5)): dbox(IS, 'archive_rail_fixed', 'alloy', sg, W, 0.4, 1.25, FY[0], FY[1], z0_, z1_, 'lo')   # lower lip carries the slide, upper lip keeps it
    dbox(IS, 'archive_rail_stop', 'ring', sg, W, 0.4, 0.75, FSTOP[0], FSTOP[1], TABZ[0], TABZ[1], 'lo')
    for yb in (506.0, 518.0, 530.0): bolt(IS, 'archive_rail_bolt', (W + sg * 0.4, yb, 98.7), sg * X, 0.45, 0.3)
    dbox(P_SLD, 'slide_bar', 'alloy', sg, W, 0.9, 1.7, sy(IY[0]), sy(IY[1]), 98.1, 101.9)
    dbox(P_SLD, 'slide_stop', 'ring', sg, W, 0.55, 0.9, sy(IY[1] - 0.8), sy(IY[1]), TABZ[0], TABZ[1], 'hi'); dbox(P_SLD, 'slide_stop', 'ring', sg, W, 1.7, 2.05, sy(IY[0]), sy(IY[0] + 0.8), TABZ[0], TABZ[1], 'lo')
    dbox(P_CAS, 'cassette_runner', 'alloy', sg, W, 2.2, 2.6, cy(RY[0]), cy(RY[1]), 97.5, 102.5, 'hi')
    for z0_, z1_ in ((97.5, 98.0), (102.0, 102.5)): dbox(P_CAS, 'cassette_runner', 'alloy', sg, W, 1.35, 2.2, cy(RY[0]), cy(RY[1]), z0_, z1_, 'hi')   # upper lip bears on the slide
    dbox(P_CAS, 'cassette_runner_stop', 'ring', sg, W, 1.85, 2.2, cy(RTAB[0]), cy(RTAB[1]), TABZ[0], TABZ[1], 'hi')
    prism(P_CAS, 'cassette_hem', 'alloy', [(3.0, 109.0), (1.4, 109.0), (1.4, 107.4), (1.8, 107.4), (1.8, 108.6), (3.0, 108.6)], (W, 0, 0), sg * X, Z, Y, cy(502.6), cy(535.0), caps=(False, True), concave_caps=[[0, 1, 4, 5], [1, 2, 3, 4]])
XL, XR, T, ZB, ZT, INS = WL + 2.6, WR - 2.6, 0.4, 92.0, 109.0, NEST_Z; BY0, BY1 = 502.6, 535.0; PX0, PX1, PZ0, PZ1 = 245.5, 284.5, 91.4, 109.4; HX0, HX1, HZ0, HZ1 = 257.0, 273.0, 100.6, 105.4; POCK = 505.8
Q(P_CAS, 'cassette_body', 'alloy', [(XL, cy(BY0), ZB), (XL, cy(BY1), ZB), (XL, cy(BY1), 108.6), (XL, cy(BY0), 108.6)], -X); Q(P_CAS, 'cassette_body', 'alloy', [(XR, cy(BY0), ZB), (XR, cy(BY1), ZB), (XR, cy(BY1), 108.6), (XR, cy(BY0), 108.6)], X)
Q(P_CAS, 'cassette_body', 'alloy', [(XL, cy(BY1), ZB), (XR, cy(BY1), ZB), (XR, cy(BY1), 108.6), (XL, cy(BY1), 108.6)], Y); Q(P_CAS, 'cassette_body', 'alloy', [(XL + T, cy(BY1), 108.6), (XR - T, cy(BY1), 108.6), (XR - T, cy(BY1), ZT), (XL + T, cy(BY1), ZT)], Y); Q(P_CAS, 'cassette_bottom', 'alloy', [(XL, cy(BY0), ZB), (XR, cy(BY0), ZB), (XR, cy(BY1), ZB), (XL, cy(BY1), ZB)], -Z)
Q(P_CAS, 'cassette_body', 'alloy', [(XL + T, cy(BY0), INS), (XL + T, cy(BY1 - T), INS), (XL + T, cy(BY1 - T), 108.6), (XL + T, cy(BY0), 108.6)], X); Q(P_CAS, 'cassette_body', 'alloy', [(XR - T, cy(BY0), INS), (XR - T, cy(BY1 - T), INS), (XR - T, cy(BY1 - T), 108.6), (XR - T, cy(BY0), 108.6)], -X)
Q(P_CAS, 'cassette_body', 'alloy', [(XL + T, cy(BY1 - T), INS), (XR - T, cy(BY1 - T), INS), (XR - T, cy(BY1 - T), ZT), (XL + T, cy(BY1 - T), ZT)], -Y); Q(P_CAS, 'cassette_body', 'alloy', [(XL + T, cy(BY1 - T), ZT), (XR - T, cy(BY1 - T), ZT), (XR - T, cy(BY1), ZT), (XL + T, cy(BY1), ZT)], Z)
for xr_ in ((255.5, 257.5), (272.5, 274.5)): box(P_CAS, 'cassette_bottom_rib', 'alloy', (xr_[0], cy(504.0), 91.4), (xr_[1], cy(533.0), ZB), omit=('+z',))
# front panel with the finger opening, the pocket behind it and the pull bar across its top
OUT4 = [(PX0, PZ0), (PX1, PZ0), (PX1, PZ1), (PX0, PZ1)]; IN4 = [(HX0, HZ0), (HX1, HZ0), (HX1, HZ1), (HX0, HZ1)]
rframe(P_CAS, 'cassette_front', 'alloy', OUT4, IN4, lambda x, z: (x, cy(501.4), z), -Y); rframe(P_CAS, 'cassette_front', 'alloy', OUT4, IN4, lambda x, z: (x, cy(BY0), z), Y)
box(P_CAS, 'cassette_front', 'alloy', (PX0, cy(501.4), PZ0), (PX1, cy(BY0), PZ1), omit=('-y', '+y'))
for a, b, hint in (((HX0, HZ0), (HX1, HZ0), Z), ((HX0, HZ1), (HX1, HZ1), -Z), ((HX0, HZ0), (HX0, HZ1), X), ((HX1, HZ0), (HX1, HZ1), -X)):          # reveal of the opening, running on into the pocket
    Q(P_CAS, 'cassette_pocket', 'alloy', [(a[0], cy(501.4), a[1]), (b[0], cy(501.4), b[1]), (b[0], cy(POCK), b[1]), (a[0], cy(POCK), a[1])], hint)
Q(P_CAS, 'cassette_pocket', 'alloy', [(HX0, cy(POCK), HZ0), (HX1, cy(POCK), HZ0), (HX1, cy(POCK), HZ1), (HX0, cy(POCK), HZ1)], -Y)
box(P_CAS, 'cassette_pocket_back', 'alloy', (HX0 - T, cy(BY0), INS), (HX1 + T, cy(POCK + T), HZ1 + T), omit=('-y', '-z'))                                 # the pocket seen from inside the cassette
BARZ = 103.8
Q(P_CAS, 'cassette_pull', 'rail', [(HX0, cy(500.6), BARZ), (HX1, cy(500.6), BARZ), (HX1, cy(500.6), HZ1), (HX0, cy(500.6), HZ1)], -Y); Q(P_CAS, 'cassette_pull', 'rail', [(HX0, cy(500.6), BARZ), (HX1, cy(500.6), BARZ), (HX1, cy(BY0), BARZ), (HX0, cy(BY0), BARZ)], -Z)
Q(P_CAS, 'cassette_pull', 'rail', [(HX0, cy(BY0), BARZ), (HX1, cy(BY0), BARZ), (HX1, cy(BY0), HZ1), (HX0, cy(BY0), HZ1)], Y); Q(P_CAS, 'cassette_pull', 'rail', [(HX0, cy(500.6), HZ1), (HX1, cy(500.6), HZ1), (HX1, cy(501.4), HZ1), (HX0, cy(501.4), HZ1)], Z)
for xx, hint in ((HX0, -X), (HX1, X)): Q(P_CAS, 'cassette_pull', 'rail', [(xx, cy(500.6), BARZ), (xx, cy(501.4), BARZ), (xx, cy(501.4), HZ1), (xx, cy(500.6), HZ1)], hint)
LBX = (247.5, 255.5); LBZ = (100.0, 104.6)                         # label holder: where the sample number of the cassette goes
box(P_CAS, 'cassette_label_frame', 'ring', (LBX[0], cy(501.1), LBZ[1] - 0.5), (LBX[1], cy(501.4), LBZ[1]), omit=('+y',)); box(P_CAS, 'cassette_label_frame', 'ring', (LBX[0], cy(501.1), LBZ[0]), (LBX[1], cy(501.4), LBZ[0] + 0.5), omit=('+y',))
for x0_ in (LBX[0], LBX[1] - 0.5): box(P_CAS, 'cassette_label_frame', 'ring', (x0_, cy(501.1), LBZ[0] + 0.5), (x0_ + 0.5, cy(501.4), LBZ[1] - 0.5), omit=('+y', '-z', '+z'))
Q(P_CAS, 'cassette_label', 'liner_lab', [(LBX[0] + 0.5, cy(501.3), LBZ[0] + 0.5), (LBX[1] - 0.5, cy(501.3), LBZ[0] + 0.5), (LBX[1] - 0.5, cy(501.3), LBZ[1] - 0.5), (LBX[0] + 0.5, cy(501.3), LBZ[1] - 0.5)], -Y)
# ================================================================== 12 insert with two nests, guide cheeks, number plates, hinge brackets and catches; the two hold-down bars
IX0, IX1, IY0, IY1 = XL + T, XR - T, BY0, BY1 - T; RN = 6.7; YA, YB = NEST_Y0 - RN, NEST_Y0 + RN; CHN = {'main': (248.8, 259.0), 'control': (271.0, 281.2)}
for x0_, x1_, y0_, y1_ in ((IX0, IX1, IY0, YA), (IX0, IX1, YB, IY1), (IX0, CHN['main'][0], YA, YB), (CHN['main'][1], CHN['control'][0], YA, YB), (CHN['control'][1], IX1, YA, YB)):
    Q(P_CAS, 'insert_top', 'accent', [(x0_, cy(y0_), INS), (x1_, cy(y0_), INS), (x1_, cy(y1_), INS), (x0_, cy(y1_), INS)], Z)
ANG = [180.0 + 15.0 * k for k in range(13)]; npt = lambda x, a: np.array([x, cy(NEST_Y0) + RN * math.cos(math.radians(a)), INS + RN * math.sin(math.radians(a))])
for nm, (xa, xb) in CHN.items():
    for k in range(12): m = (ANG[k] + ANG[k + 1]) / 2; Q(P_CAS, 'insert_nest_rnd', 'accent', [npt(xa, ANG[k]), npt(xb, ANG[k]), npt(xb, ANG[k + 1]), npt(xa, ANG[k + 1])], -np.array([0, math.cos(math.radians(m)), math.sin(math.radians(m))]))
    Q(P_CAS, 'insert_nest_end', 'accent', [npt(xa, a) for a in ANG], X); Q(P_CAS, 'insert_nest_end', 'accent', [npt(xb, a) for a in ANG], -X)
    prism(P_CAS, 'insert_guide', 'accent', [(YA - 1.6, INS), (YA, INS), (YA - 0.9, INS + 1.2), (YA - 1.6, INS + 1.2)], (0, -PULL, 0), Y, Z, X, xa, xb, skip=(0,))            # lead-in cheeks along both sides of the nest
    prism(P_CAS, 'insert_guide', 'accent', [(YB, INS), (YB + 1.6, INS), (YB + 1.6, INS + 1.2), (YB + 0.9, INS + 1.2)], (0, -PULL, 0), Y, Z, X, xa, xb, skip=(0,))
box(P_CAS, 'insert_number', 'liner_lab', (259.8, cy(512.3), INS), (264.0, cy(517.3), INS + 0.2), omit=('-z',)); box(P_CAS, 'insert_number', 'liner_lab', (266.0, cy(512.3), INS), (270.2, cy(517.3), INS + 0.2), omit=('-z',))
box(P_CAS, 'insert_number_mark', 'ring', (260.6, cy(517.9), INS), (263.2, cy(518.4), INS + 0.3), omit=('-z',))                                         # one bar = main sample, two bars = control sample
for y0_ in (517.9, 518.9): box(P_CAS, 'insert_number_mark', 'ring', (266.8, cy(y0_), INS), (269.4, cy(y0_ + 0.5), INS + 0.3), omit=('-z',))
HY, HZ_ = HINGE_Y0, HINGE_Z
for part, xc in ((P_BM, XBM), (P_BC, XBC)):
    for x0_ in (xc - 1.9, xc + 1.4): box(P_CAS, 'insert_hinge', 'alloy', (x0_, cy(HY - 0.8), INS), (x0_ + 0.5, cy(HY + 0.8), 108.2), omit=('-z',))
    cyl(P_CAS, 'insert_hinge_pin', 'ring', (xc - 1.4, cy(HY), HZ_), (xc + 1.4, cy(HY), HZ_), 0.35, 8, (False, False)); box(P_CAS, 'insert_catch', 'ring', (xc - 1.2, cy(YA - 1.5), INS + 1.2), (xc + 1.2, cy(YA - 1.1), INS + 2.1), omit=('-z',))
    box(part, 'bar_strap', 'alloy', (xc - 1.2, cy(507.2), 107.0), (xc + 1.2, cy(HY - 0.6), 107.6)); tube(part, 'bar_eye_rnd', 'alloy', (xc - 1.15, cy(HY), HZ_), (xc + 1.15, cy(HY), HZ_), 0.75, 0.4, 8)
    box(part, 'bar_press', 'gasket', (xc - 1.0, cy(NEST_Y0 - 1.5), 106.85), (xc + 1.0, cy(NEST_Y0 + 1.5), 107.0), omit=('+z',)); box(part, 'bar_leg', 'alloy', (xc - 1.2, cy(507.2), INS + 1.5), (xc + 1.2, cy(507.8), 107.0), omit=('+z',))
    box(part, 'bar_tab', 'rail', (xc - 1.2, cy(505.9), 102.6), (xc + 1.2, cy(507.2), 103.2), omit=('+y',)); box(part, 'bar_number', 'liner_lab', (xc - 0.9, cy(518.0), 107.6), (xc + 0.9, cy(521.0), 107.75), omit=('-z',))
INFO['archive'] = {'master': {'column': MASTER[0], 'row': MASTER[1], 'slotUECm': {'x': [WL, WR], 'rowBottomZ': Z0}, 'authoredPose': 'cassette %.0f cm out, intermediate slides %.0f cm out (the pose batch 02 drew its open cassette in)' % (PULL, PULL / 2), 'travelCm': CAS_TRAVEL, 'slideTravelCm': CAS_TRAVEL / 2},
                   'loadPath': 'cassette side wall -> runner channel (its upper lip lies on the slide) -> intermediate slide -> lower lip of the fixed rail -> web of the fixed rail, three bolts into the divider on each side',
                   'railSectionCm': {'distanceFromDivider': {'fixedWeb': [0, 0.4], 'fixedLips': [0.4, 1.25], 'slide': [0.9, 1.7], 'runnerLips': [1.35, 2.2], 'runnerWeb': [2.2, 2.6], 'cassetteWall': [2.6, 3.0]}, 'z': {'rails': [97.5, 102.5], 'slide': [98.1, 101.9]}, 'runningGapCm': 0.1},
                   'stops': {'what': 'bright tabs in the gaps between the members', 'fixedRailY': list(FSTOP), 'slideRearY_in': [IY[1] - 0.8, IY[1]], 'slideFrontY_in': [IY[0], IY[0] + 0.8], 'runnerY_in': list(RTAB), 'gapAtFullTravelCm': 0.1, 'overlapAtFullTravelCm': {'fixedAndSlide': 19.0, 'slideAndRunner': 16.8}},
                   'cassette': {'part': P_CAS, 'bodyUECm_in': {'min': [XL, BY0, ZB], 'max': [XR, BY1, ZT]}, 'sheetCm': T, 'hem': 'both side walls fold outwards at the top: 1.2 cm flange and a 1.2 cm down lip', 'frontPanelUECm_in': {'x': [PX0, PX1], 'y': [501.4, BY0], 'z': [PZ0, PZ1]},
                                'pull': {'fingerOpeningCm': [HX1 - HX0, BARZ - HZ0], 'barCm': [HX1 - HX0, HZ1 - BARZ, 2.0], 'roomBehindBarCm': {'depth': POCK - BY0, 'height': HZ1 - HZ0, 'width': HX1 - HX0}, 'barProudOfPanelCm': 0.8}, 'label': {'x': list(LBX), 'z': list(LBZ), 'what': 'framed card on the front panel: the number of the cassette'},
                                'underside': 'closed bottom with two folded ribs'},
                   'slide': {'part': P_SLD, 'barCm': [0.8, 3.8, 32.8], 'both sides in one part': True},
                   'insert': {'topZ': INS, 'nests': {k: {'x': list(v), 'axisY_in': NEST_Y0, 'radiusCm': RN, 'coreRadiusCm': R_CORE} for k, v in CHN.items()}, 'guides': 'a 1.2 cm cheek with a 37 degree lead-in along both sides of each nest; they stay when a bar is open', 'fingerRoomAtFractureEndCm': {'main': round(CHN['main'][1] - (MAIN_X0 + 6.2), 1), 'control': round((CTRL_X0 - 7.0) - CHN['control'][0], 1)},
                              'numbers': 'white plate beside each nest on the land between them (one bright bar = main, two = control) and a white plate on each hold-down bar'},
                   'bars': {'parts': {'main': P_BM, 'control': P_BC}, 'xCentres': [XBM, XBC], 'hingeAxis_in': {'y': HY, 'z': HZ_, 'axis': [1, 0, 0]}, 'openDeg': BAR_OPEN, 'strapCm': [2.4, 0.6], 'press': 'rubber pad on the top of the core, 0.1 cm gap as drawn', 'catch': 'bright block on the front guide cheek, the leg of the bar sits behind it', 'thumbTab': 'yellow, 1.3 cm proud of the leg'}}
# ================================================================== 09 microscope: stage with a light port, two spring clips, slide stops; the thin section
MY, SX = 217.5, 359.5; STG = 94.8
cone(IS, 'microscope_stage_rnd', 'accent', (SX, MY, 94.3), 5.9, (SX, MY, STG), 5.9, 20); annulus(IS, 'microscope_stage_rnd', 'accent', (SX, MY, STG), Z, 1.4, 5.9, 20, Z)
cone(IS, 'microscope_stage_port', 'gasket', (SX, MY, 94.42), 1.4, (SX, MY, STG), 1.4, 20, inward=True); G.fan(IS, 'microscope_stage_port', 'screen', ring((SX, MY, 94.42), Z, 1.4, 20), (SX, MY, 96.0), False, centre=(SX, MY, 94.42))
for s_ in (1.0, -1.0):
    yc = MY + s_ * 2.95; cyl(IS, 'microscope_clip_post_rnd', 'alloy', (363.6, yc, STG), (363.6, yc, 95.9), 0.45, 10, (False, True))
    prism(IS, 'microscope_clip_blade', 'ring', [(364.0, 95.62), (364.0, 95.76), (360.0, 95.19), (360.0, 95.05)], (0, 0, 0), X, Z, Y, yc - 0.45, yc + 0.45)
    box(IS, 'microscope_clip_tip', 'gasket', (359.5, yc - 0.4, 95.045), (360.3, yc + 0.4, 95.17))
    prism(IS, 'microscope_clip_tab', 'rail', [(363.8, 95.80), (365.4, 96.6), (365.4, 96.8), (363.8, 96.0)], (0, 0, 0), X, Z, Y, yc - 0.6, yc + 0.6)
for s_ in (1.0, -1.0): cyl(IS, 'microscope_slide_stop_rnd', 'alloy', (361.15, MY + s_ * 1.2, STG), (361.15, MY + s_ * 1.2, 95.3), 0.25, 8, (False, True))
TSX, TSY, TSZ = (358.2, 360.8), (MY - 3.75, MY + 3.75), (STG + 0.02, STG + 0.22); CHIP = ((358.5, 360.5), (MY - 1.5, MY + 1.5), TSZ[1] + 0.08); LBL = TSY[0] + 1.55
box(P_TS, 'slide_glass', 'liner_lab', (TSX[0], TSY[0], TSZ[0]), (TSX[1], TSY[1], TSZ[1]), omit=('+z',))
Q(P_TS, 'slide_label', 'ceramic', [(TSX[0], TSY[0], TSZ[1]), (TSX[1], TSY[0], TSZ[1]), (TSX[1], LBL, TSZ[1]), (TSX[0], LBL, TSZ[1])], Z); Q(P_TS, 'slide_glass', 'liner_lab', [(TSX[0], LBL, TSZ[1]), (TSX[1], LBL, TSZ[1]), (TSX[1], TSY[1], TSZ[1]), (TSX[0], TSY[1], TSZ[1])], Z)
for y0_, y1_, zn in ((CHIP[1][0], MY - 0.4, 'liner_tech'), (MY - 0.4, MY + 0.2, 'ceramic'), (MY + 0.2, CHIP[1][1], 'liner_tech')): Q(P_TS, 'slide_section', zn, [(CHIP[0][0], y0_, CHIP[2]), (CHIP[0][1], y0_, CHIP[2]), (CHIP[0][1], y1_, CHIP[2]), (CHIP[0][0], y1_, CHIP[2])], Z)
box(P_TS, 'slide_section_edge', 'liner_tech', (CHIP[0][0], CHIP[1][0], TSZ[1]), (CHIP[0][1], CHIP[1][1], CHIP[2]), omit=('-z', '+z'))
INFO['microscope'] = {'stage': {'centreUECm': [SX, MY], 'topZ': STG, 'radiusCm': 5.9, 'lightPortRadiusCm': 1.4, 'lightPortDepthCm': round(STG - 94.42, 2)}, 'clips': {'count': 2, 'postsUECm': [[363.6, MY + s_ * 2.95] for s_ in (1, -1)], 'blade': 'bright spring strip 4 x 0.9 cm falling from the post to the slide', 'pressPoint': 'dark tip 0.6 x 0.9 cm on each end of the slide, 0.025 cm gap as drawn',
                                'thumbTab': 'yellow tab behind each post, rising to Z 96.8'}, 'stops': 'two pegs behind the long edge of the slide (X 361.15): the slide registers against them',
                      'thinSection': {'part': P_TS, 'slideCm': [TSX[1] - TSX[0], TSY[1] - TSY[0], 0.2], 'sectionCm': [2.0, 3.0, 0.08], 'section': 'rock slice with the light band across it, centred on the light port', 'labelEnd': 'matt end 1.55 cm long: where the sample number goes', 'clearUnderObjectiveCm': round(104.2 - CHIP[2], 2)},
                      'envelope': 'everything stays inside the P1 microscope envelope X 350..380, Y 200..235 and below Z 97'}
# ================================================================== 10 analyser: seat with a locating boss and an index pin; the low sample cup
SEAT = np.array([361.5, 272.25]); ZS = 105.2; BOSS, BOSSH, PINR = 2.2, 0.5, 3.2
cone(IS, 'analyser_seat_rnd', 'accent', (*SEAT, 100.0), 4.2, (*SEAT, ZS), 4.2, 16); annulus(IS, 'analyser_seat_rnd', 'accent', (*SEAT, ZS), Z, BOSS, 4.2, 16, Z)
cyl(IS, 'analyser_seat_boss_rnd', 'ring', (*SEAT, ZS), (*SEAT, ZS + BOSSH), BOSS, 16, (False, True)); cyl(IS, 'analyser_seat_pin_rnd', 'ring', (SEAT[0] - PINR, SEAT[1], ZS), (SEAT[0] - PINR, SEAT[1], ZS + 0.5), 0.35, 8, (False, True))
ZBc, HCUP, RO, RI, RSK, SKH, RLIP = ZS + 0.03, 3.6, 3.9, 3.5, 2.4, 0.6, 4.3; ZTc = ZBc + HCUP; NS = 24; CA = [180.0 + 360.0 / NS * (j + 0.0) for j in range(NS)]      # segment j spans CA[j]..CA[j]+15; segments 23 and 0 straddle 180 deg (the pin side)
cp = lambda r, a, z: np.array([SEAT[0] + r * math.cos(math.radians(a)), SEAT[1] + r * math.sin(math.radians(a)), z]); crad = lambda a: np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0.0]); NOTCH = (NS - 1, 0)
for j in range(NS):
    a0, a1 = CA[j], CA[j] + 360.0 / NS; m = (a0 + a1) / 2; nt = j in NOTCH; zb = ZBc + SKH if nt else ZBc
    Q(P_CUP, 'cup_wall_rnd', 'alloy', [cp(RO, a0, zb), cp(RO, a1, zb), cp(RO, a1, ZTc - 0.4), cp(RO, a0, ZTc - 0.4)], crad(m)); Q(P_CUP, 'cup_lip_rnd', 'alloy', [cp(RLIP, a0, ZTc - 0.4), cp(RLIP, a1, ZTc - 0.4), cp(RLIP, a1, ZTc), cp(RLIP, a0, ZTc)], crad(m))
    Q(P_CUP, 'cup_lip', 'alloy', [cp(RO, a0, ZTc - 0.4), cp(RO, a1, ZTc - 0.4), cp(RLIP, a1, ZTc - 0.4), cp(RLIP, a0, ZTc - 0.4)], -Z); Q(P_CUP, 'cup_lip', 'alloy', [cp(RI, a0, ZTc), cp(RI, a1, ZTc), cp(RLIP, a1, ZTc), cp(RLIP, a0, ZTc)], Z)
    Q(P_CUP, 'cup_bowl_rnd', 'accent', [cp(RI, a0, ZTc - 1.3), cp(RI, a1, ZTc - 1.3), cp(RI, a1, ZTc), cp(RI, a0, ZTc)], -crad(m))
    if nt: Q(P_CUP, 'cup_foot', 'alloy', [cp(RSK, a0, ZBc + SKH), cp(RSK, a1, ZBc + SKH), cp(RO, a1, ZBc + SKH), cp(RO, a0, ZBc + SKH)], -Z)
    else: Q(P_CUP, 'cup_foot', 'alloy', [cp(RSK, a0, ZBc), cp(RSK, a1, ZBc), cp(RO, a1, ZBc), cp(RO, a0, ZBc)], -Z); Q(P_CUP, 'cup_foot_rnd', 'alloy', [cp(RSK, a0, ZBc), cp(RSK, a1, ZBc), cp(RSK, a1, ZBc + SKH), cp(RSK, a0, ZBc + SKH)], -crad(m))
for a_, sg in ((CA[NS - 1], 1.0), (CA[1], -1.0)): Q(P_CUP, 'cup_foot', 'alloy', [cp(RSK, a_, ZBc), cp(RO, a_, ZBc), cp(RO, a_, ZBc + SKH), cp(RSK, a_, ZBc + SKH)], sg * np.array([-math.sin(math.radians(a_)), math.cos(math.radians(a_)), 0.0]))
G.fan(P_CUP, 'cup_foot', 'alloy', [cp(RSK, a, ZBc + SKH) for a in CA], (*SEAT, ZTc), True, centre=(*SEAT, ZBc + SKH)); G.fan(P_CUP, 'cup_fill', 'liner_tech', [cp(RI, a, ZTc - 1.3) for a in CA], (*SEAT, ZBc), True, centre=(*SEAT, ZTc - 1.3))
box(P_CUP, 'cup_tab', 'rail', (SEAT[0] - 6.0, SEAT[1] - 1.0, ZTc - 0.35), (SEAT[0] - 4.2, SEAT[1] + 1.0, ZTc - 0.05), omit=('+x',))
CUP_LIFT = 0.8; N2 = np.array([-20.0, 0.0, 17.0]) / math.hypot(20.0, 17.0)       # outward normal of the sloped front (the mouth) of the analyser
INFO['analyser'] = {'seat': {'centreUECm': SEAT.tolist(), 'topZ': ZS, 'diameterCm': 8.4, 'boss': {'radiusCm': BOSS, 'heightCm': BOSSH}, 'indexPin': {'atUECm': [float(SEAT[0] - PINR), float(SEAT[1])], 'radiusCm': 0.35, 'heightCm': 0.5, 'side': '-X (the operator)'}, 'clearHeightAboveSeatCm': 8.9, 'mouthCm': [16.0, 20.0]},
                    'cup': {'part': P_CUP, 'outerDiameterCm': 2 * RO, 'lipDiameterCm': 2 * RLIP, 'heightCm': HCUP, 'bowl': {'diameterCm': 2 * RI, 'fillBelowRimCm': 1.3}, 'foot': {'skirtRadiiCm': [RSK, RO], 'skirtHeightCm': SKH, 'overBossRadialCm': round(RSK - BOSS, 2), 'notchForPinDeg': 30, 'notchWidthCm': round(2 * PINR * math.sin(math.radians(15)), 2)},
                            'tab': 'yellow lifting tab 1.8 x 2 cm on the lip, towards the operator; free underneath (the seat is a pedestal of r 4.2)', 'clearAboveCupCm': round(8.9 - HCUP - 0.03, 2), 'underside': 'closed: recess over the boss, skirt, notch'},
                    'removalLiftCm': CUP_LIFT, 'removal': 'lift 0.8 cm off the boss and the pin, then out through the mouth along its normal'}
# ================================================================== merge
D = np.load(BASE); n0 = D['n']; off = np.r_[0, np.cumsum(n0)]; part0 = D['part'].astype(str); piece0 = D['piece'].astype(str); drop = np.zeros(len(n0), bool)
for p, names in DROP.items():
    if names: assert set(names) <= set(piece0[part0 == p]), (p, names); drop |= (part0 == p) & np.isin(piece0, names)
    elif names is None: assert not (part0 == p).any(), p
keep = np.flatnonzero(~drop); new = G.FACES; assert {f_['part'] for f_ in new} <= set(DROP), {f_['part'] for f_ in new} - set(DROP)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0[keep], [len(f_['pts']) for f_ in new]], pts=np.r_[np.concatenate([D['pts'][off[i]:off[i + 1]] for i in keep]), np.concatenate([f_['pts'] for f_ in new])],
                    part=np.r_[part0[keep], [f_['part'] for f_ in new]], piece=np.r_[piece0[keep], [f_['piece'] for f_ in new]], zone=np.r_[D['zone'].astype(str)[keep], [f_['zone'] for f_ in new]], isNew=np.r_[np.zeros(len(keep), bool), np.ones(len(new), bool)])
tri = lambda mask_n: int(sum(v - 2 for v in mask_n)); REISSUE = {}
for p in DROP:
    nf = [f_ for f_ in new if f_['part'] == p]; REISSUE[p] = {'base': 'candidate-b3-g1-core-and-cradle' if p == IS else 'new part', 'droppedPieces': 'new part' if DROP[p] is None else DROP[p], 'droppedFaces': int((drop & (part0 == p)).sum()), 'newFaces': len(nf),
                                                             'newPieces': sorted({f_['piece'] for f_ in nf}), 'trianglesBase': tri(n0[part0 == p]), 'triangles': tri(n0[(part0 == p) & ~drop]) + tri([len(f_['pts']) for f_ in nf])}
# placements: the group 1 file with the states and mechanisms of this group added
PL = jl(os.path.join(BASED, 'placements.json')); I4 = np.eye(4); CIN, CFULL, SIN, SFULL = trans((0, PULL, 0)), trans((0, PULL - CAS_TRAVEL, 0)), trans((0, PULL / 2, 0)), trans((0, (PULL - CAS_TRAVEL) / 2, 0))
BOP = rot_x((0.0, cy(HY), HZ_), BAR_OPEN); LIFT = trans((0, 0, 14.0)); CUPL = trans((0, 0, CUP_LIFT)); CUPM = trans(CUP_LIFT * Z + 12.0 * N2); CUPB = trans((340.0 - SEAT[0], 0.0, BENCH + 0.02 - ZBc)); TSB = trans((342.0 - 359.5, -17.0, BENCH + 0.02 - TSZ[0]))
grp_all = lambda M: {P_CAS: M, P_BM: M, P_BC: M, P_SM: M, P_SC: M}
ST = {'archive_in': {**grp_all(CIN), P_SLD: SIN}, 'archive_half': {}, 'archive_full': {**grp_all(CFULL), P_SLD: SFULL},
      'archive_full_bars_open': {**grp_all(CFULL), P_SLD: SFULL, P_BM: CFULL @ BOP, P_BC: CFULL @ BOP}, 'archive_full_main_lifted': {**grp_all(CFULL), P_SLD: SFULL, P_BM: CFULL @ BOP, P_SM: LIFT @ CFULL},
      'archive_full_empty': {P_CAS: CFULL, P_SLD: SFULL, P_BM: CFULL @ BOP, P_BC: CFULL @ BOP, P_SM: trans((0, 0, 16.0)) @ CFULL, P_SC: trans((0, 0, 16.0)) @ CFULL},
      'cup_lifted': {P_CUP: CUPL}, 'cup_at_mouth': {P_CUP: CUPM}, 'cup_on_bench': {P_CUP: CUPB}, 'thin_section_on_bench': {P_TS: TSB}}
PL['states'].update({k: {p: ml(M) for p, M in v.items()} for k, v in ST.items()})
PL['mechanisms'] += [{'id': 'archive_cassette', 'part': P_CAS, 'type': 'slide', 'alongUE': [0, -1, 0], 'travelCm': CAS_TRAVEL, 'authoredAtCm': PULL, 'states': {'in': ml(CIN), 'half': ml(I4), 'full': ml(CFULL)}, 'rides': [P_BM, P_BC, P_SM, P_SC], 'note': 'the bars and the samples in their nests take the same transform'},
                     {'id': 'archive_slide', 'part': P_SLD, 'type': 'slide', 'alongUE': [0, -1, 0], 'travelCm': CAS_TRAVEL / 2, 'authoredAtCm': PULL / 2, 'states': {'in': ml(SIN), 'half': ml(I4), 'full': ml(SFULL)}, 'rule': 'always half the travel of the cassette'},
                     {'id': 'cassette_bar_main', 'part': P_BM, 'type': 'hinge', 'axisPointUECm_authored': [XBM, cy(HY), HZ_], 'axis': [1, 0, 0], 'rangeDeg': [0, BAR_OPEN], 'states': {'t0': ml(I4), 't1': ml(BOP)}, 'needs': 'cassette at full travel (compose: cassette transform x this)'},
                     {'id': 'cassette_bar_control', 'part': P_BC, 'type': 'hinge', 'axisPointUECm_authored': [XBC, cy(HY), HZ_], 'axis': [1, 0, 0], 'rangeDeg': [0, BAR_OPEN], 'states': {'t0': ml(I4), 't1': ml(BOP)}, 'needs': 'cassette at full travel (compose: cassette transform x this)'},
                     {'id': 'sample_cup', 'part': P_CUP, 'type': 'path', 'states': {'seated': ml(I4), 'lifted': ml(CUPL), 'atMouth': ml(CUPM), 'onBench': ml(CUPB)}, 'note': 'seated -> lifted -> atMouth are straight moves'},
                     {'id': 'thin_section', 'part': P_TS, 'type': 'placement', 'states': {'onStage': ml(I4), 'onBench': ml(TSB)}, 'note': 'the two clips are static geometry drawn pressing; lifted clips are not modelled'}]
PL['sampleFrames'].update({'authoredMain': ml(F_MAIN), 'authoredControl': ml(F_CTRL)})
json.dump(PL, open(os.path.join(WORK, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
C = jl(os.path.join(BASED, 'collision-proposal.json')); C['revision'] = 'TL26-BATCH-03 group 3: as group 1 (no box added or changed)'
json.dump(C, open(os.path.join(WORK, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-batch03-group/1', 'group': 3, 'items': ['09 thin-section clip on the microscope stage', '10 analyser sample cup and locating seat', '11 master archive cassette on telescopic rails', '12 two-sample insert with hold-down bars'], 'frame': 'UE cm, +X forward, +Y starboard, +Z up, deck Z 0',
           'reissue': REISSUE, 'colourRoles': {'accent': 'what the sample touches: stage, seat, bowl of the cup, insert and nests', 'rail': 'what a hand grips: clip tabs, cup tab, pull bar of the cassette, bar tabs', 'ring': 'bright locating and stop metal: boss and pin of the seat, stop tabs of the rails, catches, label frame, clip blades'}, **INFO},
          open(os.path.join(WORK, 'data', 'group.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('S3_LAYOUT new faces', len(new)); print({p: (v['trianglesBase'], v['triangles'], v['droppedFaces'], v['newFaces']) for p, v in REISSUE.items()}); print('ship', tri(np.r_[n0[keep], [len(f_['pts']) for f_ in new]]))
