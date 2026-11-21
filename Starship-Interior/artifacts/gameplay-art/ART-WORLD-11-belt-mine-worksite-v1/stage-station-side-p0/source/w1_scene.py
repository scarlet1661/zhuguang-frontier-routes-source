# 砾环 drift depth composition (Claude): installed belt_mine scene in site metres + the two approach cameras.
#   Mouth620 site.npz rows; foundation574/rock00 replaced by Foreground660 SM_MineRock_Foreground.fbx and belt_mine/north-wall624 added
#   (Bench706/north-wall710-review.json basis, as MAIN711 a0_scene); raw cm [y, x, z] / 100 = site m.
#   Cameras from BinFold715/normal/shipping/720/phase-108.json: site basis = ue_basis(rotation) @ ue_basis(siteRoot rotation).T, FOV 52 (H).
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art'; LAB = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab'
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
EV = LAB + r'\Automation\Evidence'; CAPD = EV + r'\BinFold715\normal\shipping\720'
HERE = os.path.dirname(os.path.abspath(__file__)); DRIFT = os.path.join(os.path.dirname(HERE), 'drift')
def loadfbx(path, sha=None):
    if sha: assert hashlib.sha256(open(path, 'rb').read()).hexdigest() == sha, path
    d = K.read(path); objs = [n for n in d['top'] if n.name == 'Objects'][0]; out = []
    for g in [n for n in objs.kids if n.name == 'Geometry']:
        V = np.asarray(K.value(g.one('Vertices').props[0])).reshape(-1, 3); P = np.asarray(K.value(g.one('PolygonVertexIndex').props[0])); poly = []
        for i in P:
            if i < 0:
                poly.append(-i - 1); out.extend([V[[poly[0], poly[k], poly[k + 1]]] for k in range(1, len(poly) - 1)]); poly = []
            else: poly.append(i)
    return np.array(out, float)[..., [1, 0, 2]] / 100.0
def scene():
    p = os.path.join(DRIFT, 'scene.npz')
    if os.path.exists(p): z = np.load(p); return {k: z[k] for k in z.keys()}
    RV = json.load(open(EV + r'\Bench706\north-wall710-review.json', encoding='utf-8'))['basis']
    S = np.load(EV + r'\Mouth620\bench\site.npz'); parts = {k: S[k].astype(float) for k in S.keys() if k != 'foundation574/rock00'}
    parts['foundation574/rock00'] = loadfbx(RV['foundation574/rock00']['file'], RV['foundation574/rock00']['sha256'])
    parts['north-wall624'] = loadfbx(RV['north-wall624']['file'], RV['north-wall624']['sha256'])
    np.savez_compressed(p, **parts); return parts
def rot(s):
    v = dict(kv.split('=') for kv in s.split()); return float(v['P']), float(v['Y']), float(v.get('R', 0))
def ue_basis(P, Y, R):
    p, y, r = np.radians([P, Y, R]); cp, sp, cy, sy, cr, sr = np.cos(p), np.sin(p), np.cos(y), np.sin(y), np.cos(r), np.sin(r)
    return np.array([[cp * cy, cp * sy, sp], [sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp], [-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp]])
def cameras():
    P = json.loads(open(CAPD + r'\phase-108.json', 'rb').read()); out = {}
    for s in P['presentationMetrics']['samples']:
        name = s['file'].split('.')[0]
        if not (name.startswith('approach') or name.startswith('berth')): continue
        eye = np.array([float(t.split('=')[1]) for t in s['siteCameraCm'].split()]) / 100.0
        sr = [float(x) for x in s['siteRoot'].split('|')[1].split(',')]
        B = ue_basis(*rot(s['rotation'])) @ ue_basis(sr[0], sr[1], sr[2]).T
        out[name] = dict(eye=eye, basis=B, fov=float(s['fov']), image=os.path.join(CAPD, s['file']))
    return out
def proj(cam, X):
    c = (np.asarray(X) - cam['eye']) @ cam['basis'].T; F = 640 / np.tan(np.radians(cam['fov'] / 2))
    return np.stack([640 + F * c[..., 1] / c[..., 0], 360 - F * c[..., 2] / c[..., 0]], -1), c[..., 0]
def raster(cam, objs, ss=1):
    W, H = 1280 * ss, 720 * ss; FO = 640 / np.tan(np.radians(cam['fov'] / 2)) * ss; E, BAS = cam['eye'], cam['basis']
    depth = np.full((H, W), np.inf); oid = np.full((H, W), -1, np.int16); tri = np.full((H, W), -1, np.int32)
    for k, T in enumerate(objs):
        c = (T - E) @ BAS.T; z = c[..., 0]; ok = (z > 0.5).all(1); idx = np.flatnonzero(ok); c, z = c[ok], z[ok]
        xy = np.stack([W / 2 + FO * c[..., 1] / z, H / 2 - FO * c[..., 2] / z], -1)
        lo = np.maximum(0, np.ceil(xy.min(1) - .5).astype(int)); hi = np.minimum([W - 1, H - 1], np.floor(xy.max(1) - .5).astype(int))
        for i in np.flatnonzero((hi >= lo).all(1)):
            x0, y0 = lo[i]; x1, y1 = hi[i] + 1; a, b, cc = xy[i]; uu, vv = b - a, cc - a; det = uu[0] * vv[1] - uu[1] * vv[0]
            if abs(det) < 1e-12: continue
            yy, xx = np.mgrid[y0:y1, x0:x1]; px, py = xx + .5 - a[0], yy + .5 - a[1]
            s = (px * vv[1] - py * vv[0]) / det; t = (uu[0] * py - uu[1] * px) / det; ins = (s >= 0) & (t >= 0) & (s + t <= 1)
            if not ins.any(): continue
            dd = np.where(ins, 1 / ((1 - s - t) / z[i, 0] + s / z[i, 1] + t / z[i, 2]), np.inf); cur = depth[y0:y1, x0:x1]; win = dd < cur
            cur[win] = dd[win]; oid[y0:y1, x0:x1][win] = k; tri[y0:y1, x0:x1][win] = idx[i]
    return depth, oid, tri
if __name__ == '__main__':
    from PIL import Image
    S = scene(); C = cameras(); names = list(S)
    for nm, cam in C.items():
        print(nm, 'eye', cam['eye'].round(2), 'fwd', cam['basis'][0].round(3))
        depth, oid, tri = raster(cam, [S[k] for k in names])
        np.savez_compressed(os.path.join(HERE, 'buf_%s.npz' % nm), depth=depth, oid=oid, tri=tri, names=np.array(json.dumps(names)))
        im = np.asarray(Image.open(cam['image']).convert('RGB')).copy(); e = np.zeros(oid.shape, bool)
        e[:-1] |= oid[:-1] != oid[1:]; e[:, :-1] |= oid[:, :-1] != oid[:, 1:]; im[e] = (255, 0, 255)
        Image.fromarray(im).save(os.path.join(HERE, 'overlay_%s.png' % nm))
        m = (oid < 0)[131:179, 756:906]; print(nm, 'empty in rect', int(m.sum()) if nm.endswith('near') else '')
