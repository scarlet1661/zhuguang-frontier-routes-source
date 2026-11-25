# ART-SHIP-TL26 TL26-BATCH-02 group 2 (Claude): where the crew works. Items 05 wash bench + cold store, 06 archive rack, 07 pilot's near-field
# observation station, 08 second crew's watch desk. UE cm, +X forward, +Y starboard, +Z up, deck Z 0.
# Base = the group 1 pieces (candidate-b2-g1-sample-path/data/pieces.npz). Named pieces are dropped, new faces appended (flag isNew reset to this
# group's faces); every other face passes through untouched. No mechanism changes.
# Colour roles: 'accent' = what the sample touches, 'rail' = what a hand grips.
# Usage: python g2_layout.py <staging-p0 dir> <base pieces.npz> <base collision-proposal.json> <work dir>
import sys, os, json, math, copy
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
from b2_shape import F, capfan, box, cyl, ring, annulus, cone, tube, bolt, prism, frame4, rim4, Frame, X, Y, Z
P0, BASE, BASEC, WORK = sys.argv[1:5]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); jl = lambda p: json.load(open(p, encoding='utf-8'))
IS, IC, ST = 'SM_TL26_Interior_Sample', 'SM_TL26_Interior_Crew', 'SM_TL26_HelmSeat'
DROP = {IS: ['prep_wash', 'prep_cold_store', 'archive_racks'], IC: ['duty_screen'], ST: []}; INFO = {}
# ================================================================== 05 wash bench (wet work) - P0 envelope 520..640 x 482..539 x 0..90, operator on the -Y side
WX0, WX1, WY0, WY1, WZ = 520.0, 640.0, 482.0, 539.0, 90.0; BAS = (566.0, 490.0, 634.0, 531.0); BASZ = 74.0; RIM = 1.5; RIMZ = 91.2
box(IS, 'prep_wash', 'liner_prep', (WX0, WY0, -0.6), (WX1, WY1, WZ), omit=('-z', '+z'))
rim4(IS, 'prep_wash_drip_edge', 'alloy', (WX0, WY0, WX1, WY1), (WX0 + RIM, WY0 + RIM, WX1 - RIM, WY1 - RIM), WZ, RIMZ)                # raised drip edge round the whole top
DO = [(WX0 + RIM, WY0 + RIM), (WX1 - RIM, WY0 + RIM), (WX1 - RIM, WY1 - RIM), (WX0 + RIM, WY1 - RIM)]; BI = [(BAS[0], BAS[1]), (BAS[2], BAS[1]), (BAS[2], BAS[3]), (BAS[0], BAS[3])]
frame4(IS, 'prep_wash_top', 'alloy', DO, BI, lambda x, y: (x, y, WZ), Z); bc = np.array([(BAS[0] + BAS[2]) / 2, (BAS[1] + BAS[3]) / 2, 82.0])
for k in range(4): a, b = BI[k], BI[(k + 1) % 4]; m = np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 82.0]); F(IS, 'prep_wash_basin', 'alloy', [(*a, BASZ), (*b, BASZ), (*b, WZ), (*a, WZ)], bc - m)
F(IS, 'prep_wash_basin', 'alloy', [(*BI[0], BASZ), (*BI[1], BASZ), (*BI[2], BASZ), (*BI[3], BASZ)], Z); G.fan(IS, 'prep_wash_drain_rnd', 'gasket', ring((bc[0], bc[1], BASZ + 0.2), Z, 3.0, 12), (bc[0], bc[1], 0.0), True, centre=(bc[0], bc[1], BASZ + 0.2))
for k in range(5): xr = 527.0 + 7.0 * k; box(IS, 'prep_wash_drain_rib', 'alloy', (xr, 490.0, WZ), (xr + 2.2, 529.0, WZ + 0.6), omit=('-z',))                    # ribbed draining board beside the basin
box(IS, 'prep_wash_splash', 'alloy', (WX0 + RIM + 0.5, 535.5, WZ), (WX1 - RIM - 0.5, 537.0, 104.0), omit=('-z',))
FAU = (600.0, 533.4); cyl(IS, 'prep_wash_tap_rnd', 'alloy', (*FAU, WZ), (*FAU, 108.0), 1.4, 12, (False, True)); cyl(IS, 'prep_wash_tap_rnd', 'alloy', (FAU[0], FAU[1] - 0.6, 106.6), (FAU[0], 516.0, 103.6), 1.1, 12)
box(IS, 'prep_wash_tap_lever', 'rail', (604.0, 531.6, 96.0), (611.0, 533.6, 97.6))                                                     # lever beside the tap
box(IS, 'prep_wash_tap_lever_stem', 'alloy', (602.0, 532.0, WZ), (604.0, 533.2, 97.4), omit=('-z', '+x'))
INFO['wash'] = {'envelopeUECm': {'min': [WX0, WY0, 0.0], 'max': [WX1, WY1, 108.0]}, 'p0Box': {'min': [520.0, 482.0, 0.0], 'max': [640.0, 539.0, 90.0]}, 'basin': {'rectUECm': list(BAS), 'floorZ': BASZ, 'depthCm': WZ - BASZ, 'sizeCm': [BAS[2] - BAS[0], BAS[3] - BAS[1]]},
                'dripEdge': {'widthCm': RIM, 'heightCm': round(RIMZ - WZ, 2)}, 'drainingBoard': {'x': [527.0, 557.2], 'y': [490.0, 529.0], 'ribs': 5, 'ribHeightCm': 0.6}, 'splashBackTopZ': 104.0, 'tapUECm': [*FAU, 108.0], 'leverUECm': [607.5, 532.6, 96.8]}
# ================================================================== 05 cold store (cold storage) - P0 envelope 412..470 x 478..539 x 0..200
CX0, CX1, CYF, CYB = 412.0, 470.0, 478.0, 539.0; DTH = 4.6; GAS = 1.0; CARY = CYF + DTH + GAS
box(IS, 'prep_cold_store', 'liner_prep', (CX0, CARY, -0.6), (CX1, CYB, 200.0), omit=('-z',)); box(IS, 'prep_cold_plinth', 'liner_prep', (CX0, CYF, -0.6), (CX1, CARY, 10.0), omit=('-z', '+y'))
box(IS, 'prep_cold_gasket', 'gasket', (CX0 + 2.6, CYF + DTH, 12.6), (CX1 - 2.6, CARY, 196.4), omit=('-y', '+y'))                         # dark seal line between the door and the cabinet
box(IS, 'prep_cold_door', 'ceramic', (CX0 + 1.4, CYF, 11.4), (CX1 - 1.4, CYF + DTH, 197.6))                                            # insulated door, 4.6 cm thick
for za in (30.0, 100.0, 170.0): cyl(IS, 'prep_cold_hinge', 'alloy', (CX0 + 0.6, CYF + 1.2, za), (CX0 + 0.6, CYF + 1.2, za + 10.0), 1.3, 8)
for za in (96.0, 134.0): box(IS, 'prep_cold_grip_post', 'rail', (462.0, CYF - 2.4, za), (464.0, CYF, za + 2.0), omit=('-y', '+y'))
box(IS, 'prep_cold_grip', 'rail', (461.6, CYF - 3.6, 92.0), (464.4, CYF - 2.0, 140.0))
box(IS, 'prep_cold_display', 'gasket', (438.0, CYF - 0.6, 150.0), (454.0, CYF, 160.0), omit=('+y',), zones={'-y': 'screen'})
INFO['coldStore'] = {'envelopeUECm': {'min': [CX0 - 0.7, CYF - 3.6, 0.0], 'max': [CX1, CYB, 200.0]}, 'p0Box': {'min': [412.0, 478.0, 0.0], 'max': [470.0, 539.0, 200.0]}, 'door': {'thicknessCm': DTH, 'x': [CX0 + 1.4, CX1 - 1.4], 'z': [11.4, 197.6], 'hingeSide': '-X', 'state': 'static, closed'},
                     'gasketLineCm': GAS, 'gripUECm': [463.0, CYF - 2.8, 116.0], 'gripLengthCm': 48.0, 'clearInFrontCm': 'the prep door opening ends at Y 450; 24 cm of wall between it and the grip; route R1 passes 69 cm in front'}
# ================================================================== 06 archive rack - P0 envelope 200..330 x 498..539 x 0..200, operator on the -Y side
AX0, AX1, AY0, AY1, AZT, ABASE = 200.0, 330.0, 498.0, 539.0, 200.0, 60.0; AYI, AYB = 499.0, 537.0
box(IS, 'archive_racks', 'liner_lab', (AX0, AY0, -0.6), (AX1, AY1, AZT), omit=('-z', '-y'))                                             # carcass: sides, top, back
F(IS, 'archive_racks', 'liner_lab', [(AX0, AY0, -0.6), (AX1, AY0, -0.6), (AX1, AY0, ABASE), (AX0, AY0, ABASE)], -Y)                       # closed base locker front
frame4(IS, 'archive_racks', 'liner_lab', [(AX0, ABASE), (AX1, ABASE), (AX1, AZT), (AX0, AZT)], [(AX0 + 2, ABASE + 2), (AX1 - 2, ABASE + 2), (AX1 - 2, AZT - 3), (AX0 + 2, AZT - 3)], lambda x, z: (x, AY0, z), -Y)
cav = np.array([265.0, 518.0, 130.0])
for q in ([(AX0 + 2, AY0, ABASE + 2), (AX0 + 2, AYB, ABASE + 2), (AX0 + 2, AYB, AZT - 3), (AX0 + 2, AY0, AZT - 3)], [(AX1 - 2, AY0, ABASE + 2), (AX1 - 2, AYB, ABASE + 2), (AX1 - 2, AYB, AZT - 3), (AX1 - 2, AY0, AZT - 3)],
          [(AX0 + 2, AY0, ABASE + 2), (AX1 - 2, AY0, ABASE + 2), (AX1 - 2, AYB, ABASE + 2), (AX0 + 2, AYB, ABASE + 2)], [(AX0 + 2, AY0, AZT - 3), (AX1 - 2, AY0, AZT - 3), (AX1 - 2, AYB, AZT - 3), (AX0 + 2, AYB, AZT - 3)],
          [(AX0 + 2, AYB, ABASE + 2), (AX1 - 2, AYB, ABASE + 2), (AX1 - 2, AYB, AZT - 3), (AX0 + 2, AYB, AZT - 3)]): G.face(IS, 'archive_cavity', 'liner_lab', q, cav, False)
DIV = [243.3, 285.3]
for xd in DIV: box(IS, 'archive_divider', 'liner_lab', (xd, AYI, ABASE + 2), (xd + 1.4, AYB, AZT - 3), omit=('-z', '+z', '+y'))
COLS = [(AX0 + 2, DIV[0]), (DIV[0] + 1.4, DIV[1]), (DIV[1] + 1.4, AX1 - 2)]; ROWS = [ABASE + 4 + 27.0 * k for k in range(5)]; CH, PULL = 18.0, (1, 1); PULLY, LIFT = 16.0, 1.2
def cassette(xa, xb, z0, dy):
    y0, y1 = 501.4 - dy, 535.0 - dy; xc = (xa + xb) / 2
    if dy == 0:
        box(IS, 'archive_cassette', 'alloy', (xa + 0.4, y0, z0 + 0.2), (xb - 0.4, y1, z0 + CH), omit=('-z', '+y'))
    else:                                                        # the one drawn pulled out (lifted over the stop shoulders): open top, orange lining = where the sample sits
        z0 = z0 + LIFT; O4 = [(xa + 0.4, y0), (xb - 0.4, y0), (xb - 0.4, y1), (xa + 0.4, y1)]; I4 = [(xa + 1.8, y0 + 1.2), (xb - 1.8, y0 + 1.2), (xb - 1.8, y1 - 1.2), (xa + 1.8, y1 - 1.2)]; cc = np.array([xc, (y0 + y1) / 2, 0.0])
        frame4(IS, 'archive_cassette', 'alloy', O4, I4, lambda x, y: (x, y, z0 + CH), Z); F(IS, 'archive_cassette', 'alloy', [(*O4[0], z0 + 0.2), (*O4[1], z0 + 0.2), (*O4[2], z0 + 0.2), (*O4[3], z0 + 0.2)], -Z)
        for k in range(4):
            a, b = O4[k], O4[(k + 1) % 4]; m = np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.0]); F(IS, 'archive_cassette', 'alloy', [(*a, z0 + 0.2), (*b, z0 + 0.2), (*b, z0 + CH), (*a, z0 + CH)], m - cc)
            a, b = I4[k], I4[(k + 1) % 4]; m = np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.0]); F(IS, 'archive_cassette_seat', 'accent', [(*a, z0 + 1.4), (*b, z0 + 1.4), (*b, z0 + CH), (*a, z0 + CH)], cc - m)
        F(IS, 'archive_cassette_seat', 'accent', [(*I4[0], z0 + 1.4), (*I4[1], z0 + 1.4), (*I4[2], z0 + 1.4), (*I4[3], z0 + 1.4)], Z)
    box(IS, 'archive_cassette_grip', 'rail', (xc - 4.5, y0 - 1.8, z0 + 8.0), (xc + 4.5, y0, z0 + 10.6), omit=('+y',))                    # pull tab
for ci, (xa, xb) in enumerate(COLS):
    for ri, z0 in enumerate(ROWS):
        for xr, wall in ((xa, '-x'), (xb - 1.6, '+x')):          # runner under each side of the cassette, with a stop shoulder at its front end
            box(IS, 'archive_runner', 'alloy', (xr, AYI + 0.5, z0 - 1.6), (xr + 1.6, AYB - 0.5, z0), omit=(wall,)); box(IS, 'archive_stop', 'alloy', (xr, AYI + 0.5, z0), (xr + 1.6, AYI + 2.0, z0 + 1.0), omit=('-z', wall))
        cassette(xa, xb, z0, PULLY if (ci, ri) == PULL else 0.0)
pxa, pxb = COLS[PULL[0]]; pz = ROWS[PULL[1]]
INFO['archive'] = {'envelopeUECm': {'min': [AX0, 501.4 - PULLY - 1.8, 0.0], 'max': [AX1, AY1, AZT]}, 'p0Box': {'min': [200.0, 498.0, 0.0], 'max': [330.0, 539.0, 200.0]}, 'columns': [[round(a, 1), round(b, 1)] for a, b in COLS], 'rowBottomsZ': ROWS, 'cassettes': 15,
                   'cassetteCm': {'width': round(COLS[0][1] - COLS[0][0] - 0.8, 1), 'depth': 33.6, 'height': round(CH - 0.2, 1)}, 'runner': 'a 1.6 cm ledge under each side of every cassette', 'stopShoulder': {'heightCm': 1.0, 'lengthCm': 1.5, 'note': 'the cassette sits behind it: lift 1 cm, then pull'},
                   'handRoomAboveCassetteCm': round(27.0 - CH - 1.6, 1), 'pulledOut': {'column': PULL[0], 'row': PULL[1], 'byCm': PULLY, 'seatCentreUECm': [round((pxa + pxb) / 2, 1), round((501.4 + 535.0) / 2 - PULLY, 1), pz + LIFT + 1.4], 'liningBackWallUECm': [round((pxa + pxb) / 2, 1), round(535.0 - PULLY - 1.2, 1), pz + LIFT + CH - 2.0], 'state': 'static pose; lifted 1.2 cm over the stop shoulders, 16 cm out', 'lining': 'orange floor and inner walls'},
                   'baseLocker': 'closed, Z 0..60'}
# ================================================================== 07 pilot's near-field observation station (helm, starboard side)
SEAT = (1010.0, -230.0)
for sy in (-257.5, -202.5): box(ST, 'armrest_grip', 'rail', (1030.0, sy - 2.5, 58.0), (1032.4, sy + 2.5, 66.0), omit=('-x',))            # hand grips on the armrest ends (turn with the seat)
LED = (1084.0, -190.0, 1122.0, -168.0); LEDZ = 61.0                                                                                    # side ledge off the starboard end of the helm console, ahead of the sight cone
box(IC, 'helm_side_ledge', 'console', (LED[0], LED[1], 57.5), (LED[2], LED[3], LEDZ), omit=('-y',), zones={'+z': 'alloy'})
box(IC, 'helm_side_ledge_bracket', 'alloy', (LED[0] + 2, LED[1], 44.0), (LED[0] + 4, LED[3] - 6, 57.5), omit=('-y', '+z')); box(IC, 'helm_side_ledge_bracket', 'alloy', (LED[2] - 4, LED[1], 44.0), (LED[2] - 2, LED[3] - 6, 57.5), omit=('-y', '+z'))
for xa in (LED[0] + 4, LED[2] - 6): box(IC, 'helm_side_grip_post', 'rail', (xa, LED[3], 58.4), (xa + 2.0, LED[3] + 2.6, 60.4), omit=('-y', '+y'))
box(IC, 'helm_side_grip', 'rail', (LED[0], LED[3] + 2.4, 57.8), (LED[2], LED[3] + 4.4, 61.0))                                           # grab bar along the ledge's outer edge
YWALL = lambda z: -270.0 + math.sqrt(196.0 ** 2 - (z - 85.0) ** 2)                                                                      # starboard liner of the crew hull
GBX = 950.0; gb0, gb1 = 86.0, 126.0
for za in (gb0 + 2.0, gb1 - 4.0): box(IC, 'helm_jamb_grip_post', 'rail', (GBX, YWALL(za + 1) - 6.0, za), (GBX + 2.0, YWALL(za + 1) + 0.3, za + 2.0), omit=('+y', '-y'))
box(IC, 'helm_jamb_grip', 'rail', (GBX - 0.2, YWALL(100.0) - 8.2, gb0), (GBX + 2.2, YWALL(100.0) - 5.8, gb1))                             # vertical grab bar on the wall aft of the observation window
INFO['pilotStation'] = {'seatAxisUECm': list(SEAT), 'seatedEyeUECm': [1012.0, -230.0, 120.0], 'armrestGrips': 'yellow end caps on both armrests of SM_TL26_HelmSeat (turn with the seat, 2.4 cm proud)',
                        'sideLedge': {'rectUECm': list(LED), 'topZ': LEDZ, 'gripAlongOuterEdgeY': [LED[3] + 2.4, LED[3] + 4.4]}, 'jambGrip': {'x': [GBX - 0.2, GBX + 2.2], 'z': [gb0, gb1], 'y': round(YWALL(100.0) - 7.0, 1)},
                        'observationWindowX': [960.0, 1130.0], 'sightCone': 'the 81 rays of sight.json cross the starboard wall at X 1001..1050, Z 31..52: the ledge (X >= 1084) and the jamb grip (X <= 952.2) stand outside it'}
# ================================================================== 08 watch desk of the second crew member (duty room, starboard window)
DX0, DX1, DYF, DYW, DZ = 440.0, 600.0, -160.0, -97.5, 76.0
TILT = math.radians(12.0); UPp = np.array([0.0, math.sin(TILT), math.cos(TILT)]); BK = np.array([0.0, math.cos(TILT), -math.sin(TILT)]); SO = np.array([473.0, -111.0, 81.0])       # screen leans back 12 degrees
G.frame_box(IC, 'duty_screen', 'gasket', SO, (X, UPp, BK), (-27.0, 0.0, 0.0), (27.0, 36.0, 2.2), omit=('-z',)); F(IC, 'duty_screen', 'screen', [SO - 27 * X, SO + 27 * X, SO + 27 * X + 36 * UPp, SO - 27 * X + 36 * UPp], -BK)
bp = SO + 18 * UPp + 2.2 * BK; PY0 = float(bp[1]) + 1.5; box(IC, 'duty_screen_post', 'alloy', (470.0, PY0, DZ), (476.0, PY0 + 3.6, float(bp[2]) + 4.0), omit=('-z',))
box(IC, 'duty_screen_yoke', 'alloy', (466.0, float(bp[1]) - 0.8, float(bp[2]) - 3.0), (480.0, PY0, float(bp[2]) + 3.0), omit=('+y',))        # yoke from the post to the back of the screen
LOG = (522.0, -152.0, 560.0, -120.0)
rim4(IC, 'duty_log_tray', 'alloy', LOG, (LOG[0] + 1.2, LOG[1] + 1.2, LOG[2] - 1.2, LOG[3] - 1.2), DZ, DZ + 1.4); box(IC, 'duty_log', 'ceramic', (LOG[0] + 2.4, LOG[1] + 2.4, DZ), (LOG[2] - 2.4, LOG[3] - 2.4, DZ + 2.4), omit=('-z',))
for xa in (530.0, 548.0): box(IC, 'duty_log_clip', 'rail', (xa, LOG[3] - 6.4, DZ + 2.4), (xa + 4.0, LOG[3] - 2.4, DZ + 3.6), omit=('-z',))    # two clips hold the record sheet
box(IC, 'duty_lean_rail', 'seat', (DX0, DYF - 4.0, 69.0), (DX1, DYF, 77.6), omit=('+y',))                                               # padded edge to lean on, operator side
box(IC, 'duty_handover_post', 'rail', (441.0, -158.0, DZ), (444.0, -155.0, 112.0), omit=('-z',))                                        # stanchion at the lobby-side corner: where the watch is handed over
INFO['watchDesk'] = {'consoleUECm': {'min': [DX0, DYF, 0.0], 'max': [DX1, DYW, DZ]}, 'screen': {'centreUECm': [round(float(v), 1) for v in SO + 18 * UPp], 'sizeCm': [54.0, 36.0], 'leanBackDeg': 12.0, 'mount': 'post on the desk top behind the screen + yoke to the back of the screen', 'postY': [round(PY0, 2), round(PY0 + 3.6, 2)]},
                     'record': {'trayUECm': list(LOG), 'sheetCm': [33.2, 27.2], 'clips': 2}, 'leanRail': {'y': [DYF - 4.0, DYF], 'z': [69.0, 77.6]}, 'handoverPost': {'uECm': [442.5, -156.5], 'topZ': 112.0}}
# ================================================================== merge
D = np.load(BASE); n0 = D['n']; off = np.r_[0, np.cumsum(n0)]; part0 = D['part'].astype(str); piece0 = D['piece'].astype(str); drop = np.zeros(len(n0), bool)
for p, names in DROP.items():
    if names: assert set(names) <= set(piece0[part0 == p]), (p, names); drop |= (part0 == p) & np.isin(piece0, names)
keep = np.flatnonzero(~drop); new = G.FACES; assert {f_['part'] for f_ in new} <= set(DROP), {f_['part'] for f_ in new} - set(DROP)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0[keep], [len(f_['pts']) for f_ in new]], pts=np.r_[np.concatenate([D['pts'][off[i]:off[i + 1]] for i in keep]), np.concatenate([f_['pts'] for f_ in new])],
                    part=np.r_[part0[keep], [f_['part'] for f_ in new]], piece=np.r_[piece0[keep], [f_['piece'] for f_ in new]], zone=np.r_[D['zone'].astype(str)[keep], [f_['zone'] for f_ in new]], isNew=np.r_[np.zeros(len(keep), bool), np.ones(len(new), bool)])
tri = lambda ns: int(sum(v - 2 for v in ns)); REISSUE = {}
for p in DROP:
    nf = [f_ for f_ in new if f_['part'] == p]; REISSUE[p] = {'base': 'candidate-b2-g1-sample-path' if p == IS else 'staging-p0', 'droppedPieces': DROP[p], 'droppedFaces': int((drop & (part0 == p)).sum()), 'newFaces': len(nf), 'newPieces': sorted({f_['piece'] for f_ in nf}),
                                                             'trianglesBase': tri(n0[part0 == p]), 'triangles': tri(n0[(part0 == p) & ~drop]) + tri([len(f_['pts']) for f_ in nf])}
C = jl(BASEC); C2 = copy.deepcopy(C); diff = {'removed': [], 'added': [], 'changed': []}
def change(name, lo=None, hi=None):
    g = next(b for b in C2['furniture'] if b['name'] == name); old = copy.deepcopy(g)
    if lo is not None: g['min'] = [float(v) for v in lo]
    if hi is not None: g['max'] = [float(v) for v in hi]
    diff['changed'].append({'from': old, 'to': copy.deepcopy(g)})
change('prep_cold_store', (CX0 - 0.7, CYF - 3.6, -0.6)); change('archive_racks', (AX0, 501.4 - PULLY - 1.8, -0.6)); change('duty_console', (DX0, DYF - 4.0, -0.6)); change('prep_wash', hi=(WX1, WY1, 108.0))
C2['counts'] = {k: len(C2[k]) for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')}; C2['counts']['total'] = sum(C2['counts'].values()); C2['revision'] = 'TL26-BATCH-02 group 2: over the group 1 revision'
json.dump(C2, open(os.path.join(WORK, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-collision-diff/1', 'base': 'candidate-b2-g1-sample-path/data/collision-proposal.json', 'baseCounts': C.get('counts'), 'counts': C2['counts'], **diff,
           'note': 'four furniture boxes grow to cover the new grips, the pulled-out cassette, the lean rail and the tap; no box added or removed. The helm side ledge, the jamb grip and the watch desk fittings stand inside or on existing boxes or above capsule reach of the routes (see check.json routes).'},
          open(os.path.join(WORK, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-batch02-group/1', 'group': 2, 'items': ['05 wash bench and cold store', '06 archive rack', "07 pilot's near-field observation station", "08 second crew's watch desk"], 'frame': 'UE cm, +X forward, +Y starboard, +Z up, deck Z 0', 'reissue': REISSUE,
           'colourRoles': {'accent': 'what the sample touches: the lining of the archive cassette', 'rail': 'what a hand grips: tap lever, cold-store door bar, cassette pull tabs, armrest grips, ledge and jamb grab bars, record clips, hand-over post'}, **INFO},
          open(os.path.join(WORK, 'data', 'group.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('G2_LAYOUT new faces', len(new)); print({p: (v['trianglesBase'], v['triangles'], v['droppedFaces'], v['newFaces']) for p, v in REISSUE.items()}); print(C2['counts'])
