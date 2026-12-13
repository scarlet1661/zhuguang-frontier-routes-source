# ZG-K01-FIRSTHAUL-UPLINK-07: builds relay_work.inl (radiator + receivingBridge + relayCabin).
# Run:  python -B -X utf8 uplink_build.py        -> ../relay_work.inl
# Every dimension is in relay centimetres, UE(x,y,z) = site(y,x,z) * 100; the P1 solids the parts sit on are in
# uplink_kit (crown, radiator_p1, module_p1), measured by uplink_survey.py from the staging-p1 OBJ files.
import math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
from uplink_kit import (Fn, V, X, Y, Z, nrm, emit, XA, XF, XM, YI, ZB, ZT, DISH_Y, D_AX, B_AX, STRUT_A, STRUT_B,
                        dish_centre, DISH_CODE, blade_frames, TANK)

LEVELS = (3290., 3630., 3970., 4310.)                 # collar / batten levels of the two towers
SQ = 2. - math.sqrt(2.)
RAIL, MID = 110., 56.                                 # handrail and mid rail above the walking surface, everywhere
DOOR = (90., 200.)                                    # every personnel door
WINDOW_H, WALK_WINDOW_H = 150., 90.                   # room window band; walkway slot
STOREY = 500.                                         # ServiceModule floor to floor, the pitch of its P1 aft window strips


def blk(G, slot, c, h, tag):                          # axis box, half sizes (x, y, z)
    G.box(slot, c, Z, X, h, tag)


def xbar(G, slot, x0, x1, lat, z, wy, wz, tag, ends=False):
    G.box(slot, V((x0 + x1) / 2, lat, z), X, Y, (wy / 2, wz / 2, (x1 - x0) / 2), tag, ends)


def ybar(G, slot, x, y0, y1, z, wx, wz, tag, ends=False):
    y0, y1 = min(y0, y1), max(y0, y1)
    G.box(slot, V(x, (y0 + y1) / 2, z), Y, X, (wx / 2, wz / 2, (y1 - y0) / 2), tag, ends)


def zbar(G, slot, x, lat, z0, z1, wx, wy, tag, ends=False):
    G.box(slot, V(x, lat, (z0 + z1) / 2), Z, X, (wx / 2, wy / 2, (z1 - z0) / 2), tag, ends)


def octa(G, slot, P, N, r, z0, top, tag):             # capped octagonal boss (pin, coupling, cover) pointing along N
    N = nrm(N); U = nrm(np.cross(N, Z)) if abs(N[2]) < .9 else X; W = np.cross(N, U)
    G.pad(slot, (np.asarray(P, float), U, W, N), 0, 0, 2 * r, 2 * r, z0, top, tag, cut=r * SQ)


def run(G, slot, pts, r, n, tag):                     # conduit through pts with a fitting at every bend
    for a, b in zip(pts, pts[1:]):
        G.tube(slot, a, b, r, tag, n)
    for p in pts[1:-1]:
        blk(G, slot, p, (r + 1.2,) * 3, tag + ' fitting')


def zc(lat):                                          # height of the strut centreline at |lateral|
    return 2342. + (abs(lat) - 1615.) * 570. / 750.


STRUT_UP = 55. / math.cos(math.atan2(570., 750.))     # vertical half depth of the 110 cm strut sleeve


# ====================================================================== radiator (one blade, repeated on eight)
def radiator():
    G = Fn('radiator', blade_frames())
    O = V(0, 0, 0); FR = (O, X, Y, Z); BK = (O, X, Y, -Z)        # radiating side, structure side
    cols = [3848. + 1122. * (c - 2.5) for c in range(6)]         # segment joints: 1043 .. 6653 from the mast axis
    rows = [1200. * r - 1800. for r in range(4)]
    dep = lambda s: 290. - (s - 1060.) * 190. / 5640.            # boom chord stands 2.9 m off the blade at the root, 1.0 m at the tip

    G.group = 'hot end: root manifold box on the root pipe, front cover with the five kept marks'
    G.box('HardSteel', V(932, 0, 0), Y, X, (128, 62, 2380), 'root manifold box')
    G.pad('Edge', FR, 930, 0, 200, 4600, 61, 66, 'manifold cover')
    for k in range(-2, 3):
        G.pad('HardSteel', FR, 930, 1166. * k, 170, 69, 65, 72, 'inspection cap', cut=4)
        G.pad('Mark', FR, 930, 1166. * k, 148, 40, 71, 75, 'manifold mark (existing)')
    G.group = 'radiating side: twenty tiles in five segments, flow bar and two capillary returns on each, segment joints, edge frame'
    for r, v in enumerate(rows):
        for c in range(5):
            s = 3800. + (c - 2) * 1122. + 48.
            col = 'Porcelain' if (c == 0 or (c == 4 and r % 2 == 0)) else 'Edge' if r % 2 else 'Glass'
            G.pad(col, FR, s, v, 1090, 1092, 24, 32, 'radiating tile')
            G.pad('HardSteel', FR, s - 511., v, 29, 907, 31, 38, 'flow bar')
            for i in (-1, 1):
                G.pad('Primer', FR, s + 10., v + 293. * i, 901, 39, 31.6, 37, 'capillary return')
    for s in cols[1:]:
        G.pad('HardSteel', FR, s, 0, 36, 4750, 24, 40, 'segment joint')
    G.pad('HardSteel', FR, 6701, 0, 88, 4738, 24, 39, 'tip channel')
    for sg in (-1, 1):
        G.pad('Seal', FR, 3903, sg * 2354., 5686, 63, 24, 41, 'edge frame')
        G.pad('Edge', FR, 3900, sg * 2342., 5472, 26, 40, 47, 'edge seal')

    G.group = 'structure side: back sheets with heat-pipe runs, joint ribs with edge latches, edge frame'
    for r, v in enumerate(rows):
        for c in range(5):
            s = 3800. + (c - 2) * 1122. + 48.
            G.pad('Seal' if (r + c) % 2 else 'HardSteel', BK, s, v, 1090, 1092, 24, 30, 'back sheet')
            for i in (-1, 1):
                G.pad('Primer', BK, s, v + 273. * i, 1040, 26, 29, 36, 'heat-pipe run')
    for s in cols[1:]:
        G.box('Edge', V(s, 0, -50), Y, X, (20, 25, 2380), 'joint rib')
        for sg in (-1, 1):
            blk(G, 'HardSteel', V(s, sg * 2325., -52), (30, 26, 28), 'joint latch')
    for sg in (-1, 1):
        G.pad('Seal', BK, 3903, sg * 2354., 5686, 63, 24, 41, 'edge frame')

    G.group = 'structure side: two tapered booms (chord, posts at the joints, ties), cross ties between the booms'
    for v in (-1200., 1200.):
        blk(G, 'HardSteel', V(996, v, -186), (71, 60, 125), 'boom root bracket')
        G.bar('Edge', V(1040, v, -dep(1040.)), V(6690, v, -dep(6690.)), 60, 'boom chord', side=Y, ends=True)
        for j, s in enumerate(cols[1:]):
            G.bar('Edge', V(s, v, -25), V(s, v, -dep(s)), 36, 'boom post', side=Y)
            a = V(1050, v, -75) if j == 0 else V(cols[j], v, -32)
            G.bar('Edge', a, V(s, v, -dep(s)), 24, 'boom tie', side=Y)
    for j, s in enumerate(cols[1:]):
        G.bar('Edge', V(s, -1200, -dep(s)), V(s, 1200, -dep(s)), 30, 'boom cross tie', side=X)
        if j:
            p = cols[j]
            G.bar('Edge', V(p, -1190, -dep(p)), V(s, 1190, -dep(s)), 20, 'boom plan brace', side=Z, ends=True)
            G.bar('Edge', V(p, 1190, -dep(p)), V(s, -1190, -dep(s)), 20, 'boom plan brace', side=Z, ends=True)

    G.group = 'hot end, structure side: supply and return headers, a valve per tile row, loop pump'
    for s in (880., 985.):
        G.tube('Porcelain', V(s, -2300, -80), V(s, 2300, -80), 20, 'supply header' if s < 900 else 'return header', 8)
    for sg in (-1, 1):
        blk(G, 'Edge', V(932, sg * 2310., -84), (85, 24, 26), 'header end block')
    for v in rows:
        blk(G, 'Edge', V(932, v, -94), (75, 30, 34), 'row valve')
        octa(G, 'Porcelain', V(932, v, -128), -Z, 16, 0, 22, 'valve actuator')
    blk(G, 'Primer', V(932, 0, -116), (80, 100, 52), 'loop pump')
    G.group = 'loop: supply along the top edge, return along the bottom, clipped at every joint; cold end: tip header and return bends'
    for sg in (-1, 1):
        G.tube('Porcelain', V(1000, sg * 2290., -84), V(6740, sg * 2290., -84), 14, 'loop pipe', 6)
        for s in cols[1:]:
            blk(G, 'HardSteel', V(s, sg * 2290., -80), (16, 20, 22), 'loop clip')
        blk(G, 'Edge', V(6740, sg * 2290., -84), (26, 26, 26), 'return bend')
    G.tube('Porcelain', V(6740, -2290, -84), V(6740, 2290, -84), 16, 'tip header', 6)
    for v in (-1200., 0., 1200.):
        blk(G, 'HardSteel', V(6740, v, -60), (14, 20, 26), 'tip header stand-off')

    for par, sg, far in ((0, -1, 3330.), (1, 1, -3400.)):       # even blades sit on the lower collar, odd hang from the upper
        G.par = par
        G.group = 'root, %s blades: seat block and pins on the %s collar, stay and coolant feed to the other collar' % (
            'even' if par == 0 else 'odd', 'lower' if par == 0 else 'upper')
        blk(G, 'Edge', V(900, sg * 2340., 0), (110, 50, 90), 'root seat block')
        for w in (-1, 1):
            octa(G, 'Porcelain', V(900, sg * 2340., w * 90.), Z * w, 22, 0, 12, 'seat pin')
        G.bar('HardSteel', V(930, -sg * 2350., 0), V(835, far, 0), 34, 'root stay', side=Z)
        G.tube('Porcelain', V(880, -sg * 2318., -84), V(848, far, -44), 12, 'coolant feed', 6)
    G.par = 2
    return G


# ====================================================================== receivingBridge
def bridge():
    G = Fn('receivingBridge'); G.rails = []
    for d in (-1, 1):
        n = 'L' if d < 0 else 'R'
        G.group = 'leg %s: roof shoe, clevises, deep strut sleeves' % n
        blk(G, 'HardSteel', (XM, d * 1600, 2330), (190, 80, 20), 'bearing shoe on the 23.10 m roof')
        for xs in (3850., 4100.):
            s = 1 if xs > XM else -1
            blk(G, 'Edge', (xs, d * 1628, 2371), (40, 44, 23), 'clevis block')
            octa(G, 'Porcelain', V(xs + s * 40, d * 1628, 2374), X * s, 12, -1, 8, 'clevis pin')
            A, B = STRUT_A(xs, d), STRUT_B(xs, d)
            G.bar('HardSteel', A + nrm(B - A) * 24., B, 72, 'strut sleeve', h=110, side=X)
        A, B = STRUT_A(4100., d), STRUT_B(4100., d)
        G.box('Mark', (A + B) / 2 + X * 37.5, B - A, X, (1.5, 15, 390), 'leg stripe (existing mark)')
        pt = lambda xs, lat: STRUT_A(xs, d) + (STRUT_B(xs, d) - STRUT_A(xs, d)) * ((lat - 1615.) / 750.)
        if d < 0:
            G.group = 'leg L: stair between the struts, handrails'
            blk(G, 'Edge', (XM, d * 1602, 2359), (60, 13, 9), 'first step on the shoe')
            for k in range(30):
                lat = 1627. + 25. * k
                G.box('Edge', V(XM, d * lat, zc(lat) + 36), X, Y, (12, 1.5, 68 if 2112. < lat < 2248. else 93), 'stair tread')
            for xs in (3850., 4100.):
                for lat in (1640., 1780., 1920., 2060., 2290.):
                    G.bar('Edge', pt(xs, lat) + Z * 40, pt(xs, lat) + Z * (36 + RAIL), 4, 'stair stanchion', side=X)
                G.bar('Edge', pt(xs, 1630.) + Z * (37.5 + RAIL), pt(xs, 2353.) + Z * (37.5 + RAIL), 5, 'stair handrail', side=X, ends=True)
                G.bar('Edge', pt(xs, 1630.) + Z * (37.5 + MID), pt(xs, 2353.) + Z * (37.5 + MID), 3.5, 'stair mid rail', side=X, ends=True)
            G.rails.append(('stair', 37.5 + RAIL, 37.5))
        else:
            G.group = 'leg R: lacing between the struts'
            f = lambda xs, t: STRUT_A(xs, d) + (STRUT_B(xs, d) - STRUT_A(xs, d)) * t
            for t in (.15, .45, .9):
                G.bar('Edge', f(3850., t), f(4100., t), 18, 'strut batten')
            G.bar('Edge', f(3850., .15), f(4100., .45), 14, 'strut lacing', ends=True)
            G.bar('Edge', f(4100., .45), f(3850., .9), 14, 'strut lacing', ends=True)

        G.group = 'tower base %s: inner chords down to the roof on a plinth, base tie and cross brace, node casings where the struts cross' % n
        blk(G, 'HardSteel', (XM, d * YI, 2330), (190, 80, 20), 'tower plinth on the 23.10 m roof')
        xbar(G, 'HardSteel', 3905, 4045, d * YI, 2376, 30, 30, 'base tie beam')
        G.bar('Edge', V(3903, d * YI, 2400), V(4047, d * YI, 2690), 14, 'base cross brace', ends=True)
        G.bar('Edge', V(4047, d * YI, 2400), V(3903, d * YI, 2690), 14, 'base cross brace', ends=True)
        for xp in (XA, XF):
            s = 1 if xp > XM else -1
            zbar(G, 'HardSteel', xp, d * YI, 2340, 4652, 100, 100, 'inner chord sleeve', ends=True)
            blk(G, 'Edge', (xp, d * YI, 2360), (62, 62, 15), 'chord base flange')
            blk(G, 'HardSteel', (xp, d * YI, zc(YI)), (60, 62, 86), 'strut node casing')
            octa(G, 'Porcelain', V(xp + s * 60, d * YI, zc(YI)), X * s, 16, -1, 9, 'node pin')
            for zl in LEVELS:
                blk(G, 'Edge', (xp, d * YI, zl), (58, 58, 14), 'chord collar')

        G.group = 'knee %s: node casings, pins, landing, guard rail' % n
        for xp in (XA, XF):
            s = 1 if xp > XM else -1
            blk(G, 'HardSteel', (xp, d * 2390, 2925), (56, 70, 60), 'knee node casing')
            octa(G, 'Porcelain', V(xp + s * 56, d * 2376, 2922), X * s, 15, -1, 9, 'knee pin')
        blk(G, 'Edge', (XM, d * 2400, 2926), (66, 18, 18), 'knee tie')
        blk(G, 'Primer', (XM, d * 2400, 2959), (70, 50, 3), 'landing deck')
        for xg in (3910., 4040.):
            zbar(G, 'Edge', xg, d * 2447, 2960, 2962 + RAIL, 4, 4, 'landing stanchion')
        xbar(G, 'Edge', 3903, 4047, d * 2447, 2962 + RAIL, 5, 5, 'landing guard rail')
        xbar(G, 'Edge', 3903, 4047, d * 2447, 2962 + MID, 3, 3, 'landing mid rail')
        G.rails.append(('landing %s' % n, 2962 + RAIL, 2962))
        blk(G, 'HardSteel', (4040, d * 2400, 3180), (5, 12, 2.5), 'lamp hood')
        G.pad('Lamp', (V(4040, d * 2400, 3177.5), Y, X, -Z), 0, 0, 18, 7, 0, 2, 'landing work lamp')

        G.group = 'tower %s: post sleeves and collars, braced front and back faces, laced side faces, web plates at the base and the beam end' % n
        for xp in (XA, XF):
            s = 1 if xp > XM else -1
            zbar(G, 'HardSteel', xp, d * 2400, 2960, 4652, 100, 100, 'post sleeve', ends=True)
            for zl in LEVELS:
                blk(G, 'Edge', (xp, d * 2400, zl), (58, 58, 14), 'post collar')
                ybar(G, 'Edge', xp, d * (YI + 50), d * 2350, zl, 18, 18, 'face batten')
            for i in range(3):
                ya, yb = (YI + 52., 2348.) if i % 2 == 0 else (2348., YI + 52.)
                G.bar('Edge', V(xp, d * ya, LEVELS[i] + 26), V(xp, d * yb, LEVELS[i + 1] - 26), 14, 'face diagonal', side=X, ends=True)
            blk(G, 'Primer', (xp + s * 36, d * 2290, 3125), (4, 64, 163), 'base web plate')
            blk(G, 'Primer', (xp + s * 36, d * 2290, 4500), (4, 64, 116), 'beam end web plate')
            G.bar('HardSteel', V(xp, d * (YI - 30), 3990), V(xp, d * 1800, ZB - 28), 44, 'knee brace', side=X, ends=True)
        zs = (2964.,) + LEVELS + (4608.,)
        for lat, segs in ((d * 2440., range(5)), (d * YI, range(1, 4))):      # outer face full height; inner face leaves the stair and catwalk ways open
            for zl in LEVELS:
                xbar(G, 'Edge', 3911 if abs(lat) > 2400 else 3905, 4039 if abs(lat) > 2400 else 4045, lat, zl, 16, 16, 'tower batten')
            for i in segs:
                xa, xb = (3902., 4048.) if i % 2 == 0 else (4048., 3902.)
                G.bar('Edge', V(xa, lat, zs[i] + 24), V(xb, lat, zs[i + 1] - 24), 13, 'tower lacing', ends=True)
        if d < 0:
            G.group = 'tower L: ladder inside the tower'
            for la in (-22., 22.):
                zbar(G, 'Edge', 3922, d * 2400 + la, 2961, 4500, 5, 5, 'ladder stringer', ends=True)
                for zl in LEVELS:
                    xbar(G, 'Edge', 3903, 3922, d * 2400 + la, zl, 4, 4, 'ladder stand-off')
            for k in range(51):
                G.box('Edge', V(3922, d * 2400, 2992. + 30. * k), Y, X, (1.6, 1.6, 22), 'ladder rung', False)
        else:
            G.group = 'tower R: feeder cabinet on the landing, landing extension'
            blk(G, 'Primer', (XM, d * 2317, 2959), (128, 33, 3), 'landing extension')
            for xs in (3853., 4097.):
                zbar(G, 'Edge', xs, d * 2318, zc(2318) + STRUT_UP - 8, 2958, 6, 6, 'landing prop')
            blk(G, 'Primer', (3945, d * 2400, 3017), (38, 40, 55), 'feeder cabinet')
            fr = (V(3981, 0, 0), Y, Z, X)
            G.pad('Edge', fr, d * 2400, 3017, 62, 92, -1, 2.5, 'cabinet door')
            G.pad('HardSteel', fr, d * 2400 + 22, 3017, 4, 20, 2, 5.5, 'cabinet handle')
            G.pad('Lamp', fr, d * 2400 - 20, 3056, 6, 4, 2, 3.4, 'cabinet status light')

    G.group = 'beam: chord casings and web diagonals'
    for x in (XA, XF):
        for z in (ZB, ZT):
            ybar(G, 'Edge', x, -2456, 2456, z, 76, 76, 'chord casing', ends=True)
        for k in range(8):
            ya = -2400. + 600. * k
            G.bar('Primer', V(x, ya + 26.8, ZB + 13.4), V(x, ya + 573.2, ZT - 13.4), 62, 'web diagonal casing', side=X)
    G.group = 'beam: gussets and pins at the panel points'
    for x, s in ((XA, -1), (XF, 1)):
        fr = (V(x, 0, 0), Y, Z, X * s)
        for k in range(8):
            ya = -2400. + 600. * k
            G.pad('Edge', fr, ya + 52, ZB + 40, 150, 104, 36, 46, 'bottom gusset', cut=30)
            G.pad('Edge', fr, ya + 548, ZT - 40, 150, 104, 36, 46, 'top gusset', cut=30)
            if s > 0:
                octa(G, 'Porcelain', V(x + 45, ya + 40, ZB + 22), X, 9, -1, 6, 'gusset pin')
                octa(G, 'Porcelain', V(x + 45, ya + 560, ZT - 22), X, 9, -1, 6, 'gusset pin')
    G.group = 'beam: cross frames and deck bearers'
    for k in range(9):
        lat = -2400. + 600. * k
        xbar(G, 'Edge', 3891, 4059, lat, ZT, 18, 16, 'top cross strut')
        if 0 < k < 8:
            xbar(G, 'Edge', 3891, 4059, lat, 4366, 18, 16, 'deck bearer')
    for lat in (-2332., 2332.):
        xbar(G, 'Edge', 3891, 4059, lat, 4366, 18, 16, 'deck bearer at the well')

    G.group = 'catwalk inside the truss: deck panels, kick plates, stanchions, rails'
    edges = (-2340., -1800., -1200., -600., 0., 600., 1200., 1800., 2340.)
    for i in range(8):
        y0, y1 = edges[i] + 3, edges[i + 1] - 3
        blk(G, 'Primer', (3976, (y0 + y1) / 2, 4377), (64, (y1 - y0) / 2, 3), 'deck panel')
    for xr in (3915., 4037.):
        ybar(G, 'HardSteel', xr + (-1.5 if xr < XM else 1.5), -2340, 2340, 4387, 3, 14, 'kick plate', ends=True)
        for i in range(31):
            zbar(G, 'Edge', xr, -2300. + 151. * i, 4378, 4380 + RAIL - 1, 4, 4, 'catwalk stanchion')
        ybar(G, 'Edge', xr, -2340, 2340, 4380 + RAIL, 5, 5, 'catwalk handrail', ends=True)
        ybar(G, 'Edge', xr, -2340, 2340, 4380 + MID, 3.5, 3.5, 'catwalk mid rail', ends=True)
    xbar(G, 'Edge', 3914, 4038, 2336, 4380 + RAIL, 4, 4, 'end rail')
    xbar(G, 'Edge', 3914, 4038, 2337, 4380 + MID, 3, 3, 'end mid rail')
    G.rails.append(('catwalk', 4380 + RAIL, 4380))

    G.group = 'beam: cable tray under the aft top chord, hangers'
    ybar(G, 'HardSteel', 3911, -1562, 2396, 4596, 26, 3, 'tray floor', ends=True)
    for xl in (3898.2, 3923.8):
        ybar(G, 'HardSteel', xl, -1562, 2396, 4601, 2.4, 10, 'tray lip', ends=True)
    for k in range(2, 8):
        zbar(G, 'Edge', 3923.8, -2400. + 600. * k, 4595.5, 4644, 4, 4, 'tray hanger')

    G.group = 'beam: back spine on saddles, end anchors'
    ybar(G, 'HardSteel', 3855, -2334, 2334, 4722, 44, 36, 'back spine', ends=True)
    for lat in range(-2100, 2101, 300):
        if min(abs(lat - a) for a in DISH_Y) > 130:
            blk(G, 'Edge', (3855, lat, 4696), (27, 9, 8.5), 'spine saddle')
    for d in (-1, 1):
        blk(G, 'Edge', (3855, d * 2328, 4720), (31, 12, 33), 'spine end anchor')

    for i, a in enumerate(DISH_Y):
        C = dish_centre(a)
        G.group = 'receiver %d: drive seat on the spine, slew ring, back yoke, hub drum, back ribs' % i
        blk(G, 'HardSteel', (3915, a, 4743), (80, 108, 38), 'drive seat')
        G.pad('Primer', (V(3995, 0, 0), Y, Z, X), a, 4743, 150, 46, -1, 4, 'gearbox cover', cut=5)
        G.pad('Porcelain', (V(3951, a, 4781), X, Y, Z), 0, 0, 112, 112, -1, 9, 'slew ring', cut=56 * SQ)
        T0 = V(XM, a, 4700); up = nrm(V(3995, a, 5050) - D_AX * 120. - T0)
        G.box('Primer', T0 + up * 199. - D_AX * 34., up, Y, (40, 22, 119), 'pedestal back yoke')
        G.pad('HardSteel', (C, Y, B_AX, -D_AX), 0, 0, 176, 176, 21, 76, 'hub drum', cut=88 * SQ)
        for j in range(8):
            t = (j + .5) * math.pi / 4.; e = math.cos(t) * Y + math.sin(t) * B_AX; tan = -math.sin(t) * Y + math.cos(t) * B_AX
            G.bar('Edge', C - D_AX * 36. + e * 84., C + D_AX * 62. + e * 322., 7, 'back rib', h=18, side=tan, ends=True)
        # the P1 pedestal (60 cm square) stands up to 20 cm proud of the P1 bowl below the vertex
        G.pad('Porcelain', (C, Y, B_AX, D_AX), 0, 0, 300, 300, 2, 24, 'vertex plate', cut=150 * SQ)
        blk(G, 'Primer', (3855, a - 150, 4762), (28, 30, 22), 'junction box on the spine')
        G.tube('Porcelain', C - D_AX * 50. - Y * 70., V(3855, a - 150, 4778), 2.5, 'hub pigtail', 4)
        G.group = 'receiver %d: service platform, rails, ladder from the catwalk, work lamp' % i
        blk(G, 'Primer', (3915, a + 175, 4695), (80, 65, 3), 'service platform')
        xbar(G, 'Edge', 3891, 4059, a + 175, 4686, 16, 12, 'platform bearer', ends=True)
        for xr in (3838., 3992.):
            for la in (115., 235.):
                zbar(G, 'Edge', xr, a + la, 4697, 4698 + RAIL - 1, 4, 4, 'platform stanchion')
            ybar(G, 'Edge', xr, a + 112, a + 238, 4698 + RAIL, 5, 5, 'platform rail', ends=True)
            ybar(G, 'Edge', xr, a + 115, a + 235, 4698 + MID, 3, 3, 'platform mid rail')
        for xs in (3932., 3972.):
            zbar(G, 'Edge', xs, a + 245, 4376, 4698 + RAIL + 4, 4, 4, 'platform ladder stringer', ends=True)
        for k in range(13):
            xbar(G, 'Edge', 3932, 3972, a + 245, 4410. + 30. * k, 3, 3, 'platform ladder rung')
        blk(G, 'HardSteel', (4062, a + 175, 4609.5), (5, 12, 2.5), 'lamp hood')
        G.pad('Lamp', (V(4062, a + 175, 4607), Y, X, -Z), 0, 0, 18, 7, 0, 2, 'catwalk work lamp')
        G.rails.append(('receiver platform %d' % i, 4698 + RAIL, 4698))

    G.group = 'feeders: junction boxes to the tray, bend box, riser, cabinet, conduit down the inner chord to the box on the plinth'
    for i, a in enumerate(DISH_Y):
        xk = 3904. + 7. * i
        run(G, 'Porcelain', [V(3880, a - 150, 4762), V(xk, a - 150, 4762), V(xk, a - 150, 4600.5), V(xk, 2390, 4600.5)], 2.2, 4, 'feeder %d' % i)
    blk(G, 'HardSteel', (3911, 2400, 4594), (17, 18, 16), 'bend box')
    G.tube('Edge', V(3916, 2400, 4582), V(3916, 2400, 3068), 7, 'riser conduit', 6)
    for zl in LEVELS:
        blk(G, 'HardSteel', (3911, 2400, zl + 22), (7, 9, 4), 'riser clip')
    run(G, 'Edge', [V(3945, 2370, 2975), V(3945, 2255, 2975), V(3945, 2255, 2940), V(3945, 2108, 2940), V(3896, 2108, 2940), V(3896, 2108, 2392)],
        6, 6, 'roof conduit')
    for z in (2520., 2870.):
        blk(G, 'HardSteel', (3895, 2119, z), (9, 13, 5), 'conduit clip')
    blk(G, 'Primer', (3896, 2104, 2376), (30, 28, 28), 'roof junction box')
    return G


# ====================================================================== relayCabin
def cabin():
    G = Fn('relayCabin')
    # ---- ServiceModule: operating face (site y = -81 m) and the upper return
    F = (V(-8100, 12000, 4000), Y, Z, X)
    G.group = 'ServiceModule face: bay panels between pilasters'
    for a0 in (-766., 766.):
        for m, w in ((-543.75, 368.), (0., 691.), (543.75, 368.)):
            G.pad('Seal', F, a0 + m, 0, w, 1480, -1, 16, 'bay panel')
        for m in (-735., -352.5, 352.5, 735.):                       # on the mullion lines, never across an opening
            if abs(a0 + m) < 100:                                    # the two at the centre stop above the supply boom
                G.pad('HardSteel', F, a0 + m, 220, 30, 1100, -1, 44, 'pilaster')
            else:
                G.pad('HardSteel', F, a0 + m, 0, 30, 1540, -1, 44, 'pilaster')
    G.group = 'ServiceModule face: window rows one storey apart (same openings in plan, same lit pattern), rails and mullions'
    for a0 in (-766., 766.):
        for n in range(2):
            y = STOREY * n
            G.pad('HardSteel', F, a0, y, 1463, 300, 14, 40, 'deck band')
            G.pad('Edge', F, a0, y + WINDOW_H / 2 + 11, 1209, 22, 40, 56, 'window head rail')
            G.pad('Edge', F, a0, y - WINDOW_H / 2 - 13, 1209, 26, 40, 58, 'window sill rail')
            for k in range(-2, 3):
                G.pad('Lamp' if (k + n * 3) % 4 == 0 else 'Glass', F, a0 + 235. * k, y, 189, WINDOW_H, 39, 43, 'window', cut=10)
            for k in range(-3, 3):
                G.pad('Edge', F, a0 + 235. * (k + .5), y, 40 if -3 < k < 2 else 30, WINDOW_H, 40, 56, 'window mullion')
        G.pad('HardSteel', F, a0, -STOREY, 1100, 201, 14, 40, 'louvre housing', cut=6)
        for k in range(-2, 3):
            G.pad('Edge', F, a0, -STOREY - 8. + 30. * k, 1033, 16, 39, 62, 'louvre slat', cut=2)
    G.group = 'ServiceModule face: root of the P1 supply boom (three chord sockets tied to each other)'
    for a, y in ((-354., -750.), (354., -750.), (0., -396.)):
        G.pad('Edge', F, a, y, 110, 110, -1, 60, 'boom chord socket', cut=14)
    G.pad('HardSteel', F, 0, -750, 600, 36, -1, 30, 'boom root tie')
    for s in (-1, 1):
        G.pad('HardSteel', F, s * 177., -573, 392, 36, -1, 31, 'boom root tie', tilt=-s * math.pi / 4.)
    G.group = 'ServiceModule face: end frames with clamped pipe pairs'
    for a0 in (-1840., 1840.):
        G.pad('HardSteel', F, a0, 0, 150, 1700, -1, 50, 'end pilaster')
        for k in range(3):
            G.pad('Edge', F, a0, 656. * (k - 1), 196, 70, 48, 78, 'pipe clamp', cut=6)
        for y in (-850., 850.):
            G.pad('HardSteel', F, a0, y, 196, 44, 48, 80, 'pipe header', cut=4)
        for o in (-58., 58.):
            G.tube('Edge', V(-8100 + 62, 12000 + a0 + o, 4000 - 850), V(-8100 + 62, 12000 + a0 + o, 4000 + 850), 12, 'service pipe', 6)
    G.group = 'ServiceModule upper return: housing and seven louvred bays'
    G.pad('HardSteel', F, 0, 1345, 3003, 617, -254, 25, 'upper return housing', cut=10)
    for j in range(-3, 4):
        G.pad('Edge', F, j * 402., 1344, 362, 498, 23, 40, 'cooler bay frame', cut=8)
        for k in range(-2, 3):
            G.pad('HardSteel', F, j * 402., 1344 + 86. * k, 300, 40, 39, 58, 'cooler slat', cut=3)

    # ---- the red P1 tank at the port end of the module: a vessel with heads, held to the module, not a cut cylinder
    T = TANK; rad = lambda t: X * math.cos(t) + Z * math.sin(t)
    G.group = 'tank: outboard dished head with manway, head flange, neck skirt to the module wall'
    for (y0, r0), (y1, r1) in zip(((-398., 552.), (-460., 520.), (-520., 420.)), ((-460., 520.), (-520., 420.), (-560., 280.))):
        G.tube('HardSteel', T + Y * y0, T + Y * y1, r0, 'dished head', 16, rb=r1)
    octa(G, 'Edge', T - Y * 560., -Y, 300, -1, 16, 'manway cover')
    octa(G, 'Porcelain', T - Y * 576., -Y, 60, -1, 14, 'manway hub')
    G.tube('Edge', T - Y * 410., T - Y * 378., 572, 'head flange', 16)
    G.tube('Edge', T - Y * 410., T - Y * 410.5, 572, 'head flange face', 16, rb=536)
    G.tube('Edge', T - Y * 378., T - Y * 377.5, 572, 'head flange face', 16, rb=596)
    G.tube('HardSteel', T + Y * 398., T + Y * 612., 552, 'neck skirt', 16, rb=330)
    G.group = 'tank: shell straps between the belts, cradle rails from the inboard belt to feet on the module wall, vent line'
    for k in range(8):
        e = rad((k + .5) * math.pi / 4.)
        G.box('Edge', T + e * 706., Y, e, (5, 9, 338), 'shell strap')
    W = (V(-9500, 9800, 4000), X, Z, -Y)
    for k in range(4):
        e = rad((k + .5) * math.pi / 2.)
        G.bar('Edge', T + Y * 210. + e * 705., T + Y * 612. + e * 705., 32, 'cradle rail', side=e)
        G.pad('HardSteel', W, e[0] * 705., e[2] * 705., 96, 96, -1, 9, 'rail foot', cut=10)
    run(G, 'Porcelain', [T + V(0, -394, 560), T + V(0, -394, 745), T + V(0, 612, 745)], 12, 6, 'vent line')
    for y in (-210., 210.):
        blk(G, 'HardSteel', T + V(0, y, 730), (10, 20, 8), 'vent line stand-off')

    # ---- inclined connecting trunk (mesh_1371): same basis as the current skin, face at depth 489
    P = V(4470.9473, 8033.0566, 1757.264); Span = V(.9180891, .35697466, .17228313)
    Out = V(.36239338, -.93202525, 0.); Top = V(-.16057222, -.06243426, .98504746)
    T = (P, Span, Top, Out)
    wp = lambda u, v, dp: P + Span * u + Top * v + Out * dp
    G.group = 'trunk coarse: pressure skin, walkway tube with stepped shoulders, ring frames, bellows ribs at both ends'
    G.pad('HardSteel', T, 0, 0, 2985, 991, 489, 500, 'pressure skin')
    G.pad('Primer', T, 0, 185, 2985, 290, 499, 560, 'pressure walkway tube')
    for v in (185. - 158., 185. + 158.):
        G.pad('Edge', T, 0, v, 2985, 26, 499, 538, 'walkway shoulder')
    for u in (-1470., -825., -275., 275., 825., 1470.):
        G.pad('Edge', T, u, 0, 44 if abs(u) > 1000 else 40, 991, 499, 585, 'ring frame')
    for s in (-1, 1):
        for u in (1352., 1384., 1416.):
            G.pad('HardSteel', T, s * u, 0, 12, 991, 499, 572, 'bellows rib')
    G.group = 'trunk medium: stringers, walkway windows'
    G.pad('HardSteel', T, 0, 462, 2985, 50, 499, 545, 'top stringer')
    G.pad('HardSteel', T, 0, -470, 2985, 44, 499, 540, 'bottom stringer')
    for j in range(-2, 3):
        u = 550. * j; h = WALK_WINDOW_H / 2
        G.pad('HardSteel', T, u, 205. + h + 6, 330, 12, 559, 572, 'window head')
        G.pad('HardSteel', T, u, 205. - h - 6, 330, 12, 559, 572, 'window sill')
        for s in (-1, 1):
            G.pad('HardSteel', T, u + s * 158., 205, 14, WALK_WINDOW_H, 559, 572, 'window jamb')
        G.pad('Frost' if j in (-2, 0) else 'Glass', T, u, 205, 302, WALK_WINDOW_H, 559, 562.5, 'walkway window')
    G.group = 'trunk fine: marks (unchanged), service couplings, access doors, work lamps, grab rail, conduit'
    for j in range(-2, 3):
        u = 550. * j
        G.pad('Seal', T, u, -210, 250, 48, 499, 512, 'mark rail')
        G.pad('Lamp' if j == 2 else 'Mark', T, u, -210, 235, 34, 511, 517, 'bay mark', cut=6, lip=4)
        G.pad('Seal', T, u - 118., -95, 190, 96, 499, 506, 'coupling panel')
        for m in (-1, 0, 1):
            octa(G, 'Porcelain', wp(u - 118. + 58. * m, -95, 505), Out, 13, 0, 19, 'service coupling')
        G.pad('Primer', T, u + 185., -104, DOOR[0], DOOR[1], 499, 511, 'access door', cut=6)
        G.pad('Edge', T, u + 217., -104, 8, 60, 510, 517, 'door handle')
        G.pad('HardSteel', T, u + 185., 7, 64, 8, 499, 530, 'lamp hood')
        G.pad('Lamp', T, u + 185., -.5, 40, 5, 499, 524, 'door work lamp')
    G.tube('Edge', wp(-1470, -290, 536), wp(1470, -290, 536), 3.2, 'grab rail', 4)
    G.tube('Edge', wp(-1470, -425, 518), wp(1470, -425, 518), 9, 'service conduit', 6)

    # ---- window run Foot -> Base: same plane, same eighteen openings in plan and lit pattern
    Foot, Base = V(2800, 5100, 0), V(3500, 8800, 0); Run = nrm(Base - Foot); Nw = np.cross(Run, Z)
    W_ = (Foot, Run, Z, Nw); L = float(np.linalg.norm(Base - Foot)); Pi = L / 6.
    G.group = 'window run coarse: wall, eave, base course, piers'
    G.pad('Seal', W_, Pi * 3., 1495, L, 1002, -24, 58, 'wall', cut=12)
    G.pad('HardSteel', W_, Pi * 3., 1962, L + 40, 68, 57, 122, 'eave beam')
    G.pad('HardSteel', W_, Pi * 3., 1030, L, 60, 57, 100, 'base course')
    for j in range(7):
        G.pad('Edge', W_, Pi * j, 1495, 46, 870, 57, 140, 'pier')
    G.group = 'window run medium: window band, rails and mullions, spandrels, ledge'
    G.pad('Primer', W_, Pi * 3., 1632, L - 46, 270, 57, 100, 'window band')
    G.pad('Edge', W_, Pi * 3., 1430, L, 22, 57, 150, 'cable ledge')
    for j in range(6):
        u = (j + .5) * Pi; h = WINDOW_H / 2
        G.pad('HardSteel', W_, u, 1631 + h + 11, Pi - 150, 22, 99, 118, 'window head rail')
        G.pad('HardSteel', W_, u, 1631 - h - 12, Pi - 150, 24, 99, 120, 'window sill rail')
        for k in range(-2, 2):
            G.pad('HardSteel', W_, u + 155. * (k + .5), 1631, 22 if k in (-1, 0) else 20, WINDOW_H, 99, 118, 'window mullion')
        for k in range(-1, 2):
            G.pad('Frost' if (j == 1 and k != 1) or j == 4 else 'Glass', W_, u + 155. * k, 1631, 131, WINDOW_H, 99, 103, 'window', cut=8)
        G.pad('HardSteel', W_, u, 1250, Pi - 70, 230, 57, 90, 'spandrel')
    G.group = 'window run fine: louvres, access doors, lamps, ledge pipe'
    for j in range(6):
        u = (j + .5) * Pi
        if j % 2 == 0:
            for k in range(4):
                G.pad('Edge', W_, u, 1196. + 36. * k, 330, 14, 89, 106, 'spandrel louvre', cut=2)
        else:
            G.pad('Primer', W_, u, 1245, DOOR[0], DOOR[1], 89, 100, 'spandrel door', cut=6)
            G.pad('Edge', W_, u + 32., 1245, 8, 56, 99, 106, 'door handle')
            G.pad('HardSteel', W_, u, 1357, 60, 10, 89, 118, 'lamp hood')
            G.pad('Lamp', W_, u, 1349, 34, 6, 89, 112, 'door work lamp')
    ww = lambda u, z, dp: Foot + Run * u + Z * z + Nw * dp
    G.tube('Edge', ww(8, 1449, 128), ww(L - 8, 1449, 128), 8, 'ledge pipe', 6)
    return G


HEAD = ('// ZG-K01-FIRSTHAUL-UPLINK-07: relay radiator fan, receiver gantry and communications module, visual dress.\n'
        '// Replaces radiator, receivingBridge and relayCabin of relay_skin.inl in place; embed one set, never two.\n'
        '// Generated by source/uplink_build.py; edit there, not here. Relay centimetres,\n'
        '// UE(x,y,z)=site(y,x,z)*100. Existing nine slots only; no namespace, header, component or runtime code.\n'
        '// The focus line of the receivers is kept once so dock_signals.py can still insert receiver_rims.inl.\n')


def text():
    return HEAD + emit(radiator()) + emit(bridge(), DISH_CODE) + emit(cabin())


if __name__ == '__main__':
    t = text()
    with open(os.path.join(OUT, 'relay_work.inl'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(t)
    print('relay_work.inl', len(t.encode('utf-8')), 'bytes', t.count('\n'), 'lines')
