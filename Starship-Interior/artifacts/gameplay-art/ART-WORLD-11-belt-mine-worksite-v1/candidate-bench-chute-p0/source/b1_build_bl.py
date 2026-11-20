# MAIN706 (Claude): one short gravity chute from the 004 level-1 south lip (top 6.0, face y 126) down to an open receiving bin on deck 009 (top
# -2.05), with ore along the chute, a short falling stream and a heap in the bin. Site metres. Slots: 0 MI_W11_MineShell, 1 MI_W11_MineFrame,
# 2 MI_W13_RockLoose (the MAIN694 set). Checks: triangle overlaps against the installed scene (only the designed bearing contacts allowed);
# same-camera 720p composite: new-part sub-samples shaded with the real-frame light fit (MAIN704: lamp + fill, shell units) x material factor,
# existing sub-samples keep the real pixel. Usage: blender -b -P b1_build_bl.py -- <site.npz> <photo.png> <params.json> <out dir>
import sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, PH, PJ, OUT = A[:4]; os.makedirs(OUT, exist_ok=True); PRM = json.load(open(PJ))
rng = np.random.default_rng(706)
TR, SL, GP = [], [], []
def tri(a, b, c, s, g): TR.append([a, b, c]); SL.append(s); GP.append(g)
def quad(a, b, c, d, s, g): tri(a, b, c, s, g); tri(a, c, d, s, g)
def hexa(V, s, g, skip=()):
    """8 corners in box order (x0y0z0, x1y0z0, x1y1z0, x0y1z0, then z1 the same); faces outward; skip by name"""
    V = [np.array(v, float) for v in V]; c = sum(V) / 8
    F = {'bottom': [0, 3, 2, 1], 'top': [4, 5, 6, 7], 'south': [0, 1, 5, 4], 'north': [2, 3, 7, 6], 'west': [3, 0, 4, 7], 'east': [1, 2, 6, 5]}
    for nm, f in F.items():
        if nm in skip: continue
        q = [V[i] for i in f]
        if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), sum(q) / 4 - c) < 0: q = q[::-1]
        quad(*q, s, g)
def box(lo, hi, s, g, skip=()):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    hexa([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], s, g, skip)
X = PRM['x']; W = PRM['chuteInnerW']; WT = PRM['wallT']; WH = PRM['wallH']; FT = PRM['floorT']
P0, P1 = np.array(PRM['floorTopStart']), np.array(PRM['floorTopEnd'])           # floor top centre line (y, z)
d = (P1 - P0) / np.linalg.norm(P1 - P0); nUp = np.array([d[1], -d[0]]); nUp = nUp if nUp[1] > 0 else -nUp
L = float(np.linalg.norm(P1 - P0))
yz = lambda t, h: P0 + d * t + nUp * h                                           # along t, height h above the floor top
def slab(t0, t1, h0, h1, xa, xb, s, g, skip=()):
    a0, a1, b0, b1 = yz(t0, h0), yz(t1, h0), yz(t0, h1), yz(t1, h1)
    hexa([(xa, a0[0], a0[1]), (xb, a0[0], a0[1]), (xb, a1[0], a1[1]), (xa, a1[0], a1[1]), (xa, b0[0], b0[1]), (xb, b0[0], b0[1]), (xb, b1[0], b1[1]), (xa, b1[0], b1[1])], s, g, skip)
# chute: wear floor (frame), two shell side walls, a shell outer skin under the floor, a frame lip plate on the bench top
xi0, xi1 = X - W / 2, X + W / 2
slab(0, L, -FT, 0, xi0 - WT, xi1 + WT, 1, 'chuteFloor')
slab(0, L, 0, WH, xi0 - WT, xi0, 0, 'chuteWall', skip=('bottom',)); slab(0, L, 0, WH, xi1, xi1 + WT, 0, 'chuteWall', skip=('bottom',))
slab(L - 0.12, L, 0, WH * 0.6, xi0, xi1, 1, 'chuteTailLip', skip=('bottom', 'west', 'east'))   # low tail kicker = discharge edge
lp = PRM['lipPlate']; box((xi0 - WT, lp['y'][0], lp['z'][0]), (xi1 + WT, lp['y'][1], lp['z'][1]), 1, 'lipPlate', skip=('bottom',))
# chute legs (frame) at one station, bottoms 2 cm into the deck slab, open bottoms; one cross tie
tl = PRM['legStationT']; ly, lz = yz(tl, -FT); zf = PRM['deckTop'] - PRM['embedM']
for xc in (xi0 - WT - 0.12, xi1 + WT + 0.12):                                     # 2 cm clear of the chute sides (no coplanar contact)
    box((xc - 0.1, ly - 0.1, zf), (xc + 0.1, ly + 0.1, lz + 0.05), 1, 'legs', skip=('bottom',))
xl0, xl1 = xi0 - WT - 0.12, xi1 + WT + 0.12                                       # ties end at the leg centre lines (inside the legs)
box((xl0, ly - 0.06, lz - 0.24), (xl1, ly + 0.06, lz - 0.09), 1, 'legs')            # cross tie 1 cm under the chute's lowest point
box((xl0, ly - 0.06, zf + 1.2), (xl1, ly + 0.06, zf + 1.35), 1, 'legs')
# bin: skids (frame) on the deck, floor slab, walls (shell) with the south (camera) wall low, frame rim on the wall tops
B = PRM['bin']; bx0, bx1 = B['x'][0], B['x'][1]; by0, by1 = B['y'][0], B['y'][1]; t = B['wallT']; zfl = PRM['deckTop'] + B['skidH']; zb = B['backTop']; zs = B['frontTop']
for yc in (by0 + 0.4, by1 - 0.4): box((bx0 + 0.1, yc - 0.15, zf), (bx1 - 0.1, yc + 0.15, zfl), 1, 'skids', skip=('bottom', 'top'))
box((bx0, by0, zfl), (bx1, by1, zfl + B['floorT']), 0, 'binFloor')               # walls stand on the floor slab (wall bottoms not drawn)
zw = zfl + B['floorT']
zt = lambda y: zs + (zb - zs) * (y - by0) / (by1 - by0)                           # side-wall top slopes from front to back
box((bx0, by1 - t, zw), (bx1, by1, zb), 0, 'binWall', skip=('bottom',))          # back (north)
box((bx0, by0, zw), (bx1, by0 + t, zs), 0, 'binWall', skip=('bottom',))          # front (south, low)
for xa, xb in ((bx0, bx0 + t), (bx1 - t, bx1)):                                  # ends hidden inside the front / back walls and rims
    hexa([(xa, by0 + t, zw), (xb, by0 + t, zw), (xb, by1 - t, zw), (xa, by1 - t, zw), (xa, by0 + t, zt(by0 + t)), (xb, by0 + t, zt(by0 + t)), (xb, by1 - t, zt(by1 - t)), (xa, by1 - t, zt(by1 - t))], 0, 'binWall', skip=('bottom', 'south', 'north'))
rh = B['rimH']
box((bx0 - 0.03, by0 - 0.03, zs), (bx1 + 0.03, by0 + t + 0.03, zs + rh), 1, 'binRim', skip=('bottom',))
box((bx0 - 0.03, by1 - t - 0.03, zb), (bx1 + 0.03, by1 + 0.03, zb + rh), 1, 'binRim', skip=('bottom',))
# ore heap in the bin: height field inside the walls (1 cm off the inner faces), crest under the chute tail, repose slope, skirts to the floor
H = B['heap']; ix0, ix1, iy0, iy1 = bx0 + t + 0.01, bx1 - t - 0.01, by0 + t + 0.01, by1 - t - 0.01; zfloor = zfl + B['floorT']
gx, gy = np.linspace(ix0, ix1, 13), np.linspace(iy0, iy1, 13)
def hh(x, y):
    r = math.hypot(x - H['crest'][0], y - H['crest'][1]); return max(zfloor + 0.2, H['crest'][2] - H['slope'] * r)
Z = np.array([[hh(x, y) + (rng.uniform(-0.04, 0.04) if 0 < i < 12 and 0 < j < 12 else 0) for j, y in enumerate(gy)] for i, x in enumerate(gx)])
for i in range(12):
    for j in range(12):
        a, b, c, e = [np.array([gx[ii], gy[jj], Z[ii, jj]]) for ii, jj in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
        quad(a, b, c, e, 2, 'heap') if (i + j) % 2 == 0 else (tri(a, b, e, 2, 'heap'), tri(b, c, e, 2, 'heap'))
for k in range(12):
    for (p, q) in ((((gx[k], gy[0]), (gx[k + 1], gy[0])), ((k, 0), (k + 1, 0))), (((gx[k + 1], gy[-1]), (gx[k], gy[-1])), ((k + 1, 12), (k, 12))),
                   (((gx[0], gy[k + 1]), (gx[0], gy[k])), ((0, k + 1), (0, k))), (((gx[-1], gy[k]), (gx[-1], gy[k + 1])), ((12, k), (12, k + 1)))):
        (pa, pb), (ia, ib) = p, q
        quad(np.array([*pa, zfloor - 0.0]), np.array([*pb, zfloor - 0.0]), np.array([*pb, Z[ib]]), np.array([*pa, Z[ia]]), 2, 'heap')
# ore lumps: along the chute floor (bedded 2 cm), a short stream from the tail, a few on the lip / bench top
def lump(c, r, s=2, g='oreLumps'):
    c = np.array(c, float); V = [c + r * np.array(v) * rng.uniform(0.75, 1.2) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -0.7))]
    for (i, j, k) in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)):
        a, b, e = V[i], V[j], V[k]
        if np.dot(np.cross(b - a, e - a), (a + b + e) / 3 - c) < 0: b, e = e, b
        tri(a, b, e, s, g)
for tt in np.arange(0.35, L - 0.3, PRM['oreSpacing']):
    for xo in (-0.3, 0.0, 0.3):
        r = rng.uniform(0.16, 0.24); y_, z_ = yz(tt + rng.uniform(-0.1, 0.1), r * 0.55); lump((X + xo + rng.uniform(-0.08, 0.08), y_, z_), r, g='oreChute')
tail = yz(L, 0.15); crest = np.array(H['crest'])
for k, s_ in enumerate((0.25, 0.5, 0.75)):
    p = np.array([X + rng.uniform(-0.2, 0.2), tail[0] + (crest[1] - tail[0]) * s_, tail[1] + (crest[2] + 0.25 - tail[1]) * s_ ** 2]); lump(p, 0.17, g='oreStream')
for k in range(PRM['benchLumps']):
    lump((X + rng.uniform(-0.9, 0.9), rng.uniform(126.25, 127.2), PRM['benchTop'] + 0.12), rng.uniform(0.18, 0.28), g='oreBench')
NEW = np.array(TR, float); SLOT = np.array(SL); GRP = np.array(GP)
# ---- scene, overlaps
S = np.load(NPZ); names = list(S.keys()); ALLT = np.concatenate([S[k].astype(float) for k in names]); pid = np.concatenate([[k] * len(S[k]) for k in names])
mk = lambda T: BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
BS, BN = mk(ALLT), mk(NEW); ov = BN.overlap(BS)
designed = {('legs', '009'), ('skids', '009'), ('lipPlate', '004'), ('oreBench', '004')}
ovs = {}
for i, j in ov: key = (str(GRP[i]), str(pid[j])); ovs[key] = ovs.get(key, 0) + 1
bad = {'%s x %s' % k: v for k, v in ovs.items() if k not in designed}
# ---- composite
LT = PRM['light']; LQ = np.array(LT['lamp']); LA, LB, LF = LT['a_lamp_fill']; LS = np.array(LT['fillToward']); LS /= np.linalg.norm(LS)
K = PRM['materialFactor']; CH = {int(k): np.array(v) for k, v in PRM['chroma'].items()}
TA = np.concatenate([ALLT, NEW]); BA = mk(TA); nOld = len(ALLT)
def fn(T): n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
NA = fn(TA)
E = np.array([109.82372, -109.82372, 39.4383]); Pp, Yy = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(Pp) * math.cos(Yy), math.cos(Pp) * math.sin(Yy), math.sin(Pp)]); R_ = np.array([-math.sin(Yy), math.cos(Yy), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E)
def proj(p): dd = np.asarray(p) - E; z = dd @ F_; return np.array([640 + f * (dd @ R_) / z, 360 - f * (dd @ U_) / z])
import bpy
img = bpy.data.images.load(PH); px = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)[::-1, :, :3]
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= 0.0031308, l * 12.92, 1.055 * np.clip(l, 0, None) ** (1 / 2.4) - 0.055)
LIN = lin(px); OUTL = LIN.copy(); MASK = np.zeros((720, 1280)); GREYB = np.zeros((720, 1280)); GREYA = np.zeros((720, 1280))
q = np.array([proj(p) for p in NEW.reshape(-1, 3)]); x0, y0 = np.floor(q.min(0)).astype(int) - 3; x1, y1 = np.ceil(q.max(0)).astype(int) + 3
SS = 4; grp_px = {}
for yy in range(y0, y1):
    for xx in range(x0, x1):
        acc = np.zeros(3); m = 0
        for sy in range(SS):
            for sx in range(SS):
                dd = F_ + R_ * ((xx + (sx + .5) / SS - 640) / f) - U_ * ((yy + (sy + .5) / SS - 360) / f); dd /= np.linalg.norm(dd)
                h = BA.ray_cast(ev, Vector(dd), 3000.0)
                if h[0] is None or h[2] < nOld: acc += LIN[yy, xx]; continue
                k = h[2] - nOld; p = np.array(h[0]); n = NA[h[2]]; n = n if n @ dd < 0 else -n; v = LQ - p; dist = np.linalg.norm(v); lamp = max(0.0, float(n @ v)) / dist ** 3
                if lamp > 0 and BA.ray_cast(Vector(p + n * 0.02), Vector(v / dist), dist - 0.05)[0] is not None: lamp = 0.0
                sh = max(0.003, LA + LB * lamp + LF * max(0.0, float(n @ LS))); acc += K[str(SLOT[k])] * sh * CH[int(SLOT[k])]; m += 1
                grp_px[str(GRP[k])] = grp_px.get(str(GRP[k]), 0) + 1
        OUTL[yy, xx] = acc / SS ** 2; MASK[yy, xx] = m / SS ** 2
after = np.clip(srgb(OUTL), 0, 1)
def save(arr, path):
    im = bpy.data.images.new('o', 1280, 720, alpha=False); im.pixels[:] = np.concatenate([arr[::-1], np.ones((720, 1280, 1))], axis=2).ravel().tolist(); im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
save(after, os.path.join(OUT, 'berth-wide_after_720.png'))
lum = lambda a: (np.round(a * 255) @ [0.2126, 0.7152, 0.0722]); dl = lum(after) - lum(px)
mlum = {}
for g in sorted(set(GRP)): pass
rep = {'params': PRM, 'tris': int(len(NEW)), 'bySlot': {int(s): int((SLOT == s).sum()) for s in sorted(set(SLOT))}, 'byGroup': {g: int((GRP == g).sum()) for g in sorted(set(GRP))},
       'bounds': [NEW.reshape(-1, 3).min(0).round(3).tolist(), NEW.reshape(-1, 3).max(0).round(3).tolist()],
       'overlapsWithScene': {'%s x %s' % k: v for k, v in ovs.items()}, 'undesignedOverlaps': bad,
       'window': [int(x0), int(y0), int(x1), int(y1)], 'coveredPx_equiv': round(float(MASK.sum()), 1), 'subsamplesByGroup': grp_px,
       'changedPx>8': int((np.abs(dl) > 8).sum()), 'changedPx>20': int((np.abs(dl) > 20).sum()), 'brighterPx>20': int((dl > 20).sum()), 'darkerPx>20': int((dl < -20).sum()),
       'proj': {'lip': proj([X, 126.0, 6.0]).round(2).tolist(), 'tail': proj([X, *yz(L, 0)]).round(2).tolist(), 'binMouthC': proj([X, (by0 + by1) / 2, zb]).round(2).tolist(), 'binFoot': proj([X, by0, PRM['deckTop']]).round(2).tolist()},
       'chuteLenM': round(L, 3), 'chuteSlopeDeg': round(math.degrees(math.atan2(-d[1], -d[0])), 2)}
np.savez_compressed(os.path.join(OUT, 'mesh.npz'), NEW=NEW, SLOT=SLOT, GRP=GRP); np.save(os.path.join(OUT, 'mask.npy'), MASK)
json.dump(rep, open(os.path.join(OUT, 'build.json'), 'w'), indent=1); print('BUILD_OK', json.dumps({k: v for k, v in rep.items() if k != 'params'}))
