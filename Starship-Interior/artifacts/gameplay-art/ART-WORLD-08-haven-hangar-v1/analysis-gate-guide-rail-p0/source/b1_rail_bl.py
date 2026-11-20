# MAIN699 (Claude): one trial guide rail + guide seat at the -x end gate jamb of the haven FreightHangar (leaf group @Node3D@828, wpart_00584
# y -1400..0, x -4835..-4765, slides -y by 1420 cm into fixed jamb wpart_00568 x -4870..-4730, y -2400..-1400; light strip wpart_00615).
# UE cm, hangar local = world. Builds the parts (OBJ, groups 'rail' / 'seat'), checks the leaf sweep, and makes a 4x4-supersampled single-grey
# composite over the Access698 haven-glass 720p photo; also the open-gate visibility of the rail (leaf moved -1420 y).
# Usage: blender -b -P b1_rail_bl.py -- <k1_fbx dir> <lab dir> <photo.png> <out dir>
import sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; KD, LAB, PH, OUT = A[:4]; os.makedirs(OUT, exist_ok=True)
sys.dont_write_bytecode = True; sys.path.insert(0, KD); import k1_fbx
# ---------------------------------------------------------------- scene
names, tris = [], []
def load(SD, filt):
    MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8-sig')); byfbx = {}
    for p in MAN['parts']:
        if p.get('fbx') and p.get('slots') and filt(p): byfbx.setdefault(p['fbx'], []).append(p)
    for fb, plist in sorted(byfbx.items()):
        models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
        for p in plist:
            mm = models.get(p['id'])
            if mm is None: continue
            V = mm['V'] * [100, -100, 100] + p['origin']; C = mm['corners']; S = mm['starts']; T = []
            for a in range(len(S)):
                b = S[a + 1] if a + 1 < len(S) else len(C); ring = C[S[a]:b]
                for k in range(1, len(ring) - 1): T.append([V[ring[0]], V[ring[k]], V[ring[k + 1]]])
            if T: names.append(p['id'] + '|' + p.get('sourcePath', '')); tris.append(np.array(T))
load(os.path.join(LAB, 'SourceData', 'RuntimeWorld'), lambda p: np.all(np.array(p['boundsMax']) >= [-6000, -3000, -400]) and np.all(np.array(p['boundsMin']) <= [6000, 3000, 2500]))
load(os.path.join(LAB, 'SourceData'), lambda p: True)
LEAF = [i for i, n in enumerate(names) if '@Node3D@828/' in n]
# ---------------------------------------------------------------- trial parts (UE cm)
PT = []; PG = []
def box(lo, hi, g):
    lo, hi = np.array(lo, float), np.array(hi, float); c = (lo + hi) / 2
    V = [np.array([x, y, z]) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    for f in [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]:
        q = [V[i] for i in f]
        if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), sum(q) / 4 - c) < 0: q = q[::-1]
        PT.extend([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]); PG.extend([g, g])
FL = -163.0
# guide rail: flat base plate + rail head, in the 35 cm strip in front of the closed leaf (x -4765..-4730), from the jamb mouth to the meeting line
box([-4762, -1400, FL - 1], [-4733, -2, FL + 2], 'rail')                # base plate 29 cm wide, 2 cm proud (ends 2 cm short of the meeting line)
box([-4752, -1400, FL + 2], [-4743, -2, FL + 14], 'rail')               # rail head 9 x 12 cm
# guide seat at the jamb mouth, on the fixed frame's exposed inner sliver, straddling the rail (slot 13 cm wide, 15 cm high)
box([-4764, -1400, FL - 1], [-4755, -1310, FL + 75], 'seat')            # cheek on the leaf side (1 cm clear of the leaf sweep x -4765)
box([-4740, -1400, FL - 1], [-4731, -1310, FL + 75], 'seat')            # cheek on the hall side
box([-4764, -1400, FL + 16], [-4731, -1310, FL + 75], 'seat')           # bridge over the rail
box([-4764, -1405, FL - 1], [-4730, -1400, FL + 90], 'seat')            # back plate on the jamb end face (5 mm into the jamb)
PT = np.array(PT); PG = np.array(PG)
with open(os.path.join(OUT, 'gate-guide-rail.obj'), 'w', encoding='ascii', newline='\n') as f:
    f.write('# MAIN699 trial (Claude). UE cm, haven hangar local (= world, root wpart_00280 identity); outward winding in the UE (x, y, z) triple.\n')
    for p in PT.reshape(-1, 3): f.write('v %.3f %.3f %.3f\n' % tuple(p))
    for i, g in enumerate(PG):
        if i == 0 or PG[i - 1] != g: f.write('g ' + g + '\n')
        f.write('f %d %d %d\n' % (3 * i + 1, 3 * i + 2, 3 * i + 3))
# sweep check: leaf volume x -4835..-4765 over y -2820..0 must not meet the parts
sweepHit = bool(np.any((PT[..., 0] < -4765 - 1e-6) & (PT[..., 1] > -2820) & (PT[..., 2] > -170) & (PT[..., 2] < 1430)))
stripGap = float(min(-4724 - PT[..., 0].max(), 0) if False else (-4724 - PT[..., 0].max()))
# ---------------------------------------------------------------- render
mk = lambda T: BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
ids = np.concatenate([[i] * len(t) for i, t in enumerate(tris)] + [[len(names)] * len(PT)]); ALL = np.concatenate(tris + [PT]); bvh = mk(ALL)
open_tris = [t + [0, -1420, 0] if i in LEAF else t for i, t in enumerate(tris)]; bvh_open = mk(np.concatenate(open_tris + [PT]))
E = np.array([1266.193, 2310.751, 515.188]); P, Y = math.radians(-8.435337), math.radians(-120.825222)
F_ = np.array([math.cos(P) * math.cos(Y), math.cos(P) * math.sin(Y), math.sin(P)]); R_ = np.array([-math.sin(Y), math.cos(Y), 0.0]); U_ = np.array([-math.sin(P) * math.cos(Y), -math.sin(P) * math.sin(Y), math.cos(P)])
fpx = 640 / math.tan(math.radians(38.0))
def proj(p): d = np.asarray(p) - E; z = float(np.dot(d, F_)); return np.array([640 + fpx * np.dot(d, R_) / z, 360 - fpx * np.dot(d, U_) / z])
pp = np.array([proj(p) for p in PT.reshape(-1, 3)]); x0, y0 = np.floor(pp.min(0)).astype(int) - 2; x1, y1 = np.ceil(pp.max(0)).astype(int) + 2
x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, 1280), min(y1, 720)
import bpy
img = bpy.data.images.load(PH); px = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)[::-1, :, :3]
GREY = np.array([112, 116, 116]) / 255.0; L = np.array([0.30, 0.55, 0.78]); L /= np.linalg.norm(L); SS = 4; ev = Vector(E)
cov = np.zeros((720, 1280)); col = np.zeros((720, 1280, 3)); covOpen = 0.0; byG = {'rail': 0.0, 'seat': 0.0}; nP = len(names)
for y in range(y0, y1):
    for x in range(x0, x1):
        for sy in range(SS):
            for sx in range(SS):
                d = F_ + R_ * ((x + (sx + .5) / SS - 640) / fpx) - U_ * ((y + (sy + .5) / SS - 360) / fpx); d /= np.linalg.norm(d)
                h = bvh.ray_cast(ev, Vector(d), 1e6)
                if h[0] is not None and ids[h[2]] == nP:
                    nn = np.array(h[1]); nn = nn if np.dot(nn, d) < 0 else -nn; cov[y, x] += 1; col[y, x] += GREY * (.66 + .32 * max(0.0, float(np.dot(nn, L)))); byG[PG[h[2] - (len(ALL) - len(PT))]] += 1 / SS ** 2
                ho = bvh_open.ray_cast(ev, Vector(d), 1e6)
                if ho[0] is not None and ho[2] >= len(ALL) - len(PT): covOpen += 1 / SS ** 2
m = cov > 0; col[m] /= cov[m][:, None]; a = cov / SS ** 2; after = px.copy(); after[m] = px[m] * (1 - a[m][:, None]) + col[m] * a[m][:, None]
def save(arr, path):
    im = bpy.data.images.new('o', 1280, 720, alpha=False); im.pixels[:] = np.concatenate([arr[::-1], np.ones((720, 1280, 1))], axis=2).ravel().tolist()
    im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
save(after, os.path.join(OUT, 'haven-glass_after_720.png'))
depth = float(np.dot(np.array([-4748, -1360, -150]) - E, F_))
rep = {'triangles': int(len(PT)), 'byGroup': {g: int((PG == g).sum()) for g in ('rail', 'seat')}, 'leafSweepClear': not sweepHit, 'gapToLightStripXcm': round(stripGap, 1),
       'envelopeCm': {'min': PT.reshape(-1, 3).min(0).round(1).tolist(), 'max': PT.reshape(-1, 3).max(0).round(1).tolist()},
       'screen': {'bbox': [int(x0), int(y0), int(x1), int(y1)], 'coveredPx': round(float(a.sum()), 1), 'byGroupPx': {k: round(v, 1) for k, v in byG.items()}, 'pxOver50pct': int((a >= .5).sum()),
                  'pxPerMetre': round(fpx / (depth / 100), 1), 'depthM': round(depth / 100, 1)},
       'openGateCoveredPx': round(covOpen, 1)}
json.dump(rep, open(os.path.join(OUT, 'trial.json'), 'w'), indent=1); print('RAIL_OK', json.dumps(rep))
