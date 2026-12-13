# ZG-K01-FIRSTHAUL-AQUIFER-09: the W02 Meadow P1 solids this dress stands on, as analytic solids in SITE METRES.
# Copied by hand from ART-WORLD-02-near-stations-v1/source-p1/w02m_pieces.py (hub, greenhouse, mirrors, tanks, solar_wing,
# habitation link, storage_yard, hangar_link) and from drum() in the crossing75 fixture (end dress depth, the clocked B mirror).
# aquifer_check.py re-reads the numbers it can from those two files. Site frame: x from the hangar towards the drums,
# y along the drum axes (+y faces arriving traffic), z up. UE(x, y, z) = site(y, x, z) * 100.
import math
import numpy as np

X, Y, Z = np.eye(3)
HUB = np.array([165., 15., 0.])
DRUMS = {'A': dict(c=np.array([265., 15., 100.]), R=44., hl=100.), 'B': dict(c=np.array([245., 15., -55.]), R=30., hl=66.)}
TANKS = [(HUB + np.array([math.cos(1.25 * i), math.sin(1.25 * i), 0.]) * 22 + Z * (-95. - 6 * (i % 2)), 1.25 * i) for i in range(5)]
YARD_KEEP = (np.array([173., 85.9, -27.4]), np.array([237., 124.1, 13.0]))          # P1 yard + the YARD-05 dress
HANGAR_SIDE_X = 95.                                                                  # order: nothing below site x 95 m


def nrm(v):
    v = np.asarray(v, float); return v / np.linalg.norm(v)


def beam(a, b, s):
    a, b = np.asarray(a, float), np.asarray(b, float); ax = nrm(b - a)
    u = nrm(np.cross(ax, Z) if abs(ax[2]) < .9 else np.cross(ax, X))
    return ('obb', (a + b) / 2, np.array([u, np.cross(ax, u), ax]), np.array([s / 2, s / 2, np.linalg.norm(b - a) / 2]))


def solids():
    """-> [(name, solid)]; solid = ('lathe', origin, axis, [(t0, t1, r)]) | ('sphere', c, r) | ('obb', c, axes, half)"""
    S = []
    hub = [(-120, -118.6, 7.6), (-118.6, 147.6, 9.0), (147.6, 149, 7.6), (149, 152.5, 2.6), (-106, -90, 10.4), (-58.5, -51.5, 11.5),
           (-26, 6, 11.5), (96.5, 103.5, 11.5), (126, 134, 10.0)] + [(z, z + 1.6, 9.5) for z in (-80.8, -44.0, 24.0, 50.0, 78.0, 112.0)]
    S.append(('Hub', ('lathe', HUB, Z, hub))); S.append(('Hub beacon', ('sphere', HUB + Z * 152.45, 3.55)))
    for k, d in DRUMS.items():
        C, R, hl = d['c'], d['R'], d['hl']
        S.append(('Greenhouse%s drum' % k, ('lathe', C, Y, [(-hl - 12.4, -hl - 11, 7.3), (-hl - 11, -hl - 3, 12.), (-hl - 3, -hl + 3, R + 2), (-hl + 3, hl - 3, R + .85),
                                                           (hl - 3, hl + 3, R + 2), (hl + 3, hl + 11, 12.), (hl + 11, hl + 12.4, 7.3)])))
        for dy in (-45., 45.):
            th = math.radians(35.) * np.sign(dy)
            S.append(('Greenhouse%s spoke' % k, beam((C[0] - R + .8, 15 + dy, C[2]), (165 + 10.7 * math.cos(th), 15 + 10.7 * math.sin(th), C[2]), 3.5)))
        up, lat = (Z, X) if k == 'A' else (X, Z)                      # B mirrors are clocked a quarter turn about the drum axis (yard_stage.py)
        for e in (-1, 1):
            off = 4. if k == 'A' else 6.6
            cp = C + Y * e * (hl + 19) + up * (R + off); v = nrm(Y * e * .55 + up); w = np.cross(lat, v)
            S.append(('Greenhouse%s mirror' % k, ('obb', cp, np.array([lat, v, w]), np.array([R + 8.5, 26.6, 1.6]))))
            for su in (-1, 1):
                p0 = C + Y * e * (hl + 7) + lat * su * 6 + up * 9.5; f = w if np.dot(C - cp, w) > 0 else -w
                S.append(('Greenhouse%s mirror strut' % k, beam(p0, cp + lat * su * (R + 8) / 2 - v * 14 - f * 1., 2.0)))
    for i, (c, a) in enumerate(TANKS):
        S.append(('Tank %d' % i, ('sphere', c, 11.3))); S.append(('Tank %d cap' % i, ('lathe', c, Z, [(10.6, 12., 1.2)])))
        dr = np.array([math.cos(a), math.sin(a), 0.])
        for dz in (-3., 3.):
            S.append(('Tank %d saddle' % i, beam(HUB + Z * (c[2] + dz) + dr * 9.8, HUB + Z * (c[2] + dz) + dr * 12.4, 1.6)))
    lo, hi = YARD_KEEP; S.append(('StorageYard (deck, stacks, posts, rails, YARD-05 dress)', ('obb', (lo + hi) / 2, np.eye(3), (hi - lo) / 2)))
    S.append(('StorageYard crane boom', beam((235, 123, 13.6), (195, 165, 24), 2.6))); S.append(('StorageYard crane base', ('lathe', np.array([235., 123., 12.3]), Z, [(0, 2.1, 2.0)])))
    S.append(('StorageYard crane hook', ('obb', np.array([195., 165., 16.7]), np.eye(3), np.array([.8, .8, 6.4]))))
    S.append(('StorageYard link truss', beam((175, 87, -10), (173.6, 21, -10), 5.8))); S.append(('StorageYard greenhouse bracket', beam((235, 87, -25), (235, 83.4, -25.8), 1.0)))
    S.append(('Habitation link truss', beam((176, -85, -20), (156, 15, -20), 5.8)))
    S.append(('SolarWing boom', beam((165, 6, 130), (165, -135, 130), 5.4)))
    S.append(('HangarLink', beam((132.5, 15, 0), (156, 15, 0), 7.0)))
    return S


def depth(solid, P):
    """how far the points P (n, 3) are inside the solid (metres, negative outside; not a true distance when outside)"""
    P = np.asarray(P, float)
    if solid[0] == 'sphere':
        return solid[2] - np.linalg.norm(P - solid[1], axis=1)
    if solid[0] == 'obb':
        return (solid[3] - np.abs((P - solid[1]) @ solid[2].T)).min(1)
    q = P - solid[1]; t = q @ solid[2]; rho = np.linalg.norm(q - np.outer(t, solid[2]), axis=1); out = np.full(len(P), -1e9)
    for t0, t1, r in solid[3]:
        out = np.maximum(out, np.minimum(np.minimum(r - rho, t - t0), t1 - t))
    return out


# ------------------------------------------------------------------ grey context mesh for the previews (not delivered geometry)
def _cyl(o, ax, t0, t1, r, n, col, caps=True):
    ax = nrm(ax); u = nrm(np.cross(ax, Z) if abs(ax[2]) < .9 else np.cross(ax, X)); v = np.cross(ax, u); T = []
    ring = lambda t: [o + ax * t + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * r for i in range(n)]
    a, b = ring(t0), ring(t1)
    for i in range(n):
        j = (i + 1) % n; T += [(a[i], a[j], b[j]), (a[i], b[j], b[i])]
        if caps:
            T += [(o + ax * t0, a[i], a[j]), (o + ax * t1, b[i], b[j])]
    return [(np.array(t), col) for t in T]


def _box(s, col):
    c, A, h = s[1], s[2], s[3]; T = []
    for a in range(3):
        for sg in (-1, 1):
            n, p, q = A[a] * h[a] * sg, A[(a + 1) % 3] * h[(a + 1) % 3], A[(a + 2) % 3] * h[(a + 2) % 3]
            k = [c + n - p - q, c + n + p - q, c + n + p + q, c + n - p + q]; T += [(k[0], k[1], k[2]), (k[0], k[2], k[3])]
    return [(np.array(t), col) for t in T]


def context():
    """-> (triangles (n, 3, 3) in site metres, colours (n, 3), emissive (n,)) of the P1 station as it stands today:
    plain hub, the two drums with their bright green end faces and dark glazing bands, spokes, mirrors, tanks, yard block."""
    HULL, DARK, GREEN, GLASS, DISC, AMBER, BLUE = (.52, .54, .52), (.16, .17, .18), (.20, .34, .19), (.07, .15, .10), (.36, .78, .30), (.75, .5, .15), (.16, .25, .42)
    T = []
    for name, s in solids():
        if s[0] == 'lathe' and name == 'Hub':
            for t0, t1, r in s[3]:
                T += _cyl(s[1], s[2], t0, t1, r, 24, HULL if r <= 9 or r == 11.5 else DARK)
        elif s[0] == 'lathe' and 'drum' in name:
            d = DRUMS[name[10]]; R, hl = d['R'], d['hl']
            T += _cyl(s[1], Y, -hl + 3, hl - 3, R, 48, HULL, False)
            for j in range(-3, 4):
                T += _cyl(s[1], Y, j * hl / 3.6 - hl / 13, j * hl / 3.6 + hl / 13, R + .3, 48, GLASS, False)
            for e in (-1, 1):
                T += _cyl(s[1], Y, e * (hl - 3), e * (hl + 3), R + 2, 48, GREEN); T += _cyl(s[1], Y, e * (hl + 3), e * (hl + 11), 12., 24, DARK)
                T += [(t, DISC) for t, _ in _cyl(s[1], Y, e * (hl + 3.05), e * (hl + 3.1), R - 2, 48, DISC)]
        elif s[0] == 'lathe':
            for t0, t1, r in s[3]:
                T += _cyl(s[1], s[2], t0, t1, r, 12, AMBER)
        elif s[0] == 'sphere':
            c, r = s[1], s[2]; n = 16
            for i in range(8):
                a0, a1 = -math.pi / 2 + math.pi * i / 8, -math.pi / 2 + math.pi * (i + 1) / 8
                for j in range(n):
                    b0, b1 = 2 * math.pi * j / n, 2 * math.pi * (j + 1) / n
                    p = lambda a, b: c + r * np.array([math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a)])
                    T += [(np.array([p(a0, b0), p(a0, b1), p(a1, b1)]), GREEN if 'Tank' in name else AMBER), (np.array([p(a0, b0), p(a1, b1), p(a1, b0)]), GREEN if 'Tank' in name else AMBER)]
        else:
            T += _box(s, BLUE if 'mirror' in name and 'strut' not in name else (.42, .40, .30) if 'deck, stacks' in name else DARK)
    tri = np.array([t for t, _ in T]); col = np.array([c for _, c in T]); em = np.all(np.isclose(col, DISC), axis=1)
    return tri, col, em
