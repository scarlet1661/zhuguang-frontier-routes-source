# ART-WORLD-03 P0 (Claude): which pit walls the approach can see, and which of those the MAIN257 sun lights (CPU, numpy).
# Every pit face triangle (slot MI_W01_MinePitRock inside the rim) is tested from the approach leg (gate (0, -300) -> above the pad, 120 m,
# cockpit eye height) and from the four keyframe cameras: front-facing, inside the keyframe frustum (for the keyframes), and no terrain
# above the sight line (ray march on a 1 m raster of the near terrain). Lit = facing the sun and no terrain above the sun ray. The
# raster covers the near area only: far terrain (石脊) shadows on the deep pit floor are not counted.
# Writes data/pit_visibility.json (per-wall summary + per-triangle class for the diagnostic map).
# Usage: python w03_visibility.py <source dir> <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w03_kit as K, w03_verify as VF
B, U = VF.load(WORK); KF = json.load(open(os.path.join(WORK, 'data', 'keyframes.json'), encoding='utf-8'))
S = VF.Surface(U, cell=1.0); Z = np.nan_to_num(S.z, nan=K.GG); half, cell, n = S.half, S.cell, S.n
sun, _ = K.sun_dir(ROOT)
u = U['SM_W03_Near_NW']; slot = np.array([u['rec']['slots'][s] for s in u['S']]); T = u['V'][u['F']]; C = T.mean(1)
rho, th = K.pit_local(C[:, :2]); inpit = rho <= K.PIT['rho0'] + 0.5
kind = np.select([inpit & (slot == 'MI_W01_MinePitRock'), inpit & (slot == 'MI_AGP005B_VHaulRoad'), (rho > K.PIT['rho0']) & (rho <= K.PIT['rho0'] + 20.0)],
                 ['face', 'bench', 'rim'], '')
sel = kind != ''; T, C, th, kind = T[sel], C[sel], th[sel], kind[sel]          # face = 70 deg wall, bench = haul-road step, rim = 20 pit units of ground outside
N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None]
C = C + 0.15 * N                                                  # lift the sample off the surface so its own cell does not occlude it


def hz(P):
    i = np.clip(((P[..., 0] + half) / cell).astype(int), 0, n - 1); j = np.clip(((P[..., 1] + half) / cell).astype(int), 0, n - 1); return Z[j, i]


def clear(A, Bp, skip=2.5, step=1.0):
    """True where no raster height rises above the segment A -> Bp (ignoring the last `skip` metres at Bp)"""
    d = Bp - A; L = np.linalg.norm(d[:, :2], axis=1); m = int(np.ceil(L.max() / step)); ok = np.ones(len(A), bool)
    for k in range(1, m):
        t = np.minimum(k * step / np.maximum(L, 1e-9), 1.0); P = A + t[:, None] * d; act = (L * (1 - t) > skip) & ok
        if not act.any():
            continue
        ok[act] = hz(P[act]) <= P[act, 2] + 0.05
    return ok


lit = (N @ sun > 0.02) & clear(C, C + sun * 900.0 / max(math.hypot(sun[0], sun[1]), 1e-6), skip=0.0)
lit &= True
cams = {'approach leg y = %d' % y: np.array([0.0, float(y) + 8.2, 122.0]) for y in (-300, -250, -200, -150, -100, -50, 0)}
for f in KF['keyframes']:
    cams[f['id']] = np.array(f['cameraB'], float)


def in_frustum(f, P):
    c = np.array(f['cameraB']); t = np.array(f['targetB']) - c; t /= np.linalg.norm(t); r = np.cross(t, [0, 0, 1.0]); r /= np.linalg.norm(r); up = np.cross(r, t)
    d = P - c; z = d @ t; x = d @ r; y = d @ up; th_h = math.tan(math.radians(f['hfovDeg'] / 2)); th_v = th_h * 9 / 16
    return (z > 0) & (np.abs(x) <= z * th_h) & (np.abs(y) <= z * th_v)


vis = {}
for k, c in cams.items():
    front = ((c - C) * N).sum(1) > 0
    v = front & clear(np.repeat(c[None], len(C), 0), C)
    f = next((x for x in KF['keyframes'] if x['id'] == k), None)
    if f is not None:
        v &= in_frustum(f, C)
    vis[k] = v
leg = np.zeros(len(C), bool)
for k, v in vis.items():
    if k.startswith('approach leg'):
        leg |= v
ang = np.degrees(th) % 360
wall = np.select([(ang >= 45) & (ang < 135), (ang >= 135) & (ang < 225), (ang >= 225) & (ang < 315)], ['N', 'W', 'S'], 'E')
CN = {'N': '北侧（远侧，坑壁面朝南）', 'W': '西侧（坑壁面朝东）', 'S': '南侧（近侧，坑壁面朝北）', 'E': '东侧（坑壁面朝西）'}
KN = {'face': '坑壁', 'bench': '台阶（下行运矿路）', 'rim': '坑口（坑缘外 20 单位地面）'}


def share(m):
    return {'count': int(m.sum()), 'litShare': round(float(lit[m].mean()), 3) if m.any() else None, 'seenFromApproachLegShare': round(float(leg[m].mean()), 3) if m.any() else None,
            'seenAndLitShare': round(float((leg & lit)[m].mean()), 3) if m.any() else None, 'seenShadedShare': round(float((leg & ~lit)[m].mean()), 3) if m.any() else None,
            'byKeyframe': {k: round(float(v[m].mean()), 3) for k, v in vis.items() if not k.startswith('approach leg')} if m.any() else None}
summ = {w: {'name': CN[w], **{kd: share((wall == w) & (kind == kd)) for kd in ('bench', 'face', 'rim')}} for w in ('N', 'W', 'S', 'E')}
cls = np.where(leg & lit, 'seenLit', np.where(leg, 'seenShaded', 'hidden'))
src = {'approachLeg': 'contract polyline of %s (gate (0, -300, 120) -> above the pad (0, 0, 120)), cockpit eye height +2 m, 7 points' % K.PINS['portSnapshot'][0],
       'keyframes': 'synthetic poses (no native mine approach camera exists): windshield eye UE ship-local (8.2, 0, 2.0) m HFOV 76; route chase 40 m behind, 12 m up, HFOV 52'}
out = {'method': 'heightfield ray march on the 1 m near raster; approach leg = 7 cockpit-height points on the contract polyline; keyframes use their frustum',
       'cameraSource': src, 'sunToB': sun.tolist(), 'kinds': KN, 'walls': summ, 'note': 'far-terrain shadows (石脊 on the deep pit floor) are not counted',
       'trianglesB': [[[round(float(x), 2) for x in p[:2]] for p in t] for t in T], 'kind': kind.tolist(), 'class': cls.tolist()}
json.dump(out, open(os.path.join(WORK, 'data', 'pit_visibility.json'), 'w', encoding='utf-8'), ensure_ascii=False)
for w, s in summ.items():
    print(w, s['name'], {kd: (s[kd]['count'], s[kd]['seenFromApproachLegShare'], s[kd]['seenAndLitShare'], s[kd]['litShare']) for kd in ('bench', 'face', 'rim')}, flush=True)
