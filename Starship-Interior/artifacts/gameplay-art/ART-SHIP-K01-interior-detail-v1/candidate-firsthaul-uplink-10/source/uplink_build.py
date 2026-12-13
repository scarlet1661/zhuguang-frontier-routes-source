# ZG-K01-FIRSTHAUL-UPLINK-10: builds relay_work.inl (radiator + receivingBridge + relayCabin), a rebuild of UPLINK-07.
# Run:  python -B -X utf8 uplink_build.py        -> ../relay_work.inl
# Every dimension is in relay centimetres, UE(x,y,z) = site(y,x,z) * 100; the P1 solids the parts sit on are in
# uplink_kit (crown, radiator_p1, module_p1), measured by uplink_survey.py from the staging-p1 OBJ files.
# Kept from UPLINK-07: gantry legs, towers, beam, catwalk, cable tray; the red tank; the trunk shell. Everything else is new.
import math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
from uplink_kit import Fn, V, X, Y, Z, nrm, emit, XA, XF, XM, YI, ZB, ZT, STRUT_A, STRUT_B, blade_frames, TANK

LEVELS = (3290., 3630., 3970., 4310.)                 # collar / batten levels of the two towers
SQ = 2. - math.sqrt(2.)
RAIL, MID = 110., 56.                                 # handrail and mid rail above the walking surface, everywhere
DOOR = (90., 200.)                                    # every personnel door
WINDOW = (60., 80.)                                   # every room window
PORT = 45.                                            # walkway and stair porthole
RUNG = 30.
SHELL = set()                                         # tags of surfaces of revolution (bands meet edge to edge, no end to bury)

# ---- the antenna field on the gantry (all three P1 receivers are enclosed, none is redrawn)
HOUSE = (V(3975., 1400., 5026.), V(175., 350., 354.))                 # alidade house over P1 dish_2: centre, half sizes
AZ, EL = math.radians(40.), math.radians(38.)
AH = V(math.cos(AZ), math.sin(AZ), 0.); E_AX = V(-math.sin(AZ), math.cos(AZ), 0.)     # pointing azimuth, elevation axis
A_AX = AH * math.cos(EL) + Z * math.sin(EL); W_AX = np.cross(E_AX, A_AX)             # boresight, and the in-plane normal to it
TURN = V(3960., 1400., 5380.)                                         # centre of the azimuth bearing on the house roof
PE = TURN + Z * 670.                                                  # elevation axis
VX = PE + A_AX * 150.                                                 # reflector vertex
DISH_R, DISH_F = 900., 700.
DRUM = (V(3975., 0., 4672.), 385., 708.)                              # transponder drum over P1 dish_1: base centre, radius, height
RADOME = (V(3975., -1400., 5110.), 480., 372.)                        # sphere centre, sphere radius, skirt radius (over P1 dish_0)
MASTY = -2130.                                                        # lattice mast on the beam


def surf(r):
    return r * r / (4. * DISH_F)


def ring(r, t, h):                                    # point of the reflector frame: radius, angle, station along the boresight
    return VX + A_AX * h + (-E_AX * math.cos(t) + W_AX * math.sin(t)) * r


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


def rev(G, slot, c, ax, prof, n, tag, inward=False):  # surface of revolution: bands between consecutive (station, radius)
    c = np.asarray(c, float); ax = nrm(ax); SHELL.add(tag)
    for (s0, r0), (s1, r1) in zip(prof, prof[1:]):
        G.tube(slot, c + ax * s0, c + ax * s1, r0, tag, n, rb=r1, inward=inward)


def zc(lat):                                          # height of the strut centreline at |lateral|
    return 2342. + (abs(lat) - 1615.) * 570. / 750.


STRUT_UP = 55. / math.cos(math.atan2(570., 750.))     # vertical half depth of the 110 cm strut sleeve


# ====================================================================== radiator (one wing, repeated on eight)
S0, S1, NP, ZN = 1060., 6780., 10, 50.                # pleated run along the span, folds, near offset of both curtains
ZF = (170., 300.)                                     # far offset of the folds: even wings (lower collar), odd wings (upper)
RING_R, RISER_R, RISER_AT = 905., 1090., math.radians(22.5)      # the P1 mast pod reaches 9.96 m at the riser's azimuth
RISER_BLADE = 4                                       # the riser stands between wings 4 and 5, above the P1 truss saddle


def pol(r, t, y):                                     # wing frame: radius from the mast axis, angle from the wing, height
    return V(r * math.cos(t), y, r * math.sin(t))


def radiator():
    G = Fn('radiator', blade_frames())
    O = V(0, 0, 0); FR = (O, X, Y, Z); BK = (O, X, Y, -Z)
    step = (S1 - S0) / NP

    G.group = 'root: manifold box round the P1 root pipe, covers, the five marks, a valve per circuit, tip cap'
    G.box('HardSteel', V(932, 0, 0), Y, X, (128, 110, 2380), 'root manifold box')
    for fr in (FR, BK):
        G.pad('Edge', fr, 930, 0, 200, 4600, 109, 115, 'manifold cover')
    for k in range(-2, 3):
        G.pad('Mark', FR, 930, 1100. * k, 148, 40, 114, 119, 'manifold mark')
        blk(G, 'Edge', V(932, 1100. * k, -128), (60, 30, 20), 'circuit valve')
        octa(G, 'Porcelain', V(932, 1100. * k, -148), -Z, 16, 0, 20, 'valve actuator')
    G.box('HardSteel', V(6800, 0, 0), Y, X, (30, 70, 2500), 'tip cap')

    for par in (0, 1):
        G.par = par; zf = ZF[par]
        for sg, side in ((1, 'A'), (-1, 'B')):
            G.group = '%s wings, curtain %s: ten pleated panels %d cm deep either side of the P1 core plate, coolant channels, fold hinges and stand-offs' % (
                'even' if par == 0 else 'odd', side, zf - ZN)
            for k in range(NP):
                za, zb = (ZN, zf) if k % 2 == 0 else (zf, ZN)
                A, B = V(S0 + step * k, 0, sg * za), V(S0 + step * (k + 1), 0, sg * zb)
                U = nrm(B - A); N = np.cross(U, Y) * sg; L = float(np.linalg.norm(B - A))
                G.box('Edge' if k % 2 == 0 else 'Primer', (A + B) / 2, U, N, (6, 2380, L / 2), 'pleat panel')
                fr = ((A + B) / 2, U, Y, N)
                for v in (-1900., -950., 0., 950., 1900.):
                    G.pad('Porcelain', fr, 0, v, L - 44, 16, 6, 11, 'coolant channel')
                if k % 2 == 0:
                    G.bar('HardSteel', V(B[0], -2392, B[2]), V(B[0], 2392, B[2]), 16, 'fold hinge', side=X, ends=True)
                    for v in (-1500., 1500.):
                        G.bar('HardSteel', V(B[0], v, sg * 24.), V(B[0], v, B[2]), 10, 'fold stand-off', side=X)
    G.par = 2
    G.group = 'loop: supply header on the top edge, return on the bottom, saddles on the P1 edge rails, end blocks'
    for sg in (-1, 1):
        G.tube('Porcelain', V(1000, sg * 2464., 0), V(6800, sg * 2464., 0), 22, 'edge header', 8)
        blk(G, 'HardSteel', V(1000, sg * 2462., 0), (40, 30, 40), 'header end block')
        for k in range(1, NP):
            blk(G, 'HardSteel', V(S0 + step * k, sg * 2448., 0), (14, 9, 30), 'header saddle')

    for par, sg, far in ((0, -1, 3330.), (1, 1, -3400.)):       # even wings sit on the lower collar, odd hang from the upper
        G.par = par; name = 'even' if par == 0 else 'odd'
        G.group = 'root, %s wings: hinge seat on the %s collar (block, cheeks, pin), stay and coolant feed to the other collar' % (name, 'lower' if par == 0 else 'upper')
        blk(G, 'Edge', V(900, sg * 2340., 0), (110, 50, 96), 'root seat block')
        for w in (-1, 1):
            blk(G, 'HardSteel', V(900, sg * 2330., w * 104.), (108, 74, 8), 'hinge cheek')
            octa(G, 'Porcelain', V(900, sg * 2340., w * 112.), Z * w, 26, 0, 12, 'hinge pin')
        G.bar('HardSteel', V(930, -sg * 2350., 0), V(835, far, 0), 34, 'root stay', side=Z)
        G.tube('Porcelain', V(880, -sg * 2318., -84), V(848, far, -44), 12, 'coolant feed', 6)
        G.group = 'posture, %s wings: two deployment struts from the %s collar to the wing edge, clevis at each landing' % (name, 'upper' if par == 0 else 'lower')
        for s in (2776., 4492.):
            G.bar('Edge', V(862, far, 0), V(s, -sg * 2474., 0), 30, 'deployment strut', side=Z, ends=True)
            blk(G, 'HardSteel', V(s, -sg * 2482., 0), (34, 20, 32), 'strut clevis')
        G.group = 'ring mains, %s wings: one sixteenth of the supply ring (under the upper collar) and return ring (over the lower collar) either side, couplings' % name
        for y in ((-2295., 3245.) if par == 0 else (-3295., 2245.)):
            for t0, t1 in ((-RISER_AT, 0.), (0., RISER_AT)):
                G.tube('Porcelain', pol(RING_R, t0, y), pol(RING_R, t1, y), 22, 'ring main', 8)
            blk(G, 'HardSteel', pol(RING_R, 0., y), (30, 30, 30), 'ring coupling')
            blk(G, 'HardSteel', pol(RING_R, RISER_AT, y), (30, 30, 30), 'ring coupling')

    G.par = 1; ca, sa = math.cos(math.radians(40.)), math.sin(math.radians(40.))
    G.group = 'posture, odd wings: three edge flaps 9 m deep on each edge, canted 40 degrees to opposite sides (the wing reads as a twisted blade), hinge arms, stiffeners'
    for sy in (-1, 1):
        d_ = V(0, sy * ca, sy * sa); n_ = V(0, -sy * sa, sy * ca)
        for s0 in (1700., 3300., 4900.):
            c = V(s0 + 750., sy * 2500., 0) + d_ * 480.
            G.box('Edge', c, d_, n_, (5, 750, 450), 'edge flap')
            for ds in (-600., 0., 600.):
                G.box('HardSteel', c + n_ * 11. + X * ds, d_, n_, (6, 8, 440), 'flap stiffener')
            for ds in (-500., 500.):
                G.bar('HardSteel', V(s0 + 750. + ds, sy * 2464., 0), c + X * ds - d_ * 420., 12, 'flap hinge arm', side=X)
    G.par = 8 + RISER_BLADE
    G.group = 'riser: four mains between the two rings, clamps, tee blocks at the rings, pump skid on the lower collar above the P1 truss saddle'
    tan = V(-math.sin(RISER_AT), 0, math.cos(RISER_AT))
    for i, (dr, dt) in enumerate(((-22., -22.), (22., -22.), (-22., 22.), (22., 22.))):
        G.tube('Mark' if i == 1 else 'Porcelain', pol(RISER_R + dr, RISER_AT, -2295.) + tan * dt, pol(RISER_R + dr, RISER_AT, 3245.) + tan * dt, 16, 'riser main', 8)
    for y in (-2295., 3245.):
        blk(G, 'HardSteel', pol(1030., RISER_AT, y), (110, 36, 80), 'riser tee block')
    for k in range(7):
        blk(G, 'HardSteel', pol(RISER_R, RISER_AT, -1600. + 700. * k), (44, 12, 44), 'riser clamp')
    blk(G, 'Primer', pol(1000., RISER_AT, -2420.), (160, 105, 130), 'pump skid')
    blk(G, 'Edge', pol(1000., RISER_AT, -2420.) + V(0, 0, 131), (120, 80, 4), 'skid service panel')
    G.par = 2
    return G


# ====================================================================== receivingBridge
def access(G, name, yc, side, half_x=80., xc=3915.):
    """service deck on the beam top beside a unit, rails, ladder up from the catwalk on the far side, a work lamp"""
    G.group = '%s: service deck, rails, ladder from the catwalk, work lamp' % name
    blk(G, 'Primer', (xc, yc, 4695), (half_x, 65, 3), 'service deck')
    xbar(G, 'Edge', 3891, 4059, yc, 4686, 16, 12, 'deck bearer', ends=True)
    for xr in (xc - half_x + 3, xc + half_x - 3):
        for la in (-60., 60.):
            zbar(G, 'Edge', xr, yc + la, 4697, 4698 + RAIL - 1, 4, 4, 'deck stanchion')
        ybar(G, 'Edge', xr, yc - 63, yc + 63, 4698 + RAIL, 5, 5, 'deck rail', ends=True)
        ybar(G, 'Edge', xr, yc - 60, yc + 60, 4698 + MID, 3, 3, 'deck mid rail')
    yl = yc - side * 70.
    for xs in (3932., 3972.):
        zbar(G, 'Edge', xs, yl, 4376, 4698 + RAIL + 4, 4, 4, 'deck ladder stringer', ends=True)
    for k in range(13):
        xbar(G, 'Edge', 3932, 3972, yl, 4410. + RUNG * k, 3, 3, 'deck ladder rung')
    blk(G, 'HardSteel', (4062, yc, 4609.5), (5, 12, 2.5), 'lamp hood')
    G.pad('Lamp', (V(4062, yc, 4607), Y, X, -Z), 0, 0, 18, 7, 0, 2, 'catwalk work lamp')
    G.rails.append((name + ' deck', 4698 + RAIL, 4698))


def bridge():
    G = Fn('receivingBridge'); G.rails = []; G.rungs = []
    # ------------------------------------------------------------------ kept from UPLINK-07: legs, towers, beam, catwalk, tray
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
        G.box('Mark', (A + B) / 2 + X * 37.5, B - A, X, (1.5, 15, 390), 'leg stripe')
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
                G.box('Edge', V(3922, d * 2400, 2992. + RUNG * k), Y, X, (1.6, 1.6, 22), 'ladder rung', False)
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
            xbar(G, 'Edge', 3891, 4059, lat, 4366, 18, 16, 'catwalk bearer')
    for lat in (-2332., 2332.):
        xbar(G, 'Edge', 3891, 4059, lat, 4366, 18, 16, 'catwalk bearer at the well')

    G.group = 'catwalk inside the truss: deck panels, kick plates, stanchions, rails'
    edges = (-2340., -1800., -1200., -600., 0., 600., 1200., 1800., 2340.)
    for i in range(8):
        y0, y1 = edges[i] + 3, edges[i + 1] - 3
        blk(G, 'Primer', (3976, (y0 + y1) / 2, 4377), (64, (y1 - y0) / 2, 3), 'catwalk panel')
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

    # ------------------------------------------------------------------ new: the antenna field
    Hc, Hh = HOUSE; top = Hc[2] + Hh[2]
    G.group = 'main antenna, alidade house (encloses P1 dish_2): shell, corner posts, door, louvres, roof rail, roof ladder'
    blk(G, 'Primer', Hc, Hh, 'alidade house')
    for sx in (-1, 1):
        for sy in (-1, 1):
            zbar(G, 'HardSteel', Hc[0] + sx * (Hh[0] + 2), Hc[1] + sy * (Hh[1] + 2), 4690, top + 4, 26, 26, 'house corner post', ends=True)
    fd = (V(0, Hc[1] - Hh[1], 0), X, Z, -Y)                            # the face towards the beam centre
    G.pad('Edge', fd, 3915, 4698 + DOOR[1] / 2, DOOR[0], DOOR[1], -1, 5, 'house door', cut=5)
    G.pad('HardSteel', fd, 3915 + 34, 4798, 5, 24, 4, 9, 'door handle')
    G.pad('HardSteel', fd, 3915, 4698 + DOOR[1] + 16, 64, 8, -1, 22, 'lamp hood')
    G.pad('Lamp', fd, 3915, 4698 + DOOR[1] + 9, 34, 5, -1, 16, 'door work lamp')
    ff = (V(Hc[0] + Hh[0], 0, 0), Y, Z, X)                             # the face towards the approach
    G.pad('HardSteel', ff, Hc[1] - 120, 5160, 300, 210, -1, 9, 'house louvre frame', cut=6)
    for k in range(5):
        G.pad('Edge', ff, Hc[1] - 120, 5080. + 40. * k, 270, 18, 8, 22, 'house louvre slat', cut=2)
    G.pad('Seal', ff, Hc[1] + 170, 4930, 180, 300, -1, 6, 'drive access panel', cut=6)
    G.pad('Edge', ff, Hc[1], 5362, 2 * Hh[1] + 8, 30, -1, 10, 'house eave band')
    for sx in (-1, 1):
        ybar(G, 'Edge', Hc[0] + sx * (Hh[0] - 6), Hc[1] - Hh[1] + 6, Hc[1] + Hh[1] - 6, top + RAIL, 5, 5, 'roof rail', ends=True)
        ybar(G, 'Edge', Hc[0] + sx * (Hh[0] - 6), Hc[1] - Hh[1] + 6, Hc[1] + Hh[1] - 6, top + MID, 3.5, 3.5, 'roof mid rail', ends=True)
        for k in range(5):
            zbar(G, 'Edge', Hc[0] + sx * (Hh[0] - 6), Hc[1] - Hh[1] + 10 + 170. * k, top - 1, top + RAIL - 1, 4, 4, 'roof stanchion')
    xbar(G, 'Edge', Hc[0] - Hh[0] + 6, Hc[0] + Hh[0] - 6, Hc[1] + Hh[1] - 10, top + RAIL - 6, 3, 4, 'roof end rail')
    G.rails.append(('alidade house roof', top + RAIL, top))
    for xs in (3990., 4030.):
        zbar(G, 'Edge', xs, Hc[1] - Hh[1] - 14, 4697, top + RAIL, 4, 4, 'roof ladder stringer', ends=True)
        for z in (4900., 5150., 5360.):
            blk(G, 'Edge', (xs, Hc[1] - Hh[1] - 7, z), (1.5, 7.5, 1.5), 'roof ladder stand-off')
    for k in range(22):
        xbar(G, 'Edge', 3990, 4030, Hc[1] - Hh[1] - 14, 4728. + RUNG * k, 3, 3, 'roof ladder rung')
    G.rungs.append(('roof ladder', RUNG)); G.rungs.append(('deck ladders', RUNG)); G.rungs.append(('tower ladder', RUNG)); G.rungs.append(('mast ladder', RUNG))
    G.group = 'main antenna, load path: four raking struts from the house shoulders to the beam chords at the tower and at the third panel point'
    for xp in (XA, XF):
        G.bar('HardSteel', V(xp, Hc[1] + Hh[1] - 10, 5290), V(xp, 2372, 4672), 40, 'outrigger strut', side=X, ends=True)
        G.bar('HardSteel', V(xp, Hc[1] - Hh[1] + 10, 5290), V(xp, 640, 4672), 40, 'outrigger strut', side=X, ends=True)
        for sy, yy in ((1, Hc[1] + Hh[1]), (-1, Hc[1] - Hh[1])):
            blk(G, 'Edge', (xp, yy + sy * 4, 5292), (30, 14, 34), 'strut shoulder lug')
    access(G, 'main antenna', Hc[1] - Hh[1] - 68, 1, half_x=140., xc=3975.)

    G.group = 'main antenna, azimuth: bearing on the house roof, slew ring, alidade base beam, yoke arms with back braces, elevation bearings and shaft'
    octa(G, 'HardSteel', TURN, Z, 170, -1, 50, 'azimuth bearing')
    octa(G, 'Porcelain', TURN, Z, 150, 49, 62, 'slew ring')
    G.box('HardSteel', TURN + Z * 97., E_AX, AH, (110, 35, 360), 'alidade base beam')
    for s in (-1, 1):
        foot = TURN + E_AX * s * 300. + Z * 130.; head = PE + E_AX * s * 300.
        G.bar('HardSteel', foot, head + Z * 44., 70, 'yoke arm', h=56, side=AH, ends=True)
        G.bar('Edge', TURN + E_AX * s * 300. - AH * 96. + Z * 128., head - Z * 110., 22, 'yoke back brace', side=E_AX, ends=True)
        G.bar('Edge', TURN + E_AX * s * 300. + AH * 96. + Z * 128., head - Z * 110., 22, 'yoke front brace', side=E_AX, ends=True)
        octa(G, 'Porcelain', head + E_AX * s * 28., E_AX * s, 46, -1, 16, 'elevation bearing')
    G.tube('Edge', PE - E_AX * 326., PE + E_AX * 326., 22, 'elevation shaft', 8)
    blk(G, 'Primer', TURN + Z * 208., (60, 60, 76), 'elevation drive')
    G.group = 'main antenna, elevation: hub drum, rack arc with spokes, counterweight arms and weights (aimed %d deg off the approach, %d deg up)' % (round(math.degrees(AZ)), round(math.degrees(EL)))
    G.tube('HardSteel', PE - A_AX * 100., VX + A_AX * 6., 160, 'hub drum', 12)
    octa(G, 'HardSteel', PE - A_AX * 100., -A_AX, 160, -1, 8, 'hub back cover')
    arc = lambda t, r=380.: PE + (-A_AX * math.cos(t) + W_AX * math.sin(t)) * r
    ts = [math.radians(q) for q in (-75., -50., -25., 0., 25., 50., 75.)]
    for t0, t1 in zip(ts, ts[1:]):
        G.bar('Edge', arc(t0), arc(t1), 20, 'elevation rack', h=34, side=E_AX, ends=True)
    for t in ((ts[0] + ts[1]) / 2, (ts[2] + ts[3]) / 2, (ts[3] + ts[4]) / 2, (ts[5] + ts[6]) / 2):       # to the middle of a rack chord
        G.bar('Edge', arc(t, 100.), arc(t, 366.), 14, 'rack spoke', side=E_AX)
    for s in (-1, 1):
        G.bar('HardSteel', PE + E_AX * s * 120. - A_AX * 60., PE + E_AX * s * 120. - A_AX * 300., 30, 'counterweight arm', side=E_AX)
        G.box('Seal', PE + E_AX * s * 120. - A_AX * 352., A_AX, E_AX, (50, 60, 70), 'counterweight')
    G.group = 'main antenna, reflector 18 m: five rings of panels (front and back skin), rim, vertex plate, twelve back ribs on two hoops'
    rr = (150., 330., 520., 710., DISH_R)
    rev(G, 'Porcelain', VX, A_AX, [(surf(r), r) for r in rr], 24, 'reflector panel', inward=True)
    rev(G, 'Edge', VX - A_AX * 6., A_AX, [(surf(r), r) for r in rr], 24, 'reflector back skin')
    rev(G, 'Edge', VX, A_AX, [(surf(DISH_R) - 26., DISH_R + 4.), (surf(DISH_R) + 8., DISH_R + 4.)], 24, 'rim band')
    rev(G, 'HardSteel', VX, A_AX, [(surf(DISH_R) + 8., DISH_R + 4.), (surf(DISH_R) - 16., DISH_R - 14.)], 24, 'rim lip', inward=True)
    octa(G, 'Edge', VX, A_AX, 152, 0, 10, 'vertex plate')
    rib = lambda r: -100. + (r - 150.) / (DISH_R - 156.) * (surf(DISH_R) + 30.)       # the rib line clears the back skin everywhere
    for j in range(12):
        t = j * math.pi / 6.
        G.bar('Edge', ring(150., t, rib(150.)), ring(DISH_R - 6., t, rib(DISH_R - 6.)), 30, 'back rib', h=14, side=A_AX, ends=True)
        for r in (430., 680., 880.):
            G.bar('Edge', ring(r, t, rib(r)), ring(r, t, surf(r) - 5.), 10, 'rib post', side=A_AX)
            if r < 800.:
                G.bar('Edge', ring(r, t, rib(r)), ring(r, t + math.pi / 6., rib(r)), 9, 'back hoop', side=A_AX)
    G.group = 'main antenna, feed: horn at the vertex, four feed legs, sub-reflector, waveguide down the yoke to the house'
    rev(G, 'Edge', VX, A_AX, [(4., 26.), (170., 50.)], 10, 'feed horn')
    octa(G, 'Glass', VX + A_AX * 168., A_AX, 49, 0, 3, 'feed window')
    rev(G, 'HardSteel', VX, A_AX, [(610., 112.), (668., 22.)], 12, 'sub-reflector back')
    octa(G, 'Porcelain', VX + A_AX * 612., -A_AX, 112, 0, 4, 'sub-reflector')
    for j in range(4):
        t = math.pi / 4. + j * math.pi / 2.
        G.bar('Seal', ring(640., t, surf(640.) - 4.), ring(96., t, 630.), 14, 'feed leg', h=24, side=A_AX)
    wg = TURN + E_AX * 300. + Z * 140.
    run(G, 'Porcelain', [PE + E_AX * 150. - A_AX * 40., PE + E_AX * 262. - A_AX * 40. - Z * 60., wg - AH * 44. + Z * 80., wg - AH * 44. - Z * 70.], 7, 6, 'waveguide')

    Dc, Dr, Dh = DRUM
    G.group = 'transponder drum (encloses P1 dish_1): shell on two bearers, hoops, conical roof, hatch, horn cluster and whip on the roof'
    rev(G, 'HardSteel', Dc, Z, [(0., Dr), (Dh, Dr), (Dh + 62., 150.)], 16, 'transponder drum')
    octa(G, 'Edge', Dc + Z * (Dh + 60.), Z, 152, 0, 14, 'drum roof cap')
    for z in (210., 470.):
        rev(G, 'Edge', Dc, Z, [(z - 9., Dr + 5.), (z + 9., Dr + 5.)], 16, 'drum hoop')
    for lat in (-250., 250.):
        xbar(G, 'Edge', Dc[0] - Dr + 20, Dc[0] + Dr - 20, lat, 4680, 30, 24, 'drum bearer', ends=True)
    nf = Y * math.cos(math.pi / 16) + X * math.sin(math.pi / 16)                         # a flat of the sixteen-sided shells
    octa(G, 'Edge', Dc + nf * (Dr * math.cos(math.pi / 16) - 1.) + Z * 120., nf, 42, 0, 7, 'drum hatch')
    cap = Dc + Z * (Dh + 74.)
    blk(G, 'Primer', cap + Z * 26., (46, 46, 26), 'feed pedestal')
    for d_, L_, r_ in ((nrm((.72, -.30, .62)), 190., 62.), (nrm((.20, .64, .74)), 140., 44.), (nrm((-.5, -.5, .7)), 110., 34.)):
        rev(G, 'Edge', cap + Z * 40., d_, [(10., 10.), (L_, r_)], 8, 'horn')
        octa(G, 'Glass', cap + Z * 40. + d_ * (L_ - 2.), d_, r_ - 1., 0, 3, 'horn window')
    zbar(G, 'Edge', cap[0] - 30, cap[1] + 30, cap[2] + 50, cap[2] + 420, 5, 5, 'whip', ends=True)
    access(G, 'transponder drum', Dr + 70., -1)

    Rc, Rr, Rk = RADOME
    G.group = 'radome (encloses P1 dish_0): skirt, sphere of eight tiers, base flange, cap, hatch'
    zk = Rc[2] - math.sqrt(Rr * Rr - Rk * Rk)
    prof = [(4672. - Rc[2], Rk), (zk - Rc[2], Rk)] + [(Rr * math.sin(math.radians(q)), Rr * math.cos(math.radians(q))) for q in (-20., 0., 20., 40., 58., 74., 86.)]
    rev(G, 'Edge', Rc, Z, prof, 16, 'radome shell')
    octa(G, 'Porcelain', Rc + Z * (Rr * math.sin(math.radians(86.)) - 2.), Z, Rr * math.cos(math.radians(86.)) + 4., 0, 8, 'radome cap')
    rev(G, 'Porcelain', Rc, Z, [(zk - Rc[2] - 8., Rk + 16.), (zk - Rc[2] + 8., Rk + 16.)], 16, 'radome base flange')
    rev(G, 'HardSteel', Rc, Z, [(-9., Rr + 3.), (9., Rr + 3.)], 16, 'radome equator band')
    octa(G, 'HardSteel', V(Rc[0], Rc[1], 4738.) + nf * (Rk * math.cos(math.pi / 16) - 1.), nf, 36, 0, 7, 'radome hatch')
    access(G, 'radome', Rc[1] + Rk + 68., -1)

    G.group = 'lattice mast: grillage on the beam, four chords, battens and lacing every 1.8 m, ladder, head with whip, two link drums and an obstruction lamp'
    mx = (3930., 4020.); my = (MASTY - 45., MASTY + 45.); zt = 6306.
    for yy in my:
        xbar(G, 'HardSteel', 3840, 4110, yy, 4698, 20, 20, 'mast grillage', ends=True)
    for xx in mx:
        for yy in my:
            zbar(G, 'Edge', xx, yy, 4700, zt, 9, 9, 'mast chord', ends=True)
    for k in range(9):
        z0, z1 = 4708. + 177.5 * k, 4708. + 177.5 * (k + 1)
        for xx in mx:
            ybar(G, 'Edge', xx, my[0], my[1], z1, 6, 6, 'mast batten')
            ya, yb = (my[0], my[1]) if k % 2 == 0 else (my[1], my[0])
            G.bar('Edge', V(xx, ya, z0 + 4), V(xx, yb, z1 - 4), 5, 'mast lacing', side=X)
        for yy in my:
            xbar(G, 'Edge', mx[0], mx[1], yy, z1 - 8, 6, 6, 'mast batten')
            xa, xb = (mx[0], mx[1]) if k % 2 == 0 else (mx[1], mx[0])
            G.bar('Edge', V(xa, yy, z0 + 4), V(xb, yy, z1 - 4), 5, 'mast lacing', side=Y)
    blk(G, 'HardSteel', (XM, MASTY, zt + 5), (56, 56, 6), 'mast head plate')
    zbar(G, 'Edge', XM, MASTY, zt + 10, zt + 290, 5, 5, 'mast whip', ends=True)
    blk(G, 'HardSteel', (XM + 30, MASTY + 30, zt + 20), (8, 8, 10), 'lamp base')
    octa(G, 'Lamp', V(XM + 30, MASTY + 30, zt + 30), Z, 9, 0, 12, 'obstruction lamp')
    for z, d_ in ((5942.5, nrm((.55, -.83, .05))), (5765., nrm((-.3, .95, .0)))):
        base = V(XM, MASTY, z)
        G.bar('HardSteel', base, base + d_ * 110., 12, 'link drum arm', ends=True)
        rev(G, 'Edge', base + d_ * 100., d_, [(0., 30.), (8., 62.), (44., 62.)], 12, 'link drum')
        octa(G, 'Porcelain', base + d_ * 142., d_, 62, 0, 3, 'link drum face')
    for xs in (3960., 3990.):
        zbar(G, 'Edge', xs, my[1] + 8, 4700, zt - 40, 3.5, 3.5, 'mast ladder stringer', ends=True)
        for k in range(9):
            blk(G, 'Edge', (xs, my[1] + 4, 4700. + 177.5 * (k + 1)), (1.5, 5, 2), 'mast ladder stand-off')
    for k in range(52):
        xbar(G, 'Edge', 3960, 3990, my[1] + 8, 4730. + RUNG * k, 2.6, 2.6, 'mast ladder rung')
    G.group = 'lattice mast stays: spreader beam, four stay rods fore and aft, two along the beam, turnbuckles'
    xbar(G, 'HardSteel', 3660, 4290, MASTY, 4696, 22, 22, 'stay spreader', ends=True)
    for xx in mx:
        blk(G, 'Edge', (xx, MASTY, 5900), (8, 49, 8), 'stay collar')
    for sx in (-1, 1):
        for yy in my:
            a = V(XM + sx * 45., yy, 5900.); b = V(XM + sx * 306., MASTY + (yy - MASTY) * .2, 4700.)
            G.tube('Edge', a, b, 2.5, 'stay rod', 4)
            blk(G, 'HardSteel', a + (b - a) * .9, (4, 4, 14), 'turnbuckle')
    for b in (V(XM, -2440., 4690.), V(XM, -1890., 4690.)):
        a = V(mx[0], MASTY + (45. if b[1] > MASTY else -45.), 5900.)
        G.tube('Edge', a, b, 2.5, 'stay rod', 4)
        blk(G, 'HardSteel', a + (b - a) * .9, (4, 4, 14), 'turnbuckle')
    xbar(G, 'Edge', 3891, 4059, -1890, 4690, 14, 12, 'stay anchor beam', ends=True)
    access(G, 'lattice mast', MASTY + 120., -1)

    G.group = 'feeders: waveguide trunk along the aft chord on saddles, end anchors, drop to the bend box, riser, cabinet, conduit down the inner chord to the box on the plinth'
    ybar(G, 'HardSteel', 3806, MASTY - 40, 2334, 4722, 26, 36, 'waveguide trunk', ends=True)
    for lat in range(-2100, 2101, 300):
        if abs(lat) > 500 and abs(lat + 1400) > 500 and not (1000 < lat < 1800):
            blk(G, 'Edge', (3812, lat, 4696), (27, 9, 8.5), 'trunk saddle')
    blk(G, 'Edge', (3812, 2328, 4720), (31, 12, 33), 'trunk end anchor')
    run(G, 'Porcelain', [V(3836, 2328, 4715), V(3911, 2328, 4715), V(3911, 2395, 4600)], 5, 6, 'trunk drop')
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
    G = Fn('relayCabin'); G.rails = []
    # ---- ServiceModule: the face towards the approach (relay x = -81 m), 44 m x 20 m, and its roof
    F = (V(-8100, 12000, 4000), Y, Z, X)
    mod = lambda a, v, dp: V(-8100 + dp, 12000 + a, 4000 + v)
    G.group = 'ServiceModule face: plating in six unequal bays, seams, three deck lines'
    edges = (-2200., -1500., -1100., -300., 300., 1250., 2200.)
    for i, (a0, a1) in enumerate(zip(edges, edges[1:])):
        G.pad('Seal' if i % 2 else 'HardSteel', F, (a0 + a1) / 2, 0, a1 - a0 - 16, 1984, -1, 12 if i % 2 else 18, 'hull plating')
    for a in edges[1:-1]:
        G.pad('Edge', F, a, 0, 22, 1990, -1, 28, 'plating seam')
    for v in (-500., 0., 500.):
        G.pad('Edge', F, 0, v, 4380, 14, 17, 26, 'deck line')
    G.group = 'ServiceModule face: pump annex at the foot of the port end (6.6 m x 7.3 m, 2.6 m proud), door, two windows, three risers to the roof'
    G.pad('Primer', F, -1850, -615, 660, 730, -1, 260, 'pump annex', cut=10)
    G.pad('Edge', F, -1850, -252, 676, 20, -1, 268, 'annex coping')
    G.pad('Edge', F, -1990, -980 + DOOR[1] / 2 + 6, DOOR[0], DOOR[1], 259, 265, 'annex door', cut=5)
    G.pad('HardSteel', F, -1990, -980 + DOOR[1] + 24, 60, 8, 259, 282, 'lamp hood')
    G.pad('Lamp', F, -1990, -980 + DOOR[1] + 17, 30, 5, 259, 276, 'door work lamp')
    for a in (-1790., -1690.):
        G.pad('HardSteel', F, a, -520, WINDOW[0] + 16, WINDOW[1] + 16, 259, 267, 'window frame', cut=4)
        G.pad('Glass', F, a, -520, WINDOW[0], WINDOW[1], 266, 269, 'window', cut=4)
    for k, a in enumerate((-2090., -2040., -1990.)):
        G.tube('Mark' if k == 1 else 'Edge', mod(a, -260, 40), mod(a, 990, 40), 14, 'annex riser', 6)
        for v in (0., 500., 960.):
            blk(G, 'HardSteel', mod(a, v, 24), (24, 16, 6), 'riser clip')
    blk(G, 'HardSteel', mod(-2040, 984, 40), (30, 90, 16), 'riser header')
    G.group = 'ServiceModule face: cargo hatch between the annex and the boom, sill mark'
    G.pad('HardSteel', F, -700, -740, 440, 440, -1, 34, 'hatch frame', cut=12)
    G.pad('Seal', F, -700, -740, 380, 380, 33, 38, 'hatch door', cut=8)
    for k in range(-2, 3):
        G.pad('Edge', F, -700, -740 + 70. * k, 360, 8, 37, 42, 'hatch door slat')
    G.pad('Mark', F, -700, -972, 380, 14, 17, 36, 'hatch sill mark')
    G.group = 'ServiceModule face: root of the P1 supply boom (three chord sockets tied to each other)'
    for a, y in ((-354., -750.), (354., -750.), (0., -396.)):
        G.pad('Edge', F, a, y, 110, 110, -1, 60, 'boom chord socket', cut=14)
    G.pad('HardSteel', F, 0, -750, 600, 36, -1, 30, 'boom root tie')
    for s in (-1, 1):
        G.pad('HardSteel', F, s * 177., -573, 392, 36, -1, 31, 'boom root tie', tilt=-s * math.pi / 4.)
    G.group = 'ServiceModule face: service gallery on the second deck line (18 m), brackets, rails, two doors with work lamps'
    G.pad('Primer', F, -590, -6, 1800, 12, -1, 112, 'gallery deck')
    for a in (-1460., -1120., -780., -440., -100., 240.):
        G.pad('HardSteel', F, a, -34, 12, 46, -1, 96, 'gallery bracket')
        G.bar('Edge', mod(a, 0, 108), mod(a, RAIL, 108), 4, 'gallery stanchion', side=Y)
    G.bar('Edge', mod(-1480, RAIL, 108), mod(300, RAIL, 108), 5, 'gallery rail', side=X, ends=True)
    G.bar('Edge', mod(-1480, MID, 108), mod(300, MID, 108), 3.5, 'gallery mid rail', side=X, ends=True)
    G.rails.append(('module gallery', RAIL, 0.))
    for a in (-1300., -60.):
        G.pad('Edge', F, a, DOOR[1] / 2 + 2, DOOR[0], DOOR[1], -1, 24, 'gallery door', cut=5)
        G.pad('HardSteel', F, a, DOOR[1] + 20, 60, 8, -1, 42, 'lamp hood')
        G.pad('Lamp', F, a, DOOR[1] + 13, 30, 5, -1, 36, 'door work lamp')
    G.group = 'ServiceModule face: control room on the third deck (17 m x 3 m, 1.5 m proud), nine windows, knee brackets'
    G.pad('HardSteel', F, 1250, 485, 1740, 310, -1, 150, 'control room', cut=8)
    for k in range(9):
        a = 530. + 180. * k
        G.pad('Edge', F, a, 500, WINDOW[0] + 14, WINDOW[1] + 14, 149, 156, 'window frame', cut=4)
        G.pad('Lamp' if k in (1, 2, 6) else 'Glass', F, a, 500, WINDOW[0], WINDOW[1], 155, 158, 'window', cut=4)
    for a in (430., 840., 1250., 1660., 2070.):
        G.pad('Edge', F, a, 290, 14, 80, -1, 110, 'knee bracket')
    G.group = 'ServiceModule face: three windows high on the port end, pipe frame on the starboard end'
    for k, a in enumerate((-1900., -1740., -1580.)):
        G.pad('Edge', F, a, 640, WINDOW[0] + 14, WINDOW[1] + 14, 17, 25, 'window frame', cut=4)
        G.pad('Lamp' if k == 2 else 'Glass', F, a, 640, WINDOW[0], WINDOW[1], 24, 27, 'window', cut=4)
    G.pad('Edge', F, 2103, 20, 150, 170, -1, 46, 'truss chord socket', cut=14)      # a chord of the P1 mast truss comes out of the face here
    G.pad('HardSteel', F, 1840, -480, 150, 1000, 11, 50, 'end pilaster')
    for v in (-900., -480., -60.):
        G.pad('Edge', F, 1840, v, 196, 60, 48, 78, 'pipe clamp', cut=6)
    for o in (-58., 58.):
        G.tube('Edge', mod(1840 + o, -960, 62), mod(1840 + o, 0, 62), 12, 'service pipe', 6)
    for v in (-960., 0.):
        G.pad('HardSteel', F, 1840, v, 196, 44, 48, 80, 'pipe header', cut=4)

    G.group = 'ServiceModule roof block (P1 top, 2 m back): cooler bank on the port half, plain plating, penthouse, two cooler drums, stack, edge rail'
    G.pad('HardSteel', F, 0, 1380, 3003, 838, -254, -192, 'roof block plating', cut=10)
    for j in range(4):
        a = -1350. + 402. * j
        G.pad('Edge', F, a, 1344, 362, 498, -193, -176, 'cooler bay frame', cut=8)
        for k in range(-2, 3):
            G.pad('HardSteel', F, a, 1344 + 86. * k, 300, 40, -177, -158, 'cooler slat', cut=3)
    top = 5800.
    blk(G, 'Primer', (-8700, 12900, top + 140), (300, 420, 141), 'penthouse')
    fp = (V(-8400, 12900, top), Y, Z, X)
    G.pad('Edge', fp, -250, DOOR[1] / 2 + 2, DOOR[0], DOOR[1], -1, 5, 'penthouse door', cut=5)
    for a in (40., 190.):
        G.pad('Glass', fp, a, 170, WINDOW[0], WINDOW[1], -1, 4, 'window', cut=4)
    blk(G, 'HardSteel', (-8700, 12900, top + 288), (316, 436, 8), 'penthouse roof')
    for yy, hh in ((11000., 300.), (11520., 230.)):
        rev(G, 'Edge', V(-8760, yy, top - 2.), Z, [(0., 170.), (hh, 170.), (hh + 30., 120.)], 12, 'cooler drum')
        octa(G, 'HardSteel', V(-8760, yy, top + hh + 26.), Z, 122, 0, 8, 'cooler fan cap')
    rev(G, 'HardSteel', V(-8900, 13420, top - 2.), Z, [(0., 45.), (640., 45.), (700., 58.)], 8, 'exhaust stack')
    octa(G, 'Seal', V(-8900, 13420, top + 690.), Z, 44, 0, 4, 'stack throat')
    for z in (250., 500.):
        blk(G, 'Edge', (-8900, 13420, top + z), (50, 50, 5), 'stack band')
    blk(G, 'Edge', (-8900, 13340, top + 150), (4, 40, 150), 'stack stay plate')
    ybar(G, 'Edge', -8312, 10420, 13580, top + RAIL, 5, 5, 'roof rail', ends=True)
    ybar(G, 'Edge', -8312, 10420, 13580, top + MID, 3.5, 3.5, 'roof mid rail', ends=True)
    for k in range(12):
        zbar(G, 'Edge', -8312, 10424. + 286.5 * k, top - 1, top + RAIL - 1, 4, 4, 'roof stanchion')
    G.rails.append(('module roof', top + RAIL, top))
    zbar(G, 'Edge', -9300, 10700, top - 1, top + 520, 5, 5, 'roof whip', ends=True)

    # ---- the red P1 tank at the port end of the module: a vessel with heads, held to the module (as UPLINK-07)
    T = TANK; rad = lambda t: X * math.cos(t) + Z * math.sin(t)
    G.group = 'tank: outboard dished head with manway, head flange, neck skirt to the module wall'
    for (y0, r0), (y1, r1) in zip(((-398., 552.), (-460., 520.), (-520., 420.)), ((-460., 520.), (-520., 420.), (-560., 280.))):
        G.tube('HardSteel', T + Y * y0, T + Y * y1, r0, 'dished head', 16, rb=r1)
    SHELL.add('dished head')
    octa(G, 'Edge', T - Y * 560., -Y, 300, -1, 16, 'manway cover')
    octa(G, 'Porcelain', T - Y * 576., -Y, 60, -1, 14, 'manway hub')
    G.tube('Edge', T - Y * 410., T - Y * 378., 572, 'head flange', 16)
    G.tube('Edge', T - Y * 410., T - Y * 410.5, 572, 'head flange face', 16, rb=536)
    G.tube('Edge', T - Y * 378., T - Y * 377.5, 572, 'head flange face', 16, rb=596)
    G.tube('HardSteel', T + Y * 398., T + Y * 612., 552, 'neck skirt', 16, rb=330)
    SHELL.update(('head flange', 'head flange face', 'neck skirt'))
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

    # ---- inclined connecting trunk (mesh_1371): shell as UPLINK-07, openings and lights cut back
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
    G.pad('HardSteel', T, 0, 462, 2985, 50, 499, 545, 'top stringer')
    G.pad('HardSteel', T, 0, -470, 2985, 44, 499, 540, 'bottom stringer')
    G.group = 'trunk: two portholes a bay (two lit in all), painted bay marks, couplings on three bays, doors with a work lamp on two'
    for j in range(-2, 3):
        u = 550. * j
        for i, o in enumerate((-70., 70.)):
            G.pad('HardSteel', T, u + o, 205, PORT + 14, PORT + 14, 559, 570, 'porthole frame', cut=(PORT + 14) / 2 * SQ)
            G.pad('Frost' if (j, i) in ((-1, 0), (1, 1)) else 'Glass', T, u + o, 205, PORT, PORT, 569, 572, 'porthole', cut=PORT / 2 * SQ)
        G.pad('Mark', T, u, -210, 120, 22, 499, 505, 'bay mark', cut=4)
        if j % 2 == 0:
            G.pad('Seal', T, u - 118., -95, 190, 96, 499, 506, 'coupling panel')
            for m in (-1, 0, 1):
                octa(G, 'Porcelain', wp(u - 118. + 58. * m, -95, 505), Out, 13, 0, 19, 'service coupling')
        else:
            G.pad('Primer', T, u + 185., -104, DOOR[0], DOOR[1], 499, 511, 'access door', cut=6)
            G.pad('Edge', T, u + 217., -104, 8, 60, 510, 517, 'door handle')
            G.pad('HardSteel', T, u + 185., 7, 64, 8, 499, 530, 'lamp hood')
            G.pad('Lamp', T, u + 185., -.5, 30, 5, 499, 524, 'door work lamp')
    G.tube('Edge', wp(-1470, -290, 536), wp(1470, -290, 536), 3.2, 'grab rail', 4)
    G.tube('Edge', wp(-1470, -425, 518), wp(1470, -425, 518), 9, 'service conduit', 6)

    # ---- transfer building (the wall Foot -> Base, 37.7 m x 10 m): three storeys of 3.3 m, stepped masses
    Foot, Base = V(2800, 5100, 0), V(3500, 8800, 0); Run = nrm(Base - Foot); Nw = np.cross(Run, Z)
    W_ = (Foot, Run, Z, Nw); L = float(np.linalg.norm(Base - Foot))
    ww = lambda u, z, dp: Foot + Run * u + Z * z + Nw * dp
    wbox = lambda slot, u0, u1, z0, z1, d0, d1, tag: G.box(slot, ww((u0 + u1) / 2, (z0 + z1) / 2, (d0 + d1) / 2), Z, Run, ((u1 - u0) / 2, (d1 - d0) / 2, (z1 - z0) / 2), tag)
    FL = (995., 1325., 1655.)                                           # floor levels
    G.group = 'transfer building coarse: wall, base course, eave over the long part only, piers at the mass breaks'
    G.pad('Seal', W_, L / 2, 1495, L, 1002, -24, 58, 'wall', cut=12)
    G.pad('HardSteel', W_, L / 2, 1026, L, 52, 57, 96, 'base course')
    G.pad('HardSteel', W_, (940. + L) / 2 + 10, 1966, L - 940. + 20, 60, 57, 112, 'eave beam')
    for u in (0., 1500., 2050., 3100., L):
        G.pad('Edge', W_, u, 1495, 40, 880, 57, 120, 'pier')
    for z in FL[1:]:
        G.pad('Edge', W_, (940. + L) / 2, z, L - 940., 12, 57, 74, 'floor line')
    G.group = 'transfer building: stair core (4.2 m wide, 1.5 m proud, 2.6 m over the eave), door, a porthole a landing, roof vent, whip'
    wbox('HardSteel', 520, 940, 995, 2255, -24, 210, 'stair core')
    wbox('Edge', 512, 948, 2255, 2273, -32, 218, 'stair core coping')
    G.pad('Edge', W_, 640, FL[0] + DOOR[1] / 2 + 14, DOOR[0], DOOR[1], 209, 216, 'core door', cut=5)
    G.pad('HardSteel', W_, 640, FL[0] + DOOR[1] + 32, 60, 8, 209, 232, 'lamp hood')
    G.pad('Lamp', W_, 640, FL[0] + DOOR[1] + 25, 30, 5, 209, 226, 'door work lamp')
    for k, z in enumerate((1490., 1820., 2130.)):
        G.pad('Edge', W_, 820, z, PORT + 14, PORT + 14, 209, 217, 'porthole frame', cut=(PORT + 14) / 2 * SQ)
        G.pad('Frost' if k == 1 else 'Glass', W_, 820, z, PORT, PORT, 216, 219, 'porthole', cut=PORT / 2 * SQ)
    wbox('Primer', 600, 700, 2272, 2330, 20, 120, 'roof vent')
    G.bar('Edge', ww(880, 2272, 150), ww(880, 2640, 150), 5, 'core whip', side=Run, ends=True)
    G.group = 'transfer building: blank port bay with a pipe rack and a vent stack held by two brackets, 3 m over the eave'
    for k in range(3):
        G.tube('Mark' if k == 0 else 'Edge', ww(150. + 60. * k, 1052, 86), ww(150. + 60. * k, 1960, 86), 10, 'rack pipe', 6)
    for z in (1052., 1500., 1950.):
        G.pad('HardSteel', W_, 210, z, 200, 30, 57, 100, 'rack bracket', cut=4)
    G.tube('HardSteel', ww(400, 1400, 110), ww(400, 2296, 110), 26, 'vent stack', 8)
    wbox('Edge', 368, 432, 2290, 2304, 78, 142, 'stack cowl')
    wbox('Primer', 360, 440, 1330, 1404, 57, 150, 'stack fan box')
    for z in (1700., 1940.):
        wbox('Edge', 386, 414, z - 6, z + 6, 57, 112, 'stack bracket')
    G.group = 'transfer building: two storeys of small windows over the stores bay, one lit'
    for i, z in enumerate((FL[1] + 150., FL[2] + 150.)):
        for k, u in enumerate((1080., 1200., 1320.)):
            G.pad('Edge', W_, u, z, WINDOW[0] + 14, WINDOW[1] + 14, 57, 68, 'window frame', cut=4)
            G.pad('Lamp' if (i, k) == (0, 1) else 'Glass', W_, u, z, WINDOW[0], WINDOW[1], 67, 70, 'window', cut=4)
    G.pad('HardSteel', W_, 1200, FL[0] + 150, 300, 230, 57, 84, 'stores hatch', cut=8)
    for k in range(4):
        G.pad('Edge', W_, 1200, FL[0] + 75. + 50. * k, 270, 10, 83, 90, 'hatch slat')
    G.group = 'transfer building: workshop lean-to (10.5 m x 3.85 m high, 2.5 m proud), shutter, door, roof units and rail'
    wbox('Primer', 2058, 3092, 995, 1380, 58, 250, 'lean-to')
    wbox('Edge', 2050, 3100, 1380, 1392, 58, 258, 'lean-to roof')
    G.pad('HardSteel', W_, 2330, FL[0] + 160, 320, 300, 249, 256, 'shutter frame', cut=6)
    for k in range(6):
        G.pad('Edge', W_, 2330, FL[0] + 40. + 48. * k, 296, 30, 255, 260, 'shutter slat')
    G.pad('Edge', W_, 2700, FL[0] + DOOR[1] / 2 + 14, DOOR[0], DOOR[1], 249, 256, 'lean-to door', cut=5)
    G.pad('HardSteel', W_, 2700, FL[0] + DOOR[1] + 32, 60, 8, 249, 272, 'lamp hood')
    G.pad('Lamp', W_, 2700, FL[0] + DOOR[1] + 25, 30, 5, 249, 266, 'door work lamp')
    for u in (2880., 2990.):
        G.pad('HardSteel', W_, u, FL[0] + 190, WINDOW[0] + 14, WINDOW[1] + 14, 249, 257, 'window frame', cut=4)
        G.pad('Glass', W_, u, FL[0] + 190, WINDOW[0], WINDOW[1], 256, 259, 'window', cut=4)
    wbox('HardSteel', 2120, 2300, 1392, 1470, 90, 200, 'condenser unit')
    wbox('HardSteel', 2380, 2500, 1392, 1500, 100, 190, 'condenser unit')
    for u in (2630., 2690., 2750.):
        G.tube('Mark' if u == 2690. else 'Edge', ww(u, 1392, 110), ww(u, 1530, 110), 18, 'gas bottle', 8)
        octa(G, 'HardSteel', ww(u, 1528, 110), Z, 18, 0, 8, 'bottle cap')
    wbox('HardSteel', 2600, 2780, 1440, 1452, 78, 142, 'bottle rack')
    G.bar('Edge', ww(2054, 1392 + RAIL, 246), ww(3096, 1392 + RAIL, 246), 5, 'lean-to rail', side=Z, ends=True)
    G.bar('Edge', ww(2054, 1392 + MID, 246), ww(3096, 1392 + MID, 246), 3.5, 'lean-to mid rail', side=Z, ends=True)
    for k in range(8):
        G.bar('Edge', ww(2058. + 148. * k, 1391, 246), ww(2058. + 148. * k, 1392 + RAIL, 246), 4, 'lean-to stanchion', side=Run)
    G.rails.append(('lean-to roof', 1392 + RAIL, 1392))
    for k, u in enumerate((2250., 2430., 2610., 2790., 2970.)):
        G.pad('Edge', W_, u, FL[2] + 150, WINDOW[0] + 14, WINDOW[1] + 14, 57, 68, 'window frame', cut=4)
        G.pad('Lamp' if k == 3 else 'Glass', W_, u, FL[2] + 150, WINDOW[0], WINDOW[1], 67, 70, 'window', cut=4)
    G.pad('Edge', W_, 2575, FL[1] + DOOR[1] / 2 + 70, DOOR[0], DOOR[1], 57, 66, 'roof access door', cut=5)
    G.group = 'transfer building: plant bay between the piers (louvre, cable ladder), starboard bay with a door and a tall louvre'
    G.pad('HardSteel', W_, 1775, 1230, 360, 300, 57, 80, 'plant louvre frame', cut=6)
    for k in range(6):
        G.pad('Edge', W_, 1775, 1110. + 48. * k, 330, 16, 79, 94, 'plant louvre slat', cut=2)
    for o in (-20., 20.):
        G.bar('Edge', ww(1775 + o, 1375, 70), ww(1775 + o, 1950, 70), 4, 'cable ladder rail', side=Run)
    for k in range(18):
        G.bar('Edge', ww(1755, 1420. + RUNG * k, 70), ww(1795, 1420. + RUNG * k, 70), 3, 'cable ladder rung', side=Z)
    G.pad('Edge', W_, 3300, FL[0] + DOOR[1] / 2 + 14, DOOR[0], DOOR[1], 57, 66, 'end bay door', cut=5)
    G.pad('HardSteel', W_, 3300, FL[0] + DOOR[1] + 32, 60, 8, 57, 82, 'lamp hood')
    G.pad('Lamp', W_, 3300, FL[0] + DOOR[1] + 25, 30, 5, 57, 76, 'door work lamp')
    G.pad('HardSteel', W_, 3520, 1480, 180, 520, 57, 78, 'tall louvre frame', cut=6)
    for k in range(9):
        G.pad('Edge', W_, 3520, 1270. + 52. * k, 156, 18, 77, 92, 'tall louvre slat', cut=2)
    return G


HEAD = ('// ZG-K01-FIRSTHAUL-UPLINK-10: relay radiator wings, antenna field on the gantry and service buildings, visual dress.\n'
        '// Replaces radiator, receivingBridge and relayCabin (UPLINK-07 and the receiver_rims insert) in place; embed one set, never two.\n'
        '// Generated by source/uplink_build.py; edit there, not here. Relay centimetres,\n'
        '// UE(x,y,z)=site(y,x,z)*100. Existing nine slots only; no namespace, header, component or runtime code.\n'
        '// The three P1 receivers are enclosed (house, drum, radome) and no longer redrawn: there is no focus line\n'
        '// and receiver_rims.inl must not be inserted any more.\n')


def text():
    return HEAD + emit(radiator()) + emit(bridge()) + emit(cabin())


if __name__ == '__main__':
    t = text()
    with open(os.path.join(OUT, 'relay_work.inl'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(t)
    print('relay_work.inl', len(t.encode('utf-8')), 'bytes', t.count('\n'), 'lines')
