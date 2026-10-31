# ART-WORLD-03 P0 (Claude): build the greybox units of the mine_surface surroundings (CPU, numpy only).
#   near terrain   4 quadrant chunks of a 160 x 160 grid (8.125 m) over +-650 m; the pit block of the NW chunk is a spiral bench mesh
#                  (10 turns, bench = descending haul road) whose rim zone zips onto the block border nodes of the grid
#   far terrain    square rings from the near border (its 640 nodes, shared exactly) to +-8 km, zipped, 4 sector chunks
#   ground paint   the 6 installed VistaGround zone polygons copied verbatim (raw read) + the new ore / waste haul road ribbons
#   near refs      safety berms, banded scale poles, boulders, half-buried tyre delineators (greybox scale references)
# Outputs (work dir): mesh/<unit>.npz (V B-frame m, F, S slot index, UV per corner), obj/<unit>.obj (FBX face order), data/build.json,
# data/seams.json, data/collision_proposals.json, data/plan_height.npz (rasterised plan for the diagnostic map).
# Usage: python w03_build.py <source dir> <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w03_kit as K, exact_hull as EH
K.check_pins(ROOT, ['contract', 'importPlan', 'keepouts', 'portSnapshot', 'sun', 'checklist'])
for d in ('mesh', 'obj', 'data'):
    os.makedirs(os.path.join(WORK, d), exist_ok=True)
G = K.Ground(ROOT)
SLOTS = {'regolith': 'MI_W01_MoonRegolith', 'rock': 'MI_W01_MinePitRock', 'bench': 'MI_AGP005B_VHaulRoad', 'dumptop': 'MI_AGP005B_VGravel',
         'gravel': 'MI_AGP005B_VGravel', 'haul': 'MI_AGP005B_VHaulRoad', 'pond': 'MI_AGP005B_VPond', 'berm': 'MI_AGP005B_VGravel',
         'boulder': 'MI_AGP005B_VRock', 'boulderDark': 'MI_AGP005B_VRockDark', 'tyre': 'MI_AGP005B_VTyre', 'poleY': 'MI_AGP005B_HazardYellow',
         'poleK': 'MI_AGP005B_HazardBlack'}
UVM = 4.0


def orient_up(V, F):
    T = V[F]; nz = (T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 1, 1] - T[:, 0, 1]) * (T[:, 2, 0] - T[:, 0, 0])
    F = F.copy(); F[nz < 0] = F[nz < 0][:, [0, 2, 1]]; return F


def tri_slope_deg(V, F):
    T = V[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]
    return np.degrees(np.arccos(np.clip(np.abs(n[:, 2]), 0, 1)))


def classify(V, F, base):
    """terrain slots: dump faces / tops, ramp, dam, natural rock vs regolith by slope; pit triangles keep their given slot"""
    c = V[F].mean(1); sl = tri_slope_deg(V, F); S = np.array(base, object)
    free = S == None
    dump_in = K.rrect_sdf(c[:, :2], K.DUMP['c'], K.DUMP['half'], K.DUMP['corner']) < 1.0
    R = K.DUMP_RAMP; a, b = np.array(R['a']), np.array(R['b']); u = (b - a) / np.linalg.norm(b - a); s = (c[:, :2] - a) @ u
    ramp = (np.abs((c[:, :2] - a) @ np.array([-u[1], u[0]])) <= R['hw']) & (s >= 0) & (s <= np.linalg.norm(b - a))
    dpond = K.poly_dist(c[:, :2], G.pond); dam = (dpond > K.DAM['flat']) & (dpond < K.DAM['flat'] + K.DAM['rise'] + K.DAM['crest'] + K.DAM['fall'])
    S[free & dump_in] = np.where(sl[free & dump_in] > 20, 'rock', 'dumptop')
    S[free & ramp] = 'bench'
    S[free & ~dump_in & ~ramp & dam] = 'dumptop'
    rest = free & ~dump_in & ~ramp & ~dam
    S[rest] = np.where(sl[rest] > 28, 'rock', 'regolith')
    return list(S)


# ------------------------------------------------------------------ near grid
n1 = K.NCELL + 1; xs = K.grid_x(np.arange(n1)); GX, GY = np.meshgrid(xs, xs, indexing='xy')     # node (kx, ky) -> GX[ky, kx]
GP = np.c_[GX.ravel(), GY.ravel()]; GH = G.height(GP)
NV = [np.c_[GP, GH]]; gid = lambda kx, ky: ky * n1 + kx; nG = n1 * n1
kx0, kx1, ky0, ky1 = K.PIT['block']
inblock = lambda cx, cy: kx0 <= cx < kx1 and ky0 <= cy < ky1
near_tris = {q: [] for q in ('SW', 'SE', 'NW', 'NE')}; near_slot = {q: [] for q in near_tris}
for cy in range(K.NCELL):
    for cx in range(K.NCELL):
        if inblock(cx, cy):
            continue
        a, b, c, d = gid(cx, cy), gid(cx + 1, cy), gid(cx + 1, cy + 1), gid(cx, cy + 1)
        q =('S' if cy < K.NCELL // 2 else 'N') + ('W' if cx < K.NCELL // 2 else 'E')
        near_tris[q].append((a, b, c, d)); near_slot[q].append(None)
# diagonal per cell: the one whose midpoint best matches the height function at the cell centre
cells = {q: np.array(near_tris[q], int) for q in near_tris}
allc = np.vstack(list(cells.values())); cen = 0.5 * (NV[0][allc[:, 0], :2] + NV[0][allc[:, 2], :2]); hcen = G.height(cen)
z = NV[0][:, 2]; e_ac = np.abs(hcen - 0.5 * (z[allc[:, 0]] + z[allc[:, 2]])); e_bd = np.abs(hcen - 0.5 * (z[allc[:, 1]] + z[allc[:, 3]]))
use_ac = dict(zip(map(tuple, allc), e_ac <= e_bd))

# ------------------------------------------------------------------ pit block (spiral benches)
ring, th0, delta = K.pit_block(); Kn = len(ring); T = K.PIT['turns']; J = T * Kn; P_, B_, h_, rho0 = K.PIT['P'], K.PIT['B'], K.PIT['h'], K.PIT['rho0']
DIR = K.PIT['dir']; phi = lambda j: 2 * np.pi * (j // Kn) + delta[j % Kn]
pitV, pitSlotTris = [], []
base = nG


def addv(pts):
    global base
    i0 = base + sum(len(p) for p in pitV); pitV.append(np.asarray(pts, float)); return i0


js = np.arange(J + 1); ph = np.array([phi(j) for j in js]); ang = th0 + DIR * np.mod(ph, 2 * np.pi)
rho_o = rho0 - P_ * ph / (2 * np.pi); zr = K.GG - h_ * ph / (2 * np.pi)
o_i0 = addv(np.c_[K.pit_point(rho_o, ang), zr]); n_i0 = addv(np.c_[K.pit_point(rho_o - B_, ang), zr])
O = lambda j: o_i0 + j; N_ = lambda j: n_i0 + j
gj = np.arange(1, Kn); g_i0 = addv(np.c_[K.pit_point(rho0 - B_ * ph[gj] / (2 * np.pi), ang[gj]), np.full(len(gj), K.GG)])
Gv = lambda j: O(0) if j == 0 else (N_(0) if j == Kn else g_i0 + j - 1)
fj = np.arange(J - Kn + 1, J); rf = rho_o[fj] - B_ - (P_ - B_) * (ph[J] - ph[fj]) / (2 * np.pi)
f_i0 = addv(np.c_[K.pit_point(rf, ang[fj]), np.full(len(fj), zr[J])])
Fv = lambda j: O(J) if j == J - Kn else (N_(J) if j == J else f_i0 + j - (J - Kn + 1))
quads = []
for j in range(J):
    quads.append(((O(j), O(j + 1), N_(j + 1), N_(j)), 'bench'))                                  # bench = haul road
for j in range(J - Kn):
    quads.append(((N_(j), N_(j + 1), O(j + Kn + 1), O(j + Kn)), 'rock'))                           # 70 deg face
for j in range(J - Kn, J):
    quads.append(((N_(j), N_(j + 1), Fv(j + 1), Fv(j)), 'rock'))                                   # last face down to the floor
for j in range(Kn):
    quads.append(((Gv(j), Gv(j + 1), O(j + 1), O(j)), 'rock'))                                     # first face up to the ground rim
bnd = [gid(*ring[k]) for k in range(Kn)]
for j in range(Kn - 1):
    quads.append(((Gv(j), bnd[j], bnd[j + 1], Gv(j + 1)), None))                                    # rim zone (ground, classified later)
pent = (Gv(Kn - 1), bnd[Kn - 1], bnd[0], O(0), N_(0))                                               # closes the zone at the entrance
floor_loop = [Fv(j) for j in range(J - Kn, J + 1)]
ALLV = np.vstack([NV[0]] + pitV)
fl = ALLV[floor_loop]; cfl = fl[:, :2].mean(0); fc = addv(np.array([[cfl[0], cfl[1], zr[J]]])); ALLV = np.vstack([NV[0]] + pitV)
pit_tris, pit_slots = [], []
for qd, sl in quads:
    q = [v for i, v in enumerate(qd) if qd[i] != qd[(i + 1) % len(qd)]]
    for k in range(1, len(q) - 1):
        pit_tris.append((q[0], q[k], q[k + 1])); pit_slots.append(sl)
for k in range(1, len(pent) - 1):
    pit_tris.append((pent[0], pent[k], pent[k + 1])); pit_slots.append(None)
for a, b in zip(floor_loop[:-1], floor_loop[1:]):
    pit_tris.append((fc, a, b)); pit_slots.append('bench')
pit_tris.append((fc, floor_loop[-1], floor_loop[0])); pit_slots.append('bench')
pit_tris = np.array(pit_tris, int)
if DIR < 0:                                                         # built in the descent order: a clockwise spiral mirrors the winding
    pit_tris = pit_tris[:, ::-1]
pa =(lambda T3: (T3[:, 1, 0] - T3[:, 0, 0]) * (T3[:, 2, 1] - T3[:, 0, 1]) - (T3[:, 1, 1] - T3[:, 0, 1]) * (T3[:, 2, 0] - T3[:, 0, 0]))(ALLV[pit_tris])
if not np.all(pa > 1e-6):
    bad = np.nonzero(pa <= 1e-6)[0]
    raise SystemExit('pit mesh: %d triangles not counter-clockwise in plan (folded or degenerate): %s' % (len(bad), [(int(i), pit_slots[i], float(pa[i]), ALLV[pit_tris[i]].round(2).tolist()) for i in bad[:6]]))

# assemble near chunks
NEARU = {}
for q in ('SW', 'SE', 'NW', 'NE'):
    tl, sl = [], []
    for a, b, c, d in cells[q]:
        if use_ac[(a, b, c, d)]:
            tl += [(a, b, c), (a, c, d)]
        else:
            tl += [(a, b, d), (b, c, d)]
        sl += [None, None]
    if q == 'NW':
        tl += [tuple(t) for t in pit_tris]; sl += pit_slots
    F = orient_up(ALLV, np.array(tl, int)); NEARU[q] = (F, classify(ALLV, F, sl))

# ------------------------------------------------------------------ far rings
rings = [(K.NEAR, K.NCELL)]
while rings[-1][0] < K.FAR:
    s, c = rings[-1]; d = 2 * s / c; q = 1.05 if s < 1900 else 1.17
    sn = min(K.FAR, s + d); cn = min(c, max(6, int(round(2 * sn / (d * q)))))
    if K.FAR - sn < 0.35 * d * q:
        sn = K.FAR
    rings.append((sn, cn))


def ring_pts(s, c):
    t = np.arange(c) * (2 * s / c) - s
    return np.vstack([np.c_[t, np.full(c, -s)], np.c_[np.full(c, s), t], np.c_[-t, np.full(c, s)], np.c_[np.full(c, -s), -t]])


r0 = [gid(k, 0) for k in range(K.NCELL)] + [gid(K.NCELL, k) for k in range(K.NCELL)] + [gid(k, K.NCELL) for k in range(K.NCELL, 0, -1)] + [gid(0, k) for k in range(K.NCELL, 0, -1)]
assert np.array_equal(ALLV[r0, :2], ring_pts(K.NEAR, K.NCELL)), 'far ring 0 differs from the near border'
FV = [ALLV[r0]]; ids = [np.arange(len(r0))]; off = len(r0)
for s, c in rings[1:]:
    p = ring_pts(s, c); FV.append(np.c_[p, G.height(p)]); ids.append(np.arange(off, off + len(p))); off += len(p)
FARV = np.vstack(FV); ftris = []
for A, Bn in zip(ids[:-1], ids[1:]):
    na, nb = len(A), len(Bn); i = j = 0
    while i < na or j < nb:
        if j >= nb or (i < na and (i + 1) / na <= (j + 1) / nb):
            ftris.append((A[i % na], A[(i + 1) % na], Bn[j % nb])); i += 1
        else:
            ftris.append((A[i % na], Bn[(j + 1) % nb], Bn[j % nb])); j += 1
FF = orient_up(FARV, np.array(ftris, int)); cen = FARV[FF].mean(1); angd = np.degrees(np.arctan2(cen[:, 1], cen[:, 0])) % 360
sector = np.where((angd >= 315) | (angd < 45), 'E', np.where(angd < 135, 'N', np.where(angd < 225, 'W', 'S')))
FARU = {q: (FF[sector == q], classify(FARV, FF[sector == q], [None] * int((sector == q).sum()))) for q in ('S', 'E', 'N', 'W')}

# ------------------------------------------------------------------ ground paint
def ear(poly):
    P = np.asarray(poly, float)[:, :2]; idx = list(range(len(P))); area = 0.5 * sum(P[i, 0] * P[(i + 1) % len(P), 1] - P[(i + 1) % len(P), 0] * P[i, 1] for i in idx)
    if area < 0:
        idx = idx[::-1]
    out = []
    while len(idx) > 3:
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]; pa, pb, pc = P[a], P[b], P[c]
            if (pb[0] - pa[0]) * (pc[1] - pa[1]) - (pb[1] - pa[1]) * (pc[0] - pa[0]) <= 1e-12:
                continue
            others = [P[m] for m in idx if m not in (a, b, c)]

            def inside(p):
                d1 = (pb[0] - pa[0]) * (p[1] - pa[1]) - (pb[1] - pa[1]) * (p[0] - pa[0]); d2 = (pc[0] - pb[0]) * (p[1] - pb[1]) - (pc[1] - pb[1]) * (p[0] - pb[0])
                d3 = (pa[0] - pc[0]) * (p[1] - pc[1]) - (pa[1] - pc[1]) * (p[0] - pc[0]); return d1 >= 0 and d2 >= 0 and d3 >= 0
            if not any(inside(p) for p in others):
                out.append((a, b, c)); idx.pop(k); break
    out.append(tuple(idx)); return out


def ribbon(nodes, widths, z, start=None):
    P = np.asarray(nodes, float); n = len(P); D = np.diff(P, axis=0); D /= np.linalg.norm(D, axis=1)[:, None]; Nn = np.c_[-D[:, 1], D[:, 0]]
    L, R = [], []
    for i in range(n):
        if i == 0:
            m, s = Nn[0], 1.0
        elif i == n - 1:
            m, s = Nn[-1], 1.0
        else:
            m = Nn[i - 1] + Nn[i]; m /= np.linalg.norm(m); s = 1.0 / (m @ Nn[i])
        L.append(P[i] + m * widths[i] / 2 * s); R.append(P[i] - m * widths[i] / 2 * s)
    if start is not None:                                     # node 0 edges given (pit entrance cross-section, across the road)
        a, b = np.asarray(start[0], float), np.asarray(start[1], float)
        c = abs((b - a) @ D[0]) / np.linalg.norm(b - a)                # radial cross-section of an elliptic pit: skewed, never along the road
        assert c < 0.6, 'entrance cross-section is not across the road (cos %.2f)' % c
        L[0], R[0] = (a, b) if (a - P[0]) @ Nn[0] > 0 else (b, a)
    V = np.array([[p[0], p[1], z] for p in L] + [[p[0], p[1], z] for p in R]); F = []
    for i in range(n - 1):
        F += [(i, i + 1, n + i + 1), (i, n + i + 1, n + i)]
    T = V[np.array(F)]; a2 = (T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 1, 1] - T[:, 0, 1]) * (T[:, 2, 0] - T[:, 0, 0])
    assert (a2 < 0).all() or (a2 > 0).all(), 'ribbon quad twisted'
    return V, np.array(F, int)


PV, PF, PS, PSRC = [], [], [], []
# the installed service-road polygons 4 and 5 overlap by 1.37 mm2 (float32: polygon 4's lower edge runs from y 66.0000076 at x -114 to
# 66.0 at x 64, polygon 5's upper edge is level at 66.0000076); move polygon 5's corner (-106, 66.0000076) one float32 step to 66.0 so the
# copy has a 7 um gap instead of the overlap. Every other installed coordinate is copied bit for bit.
SNAP = {'installedPolygonIndex': 5, 'fromB': [-106.0, float(np.float32(66.0000076)), float(np.float32(-2.085))], 'toB': [-106.0, 66.0, float(np.float32(-2.085))],
        'reason': 'installed VistaGround polygons 4 / 5 overlap 1.37 mm2 (float32 rounding); one-step snap leaves a 7.6 um gap'}
for zn in G.zones:
    if zn['index'] == SNAP['installedPolygonIndex']:
        k = np.nonzero((zn['B'] == np.array(SNAP['fromB'])).all(1))[0]; assert len(k) == 1, 'installed polygon 5 changed'
        zn = dict(zn, B=zn['B'].copy()); zn['B'][k[0]] = SNAP['toB']
    i0 = sum(len(v) for v in PV); PV.append(zn['B']); tri = ear(zn['B'])
    PF += [(i0 + a, i0 + b, i0 + c) for a, b, c in tri]; key = {'MI_AGP005B_VGravel': 'gravel', 'MI_AGP005B_VHaulRoad': 'haul', 'MI_AGP005B_VPond': 'pond'}[zn['slot']]
    PS += [key] * len(tri); PSRC.append({'installedPolygonIndex': zn['index'], 'slot': zn['slot'], 'vertices': len(zn['B']), 'triangles': len(tri),
                                         **({'deviation': SNAP} if zn['index'] == SNAP['installedPolygonIndex'] else {})})
o0, n0, _ = K.pit_entrance(); cap = float(np.linalg.norm(o0 - n0))
for nm, nodes, wd, zz, st in (('oreRoad', G.ore, [cap, cap, cap] + [K.ORE_ROAD['width']] * (len(G.ore) - 3), K.ORE_ROAD['z'], (o0, n0)),
                              ('wasteRoad', K.WASTE_ROAD['nodes'], [K.WASTE_ROAD['width']] * len(K.WASTE_ROAD['nodes']), K.WASTE_ROAD['z'], None)):
    V, F = ribbon(nodes, wd, zz, st); i0 = sum(len(v) for v in PV); PV.append(V); PF += [tuple(f + i0) for f in F]; PS += ['haul'] * len(F)
    PSRC.append({'newRibbon': nm, 'nodesB': [list(map(float, p)) for p in nodes], 'widths': wd, 'z': zz, 'triangles': len(F)})
PAINTV = np.vstack(PV); PAINTF = orient_up(PAINTV, np.array(PF, int))

# ------------------------------------------------------------------ near refs
RV, RF, RS, REL = [], [], [], []


def add_ref(V, F, slots, eid, role, proxy):
    i0 = sum(len(v) for v in RV); RV.append(np.asarray(V, float)); RF.extend([tuple(np.asarray(f) + i0) for f in F]); RS.extend(slots if isinstance(slots, list) else [slots] * len(F))
    REL.append({'id': eid, 'role': role, 'proxy': proxy, 'triangles': len(F), 'boundsB': [np.min(V, 0).tolist(), np.max(V, 0).tolist()]})


def convex_mesh(points):
    Pu, Fh, _ = EH.hull(points); return Pu, [tuple(f) for f in Fh]


for eid, a, b in (('berm_north', (-52.0, 81.0), (52.0, 81.0)), ('berm_west', (-68.0, -62.0), (-68.0, 62.0))):
    a, b = np.array(a), np.array(b); u = (b - a) / np.linalg.norm(b - a); n = np.array([-u[1], u[0]]); pts = []
    for p, e in ((a, -1), (b, 1)):
        for side in (-1, 1):
            q = p + e * 3.0 * u; pts.append([*(q + side * 2.7 * n), K.GG - 0.3])
            pts.append([*(p + side * 0.5 * n), K.GG + 1.8])
    V, F = convex_mesh(pts); add_ref(V, F, 'berm', eid, 'solid', 'convex')
for i, (px, py) in enumerate([(-45.0, 88.0), (-15.0, 88.0), (15.0, 88.0), (45.0, 88.0), (-75.0, -40.0), (-75.0, 40.0)]):   # seen ahead / left on landing
    hs, zb, bands = 0.2, K.GG - 0.5, 8; zs = [zb] + [K.GG + k for k in range(1, bands + 1)]
    V = []; F = []; S = []
    for z_ in zs:
        V += [[px - hs, py - hs, z_], [px + hs, py - hs, z_], [px + hs, py + hs, z_], [px - hs, py + hs, z_]]
    for k in range(len(zs) - 1):
        for s in range(4):
            a, b = 4 * k + s, 4 * k + (s + 1) % 4; F += [(a, b, b + 4), (a, b + 4, a + 4)]; S += ['poleY' if k % 2 == 0 else 'poleK'] * 2
    t = 4 * (len(zs) - 1); F += [(t, t + 1, t + 2), (t, t + 2, t + 3), (0, 2, 1), (0, 3, 2)]; S += ['poleY'] * 4
    add_ref(V, F, S, 'scale_pole_%02d' % i, 'solid', 'box')
rng = np.random.RandomState(2690); placed = []
kos = K.keepouts(ROOT)
while len(placed) < 64:
    r = rng.uniform(85, 520); a = rng.uniform(0, 2 * np.pi); c = np.array([r * math.cos(a), r * math.sin(a)])
    if G.flat_weight(c[None])[0] > 0.01 or G.pit_rim_distance(c[None])[0] < 25 or K.rrect_sdf(c[None], K.DUMP['c'], K.DUMP['half'], K.DUMP['corner'])[0] < 15:
        continue
    if K.poly_dist(c[None], G.pond)[0] < 50 or abs(c[0]) < 45 or any(np.hypot(*(c - p)) < 18 for p, _ in placed):
        continue
    sz = rng.uniform(0.8, 3.6) if rng.rand() < 0.8 else rng.uniform(3.6, 5.0); placed.append((c, sz))
for i, (c, sz) in enumerate(placed):
    rad = np.array([sz, sz * rng.uniform(0.6, 1.0), sz * rng.uniform(0.45, 0.8)]); rot = rng.uniform(0, 2 * np.pi)
    d = rng.normal(size=(14, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; p = d * rad * rng.uniform(0.85, 1.0, (14, 1))
    p[:, :2] = p[:, :2] @ np.array([[math.cos(rot), math.sin(rot)], [-math.sin(rot), math.cos(rot)]])
    foot = c + p[:, :2]; zmin = G.height(np.vstack([foot, c[None]])).min(); zc = G.height(c[None])[0]
    p[:, 2] += zc + 0.35 * rad[2]; p[:, 2] -= max(0.0, p[:, 2].min() - (zmin - 0.15))
    p[:, :2] += c; V, F = convex_mesh(p); add_ref(V, F, 'boulderDark' if i % 3 == 0 else 'boulder', 'boulder_%02d' % i, 'solid', 'convex')
seg = 16; tyres = []
for nodes, half in ((G.ore[1:], K.ORE_ROAD['width'] / 2), (K.WASTE_ROAD['nodes'], K.WASTE_ROAD['width'] / 2)):
    P = np.asarray(nodes, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    for k, s in enumerate(np.arange(12.0, L[-1] - 8.0, 30.0)):
        i = min(np.searchsorted(L, s) - 1, len(P) - 2); t = (s - L[i]) / (L[i + 1] - L[i]); c = P[i] + t * (P[i + 1] - P[i])
        u = (P[i + 1] - P[i]) / np.linalg.norm(P[i + 1] - P[i]); n = np.array([-u[1], u[0]]); c = c + (1 if k % 2 == 0 else -1) * (half + 2.3) * n
        if K.poly_dist(c[None], G.zones[0]['B'])[0] < 3 or G.pit_rim_distance(c[None])[0] < 6:
            continue
        tyres.append((c, u, n))
for i, (c, u, n) in enumerate(tyres):
    zc = K.GG + 0.15; V = []; F = []
    prof = [(1.0, -0.55), (1.8, -0.55), (1.8, 0.55), (1.0, 0.55)]
    keep = [k for k in range(seg) if max(math.sin(2 * np.pi * k / seg), math.sin(2 * np.pi * (k + 1) / seg)) * 1.8 + zc > K.GG - 0.25]
    for k in range(seg + 1):
        a = 2 * np.pi * k / seg
        for r_, w_ in prof:
            V.append([c[0] + u[0] * r_ * math.cos(a) + n[0] * w_, c[1] + u[1] * r_ * math.cos(a) + n[1] * w_, zc + r_ * math.sin(a)])
    for k in keep:
        for m in range(4):
            a, b = 4 * k + m, 4 * k + (m + 1) % 4; F += [(a, b, b + 4), (a, b + 4, a + 4)]
    used = sorted({v for f in F for v in f}); rid = {o: j for j, o in enumerate(used)}
    add_ref(np.array(V)[used], [tuple(rid[v] for v in f) for f in F], 'tyre', 'tyre_%02d' % i, 'decoration', None)
REFV = np.vstack(RV); REFF = np.array(RF, int)


# ------------------------------------------------------------------ corner normals: whole terrain (near + far together, so chunk borders
# shade continuously), angle-weighted, split where neighbouring faces differ by more than CREASE (bench / face edges stay hard)
CREASE = 32.0
CV = np.vstack([ALLV, FARV]); remap = np.arange(len(FARV)) + len(ALLV); remap[:len(r0)] = r0
TT = [NEARU[q][0] for q in ('SW', 'SE', 'NW', 'NE')] + [remap[FARU[q][0]] for q in ('S', 'E', 'N', 'W')]
cnt = [len(t) for t in TT]; TT = np.vstack(TT); PP = CV[TT]
fn = np.cross(PP[:, 1] - PP[:, 0], PP[:, 2] - PP[:, 0]); fn /= np.linalg.norm(fn, axis=1)[:, None]


def _ang(a, b, c):
    u, v = b - a, c - a; return np.arccos(np.clip((u * v).sum(1) / (np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1)), -1, 1))
ca = np.c_[_ang(PP[:, 0], PP[:, 1], PP[:, 2]), _ang(PP[:, 1], PP[:, 2], PP[:, 0]), _ang(PP[:, 2], PP[:, 0], PP[:, 1])].ravel()
cv = TT.ravel(); cf = np.repeat(np.arange(len(TT)), 3); order = np.argsort(cv, kind='stable'); _, starts = np.unique(cv[order], return_index=True)
CN = np.zeros((len(cv), 3)); cc = math.cos(math.radians(CREASE)); ends = np.r_[starts[1:], len(order)]
for s0, s1 in zip(starts, ends):
    idx = order[s0:s1]; f = fn[cf[idx]]; acc = ((f @ f.T) > cc).astype(float) * ca[idx][None, :] @ f
    CN[idx] = acc / np.linalg.norm(acc, axis=1)[:, None]
CN = CN.reshape(-1, 3, 3); TN = {}
for nm, part in zip([('near', q) for q in ('SW', 'SE', 'NW', 'NE')] + [('far', q) for q in ('S', 'E', 'N', 'W')], np.split(CN, np.cumsum(cnt)[:-1])):
    TN[nm] = part


def flat_normals(V, F):
    T3 = V[F]; n = np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]; return np.repeat(n[:, None, :], 3, axis=1)


# ------------------------------------------------------------------ write units
def uv_box(V, F):
    T3 = V[F]; nn = np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0]); ax = np.argmax(np.abs(nn), axis=1); pick = {0: (1, 2), 1: (0, 2), 2: (0, 1)}
    UV = np.zeros((len(F), 3, 2))
    for k, (a, b) in pick.items():
        m = ax == k; UV[m, :, 0] = T3[m][:, :, a] / UVM; UV[m, :, 1] = T3[m][:, :, b] / UVM
    return UV


units = []


def write_unit(name, group, V, F, S, extra, N=None):
    used = np.unique(F); rid = np.full(len(V), -1); rid[used] = np.arange(len(used)); Vu = V[used]; Fu = rid[F]
    order = [k for k in SLOTS if k in set(S)]; si = np.array([order.index(s) for s in S], int)
    np.savez(os.path.join(WORK, 'mesh', name + '.npz'), V=Vu, F=Fu, S=si, UV=uv_box(Vu, Fu), G=used, N=flat_normals(Vu, Fu) if N is None else N)
    with open(os.path.join(WORK, 'obj', name + '.obj'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('# %s - mine_surface AGP005B Blender frame, metres (UE cm = 100 * (y, x, z)); triangles in the FBX polygon order\n' % name)
        for v in Vu:
            fh.write('v %r %r %r\n' % tuple(float(x) for x in v))
        cur = None
        for f, k in zip(Fu, si):
            if k != cur:
                fh.write('usemtl %s\n' % SLOTS[order[k]]); cur = k
            fh.write('f %d %d %d\n' % tuple(int(i) + 1 for i in f))
    rec = {'unit': name, 'group': group, 'triangles': int(len(Fu)), 'vertices': int(len(Vu)), 'boundsB': [Vu.min(0).tolist(), Vu.max(0).tolist()],
           'slotKeys': order, 'slots': [SLOTS[k] for k in order], 'triangleSlots': {SLOTS[k]: int((si == j).sum()) for j, k in enumerate(order)},
           'npz': 'mesh/%s.npz' % name, 'obj': 'obj/%s.obj' % name}
    rec.update(extra); units.append(rec); return rec


for q in ('SW', 'SE', 'NW', 'NE'):
    F, S = NEARU[q]; write_unit('SM_W03_Near_%s' % q, 'nearTerrain', ALLV, F, S, {'contains': {'NW': ['spiral pit (150 m)', 'tailings dam'], 'NE': ['waste dump (3 x 10 m)', 'dump ramp']}.get(q, [])},
                                N=TN[('near', q)])
for q in ('S', 'E', 'N', 'W'):
    F, S = FARU[q]; write_unit('SM_W03_Far_%s' % q, 'farTerrain', FARV, F, S, {'contains': {'N': ['石脊 ridge'], 'S': [], 'E': [], 'W': []}[q] + ['far range 4.3 - 8 km']},
                               N=TN[('far', q)])
write_unit('SM_W03_GroundPaint', 'paint', PAINTV, PAINTF, PS, {'sources': PSRC})
write_unit('SM_W03_NearRefs', 'refs', REFV, REFF, RS, {'elements': REL})

# seams: near border (= far ring 0), near quadrant borders, far sector borders: shared node coordinates
seams = {'nearFarBorderNodesB': ALLV[r0].tolist(), 'nearFarBorderCount': len(r0),
         'rule': 'shared nodes are bit-identical in every unit that uses them; no LOD may move a border node (formal LOD: lock borders)',
         'farRings': [{'halfSizeM': float(s), 'nodesPerSide': int(c)} for s, c in rings]}
json.dump(seams, open(os.path.join(WORK, 'data', 'seams.json'), 'w', encoding='utf-8'), indent=1)

# collision proposals (installed state: every AGP005B piece NoCollision + Codex's six UBox contacts; all of these default off)
coll = []
for u in units:
    if u['group'] in ('nearTerrain', 'farTerrain'):
        coll.append({'id': 'W03_%s__surface' % u['unit'][7:], 'partIds': [u['unit']], 'shape': 'triangleSurface', 'source': 'LOD0 render triangles (complex as simple)',
                     'enabledByDefault': False, 'role': 'surface', 'note': 'only if Codex ever allows surface travel outside the apron; far chunks: never needed'})
for e in REL:
    if e['proxy'] is None:
        continue
    i = REL.index(e); i0 = sum(len(v) for v in RV[:i]); V = RV[i]
    row = {'id': 'W03_NearRefs__%s' % e['id'], 'partIds': ['SM_W03_NearRefs'], 'elementId': e['id'], 'role': e['role'], 'enabledByDefault': False}
    if e['proxy'] == 'box':
        mn, mx = V.min(0), V.max(0); row.update(shape='box', centre=((mn + mx) / 2).tolist(), half=((mx - mn) / 2).tolist(), axisX=[1, 0, 0], axisZ=[0, 0, 1])
    else:
        Pu, Fh, _ = EH.hull(V); used = sorted({k for f in Fh for k in f}); rid = {o: n for n, o in enumerate(used)}
        row.update(shape='convex', pointsB=[Pu[k].tolist() for k in used], hullFaces=[[rid[k] for k in f] for f in Fh], hullVertexCount=len(used))
    coll.append(row)
json.dump({'frame': 'mine_surface AGP005B Blender frame (metres)', 'installedState': 'all nine AGP005B pieces NoCollision; Codex six UBox contacts unchanged',
           'proposals': coll}, open(os.path.join(WORK, 'data', 'collision_proposals.json'), 'w', encoding='utf-8'), indent=1)
json.dump({'schema': 'w03-build/1', 'frame': 'mine_surface AGP005B Blender frame, metres; UE cm = 100 * (y, x, z)', 'GG': K.GG, 'units': units,
           'slots': SLOTS, 'pit': {k: (list(v) if isinstance(v, tuple) else v) for k, v in K.PIT.items()}, 'pitEntranceTheta': float(th0),
           'pitSteps': {'perTurn': Kn, 'turns': T}, 'dump': K.DUMP, 'dumpRamp': K.DUMP_RAMP, 'dam': K.DAM, 'oreRoadNodes': [list(map(float, p)) for p in G.ore],
           'wasteRoadNodes': K.WASTE_ROAD['nodes']}, open(os.path.join(WORK, 'data', 'build.json'), 'w', encoding='utf-8'), indent=1, default=float)
tot = {g: sum(u['triangles'] for u in units if u['group'] == g) for g in ('nearTerrain', 'farTerrain', 'paint', 'refs')}
print('W03_BUILD units', len(units), 'triangles', tot, 'far rings', len(rings), 'proposals', len(coll), flush=True)
