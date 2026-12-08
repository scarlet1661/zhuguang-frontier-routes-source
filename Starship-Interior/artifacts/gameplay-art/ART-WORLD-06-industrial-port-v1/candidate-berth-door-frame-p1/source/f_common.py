# MAIN716 industrial port berth-door frame (Claude): shared readers, assembly poses, berth camera, rasterizer.
# Piece pose (WayfarerStationInterior.cpp :54): MakeFromXZ(X, Z) * 90 deg about Z; with FBX import Y flip the mesh offset is
# M @ (raw_y, raw_x, raw_z), M = [X Y Z] columns of the assembly row.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as F_
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art'; LAB = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab'
IMG = LAB + r'\Automation\Evidence\Counter716\normal\shipping\720\industrial-hall-berth.png'
EYE = np.array([-316.0, 10760.0, 4.5]); TGT = np.array([0.0, 9905.0, 79.5]); FOV = 76.0
SRC = {'004': GA + r'\ART-WORLD-05-station-interior-v1\staging-p0\fbx\SM_W05_Spine_Walls.fbx',
       '005': GA + r'\ART-WORLD-05-station-interior-v1\staging-p0\fbx\SM_W05_Ceiling_Spine.fbx',
       '006': GA + r'\ART-WORLD-06-industrial-port-v1\candidate-hall-material-p0\fbx\SM_W06I_HallWalls.fbx',
       '021': GA + r'\ART-WORLD-05-station-interior-v1\staging-p0\fbx\SM_W05_SignBlade.fbx'}
LIGHTS = np.array([[0, 8750, 105], [0, 9450, 105], [-500, 10520, 245], [500, 10520, 245]], float)
def readfbx(p):
    d = F_.read(p); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; a = lambda nd: F_.value(nd.props[0])
    V = a(g.one('Vertices')).reshape(-1, 3); P = a(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1; return V, P.reshape(-1, 3), d, g
def rows():
    A = json.load(open(LAB + r'\Content\Industrial495\Data\assembly.json', encoding='utf-8-sig')); return {r['id'].split('/')[-1]: r for r in A['pieces']}
def pose(row): M = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; return np.array(row['locationUeCm']), M
def to_ue(Vraw, row): loc, M = pose(row); return loc + Vraw[:, [1, 0, 2]] @ M.T
def to_raw(P, row): loc, M = pose(row); q = (np.asarray(P) - loc) @ M; return q[..., [1, 0, 2]]
def basis():
    f = TGT - EYE; f /= np.linalg.norm(f); r = np.cross([0, 0, 1.0], f); r /= np.linalg.norm(r); u = np.cross(f, r); return f, r, u
def proj(P):
    f, r, u = basis(); c = np.asarray(P) - EYE; z = c @ f; F = 640 / np.tan(np.radians(FOV / 2)); return np.stack([640 + F * (c @ r) / z, 360 - F * (c @ u) / z], -1), z
def raster(objs, ss=3):
    W, H = 1280 * ss, 720 * ss; f, r, u = basis(); FO = (640 / np.tan(np.radians(FOV / 2))) * ss
    depth = np.full((H, W), np.inf); oid = np.full((H, W), -1, np.int16); tri = np.full((H, W), -1, np.int32)
    for k, T in enumerate(objs):
        c = T - EYE; z = c @ f; ok = (z > 1).all(1); idx = np.flatnonzero(ok); c, z = c[ok], z[ok]
        xy = np.stack([W / 2 + FO * (c @ r) / z, H / 2 - FO * (c @ u) / z], -1)
        lo = np.maximum(0, np.ceil(xy.min(1) - .5).astype(int)); hi = np.minimum([W - 1, H - 1], np.floor(xy.max(1) - .5).astype(int))
        for i in np.flatnonzero((hi >= lo).all(1)):
            x0, y0 = lo[i]; x1, y1 = hi[i] + 1; a, b, cc = xy[i]; uu, vv = b - a, cc - a; det = uu[0] * vv[1] - uu[1] * vv[0]
            if abs(det) < 1e-12: continue
            yy, xx = np.mgrid[y0:y1, x0:x1]; px, py = xx + .5 - a[0], yy + .5 - a[1]
            s = (px * vv[1] - py * vv[0]) / det; t = (uu[0] * py - uu[1] * px) / det; ins = (s >= 0) & (t >= 0) & (s + t <= 1)
            if not ins.any(): continue
            dd = np.where(ins, 1 / ((1 - s - t) / z[i, 0] + s / z[i, 1] + t / z[i, 2]), np.inf); cur = depth[y0:y1, x0:x1]; win = dd < cur
            cur[win] = dd[win]; oid[y0:y1, x0:x1][win] = k; tri[y0:y1, x0:x1][win] = idx[i]
    return depth, oid, tri, (f, r, u, FO, W, H)
def points(depth, cam):
    f, r, u, FO, W, H = cam; yy, xx = np.mgrid[0:H, 0:W]; d = f[None, None] + r[None, None] * ((xx + .5 - W / 2) / FO)[..., None] - u[None, None] * ((yy + .5 - H / 2) / FO)[..., None]
    return EYE + d * (depth / (d @ f))[..., None]
def irr(P, N):
    E = np.zeros(P.shape[:-1])
    for L in LIGHTS:
        lv = L - P; dm = np.linalg.norm(lv, axis=-1); l = lv / np.maximum(dm, 1e-6)[..., None]; win = np.clip(1 - (dm / 1000) ** 4, 0, 1) ** 2
        E += 60 * np.maximum(0, (N * l).sum(-1)) * win / np.maximum(dm / 100, 1e-3) ** 2
    return E
def scene_ue(r):
    out = {}
    for k in ('004', '005', '006', '021'):
        V, T, _, _ = readfbx(SRC[k]); out[k] = to_ue(V, r[k])[T]
    return out
if __name__ == '__main__':
    from PIL import Image, ImageDraw
    r = rows(); S = scene_ue(r); im = Image.open(IMG).convert('RGB'); dr = ImageDraw.Draw(im)
    col = {'004': (255, 0, 255), '005': (0, 255, 0), '006': (255, 128, 0), '021': (0, 160, 255)}
    for k, T in S.items():
        xy, z = proj(T.reshape(-1, 3)); xy = xy.reshape(-1, 3, 2); z = z.reshape(-1, 3)
        for t, zz in zip(xy, z):
            if (zz > 1).all(): dr.line([tuple(t[0]), tuple(t[1]), tuple(t[2]), tuple(t[0])], fill=col[k])
    im.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'overlay.png'))
    for k in ('004', '005', '006', '021'): P = S[k].reshape(-1, 3); print(k, P.min(0).round(1), P.max(0).round(1))
