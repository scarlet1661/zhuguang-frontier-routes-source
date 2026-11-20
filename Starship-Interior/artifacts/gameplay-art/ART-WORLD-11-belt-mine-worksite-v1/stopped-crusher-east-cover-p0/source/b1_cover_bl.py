# MAIN704 (Claude): one removable inspection cover cut INTO the crusher 002 east face (x = 12.5 m), inside the original box: the face gets a
# rectangular opening, a 0.30 m perimeter slot 0.45 m deep (slot walls = slot 1, dark frame), the cover plate inset 0.10 m (slot 0, shell),
# two lifting-lug pockets on its top edge and a handle bar on the north edge (the opening side; removal = out along +x, then down).
# Same-light CPU check: rays from the MAIN665 berth-wide eye, 4x4 per pixel in the face window, flat normals, star light (0.888, -0.177, 0.424)
# with shadow rays; after = real frame * shade_after / shade_before. Also grey frames and the +x clearance from the cover.
# Usage: blender -b -P b1_cover_bl.py -- <site.npz> <photo.png> <params.json> <out dir>
import sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, PH, PJ, OUT = A[:4]; os.makedirs(OUT, exist_ok=True); PRM = json.load(open(PJ))
S = np.load(NPZ); names = list(S.keys()); base = {k: S[k].astype(float) for k in names}
CR = base['002'].copy(); EAST = list(range(146, 156)); XF = 12.5
Y0, Y1, Z0, Z1 = PRM['coverY'] + PRM['coverZ']; G, DEP, INS = PRM['slotM'], PRM['slotDepthM'], PRM['plateInsetM']
NEW = []; GRP = []
def quad(a, b, c, d, g):
    NEW.extend([[a, b, c], [a, c, d]]); GRP.extend([g, g])
P3 = lambda y, z, x=XF: np.array([x, y, z], float)
# east face outline (12-gon with the chamfer notches) minus the opening (Y0-G .. Y1+G, Z0-G .. Z1+G), as four strips
oy0, oy1, oz0, oz1 = Y0 - G, Y1 + G, Z0 - G, Z1 + G
outline = [(108.0, 7.0), (127.0, 7.0), (127.0, 8.2), (126.9, 8.3), (126.9, 28.4), (127.0, 28.5), (127.0, 29.0), (108.0, 29.0), (108.0, 28.5), (108.1, 28.4), (108.1, 8.3), (108.0, 8.2)]
def ear(poly):
    P = [np.array(p, float) for p in poly]; idx = list(range(len(P))); out = []
    area = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    if area < 0: idx = idx[::-1]
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    while len(idx) > 3:
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if cr(P[i0], P[i1], P[i2]) <= 1e-12: continue
            ok = True
            for j in idx:
                if j in (i0, i1, i2): continue
                q = P[j]
                if cr(P[i0], P[i1], q) >= -1e-12 and cr(P[i1], P[i2], q) >= -1e-12 and cr(P[i2], P[i0], q) >= -1e-12: ok = False; break
            if ok: out.append((P[i0], P[i1], P[i2])); idx.pop(k); break
        else: raise RuntimeError('ear clipping failed')
    out.append(tuple(P[i] for i in idx)); return out
def clip_outline(ylo, yhi, zlo, zhi):
    pts = [p for p in outline]; res = []
    def clip(poly, axis, val, keep_ge):
        out = []
        for i in range(len(poly)):
            a, b = np.array(poly[i - 1]), np.array(poly[i]); ina = (a[axis] >= val) if keep_ge else (a[axis] <= val); inb = (b[axis] >= val) if keep_ge else (b[axis] <= val)
            if inb:
                if not ina: t = (val - a[axis]) / (b[axis] - a[axis]); out.append(tuple(a + (b - a) * t))
                out.append(tuple(b))
            elif ina: t = (val - a[axis]) / (b[axis] - a[axis]); out.append(tuple(a + (b - a) * t))
        return out
    p = clip(clip(clip(clip(pts, 0, ylo, True), 0, yhi, False), 1, zlo, True), 1, zhi, False); return p
strips = [clip_outline(100, oy0, 0, 40), clip_outline(oy1, 140, 0, 40), clip_outline(oy0, oy1, 0, oz0), clip_outline(oy0, oy1, oz1, 40)]
for poly in strips:
    q = []
    for p in poly:
        if not q or np.hypot(p[0] - q[-1][0], p[1] - q[-1][1]) > 1e-9: q.append(p)
    if len(q) > 1 and np.hypot(q[0][0] - q[-1][0], q[0][1] - q[-1][1]) < 1e-9: q.pop()
    for a, b, c in ear(q): NEW.append([P3(*a), P3(*b), P3(*c)]); GRP.append('face')
# slot: outer walls (box side) from the face to the slot floor, slot floor, inner walls (plate edges) up to the inset plate face
xb, xp = XF - DEP, XF - INS
for (ya, za), (yb, zb) in (((oy0, oz0), (oy1, oz0)), ((oy1, oz0), (oy1, oz1)), ((oy1, oz1), (oy0, oz1)), ((oy0, oz1), (oy0, oz0))):
    quad(P3(ya, za), P3(yb, zb), P3(yb, zb, xb), P3(ya, za, xb), 'slot')
for (ya, za), (yb, zb) in (((Y0, Z0), (Y1, Z0)), ((Y1, Z0), (Y1, Z1)), ((Y1, Z1), (Y0, Z1)), ((Y0, Z1), (Y0, Z0))):
    quad(P3(ya, za, xp), P3(ya, za, xb), P3(yb, zb, xb), P3(yb, zb, xp), 'edge')
for (ya, yb, za, zb) in ((oy0, oy1, oz0, Z0), (oy0, oy1, Z1, oz1), (oy0, Y0, Z0, Z1), (Y1, oy1, Z0, Z1)):
    quad(P3(ya, za, xb), P3(yb, za, xb), P3(yb, zb, xb), P3(ya, zb, xb), 'slot')
# plate face (inset), with two lug pockets on the top edge (0.6 x 0.6 x 0.3 m) and a handle bar on the north edge inside the plate depth
def boxv(lo, hi, g):
    lo, hi = np.array(lo, float), np.array(hi, float); c = (lo + hi) / 2; V = [np.array([x, y, z]) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    for f in [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]:
        q = [V[i] for i in f]
        if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), sum(q) / 4 - c) < 0: q = q[::-1]
        NEW.extend([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]); GRP.extend([g, g])
quad(P3(Y0, Z0, xp), P3(Y1, Z0, xp), P3(Y1, Z1, xp), P3(Y0, Z1, xp), 'plate')
for yc in (Y0 + 1.2, Y1 - 1.2): boxv([xp - 0.30, yc - 0.3, Z1 - 0.6], [xp + 0.001, yc + 0.3, Z1 - 0.05], 'lug')
boxv([xp - 0.05, Y1 - 0.45, (Z0 + Z1) / 2 - 1.2], [xp + 0.08, Y1 - 0.25, (Z0 + Z1) / 2 + 1.2], 'handle')
NEW = np.array(NEW); GRP = np.array(GRP)
CR2 = np.concatenate([np.delete(CR, EAST, axis=0), NEW])
assert NEW[..., 0].max() <= XF + 1e-9, 'cover leaves the box'
# ---- scenes
mk = lambda T: BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
others = np.concatenate([base[k] for k in names if k != '002']); TB = np.concatenate([others, CR]); TA = np.concatenate([others, CR2]); BB, BA = mk(TB), mk(TA)
def fn(T): n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
NB, NA = fn(TB), fn(TA); SUN = np.array([0.8882, -0.1774, 0.4238]); SUN /= np.linalg.norm(SUN)
E = np.array([109.82372, -109.82372, 39.4383]); Pp, Yy = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(Pp) * math.cos(Yy), math.cos(Pp) * math.sin(Yy), math.sin(Pp)]); R_ = np.array([-math.sin(Yy), math.cos(Yy), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E)
def proj(p): d = np.asarray(p) - E; z = d @ F_; return np.array([640 + f * (d @ R_) / z, 360 - f * (d @ U_) / z])
LT = PRM['light']; LQ = np.array(LT['lamp']); LA, LB, LF = LT['a_lamp_fill']; LS = np.array(LT['fillToward']); LS /= np.linalg.norm(LS)
def shade(B, N, d):
    """real-frame fitted light (b0 fit.json lampPlusFill): ambient + shadowed point lamp (1/r^2 cos) + unshadowed directional fill, floor 0.005"""
    h = B.ray_cast(ev, Vector(d), 3000.0)
    if h[0] is None: return None, None
    p = np.array(h[0]); n = N[h[2]]; n = n if n @ d < 0 else -n; v = LQ - p; dist = np.linalg.norm(v); lamp = max(0.0, float(n @ v)) / dist ** 3
    if lamp > 0 and B.ray_cast(Vector(p + n * 0.02), Vector(v / dist), dist - 0.05)[0] is not None: lamp = 0.0
    return max(0.005, LA + LB * lamp + LF * max(0.0, float(n @ LS))), h[2]
q = np.array([proj(p) for p in NEW.reshape(-1, 3)]); x0, y0 = np.floor(q.min(0)).astype(int) - 6; x1, y1 = np.ceil(q.max(0)).astype(int) + 6
SS = 4; RB = np.ones((720, 1280)); RA = np.ones((720, 1280)); GB = np.zeros((720, 1280)); GA = np.zeros((720, 1280)); nb = len(others) + len(CR) - len(EAST) * 0
for yy in range(y0, y1):
    for xx in range(x0, x1):
        sb = sa = 0.0
        for sy in range(SS):
            for sx in range(SS):
                d = F_ + R_ * ((xx + (sx + .5) / SS - 640) / f) - U_ * ((yy + (sy + .5) / SS - 360) / f); d /= np.linalg.norm(d)
                b_, _ = shade(BB, NB, d); a_, _ = shade(BA, NA, d); sb += b_ or 0.0; sa += a_ or 0.0
        RB[yy, xx], RA[yy, xx] = sb / SS ** 2, sa / SS ** 2
import bpy
img = bpy.data.images.load(PH); px = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)[::-1, :, :3]
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= 0.0031308, l * 12.92, 1.055 * np.clip(l, 0, None) ** (1 / 2.4) - 0.055)
ratio = np.where(RB > 1e-6, RA / np.maximum(RB, 1e-6), 1.0); after = np.clip(srgb(lin(px) * ratio[..., None]), 0, 1)
def save(arr, path):
    im = bpy.data.images.new('o', 1280, 720, alpha=False); im.pixels[:] = np.concatenate([arr[::-1], np.ones((720, 1280, 1))], axis=2).ravel().tolist(); im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
save(after, os.path.join(OUT, 'berth-wide_after_720.png'))
gb = np.repeat(np.clip(RB, 0, 1)[..., None], 3, -1); ga = np.repeat(np.clip(RA, 0, 1)[..., None], 3, -1); save(gb, os.path.join(OUT, 'grey_before_window.png')); save(ga, os.path.join(OUT, 'grey_after_window.png'))
lum = lambda a: (np.round(a * 255) @ [0.2126, 0.7152, 0.0722]); dl = lum(after) - lum(px)
# +x clearance from the cover (plate face corners grid) to anything in the scene, and what it hits
cl = []
for yv in np.linspace(Y0, Y1, 11):
    for zv in np.linspace(Z0, Z1, 17):
        h = BA.ray_cast(Vector((XF + 0.01, yv, zv)), Vector((1, 0, 0)), 200.0)
        if h[0] is not None: cl.append((h[3] + 0.01 + (XF - xp) * 0, yv, zv, int(h[2])))
pidA = np.concatenate([[k] * len(base[k]) for k in names if k != '002'] + [['002'] * len(CR2)])
mn = min(cl, key=lambda c: c[0]) if cl else None
rep = {'params': PRM, 'newTris': int(len(NEW)), 'byGroup': {g: int((GRP == g).sum()) for g in sorted(set(GRP))}, 'crusherTrisAfter': int(len(CR2)), 'insideBox': True,
       'window': [int(x0), int(y0), int(x1), int(y1)], 'changedPx>8': int((np.abs(dl) > 8).sum()), 'changedPx>20': int((np.abs(dl) > 20).sum()), 'darkerPx>20': int((dl < -20).sum()),
       'coverPx': [round(float(np.ptp(q[:, 0])), 1), round(float(np.ptp(q[:, 1])), 1)],
       'removalPlusX': {'minClearM': round(mn[0], 3) if mn else None, 'atYZ': [round(mn[1], 2), round(mn[2], 2)] if mn else None, 'hitPart': str(pidA[mn[3]]) if mn else None,
                        'samples': len(cl), 'freeSamples': 11 * 17 - len(cl), 'allHits': sorted(set(str(pidA[c[3]]) for c in cl))}}
np.savez_compressed(os.path.join(OUT, 'cover.npz'), NEW=NEW, GRP=GRP, RB=RB, RA=RA)
json.dump(rep, open(os.path.join(OUT, 'cover.json'), 'w'), indent=1); print('COVER_OK', json.dumps(rep))
