# Feeder711 stream fall sample (Claude): isolated CPU preview of the existing R2 'stream' ore lumps cycling from the discharge lip into the open
# bin, berth-wide 720p, no annotations. Geometry Feeder711/north-wall-feeder.obj; swatch roles from the frozen uv-north-wall-feeder-p0 uv0.json;
# trajectory recovered exactly from the lumps (a1_fit.py): centre(tau) = LIP + ec * v0 * tau - Z * g tau^2 / 2 + pc * w_i. Each lump keeps its own
# shape, size, lateral offset w_i, swatch and shading; it is only translated along the trajectory. Shading / calibration as motion-drum-spin-p0
# e1_anim_bl.py (frame rock-luminance model x swatch / rock albedo x KCAL, then scaled so the static lumps match the engineering capture).
# Only the stream window is re-rendered; outside it every pixel is the engineering capture Feeder711/uv/720/berth-wide.png.
# Usage: blender -b -P b1_fall_bl.py -- <scene npz> <obj> <uv0.json> <W11 BC> <rock BC> <base photo 720> <capture 720> <fit.json> <params.json> <out dir>
import sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, OBJ, UVJ, W11, RCK, BASE, FROZ, FJ, PJ, OUT = A[:10]
UVD = json.load(open(UVJ)); FIT = json.load(open(FJ)); PRM = json.load(open(PJ))
P = []; TRI = []; GR = []; g = None
for line in open(OBJ, encoding='ascii'):
    t = line.split()
    if not t: continue
    if t[0] == 'v': P.append([float(x) for x in t[1:4]])
    elif t[0] == 'g': g = t[1]
    elif t[0] == 'f':
        ids = [int(x.split('/')[0]) - 1 for x in t[1:]]
        for j in range(1, len(ids) - 1): TRI.append([ids[0], ids[j + 1], ids[j]]); GR.append(g)
P = np.array(P); TRI = np.array(TRI); GR = np.array(GR); T = P[TRI]; nF = len(T); assert nF == len(UVD['rolePerFace']) == 2072
role = np.array(UVD['rolePerFace']); STR = np.flatnonzero(GR == 'stream'); FIX = np.setdiff1d(np.arange(nF), STR); nL = len(STR) // 8
nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nrm /= np.linalg.norm(nrm, axis=1)[:, None]
LIP = np.array(FIT['fit']['lipSiteM']); EC = np.array(FIT['fit']['ec']); PC = np.array(FIT['fit']['pc']); V0 = FIT['fit']['v0']; G = 9.81; Z = np.array([0, 0, 1.0])
CEN = np.array([l['centre'] for l in FIT['lumps']]); TT = np.array([l['tt'] for l in FIT['lumps']]); W = np.array(FIT['fit']['lateralOffsetM'])
LT = T[STR].reshape(nL, 8, 3, 3); LROLE = role[STR].reshape(nL, 8); LN = nrm[STR].reshape(nL, 8, 3)
traj = lambda tau: LIP + EC * V0 * tau - Z * 0.5 * G * tau * tau
def lump_at(i, tau): return LT[i] + (traj(tau) + PC * W[i] - CEN[i])
# ---- shading model, identical to e1_anim_bl.py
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
    im = PG[pg]; H, Wd = im.shape[:2]; x, y = int(u * Wd), int(v * H); return lin(im[y - 3:y + 4, x - 3:x + 4].reshape(-1, 3)).mean(0) * TINT[pg]
ALB = {k: swatch_lin(k) for k in SW}
S = np.load(NPZ); names = list(S.keys()); TS = np.concatenate([S[k].astype(float) for k in names]); cum = np.cumsum([len(S[k]) for k in names])
mk = lambda TT_: BVHTree.FromPolygons([tuple(p) for p in TT_.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(TT_))], epsilon=0.0)
BS = mk(TS); nT = len(TS); BF = mk(np.concatenate([TS, T[FIX]])); BFX = mk(T[FIX])
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E)
def proj(p): d = np.asarray(p, float) - E; z = d @ F_; return np.array([640 + f * (d @ R_) / z, 360 - f * (d @ U_) / z])
LB = lin(load(BASE)); FRZ = load(FROZ); LFZ = lin(FRZ); Lw = np.array([0.2126, 0.7152, 0.0722])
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
KCAL = PRM['kcal']
# ---- trajectory end: the centre reaches PRM['buryM'] below the heap / bin surface straight under it (down ray against the fixed feeder parts)
taus = np.arange(0.0, 1.5, 0.0025); TEND = None; surf = []
for tau in taus:
    c = traj(tau); h = BFX.ray_cast(Vector(c + Z * 3.0), Vector((0, 0, -1.0)), 20.0)
    zs = h[0].z if h[0] is not None else -99; surf.append(zs)
    if h[0] is not None and c[2] < zs - PRM['buryM']: TEND = float(tau); HITG = str(GR[FIX[h[2]]]); break
assert TEND is not None
tau_surface = float(taus[np.argmax(np.array([traj(t_)[2] for t_ in taus[:len(surf)]]) < np.array(surf))])
# ---- window: every lump over its whole flight + the static lumps
pts = [proj(p) for i in range(nL) for tau in np.linspace(0, TEND, 25) for p in lump_at(i, tau).reshape(-1, 3)] + [proj(p) for p in LT.reshape(-1, 3)]
pts = np.array(pts); x0, y0 = np.floor(pts.min(0)).astype(int) - 3; x1, y1 = np.ceil(pts.max(0)).astype(int) + 3; HW = (y1 - y0, x1 - x0)
SS = 4; NS = HW[0] * HW[1] * SS * SS
DIRS = np.zeros((HW[0], HW[1], SS * SS, 3))
for yy in range(y0, y1):
    for xx in range(x0, x1):
        for sy in range(SS):
            for sx in range(SS):
                d = F_ + R_ * ((xx + (sx + .5) / SS - 640) / f) - U_ * ((yy + (sy + .5) / SS - 360) / f); DIRS[yy - y0, xx - x0, sy * SS + sx] = d / np.linalg.norm(d)
# static hits per sub-sample (fixed scene + fixed feeder): distance, kind (0 none, 1 scene rock, 2 feeder part), shaded model colour for feeder parts
HF = np.full(DIRS.shape[:3], np.inf); KIND = np.zeros(DIRS.shape[:3], int); FCOL = np.zeros(DIRS.shape); FGRP = np.full(DIRS.shape[:3], '', dtype=object)
for (a, b, s), _ in np.ndenumerate(HF):
    d = DIRS[a, b, s]; h = BF.ray_cast(ev, Vector(d), 3000.0)
    if h[0] is None: continue
    HF[a, b, s] = h[3]
    if h[2] < nT: KIND[a, b, s] = 1
    else:
        k = FIX[h[2] - nT]; n = nrm[k] if nrm[k] @ d < 0 else -nrm[k]; KIND[a, b, s] = 2; FCOL[a, b, s] = light(n) * ALB[role[k]] * KCAL; FGRP[a, b, s] = GR[k]
def cast_lumps(lumps):
    # lumps: list of (lump id, tau); returns per sub-sample hit lump id (-1 none) and shaded model colour (before KADJ)
    hid = np.full(DIRS.shape[:3], -1); col = np.zeros(DIRS.shape)
    if not lumps: return hid, col
    TL = np.concatenate([lump_at(i, tau) for i, tau in lumps]); NL_ = np.concatenate([LN[i] for i, _ in lumps]); RL = np.concatenate([LROLE[i] for i, _ in lumps]); IL = np.repeat([i for i, _ in lumps], 8)
    B = mk(TL)
    for (a, b, s), _ in np.ndenumerate(hid):
        d = DIRS[a, b, s]; h = B.ray_cast(ev, Vector(d), 3000.0)
        if h[0] is None or h[3] >= HF[a, b, s]: continue
        n = NL_[h[2]] if NL_[h[2]] @ d < 0 else -NL_[h[2]]; hid[a, b, s] = IL[h[2]]; col[a, b, s] = light(n) * ALB[RL[h[2]]] * KCAL
    return hid, col
# ---- calibration against the engineering capture (static lumps at their own tt)
hid0, col0 = cast_lumps([(i, float(TT[i])) for i in range(nL)]); cov0 = (hid0 >= 0).sum(2)
capL = LFZ[y0:y1, x0:x1] @ Lw
full = cov0 >= 12; KADJ = float(np.median(capL[full]) / np.median(((col0 * (hid0 >= 0)[..., None]).sum(2) / np.maximum(cov0, 1)[..., None])[full] @ Lw))
rk = (cov0 == 0) & (KIND == 1).all(2); RRATIO = float(np.median(capL[rk]) / np.median((LB[y0:y1, x0:x1] @ Lw)[rk]))
fx = (cov0 == 0) & (KIND == 2).all(2); KFIX = float(np.median(capL[fx]) / np.median((FCOL.mean(2) @ Lw)[fx])) if fx.any() else KADJ
# background per sub-sample where the capture pixel showed stream: rock from the feeder-free base photo x RRATIO, feeder parts rendered x KFIX
BG = np.zeros(DIRS.shape)
for (a, b), c_ in np.ndenumerate(cov0):
    for s in range(SS * SS):
        BG[a, b, s] = (LB[y0 + a, x0 + b] * RRATIO if KIND[a, b, s] != 2 else FCOL[a, b, s] * KFIX)
def compose(hid, col):
    out = FRZ.copy(); anyhit = (hid >= 0)
    acc = np.where(anyhit[..., None], col * KADJ, BG).mean(2)
    upd = anyhit.any(2) | (cov0 > 0)
    win = out[y0:y1, x0:x1]; win[upd] = np.clip(srgb(acc[upd]), 0, 1); out[y0:y1, x0:x1] = win; return out
lum = lambda im: np.round(np.clip(im, 0, 1) * 255) @ Lw
F0 = compose(hid0, col0); d0 = np.abs(lum(F0) - lum(FRZ))[y0:y1, x0:x1]
BGF = compose(*cast_lumps([])); LBG = lum(BGF)[y0:y1, x0:x1]
def save(arr, path):
    im = bpy.data.images.new('o', 1280, 720, alpha=False); im.pixels[:] = np.concatenate([arr[::-1], np.ones((720, 1280, 1))], axis=2).ravel().tolist(); im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
os.makedirs(OUT, exist_ok=True); save(BGF, os.path.join(OUT, 'no-stream.png'))
# ---- variants: lump j released every dt s, period PER s (seamless when FPS * PER is an integer); in flight while 0 <= tau <= TEND
FPS = PRM['fps']; PER = PRM['periodSec']; NFR = int(round(FPS * PER)); rep = {'variants': {}}
def shift(a, b, m):
    best = None
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            sa = np.roll(np.roll(a, dy, 0), dx, 1); mm = m & np.roll(np.roll(m, dy, 0), dx, 1); e = float(np.abs(sa - b)[mm].mean()) if mm.sum() > 3 else 1e9
            if best is None or e < best[0]: best = (e, dy, dx)
    return best
for V in PRM['variants']:
    dt, N = V['dtSec'], V['lumps']; assert abs(dt * N - PER) < 1e-9 and N <= nL
    order = list(range(N)); fdir = os.path.join(OUT, V['name']); os.makedirs(os.path.join(fdir, 'frames'), exist_ok=True)
    perLump = {i: [] for i in order}; Ds = []; frames = []
    for k in range(NFR):
        t = k / FPS; fl = []
        for j in order:
            tau = (t - j * dt) % PER
            if tau <= TEND: fl.append((j, tau))
        hid, col = cast_lumps(fl); fr = compose(hid, col); frames.append(fr); save(fr, os.path.join(fdir, 'frames', 'f%04d.png' % k))
        D = lum(fr)[y0:y1, x0:x1] - LBG; Ds.append(D)
        cnt = np.stack([(hid == i).sum(2) for i, _ in fl]) if fl else np.zeros((0,) + HW)
        for m, (i, tau) in enumerate(fl):
            mine = cnt[m] > 0
            if not mine.any(): perLump[i].append((round(tau, 4), 0, 0.0, None)); continue
            pk = float(np.abs(D[mine]).max()); yy_, xx_ = np.nonzero(mine); w_ = cnt[m][mine]
            perLump[i].append((round(tau, 4), int(cnt[m].sum()), round(pk, 1), [round(float(x0 + (xx_ * w_).sum() / w_.sum()), 2), round(float(y0 + (yy_ * w_).sum() / w_.sum()), 2)]))
    # loop seam: frame NFR == frame 0 by construction (tau periodic); check one frame
    t = NFR / FPS; fl = [(j, (t - j * dt) % PER) for j in order if (t - j * dt) % PER <= TEND]; seam = float(np.abs(lum(compose(*cast_lumps(fl))) - lum(frames[0])).max())
    # motion coherence: shift between consecutive difference images (stream minus no-stream background), where |D| > 2 in either frame
    sh = []
    for k in range(NFR):
        a, b = Ds[k], Ds[(k + 1) % NFR]; m = (np.abs(a) > 2) | (np.abs(b) > 2); sh.append(shift(a, b, m))
    # per lump readability over its flight: clear = peak |D| >= PRM['clearLevels'] grey levels on its own pixels
    CL = PRM['clearLevels']; summ = []
    for i in order:
        rec = sorted(perLump[i], key=lambda r: r[0]); clear = [r for r in rec if r[2] >= CL]
        summ.append({'lump': i, 'samples': len(rec), 'clearSamples': len(clear), 'firstClearTau': clear[0][0] if clear else None, 'firstClearPx': clear[0][3] if clear else None,
                     'lastClearTau': clear[-1][0] if clear else None, 'lastClearPx': clear[-1][3] if clear else None, 'track': rec})
    pk = np.array([[r[2] for r in s['track']] for s in summ if s['track']], dtype=object)
    rep['variants'][V['name']] = {'dtSec': dt, 'lumps': N, 'periodSec': PER, 'frames': NFR, 'loopSeamMaxDiff': seam,
        'shiftDyDx': {'%d,%d' % (dy, dx): sum(1 for s in sh if (s[1], s[2]) == (dy, dx)) for dy in (-2, -1, 0, 1, 2) for dx in (-2, -1, 0, 1, 2) if any((s[1], s[2]) == (dy, dx) for s in sh)},
        'inFlightPerFrame': [sum(1 for j in order if (k / FPS - j * dt) % PER <= TEND) for k in range(0, NFR, 15)],
        'perLump': summ, 'maxAbsD': float(np.abs(np.array(Ds)).max())}
    print('VAR_OK', V['name'], json.dumps({k: v for k, v in rep['variants'][V['name']].items() if k != 'perLump'}))
# visibility of the centre along the trajectory: first hit of the camera ray to the lump centre (which part hides it)
vis = []
BA = BF
for tau in np.arange(0.0, TEND + 1e-9, 0.02):
    c = traj(tau); dd = c - E; Ld = np.linalg.norm(dd); h = BA.ray_cast(ev, Vector(dd / Ld), Ld - 0.05)
    blk = None if h[0] is None else ('scene:' + names[np.searchsorted(cum, h[2], side='right')] if h[2] < nT else str(GR[FIX[h[2] - nT]]))
    vis.append({'tau': round(float(tau), 3), 'siteM': c.round(3).tolist(), 'px': proj(c).round(2).tolist(), 'blockedBy': blk, 'bgLum': None})
rep.update({'trajectory': {'lipSiteM': LIP.round(4).tolist(), 'v0': V0, 'ec': EC.tolist(), 'pc': PC.tolist(), 'g': G, 'tauSurface': tau_surface, 'tauEnd': TEND, 'endSiteM': traj(TEND).round(4).tolist(),
            'endUnder': HITG, 'buryM': PRM['buryM'], 'lipPx': proj(LIP).round(2).tolist(), 'endPx': proj(traj(TEND)).round(2).tolist(), 'centreVisibility': vis},
            'render': {'window': [int(x0), int(y0), int(x1), int(y1)], 'KADJ': round(KADJ, 4), 'RRATIO': round(RRATIO, 4), 'KFIX': round(KFIX, 4), 'fullPx': int(full.sum()), 'rockPx': int(rk.sum()), 'fixPx': int(fx.sum()),
            'staticVsCaptureMeanLumDiff': round(float(d0.mean()), 2), 'staticVsCaptureMax': float(d0.max()), 'staticCoveredPx': int((cov0 > 0).sum()),
            'noStreamVsCaptureChangedPx': int((np.abs(LBG - capL * 0 - lum(FRZ)[y0:y1, x0:x1]) > 0.5).sum())}})
json.dump(rep, open(os.path.join(OUT, 'fall.json'), 'w'), indent=1); print('FALL_OK', json.dumps(rep['trajectory'] | {'centreVisibility': len(vis)}), json.dumps(rep['render']))
