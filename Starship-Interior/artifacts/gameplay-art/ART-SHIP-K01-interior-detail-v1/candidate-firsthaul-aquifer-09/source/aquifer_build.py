# ZG-K01-FIRSTHAUL-AQUIFER-09 (Claude): W02 Meadow cultivation works. Everything below is written in SITE METRES
# (aquifer_site.py: x hangar -> drums, y along the drum axes with +y facing arriving traffic, z up); the emitter
# converts to the frame drum() uses, UE(x, y, z) = site(y, x, z) * 100.
# Run:  python -B -X utf8 aquifer_build.py     -> ../glasshouse.inl, ../manifest.json
# Nothing here reads or writes the main project.
import json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import aquifer_kit as K
import aquifer_site as S

X, Y, Z = np.eye(3)
V = lambda *a: np.array(a, float)
U = lambda p: np.array([p[1], p[0], p[2]], float) * 100.
Ud = lambda v: np.array([v[1], v[0], v[2]], float)
DOOR, RAIL, RUNG = (.9, 2.0), 1.1, .3
PHI0 = 155.                                   # strongback generator: 25 degrees above the hub-side generator, clear of the P1 spokes
ARMS = {('A', 1): (200, 270, 340), ('A', -1): (215, 325), ('B', 1): (150, 210, 270), ('B', -1): (165, 255)}
FIN_T = {'A': (-94., -45.), 'B': (-61.5, -25.)}; FIN_OUT = {'A': 34., 'B': 24.}; FIN_PHI = (112., 248.)
RING_R, RING_Z, BOOM_Z = 22., -78., -74.4
rad = lambda p: V(math.cos(math.radians(p)), 0, math.sin(math.radians(p)))
tan = lambda p: V(-math.sin(math.radians(p)), 0, math.cos(math.radians(p)))


def cyl(d, t, rho, phi):
    return d['c'] + rad(phi) * rho + Y * t


def hub_r(z0, z1=None):
    z1 = z0 if z1 is None else z1
    return max(r for t0, t1, r in dict(S.solids())['Hub'][3] if t0 <= z1 and t1 >= z0)


class Maker:
    def __init__(self):
        self.fn = K.Fn('aquifer')

    def g(self, name):
        self.fn.group = name

    def box(self, slot, lo, hi, tag):
        lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float); d = (hi - lo) / 2
        self.fn.box(slot, U((lo + hi) / 2), K.Z, K.X, (d[1] * 100, d[0] * 100, d[2] * 100), tag)

    def obox(self, slot, c, run, side, half, tag, ends=True):
        self.fn.box(slot, U(c), Ud(K.nrm(run)), Ud(side), tuple(q * 100 for q in half), tag, ends)

    def bar(self, slot, a, b, w, tag, h=None, side=None, ends=False):
        self.fn.bar(slot, U(a), U(b), w * 100, tag, None if h is None else h * 100, None if side is None else Ud(side), ends)

    def tube(self, slot, a, b, r, tag, n=8, rb=None):
        self.fn.tube(slot, U(a), U(b), r * 100, tag, n, None if rb is None else rb * 100)

    def vessel(self, slot, a, b, r, tag, n=12, dish=.3, head=None):
        a, b = np.asarray(a, float), np.asarray(b, float); ax = K.nrm(b - a); h = head or slot
        self.tube(slot, a, b, r, tag, n)
        for p, sg in ((a, -1), (b, 1)):
            q = p + ax * sg * r * dish
            self.tube(h, p, q, r, tag + ' head', n, rb=r * .45); self.tube(h, q, q + ax * sg * .02, r * .45, tag + ' head', n, rb=.01)

    def collar(self, slot, a, b, r0, r1, tag, n=8):
        """raised band r1 on a pipe r0 between a and b, closed by two short cones"""
        a, b = np.asarray(a, float), np.asarray(b, float); ax = K.nrm(b - a); k = min(.12, np.linalg.norm(b - a) * .2)
        self.tube(slot, a, a + ax * k, r0, tag, n, rb=r1); self.tube(slot, a + ax * k, b - ax * k, r1, tag, n); self.tube(slot, b - ax * k, b, r1, tag, n, rb=r0)

    def pipe(self, slot, pts, r, tag, n=8, fit='Edge', flange=0., fk=1.3):
        pts = [np.asarray(p, float) for p in pts]
        for a, b in zip(pts, pts[1:]):
            self.tube(slot, a, b, r, tag, n); L = np.linalg.norm(b - a); ax = (b - a) / L
            for j in range(1, int(L // flange) + 1 if flange else 1):
                c = a + ax * (L * j / (int(L // flange) + 1)); self.collar(fit, c - ax * .22, c + ax * .22, r, r * 1.4, tag + ' flange', n)
        for p in pts[1:-1]:
            self.box(fit, p - r * fk, p + r * fk, tag + ' fitting')

    def cap(self, slot, p, ax, r, tag, n=8):
        p, ax = np.asarray(p, float), K.nrm(ax); self.tube(slot, p, p + ax * r * .5, r, tag, n, rb=.01)

    def pad(self, slot, P, u, v, nn, W, H, top, tag, z0=-.03, cut=0., lip=0.):
        self.fn.pad(slot, (U(P), Ud(K.nrm(u)), Ud(K.nrm(v)), Ud(K.nrm(nn))), 0, 0, W * 100, H * 100, z0 * 100, top * 100, tag, cut * 100, lip * 100)

    def truss(self, a, b, offs, side, cs, ls, nb, tag, faces=None, slot='HardSteel', lslot=None):
        a, b = np.asarray(a, float), np.asarray(b, float); ax = K.nrm(b - a); u = K.nrm(np.asarray(side, float) - np.dot(side, ax) * ax); v = np.cross(ax, u)
        P = lambda k, t: a + (b - a) * t + u * offs[k][0] + v * offs[k][1]
        m = len(offs); faces = faces or [(k, (k + 1) % m) for k in range(m)]
        for k in range(m):
            self.bar(slot, P(k, 0) - ax * cs / 2, P(k, 1) + ax * cs / 2, cs, tag + ' chord', side=u, ends=True)
        for i in range(nb + 1):
            for f, (p, q) in enumerate(faces):                 # alternate faces a little slimmer: no two tie faces share a plane at the corners
                self.bar(lslot or slot, P(p, i / nb), P(q, i / nb), ls * (1., .86)[f % 2], tag + ' tie')
        for i in range(nb):
            for f, (p, q) in enumerate(faces):
                t0, t1 = (i / nb, (i + 1) / nb) if (i + f) % 2 == 0 else ((i + 1) / nb, i / nb)
                self.bar(lslot or slot, P(p, t0), P(q, t1), ls, tag + ' lacing')
        return P

    def hoop(self, slot, d, t, w, r0, r1, p0, p1, step, tag):
        for i in range(int(round((p1 - p0) / step))):
            ph = p0 + (i + .5) * step
            self.obox(slot, cyl(d, t, (r0 + r1) / 2, ph), tan(ph), rad(ph), ((r1 - r0) / 2, w / 2, r1 * math.tan(math.radians(step / 2)) + .03), tag)

    def rail(self, pts, up, tag, post=.07, h=RAIL):
        """handrail: a post at every point, a top rail h above the deck line"""
        pts = [np.asarray(p, float) for p in pts]; up = K.nrm(up)
        for p in pts:
            self.bar('Edge', p, p + up * h, post, tag + ' post')
        for a, b in zip(pts, pts[1:]):
            self.bar('Edge', a + up * (h - .05), b + up * (h - .05), post * .8, tag)


def strongback_c2(k):
    d = S.DRUMS[k]; return d['c'] + rad(PHI0) * (d['R'] + 12.4)


def drum_works(m, k):
    d = S.DRUMS[k]; R, hl, C = d['R'], d['hl'], d['c']; pitch = hl / 7.2; r0, t0 = rad(PHI0), tan(PHI0)
    # ---- girdles at the two frames the P1 spokes land on, cradle arcs under the strongback
    m.g(k + ': girdles and cradles')
    for e in (-1, 1):
        m.hoop('HardSteel', d, e * 45., 5.0, R - .15, R + 4.2, 0, 360, 15, 'girdle hoop')
        m.hoop('Edge', d, e * 45., 1.6, R + 4.15, R + 4.6, 0, 360, 15, 'girdle cap strip')
    stations = [j * pitch for j in (-5, -3, -1, 1, 3, 5) if abs(abs(j * pitch) - 45) > 6]
    for t in stations:
        m.hoop('Primer', d, t, 3.0, R - .1, R + 2.0, PHI0 - 40, PHI0 + 40, 10, 'cradle arc')
    # ---- strongback: three-chord girder, 9 m deep, along the barrel on the generator PHI0
    m.g(k + ': strongback')
    a, b = C + r0 * (R + 3.4) - Y * 7 * pitch, C + r0 * (R + 3.4) + Y * 7 * pitch
    m.truss(a, b, [(4., 0), (-4., 0), (0, 9.)], t0, 1.6, .8, 14, 'strongback')
    for t in stations:
        for s in (-1, 1):
            p = C + Y * t + t0 * s * 4.; m.bar('Primer', p + r0 * (R + 1.6), p + r0 * (R + 3.5), 1.2, 'cradle leg', side=Y)
    for e in (-1, 1):
        for s in (-1, 1):
            p = C + Y * e * (hl - 2) + t0 * s * 4.; m.obox('Primer', p + r0 * (R + 2.9), r0, Y, (1.2, .9, 1.2), 'end bracket')
    # ---- supply and return headers in the girder, a branch into every cradle
    m.g(k + ': headers')
    for s, r, tag in ((1, .9, 'supply header'), (-1, .8, 'return header')):
        p = C + r0 * (R + 7.) + t0 * s * 1.6
        m.pipe('Porcelain' if s > 0 else 'Edge', [p - Y * 6 * pitch, p + Y * 6 * pitch], r, tag, flange=2 * pitch, n=10)
        for e in (-1, 1):
            m.cap('Porcelain' if s > 0 else 'Edge', p + Y * e * 6 * pitch, Y * e, r, tag + ' end', n=10)
    for i in range(1, 14):
        p = C + r0 * (R + 5.95) + Y * (i - 7) * pitch; m.bar('HardSteel', p - t0 * 2.9, p + t0 * 2.9, .5, 'pipe bearer', side=Y)
    for t in stations:
        p = C + Y * (t + 1.0) + t0 * 1.6
        m.tube('Porcelain', p + r0 * (R + 7.), p + r0 * (R + 1.2), .4, 'branch into the cradle', n=6)
        m.obox('Edge', p + r0 * (R + 5.), r0, Y, (.6, .6, .7), 'branch valve')
    # ---- pylons: a stay above and below each P1 spoke, a kingpost through the three
    m.g(k + ': pylons')
    for e in (-1, 1):
        mid = []
        for s in (-1, 1):
            ph = 180 - s * 38; z = C[2] + s * 32; az = math.radians(35.) * e; hr = hub_r(z - 2.4, z + 2.4)
            hd = V(math.cos(az), math.sin(az), 0); lug = S.HUB + hd * (hr + .8) + Z * z
            m.obox('Edge', lug, Z, hd, (1.8, 2.0, 2.4), 'hub lug')
            g_ = cyl(d, e * 45., R + 5.0, ph); m.obox('Edge', g_, Y, rad(ph), (1.2, 2.0, 2.0), 'girdle lug')
            m.bar('HardSteel', lug, g_, 2.6, 'stay', ends=True); mid.append((lug + g_) / 2)
        m.bar('HardSteel', mid[0], mid[1], 1.6, 'kingpost', ends=True)
        m.obox('Edge', (mid[0] + mid[1]) / 2, Z, X, (2.4, 2.4, 2.6), 'kingpost clamp on the spoke')
        m.obox('Edge', cyl(d, e * 45., R + 2.6, 180.), Y, rad(180.), (1.8, 3.0, 2.6), 'spoke socket')
    # ---- radiator fins on the back half of the barrel
    m.g(k + ': radiators')
    lo, hi = FIN_T[k]; tl = lo + 1.2 if k == 'A' else hi - 1.2; out = R + FIN_OUT[k]
    for ph in FIN_PHI:
        for t in ((lo, hi) if k == 'A' else (lo, -45., hi)):
            m.obox('Primer', cyl(d, t, R + .4, ph), Y, rad(ph), (.7, .8, .8), 'fin shoe')
            m.bar('HardSteel', cyl(d, t, R + .5, ph), cyl(d, t, out + .6, ph), 1.0, 'fin boom', side=Y, ends=True)
        m.bar('HardSteel', cyl(d, lo, out + .2, ph), cyl(d, hi, out + .2, ph), .7, 'fin tip bar', side=rad(ph))
        m.tube('Porcelain', cyl(d, lo, R + 5.0, ph), cyl(d, hi, R + 5.0, ph), .5, 'fin root pipe'); n3 = 4; L = (hi - lo - 1.2) / n3
        for i in range(n3):
            tc = lo + .6 + L * (i + .5)
            m.obox('Porcelain', cyl(d, tc, (R + 5.4 + out) / 2, ph), Y, rad(ph), ((out - R - 5.4) / 2, .14, L / 2 - .3), 'fin panel')
            if i:
                m.bar('HardSteel', cyl(d, tc - L / 2, R + 5.0, ph), cyl(d, tc - L / 2, out + .2, ph), .4, 'fin rib', side=Y)
    # thermal loop: along the girder, down between the chords, round the hull to both fin roots
    pl = lambda t, rho, ph: cyl(d, t, rho, ph)
    m.pipe('Edge', [pl(2.8, R + 9.5, PHI0), pl(tl, R + 9.5, PHI0), pl(tl, R + 1.5, PHI0)], .5, 'thermal loop', fk=1.4)
    for ph_end in FIN_PHI:
        n = int(round(abs(ph_end - PHI0) / 6.)); ps = [PHI0 + (ph_end - PHI0) * i / n for i in range(n + 1)]
        for p, q in zip(ps, ps[1:]):
            m.tube('Edge', pl(tl, R + 1.5, p), pl(tl, R + 1.5, q), .5, 'thermal loop round the hull')
        for p in ps[1::2]:
            m.obox('Primer', pl(tl, R + .5, p), tan(p), rad(p), (.62, .6, .6), 'loop saddle')
        m.tube('Edge', pl(tl, R + 1.5, ph_end), pl(tl, R + 5.0, ph_end), .5, 'thermal loop riser')
        m.box('Edge', pl(tl, R + 1.5, ph_end) - .72, pl(tl, R + 1.5, ph_end) + .72, 'thermal loop fitting')
    m.box('Edge', pl(tl, R + 1.5, PHI0) - .74, pl(tl, R + 1.5, PHI0) + .74, 'thermal loop fitting')


def head(m, k, e):
    d = S.DRUMS[k]; R, hl = d['R'], d['hl']; front = e > 0; ax = Y * e
    P = lambda t, rho=0., phi=0.: cyl(d, e * t, rho, phi)
    L, r = (18., 8.) if front else (10., 6.5); t1 = hl + 16.; t2 = t1 + L
    m.g('%s: %s end works' % (k, 'front' if front else 'rear'))
    m.tube('HardSteel', P(hl + 10.6), P(t1 - .8), 6., 'head collar', n=16); m.tube('HardSteel', P(t1 - .8), P(t1), 6., 'head collar flare', n=16, rb=r)
    m.tube('Edge', P(t1), P(t2), r, 'lock module' if front else 'service spindle', n=16)
    for f in ((.22, .78) if front else (.5,)):
        c = t1 + L * f; m.collar('HardSteel', P(c - .6), P(c + .6), r, r + .2, 'module band', n=16)
    m.tube('Edge', P(t2), P(t2 + 3.), r, 'module nose', n=16, rb=4.2); m.tube('HardSteel', P(t2 + 3.), P(t2 + 3.8), 4.2, 'docking ring', n=16)
    m.tube('Seal', P(t2 + 3.8), P(t2 + 3.82), 4.2, 'docking hatch', n=16, rb=.01)
    for ph in (45, 135, 225, 315):
        m.pad('Frost', P(t2 + 3.8, 2.9, ph), tan(ph), rad(ph), ax, .6, .25, .05, 'docking light')
    if front:
        m.pad('Seal', P(t1 + L * .5, r, 180.), Y, tan(180.), rad(180.), DOOR[1], DOOR[0], .07, 'module hatch', cut=.12)
        m.pad('Lamp', P(t1 + L * .5 + 1.5, r, 180.), Y, tan(180.), rad(180.), .3, .5, .06, 'hatch lamp')
    for ph in ARMS[(k, e)]:
        a = P(t1 + L * .55, r - 1.9, ph); b = P(hl + 4.6, R - 2.6, ph)
        m.truss(a, b, [(0, 2.2), (0, -2.2)], tan(ph), .7, .4, 8, 'gangway arm', faces=[(0, 1)])
        m.tube('Edge', a, b, 1.5, 'gangway tube', n=10)
        m.obox('Edge', b, ax, rad(ph), (2.0, 2.2, 1.8), 'rim hatch box')
        m.pad('Seal', b + rad(ph) * 2.0, tan(ph), ax, rad(ph), DOOR[0], DOOR[1], .07, 'rim hatch door', cut=.1)
        m.pad('Lamp', b + rad(ph) * 2.0 + tan(ph) * 1.05, tan(ph), ax, rad(ph), .28, .5, .06, 'hatch lamp')
        m.bar('Primer', P(hl + 4.6, R - .7, ph), P(hl + 2.6, R + 2.1, ph), .8, 'step to the gallery', h=.16, side=tan(ph), ends=True)
    g0, g1 = min(ARMS[(k, e)]) - 5., max(ARMS[(k, e)]) + 5.
    m.hoop('Primer', d, e * (hl + 2.0), 2.0, R + 1.95, R + 2.12, g0, g1, 5, 'gallery deck')
    n = int(round((g1 - g0) / 5.)); ps = [g0 + (g1 - g0) * i / n for i in range(n + 1)]
    for p in ps:
        m.bar('Edge', P(hl + 2.95, R + 2.1, p), P(hl + 2.95, R + 2.12 + RAIL, p), .07, 'gallery rail post')
    for p, q in zip(ps, ps[1:]):
        m.bar('Edge', P(hl + 2.95, R + 2.07 + RAIL, p), P(hl + 2.95, R + 2.07 + RAIL, q), .056, 'gallery rail')


def hub_works(m):
    zb = {k: float(strongback_c2(k)[2]) for k in 'AB'}; xe = {k: float(strongback_c2(k)[0]) for k in 'AB'}
    RS = {'supply': (V(178.6, 12.6), 1.2, 'Porcelain'), 'return': (V(178.4, 15.3), .9, 'Edge'), 'loop a': (V(178.0, 17.2), .45, 'Edge'), 'loop b': (V(178.0, 18.3), .45, 'Edge')}
    at = lambda q, z, dx=0.: V(q[0] + dx, q[1], z)
    # ---- riser on the hub face that looks at the drums
    m.g('hub: riser')
    q, r, sl = RS['supply']; m.pipe(sl, [at(q, -69.9), at(q, 28.), at(q, 28., 4.5), at(q, 46., 4.5), at(q, 46.), at(q, zb['A'])], r, 'supply riser', flange=14., n=12)
    q, r, sl = RS['return']; m.pipe(sl, [at(q, -69.9), at(q, 56.), at(q, 56., 4.), at(q, 70., 4.), at(q, 70.), at(q, zb['A'])], r, 'return riser', flange=17., n=12)
    for nm in ('loop a', 'loop b'):
        q, r, sl = RS[nm]; m.pipe(sl, [at(q, zb['B'] - 2.2), at(q, zb['A'] - 2.2)], r, 'thermal riser', n=8)
    for z in [z for z in np.arange(-64., 118., 11.) if min(abs(z - zb['A']), abs(z - zb['B'])) > 5.2]:
        x0 = 165 + math.sqrt(hub_r(z - .3, z + .3) ** 2 - 16.) - .25
        m.box('HardSteel', V(x0, 11.0, z - .25), V(180.0, 19.0, z + .25), 'riser bracket')
    # ---- the two pipe bridges, their vessels and valve decks
    for k in 'AB':
        m.g('hub: bridge ' + k); z = zb[k]; d = S.DRUMS[k]; top = z + 3.7
        offs = [(4.5, 3.2), (-4.5, 3.2), (-4.5, -3.2), (4.5, -3.2)]
        m.truss(V(181., 15, z), V(xe[k], 15, z), offs, Y, 1.0, .5, 6 if k == 'A' else 5, 'bridge')
        for sy, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
            m.bar('HardSteel', V(172.4, 15 + sy * 4.5, z + sz * 3.2), V(180.6, 15 + sy * 4.5, z + sz * 3.2), .96, 'riser gate stub', ends=True)
        m.box('Edge', V(165 + math.sqrt(81 - 27.) - .3, 9.8, z - 4.4), V(174.9, 20.2, z + 4.4), 'bridge end plate')
        hs = d['c'] + rad(PHI0) * (d['R'] + 7.)
        for nm, lat, rr in (('supply', 1.6, .9), ('return', -1.6, .8)):
            q, r, sl = RS[nm]; hp = hs + tan(PHI0) * lat
            m.pipe(sl, [V(q[0], q[1], z), V(xe[k] - 4., q[1], z), V(hp[0], q[1], hp[2])], rr, nm + ' on the bridge', flange=12., n=10)
            m.box('Edge', V(q[0], q[1], z) - r * 1.3, V(q[0], q[1], z) + r * 1.3, nm + ' tee')
            m.box('Edge', V(hp[0], q[1], hp[2]) - rr * 1.45, V(hp[0], q[1], hp[2]) + rr * 1.45, nm + ' header tee')
        for nm in ('loop a', 'loop b'):
            q, r, sl = RS[nm]; m.pipe(sl, [V(q[0], q[1], z - 2.2), V(xe[k] - 1.6, q[1], z - 2.2)], r, 'thermal line on the bridge', n=8)
            e_ = .62 if nm == 'loop a' else .52; m.box('Edge', V(q[0], q[1], z - 2.2) - e_, V(q[0], q[1], z - 2.2) + e_, 'thermal elbow')
        m.box('Porcelain', V(xe[k] - 3.2, 16.5, z - 2.95), V(xe[k] - 1.0, 19.0, z - 1.45), 'thermal manifold')
        m.tube('Edge', V(xe[k] - 2., 17.8, z - 2.2), cyl(d, 2.8, d['R'] + 9.5, PHI0), .5, 'thermal loop')
        m.box('Edge', cyl(d, 2.8, d['R'] + 9.5, PHI0) - .76, cyl(d, 2.8, d['R'] + 9.5, PHI0) + .76, 'thermal loop fitting')
        # walkway along the bridge top, the side that faces arriving traffic
        m.box('Primer', V(175.2, 18.3, top), V(xe[k] - .6, 20.3, top + .12), 'bridge walk')
        m.rail([V(x, 20.25, top + .12) for x in np.linspace(175.3, xe[k] - .7, 15)], Z, 'bridge walk rail')
        if k == 'A':
            for x in (193.5, 205.):
                m.vessel('Edge', V(x, 15, top - .4), V(x, 15, top + 29.), 5., 'buffer silo', n=18, head='HardSteel')
                for zz in (6., 14., 22.):
                    m.collar('HardSteel', V(x, 15, top + zz - .4), V(x, 15, top + zz + .4), 5., 5.2, 'silo stiffener', n=18)
                m.tube('Primer', V(x, 15, top - .4), V(x, 15, top + 1.6), 5.16, 'silo skirt', n=18)
                m.tube('Porcelain', V(x, 12.6, z), V(x, 13.6, top + .3), .5, 'silo outlet')
            m.box('Primer', V(191.5, 14.1, top + 30.55), V(207., 15.9, top + 30.7), 'silo top walk')
            for y in (14.15, 15.85):
                m.rail([V(x, y, top + 30.7) for x in np.linspace(191.6, 206.9, 9)], Z, 'silo top rail')
            for sx in (-.25, .25):
                m.bar('Edge', V(193.5 + sx, 20.12, top + .2), V(193.5 + sx, 20.12, top + 30.6), .07, 'silo ladder stringer')
            for i in range(int(30.2 / RUNG)):
                m.bar('Edge', V(193.25, 20.12, top + .4 + i * RUNG), V(193.75, 20.12, top + .4 + i * RUNG), .035, 'silo ladder rung')
            for zz in (1.5, 8.5, 15.5, 22.5, 28.6):
                m.bar('Edge', V(193.5, 19.9, top + zz), V(193.5, 20.2, top + zz), .62, 'ladder stand-off', h=.08, side=X, ends=True)
            m.bar('Edge', V(193.5, 15.9, top + 30.62), V(193.5, 20.15, top + 30.62), .6, 'ladder head landing', h=.1, side=X, ends=True)
            m.box('Primer', V(181.3, 9.6, top), V(187.7, 18.3, top + .12), 'valve deck')
            m.box('Edge', V(182., 11.4, top + .12), V(186.2, 17., top + 3.0), 'valve house'); m.box('HardSteel', V(181.8, 11.2, top + 3.0), V(186.4, 17.2, top + 3.25), 'valve house roof')
            m.pad('Seal', V(184.1, 17., top + .16 + DOOR[1] / 2), X, Z, Y, DOOR[0], DOOR[1], .07, 'valve house door', cut=.08)
            m.pad('Lamp', V(184.1, 17., top + 2.6), X, Z, Y, .7, .16, .06, 'door lamp')
            m.rail([V(x, 9.65, top + .12) for x in np.linspace(181.4, 187.6, 5)], Z, 'valve deck rail')
        else:
            zc = z - 3.7 - 4.4
            m.vessel('Edge', V(184., 15, zc), V(202., 15, zc), 4.2, 'condensate receiver', n=16, head='HardSteel')
            for x in (187.5, 198.5):
                m.collar('Primer', V(x - .5, 15, zc), V(x + .5, 15, zc), 4.2, 4.4, 'receiver strap', n=16)
                for sy in (-1, 1):
                    m.bar('HardSteel', V(x, 15 + sy * 4.5, z - 3.2), V(x, 15 + sy * 2.4, zc), .7, 'receiver hanger', ends=True)
            m.tube('Edge', V(193., 15.3, z), V(193., 15.3, zc + 3.8), .5, 'receiver inlet')
            m.box('Primer', V(182., 9.6, top), V(191., 18.3, top + .12), 'valve deck')
            for y in (12.2, 15.6):
                m.vessel('Porcelain', V(183.8, y, top + 1.35), V(188.8, y, top + 1.35), 1.1, 'transfer pump', n=10, head='HardSteel')
                m.box('HardSteel', V(184.6, y - .9, top + .12), V(188., y + .9, top + .5), 'pump skid')
            m.rail([V(x, 9.65, top + .12) for x in np.linspace(182.1, 190.9, 6)], Z, 'valve deck rail')
            m.box('Edge', V(189.2, 16.4, top + .12), V(190.6, 17.8, top + 2.3), 'control cabinet')
            m.pad('Seal', V(189.2, 17.1, top + .16 + 1.0), Y, Z, -X, DOOR[0], DOOR[1], .06, 'cabinet door', cut=.06)
            m.pad('Lamp', V(189.9, 17.8, top + 2.0), X, Z, Y, .5, .14, .05, 'door lamp')
    # ---- outer column between the two bridge ends: with the hub and the bridges it closes a portal
    m.g('hub: outer column')
    a, b = V(xe['B'], 15, zb['B'] + 3.9), V(xe['A'], 15, zb['A'] - 3.9)
    m.truss(a, b, [(2.6, 1.5), (-2.6, 1.5), (0, -3.)], Y, .9, .45, 20, 'column')
    m.box('Edge', V(xe['B'] - 4.6, 9.4, zb['B'] + 3.35), V(xe['B'] + 2.4, 20.6, zb['B'] + 4.3), 'column node plate')
    m.box('Edge', V(xe['A'] - 2.6, 9.4, zb['A'] - 4.3), V(xe['A'] + 4.6, 20.6, zb['A'] - 3.35), 'column node plate')
    # ---- water works at the tank cluster
    m.g('water: pump house')
    m.box('Edge', V(172.6, 10.4, -76.6), V(184., 19.6, -69.8), 'pump house'); m.box('HardSteel', V(172.8, 10.1, -69.8), V(184.3, 19.9, -69.3), 'pump house roof')
    m.pad('Seal', V(181.4, 19.6, -76.6 + .2 + DOOR[1] / 2), X, Z, Y, DOOR[0], DOOR[1], .07, 'pump house door', cut=.08)
    m.pad('Lamp', V(181.4, 19.6, -73.9), X, Z, Y, .7, .16, .06, 'door lamp'); m.pad('Frost', V(177.6, 19.6, -73.6), X, Z, Y, 1.6, .6, .05, 'pump house window', cut=.1)
    m.box('Primer', V(175.4, 19.6, -76.55), V(185., 21.4, -76.4), 'pump house walk')
    m.rail([V(x, 21.35, -76.4) for x in np.linspace(175.5, 184.9, 7)], Z, 'pump house rail'); m.rail([V(184.95, y, -76.4) for y in (19.7, 21.2)], Z, 'pump house rail')
    for sy in (-1, 1):
        m.bar('HardSteel', V(182.5, 15 + sy * 3.6, -76.2), V(172.2, 15 + sy * 3.6, -84.5), .8, 'pump house knee brace', ends=True)
    m.g('water: ring main')
    az = []
    for i in range(5):
        a0 = 1.25 * i; a1 = 1.25 * (i + 1) if i < 4 else 2 * math.pi
        az += [a0, a0 + (a1 - a0) / 3, a0 + 2 * (a1 - a0) / 3]
    rp = lambda a_, r_=RING_R, z_=RING_Z: S.HUB + V(math.cos(a_) * r_, math.sin(a_) * r_, z_)
    for i in range(15):
        m.tube('Porcelain', rp(az[i]), rp(az[(i + 1) % 15]), 1., 'ring main', n=10); tee = i % 3 == 0 or i == 4
        m.box('Edge', rp(az[i]) - (1.45 if tee else 1.3), rp(az[i]) + (1.45 if tee else 1.3), 'ring main tee' if tee else 'ring main elbow')
        a_, b_ = rp(az[i]), rp(az[(i + 1) % 15]); c_ = (a_ + b_) / 2; ax_ = K.nrm(b_ - a_); m.collar('Edge', c_ - ax_ * .3, c_ + ax_ * .3, 1., 1.3, 'ring main flange', n=10)
    for i, (c, a_) in enumerate(S.TANKS):
        m.tube('Porcelain', rp(a_), V(c[0], c[1], c[2] + 11.7), .6, 'tank drop'); m.collar('Edge', V(c[0], c[1], c[2] + 12.0), V(c[0], c[1], c[2] + 12.8), .6, 1., 'tank valve')
        m.bar('HardSteel', rp(a_, 8.6), rp(a_, RING_R), .8, 'ring tie', ends=True)
    m.pipe('Porcelain', [rp(0.), V(183., 15, -75.4)], .7, 'suction line')
    # ---- upstream: the fill boom a tanker couples to, pointing at arriving traffic
    m.g('water: fill boom')
    ba = az[4]; bd = V(math.cos(ba), math.sin(ba), 0); bp = lambda r_, z_=BOOM_Z: S.HUB + bd * r_ + Z * z_
    m.truss(bp(8.5), bp(62.), [(2., 2.), (-2., 2.), (-2., -2.), (2., -2.)], Z, .6, .35, 10, 'fill boom')
    m.pipe('Porcelain', [rp(ba), bp(26.5), bp(62.5)], .7, 'fill line', flange=11.)
    m.obox('Edge', bp(64.2), bd, Z, (2.1, 2.1, 2.3), 'fill head')
    for dr in (bd, -Z):
        p = bp(64.2) + dr * 2.0; m.tube('Porcelain', p, p + dr * 2., .8, 'fill coupling', n=10); m.collar('Edge', p + dr * 1.3, p + dr * 2., .8, 1.1, 'coupling flange', n=10)
        m.cap('Seal', p + dr * 2., dr, .8, 'coupling cap', n=10)
    m.pad('Lamp', bp(64.2) + Z * 2.1, bd, np.cross(Z, bd), Z, .7, .7, .3, 'fill beacon', cut=.18)
    m.obox('Primer', bp(55.5, BOOM_Z + 2.38), bd, Z, (.08, 1.9, 5.5), 'fill deck')
    side = np.cross(Z, bd)
    for s in (-1, 1):
        m.rail([bp(r_, BOOM_Z + 2.46) + side * s * 1.85 for r_ in np.linspace(50.1, 60.9, 7)], Z, 'fill deck rail')

def build():
    m = Maker()
    for k in 'AB':
        drum_works(m, k)
        for e in (1, -1):
            head(m, k, e)
    hub_works(m)
    return m.fn


HEAD = '''// ZG-K01-FIRSTHAUL-AQUIFER-09: W02 Meadow cultivation works (author: Claude desktop Code).
// Insert after struct OrbitPier. One function, static void aquifer(Metal& M); it defines nothing else and
// calls only Batch::quad, Metal::place and Metal::pad. It does not use OrbitPier.
// Frame: the one drum() uses, Port(meadow)-relative UE centimetres, UE(x,y,z)=site(y,x,z)*100.
// Slots are the nine of plant(): mount it with that Fin palette. drum() is kept as it is; nothing is removed.
// Generated by source/aquifer_build.py from the P1 site coordinates; edit there, not here.
'''


def text(fn):
    return HEAD + K.emit(fn)


def manifest(fn):
    g = {}
    for it in fn.items:
        e = g.setdefault(it['group'], {'parts': 0, 'triangles': 0}); e['parts'] += 1; e['triangles'] += K.tris(it['polys'])
    p = np.concatenate([q for it in fn.items for _, q in it['polys']])
    site = lambda q: [round(float(q[1]) / 100, 2), round(float(q[0]) / 100, 2), round(float(q[2]) / 100, 2)]
    return {'entry': 'static void aquifer(Metal& M)', 'palette': 'plant() Fin (nine slots), mount without collision like CollectorLouvre',
            'frame': 'Port(meadow)-relative UE cm; UE(x,y,z)=site(y,x,z)*100', 'triangles': sum(e['triangles'] for e in g.values()), 'parts': len(fn.items),
            'groups': g, 'bounds_ue_cm': [np.round(p.min(0), 1).tolist(), np.round(p.max(0), 1).tolist()], 'bounds_site_m': [site(p.min(0)), site(p.max(0))],
            'existing_code_to_remove': [], 'p1_static_parts_replaced': [],
            'strongback_generator_deg': PHI0, 'bridge_levels_site_z_m': {k: round(float(strongback_c2(k)[2]), 2) for k in 'AB'}}


if __name__ == '__main__':
    fn = build()
    with open(os.path.join(OUT, 'glasshouse.inl'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text(fn))
    mf = manifest(fn)
    with open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(mf, fh, ensure_ascii=False, indent=1)
    for k, e in mf['groups'].items():
        print('%-28s %4d parts %6d triangles' % (k, e['parts'], e['triangles']))
    print('total', mf['parts'], 'parts', mf['triangles'], 'triangles', mf['bounds_site_m'])
