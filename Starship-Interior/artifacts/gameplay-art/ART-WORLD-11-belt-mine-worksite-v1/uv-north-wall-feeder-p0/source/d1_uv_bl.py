# MAIN711 E711-03 (Claude): UV0 + material binding candidate for the engineering grey box SM_NorthWallFeeder (Feeder711/north-wall-feeder.obj,
# 2072 triangles incl. the 48 drum closure faces). One constant UV per triangle on the existing atlases (MAIN694 / MAIN706 swatch points):
# W11 page (MI_W11_MineShell / MI_W11_MineFrame share T_W11_MineWorksite_BC): shell plain (0.03125, v), metal (0.21875, v), wear (0.28125, v),
# dark (0.09375, v), v = 0.968505859375 in UNREAL convention (origin top-left; the swatch row is image row 1983 of 2048; FBX writes 1 - v);
# W13 rock page (MI_W13_RockLoose): ore (0.5, 0.5) and a lighter uniform rock patch (0.2109375, 0.734375) for the falling ore and the heap.
# Slots stay as input.json (group -> slot). The engineering create script writes uv0 straight into GeometryScript buffers (Unreal convention).
# Same-camera CPU composite: background = 01-泊位原图.png; feeder sub-samples shaded with the frame's own rock luminance model (facing / up /
# other), x albedo(swatch) / albedo(rock), scaled so the 90th-percentile luminance of the CURRENT striped box-UV look matches the engineering capture.
# Usage: blender -b -P d1_uv_bl.py -- <scene npz> <obj> <input.json> <W11 BC png> <rock BC png> <base 720 png> <capture 720 png> <out dir>
import sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, OBJ, INJ, W11, RCK, BASE, CAP, OUT = A[:8]; os.makedirs(OUT, exist_ok=True)
IN = json.load(open(INJ, encoding='utf-8'))
# ---- OBJ in engineering order (one triangle per 'f' line, corners (1, j+1, j) as bin_bridge_asset.py)
P = []; TRI = []; GR = []; g = None
for line in open(OBJ, encoding='ascii'):
    t = line.split()
    if not t: continue
    if t[0] == 'v': P.append([float(x) for x in t[1:4]])
    elif t[0] == 'g': g = t[1]
    elif t[0] == 'f':
        ids = [int(x.split('/')[0]) - 1 for x in t[1:]]
        for j in range(1, len(ids) - 1): TRI.append([ids[0], ids[j + 1], ids[j]]); GR.append(g)
P = np.array(P); TRI = np.array(TRI); GR = np.array(GR); T = P[TRI]; nF = len(T)
assert nF == sum(IN['counts']), (nF, IN['counts'])
SLOT = np.array([IN['groups'][x] for x in GR])
# ---- swatches (Unreal UV) and their sRGB albedo read from the pages
VS = 0.968505859375
SW = {'shell': ('W11', 0.03125, VS), 'metal': ('W11', 0.21875, VS), 'wear': ('W11', 0.28125, VS), 'dark': ('W11', 0.09375, VS), 'ore': ('RCK', 0.5, 0.5), 'oreLight': ('RCK', 0.2109375, 0.734375), 'rim': ('RIM', 0.5, 0.5)}
import bpy
def load(p):
    im = bpy.data.images.load(p); a = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[::-1, :, :3]; bpy.data.images.remove(im); return a
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); srgb = lambda l: np.where(l <= 0.0031308, l * 12.92, 1.055 * np.clip(l, 0, None) ** (1 / 2.4) - 0.055)
PG = {'W11': load(W11), 'RCK': load(RCK)}
TINT = {'W11': np.array([1.0, 1.0, 1.0]), 'RCK': np.array([0.92, 0.90, 0.88])}
def swatch_lin(k):
    pg, u, v = SW[k]
    if pg == 'RIM': return np.array([0.62, 0.40, 0.06])                                               # MI_mat_0242 (yellow rail) - flat estimate, UV-independent
    im = PG[pg]; H, W = im.shape[:2]; x, y = int(u * W), int(v * H); return lin(im[y - 3:y + 4, x - 3:x + 4].reshape(-1, 3)).mean(0) * TINT[pg]
ALB = {k: swatch_lin(k) for k in SW}
# ---- per-face role
DRUMC = np.array(IN.get('drumCentreM', [-165.356, 115.688, 1.214])); AXIS = np.array([-0.999, -0.0445, 0.0]); AXIS /= np.linalg.norm(AXIS)
BINC = np.array([-177.948, 99.157])
cen = T.mean(1); nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nrm /= np.linalg.norm(nrm, axis=1)[:, None]
role = []
for i in range(nF):
    gg = GR[i]
    if gg == 'drum':
        if abs(nrm[i] @ AXIS) > 0.9: role.append('metal'); continue                                     # end discs
        d = cen[i] - DRUMC; d = d - AXIS * (d @ AXIS); r = np.linalg.norm(d); rad = d / max(r, 1e-9)
        role.append('metal' if (r > 2.3 and abs(nrm[i] @ rad) > 0.7) else 'dark')                       # tooth crowns bright; gaps and closure steps dark
    elif gg == 'hub': role.append('dark')
    elif gg in ('boom', 'frame', 'truss', 'hopper', 'binWall'): role.append('shell')
    elif gg == 'belt': role.append('dark')
    elif gg == 'lip': role.append('wear')
    elif gg == 'rim': role.append('rim')
    elif gg == 'stream': role.append('oreLight')
    elif gg == 'ore':
        nearBin = np.linalg.norm(cen[i][:2] - BINC) < 3.2; nearDrum = np.linalg.norm(cen[i] - DRUMC) < 4.5
        role.append('oreLight' if (nearBin or nearDrum) else 'ore')
    else: raise RuntimeError(gg)
role = np.array(role)
UV = np.array([[SW[k][1], SW[k][2]] for k in role])
# ---- scene + rays
S = np.load(NPZ); names = list(S.keys()); TS = np.concatenate([S[k].astype(float) for k in names])
mk = lambda TT: BVHTree.FromPolygons([tuple(p) for p in TT.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(TT))], epsilon=0.0)
BS = mk(TS); BA = mk(np.concatenate([TS, T])); nT = len(TS)
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E)
def proj(p): d = np.asarray(p, float) - E; z = d @ F_; return np.array([640 + f * (d @ R_) / z, 360 - f * (d @ U_) / z])
BASEI, CAPI = load(BASE), load(CAP); LB, LC = lin(BASEI), lin(CAPI); Lw = np.array([0.2126, 0.7152, 0.0722])
# rock luminance model from the base frame (as MAIN711 c1): wall-facing / up-facing / other
WN = np.array([0.0445, -0.999, 0.0]); rows = []
for yy in range(100, 270, 2):
    for xx in range(680, 1100, 2):
        d = F_ + R_ * ((xx + .5 - 640) / f) - U_ * ((yy + .5 - 360) / f); d /= np.linalg.norm(d); h = BS.ray_cast(ev, Vector(d), 3000.0)
        if h[0] is None or names[np.searchsorted(np.cumsum([len(S[k]) for k in names]), h[2], side='right')] != 'foundation574/rock00': continue
        n = np.cross(TS[h[2]][1] - TS[h[2]][0], TS[h[2]][2] - TS[h[2]][0]); n /= np.linalg.norm(n); n = n if n @ d < 0 else -n; rows.append((n, LB[yy, xx] @ Lw))
Nn = np.array([r[0] for r in rows]); Lv = np.array([r[1] for r in rows])
Lwall = float(np.median(Lv[(Nn @ WN) > 0.9])); Lfloor = float(np.median(Lv[Nn[:, 2] > 0.9])); Lamb = 0.6 * min(Lwall, Lfloor)
ROCK_ALB = float(lin(np.array(PG['RCK'].reshape(-1, 3).mean(0) if False else [0.55, 0.54, 0.51])) @ Lw)          # mother-rock albedo estimate (rock page median sRGB ~140)
def light(n):
    up, wl = max(0.0, float(n[2])), max(0.0, float(n @ WN)); return (max(0.0, 1 - up - wl) * Lamb + up * Lfloor + wl * Lwall) / ROCK_ALB
# current (engineering) look: box UV / 200 cm on the dominant-axis plane, page sampled at the footprint mip; used only to calibrate the exposure
mip = []; cur = PG['W11'].copy()
while cur.shape[0] >= 2: mip.append(cur); cur = cur.reshape(cur.shape[0] // 2, 2, cur.shape[1] // 2, 2, 3).mean((1, 3))
def cur_alb(p, n, slot, foot_m):
    if slot == 2: return ALB['ore']
    if slot == 3: return ALB['rim']
    drop = int(np.argmax(np.abs(n))); ax = [k for k in range(3) if k != drop]; u, v = p[ax[0]] * 100 / 200, p[ax[1]] * 100 / 200
    lev = int(np.clip(round(math.log2(max(1.0, foot_m / 2.0 * 2048))), 0, len(mip) - 1)); im = mip[lev]; Hh = im.shape[0]
    return lin(im[int((v % 1) * Hh) % Hh, int((u % 1) * Hh) % Hh])
NA = np.array(nrm)
pts = np.array([proj(p) for p in T.reshape(-1, 3)]); x0, y0 = np.floor(pts.min(0)).astype(int) - 3; x1, y1 = np.ceil(pts.max(0)).astype(int) + 3
SS = 4; OUTL = LB.copy(); IDR = np.full((720, 1280), '', dtype=object); predCur = []; obsCap = []; samples = []
for yy in range(y0, y1):
    for xx in range(x0, x1):
        acc = np.zeros(3); hit = 0; cnt = {}; accCur = 0.0
        for sy in range(SS):
            for sx in range(SS):
                d = F_ + R_ * ((xx + (sx + .5) / SS - 640) / f) - U_ * ((yy + (sy + .5) / SS - 360) / f); d /= np.linalg.norm(d); h = BA.ray_cast(ev, Vector(d), 3000.0)
                if h[0] is None or h[2] < nT: acc += LB[yy, xx]; continue
                k = h[2] - nT; n = NA[k] if NA[k] @ d < 0 else -NA[k]; Lt = light(n); dist = h[3]; foot = dist / f
                acc += Lt * ALB[role[k]]; accCur += Lt * float(cur_alb(np.array(h[0]), NA[k], SLOT[k], foot) @ Lw); hit += 1; cnt[role[k] + '|' + GR[k]] = cnt.get(role[k] + '|' + GR[k], 0) + 1
        if hit:
            samples.append((yy, xx, acc / SS ** 2, hit));
            if hit == SS * SS: predCur.append(accCur / hit); obsCap.append(float(LC[yy, xx] @ Lw))
        if hit >= SS * SS // 2: IDR[yy, xx] = max(cnt, key=cnt.get)
kcal = float(np.percentile(obsCap, 90) / max(np.percentile(predCur, 90), 1e-9)); kmed = float(np.median(np.array(obsCap) / np.maximum(np.array(predCur), 1e-6)))
for yy, xx, a, hit in samples:
    OUTL[yy, xx] = (a - LB[yy, xx] * (SS * SS - hit) / SS ** 2) * kcal + LB[yy, xx] * (SS * SS - hit) / SS ** 2
after = np.clip(srgb(OUTL), 0, 1)
im = bpy.data.images.new('o', 1280, 720, alpha=False); im.pixels[:] = np.concatenate([after[::-1], np.ones((720, 1280, 1))], axis=2).ravel().tolist(); im.filepath_raw = os.path.join(OUT, 'feeder-uv-720.png'); im.file_format = 'PNG'; im.save()
# ---- native-size reading checks (screen space)
LUM = np.round(after * 255) @ Lw; ROLEG = np.vectorize(lambda s: s.split('|')[0] if s else '')(IDR); GRPG = np.vectorize(lambda s: s.split('|')[1] if s else '')(IDR)
def edges(mask):
    toPhoto = 0; c6 = 0; merge = {}; cs = []
    for yy, xx in zip(*np.nonzero(mask)):
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            y2, x2 = yy + dy, xx + dx
            if mask[y2, x2]: continue
            if IDR[y2, x2] == '': toPhoto += 1; c = abs(LUM[yy, xx] - LUM[y2, x2]); cs.append(c); c6 += int(c >= 6)
            else: merge[GRPG[y2, x2]] = merge.get(GRPG[y2, x2], 0) + 1
    return {'px': int(mask.sum()), 'edgesToPhoto': toPhoto, 'edgesToPhotoContrast>=6': c6, 'contrastMedian': round(float(np.median(cs)), 1) if cs else None, 'mergesWith': merge}
drum = (GRPG == 'drum') | (GRPG == 'hub'); stream = GRPG == 'stream'; binm = (GRPG == 'binWall') | (GRPG == 'rim'); belt = (GRPG == 'belt') | ((GRPG == 'ore') & (ROLEG == 'ore'))
heap = (GRPG == 'ore') & (ROLEG == 'oreLight') & (np.arange(1280)[None, :] > 820)
lumOf = lambda m: round(float(np.median(LUM[m])), 1) if m.any() else None
ys_, xs_ = np.nonzero(stream)
chk = {'drum': edges(drum), 'drumMetalVsDarkLumMedian': [lumOf(drum & (ROLEG == 'metal')), lumOf(drum & (ROLEG == 'dark'))],
       'belt': {'px': int(belt.sum()), 'lumMedian': lumOf(belt), 'oreStripeLum': lumOf((GRPG == 'ore') & (ROLEG == 'ore'))},
       'stream': {**edges(stream), 'screenY': [int(ys_.min()), int(ys_.max())] if len(ys_) else None, 'heightPx': int(ys_.max() - ys_.min() + 1) if len(ys_) else 0, 'lumMedian': lumOf(stream)},
       'bin': {**edges(binm), 'lumMedian': lumOf(binm)}, 'heapInBin': {'px': int(heap.sum()), 'lumMedian': lumOf(heap)},
       'rockAround': round(float(np.median(LUM[y0:y1, x0:x1][IDR[y0:y1, x0:x1] == ''])), 1)}
# ---- deliverables: per-face UV0 (Unreal convention) + slots, and the FBX equivalent
groups = {}
for gname in sorted(set(GR)):
    m = GR == gname; rs = {r: int((role[m] == r).sum()) for r in sorted(set(role[m]))}
    groups[gname] = {'slot': int(IN['groups'][gname]), 'slotName': IN['slots'][IN['groups'][gname]], 'faces': int(m.sum()), 'swatchRoles': rs,
                     'uvUnreal': {r: [SW[r][1], SW[r][2]] for r in rs}, 'uvFbx': {r: [SW[r][1], round(1 - SW[r][2], 12)] for r in rs}}
uvdoc = {'asset': IN['asset'], 'obj': IN['obj'], 'faces': nF, 'faceOrder': 'one triangle per OBJ f line in file order (as bin_bridge_asset.py appends them; corners (1, j+1, j))',
         'convention': 'Unreal UV0 (origin top-left, V down), written as-is into GeometryScriptSimpleMeshBuffers.uv0; for FBX write v_fbx = 1 - v',
         'perCornerConstant': True, 'uv0PerFace': UV.round(12).tolist(), 'slotPerFace': SLOT.tolist(), 'rolePerFace': role.tolist(), 'swatches': {k: {'page': v[0], 'u': v[1], 'vUnreal': v[2], 'vFbx': round(1 - v[2], 12)} for k, v in SW.items()}}
json.dump(uvdoc, open(os.path.join(OUT, 'uv0.json'), 'w'), separators=(',', ':'))
rep = {'faces': nF, 'groups': groups, 'swatchAlbedoLinear': {k: v.round(4).tolist() for k, v in ALB.items()}, 'swatchSrgbCheck': {k: (np.round(srgb(ALB[k] / (TINT.get(SW[k][0], np.ones(3)))) * 255)).astype(int).tolist() for k in SW if SW[k][0] != 'RIM'},
       'calibration': {'kP90': round(kcal, 3), 'kMedian': round(kmed, 3), 'pixels': len(obsCap), 'model': 'rock luminance model x albedo ratio; scaled to the engineering capture via the current box-UV look'},
       'rockModel': {'Lwall': Lwall, 'Lfloor': Lfloor, 'Lamb': Lamb, 'rockAlbedoLum': ROCK_ALB}, 'window': [int(x0), int(y0), int(x1), int(y1)], 'check720': chk}
json.dump(rep, open(os.path.join(OUT, 'uv-report.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False); print('UV_OK', json.dumps({k: rep[k] for k in ('calibration', 'check720', 'swatchSrgbCheck')}, ensure_ascii=False))
