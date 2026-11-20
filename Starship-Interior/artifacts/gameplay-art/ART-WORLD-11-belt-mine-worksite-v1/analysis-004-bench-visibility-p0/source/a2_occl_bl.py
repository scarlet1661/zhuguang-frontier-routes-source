# belt_mine 004 occlusion check (Claude): (1) which installed part owns the visible three-level steps behind the red end cap (part map of the
# bench region from a1 ids.npz, plane clusters of the owning parts); (2) 004 itself: points every 0.5 m on its camera-facing triangles,
# projected to the berth-wide frame; first hit along the camera ray -> visible / hidden-by-part. Writes an annotated engineering crop.
# Usage: blender -b -P a2_occl_bl.py -- <scene npz> <frame png> <ids npz> <out json> <out png>
import sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, PNG, IDN, OUT, OPNG = A[:5]
import bpy
im = bpy.data.images.load(PNG); FR = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[::-1, :, :3]; bpy.data.images.remove(im)
S = np.load(NPZ); names = list(S.keys()); parts = [S[k].astype(float).reshape(-1, 3, 3) for k in names]; TS = np.concatenate(parts); cum = np.cumsum([len(p) for p in parts])
B = BVHTree.FromPolygons([tuple(p) for p in TS.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(TS))], epsilon=0.0)
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E)
def proj(p): d = np.asarray(p, float) - E; z = d @ F_; return np.array([640 + f * (d @ R_) / z, 360 - f * (d @ U_) / z])
I = np.load(IDN, allow_pickle=True); part = I['part']; hitp = I['hitp']; X0, Y0 = 560, 30
out = {}
# (1) owners of the visible steps: sample points on the three risers seen in the frame + plane clusters of the owner around the steps
samples = {'lowerRiser': (790, 178), 'lowerRiserRight': (860, 185), 'middleRiser': (760, 118), 'topRiser': (700, 72), 'lowerTread': (800, 152), 'middleTread': (740, 98)}
out['stepSamples'] = {k: {'px': list(v), 'part': names[part[v[1] - Y0, v[0] - X0]] if part[v[1] - Y0, v[0] - X0] >= 0 else None, 'siteM': hitp[v[1] - Y0, v[0] - X0].round(2).tolist()} for k, v in samples.items()}
# (2) 004 visibility
i4 = names.index('004'); T4 = parts[i4]; n4 = np.cross(T4[:, 1] - T4[:, 0], T4[:, 2] - T4[:, 0]); a4 = 0.5 * np.linalg.norm(n4, axis=1); n4 /= np.maximum(2 * a4, 1e-12)[:, None]
blk = {}; vis = 0; tot = 0; scr = []; perTri = []; who = []
for t, n, ar in zip(T4, n4, a4):
    c = t.mean(0)
    if ar < 1e-6 or n @ (E - c) <= 0: continue
    k = max(2, int(math.sqrt(ar) / 0.5)); tv = 0; tt = 0
    for i in range(k + 1):
        for j in range(k + 1 - i):
            w = np.array([i, j, k - i - j]) / k; p = w @ t; q = proj(p)
            if not (0 <= q[0] < 1280 and 0 <= q[1] < 720): continue
            dd = p - E; L = np.linalg.norm(dd); h = B.ray_cast(ev, Vector(dd / L), L - 0.05); tot += 1; tt += 1; scr.append(q)
            if h[0] is None: vis += 1; tv += 1; who.append('visible')
            else: nm = names[int(np.searchsorted(cum, h[2], side='right'))]; blk[nm] = blk.get(nm, 0) + 1; who.append(nm)
    perTri.append({'centreSiteM': c.round(2).tolist(), 'normal': n.round(3).tolist(), 'samplesInFrame': tt, 'visible': tv})
scr = np.array(scr) if scr else np.zeros((0, 2))
out['t004'] = {'cameraFacingSamplesInFrame': tot, 'visible': vis, 'hiddenBy': dict(sorted(blk.items(), key=lambda kv: -kv[1])), 'screenBox': [float(scr[:, 0].min()), float(scr[:, 1].min()), float(scr[:, 0].max()), float(scr[:, 1].max())] if len(scr) else None,
               'facingTriangles': perTri}
# owner part rows: bounds of rock00 / north-wall624 hits in the bench region
for nm in ('foundation574/rock00', 'north-wall624', 'reuse00'):
    k = names.index(nm); m = part == k; P = hitp[m]
    out.setdefault('regionOwners', {})[nm] = {'px': int(m.sum()), 'siteMin': P.min(0).round(1).tolist() if len(P) else None, 'siteMax': P.max(0).round(1).tolist() if len(P) else None}
json.dump(out, open(OUT, 'w'), indent=1); np.savez_compressed(OUT.replace('.json', '-samples.npz'), screen=scr, blocker=np.array(who))
# annotated engineering crop: part tint over the frame + 004 sample dots (green visible / red hidden)
crop = FR[Y0:Y0 + part.shape[0], X0:X0 + part.shape[1]].copy() * 1.6
col = {'foundation574/rock00': (0.95, 0.55, 0.15), 'north-wall624': (0.25, 0.6, 1.0), 'reuse00': (0.85, 0.2, 0.2)}
for nm, c in col.items():
    m = part == names.index(nm); crop[m] = crop[m] * 0.55 + np.array(c) * 0.45
sc = 2; big = np.repeat(np.repeat(np.clip(crop, 0, 1), sc, 0), sc, 1)
H_, W_ = big.shape[:2]; img = bpy.data.images.new('o', W_, H_, alpha=False)
for q in scr:
    x, y = int((q[0] - X0) * sc), int((q[1] - Y0) * sc)
    if 1 <= x < W_ - 1 and 1 <= y < H_ - 1: big[y - 1:y + 2, x - 1:x + 2] = (0.1, 1.0, 0.2)
img.pixels[:] = np.concatenate([big[::-1], np.ones((H_, W_, 1))], axis=2).ravel().tolist(); img.filepath_raw = OPNG; img.file_format = 'PNG'; img.save()
print('OCCL_OK', json.dumps({k: v for k, v in out.items() if k != 't004'}), json.dumps({k: v for k, v in out['t004'].items() if k != 'facingTriangles'}))
