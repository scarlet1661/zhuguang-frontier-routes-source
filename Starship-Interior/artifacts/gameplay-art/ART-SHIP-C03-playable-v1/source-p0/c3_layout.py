# ART-SHIP-C03 playable greybox staging-p0 (Claude, MAIN449): the single layout definition. Pure Python, no Blender.
# Everything is laid out in the concept frame of the confirmed Snowy Owl C-03 v2.1 (metres, X starboard, Y forward, Z up; c03_hull.py is read
# only) and converted ONCE to UE centimetres at the end: UE = 100 * (concept.y, concept.x, concept.z), +X forward, +Y starboard, +Z up, concept
# origin kept. The hull outline is the concept loft, unchanged; nothing is widened to make things fit. Conflicts are recorded, not hidden.
# Output: <work>/layout.json with the pieces of every FBX part (vertices in UE cm), markers, mechanisms, collision proposal and the boxes the
# checks need. Usage: python c3_layout.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
ROOT, W = sys.argv[1:3]; CON = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'ship-concepts', 'snowowl-c03-v2'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CONTRACT = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-greybox-main449.json'); CT = json.load(open(CONTRACT, encoding='utf-8'))
assert sha(os.path.join(CON, 'c03_hull.py')) == CT['references'][0]['sha256'], 'the concept hull changed'; sys.dont_write_bytecode = True; sys.path.insert(0, CON); import c03_hull as H
assert CT['coordinates']['conceptToUE'] == '100 * (source.y, source.x, source.z)' and CT['cargo']['hatchConceptCentersForeAftCm'] == [-760, -390] and CT['envelope']['deckConceptCm'] == -30 and CT['envelope']['groundConceptCm'] == -260
DECK, GROUND, WALL = H.DECK_Z, H.GEAR['padZ'], H.WALL; UE = lambda p: [round(100 * p[1], 3), round(100 * p[0], 3), round(100 * p[2], 3)]
# ------------------------------------------------------------------ hull helpers (starboard half; mirror for port)
def side_pts(y): s = H.section(y); return s[2:7]                              # lower fold, hip x3, upper fold
def side_x(y, z):
    p = side_pts(y)
    for (x0, z0), (x1, z1) in zip(p, p[1:]):
        if z0 - 1e-9 <= z <= z1 + 1e-9: return x0 + (x1 - x0) * (z - z0) / (z1 - z0)
    return p[0][0] if z < p[0][1] else p[-1][0]
def roof_z(y, x):
    s = H.section(y)[6:10]; ax = abs(x)
    for (x0, z0), (x1, z1) in zip(s, s[1:]):
        if min(x0, x1) - 1e-9 <= ax <= max(x0, x1) + 1e-9 and abs(x1 - x0) > 1e-9: return z0 + (z1 - z0) * (ax - x0) / (x1 - x0)
    return s[0][1]
def belly_z(x, y):
    s = H.section(y); kz, (wb, zb), (ws, zl) = s[0][1], s[1], s[2]; ax = abs(x); return kz + (zb - kz) * ax / wb if ax <= wb else zb + (zl - zb) * (ax - wb) / (ws - wb)
def wall_x(y, z):
    """starboard hull surface x at height z, continuing up the roof shoulder above the upper fold"""
    p = side_pts(y)
    if z <= p[-1][1]: return side_x(y, z)
    s = H.section(y)[6:9]
    for (x0, z0), (x1, z1) in zip(s, s[1:]):
        if z0 - 1e-9 <= z <= z1 + 1e-9 and abs(z1 - z0) > 1e-9: return x0 + (x1 - x0) * (z - z0) / (z1 - z0)
    return 0.0
inner = lambda y, z=None: wall_x(y, DECK + 0.01 if z is None else z) - WALL
# ------------------------------------------------------------------ pieces
PIECES = []                                                                   # {'file','name','V','F','smooth','open'} in concept metres until the end
def piece(file, name, V, F, convex=True, ref=None, smooth=(), open_=False):
    V = [tuple(float(c) for c in v) for v in V]; out = []
    c = [sum(v[i] for v in V) / len(V) for i in range(3)]
    for f in F:
        a, b, d = V[f[0]], V[f[1]], V[f[2]]; n = [(b[1] - a[1]) * (d[2] - a[2]) - (b[2] - a[2]) * (d[1] - a[1]), (b[2] - a[2]) * (d[0] - a[0]) - (b[0] - a[0]) * (d[2] - a[2]), (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0])]
        m = [sum(V[i][k] for i in f) / len(f) for k in range(3)]; o = ref(m) if ref else [m[k] - c[k] for k in range(3)]
        out.append(list(f) if sum(n[k] * o[k] for k in range(3)) >= 0 else list(reversed(f)))
    PIECES.append({'file': file, 'name': name, 'V': V, 'F': out, 'smooth': sorted(set(smooth)), 'open': bool(open_), 'convex': convex})
def box(file, name, x0, x1, y0, y1, z0, z1):
    V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]; piece(file, name, V, [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)])
def hexa(file, name, a, b):                                                   # two quads a (4 pts) and b (4 pts), same order
    piece(file, name, list(a) + list(b), [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
def prism(file, name, ring, axis, a0, a1, smooth=False):
    put = {'x': lambda t, p: (t, p[0], p[1]), 'y': lambda t, p: (p[1], t, p[0]), 'z': lambda t, p: (p[0], p[1], t)}[axis]; n = len(ring)
    piece(file, name, [put(a0, p) for p in ring] + [put(a1, p) for p in ring], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n)), tuple(range(n, 2 * n))], smooth=range(n) if smooth else ())
def cyl(file, name, axis, c0, c1, a0, a1, r, n=16): prism(file, name, [(c0 + r * math.cos(2 * math.pi * (i + .5) / n), c1 + r * math.sin(2 * math.pi * (i + .5) / n)) for i in range(n)], axis, a0, a1, True)
# ------------------------------------------------------------------ openings in the hull side (deck-level sill for the cargo hatches, as the contract allows)
HATCH = [{'id': 'cargo_door_aft', 'side': -1, 'y0': -7.6 - 1.45, 'y1': -7.6 + 1.45, 'z0': DECK, 'z1': 2.05}, {'id': 'cargo_door_fore', 'side': -1, 'y0': -3.9 - 1.45, 'y1': -3.9 + 1.45, 'z0': DECK, 'z1': 2.05}]
AIRLOCK = {'id': 'airlock_stair', 'side': 1, 'y0': 1.03, 'y1': 2.17, 'z0': DECK, 'z1': 2.12}; OPENINGS = HATCH + [AIRLOCK]
YS = sorted(set(H.stations() + [o[k] for o in OPENINGS for k in ('y0', 'y1')] + [-11.5, -0.5, 4.6, 6.6]), reverse=True)
def band_pts(y, sgn): return [(sgn * x, z) for x, z in side_pts(y)]
def cut(p, q, z):                                                             # point at height z on segment p-q (z increasing p -> q)
    t = (z - p[1]) / (q[1] - p[1]); return (p[0] + (q[0] - p[0]) * t, z)
def axis_z(y): s = H.section(max(-16.0, min(12.0, y))); return sum(z for _, z in s) / len(s)     # the middle of the section at this station
def loft(file, name, sec, flip, offset_note):
    """the 18-band loft through YS with the side openings left out; one open piece, wound outward (or inward for the liner)"""
    Z = {}                                                                    # paint zone -> (V, F): the same surface, split only so each zone can take its slot
    def zone(ym, j):
        if flip: return 'liner'
        if j in (0, 17, 1, 16): return 'dark'
        if j in (2, 3, 4, 13, 14, 15) and H.hip(ym) > .05: return 'coat'
        return 'insulation' if H.ZONES['aft'] <= ym < H.ZONES['fore'] else 'coat'
    for i in range(len(YS) - 1):
        ya, yb = YS[i], YS[i + 1]; sa, sb = sec(ya), sec(yb); ym = (ya + yb) / 2
        if flip and (ym > 9.35 or ym < -14.9): continue                       # the liner covers the walkable length only (it would cross the tapering nose and tail)
        for j in range(H.N):
            V, F = Z.setdefault(zone(ym, j), ([], []))
            def vid(p, V=V): V.append(p); return len(V) - 1
            side = 1 if 2 <= j <= 5 else -1 if 12 <= j <= 15 else 0; op = [o for o in OPENINGS if o['side'] == side and o['y0'] - 1e-6 <= ym <= o['y1'] + 1e-6] if side else []
            a0, a1, b0, b1 = sa[j], sa[(j + 1) % H.N], sb[j], sb[(j + 1) % H.N]
            if not op: F.append([vid((a0[0], ya, a0[1])), vid((a1[0], ya, a1[1])), vid((b1[0], yb, b1[1])), vid((b0[0], yb, b0[1]))]); continue
            o = op[0]
            if a0[1] > a1[1]: a0, a1, b0, b1 = a1, a0, b1, b0                  # order low -> high
            for lo, hi in ((None, o['z0']), (o['z1'], None)):                  # keep the strip below the sill and the strip above the head
                pa0 = a0 if lo is None or a0[1] >= lo else cut(a0, a1, lo); pa1 = a1 if hi is None or a1[1] <= hi else cut(a0, a1, hi)
                pb0 = b0 if lo is None or b0[1] >= lo else cut(b0, b1, lo); pb1 = b1 if hi is None or b1[1] <= hi else cut(b0, b1, hi)
                if lo is not None and a1[1] <= lo + 1e-9 and b1[1] <= lo + 1e-9: continue
                if hi is not None and a0[1] >= hi - 1e-9 and b0[1] >= hi - 1e-9: continue
                if pa1[1] - pa0[1] < 1e-6 or pb1[1] - pb0[1] < 1e-6: continue   # nothing (or an inverted sliver) left of this band beside the opening
                F.append([vid((pa0[0], ya, pa0[1])), vid((pa1[0], ya, pa1[1])), vid((pb1[0], yb, pb1[1])), vid((pb0[0], yb, pb0[1]))])
    sgn = -1 if flip else 1
    def area2(V, f): a, b, c, d = (V[i] for i in f); u = [c[k] - a[k] for k in range(3)]; v = [d[k] - b[k] for k in range(3)]; n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]); return n[0] ** 2 + n[1] ** 2 + n[2] ** 2
    for zk, (V, F) in sorted(Z.items()):
        F = [f for f in F if area2(V, f) > 1e-10]                             # the liner collapses to nothing at the very nose
        piece(file, name if flip else '%s_%s' % (name, zk), V, F, convex=False, ref=lambda m: [sgn * m[0], 0, sgn * (m[2] - axis_z(m[1]))], open_=True); PIECES[-1]['axisZ'] = [axis_z(sum(V[i][1] for i in f) / len(f)) for f in PIECES[-1]['F']]; PIECES[-1]['inward'] = bool(flip)
def liner(y):                                                                 # the hull section pulled in by the wall allowance
    s = H.section(y); cz = 1.2; return [(x - math.copysign(WALL, x) if abs(x) > WALL else 0.0, z - WALL * .6 if z > cz + 1.0 else z) for x, z in s]
loft('SM_C03_Hull', 'hull_shell', H.section, False, 'concept loft'); loft('SM_C03_Interior', 'inner_liner', liner, True, 'inward wall skin')
ys0, ys1 = YS[0], YS[-1]; s = H.section(ys0); piece('SM_C03_Hull', 'nose_cap', [(x, ys0, z) for x, z in s], [list(range(H.N))], ref=lambda m: [0, 1, 0], convex=False, open_=True)
s = H.section(ys1); piece('SM_C03_Hull', 'tail_cap', [(x, ys1, z) for x, z in s], [list(range(H.N))], ref=lambda m: [0, -1, 0], convex=False, open_=True)
# ---- fixed exterior of the concept: shoulder radiators, dorsal fairing, embedded twin nozzles, owl-eye brow and mullion, hatch frames
def strip(p, q, u0, u1, n0, n1):
    ux, uz = q[0] - p[0], q[1] - p[1]; L = math.hypot(ux, uz); ux, uz = ux / L, uz / L; nx, nz = uz, -ux
    if (p[0] + q[0]) * nx + (p[1] + q[1] - 2.8) * nz < 0: nx, nz = -nx, -nz
    P = lambda u, n: (p[0] + ux * u * L + nx * n, p[1] + uz * u * L + nz * n); return [P(u0, n0), P(u1, n0), P(u1, n1), P(u0, n1)]
def follow(file, name, fn, y0, y1): a = fn(y0); b = fn(y1); hexa(file, name, [(x, y0, z) for x, z in a], [(x, y1, z) for x, z in b])
for k, (a, b) in enumerate(((7, 8), (11, 10))):
    for i in range(7): y0 = -10.2 + i * 1.2; follow('SM_C03_Hull', 'radiator_%d_%d' % (k, i), lambda y, a=a, b=b: strip(H.section(y)[a], H.section(y)[b], .08, .92, -.02, .05), y0, y0 + 1.2)
    for i in range(10): y0 = -10.0 + i * .82; follow('SM_C03_Hull', 'louvre_%d_%d' % (k, i), lambda y, a=a, b=b: strip(H.section(y)[a], H.section(y)[b], .1, .9, .045, .09), y0, y0 + .2)
ridge = lambda y: H.section(y)[9][1]
for i in range(6): y0 = -9.6 + i * 1.1; follow('SM_C03_Hull', 'cooling_fairing_%d' % i, lambda y: [(-.85, ridge(y) - .12), (.85, ridge(y) - .12), (.6, ridge(y) + .22), (-.6, ridge(y) + .22)], y0, y0 + 1.1)
sT = H.section(-16.0); Hs = sT[6][1] - sT[2][1]; NX, NZ = sT[2][0] + H.hip(-16.0) * .4, sT[2][1] + .41 * Hs
for sx, nm in ((-1, 'left'), (1, 'right')): cyl('SM_C03_Hull', 'nozzle_lip_' + nm, 'y', NZ, sx * NX, -16.12, -15.9, .68, 16); cyl('SM_C03_Hull', 'nozzle_' + nm, 'y', NZ, sx * NX, -16.85, -16.1, .56, 16)
cyl('SM_C03_Hull', 'aux_exhaust', 'y', 1.25, 0, -16.45, -15.95, .38, 12)
for yy, th, outw in ((H.ZONES['glass'][0], .14, .1), (H.ZONES['glass'][1], .08, .05)):
    for j in range(6, 12): s = H.section(yy); q = strip(s[j], s[(j + 1) % H.N], 0, 1, -.02, outw); hexa('SM_C03_Hull', 'canopy_brow_%g_%d' % (yy, j), [(x, yy - th / 2, z) for x, z in q], [(x, yy + th / 2, z) for x, z in q])
g0, g1 = H.ZONES['glass']
for i in range(3): y0 = g0 + (g1 - g0) * i / 3; follow('SM_C03_Hull', 'canopy_mullion_%d' % i, lambda y: [(-.1, ridge(y) - .03), (.1, ridge(y) - .03), (.07, ridge(y) + .06), (-.07, ridge(y) + .06)], y0, y0 + (g1 - g0) / 3)
# glass panes of the owl eyes as their own slot (same surface as the loft, lifted 1.5 cm): two panes either side of the mullion
for j in (6, 7, 8, 9, 10, 11):
    for i in range(4): y0 = g0 + .08 + (g1 - g0 - .14) * i / 4; y1 = y0 + (g1 - g0 - .14) / 4; follow('SM_C03_Glass', 'pane_%d_%d' % (j, i), lambda y, j=j: strip(H.section(y)[j], H.section(y)[(j + 1) % H.N], .06, .94, .012, .03), y0, y1)
def side_strip(sgn, z0, z1, n0, n1):
    def fn(y): p = (sgn * side_x(y, z0), z0); q = (sgn * side_x(y, z1), z1); return strip(p, q, 0, 1, n0, n1)
    return fn
for o in HATCH:
    for nm, (a, b, c, d) in (('sill', (o['y0'] - .15, o['y1'] + .15, o['z0'] - .12, o['z0'] - .02)), ('head', (o['y0'] - .15, o['y1'] + .15, o['z1'] + .02, o['z1'] + .15)), ('jamb_aft', (o['y0'] - .15, o['y0'] - .02, o['z0'] - .02, o['z1'] + .02)), ('jamb_fore', (o['y1'] + .02, o['y1'] + .15, o['z0'] - .02, o['z1'] + .02))):
        follow('SM_C03_Hull', o['id'] + '_frame_' + nm, side_strip(o['side'], c, d, -.02, .1), a, b)
# ------------------------------------------------------------------ moving slabs that close the openings (follow the hull side, 8 cm thick, 5 cm seal clearance all round)
def slab(file, name, o, seal=.05, thick=.08, out=.0):
    ys = [o['y0'] + seal] + [y for y in sorted(YS) if o['y0'] + seal < y < o['y1'] - seal] + [o['y1'] - seal]; zs = [o['z0'] + seal] + [z for _, z in side_pts((o['y0'] + o['y1']) / 2)[1:-1] if o['z0'] + seal < z < o['z1'] - seal] + [o['z1'] - seal]
    for a in range(len(ys) - 1):
        for b in range(len(zs) - 1):
            q = lambda y, z0=zs[b], z1=zs[b + 1]: [(x, y, z) for x, z in side_strip(o['side'], z0, z1, out - thick, out)(y)]
            hexa(file, name + '_%d_%d' % (a, b), q(ys[a]), q(ys[a + 1]))
# cargo doors stand 8 cm proud of the side (the concept's cassette hatch stood 7 cm proud), so that swung up about the head they leave the whole aperture free
slab('SM_C03_CargoDoor_Aft', 'cargo_door_aft', HATCH[0], out=.08); slab('SM_C03_CargoDoor_Fore', 'cargo_door_fore', HATCH[1], out=.08); slab('SM_C03_AirlockStair', 'airstair_upper', AIRLOCK)
# ------------------------------------------------------------------ interior layout (concept metres). One row of four fixed insulated bays; port transfer aisle; starboard service aisle.
HOLD = (-11.5, -0.5); BAY_X = (-1.40, 1.20); BAY_LEN, BAY_GAP, BAY_H, BAY_WALL = 2.40, 0.20, 2.30, 0.12
PORT_AISLE = (-4.30, BAY_X[0]); SERVICE_AISLE = (BAY_X[1], 2.75); COOL_X = (2.80, 4.10); COOL_H = 1.90
BAYS = [{'id': 'cold_%d' % (k + 1), 'y1': -0.80 - k * (BAY_LEN + BAY_GAP), 'y0': -0.80 - k * (BAY_LEN + BAY_GAP) - BAY_LEN} for k in range(4)]     # cold_1 is the foremost
COOL = [{'id': 'cooling_a', 'serves': ['cold_1', 'cold_2'], 'y0': -4.50, 'y1': -2.10}, {'id': 'cooling_b', 'serves': ['cold_3', 'cold_4'], 'y0': -9.70, 'y1': -7.30}]
LIFT = {'x0': -4.40, 'x1': -2.40, 'y0': -8.70, 'y1': -6.50, 'slide': 2.60, 'thick': 0.08, 'hatch': 'cargo_door_aft'}
FLIGHT_Z, STAIR = 1.00, (4.6, 6.6, -0.6, 0.6); AFT = (-14.8, -11.5); FWD_MAIN = 6.6
def deck_slab(file, name, y0, y1, z, zref, th=.10, xclip=None):
    ys = [y0] + [y for y in sorted(YS) if y0 < y < y1] + [y1]
    for a in range(len(ys) - 1):
        ya, yb = ys[a], ys[a + 1]; wa, wb = inner(ya, zref), inner(yb, zref)
        if xclip: wa = (max(-wa, xclip[0]), min(wa, xclip[1])); wb = (max(-wb, xclip[0]), min(wb, xclip[1]))
        else: wa = (-wa, wa); wb = (-wb, wb)
        hexa(file, '%s_%d' % (name, a), [(wa[0], ya, z - th), (wa[1], ya, z - th), (wa[1], ya, z), (wa[0], ya, z)], [(wb[0], yb, z - th), (wb[1], yb, z - th), (wb[1], yb, z), (wb[0], yb, z)])
deck_slab('SM_C03_Deck', 'main_deck', AFT[0], FWD_MAIN, DECK, DECK + .02); deck_slab('SM_C03_Deck', 'flight_deck', FWD_MAIN, 9.30, FLIGHT_Z, FLIGHT_Z + .02)
NS = 7; rise = (FLIGHT_Z - DECK) / NS; tread = (STAIR[1] - STAIR[0]) / NS
for i in range(NS): box('SM_C03_Deck', 'stair_%d' % i, STAIR[2], STAIR[3], STAIR[0] + i * tread, STAIR[1] + .0, DECK, DECK + (i + 1) * rise - (0 if i == NS - 1 else 0))
# blockers: bulkheads with door gaps, riser wall under the flight deck, airlock chamber, bays, seat, instruments, stores, drive service units
BLOCK = []                                                                    # static boxes used by the checks: (name, x0, x1, y0, y1, z0, z1)
def blk(name, x0, x1, y0, y1, z0, z1, file='SM_C03_Interior'): box(file, name, x0, x1, y0, y1, z0, z1); BLOCK.append([name, x0, x1, y0, y1, z0, z1])
DOOR_W, DOOR_H = 1.10, 2.10
def bulkhead(name, y, gaps, top=2.6):
    w = inner(y) + .05; xs = [-w] + [g for gap in gaps for g in gap] + [w]
    for i in range(0, len(xs), 2):
        if xs[i + 1] - xs[i] > .02: blk('%s_%d' % (name, i // 2), xs[i], xs[i + 1], y - .06, y + .06, DECK, top)
    for k, (a, b) in enumerate(gaps): blk('%s_lintel_%d' % (name, k), a, b, y - .06, y + .06, DECK + DOOR_H, top)
bulkhead('bulkhead_aft', HOLD[0], [(1.42, 1.42 + DOOR_W)]); bulkhead('bulkhead_fore', HOLD[1], [(-3.40, -3.40 + DOOR_W), (1.42, 1.42 + DOOR_W)])
wf = inner(FWD_MAIN) + .05; blk('riser_port', -wf, STAIR[2], FWD_MAIN - .06, FWD_MAIN + .06, DECK, FLIGHT_Z - .10); blk('riser_starboard', STAIR[3], wf, FWD_MAIN - .06, FWD_MAIN + .06, DECK, FLIGHT_Z - .10)
AL = {'x0': 2.90, 'y0': 0.70, 'y1': 2.50}; wa = inner(1.6) + .05
blk('airlock_wall_aft', AL['x0'], wa, AL['y0'] - .06, AL['y0'] + .06, DECK, 2.5); blk('airlock_wall_fore', AL['x0'], wa, AL['y1'] - .06, AL['y1'] + .06, DECK, 2.5)
blk('airlock_wall_inner_a', AL['x0'] - .06, AL['x0'] + .06, AL['y0'], 1.05, DECK, 2.5); blk('airlock_wall_inner_b', AL['x0'] - .06, AL['x0'] + .06, 1.05 + DOOR_W, AL['y1'], DECK, 2.5); blk('airlock_wall_inner_lintel', AL['x0'] - .06, AL['x0'] + .06, 1.05, 1.05 + DOOR_W, DECK + DOOR_H, 2.5)
for b in BAYS:                                                                # fixed insulated compartment: floor pan, roof, fore / aft walls, starboard service wall; the port face is the loading opening
    n = b['id']; x0, x1 = BAY_X; t = BAY_WALL; z1 = DECK + BAY_H
    blk(n + '_wall_aft', x0, x1, b['y0'], b['y0'] + t, DECK, z1); blk(n + '_wall_fore', x0, x1, b['y1'] - t, b['y1'], DECK, z1); blk(n + '_service_wall', x1 - t, x1, b['y0'] + t, b['y1'] - t, DECK, z1)
    blk(n + '_roof', x0, x1 - t, b['y0'] + t, b['y1'] - t, z1 - t, z1); box('SM_C03_Interior', n + '_floor_pan', x0, x1 - t, b['y0'] + t, b['y1'] - t, DECK, DECK + .03)
    box('SM_C03_Interior', n + '_service_panel', x1, x1 + .03, b['y0'] + .45, b['y1'] - .45, DECK + .35, DECK + 1.75)
    b.update({'inner': [x0, x1 - t, b['y0'] + t, b['y1'] - t, DECK + .03, z1 - t], 'loadingOpening': {'x': x0, 'y': [b['y0'] + t, b['y1'] - t], 'z': [DECK + .03, z1 - t]}, 'serviceFace': {'x': x1 + .03, 'y': [b['y0'] + .45, b['y1'] - .45], 'z': [DECK + .35, DECK + 1.75]}})
for c in COOL: box('SM_C03_Cooling_' + c['id'][-1].upper(), c['id'] + '_cabinet', COOL_X[0], COOL_X[1], c['y0'], c['y1'], DECK, DECK + COOL_H); box('SM_C03_Cooling_' + c['id'][-1].upper(), c['id'] + '_service_panel', COOL_X[0] - .03, COOL_X[0], c['y0'] + .3, c['y1'] - .3, DECK + .3, DECK + 1.7); BLOCK.append([c['id'], COOL_X[0], COOL_X[1], c['y0'], c['y1'], DECK, DECK + COOL_H])
SEAT = (0.0, 8.30); blk('pilot_seat_base', -.30, .30, SEAT[1] - .30, SEAT[1] + .30, FLIGHT_Z, FLIGHT_Z + .45); blk('pilot_seat_back', -.30, .30, SEAT[1] - .38, SEAT[1] - .30, FLIGHT_Z, FLIGHT_Z + 1.15)
INSTR = [('instrument_0', 0.0), ('instrument_1', -0.85), ('instrument_2', 0.85)]
for n, x in INSTR: box('SM_C03_Interior', n + '_plane', x - .36, x + .36, 9.02, 9.06, FLIGHT_Z + .62, FLIGHT_Z + 1.02)
blk('instrument_console', -1.30, 1.30, 9.06, 9.30, FLIGHT_Z, FLIGHT_Z + .62)
blk('parts_store_shelf', -4.00, -3.40, -0.20, 1.40, DECK, DECK + 1.9); box('SM_C03_Interior', 'robot_home_pad', -3.25, -2.55, 1.95, 2.65, DECK, DECK + .02)
for sx, nm in ((-1, 'left'), (1, 'right')): x0, x1 = sorted((sx * 2.75, sx * 3.75)); blk('drive_service_unit_' + nm, x0, x1, -14.4, -12.4, DECK, DECK + 1.6)
# ------------------------------------------------------------------ cargo lift: a platform recessed flush in the port aisle at the aft hatch; it slides outboard on two beams, then lowers
# The platform lies ON the deck (8 cm high), so nothing is cut below the sill the contract allows; the beams ride at the same level beside it.
L = LIFT; box('SM_C03_CargoLift_Platform', 'lift_platform', L['x0'], L['x1'], L['y0'], L['y1'], DECK, DECK + L['thick'])
for i, y in enumerate((L['y0'] - .16, L['y1'] + .01)): box('SM_C03_CargoLift_Carriage', 'lift_beam_%d' % i, L['x0'], L['x1'], y, y + .15, DECK, DECK + L['thick'])
box('SM_C03_CargoLift_Carriage', 'lift_bridge_plate', L['x1'] + .01, L['x1'] + .55, L['y0'], L['y1'], DECK, DECK + L['thick'] - .03)
# ------------------------------------------------------------------ airstair lower flight (slides out of the upper flight) and the inner airlock door
A = AIRLOCK; ym = (A['y0'] + A['y1']) / 2; hinge = (side_x(ym, A['z0'] + .05), A['z0'] + .05); top = (side_x(ym, A['z1'] - .05), A['z1'] - .05); d0 = (top[0] - hinge[0], top[1] - hinge[1]); L0 = math.hypot(*d0); u0 = (d0[0] / L0, d0[1] / L0); n_in = (-u0[1], u0[0])
if n_in[0] > 0: n_in = (-n_in[0], -n_in[1])
def stair_pt(s, n): return (hinge[0] + u0[0] * s + n_in[0] * n, hinge[1] + u0[1] * s + n_in[1] * n)
q = [stair_pt(.15, .09), stair_pt(L0 - .10, .09), stair_pt(L0 - .10, .15), stair_pt(.15, .15)]; hexa('SM_C03_AirlockStair_Lower', 'airstair_lower', [(x, A['y0'] + .12, z) for x, z in q], [(x, A['y1'] - .12, z) for x, z in q])
box('SM_C03_AirlockInnerDoor', 'airlock_inner_door', AL['x0'] - .03, AL['x0'] + .03, 1.05, 1.05 + DOOR_W, DECK, DECK + DOOR_H)
# ------------------------------------------------------------------ tricycle gear at the concept positions, drawn deployed (struts and pads)
GEARS = []
for nm, (gx, gy) in (('nose', H.GEAR['nose']), ('main_left', (-H.GEAR['mainX'], H.GEAR['mainY'])), ('main_right', (H.GEAR['mainX'], H.GEAR['mainY']))):
    main = nm != 'nose'; sr = H.GEAR['strutR'][1 if main else 0]; pr = H.GEAR['padR'] * (1 if main else .8); topz = belly_z(gx, gy) + .05; f = 'SM_C03_Gear_' + ''.join(w.capitalize() for w in nm.split('_'))
    cyl(f, 'gear_%s_strut' % nm, 'z', gx, gy, GROUND + .25, topz, sr, 12); cyl(f, 'gear_%s_pad' % nm, 'z', gx, gy, GROUND, GROUND + .25, pr, 16)
    GEARS.append({'id': 'gear_' + nm, 'file': f, 'x': gx, 'y': gy, 'pivotZ': topz, 'strutLength': round(topz - GROUND, 3), 'strutRadius': sr, 'padRadius': pr, 'padThickness': .25,
                  'bay': {'y': list(H.GEAR['noseBay'][:2]), 'halfWidth': H.GEAR['noseBay'][2]} if not main else {'y': list(H.GEAR['mainBay'][:2]), 'x': [H.GEAR['mainBay'][2], H.GEAR['mainBay'][3]]}, 'underFloorDepth': round(DECK - belly_z(gx, gy), 3)})
# ------------------------------------------------------------------ mechanisms (concept metres; converted below). Rotation about an axis through `pivot`; t in 0..1.
def rot_to(d_from, d_to): a = math.degrees(math.atan2(d_to[1], d_to[0]) - math.atan2(d_from[1], d_from[0])); return (a + 180) % 360 - 180
MECH = []
for o in HATCH:                                                               # top-hinged, swings outward and up to 10 degrees above horizontal
    ym_ = (o['y0'] + o['y1']) / 2; hz = o['z1']; hx = -side_x(ym_, hz); bx = -side_x(ym_, o['z0'] + .05); d_from = (bx - hx, o['z0'] + .05 - hz); ang = rot_to(d_from, (-math.cos(math.radians(10)), math.sin(math.radians(10))))
    MECH.append({'id': o['id'], 'parent': 'hull', 'kind': 'rotate', 'pivot': (hx, ym_, hz), 'axis': (0, 1, 0), 'angleDeg': ang, 'planeXZ': True, 'parts': ['SM_C03_CargoDoor_' + ('Aft' if o is HATCH[0] else 'Fore')], 'stages': [{'t': [0, 1], 'what': 'rotate about the hinge'}]})
MECH.append({'id': 'cargo_lift', 'parent': 'hull', 'kind': 'slide-then-lower', 'pivot': ((L['x0'] + L['x1']) / 2, (L['y0'] + L['y1']) / 2, DECK), 'slide': (-L['slide'], 0, 0), 'lower': (0, 0, -(DECK - GROUND)), 'parts': ['SM_C03_CargoLift_Carriage', 'SM_C03_CargoLift_Platform'],
             'stages': [{'t': [0, .5], 'what': 'carriage and platform slide outboard through the aft cargo door', 'moves': ['SM_C03_CargoLift_Carriage', 'SM_C03_CargoLift_Platform']}, {'t': [.5, 1], 'what': 'platform lowers to the ground', 'moves': ['SM_C03_CargoLift_Platform']}], 'requires': 'cargo_door_aft open'})
STAIR_ANGLE = 38.0; ang = rot_to(u0, (math.cos(math.radians(-STAIR_ANGLE)), math.sin(math.radians(-STAIR_ANGLE)))); need = (hinge[1] - GROUND) / math.sin(math.radians(STAIR_ANGLE)); ext = need - L0 + .10
MECH.append({'id': 'airlock_stair', 'parent': 'hull', 'kind': 'rotate-then-extend', 'pivot': (hinge[0], ym, hinge[1]), 'axis': (0, 1, 0), 'angleDeg': ang, 'planeXZ': True, 'extend': ext, 'extendAlongClosed': (u0[0], 0, u0[1]), 'parts': ['SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower'],
             'stages': [{'t': [0, .7], 'what': 'both flights swing down about the sill hinge', 'moves': ['SM_C03_AirlockStair', 'SM_C03_AirlockStair_Lower']}, {'t': [.7, 1], 'what': 'the lower flight slides out to the ground', 'moves': ['SM_C03_AirlockStair_Lower']}],
             'design': {'pitchDeg': STAIR_ANGLE, 'sillAboveGround': round(hinge[1] - GROUND, 3), 'upperFlightLength': round(L0, 3), 'lengthToGround': round(need, 3), 'groundRun': round(need * math.cos(math.radians(STAIR_ANGLE)), 3)}})
MECH.append({'id': 'airlock_inner_door', 'parent': 'hull', 'kind': 'slide', 'pivot': (AL['x0'], 1.05 + DOOR_W / 2, DECK), 'slide': (0, -(DOOR_W + .04), 0), 'parts': ['SM_C03_AirlockInnerDoor'], 'stages': [{'t': [0, 1], 'what': 'slides aft along the airlock wall'}]})
for g in GEARS:                                                               # retract: swing 90 degrees about a transverse axis through the strut top (nose folds forward, mains fold aft)
    fwd = g['id'] == 'gear_nose'; MECH.append({'id': g['id'], 'parent': 'hull', 'kind': 'rotate', 'pivot': (g['x'], g['y'], g['pivotZ']), 'axis': (1, 0, 0), 'angleDeg': 90.0 if fwd else -90.0, 'planeYZ': True, 'parts': [g['file']], 'restIs': 'deployed (t = 0 landed, t = 1 retracted)', 'stages': [{'t': [0, 1], 'what': 'swing up into the belly bay, ' + ('forward' if fwd else 'aft')}]})
# ------------------------------------------------------------------ markers (position, forward, up) in concept metres
MARK = {}
def mark(n, p, fwd=(0, 1, 0), up=(0, 0, 1), note=''): MARK[n] = {'p': p, 'fwd': fwd, 'up': up, 'note': note}
mark('pilot_seat', (SEAT[0], SEAT[1], FLIGHT_Z + .45), note='seat pan reference'); mark('pilot_camera', (SEAT[0], SEAT[1] + .12, FLIGHT_Z + 1.20), note='seated eye, 120 cm above the flight deck')
for n, x in INSTR: mark(n, (x, 9.02, FLIGHT_Z + .82), fwd=(0, -1, 0), note='centre of the instrument plane, facing the seat')
mark('airlock_inside', (AL['x0'] - .90, 1.05 + DOOR_W / 2, DECK), fwd=(1, 0, 0)); mark('airlock_outside', (hinge[0] + need * math.cos(math.radians(STAIR_ANGLE)) + .6, ym, GROUND), fwd=(-1, 0, 0), note='on the ground at the foot of the deployed stair')
mark('robot_home', (-2.90, 2.30, DECK), fwd=(1, 0, 0)); mark('parts_store', (-2.90, 0.60, DECK), fwd=(-1, 0, 0))
for c in COOL: mark('repair_' + c['id'], (COOL_X[0] - .60, (c['y0'] + c['y1']) / 2, DECK), fwd=(1, 0, 0), note='standing point in front of the service face')
mark('repair_drive_left', (-2.15, -13.4, DECK), fwd=(-1, 0, 0)); mark('repair_drive_right', (2.15, -13.4, DECK), fwd=(1, 0, 0))
for k, b in enumerate(BAYS): mark('cargo_bay_%d' % (k + 1), ((b['inner'][0] + b['inner'][1]) / 2, (b['y0'] + b['y1']) / 2, DECK + .03), fwd=(-1, 0, 0), note='centre of the bay floor; forward points at the loading opening (port)')
mark('cargo_lift_deck', ((L['x0'] + L['x1']) / 2, (L['y0'] + L['y1']) / 2, DECK + L['thick']), fwd=(1, 0, 0), note='platform top when stowed: 8 cm above the deck'); mark('cargo_lift_ground', ((L['x0'] + L['x1']) / 2 - L['slide'], (L['y0'] + L['y1']) / 2, GROUND + L['thick']), fwd=(1, 0, 0), note='platform top when lowered: 8 cm above the ground')
mark('thrust_left', (-NX, -16.85, NZ), fwd=(0, 1, 0), note='nozzle exit centre; forward is the thrust direction on the ship'); mark('thrust_right', (NX, -16.85, NZ), fwd=(0, 1, 0))
# ------------------------------------------------------------------ write, converted once to UE cm
def conv_piece(p): return {'file': p['file'], 'name': p['name'], 'V': [UE(v) for v in p['V']], 'F': p['F'], 'smooth': p['smooth'], 'open': p['open'], 'convex': p['convex'], **({'axisZ': [round(z, 4) for z in p['axisZ']], 'inward': p['inward']} if 'axisZ' in p else {})}
def ubox(b): lo = UE((b[1], b[3], b[5])); hi = UE((b[2], b[4], b[6])); return {'name': b[0], 'min': [min(lo[i], hi[i]) for i in range(3)], 'max': [max(lo[i], hi[i]) for i in range(3)]}
uvec = lambda v: [v[1], v[0], v[2]]
OUTD = {'task': 'ART-SHIP-C03 playable greybox staging-p0 (MAIN449)', 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-greybox-main449.json', 'sha256': sha(CONTRACT)}, 'concept': {'hull': 'Starship-Interior/artifacts/ship-concepts/snowowl-c03-v2/c03_hull.py', 'sha256': sha(os.path.join(CON, 'c03_hull.py'))},
        'frame': {'ue': 'cm, +X forward, +Y starboard, +Z up, concept origin kept', 'fromConcept': '100 * (concept.y, concept.x, concept.z)'}, 'levels': {'deckZ': 100 * DECK, 'groundZ': 100 * GROUND, 'flightDeckZ': 100 * FLIGHT_Z, 'wallAllowance': 100 * WALL},
        'pieces': [conv_piece(p) for p in PIECES], 'blockers': [ubox(b) for b in BLOCK],
        'layout': {'holdY': [100 * v for v in HOLD], 'bayXRange': [100 * v for v in BAY_X], 'portAisleY': [100 * v for v in PORT_AISLE], 'serviceAisleY': [100 * v for v in SERVICE_AISLE], 'coolingY': [100 * v for v in COOL_X], 'aftRoomX': [100 * v for v in AFT], 'stair': {'x': [100 * STAIR[0], 100 * STAIR[1]], 'y': [100 * STAIR[2], 100 * STAIR[3]], 'steps': NS, 'rise': round(100 * rise, 2), 'tread': round(100 * tread, 2)},
                   'doors': {'width': 100 * DOOR_W, 'height': 100 * DOOR_H, 'bulkheadAftGapY': [142, 142 + 100 * DOOR_W], 'bulkheadForeGapsY': [[-340, -340 + 100 * DOOR_W], [142, 142 + 100 * DOOR_W]], 'airlockInnerX': [105, 105 + 100 * DOOR_W]},
                   'bays': [{'id': b['id'], 'units': 8, 'x': [100 * b['y0'], 100 * b['y1']], 'innerMin': UE((b['inner'][0], b['inner'][2], b['inner'][4])), 'innerMax': UE((b['inner'][1], b['inner'][3], b['inner'][5])), 'loadingOpening': {'side': 'port', 'yPlane': 100 * b['loadingOpening']['x'], 'x': [100 * v for v in b['loadingOpening']['y']], 'z': [100 * v for v in b['loadingOpening']['z']]},
                             'serviceFace': {'side': 'starboard', 'yPlane': 100 * b['serviceFace']['x'], 'x': [100 * v for v in b['serviceFace']['y']], 'z': [100 * v for v in b['serviceFace']['z']]}} for b in BAYS],
                   'cooling': [{'id': c['id'], 'serves': c['serves'], 'min': UE((COOL_X[0], c['y0'], DECK)), 'max': UE((COOL_X[1], c['y1'], DECK + COOL_H)), 'servicePlaneY': 100 * COOL_X[0]} for c in COOL],
                   'lift': {'stowedMin': UE((L['x0'], L['y0'], DECK)), 'stowedMax': UE((L['x1'], L['y1'], DECK + L['thick'])), 'slideCm': 100 * L['slide'], 'lowerCm': round(100 * (DECK - GROUND), 2), 'platformThicknessCm': 100 * L['thick'], 'throughHatch': L['hatch']},
                   'hatches': [{'id': o['id'], 'side': 'port', 'x': [100 * o['y0'], 100 * o['y1']], 'z': [100 * o['z0'], 100 * o['z1']], 'sealClearance': 5.0} for o in HATCH], 'airlock': {'x': [100 * A['y0'], 100 * A['y1']], 'z': [100 * A['z0'], 100 * A['z1']], 'chamberY': [100 * AL['x0'], round(100 * wa, 1)], 'chamberX': [100 * AL['y0'], 100 * AL['y1']]},
                   'seat': UE((SEAT[0], SEAT[1], FLIGHT_Z)), 'gears': [{**{k: v for k, v in g.items() if k not in ('x', 'y', 'pivotZ', 'bay')}, 'pivot': UE((g['x'], g['y'], g['pivotZ'])), 'padCentreGround': UE((g['x'], g['y'], GROUND)), 'bayConcept': g['bay']} for g in GEARS]},
        'mechanismsConcept': MECH, 'markers': {n: {'position': UE(m['p']), 'forward': uvec(m['fwd']), 'up': uvec(m['up']), 'note': m['note']} for n, m in MARK.items()},
        'hullSamples': {'ys': [round(y, 3) for y in YS], 'innerHalfAtDeck': [round(100 * inner(y), 2) for y in YS], 'innerHalfAt180': [round(100 * inner(y, DECK + 1.8), 2) for y in YS], 'innerHalfFlightDeck': [round(100 * min(inner(y, FLIGHT_Z + .02), inner(y, FLIGHT_Z + 1.78)), 2) for y in YS], 'ceilingAtCentre': [round(100 * (roof_z(y, 0) - WALL * .6), 2) for y in YS], 'bellyAtCentre': [round(100 * belly_z(0, y), 2) for y in YS], 'sideAtDeck': [round(100 * side_x(y, DECK + .01), 2) for y in YS]}}
os.makedirs(W, exist_ok=True); json.dump(OUTD, open(os.path.join(W, 'layout.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
files = {}
for p in PIECES: files.setdefault(p['file'], [0, 0]); files[p['file']][0] += 1; files[p['file']][1] += sum(len(f) - 2 for f in p['F'])
print('C3_LAYOUT pieces', len(PIECES), '| triangles', sum(v[1] for v in files.values()), '| files', len(files)); [print('  %-28s pieces %3d  tris %5d' % (k, v[0], v[1])) for k, v in sorted(files.items())]
print('  stair design', json.dumps(MECH[3]['design']), '| lift lower cm', OUTD['layout']['lift']['lowerCm'], '| gears', [(g['id'], g['strutLength'], g['underFloorDepth']) for g in GEARS])
