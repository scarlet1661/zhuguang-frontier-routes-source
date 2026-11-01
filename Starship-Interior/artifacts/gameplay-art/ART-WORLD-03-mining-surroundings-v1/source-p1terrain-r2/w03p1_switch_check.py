# ART-WORLD-03 P1 terrain r2 (Claude): read-only CPU check of the MAIN277 far LOD switch candidate (screen error and distance).
# Rule (contract decisions.farLod): LOD1 from 30 km, LOD2 from 100 km at 1920 px / 52 deg, distance = camera to the chunk's bounding
# box (all heights); thresholds x scale, scale = max(1, width / 1920) * max(1, tan 26 / tan(hfov / 2)); switching down needs
# 1.10 x threshold, switching back happens below the threshold, so a lower LOD can be on screen from 1.0 x threshold outwards.
# For every far chunk, LOD1 / LOD2, field of view 42 / 52 / 76 deg, 1080p / 720p, at 1.0 x and 1.10 x the threshold:
#   projected   LODn - LOD0 on the 8 m raster: the 40 worst points by |dz| / (D + distance to the box surface); cameras at distance
#               D from the box in 144 directions around each point; the point placed at the image centre, the four edge midpoints and
#               the four corners (no roll); exact pinhole projection of the point and the point + dz -> pixel shift
#   skyline     level cameras at the top terrain height, D from the box on 8 sides / corners, looking at the box centre: the terrain
#               silhouette row of LOD0 and LODn over 160 columns across the view (rays sampled every 32 m) -> the largest row shift
#   verdict     <= 1 px passes; above that the threshold is pushed out by the ratio (pixel shift ~ 1 / distance)
# Also: the distance from the pad eye and the P0 keyframe cameras to every far box (all far below 30 km -> LOD0 by the rule).
# Usage: python w03p1_switch_check.py --fbx DIR --p0 STAGING_P0 --contract MAIN277.json --report OUT.json
import sys, os, json, math, argparse
import numpy as np
ap = argparse.ArgumentParser()
for a in ('fbx', 'p0', 'contract', 'report'):
    ap.add_argument('--' + a, required=True)
A = ap.parse_args(); P0 = os.path.realpath(A.p0); REP = os.path.join(os.path.realpath(os.path.dirname(os.path.abspath(A.report))), os.path.basename(A.report))
for d in (P0, os.path.join(os.path.dirname(P0), 'prep-p1'), os.path.join(os.path.dirname(P0), 'staging-p1-material-sample')):
    if os.path.normcase(os.path.commonpath([os.path.realpath(d), REP])) == os.path.normcase(os.path.realpath(d)):
        raise SystemExit('the report must be written outside %s' % d)
sys.path.insert(0, os.path.join(P0, 'source')); sys.dont_write_bytecode = True
import w03_kit as K, w03_verify as VF, fbx_raw as FR
C77 = json.load(open(A.contract, encoding='utf-8')); FL = C77['decisions']['farLod']; HYS = 1.10
BASE = {s['lod']: s['referenceMinDistanceM'] for s in FL['switches']}; REFW, REFH = FL['reference']['viewportWidthPx'], FL['reference']['horizontalFovDeg']
KF = json.load(open(os.path.join(P0, 'data', 'keyframes.json'), encoding='utf-8')); CF = 8.0
FAR_U = ['SM_W03_Far_S', 'SM_W03_Far_E', 'SM_W03_Far_N', 'SM_W03_Far_W']; CONFIGS = [(h, w) for h in (42.0, 52.0, 76.0) for w in (1920, 1280)]


def load(n, lod):
    m = FR.model_mesh(os.path.join(A.fbx, '%s_LOD%d.fbx' % (n, lod)), n); raw = np.array(m['vertices']); F = np.array(m['polygons'])
    return {'rec': {'unit': n, 'group': 'farTerrain', 'slots': ['terrain']}, 'V': np.c_[-raw[:, 1], raw[:, 0], raw[:, 2]], 'F': F, 'S': np.zeros(len(F), int)}


def scale(h, w):
    return max(1.0, w / REFW) * max(1.0, math.tan(math.radians(REFH / 2)) / math.tan(math.radians(h / 2)))


def box_dist(P, lo, hi):
    d = np.maximum(np.maximum(lo - P, 0), P - hi); return np.linalg.norm(d, axis=-1)


def cam_from(Q, dirs, D, lo, hi):
    """for each direction: the nearest camera on the ray from Q that is D from the box (bisection; box distance grows along the ray)"""
    t0 = np.zeros(len(dirs)); t1 = np.full(len(dirs), D + float(np.linalg.norm(hi - lo)) + 10.0)
    for _ in range(50):
        tm = 0.5 * (t0 + t1); inside = box_dist(Q + tm[:, None] * dirs, lo, hi) < D; t0 = np.where(inside, tm, t0); t1 = np.where(inside, t1, tm)
    return Q + t1[:, None] * dirs


def basis_for(C, Q, pu, pv, f):
    """no-roll camera at C that images Q at pixel (pu, pv): yaw / pitch in closed form"""
    w = Q - C; w = w / np.linalg.norm(w, axis=-1, keepdims=True); d = np.array([pu, pv, f], float); d /= np.linalg.norm(d)
    Rr = math.hypot(d[1], d[2]); ph = math.atan2(d[1], d[2]); th = np.arcsin(np.clip(w[:, 2] / Rr, -1, 1)) - ph
    Aa = d[2] * np.cos(th) - d[1] * np.sin(th); ps = np.arctan2(w[:, 1], w[:, 0]) - np.arctan2(-d[0], Aa)
    L = np.c_[np.cos(th) * np.cos(ps), np.cos(th) * np.sin(ps), np.sin(th)]; r = np.c_[np.sin(ps), -np.cos(ps), np.zeros(len(ps))]; u = np.cross(r, L)
    return L, r, u


def project(P, C, L, r, u, f):
    v = P - C; zc = (v * L).sum(-1); return f * (v * r).sum(-1) / zc, f * (v * u).sum(-1) / zc, zc


az = np.radians(np.arange(0, 360, 15)); el = np.radians([0, 10, 25, 45, 70, 89]); DIRS = np.array([[math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)] for e in el for a in az])
out = {'rule': {'base': BASE, 'reference': [REFW, REFH], 'hysteresis': HYS, 'distance': FL['distanceMeasure'], 'scaling': FL['scaling']}, 'configs': [], 'chunks': {}}
views = {'padEye': np.array([0.0, 0.0, K.GG + 1.7])}; views.update({f['id']: np.array(f['cameraB'], float) for f in KF['keyframes']})
data = {}
for n in FAR_U:
    U = {k: load(n, k) for k in (0, 1, 2)}; S = {k: VF.Surface({n: U[k]}, half=K.FAR, cell=CF, groups=('farTerrain',)) for k in (0, 1, 2)}
    allV = np.vstack([U[k]['V'] for k in (0, 1, 2)]); lo, hi = allV.min(0), allV.max(0)
    nf = S[0].n; c = (np.arange(nf) + 0.5) * CF - K.FAR; X, Y = np.meshgrid(c, c); data[n] = {'S': S, 'lo': lo, 'hi': hi, 'X': X, 'Y': Y}
    out['chunks'][n] = {'boxMinB': lo.round(1).tolist(), 'boxMaxB': hi.round(1).tolist(), 'viewDistancesM': {v: round(float(box_dist(p, lo, hi))) for v, p in views.items()}}
for h, w in CONFIGS:
    hpx = w * 9 // 16; f = (w / 2) / math.tan(math.radians(h / 2)); W2, H2 = w / 2, hpx / 2; sc = scale(h, w)
    pos = [(0, 0)] + [(sx * 0.98 * W2, 0) for sx in (-1, 1)] + [(0, sy * 0.98 * H2) for sy in (-1, 1)] + [(sx * 0.98 * W2, sy * 0.98 * H2) for sx in (-1, 1) for sy in (-1, 1)]
    for lod in (1, 2):
        T = BASE[lod] * sc
        for fac in (1.0, HYS):
            D = T * fac; worst = {'px': 0.0}; sky = {'px': 0.0}
            for n, dd in data.items():
                S, lo, hi, X, Y = dd['S'], dd['lo'], dd['hi'], dd['X'], dd['Y']; dz = S[lod].z - S[0].z; ok = np.isfinite(dz) & (np.abs(dz) > 1e-3)
                Q = np.c_[X[ok], Y[ok], S[0].z[ok]]; DZ = dz[ok]
                hq = np.minimum.reduce([Q[:, 0] - lo[0], hi[0] - Q[:, 0], Q[:, 1] - lo[1], hi[1] - Q[:, 1], hi[2] - Q[:, 2]]); imp = np.abs(DZ) / (D + np.maximum(hq, 0))
                for k in np.argsort(-imp)[:40]:
                    Cs = cam_from(Q[k], DIRS, D, lo, hi)
                    for pu, pv in pos:
                        L, r, u = basis_for(Cs, Q[k], pu, pv, f); x0, y0, z0 = project(Q[k], Cs, L, r, u, f); x1, y1, _ = project(Q[k] + [0, 0, DZ[k]], Cs, L, r, u, f)
                        pxs = np.hypot(x1 - x0, y1 - y0); pxs[z0 <= 0] = 0; i = int(np.argmax(pxs))
                        if pxs[i] > worst['px']:
                            worst = {'px': round(float(pxs[i]), 3), 'chunk': n, 'pointB': Q[k].round(1).tolist(), 'dzM': round(float(DZ[k]), 3), 'cameraB': Cs[i].round(0).tolist(),
                                     'imagePosPx': [round(pu), round(pv)], 'distanceToPointM': round(float(np.linalg.norm(Q[k] - Cs[i])))}
                ctr = 0.5 * (lo + hi)
                for a in np.radians(np.arange(0, 360, 45)):                                    # skyline: level cameras around the box
                    dirn = np.array([math.cos(a), math.sin(a), 0.0]); Cc = cam_from(np.array([ctr[0], ctr[1], hi[2]]), dirn[None, :], D, lo, hi)[0]
                    fw = ctr - Cc; fw[2] = 0; fw /= np.linalg.norm(fw); yaw0 = math.atan2(fw[1], fw[0]); offs = np.radians(np.linspace(-h / 2, h / 2, 160))
                    t = np.arange(D, D + float(np.linalg.norm(hi[:2] - lo[:2])) + 32.0, 32.0); rows = {}                  # 32 m steps: 1 px is >= 13 m at 30 km
                    for k_ in (0, lod):
                        Xs = Cc[0] + t[None, :] * np.cos(yaw0 + offs)[:, None]; Ys = Cc[1] + t[None, :] * np.sin(yaw0 + offs)[:, None]
                        ii = ((Xs + K.FAR) / CF).astype(int); jj = ((Ys + K.FAR) / CF).astype(int); valid = (ii >= 0) & (ii < S[0].n) & (jj >= 0) & (jj < S[0].n)
                        zz = np.full(Xs.shape, np.nan); zz[valid] = S[k_].z[jj[valid], ii[valid]]; elv = np.where(np.isfinite(zz), np.arctan2(zz - Cc[2], t[None, :]), -9.0).max(1)
                        rows[k_] = np.where(elv > -9, f * np.tan(elv) / np.cos(offs), np.nan)
                    dr = np.abs(rows[lod] - rows[0]); dr = dr[np.isfinite(dr)]
                    if len(dr) and dr.max() > sky['px']:
                        sky = {'px': round(float(dr.max()), 3), 'chunk': n, 'cameraB': Cc.round(0).tolist()}
            px = max(worst['px'], sky['px'])
            out['configs'].append({'hfovDeg': h, 'widthPx': w, 'heightPx': hpx, 'scale': round(sc, 4), 'lod': lod, 'thresholdM': round(T), 'evaluatedAt': '%.2f x threshold' % fac,
                                   'distanceM': round(D), 'projected': worst, 'skyline': sky, 'maxPx': px, 'pass': px <= 1.0,
                                   'pushOutTo_m': None if px <= 1.0 else round(D * px / fac)})
            print('hfov %2d %4dpx LOD%d %6.0f m (%.2fx) proj %.3f px  sky %.3f px  %s' % (h, w, lod, D, fac, worst['px'], sky['px'], 'PASS' if px <= 1 else 'PUSH'), flush=True)
out['ok'] = all(c['pass'] for c in out['configs']); out['beforeThreshold'] = 'closer than the threshold the chunk shows LOD0 (and the pad / walking / approach views are LOD0): 0 px by the rule'
json.dump(out, open(REP, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('W03P1_SWITCH', 'OK' if out['ok'] else 'PUSH-OUT NEEDED', flush=True)
sys.exit(0 if out['ok'] else 1)
