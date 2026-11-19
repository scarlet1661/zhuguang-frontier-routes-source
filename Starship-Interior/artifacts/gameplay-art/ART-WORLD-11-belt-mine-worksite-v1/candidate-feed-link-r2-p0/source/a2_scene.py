# MAIN659 installed scene (site metres) = engineering MineMouth.blend facilities (query primitives, read only) + installed mother rock (Rim619 =
# candidate-rim-p0) + installed north wall (north-wall624 = MAIN622 candidate-north-mouth-surface-p0) + installed MAIN641 inspection bridge (BinBridge637 obj).
# Writes scene.npz and a height study of the region between the face foot and the crusher: floor (top-most up-facing terrain below 40 m), ceiling, and
# per-object top heights on a 0.5 m grid.   Usage: python a2_scene.py <out dir>
import os, sys, json, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); EV = os.path.join(GAME, 'Starship-Unreal-Lab', 'Automation', 'Evidence')
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ar = lambda nd: K.value(nd.props[0])
def fbx(path):
    d = K.read(path); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1
    return (VR[:, [1, 0, 2]] / 100.0)[P.reshape(-1, 3)], np.asarray(ar(g.one('LayerElementMaterial').one('Materials')))
def obj(path):
    V, Fc = [], []
    for l in open(path, encoding='utf-8'):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('f '):
            ids = [int(t.split('/')[0]) - 1 for t in l.split()[1:]]; Fc += [[ids[0], ids[k], ids[k + 1]] for k in range(1, len(ids) - 1)]
    return np.array(V)[np.array(Fc)]
SRC = {'blend': os.path.join(EV, 'Transfer622', 'clear', 'MineMouth.blend'), 'rock': os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'candidate-rim-p0', 'fbx', 'SM_W14_MotherRock.fbx'),
       'wall': os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'candidate-north-mouth-surface-p0', 'fbx', 'SM_NorthMouthGallery.fbx'), 'bridge': os.path.join(EV, 'BinBridge637', 'ore-bin-bridge.obj')}
B = np.load(os.path.join(HERE, 'blend_tris.npz')); T = [B['tris']]; N = list(B['names'])
rt, _ = fbx(SRC['rock']); T.append(rt); N += ['rock (Rim619)'] * len(rt)
wt, _ = fbx(SRC['wall']); T.append(wt); N += ['north wall (MAIN622)'] * len(wt)
bo = obj(SRC['bridge']); T.append(bo); N += ['bridge637'] * len(bo)
TT = np.concatenate(T).astype(float); NN = np.array(N); os.makedirs(OUT, exist_ok=True); np.savez_compressed(os.path.join(OUT, 'scene.npz'), tris=TT, names=NN)
print('bridge bounds', bo.reshape(-1, 3).min(0).round(2), bo.reshape(-1, 3).max(0).round(2))
# ---------------------------------------------------------------- height study on a 0.5 m grid
X0, X1, Y0, Y1, G = -205.0, 45.0, 45.0, 180.0, 0.5; xs = np.arange(X0, X1, G) + G / 2; ys = np.arange(Y0, Y1, G) + G / 2; NX, NY = len(xs), len(ys)
FLOOR = np.full((NX, NY), -1e9); CEIL = np.full((NX, NY), 1e9); OBJ = np.full((NX, NY), -1e9); OBJN = np.full((NX, NY), '', dtype=object); OBJLO = np.full((NX, NY), 1e9)
nrm = np.cross(TT[:, 1] - TT[:, 0], TT[:, 2] - TT[:, 0]); nz = nrm[:, 2] / np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)
terrain = np.isin(NN, ['rock (Rim619)', 'north wall (MAIN622)']); skip = np.isin(NN, ['berth'])
for k in np.where(~skip)[0]:
    t = TT[k]; lo, hi = t[:, :2].min(0), t[:, :2].max(0)
    if hi[0] < X0 or lo[0] > X1 or hi[1] < Y0 or lo[1] > Y1: continue
    i0, i1 = max(int((lo[0] - X0) / G), 0), min(int((hi[0] - X0) / G) + 1, NX); j0, j1 = max(int((lo[1] - Y0) / G), 0), min(int((hi[1] - Y0) / G) + 1, NY)
    if i1 <= i0 or j1 <= j0: continue
    PX, PY = np.meshgrid(xs[i0:i1], ys[j0:j1], indexing='ij'); a, b, c = t; v0, v1 = b[:2] - a[:2], c[:2] - a[:2]; den = v0[0] * v1[1] - v0[1] * v1[0]
    if abs(den) < 1e-12: continue
    wx, wy = PX - a[0], PY - a[1]; u = (wx * v1[1] - wy * v1[0]) / den; v = (v0[0] * wy - v0[1] * wx) / den; m = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
    if not m.any(): continue
    z = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]); sub = (slice(i0, i1), slice(j0, j1))
    if terrain[k]:
        if nz[k] < -0.2: F = FLOOR[sub]; sel = m & (z < 40) & (z > F); F[sel] = z[sel]                 # FBX x/y swap mirrors the winding: real up-facing = nz < 0
        elif nz[k] > 0.2: Cc = CEIL[sub]; sel = m & (z > 5) & (z < Cc); Cc[sel] = z[sel]
    else:
        O = OBJ[sub]; On = OBJN[sub]; Ol = OBJLO[sub]; sel = m & (z > O); O[sel] = z[sel]; On[sel] = NN[k]; sel2 = m & (z < Ol); Ol[sel2] = z[sel2]
np.savez_compressed(os.path.join(OUT, 'heights.npz'), xs=xs, ys=ys, floor=FLOOR, ceil=CEIL, obj=OBJ, objlo=OBJLO, objn=OBJN.astype(str))
json.dump({k: {'path': os.path.relpath(v, GAME).replace(os.sep, '/'), 'sha256': sha(v)} for k, v in SRC.items()}, open(os.path.join(OUT, 'scene-sources.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
# ---------------------------------------------------------------- figure: floor + objects (x right, +y UP here so north is up)
S = 4; W, H = NX * S, NY * S; im = Image.new('RGB', (W, H)); px = im.load()
fl = np.where(FLOOR > -1e8, FLOOR, np.nan); ob = np.where(OBJ > -1e8, OBJ, np.nan)
def col(f, o):
    if not np.isnan(o) and (np.isnan(f) or o > f + 0.3): t = min(max((o + 5) / 45, 0), 1); return (int(80 + 175 * t), int(60 + 60 * t), int(40))
    if np.isnan(f): return (0, 0, 0)
    t = min(max((f + 8) / 30, 0), 1); return (int(40 + 160 * t), int(50 + 160 * t), int(70 + 150 * t))
A = np.zeros((NY, NX, 3), np.uint8)
for i in range(NX):
    for j in range(NY): A[NY - 1 - j, i] = col(fl[i, j], ob[i, j])
im = Image.fromarray(A).resize((W, H), Image.NEAREST); d = ImageDraw.Draw(im); f = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 14)
Q = lambda x, y: ((x - X0) / G * S, (Y1 - y) / G * S)
for x in range(-200, 41, 20): d.line([Q(x, Y0), Q(x, Y1)], fill=(90, 90, 90)); d.text(Q(x + 0.5, Y0 + 3), str(x), font=f, fill=(255, 255, 255))
for y in range(50, 180, 10): d.line([Q(X0, y), Q(X1, y)], fill=(90, 90, 90)); d.text(Q(X0 + 1, y + 2), str(y), font=f, fill=(255, 255, 255))
for nm in sorted(set(OBJN[OBJN != ''].ravel().tolist())):
    ii, jj = np.where(OBJN == nm); d.text(Q(xs[ii].mean(), ys[jj].mean()), '%s z≤%.1f' % (nm, OBJ[OBJN == nm].max()), font=f, fill=(255, 255, 0))
d.ellipse([Q(-0.8, 127.3), Q(0.8, 125.7)], outline=(255, 0, 0), width=3); d.ellipse([Q(-150, 108), Q(-148, 106)], outline=(0, 255, 255), width=3)
im.save(os.path.join(OUT, 'height-map.png'))
# floor profile along a few y lines near the face foot
for y in (100, 104, 106, 108, 110, 114, 120):
    j = int((y - Y0) / G); row = [(x, round(float(fl[int((x - X0) / G), j]), 2) if not np.isnan(fl[int((x - X0) / G), j]) else None, round(float(ob[int((x - X0) / G), j]), 1) if not np.isnan(ob[int((x - X0) / G), j]) else None) for x in range(-200, 41, 10)]
    print('y', y, row)
