# ART-WORLD-03 P1 terrain trial (Claude): where the far LOD error peaks are, read-only (writes only to --out, outside the frozen
# packages). LOD1 / LOD2 against LOD0 (= the P0 far chunks) on the 8 m plan raster of w03p1_trialcheck.py heightVsLod0:
#   - every raster cell above the far budget (2 / 8 m) with its LOD0 / LODn heights        -> far-peaks-points-LOD<N>.csv.gz
#   - 8-connected clusters of those cells: size, peak error and position, chunk, the feature at the peak (石脊 south-scarp terrace
#     level and riser / tread, north dip, far range, crater, sector border), distance and pixel error from the pad eye and the P0
#     keyframe cameras (1920 px over 76 deg), and whether the peak is visible / on the skyline from each   -> far-peaks.json
#   - skyline profiles from those viewpoints (3600 azimuths; near LOD0 + far LOD0 / LODn): the largest LODn - LOD0 shift in px
# Nothing here is a switch distance or a screen-error contract; those come from Codex.
# Usage: python w03p1_far_peaks.py --fbx DIR --prep PREP --p0 STAGING_P0 --root 游戏 --out DIR
import sys, os, json, math, argparse, gzip
import numpy as np
ap = argparse.ArgumentParser()
for a in ('fbx', 'prep', 'p0', 'root', 'out'):
    ap.add_argument('--' + a, required=True)
A = ap.parse_args(); PREP, P0 = os.path.realpath(A.prep), os.path.realpath(A.p0); OUT = os.path.realpath(A.out)
for d in (PREP, P0, os.path.join(os.path.dirname(P0), 'staging-p1-material-sample')):
    if os.path.normcase(os.path.commonpath([os.path.realpath(d), OUT])) == os.path.normcase(os.path.realpath(d)):
        raise SystemExit('--out must be outside %s' % d)
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(P0, 'source')); sys.dont_write_bytecode = True
import w03_kit as K, w03_verify as VF, fbx_raw as FR
CFG = json.load(open(os.path.join(PREP, 'config', 'p1_params.json'), encoding='utf-8')); KF = json.load(open(os.path.join(P0, 'data', 'keyframes.json'), encoding='utf-8'))
PXR = CFG['screen']['widthPx'] / math.radians(CFG['screen']['hfovDeg'])        # px per radian (the prep's 1-pixel rule)
BUDGET = {1: CFG['heightErrorBudgetM']['far'][1], 2: CFG['heightErrorBudgetM']['far'][2]}; CF, CN = 8.0, 2.0
NEAR_U = ['SM_W03_Near_SW', 'SM_W03_Near_SE', 'SM_W03_Near_NW', 'SM_W03_Near_NE']; FAR_U = ['SM_W03_Far_S', 'SM_W03_Far_E', 'SM_W03_Far_N', 'SM_W03_Far_W']


def load(units, lod):
    U = {}
    for n in units:
        m = FR.model_mesh(os.path.join(A.fbx, '%s_LOD%d.fbx' % (n, lod)), n); raw = np.array(m['vertices']); F = np.array(m['polygons'])
        U[n] = {'rec': {'unit': n, 'group': 'nearTerrain' if 'Near' in n else 'farTerrain', 'slots': ['terrain']}, 'V': np.c_[-raw[:, 1], raw[:, 0], raw[:, 2]],
                'F': F, 'S': np.zeros(len(F), int)}
    return U


SF = {k: VF.Surface(load(FAR_U, k), half=K.FAR, cell=CF, groups=('farTerrain',)) for k in (0, 1, 2)}
SN0 = VF.Surface(load(NEAR_U, 0), half=K.NEAR, cell=CN, groups=('nearTerrain',))
nf = SF[0].n; cf = (np.arange(nf) + 0.5) * CF - K.FAR; XF, YF = np.meshgrid(cf, cf); FARM = (np.abs(XF) > K.NEAR + 8) | (np.abs(YF) > K.NEAR + 8)


def zat(X, Y, lod):
    """terrain height at plan points: near LOD0 inside the near square, far LOD<lod> outside (nearest raster cell)"""
    X, Y = np.asarray(X, float), np.asarray(Y, float); z = np.full(X.shape, np.nan)
    nr = (np.abs(X) < K.NEAR) & (np.abs(Y) < K.NEAR)
    i = ((X + K.NEAR) / CN).astype(int); j = ((Y + K.NEAR) / CN).astype(int); ok = nr & (i >= 0) & (i < SN0.n) & (j >= 0) & (j < SN0.n)
    z[ok] = SN0.z[j[ok], i[ok]]
    i = ((X + K.FAR) / CF).astype(int); j = ((Y + K.FAR) / CF).astype(int); ok = ~nr & (i >= 0) & (i < nf) & (j >= 0) & (j < nf)
    z[ok] = SF[lod].z[j[ok], i[ok]]
    return z


def label(mask):
    """8-connected cluster labels (min flat index of each cluster) by min propagation over the mask's bounding box"""
    out = np.full(mask.shape, -1, np.int64)
    if not mask.any():
        return out
    js, is_ = np.nonzero(mask); j0, j1, i0, i1 = js.min(), js.max() + 1, is_.min(), is_.max() + 1; m = mask[j0:j1, i0:i1]
    big = np.iinfo(np.int64).max; L = np.where(m, np.arange(m.size).reshape(m.shape), big)
    while True:
        P = np.pad(L, 1, constant_values=big); N = L.copy()
        for dj in (0, 1, 2):
            for di in (0, 1, 2):
                N = np.minimum(N, P[dj:dj + L.shape[0], di:di + L.shape[1]])
        N = np.where(m, N, big)
        if np.array_equal(N, L):
            break
        L = N
    out[j0:j1, i0:i1] = np.where(m, L, -1); return out


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0); return t * t * (3 - 2 * t)


def feature(x, y):
    """what the formula has at (x, y); the 石脊 terms repeat w03_kit.Ground.shiji (terraces of 32 m on the south scarp)"""
    yc = 1250.0 + 140.0 * math.sin((x + 300.0) / 900.0) + 50.0 * math.sin(x / 310.0 + 0.7)
    Hc = (150.0 + 40.0 * math.sin(x / 430.0 + 1.0) + 22.0 * math.sin(x / 170.0 + 2.1)) * (1 - smooth(1900, 3000, abs(x))); s = y - yc
    prof = smooth(-320, -12, s) if s < 0 else 1 - smooth(12, 760, s); H = Hc * prof; tags = {}
    if H > 5.0:
        if s < 0:
            t = H / 32.0; fr = t - math.floor(t)
            tags['shiji'] = {'part': 'south scarp', 'terraceLevel': int(math.floor(t)) + (1 if fr >= 0.55 else 0), 'onRiser': bool(fr >= 0.55),
                             'riserTopM': round(32.0 * (math.floor(t) + 1), 1) if fr >= 0.55 else None, 'distanceToCrestLineM': round(-s, 1), 'ridgeHeightM': round(float(Hc), 1)}
        else:
            tags['shiji'] = {'part': 'north dip', 'distancePastCrestLineM': round(s, 1), 'ridgeHeightM': round(float(Hc), 1)}
    r = math.hypot(x, y)
    if r > 4300.0:
        tags['farRange'] = {'weight': round(float(smooth(4300, 6400, r)), 2)}
    for cx, cy, R in K.CRATERS_FAR + K.CRATERS_NEAR:
        if math.hypot(x - cx, y - cy) < 1.3 * R:
            tags['crater'] = {'centreB': [cx, cy], 'radiusM': R}
    db = abs(abs(x) - abs(y)) / math.sqrt(2)
    if db < 40.0:
        tags['sectorBorder'] = {'distanceM': round(db, 1)}
    return tags or {'naturalFar': True}


def chunk(x, y):
    a = math.degrees(math.atan2(y, x)) % 360
    return 'SM_W03_Far_E' if (a >= 315 or a < 45) else 'SM_W03_Far_N' if a < 135 else 'SM_W03_Far_W' if a < 225 else 'SM_W03_Far_S'


VIEWS = {'padEye': [0.0, 0.0, K.GG + 1.7]}
VIEWS.update({f['id']: list(map(float, f['cameraB'])) for f in KF['keyframes']})


def sight(C, Q, lod):
    """visibility and skyline status of terrain point Q from camera C on the LOD0 near + far LOD<lod> surface"""
    d = math.hypot(Q[0] - C[0], Q[1] - C[1]); u = np.array([Q[0] - C[0], Q[1] - C[1]]) / d; aq = math.atan2(Q[2] - C[2], d)
    t = np.arange(8.0, d - 8.0, 8.0); za = zat(C[0] + t * u[0], C[1] + t * u[1], lod); ab = np.nanmax(np.arctan2(za - C[2], t)) if len(t) else -9
    t2 = np.arange(d + 8.0, 12000.0, 8.0); zb = zat(C[0] + t2 * u[0], C[1] + t2 * u[1], lod); bb = np.nanmax(np.arctan2(zb - C[2], t2)) if np.isfinite(zb).any() else -9
    return d, aq, bool(aq >= ab - 1e-4), bool(aq >= ab - 1e-4 and aq >= bb - 1e-4)


def skyline(C, lod):
    az = np.radians(np.arange(3600) / 10.0); t = np.arange(8.0, 12000.0, 8.0); best = np.full(len(az), -9.0); dist = np.zeros(len(az))
    for k in range(0, len(az), 360):
        a = az[k:k + 360, None]; X = C[0] + t[None, :] * np.cos(a); Y = C[1] + t[None, :] * np.sin(a); z = zat(X, Y, lod)
        el = np.where(np.isfinite(z), np.arctan2(z - C[2], t[None, :]), -9.0); best[k:k + 360] = el.max(1); dist[k:k + 360] = t[el.argmax(1)]
    return best, dist


out = {'note': 'far error peaks of a trial LOD set (LOD0 = the P0 far chunks); information for the screen-error / switch-distance contract',
       'rasterCellM': CF, 'pxPerRadian': round(PXR, 1), 'budgetM': BUDGET, 'viewpointsB': VIEWS, 'lods': {}}
sky0 = {v: skyline(C, 0) for v, C in VIEWS.items()}
for lod in (1, 2):
    d = np.abs(SF[lod].z - SF[0].z); over = FARM & np.isfinite(d) & (d > BUDGET[lod]); lab = label(over); ids = np.unique(lab[over])
    rows = np.c_[XF[over], YF[over], SF[0].z[over], SF[lod].z[over], d[over], lab[over]]
    with gzip.open(os.path.join(OUT, 'far-peaks-points-LOD%d.csv.gz' % lod), 'wt', encoding='utf-8', newline='\n') as fh:
        fh.write('x_m,y_m,z_lod0_m,z_lod%d_m,err_m,cluster\n' % lod)
        for r in rows[np.argsort(-rows[:, 4])]:
            fh.write('%.1f,%.1f,%.3f,%.3f,%.3f,%d\n' % tuple(r))
    clusters = []
    flat_lab = lab[over]; flat_d = d[over]; fx, fy = XF[over], YF[over]
    order = np.argsort(flat_lab, kind='stable'); fl = flat_lab[order]; starts = np.r_[0, np.nonzero(np.diff(fl))[0] + 1]; ends = np.r_[starts[1:], len(fl)]
    for s0, s1 in zip(starts, ends):
        idx = order[s0:s1]; k = idx[np.argmax(flat_d[idx])]; x, y = float(fx[k]), float(fy[k])
        jj, ii = int((y + K.FAR) / CF), int((x + K.FAR) / CF); Q = [x, y, float(SF[0].z[jj, ii])]
        views = {}
        for v, C in VIEWS.items():
            dist, aq, vis, sky = sight(C, Q, 0); views[v] = {'distanceM': round(dist), 'pxErrorIfShown': round(float(flat_d[k]) * math.cos(aq) / dist * PXR, 2), 'visible': vis, 'onSkyline': sky}
        clusters.append({'cluster': int(fl[s0]), 'cells': int(s1 - s0), 'areaM2': round(float(s1 - s0) * CF * CF), 'peakErrM': round(float(flat_d[k]), 3),
                         'peakB': [x, y], 'zLod0M': round(Q[2], 2), 'zLodM': round(float(SF[lod].z[jj, ii]), 2), 'chunk': chunk(x, y), 'feature': feature(x, y), 'fromViews': views})
    clusters.sort(key=lambda c: -c['peakErrM'])
    byf = {}
    for c in clusters:
        key = 'shiji ' + c['feature']['shiji']['part'] if 'shiji' in c['feature'] else 'farRange' if 'farRange' in c['feature'] else 'crater' if 'crater' in c['feature'] else 'other'
        b = byf.setdefault(key, {'clusters': 0, 'cells': 0, 'maxErrM': 0.0}); b['clusters'] += 1; b['cells'] += c['cells']; b['maxErrM'] = max(b['maxErrM'], c['peakErrM'])
    risers = [c for c in clusters if c['feature'].get('shiji', {}).get('onRiser')]
    sky = {}
    for v, C in VIEWS.items():
        bl, dl = skyline(C, lod); b0, d0 = sky0[v]; dpx = (bl - b0) * PXR; k = int(np.argmax(np.abs(dpx))); az = k / 10.0
        sky[v] = {'maxShiftPx': round(float(dpx[k]), 2), 'atAzimuthDeg': az, 'skylineDistanceM': float(d0[k]), 'skylinePointB': [round(C[0] + d0[k] * math.cos(math.radians(az)), 1), round(C[1] + d0[k] * math.sin(math.radians(az)), 1)],
                  'azimuthsOver1px': int((np.abs(dpx) > 1).sum()), 'azimuthsOver0p5px': int((np.abs(dpx) > 0.5).sum()), 'of': 3600}
    out['lods']['LOD%d' % lod] = {'cellsOverBudget': int(over.sum()), 'areaOverBudgetKm2': round(float(over.sum()) * CF * CF / 1e6, 3), 'clusters': len(clusters),
                                  'byFeature': byf, 'shijiRiserClusters': len(risers), 'top': clusters[:40], 'skylineShift': sky,
                                  'pointsFile': 'far-peaks-points-LOD%d.csv.gz' % lod}
    print('LOD%d' % lod, 'cells', int(over.sum()), 'clusters', len(clusters), 'byFeature', json.dumps(byf, ensure_ascii=False), 'sky', {v: s['maxShiftPx'] for v, s in sky.items()}, flush=True)
json.dump(out, open(os.path.join(OUT, 'far-peaks.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('W03P1_FAR_PEAKS', OUT, flush=True)
