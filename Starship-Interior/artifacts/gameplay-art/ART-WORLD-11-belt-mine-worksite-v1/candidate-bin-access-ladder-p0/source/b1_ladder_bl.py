# MAIN691 (Claude): one caged service ladder on ore bin belt_mine/011 (installed OreBin611 visual, 12-sided wall r 10 m, vertices every 30 deg from
# azimuth 0), on the wall face centred at azimuth -15 deg, 1.6 m along the face towards the 0-deg corner. It runs from deck 008 (top z -2.05) to the
# roof eave (z 26.05) and hands over the eave onto the roof, about 4.7 m from the MAIN641 bridge ramp tip on the same roof.
# Site metres, +Z up (same frame as BinBridge637/ore-bin-bridge.obj and Mouth620/bench/site.npz). Writes the OBJ (groups 'rail' = ladder body,
# 'girder' = brackets / foot plates, i.e. the bridge's slots), checks, a supersampled single-grey composite over the MAIN665 berth-wide photo
# and an id-map of the new state.  Usage: blender -b -P b1_ladder_bl.py -- <site.npz> <bridge.obj> <photo.png> <out dir>
import sys, os, math, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, BOBJ, PHOTO, OUT = A[:4]; os.makedirs(OUT, exist_ok=True)
C0 = np.array([70.0, -90.0]); FACE_AZ = math.radians(-15.0); APO = 10.0 * math.cos(math.radians(15.0)); T_OFF = 1.6
n2 = np.array([math.cos(FACE_AZ), math.sin(FACE_AZ)]); t2 = np.array([-math.sin(FACE_AZ), math.cos(FACE_AZ)])     # outward normal, tangent (towards az 0)
N = np.array([*n2, 0.0]); Tg = np.array([*t2, 0.0]); Z = np.array([0, 0, 1.0])
FACEPT = np.array([*(C0 + APO * n2 + T_OFF * t2), 0.0])                                                            # wall face point (x, y) at the ladder axis
DECK, EAVE, WALL_LO, WALL_HI = -2.05, 26.05, 3.05, 25.85
RUNG_OFF, HALF_W = 0.20, 0.25                                                                                       # rung line 0.20 m off the face; stiles 0.50 m apart
TOP = EAVE + 1.10
_B = np.load(NPZ)['011'].astype(float)
def roof_at(x, y):                                                                                                  # highest bin-011 surface above (x, y)
    ab, ac = _B[:, 1] - _B[:, 0], _B[:, 2] - _B[:, 0]; cr = lambda a, b: a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]; den = cr(ab, ac); ok = np.abs(den) > 1e-9
    d = np.array([x, y]) - _B[:, 0, :2]; u = np.where(ok, cr(d, ac) / np.where(ok, den, 1), -1); v = np.where(ok, cr(ab, d) / np.where(ok, den, 1), -1)
    use = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9); return float(np.max((_B[:, 0, 2] + u * ab[:, 2] + v * ac[:, 2])[use]))
TRI = []; GRP = []
def box(c, ex, ey, ez, g):
    c = np.asarray(c, float); V = [c + sx * ex + sy * ey + sz * ez for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
    for f in F:
        q = [V[i] for i in f]; nrm = np.cross(q[1] - q[0], q[2] - q[0]); fc = sum(q) / 4
        if np.dot(nrm, fc - c) < 0: q = q[::-1]
        TRI.append([q[0], q[1], q[2]]); TRI.append([q[0], q[2], q[3]]); GRP.extend([g, g])
def bar(p0, p1, w, d, g, side=None):                                                                                # square-ish bar from p0 to p1, w across 'side', d across the third axis
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); ax = p1 - p0; L = np.linalg.norm(ax); ax /= L
    s = side if side is not None else (N if abs(np.dot(ax, N)) < 0.9 else Z); s = s - np.dot(s, ax) * ax; s /= np.linalg.norm(s); u = np.cross(ax, s)
    box((p0 + p1) / 2, ax * L / 2, s * w / 2, u * d / 2, g)
rl = FACEPT + N * RUNG_OFF                                                                                          # rung-line axis point (z = 0)
SL, SR = rl - Tg * HALF_W, rl + Tg * HALF_W
# stiles (70 x 70 mm) deck -> TOP, then gooseneck handrails over the eave onto the roof
for S in (SL, SR):
    bar(S + Z * (DECK + 0.01), S + Z * TOP, 0.07, 0.07, 'rail', side=Tg)
    back = S - N * (RUNG_OFF + 0.95); bar(S + Z * TOP - N * 0.035, back + Z * TOP, 0.07, 0.07, 'rail', side=Tg)   # 0.95 m in over the roof
    bar(back + Z * TOP, back + Z * (roof_at(back[0], back[1]) - 0.01), 0.07, 0.07, 'rail', side=Tg)                # down onto the roof, seated 10 mm
# rungs (32 mm) every 0.30 m from deck + 0.30 up to the eave level
z = DECK + 0.30; nr = 0
while z <= EAVE + 0.001:
    bar(SL + Z * z, SR + Z * z, 0.032, 0.032, 'rail', side=N); z += 0.30; nr += 1
# cage: flat-bar hoops (60 x 12 mm, 60 mm vertical) every 1.20 m from deck + 2.30 to TOP; radius 0.37 m centred 0.36 m in front of the rung line,
# spanning the front 230 deg between the stiles; five vertical straps (50 x 12 mm)
CC = rl + N * 0.36; R = 0.37; a0 = math.radians(-115); a1 = math.radians(115); K = 8
arc = lambda a: CC + R * (math.cos(a) * N + math.sin(a) * Tg)
hz = list(np.arange(DECK + 2.30, TOP - 0.01, 1.20)) + [TOP - 0.03]
for zz in hz:
    pts = [arc(a0 + (a1 - a0) * k / K) + Z * zz for k in range(K + 1)]
    for p, q in zip(pts[:-1], pts[1:]): bar(p, q, 0.06, 0.012, 'rail', side=Z)
    for e, S in ((pts[0], SL), (pts[-1], SR)): bar(e, S + Z * zz, 0.06, 0.012, 'rail', side=Z)               # hoop ends to the stiles
for a in np.linspace(math.radians(-70), math.radians(70), 5):
    p = arc(a); bar(p + Z * hz[0], p + Z * hz[-1], 0.05, 0.012, 'rail', side=(math.cos(a) * N + math.sin(a) * Tg))
# brackets every 2.4 m on the wall (z 3.6 .. 25.2), one per stile, embedded 10 mm in the wall; foot plates on the deck (embedded 10 mm)
nb = 0
for zz in np.arange(3.6, 25.3, 2.4):
    for S in (SL, SR): bar(S + Z * zz - N * 0.035, FACEPT + (S - rl) + Z * zz - N * 0.01, 0.06, 0.08, 'girder', side=Tg); nb += 1
for S in (SL, SR): box(S + Z * (DECK + 0.015) + N * 0.03, N * 0.12, Tg * 0.09, Z * 0.025, 'girder')
TRI = np.array(TRI); GRP = np.array(GRP)
with open(os.path.join(OUT, 'bin011-access-ladder.obj'), 'w', encoding='ascii', newline='\n') as f:
    f.write('# MAIN691 display proposal (Claude). Site metres; +Z up; same frame and winding as BinBridge637/ore-bin-bridge.obj.\n')
    for p in TRI.reshape(-1, 3): f.write('v %.6f %.6f %.6f\n' % tuple(p))
    for i, g in enumerate(GRP):
        if i == 0 or GRP[i - 1] != g: f.write('g ' + g + '\n')
        f.write('f %d %d %d\n' % (3 * i + 1, 3 * i + 2, 3 * i + 3))
# ---------------------------------------------------------------- scene + checks
S_ = np.load(NPZ); names = list(S_.keys()); tl = []; il = []
for i, k in enumerate(names): tl.append(S_[k].astype(float)); il += [i] * len(S_[k])
def objtris(path):
    V = []; F = []
    for l in open(path, encoding='ascii'):
        t = l.split()
        if not t: continue
        if t[0] == 'v': V.append([float(x) for x in t[1:4]])
        elif t[0] == 'f': F.append([int(x) - 1 for x in t[1:4]])
    return np.array(V)[np.array(F)]
BR = objtris(BOBJ); names += ['bridge', 'ladder']; tl += [BR, TRI]; il += [len(names) - 2] * len(BR) + [len(names) - 1] * len(TRI)
ALL = np.concatenate(tl); il = np.array(il)
mk = lambda T_: BVHTree.FromPolygons([tuple(p) for p in T_.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T_))], epsilon=0.0)
bvh_all = mk(ALL); bvh_scene = mk(np.concatenate(tl[:-1])); bvh_lad = mk(TRI)
over = bvh_lad.overlap(bvh_scene); ov_names = sorted({names[il[j]] for _, j in over})
outward = float(np.mean([np.dot(np.cross(t[1] - t[0], t[2] - t[0]), t.mean(0) - TRI.reshape(-1, 3).mean(0)) > 0 for t in TRI]))
roofz = []
for S in (SL, SR):
    b = S - N * (RUNG_OFF + 0.95); h = bvh_scene.ray_cast(Vector((b[0], b[1], 30.0)), Vector((0, 0, -1)), 10.0); roofz.append(round(h[0][2], 3) if h[0] else None)
bridgeTip = np.array([76.15, -87.0]); topXY = (SL[:2] + SR[:2]) / 2 - n2 * (RUNG_OFF + 0.95)
# ---------------------------------------------------------------- camera (MAIN665 berth-wide)
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_)
U_ = -U_ if U_[2] < 0 else U_; W, H = 1280, 720; fpx = 640 / math.tan(math.radians(26.0))
def proj(p): d = np.asarray(p) - E; return np.array([640 + fpx * np.dot(d, R_) / np.dot(d, F_), 360 - fpx * np.dot(d, U_) / np.dot(d, F_)])
pp = np.array([proj(p) for p in TRI.reshape(-1, 3)]); x0, y0 = np.floor(pp.min(0)).astype(int) - 2; x1, y1 = np.ceil(pp.max(0)).astype(int) + 2
x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W), min(y1, H)
import bpy
img = bpy.data.images.load(PHOTO); px = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)[::-1, :, :3]   # sRGB values 0..1, top row first
L = np.array([.64, .40, .65]); GREY = np.array([112, 116, 116]) / 255.0; SS = 4
cov = np.zeros((H, W)); col = np.zeros((H, W, 3)); ev = Vector(E); hits = []
for y in range(y0, y1):
    for x in range(x0, x1):
        for sy in range(SS):
            for sx in range(SS):
                d = F_ + R_ * ((x + (sx + .5) / SS - 640) / fpx) - U_ * ((y + (sy + .5) / SS - 360) / fpx); d /= np.linalg.norm(d)
                h = bvh_all.ray_cast(ev, Vector(d), 3000.0)
                if h[0] is not None and il[h[2]] == len(names) - 1:
                    nn = np.array(h[1]); nn = nn if np.dot(nn, d) < 0 else -nn
                    cov[y, x] += 1; col[y, x] += GREY * (.66 + .32 * max(0.0, float(np.dot(nn, L)))); hits.append(h[0][2])
m = cov > 0; col[m] /= cov[m][:, None]; a = cov / SS ** 2
after = px.copy(); after[m] = px[m] * (1 - a[m][:, None]) + col[m] * a[m][:, None]
def save(arr, path):
    im = bpy.data.images.new('o', W, H, alpha=False); rgba = np.concatenate([arr[::-1], np.ones((H, W, 1))], axis=2); im.pixels[:] = rgba.ravel().tolist()
    im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
save(after, os.path.join(OUT, 'berth-wide_after_720.png'))
np.save(os.path.join(OUT, 'ladder_cov.npy'), a.astype(np.float32))
dpt = float(np.dot(np.array([*(FACEPT[:2] + n2 * 0.4), 23.0]) - E, F_))
rep = {'triangles': int(len(TRI)), 'byGroup': {g: int((GRP == g).sum()) for g in sorted(set(GRP))}, 'rungs': nr, 'hoops': len(hz), 'brackets': nb,
       'faceAzimuthDeg': -15.0, 'alongFaceM': T_OFF, 'wallFacePointXY': FACEPT[:2].round(4).tolist(), 'rungLineOffsetM': RUNG_OFF, 'stileCentresXY': [SL[:2].round(4).tolist(), SR[:2].round(4).tolist()],
       'bottomAnchors': {'deckZ': DECK, 'footPlatesXY': [(S[:2] + n2 * 0.03).round(4).tolist() for S in (SL, SR)]},
       'topAnchors': {'eaveZ': EAVE, 'stileTopZ': round(TOP, 3), 'goosenecksXY': [(S[:2] - n2 * (RUNG_OFF + 0.95)).round(4).tolist() for S in (SL, SR)], 'roofZUnderGooseneck': roofz},
       'wallBrackets': {'zFrom': 3.6, 'zTo': 25.2, 'stepM': 2.4, 'embedM': 0.01},
       'topToBridgeRampTipM': round(float(np.linalg.norm(topXY - bridgeTip)), 2), 'overlapsWith': ov_names, 'outwardWindingShare': outward,
       'envelope': {'min': TRI.reshape(-1, 3).min(0).round(3).tolist(), 'max': TRI.reshape(-1, 3).max(0).round(3).tolist()},
       'screen': {'bbox': [int(x0), int(y0), int(x1), int(y1)], 'coveredPx': round(float(a.sum()), 1), 'pxOver50pct': int((a >= .5).sum()), 'visibleZ': [round(min(hits), 2), round(max(hits), 2)] if hits else None,
                  'pxPerMetreAtWall': round(fpx / dpt, 1)}}
json.dump(rep, open(os.path.join(OUT, 'trial.json'), 'w'), indent=1); print('LADDER_OK', json.dumps(rep['screen']), rep['triangles'], ov_names, outward, roofz)
