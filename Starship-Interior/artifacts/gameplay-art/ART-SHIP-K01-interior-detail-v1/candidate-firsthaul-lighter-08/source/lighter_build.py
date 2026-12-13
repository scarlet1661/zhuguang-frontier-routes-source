# ZG-K01-FIRSTHAUL-LIGHTER-08: generates ../lighter.inl and ../hardpoints.json.
# A rail-hung port lighter for Yuanwang station: box spine under two traction trolleys, a short offset cab on the
# starboard side of the nose, two cradle portals with fork toes that carry a freight rack, four service legs,
# and an open power cage with two drum thrusters at the tail.
# Lighter frame, centimetres: +X forward, +Y right (starboard), +Z up; origin = centre of the envelope
# x -1650..1650, y -775..775, z -575..575; the feet stand on z = -575.
# Run:  python -B -X utf8 lighter_build.py
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import lighter_kit as K
from lighter_kit import V, X, Y, Z

ENVELOPE = (V(-1650, -775, -575), V(1650, 775, 575))
PORTALS = (600., -600.)                 # x of the two cradle portals; a trolley stands over each
TOE_TOP = -376.                         # top of the vermilion seat pads = underside of any load
RAIL_RUN = 400.                         # wheel tread height: the running surface of the transfer rail
DOOR = (90., 200.); RAIL_H = 110.; RUNG = 30.
CRATE = (400., 345., 210.)              # the freight unit this rack is drawn for (length, width, height)
FACE = {'+x': (Y, Z, X), '-x': (-Y, Z, -X), '+y': (-X, Z, Y), '-y': (X, Z, -Y), '+z': (X, Y, Z), '-z': (X, -Y, -Z)}


class Maker:
    """lod 0 parts are in both versions; lod 1 parts only in the near one. Far cones use half the sides."""

    def __init__(self, name, near):
        self.G = K.Fn(name); self.near = near

    def grp(self, text):
        self.G.group = text

    def box(self, slot, lo, hi, tag, lod=0):
        if lod and not self.near:
            return
        lo, hi = np.minimum(V(*lo), V(*hi)), np.maximum(V(*lo), V(*hi))
        self.G.box(slot, (lo + hi) / 2, Z, X, tuple((hi - lo) / 2), tag)

    def bar(self, slot, a, b, w, tag, h=None, side=None, lod=0):
        if lod and not self.near:
            return
        self.G.bar(slot, V(*a), V(*b), w, tag, h=h, side=side, ends=True)

    def tube(self, slot, a, b, r, tag, n=12, rb=None, lod=0, inward=0):
        if lod and not self.near:
            return
        self.G.tube(slot, V(*a), V(*b), r, tag, n=n if self.near else max(6, n // 2), rb=rb, inward=inward)

    def drum(self, slot, a, b, r, tag, n=12, dish=.2, lod=0, cap=None, heads=(1, 1)):
        """closed cylinder: a band and two shallow conical heads that close to a 2 cm vent"""
        a, b = V(*a), V(*b); ax = K.nrm(b - a)
        self.tube(slot, a, b, r, tag, n, lod=lod)
        for on, p, d in ((heads[0], a, -ax), (heads[1], b, ax)):
            if on:
                self.tube(cap or slot, p, p + d * r * dish, r, tag + ' head', n, rb=2., lod=lod)

    def pad(self, slot, face, P, x, y, W, H, top, tag, cut=0., lod=0, z0=-1.):
        if lod and not self.near:
            return
        U, Vv, N = FACE[face]
        self.G.pad(slot, (V(*P), U, Vv, N), x, y, W, H, z0, top, tag, cut=cut)


def frame(near):
    m = Maker('lighterFrameNear' if near else 'lighterFrameFar', near)
    # ------------------------------------------------------------------ spine
    m.grp('spine: one box girder from the power cage to the docking nose; trolleys above, cradle and cab below')
    m.box('Porcelain', (-1070, -110, 200), (1400, 110, 350), 'spine girder')
    for x0, x1 in ((-1000, -665), (-535, 535), (665, 1170)):
        m.box('Edge', (x0, -70, 188), (x1, 70, 200), 'keel flange')
    m.tube('Porcelain', (1398, 0, 275), (1500, 0, 275), 104, 'nose taper', n=8, rb=62)
    m.box('HardSteel', (1496, -66, 209), (1530, 66, 341), 'docking head')
    for y in (-30, 30):
        m.pad('Frost', '+x', (1530, y, 275), 0, 0, 22, 36, 4, 'docking lamp')
    m.box('Mark', (1180, -114, 196), (1270, 114, 354), 'vermilion nose belt')
    for x in (-960, -860, -340, -180, -20, 140, 300, 860, 960):
        m.box('HardSteel', (x - 9, -118, 192), (x + 9, 118, 358), 'spine rib', lod=1)
    for x in (-300, 300):
        m.pad('Lamp', '-z', (x, 0, 188), 0, 0, 60, 24, 5, 'work lamp over the load', z0=-.5)
    for k, y in enumerate((-96, -84, -72)):                                    # service lines on the roof of the spine
        m.bar('Edge', (-1040, y, 354), (1170, y, 354), 7, 'service line', lod=1)
    for x in range(-940, 1170, 185):
        if min(abs(x - bx) for bx in PORTALS) < 185:
            continue
        m.box('HardSteel', (x - 5, -104, 350), (x + 5, -64, 360), 'line clip', lod=1)
    # ------------------------------------------------------------------ trolleys
    for bx in PORTALS:
        m.grp('rail trolley over the %s portal: four exposed drive wheels on the transfer rail (tread z = %d)' % ('front' if bx > 0 else 'rear', RAIL_RUN))
        m.box('HardSteel', (bx - 170, -240, 350), (bx + 170, 240, 364), 'trolley saddle')
        for sy in (-1, 1):
            m.box('HardSteel', (bx - 170, sy * 150, 364), (bx + 170, sy * 172, 545), 'trolley cheek')
            for wx in (bx - 95, bx + 95):
                m.drum('Seal', (wx, sy * 62, 480), (wx, sy * 128, 480), 80, 'drive wheel', n=16, cap='Edge')
                m.tube('HardSteel', (wx, sy * 120, 480), (wx, sy * 160, 480), 20, 'axle', n=8)
                m.pad('Mark', '+y' if sy > 0 else '-y', (wx, sy * 172, 480), 0, 0, 96, 96, 10, 'wheel hub (vermilion)', cut=28)
                m.pad('Edge', '+y' if sy > 0 else '-y', (wx, sy * 182, 480), 0, 0, 36, 36, 8, 'hub nut', cut=10, lod=1)
                m.bar('HardSteel', (wx, sy * 236, 366), (wx, sy * 175, 500), 16, 'cheek stay', side=X, lod=1)
            m.box('Edge', (bx - 150, sy * 172, 372), (bx + 150, sy * 178, 392), 'cheek stiffener', lod=1)
    # ------------------------------------------------------------------ cradle
    for px in PORTALS:
        m.grp('cradle portal at x = %d: shoulder beam under the spine, two clamp arms, fork toes that carry the load' % px)
        m.box('HardSteel', (px - 60, -480, 152), (px + 60, 480, 200), 'shoulder beam')
        for sy in (-1, 1):
            f = '+y' if sy > 0 else '-y'
            m.bar('HardSteel', (px, sy * 460, 165), (px, sy * 555, -70), 90, 'clamp arm (raked upper part)', h=70, side=X)
            m.box('HardSteel', (px - 45, sy * 520, -400), (px + 45, sy * 590, -40), 'clamp arm')
            m.box('Porcelain', (px - 38, sy * 590, -330), (px + 38, sy * 598, -130), 'arm fairing')
            m.bar('Porcelain', (px, sy * 500, 152), (px, sy * 583, -52), 76, 'arm fairing (raked)', h=8, side=X)
            m.box('Mark', (px - 39, sy * 590, -60), (px + 39, sy * 600, -44), 'arm band (vermilion)', lod=1)
            m.box('Edge', (px - 55, sy * 510, -445), (px + 55, sy * 600, -370), 'knuckle casing')
            m.box('HardSteel', (px - 45, sy * 400, -430), (px + 45, sy * 520, -380), 'fork toe')
            m.pad('Mark', '+z', (px, sy * 440, -380), 0, 0, 70, 60, 4, 'seat pad (vermilion)', z0=-.5)
            m.tube('Porcelain', (px, sy * 430, -150), (px, sy * 526, -150), 16, 'clamp ram', n=8)
            m.box('Mark', (px - 40, sy * 420, -190), (px + 40, sy * 434, -110), 'clamp shoe (vermilion)')
            m.box('Edge', (px - 26, sy * 590, -122), (px + 26, sy * 606, -70), 'berth lamp housing')
            m.pad('Frost', f, (px, sy * 606, -96), 0, 0, 36, 28, 4, 'berth lamp', z0=-.5)
            for z in (-150, -310):
                m.pad('Edge', f, (px, sy * 598, z), 0, 0, 14, 14, 3, 'fairing bolt', cut=4, lod=1, z0=-.5)
    m.grp('cradle sills: tie the two portals at toe height, so the empty cradle still reads as one frame')
    for sy in (-1, 1):
        m.box('HardSteel', (-555, sy * 545, -420), (555, sy * 585, -380), 'side sill')
        for x in (-300, 0, 300):
            m.box('Edge', (x - 8, sy * 540, -424), (x + 8, sy * 590, -376), 'sill web', lod=1)
    for lx in (-235, 235):
        for sy in (-1, 1):
            m.box('Edge', (lx - 18, sy * 60 - 18, 150), (lx + 18, sy * 60 + 18, 188), 'twist lock post')
    # ------------------------------------------------------------------ legs
    m.grp('service legs: one under each clamp arm, splayed fore and aft; the feet stand on z = -575')
    for px in PORTALS:
        sx = 1 if px > 0 else -1
        for sy in (-1, 1):
            F = V(px + sx * 170, sy * 650, -575)
            m.box('Edge', F + V(-70, -70, 0), F + V(70, 70, 20), 'foot pad')
            m.bar('HardSteel', (px + sx * 20, sy * 560, -410), F + V(0, 0, 48), 44, 'leg strut')
            m.box('Edge', F + V(-36, -36, 20), F + V(36, 36, 62), 'ankle')
            m.tube('Porcelain', (px + sx * 20, sy * 560, -300), F + V(-sx * 14, 0, 40), 14, 'leg ram', n=8, lod=1)
    # ------------------------------------------------------------------ cab
    m.grp('cab: short driving head bolted to the starboard side of the spine nose by two collars and two hangers')
    m.box('Porcelain', (1060, 170, -60), (1470, 600, 95), 'cab body')
    m.box('Seal', (1060, 190, 95), (1400, 580, 225), 'glasshouse core')
    m.box('Porcelain', (970, 160, 225), (1440, 610, 250), 'cab roof')
    m.box('Porcelain', (980, 330, -60), (1060, 600, 225), 'door vestibule')
    m.box('Porcelain', (980, 170, -60), (1060, 330, 95), 'cab body (aft inboard)')
    m.box('Seal', (990, 190, 95), (1060, 330, 225), 'glasshouse core (aft inboard)')
    m.bar('Glass', (1404, 385, 223), (1467, 385, 97), 368, 'windshield', h=10, side=Y)
    for y in (196, 574):
        m.bar('Porcelain', (1403, y, 226), (1468, y, 94), 24, 'windshield pillar', h=16, side=Y)
    m.box('Glass', (1090, 580, 122), (1370, 586, 208), 'side window')
    m.G.box('Lamp', V(1230, 587, 111), X, V(0, .5, .866), (9, 3, 138), 'warm sill slope')
    m.bar('Lamp', (1462, 215, 101), (1462, 555, 101), 8, 'warm sill under the windshield', h=8, side=X)
    m.box('Edge', (1100, 250, -78), (1400, 520, -60), 'cab belly tray')
    m.box('Lamp', (1200, 606, 232), (1380, 612, 242), 'eave light')
    for cx in (1090, 1340):
        m.box('HardSteel', (cx - 40, 110, 110), (cx + 40, 172, 300), 'cab collar')
        m.bar('HardSteel', (cx, 60, 206), (cx, 180, 30), 40, 'cab hanger', side=X)
    m.pad('Edge', '-x', (980, 465, 50), 0, 0, DOOR[0], DOOR[1], 4, 'cab door', cut=6, z0=-.5)
    m.pad('Glass', '-x', (976, 465, 105), 0, 0, 40, 50, 2, 'door light', lod=1, z0=-.5)
    m.pad('Mark', '-x', (976, 432, 45), 0, 0, 6, 22, 5, 'door handle', lod=1, z0=-.5)
    m.grp('access: foot -> ladder on the front starboard arm -> gangway -> cab door (rail %d, rungs %d apart)' % (RAIL_H, RUNG))
    m.box('Edge', (640, 430, -62), (980, 520, -54), 'gangway deck')
    for x in (648, 758, 868, 974):
        m.bar('Edge', (x, 516, -54), (x, 516, -54 + RAIL_H), 6, 'gangway post', lod=1)
    for z in (-54 + RAIL_H, -54 + RAIL_H / 2):
        m.bar('Edge', (646, 516, z), (976, 516, z), 5, 'gangway rail', lod=1)
    for y in (535, 575):
        m.bar('Edge', (652, y, -400), (652, y, 56), 5, 'ladder stringer', lod=1)
    z = -390.
    while z < -60:
        m.bar('Edge', (652, 533, z), (652, 577, z), 3.5, 'ladder rung', lod=1); z += RUNG
    for z in (-380, -260, -140, -60):
        m.box('Edge', (644, 548, z - 4), (654, 562, z + 4), 'ladder stand-off', lod=1)
    m.grp('port side of the nose: sensor boom, and a walkway on the shoulder beams along the spine')
    m.box('HardSteel', (1290, -170, 240), (1340, -108, 300), 'boom bracket')
    m.bar('HardSteel', (1315, -140, 270), (1405, -330, 140), 16, 'sensor boom')
    m.box('Edge', (1380, -362, 108), (1434, -300, 170), 'sensor head')
    m.pad('Lamp', '+x', (1434, -331, 139), 0, 0, 20, 20, 3, 'beacon', cut=6, z0=-.5)
    m.box('Edge', (-645, -205, 200), (645, -115, 206), 'walkway deck')
    for x in range(-640, 641, 213):
        m.bar('Edge', (x, -201, 206), (x, -201, 206 + RAIL_H), 6, 'walkway post', lod=1)
    for z in (206 + RAIL_H, 206 + RAIL_H / 2):
        m.bar('Edge', (-642, -201, z), (642, -201, z), 5, 'walkway rail', lod=1)
    # ------------------------------------------------------------------ power cage
    m.grp('power cage: two open ring frames on the spine tail, four longerons; tanks above the transom, thrusters below')
    for fx, last in ((-1085, False), (-1400, True)):
        for z in (326, -290):
            m.bar('HardSteel', (fx, -448, z), (fx, 448, z), 36, 'ring frame chord', h=40)
        for sy in (-1, 1):
            m.bar('HardSteel', (fx, sy * 430, -308), (fx, sy * 430, 344), 34, 'ring frame post', h=40)
        m.bar('HardSteel', (fx, -430, 32), (fx, 430, 32), 30, 'mid transom', h=36)
        if not last:
            m.bar('HardSteel', (fx, 0, -290), (fx, 0, 326), 34, 'king post', h=40)
            m.bar('HardSteel', (fx, -430, -150), (fx, 430, -150), 44, 'thrust transom')
        for sy in (-1, 1):
            for z in (326, -290):
                m.box('Edge', (fx - 29, sy * 384, z - 52 if z > 0 else z), (fx + 29, sy * 452, z if z > 0 else z + 52), 'corner gusset', lod=1)
    for sy in (-1, 1):
        for z in (326, -290):
            m.bar('HardSteel', (-1066, sy * 430, z), (-1420, sy * 430, z), 32, 'cage longeron')
        m.bar('HardSteel', (-1085, sy * 430, -290), (-1400, sy * 430, 326), 28, 'cage diagonal', side=Y)
        m.bar('HardSteel', (-1085, sy * 430, 326), (-1400, sy * 430, -290), 28, 'cage diagonal', side=Y)
        m.bar('HardSteel', (-820, sy * 40, 216), (-1085, sy * 400, -284), 36, 'thrust strut from the spine')
        m.bar('HardSteel', (-1425, sy * 215, 62), (-1066, sy * 215, 62), 50, 'tank bearer', h=24)
        m.drum('Porcelain', (-1350, sy * 215, 195), (-1130, sy * 215, 195), 100, 'propellant tank', n=16, cap='Mark' if sy > 0 else 'Porcelain')
        for x in (-1320, -1160):
            m.box('HardSteel', (x - 12, sy * 145, 74), (x + 12, sy * 285, 122), 'tank saddle')
            m.tube('HardSteel', (x - 9, sy * 215, 195), (x + 9, sy * 215, 195), 103, 'tank strap', n=16, lod=1)
        m.box('Edge', (-1425, sy * 450, 296), (-1395, sy * 482, 344), 'attitude jet block', lod=1)
        m.box('Edge', (-1110, sy * 450, 296), (-1080, sy * 482, 344), 'attitude jet block', lod=1)
    m.drum('Edge', (-1160, -150, -40), (-1160, 150, -40), 58, 'power pack', n=12)
    m.box('HardSteel', (-1110, -60, -70), (-1150, 60, -10), 'power pack seat')
    for sy in (-1, 1):
        c = V(0, sy * 235, -150)
        m.grp('%s thruster: drum body on trunnions in the rear frame, thrust tie to the front frame, flared nozzle with a light ring' % ('starboard' if sy > 0 else 'port'))
        m.drum('Edge', c + V(-1400, 0, 0), c + V(-1170, 0, 0), 95, 'thruster body', n=16, heads=(0, 1))
        for (x0, r0), (x1, r1) in (((-1312, 95), (-1296, 114)), ((-1296, 114), (-1274, 114)), ((-1274, 114), (-1258, 95))):
            m.tube('HardSteel', c + V(x0, 0, 0), c + V(x1, 0, 0), r0, 'gimbal ring', n=16, rb=r1)
        m.tube('Porcelain', c + V(-1400, 0, 0), c + V(-1630, 0, 0), 95, 'nozzle flare', n=16, rb=162)
        m.tube('Edge', c + V(-1630, 0, 0), c + V(-1646, 0, 0), 162, 'nozzle lip', n=16, rb=152)
        m.tube('Seal', c + V(-1646, 0, 0), c + V(-1455, 0, 0), 152, 'nozzle bell (inside)', n=16, rb=45, inward=1)
        m.tube('Seal', c + V(-1455, 0, 0), c + V(-1430, 0, 0), 45, 'throat (inside)', n=16, rb=2, inward=1)
        m.tube('Frost', c + V(-1636, 0, 0), c + V(-1600, 0, 0), 142.4, 'thrust light ring', n=16, rb=122.2, inward=1)
        m.box('HardSteel', (-1415, sy * 320, -172), (-1385, sy * 410, -128), 'trunnion (outboard)')
        m.box('HardSteel', (-1411, sy * 213, -62), (-1389, sy * 257, 14), 'hanger from the transom')
        m.tube('HardSteel', c + V(-1180, 0, 0), c + V(-1085, 0, 0), 24, 'thrust tie', n=8)
        for k in range(8):
            a = (k + .5) * np.pi / 4; d = V(0, np.cos(a), np.sin(a))
            m.bar('Edge', c + V(-1410, 0, 0) + d * 99, c + V(-1622, 0, 0) + d * 160.5, 8, 'flare stringer', h=6, side=np.cross(X, d), lod=1)
        m.tube('Edge', c + V(-1240, 0, 90), (-1240, sy * 215, 104), 8, 'feed line', n=6, lod=1)
    return m.G


def freight(near):
    m = Maker('lighterFreightNear' if near else 'lighterFreightFar', near)
    m.grp('rack: skid rails on the four seat pads (z = %d), posts, tier rails, top frame under the twist locks (z = 150)' % TOE_TOP)
    cols = (-680, -227, 227, 680)
    for sy in (-1, 1):
        m.box('HardSteel', (-700, sy * 380, TOE_TOP), (700, sy * 420, -336), 'skid rail')
        m.box('HardSteel', (-700, sy * 380, 110), (700, sy * 420, 150), 'top rail')
        m.box('HardSteel', (-698, sy * 42, 110), (698, sy * 78, 150), 'lock rail')
        m.box('HardSteel', (-698, sy * 385, -128), (698, sy * 415, -108), 'tier rail')
        for x in cols:
            m.box('HardSteel', (x - 20, sy * 380, -336), (x + 20, sy * 420, 110), 'rack post')
        for x0, x1 in ((cols[0], cols[1]), (cols[2], cols[3])):
            m.bar('Edge', (x0 + 20, sy * 400, -330), (x1 - 20, sy * 400, -134), 14, 'bay brace', side=Y, lod=1)
    for x in cols:
        m.box('HardSteel', (x - 20, -380, TOE_TOP), (x + 20, 380, -346), 'floor beam')
        m.box('HardSteel', (x - 15, -385, -128), (x + 15, 385, -108), 'tier beam')
        m.box('HardSteel', (x - 20, -380, 114), (x + 20, 380, 146), 'top beam')
    m.grp('freight: units of %d x %d x %d cm on bay decks; one slot left empty, two slots carry a tank on saddles' % CRATE)
    look = ['Porcelain', 'Primer', 'Edge', 'Porcelain', 'Seal', 'Primer', 'Porcelain', 'Edge', 'Mark', 'Primer', 'Porcelain', 'Seal']
    tanks = {(0, 1, 1), (1, -1, 0)}; empty = {(2, -1, 1)}; n = 0
    for b, bx in enumerate((-453.5, 0., 453.5)):
        for t, z0 in enumerate((-344., -103.)):
            m.box('Edge', (bx - 206.5, -380, z0 - 6), (bx + 206.5, 380, z0), 'bay deck')
            for sy in (-1, 1):
                slot = look[n % len(look)]; n += 1
                lo, hi = V(bx - CRATE[0] / 2, sy * 25, z0), V(bx + CRATE[0] / 2, sy * (25 + CRATE[1]), z0 + CRATE[2])
                if (b, sy, t) in empty:
                    continue
                if (b, sy, t) in tanks:
                    c = V(bx, sy * 197, z0 + 108)
                    m.drum('Porcelain', c - X * 170, c + X * 170, 96, 'freight tank', n=12, cap='Edge')
                    for x in (-110, 110):
                        m.box('HardSteel', c + V(x - 10, -105, -108), c + V(x + 10, 105, -30), 'freight tank saddle')
                    continue
                m.box(slot, lo, hi, 'freight unit')
                f = '+y' if sy > 0 else '-y'; yo = sy * (25 + CRATE[1])
                m.pad('Seal' if slot != 'Seal' else 'Edge', f, (bx, yo, z0 + 105), 0, 20, 170, 90, 3, 'unit panel', cut=8, lod=1, z0=-.5)
                for dx in (-150, 150):
                    m.bar('Edge', (bx + dx, yo + sy * 3, z0 + 18), (bx + dx, yo + sy * 3, z0 + CRATE[2] - 18), 6, 'lock bar', lod=1)
                for cx in (-1, 1):
                    for cz in (0, 1):
                        p = V(bx + cx * (CRATE[0] / 2 - 9), yo - sy * 9, z0 + 10 + cz * (CRATE[2] - 20))
                        m.box('HardSteel', p - V(10.5, 10.5, 10.5), p + V(10.5, 10.5, 10.5), 'corner casting', lod=1)
    return m.G


def hardpoints():
    feet = [[px + (1 if px > 0 else -1) * 170, sy * 650, -575] for px in PORTALS for sy in (-1, 1)]
    return {
        'frame': 'centimetres, +X forward, +Y right (starboard), +Z up; origin = centre of the envelope, the same loaded or empty',
        'envelope_cm': {'min': ENVELOPE[0].tolist(), 'max': ENVELOPE[1].tolist()},
        'feet': {'points': feet, 'pad_cm': [140, 140, 20], 'note': 'underside of the four foot pads; set these on the service deck'},
        'rail': {'tread_z': RAIL_RUN, 'centre_y': 0, 'wheel_x': [bx + dx for bx in PORTALS for dx in (-95, 95)], 'wheel_radius': 80,
                 'wheel_tread_y': [62, 128], 'clear_slot': 'a bottom flange up to 124 cm half width and 30 cm thick (z 370..400) with a web of |y| <= 40 '
                 'fits between the cheeks (inner faces y = +-150) and above the trolley saddle (top z = 364)',
                 'note': 'the lighter hangs on eight wheels that run on top of the rail flange; the legs are only for the service position'},
        'load_seats': {'points': [[px, sy * 440, TOE_TOP] for px in PORTALS for sy in (-1, 1)], 'pad_cm': [70, 60],
                       'note': 'any load stands on these four pads; skid rails 40 wide centred on y = +-400 fit'},
        'twist_locks': {'points': [[lx, sy * 60, 150] for lx in (-235, 235) for sy in (-1, 1)], 'note': 'underside of the lock posts = top of a load'},
        'clamp_shoes': {'points': [[px, sy * 420, -150] for px in PORTALS for sy in (-1, 1)], 'note': 'inner faces; a load is 840 wide here'},
        'load_space_cm': {'min': [-700, -420, TOE_TOP], 'max': [700, 420, 150], 'note': 'the rack of this package fills it exactly; a different load with the same seats and locks can replace it'},
        'freight_unit_cm': list(CRATE),
        'thrusters': {'exit_centres': [[-1646, sy * 235, -150] for sy in (-1, 1)], 'exit_radius': 152, 'axis': [-1, 0, 0], 'light_ring_radius': [122, 142]},
        'lamps': {'docking (Frost)': [[1534, -30, 275], [1534, 30, 275]], 'nose belt (vermilion)': [[1225, 0, 275]], 'berth (Frost)': [[px, sy * 610, -96] for px in PORTALS for sy in (-1, 1)],
                  'work, facing down (Lamp)': [[-300, 0, 183], [300, 0, 183]], 'cab eave (Lamp)': [[1290, 612, 237]],
                  'cab sill (Lamp)': [[1230, 589, 111], [1462, 385, 101]], 'beacon (Lamp)': [[1437, -331, 139]]},
        'cab': {'eye': [1300, 385, 120], 'door_centre': [980, 465, 50], 'door_cm': list(DOOR), 'floor_z': -50},
        'access': {'gangway_deck_top_z': -54, 'handrail_cm': RAIL_H, 'ladder_rung_pitch_cm': RUNG, 'walkway_deck_top_z': 206},
    }


HEAD = '''// ZG-K01-FIRSTHAUL-LIGHTER-08: port lighter of Yuanwang station and the freight rack it carries. Generated by
// source/lighter_build.py; edit the script, not this file. Insert after struct OrbitPier in WFBerth. Uses only
// Batch::quad and Metal::place / Metal::pad. Centimetres in the lighter's own frame: +X forward, +Y right, +Z up,
// origin at the centre of the envelope x -1650..1650, y -775..775, z -575..575 (feet on z = -575), loaded or not.
// One call draws one lighter into M; mount that Metal at the pose of the berth or of the rail.
'''
TAIL = '''// Loaded = false leaves the freight rack out and keeps the whole cradle. Near = false is the light version for 180 m and beyond.
static void portLighter(Metal& M,bool Loaded,bool Near){
    if(Near){lighterFrameNear(M);if(Loaded)lighterFreightNear(M);}
    else{lighterFrameFar(M);if(Loaded)lighterFreightFar(M);}
}
'''


def parts():
    return {'frame_near': frame(True), 'frame_far': frame(False), 'freight_near': freight(True), 'freight_far': freight(False)}


def variant(P, loaded, near):
    k = 'near' if near else 'far'
    return P['frame_' + k].items + (P['freight_' + k].items if loaded else [])


VARIANTS = (('loaded near', True, True), ('empty near', False, True), ('loaded far', True, False), ('empty far', False, False))


def text(P=None):
    P = P or parts()
    return HEAD + ''.join(K.emit(P[k]) for k in ('frame_near', 'frame_far', 'freight_near', 'freight_far')) + TAIL


if __name__ == '__main__':
    P = parts(); t = text(P)
    with open(os.path.join(OUT, 'lighter.inl'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(t)
    with open(os.path.join(OUT, 'hardpoints.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(hardpoints(), fh, ensure_ascii=False, indent=1)
    print('lighter.inl %d bytes %d lines' % (len(t.encode('utf-8')), t.count('\n')))
    for k, g in P.items():
        print(' %-13s %4d parts %6d triangles' % (k, len(g.items), sum(K.tris(it['polys']) for it in g.items)))
    for name, loaded, near in VARIANTS:
        print(' %-12s %6d triangles' % (name, sum(K.tris(it['polys']) for it in variant(P, loaded, near))))
