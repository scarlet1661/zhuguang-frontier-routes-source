# ART-WORLD-03 P0 (Claude): pinned inputs, protected volumes and the terrain height function of the mine_surface surroundings.
# Frame: the installed AGP005B Blender frame of mine_surface (port-local metres, build_agp005b.py U2B): x = UE +Y / 100 (boarding side,
# east), y = UE +X / 100 (K-01 nose, north), z = UE Z / 100, origin = landed ship reference; UE cm = 100 * (y, x, z). Not the station165
# axes. FBX export repeats build_agp005b.py: mesh rotated RZ(-90 deg), axis_forward -Y, up Z, FBX_SCALE_UNITS, so the raw FBX metres are
# (x, y, z) = (B.y, -B.x, B.z) and UE cm = 100 * (x, -y, z) (the mapping every installed AGP005B piece reads back with, checked here).
import os, json, hashlib, math
import numpy as np
import fbx_raw as FR

LAB = 'Starship-Unreal-Lab/'; GA = 'Starship-Interior/artifacts/gameplay-art/'
PINS = {
    'contract': (LAB + 'Docs/ArtContracts/ART-WORLD-03-mining-surroundings-main269.json', '76d9b6d471857a20483970eae284c4f165255e8e09ea422b5b32ce539416527e'),
    'importPlan': (LAB + 'SourceData/SurfacePorts162/import-plan.json', 'de4e3eb06f55d301affe1fed49221b937e9f26537d7cde04a61e0ed75e7a38d5'),
    'keepouts': ('Starship-Interior/artifacts/stellar-concepts-main165-r4/data/mine_collision-map.json', 'bfff72d833d5db3ca7504508892a8a0a8aefb72ad73d74c2896bb5c074c15727'),
    'portSnapshot': ('Starship-Interior/artifacts/stellar-concepts-main165-r3/data/codex-interface-r1-snapshot.json', '11148266e2b6a46de8a792d481444bd98488b4502403fe1f8889795451727879'),
    'sun': (LAB + 'Docs/ArtContracts/ART-WORLD-01-system-layers-main257.json', 'f37cbdeec55cacf5dda29d923480a02acf39d0e32caa342d0670a933bfce829e'),
    'decisions258': (LAB + 'Docs/ArtContracts/ART-WORLD-01-prep-decisions-main258.json', '8d2035b4562402eeca82d341445fa693f7b98878e7d128c8ee5958db1d99e4e0'),
    'checklist': (GA + 'ART-WORLD-01-system-foundation-v1/prep-p1/data/p1-resource-checklist.json', '5a0e5a117d921a55469738cd43ba5b1199a0f28d9a2134a15e674130b97cc12b'),
    'concept': ('Starship-Interior/artifacts/stellar-concepts-main165/source/blend/mine_depth_concept.blend', '97b4fa3c46c0ce798de6de45c127953d4a00eb32a2b2839a092b92b4a368699b'),
    'ship': (GA + 'ART-WORLD-02-near-stations-v1/work/ship-current-B.npz', 'a641c3028bccac005a948a0d53363797faabe81818a66e272021049eb944f911'),
}
sha_file = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def check_pins(root, keys=None):
    bad = [k for k in (keys or PINS) if sha_file(os.path.join(root, PINS[k][0])) != PINS[k][1]]
    if bad:
        raise SystemExit('pinned input changed: %s' % bad)


def installed(root):
    """the nine installed mine_surface pieces: import-plan row + the source path whose SHA equals the row (import-plan sourceHashes)"""
    plan = json.load(open(os.path.join(root, PINS['importPlan'][0]), encoding='utf-8'))
    port = next(p for p in plan['ports'] if p['id'] == 'mine_surface'); out = []
    for q in port['pieces']:
        rel = [k for k, v in plan['sourceHashes'].items() if k.endswith('/fbx/' + q['name'] + '.fbx') and v == q['sha256']]
        assert len(rel) == 1, (q['name'], rel)
        out.append(dict(q, sourcePath=rel[0]))
    return out, plan, port


def raw_mesh(path):
    """raw FBX geometry (float64): B-frame vertices, polygons, polygon slot index, slot names (connection order)"""
    top = FR.parse_fbx(path); objs = FR.find(top, 'Objects')[0][2]
    models = [m for m in FR.find(objs, 'Model') if m[1][2] == b'Mesh']; assert len(models) == 1, path
    conns = [c[1] for c in FR.find(FR.find(top, 'Connections')[0][2], 'C')]; kids = [c[1] for c in conns if c[2] == models[0][1][0]]
    mats = {m[1][0]: m[1][1].split(b'\x00')[0].decode() for m in FR.find(objs, 'Material')}
    geo = [g for g in FR.find(objs, 'Geometry') if g[1][0] in kids][0]
    V = np.array(FR.find(geo[2], 'Vertices')[0][1][0], float).reshape(-1, 3); I = FR.find(geo[2], 'PolygonVertexIndex')[0][1][0]
    polys, cur = [], []
    for k in I:
        if k < 0:
            cur.append(-k - 1); polys.append(cur); cur = []
        else:
            cur.append(k)
    lm = FR.find(geo[2], 'LayerElementMaterial'); pm = FR.find(lm[0][2], 'Materials')[0][1][0] if lm else [0]
    pm = np.array(pm if len(pm) == len(polys) else [pm[0]] * len(polys), int)
    gs = FR.props70(FR.find(top, 'GlobalSettings')[0])
    return {'B': np.c_[-V[:, 1], V[:, 0], V[:, 2]], 'raw': V, 'polys': polys, 'slot': pm, 'slots': [mats[k] for k in kids if k in mats],
            'unitScale': gs.get('UnitScaleFactor', [None])[-1], 'lcl': {k: list(v[-3:]) for k, v in FR.props70(models[0]).items() if k.startswith('Lcl')}}


# ------------------------------------------------------------------ levels, extents, protected volumes
GG = float(np.float32(-2.105))   # installed VistaGround base polygon level, the float32 value the raw FBX holds (polygon 0)
PAD_TOP = float(np.float32(-1.655))   # installed Floor top (raw), existingPadTopUeCm -165.5
NEAR, CELL = 650.0, 8.125        # near area +-650 m (N-mine-terrain candidate), 160 x 160 cells, cell lines on x = 0 and y = 0
NCELL = int(round(2 * NEAR / CELL))
FAR = 8000.0                     # far area +-8 km (candidate)
R_MOON, CURV0 = 1.8e6, 600.0     # curvature drop -(r - 600)^2 / (2 R) outside 600 m (C1 at 600 m; nothing changes under the port)


def keepouts(root):
    """the six protected boxes of the r4 mine collision map (sweeps with 0.5 m margin, original apron, r2 corridor / column), metres"""
    j = json.load(open(os.path.join(root, PINS['keepouts'][0]), encoding='utf-8'))
    assert j['site'] == 'mine_surface' and j['sourceFrame'] == 'surface005' and j['units'] == 'm'
    return {k: (np.array(v['min'], float), np.array(v['max'], float)) for k, v in j['keepoutVolumes'].items()}


def sun_dir(root):
    """MAIN257 toSunLocalUE for mine_surface, as a B-frame vector (preview light only; no runtime light is added)"""
    j = json.load(open(os.path.join(root, PINS['sun'][0]), encoding='utf-8'))
    u = next(p for p in j['sun']['ports'] if p['locationId'] == 'mine_surface')['toSunLocalUE']
    return np.array([u[1], u[0], u[2]], float), j


# ------------------------------------------------------------------ scheme (B frame, metres); every number is an authoring choice
PIT = dict(c=(-252.0, 497.0), sx=1.2, sy=0.86, rho0=162.6, P=13.46, B=8.0, h=15.0, turns=10, theta0=math.radians(-50.0), dir=-1,
           block=(23, 75, 122, 160))        # spiral bench pit: 10 x 15 m = 150 m deep, 70 deg faces, 8 m benches = the haul road descending clockwise
DUMP = dict(c=(340.0, 430.0), half=(125.0, 92.0), corner=40.0, tiers=3, rise=10.0, run=13.0, bench=14.0)
DUMP_RAMP = dict(a=(165.0, 322.0), b=(390.0, 400.0), hw=7.0, h0=0.0, h1=30.0, flat=16.0, cut=math.tan(math.radians(55)), fill=math.tan(math.radians(37)))
DAM = dict(h=4.5, flat=13.0, rise=11.0, crest=4.0, fall=12.0)                         # tailings dam around the installed pond polygon
ORE_ROAD = dict(width=12.0, z=-2.085)       # nodes: pit entrance, a rim run arriving tangentially (ore_nodes()), then the waypoints below
ORE_WAY = [(-50.0, 420.0), (30.0, 300.0), (95.0, 180.0)]
WASTE_ROAD = dict(width=10.0, z=-2.075, nodes=[(-10.0, 360.0), (165.0, 322.0)])
FLANKS = [((-210.0, -700.0), (-260.0, -140.0), 15.0, 75.0), ((270.0, -700.0), (300.0, -190.0), 13.0, 70.0)]   # low rubble ridges
CRATERS_NEAR = [(-470.0, -420.0, 40.0), (-260.0, -560.0, 26.0), (340.0, -470.0, 36.0), (520.0, -300.0, 25.0), (575.0, 190.0, 28.0),
                (-575.0, -120.0, 30.0), (-575.0, 250.0, 26.0), (150.0, -420.0, 25.0), (540.0, 560.0, 30.0)]
CRATERS_FAR = [(-1800.0, -1500.0, 420.0), (2100.0, -900.0, 600.0), (-2600.0, 700.0, 350.0), (1500.0, -2600.0, 500.0), (-900.0, -3300.0, 380.0)]
FLAT_IN, FLAT_BLEND = 12.0, 35.0            # flattened margin around every preserved zone, then the blend to natural ground
PIT_APRON = (70.0, 120.0)                    # graded ground at GG up to 70 m outside the pit rim (covers the whole pit block), natural by 120 m


def smooth(e0, e1, x):
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0.0, 1.0); return t * t * (3.0 - 2.0 * t)


def seg_dist(P, A, B):
    A, B = np.asarray(A, float), np.asarray(B, float); d = B - A; t = np.clip(((P - A) @ d) / (d @ d), 0.0, 1.0)
    return np.hypot(*(P - (A + t[:, None] * d)).T), t


def poly_dist(P, poly):
    """signed distance to a closed 2D polygon (negative inside)"""
    Q = np.asarray(poly, float)[:, :2]; n = len(Q); d = np.full(len(P), np.inf); inside = np.zeros(len(P), bool)
    for i in range(n):
        a, b = Q[i], Q[(i + 1) % n]; di, _ = seg_dist(P, a, b); d = np.minimum(d, di)
        c = ((a[1] > P[:, 1]) != (b[1] > P[:, 1])) & (P[:, 0] < (b[0] - a[0]) * (P[:, 1] - a[1]) / (b[1] - a[1] + 1e-300) + a[0])
        inside ^= c
    return np.where(inside, -d, d)


def polyline_dist(P, nodes):
    d = np.full(len(P), np.inf)
    for a, b in zip(nodes[:-1], nodes[1:]):
        d = np.minimum(d, seg_dist(P, a, b)[0])
    return d


def hull2d(P):
    P = sorted(set(map(tuple, np.round(np.asarray(P, float)[:, :2], 6))))
    if len(P) < 3:
        return np.array(P)
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1])


def components(nv, polys):
    par = list(range(nv))

    def f(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for p in polys:
        for a, b in zip(p[:-1], p[1:]):
            ra, rb = f(a), f(b)
            if ra != rb:
                par[ra] = rb
    groups = {}
    for i in range(nv):
        groups.setdefault(f(i), []).append(i)
    return list(groups.values())


def pit_wobble(theta):
    """radial scale <= 1 per pit angle, so the benches follow an irregular (not machined) outline inside the block"""
    return 1.0 - 0.055 * (0.5 + 0.5 * np.sin(2 * theta + 0.8)) - 0.03 * (0.5 + 0.5 * np.sin(3 * theta - 0.4))


def pit_local(P):
    """normalised pit coordinates: elliptic radius rho (pit units, wobble removed) and angle theta"""
    c = np.array(PIT['c']); u = (P[:, 0] - c[0]) / PIT['sx']; v = (P[:, 1] - c[1]) / PIT['sy']; th = np.arctan2(v, u)
    return np.hypot(u, v) / pit_wobble(th), th


def pit_point(rho, theta):
    r = rho * pit_wobble(theta)
    return np.c_[PIT['c'][0] + r * PIT['sx'] * np.cos(theta), PIT['c'][1] + r * PIT['sy'] * np.sin(theta)]


def grid_x(k):
    return -NEAR + CELL * k


def pit_block():
    """block of near-grid cells replaced by the pit mesh: its border grid nodes (kx, ky) in the spiral's descent direction (PIT dir:
    +1 counter-clockwise, -1 clockwise), starting at the node whose pit angle is nearest PIT theta0 (the entrance snaps to that angle so
    the rim zone needs no extra vertices); delta = unwrapped angle from the entrance along the descent"""
    kx0, kx1, ky0, ky1 = PIT['block']
    ring = [(k, ky0) for k in range(kx0, kx1)] + [(kx1, k) for k in range(ky0, ky1)] + [(k, ky1) for k in range(kx1, kx0, -1)] + [(kx0, k) for k in range(ky1, ky0, -1)]
    P = np.array([[grid_x(a), grid_x(b)] for a, b in ring]); _, th = pit_local(P)
    k0 = int(np.argmin(np.abs(np.angle(np.exp(1j * (th - PIT['theta0']))))))
    ring = ring[k0:] + ring[:k0]; th = np.r_[th[k0:], th[:k0]]
    if PIT['dir'] < 0:
        ring = ring[:1] + ring[1:][::-1]; th = np.r_[th[:1], th[1:][::-1]]
    delta = np.mod(PIT['dir'] * (th - th[0]), 2 * np.pi); assert np.all(np.diff(delta) > 0), 'pit block border is not star-shaped about the pit centre'
    return ring, th[0], delta


def pit_entrance():
    """road(0) cross-section of the spiral (outer edge o0, inner edge n0) and the unit direction the haul road enters the first bench"""
    t = pit_block()[1]; o0 = pit_point(np.array([PIT['rho0']]), np.array([t]))[0]; n0 = pit_point(np.array([PIT['rho0'] - PIT['B']]), np.array([t]))[0]
    m = lambda a: pit_point(np.array([PIT['rho0'] - PIT['B'] / 2]), np.array([a]))[0]
    tan = m(t + PIT['dir'] * 1e-4) - m(t); tan /= np.linalg.norm(tan)
    return o0, n0, tan


def ore_nodes():
    """the ore road from the entrance: first along the rim band against the descent direction (so it meets the first bench
    tangentially, 0.8 pit units outside the bench centre line so it never overhangs the first face), then to the plant yard"""
    o0, n0, tan = pit_entrance(); t0 = pit_block()[1]; m = 0.5 * (o0 + n0)
    rim = [tuple(pit_point(np.array([PIT['rho0'] - PIT['B'] / 2 + off]), np.array([t0 - PIT['dir'] * da]))[0]) for da, off in ((0.06, 0.6), (0.12, 1.2))]
    return [tuple(m)] + rim + ORE_WAY


def rrect_sdf(P, c, half, r):
    q = np.abs(P - np.asarray(c, float)) - (np.asarray(half, float) - r)
    return np.hypot(np.maximum(q[:, 0], 0), np.maximum(q[:, 1], 0)) + np.minimum(np.maximum(q[:, 0], q[:, 1]), 0) - r


class Ground:
    """the terrain height function h(x, y) (B frame, metres) shared by the near grid, the pit block rim zone and the far rings"""

    def __init__(self, root):
        self.root = root; inst, _, _ = installed(root); self.inst = {q['name']: q for q in inst}
        vg = raw_mesh(os.path.join(root, self.inst['SM_AGP005B_VistaGround']['sourcePath']))
        self.zones = []                                   # installed VistaGround polygons except the 5 km base rectangle (polygon 0)
        for k, p in enumerate(vg['polys']):
            if k == 0:
                assert vg['slots'][vg['slot'][k]] == 'MI_AGP005B_VGround' and abs(vg['B'][p, 2] - GG).max() == 0.0, vg['B'][p, 2]
                continue
            self.zones.append({'index': k, 'slot': vg['slots'][vg['slot'][k]], 'B': vg['B'][p]})
        self.pond = next(z['B'] for z in self.zones if z['slot'] == 'MI_AGP005B_VPond')
        yd = raw_mesh(os.path.join(root, self.inst['SM_AGP005B_VistaYard']['sourcePath']))
        self.yard = [hull2d(yd['B'][g]) for g in components(len(yd['B']), yd['polys'])]
        self.apron = np.array([[-61.0, -71.0], [61.0, -71.0], [61.0, 71.0], [-61.0, 71.0]])
        self.corridor = np.array([[-40.0, -340.0], [40.0, -340.0], [40.0, 0.0], [-40.0, 0.0]])
        self.ore = ore_nodes(); rng = np.random.RandomState(269)
        self.wn = [(rng.uniform(0, 2 * np.pi), 2 * np.pi / rng.uniform(120, 420), rng.uniform(0.35, 0.9), rng.uniform(0, 2 * np.pi)) for _ in range(7)]
        self.wf = [(rng.uniform(0, 2 * np.pi), 2 * np.pi / rng.uniform(600, 2600), rng.uniform(2.0, 7.0), rng.uniform(0, 2 * np.pi)) for _ in range(6)]
        self.wm = [(rng.uniform(0, 2 * np.pi), 2 * np.pi / rng.uniform(900, 3200), rng.uniform(0.5, 1.0), rng.uniform(0, 2 * np.pi)) for _ in range(9)]

    # zones that stay at GG (installed port, approach corridor, installed vista paint, installed yard footprints, new haul roads)
    def zone_distance(self, P, skip=()):
        d = np.full(len(P), np.inf)
        if 'apron' not in skip:
            d = np.minimum(d, np.maximum(poly_dist(P, self.apron), 0)); d = np.minimum(d, np.maximum(poly_dist(P, self.corridor), 0))
        for z in self.zones:
            if not ('pond' in skip and z['slot'] == 'MI_AGP005B_VPond'):
                d = np.minimum(d, np.maximum(poly_dist(P, z['B']), 0))
        for hpoly in self.yard:
            d = np.minimum(d, np.maximum(poly_dist(P, hpoly), 0))
        if 'roads' not in skip:
            d = np.minimum(d, np.maximum(polyline_dist(P, self.ore) - ORE_ROAD['width'] / 2, 0))
            d = np.minimum(d, np.maximum(polyline_dist(P, WASTE_ROAD['nodes']) - WASTE_ROAD['width'] / 2, 0))
        return d

    def pit_rim_distance(self, P):
        rho, _ = pit_local(P); return np.maximum(rho - PIT['rho0'], 0) * min(PIT['sx'], PIT['sy'])

    def natural(self, P):
        x, y = P[:, 0], P[:, 1]; r = np.hypot(x, y); h = np.zeros(len(P))
        for a, k, amp, ph in self.wn:
            h += amp * np.sin(k * (x * math.cos(a) + y * math.sin(a)) + ph)
        h *= 1.0 - 0.6 * smooth(700, 1400, r)
        fu = np.zeros(len(P))
        for a, k, amp, ph in self.wf:
            fu += amp * np.sin(k * (x * math.cos(a) + y * math.sin(a)) + ph)
        h += fu * smooth(650, 1500, r)
        for (ax, ay), (bx, by), H, W in FLANKS:                       # low rubble ridges framing the approach valley
            d, t = seg_dist(P, (ax, ay), (bx, by)); hh = H * (0.75 + 0.25 * np.sin(t * 9.0 + ax)) * smooth(0, 0.18, t) * smooth(0, 0.18, 1 - t)
            h += hh * (1 - smooth(0, W, d)) * (0.85 + 0.15 * np.sin(d / 9.0 + t * 23.0))
        for cx, cy, R in CRATERS_NEAR + CRATERS_FAR:
            q = np.hypot(x - cx, y - cy) / R; dep = 0.2 * R if R < 100 else 0.12 * R
            h += np.where(q < 1, -dep * (1 - q * q) + 0.3 * dep, 0.3 * dep * np.exp(-((q - 1) / 0.35) ** 2))
        h += self.shiji(P) + self.mountains(P)
        return h

    def shiji(self, P):
        """石脊: the long rock spine behind the port (north, 1.0 - 1.9 km), stepped south scarp facing the approach, gentle north dip"""
        x, y = P[:, 0], P[:, 1]
        yc = 1250.0 + 140.0 * np.sin((x + 300.0) / 900.0) + 50.0 * np.sin(x / 310.0 + 0.7)
        Hc = (150.0 + 40.0 * np.sin(x / 430.0 + 1.0) + 22.0 * np.sin(x / 170.0 + 2.1)) * (1 - smooth(1900, 3000, np.abs(x)))
        s = y - yc; prof = np.where(s < 0, smooth(-320, -12, s), 1 - smooth(12, 760, s)); H = Hc * prof
        step = 32.0; t = H / step; fr = t - np.floor(t)
        terr = step * (np.floor(t) + smooth(0.55, 1.0, fr)); H = np.where(s < 0, terr, H)
        w = x * math.cos(math.radians(10)) - y * math.sin(math.radians(10))
        H *= np.where(s < 0, 1.0 - 0.16 * (0.5 + 0.5 * np.cos(2 * np.pi * w / 175.0)), 1.0)
        return H

    def mountains(self, P):
        x, y = P[:, 0], P[:, 1]; r = np.hypot(x, y); m = np.zeros(len(P))
        for a, k, amp, ph in self.wm:
            m += amp * (1 - np.abs(np.sin(k * (x * math.cos(a) + y * math.sin(a)) + ph))) ** 2
        return 380.0 * m / sum(w[2] for w in self.wm) * smooth(4300, 6400, r)

    def dam(self, P):
        d = np.maximum(poly_dist(P, self.pond), 0); D = DAM; a = D['flat']; b = a + D['rise']; c = b + D['crest']; e = c + D['fall']
        return D['h'] * np.where(d < b, smooth(a, b, d), 1 - smooth(c, e, d))

    def dump(self, P):
        D = DUMP; H = np.zeros(len(P)); step = D['run'] + D['bench']
        for k in range(D['tiers']):
            half = (D['half'][0] - step * k, D['half'][1] - step * k); r = max(4.0, D['corner'] - step * k)
            H += D['rise'] * np.clip(-rrect_sdf(P, D['c'], half, r) / D['run'], 0, 1)
        return H

    def ramp_clamp(self, P, H):
        R = DUMP_RAMP; a, b = np.array(R['a']), np.array(R['b']); d = b - a; L = np.linalg.norm(d); u = d / L
        s = (P - a) @ u; l = np.abs((P - a) @ np.array([-u[1], u[0]])); rh = R['h0'] + (R['h1'] - R['h0']) * np.clip((s - R['flat']) / (L - R['flat']), 0, 1)
        ex = np.maximum(l - R['hw'], 0); lo, hi = rh - ex * R['fill'], rh + ex * R['cut']
        on = (s > -5) & (s < L + 5)
        Hc = np.where(l <= R['hw'], rh, np.clip(H, lo, hi))
        return np.where(on, Hc, H)

    def height(self, P, curvature=True):
        P = np.asarray(P, float)[:, :2]; out = np.empty(len(P))
        for i in range(0, len(P), 20000):
            Q = P[i:i + 20000]
            dz = self.zone_distance(Q); w = 1 - smooth(FLAT_IN, FLAT_IN + FLAT_BLEND, dz)
            w = np.maximum(w, 1 - smooth(PIT_APRON[0], PIT_APRON[1], self.pit_rim_distance(Q)))     # graded apron: the whole pit block at GG
            free = 1 - np.maximum(1 - smooth(FLAT_IN, FLAT_IN + FLAT_BLEND, self.zone_distance(Q, skip=('pond',))), 0)
            h = GG + (1 - w) * self.natural(Q) + self.dam(Q) * free
            dumpH = self.ramp_clamp(Q, self.dump(Q) * free)
            h = h + dumpH
            if curvature:
                r = np.hypot(Q[:, 0], Q[:, 1]); h -= np.maximum(r - CURV0, 0) ** 2 / (2 * R_MOON)
            out[i:i + 20000] = h
        return out

    def flat_weight(self, P):
        P = np.asarray(P, float)[:, :2]
        return 1 - smooth(FLAT_IN, FLAT_IN + FLAT_BLEND, self.zone_distance(P))
