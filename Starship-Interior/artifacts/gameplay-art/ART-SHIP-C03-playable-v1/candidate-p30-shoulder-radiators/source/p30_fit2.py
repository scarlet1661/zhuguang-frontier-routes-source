# P30: fit the ship position (translation, optional yaw) and horizontal FOV from the two MAIN748 720p captures by symmetric chamfer distance of two
# feature classes: the teal band (P20 texture texels on the port hull side) and the dark radiator band (port radiator_1_* top faces).
import sys, os, json, re
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
SHIP = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-C03-playable-v1'
EV = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Exterior748\shipping\final\720\door'
sys.path.insert(0, os.path.join(SHIP, 'source-p18-hull-nozzles-r1')); import k6_fbxio as K
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
SRC = os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx'); FR = json.load(open(os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1', 'reports', 'fbx-report.json'), encoding='utf-8'))['pieces']
doc = K.read(SRC); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
def uvl(g, nm): return [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == nm][0]
V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; st = np.r_[0, ends[:-1] + 1]
U0 = uvl(g, b'UVMap'); uv0 = K.value(U0.one('UV').props[0]).reshape(-1, 2)[K.value(U0.one('UVIndex').props[0])]
BC = np.asarray(Image.open(os.path.join(SHIP, 'candidate-p20-exterior-finish', 'textures', 'T_C03_Exterior_BC.png')).convert('RGB')).astype(float)
def rng(pn): r = FR[pn]['new']; return range(r['faceStart'], r['faceStart'] + r['faceCount'])
teal = []
for pn in FR:
    if not pn.startswith('hull_shell'): continue
    for f in rng(pn):
        if ends[f] - st[f] != 3: continue
        P = V[cor[st[f]:ends[f] + 1]]; uv = uv0[st[f]:ends[f] + 1]
        if P[:, 1].mean() > -200 or P[:, 2].max() < 240 or P[:, 2].min() > 330: continue
        for s in np.linspace(0.04, 0.96, 14):
            for t in np.linspace(0.04, 0.96, 14):
                w = np.array([(1 - s) * (1 - t), s * (1 - t), s * t, (1 - s) * t]); q = w @ uv; c = BC[min(2047, int((1 - q[1]) * 2048)), min(2047, int(q[0] * 2048))]
                if c[2] > c[0] + 45 and c[1] > c[0] + 35: teal.append(w @ P)
teal = np.array(teal); print('teal points', len(teal), teal.min(0).round(1), teal.max(0).round(1))
rad = []
for pn in FR:
    if pn.startswith('radiator_1_'):
        for f in rng(pn):
            P = V[cor[st[f]:ends[f] + 1]]
            if P[:, 2].mean() > 385 and np.ptp(P[:, 0]) > 100:
                for s in np.linspace(0.02, 0.98, 30):
                    for t in np.linspace(0.03, 0.97, 9): rad.append(np.array([(1 - s) * (1 - t), s * (1 - t), s * t, (1 - s) * t]) @ P)
rad = np.array(rad); print('radiator points', len(rad), rad.min(0).round(1), rad.max(0).round(1))
CAPS = json.load(open(os.path.join(EV, 'captures.json'), encoding='utf-8'))['cameras']
def cam(c):
    p = np.array([float(x) for x in re.findall(r'=(-?[\d.]+)', c['camera'])]); P_, Y_, R_ = [np.radians(float(x)) for x in re.findall(r'=(-?[\d.]+)', c['rotation'])]
    f = np.array([np.cos(P_) * np.cos(Y_), np.cos(P_) * np.sin(Y_), np.sin(P_)]); r = np.cross([0, 0, 1.0], f); r /= np.linalg.norm(r); u = np.cross(f, r); return p, f, r, u
CAM = {n: cam(c) for n, c in CAPS.items()}; TG = {}
for n in CAPS:
    a = np.asarray(Image.open(os.path.join(EV, n)).convert('RGB')).astype(float); L = a @ [0.2126, 0.7152, 0.0722]; sat = a.max(2) - a.min(2)
    mt = (a[..., 2] > a[..., 0] + 40) & (a[..., 1] > a[..., 0] + 30) & (a[..., 2] > 110); mt[:60] = False; mt[600:] = False
    x0, y0, x1, y1 = (470, 230, 760, 340) if 'rear' in n else (660, 225, 930, 320); md = np.zeros(L.shape, bool); md[y0:y1, x0:x1] = (L[y0:y1, x0:x1] < 95) & (sat[y0:y1, x0:x1] < 22)
    # keep the band-like teal only (drop the round symbol): rows where the mask run is long enough are kept by a horizontal opening of 9 px
    k = np.ones(9, int); run = np.array([np.convolve(r_.astype(int), k, 'same') >= 9 for r_ in mt]); mt2 = np.array([np.convolve(r_.astype(int), k, 'same') > 0 for r_ in run]) & mt
    TG[n] = (np.argwhere(mt2)[::3, ::-1].astype(float), np.argwhere(md)[::3, ::-1].astype(float)); print(n, 'teal px', int(mt2.sum()), 'dark px', int(md.sum()))
    o = np.zeros(L.shape + (3,), np.uint8); o[mt2] = (0, 200, 200); o[md] = (255, 255, 255); Image.fromarray(o).save(os.path.join(OUT, 'targets_%s' % n))
def proj(P, n, x):
    p, f, r, u = CAM[n]; yaw = np.radians(x[4]) if len(x) > 4 else 0.0; c, s = np.cos(yaw), np.sin(yaw); Q = P @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1.0]]) + np.array(x[:3]); d = Q - p; z = d @ f
    F = 640 / np.tan(np.radians(x[3] / 2)); return np.stack([640 + F * (d @ r) / z, 360 - F * (d @ u) / z], -1)
def chamfer(A, B):
    D = np.linalg.norm(A[:, None] - B[None], axis=2); return np.minimum(D.min(1), 40).mean() + np.minimum(D.min(0), 40).mean()
MT, MR = teal[::4], rad[::3]
def cost(x): return sum(chamfer(proj(MT, n, x), TG[n][0]) + chamfer(proj(MR, n, x), TG[n][1]) for n in CAPS)
INIT = [float(v) for v in sys.argv[2].split(',')]
def cost(x): return sum(chamfer(proj(MT, n, x), TG[n][0]) + 3 * chamfer(proj(MR, n, x), TG[n][1]) for n in CAPS)   # the radiator band fixes X; weight it
best = min(((cost(INIT[:3] + [INIT[3]] ) if False else cost([INIT[0] + dx, INIT[1], INIT[2], INIT[3]]), [INIT[0] + dx, INIT[1], INIT[2], INIT[3]]) for dx in range(-120, 161, 20)), key=lambda q: q[0]); print('init scan', best)
x = [float(v) for v in best[1]] + [0.0]; c0 = cost(x)
for step in (60, 25, 10, 4, 1.5, 0.5, 0.2):
    improved = True
    while improved:
        improved = False
        for i in range(5):
            for sg in (-1, 1):
                y = list(x); y[i] += sg * step * (0.1 if i == 3 else 0.02 if i == 4 else 1); c = cost(y)
                if c < c0 - 1e-6: x, c0, improved = y, c, True
    print('step', step, [round(v, 2) for v in x], round(c0, 3), flush=True)
res = {'translation': [round(v, 2) for v in x[:3]], 'hfov': round(x[3], 3), 'yawDeg': round(x[4], 3), 'cost': round(c0, 3), 'perView': {}}
for n in CAPS:
    a, b = proj(teal, n, x), proj(rad, n, x); D1 = np.linalg.norm(a[::3, None] - TG[n][0][None], axis=2).min(1); D2 = np.linalg.norm(b[::3, None] - TG[n][1][None], axis=2).min(1)
    res['perView'][n] = {'tealMeanPx': round(float(D1.mean()), 2), 'tealP90': round(float(np.percentile(D1, 90)), 2), 'radMeanPx': round(float(D2.mean()), 2), 'radP90': round(float(np.percentile(D2, 90)), 2)}
    o = np.asarray(Image.open(os.path.join(EV, n)).convert('RGB')).copy()
    for q, col in ((a, (255, 0, 255)), (b, (255, 255, 0))):
        q = q.round().astype(int); ok = (q[:, 0] >= 0) & (q[:, 0] < 1280) & (q[:, 1] >= 0) & (q[:, 1] < 720); o[q[ok, 1], q[ok, 0]] = col
    Image.fromarray(o).save(os.path.join(OUT, 'fit_%s' % n))
json.dump(res, open(os.path.join(OUT, 'camera-fit.json'), 'w'), indent=1); print(json.dumps(res))
