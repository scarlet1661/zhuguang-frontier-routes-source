# ART-SHIP-TL26 TL26-BATCH-02 group 1 (Claude): the sample's way from outside to the analysis bench. Items 01 probe wrist + exchangeable head,
# 02 receiving port, 03 pass window + shuttle tray, 04 receiving bench + glovebox. UE cm, +X forward, +Y starboard, +Z up, deck Z 0.
# Base = the P1 pieces (candidate-p1-lab-instruments/data/pieces.npz = staging-p0 with the two lab instruments). Named pieces are dropped, new faces
# appended (flag isNew); every other face passes through untouched. Mechanism pivots, angles, travel and the probe pose table are those of P0.
# Colour roles: 'accent' = what the sample touches, 'rail' = what a hand grips.
# Usage: python g1_layout.py <staging-p0 dir> <base pieces.npz> <work dir>
import sys, os, json, math, copy
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
from b2_shape import F, capfan, box, cyl, ring, annulus, cone, tube, bolt, prism, frame4, rim4, Frame, X, Y, Z
P0, BASE, WORK = sys.argv[1:4]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); jl = lambda p: json.load(open(p, encoding='utf-8'))
IS, HS, GL = 'SM_TL26_Interior_Sample', 'SM_TL26_Hull_Sample', 'SM_TL26_Glass'; P_FO, P_HD, P_TRAY, P_LP, P_LL = 'SM_TL26_Probe_Fore', 'SM_TL26_Probe_Head', 'SM_TL26_PassTray', 'SM_TL26_PassLid_Prep', 'SM_TL26_PassLid_Lab'
DROP = {P_FO: None, P_HD: None, P_TRAY: None, P_LP: None, P_LL: None, HS: ['port_collar', 'port_collar_face'], IS: ['port_inner_ring', 'prep_glovebox', 'tray_rail_prep', 'tray_rail_lab'], GL: []}      # None = the whole part is rebuilt
INFO = {}
# ================================================================== 01 probe wrist and exchangeable head (drawn stowed, as P0)
SLEW = np.array([900.0, 280.0]); J1Z = 135.0; L1, L2, L3 = 200.0, 190.0, 45.0; AX = 17.3          # AX = offset of the sampler axis along the joint axis n (P0)
def probe_frames(psi, a1, a2, a3):
    e = np.array([math.cos(math.radians(psi)), math.sin(math.radians(psi)), 0.0]); z = np.array([0, 0, 1.0]); n = np.cross(e, z); d = lambda a: e * math.cos(math.radians(a)) + z * math.sin(math.radians(a))
    def FR(o, x): M = np.eye(4); M[:3, 0] = x; M[:3, 1] = n; M[:3, 2] = np.cross(x, n); M[:3, 3] = o; return M
    J1 = np.array([SLEW[0], SLEW[1], J1Z]); J2 = J1 + L1 * d(a1); J3 = J2 + L2 * d(a2); return {'upper': FR(J1, d(a1)), 'fore': FR(J2, d(a2)), 'head': FR(J3, d(a3))}
F0 = probe_frames(-90.0, 0.0, 180.0, 0.0); f = Frame(F0['fore']); h = Frame(F0['head'])
# forearm: full section b 3..13 from the elbow, then a joggle to a 4 cm blade (b 3..7) for the last 58 cm, where the folded head lies alongside
SLIM0, SLIM1, BSLIM = L2 - 60.0, L2 - 52.0, 7.0
prism(P_FO, 'link', 'probe', [(-8, 3), (SLIM1, 3), (L2 + 6, 3), (L2 + 6, BSLIM), (SLIM1, BSLIM), (SLIM0, 13), (-8, 13)], f.o, f.x, f.n, f.k, -5.0, 5.0, concave_caps=[[0, 1, 4, 5, 6], [1, 2, 3, 4]])
G.cyl(P_FO, 'elbow_hub', 'graphite', f.p(0, -2.4, 0), f.p(0, 13.4, 0), 7.5, 12)                                             # as P0
HUB1, PIN_R, BORE_R, SL0, SL1, CAP0, CAP1 = 7.4, 2.2, 2.6, 7.9, 20.9, 21.3, 22.5
G.cyl(P_FO, 'wrist_hub', 'graphite', f.p(L2, 2.6, 0), f.p(L2, HUB1, 0), 6.5, 12)                                             # short hub: ends before the head's sleeve
G.cyl(P_FO, 'wrist_pin', 'alloy', f.p(L2, HUB1, 0), f.p(L2, CAP0, 0), PIN_R, 12, (False, False)); G.cyl(P_FO, 'wrist_pin_cap', 'alloy', f.p(L2, CAP0, 0), f.p(L2, CAP1, 0), 3.6, 12)
f.box(P_FO, 'wrist_pin_grip', 'rail', (L2 - 4.2, CAP1, -0.9), (L2 + 4.2, CAP1 + 1.2, 0.9), omit=('-y',))                    # T-grip on the pin head: where the pin is pulled
# head: a sleeve turning on the pin, a carrier with two open saddles, the cartridge (sampler rod + sample canister) strapped into them
tube(P_HD, 'wrist_sleeve_rnd', 'graphite', h.p(0, SL0, 0), h.p(0, SL1, 0), 5.6, BORE_R, 16)
h.box(P_HD, 'carrier', 'graphite', (5.2, 9.4, -8.4), (28.0, 10.4, 8.4))
ROD_R, SAD_R, STRAP_R = 6.5, 6.7, 7.5; ARC = [270, 240, 210, 180, 150, 120, 90]
def saddle(a0, a1):
    q = lambda a, b, c: h.p(a, b, c); pa = [(AX + SAD_R * math.cos(math.radians(t)), SAD_R * math.sin(math.radians(t))) for t in ARC]; C0, C1, A, B = (10.4, -8.4), (10.4, 8.4), (AX, -8.4), (AX, 8.4)
    F(P_HD, 'carrier_saddle', 'graphite', [q(a0, *C0), q(a1, *C0), q(a1, *A), q(a0, *A)], -h.k); F(P_HD, 'carrier_saddle', 'graphite', [q(a0, *C1), q(a1, *C1), q(a1, *B), q(a0, *B)], h.k)
    F(P_HD, 'carrier_saddle', 'graphite', [q(a0, *A), q(a1, *A), q(a1, *pa[0]), q(a0, *pa[0])], h.n); F(P_HD, 'carrier_saddle', 'graphite', [q(a0, *pa[-1]), q(a1, *pa[-1]), q(a1, *B), q(a0, *B)], h.n)
    for i in range(len(pa) - 1): m = (np.array(pa[i]) + np.array(pa[i + 1])) / 2; F(P_HD, 'carrier_saddle', 'graphite', [q(a0, *pa[i]), q(a1, *pa[i]), q(a1, *pa[i + 1]), q(a0, *pa[i + 1])], (AX - m[0]) * h.n + (0 - m[1]) * h.k)
    for a, sg in ((a0, -1.0), (a1, 1.0)):
        for tri in ([A, pa[0], C0], [C0, pa[0], pa[1]], [C0, pa[1], pa[2]], [C0, pa[2], pa[3]], [C0, pa[3], C1], [C1, pa[3], pa[4]], [C1, pa[4], pa[5]], [C1, pa[5], pa[6]], [C1, pa[6], B]): F(P_HD, 'carrier_saddle', 'graphite', [q(a, *p) for p in tri], sg * h.x)
def strap(a0, a1):
    th = [-90, -60, -30, 0, 30, 60, 90]; po = [(AX + STRAP_R * math.cos(math.radians(t)), STRAP_R * math.sin(math.radians(t))) for t in th]; pi = [(AX + SAD_R * math.cos(math.radians(t)), SAD_R * math.sin(math.radians(t))) for t in th]
    for i in range(6):
        m = (np.array(po[i]) + np.array(po[i + 1])) / 2; F(P_HD, 'carrier_strap', 'alloy', [h.p(a0, *po[i]), h.p(a1, *po[i]), h.p(a1, *po[i + 1]), h.p(a0, *po[i + 1])], (m[0] - AX) * h.n + m[1] * h.k)
        for a, sg in ((a0, -1.0), (a1, 1.0)): F(P_HD, 'carrier_strap', 'alloy', [h.p(a, *pi[i]), h.p(a, *pi[i + 1]), h.p(a, *po[i + 1]), h.p(a, *po[i])], sg * h.x)
    h.box(P_HD, 'carrier_latch', 'rail', (a0 + 0.2, AX + STRAP_R, -1.4), (a1 - 0.2, AX + STRAP_R + 1.4, 1.4), omit=('-y',))                # latch tab on the strap, towards the service platform
for a0 in (8.0, 23.0): saddle(a0, a0 + 4.0); strap(a0 + 1.0, a0 + 3.0)
G.cyl(P_HD, 'sampler', 'alloy', h.p(7.0, AX, 0), h.p(L3 - 12, AX, 0), ROD_R, 12); G.cyl(P_HD, 'canister', 'accent', h.p(L3 - 11.6, AX, 0), h.p(L3, AX, 0), 9.0, 12)            # canister exactly as P0: same tip, same axis
h.box(P_HD, 'cartridge_grip', 'rail', (13.0, AX - 0.8, -12.3), (22.0, AX + 0.8, -10.7))                                                   # carrying handle on the cartridge (on top when stowed and when delivering)
for a0 in (13.0, 20.6): h.box(P_HD, 'cartridge_grip_post', 'rail', (a0, AX - 0.7, -10.7), (a0 + 1.4, AX + 0.7, -6.3), omit=('-z', '+z'))
INFO['probe'] = {'frame': 'part geometry drawn in the stowed pose; local axes of a link: a along the link from its joint, b along the joint axis n, c = a x n (down for a level link)',
                 'forearm': {'fullSectionB': [3, 13], 'bladeB': [3, BSLIM], 'bladeFromACm': SLIM1, 'joggleACm': [SLIM0, SLIM1], 'wristAtACm': L2, 'bladeLengthFromWristCm': L2 - SLIM1, 'headReachFromWristCm': round(math.hypot(L3, 12.3), 1)},
                 'wrist': {'hubB': [2.6, HUB1], 'pinRadiusCm': PIN_R, 'pinB': [HUB1, CAP0], 'pinCapB': [CAP0, CAP1], 'sleeveB': [SL0, SL1], 'sleeveBoreRadiusCm': BORE_R, 'pinFit': {'radialClearanceCm': round(BORE_R - PIN_R, 2), 'axialClearanceCm': [round(SL0 - HUB1, 2), round(CAP0 - SL1, 2)],
                           'note': 'the only designed fit between the two parts: pin (forearm part) inside the sleeve bore (head part), concentric with the wrist axis, real clearance, no contact'}},
                 'separation': 'everything of the head lies at b >= %.1f, the forearm link and hub at b <= %.1f; the wrist turns about the b axis, so this gap of %.1f cm holds at every wrist angle' % (SL0, HUB1, SL0 - HUB1),
                 'head': {'samplerAxisB': AX, 'tipACm': L3, 'saddlesA': [[8, 12], [23, 27]], 'saddleOpenTowards': '+b = towards the service platform when stowed', 'strapsA': [[9, 11], [24, 26]], 'cartridge': 'sampler rod r 6.5 (a 7..33) + sample canister r 9 (a 33.4..45, as P0)',
                          'gripCentreStowedUECm': [round(v, 2) for v in h.p(17.5, AX, -11.5)], 'pinGripStowedUECm': [round(v, 2) for v in f.p(L2, CAP1 + 0.6, 0)]},
                 'howToChange': 'pull the yellow T-grip to draw the wrist pin for the whole head; or open the two strap latches (yellow tabs) and lift the cartridge by its yellow handle out of the saddles, towards the platform'}
# ================================================================== 02 receiving port: outside seat + guide (inside the P0 collar footprint), inside seat, landing tray
FACE_X, PORT, PR = 758.6, np.array([758.6, 297.3, 125.0]), 28.0; pc = lambda x: (x, PORT[1], PORT[2])
cone(HS, 'port_collar', 'accent', pc(FACE_X - 2), 36.0, pc(FACE_X + 3), 36.0, 20); annulus(HS, 'port_seat', 'alloy', pc(FACE_X + 3), X, 34.6, 36.0, 20, X); annulus(HS, 'port_seal', 'gasket', pc(FACE_X + 3), X, 32.5, 34.6, 20, X)
cone(HS, 'port_guide', 'accent', pc(FACE_X + 3), 32.5, pc(FACE_X), PR, 20, inward=True)                                                 # lead-in from the seat down to the 56 cm bore
annulus(IS, 'port_inner_seal', 'gasket', pc(649.6), X, PR, 31.9, 20, -X); annulus(IS, 'port_inner_seat', 'alloy', pc(649.6), X, 31.9, 35.0, 20, -X)
box(IS, 'port_inner_latch', 'rail', (646.2, 257.6, 119.0), (650.0, 261.4, 131.0), omit=('+x',))                                         # hand latch beside the free edge of the inner door
LAND_O, LAND_I = (604.0, 275.0, 648.0, 320.0), (605.4, 276.4, 646.6, 318.6)
rim4(IS, 'prep_landing', 'alloy', LAND_O, LAND_I, 90.0, 93.0); F(IS, 'prep_landing_pad', 'accent', [(LAND_I[0], LAND_I[1], 90.5), (LAND_I[2], LAND_I[1], 90.5), (LAND_I[2], LAND_I[3], 90.5), (LAND_I[0], LAND_I[3], 90.5)], Z)
INFO['port'] = {'centreUECm': PORT.tolist(), 'boreRadiusCm': PR, 'outside': {'collarRadiusCm': 36.0, 'collarX': [FACE_X - 2, FACE_X + 3], 'seat': 'r 34.6-36 alloy land, r 32.5-34.6 gasket ring under the cover (cover r 34)', 'guide': 'cone from r 32.5 at X 761.6 to the bore r 28 at X 758.6',
                'note': 'all inside the P0 collar footprint (r 36, X <= 761.6): cover, hinge, probe clearances and the bow face are untouched; the outside look A / B stays open'},
                'inside': {'sealRing': 'r 28-31.9 gasket under the inner door (door r 31.5)', 'seatRing': 'r 31.9-35 alloy, flat, 0.4 cm proud of the wall', 'latchUECm': [648.1, 259.5, 125.0],
                           'landingTray': {'outerUECm': list(LAND_O), 'rimTopZ': 93.0, 'padZ': 90.5, 'below': 'the bore bottom is Z 97; the inner door sweeps no lower than Z 93.5'}}}
# ================================================================== 03 pass window: frames, sill cheeks, shorter lids, rails with keepers, end stops, shuttle tray
HY0, HY1, HZ0, HZ1 = 125.0, 185.0, 95.0, 140.0; LIDZ0, LIDZ1, CHK = 99.4, 141.0, 99.2; KY0, KY1 = 130.8, 179.2                           # hatch opening; lid height range; cheek top; gate between the cheeks
for tag, xw, sg in (('prep', 404.0, 1.0), ('lab', 396.0, -1.0)):
    pn = 'pass_frame_' + tag; xf = lambda d, xw=xw, sg=sg: xw + sg * d; bx = lambda d0, d1, xf=xf: (min(xf(d0), xf(d1)), max(xf(d0), xf(d1))); wall = '-x' if sg > 0 else '+x'
    for ya, yb in ((121.0, KY0), (KY1, 189.0)): xa, xb = bx(0, 3.5); box(IS, pn + '_cheek', 'alloy', (xa, ya, 90.0), (xb, yb, CHK), omit=('-z', wall), zones={'+z': 'gasket'})                 # sill cheeks: the lid closes down on them, the tray passes between
    for ya, yb in ((121.0, 122.6), (187.4, 189.0)): xa, xb = bx(0, 1.6); box(IS, pn + '_jamb', 'alloy', (xa, ya, CHK), (xb, yb, 145.8), omit=('-z', '+z', wall))
    xa, xb = bx(0, 3.4); box(IS, pn + '_header', 'alloy', (xa, 121.0, 145.8), (xb, 189.0, 148.6), omit=(wall,))
    xl = xf(0.3); hint = sg * X                                                                                                         # seal land under the lid's lap: sides and top of the opening
    for q in ([(122.6, CHK), (HY0, CHK), (HY0, HZ1), (122.6, 142.4)], [(122.6, 142.4), (HY0, HZ1), (HY1, HZ1), (187.4, 142.4)], [(HY1, CHK), (187.4, CHK), (187.4, 142.4), (HY1, HZ1)]): F(IS, pn + '_land', 'gasket', [(xl, y, z) for y, z in q], hint)
    xa, xb = (409.0, 460.0) if sg > 0 else (340.0, 391.0)                                                                               # rails as P0, now with an outer keeper lip; open underneath, standing on the bench top
    prism(IS, 'tray_rail_' + tag, 'graphite', [(129.4, 90), (134, 90), (134, 95.2), (KY0, 95.2), (KY0, 97.4), (129.4, 97.4)], (0, 0, 0), Y, Z, X, xa, xb, skip=(0,), concave_caps=[[0, 1, 2, 3], [0, 3, 4, 5]])
    prism(IS, 'tray_rail_' + tag, 'graphite', [(180.6, 90), (180.6, 97.4), (KY1, 97.4), (KY1, 95.2), (176, 95.2), (176, 90)], (0, 0, 0), Y, Z, X, xa, xb, skip=(5,), concave_caps=[[0, 1, 2, 3], [0, 3, 4, 5]])
    sa, sb = (458.6, 460.0) if sg > 0 else (340.0, 341.4); box(IS, 'tray_stop_' + tag, 'alloy', (sa, 134.2, 90.0), (sb, 175.8, 98.6), omit=('-z',), zones={('-x' if sg > 0 else '+x'): 'gasket'})   # end stop across the rails, bumper face towards the tray
    part = P_LP if sg > 0 else P_LL; xa, xb = bx(0.5, 3.5); box(part, 'lid', 'accent', (xa, 123.0, LIDZ0), (xb, 187.0, LIDZ1))          # lid: pivot and swing as P0, bottom edge above the tray, top edge 1 cm under the hinge line
    for ya in (146.0, 162.6): xa, xb = bx(3.5, 5.3); box(part, 'lid_grip_post', 'rail', (xa, ya, 103.2), (xb, ya + 1.4, 104.6), omit=('-x', '+x'))
    xa, xb = bx(5.1, 6.7); box(part, 'lid_grip', 'rail', (xa, 145.0, 103.0), (xb, 165.0, 104.8))
TX0, TX1, TY0, TY1, TZ0, TDECK, TTOP = 408.0, 458.0, 131.2, 178.8, 95.6, 97.6, 99.0; REC = (421.0, 143.0, 445.0, 167.0); RECZ = 96.4       # shuttle tray at t0 (prep side): same X extent and centre as the P0 plate
for xa in (TX0, TX1 - 1.2):
    box(P_TRAY, 'tray_end', 'alloy', (xa, TY0, TZ0), (xa + 1.2, TY1, 97.8), omit=('+z',)); box(P_TRAY, 'tray_grip', 'rail', (xa, TY0, 97.8), (xa + 1.2, TY1, TTOP), omit=('-z',))    # end plates close the gate between the cheeks; yellow top lip = push / pull grip
PX0, PX1 = TX0 + 1.2, TX1 - 1.2; OUT = [(PX0, TY0), (PX1, TY0), (PX1, TY1), (PX0, TY1)]; INN = [(REC[0], REC[1]), (REC[2], REC[1]), (REC[2], REC[3]), (REC[0], REC[3])]
frame4(P_TRAY, 'tray', 'alloy', OUT, INN, lambda x, y: (x, y, TDECK), Z); F(P_TRAY, 'tray', 'alloy', [(PX0, TY0, TZ0), (PX1, TY0, TZ0), (PX1, TY1, TZ0), (PX0, TY1, TZ0)], -Z)
for yy, hy in ((TY0, -1.0), (TY1, 1.0)): F(P_TRAY, 'tray', 'alloy', [(PX0, yy, TZ0), (PX1, yy, TZ0), (PX1, yy, TDECK), (PX0, yy, TDECK)], hy * Y)
rc = np.array([(REC[0] + REC[2]) / 2, (REC[1] + REC[3]) / 2, 97.0])
for k in range(4): a, b = INN[k], INN[(k + 1) % 4]; m = np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 97.0]); F(P_TRAY, 'tray_seat', 'accent', [(*a, RECZ), (*b, RECZ), (*b, TDECK), (*a, TDECK)], rc - m)
F(P_TRAY, 'tray_seat', 'accent', [(*INN[0], RECZ), (*INN[1], RECZ), (*INN[2], RECZ), (*INN[3], RECZ)], Z)
INFO['passWindow'] = {'openingUECm': {'y': [HY0, HY1], 'z': [HZ0, HZ1], 'x': [396.0, 404.0]}, 'lid': {'y': [123.0, 187.0], 'z': [LIDZ0, LIDZ1], 'thicknessCm': 3.0, 'pivotAndSwing': 'as P0 (mechanisms.json unchanged)', 'grip': 'yellow pull bar 20 cm on the room face',
                      'why': 'the P0 lid (Z 93..142) cut through the tray and the rails while swinging (5 to 25 degrees) and its top corner entered the wall at 100 degrees; the bottom edge now stays above the tray (top Z 99.0) and the top edge 1 cm under the hinge line'},
                      'sillCheeks': {'y': [[121.0, KY0], [KY1, 189.0]], 'topZ': CHK, 'gateWidthCm': KY1 - KY0}, 'frame': 'jambs 1.6 cm proud, header 3.4 cm proud above the lid sweep, gasket land 0.3 cm proud under the lid lap',
                      'rails': {'y': [[129.4, 134.0], [176.0, 180.6]], 'runningTopZ': 95.2, 'keeperTopZ': 97.4, 'xPrep': [409.0, 460.0], 'xLab': [340.0, 391.0]}, 'stops': {'prepX': [458.6, 460.0], 'labX': [340.0, 341.4], 'topZ': 98.6},
                      'tray': {'atT0UECm': {'min': [TX0, TY0, TZ0], 'max': [TX1, TY1, TTOP]}, 'travelCm': 66.0, 'centreT0': [433.0, 155.0], 'centreT1': [367.0, 155.0], 'seat': {'recessUECm': list(REC), 'floorZ': RECZ, 'depthCm': TDECK - RECZ, 'sizeCm': [24.0, 24.0]},
                               'endPlates': 'both ends, Z %.1f..%.1f; with the lid closed the plate on that side fills the gate between the cheeks (0.4 cm side gaps, 0.4 cm under the lid)' % (TZ0, TTOP),
                               'isolation': 'the room where the tray is parked is closed by lid + cheeks + tray end plate; the lid of the other room alone leaves the gate (48.4 x 4.4 cm) open, so one complete barrier always stands between the rooms'}}
# ================================================================== 04 glovebox beside the port (moved clear of the inner door), on the P0 bench
GY0, GY1, GX0, GX1, GZT, GZB = 345.0, 418.0, 598.0, 646.0, 148.0, 112.0; S0 = np.array([GX0, GZB]); S1 = np.array([616.0, GZT]); SL = float(np.linalg.norm(S1 - S0)); US = (S1 - S0) / SL; NS = np.array([-US[1], US[0]])
spt = lambda s, y, off=0.0: np.array([S0[0] + s * US[0] + off * NS[0], y, S0[1] + s * US[1] + off * NS[1]]); NS3 = np.array([NS[0], 0, NS[1]])
prism(IS, 'prep_glovebox', 'liner_prep', [(GX0, 90), (GX1, 90), (GX1, GZT), (616.0, GZT), (GX0, GZB)], (0, 0, 0), X, Z, Y, GY0, GY1, skip=(0, 3))
WO = [(0.0, GY0), (0.0, GY1), (SL, GY1), (SL, GY0)]; WI = [(3.0, GY0 + 4), (3.0, GY1 - 4), (SL - 3.0, GY1 - 4), (SL - 3.0, GY0 + 4)]; frame4(IS, 'prep_glovebox_window_frame', 'alloy', WO, WI, lambda s, y: spt(s, y), NS3)
F(GL, 'pane_glovebox', 'glass', [spt(*WI[0], -0.4), spt(*WI[1], -0.4), spt(*WI[2], -0.4), spt(*WI[3], -0.4)], NS3)
CH = [(600.0, 91.0), (644.0, 91.0), (644.0, 146.0), (617.0, 146.0), (600.0, GZB - 0.4)]; cch = np.array([622.0, (GY0 + GY1) / 2, 118.0])       # chamber lining seen through the window
for k in (0, 1, 2, 4): a, b = CH[k], CH[(k + 1) % 5]; G.face(IS, 'prep_glovebox_chamber', 'ceramic', [(a[0], GY0 + 2, a[1]), (b[0], GY0 + 2, b[1]), (b[0], GY1 - 2, b[1]), (a[0], GY1 - 2, a[1])], cch, False)
for yy in (GY0 + 2, GY1 - 2): G.fan(IS, 'prep_glovebox_chamber', 'ceramic', [(p[0], yy, p[1]) for p in CH], cch, False)
PAD = (624.0, 381.5); PADZ = 94.0; cyl(IS, 'prep_glovebox_pad_rnd', 'accent', (*PAD, 91.0), (*PAD, PADZ), 9.0, 16, (False, True))                    # parking pad inside, between the two gloves
GPORT = [(363.5, 101.0), (399.5, 101.0)]
for yc, zc in GPORT:
    cone(IS, 'prep_glovebox_port_rnd', 'alloy', (GX0, yc, zc), 9.2, (GX0 - 1.4, yc, zc), 9.2, 16); annulus(IS, 'prep_glovebox_port_rnd', 'alloy', (GX0 - 1.4, yc, zc), X, 7.4, 9.2, 16, -X)
    cone(IS, 'prep_glovebox_cuff_rnd', 'gasket', (GX0 - 1.4, yc, zc), 7.4, (GX0 - 0.6, yc, zc), 7.4, 16, inward=True); G.fan(IS, 'prep_glovebox_cuff_rnd', 'gasket', ring((GX0 - 0.6, yc, zc), X, 7.4, 16), (GX0 - 50, yc, zc), False, centre=(GX0 - 0.6, yc, zc))
    cone(IS, 'prep_glovebox_glove_rnd', 'gasket', (600.0, yc, zc), 6.0, (615.0, yc, zc - 5), 3.6, 12); G.fan(IS, 'prep_glovebox_glove_rnd', 'gasket', ring((615.0, yc, zc - 5), (15, 0, -5), 3.6, 12), (600.0, yc, zc), True, centre=(615.0, yc, zc - 5))
box(IS, 'prep_glovebox_hatch', 'alloy', (606.0, GY0 - 1.4, 98.0), (632.0, GY0, 126.0), omit=('+y',))                                    # side hatch towards the landing tray
for za in (105.0, 117.4): box(IS, 'prep_glovebox_hatch_grip_post', 'rail', (618.0, GY0 - 2.6, za), (620.0, GY0 - 1.4, za + 1.6), omit=('-y', '+y'))
box(IS, 'prep_glovebox_hatch_grip', 'rail', (617.8, GY0 - 3.8, 104.0), (620.2, GY0 - 2.4, 120.0))
INFO['glovebox'] = {'bodyUECm': {'min': [GX0, GY0, 90.0], 'max': [GX1, GY1, GZT]}, 'p0BodyUECm': {'min': [598.0, 330.0, 90.4], 'max': [646.0, 415.0, 150.0]}, 'moved': 'starts at Y 345 instead of 330: the P0 box stood in the swing of the inner port door (door open reaches Y 338.5)',
                    'window': {'slopeDeg': round(math.degrees(math.atan2(US[1], US[0])), 1), 'openingCm': [round(SL - 6, 1), GY1 - GY0 - 8], 'pane': 'pane_glovebox in SM_TL26_Glass (installed two-sided glass slot)'},
                    'glovePorts': {'centresUECm': [[GX0, y, z] for y, z in GPORT], 'clearRadiusCm': 7.4, 'spacingCm': GPORT[1][0] - GPORT[0][0]}, 'parkingPad': {'centreUECm': [*PAD, PADZ], 'diameterCm': 18.0, 'heightOverChamberFloorCm': PADZ - 91.0}, 'frontBandTopZ': GZB,
                    'sideHatch': {'faceY': GY0 - 1.4, 'x': [606.0, 632.0], 'z': [98.0, 126.0], 'gripUECm': [619.0, GY0 - 3.1, 112.0], 'state': 'static, drawn closed'},
                    'workZone': 'operator at the forward bench facing +X: receiving port and landing tray at Y 275-320, side hatch of the glovebox at Y 343.6, window above the two glove ports, parking pad between the gloves; then left along the bench top to the shuttle tray at the pass window'}
# ================================================================== merge
D = np.load(BASE); n0 = D['n']; off = np.r_[0, np.cumsum(n0)]; part0 = D['part'].astype(str); piece0 = D['piece'].astype(str); drop = np.zeros(len(n0), bool)
for p, names in DROP.items(): drop |= (part0 == p) if names is None else ((part0 == p) & np.isin(piece0, names))
for p, names in DROP.items():
    if names: assert set(names) <= set(piece0[part0 == p]), (p, names)
keep = np.flatnonzero(~drop); new = G.FACES; assert {f_['part'] for f_ in new} <= set(DROP), {f_['part'] for f_ in new} - set(DROP)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0[keep], [len(f_['pts']) for f_ in new]], pts=np.r_[np.concatenate([D['pts'][off[i]:off[i + 1]] for i in keep]), np.concatenate([f_['pts'] for f_ in new])],
                    part=np.r_[part0[keep], [f_['part'] for f_ in new]], piece=np.r_[piece0[keep], [f_['piece'] for f_ in new]], zone=np.r_[D['zone'].astype(str)[keep], [f_['zone'] for f_ in new]], isNew=np.r_[np.zeros(len(keep), bool), np.ones(len(new), bool)])
tri = lambda mask_n: int(sum(v - 2 for v in mask_n)); REISSUE = {}
for p in DROP:
    nf = [f_ for f_ in new if f_['part'] == p]; REISSUE[p] = {'base': 'candidate-p1-lab-instruments' if p == IS else 'staging-p0', 'droppedPieces': 'whole part' if DROP[p] is None else DROP[p], 'droppedFaces': int((drop & (part0 == p)).sum()), 'newFaces': len(nf),
                                                             'newPieces': sorted({f_['piece'] for f_ in nf}), 'trianglesBase': tri(n0[part0 == p]), 'triangles': tri(n0[(part0 == p) & ~drop]) + tri([len(f_['pts']) for f_ in nf])}
# collision proposal: the two walls split round their openings exactly as the isolated host verified (Automation/Evidence/TL26SurveyP0/collision-repair.json); glovebox box moved
C = jl(os.path.join(P0, 'data', 'collision-proposal.json')); C2 = copy.deepcopy(C); diff = {'removed': [], 'added': [], 'changed': []}
def split(name, lo_ok, parts):
    L = C2['bulkheads']; i = next(k for k, b in enumerate(L) if b['name'] == name and lo_ok(b)); diff['removed'].append(L[i]); L[i:i + 1] = parts; diff['added'] += parts
bx = lambda name, lo, hi: {'name': name, 'min': [float(v) for v in lo], 'max': [float(v) for v in hi]}
split('bulkhead_prep', lambda b: b['min'][1] < 100, [bx('bulkhead_prep_0', (396, 89, 0), (404, HY0, 230)), bx('bulkhead_prep_1', (396, HY1, 0), (404, 360, 230)), bx('bulkhead_prep_2', (396, HY0, 0), (404, HY1, HZ0)), bx('bulkhead_prep_3', (396, HY0, HZ1), (404, HY1, 230))])
split('prep_forward_wall', lambda b: True, [bx('prep_forward_wall_0', (650, 119, 0), (660, PORT[1] - PR, 230)), bx('prep_forward_wall_1', (650, PORT[1] + PR, 0), (660, 541, 230)), bx('prep_forward_wall_2', (650, PORT[1] - PR, 0), (660, PORT[1] + PR, PORT[2] - PR)),
                                         bx('prep_forward_wall_3', (650, PORT[1] - PR, PORT[2] + PR), (660, PORT[1] + PR, 230))])
g = next(b for b in C2['furniture'] if b['name'] == 'prep_glovebox'); old = copy.deepcopy(g); g['min'] = [GX0 - 1.4, GY0 - 3.8, 90.0]; g['max'] = [GX1, GY1, GZT]; diff['changed'].append({'from': old, 'to': copy.deepcopy(g)})
C2['counts'] = {k: len(C2[k]) for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')}; C2['counts']['total'] = sum(C2['counts'].values()); C2['revision'] = 'TL26-BATCH-02 group 1: over staging-p0'
json.dump(C2, open(os.path.join(WORK, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-collision-diff/1', 'base': 'staging-p0/data/collision-proposal.json', 'baseCounts': C.get('counts'), 'counts': C2['counts'], **diff, 'sampleSweeps': [{'wall': 'bulkhead_prep', 'centreLine': [[389.0, 155.0, 107.0], [411.0, 155.0, 107.0]], 'radiusCm': 1.0},
           {'wall': 'prep_forward_wall', 'centreLine': [[644.0, 297.3, 125.0], [666.0, 297.3, 125.0]], 'radiusCm': 1.0}]}, open(os.path.join(WORK, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-batch02-group/1', 'group': 1, 'items': ['01 probe wrist and exchangeable head', '02 receiving port', '03 pass window and shuttle tray', '04 receiving bench and glovebox'], 'frame': 'UE cm, +X forward, +Y starboard, +Z up, deck Z 0',
           'reissue': REISSUE, 'colourRoles': {'accent': 'what the sample touches: canister, port collar and guide, landing pad, tray seat, parking pad, lids of the pass window', 'rail': 'what a hand grips: pin T-grip, strap latches, cartridge handle, port latch, lid pull bars, tray end lips, hatch handle'}, **INFO},
          open(os.path.join(WORK, 'data', 'group.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('G1_LAYOUT new faces', len(new)); print({p: (v['trianglesBase'], v['triangles'], v['droppedFaces'], v['newFaces']) for p, v in REISSUE.items()}); print(C2['counts'])
