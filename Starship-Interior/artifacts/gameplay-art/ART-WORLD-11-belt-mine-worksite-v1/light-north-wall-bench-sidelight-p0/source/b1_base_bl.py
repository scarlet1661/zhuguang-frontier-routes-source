# north-wall624 bench side light (Claude), step 1: full-frame primary hits on Berth711/textures/720/berth-wide.png (MAIN665 berth-wide camera,
# E711-01 scene incl. the installed gallery), the installed lamp calibration and the mount geometry on reuse00.
# Installed belt_mine lamps (WayfarerOuterArt.cpp, attached to world/belt_mine, candela, inverse-square, cast shadows):
#   L1 mount (100, -122, 84.94) -> (74, -91, 25) m, 30000 cd, radius 114 m, inner / outer 18 / 32 deg
#   L2 mount (30, 73, 33.45)   -> (-8, 108, 14) m,  7500 cd, radius  82 m, inner / outer 17 / 35 deg
# UE spot terms: E = I cos(i) / d^2 * (saturate(1 - (d^2/R^2)^2))^2 * (saturate((cos a - cos outer) / (cos inner - cos outer)))^2, shadowed.
# Calibration: crusher 002 south-facing shell pixels lit by L2: luminance_linear = a + b * E2 -> ambient equivalent E_amb = a / b (lux).
# Usage: blender -b -P b1_base_bl.py -- <scene npz> <obj> <blockout> <frame> <out npz> <out json>
import sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, OBJ, BLK, PNG, ONPZ, OJ = A[:6]
import bpy
im = bpy.data.images.load(PNG); FR = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[::-1, :, :3]; bpy.data.images.remove(im)
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); Lw = np.array([0.2126, 0.7152, 0.0722]); LL = lin(FR) @ Lw
S = np.load(NPZ); names = list(S.keys()); parts = [S[k].astype(float).reshape(-1, 3, 3) for k in names]; TS = np.concatenate(parts); cum = np.cumsum([len(p) for p in parts])
NT = np.cross(TS[:, 1] - TS[:, 0], TS[:, 2] - TS[:, 0]); NT /= np.maximum(np.linalg.norm(NT, axis=1), 1e-12)[:, None]
B = BVHTree.FromPolygons([tuple(p) for p in TS.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(TS))], epsilon=0.0)
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E); H, W = 720, 1280
HIT = np.zeros((H, W, 3), np.float32); NRM = np.zeros((H, W, 3), np.float32); PART = np.full((H, W), -1, np.int16); TRI = np.full((H, W), -1, np.int32)
for yy in range(H):
    for xx in range(W):
        d = F_ + R_ * ((xx + .5 - 640) / f) - U_ * ((yy + .5 - 360) / f); d /= np.linalg.norm(d); h = B.ray_cast(ev, Vector(d), 6000.0)
        if h[0] is None: continue
        n = NT[h[2]]; n = n if n @ d < 0 else -n
        HIT[yy, xx] = h[0]; NRM[yy, xx] = n; TRI[yy, xx] = h[2]; PART[yy, xx] = int(np.searchsorted(cum, h[2], side='right'))
def lamp_E(mount, target, cd, R, inner, outer, mask):
    mount = np.array(mount, float); ax = np.array(target, float) - mount; ax /= np.linalg.norm(ax); ys, xs = np.nonzero(mask); Eo = np.zeros((H, W), np.float32)
    ci, co = math.cos(math.radians(inner)), math.cos(math.radians(outer))
    for y, x in zip(ys, xs):
        p = HIT[y, x].astype(float); v = mount - p; d2 = v @ v; dd = math.sqrt(d2); l = v / dd
        if d2 >= R * R: continue
        ca = float(-l @ ax)
        if ca <= co: continue
        ci_ = float(NRM[y, x] @ l)
        if ci_ <= 0: continue
        h = B.ray_cast(Vector(p + NRM[y, x] * 0.02), Vector(l), dd - 0.3)
        if h[0] is not None: continue
        win = max(0.0, 1 - (d2 / (R * R)) ** 2) ** 2; cone = min(1.0, max(0.0, (ca - co) / (ci - co))) ** 2
        Eo[y, x] = cd * ci_ / d2 * win * cone
    return Eo
# ---- calibration on the crusher (002) shell, south-facing, lit or not by L2
i002 = names.index('002'); rgb = np.round(FR * 255)
m002 = (PART == i002) & (NRM[..., 1] < -0.8) & (rgb[..., 0] - rgb[..., 2] > 25)
E2 = lamp_E((30, 73, 33.45), (-8, 108, 14), 7500, 82, 17, 35, m002)
x = E2[m002].astype(float); yv = LL[m002]; Am = np.c_[np.ones_like(x), x]; coef, res, *_ = np.linalg.lstsq(Am, yv, rcond=None); pred = Am @ coef; r2 = 1 - ((yv - pred) ** 2).sum() / ((yv - yv.mean()) ** 2).sum()
cal = {'pixels': int(m002.sum()), 'litPixels': int((x > 0).sum()), 'E2luxRange': [float(x.min()), float(np.percentile(x, 50)), float(x.max())], 'a': float(coef[0]), 'b': float(coef[1]), 'r2': float(r2), 'EambLux': float(coef[0] / coef[1]) if coef[1] > 0 else None,
       'unlitMedianLin': float(np.median(yv[x == 0])) if (x == 0).any() else None, 'litMedianLin': float(np.median(yv[x > 0])) if (x > 0).any() else None}
# ---- mount geometry on reuse00: roof height near the west end
i00 = names.index('reuse00'); T00 = parts[i00]; V00 = T00.reshape(-1, 3)
roof = []
for xq in (-95.0, -93.0, -91.0, -89.0):
    for yq in (100.0, 104.0, 108.0, 111.0, 113.0):
        h = B.ray_cast(Vector((xq, yq, 60.0)), Vector((0, 0, -1.0)), 80.0)
        if h[0] is not None: roof.append([xq, yq, round(h[0].z, 3), names[int(np.searchsorted(cum, h[2], side='right'))]])
REG = np.array(json.load(open(BLK))['regions']); inw = names.index('north-wall624'); off = int(cum[inw - 1]) if inw else 0
np.savez_compressed(ONPZ, HIT=HIT, NRM=NRM, PART=PART, TRI=TRI, names=np.array(names), off624=off, REG=REG)
json.dump({'calibration': cal, 'reuse00Bounds': [V00.min(0).round(2).tolist(), V00.max(0).round(2).tolist()], 'roofProbe': roof}, open(OJ, 'w'), indent=1)
print('BASE_OK', json.dumps(cal), json.dumps(roof[:20]))
