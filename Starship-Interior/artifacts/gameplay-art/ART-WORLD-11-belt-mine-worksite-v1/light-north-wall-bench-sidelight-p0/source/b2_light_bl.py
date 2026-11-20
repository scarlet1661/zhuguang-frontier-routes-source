# north-wall624 bench side light (Claude), step 2: CPU simulation of ONE added spot (UE candela, inverse-square, shadowed) on the berth-wide frame.
# Conversion from the installed lamp L2 (b1 calibration): crusher shell luminance_lin = 0.1422 / lux; shell ambient-only level A = unlit median;
# a pixel's added light = pixel_lin * kappa * E * colour, kappa = b / A (albedo x ambient of each pixel taken from the frame itself; assumes the
# rock's ambient equals the shell's). Rock shape, materials, installed lamps, exposure and the feeder stay; nothing is drawn but light.
# Usage: blender -b -P b2_light_bl.py -- <scene npz> <base npz> <base json> <frame> <variants json> <risers json> <out dir>
import sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, BNPZ, BJ, PNG, VJ, RJ, OUT = A[:7]; os.makedirs(OUT, exist_ok=True)
import bpy
im = bpy.data.images.load(PNG); FR = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[::-1, :, :3]; bpy.data.images.remove(im)
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= 0.0031308, l * 12.92, 1.055 * np.clip(l, 0, None) ** (1 / 2.4) - 0.055)
Lw = np.array([0.2126, 0.7152, 0.0722]); FL = lin(FR); H, W = 720, 1280
S = np.load(NPZ); names = list(S.keys()); TS = np.concatenate([S[k].astype(float).reshape(-1, 3, 3) for k in names])
B = BVHTree.FromPolygons([tuple(p) for p in TS.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(TS))], epsilon=0.0)
Z = np.load(BNPZ, allow_pickle=True); HIT, NRM, PART, TRI = Z['HIT'], Z['NRM'], Z['PART'], Z['TRI']; off = int(Z['off624']); REG = Z['REG']; i624 = names.index('north-wall624')
CAL = json.load(open(BJ))['calibration']; KAPPA = CAL['b'] / CAL['unlitMedianLin']
VAR = json.load(open(VJ)); RS = json.load(open(RJ))
face = np.where(PART == i624, TRI - off, -1)
def faces_mask(fl): return np.isin(face, fl)
G = {'riserESE_37_38': faces_mask([48, 49]), 'riserS_61': faces_mask([78, 484]), 'riserS_25_26': faces_mask([32, 33])}
treadF = [int(i) for i in range(len(REG)) if REG[i] == 'quarry']
up = NRM[..., 2] > 0.8; G['lowerTread'] = (PART == i624) & up & (HIT[..., 2] > 7.5) & (HIT[..., 2] < 10.5) & (HIT[..., 0] < -140)
G['naturalWall'] = ((PART == i624) & np.isin(face, [i for i in range(len(REG)) if REG[i] != 'quarry'])) | (PART == names.index('foundation574/rock00'))
G['upperBenches'] = (PART == i624) & np.isin(face, treadF) & (HIT[..., 2] > 10.5)
G['reuse00_redTankAndWalls'] = PART == names.index('reuse00'); G['berthPadDecks'] = np.isin(PART, [names.index(k) for k in ('berth', '009', '008')])
def lampE(m):
    mount = np.array(m['mountSiteM'], float); ax = np.array(m['aimSiteM'], float) - mount; ax /= np.linalg.norm(ax); R = m['attenuationRadiusM']; ci, co = math.cos(math.radians(m['innerConeDeg'])), math.cos(math.radians(m['outerConeDeg']))
    Eo = np.zeros((H, W)); hitmask = PART >= 0; ys, xs = np.nonzero(hitmask)
    P = HIT[hitmask].astype(float); N = NRM[hitmask].astype(float); v = mount[None] - P; d2 = (v * v).sum(1); dd = np.sqrt(d2); l = v / dd[:, None]
    ca = -(l @ ax); cin = (N * l).sum(1); ok = (d2 < R * R) & (ca > co) & (cin > 0)
    for k in np.flatnonzero(ok):
        h = B.ray_cast(Vector(P[k] + N[k] * 0.02), Vector(l[k]), float(dd[k]) - 0.6)
        if h[0] is not None: continue
        win = max(0.0, 1 - (d2[k] / (R * R)) ** 2) ** 2; cone = min(1.0, max(0.0, (ca[k] - co) / (ci - co))) ** 2
        Eo[ys[k], xs[k]] = m['candela'] * cin[k] / d2[k] * win * cone
    return Eo
def save(arr, path):
    im = bpy.data.images.new('o', W, H, alpha=False); im.pixels[:] = np.concatenate([arr[::-1], np.ones((H, W, 1))], axis=2).ravel().tolist(); im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
L0 = np.round(FR * 255) @ Lw; rep = {'kappaPerLux': KAPPA, 'calibration': CAL, 'variants': {}}
def edge_contrast(Lm, a, b):
    # |median(a) - median(b)| over pixels of a that touch b (4-neighbour), the visible border between two groups
    nb = np.zeros_like(a)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): nb |= np.roll(np.roll(b, dy, 0), dx, 1)
    ea = a & nb; nb2 = np.zeros_like(b)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): nb2 |= np.roll(np.roll(a, dy, 0), dx, 1)
    eb = b & nb2
    return (round(float(np.median(Lm[ea]) - np.median(Lm[eb])), 1), int(ea.sum())) if ea.any() and eb.any() else (None, 0)
for V in VAR:
    E_ = lampE(V); col = np.array(V['colour'], float); col = col / (col @ Lw)
    OUTL = FL * (1 + KAPPA * E_[..., None] * col[None, None]); o8 = np.clip(np.round(srgb(OUTL) * 255), 0, 255); L1 = o8 @ Lw; dL = L1 - L0
    save(o8 / 255.0, os.path.join(OUT, V['name'] + '-720.png')); np.save(os.path.join(OUT, V['name'] + '-E.npy'), E_.astype(np.float32))
    g = {}
    for k, m in G.items():
        if not m.any(): continue
        g[k] = {'px': int(m.sum()), 'lumBeforeAfterMedian': [round(float(np.median(L0[m])), 1), round(float(np.median(L1[m])), 1)], 'deltaOver4': int((dL[m] > 4).sum()), 'deltaOver8': int((dL[m] > 8).sum()), 'deltaMax': round(float(dL[m].max()), 1),
                'luxMedianLit': round(float(np.median(E_[m][E_[m] > 0])), 4) if (E_[m] > 0).any() else 0.0}
    lit = dL > 4; ys, xs = np.nonzero(lit)
    others = lit & ~np.zeros_like(lit); counted = np.zeros_like(lit)
    for k in ('riserESE_37_38', 'riserS_61', 'riserS_25_26', 'lowerTread', 'naturalWall', 'upperBenches'): counted |= G[k]
    rep['variants'][V['name']] = {'lamp': V, 'groups': g, 'litPxDeltaOver4': int(lit.sum()), 'litBox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if lit.any() else None,
        'litOutsideBenchAndWallPx': int((lit & ~counted).sum()), 'litOutsideByPart': {names[p]: int(((PART == p) & lit & ~counted).sum()) for p in np.unique(PART[lit & ~counted]) if p >= 0},
        'edges': {'riserESE_vs_tread': [edge_contrast(L0, G['riserESE_37_38'], G['lowerTread']), edge_contrast(L1, G['riserESE_37_38'], G['lowerTread'])],
                  'riserS61_vs_tread': [edge_contrast(L0, G['riserS_61'], G['lowerTread']), edge_contrast(L1, G['riserS_61'], G['lowerTread'])],
                  'riserESE_vs_riserS61': [edge_contrast(L0, G['riserESE_37_38'], G['riserS_61']), edge_contrast(L1, G['riserESE_37_38'], G['riserS_61'])],
                  'bench_vs_naturalWall': [edge_contrast(L0, G['riserESE_37_38'] | G['riserS_61'] | G['lowerTread'], G['naturalWall']), edge_contrast(L1, G['riserESE_37_38'] | G['riserS_61'] | G['lowerTread'], G['naturalWall'])]}}
    print('VAR', V['name'], json.dumps({k: v for k, v in rep['variants'][V['name']].items() if k != 'lamp'}))
json.dump(rep, open(os.path.join(OUT, 'light.json'), 'w'), indent=1)
