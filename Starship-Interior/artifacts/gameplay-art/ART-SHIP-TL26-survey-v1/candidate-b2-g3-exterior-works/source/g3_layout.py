# ART-SHIP-TL26 TL26-BATCH-02 group 3 (Claude): reading the survey ship from outside. Items 09 neck between the two hulls, 10 probe service
# platform and ladder, 11 roof survey sensor, 12 stern propulsion and radiators. UE cm, +X forward, +Y starboard, +Z up, deck Z 0, ground Z -205.
# Base = the group 2 pieces (candidate-b2-g2-crew-stations/data/pieces.npz). Named pieces are dropped, new faces appended (isNew = this group's
# faces); every other face passes through untouched. No mechanism changes: the four neck leaves, their 51 cm slides and the probe poses are P0.
# Usage: python g3_layout.py <staging-p0 dir> <base pieces.npz> <base collision-proposal.json> <work dir>
import sys, os, json, math, copy
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
from b2_shape import F, capfan, box, cyl, ring, annulus, cone, tube, bolt, prism, frame4, rim4, Frame, X, Y, Z
P0, BASE, BASEC, WORK = sys.argv[1:5]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); jl = lambda p: json.load(open(p, encoding='utf-8'))
NK, PLT, HS, HC = 'SM_TL26_Neck', 'SM_TL26_ServicePlatform', 'SM_TL26_Hull_Sample', 'SM_TL26_Hull_Crew'; LSA, LSB = 'SM_TL26_DoorNeckSampleA', 'SM_TL26_DoorNeckSampleB'
YC, ZC, RC = -270.0, 85.0, 210.0; YS, ZS, RS = 330.0, 105.0, 250.0; GROUND = -205.0; rb_c = lambda x: RC if x >= -200 else RC + (170 - RC) * (-200 - x) / 840.0
DROP = {NK: ['tunnel_wall'], LSA: None, LSB: None, PLT: [], HS: ['sensor_base'], HC: ['nozzle_0', 'nozzle_1', 'radiator_port', 'radiator_starboard', 'radiator_standoff_port', 'radiator_standoff_starboard', 'thruster_aft']}; INFO = {}
# ================================================================== 09 neck: thresholds, headers, pocket slots inside; pocket covers and flange bolts outside
NX0, NX1, NZ1 = 200.0, 300.0, 205.0; DOORY = {'crew': -52.0, 'sample': 78.0}; TH = 1.2; TRK = {'crew': {-1.0: 2.6, 1.0: 2.6}, 'sample': {-1.0: 2.6, 1.0: 1.8}}        # half width of the leaf track each side of the door plane (the sample hull skin is 2 cm from its door plane)
LEAFY = {'sample': (76.0, 79.4)}
for part, xa, xb in ((LSA, NX0, 250.0), (LSB, 250.0, NX1)): box(part, 'leaf', 'door', (xa + 0.3, LEAFY['sample'][0], 0.4), (xb - 0.3, LEAFY['sample'][1], NZ1 - 0.4))      # sample-side leaves 0.6 cm thinner on the hull side: the P0 leaf (Y 76..80) touched the hull skin (Y 80.0 at Z 105) inside its pocket
for tag, yy in DOORY.items():
    for sg in (-1.0, 1.0):                                       # threshold ramps and header strips either side of the leaf track (the leaves run between them)
        hw = TRK[tag][sg]; ya, yb = sorted((yy + sg * hw, yy + sg * (hw + 4.4)))
        prism(NK, 'threshold_' + tag, 'ring', [(yy + sg * (hw + 4.4), 0.0), (yy + sg * hw, 0.0), (yy + sg * hw, TH), (yy + sg * (hw + 1.4), TH)], (0, 0, 0), Y, Z, X, NX0, NX1, skip=(0,), caps=(False, False))
        box(NK, 'door_header_' + tag, 'ring', (NX0, ya, NZ1 - TH), (NX1, yb, NZ1), omit=('+z', '-x', '+x'))
    F(NK, 'threshold_seal_' + tag, 'gasket', [(NX0, yy - TRK[tag][-1.0], 0.2), (NX1, yy - TRK[tag][-1.0], 0.2), (NX1, yy + TRK[tag][1.0], 0.2), (NX0, yy + TRK[tag][1.0], 0.2)], Z)        # dark track under the leaves (leaf bottom Z 0.4)
    for xw, hint in ((NX0, X), (NX1, -X)):                       # leaf pocket in each side wall: a real slot (the wall is rebuilt round it below), dark reveal 52 cm deep, bright jamb strips 0.2 cm proud beside it
        xs = xw + 0.2 * hint[0]; xk = xw - 52.0 * hint[0]
        for sg in (-1.0, 1.0):
            hw = TRK[tag][sg]; ya, yb = sorted((yy + sg * hw, yy + sg * (hw + 4.4))); F(NK, 'pocket_jamb_' + tag, 'ring', [(xs, ya, TH), (xs, yb, TH), (xs, yb, NZ1 - TH), (xs, ya, NZ1 - TH)], hint)
            F(NK, 'pocket_reveal_' + tag, 'gasket', [(xw, yy + sg * hw, 0.2), (xk, yy + sg * hw, 0.2), (xk, yy + sg * hw, NZ1 - 0.2), (xw, yy + sg * hw, NZ1 - 0.2)], -sg * Y)
        F(NK, 'pocket_reveal_' + tag, 'gasket', [(xk, yy - TRK[tag][-1.0], 0.2), (xk, yy + TRK[tag][1.0], 0.2), (xk, yy + TRK[tag][1.0], NZ1 - 0.2), (xk, yy - TRK[tag][-1.0], NZ1 - 0.2)], hint)
D = np.load(BASE); n0 = D['n']; off = np.r_[0, np.cumsum(n0)]; part0 = D['part'].astype(str); piece0 = D['piece'].astype(str)
for xw, hint in ((NX0, X), (NX1, -X)):                           # tunnel side walls rebuilt with the two leaf slots: the P0 wall was one closed fan, so the leaves slid through it
    P = np.unique(np.concatenate([D['pts'][off[i]:off[i + 1]] for i in np.flatnonzero((part0 == NK) & (piece0 == 'tunnel_wall'))]).round(6), axis=0); P = P[np.abs(P[:, 0] - xw) < 1e-6]
    crew = sorted([tuple(p) for p in P if p[1] < -60.0], key=lambda p: p[2]); samp = sorted([tuple(p) for p in P if p[1] > 86.0], key=lambda p: p[2]); assert len(crew) + len(samp) == len(P) - 1, (len(crew), len(samp), len(P))
    zb, zt = crew[0][2], crew[-1][2]; assert abs(samp[0][2] - zb) < 1e-6 and abs(samp[-1][2] - zt) < 1e-6; yc0, yc1, ys0, ys1 = DOORY['crew'] - TRK['crew'][-1.0], DOORY['crew'] + TRK['crew'][1.0], DOORY['sample'] - TRK['sample'][-1.0], DOORY['sample'] + TRK['sample'][1.0]
    def side_piece(arc, yl):                                      # between a hull arc (bulging towards the slot) and the straight slot edge: fans from the two slot corners, split at the apex of the arc
        m = min(range(len(arc)), key=lambda i: abs(arc[i][1] - yl)); b0, b1 = (xw, yl, zb), (xw, yl, zt)
        for i in range(m): F(NK, 'tunnel_wall', 'liner', [b0, arc[i], arc[i + 1]], hint)
        F(NK, 'tunnel_wall', 'liner', [b0, arc[m], b1], hint)
        for i in range(m, len(arc) - 1): F(NK, 'tunnel_wall', 'liner', [b1, arc[i], arc[i + 1]], hint)
    side_piece(crew, yc0); F(NK, 'tunnel_wall', 'liner', [(xw, yc1, zb), (xw, ys0, zb), (xw, ys0, zt), (xw, yc1, zt)], hint); side_piece(samp, ys1)
COV = [(-46.0, -22.0), (44.0, 68.0)]                             # outside: bolted access covers over the four leaf pockets (fore and aft faces of the tube)
for xf, sg in ((140.0, -1.0), (360.0, 1.0)):
    for ya, yb in COV:
        xa, xb = sorted((xf, xf + sg * 1.0)); box(NK, 'pocket_cover', 'alloy', (xa, ya, 28.0), (xb, yb, 182.0), omit=('+x' if sg < 0 else '-x',))
        for yb_ in (ya + 3.0, yb - 3.0):
            for zb in (36.0, 174.0): bolt(NK, 'pocket_cover_bolt', (xf + sg * 1.0, yb_, zb), sg * X, 1.3, 0.8)
ycrew_o = lambda z: YC + math.sqrt(max(RC ** 2 - (z - ZC) ** 2, 0)); ysamp_o = lambda z: YS - math.sqrt(max(RS ** 2 - (z - ZS) ** 2, 0))
SEC = [(140, 2), (140, 208), (170, 238), (330, 238), (360, 208), (360, 2), (330, -28), (170, -28)]; S7 = 1.07; nb = 0
for side, yfn, sg in (('crew', ycrew_o, 1.0), ('sample', ysamp_o, -1.0)):          # flange bolts on the two end rings (ring band = offsets -4 .. 10 cm from the hull skin, section scaled 1.07)
    for j in range(8):
        a, b = SEC[j], SEC[(j + 1) % 8]
        for t in (0.5,):
            x = 250 + (a[0] + (b[0] - a[0]) * t - 250) * S7; z = 105 + (a[1] + (b[1] - a[1]) * t - 105) * S7; e = np.array([b[0] - a[0], 0.0, b[1] - a[1]]); n = np.array([e[2], 0.0, -e[0]]); n /= np.linalg.norm(n)
            if n @ np.array([x - 250, 0, z - 105]) < 0: n = -n
            bolt(NK, 'end_ring_bolt', (x, yfn(z) + sg * 3.0, z), n, 1.5, 1.0); nb += 1
INFO['neck'] = {'tunnelUECm': {'x': [NX0, NX1], 'z': [0.0, NZ1]}, 'doorPlanesY': DOORY, 'leafTrack': {'crewY': [-54.6, -49.4], 'sampleY': [75.4, 79.8], 'crewLeafY': [-54.0, -50.0], 'sampleLeafY': list(LEAFY['sample']), 'sampleLeafChange': 'P0 leaf Y 76..80 touched the sample hull skin inside its pocket; now Y 76..79.4 (pivot-free slide and travel unchanged)'}, 'threshold': {'heightCm': TH, 'y': 'ramps from 7.0 to 2.6 cm either side of each door plane', 'walkable': 'well under the 30 cm step of the capsule'},
                'header': 'strips at the ceiling either side of each leaf track', 'pocketSlots': 'a real slot (5.2 cm wide on the crew side, 4.4 cm on the sample side) in both side walls at each door, with a dark reveal 52 cm deep (the leaves slide 51 cm); bright jamb strips 0.2 cm proud beside it (clear width 100 -> 99.6 cm on those strips only)',
                'outside': {'pocketCovers': 4, 'coverUECm': {'x': [139.0, 140.0, 360.0, 361.0], 'y': COV, 'z': [28.0, 182.0]}, 'endRingBolts': nb}, 'isolation': 'two doors of two leaves each; thresholds and jambs mark the two isolation planes Y -52 and Y 78'}
# ================================================================== 10 service platform and ladder: grab loops, post feet, toe boards, landing nosing, knee struts, hanger
PZ0, PZ1 = -12.0, -6.0; RAILS = [((878.0, -40.0), (878.0, 258.0)), ((702.0, -40.0), (702.0, 50.0)), ((774.0, 258.0), (774.0, 134.0))]; POSTS = set(); feet = 0
for k, (a, b) in enumerate(RAILS):
    a, b = np.array(a), np.array(b); L = np.linalg.norm(b - a); d = (b - a) / L; npost = max(2, int(round(L / 95)) + 1)
    for i in range(npost):
        p = a + d * L * i / (npost - 1); kk = (round(float(p[0]) / 6), round(float(p[1]) / 6))
        if kk not in POSTS: POSTS.add(kk); box(PLT, 'rail_post_foot', 'alloy', (p[0] - 5.0, p[1] - 5.0, PZ1), (p[0] + 5.0, p[1] + 5.0, PZ1 + 1.4), omit=('-z',)); feet += 1          # base plate under every rail post
    lo = np.minimum(a, b); hi = np.maximum(a, b); inward = -1.0 if a[0] > 800 else 1.0                                                 # toe board on the platform side of the rail line
    xa, xb = sorted((a[0] + inward * 1.2, a[0] + inward * 2.2)); box(PLT, 'toe_board', 'alloy', (xa, lo[1] + 5.4, PZ1), (xb, hi[1] - 5.4, PZ1 + 10.0), omit=('-z',))
LAD = (60.0, 104.0)
for yy in LAD:                                                   # grab loop at the head of each ladder stringer, onto the deck
    box(PLT, 'ladder_grab', 'rail', (697.0, yy - 2.0, 90.6), (718.0, yy + 2.0, 95.0), omit=('-x',)); box(PLT, 'ladder_grab_post', 'rail', (714.4, yy - 1.8, PZ1), (718.0, yy + 1.8, 90.6), omit=('-z', '+z'))
    box(PLT, 'rail_post_foot', 'alloy', (711.2, yy - 5.0, PZ1), (721.2, yy + 5.0, PZ1 + 1.4), omit=('-z',)); feet += 1
box(PLT, 'landing_nosing', 'ring', (700.4, LAD[0] + 2.6, PZ1), (704.0, LAD[1] - 2.6, PZ1 + 0.8), omit=('-z',))                          # bright edge where the ladder lands on the deck
def strut(piece, zone, a, b, half):
    a, b = np.asarray(a, float), np.asarray(b, float); u = (b - a) / np.linalg.norm(b - a); v = np.cross(u, X); v /= np.linalg.norm(v); G.frame_box(PLT, piece, zone, a, (u, X, v), (0.0, -half, -half), (float(np.linalg.norm(b - a)), half, half))
hull_y = lambda z: YC + math.sqrt(RC ** 2 - (z - ZC) ** 2)
for xb_ in (720.0, 860.0):                                       # knee struts from the two main beams down to the crew hull
    zb = -64.0; strut('knee_strut', 'graphite', (xb_, -24.0, -36.0), (xb_, hull_y(zb) - 2.0, zb), 3.0)
    yh = hull_y(zb); n = np.array([0.0, yh - YC, zb - ZC]); n /= np.linalg.norm(n); t = np.array([0.0, -n[2], n[1]]); G.frame_box(PLT, 'knee_pad', 'alloy', np.array([xb_, yh, zb]), (X, t, n), (-8.0, -9.0, -0.6), (8.0, 9.0, 1.6))
box(PLT, 'beam_hanger', 'graphite', (858.0, 276.0, -12.2), (862.0, 280.0, 62.0), omit=('-z', '+z'))                                     # hanger from the probe beam down to the free end of the fore beam
box(PLT, 'beam_hanger_tie', 'graphite', (857.0, 257.6, -30.0), (863.0, 282.0, -12.4))
INFO['platform'] = {'deckTopZ': PZ1, 'railPostFeet': feet, 'toeBoards': {'heightCm': 10.0, 'thicknessCm': 1.0, 'rails': 3, 'position': 'inside the 4.4 cm width of the rail bars, so the walking width is as P0'}, 'ladder': {'stringersY': list(LAD), 'grabLoops': {'x': [697.0, 718.0], 'topZ': 95.0, 'aboveDeckCm': 95.0 - PZ1, 'clearBetweenCm': LAD[1] - LAD[0] - 4.0}, 'landingNosingX': [700.4, 704.0]},
                    'support': {'kneeStruts': {'beamsAtX': [720.0, 860.0], 'fromUECm': [-24.0, -36.0], 'toHullUECm': [round(hull_y(-64.0), 1), -64.0], 'sectionCm': 6.0}, 'hanger': {'x': [858.0, 862.0], 'y': [276.0, 280.0], 'z': [-12.2, 62.0], 'from': 'underside of the probe beam (Z 62)', 'to': 'tie under the free end of the fore beam'}}}
# ================================================================== 11 roof survey sensor (sample hull roof at X 300): split base, optical window with a hood, service seam
ztop_s = lambda dy: ZS + math.sqrt(RS ** 2 - dy ** 2); SC0 = (300.0, YS); ZR = ztop_s(0)
cyl(HS, 'sensor_base', 'graphite', (*SC0, ztop_s(46) - 4), (*SC0, ZR + 12.0), 46.0, 20, (False, False)); annulus(HS, 'sensor_base', 'graphite', (*SC0, ZR + 12.0), Z, 43.0, 46.0, 20, Z)
cone(HS, 'sensor_base_seam', 'gasket', (*SC0, ZR + 12.0), 43.0, (*SC0, ZR + 14.0), 43.0, 20)                                           # the split line of the removable base
annulus(HS, 'sensor_base_flange', 'alloy', (*SC0, ZR + 14.0), Z, 43.0, 46.0, 20, -Z); cyl(HS, 'sensor_base_flange', 'alloy', (*SC0, ZR + 14.0), (*SC0, ZR + 22.0), 46.0, 20, (False, True))
for k in range(8): a = math.radians(22.5 + 45 * k); bolt(HS, 'sensor_base_bolt', (SC0[0] + 40.0 * math.cos(a), SC0[1] + 40.0 * math.sin(a), ZR + 22.0), Z, 1.6, 1.0)
WX0, WX1, WHY, WZ0, WZ1 = 300.0 + 28.0, 300.0 + 36.0, 15.0, ZR + 25.0, ZR + 41.0                                                         # optics box on the forward side of the drum (drum radius 34)
box(HS, 'sensor_window_housing', 'alloy', (WX0, YS - WHY, WZ0), (WX1, YS + WHY, WZ1), omit=('-x', '+z'), zones={'+x': 'gasket'})
F(HS, 'sensor_window', 'screen', [(WX1 + 0.3, YS - WHY + 2.0, WZ0 + 2.0), (WX1 + 0.3, YS + WHY - 2.0, WZ0 + 2.0), (WX1 + 0.3, YS + WHY - 2.0, WZ1 - 2.0), (WX1 + 0.3, YS - WHY + 2.0, WZ1 - 2.0)], X)
box(HS, 'sensor_hood', 'graphite', (WX0 + 2.0, YS - WHY - 1.5, WZ1), (WX1 + 6.5, YS + WHY + 1.5, WZ1 + 1.6), omit=())                 # light hood: roof and two cheeks over the window
for sg in (-1.0, 1.0): ya, yb = sorted((YS + sg * (WHY + 0.4), YS + sg * (WHY + 1.5))); box(HS, 'sensor_hood', 'graphite', (WX1, ya, WZ0 + 4.0), (WX1 + 5.5, yb, WZ1), omit=('+z', '-x'))
F(HS, 'sensor_service_seam', 'gasket', [(300.0 - 34.4, YS - 1.2, ZR + 23.0), (300.0 - 34.4, YS + 1.2, ZR + 23.0), (300.0 - 34.4, YS + 1.2, ZR + 43.5), (300.0 - 34.4, YS - 1.2, ZR + 43.5)], -X)       # service seam on the aft side of the drum
for zz in (ZR + 28.0, ZR + 37.0): box(HS, 'sensor_service_latch', 'rail', (300.0 - 36.2, YS - 4.0, zz), (300.0 - 34.0, YS + 4.0, zz + 2.4), omit=('+x',))
INFO['sensor'] = {'centreUECm': list(SC0), 'roofZ': round(ZR, 2), 'topZ': round(ZR + 58.0, 2), 'p0TopZ': round(ZR + 58.0, 2), 'footprintRadiusCm': 46.0, 'kept': ['sensor_drum', 'sensor_eye'],
                  'base': 'two tiers with a dark split line at 12-14 cm and eight bolts on the upper flange: the unit lifts off its base', 'window': {'looksTowards': '+X (forward, over the bow and the sampling zone)', 'centreUECm': [WX1 + 0.3, YS, round((WZ0 + WZ1) / 2, 1)], 'sizeCm': [2 * WHY - 4, WZ1 - WZ0 - 4]},
                  'hood': {'beyondWindowCm': 6.2, 'outerX': WX1 + 6.5, 'note': 'its corners stay inside the P0 footprint radius of 46 cm'}, 'serviceSeam': 'on the aft side of the drum, two yellow latches'}
# ================================================================== 12 stern: main nozzles with a heat gap and an inner lip, thruster blocks with a nozzle ring, radiators on feet
GAPX = (-1092.0, -1104.0)                                         # the nozzle roots are buried in the tail dome up to about X -1083: the gap ring sits just aft of where they come out
for k, yy in enumerate((YC - 78.0, YC + 78.0)):
    ro = lambda x: 50.0 + 10.0 * (-1060.0 - x) / 240.0; prof = [(-1060.0, ro(-1060), 'engine'), (GAPX[0], ro(GAPX[0]), 'gasket'), (GAPX[0], 46.0, 'gasket'), (GAPX[1], 46.0, 'gasket'), (GAPX[1], ro(GAPX[1]), 'engine'), (-1300.0, 60.0, None)]
    for (xa, ra, zn), (xb, rb, _) in zip(prof, prof[1:]):          # outer skin re-turned with a recessed dark ring at the root = the gap between hot nozzle and hull
        if abs(xa - xb) < 1e-9: annulus(HC, 'nozzle_%d' % k, zn, (xa, yy, ZC), X, min(ra, rb), max(ra, rb), 16, X if ra > rb else -X)
        else: cone(HC, 'nozzle_%d' % k, zn, (xa, yy, ZC), ra, (xb, yy, ZC), rb, 16)
    rbore = lambda x: 40.0 + 15.0 * (-1075.0 - x) / 225.0; LX0, LX1, LR = -1297.0, -1283.0, 48.0                                         # inner lip just inside the exit
    annulus(HC, 'nozzle_%d_inner_lip' % k, 'alloy', (LX0, yy, ZC), X, LR, rbore(LX0) - 0.05, 16, -X); cone(HC, 'nozzle_%d_inner_lip' % k, 'engine', (LX0, yy, ZC), LR, (LX1, yy, ZC), LR, 16, inward=True)
    annulus(HC, 'nozzle_%d_inner_lip' % k, 'engine_dark', (LX1, yy, ZC), X, LR, rbore(LX1) - 0.05, 16, X)
INFO['nozzles'] = {'axesY': [YC - 78.0, YC + 78.0], 'exitX': -1300.0, 'outerRadiusCm': 'unchanged: 50 at the root to 60 at the exit, lip 63', 'heatGap': {'x': [GAPX[1], GAPX[0]], 'floorRadiusCm': 46.0, 'depthCm': 5.6, 'note': 'recessed dark ring just aft of the tail dome'}, 'innerLip': {'x': [-1297.0, -1283.0], 'radiusCm': 48.0, 'boreRadiusThereCm': 54.8}}
TB = {'h': 13.0, 'base': 1.6}
for a in (45.0, 135.0, 225.0, 315.0):                             # aft thruster blocks: same 24 x 18 x 13 envelope, now a dark base gap, a body and a nozzle ring
    xc = -985.0; r0 = rb_c(xc); d = np.array([0, math.cos(math.radians(a)), math.sin(math.radians(a))]); t = np.array([0, -d[2], d[1]]); o = np.array([xc, YC, ZC]) + d * (r0 - 4)
    G.frame_box(HC, 'thruster_aft_gap', 'gasket', o, (X, t, d), (-10.5, -7.5, 0.0), (10.5, 7.5, 5.6), omit=('-z', '+z')); G.frame_box(HC, 'thruster_aft', 'graphite', o, (X, t, d), (-12.0, -9.0, 5.6), (12.0, 9.0, 11.0))
    c0 = o + d * 11.0; c1 = o + d * 13.0; cone(HC, 'thruster_aft_nozzle', 'alloy', c0, 6.0, c1, 6.0, 12); annulus(HC, 'thruster_aft_nozzle', 'alloy', c1, d, 4.2, 6.0, 12, d); cone(HC, 'thruster_aft_nozzle', 'engine_dark', c1, 4.2, c0 + d * 0.3, 4.2, 12, inward=True)
    G.fan(HC, 'thruster_aft_nozzle', 'engine_dark', ring(c0 + d * 0.3, d, 4.2, 12), c0 - d * 50, False, centre=c0 + d * 0.3)
INFO['thrusters'] = {'aftBlocks': 4, 'envelopeCm': [24.0, 18.0, 13.0], 'baseGapCm': 'dark band, inset 1.5 cm, 5.6 cm high where the block meets the curved hull', 'nozzleRing': {'outerRadiusCm': 6.0, 'boreRadiusCm': 4.2, 'heightCm': 2.0}}
RX = (-940.0, -330.0); NRIB = 16
for sg, nm in ((-1.0, 'port'), (1.0, 'starboard')):               # radiators: thinner core + ribs inside the P0 slab (14..18 cm off the hull), feet and struts onto the hull
    yo = lambda x, off: YC + sg * (rb_c(x) + off)
    G.hexa(HC, 'radiator_' + nm, 'graphite', [np.array([x, yo(x, off), ZC + z]) for x in RX for off in (14.0, 16.4) for z in (-62.0, 62.0)])
    for i in range(NRIB):
        xa = RX[0] + 12.0 + i * (RX[1] - RX[0] - 24.0 - 8.0) / (NRIB - 1); xb = xa + 8.0; P8 = [np.array([x, yo(x, off), ZC + z]) for x in (xa, xb) for off in (16.4, 18.0) for z in (-58.0, 58.0)]
        c = np.mean(P8, 0)
        for key, fi in G.BOXF.items():
            if key != '-y': G.face(HC, 'radiator_rib_' + nm, 'alloy', [P8[j] for j in fi], c)                                              # the face against the core (second local axis, low side) is left out
    for xx in (-900.0, -640.0, -370.0):
        for zz in (-40.0, 40.0):
            ys = YC + sg * math.sqrt(rb_c(xx) ** 2 - zz ** 2); ya, yb = sorted((ys - sg * 1.0, yo(xx, 14.0) - sg * 0.3)); box(HC, 'radiator_strut_' + nm, 'alloy', (xx - 3.0, ya, ZC + zz - 3.0), (xx + 3.0, yb, ZC + zz + 3.0), omit=('-y', '+y'))
            n = np.array([0.0, ys - YC, zz]); n /= np.linalg.norm(n); t = np.array([0.0, -n[2], n[1]]); G.frame_box(HC, 'radiator_foot_' + nm, 'alloy', np.array([xx, ys, ZC + zz]), (X, t, n), (-9.0, -9.0, -0.8), (9.0, 9.0, 1.6))
INFO['radiators'] = {'x': list(RX), 'zAboutAxis': [-62.0, 62.0], 'p0SlabOffHullCm': [14.0, 18.0], 'core': [14.0, 16.4], 'ribs': {'count': NRIB, 'widthCm': 8.0, 'proudOfCoreCm': 1.6, 'outerFace': 'at the P0 outer face (18 cm off the hull)'},
                     'supports': {'perSide': 6, 'foot': '18 x 18 cm pad lying on the hull skin', 'strut': '6 x 6 cm from the pad to the back of the core'}}
# ================================================================== merge
drop = np.zeros(len(n0), bool)
for p, names in DROP.items():
    if names is None: drop |= part0 == p
    elif names: assert set(names) <= set(piece0[part0 == p]), (p, set(names) - set(piece0[part0 == p])); drop |= (part0 == p) & np.isin(piece0, names)
keep = np.flatnonzero(~drop); new = G.FACES; assert {f_['part'] for f_ in new} <= set(DROP), {f_['part'] for f_ in new} - set(DROP)
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.r_[n0[keep], [len(f_['pts']) for f_ in new]], pts=np.r_[np.concatenate([D['pts'][off[i]:off[i + 1]] for i in keep]), np.concatenate([f_['pts'] for f_ in new])],
                    part=np.r_[part0[keep], [f_['part'] for f_ in new]], piece=np.r_[piece0[keep], [f_['piece'] for f_ in new]], zone=np.r_[D['zone'].astype(str)[keep], [f_['zone'] for f_ in new]], isNew=np.r_[np.zeros(len(keep), bool), np.ones(len(new), bool)])
tri = lambda ns: int(sum(v - 2 for v in ns)); REISSUE = {}
for p in DROP:
    nf = [f_ for f_ in new if f_['part'] == p]; REISSUE[p] = {'base': 'candidate-b2-g1-sample-path' if p == HS else 'staging-p0', 'droppedPieces': 'whole part' if DROP[p] is None else DROP[p], 'droppedFaces': int((drop & (part0 == p)).sum()), 'newFaces': len(nf), 'newPieces': sorted({f_['piece'] for f_ in nf}),
                                                             'trianglesBase': tri(n0[part0 == p]), 'triangles': tri(n0[(part0 == p) & ~drop]) + tri([len(f_['pts']) for f_ in nf])}
# envelope of the changed stern pieces before and after (the silhouette test of the check reads these)
def bbox(mask_pts): P = np.concatenate(mask_pts); return [P.min(0).round(3).tolist(), P.max(0).round(3).tolist()]
ENV = {}
for nm, pre_old, pre_new in (('nozzles', ('nozzle_',), ('nozzle_',)), ('radiators', ('radiator_',), ('radiator_',)), ('aftThrusters', ('thruster_aft',), ('thruster_aft',)), ('sensor', ('sensor_',), ('sensor_',))):
    part = HS if nm == 'sensor' else HC; old = [D['pts'][off[i]:off[i + 1]] for i in np.flatnonzero((part0 == part) & np.array([p.startswith(pre_old) for p in piece0]))]
    cur = [D['pts'][off[i]:off[i + 1]] for i in keep if part0[i] == part and piece0[i].startswith(pre_new)] + [f_['pts'] for f_ in new if f_['part'] == part and f_['piece'].startswith(pre_new)]; ENV[nm] = {'p0': bbox(old), 'candidate': bbox(cur)}
C = jl(BASEC); C2 = copy.deepcopy(C); addb = [{'name': 'platform_hanger', 'min': [857.0, 257.6, -30.0], 'max': [863.0, 282.0, 62.0]}, {'name': 'ladder_grab_0', 'min': [697.0, LAD[0] - 2.0, PZ1], 'max': [718.0, LAD[0] + 2.0, 95.0]}, {'name': 'ladder_grab_1', 'min': [697.0, LAD[1] - 2.0, PZ1], 'max': [718.0, LAD[1] + 2.0, 95.0]}]
C2['exterior'] += addb; C2['counts'] = {k: len(C2[k]) for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')}; C2['counts']['total'] = sum(C2['counts'].values()); C2['revision'] = 'TL26-BATCH-02 group 3: over the group 2 revision'
json.dump(C2, open(os.path.join(WORK, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-collision-diff/1', 'base': 'candidate-b2-g2-crew-stations/data/collision-proposal.json', 'baseCounts': C.get('counts'), 'counts': C2['counts'], 'removed': [], 'added': addb, 'changed': [],
           'note': 'three exterior boxes added (hanger with its tie, two ladder grab loops). Neck thresholds are 1.2 cm high and need no box; toe boards and post feet lie inside the existing rail boxes; knee struts are under the platform.'},
          open(os.path.join(WORK, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-batch02-group/1', 'group': 3, 'items': ['09 neck between the two hulls', '10 probe service platform and ladder', '11 roof survey sensor', '12 stern propulsion and radiators'], 'frame': 'UE cm, +X forward, +Y starboard, +Z up, deck Z 0, ground Z -205', 'reissue': REISSUE,
           'colourRoles': {'rail': 'what a hand grips: ladder grab loops, sensor service latches', 'ring': 'bright metal on the isolation planes of the neck and on the ladder landing'}, 'envelopes': ENV, **INFO},
          open(os.path.join(WORK, 'data', 'group.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('G3_LAYOUT new faces', len(new)); print({p: (v['trianglesBase'], v['triangles'], v['droppedFaces'], v['newFaces']) for p, v in REISSUE.items()}); print(C2['counts']); print(json.dumps(ENV))
