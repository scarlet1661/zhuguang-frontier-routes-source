# ART-SHIP-TL26 "Tinglan" (Xiyuan yard, about 26 m light survey vessel) - Claude. The single layout definition: every dimension, every piece,
# the mechanisms and the walking routes. UE cm, +X forward, +Y starboard, +Z up, deck Z 0, ground Z -205 (ship resting on its fixed feet).
#
# Arrangement (decided by the three routes, see README):
#   crew hull (port, long)      pressure cylinder R 210 on the axis (Y -270, Z 85): nose dome with the helm / observation seat, entry vestibule
#                               (real airlock: end rings at X 880 and 690), duty room with the watch console, junction lobby, rest cabin,
#                               pressure bulkhead X -200, machinery, tapering drive section, two nozzles. X -1300 .. 1300 (26.0 m).
#   sample hull (starboard)     shorter, fatter cylinder R 250 on (Y 330, Z 105): flat-faced bow with the sample receiving port, prep room,
#                               pressure bulkhead X 400 with the pass hatch and a door, analysis lab. X -130 .. 758.6.
#   neck                        the only connection, in the rear half: short transition compartment at X 250 with a two-leaf door at each end.
#   service platform            outside, in the open front of the fork: from the vestibule's starboard door to the bow face of the sample hull;
#                               the probe stows across it at shoulder height.
#   probe                       slewing 3-link arm on a short beam off the bow face, straight in front of the receiving port.
# Usage: python tl_layout.py <work dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tl_geo as G
from tl_geo import face, fan, box, hexa, frame_box, cyl, shell, zipper, wall_x, ring_pts, rot_about, translate, apply
WORK = sys.argv[1]; os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
GROUND = -205.0; CAP_R, CAP_H = 32.0, 178.0; EYE_STAND = 162.0
YC, ZC, RC, RCI = -270.0, 85.0, 210.0, 196.0                # crew hull axis, outer / inner radius
YS, ZS, RS, RSI = 330.0, 105.0, 250.0, 236.0                # sample hull
deg = lambda s: math.degrees(math.asin(s))
C_DECK, C_TOP = deg(-ZC / RCI), deg((205 - ZC) / RCI)       # starboard angles of deck level and of a 205 cm door head on the inner shell
S_DECK, S_TOP = deg(-ZS / RSI), deg((205 - ZS) / RSI)
def angle_list(special):
    base = [-90.0 + 15 * k for k in range(24)]; out = [a for a in base if all(abs(a - s) > 2.5 for s in special)] + list(special); return sorted(out)
ANG_C = angle_list([C_DECK, C_TOP, 180 - C_TOP, 180 - C_DECK]); ANG_S = angle_list([S_DECK, S_TOP, 180 - S_TOP, 180 - S_DECK])
def aidx(L, a): return min(range(len(L)), key=lambda k: abs(L[k] - a))
P_HC, P_HS, P_NECK, P_IC, P_IS, P_GL, P_PLAT, P_FEET = ('SM_TL26_Hull_Crew', 'SM_TL26_Hull_Sample', 'SM_TL26_Neck', 'SM_TL26_Interior_Crew', 'SM_TL26_Interior_Sample', 'SM_TL26_Glass', 'SM_TL26_ServicePlatform', 'SM_TL26_LandingFeet')
COLL = {'decks': [], 'bulkheads': [], 'furniture': [], 'hull': [], 'exterior': [], 'moving': []}; OBST = []      # collision proposal boxes; walking obstacles
def cbox(group, name, lo, hi): COLL[group].append({'name': name, 'min': [round(float(v), 2) for v in lo], 'max': [round(float(v), 2) for v in hi]})
def furn(part, piece, zone, lo, hi, omit=('-z',), zones=None, walk=True, sink=0.6):
    lo = list(lo); hi = list(hi)
    if '-z' in omit and lo[2] == 0: lo[2] = -sink
    box(part, piece, zone, lo, hi, omit, zones); cbox('furniture', piece, lo, hi)
    if walk and lo[2] < CAP_H and hi[2] > 2: OBST.append((piece, lo[0], lo[1], hi[0], hi[1]))
# ================================================================== generic pressure hull: outer shell with end rings, inner shell, holes, reveals, glass
def bump(c, rbase):
    """end ring at X c: dark gasket grooves either side of a proud ring"""
    return [(c - 8, rbase(c - 8), 'gasket'), (c - 8, rbase(c - 8) - 3, 'gasket'), (c - 5, rbase(c - 5) - 3, 'gasket'), (c - 5, rbase(c - 5) + 4, 'ring'), (c + 5, rbase(c + 5) + 4, 'gasket'), (c + 5, rbase(c + 5) - 3, 'gasket'), (c + 8, rbase(c + 8) - 3, 'gasket'), (c + 8, rbase(c + 8), 'std')]
def pressure_hull(part_out, part_in, yc, zc, angles, outer, inner, holes, paint, liner):
    """outer / inner: lists of (tag, x, r, zone-of-the-cell-after or 'std'); tags shared by both shells mark the logical rings. holes: dict(t0, t1, a0, a1,
    kind 'window' | 'door' | 'open', name). Returns the ring points of both shells by tag."""
    n = len(angles); oi = {t: i for i, (t, x, r, z) in enumerate(outer) if t}; ii = {t: i for i, (t, x, r, z) in enumerate(inner) if t}
    sko, ski = set(), set(); cells = []
    for h in holes:
        j0, j1 = aidx(angles, h['a0']), aidx(angles, h['a1']); assert abs(angles[j0] - h['a0']) < 0.6 and abs(angles[j1] - h['a1']) < 0.6, h
        a, b = oi[h['t0']], oi[h['t1']]; c, d = ii[h['t0']], ii[h['t1']]; assert b - a == d - c, ('ring between the hole stations', h)
        for s in range(b - a):
            for j in range(j0, j1): sko.add((a + s, j)); ski.add((c + s, j)); cells.append((h, a + s, c + s, j))
        h['_'] = (a, b, c, d, j0, j1)
    Po = shell(part_out, 'shell', yc, zc, [(x, r) for t, x, r, z in outer], angles, sko, lambda i, j: paint(outer[i][1], outer[i + 1][1], angles[j], angles[(j + 1) % n]) if outer[i][3] == 'std' else outer[i][3])
    Pi = shell(part_in, 'liner', yc, zc, [(x, r) for t, x, r, z in inner], angles, ski, lambda i, j: liner((inner[i][1] + inner[i + 1][1]) / 2), inward=True, zmin=-0.5)
    for h in holes:
        if h['kind'] == 'open': continue
        a, b, c, d, j0, j1 = h['_']; ctr = np.mean([Po[a][j0], Po[b][j1], Pi[c][j0], Pi[d][j1]], 0); edges = []
        for s in range(b - a): edges += [((a + s, j0), (a + s + 1, j0), (c + s, j0), (c + s + 1, j0)), ((a + s, j1), (a + s + 1, j1), (c + s, j1), (c + s + 1, j1))]
        for j in range(j0, j1): edges += [((a, j), (a, j + 1), (c, j), (c, j + 1)), ((b, j), (b, j + 1), (d, j), (d, j + 1))]
        for o0, o1, i0, i1 in edges: face(part_out, 'reveal_' + h['name'], 'gasket', [Po[o0[0]][o0[1]], Po[o1[0]][o1[1]], Pi[i1[0]][i1[1]], Pi[i0[0]][i0[1]]], ctr, False)
    for h, io, iin, j in cells:
        if h['kind'] == 'window':
            q = [(Po[io][j] + Pi[iin][j]) / 2, (Po[io][j + 1] + Pi[iin][j + 1]) / 2, (Po[io + 1][j + 1] + Pi[iin + 1][j + 1]) / 2, (Po[io + 1][j] + Pi[iin + 1][j]) / 2]
            face(P_GL, 'pane_' + h['name'], 'glass', q, (np.mean([p[0] for p in q]), yc, zc))
    return {t: Po[i] for t, i in oi.items()}, {t: Pi[i] for t, i in ii.items()}
def curved_slab(part, piece, zone, yc, zc, x0, x1, angs, r_out, r_in, inner_zone=None):
    """door leaf following the hull: closed solid between two radii over the given angles"""
    O = [[ring_pts(yc, zc, x, r_out, [a])[0] for a in angs] for x in (x0, x1)]; I = [[ring_pts(yc, zc, x, r_in, [a])[0] for a in angs] for x in (x0, x1)]; ctr = np.mean(O[0] + O[1] + I[0] + I[1], 0); m = len(angs)
    for j in range(m - 1):
        face(part, piece, zone, [O[0][j], O[0][j + 1], O[1][j + 1], O[1][j]], ctr); face(part, piece, inner_zone or zone, [I[0][j], I[0][j + 1], I[1][j + 1], I[1][j]], ctr)
        for k in (0, 1): face(part, piece, 'gasket', [O[k][j], O[k][j + 1], I[k][j + 1], I[k][j]], ctr)
    for j in (0, m - 1): face(part, piece, 'gasket', [O[0][j], O[1][j], I[1][j], I[0][j]], ctr)
# ================================================================== crew hull
rb_c = lambda x: RC if x >= -200 else RC + (170 - RC) * (-200 - x) / 840.0
def paint_c(x0, x1, a0, a1):
    xm = (x0 + x1) / 2
    if xm < -1040: return 'graphite'
    if xm < -200: return 'alloy' if -60 < (a0 + a1) / 2 < 240 and (int((xm + 1040) // 210) % 2 == 0) else 'enamel_dark'
    for lo, hi, z in ((-200, 330, 'ceramic'), (330, 690, 'enamel'), (690, 880, 'ceramic'), (880, 1150, 'enamel')):
        if lo <= xm < hi: return z
    return 'ceramic'
DOME = [20.0, 40.0, 60.0, 78.0]
outer_c = [('', -1040 - 50 * math.sin(math.radians(a)), 170 * math.cos(math.radians(a)), 'std') for a in (60.0, 30.0)] + [('', -1040.0, 170.0, 'std'), ('', -760.0, rb_c(-760), 'std'), ('', -480.0, rb_c(-480), 'std'), ('m400', -400.0, rb_c(-400), 'std')]
outer_c += [('', x, r, z) for x, r, z in bump(-200.0, rb_c)] + [('m190', -190.0, RC, 'std')]
CX = [20.0, 120.0, 200.0, 300.0, 440.0, 560.0, 600.0]
outer_c += [('x%g' % x, x, RC, 'std') for x in CX] + [('', x, r, z) for x, r, z in bump(690.0, rb_c)] + [('x740', 740.0, RC, 'std'), ('x840', 840.0, RC, 'std')] + [('', x, r, z) for x, r, z in bump(880.0, rb_c)]
outer_c += [('x960', 960.0, RC, 'std'), ('x1000', 1000.0, RC, 'std'), ('x1100', 1100.0, RC, 'std'), ('x1130', 1130.0, RC, 'std')] + [('', x, r, z) for x, r, z in bump(1141.0, rb_c)] + [('d0', 1150.0, RC, 'std')]
outer_c += [('d%d' % (k + 1), 1150 + 150 * math.sin(math.radians(a)), RC * math.cos(math.radians(a)), 'std') for k, a in enumerate(DOME)]
inner_c = [('m400', -400.0, rb_c(-400) - 14, 'std'), ('m190', -190.0, RCI, 'std')] + [('x%g' % x, x, RCI, 'std') for x in CX + [740.0, 840.0, 960.0, 1000.0, 1100.0, 1130.0]] + [('d0', 1150.0, RCI, 'std')]
inner_c += [('d%d' % (k + 1), 1150 + 136 * math.sin(math.radians(a)), RCI * math.cos(math.radians(a)), 'std') for k, a in enumerate(DOME)]
HOLES_C = [dict(t0='x200', t1='x300', a0=C_DECK, a1=C_TOP, kind='open', name='neck_crew'),
           dict(t0='x440', t1='x600', a0=-15, a1=30, kind='window', name='duty_starboard'), dict(t0='x440', t1='x560', a0=150, a1=180, kind='window', name='duty_port'),
           dict(t0='x20', t1='x120', a0=0, a1=30, kind='window', name='rest_starboard'),
           dict(t0='x740', t1='x840', a0=C_DECK, a1=C_TOP, kind='door', name='service_door'), dict(t0='x740', t1='x840', a0=180 - C_TOP, a1=180 - C_DECK, kind='door', name='boarding_door'),
           dict(t0='x960', t1='x1130', a0=C_DECK, a1=30, kind='window', name='observation'), dict(t0='x1000', t1='x1100', a0=150, a1=180, kind='window', name='helm_port'),
           dict(t0='d1', t1='d4', a0=C_DECK, a1=45, kind='window', name='canopy_starboard'), dict(t0='d1', t1='d4', a0=60, a1=105, kind='window', name='canopy_top'), dict(t0='d1', t1='d4', a0=120, a1=150, kind='window', name='canopy_port')]
liner_c = lambda xm: 'liner_tech' if xm < -200 else 'liner'
PoC, PiC = pressure_hull(P_HC, P_IC, YC, ZC, ANG_C, outer_c, inner_c, HOLES_C, paint_c, liner_c)
ref_c = lambda x: (x, YC, ZC)
fan(P_HC, 'nose_cap', 'alloy', PoC['d4'], ref_c(1200)); fan(P_IC, 'nose_cap_liner', 'liner', PiC['d4'], ref_c(1200), False)
aft_ring = ring_pts(YC, ZC, outer_c[0][1], outer_c[0][2], ANG_C); fan(P_HC, 'aft_cap', 'graphite', aft_ring, ref_c(-1000))
fan(P_IC, 'machinery_end_wall', 'liner_tech', ring_pts(YC, ZC, -400.0, rb_c(-400) - 14, ANG_C), ref_c(-300), False)
for k, yy in enumerate((YC - 78, YC + 78)):                                   # two nozzles side by side
    cyl(P_HC, 'nozzle_%d' % k, 'engine', (-1060, yy, ZC), (-1300, yy, ZC), 50, 16, (False, False), r1=60); cyl(P_HC, 'nozzle_%d_bore' % k, 'engine_dark', (-1075, yy, ZC), (-1300, yy, ZC), 40, 16, (True, False), r1=55, inward=True)
    cyl(P_HC, 'nozzle_%d_lip' % k, 'alloy', (-1290, yy, ZC), (-1300, yy, ZC), 63, 16, (False, False))
    zipper(P_HC, 'nozzle_%d_rim' % k, 'alloy', [(-1300, yy + 63 * math.cos(t), ZC + 63 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]], [(-1300, yy + 55 * math.cos(t), ZC + 55 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]], (-1200, yy, ZC))
# deck plates (top faces only; 0.8 cm into the shell wall)
hw_c = math.sqrt(RCI ** 2 - ZC ** 2) + 0.8
face(P_IC, 'deck', 'deck', [(-400, YC - hw_c, 0), (1150, YC - hw_c, 0), (1150, YC + hw_c, 0), (-400, YC + hw_c, 0)], (0, YC, -50)); cbox('decks', 'crew_deck', (-400, YC - hw_c, -10), (1150, YC + hw_c, 0))
dfl = [(1150.0, hw_c)] + [(1150 + 136 * math.sin(math.radians(a)), math.sqrt((RCI * math.cos(math.radians(a))) ** 2 - ZC ** 2) + 0.8) for a in DOME[:3]]
fan(P_IC, 'deck_nose', 'deck', [(x, YC - w, 0) for x, w in dfl] + [(1272.5, YC, 0)] + [(x, YC + w, 0) for x, w in dfl[::-1]], (1200, YC, -50)); cbox('decks', 'crew_deck_nose', (1150, YC - 120, -10), (1268, YC + 120, 0))
def outline(yc, zc, r, zlo=-2.0): return G.clip([(yc + r * math.cos(2 * math.pi * k / 48), zc + r * math.sin(2 * math.pi * k / 48)) for k in range(48)], 0, 1, -zlo)
OUT_C = outline(YC, ZC, RCI + 5)
DOORS = {}                                                                    # interior sliding doors: id -> dict
def bulkhead(part, name, x0, x1, out, holes, zone='bulkhead', zones=None, coll=True):
    wall_x(part, name, zone, x0, x1, out, holes, zones)
    if coll:
        ys = sorted([min(p[0] for p in out)] + [v for h in holes if h[2] < 5 for v in (h[0], h[1])] + [max(p[0] for p in out)])
        for a, b in zip(ys[::2], ys[1::2]): cbox('bulkheads', name, (x0, a, 0), (x1, b, 230)); OBST.append((name, x0, a, x1, b))
DW, DH = 90.0, 200.0
for name, xc, th, did in (('bulkhead_helm', 880.0, 8.0, 'door_helm'), ('bulkhead_duty', 690.0, 8.0, 'door_duty'), ('partition_rest', 170.0, 5.0, 'door_rest'), ('bulkhead_machinery', -200.0, 8.0, 'door_machinery')):
    bulkhead(P_IC, name, xc - th / 2, xc + th / 2, OUT_C, [(YC - DW / 2, YC + DW / 2, 0.0, DH)])
    part = 'SM_TL26_' + ''.join(w.capitalize() for w in did.split('_')); box(part, 'leaf', 'door', (xc - th / 4, YC - DW / 2 - 1.5, 0.4), (xc + th / 4, YC + DW / 2 + 1.5, DH + 1.5))
    DOORS[did] = dict(part=part, slide=[0.0, -(DW + 3), 0.0], opening=[xc - th / 2, YC - DW / 2, xc + th / 2, YC + DW / 2], host=name)
# ---- crew furniture
# helm: console ahead of the seat on the port / centre, the starboard side stays clear down to the floor for the observation window
furn(P_IC, 'helm_console', 'console', (1078, -338, 0), (1128, -190, 74)); furn(P_IC, 'helm_screen', 'console', (1116, -322, 74), (1124, -206, 102), omit=('-z',), zones={'-x': 'screen'}, walk=False)
furn(P_IC, 'helm_side_locker', 'liner', (900, -446, 0), (1060, -412, 58)); furn(P_IC, 'helm_jump_seat', 'seat', (930, -404, 0), (975, -356, 45)); furn(P_IC, 'helm_jump_back', 'seat', (930, -411.4, 45), (975, -404, 105), omit=('-z',), walk=False)
SEAT = (1010.0, -230.0); cyl(P_IC, 'helm_seat_pedestal', 'console', (SEAT[0], SEAT[1], -0.6), (SEAT[0], SEAT[1], 37.5), 13, 12, (False, True)); OBST.append(('helm_seat', SEAT[0] - 27, SEAT[1] - 27, SEAT[0] + 27, SEAT[1] + 27)); cbox('furniture', 'helm_seat', (983, -257, 0), (1037, -203, 110))
P_SEAT = 'SM_TL26_HelmSeat'; box(P_SEAT, 'cushion', 'seat', (984, -256, 38), (1036, -204, 48)); box(P_SEAT, 'back', 'seat', (978, -256, 48.5), (986, -204, 108)); box(P_SEAT, 'headrest', 'seat', (976, -244, 108.5), (984, -216, 126))
for sy in (-257.5, -202.5): box(P_SEAT, 'armrest', 'console', (990, sy - 2.5, 48.5), (1030, sy + 2.5, 66))
EYE = np.array([1012.0, -230.0, 120.0])                                       # seated eye: cushion 48 + 72
# vestibule
furn(P_IC, 'suit_locker', 'liner', (700, -440, 0), (736, -386, 185)); furn(P_IC, 'tool_rack', 'console', (700, -152, 0), (736, -100, 150))
# duty room: watch console on the starboard window, mess on the port side, lockers at the junction lobby
furn(P_IC, 'duty_console', 'console', (440, -160, 0), (600, -97.5, 76), zones={'+z': 'alloy'}); furn(P_IC, 'duty_screen', 'console', (446, -108, 76), (500, -102, 112), zones={'-y': 'screen'}, walk=False)
DUTY_SEAT = (520.0, -206.0); furn(P_IC, 'duty_seat', 'seat', (496, -230, 0), (544, -182, 46)); furn(P_IC, 'duty_seat_back', 'seat', (496, -238, 46.5), (544, -230.5, 104), omit=(), walk=False)
furn(P_IC, 'mess_table', 'alloy', (440, -405, 69), (560, -335, 74), omit=()); cyl(P_IC, 'mess_table_leg', 'console', (500, -370, -0.6), (500, -370, 69.2), 7, 10, (False, False)); furn(P_IC, 'mess_bench', 'seat', (430, -446, 0), (570, -412, 45))
furn(P_IC, 'galley', 'liner', (600, -446, 0), (682, -388, 92), zones={'+z': 'alloy'}); furn(P_IC, 'galley_upper', 'liner', (600, -434, 140), (682, -400, 190), omit=(), walk=False)
furn(P_IC, 'lobby_lockers', 'liner', (190, -446, 0), (320, -402, 150))
# rest cabin
furn(P_IC, 'bunk_lower_base', 'liner', (-150, -446, 0), (50, -362, 30)); furn(P_IC, 'bunk_lower', 'bunk', (-149, -445, 30.4), (49, -363, 45), omit=('-z',), walk=False); furn(P_IC, 'bunk_upper', 'bunk', (-150, -440, 128), (50, -362, 141), omit=(), walk=False)
furn(P_IC, 'wash_cell', 'liner', (-194.4, -190, 0), (-100, -97, 200), zones={'+x': 'bulkhead'}); furn(P_IC, 'wardrobe', 'liner', (60, -152, 0), (162, -98, 190))
# machinery
furn(P_IC, 'machine_port', 'graphite', (-390, -430, 0), (-215, -345, 170)); furn(P_IC, 'machine_starboard', 'graphite', (-390, -195, 0), (-215, -115, 170))
# ================================================================== sample hull
BOWX = 672.0; FACE_X = BOWX + 100 * math.sin(math.radians(60)); PORT = np.array([FACE_X, 297.3, 125.0]); PORT_R = 28.0    # 17.3 cm outboard of the slew axis plane: the sampler axis sits beside the forearm by that much
def paint_s(x0, x1, a0, a1):
    xm = (x0 + x1) / 2
    return 'ceramic' if xm > BOWX or -30 <= xm < 396 else 'enamel'
outer_s = [('', -30 - 100 * math.sin(math.radians(a)), RS * math.cos(math.radians(a)), 'std') for a in DOME[::-1]] + [('a0', -30.0, RS, 'std')] + [('', x, r, z) for x, r, z in bump(-18.0, lambda x: RS)]
SX = [-5.0, 80.0, 180.0, 200.0, 300.0]
outer_s += [('x%g' % x, x, RS, 'std') for x in SX] + [('', x, r, z) for x, r, z in bump(400.0, lambda x: RS)] + [('x480', 480.0, RS, 'std'), ('x580', 580.0, RS, 'std'), ('x650', 650.0, RS, 'std')] + [('', x, r, z) for x, r, z in bump(662.0, lambda x: RS)]
outer_s += [('b0', BOWX, RS, 'std')] + [('b%d' % (k + 1), BOWX + 100 * math.sin(math.radians(a)), RS * math.cos(math.radians(a)), 'std') for k, a in enumerate(DOME[:3])]
inner_s = [('x%g' % x, x, RSI, 'std') for x in SX + [480.0, 580.0, 650.0]]
HOLES_S = [dict(t0='x200', t1='x300', a0=180 - S_TOP, a1=180 - S_DECK, kind='open', name='neck_sample'), dict(t0='x80', t1='x180', a0=0, a1=30, kind='window', name='lab_starboard'),
           dict(t0='x480', t1='x580', a0=150, a1=180, kind='window', name='prep_port')]
PoS, PiS = pressure_hull(P_HS, P_IS, YS, ZS, ANG_S, outer_s, inner_s, HOLES_S, paint_s, lambda xm: 'liner_prep' if xm > 400 else 'liner_lab')
ref_s = lambda x: (x, YS, ZS)
fan(P_HS, 'aft_cap', 'alloy', ring_pts(YS, ZS, outer_s[0][1], outer_s[0][2], ANG_S), ref_s(0))
circ = lambda x, r, n=20, c=PORT: [np.array([x, c[1] + r * math.cos(2 * math.pi * k / n), c[2] + r * math.sin(2 * math.pi * k / n)]) for k in range(n)]
zipper(P_HS, 'bow_face', 'alloy', PoS['b3'], circ(FACE_X, PORT_R), ref_s(600))                               # flat bow face with the receiving port
cyl(P_HS, 'port_tube', 'accent', (650.0, PORT[1], PORT[2]), (FACE_X, PORT[1], PORT[2]), PORT_R, 20, (False, False), inward=True)
cyl(P_HS, 'port_collar', 'accent', (FACE_X - 2, PORT[1], PORT[2]), (FACE_X + 3, PORT[1], PORT[2]), 36, 20, (False, False)); zipper(P_HS, 'port_collar_face', 'accent', circ(FACE_X + 3, 36), circ(FACE_X + 3, PORT_R), ref_s(600))
OUT_S = outline(YS, ZS, RSI + 5)
zipper(P_IS, 'prep_forward_wall', 'liner_prep', [(650.0, y, z) for y, z in OUT_S], circ(650.0, PORT_R), ref_s(500), False); cbox('bulkheads', 'prep_forward_wall', (650, 119, 0), (660, 541, 230))
zipper(P_IS, 'port_inner_ring', 'accent', circ(649.6, 34), circ(649.6, PORT_R), ref_s(500), False)
fan(P_IS, 'lab_aft_wall', 'liner_lab', [(-5.0, y, z) for y, z in OUT_S], ref_s(100), False); cbox('bulkheads', 'lab_aft_wall', (-15, 119, 0), (-5, 541, 230))
hw_s = math.sqrt(RSI ** 2 - ZS ** 2) + 0.8
face(P_IS, 'deck', 'deck', [(-5, YS - hw_s, 0), (650, YS - hw_s, 0), (650, YS + hw_s, 0), (-5, YS + hw_s, 0)], (300, YS, -50)); cbox('decks', 'sample_deck', (-5, YS - hw_s, -10), (650, YS + hw_s, 0))
HATCH = (125.0, 185.0, 95.0, 140.0); PREP_DOOR = (360.0, 450.0, 0.0, DH)
bulkhead(P_IS, 'bulkhead_prep', 396.0, 404.0, OUT_S, [HATCH, PREP_DOOR], zones={'-x': 'liner_lab', '+x': 'liner_prep'})
box('SM_TL26_DoorPrep', 'leaf', 'door', (398, PREP_DOOR[0] - 1.5, 0.4), (402, PREP_DOOR[1] + 1.5, DH + 1.5)); DOORS['door_prep'] = dict(part='SM_TL26_DoorPrep', slide=[0.0, DW + 3, 0.0], opening=[396, PREP_DOOR[0], 404, PREP_DOOR[1]], host='bulkhead_prep')
# prep room (sample side of the bulkhead): receiving bench under the port, bench along the inboard wall to the pass hatch, wash and cold store outboard
furn(P_IS, 'prep_bench_forward', 'liner_prep', (592, 150, 0), (648.5, 420, 90), zones={'+z': 'alloy'}); furn(P_IS, 'prep_glovebox', 'liner_prep', (598, 330, 90.4), (646, 415, 150), zones={'-x': 'screen'}, walk=False)
furn(P_IS, 'prep_bench_inboard', 'liner_prep', (412, 121, 0), (591.4, 182, 90), zones={'+z': 'alloy'}); furn(P_IS, 'prep_wash', 'liner_prep', (520, 482, 0), (640, 539, 90), zones={'+z': 'alloy'}); furn(P_IS, 'prep_cold_store', 'liner_prep', (412, 478, 0), (470, 539, 200), zones={'-y': 'alloy'})
# lab (clean side): analysis bench against the bulkhead under the pass hatch, archive racks, a desk aft
furn(P_IS, 'analysis_bench', 'liner_lab', (334, 121, 0), (393.4, 345, 90), zones={'+z': 'alloy'}); furn(P_IS, 'analyser', 'console', (345, 250, 90.4), (388, 330, 135), zones={'-x': 'screen'}, walk=False); furn(P_IS, 'microscope', 'console', (350, 200, 90.4), (380, 235, 124), walk=False)
furn(P_IS, 'archive_racks', 'liner_lab', (200, 498, 0), (330, 539, 200), zones={'-y': 'alloy'}); furn(P_IS, 'lab_desk', 'liner_lab', (-4.4, 260, 0), (58, 440, 76), zones={'+z': 'alloy'}); furn(P_IS, 'lab_desk_screen', 'console', (2, 300, 76.4), (8, 400, 112), zones={'+x': 'screen'}, walk=False)
cyl(P_IS, 'lab_stool', 'seat', (300, 292, -0.6), (300, 292, 55), 17, 12, (False, True)); OBST.append(('lab_stool', 283, 275, 317, 309)); cbox('furniture', 'lab_stool', (283, 275, 0), (317, 309, 55))
for nm, x0, x1 in (('tray_rail_prep', 409, 460), ('tray_rail_lab', 340, 391)):
    for yy in (131.0, 176.0): box(P_IS, nm, 'accent', (x0, yy, 90.4), (x1, yy + 3, 95.2), omit=('-z',))
box('SM_TL26_PassTray', 'tray', 'accent', (408, 134.5, 95.6), (458, 175.5, 98.5)); box('SM_TL26_PassLid_Prep', 'lid', 'accent', (404.5, HATCH[0] - 2, HATCH[2] - 2), (407.5, HATCH[1] + 2, HATCH[3] + 2)); box('SM_TL26_PassLid_Lab', 'lid', 'accent', (392.5, HATCH[0] - 2, HATCH[2] - 2), (395.5, HATCH[1] + 2, HATCH[3] + 2))
# receiving port doors: outer cover on the bow face (hinged above), inner door on the prep wall (hinged on its outboard edge)
cyl('SM_TL26_PortCover', 'cover', 'alloy', (FACE_X + 3.4, PORT[1], PORT[2]), (FACE_X + 7.4, PORT[1], PORT[2]), 34, 20); cyl('SM_TL26_PortInnerDoor', 'door', 'accent', (644.6, PORT[1], PORT[2]), (648.8, PORT[1], PORT[2]), 31.5, 20)
# ================================================================== neck (short transition compartment), X 200 .. 300, between the two hulls
NX0, NX1, NZ1 = 200.0, 300.0, 205.0
ycrew_o = lambda z: YC + math.sqrt(max(RC ** 2 - (z - ZC) ** 2, 0)); ysamp_o = lambda z: YS - math.sqrt(max(RS ** 2 - (z - ZS) ** 2, 0)); ycrew_i = lambda z: YC + math.sqrt(RCI ** 2 - (z - ZC) ** 2); ysamp_i = lambda z: YS - math.sqrt(RSI ** 2 - (z - ZS) ** 2)
sec = [(140, 2), (140, 208), (170, 238), (330, 238), (360, 208), (360, 2), (330, -28), (170, -28)]                # outer octagon (x, z)
def neck_ring(side, off, s):
    out = []
    for x, z in sec:
        xx = 250 + (x - 250) * s; zz = 105 + (z - 105) * s; out.append(np.array([xx, (ycrew_o(zz) + off) if side == 'c' else (ysamp_o(zz) - off), zz]))
    return out
NR = [neck_ring('c', -4, 1.07), neck_ring('c', 10, 1.07), neck_ring('c', 10, 1.0), neck_ring('s', 10, 1.0), neck_ring('s', 10, 1.07), neck_ring('s', -4, 1.07)]; nzone = ['ring', 'gasket', 'enamel', 'gasket', 'ring']
for i in range(5):
    for j in range(8): face(P_NECK, 'tube', nzone[i], [NR[i][j], NR[i][(j + 1) % 8], NR[i + 1][(j + 1) % 8], NR[i + 1][j]], (250, 10, 105))
jc = (aidx(ANG_C, C_DECK), aidx(ANG_C, C_TOP)); js = (aidx(ANG_S, 180 - S_TOP), aidx(ANG_S, 180 - S_DECK))
for xk, tag in ((NX0, 'x200'), (NX1, 'x300')):                                # tunnel side walls between the two inner shells (centroid fan)
    ca = [PiC[tag][j] for j in range(jc[0], jc[1] + 1)]; sa = [PiS[tag][j] for j in range(js[0], js[1] + 1)]
    fan(P_NECK, 'tunnel_wall', 'liner', ca + sa, (250, 10, 100), False, centre=(xk, 10, 100))
for zz, nm, zn in ((0.0, 'tunnel_floor', 'deck'), (NZ1, 'tunnel_ceiling', 'liner')):
    ya, yb = (YC + hw_c, YS - hw_s) if zz == 0 else (ycrew_i(zz), ysamp_i(zz)); face(P_NECK, nm, zn, [(NX0, ya, zz), (NX1, ya, zz), (NX1, yb, zz), (NX0, yb, zz)], (250, 10, 100), False)
cbox('decks', 'neck_deck', (NX0, ycrew_i(0), -10), (NX1, ysamp_i(0), 0))
for sgn, xw in ((-1, NX0), (1, NX1)): cbox('bulkheads', 'neck_wall', (xw - 10 if sgn < 0 else xw, ycrew_i(0), 0), (xw if sgn < 0 else xw + 10, ysamp_i(0), 230)); OBST.append(('neck_wall', xw - 10 if sgn < 0 else xw, -80.0, xw if sgn < 0 else xw + 10, 105.0))
NECK_DOOR_Y = {'door_neck_crew': -52.0, 'door_neck_sample': 78.0}
for did, yy in NECK_DOOR_Y.items():
    for leaf, (xa, xb, sl) in (('A', (NX0, 250.0, -51.0)), ('B', (250.0, NX1, 51.0))):
        part = 'SM_TL26_' + ''.join(w.capitalize() for w in did.split('_')) + leaf; box(part, 'leaf', 'door', (xa + 0.3, yy - 2, 0.4), (xb - 0.3, yy + 2, NZ1 - 0.4))
        DOORS[did + '_' + leaf.lower()] = dict(part=part, slide=[sl, 0.0, 0.0], opening=[NX0, yy - 2, NX1, yy + 2], host='neck', group=did)
# ================================================================== outer doors of the vestibule
SD_ANG = [a for a in ANG_C if C_DECK - 0.1 <= a <= C_TOP + 0.1]; SD_ANG[0] += 0.25; SD_ANG[-1] -= 0.25; curved_slab('SM_TL26_ServiceDoor', 'leaf', 'ceramic', YC, ZC, 740.5, 839.5, SD_ANG, RC, RC - 8, 'door')
BD_ANG = [a for a in ANG_C if 180 - C_TOP - 0.1 <= a <= 180 - C_DECK + 0.1]
bd_o = [[ring_pts(YC, ZC, x, RC, [a])[0] for a in BD_ANG] for x in (740.5, 839.5)]; SILL = np.array([0.0, bd_o[0][-1][1], bd_o[0][-1][2]]); TOPP = np.array([0.0, bd_o[0][0][1], bd_o[0][0][2]])
chord = TOPP - SILL; RAMP_L = float(np.linalg.norm(chord)); cdir = chord / RAMP_L; cin = np.array([0.0, cdir[2], -cdir[1]]) * (1 if (np.array([0, YC, ZC]) - SILL) @ np.array([0.0, cdir[2], -cdir[1]]) > 0 else -1)   # into the room
P_RAMP = 'SM_TL26_BoardingRamp'; flat = [[np.array([x, 0, 0]) + SILL + cin * 2.0, np.array([x, 0, 0]) + TOPP + cin * 2.0] for x in (740.5, 839.5)]; rc = np.mean(bd_o[0] + bd_o[1], 0) + cin * 8
for j in range(len(BD_ANG) - 1): face(P_RAMP, 'outer_skin', 'ceramic', [bd_o[0][j], bd_o[0][j + 1], bd_o[1][j + 1], bd_o[1][j]], rc)
face(P_RAMP, 'tread_face', 'deck', [flat[0][0], flat[0][1], flat[1][1], flat[1][0]], rc)
for k in (0, 1): fan(P_RAMP, 'cheek', 'gasket', bd_o[k] + [flat[k][0], flat[k][1]], rc, centre=np.mean(bd_o[k] + [flat[k][0], flat[k][1]], 0))
face(P_RAMP, 'sill_edge', 'gasket', [bd_o[0][-1], bd_o[1][-1], flat[1][0], flat[0][0]], rc); face(P_RAMP, 'head_edge', 'gasket', [bd_o[0][0], bd_o[1][0], flat[1][1], flat[0][1]], rc)
for k in range(7):                                                            # cleats on the walking face
    s0 = 22 + k * 29.0; o = np.array([745.0, 0, 0]) + SILL + cin * 1.6 + cdir * s0; frame_box(P_RAMP, 'cleat', 'accent', o, ([1.0, 0, 0], cdir, cin), (0, 0, 0), (90.0, 3.0, 2.6), omit=())
P_REXT = 'SM_TL26_BoardingRampLower'; EXT_L, EXT_TRAVEL = 108.0, 102.3
frame_box(P_REXT, 'lower_flight', 'deck', np.array([747.0, 0, 0]) + SILL + cin * 0.2 + cdir * (RAMP_L - EXT_L - 4), ([1.0, 0, 0], cdir, cin), (0, 0, 4.4), (86.0, EXT_L, 7.6))        # lies on the upper flight (above the cleats), slides out over its head
# ================================================================== service platform (static), ladder, rails
PZ0, PZ1 = -12.0, -6.0; PL = [(700.0, -84.0), (880.0, -84.0), (880.0, 262.5), (772.0, 262.5), (772.0, 128.0), (700.0, 128.0)]          # the extension runs up to the probe beam, which closes its end
for zz, up in ((PZ1, True), (PZ0, False)): fan(P_PLAT, 'deck', 'grating', [(x, y, zz) for x, y in PL], (800, 60, -9), True, centre=(800.0, 40.0, zz))
for (a, b) in zip(PL, PL[1:] + PL[:1]): face(P_PLAT, 'deck_edge', 'alloy', [(a[0], a[1], PZ0), (b[0], b[1], PZ0), (b[0], b[1], PZ1), (a[0], a[1], PZ1)], (800, 60, -9))
cbox('exterior', 'platform_main', (700, -82, PZ0), (880, 128, PZ1)); cbox('exterior', 'platform_extension', (772, 128, PZ0), (880, 262.5, PZ1))
for nm, lo, hi in (('beam_aft', (716, -97, -34), (724, 124, -12.2)), ('beam_fore', (856, -97, -34), (864, 258, -12.2)), ('beam_ext', (780, 132, -30), (855.6, 140, -12.2))): box(P_PLAT, nm, 'graphite', lo, hi, omit=('+z',))
RAILS = [((878.0, -40.0), (878.0, 258.0)), ((702.0, -40.0), (702.0, 50.0)), ((774.0, 258.0), (774.0, 134.0))]; POSTS = set()
for k, (a, b) in enumerate(RAILS):
    a, b = np.array(a), np.array(b); L = np.linalg.norm(b - a); d = (b - a) / L; npost = max(2, int(round(L / 95)) + 1)
    for i in range(npost):
        p = a + d * L * i / (npost - 1); kk = (round(float(p[0]) / 6), round(float(p[1]) / 6))
        if kk not in POSTS: POSTS.add(kk); box(P_PLAT, 'rail_post', 'rail', (p[0] - 1.8, p[1] - 1.8, PZ1 - 0.4), (p[0] + 1.8, p[1] + 1.8, 99.0), omit=('-z', '+z'))
    for zz in (48.0, 97.0): lo = np.minimum(a, b) - 2.2; hi = np.maximum(a, b) + 2.2; box(P_PLAT, 'rail_bar', 'rail', (lo[0], lo[1], zz), (hi[0], hi[1], zz + 4.4))
    lo = np.minimum(a, b) - 2.2; hi = np.maximum(a, b) + 2.2; cbox('exterior', 'rail_%d' % k, (lo[0], lo[1], PZ1), (hi[0], hi[1], 101.4)); OBST.append(('rail_%d' % k, lo[0], lo[1], hi[0], hi[1]))
for yy in (60.0, 104.0): box(P_PLAT, 'ladder_stringer', 'rail', (693.0, yy - 2, GROUND), (697.0, yy + 2, 95.0))
for k in range(8): zz = GROUND + 22 + k * 25.0; box(P_PLAT, 'ladder_rung', 'rail', (693.6, 62.2, zz), (696.4, 101.8, zz + 2.8))
# ================================================================== probe: beam off the bow face, turret, three links (drawn stowed)
SLEW = np.array([900.0, 280.0]); J1Z = 135.0; L1, L2, L3 = 200.0, 190.0, 45.0
P_MOUNT = 'SM_TL26_ProbeMount'; box(P_MOUNT, 'beam', 'graphite', (FACE_X - 6, 263, 62), (918, 297, 84)); box(P_MOUNT, 'beam_brace', 'graphite', (FACE_X - 5, 270, 30), (FACE_X + 20, 290, 62.4), omit=('+z',)); cyl(P_MOUNT, 'pedestal', 'alloy', (SLEW[0], SLEW[1], 83.6), (SLEW[0], SLEW[1], 100), 17, 16, (False, True))
cbox('exterior', 'probe_beam', (FACE_X - 6, 263, 30), (918, 297, 100))
def probe_frames(psi, a1, a2, a3):
    e = np.array([math.cos(math.radians(psi)), math.sin(math.radians(psi)), 0.0]); z = np.array([0, 0, 1.0]); n = np.cross(e, z)
    d = lambda a: e * math.cos(math.radians(a)) + z * math.sin(math.radians(a))
    def F(o, x): M = np.eye(4); M[:3, 0] = x; M[:3, 1] = n; M[:3, 2] = np.cross(x, n); M[:3, 3] = o; return M
    J1 = np.array([SLEW[0], SLEW[1], J1Z]); J2 = J1 + L1 * d(a1); J3 = J2 + L2 * d(a2); tip = J3 + L3 * d(a3)
    return {'turret': F(np.array([SLEW[0], SLEW[1], 100.0]), e), 'upper': F(J1, d(a1)), 'fore': F(J2, d(a2)), 'head': F(J3, d(a3))}, {'J1': J1, 'J2': J2, 'J3': J3, 'tip': tip}
def ik(psi, wrist, a3, up=True):
    e = np.array([math.cos(math.radians(psi)), math.sin(math.radians(psi)), 0.0]); J1 = np.array([SLEW[0], SLEW[1], J1Z]); v = np.asarray(wrist, float) - J1; dx, dz = v @ e, v[2]; D = math.hypot(dx, dz); assert abs(L1 - L2) <= D <= L1 + L2, D
    base = math.atan2(dz, dx); inner = math.acos((L1 * L1 + D * D - L2 * L2) / (2 * L1 * D)); a1 = base + (inner if up else -inner); ex, ez = L1 * math.cos(a1), L1 * math.sin(a1); a2 = math.atan2(dz - ez, dx - ex)
    return (psi, math.degrees(a1), math.degrees(a2), a3)
GZONE = np.array([1060.0, 430.0, GROUND])                                    # centre of the near-field sampling zone (ground ahead of the sample hull bow)
POSES = {'stowed': (-90.0, 0.0, 180.0, 0.0)}                                   # folded flat: forearm back along the upper link, head back along the forearm
POSES['sample'] = ik(math.degrees(math.atan2(GZONE[1] - SLEW[1], GZONE[0] - SLEW[0])), GZONE + [0, 0, L3 + 4], -90.0)
POSES['deliver'] = ik(180.0, (FACE_X + 8 + L3, PORT[1], PORT[2]), 0.0); POSES['approach'] = ik(180.0, (FACE_X + 48 + L3, PORT[1], PORT[2]), 0.0)   # straight in along the port axis for the last 40 cm
POSES['up_fore'] = (0.0, 90.0, -80.0, 0.0); POSES['up_aft'] = (180.0, 90.0, -80.0, 0.0)                # folded upright over the turret: the only attitude in which the arm slews past the bow
POSES['transit'] = (0.0, 60.0, -60.0, -60.0)                                  # folded high, clear of the rails, between the working poses
F0, K0 = probe_frames(*POSES['stowed'])
def in_frame(M, a, b, c): return M[:3, 3] + a * M[:3, 0] + b * M[:3, 1] + c * M[:3, 2]
def fbox(part, piece, zone, M, lo, hi): hexa(part, piece, zone, [in_frame(M, a, b, c) for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for c in (lo[2], hi[2])])
def fcyl(part, piece, zone, M, a, b0, b1, c, r, seg=12): cyl(part, piece, zone, in_frame(M, a, b0, c), in_frame(M, a, b1, c), r, seg)
P_TUR, P_UP, P_FO, P_HD = 'SM_TL26_Probe_Turret', 'SM_TL26_Probe_Upper', 'SM_TL26_Probe_Fore', 'SM_TL26_Probe_Head'
# the frame's third axis is x cross n = -Z for a level x: the yoke stands on the pedestal (Z 100) with negative c and carries the shoulder hub (Z 135) between its cheeks
fbox(P_TUR, 'yoke_base', 'alloy', F0['turret'], (-14, -14, -9), (14, 14, -0.4)); fbox(P_TUR, 'yoke_cheek_a', 'alloy', F0['turret'], (-9, -19, -46), (9, -15.5, -9.4)); fbox(P_TUR, 'yoke_cheek_b', 'alloy', F0['turret'], (-9, -2.5, -46), (9, 1, -9.4))
fbox(P_UP, 'link', 'probe', F0['upper'], (-8, -15, -6), (L1 + 8, -3, 6)); fcyl(P_UP, 'shoulder_hub', 'graphite', F0['upper'], 0, -15.4, -2.6, 0, 9.5); fcyl(P_UP, 'elbow_hub', 'graphite', F0['upper'], L1, -15.4, -2.6, 0, 8.5)
fbox(P_FO, 'link', 'probe', F0['fore'], (-8, 3, -5), (L2 + 6, 13, 5)); fcyl(P_FO, 'elbow_hub', 'graphite', F0['fore'], 0, -2.4, 13.4, 0, 7.5); fcyl(P_FO, 'wrist_hub', 'graphite', F0['fore'], L2, 2.6, 13.4, 0, 6.5)
fbox(P_HD, 'wrist_block', 'graphite', F0['head'], (-6, 13.6, -6), (10, 21, 6)); cyl(P_HD, 'sampler', 'alloy', in_frame(F0['head'], 4, 17.3, 0), in_frame(F0['head'], L3 - 12, 17.3, 0), 6.5, 12); cyl(P_HD, 'canister', 'accent', in_frame(F0['head'], L3 - 11.6, 17.3, 0), in_frame(F0['head'], L3, 17.3, 0), 9.0, 12)
# ================================================================== fixed landing feet
for nm, x, y, zc, r in (('crew_fore_port', 600, YC - 105, ZC, RC), ('crew_fore_starboard', 600, YC + 105, ZC, RC), ('crew_aft_port', -700, YC - 95, ZC, rb_c(-700)), ('crew_aft_starboard', -700, YC + 95, ZC, rb_c(-700)), ('sample_port', 330, YS - 125, ZS, RS), ('sample_starboard', 330, YS + 125, ZS, RS)):
    ztop = zc - math.sqrt(r * r - (y - (YC if 'crew' in nm else YS)) ** 2) + 6; box(P_FEET, 'strut_' + nm, 'graphite', (x - 12, y - 12, GROUND + 9.6), (x + 12, y + 12, ztop), omit=('-z', '+z')); box(P_FEET, 'sleeve_' + nm, 'alloy', (x - 16, y - 16, ztop - 30), (x + 16, y + 16, ztop + 2), omit=('+z',))
    cyl(P_FEET, 'pad_' + nm, 'alloy', (x, y, GROUND), (x, y, GROUND + 10), 38, 14); cbox('exterior', 'foot_' + nm, (x - 38, y - 38, GROUND), (x + 38, y + 38, ztop))
# ================================================================== exterior equipment (fixed): dorsal trunk and hatches, drive radiators, thruster blocks, survey sensor
ztop_c = lambda x, dy: ZC + math.sqrt(rb_c(x) ** 2 - dy ** 2)
box(P_HC, 'dorsal_trunk', 'graphite', (-180, YC - 26, ztop_c(0, 26) - 4), (860, YC + 26, ztop_c(0, 0) + 9), omit=('-z',))
for nm, xc_, hx in (('roof_hatch_duty', 520.0, 42.0), ('roof_hatch_rest', 0.0, 42.0), ('roof_unit_drive', -520.0, 55.0), ('roof_unit_aft', -820.0, 45.0)):
    box(P_HC, nm, 'alloy', (xc_ - hx, YC - 44, ztop_c(xc_ - hx if xc_ < -200 else xc_, 44) - 5), (xc_ + hx, YC + 44, ztop_c(xc_ + hx if xc_ < -200 else xc_, 0) + 26), omit=('-z',)); box(P_HC, nm + '_lid', 'ceramic', (xc_ - hx + 8, YC - 34, ztop_c(xc_, 0) + 26.4), (xc_ + hx - 8, YC + 34, ztop_c(xc_, 0) + 30), omit=('-z',))
for sgn, nm in ((-1, 'port'), (1, 'starboard')):                              # radiator panels standing off the drive section
    xs_ = (-940.0, -330.0); pts8 = [np.array([x, YC + sgn * (rb_c(x) + off), ZC + z]) for x in xs_ for off in (14.0, 18.0) for z in (-62.0, 62.0)]; hexa(P_HC, 'radiator_' + nm, 'graphite', pts8)
    for xx in (-900.0, -640.0, -370.0):
        for zz in (-40.0, 40.0): box(P_HC, 'radiator_standoff_' + nm, 'alloy', (xx - 4, min(YC + sgn * (rb_c(xx) - 3), YC + sgn * (rb_c(xx) + 15)), ZC + zz - 4), (xx + 4, max(YC + sgn * (rb_c(xx) - 3), YC + sgn * (rb_c(xx) + 15)), ZC + zz + 4))
for xc_, tag in ((1108.0, 'fore'), (-985.0, 'aft')):                          # thruster blocks on the diagonals
    for a in (45.0, 135.0, 225.0, 315.0):
        r0 = rb_c(xc_); d = np.array([0, math.cos(math.radians(a)), math.sin(math.radians(a))]); t = np.array([0, -d[2], d[1]]); o = np.array([xc_, YC, ZC]) + d * (r0 - 4)
        frame_box(P_HC, 'thruster_%s' % tag, 'graphite', o, ([1.0, 0, 0], t, d), (-12, -9, 0), (12, 9, 13))
ztop_s = lambda dy: ZS + math.sqrt(RS ** 2 - dy ** 2)
cyl(P_HS, 'sensor_base', 'graphite', (300, YS, ztop_s(46) - 4), (300, YS, ztop_s(0) + 22), 46, 20, (False, True)); cyl(P_HS, 'sensor_drum', 'ceramic', (300, YS, ztop_s(0) + 22.4), (300, YS, ztop_s(0) + 44), 34, 20, (False, True)); cyl(P_HS, 'sensor_eye', 'alloy', (300, YS, ztop_s(0) + 44.4), (300, YS, ztop_s(0) + 58), 18, 16, (False, True), r1=10)
box(P_HS, 'roof_hatch_prep', 'alloy', (490, YS - 36, ztop_s(36) - 5), (560, YS + 36, ztop_s(0) + 20), omit=('-z',))
pts8 = [np.array([x, YS + RS + off, ZS + z]) for x in (430.0, 630.0) for off in (12.0, 16.0) for z in (-50.0, 60.0)]; hexa(P_HS, 'cold_radiator', 'graphite', pts8)
for xx in (450.0, 610.0):
    for zz in (-30.0, 40.0): box(P_HS, 'cold_radiator_standoff', 'alloy', (xx - 4, YS + math.sqrt(RS ** 2 - zz ** 2) - 3, ZS + zz - 4), (xx + 4, YS + RS + 13, ZS + zz + 4))
AFTX = outer_s[0][1]; cyl(P_HS, 'trim_nozzle', 'engine', (AFTX + 6, YS, ZS), (AFTX - 46, YS, ZS), 30, 16, (False, False), r1=38); cyl(P_HS, 'trim_nozzle_bore', 'engine_dark', (AFTX - 2, YS, ZS), (AFTX - 46, YS, ZS), 24, 16, (True, False), r1=34, inward=True)
zipper(P_HS, 'trim_nozzle_rim', 'alloy', [(AFTX - 46, YS + 38 * math.cos(t), ZS + 38 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]], [(AFTX - 46, YS + 34 * math.cos(t), ZS + 34 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)[:-1]], (AFTX, YS, ZS))
# ================================================================== mechanisms
def mat(M): return [[round(float(v), 6) for v in r] for r in M]
I4 = np.eye(4); MECH = []
def mech(mid, kind, parts, t0, t1, **kw): MECH.append(dict(id=mid, kind=kind, movingParts=parts, rest='t = 0 is closed / stowed, t = 1 is open / deployed', partTransforms={p: {'t0': mat(a), 't1': mat(b)} for p, (a, b) in zip(parts, zip(t0, t1))}, **kw))
for did, dd in DOORS.items(): mech(did, 'slide', [dd['part']], [I4], [translate(dd['slide'])], slideUECm=dd['slide'], openingUECm=dd['opening'], group=dd.get('group', did))
mech('helm_seat', 'rotate', [P_SEAT], [I4], [rot_about((SEAT[0], SEAT[1], 0), (0, 0, 1), 80.0)], pivotUECm=[SEAT[0], SEAT[1], 0.0], axisUE=[0, 0, 1], angleDeg=80.0, note='t0 faces forward (flight), t1 faces the starboard observation window')
mech('service_door', 'slide2', ['SM_TL26_ServiceDoor'], [I4], [translate((-104.0, 16.0, 0.0))], stages=[{'t': [0, 0.3], 'what': 'plug out 16 cm to starboard'}, {'t': [0.3, 1], 'what': 'slide 104 cm aft along the hull'}], midAt=0.3, tMid={'SM_TL26_ServiceDoor': mat(translate((0.0, 16.0, 0.0)))})
HINGE = np.array([790.0, SILL[1], SILL[2]]); RAMP_DEG = math.degrees(math.atan2(-math.sin(math.radians(38)), -math.cos(math.radians(38))) - math.atan2(cdir[2], cdir[1])) % 360
Mr = rot_about(HINGE, (1, 0, 0), RAMP_DEG); mech('boarding_ramp', 'rotate+slide', [P_RAMP, P_REXT], [I4, I4], [Mr, Mr @ translate(cdir * EXT_TRAVEL)], pivotUECm=HINGE.round(3).tolist(), axisUE=[1, 0, 0], angleDeg=round(RAMP_DEG, 4),
     stages=[{'t': [0, 0.7], 'what': 'door swings out and down about the sill to a 38 degree ramp'}, {'t': [0.7, 1], 'what': 'lower flight slides %.1f cm out of the door along the ramp' % EXT_TRAVEL}], midAt=0.7, tMid={P_RAMP: mat(Mr), P_REXT: mat(Mr)}, extendCm=EXT_TRAVEL)
mech('port_cover', 'rotate', ['SM_TL26_PortCover'], [I4], [rot_about((FACE_X + 3.4, PORT[1], PORT[2] + 34), (0, 1, 0), -150.0)], pivotUECm=[round(FACE_X + 3.4, 3), PORT[1], PORT[2] + 34], axisUE=[0, 1, 0], angleDeg=-150.0)
mech('port_inner_door', 'rotate', ['SM_TL26_PortInnerDoor'], [I4], [rot_about((648.8, PORT[1] + 31.5, PORT[2]), (0, 0, 1), -95.0)], pivotUECm=[648.8, PORT[1] + 31.5, PORT[2]], axisUE=[0, 0, 1], angleDeg=-95.0)
mech('pass_lid_prep', 'rotate', ['SM_TL26_PassLid_Prep'], [I4], [rot_about((404.5, 155, HATCH[3] + 2), (0, 1, 0), -100.0)], pivotUECm=[404.5, 155.0, HATCH[3] + 2], axisUE=[0, 1, 0], angleDeg=-100.0)
mech('pass_lid_lab', 'rotate', ['SM_TL26_PassLid_Lab'], [I4], [rot_about((395.5, 155, HATCH[3] + 2), (0, 1, 0), 100.0)], pivotUECm=[395.5, 155.0, HATCH[3] + 2], axisUE=[0, 1, 0], angleDeg=100.0)
mech('pass_tray', 'slide', ['SM_TL26_PassTray'], [I4], [translate((-66.0, 0, 0))], slideUECm=[-66.0, 0, 0], note='t0 on the prep bench rails, t1 on the analysis bench rails; both lids open first')
PF = {k: probe_frames(*v) for k, v in POSES.items()}; inv0 = {k: np.linalg.inv(F0[k]) for k in F0}; PARTMAP = {'turret': P_TUR, 'upper': P_UP, 'fore': P_FO, 'head': P_HD}
MECH.append(dict(id='probe', kind='arm', movingParts=list(PARTMAP.values()), rest='drawn stowed = service position (across the service platform at shoulder height)', slewAxisUECm=[SLEW[0], SLEW[1]], shoulderZ=J1Z, linksCm=[L1, L2, L3],
                 jointConvention='psi = slew about +Z (0 = +X, 90 = +Y); a1, a2, a3 = absolute pitch of upper link, forearm and head in the slewed vertical plane (degrees above horizontal)',
                 poses={k: {'angles': [round(float(a), 4) for a in v], 'joints': {j: p.round(3).tolist() for j, p in PF[k][1].items()}, 'partTransforms': {PARTMAP[q]: mat(PF[k][0][q] @ inv0[q]) for q in PARTMAP}} for k, v in POSES.items()},
                 sequence=['stowed', 'transit', 'sample', 'transit', 'up_fore', 'up_aft', 'approach', 'deliver', 'approach', 'up_aft', 'up_fore', 'transit', 'stowed']))
# ================================================================== walking routes, sightline targets, compartments
ROUTES = {
 'R1_sample': {'kind': 'sample', 'what': 'probe tip at the sampling zone -> receiving port -> transfer tube -> prep bench -> pass hatch -> analysis bench', 'points': [GZONE.tolist(), [FACE_X + 8, PORT[1], PORT[2]], [650.0, PORT[1], PORT[2]], [620.0, 297.3, 92.0], [500.0, 155.0, 92.0], [433.0, 155.0, 97.0], [367.0, 155.0, 97.0], [366.0, 290.0, 92.0]]},
 'R1_prep_operator': {'kind': 'walk', 'what': 'prep operator: lab -> prep door -> receiving bench -> pass hatch', 'points': [[300.0, 405.0], [404.0, 405.0], [470.0, 405.0], [545.0, 300.0], [545.0, 235.0], [470.0, 230.0]]},
 'R1_analyst': {'kind': 'walk', 'what': 'analyst: watch console -> junction lobby -> neck -> lab -> analysis bench', 'points': [[520.0, -278.0], [420.0, -268.0], [250.0, -250.0], [250.0, -110.0], [250.0, 150.0], [296.0, 196.0]]},
 'R2_pilot': {'kind': 'walk', 'what': 'pilot: boarding door sill -> vestibule -> helm door -> observation seat', 'points': [[790.0, -420.0], [790.0, -300.0], [800.0, -270.0], [880.0, -270.0], [950.0, -300.0], [1008.0, -300.0]]},
 'R3_rest_to_watch': {'kind': 'walk', 'what': 'second crew: bunk side -> rest cabin door -> junction lobby (neck door closed) -> watch console', 'closed': ['door_neck_crew_a', 'door_neck_crew_b', 'door_neck_sample_a', 'door_neck_sample_b', 'door_prep'], 'points': [[-50.0, -305.0], [110.0, -270.0], [170.0, -270.0], [250.0, -262.0], [420.0, -268.0], [520.0, -278.0]]},
 'R4_probe_service': {'kind': 'walk', 'what': 'technician: vestibule -> service door -> platform -> beside the stowed probe', 'points': [[790.0, -270.0], [790.0, -120.0], [790.0, -30.0], [805.0, 60.0], [826.0, 150.0], [838.0, 224.0]]}}
SIGHT = {'eye': EYE.tolist(), 'seat': 'helm seat swivelled to the observation window (t1); the eye is on the swivel axis side, 120 cm above the deck',
         'zone': {'centre': GZONE.tolist(), 'halfX': 90.0, 'halfY': 90.0, 'z': GROUND}, 'probeTipAtSample': PF['sample'][1]['tip'].round(2).tolist(), 'portMouth': [round(FACE_X + 8, 2), PORT[1], PORT[2]]}
ROOMS = [dict(id='helm', hull='crew', x=[884, 1150], note='observation seat; the nose dome adds 1.2 m of floor'), dict(id='vestibule', hull='crew', x=[694, 876], isolation=True, note='entry airlock: boarding door to port, service door to starboard'),
         dict(id='duty_room', hull='crew', x=[172.5, 686], note='watch console, mess, junction lobby with the neck door'), dict(id='rest_cabin', hull='crew', x=[-196, 167.5], note='two bunks, wash cell'),
         dict(id='machinery', hull='crew', x=[-400, -204], note='service access only'), dict(id='prep_room', hull='sample', x=[404, 650], note='sample side: receiving port, benches, wash, cold store'),
         dict(id='analysis_lab', hull='sample', x=[-5, 396], note='clean side: analysis bench under the pass hatch, archive, desk'), dict(id='neck', hull='neck', x=[NX0, NX1], y=[round(ycrew_i(0), 1), round(ysamp_i(0), 1)], isolation=True, note='transition compartment, a two-leaf door at each end')]
for r in ROOMS:
    w = 2 * (hw_c - 0.8) if r['hull'] == 'crew' else 2 * (hw_s - 0.8) if r['hull'] == 'sample' else r['x'][1] - r['x'][0]; L = (r['x'][1] - r['x'][0]) if r['hull'] != 'neck' else r['y'][1] - r['y'][0]; r['lengthCm'] = round(L, 1); r['floorM2'] = round(L * w / 1e4, 2)
OVER = {'vestibule': next(r['floorM2'] for r in ROOMS if r['id'] == 'vestibule'), 'neck': next(r['floorM2'] for r in ROOMS if r['id'] == 'neck'), 'pressureBulkheads': round((8 * 2 * (hw_c - 0.8) * 3 + 8 * 2 * (hw_s - 0.8)) / 1e4, 2)}
tot = sum(r['floorM2'] for r in ROOMS) + OVER['pressureBulkheads']; OVER['totalM2'] = round(sum(OVER.values()), 2); OVER['pressurisedFloorM2'] = round(tot, 2); OVER['sharePercent'] = round(100 * OVER['totalM2'] / tot, 1)
# hull side walls as collision slices (capsule height), doors left open
for hull, yc, hw, x0, x1, gaps in (('crew', YC, hw_c - 0.8, -400.0, 1150.0, {'starboard': [(200, 300), (740, 840)], 'port': [(740, 840)]}), ('sample', YS, hw_s - 0.8, -5.0, 650.0, {'port': [(200, 300)], 'starboard': []})):
    for side, sg in (('starboard', 1), ('port', -1)):
        xs = sorted([x0, x1] + [v for g in gaps[side] for v in g])
        for a, b in zip(xs[::2], xs[1::2]):
            if b - a > 1: lo, hi = sorted((yc + sg * hw, yc + sg * (hw + 30))); cbox('hull', '%s_wall_%s' % (hull, side), (a, lo, 0), (b, hi, 230))
    cbox('hull', hull + '_ceiling', (x0, yc - hw, 230 if hull == 'crew' else 250), (x1, yc + hw, 300 if hull == 'crew' else 345))
# ================================================================== write
parts = sorted({f['part'] for f in G.FACES}); zones = sorted({f['zone'] for f in G.FACES})
np.savez_compressed(os.path.join(WORK, 'data', 'pieces.npz'), n=np.array([len(f['pts']) for f in G.FACES]), pts=np.concatenate([f['pts'] for f in G.FACES]), part=np.array([f['part'] for f in G.FACES]), piece=np.array([f['piece'] for f in G.FACES]), zone=np.array([f['zone'] for f in G.FACES]))
tri = {p: int(sum(len(f['pts']) - 2 for f in G.FACES if f['part'] == p)) for p in parts}; allp = np.concatenate([f['pts'] for f in G.FACES]); BB = (allp.min(0), allp.max(0))
LAY = dict(schema='tl26-layout/1', frame='UE cm, +X forward, +Y starboard, +Z up, deck Z 0', groundZ=GROUND, capsule={'radius': CAP_R, 'height': CAP_H}, eyeStanding=EYE_STAND,
           hulls={'crew': {'axisY': YC, 'axisZ': ZC, 'outerR': RC, 'innerR': RCI, 'x': [-1300.0, 1300.0]}, 'sample': {'axisY': YS, 'axisZ': ZS, 'outerR': RS, 'innerR': RSI, 'x': [round(outer_s[0][1], 1), round(FACE_X, 1)]}},
           overall={'lengthCm': round(float(BB[1][0] - BB[0][0]), 1), 'beamCm': round(float(BB[1][1] - BB[0][1]), 1), 'heightAboveGroundCm': round(float(BB[1][2] - GROUND), 1), 'boundsMin': BB[0].round(1).tolist(), 'boundsMax': BB[1].round(1).tolist()}, rooms=ROOMS, compartmentOverhead=OVER, routes=ROUTES, sight=SIGHT, obstacles=[list(o) for o in OBST],
           platform={'polygon': PL, 'topZ': PZ1}, probe={'slew': SLEW.tolist(), 'shoulderZ': J1Z, 'links': [L1, L2, L3], 'poses': {k: [round(float(a), 3) for a in v] for k, v in POSES.items()}}, port={'centre': PORT.round(2).tolist(), 'radius': PORT_R},
           doors={k: {kk: vv for kk, vv in v.items()} for k, v in DOORS.items()}, ramp={'hinge': HINGE.round(3).tolist(), 'lengthCm': round(RAMP_L, 2), 'angleDeg': round(RAMP_DEG, 3), 'extensionCm': EXT_TRAVEL, 'slopeDeg': 38.0}, parts=parts, zones=zones, triangles=tri, totalTriangles=sum(tri.values()))
json.dump(LAY, open(os.path.join(WORK, 'data', 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-mechanisms/1', 'units': 'UE cm', 'matrices': '4 x 4 row-major, translation in the last column, applied to ship-space points; every part is exported at t0', 'mechanisms': MECH}, open(os.path.join(WORK, 'data', 'mechanisms.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'schema': 'tl26-collision-proposal/1', 'units': 'UE cm', 'rule': 'graphics meshes are NoCollision. Boxes are proposals; no box closes a doorway. Engineering builds the real collision.', 'counts': {k: len(v) for k, v in COLL.items()}, **COLL}, open(os.path.join(WORK, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('TL_LAYOUT_OK parts', len(parts), 'tris', sum(tri.values()), 'zones', len(zones)); print(json.dumps(tri)); print('overall', LAY['overall'], 'overhead', OVER); print('poses', LAY['probe']['poses']); print('ramp', LAY['ramp'])
