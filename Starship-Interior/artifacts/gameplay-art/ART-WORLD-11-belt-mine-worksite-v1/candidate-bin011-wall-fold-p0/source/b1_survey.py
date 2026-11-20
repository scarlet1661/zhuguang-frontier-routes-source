# 砾环 011 bin wall fold (Claude): berth-wide id buffer of the installed belt_mine scene (site.npz rows + ladder691 + bridge637 OBJ) at 720p,
# and the visible OreBin611 faces of 011 with their normals / facet azimuths / L1 lamp incidence.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
L = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab'; GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-11-belt-mine-worksite-v1'
IMG = L + r'\Automation\Evidence\Notch713\rock-group\isolated\uv3\shipping\720\berth-wide.png'
EYE = np.array([109.82371, -109.82371, 39.4383]); P, Y = np.radians(-13.900671), np.radians(135.0); FOV = 52
FW = np.array([np.cos(P) * np.cos(Y), np.cos(P) * np.sin(Y), np.sin(P)]); RT = np.array([-np.sin(Y), np.cos(Y), 0.0]); UP = np.cross(RT, FW)
if UP[2] < 0: UP = -UP
BAS = np.stack([FW, RT, UP]); FOC = 640 / np.tan(np.radians(FOV / 2))
L1 = dict(mount=np.array([100, -122, 84.94]), target=np.array([74, -91, 25]), cd=30000, inner=18, outer=32, rng=114)
def readobj(p):
    V = []; F = []
    for ln in open(p, encoding='utf-8', errors='ignore'):
        if ln.startswith('v '): V.append([float(x) for x in ln.split()[1:4]])
        elif ln.startswith('f '):
            ix = [int(t.split('/')[0]) - 1 for t in ln.split()[1:]]
            for k in range(1, len(ix) - 1): F.append([ix[0], ix[k], ix[k + 1]])
    V = np.array(V); return V[np.array(F)]
def scene():
    z = np.load(L + r'\Automation\Evidence\Mouth620\bench\site.npz', allow_pickle=True); objs = {k: z[k] for k in z.keys()}
    objs['ladder691'] = readobj(GA + r'\candidate-bin-access-ladder-p0\obj\bin011-access-ladder.obj')
    objs['bridge637'] = readobj(L + r'\Automation\Evidence\BinBridge637\ore-bin-bridge.obj')
    return objs
def proj(X):
    c = (np.asarray(X) - EYE) @ BAS.T; return np.stack([640 + FOC * c[..., 1] / c[..., 0], 360 - FOC * c[..., 2] / c[..., 0]], -1), c[..., 0]
def raster(objs, W=1280, H=720, ss=1):
    Wd, Hd = W * ss, H * ss; f = FOC * ss; depth = np.full((Hd, Wd), np.inf); oid = np.full((Hd, Wd), -1, np.int16); tri = np.full((Hd, Wd), -1, np.int32); names = list(objs)
    for k, nm in enumerate(names):
        T = objs[nm]; c = (T - EYE) @ BAS.T; z = c[..., 0]; ok = (z > 0.5).all(1); idx = np.flatnonzero(ok); c = c[ok]; z = z[ok]
        xy = np.stack([Wd / 2 + f * c[..., 1] / z, Hd / 2 - f * c[..., 2] / z], -1)
        lo = np.maximum(0, np.ceil(xy.min(1) - .5).astype(int)); hi = np.minimum([Wd - 1, Hd - 1], np.floor(xy.max(1) - .5).astype(int))
        for i in np.flatnonzero((hi >= lo).all(1)):
            x0, y0 = lo[i]; x1, y1 = hi[i] + 1; a, b, cc = xy[i]; u, v = b - a, cc - a; det = u[0] * v[1] - u[1] * v[0]
            if abs(det) < 1e-12: continue
            yy, xx = np.mgrid[y0:y1, x0:x1]; px, py = xx + .5 - a[0], yy + .5 - a[1]
            s = (px * v[1] - py * v[0]) / det; t = (u[0] * py - u[1] * px) / det; ins = (s >= 0) & (t >= 0) & (s + t <= 1)
            if not ins.any(): continue
            d = np.where(ins, 1 / ((1 - s - t) / z[i, 0] + s / z[i, 1] + t / z[i, 2]), np.inf); cur = depth[y0:y1, x0:x1]; win = d < cur
            cur[win] = d[win]; oid[y0:y1, x0:x1][win] = k; tri[y0:y1, x0:x1][win] = idx[i]
    return depth, oid, tri, names
if __name__ == '__main__':
    objs = scene(); depth, oid, tri, names = raster(objs)
    np.savez_compressed(os.path.join(HERE, 'idbuf.npz'), depth=depth, oid=oid, tri=tri, names=np.array(json.dumps(names)))
    T = objs['011']; k = names.index('011'); m = oid == k; ids, cnt = np.unique(tri[m], return_counts=True)
    fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fn /= np.linalg.norm(fn, axis=1)[:, None]; cen = T.mean(1)
    out = []
    for i, c in sorted(zip(ids, cnt), key=lambda q: -q[1]):
        n = fn[i]; az = np.degrees(np.arctan2(n[1], n[0])); lv = L1['mount'] - cen[i]; dl = np.linalg.norm(lv)
        ys, xs = np.nonzero(m & (tri == i))
        out.append(dict(face=int(i), px=int(c), n=np.round(n, 3).tolist(), az=round(float(az), 1), zRange=[round(float(T[i][:, 2].min()), 2), round(float(T[i][:, 2].max()), 2)],
                        nL1=round(float(n @ lv / dl), 3), bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]))
    for o in out[:30]: print(o)
    json.dump(out, open(os.path.join(HERE, 'visible011.json'), 'w'), indent=1)
    # overlay check: edges of 011 faces on the real frame
    im = np.asarray(Image.open(IMG).convert('RGB')).copy(); e = np.zeros(m.shape, bool)
    e[:-1] |= (tri[:-1] != tri[1:]) & (m[:-1] | m[1:]); e[:, :-1] |= (tri[:, :-1] != tri[:, 1:]) & (m[:, :-1] | m[:, 1:])
    im[e] = (255, 0, 255); Image.fromarray(im).crop((700, 380, 1280, 720)).save(os.path.join(HERE, 'overlay.png'))
