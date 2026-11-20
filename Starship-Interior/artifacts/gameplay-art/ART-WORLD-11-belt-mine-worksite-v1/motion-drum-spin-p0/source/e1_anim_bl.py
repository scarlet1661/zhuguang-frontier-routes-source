# Feeder711 drum spin sample (Claude): isolated CPU preview of the mining drum turning, berth-wide 720p, no annotations.
# Geometry Feeder711/north-wall-feeder.obj (2072 tris; the two 'g drum' runs, the second with the 48 engineering closure faces, turn together);
# UV / swatch roles from the frozen uv-north-wall-feeder-p0/data/uv0.json. Axis from the drum's own end-disc normals + a circle fit of its rim
# vertices. Direction: the tooth tips at the rock contact move DOWN (toward the receiving hopper under the drum). Shading and calibration as
# E711-03 d1_uv_bl.py (frame rock-luminance model x swatch / rock albedo x k fitted to the engineering capture); only the drum window is
# re-rendered per frame, everything else is the frozen E711-03 composite. Frames: 1 s still (frame 0) + 3 s loop at 30 fps.
# Usage: blender -b -P e1_anim_bl.py -- <scene npz> <obj> <input.json> <uv0.json> <W11 BC> <rock BC> <base 720> <capture 720> <frozen composite> <params.json> <out dir>
import sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, OBJ, INJ, UVJ, W11, RCK, BASE, CAP, FROZ, PJ, OUT = A[:11]; os.makedirs(os.path.join(OUT, 'frames'), exist_ok=True)
IN = json.load(open(INJ, encoding='utf-8')); UVD = json.load(open(UVJ)); PRM = json.load(open(PJ))
P = []; TRI = []; GR = []; g = None; runs = []
for line in open(OBJ, encoding='ascii'):
    t = line.split()
    if not t: continue
    if t[0] == 'v': P.append([float(x) for x in t[1:4]])
    elif t[0] == 'g': g = t[1]; runs.append([g, len(TRI)])
    elif t[0] == 'f':
        ids = [int(x.split('/')[0]) - 1 for x in t[1:]]
        for j in range(1, len(ids) - 1): TRI.append([ids[0], ids[j + 1], ids[j]]); GR.append(g)
P = np.array(P); TRI = np.array(TRI); GR = np.array(GR); T = P[TRI]; nF = len(T); assert nF == len(UVD['rolePerFace'])
drumRuns = [(r[1], (runs[k + 1][1] if k + 1 < len(runs) else nF)) for k, r in enumerate(runs) if r[0] == 'drum']
role = np.array(UVD['rolePerFace']); ROT = np.flatnonzero(GR == 'drum'); FIX = np.setdiff1d(np.arange(nF), ROT)
# ---- axis and centre from the drum itself
nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); area = 0.5 * np.linalg.norm(nrm, axis=1); nrm /= np.linalg.norm(nrm, axis=1)[:, None]
dn = nrm[ROT]; best = None
for i in range(len(dn)):
    c = (np.abs(dn @ dn[i]) > 0.9995).sum()
    if best is None or c > best[0]: best = (c, dn[i])
k0 = best[1]; sel = np.abs(dn @ k0) > 0.9995; ax = (dn[sel] * np.sign(dn[sel] @ k0)[:, None] * area[ROT][sel][:, None]).sum(0); ax /= np.linalg.norm(ax)
V = T[ROT].reshape(-1, 3); e1 = np.cross(ax, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
q2 = np.c_[V @ e1, V @ e2]; s_ = V @ ax
Ac = np.c_[2 * q2, np.ones(len(q2))]; bc = (q2 ** 2).sum(1); cx, cy, cc = np.linalg.lstsq(Ac, bc, rcond=None)[0]; rr = np.sqrt(cc + cx * cx + cy * cy)
CEN = e1 * cx + e2 * cy + ax * (s_.min() + s_.max()) / 2
rad = np.hypot(q2[:, 0] - cx, q2[:, 1] - cy); radii = sorted(set(np.round(rad, 3)))
# ---- direction: at the contact (the point of the tip circle nearest the wall, i.e. toward -wallNormal) the tip velocity must point down
WN = np.array(PRM['wallNormal']); WN = WN - ax * (WN @ ax); WN /= np.linalg.norm(WN); dcon = -WN                 # from the centre toward the rock face
sgn = 1.0 if (np.cross(ax, dcon) @ np.array([0, 0, -1.0])) > 0 else -1.0; AXR = ax * sgn                        # right-hand rotation about AXR, positive angle
HOP = np.array(PRM['hopperMouthCentre']); vel_con = np.cross(AXR, dcon)                                          # unit tangential direction at the contact
RATE = PRM['degPerSec']; FPS = PRM['fps']; NLOOP = int(PRM['loopSec'] * FPS); NSTILL = int(PRM['stillSec'] * FPS)
def rot(X, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); Xc = X - CEN
    return CEN + Xc * c + np.cross(AXR, Xc) * s + AXR * (Xc @ AXR)[..., None] * (1 - c)
# ---- shading model, identical to E711-03 d1_uv_bl.py
VS = 0.968505859375
SW = {'shell': ('W11', 0.03125, VS), 'metal': ('W11', 0.21875, VS), 'wear': ('W11', 0.28125, VS), 'dark': ('W11', 0.09375, VS), 'ore': ('RCK', 0.5, 0.5), 'oreLight': ('RCK', 0.2109375, 0.734375), 'rim': ('RIM', 0.5, 0.5)}
import bpy
def load(p):
    im = bpy.data.images.load(p); a = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[::-1, :, :3]; bpy.data.images.remove(im); return a
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= 0.0031308, l * 12.92, 1.055 * np.clip(l, 0, None) ** (1 / 2.4) - 0.055)
PG = {'W11': load(W11), 'RCK': load(RCK)}; TINT = {'W11': np.array([1.0, 1.0, 1.0]), 'RCK': np.array([0.92, 0.90, 0.88])}
def swatch_lin(k):
    pg, u, v = SW[k]
    if pg == 'RIM': return np.array([0.62, 0.40, 0.06])
    im = PG[pg]; H, W = im.shape[:2]; x, y = int(u * W), int(v * H); return lin(im[y - 3:y + 4, x - 3:x + 4].reshape(-1, 3)).mean(0) * TINT[pg]
ALB = {k: swatch_lin(k) for k in SW}
S = np.load(NPZ); names = list(S.keys()); TS = np.concatenate([S[k].astype(float) for k in names]); cum = np.cumsum([len(S[k]) for k in names])
mk = lambda TT: BVHTree.FromPolygons([tuple(p) for p in TT.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(TT))], epsilon=0.0)
BS = mk(TS); nT = len(TS); BF = mk(np.concatenate([TS, T[FIX]]))
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E)
def proj(p): d = np.asarray(p, float) - E; z = d @ F_; return np.array([640 + f * (d @ R_) / z, 360 - f * (d @ U_) / z])
LB, LC = lin(load(BASE)), lin(load(CAP)); FRZ = load(FROZ); Lw = np.array([0.2126, 0.7152, 0.0722])
WNs = np.array([0.0445, -0.999, 0.0]); rows = []
for yy in range(100, 270, 2):
    for xx in range(680, 1100, 2):
        d = F_ + R_ * ((xx + .5 - 640) / f) - U_ * ((yy + .5 - 360) / f); d /= np.linalg.norm(d); h = BS.ray_cast(ev, Vector(d), 3000.0)
        if h[0] is None or names[np.searchsorted(cum, h[2], side='right')] != 'foundation574/rock00': continue
        n = np.cross(TS[h[2]][1] - TS[h[2]][0], TS[h[2]][2] - TS[h[2]][0]); n /= np.linalg.norm(n); n = n if n @ d < 0 else -n; rows.append((n, LB[yy, xx] @ Lw))
Nn = np.array([r[0] for r in rows]); Lv = np.array([r[1] for r in rows])
Lwall = float(np.median(Lv[(Nn @ WNs) > 0.9])); Lfloor = float(np.median(Lv[Nn[:, 2] > 0.9])); Lamb = 0.6 * min(Lwall, Lfloor)
ROCK_ALB = float(lin(np.array([0.55, 0.54, 0.51])) @ Lw)
def light(n):
    up, wl = max(0.0, float(n[2])), max(0.0, float(n @ WNs)); return (max(0.0, 1 - up - wl) * Lamb + up * Lfloor + wl * Lwall) / ROCK_ALB
KCAL = PRM['kcal']                                                                                       # E711-03 calibration (uv-report.json kP90)
# ---- per-frame render of the drum window
qq = np.array([proj(p) for p in T[ROT].reshape(-1, 3)]); x0, y0 = np.floor(qq.min(0)).astype(int) - 4; x1, y1 = np.ceil(qq.max(0)).astype(int) + 4
SS = 4; DRN = nrm[ROT]
# base = the engineering ordinary-client capture WITH the E711-03 UV (FROZ). Drum sub-samples are rendered and scaled (KADJ) so that frame 0
# matches the capture's own drum pixels; non-drum sub-samples keep the capture where the capture pixel had no drum, else: fixed feeder parts
# rendered with the same scale, rock from the feeder-free base photo scaled to the capture's rock level (RRATIO).
LFZ = lin(FRZ); KADJ = 1.0; RRATIO = 1.0; COV0 = None
def render(deg, raw=False):
    TD = rot(T[ROT].reshape(-1, 3), deg).reshape(-1, 3, 3); ND = np.cross(TD[:, 1] - TD[:, 0], TD[:, 2] - TD[:, 0]); ND /= np.linalg.norm(ND, axis=1)[:, None]; BD = mk(TD)
    out = FRZ.copy(); ids = np.zeros((y1 - y0, x1 - x0), int); dsum = np.zeros((y1 - y0, x1 - x0))
    for yy in range(y0, y1):
        for xx in range(x0, x1):
            acc = np.zeros(3); nd = 0; dacc = 0.0
            for sy in range(SS):
                for sx in range(SS):
                    d = F_ + R_ * ((xx + (sx + .5) / SS - 640) / f) - U_ * ((yy + (sy + .5) / SS - 360) / f); d /= np.linalg.norm(d); v = Vector(d)
                    hf = BF.ray_cast(ev, v, 3000.0); hd = BD.ray_cast(ev, v, 3000.0)
                    if hd[0] is not None and (hf[0] is None or hd[3] < hf[3]):
                        n = ND[hd[2]] if ND[hd[2]] @ d < 0 else -ND[hd[2]]; c_ = light(n) * ALB[role[ROT[hd[2]]]] * KCAL; dacc += float(c_ @ Lw); acc += c_ * KADJ; nd += 1
                    elif raw or COV0 is None or COV0[yy - y0, xx - x0] == 0: acc += LFZ[yy, xx]
                    elif hf[0] is None or hf[2] < nT: acc += LB[yy, xx] * RRATIO
                    else:
                        k = FIX[hf[2] - nT]; n = nrm[k] if nrm[k] @ d < 0 else -nrm[k]; acc += light(n) * ALB[role[k]] * KCAL * KADJ
            if nd or (COV0 is not None and COV0[yy - y0, xx - x0] > 0): out[yy, xx] = np.clip(srgb(acc / SS ** 2), 0, 1)
            ids[yy - y0, xx - x0] = nd; dsum[yy - y0, xx - x0] = dacc / max(nd, 1)
    return out, ids, dsum
def save(arr, path):
    im = bpy.data.images.new('o', 1280, 720, alpha=False); im.pixels[:] = np.concatenate([arr[::-1], np.ones((720, 1280, 1))], axis=2).ravel().tolist(); im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
frames = []; stats = []
_, id0, ds0 = render(0.0, raw=True); full = id0 == SS * SS
KADJ = float(np.median((LFZ[y0:y1, x0:x1] @ Lw)[full]) / np.median(ds0[full]))
rockpx = (id0 == 0); RRATIO = float(np.median((LFZ[y0:y1, x0:x1] @ Lw)[rockpx]) / max(np.median((LB[y0:y1, x0:x1] @ Lw)[rockpx]), 1e-9))
COV0 = id0.copy()
f0, _, _ = render(0.0); d0 = np.abs(np.round(f0 * 255) - np.round(FRZ * 255)).max(); d0m = float(np.abs(np.round(f0 * 255) @ Lw - np.round(FRZ * 255) @ Lw)[y0:y1, x0:x1].mean())
for k in range(NLOOP):
    deg = RATE * k / FPS; fr = f0 if k == 0 else render(deg)[0]; frames.append(fr)
    if k: stats.append(float(np.abs(np.round(fr * 255) @ Lw - np.round(frames[k - 1] * 255) @ Lw)[y0:y1, x0:x1].mean()))
for k in range(NSTILL): save(f0, os.path.join(OUT, 'frames', 'f%04d.png' % k))
for k, fr in enumerate(frames): save(fr, os.path.join(OUT, 'frames', 'f%04d.png' % (NSTILL + k)))
save(f0, os.path.join(OUT, 'still-0.png'))
# ---- motion read: vertical block-match of the drum's camera-facing side between consecutive frames (luminance), sign of the dominant shift
LUM = [np.round(fr[y0:y1, x0:x1] * 255) @ Lw for fr in frames]; dmask = id0 >= 8
def shift(a, b):
    best = None
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            sa = np.roll(np.roll(a, dy, 0), dx, 1); m = dmask & np.roll(np.roll(dmask, dy, 0), dx, 1); e = float(np.abs(sa - b)[m].mean()) if m.any() else 1e9
            if best is None or e < best[0]: best = (e, dy, dx)
    return best
sh = [shift(LUM[k], LUM[k + 1]) for k in range(len(LUM) - 1)]
loopErr = float(np.abs(np.round(render(RATE * NLOOP / FPS)[0] * 255) - np.round(f0 * 255)).max())
tipsPerSec = RATE / 30.0; surf = math.radians(RATE) * rr.max(); ppm = f / ((CEN - E) @ F_)
rep = {'obj': {'sha256Prefix': '497d4357', 'drumRuns': drumRuns, 'rotatingFaces': ROT.tolist(), 'rotatingCount': int(len(ROT)), 'fixedCount': int(len(FIX)), 'closureFacesIncluded': bool(len(drumRuns) == 2)},
       'axis': {'centreSiteM': CEN.round(4).tolist(), 'centreUeCm': (CEN * 100).round(2).tolist(), 'axisUnit': AXR.round(5).tolist(), 'radiiM': [float(r) for r in radii], 'circleFitRadiusM': round(float(rr), 4),
                'note': 'positive rotation = right-hand about axisUnit; the OBJ / Unreal asset uses site metres x 100 with identity row axes'},
       'direction': {'contactDirFromCentre': dcon.round(4).tolist(), 'tipVelocityAtContact': vel_con.round(4).tolist(), 'downAtContact': bool(vel_con[2] < 0), 'towardHopper': bool((HOP - (CEN + dcon * rr))[2] < 0)},
       'rate': {'degPerSec': RATE, 'rpm': RATE / 6, 'tipSpeedMps': round(surf, 2), 'toothPitchDeg': 30.0, 'pitchesPerSecond': tipsPerSec, 'loopSec': PRM['loopSec'], 'loopDeg': RATE * PRM['loopSec'], 'loopSeamMaxDiff': loopErr},
       'fixedParts': {'hub': 'bearing housing, fixed', 'boom/frame/hopper/belt/ore/stream/bin': 'fixed'},
       'render': {'window': [int(x0), int(y0), int(x1), int(y1)], 'base': 'Feeder711/uv/720/berth-wide.png (engineering ordinary-client capture with the E711-03 UV)', 'drumScaleToCapture': round(KADJ, 4), 'rockRatioToCapture': round(RRATIO, 4),
                  'frame0VsCaptureMaxDiff': float(d0), 'frame0VsCaptureMeanLumDiffInWindow': round(d0m, 2), 'meanAbsLumChangePerFrame': round(float(np.mean(stats)), 2), 'pxPerMetreAtDrum': round(ppm, 2),
                  'tipSpeedPxPerFrame': round(surf * ppm / FPS, 2), 'blockMatchShifts': {'dy': [int(s[1]) for s in sh], 'dx': [int(s[2]) for s in sh]}},
       'frames': {'fps': FPS, 'still': NSTILL, 'loop': NLOOP}}
json.dump(rep, open(os.path.join(OUT, 'spin.json'), 'w'), indent=1); print('SPIN_OK', json.dumps({k: v for k, v in rep.items() if k != 'obj'}))
