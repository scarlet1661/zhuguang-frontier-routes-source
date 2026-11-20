# MAIN708 (Claude): same-camera mouth 720p static comparison (CPU, labelled). Before = the engineering MAIN701 ordinary-client capture
# (normal-r2/shipping/720/mouth.png). After = that frame with only the changed sub-samples replaced (4x4 per pixel, MAIN701 mouth camera):
# sub-samples that now see the new bracket take the turret colour sampled in the same frame, sub-samples on the new chord take the old chord
# colour, sub-samples uncovered by the removed chord stub take the stock capture (mouth-stock.png, same camera, no truss).
# Also an internal coplanar check of the slew mesh (new vs kept faces). Usage: blender -b -P c1_mouth_bl.py -- <MAIN701 src> <MAIN701 fbx> <heel.npz> <ev720 dir> <out dir>
import sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; SRC, FBX701, HN, EV, OUT = A[:5]; os.makedirs(OUT, exist_ok=True); sys.dont_write_bytecode = True; sys.path.insert(0, SRC); import c0_common as C
Y = C.Yard(FBX701); P = Y.P; H = np.load(HN); NEW, NG, NS = H['NEW'], H['NG'].astype(str), H['NS'].astype(int)
ROT_KEEP = list(range(444, 504)) + list(range(912, 972)); DROP = list(range(900, 912)); FIXED = [i for i in range(972) if i not in ROT_KEEP and i not in DROP]
S = np.load(os.path.join(C.EV, 'Mouth620', 'bench', 'site.npz')); scene = np.concatenate([S[k].astype(float) for k in S.keys() if k != 'reuse02']); ns = len(scene)
mk = lambda T: BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
TB = np.concatenate([scene, P]); keyB = [('s', i) for i in range(ns)] + [('y', i) for i in range(len(P))]
ida = FIXED + ROT_KEEP; TA = np.concatenate([scene, P[ida], NEW]); keyA = [('s', i) for i in range(ns)] + [('y', i) for i in ida] + [('n', i) for i in range(len(NEW))]
BB, BA = mk(TB), mk(TA); cam = C.mouth_camera(); f = 640 / math.tan(math.radians(cam['fov'] / 2)); ev = Vector(cam['eye'])
import bpy
def load(p):
    im = bpy.data.images.load(p); a = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[::-1, :, :3]; bpy.data.images.remove(im); return a
PH, ST = load(os.path.join(EV, 'mouth.png')), load(os.path.join(EV, 'mouth-stock.png'))
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= 0.0031308, l * 12.92, 1.055 * np.clip(l, 0, None) ** (1 / 2.4) - 0.055)
LP, LS = lin(PH), lin(ST)
pts = np.concatenate([NEW.reshape(-1, 3), P[DROP].reshape(-1, 3), P[444:468].reshape(-1, 3)]); q, _ = C.project(cam, pts)
x0, y0 = np.floor(q.min(0)).astype(int) - 4; x1, y1 = np.ceil(q.max(0)).astype(int) + 4; x1 = min(x1, 1280); y1 = min(y1, 720)
# first pass: sample the turret / old chord colours from full-coverage pixels of the real frame
SS = 4; LAB = {}
def keys_at(xx, yy):
    kb, ka = [], []
    for sy in range(SS):
        for sx in range(SS):
            d = cam['fw'] + cam['rt'] * ((xx + (sx + .5) / SS - 640) / f) - cam['up'] * ((yy + (sy + .5) / SS - 360) / f); d /= np.linalg.norm(d)
            hb = BB.ray_cast(ev, Vector(d), 3000.0); ha = BA.ray_cast(ev, Vector(d), 3000.0)
            kb.append(norm(keyB[hb[2]]) if hb[0] is not None else ('sky', 0)); ka.append(norm(keyA[ha[2]]) if ha[0] is not None else ('sky', 0))
    return kb, ka
def norm(k):                                                                                          # the new chord lies on the old chord axis / section: same surface
    if k[0] == 'y' and 900 <= k[1] < 912: return ('chord', 0)
    if k[0] == 'n' and NG[k[1]] == 'lowerChord': return ('chord', 0)
    return k
TURR, CHRD = [], []
# sample turret colours over a wider window (turret faces 444-467) and chord colours along the whole old chord 900-911
qt, _ = C.project(cam, P[444:468].reshape(-1, 3)); qc, _ = C.project(cam, P[900:912].reshape(-1, 3))
for (lo, hi, want, acc) in ((qt.min(0), qt.max(0), range(444, 468), TURR), (qc.min(0), qc.max(0), range(900, 912), CHRD)):
    for yy in range(max(0, int(lo[1]) - 1), min(720, int(hi[1]) + 2)):
        for xx in range(max(0, int(lo[0]) - 1), min(1280, int(hi[0]) + 2), 1 if acc is TURR else 3):
            d = cam['fw'] + cam['rt'] * ((xx + .5 - 640) / f) - cam['up'] * ((yy + .5 - 360) / f); d /= np.linalg.norm(d)
            ok = True
            for dx, dy in ((-.35, -.35), (.35, -.35), (-.35, .35), (.35, .35)):
                dd = cam['fw'] + cam['rt'] * ((xx + .5 + dx - 640) / f) - cam['up'] * ((yy + .5 + dy - 360) / f); dd /= np.linalg.norm(dd); h = BB.ray_cast(ev, Vector(dd), 3000.0)
                if h[0] is None or keyB[h[2]][0] != 'y' or keyB[h[2]][1] not in want: ok = False; break
            if ok: acc.append(LP[yy, xx])
cT = np.median(np.array(TURR), 0) if TURR else np.array([0.002, 0.002, 0.002]); cC = np.median(np.array(CHRD), 0) if CHRD else np.array([0.02, 0.012, 0.004])
OUTL = LP.copy(); changed = np.zeros((720, 1280)); stats = {'bracketSub': 0, 'chordSub': 0, 'revealedSub': 0}
for yy in range(y0, y1):
    for xx in range(x0, x1):
        kb, ka = keys_at(xx, yy)
        if kb == ka: continue
        acc = np.zeros(3)
        for b_, a_ in zip(kb, ka):
            if b_ == a_: acc += LP[yy, xx]
            elif a_[0] == 'n': acc += cT; stats['bracketSub'] += 1
            elif a_[0] == 'chord': acc += cC; stats['chordSub'] += 1
            else: acc += LS[yy, xx]; stats['revealedSub'] += 1
        OUTL[yy, xx] = acc / SS ** 2; changed[yy, xx] = sum(1 for b_, a_ in zip(kb, ka) if b_ != a_) / SS ** 2
after = np.clip(srgb(OUTL), 0, 1)
im = bpy.data.images.new('o', 1280, 720, alpha=False); im.pixels[:] = np.concatenate([after[::-1], np.ones((720, 1280, 1))], axis=2).ravel().tolist(); im.filepath_raw = os.path.join(OUT, 'mouth_after708_720.png'); im.file_format = 'PNG'; im.save()
lum = lambda a: np.round(a * 255) @ [0.2126, 0.7152, 0.0722]; dl = lum(after) - lum(PH)
# coplanar check inside the slew mesh: new faces vs kept rotating faces and each other (same plane +-1 mm, overlapping interiors)
K_ = np.concatenate([P[ROT_KEEP], NEW]); kind = ['k'] * len(ROT_KEEP) + ['n'] * len(NEW)
nrm = np.cross(K_[:, 1] - K_[:, 0], K_[:, 2] - K_[:, 0]); area = 0.5 * np.linalg.norm(nrm, axis=1); nrm = nrm / np.linalg.norm(nrm, axis=1)[:, None]
W_ = np.array([[1 / 3, 1 / 3, 1 / 3], [.6, .2, .2], [.2, .6, .2], [.2, .2, .6]]); cop = []
for i in range(len(K_)):
    if kind[i] != 'n': continue
    for j in range(len(K_)):
        if j == i or (kind[j] == 'n' and j < i): continue
        if abs(abs(nrm[i] @ nrm[j]) - 1) > 1e-6 or abs((K_[j][0] - K_[i][0]) @ nrm[i]) > 1e-3: continue
        u = np.cross(nrm[i], [0, 0, 1] if abs(nrm[i][2]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(nrm[i], u)
        A2 = np.array([[p @ u, p @ w] for p in K_[i]]); B2 = np.array([[p @ u, p @ w] for p in K_[j]])
        def inside(p, T):
            a, b, c = T; cz = lambda o, x, y: (x[0] - o[0]) * (y[1] - o[1]) - (x[1] - o[1]) * (y[0] - o[0]); d1, d2, d3 = cz(a, b, p), cz(b, c, p), cz(c, a, p)
            return (d1 > 1e-6 and d2 > 1e-6 and d3 > 1e-6) or (d1 < -1e-6 and d2 < -1e-6 and d3 < -1e-6)
        if any(inside(wv @ A2, B2) for wv in W_) or any(inside(wv @ B2, A2) for wv in W_): cop.append((i, j))
rep = {'window': [int(x0), int(y0), int(x1), int(y1)], 'turretColourLin': cT.round(5).tolist(), 'turretSamples': len(TURR), 'chordColourLin': cC.round(5).tolist(), 'chordSamples': len(CHRD),
       'changedPxEquiv': round(float(changed.sum()), 1), 'subsamples': stats, 'deltaLum>8': int((np.abs(dl) > 8).sum()), 'deltaLum>20': int((np.abs(dl) > 20).sum()),
       'proj': {'pin': C.project(cam, H['PIN'][None])[0][0].round(1).tolist(), 'oldHeel': C.project(cam, np.array([[-30.95, -72.05, 32.0]]))[0][0].round(1).tolist()},
       'slewMeshCoplanarPairs': len(cop), 'slewMeshMinAreaM2': round(float(area.min()), 4), 'newMinAreaM2': round(float(area[len(ROT_KEEP):].min()), 4)}
json.dump(rep, open(os.path.join(OUT, 'mouth.json'), 'w'), indent=1); print('MOUTH_OK', json.dumps(rep))
