#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# TL26 机务舱 载泵检修车 交接位转出 平面扫掠 (Claude, ZG-TL26-CART-02 / ZG-TL26-CART-STUDY.1)
# 只读输入: <candidate-machinery-handover-b>/data/{pieces.npz, placements.json, layout.json}
# 用法: python -B ct_transit.py <冻结候选目录> <独立输出目录> [workOrder] [--door-as-authored]
# 输出: A.png  B.png  review.json  sweep.json  SHA256SUMS.txt     依赖: numpy, Pillow, 标准库
# CPU 平面分析, 不是客户端实拍: native / installed / unrealVerified / gpuVerified 全部 false.
import sys, os, json, math, re, hashlib, time
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw

ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]; FLAGS = {a for a in sys.argv[1:] if a.startswith('--')}
if len(ARGS) < 2: sys.exit('usage: ct_transit.py <candidate dir> <output dir> [workOrder] [--door-as-authored]')
CAND, OUT = os.path.abspath(ARGS[0]), os.path.abspath(ARGS[1]); WORK_ORDER = ARGS[2] if len(ARGS) > 2 else 'ZG-TL26-CART-02'
if os.path.commonpath([CAND, OUT]) == CAND: sys.exit('output dir must be outside the frozen candidate')
os.makedirs(OUT, exist_ok=True); T0 = time.time()
def log(*a): print('[%6.1fs]' % (time.time() - T0), *a, flush=True)
def jl(p): return json.load(open(p, encoding='utf-8'))
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for blk in iter(lambda: f.read(1 << 20), b''): h.update(blk)
    return h.hexdigest()

# ------------------------------------------------------------------ parameters (all stated in review.json)
CELL = 0.5                       # cm, obstacle grid
X0, X1, Y0, Y1 = -404.0, 20.0, -400.0, -150.0          # plan window (machinery room + door + corridor behind it)
BAND = 5.0; ZMIN = 1.0; ZTOP = 180.0                  # height bands; fixed geometry below 1 cm (deck skin) ignored
FSTEP, MSTEP = 0.25, 0.5         # surface sampling of fixed / moving triangles
CAPK = 80; CAP = CAPK * CELL     # distance cap 40 cm
CONTACT = 0.75                   # |value| below this = contact within resolution (grid 0.5 + sampling)
STEP_T, STEP_R = 1.0, 0.5        # sweep steps: cm of travel, degrees of yaw
DOCK_ENGAGE = 5.0                # cm at a dock where cones sit in the sockets (judged by the candidate's own 3D sweep)
PR = 32.0; REACH = 25.0; CG = 2.0; WALK_CELLS = 3     # person capsule radius, hand reach beyond it, person grid, cells walked per pose
ZC, ZM = 40.0, 120.0             # drawing classes: cart band / pump band / above
PX = 3                           # px per cm, both images
DOOR_X, DOOR_Y = (-204.0, -196.0), (-315.0, -225.0)   # layout.json room.door

# ------------------------------------------------------------------ input
F_NPZ, F_PL, F_LO = (os.path.join(CAND, 'data', f) for f in ('pieces.npz', 'placements.json', 'layout.json'))
D = np.load(F_NPZ, allow_pickle=False); PL = jl(F_PL); LO = jl(F_LO)
n = D['n'].astype(np.int64); off = np.r_[0, np.cumsum(n)]; pts = D['pts'].astype(np.float64); part = D['part'].astype(str); piece = D['piece'].astype(str); NF = len(n)
GROUP = list(LO['formalParts']['group']); MOD = LO['module']['part']; HOOKS = list(LO['module']['hooks']); SHAFT_F = LO['formalParts']['shaftFront']
MOVERS = GROUP + [MOD] + HOOKS
ST = {k: {p: np.array(M, float) for p, M in v.items()} for k, v in PL['states'].items()}
SEATED = ST['cart_seated']; LEVER_UP = ST['cart_lifted'][SHAFT_F]; PARK = np.array(LO['formal']['parkTransform'], float)
names = np.char.add(np.char.add(part, '/'), piece); GN, gid = np.unique(names, return_inverse=True); GN = [str(g) for g in GN]
pface = np.repeat(np.arange(NF), n); cen = np.add.reduceat(pts, off[:-1], axis=0) / n[:, None]
fixed = ~np.isin(part, MOVERS)

# door leaf: anything named door/leaf/hatch with faces in the middle of the opening is slid open (layout: "leaf slides -93 Y")
m_ = re.search(r'slides\s*(-?\d+(?:\.\d+)?)\s*Y', str(LO['room'].get('door', ''))); DOOR_SLIDE = float(m_.group(1)) if m_ else -93.0
mid = fixed & (cen[:, 0] > DOOR_X[0] - 3) & (cen[:, 0] < DOOR_X[1] + 3) & (cen[:, 1] > DOOR_Y[0] + 10) & (cen[:, 1] < DOOR_Y[1] - 10) & (cen[:, 2] > 20) & (cen[:, 2] < 160)
DOOR = {'slideY': DOOR_SLIDE, 'opened': {}, 'keptInOpening': {}, 'asAuthored': '--door-as-authored' in FLAGS}
moved = np.zeros(NF, bool)
for g in np.unique(gid[mid]):
    cnt = int((mid & (gid == g)).sum())
    if re.search(r'door|leaf|hatch', GN[g], re.I) and not DOOR['asAuthored']:
        sel = (gid == g) & fixed & (cen[:, 0] > DOOR_X[0] - 6) & (cen[:, 0] < DOOR_X[1] + 6) & (cen[:, 1] > DOOR_Y[0] - 10) & (cen[:, 1] < DOOR_Y[1] + 10) & (cen[:, 2] < 200)
        moved |= sel; DOOR['opened'][GN[g]] = int(sel.sum())
    else: DOOR['keptInOpening'][GN[g]] = cnt
pts_f = pts.copy(); pts_f[moved[pface], 1] += DOOR_SLIDE
log('faces', NF, 'door', json.dumps(DOOR))

def tris_of(mask, P3, xf=None):
    """fan triangles of the faces in mask (as b2_kit.Pieces.tris); xf = {part: 4x4} applied to the authored pose"""
    T, own = [], []; idx = np.flatnonzero(mask)
    for k in np.unique(n[idx]):
        if k < 3: continue
        f = idx[n[idx] == k]; P = P3[off[f][:, None] + np.arange(k)[None, :]].copy()
        if xf:
            for p in np.unique(part[f]):
                M = xf.get(str(p))
                if M is not None: s = part[f] == p; P[s] = P[s] @ M[:3, :3].T + M[:3, 3]
        for i in range(1, k - 1): T.append(np.stack([P[:, 0], P[:, i], P[:, i + 1]], 1)); own.append(f)
    if not T: return np.zeros((0, 3, 3)), np.zeros(0, int)
    return np.concatenate(T), np.concatenate(own)
RLO, RHI = np.array([X0, Y0, ZMIN]), np.array([X1, Y1, ZTOP])
def in_region(T): return ((T.max(1) >= RLO) & (T.min(1) <= RHI)).all(1)
def split_big(T, own, lim=200.0):
    oT, oO = [], []
    while len(T):
        e = np.linalg.norm(T - np.roll(T, -1, 1), axis=2).max(1); big = e > lim; oT.append(T[~big]); oO.append(own[~big]); Bg, o = T[big], own[big]
        if not len(Bg): break
        a, b, c = Bg[:, 0], Bg[:, 1], Bg[:, 2]; ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        T = np.concatenate([np.stack([a, ab, ca], 1), np.stack([ab, b, bc], 1), np.stack([ca, bc, c], 1), np.stack([ab, bc, ca], 1)]); own = np.concatenate([o] * 4)
        k = in_region(T); T, own = T[k], own[k]
    return np.concatenate(oT), np.concatenate(oO)
def sample(T, step, chunk=1500000):
    """barycentric surface samples no further apart than step; yields (points, triangle index)"""
    if not len(T): return
    e = np.linalg.norm(T - np.roll(T, -1, 1), axis=2).max(1); kk = np.maximum(1, np.ceil(e / step).astype(int))
    for k in np.unique(kk):
        sel = np.flatnonzero(kk == k); i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing='ij'); m = (i + j) <= k
        a = i[m] / k; b = j[m] / k; W = np.stack([1 - a - b, a, b], 1); per = max(1, chunk // len(W))
        for s in range(0, len(sel), per):
            ss = sel[s:s + per]; yield np.einsum('mw,nwd->nmd', W, T[ss]).reshape(-1, 3), np.repeat(ss, len(W))

# ------------------------------------------------------------------ fixed scene -> occupancy per height band
nx, ny = int(round((X1 - X0) / CELL)), int(round((Y1 - Y0) / CELL)); NB = int(math.ceil(ZTOP / BAND))
occ = np.zeros((NB, nx, ny), bool); lab = np.full((NB, nx, ny), -1, np.int16)
TF, OF = tris_of(fixed, pts_f); k_ = in_region(TF); TF, OF = split_big(TF[k_], OF[k_]); nfix = 0
for P, ti in sample(TF, FSTEP):
    k_ = (P[:, 0] >= X0) & (P[:, 0] < X1) & (P[:, 1] >= Y0) & (P[:, 1] < Y1) & (P[:, 2] >= ZMIN) & (P[:, 2] < NB * BAND)
    P = P[k_]; g = gid[OF[ti[k_]]]; b = (P[:, 2] // BAND).astype(int); ix = ((P[:, 0] - X0) / CELL).astype(int); iy = ((P[:, 1] - Y0) / CELL).astype(int)
    occ[b, ix, iy] = True; lab[b, ix, iy] = g; nfix += len(P)
log('fixed triangles', len(TF), 'samples', nfix, 'occupied cells', int(occ.sum()))

# ------------------------------------------------------------------ loaded cart (cart_seated) + lever raised (cart_lifted)
TM, OM = tris_of(np.isin(part, MOVERS), pts, SEATED); TL, OL = tris_of(part == SHAFT_F, pts, {SHAFT_F: LEVER_UP})
MNAMES = GN + [g + ' [lever raised]' for g in GN]; mp, mg = [], []
for T_, O_, shift in ((TM, OM, 0), (TL, OL, len(GN))):
    for P, ti in sample(T_, MSTEP): mp.append(P); mg.append(gid[O_[ti]] + shift)
mp = np.concatenate(mp); mg = np.concatenate(mg); k_ = mp[:, 2] >= ZMIN; mp, mg = mp[k_], mg[k_]
key = np.stack([(mp[:, 2] // BAND).astype(np.int64), mg.astype(np.int64), np.round(mp[:, 0] / 0.25).astype(np.int64), np.round(mp[:, 1] / 0.25).astype(np.int64)], 1)
_, ui = np.unique(key, axis=0, return_index=True); ui = np.sort(ui); mp, mg = mp[ui], mg[ui]
o_ = np.argsort((mp[:, 2] // BAND), kind='stable'); mp, mg = mp[o_], mg[o_]
MBAND = (mp[:, 2] // BAND).astype(int); NBM = int(MBAND.max()) + 1
BB = [[float(v) for v in mp.min(0)], [float(v) for v in mp.max(0)]]
O = np.array([(BB[0][0] + BB[1][0]) / 2, (BB[0][1] + BB[1][1]) / 2]); MLOC = mp[:, :2] - O; MZ = mp[:, 2]
is_cart = np.array([any(MNAMES[g].startswith(p + '/') for p in GROUP) for g in range(len(MNAMES))]); is_lev = np.array(['[lever raised]' in s or '/mh_l_lever' in s or '/mh_l_grip' in s for s in MNAMES])
MCLS = np.where(is_lev[mg], 2, np.where(is_cart[mg], 0, 1))
_, si = np.unique(np.stack([MBAND, np.round(MLOC[:, 0]).astype(int), np.round(MLOC[:, 1]).astype(int)], 1), axis=0, return_index=True); SLOC, SBAND = MLOC[si], MBAND[si]
PLOC = np.unique(np.round(MLOC), axis=0)
PARKO = PARK[:2, :2] @ O + PARK[:2, 3]; TH_END = math.degrees(math.atan2(PARK[1, 0], PARK[0, 0]))
log('mover samples', len(MLOC), 'bbox', np.round(BB, 2).tolist(), 'ref', O.tolist(), 'park ref', PARKO.tolist(), 'yaw', TH_END)

# ------------------------------------------------------------------ distance fields
def edt_cap(mask, K, cell):
    """exact Euclidean distance (cm) to the nearest True cell, capped at K cells"""
    a, b = mask.shape; g = np.full(mask.shape, K + 1, np.int32)
    for k in range(K, 0, -1):
        g[:, k:][mask[:, :b - k]] = k; g[:, :b - k][mask[:, k:]] = k
    g[mask] = 0; g2 = g.astype(np.float32) ** 2; g2[g > K] = 1e9; d2 = g2.copy()
    for k in range(1, K + 1):
        kk = np.float32(k * k); np.minimum(d2[k:], g2[:a - k] + kk, out=d2[k:]); np.minimum(d2[:a - k], g2[k:] + kk, out=d2[:a - k])
    return np.minimum(np.sqrt(d2), K).astype(np.float32) * np.float32(cell)
free = ~occ[:NBM]; reach = np.zeros_like(free)
sx = int(((LO['room']['x'][0] + LO['room']['x'][1]) / 2 - X0) / CELL); sy = int(((LO['room']['aisleBetweenLipsY'][0] + LO['room']['aisleBetweenLipsY'][1]) / 2 - Y0) / CELL)
reach[:, sx - 2:sx + 3, sy - 2:sy + 3] = free[:, sx - 2:sx + 3, sy - 2:sy + 3]; prev = -1
for it in range(8000):                                   # 4-connected flood of the free plan area of every mover band from the aisle centre
    r = reach.copy(); r[:, 1:, :] |= reach[:, :-1, :]; r[:, :-1, :] |= reach[:, 1:, :]; r[:, :, 1:] |= reach[:, :, :-1]; r[:, :, :-1] |= reach[:, :, 1:]; r &= free; reach = r
    if it % 16 == 15:
        c = int(reach.sum())
        if c == prev: break
        prev = c
log('flood iterations', it + 1, 'free cells', prev)
SM = np.empty((NBM, nx, ny), np.float32); PFD = np.full((nx, ny), CAP, np.float32)
for b in range(NB):
    dfix = edt_cap(occ[b], CAPK, CELL); np.minimum(PFD, dfix, out=PFD)
    if b < NBM:
        inside = ~reach[b] & ~occ[b]; SM[b] = np.where(inside, -edt_cap(reach[b], CAPK, CELL), dfix)   # signed: + clearance, 0 on a surface cell, - depth inside a solid
log('distance fields done')
cnx, cny = nx // 4, ny // 4; PFC = PFD[:cnx * 4, :cny * 4].reshape(cnx, 4, cny, 4).min((1, 3)); PFREE = PFC >= PR

# ------------------------------------------------------------------ sweep machinery
def world(loc, px, py, th):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th)); return loc[:, 0] * c - loc[:, 1] * s + px, loc[:, 0] * s + loc[:, 1] * c + py
def pose_clear(px, py, th, loc=MLOC, band=MBAND):
    wx, wy = world(loc, px, py, th); ix = np.floor((wx - X0) / CELL).astype(int); iy = np.floor((wy - Y0) / CELL).astype(int)
    ok = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny); v = np.full(len(loc), CAP, np.float32); v[ok] = SM[band[ok], ix[ok], iy[ok]]; i = int(v.argmin()); return float(v[i]), i
def build(segs, st=STEP_T, sr=STEP_R):
    cur = [float(O[0]), float(O[1]), 0.0]; P = [tuple(cur)]; S = [0]; T = [0.0]
    for si, (nm, kind, tgt) in enumerate(segs):
        if kind == 'line':
            L = math.hypot(tgt[0] - cur[0], tgt[1] - cur[1]); ns = int(math.ceil(L / st - 1e-9))
            for i in range(1, ns + 1): f = i / ns; P.append((cur[0] + (tgt[0] - cur[0]) * f, cur[1] + (tgt[1] - cur[1]) * f, cur[2])); S.append(si); T.append(L * f)
            cur = [float(tgt[0]), float(tgt[1]), cur[2]]
        else:
            A = tgt - cur[2]; ns = int(math.ceil(abs(A) / sr - 1e-9))
            for i in range(1, ns + 1): f = i / ns; P.append((cur[0], cur[1], cur[2] + A * f)); S.append(si); T.append(abs(A) * f)
            cur[2] = float(tgt)
    return np.array(P), np.array(S), np.array(T), [s[0] for s in segs]
def exempt_of(S, T, N):
    ex = np.zeros(len(S), bool)
    if 'straight30' in N: ex |= (S == N.index('straight30')) & (T < DOCK_ENGAGE)
    if 'dockIn' in N: ex |= (S == N.index('dockIn')) & (T > 30.0 - DOCK_ENGAGE)
    return ex
Y30 = float(O[1]) + 30.0; PXEND = DOOR_X[1] + 10.0 - float(MLOC[:, 0].min())
def segsA(e, dx):                                         # A: to the end-wall dock (the candidate's own route: quarter turn, cones into the park sockets)
    s = [('straight30', 'line', (O[0], Y30))]
    if e > 0: s.append(('extraStraight', 'line', (O[0], Y30 + e)))
    if dx: s.append(('sideShift', 'line', (O[0] + dx, Y30 + e)))
    return s + [('pivot', 'rot', TH_END), ('transfer', 'line', (PARKO[0] + 30.0, PARKO[1])), ('dockIn', 'line', (PARKO[0], PARKO[1]))]
def segsB(e):                                             # B: out of the door lengthwise (travel turns +Y -> +X, the body keeps its heading)
    s = [('straight30', 'line', (O[0], Y30))]
    if e > 0: s.append(('extraStraight', 'line', (O[0], Y30 + e)))
    return s + [('exitDoor', 'line', (PXEND, Y30 + e))]
def search(mk, combos):
    """smallest change (extra straight + |side shift|) whose coarse sweep (2 cm / 2 deg, 1 cm mover cells) stays >= CONTACT + 0.5; else the best min clearance"""
    combos = sorted(combos, key=lambda c: (c[0], -c[1][0])); tried = 0
    for cost, par in combos:
        P, S, T, N = build(mk(*par), 2.0, 2.0); ex = exempt_of(S, T, N); ok = True; tried += 1
        for k in np.flatnonzero(~ex):
            if pose_clear(P[k, 0], P[k, 1], P[k, 2], SLOC, SBAND)[0] < CONTACT + 0.5: ok = False; break
        if ok: return par, True, tried
    best, bv = combos[0][1], -1e9
    for cost, par in combos:
        P, S, T, N = build(mk(*par), 2.0, 2.0); ex = exempt_of(S, T, N); v = min(pose_clear(P[k, 0], P[k, 1], P[k, 2], SLOC, SBAND)[0] for k in np.flatnonzero(~ex))
        if v > bv: best, bv = par, v
    return best, False, tried
def obstacle(b, ix, iy, val):
    r = int(min(CAPK, abs(val) / CELL + 8)); a0, b0 = max(0, ix - r), max(0, iy - r); win = lab[b, a0:ix + r + 1, b0:iy + r + 1]; q = np.argwhere(win >= 0)
    if not len(q): return None
    j = int(np.hypot(q[:, 0] + a0 - ix, q[:, 1] + b0 - iy).argmin()); return GN[int(win[q[j, 0], q[j, 1]])]
def state_of(v): return 'clear' if v >= CONTACT else ('contact (within resolution)' if v > -CONTACT else 'penetration')
def pose_detail(k, P, S, T, N, v, i):
    wx, wy = world(MLOC[i:i + 1], P[k, 0], P[k, 1], P[k, 2]); b = int(MBAND[i]); ix = int(math.floor((wx[0] - X0) / CELL)); iy = int(math.floor((wy[0] - Y0) / CELL))
    ob = obstacle(b, ix, iy, v) if 0 <= ix < nx and 0 <= iy < ny else None
    return {'poseIndex': int(k), 'segment': N[int(S[k])], 'travelInSegment': round(float(T[k]), 2), 'cartRefXY': [round(float(P[k, 0]), 2), round(float(P[k, 1]), 2)], 'yawDeg': round(float(P[k, 2]), 2),
            'state': state_of(v), 'clearanceCm': round(v, 2) if v >= 0 else None, 'penetrationCm': round(-v, 2) if v < 0 else None, 'cappedAt40': bool(v >= CAP - 1e-3),
            'moverPiece': MNAMES[int(mg[i])], 'obstaclePiece': ob, 'heightBandCm': [b * BAND, (b + 1) * BAND], 'moverPointZ': round(float(MZ[i]), 1), 'atXY': [round(float(wx[0]), 1), round(float(wy[0]), 1)]}
def dil4(m): r = m.copy(); r[1:] |= m[:-1]; r[:-1] |= m[1:]; r[:, 1:] |= m[:, :-1]; r[:, :-1] |= m[:, 1:]; return r
def person_track(P):
    """a 32 cm capsule (plan disc, z 1..180) that stays clear of fixed geometry and of the loaded cart, within hand reach, and walks continuously from pose to pose"""
    K = int(math.ceil((PR + REACH + 2 * CG) / CG)) + 1; cur = None; reps = []; blocked = []; margins = []; worst = None
    for k in range(len(P)):
        wx, wy = world(PLOC, P[k, 0], P[k, 1], P[k, 2]); ix = np.floor((wx - X0) / CG).astype(int); iy = np.floor((wy - Y0) / CG).astype(int); ok = (ix >= 0) & (ix < cnx) & (iy >= 0) & (iy < cny)
        fm = np.zeros((cnx, cny), bool); fm[ix[ok], iy[ok]] = True; dm = edt_cap(fm, K, CG); off_cart = dm >= PR + CG; ring = off_cart & (dm <= PR + REACH); cand = ring & PFREE
        if cur is None: new = cand
        else:
            g = cur
            for _ in range(WALK_CELLS): g = dil4(g) & PFREE & off_cart
            new = g & cand
        if not new.any():
            short = float(PFC[ring].max() - PR) if ring.any() else None; blocked.append({'poseIndex': int(k), 'bestStandMarginCm': None if short is None else round(short, 1), 'standExistsButNotContinuous': bool(cand.any())})
            worst = short if worst is None or (short is not None and short < worst) else worst; new = cand
        if new.any():
            j = np.argwhere(new); best = j[int(PFC[new].argmax())]; reps.append((X0 + (best[0] + 0.5) * CG, Y0 + (best[1] + 0.5) * CG)); margins.append(float(PFC[best[0], best[1]] - PR))
        else: reps.append(None)
        cur = new
    return {'continuous': not blocked, 'blockedPoses': len(blocked), 'firstBlocked': blocked[0] if blocked else None, 'minStandMarginToFixedCm': round(min(margins), 1) if margins else None,
            'marginCappedAtCm': CAP - PR, 'worstShortfallCm': None if worst is None else round(worst, 1)}, reps
def run(tag, segs, params):
    P, S, T, N = build(segs); ex = exempt_of(S, T, N); cl = np.empty(len(P), np.float32); ci = np.empty(len(P), np.int64)
    for k in range(len(P)): cl[k], ci[k] = pose_clear(P[k, 0], P[k, 1], P[k, 2])
    det = lambda k: pose_detail(k, P, S, T, N, float(cl[k]), int(ci[k])); J = np.flatnonzero(~ex); bad = J[cl[J] < CONTACT]; kmin = int(J[cl[J].argmin()])
    segrep = []
    for si, nm in enumerate(N):
        idx = np.flatnonzero((S == si) & ~ex)
        if not len(idx): continue
        km = int(idx[cl[idx].argmin()]); lastk = int(np.flatnonzero(S == si)[-1])
        segrep.append({'segment': nm, 'lengthCmOrDeg': round(float(T[lastk]), 2), 'posesJudged': int(len(idx)), 'min': det(km), 'blocked': bool((cl[idx] < CONTACT).any())})
    i30 = np.flatnonzero(S == N.index('straight30')); free30 = [float(T[k]) for k in i30 if cl[k] >= CONTACT]
    per, reps = person_track(P)
    rep = {'params': params, 'segments': N, 'poses': int(len(P)), 'clear': bool(not len(bad)), 'minJudged': det(kmin), 'firstBlock': det(int(bad[0])) if len(bad) else None,
           'deepest': det(int(J[cl[J].argmin()])), 'bySegment': segrep, 'dockEngagedPosesNotJudged': int(ex.sum()),
           'straight30': {'conesFreeAfterCm': round(min(free30), 2) if free30 else None, 'at30': det(int(i30[-1]))}, 'person': per}
    log(tag, json.dumps({'clear': rep['clear'], 'min': rep['minJudged']['clearanceCm'], 'pen': rep['minJudged']['penetrationCm'], 'person': per['continuous']}))
    return {'rep': rep, 'P': P, 'S': S, 'T': T, 'N': N, 'cl': cl, 'ci': ci, 'ex': ex, 'reps': reps, 'bad': bad, 'kmin': kmin}

# ------------------------------------------------------------------ the two routes: turn straight after the 30 cm push, and the smallest change that sweeps clear
combA = [(e + abs(dx), (float(e), float(dx))) for e in range(0, 61, 2) for dx in (0, 10, -10, 20, -20, 30, -30)]; combB = [(e, (float(e),)) for e in range(0, 61)]
A0 = run('A turn at 30', segsA(0.0, 0.0), {'extraStraightCm': 0.0, 'sideShiftCm': 0.0})
B0 = run('B turn at 30', segsB(0.0), {'extraStraightCm': 0.0})
pa, oka, na = (0.0, 0.0), True, 0
if not A0['rep']['clear']: pa, oka, na = search(segsA, combA)
pb, okb, nb = (0.0,), True, 0
if not B0['rep']['clear']: pb, okb, nb = search(segsB, combB)
A1 = A0 if pa == (0.0, 0.0) else run('A adjusted', segsA(*pa), {'extraStraightCm': pa[0], 'sideShiftCm': pa[1], 'coarseSearchFoundClear': bool(oka), 'combinationsTried': na})
B1 = B0 if pb == (0.0,) else run('B adjusted', segsB(*pb), {'extraStraightCm': pb[0], 'coarseSearchFoundClear': bool(okb), 'combinationsTried': nb})

# ------------------------------------------------------------------ figures (same window, same 3 px / cm)
W, H, PANEL = int((X1 - X0) * PX), int((Y1 - Y0) * PX), 230
def hull(Q):
    Q = sorted(map(tuple, np.unique(np.round(Q, 1), axis=0)))
    def half(pts_):
        h = []
        for p in pts_:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0: h.pop()
            h.append(p)
        return h
    return np.array(half(Q)[:-1] + half(Q[::-1])[:-1])
HULL = hull(PLOC); CLSCOL = np.array([[40, 90, 200], [230, 130, 30], [215, 190, 0]], np.uint8)
b1, b2 = int(ZC // BAND), int(ZM // BAND); rgb = np.full((nx, ny, 3), 246, np.uint8); rgb[occ[b2:].any(0)] = (200, 212, 232); rgb[occ[b1:b2].any(0)] = (150, 150, 160); rgb[occ[:b1].any(0)] = (60, 60, 70)
BASE = np.array(Image.fromarray(np.ascontiguousarray(rgb.transpose(1, 0, 2)[::-1])).resize((W, H), Image.NEAREST))
def pxy(x, y): return (x - X0) * PX, (Y1 - y) * PX
def paint(cv, pose, col=None):
    wx, wy = world(MLOC, *pose); u = ((wx - X0) * PX).astype(int); v = ((Y1 - wy) * PX).astype(int); ok = (u >= 0) & (u < W) & (v >= 0) & (v < H); cv[v[ok], u[ok]] = CLSCOL[MCLS[ok]] if col is None else col
def figure(fn, title, base, chosen, lines):
    cv = BASE.copy(); paint(cv, base['P'][0]); k30 = int(np.flatnonzero(base['S'] == base['N'].index('straight30'))[-1])
    if len(base['bad']): paint(cv, base['P'][int(base['bad'][0])], np.array([220, 30, 30], np.uint8))
    paint(cv, chosen['P'][-1])
    im = Image.new('RGB', (W, H + PANEL), (255, 255, 255)); im.paste(Image.fromarray(cv), (0, 0)); d = ImageDraw.Draw(im)
    for gx in range(int(math.ceil(X0 / 50.0)) * 50, int(X1) + 1, 50): u = pxy(gx, 0)[0]; d.line([(u, H - 8), (u, H)], fill=(0, 0, 0)); d.text((u + 2, H - 12), 'x %d' % gx, fill=(0, 0, 0))
    for gy in range(int(math.ceil(Y0 / 50.0)) * 50, int(Y1) + 1, 50): v = pxy(0, gy)[1]; d.line([(0, v), (8, v)], fill=(0, 0, 0)); d.text((10, v - 5), 'y %d' % gy, fill=(0, 0, 0))
    def outline(pose, col, wd=1):
        hx, hy = world(HULL, *pose); q = [pxy(a, b) for a, b in zip(hx, hy)]; d.line(q + [q[0]], fill=col, width=wd)
    def disc(xy, col):
        if xy is None: return
        u, v = pxy(*xy); r = PR * PX; d.ellipse([u - r, v - r, u + r, v + r], outline=col, width=2); d.line([(u - 4, v), (u + 4, v)], fill=col); d.line([(u, v - 4), (u, v + 4)], fill=col)
    def cross(det, col):
        u, v = pxy(*det['atXY']); d.line([(u - 7, v - 7), (u + 7, v + 7)], fill=col, width=3); d.line([(u - 7, v + 7), (u + 7, v - 7)], fill=col, width=3)
    P = chosen['P']
    for k in range(0, len(P), 12): outline(P[k], (0, 150, 70))
    d.line([pxy(p[0], p[1]) for p in P], fill=(0, 120, 50), width=2)
    outline(base['P'][k30], (0, 0, 0), 2)
    if len(base['bad']): kb = int(base['bad'][0]); outline(base['P'][kb], (220, 30, 30), 2); cross(base['rep']['firstBlock'], (220, 30, 30)); disc(base['reps'][kb], (220, 30, 30))
    if chosen is not base and len(chosen['bad']): cross(chosen['rep']['firstBlock'], (160, 0, 160))
    cross(chosen['rep']['minJudged'], (0, 90, 220)) if chosen['rep']['clear'] else None
    for k in (0, min(k30, len(P) - 1), len(P) // 2, len(P) - 1): disc(chosen['reps'][k], (0, 150, 70))
    u0, v0 = W - 190, H - 30; d.line([(u0, v0), (u0 + 50 * PX, v0)], fill=(0, 0, 0), width=3); d.text((u0, v0 - 14), '50 cm   (%d px/cm)' % PX, fill=(0, 0, 0))
    y = H + 6
    for ln in [title, 'grey dark/mid/light = fixed z<40 / 40..120 / 120..180 cm; blue cart, orange pump module, yellow lift lever (lowered + raised); black = pose after the 30 cm push',
               'red = first blocked pose when turning straight after 30 cm (X = contact point); green = adjusted route (outline every 12 poses), circles = 32 cm person capsule; blue X = tightest point'] + lines:
        d.text((8, y), ln, fill=(0, 0, 0)); y += 14
    im.save(os.path.join(OUT, fn))
def line_of(lbl, r):
    m = r['minJudged']; fb = r['firstBlock']; s = '%s: %s; min %s cm' % (lbl, 'CLEAR' if r['clear'] else 'BLOCKED', ('%.2f' % m['clearanceCm']) if m['clearanceCm'] is not None else ('-%.2f (penetration)' % m['penetrationCm']))
    s += ' at %s %.1f, yaw %.1f, %s vs %s, z %g..%g' % (m['segment'], m['travelInSegment'], m['yawDeg'], m['moverPiece'].split('/')[-1], str(m['obstaclePiece']).split('/')[-1], m['heightBandCm'][0], m['heightBandCm'][1])
    if fb: s2 = '   first block: %s %.1f, ref (%.1f, %.1f) yaw %.1f, %s vs %s at (%.1f, %.1f) z %g..%g, %s' % (fb['segment'], fb['travelInSegment'], fb['cartRefXY'][0], fb['cartRefXY'][1], fb['yawDeg'], fb['moverPiece'].split('/')[-1], str(fb['obstaclePiece']).split('/')[-1], fb['atXY'][0], fb['atXY'][1], fb['heightBandCm'][0], fb['heightBandCm'][1], fb['state'])
    else: s2 = '   no blocked pose'
    p = r['person']; s3 = '   person r32: %s; min stand margin to fixed %s cm%s' % ('continuous' if p['continuous'] else 'BLOCKED at %d poses (first #%d)' % (p['blockedPoses'], p['firstBlocked']['poseIndex']), p['minStandMarginToFixedCm'], '' if p['worstShortfallCm'] is None else ', worst shortfall %s' % p['worstShortfallCm'])
    return [s, s2, s3]
foot = ['steps %.1f cm / %.1f deg, grid %.1f cm, bands %.0f cm, |value| < %.2f = contact within resolution. CPU plan sweep of candidate-machinery-handover-b, not a client capture.' % (STEP_T, STEP_R, CELL, BAND, CONTACT)]
figure('A.png', 'A  to the end-wall dock: 30 cm push, pivot %.0f deg, transfer, dock in   [adjusted: extra straight %.0f cm, side shift %.0f cm]' % (TH_END, pa[0], pa[1]), A0, A1,
       line_of('turn straight after 30 cm', A0['rep']) + (line_of('adjusted', A1['rep']) if A1 is not A0 else []) + foot)
figure('B.png', 'B  out of the door lengthwise: 30 cm push, travel turns +Y -> +X, body heading kept   [adjusted: extra straight %.0f cm]' % pb[0], B0, B1,
       line_of('turn straight after 30 cm', B0['rep']) + (line_of('adjusted', B1['rep']) if B1 is not B0 else []) + foot)

# ------------------------------------------------------------------ review.json / sweep.json / SHA256SUMS.txt
def prof(R): return {'pose': np.round(R['P'], 3).tolist(), 'segment': [R['N'][int(s)] for s in R['S']], 'travel': np.round(R['T'], 2).tolist(), 'signedClearanceCm': np.round(R['cl'].astype(float), 2).tolist(), 'dockEngagedNotJudged': R['ex'].tolist(),
                     'personStand': [None if p is None else [round(p[0], 1), round(p[1], 1)] for p in R['reps']]}
json.dump({'A': {'turnAt30': prof(A0), 'adjusted': prof(A1)}, 'B': {'turnAt30': prof(B0), 'adjusted': prof(B1)}}, open(os.path.join(OUT, 'sweep.json'), 'w', encoding='utf-8', newline='\n'))
def verdict(R0, R1):
    r = R1['rep']; return {'turnStraightAfter30': 'clear' if R0['rep']['clear'] else 'blocked', 'adjustedRoute': 'clear' if r['clear'] else 'blocked', 'withPerson': bool(r['clear'] and r['person']['continuous'])}
REVIEW = {
 'workOrder': WORK_ORDER, 'authorStep': 'ZG-TL26-CART-STUDY.1', 'native': False, 'installed': False, 'unrealVerified': False, 'gpuVerified': False,
 'subject': 'candidate-machinery-handover-b：载泵检修车从柜口交接位转出（平面扫掠，CPU）',
 'results': {'A': {'route': '推到端墙坞位：直推 30 → 原地转 %.0f° → 平移到坞前 30 → 入坞' % TH_END, 'verdict': verdict(A0, A1), 'turnAt30': A0['rep'], 'adjusted': A1['rep']},
             'B': {'route': '顺长度方向出舱门：直推 30 → 行进方向由 +Y 改为 +X（车身不转）→ 过门洞至车尾出门外 10', 'verdict': verdict(B0, B1), 'turnAt30': B0['rep'], 'adjusted': B1['rep']}},
 'basis': {'inputs': {os.path.relpath(f, CAND).replace(os.sep, '/'): sha(f) for f in (F_NPZ, F_PL, F_LO)},
           'keys': 'pieces.npz: n / pts / part / piece (多边形面，按 b2_kit.Pieces 扇形三角化)；placements.json states.cart_seated（装载姿态）与 states.cart_lifted（拨杆竖起）；layout.json formalParts / module / formal.parkTransform / room',
           'movers': MOVERS, 'loadedBoundsUECm': np.round(BB, 2).tolist(), 'cartRefXY': np.round(O, 2).tolist(), 'endWallRefXY': np.round(PARKO, 2).tolist(), 'endWallYawDeg': TH_END,
           'lever': 'SM_TL26_CartLiftShaftF 同时按落下（cart_seated）与竖起（cart_lifted）两个姿态计入',
           'method': '固定件与活动件的三角面按 %.2f / %.2f cm 采样，按 %.0f cm 高度带分层；每带 %.1f cm 栅格上做带上限 %.0f cm 的精确欧氏距离；从过道中心漫水得到实体内部，实体内给穿入深度（负值）。逐位姿取所有高度带里活动件采样点的最小值。' % (FSTEP, MSTEP, BAND, CELL, CAP),
           'steps': {'translateCm': STEP_T, 'rotateDeg': STEP_R, 'searchCoarse': '2 cm / 2 deg，活动件 1 cm 格；加长直推 0..60（A 步长 2，B 步长 1），A 另试侧移 0 / ±10 / ±20 / ±30；取改动量最小且全程 ≥ %.2f cm 的组合，没有则取最小净距最大的组合' % (CONTACT + 0.5)},
           'person': '半径 %.0f cm 的人形胶囊（平面圆，高度 %.0f..%.0f cm 内的固定件都算），与车和泵的平面外形保持不相交、手到车距离 ≤ %.0f cm，逐位姿连续行走（每位姿最多 %.0f cm），%.0f cm 栅格' % (PR, ZMIN, ZTOP, REACH, WALK_CELLS * CG, CG),
           'door': DOOR, 'window': {'x': [X0, X1], 'y': [Y0, Y1], 'pxPerCm': PX}},
 'limits': ['平面分层扫掠：同一 %.0f cm 高度带内上下错开的件按相碰处理（偏保守）；分辨率约 ±%.2f cm，|值| < %.2f 记为“接触（分辨率内）”，不算通过也不给穿入深度。' % (BAND, CONTACT, CONTACT),
            '薄板两侧都通时穿入深度记 0；距离上限 %.0f cm。' % CAP, '甲板面以上 %.1f cm 内的固定几何（甲板皮、低于 1 cm 的门槛）不计。' % ZMIN,
            '坞位处 %.0f cm 行程（锥在座内）不由本扫掠判定，沿用原候选的三维扫掠（undock 0..30、landed 0 交叉）。' % DOCK_ENGAGE,
            '平移与原地转假定四只脚轮可万向滚动；原候选说明脚轮无转向机构、无刹车、车无推手，人手位置按“距车 ≤ %.0f cm”假定。' % REACH,
            '人形按全高圆柱计，不考虑俯身越过 38 cm 高的车架；人形站位只证明存在连续可站区域，不是动画路径。',
            '舱门按开启处理：门洞中部名称含 door / leaf / hatch 的面按 layout 的滑移量移开，见 basis.door；未识别到门扇时按建模姿态计算。',
            '模块质量、压紧带未定义（沿用原候选限制）；本分析不含倾翻。', 'CPU 分析与示意图，不是客户端实拍；未安装、未做原生或 GPU 验收。'],
 'images': {'A': 'A.png', 'B': 'B.png'}, 'data': 'sweep.json', 'choiceNeeded': True}
json.dump(REVIEW, open(os.path.join(OUT, 'review.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
with open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n') as f:
    for fn in ('A.png', 'B.png', 'review.json', 'sweep.json'): f.write('%s  %s\n' % (sha(os.path.join(OUT, fn)), fn))
log('DONE', json.dumps({'A': REVIEW['results']['A']['verdict'], 'B': REVIEW['results']['B']['verdict']}))
