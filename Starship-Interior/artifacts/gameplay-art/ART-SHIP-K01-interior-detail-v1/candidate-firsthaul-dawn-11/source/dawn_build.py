# ZG-K01-FIRSTHAUL-DAWN-11: the oblique repair dock left of the Haven departure lane, with a civil barge half assembled in it.
# Three silhouette layers: the ship (round pressure cab, open cargo body, separate engine block), the dock that holds it
# (keel spine, saddles, far outfitting wall with galleries and a roofed line, low near arms, root boom to the port) and the
# lifting gear above (one working portal gantry with a load on the hook, one unfinished gantry, a luffing jib).
# Everything is written in dock coordinates (l along the keel towards the bow, t towards the lane, u up), centimetres.
# Run:  python -B -X utf8 dawn_build.py      -> ../dawn.inl
import math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import dawn_kit as K
from dawn_kit import V, X, Y, Z, I3, nrm

# ------------------------------------------------------------------ contract (metres in the order, centimetres here)
BOX = ((12400., 32000.), (-14900., -5400.), (-4900., 6600.))       # the volume the order gives this piece
PAD = V(12400., -8600., 0.); PAD_W, PAD_H, PAD_CUT = 1800., 1400., 200.   # cantilever seat face, X = 124 m
CORE = ((19300., 27400.), (-9400., -5800.))                        # where the hull core has to lie
RAIL, MID, DOOR, RUNG = 110., 56., (90., 200.), 30.
BOXL, BOXW, BOXH = 606., 244., 259.                                # standard freight box

# ------------------------------------------------------------------ dock frame
YAW, ROLL, PITCH = math.radians(22.), math.radians(10.), math.radians(3.)
CEN = V(23300., -7900., 200.)
_L0 = V(math.cos(YAW), math.sin(YAW), 0.); _T0 = V(-math.sin(YAW), math.cos(YAW), 0.)
DL = _L0 * math.cos(PITCH) + Z * math.sin(PITCH); _U1 = Z * math.cos(PITCH) - _L0 * math.sin(PITCH)
DU = _U1 * math.cos(ROLL) + _T0 * math.sin(ROLL); DT = _T0 * math.cos(ROLL) - _U1 * math.sin(ROLL)
RD = np.array([DL, DT, DU])
TURN = np.array([[0., 1., 0.], [-1., 0., 0.], [0., 0., 1.]])        # module x runs along +t


def W(p):
    return CEN + np.asarray(p, float) @ RD


def D(o=(0, 0, 0), n=1, step=(0, 0, 0), R=I3):
    """a run of seats given in dock coordinates"""
    return (W(o), np.asarray(R, float) @ RD, np.asarray(step, float) @ RD, n)


def frame_along(d, up=Z):
    x = nrm(d); y = nrm(np.cross(up, x)); return np.array([x, y, np.cross(x, y)])


S = K.Model()

# ================================================================== SHIP
AX = 600.                                                           # hull axis height
OCT = [V(0, 400, 1100), V(0, 650, 850), V(0, 650, 350), V(0, 400, 100), V(0, -400, 100), V(0, -650, 350), V(0, -650, 850), V(0, -400, 1100)]
FACE = ['top near', 'near side', 'bottom near', 'bottom', 'bottom far', 'far side', 'top far', 'top']
RIBS_MID = [-2000. + 375. * k for k in range(11)]
RIBS_AFT = [-3450., -3050., -2650., -2250.]
CAB0, CAB1, CABR = 1750., 2700., 480.


def face(k):
    a, b = OCT[k], OCT[(k + 1) % 8]; mid = (a + b) / 2; n_in = nrm(V(0, 0, AX) - mid * V(0, 1, 1)); n_in = nrm(n_in - np.dot(n_in, nrm(b - a)) * nrm(b - a))
    return a, b, mid, n_in


def ship():
    G = S.mod('hull ring frame', 'ship', [D((l, 0, 0)) for l in RIBS_MID + RIBS_AFT])
    G.note = 'octagonal ring, deck beam and gussets; eleven in the cargo body, four in the engine block'
    for k in range(8):
        a, b, mid, n = face(k); d = nrm(b - a)
        G.bar('HardSteel', a + n * 21 - d * 8, b + n * 21 + d * 8, 30, 'ring web ' + FACE[k], h=30, side=X)
        G.bar('Edge', a + n * 40, b + n * 40, 56, 'ring flange ' + FACE[k], h=8, side=X)
    G.bar('HardSteel', V(0, -640, 350), V(0, 640, 350), 26, 'deck beam', h=40, side=X)
    for s in (-1, 1):
        G.bar('Edge', V(0, s * 250, 330), V(0, s * 380, 130), 16, 'deck knee', h=16, side=X)
        G.bar('Edge', V(0, s * 520, 370), V(0, s * 630, 500), 12, 'side knee', h=12, side=X)

    G = S.mod('cargo body longerons', 'ship', [D()])
    for k in range(8):
        c = OCT[k]; n = nrm(V(0, 0, AX) - c)
        G.bar('Edge' if k in (1, 2, 5, 6) else 'HardSteel', c + n * 26 + X * -2000, c + n * 26 + X * 1750, 34, 'longeron %d' % k, h=34, side=n)
    G.slab('HardSteel', (-2000, -90, 127), (1750, 90, 240), 'keel box girder')
    G.slab('Seal', (-2000, -636, 370), (1750, -120, 378), 'deck plating far')
    G.slab('Seal', (-2000, 120, 370), (-1260, 636, 378), 'deck plating near aft')
    G.slab('Seal', (1010, 120, 370), (1750, 636, 378), 'deck plating near fwd')
    for l in (-1070., -700., -320., 60., 440., 820.):
        G.bar('HardSteel', V(l, 100, 374), V(l, 640, 374), 10, 'open deck joist', h=14, side=X)

    G = S.mod('engine block longerons', 'ship', [D()])
    for k in range(8):
        c = OCT[k]; n = nrm(V(0, 0, AX) - c)
        G.bar('HardSteel', c + n * 26 + X * -3450, c + n * 26 + X * -2250, 34, 'longeron %d' % k, h=34, side=n)
    G.slab('HardSteel', (-3450, -90, 127), (-2250, 90, 240), 'keel box girder')
    G.slab('Primer', (-3462, -634, 116), (-3450, 634, 1084), 'thrust bulkhead')
    G.slab('Edge', (-2262, -500, 250), (-2250, 500, 950), 'joint bulkhead')
    for t, u in ((-330, 330), (330, 330), (-330, 870), (330, 870)):
        G.cyl('Mark', V(-2250, t, u), V(-2000, t, u), 14, 'alignment pin across the open joint', n=8)
        G.cyl('HardSteel', V(-2250, t, u), V(-2190, t, u), 34, 'pin socket', n=10)
    for t, u in ((-340, 360), (340, 360), (-340, 840), (340, 840)):
        G.cyl('HardSteel', V(-3462, t, u), V(-3540, t, u), 150, 'engine mount', n=16)
        G.tube('HardSteel', V(-3540, t, u), V(-3830, t, u), 150, 'nozzle', n=28, rb=235)
        G.tube('Seal', V(-3830, t, u), V(-3560, t, u), 228, 'nozzle throat', n=28, rb=120, inward=True)
        G.tube('Edge', V(-3800, t, u), V(-3830, t, u), 240, 'nozzle lip', n=28)
        G.tube('Seal', V(-3560, t, u), V(-3555, t, u), 120, 'injector face', n=28, rb=1, inward=True)
    G.bar('Edge', V(-3520, -340, 360), V(-3520, 340, 840), 18, 'thrust frame diagonal')
    G.bar('Edge', V(-3520, 340, 360), V(-3520, -340, 840), 18, 'thrust frame diagonal')
    for u in (640., 760.):
        G.cyl('Primer', V(-3300, -690, u), V(-2400, -690, u), 34, 'propellant line far', n=8)
        for l in (-3050., -2650.):
            G.slab('Edge', (l - 10, -700, u - 40), (l + 10, -650, u + 40), 'line clamp')

    # ---- skin: one panel per ring bay and face; the near side and the top are left open amidships
    aft = [(l, 400.) for l in RIBS_AFT[:-1]]; mid = [(l, 375.) for l in RIBS_MID[:-1]]
    present = {'near side': (0, 1, 2, 8, 9), 'top near': (0, 1, 9), 'top': (0, 1, 8, 9), 'bottom near': range(10), 'bottom': range(10),
               'bottom far': range(10), 'far side': range(10), 'top far': (0, 1, 2, 3, 7, 8, 9)}
    for k in range(8):
        a, b, m, n = face(k); d = nrm(b - a); fl = np.linalg.norm(b - a)
        for bay, slot, stations in ((375., 'Porcelain', [mid[i][0] for i in present[FACE[k]]]), (400., 'Primer' if k not in (7, 0, 6) else 'Porcelain', [l for l, _ in aft])):
            G = S.mod('skin %s %s' % (FACE[k], 'cargo body' if bay == 375. else 'engine block'), 'ship', [D((l, 0, 0)) for l in stations])
            G.box(slot, m + n * 3 + X * bay / 2, d, X, (bay / 2 - 6, 3, fl / 2 - 3), 'panel')
            for q in (-.28, .28):
                G.box('Edge', m + d * fl * q - n * 3 + X * bay / 2, d, X, (bay / 2 - 14, 3, 5), 'rub strake')
            G.box('HardSteel', m - n * 2 + X * 10, d, X, (5, 2, fl / 2 - 10), 'butt strap')
            if FACE[k] == 'near side':
                G.box('Mark', m + d * (-fl / 2 + 70) - n * 3.1 + X * bay / 2, d, X, (bay / 2 - 6, 2.6, 28), 'sheer band')
            if FACE[k] in ('near side', 'far side') and bay == 375.:
                G.box('Seal', m + d * 60 - n * 2 + X * bay / 2, d, X, (60, 2, 45), 'access plate')
                for q in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                    G.box('Edge', m + d * (60 + q[1] * 38) - n * 5 + X * (bay / 2 + q[0] * 52), d, X, (4, 2, 4), 'plate fastener')

    # ---- what is visible inside the open cargo body
    G = S.mod('cargo body fit-out', 'ship', [D()])
    for l0 in (-1150., -180.):
        G.cyl('Primer', V(l0, -380, 590), V(l0 + 800, -380, 590), 190, 'service tank', n=20, cap=.25)
        for q in (150., 650.):
            G.tube('Mark', V(l0 + q - 14, -380, 590), V(l0 + q + 14, -380, 590), 194, 'tank band', n=20)
            G.slab('HardSteel', (l0 + q - 30, -560, 378), (l0 + q + 30, -200, 420), 'tank cradle')
        G.cyl('Edge', V(l0 + 400, -380, 780), V(l0 + 400, -380, 860), 40, 'tank dome valve', n=10)
    G.slab('Primer', (900, -560, 378), (1300, -180, 700), 'generator set')
    G.slab('Edge', (920, -580, 420), (1280, -560, 660), 'generator louvre frame')
    for u in range(8):
        G.slab('Seal', (940, -584, 440 + u * 27), (1260, -580, 452 + u * 27), 'generator louvre')
    G.cyl('HardSteel', V(1100, -300, 700), V(1100, -300, 1000), 30, 'exhaust riser', n=10)
    for t, slot in ((-610., 'Primer'), (-580., 'Mark'), (-550., 'Edge')):
        G.cyl(slot, V(-1950, t, 900), V(1700, t, 900), 13, 'pipe run under the far gunwale', n=6)
    for l in RIBS_MID[1:-1]:
        G.slab('HardSteel', (l - 6, -625, 880), (l + 6, -530, 920), 'pipe hanger')
    for l in (-690., 60., 440.):
        G.bar('Mark', V(l - 180, 0, 1086.5), V(l + 180, 0, 1086.5), 10, 'temporary top spreader', h=10)
        G.bar('Mark', V(l, -400, 1086.5), V(l, 400, 1086.5), 12, 'temporary top spreader', h=12, side=X)
    G.slab('Mark', (-1260, 150, 378), (-1238, 630, 470), 'open deck toe board aft')
    G.slab('Mark', (1003, 150, 378), (1023, 630, 470), 'open deck toe board fwd')

    # ---- round pressure cab on the bow
    G = S.mod('pressure cab', 'ship', [D()])
    c = lambda l: V(l, 0, AX)
    G.slab('Edge', (CAB0 - 14, -636, 110), (CAB0 + 1, 636, 1090), 'cargo body end bulkhead')
    G.tube('Porcelain', c(CAB0), c(CAB1), CABR, 'cab shell', n=32)
    G.tube('Porcelain', c(CAB1), c(3250), CABR, 'cab taper', n=32, rb=300)
    G.tube('Porcelain', c(3250), c(3450), 300, 'nose', n=32, rb=130)
    G.cyl('HardSteel', c(3450), c(3520), 130, 'docking collar', n=16)
    G.tube('Edge', c(3505), c(3520), 150, 'docking ring', n=16)
    G.tube('Glass', c(CAB1 + 60) + 0, c(CAB1 + 300), CABR - 16, 'windscreen band', n=32, rb=CABR - 92)
    G.tube('Mark', c(CAB0 + 120), c(CAB0 + 220), CABR + 3, 'hull band', n=32)
    for l in (CAB0 + 20, 2100., 2420., CAB1 - 10):
        G.tube('Edge', c(l - 12), c(l + 12), CABR + 12, 'cab hoop', n=32)
    for k in range(12):
        a = math.radians(15 + 30 * k); r0, r1 = CABR - 16 + 5, CABR - 92 + 5; e = V(0, math.cos(a), math.sin(a))
        G.bar('Porcelain', c(CAB1 + 60) + e * r0, c(CAB1 + 300) + e * r1, 14, 'windscreen mullion', h=8, side=np.cross(X, e))
    G.slab('Porcelain', (1750, -640, 380), (2250, -470, 820), 'shoulder fairing far')
    G.slab('Porcelain', (1750, 470, 380), (2250, 640, 820), 'shoulder fairing near')
    G.slab('Seal', (1900, 640, 500), (2100, 644, 700), 'side hatch near'); G.slab('Edge', (1890, 642, 700), (2110, 648, 712), 'hatch coaming')
    G.cyl('Edge', V(2500, 0, 1075), V(2500, 0, 1400), 5, 'whip aerial', n=5); G.slab('HardSteel', (2480, -20, 1070), (2520, 20, 1090), 'aerial base')
    G.slab('HardSteel', (2300, -60, 1070), (2420, 60, 1130), 'dorsal sensor fairing')


# ================================================================== DOCK
SP0, SP1, BAY = -4200., 4200., 700.
TF, TB = -1250., -1650.                                             # far wall, front and back planes
LEVELS = (300., 1100., 1900.)
TOP = 2300.
SADDLES = [-3050., -2650., -1625., -875., -125., 625., 1375.]
ARMS = [-2650., -1250., 250., 1375., 2500.]
NEAR = 1150.


def rail_bay(G, a, b, tag, posts=2):
    """handrail between a and b (module frame, level deck): top rail 110, mid rail 56, posts"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    G.bar('Edge', a + Z * (RAIL - 2), b + Z * (RAIL - 2), 4, tag + ' top rail', h=4)
    G.bar('Edge', a + Z * MID, b + Z * MID, 3, tag + ' mid rail', h=3)
    for k in range(posts):
        p = a + (b - a) * ((k + .5) / posts)
        G.bar('Edge', p, p + Z * (RAIL - 4), 4, tag + ' post', h=4)


def dock():
    nb = int((SP1 - SP0) / BAY)
    G = S.mod('keel spine bay', 'dock', [D((SP0, 0, 0), nb, (BAY, 0, 0))])
    for t in (-300., 300.):
        G.bar('HardSteel', V(0, t, -120), V(BAY, t, -120), 40, 'top chord')
        G.bar('HardSteel', V(0, t, -600), V(BAY, t, -600), 40, 'bottom chord')
        G.bar('Edge', V(0, t, -580), V(0, t, -140), 28, 'vertical')
        G.bar('Edge', V(14, t, -580), V(BAY - 14, t, -140), 24, 'side diagonal')
        G.slab('Mark', (-26, t - 24, -150), (26, t + 24, -90), 'node plate')
    G.bar('Edge', V(0, -280, -120), V(0, 280, -120), 26, 'top batten', side=X)
    G.bar('Edge', V(0, -280, -600), V(0, 280, -600), 26, 'bottom batten', side=X)
    G.bar('Edge', V(20, -280, -600), V(BAY - 20, 280, -600), 18, 'plan diagonal')
    G.slab('Seal', (0, -60, -107), (BAY, 60, -101), 'spine walkway plank')
    for t, slot in ((-200., 'Primer'), (-160., 'Edge'), (190., 'Mark')):
        G.cyl(slot, V(0, t, -170), V(BAY, t, -170), 12, 'service line in the spine', n=6, cap=.01)
    G = S.mod('keel spine end frame', 'dock', [D((SP1, 0, 0))])
    for t in (-300., 300.):
        G.bar('Edge', V(0, t, -580), V(0, t, -140), 28, 'vertical')
    G.bar('Edge', V(0, -280, -120), V(0, 280, -120), 26, 'top batten', side=X); G.bar('Edge', V(0, -280, -600), V(0, 280, -600), 26, 'bottom batten', side=X)

    G = S.mod('keel saddle', 'dock', [D((l, 0, 0)) for l in SADDLES])
    G.slab('HardSteel', (-60, -330, -100), (60, 330, -30), 'saddle beam')
    G.slab('Primer', (-45, -210, -30), (45, 210, 62), 'saddle block')
    G.slab('Mark', (-50, -180, 62), (50, 180, 95.8), 'saddle pad')
    for t in (-150., 150.):
        G.cyl('Edge', V(-70, t, 20), V(70, t, 20), 10, 'jack screw', n=6)
    G = S.mod('bow cradle', 'dock', [D((l, 0, 0)) for l in (2100., 2420.)])
    G.slab('HardSteel', (-60, -330, -100), (60, 330, -30), 'cradle beam')
    G.slab('Primer', (-45, -150, -30), (45, 150, 70), 'cradle block'); G.slab('Mark', (-40, -110, 70), (40, 110, 108), 'cradle pad')
    for s in (-1, 1):
        G.bar('Primer', V(0, s * 310, -30), V(0, s * 395, 325), 50, 'cradle horn', h=70, side=X)
        G.bar('Mark', V(0, s * 428, 290), V(0, s * 400, 360), 60, 'horn pad', h=24, side=X)

    # ---- far outfitting wall
    cols = [SP0 + BAY * k for k in range(nb + 1)]
    G = S.mod('wall column frame', 'dock', [D((SP0, 0, 0), nb + 1, (BAY, 0, 0))])
    for t in (TF, TB):
        G.bar('HardSteel', V(0, t, -620), V(0, t, TOP + 20), 40, 'column')
    for u in (-600.,) + LEVELS + (TOP,):
        G.bar('Edge', V(0, TB + 20, u), V(0, TF - 20, u), 26, 'frame batten', side=X)
    for u0, u1, s in ((-600., 300., 1), (300., 1100., -1), (1100., 1900., 1)):
        a, b = (TB + 20, TF - 20) if s > 0 else (TF - 20, TB + 20)
        G.bar('Edge', V(0, a, u0 + 16), V(0, b, u1 - 16), 18, 'frame diagonal', side=X)
    G.bar('HardSteel', V(0, -320, -600), V(0, TF + 20, -600), 34, 'spine tie', side=X)
    G.bar('HardSteel', V(0, -320, -120), V(0, TF + 20, 280), 30, 'spine strut', side=X)
    G.slab('Mark', (-24, TF - 26, 270), (24, TF + 26, 330), 'strut shoe')
    G = S.mod('wall bay', 'dock', [D((SP0, 0, 0), nb, (BAY, 0, 0))])
    for t in (TF, TB):
        for u in (-600.,) + LEVELS + (TOP,):
            G.bar('HardSteel' if u in (-600., TOP) else 'Edge', V(20, t, u), V(BAY - 20, t, u), 40 if u in (-600., TOP) else 28, 'wall girt')
    G.bar('HardSteel', V(0, TF, TOP + 25), V(BAY, TF, TOP + 25), 16, 'gantry rail on the wall', h=10)
    for k, s in enumerate(('a', 'b')):
        G2 = S.mod('wall bracing ' + s, 'dock', [D((SP0 + BAY * (2 * j + k), 0, 0)) for j in range((nb - k + 1) // 2)])
        for u0, u1 in ((-600., 300.), (1100., 1900.)) if k == 0 else ((300., 1100.),):
            G2.bar('Edge', V(20, TF, u0 + 16), V(BAY - 20, TF, u1 - 16), 20, 'front diagonal')
            G2.bar('Edge', V(BAY - 20, TB, u0 + 16), V(20, TB, u1 - 16), 20, 'back diagonal')
    clad = [(b, lv) for b in range(nb) for lv in range(3) if (b * 5 + lv * 3) % 7 in (0, 4)]
    for lv, (u0, u1) in enumerate(((-600., 300.), (300., 1100.), (1100., 1900.))):
        G = S.mod('wall cladding level %d' % lv, 'dock', [D((SP0 + BAY * b, 0, 0)) for b, q in clad if q == lv])
        G.note = 'solid bays against open lattice'
        G.slab('Primer', (22, TB - 26, u0 + 22), (BAY - 22, TB - 20, u1 - 22), 'cladding sheet')
        for q in (.2, .4, .6, .8):
            G.slab('Edge', (BAY * q - 5, TB - 34, u0 + 22), (BAY * q + 5, TB - 26, u1 - 22), 'sheet rib')
        G.slab('Edge', (22, TB - 30, (u0 + u1) / 2 - 6), (BAY - 22, TB - 26, (u0 + u1) / 2 + 6), 'sheet waler')

    # ---- galleries on levels 1 and 2 (open) and the roofed line on level 3
    G = S.mod('gallery bay', 'dock', [D((SP0, 0, u), nb, (BAY, 0, 0)) for u in LEVELS[:2]])
    G.slab('Seal', (0, TF + 20, 14), (BAY, -1030, 20), 'gallery deck')
    for q in range(14):
        G.slab('HardSteel', (q * 50 + 20, TF + 20, 20), (q * 50 + 30, -1032, 23), 'deck tread bar')
    G.bar('Edge', V(0, -1036, 0), V(BAY, -1036, 0), 12, 'deck edge beam', h=28)
    G.bar('Edge', V(8, TF + 20, -60), V(8, -1040, 0), 12, 'deck bracket', h=12, side=X)
    rail_bay(G, V(0, -1036, 20), V(BAY, -1036, 20), 'gallery', posts=4)
    G.slab('Mark', (0, -1042, 20), (BAY, -1038, 30), 'toe board')
    for t, slot in ((-1100., 'Primer'), (-1140., 'Mark'), (-1180., 'Edge')):
        G.cyl(slot, V(0, t, -8), V(BAY, t, -8), 14, 'line under the gallery', n=6, cap=.01)
    G.slab('HardSteel', (340, -1200, -30), (360, -1080, 14), 'line hanger')

    G = S.mod('roofed line bay', 'dock', [D((SP0, 0, LEVELS[2]), nb, (BAY, 0, 0))])
    G.note = 'the covered production walk: 2.40 m clear under the roof, rail on the open side'
    G.slab('Seal', (0, TB - 20, 14), (BAY, -1000, 20), 'line deck')
    for q in range(14):
        G.slab('HardSteel', (q * 50 + 20, TF + 22, 20), (q * 50 + 30, -1002, 23), 'deck tread bar')
    G.bar('Edge', V(0, -1006, 0), V(BAY, -1006, 0), 12, 'deck edge beam', h=28)
    G.bar('Edge', V(8, TF + 20, -90), V(8, -1010, 0), 14, 'deck bracket', h=14, side=X)
    rail_bay(G, V(0, -1006, 20), V(BAY, -1006, 20), 'line', posts=4)
    G.slab('Mark', (0, -1012, 20), (BAY, -1008, 30), 'toe board')
    G.slab('Primer', (0, TB - 60, 260), (BAY, -940, 274), 'line roof')
    G.slab('Edge', (0, -946, 250), (BAY, -934, 284), 'roof fascia')
    G.slab('Seal', (0, TB - 66, 250), (BAY, TB - 54, 284), 'roof back gutter')
    for q in (.25, .75):
        G.slab('Edge', (BAY * q - 4, TB - 50, 274), (BAY * q + 4, -946, 282), 'roof standing seam')
    G.bar('HardSteel', V(4, TB, 244), V(4, -946, 244), 14, 'roof rafter', h=32, side=X)
    G.bar('HardSteel', V(0, -1180, 23), V(BAY, -1180, 23), 6, 'line track', h=6); G.bar('HardSteel', V(0, -1090, 23), V(BAY, -1090, 23), 6, 'line track', h=6)
    G.slab('Primer', (22, TB - 20, 20), (BAY - 22, TB - 14, 240), 'line back sheet')
    G.slab('Edge', (22, TB - 14, 118), (BAY - 22, TB - 10, 128), 'back sheet waler')
    G = S.mod('line station: plate jig', 'dock', [D((SP0 + BAY * b, 0, LEVELS[2])) for b in (0, 2, 4, 6, 8, 10)])
    G.slab('Primer', (80, -1600, 20), (300, -1530, 110), 'bench'); G.slab('Edge', (76, -1604, 110), (304, -1526, 116), 'bench top')
    G.slab('Mark', (330, -1610, 20), (410, -1560, 200), 'tool cabinet'); G.slab('Frost', (350, -1559, 150), (372, -1557, 164), 'cabinet status')
    G.slab('HardSteel', (420, -1190, 26), (680, -1080, 50), 'jig trolley')
    for l in (440., 660.):
        G.bar('HardSteel', V(l, -1135, 50), V(l, -1100, 232), 8, 'jig stand', h=8, side=X)
    G.box('Porcelain', V(550, -1118, 140), Z + Y * .19, X, (118, 3, 92), 'hull plate on the jig')
    G.box('Edge', V(550, -1113, 140), Z + Y * .19, X, (122, 2, 5), 'plate stiffener')
    G.slab('Lamp', (520, -1300, 251), (580, -1284, 260), 'work lamp under the roof')
    G = S.mod('line station: frame stand', 'dock', [D((SP0 + BAY * b, 0, LEVELS[2])) for b in (1, 3, 5, 7, 9)])
    G.slab('HardSteel', (100, -1190, 26), (420, -1080, 50), 'frame trolley')
    for l in (140., 260., 380.):
        G.bar('Edge', V(l, -1180, 50), V(l, -1150, 190), 26, 'ring frame segment', h=8, side=X)
        G.bar('Edge', V(l, -1150, 190), V(l, -1095, 226), 26, 'ring frame segment', h=8, side=X)
    G.slab('Primer', (470, -1610, 20), (660, -1540, 96), 'parts bin'); G.slab('Mark', (470, -1612, 96), (660, -1538, 102), 'bin lid')
    for q in range(4):
        G.cyl('Mark' if q % 2 else 'Porcelain', V(500 + q * 44, -1500, 20), V(500 + q * 44, -1500, 150), 13, 'gas bottle', n=8)
    G.slab('HardSteel', (484, -1522, 96), (650, -1514, 104), 'bottle rack bar')
    G = S.mod('line cabin', 'dock', [D((SP0 + BAY * 11, 0, LEVELS[2]))])
    G.slab('Porcelain', (120, -1600, 20), (620, -1330, 236), 'foreman cabin')
    G.slab('Glass', (150, -1329, 110), (480, -1326, 190), 'cabin window'); G.slab('Seal', (510, -1329, 20), (510 + DOOR[0], -1326, 20 + DOOR[1]), 'cabin door')
    for l in (260., 370.):
        G.slab('Porcelain', (l - 4, -1326, 110), (l + 4, -1322, 190), 'window mullion')
    G.slab('Lamp', (535, -1330, 224), (575, -1322, 232), 'door lamp'); G.slab('Mark', (120, -1602, 180), (620, -1598, 200), 'cabin band')

    # ---- gangways to the hull and ladders
    for name, u, stations, t1 in (('gangway to the far side', LEVELS[0], (-875., 625.), -655.), ('gangway to the hull top', LEVELS[1], (-500., 1000.), -420.)):
        G = S.mod(name, 'dock', [D((l, 0, u)) for l in stations])
        G.slab('Seal', (-45, -1030, 14), (45, t1, 20), 'gangway deck'); G.slab('Mark', (-45, t1 - 20, 6), (45, t1, 14), 'landing lip')
        for s in (-1, 1):
            G.bar('Edge', V(s * 45, -1030, 4), V(s * 45, t1, 4), 8, 'gangway stringer', h=20, side=X)
            rail_bay(G, V(s * 45, -1030, 20), V(s * 45, t1, 20), 'gangway', posts=3)
    for l in (-2100., 2100.):
        G = S.mod('wall ladder rung %d' % l, 'dock', [D((l, TF + 24, LEVELS[0] + 30), 53, (0, 0, RUNG))])
        G.cyl('Edge', V(175, 0, 0), V(225, 0, 0), 1.6, 'rung', n=5, cap=.01)
        G = S.mod('wall ladder %d' % l, 'dock', [D((l, TF + 24, 0))])
        for q in (175., 225.):
            G.bar('Edge', V(q, 0, LEVELS[0] + 20), V(q, 0, LEVELS[2] + 130), 5, 'ladder stile', h=3)
        for u in (700., 1500.):
            G.slab('Edge', (170, -24, u - 3), (230, 2, u + 3), 'ladder stand-off')
        G = S.mod('wall ladder hoop %d' % l, 'dock', [D((l, TF + 24, LEVELS[0] + 250 + 90 * k)) for k in range(16) if abs(LEVELS[0] + 250 + 90 * k - LEVELS[1]) > 240])
        for a0 in range(5):
            a, b = math.radians(-90 + 36 * a0), math.radians(-90 + 36 * (a0 + 1)); p = lambda q: V(200 - 28 * math.sin(q), 36 + 28 * math.cos(q), 0)
            G.bar('Edge', p(a), p(b), 3, 'cage hoop', h=4)
        G.bar('Edge', V(172, 1, 0), V(172, 37, 0), 3, 'hoop arm', h=4); G.bar('Edge', V(228, 1, 0), V(228, 37, 0), 3, 'hoop arm', h=4)

    # ---- low near arms: the lane side stays open so the ship can be seen
    G = S.mod('near arm', 'dock', [D((l, 0, 0)) for l in ARMS])
    G.bar('HardSteel', V(0, 320, -360), V(0, NEAR + 25, -360), 50, 'arm beam', h=70, side=X)
    G.bar('Edge', V(0, 320, -590), V(0, 1000, -395), 30, 'arm kicker', side=X)
    G.bar('HardSteel', V(0, NEAR, -325), V(0, NEAR, 290), 46, 'arm post', side=X)
    G.bar('Edge', V(0, 700, -325), V(0, NEAR - 23, 100), 22, 'post knee', side=X)
    G.slab('Mark', (-30, NEAR - 30, 200), (30, NEAR + 30, 260), 'shore collar')
    for l, name, tip in ((0, 'side shore', V(0, 668, 345)),):
        for arms, tip_ in ((ARMS[:4], V(0, 668, 345)), (ARMS[4:], V(0, 428, 356))):
            G2 = S.mod('side shore %s' % ('body' if len(arms) > 1 else 'cab'), 'dock', [D((a, 0, 0)) for a in arms])
            G2.cyl('Edge', V(0, NEAR - 22, 232), tip_, 9, 'shore screw', n=8, cap=.01)
            G2.cyl('HardSteel', V(0, NEAR - 22, 232), V(0, NEAR - 22, 232) + nrm(tip_ - V(0, NEAR - 22, 232)) * 190, 15, 'shore barrel', n=8)
            G2.box('Mark', tip_ + nrm(tip_ - V(0, NEAR, 232)) * 2, nrm(np.cross(X, tip_ - V(0, NEAR, 232))), X, (40, 8, 36), 'shore shoe')
    G = S.mod('near rail girder', 'dock', [D()])
    G.slab('HardSteel', (ARMS[0] - 300, NEAR - 25, 290), (ARMS[-1] + 300, NEAR + 25, 350), 'near rail girder')
    G.slab('Edge', (ARMS[0] - 290, NEAR - 8, 350), (ARMS[-1] + 290, NEAR + 8, 360), 'gantry rail')
    for l in (ARMS[0] - 300, ARMS[-1] + 290):
        G.slab('Mark', (l, NEAR - 30, 350), (l + 10, NEAR + 30, 420), 'rail end stop')
    G.cyl('Primer', V(ARMS[0] - 280, NEAR + 40, 320), V(ARMS[-1] + 280, NEAR + 40, 320), 11, 'festoon conduit', n=6)
    G = S.mod('festoon loop', 'dock', [D((ARMS[0] - 200 + 260 * k, NEAR + 40, 320)) for k in range(21)])
    G.bar('Seal', V(0, 0, -11), V(60, 0, -60), 4, 'festoon cable', h=4); G.bar('Seal', V(60, 0, -60), V(120, 0, -11), 4, 'festoon cable', h=4)
    G.slab('Mark', (-6, -8, -14), (6, 8, 0), 'festoon carrier')


def apron():
    A0, A1, T0, T1, UD = -3300., -1050., 1200., 2350., -325.
    G = S.mod('apron frame', 'dock', [D()])
    G.note = 'working deck on the lane side of the bow: freight boxes and the plate rolls give the scale'
    for l in (ARMS[0], ARMS[1]):
        G.bar('HardSteel', V(l, NEAR + 25, -360), V(l, T1, -360), 50, 'apron beam', h=70, side=X)
        G.bar('Edge', V(l, 320, -600), V(l, 1900, -395), 28, 'apron strut', side=X)
    for t in (T0, T1):
        G.bar('HardSteel', V(A0, t, -360), V(A1, t, -360), 40, 'apron edge beam', h=70)
    G.slab('Seal', (A0, T0 - 20, UD), (A1, T1 + 20, UD + 8), 'apron deck')
    G = S.mod('apron joist', 'dock', [D((A0 + 125, 0, 0), 9, (250, 0, 0))])
    G.bar('Edge', V(0, T0 + 20, -350), V(0, T1 - 20, -350), 16, 'joist', h=50, side=X)
    G = S.mod('apron rail', 'dock', [D((A0, T1 + 14, UD + 8), 9, (250, 0, 0))])
    rail_bay(G, V(0, 0, 0), V(250, 0, 0), 'apron', posts=2); G.slab('Mark', (0, -2, 0), (250, 2, 10), 'toe board')

    for slot, band, seats in (('Mark', 'Porcelain', [(-3270, 2100, 0), (-3270, 1820, 1)]), ('Primer', 'Mark', [(-2640, 2100, 0), (-3270, 1820, 0)]),
                              ('Porcelain', 'Mark', [(-3270, 2100, 1), (-2640, 1820, 0)])):
        G = S.mod('freight box ' + slot, 'yard', [D((l, t, UD + 8 + lv * BOXH)) for l, t, lv in seats])
        G.note = 'standard box %.2f x %.2f x %.2f m' % (BOXL / 100, BOXW / 100, BOXH / 100)
        box(G, slot, band)

    # ---- plate rolls: the big machine by hand
    G = S.mod('plate rolls', 'yard', [D((-1960, 1560, UD + 8))])
    for l in (0., 560.):
        G.slab('Primer', (l, 80, 26), (l + 60, 380, 330), 'roll housing'); G.slab('Edge', (l - 6, 70, 330), (l + 66, 390, 350), 'housing cap')
        G.slab('Mark', (l - 4, 200, 120), (l + 64, 260, 300), 'screw-down guard')
    G.cyl('HardSteel', V(60, 170, 150), V(560, 170, 150), 46, 'lower roll', n=16); G.cyl('HardSteel', V(60, 290, 150), V(560, 290, 150), 46, 'lower roll', n=16)
    G.cyl('Edge', V(60, 230, 246), V(560, 230, 246), 54, 'top roll', n=16)
    G.slab('HardSteel', (0, 60, 0), (620, 400, 26), 'bed plate')
    G.slab('Mark', (620, 120, 26), (760, 340, 190), 'drive gearbox'); G.cyl('Primer', V(760, 230, 110), V(900, 230, 110), 62, 'drive motor', n=14)
    for q in range(6):
        G.tube('Edge', V(772 + q * 20, 230, 110), V(780 + q * 20, 230, 110), 68, 'motor fin', n=14)
    for k in range(6):                                               # the plate coming out, already curved
        a0, a1 = math.radians(-8 + 17 * k), math.radians(-8 + 17 * (k + 1)); R_ = 300.
        p = lambda a: V(310, 230 - 54 - 8 + R_ * math.sin(a) * -1 + 60, 196 + 54 + R_ - R_ * math.cos(a))
        G.box('Porcelain', (p(a0) + p(a1)) / 2, p(a1) - p(a0), X, (236, 3, np.linalg.norm(p(a1) - p(a0)) / 2 + 2), 'rolled shell plate')
    G.slab('Porcelain', (74, 400, 196), (546, 640, 202), 'plate on the feed table')
    for l in (90., 300., 510.):
        G.slab('HardSteel', (l - 8, 400, 26), (l + 8, 640, 196), 'feed table trestle')
    G.slab('Primer', (-150, 420, 0), (-90, 470, RAIL), 'control pedestal'); G.slab('Frost', (-146, 419, 84), (-96, 420.5, 104), 'pedestal screen')
    G.slab('Primer', (640, 400, 26), (800, 560, 150), 'hydraulic power pack'); G.cyl('Edge', V(720, 480, 150), V(720, 480, 215), 30, 'oil reservoir', n=10)
    G.cyl('Seal', V(700, 400, 100), V(620, 300, 300), 6, 'hydraulic hose', n=5); G.cyl('Seal', V(740, 400, 100), V(40, 395, 310), 6, 'hydraulic hose', n=5)
    G.slab('HardSteel', (640, 100, 0), (920, 580, 26), 'drive bed')
    G = S.mod('apron lamp post', 'yard', [D((l, 2300, UD + 8)) for l in (-2020., -1150.)])
    G.cyl('Edge', V(0, 0, 0), V(0, 0, 420), 6, 'lamp post', n=6); G.bar('Edge', V(0, 0, 414), V(0, -70, 440), 5, 'lamp arm', h=5, side=X)
    G.slab('Seal', (-22, -100, 434), (22, -56, 446), 'lamp hood'); G.slab('Lamp', (-16, -94, 430), (16, -62, 434), 'apron work lamp')
    G.slab('HardSteel', (-14, -14, 0), (14, 14, 6), 'post foot')


def box(G, slot, band):
    """one standard freight box with its corner fittings, side corrugation and doors; origin at a bottom corner"""
    G.slab(slot, (4, 4, 14), (BOXL - 4, BOXW - 4, BOXH - 4), 'box body')
    for l in (0., BOXL - 18):
        for t in (0., BOXW - 18):
            G.slab('HardSteel', (l, t, 0), (l + 18, t + 18, BOXH), 'corner post')
    for t in (0., BOXW - 10):
        G.slab('HardSteel', (18, t, 0), (BOXL - 18, t + 10, 16), 'bottom rail'); G.slab('HardSteel', (18, t, BOXH - 10), (BOXL - 18, t + 10, BOXH), 'top rail')
    for l in (0., BOXL - 10):
        G.slab('HardSteel', (l, 18, 0), (l + 10, BOXW - 18, 16), 'sill'); G.slab('HardSteel', (l, 18, BOXH - 10), (l + 10, BOXW - 18, BOXH), 'header')
    for k in range(14):
        l = 40 + k * 39.
        G.slab(slot, (l, 0, 18), (l + 16, 4, BOXH - 12), 'corrugation'); G.slab(slot, (l, BOXW - 4, 18), (l + 16, BOXW, BOXH - 12), 'corrugation')
    G.slab(band, (BOXL - 4, 22, 150), (BOXL - 2, BOXW - 22, 186), 'door band')
    for t in (70., 110., 134., 174.):
        G.cyl('Edge', V(BOXL - 1, t, 20), V(BOXL - 1, t, BOXH - 14), 2.2, 'door lock rod', n=5, cap=.01)
    G.slab('Seal', (BOXL - 3, BOXW / 2 - 1, 16), (BOXL - 1, BOXW / 2 + 1, BOXH - 10), 'door seam')
    for k in range(4):
        G.slab(slot, (60 + k * 130, 30, BOXH - 4), (150 + k * 130, BOXW - 30, BOXH - 1), 'roof swage')


# ================================================================== SUPPORT, BELOW AND THE BOW PIER
def support():
    foot = [PAD + X * 60 + Y * sy * 700 + Z * sz * 500 for sy in (-1, 1) for sz in (-1, 1)]
    node = [W((SP0, st * 300, su)) for st in (-1, 1) for su in (-600., -120.)]
    G = S.mod('root boom', 'support', None)
    G.note = 'carries the whole dock from the cantilever seat at X = 124 m'
    G.pad('HardSteel', (PAD, Y, Z, -X), 0, 0, PAD_W, PAD_H, -60., 0., 'seat face (flat, X = 124 m, 18 x 14 m, 2 m corners)', cut=PAD_CUT)
    G.slab('Primer', PAD + V(60, -760, -560), PAD + V(240, 760, 560), 'seat casting')
    for sy in (-1, 1):
        G.slab('Mark', PAD + V(240, sy * 700 - 70, -560), PAD + V(300, sy * 700 + 70, 560), 'chord shoe')
    N = 10
    for k in range(4):
        a, b = foot[k] + X * 180, node[k]
        G.bar('HardSteel', a, b, 60, 'boom chord', side=Z)
    st = lambda k, q: foot[k] + X * 180 + (node[k] - foot[k] - X * 180) * q
    for j in range(N + 1):
        q = j / N
        for a, b in ((0, 1), (2, 3), (0, 2), (1, 3)):
            if j in (0, N) and False:
                continue
            G.bar('Edge', st(a, q), st(b, q), 36, 'boom batten', side=X)
        if j < N:
            q1 = (j + 1) / N
            for a, b in ((0, 1), (2, 3), (0, 2), (1, 3)):
                p, r = (st(a, q), st(b, q1)) if j % 2 == 0 else (st(b, q), st(a, q1))
                G.bar('Edge', p, r, 28, 'boom diagonal', side=Z if (a, b) in ((0, 2), (1, 3)) else Y)
    for k in range(4):
        G.box('Mark', node[k], nrm(node[k] - foot[k]), Z, (44, 44, 60), 'node casting')
    # walk on the boom top (between the two top chords), pipes along the bottom
    a, b = (st(1, 0) + st(3, 0)) / 2, (st(1, 1) + st(3, 1)) / 2; Lw = np.linalg.norm(b - a); F = frame_along(b - a)
    Gw = S.mod('boom walk', 'support', [(a + F[2] * 21, F, np.zeros(3), 1)])
    Gw.slab('Seal', (0, -55, 0), (Lw, 55, 6), 'boom walk deck')
    for s in (-1, 1):
        Gw.bar('Edge', V(0, s * 55, RAIL + 4), V(Lw, s * 55, RAIL + 4), 4, 'boom walk top rail', h=4); Gw.bar('Edge', V(0, s * 55, MID + 6), V(Lw, s * 55, MID + 6), 3, 'boom walk mid rail', h=3)
    n = int(Lw // 175)
    Gp = S.mod('boom walk post pair', 'support', [(a + F[2] * 21 + F[0] * 30, F, F[0] * ((Lw - 60) / (n - 1)), n)])
    for s in (-1, 1):
        Gp.bar('Edge', V(0, s * 55, 6), V(0, s * 55, RAIL + 6), 4, 'boom walk post', h=4)
    Gp.slab('HardSteel', (-4, -58, 6), (4, 58, 9), 'tread bar')
    c0, c1 = (st(0, 0) + st(2, 0)) / 2, (st(0, 1) + st(2, 1)) / 2; Fb = frame_along(c1 - c0)
    for off, slot, r in ((-60., 'Primer', 22.), (0., 'Mark', 16.), (60., 'Edge', 22.)):
        G.cyl(slot, c0 + Fb[1] * off + Fb[2] * 42, c1 + Fb[1] * off + Fb[2] * 42, r, 'supply main on the boom', n=8)
    Gc = S.mod('boom main clamp', 'support', [(c0 + Fb[2] * 20 + (c1 - c0) * (j / N), Fb, np.zeros(3), 1) for j in range(1, N)])
    Gc.slab('HardSteel', (-6, -90, 0), (6, 90, 70), 'main clamp')
    # the slewing collar where the dock frame meets the boom
    G = S.mod('boom collar', 'support', [D((SP0, 0, 0))])
    G.tube('HardSteel', V(-10, 0, -360), V(60, 0, -360), 250, 'collar ring', n=20); G.tube('Mark', V(60, 0, -360), V(80, 0, -360), 258, 'collar band', n=20)
    G.tube('HardSteel', V(-10, 0, -360), V(-9, 0, -360), 250, 'collar web', n=28, rb=190); G.tube('HardSteel', V(80, 0, -360), V(81, 0, -360), 258, 'collar web', n=28, rb=190)
    for a0 in range(8):
        a = math.radians(22.5 + 45 * a0); e = V(0, math.cos(a), math.sin(a))
        G.bar('Edge', V(30, 0, -360) + e * 60, V(30, 0, -360) + e * 248, 16, 'collar spoke', h=30, side=X)
    G.cyl('Primer', V(-20, 0, -360), V(100, 0, -360), 64, 'collar hub', n=12)

    # ---- below the keel: radiator fin and tank farm
    FL = -700.
    G = S.mod('fin mast bay', 'dock', [D((FL, 0, -620), 5, (0, 0, -500))])
    for l in (-120., 120.):
        for t in (-120., 120.):
            G.bar('HardSteel', V(l, t, 0), V(l, t, -500), 26, 'fin chord')
    for l0, t0, l1, t1 in ((-120, -120, 120, -120), (120, -120, 120, 120), (120, 120, -120, 120), (-120, 120, -120, -120)):
        G.bar('Edge', V(l0, t0, -500), V(l1, t1, -500), 16, 'fin batten'); G.bar('Edge', V(l0, t0, -12), V(l1, t1, -488), 12, 'fin lacing')
    G = S.mod('fin head', 'dock', [D((FL, 0, 0))])
    for l in (-120., 120.):
        G.bar('HardSteel', V(l, -300, -628), V(l, 300, -628), 26, 'fin head beam', h=16, side=X)
    G = S.mod('fin radiator pair', 'dock', [D((FL, 0, -1120), 4, (0, 0, -500))])
    for s in (-1, 1):
        G.slab('Edge', (s * 133, -4, -200), (s * 1050, 4, 200), 'radiator panel')
        for q in range(6):
            G.slab('Primer', (s * (190 + q * 150), -7, -196), (s * (196 + q * 150), 7, 196), 'radiator tube row')
        G.cyl('Primer', V(s * 133, 0, 212), V(s * 1050, 0, 212), 12, 'radiator header', n=6); G.cyl('Primer', V(s * 133, 0, -212), V(s * 1050, 0, -212), 12, 'radiator header', n=6)
        G.slab('HardSteel', (s * 120, -14, -224), (s * 140, 14, 224), 'radiator root bracket')
        G.bar('Edge', V(s * 133, 0, 380), V(s * 900, 0, 224), 8, 'radiator stay', h=8)
    G = S.mod('fin foot', 'dock', [D((FL, 0, -3120))])
    G.slab('HardSteel', (-140, -140, -30), (140, 140, 0), 'foot plate')
    G.cyl('Primer', V(0, 0, -30), V(0, 0, -330), 150, 'sensor pod', n=16, cap=.3); G.tube('Mark', V(0, 0, -120), V(0, 0, -160), 154, 'pod band', n=16)
    G.cyl('Edge', V(0, 0, -370), V(0, 0, -760), 6, 'pod whip', n=5); G.slab('Lamp', (-9, -9, -384), (9, 9, -372), 'keel light')
    for a0 in range(3):
        a = math.radians(120 * a0 + 30); e = V(math.cos(a), math.sin(a), 0)
        G.bar('Edge', V(0, 0, -300) + e * 150, V(0, 0, -470) + e * 330, 8, 'pod probe', h=8)

    G = S.mod('tank pair under the spine', 'dock', [D((l, 0, 0)) for l in (1300., 2400.)])
    for s in (-1, 1):
        G.cyl('Primer', V(-400, s * 215, -830), V(400, s * 215, -830), 190, 'gas tank', n=24, cap=.3, capslot='Edge')
        for q in (-250., 250.):
            G.tube('Mark' if s > 0 else 'Edge', V(q - 14, s * 215, -830), V(q + 14, s * 215, -830), 195, 'tank strap', n=32)
        G.cyl('Mark', V(0, s * 215, -1020), V(0, s * 215, -1070), 30, 'tank drain valve', n=8)
    for q in (-250., 250.):
        G.slab('HardSteel', (q - 14, -330, -640), (q + 14, 330, -620), 'tank bearer')
    G.cyl('Mark', V(-500, 0, -700), V(500, 0, -700), 24, 'tank manifold', n=8); G.slab('HardSteel', (-8, -30, -724), (8, 30, -620), 'manifold hanger')

    # ---- plate stock and tube stock on the apron
    G = S.mod('plate rack', 'yard', [D((l, 1470, -317)) for l in (-3230., -2860., -2490.)])
    for t in (-250., 250.):
        G.slab('HardSteel', (0, t - 8, 0), (280, t + 8, 14), 'rack skid')
        G.bar('Edge', V(140, t, 14), V(140, t, 250), 10, 'rack post'); G.bar('Edge', V(20, t, 14), V(134, t, 240), 8, 'rack back stay')
    G.bar('Edge', V(140, -250, 246), V(140, 250, 246), 10, 'rack head', side=X)
    for q in range(5):
        G.box('Porcelain' if q % 2 == 0 else 'Primer', V(162 + q * 22, 0, 125 - q * 6), Z + X * .07, Y, (236 - q * 14, 3, 108 - q * 6), 'shell plate in the rack')
    G.slab('HardSteel', (150, -250, 8), (278, 250, 16), 'rack bearer')
    G = S.mod('tube bundle', 'yard', [D((-2120, 1260, -317))])
    for i, (t, u) in enumerate(((0, 30), (26, 30), (52, 30), (13, 52), (39, 52), (26, 74), (-26, 30))):
        G.cyl('Edge' if i % 2 else 'HardSteel', V(0, t, u), V(400, t, u), 12, 'tube stock', n=8)
    for l in (60., 340.):
        G.slab('HardSteel', (l - 6, -50, 0), (l + 6, 76, 18), 'bundle bearer'); G.slab('Mark', (l - 3, -42, 18), (l + 3, 68, 90), 'bundle strap')
    G = S.mod('bow end of the spine', 'dock', [D((SP1, 0, 0))])
    G.slab('Mark', (14, -320, -150), (26, 320, -60), 'spine end stop')
    G.cyl('Edge', V(20, 0, -60), V(20, 0, 190), 6, 'end light post', n=6); G.slab('Lamp', (12, -8, 190), (28, 8, 204), 'bow end light'); G.slab('Frost', (26, -300, -120), (27.5, -260, -100), 'end marker')

# ================================================================== LIFTING GEAR
GA, GB = 437.5, -2650.
GT0, GTB, GNB = -1500., 362.5, 8
GU0, GU1 = 3320., 3600.


def girder_bay(G, last=False):
    for y in (-250., 250.):
        for z in (GU0, GU1):
            G.bar('HardSteel', V(0, y, z), V(GTB, y, z), 40, 'girder chord')
        G.bar('Edge', V(0, y, GU0 + 20), V(0, y, GU1 - 20), 26, 'girder vertical')
        G.bar('Edge', V(14, y, GU0 + 20), V(GTB - 14, y, GU1 - 20), 20, 'girder diagonal')
    G.bar('Edge', V(0, -230, GU1), V(0, 230, GU1), 22, 'girder top batten', side=X); G.bar('Edge', V(0, -230, GU0), V(0, 230, GU0), 22, 'girder bottom batten', side=X)
    G.bar('Edge', V(14, -230, GU1), V(GTB - 14, 230, GU1), 14, 'girder plan diagonal')
    G.slab('HardSteel', (0, -262, GU1 + 20), (GTB, -238, GU1 + 30), 'trolley rail'); G.slab('HardSteel', (0, 238, GU1 + 20), (GTB, 262, GU1 + 30), 'trolley rail')


def gantries():
    for name, gl, bays in (('gantry A', GA, GNB), ('gantry B (unfinished)', GB, 5)):
        G = S.mod(name + ' girder bay', 'gantry', [D((gl, GT0, 0), bays, (0, GTB, 0), TURN)])
        girder_bay(G)
        G = S.mod(name + ' girder end', 'gantry', [D((gl, GT0 + GTB * bays, 0), 1, (0, 0, 0), TURN)] + ([D((gl, GT0, 0), 1, (0, 0, 0), TURN)] if False else []))
        for y in (-250., 250.):
            G.bar('Edge', V(0, y, GU0 + 20), V(0, y, GU1 - 20), 26, 'girder vertical')
        G.bar('Edge', V(0, -230, GU1), V(0, 230, GU1), 22, 'girder top batten', side=X); G.bar('Edge', V(0, -230, GU0), V(0, 230, GU0), 22, 'girder bottom batten', side=X)
        # far legs on the wall rail
        G = S.mod(name + ' far legs', 'gantry', [D((gl, 0, 0))])
        for s in (-1, 1):
            G.slab('Mark', (s * 250 - 60, TF - 28, TOP + 30), (s * 250 + 60, TF + 28, TOP + 96), 'end truck')
            G.cyl('HardSteel', V(s * 250, TF - 30, TOP + 48), V(s * 250, TF + 30, TOP + 48), 18, 'truck wheel', n=10)
            G.bar('HardSteel', V(s * 250, TF, TOP + 96), V(s * 250, TF, GU0 - 20), 44, 'far leg')
        G.bar('Edge', V(-228, TF, TOP + 140), V(228, TF, GU0 - 60), 18, 'far leg brace', side=Y); G.bar('Edge', V(228, TF, TOP + 140), V(-228, TF, GU0 - 60), 18, 'far leg brace', side=Y)
        G.bar('Edge', V(-228, TF, TOP + 120), V(228, TF, TOP + 120), 22, 'far leg sill', side=Y)

    # ---- gantry A: near legs, trolley, hook load, cab
    G = S.mod('gantry A near legs', 'gantry', [D((GA, 0, 0))])
    for s in (-1, 1):
        G.slab('Mark', (s * 250 - 70, NEAR - 30, 360), (s * 250 + 70, NEAR + 30, 430), 'end truck')
        G.cyl('HardSteel', V(s * 250, NEAR - 32, 380), V(s * 250, NEAR + 32, 380), 20, 'truck wheel', n=10)
        G.bar('HardSteel', V(s * 250, NEAR, 430), V(s * 250, NEAR, GU0 - 20), 44, 'near leg')
    hs = [430. + (GU0 - 20 - 430.) * q / 5 for q in range(6)]
    for q in range(5):
        a, b = (-228., 228.) if q % 2 == 0 else (228., -228.)
        G.bar('Edge', V(a, NEAR, hs[q] + 20), V(b, NEAR, hs[q + 1] - 20), 18, 'near leg lacing', side=Y)
        G.bar('Edge', V(-228, NEAR, hs[q + 1] - (0 if q < 4 else 30)), V(228, NEAR, hs[q + 1] - (0 if q < 4 else 30)), 20, 'near leg tie', side=Y)
    G.bar('Edge', V(-228, NEAR, 450), V(228, NEAR, 450), 22, 'near leg sill', side=Y)
    for s in (-1, 1):                                                 # knee braces up to the girder
        G.bar('Edge', V(s * 250, NEAR - 22, GU0 - 420), V(s * 250, NEAR - 420, GU0 - 20), 24, 'girder knee', side=X)
        G.bar('Edge', V(s * 250, TF + 22, GU0 - 420), V(s * 250, TF + 420, GU0 - 20), 24, 'girder knee', side=X)
    G = S.mod('gantry A leg ladder rung', 'gantry', [D((GA + 250, NEAR + 30, 480), 93, (0, 0, RUNG))])
    G.cyl('Edge', V(-25, 0, 0), V(25, 0, 0), 1.6, 'rung', n=5, cap=.01)
    G = S.mod('gantry A leg ladder', 'gantry', [D((GA + 250, NEAR + 30, 0))])
    for q in (-25., 25.):
        G.bar('Edge', V(q, 0, 450), V(q, 0, GU0 - 30), 5, 'ladder stile', h=3)
    for u in (900., 1500., 2100., 2700., 3200.):
        G.slab('Edge', (-30, -8, u - 3), (30, 2, u + 3), 'ladder stand-off')

    TT = -150.
    G = S.mod('gantry A trolley and load', 'gantry', [D((GA, TT, 0))])
    G.note = 'a machinery module on four falls, over the open top of the cargo body'
    G.slab('Mark', (-280, -150, GU1 + 44), (280, 150, GU1 + 90), 'trolley frame')
    for l in (-250., 250.):
        for t in (-110., 110.):
            G.cyl('HardSteel', V(l - 14, t, GU1 + 44), V(l + 14, t, GU1 + 44), 14, 'trolley wheel', n=10)
    G.cyl('HardSteel', V(-150, 0, GU1 + 130), V(150, 0, GU1 + 130), 42, 'hoist drum', n=14); G.slab('Primer', (172, -70, GU1 + 90), (270, 70, GU1 + 190), 'hoist motor')
    G.slab('Edge', (-170, -60, GU1 + 90), (-150, 60, GU1 + 180), 'drum bearing'); G.slab('Edge', (150, -60, GU1 + 90), (170, 60, GU1 + 180), 'drum bearing')
    SPU, MT = 2330., 2010.
    for l in (-120., 120.):
        for t in (-80., 80.):
            G.bar('Seal', V(l, t, GU1 + 44), V(l, t, SPU + 30), 5, 'hoist fall', h=5)
    G.slab('Mark', (-160, -100, SPU), (160, -76, SPU + 30), 'spreader beam'); G.slab('Mark', (-160, 76, SPU), (160, 100, SPU + 30), 'spreader beam')
    G.slab('Mark', (-132, -100, SPU + 4), (-108, 100, SPU + 26), 'spreader tie'); G.slab('Mark', (108, -100, SPU + 4), (132, 100, SPU + 26), 'spreader tie')
    for l in (-1, 1):
        for t in (-1, 1):
            G.bar('Seal', V(l * 150, t * 88, SPU), V(l * 138, t * 150, MT), 5, 'sling', h=5)
            G.slab('Mark', (l * 138 - 8, t * 150 - 8, MT - 30), (l * 138 + 8, t * 150 + 8, MT + 6), 'lifting lug')
    G.slab('Primer', (-140, -160, 1720), (140, 160, MT - 20), 'machinery module')
    for l in (-146., 146.):
        for t in (-166., 166.):
            G.bar('Edge', V(l, t, 1700), V(l, t, MT), 12, 'module corner post')
    for u in (1706., MT - 6):
        for t in (-166., 166.):
            G.bar('Edge', V(-146, t, u), V(146, t, u), 12, 'module frame rail')
        for l in (-146., 146.):
            G.bar('Edge', V(l, -166, u), V(l, 166, u), 12, 'module frame rail', side=X)
    G.cyl('Edge', V(-90, 162, 1800), V(-90, 215, 1800), 26, 'module flange stub', n=10); G.cyl('Edge', V(60, 162, 1880), V(60, 205, 1880), 18, 'module flange stub', n=10)
    G.slab('Mark', (-100, 160, 1900), (10, 164, 1950), 'module plate'); G.slab('Seal', (20, 160, 1740), (120, 163, 1840), 'module access door')
    G.cyl('Porcelain', V(-60, -60, MT - 20), V(-60, -60, MT + 20), 44, 'module top dome', n=12, cap=.4)

    G = S.mod('gantry A cab', 'gantry', [D((GA, 0, 0))])
    G.slab('Porcelain', (-110, -1060, 3050), (110, -860, 3250), 'crane cab'); G.slab('Glass', (-100, -859, 3120), (100, -856, 3220), 'cab front glass')
    G.slab('Glass', (-100, -1000, 3046), (100, -880, 3050), 'cab floor glass'); G.slab('Mark', (-112, -1062, 3250), (112, -858, 3262), 'cab roof')
    for l in (-100., 100.):
        for t in (-1040., -880.):
            G.bar('HardSteel', V(l, t, 3262), V(l, t, GU0 - 20), 8, 'cab hanger')
    G.slab('Lamp', (-30, -990, 3243), (30, -960, 3249), 'cab lamp')
    G.slab('HardSteel', (-250, -1050, GU0 - 28), (250, -1030, GU0 - 20), 'cab bearer'); G.slab('HardSteel', (-250, -890, GU0 - 28), (250, -870, GU0 - 20), 'cab bearer')

    # ---- gantry B: only the far legs and five girder bays stand; the near side waits
    G = S.mod('gantry B temporary works', 'gantry', [D((GB, 0, 0))])
    G.note = 'unfinished: open girder end with the chords run out unequal, near leg stubs with capped flanges'
    tip = GT0 + GTB * 5
    for y, z, e in ((-250., GU1, 150.), (250., GU1, 60.), (-250., GU0, 40.), (250., GU0, 110.)):
        G.bar('HardSteel', V(y, tip, z), V(y, tip + e, z), 40, 'chord run-out'); G.slab('Mark', (y - 26, tip + e, z - 26), (y + 26, tip + e + 6, z + 26), 'chord flange')
    for s in (-1, 1):
        G.bar('Edge', V(s * 250, TF + 22, TOP + 160), V(s * 250, -420, GU0 - 20), 30, 'temporary prop', side=X)
        G.slab('Mark', (s * 250 - 70, NEAR - 30, 360), (s * 250 + 70, NEAR + 30, 430), 'end truck')
        G.bar('HardSteel', V(s * 250, NEAR, 430), V(s * 250, NEAR, 1500), 44, 'near leg stub'); G.slab('Mark', (s * 250 - 34, NEAR - 34, 1500), (s * 250 + 34, NEAR + 34, 1512), 'leg flange')
        G.bar('Edge', V(s * 250, NEAR, 1380), V(s * 250 + s * 420, NEAR, 362), 10, 'stub guy', side=Y)
    G.bar('Edge', V(-228, NEAR, 480), V(228, NEAR, 1400), 18, 'stub lacing', side=Y); G.bar('Edge', V(-228, NEAR, 1420), V(228, NEAR, 1420), 20, 'stub tie', side=Y)
    G.bar('Edge', V(-228, NEAR, 450), V(228, NEAR, 450), 22, 'stub sill', side=Y)
    G.slab('Mark', (-40, tip - 200, GU0 - 70), (40, tip - 120, GU0 - 28), 'chain block'); G.slab('HardSteel', (-230, tip - 172, GU0 - 28), (230, tip - 148, GU0 - 20), 'chain block bearer')
    G.bar('Seal', V(0, tip - 160, GU0 - 70), V(0, tip - 160, 2700), 4, 'chain fall', h=4); G.slab('Mark', (-14, tip - 174, 2660), (14, tip - 146, 2700), 'hook block')
    G.bar('HardSteel', V(0, tip - 160, 2660), V(0, tip - 160, 2610), 6, 'hook shank', h=6); G.bar('HardSteel', V(0, tip - 160, 2613), V(0, tip - 130, 2613), 6, 'hook', h=6, side=X)

    # ---- luffing jib on the wall top, bow end
    JL, JT = 3850., (TF + TB) / 2
    G = S.mod('jib crane', 'gantry', [D((JL, JT, TOP))])
    G.slab('HardSteel', (-380, -220, 26), (380, 220, 60), 'crane base frame'); G.cyl('HardSteel', V(0, 0, 60), V(0, 0, 110), 150, 'slew ring', n=18)
    G.slab('Primer', (-60, -60, 110), (60, 60, 900), 'crane tower')
    for u in (300., 500., 700.):
        G.slab('Edge', (-66, -66, u - 6), (66, 66, u + 6), 'tower collar')
    G.slab('Primer', (-420, -130, 900), (160, 130, 1120), 'machinery house'); G.slab('Mark', (-424, -134, 1000), (164, 134, 1030), 'house band')
    G.slab('Seal', (-560, -110, 860), (-420, 110, 1040), 'counterweight'); G.slab('Seal', (-560, -110, 1040), (-430, 110, 1120), 'counterweight')
    G.slab('Glass', (60, 130, 960), (150, 133, 1080), 'crane cab glass'); G.slab('Edge', (-400, -100, 1120), (140, 100, 1128), 'house roof')
    apex = V(-300, 0, 1560)
    for t in (-90., 90.):
        G.bar('HardSteel', V(-380, t, 1128), apex + V(0, t * .2, 0), 16, 'A-frame leg', side=Y); G.bar('HardSteel', V(-60, t, 1128), apex + V(0, t * .2, 0), 16, 'A-frame leg', side=Y)
    G.slab('Mark', apex - V(24, 30, 16), apex + V(24, 30, 16), 'A-frame head')
    foot = V(160, 0, 1010); jd = nrm(V(-.22, .52, .82)); JN, JB = 8, 290.
    F = frame_along(jd, up=X)
    tip = foot + jd * (JN * JB + 40)
    G.slab('Mark', foot - V(30, 60, 30), foot + V(30, 60, 30), 'jib heel pin block')
    for q in (.5, .98):
        p = foot + jd * (JN * JB * q) + F[2] * 70
        G.bar('Seal', apex + V(0, 0, 10), p, 5, 'jib pendant', h=5)
    G.slab('Mark', tip - V(26, 26, 26), tip + V(26, 26, 26), 'jib head sheave'); G.slab('Lamp', tip + V(-8, -8, 26), tip + V(8, 8, 40), 'jib head light')
    G.bar('Seal', tip - Z * 26, tip - Z * 1500, 4, 'hook fall', h=4); G.slab('Mark', tip - Z * 1500 - V(16, 16, 50), tip - Z * 1500 + V(16, 16, 0), 'hook block')
    G.bar('HardSteel', tip - Z * 1550, tip - Z * 1610, 6, 'hook shank', h=6); G.bar('HardSteel', tip - Z * 1607, tip - Z * 1607 + X * 34, 6, 'hook', h=6)
    Gj = S.mod('jib bay', 'gantry', [D(V(JL, JT, TOP) + foot + jd * 20, JN, jd * JB, F)])
    for y, z in ((-45., 0.), (45., 0.), (0., 70.)):
        Gj.bar('HardSteel', V(0, y, z), V(JB, y, z), 12, 'jib chord')
    Gj.bar('Edge', V(JB, -45, 0), V(JB, 45, 0), 8, 'jib batten'); Gj.bar('Edge', V(JB, -45, 0), V(JB, 0, 70), 8, 'jib batten'); Gj.bar('Edge', V(JB, 45, 0), V(JB, 0, 70), 8, 'jib batten')
    Gj.bar('Edge', V(8, -45, 0), V(JB - 8, 45, 0), 7, 'jib lacing'); Gj.bar('Edge', V(8, -45, 0), V(JB - 8, 0, 70), 7, 'jib lacing'); Gj.bar('Edge', V(8, 45, 0), V(JB - 8, 0, 70), 7, 'jib lacing')
    Gj = S.mod('jib heel', 'gantry', [D(V(JL, JT, TOP) + foot + jd * 20, 1, (0, 0, 0), F)])
    Gj.bar('Edge', V(0, -45, 0), V(0, 45, 0), 8, 'jib batten'); Gj.bar('Edge', V(0, -45, 0), V(0, 0, 70), 8, 'jib batten'); Gj.bar('Edge', V(0, 45, 0), V(0, 0, 70), 8, 'jib batten')
    Gj.bar('HardSteel', V(-20, 0, 0), V(0, 0, 35), 60, 'jib heel plate', h=12)


# ================================================================== WORK IN PROGRESS: staging, fittings, walkways
def works():
    # ---- staging along the open side of the cargo body: five lifts, standing on ledgers across the near arms
    SB, S0, NS = 262.5, -1250., 10
    G = S.mod('staging ledger', 'dock', [D()])
    for t in (730., 850.):
        G.slab('HardSteel', (S0 - 20, t - 6, -325), (S0 + SB * NS + 20, t + 6, -305), 'staging sole beam')
    G = S.mod('staging standards', 'dock', [D((S0, 0, 0), NS + 1, (SB, 0, 0))])
    for t in (730., 850.):
        G.cyl('Edge', V(0, t, -305), V(0, t, 1180), 3, 'standard', n=6, cap=.01)
    for u in (150., 350., 550., 750., 950.):
        G.cyl('Edge', V(0, 724, u - 6), V(0, 856, u - 6), 2.4, 'transom', n=5, cap=.01)
    G = S.mod('staging bay', 'dock', [D((S0, 0, 0), NS, (SB, 0, 0))])
    for u in (150., 350., 550., 750., 950.):
        for t in (730., 850.):
            G.cyl('Edge', V(0, t, u - 12), V(SB, t, u - 12), 2.4, 'ledger', n=5, cap=.01)
        G.cyl('Edge', V(0, 853, u + RAIL - 12), V(SB, 853, u + RAIL - 12), 2.4, 'guard rail', n=5, cap=.01)
        G.cyl('Edge', V(0, 853, u + MID - 12), V(SB, 853, u + MID - 12), 2.4, 'guard rail', n=5, cap=.01)
    for u in (350., 750., 950.):
        G.slab('Primer', (2, 734, u - 3), (SB - 2, 846, u + 1), 'staging board'); G.slab('Mark', (2, 846, u + 1), (SB - 2, 849, u + 16), 'toe board')
    G.cyl('Edge', V(4, 853, 150), V(SB - 4, 853, 550), 2.4, 'sway brace', n=5, cap=.01)
    G = S.mod('staging lamp', 'dock', [D((l, 0, 0)) for l in (-725., 587.5)])
    G.slab('Seal', (-16, 835, 1150), (16, 865, 1162), 'lamp hood'); G.slab('Lamp', (-12, 828, 1146), (12, 846, 1150), 'staging work lamp')
    G = S.mod('staging tie to the hull', 'dock', [D((l, 0, 0)) for l in (-875., -125., 625.)])
    G.cyl('Mark', V(0, 646, 838), V(0, 730, 838), 3, 'staging tie', n=5, cap=.01)

    # ---- hull fittings
    G = S.mod('cargo body stringers', 'ship', [D()])
    for k in range(8):
        a, b, m, n = face(k)
        for q in (-.2, .2):
            p = m + (b - a) * q + n * 16
            G.bar('HardSteel', p + X * -2000, p + X * 1750, 10, 'stringer ' + FACE[k], h=14, side=n)
    G = S.mod('engine block fittings', 'ship', [D()])
    for q in range(10):
        G.slab('Seal', (-3360 + q * 46, 651.1, 420), (-3336 + q * 46, 659, 780), 'engine radiator louvre near'); G.slab('Seal', (-3360 + q * 46, -659, 420), (-3336 + q * 46, -651.1, 780), 'engine radiator louvre far')
    G.slab('Edge', (-3380, 650.3, 400), (-2880, 654.6, 800), 'radiator frame near'); G.slab('Edge', (-3380, -654.6, 400), (-2880, -650.3, 800), 'radiator frame far')
    for t, u in ((-340, 360), (340, 360), (-340, 840), (340, 840)):
        for a0 in range(3):
            a = math.radians(90 + 120 * a0); e = V(0, math.cos(a), math.sin(a))
            G.cyl('Edge', V(-3462, t, u) + e * 215, V(-3640, t, u) + e * 172, 7, 'gimbal actuator', n=6)
        G.tube('Mark', V(-3542, t, u), V(-3560, t, u), 156, 'nozzle clamp band', n=28)
    G.slab('Primer', (-3440, -120, 1100.6), (-2700, 120, 1180), 'dorsal equipment trunk'); G.slab('Edge', (-3300, -80, 1180), (-2900, 80, 1196), 'trunk hatch')
    for l in (-3350., -2800.):
        G.cyl('HardSteel', V(l, 0, 1180), V(l, 0, 1250), 24, 'vent stub', n=10)
    G.slab('Mark', (-2420, 652, 180), (-2280, 657, 1020), 'joint datum band')
    G = S.mod('cab fittings', 'ship', [D()])
    for l in (1900., 2560.):
        for a0 in range(4):
            a = math.radians(45 + 90 * a0); e = V(0, math.cos(a), math.sin(a)); c = V(l, 0, AX) + e * (CABR + 14)
            G.box('HardSteel', c, e, X, (22, 22, 14), 'thruster quad block')
            for d in (X, -X, np.cross(X, e), -np.cross(X, e)):
                G.tube('Seal', c + d * 20, c + d * 40, 7, 'thruster nozzle', n=8, rb=13)
    for a0 in (-50., 50., 130., 230.):
        a = math.radians(a0); e = V(0, math.cos(a), math.sin(a))
        for l in (2000., 2200., 2400.):
            G.bar('Edge', V(l, 0, AX) + e * (CABR + 8), V(l + 90, 0, AX) + e * (CABR + 8), 3, 'handhold', h=3, side=e)
    G.cyl('Lamp', V(3350, 0, AX + 228), V(3352, 0, AX + 240), 9, 'bow running light', n=8)
    G.slab('Seal', (2140, -30, AX + CABR - 8), (2260, 30, AX + CABR + 4), 'dorsal hatch'); G.tube('Edge', V(2200, 0, AX + CABR + 4), V(2200, 0, AX + CABR + 10), 46, 'hatch ring', n=12)

    # ---- walkways: rail on the wall top beside the gantry rail, rails along the spine plank, girder walk on gantry A
    G = S.mod('wall top walk', 'dock', [D((SP0, 0, TOP), (int((SP1 - SP0) / BAY)), (BAY, 0, 0))])
    G.slab('Seal', (0, TB + 20, 20), (BAY, TF - 60, 26), 'wall top walk')
    rail_bay(G, V(0, TB + 24, 26), V(BAY, TB + 24, 26), 'wall top', posts=4)
    G = S.mod('spine walk rail', 'dock', [D((SP0, 0, 0), int((SP1 - SP0) / BAY), (BAY, 0, 0))])
    for t in (-60., 60.):
        rail_bay(G, V(20, t, -101), V(BAY - 20, t, -101), 'spine walk', posts=3)
    G = S.mod('gantry A girder walk', 'gantry', [D((GA, GT0, 0), GNB, (0, GTB, 0), TURN)])
    G.slab('Seal', (0, 271, GU1 + 14), (GTB, 330, GU1 + 20), 'girder walk'); rail_bay(G, V(0, 328, GU1 + 20), V(GTB, 328, GU1 + 20), 'girder walk', posts=2)
    G.bar('Edge', V(8, 268, GU1 - 6), V(8, 330, GU1 + 14), 6, 'walk bracket', h=6, side=X)
    G.cyl('Primer', V(0, -276, GU1 + 2), V(GTB, -276, GU1 + 2), 6, 'girder conduit', n=6, cap=.01)
    # ---- grating strips on the apron and cable reels
    G = S.mod('apron grating strip', 'yard', [D((-3290, 0, -317), 44, (50, 0, 0))])
    G.slab('HardSteel', (0, 1205, 0), (8, 1215, 3), 'non-slip strip'); G.slab('HardSteel', (0, 1745, 0), (8, 1800, 3), 'non-slip strip')
    G = S.mod('cable reel', 'yard', [D((l, 2240, -317)) for l in (-1880., -1700.)])
    G.cyl('Seal', V(40, 0, 80), V(100, 0, 80), 50, 'cable on the reel', n=16, cap=.01)
    G.cyl('Mark', V(30, 0, 80), V(40, 0, 80), 80, 'reel flange', n=16, cap=.05); G.cyl('Mark', V(100, 0, 80), V(110, 0, 80), 80, 'reel flange', n=16, cap=.05)
    G.slab('HardSteel', (20, -60, 0), (120, 60, 6), 'reel chocks')
    # ---- welding manipulators on the near rail: one at the open joint, one at the cab shoulder
    G = S.mod('rail manipulator', 'gantry', [D((l, NEAR, 360)) for l in (-2125., 1900.)])
    G.note = 'works on the hull from the lane side: carriage on the near rail, two-link arm, torch at the skin'
    G.slab('Mark', (-60, -40, 0), (60, 40, 50), 'manipulator carriage')
    for l in (-40., 40.):
        G.cyl('HardSteel', V(l, -42, 14), V(l, 42, 14), 14, 'carriage wheel', n=10)
    G.cyl('Primer', V(0, 0, 50), V(0, 0, 120), 36, 'turret', n=14); G.cyl('HardSteel', V(-30, 0, 120), V(30, 0, 120), 26, 'shoulder joint', n=12)
    G.cyl('Porcelain', V(0, 0, 120), V(0, -120, 470), 15, 'upper arm', n=10); G.cyl('HardSteel', V(-24, -120, 470), V(24, -120, 470), 22, 'elbow joint', n=12)
    G.cyl('Porcelain', V(0, -120, 470), V(0, -420, 385), 12, 'forearm', n=10); G.cyl('HardSteel', V(-16, -420, 385), V(16, -420, 385), 16, 'wrist joint', n=10)
    G.slab('Mark', (-14, -462, 366), (14, -420, 398), 'tool head'); G.cyl('Edge', V(0, -462, 380), V(0, -492, 372), 4, 'torch', n=6)
    G.cyl('Seal', V(20, -10, 120), V(20, -112, 452), 4, 'arm hose', n=5); G.cyl('Seal', V(18, -128, 462), V(14, -410, 392), 4, 'arm hose', n=5)
    G.slab('Primer', (-56, 40, 6), (56, 90, 70), 'power pack'); G.slab('Frost', (-20, 90, 40), (-4, 91.5, 52), 'pack status')

    # ---- secondary steel: ring frame stiffeners, boom gussets, treads, walk on the unfinished girder
    G = S.mod('ring frame stiffeners', 'ship', [D((l, 0, 0)) for l in RIBS_MID + RIBS_AFT])
    for k in range(8):
        a, b, m, n = face(k)
        G.bar('Edge', m + n * 8, m + n * 38, 6, 'web stiffener ' + FACE[k], h=40, side=X)
    G = S.mod('gantry B girder walk', 'gantry', [D((GB, GT0, 0), 5, (0, GTB, 0), TURN)])
    G.slab('Seal', (0, 271, GU1 + 14), (GTB, 330, GU1 + 20), 'girder walk'); rail_bay(G, V(0, 328, GU1 + 20), V(GTB, 328, GU1 + 20), 'girder walk', posts=2)
    G.bar('Edge', V(8, 268, GU1 - 6), V(8, 330, GU1 + 14), 6, 'walk bracket', h=6, side=X)
    for name, gl, nbay in (('A', GA, GNB), ('B', GB, 5)):
        G = S.mod('gantry %s walk tread' % name, 'gantry', [D((gl, GT0 + 26, 0), int(nbay * GTB // 52), (0, 52, 0), TURN)])
        G.slab('HardSteel', (0, 264, GU1 + 20), (8, 326, GU1 + 23), 'tread bar')
    G = S.mod('wall top tread', 'dock', [D((SP0 + 25, 0, TOP), 168, (50, 0, 0))])
    G.slab('HardSteel', (0, TB + 28, 26), (8, TF - 62, 29), 'tread bar')
    G = S.mod('saddle packing', 'dock', [D((l, 0, 0)) for l in SADDLES])
    for t in (-196., -120., 120., 196.):
        G.slab('Porcelain', (-70, t - 14, 62), (-50, t + 14, 96), 'hardwood packing'); G.slab('Porcelain', (50, t - 14, 62), (70, t + 14, 96), 'hardwood packing')

ship(); dock(); apron(); support(); gantries(); works()

HEAD = '''// ZG-K01-FIRSTHAUL-DAWN-11  dawnDrydock: the oblique repair dock left of the Haven departure lane and the civil barge
// half assembled in it. Author piece, generated by source/dawn_build.py; edit the script, not this file.
// Haven port frame, centimetres: +X out of the hangar, +Y ship right, +Z up. Static dress only: no component, no
// collision, no motion, no text. Insert before relayEquipment(); it uses WFBerth::Metal and the nine slots and nothing else.
// Seat face for the port side: flat, X = 12400, centre (12400,-8600,0), 1800 x 1400 with 200 corners.
'''

if __name__ == '__main__':
    text = K.emit(S, 'dawnDrydock', HEAD)
    with open(os.path.join(OUT, 'dawn.inl'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    items = S.items(); tri = sum(K.tris(it['polys']) for it in items)
    P = np.concatenate([p for it in items for _, p in it['polys']])
    print('dawn.inl %d bytes, %d lines; %d modules, %d table rows, %d placed parts, %d triangles' % (len(text.encode()), text.count('\n'), len(S.mods), sum(len(m.rows) for m in S.mods), len(items), tri))
    by = {}
    for it in items:
        by[it['layer']] = by.get(it['layer'], 0) + K.tris(it['polys'])
    print(by, 'bounds m', np.round(P.min(0) / 100, 1), np.round(P.max(0) / 100, 1))
