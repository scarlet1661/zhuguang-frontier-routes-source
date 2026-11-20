# MAIN704 (Claude): fit the real key light on the berth-wide frame from the crusher's yellow shell (slot 0: body 112-155 flat, silos 184-231 /
# 284-331 with radial normals). L_lin = a + b * max(0, n . s) [* unshadowed], grid search over s on the sphere, linear least squares for a, b.
# Usage: blender -b -P b0_fit_bl.py -- <site.npz> <photo.png> <mats.json> <out json>
import sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, PH, MJ, OUT = A[:4]
S = np.load(NPZ); names = list(S.keys()); T = np.concatenate([S[k].astype(float) for k in names]); pid = np.concatenate([[k] * len(S[k]) for k in names])
off = {k: int(np.flatnonzero(pid == k)[0]) for k in names}; MAT = np.array(json.load(open(MJ)))
bvh = BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E)
import bpy
img = bpy.data.images.load(PH); px = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)[::-1, :, :3]
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); L = lin(px) @ np.array([0.2126, 0.7152, 0.0722])
def hit(xx, yy):
    d = F_ + R_ * ((xx + .5 - 640) / f) - U_ * ((yy + .5 - 360) / f); d /= np.linalg.norm(d); h = bvh.ray_cast(ev, Vector(d), 3000.0)
    return (None, None, d) if h[0] is None else (int(h[2]), np.array(h[0]), d)
rows = []
for yy in range(40, 320):
    for xx in range(0, 420):
        i, p, d = hit(xx, yy)
        if i is None or pid[i] != '002': continue
        j = i - off['002']
        if MAT[j] != 0: continue
        if any(hit(xx + a, yy + b)[0] != i for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1))): continue
        if 112 <= j < 156: n = np.cross(T[i][1] - T[i][0], T[i][2] - T[i][0]); n /= np.linalg.norm(n); n = n if n @ d < 0 else -n; g = 'body'
        elif 184 <= j < 232 or 284 <= j < 332:
            c = np.array([-21.0, 112.0]) if j < 232 else np.array([21.0, 112.0]); n = np.r_[p[:2] - c, 0.0]; n /= np.linalg.norm(n); g = 'wsilo' if j < 232 else 'esilo'
        else: continue
        rows.append((xx, yy, j, g, n, p, float(L[yy, xx])))
N = np.array([r[4] for r in rows]); Pp = np.array([r[5] for r in rows]); Lv = np.array([r[6] for r in rows]); G = np.array([r[3] for r in rows]); J = np.array([r[2] for r in rows])
def shadowed(s):
    return np.array([bvh.ray_cast(Vector(p + n * 0.03), Vector(s), 3000.0)[0] is not None for p, n in zip(Pp, N)])
best = None
for el in np.arange(-30, 91, 3.0):
    for az in np.arange(-180, 180, 3.0):
        s = np.array([math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))])
        x = np.maximum(0, N @ s); M = np.c_[np.ones_like(x), x]; co, res, *_ = np.linalg.lstsq(M, Lv, rcond=None)
        r2 = 1 - ((M @ co - Lv) ** 2).sum() / ((Lv - Lv.mean()) ** 2).sum()
        if best is None or r2 > best[0]: best = (r2, s, co)
# refine
r2, s0, co = best
for step in (1.0, 0.25):
    el0, az0 = math.degrees(math.asin(s0[2])), math.degrees(math.atan2(s0[1], s0[0]))
    for el in np.arange(el0 - 3 * step, el0 + 3 * step + 1e-9, step):
        for az in np.arange(az0 - 3 * step, az0 + 3 * step + 1e-9, step):
            s = np.array([math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))])
            x = np.maximum(0, N @ s); M = np.c_[np.ones_like(x), x]; c_, *_ = np.linalg.lstsq(M, Lv, rcond=None); rr = 1 - ((M @ c_ - Lv) ** 2).sum() / ((Lv - Lv.mean()) ** 2).sum()
            if rr > best[0]: best = (rr, s, c_)
    r2, s0, co = best
sh = shadowed(s0); x = np.maximum(0, N @ s0) * ~sh; M = np.c_[np.ones_like(x), x]; cs, *_ = np.linalg.lstsq(M, Lv, rcond=None); r2s = 1 - ((M @ cs - Lv) ** 2).sum() / ((Lv - Lv.mean()) ** 2).sum()
grp = {}
for key, msk in (('eastFace', (J >= 146) & (J < 156)), ('bodyOther', (G == 'body') & ~((J >= 146) & (J < 156))), ('wsilo', G == 'wsilo'), ('esilo', G == 'esilo')):
    if msk.any():
        nm = N[msk].mean(0); grp[key] = {'n': int(msk.sum()), 'meanL': round(float(Lv[msk].mean()), 4), 'predNoShadow': round(float((co[0] + co[1] * np.maximum(0, N[msk] @ s0)).mean()), 4),
                                         'predShadow': round(float((cs[0] + cs[1] * np.maximum(0, N[msk] @ s0) * ~sh[msk]).mean()), 4), 'shadowShare': round(float(sh[msk].mean()), 3), 'meanN': nm.round(3).tolist()}
# per-normal class of the body (by dominant axis)
cls = {}
for k in range(len(N)):
    if G[k] != 'body': continue
    ax = int(np.argmax(np.abs(N[k]))); key = 'xyz'[ax] + ('+' if N[k][ax] > 0 else '-'); cls.setdefault(key, []).append(Lv[k])
rep = {'pixels': int(len(Lv)), 'towardLight': s0.round(4).tolist(), 'a_b': co.round(5).tolist(), 'r2': round(float(r2), 4), 'withShadow': {'a_b': cs.round(5).tolist(), 'r2': round(float(r2s), 4)},
       'groups': grp, 'bodyByNormal': {k: [len(v), round(float(np.mean(v)), 4), round(float(np.std(v)), 4)] for k, v in cls.items()}}
# point light: L = a + b * max(0, n . (q - p)) / |q - p|^3, coarse grid then two refinements
def pfit(q):
    v = q[None] - Pp; dist = np.linalg.norm(v, axis=1); x = np.maximum(0, (N * v).sum(1)) / dist ** 3; M = np.c_[np.ones_like(x), x]; c_, *_ = np.linalg.lstsq(M, Lv, rcond=None)
    return 1 - ((M @ c_ - Lv) ** 2).sum() / ((Lv - Lv.mean()) ** 2).sum(), c_
pb = (-9, None, None)
for qx in np.arange(-40, 81, 5.0):
    for qy in np.arange(20, 108, 5.0):
        for qz in np.arange(-5, 61, 5.0):
            r_, c_ = pfit(np.array([qx, qy, qz]))
            if c_[1] > 0 and r_ > pb[0]: pb = (r_, np.array([qx, qy, qz]), c_)
for step in (1.0, 0.25):
    q0 = pb[1]
    for dx in np.arange(-5, 6) * step:
        for dy in np.arange(-5, 6) * step:
            for dz in np.arange(-5, 6) * step:
                q = q0 + [dx, dy, dz]; r_, c_ = pfit(q)
                if c_[1] > 0 and r_ > pb[0]: pb = (r_, q, c_)
q = pb[1]; v = q[None] - Pp; dist = np.linalg.norm(v, axis=1); xq = np.maximum(0, (N * v).sum(1)) / dist ** 3; pred = pb[2][0] + pb[2][1] * xq
shq = np.array([bvh.ray_cast(Vector(p + n * 0.03), Vector((q - p) / np.linalg.norm(q - p)), float(np.linalg.norm(q - p)) - 0.05)[0] is not None for p, n in zip(Pp, N)])
rep['pointLight'] = {'pos': q.round(2).tolist(), 'a_b': pb[2].round(5).tolist(), 'r2': round(float(pb[0]), 4), 'shadowedShare': round(float(shq.mean()), 3),
                     'groups': {k: {'meanL': grp[k]['meanL'], 'pred': round(float(pred[m_].mean()), 4)} for k, m_ in (('eastFace', (J >= 146) & (J < 156)), ('bodyOther', (G == 'body') & ~((J >= 146) & (J < 156))), ('wsilo', G == 'wsilo'), ('esilo', G == 'esilo')) if m_.any()}}
# two-light model: shadowed lamp (re-fit position with shadows nearby) + directional fill s2 (unshadowed) + ambient
def m2(q, s2, shadow):
    v = q[None] - Pp; dist = np.linalg.norm(v, axis=1); xl = np.maximum(0, (N * v).sum(1)) / dist ** 3 * ~shadow; xf = np.maximum(0, N @ s2)
    M = np.c_[np.ones_like(xl), xl, xf]; c_, *_ = np.linalg.lstsq(M, Lv, rcond=None); return 1 - ((M @ c_ - Lv) ** 2).sum() / ((Lv - Lv.mean()) ** 2).sum(), c_, M @ c_
b2 = (-9,)
for el in np.arange(-60, 91, 5.0):
    for az in np.arange(-180, 180, 5.0):
        s2 = np.array([math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))])
        r_, c_, pr = m2(q, s2, shq)
        if c_[1] > 0 and c_[2] > 0 and r_ > b2[0]: b2 = (r_, s2, c_, pr)
if len(b2) > 1:
    r_, s2, c_, pr = b2
    rep['lampPlusFill'] = {'lamp': q.round(2).tolist(), 'fillToward': s2.round(3).tolist(), 'a_lamp_fill': c_.round(5).tolist(), 'r2': round(float(r_), 4),
                           'groups': {k: {'meanL': grp[k]['meanL'], 'pred': round(float(pr[m_].mean()), 4)} for k, m_ in (('eastFace', (J >= 146) & (J < 156)), ('bodyOther', (G == 'body') & ~((J >= 146) & (J < 156))), ('wsilo', G == 'wsilo'), ('esilo', G == 'esilo')) if m_.any()},
                           'byNormalClass': {k: round(float(c_[0] + c_[2] * max(0.0, float(np.array(v) @ s2))), 4) for k, v in (('x+', [1, 0, 0]), ('y-', [0, -1, 0]), ('y+', [0, 1, 0]), ('z+', [0, 0, 1]), ('z-', [0, 0, -1]))}}
np.savez_compressed(OUT.replace('.json', '_px.npz'), xy=np.array([(r[0], r[1]) for r in rows]), N=N, P=Pp, L=Lv, J=J)
json.dump(rep, open(OUT, 'w'), indent=1); print('FIT_OK', json.dumps(rep))
