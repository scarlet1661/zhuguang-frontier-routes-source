# ART-WORLD-03 P1 terrain r2 (Claude): the far terrain's largest LOD switch jump, measured at one fixed place in every viewing setup
# (MAIN279; read-only, report outside the frozen packages). For LOD1 and LOD2 separately:
#   projected  the place: the 8 m raster point whose height change gives the largest projected pixel shift at the reference setup
#              (1920 px / 52 deg, camera 1.0 x threshold from the chunk box; 40 worst candidates per chunk, 144 camera directions,
#              9 image positions); then that same point in 42 / 52 / 76 deg x 720p / 1080p at 1.0 x and 1.10 x the scaled threshold
#   skyline    the place: the terrain silhouette point with the largest LOD0 -> LODn row shift seen by level cameras at the top terrain
#              height, threshold distance from the box, 16 bearings, 160 columns (reference setup); then the same bearing and the
#              same silhouette point in every setup, the point at the image centre and at either edge
#   rule       <= 1 px: the candidate threshold stands; above: the threshold is pushed out by the pixel ratio (shift ~ 1 / distance),
#              or the higher LOD is kept. Pixel shift and threshold both scale per MAIN277 (width / 1920, tan 26 / tan(hfov / 2)).
# Usage: python w03p1_far_jump.py --fbx DIR --p0 STAGING_P0 --contract MAIN277.json --report OUT.json
import sys, os, json, math, argparse
import numpy as np
HERE = os.path.dirname(os.path.realpath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import w03p1_projection as PJ
ap = argparse.ArgumentParser()
for a in ('fbx', 'p0', 'contract', 'report'):
    ap.add_argument('--' + a, required=True)
A = ap.parse_args(); P0 = os.path.realpath(A.p0); REP = os.path.join(os.path.realpath(os.path.dirname(os.path.abspath(A.report))), os.path.basename(A.report))
for d in (P0, os.path.join(os.path.dirname(P0), 'prep-p1'), os.path.join(os.path.dirname(P0), 'staging-p1-material-sample')):
    if os.path.normcase(os.path.commonpath([os.path.realpath(d), REP])) == os.path.normcase(os.path.realpath(d)):
        raise SystemExit('the report must be written outside %s' % d)
sys.path.insert(0, os.path.join(P0, 'source'))
import w03_kit as K, w03_verify as VF, fbx_raw as FR
FL = json.load(open(A.contract, encoding='utf-8'))['decisions']['farLod']; BASE = {s['lod']: s['referenceMinDistanceM'] for s in FL['switches']}; HYS, CF = 1.10, 8.0
SETUPS = [(h, w) for h in (42.0, 52.0, 76.0) for w in (1280, 1920)]; FAR_U = ['SM_W03_Far_S', 'SM_W03_Far_E', 'SM_W03_Far_N', 'SM_W03_Far_W']
ue = lambda p: [round(100 * p[1]), round(100 * p[0]), round(100 * p[2])]                       # B frame metres -> UE cm


def load(n, lod):
    m = FR.model_mesh(os.path.join(A.fbx, '%s_LOD%d.fbx' % (n, lod)), n); raw = np.array(m['vertices']); F = np.array(m['polygons'])
    return {'rec': {'unit': n, 'group': 'farTerrain', 'slots': ['t']}, 'V': np.c_[-raw[:, 1], raw[:, 0], raw[:, 2]], 'F': F, 'S': np.zeros(len(F), int)}


CH = {}
for n in FAR_U:
    U = {k: load(n, k) for k in (0, 1, 2)}; S = {k: VF.Surface({n: U[k]}, half=K.FAR, cell=CF, groups=('farTerrain',)) for k in (0, 1, 2)}
    allV = np.vstack([U[k]['V'] for k in (0, 1, 2)]); c = (np.arange(S[0].n) + 0.5) * CF - K.FAR; X, Y = np.meshgrid(c, c)
    CH[n] = {'S': S, 'lo': allV.min(0), 'hi': allV.max(0), 'X': X, 'Y': Y}


def area(P):
    """which formula feature a plan point is on: the 石脊 crest line y_c(x) of w03_kit.Ground.shiji, the far range beyond 4.3 km"""
    x, y = float(P[0]), float(P[1]); yc = 1250.0 + 140.0 * math.sin((x + 300.0) / 900.0) + 50.0 * math.sin(x / 310.0 + 0.7)
    if math.hypot(x, y) > 4300.0:
        return 'far range (mountains beyond 4.3 km)'
    if abs(x) < 3000.0 and -320.0 < y - yc < 0:
        return 'shiji south scarp (%.0f m south of the crest line)' % (yc - y)
    if abs(x) < 3000.0 and 0 <= y - yc < 760.0:
        return 'shiji north dip (%.0f m north of the crest line)' % (y - yc)
    return 'natural far ground'


def zray(S, C, ang, t):
    X = C[0] + t * math.cos(ang); Y = C[1] + t * math.sin(ang); i = ((X + K.FAR) / CF).astype(int); j = ((Y + K.FAR) / CF).astype(int)
    ok = (i >= 0) & (i < S.n) & (j >= 0) & (j < S.n); z = np.full(len(t), np.nan); z[ok] = S.z[j[ok], i[ok]]; return z


def sky_camera(ch, bearing, D):
    lo, hi = ch['lo'], ch['hi']; ctr = 0.5 * (lo + hi); d = np.array([math.cos(bearing), math.sin(bearing), 0.0])
    C = PJ.cam_from(np.array([ctr[0], ctr[1], hi[2]]), d[None, :], D, lo, hi)[0]; fw = math.atan2(ctr[1] - C[1], ctr[0] - C[0]); return C, fw


def sky_rows(ch, lod, C, ang, D):
    t = np.arange(D, D + float(np.linalg.norm(ch['hi'][:2] - ch['lo'][:2])) + 16.0, 16.0); out = {}
    for k in (0, lod):
        z = zray(ch['S'][k], C, ang, t); el = np.where(np.isfinite(z), np.arctan2(z - C[2], t), -9.0); i = int(np.argmax(el)); out[k] = (float(el[i]), float(t[i]))
    return out


out = {'rule': {'base': BASE, 'hysteresis': HYS, 'reference': [1920, 52.0], 'scaling': FL['scaling'], 'distance': FL['distanceMeasure']}, 'lods': {}}
for lod in (1, 2):
    T0 = BASE[lod]; fR = PJ.focal(52.0, 1920); best = None
    for n, ch in CH.items():                                         # projected: the place, at the reference setup
        S, lo, hi = ch['S'], ch['lo'], ch['hi']; dz = S[lod].z - S[0].z; ok = np.isfinite(dz) & (np.abs(dz) > 1e-3)
        Q = np.c_[ch['X'][ok], ch['Y'][ok], S[0].z[ok]]; DZ = dz[ok]
        hq = np.minimum.reduce([Q[:, 0] - lo[0], hi[0] - Q[:, 0], Q[:, 1] - lo[1], hi[1] - Q[:, 1], hi[2] - Q[:, 2]]); imp = np.abs(DZ) / (T0 + np.maximum(hq, 0))
        for k in np.argsort(-imp)[:40]:
            px, Cc, pos, _ = PJ.worst_shot(Q[k], DZ[k], T0, lo, hi, 52.0, 1920)
            if best is None or px > best['px']:
                best = {'px': px, 'chunk': n, 'Q': Q[k], 'dz': float(DZ[k])}
    sbest = None
    for n, ch in CH.items():                                         # skyline: the place, at the reference setup
        for bearing in np.radians(np.arange(0, 360, 22.5)):
            C, fw = sky_camera(ch, bearing, T0)
            for off in np.radians(np.linspace(-26, 26, 160)):
                r = sky_rows(ch, lod, C, fw + off, T0); sh = fR * abs(math.tan(r[lod][0]) - math.tan(r[0][0])) / math.cos(off)
                if sbest is None or sh > sbest['px']:
                    pt = C[:2] + r[lod][1] * np.array([math.cos(fw + off), math.sin(fw + off)]); sbest = {'px': sh, 'chunk': n, 'bearing': float(bearing), 'P': pt}
    ch = CH[best['chunk']]; rows = []
    for h, w in SETUPS:
        sc = PJ.scale(h, w); T = T0 * sc; f = PJ.focal(h, w)
        for fac in (1.0, HYS):
            D = T * fac; px, Cc, pos, Lf = PJ.worst_shot(best['Q'], best['dz'], D, ch['lo'], ch['hi'], h, w)
            chs = CH[sbest['chunk']]; C, fw = sky_camera(chs, sbest['bearing'], D); ang = math.atan2(sbest['P'][1] - C[1], sbest['P'][0] - C[0]); r = sky_rows(chs, lod, C, ang, D)
            dt = abs(math.tan(r[lod][0]) - math.tan(r[0][0])); edge = math.radians(0.98 * h / 2); sky = max(f * dt, f * dt / math.cos(edge))
            worst = max(px, sky)
            rows.append({'hfovDeg': h, 'widthPx': w, 'thresholdM': round(T), 'at': '%.2f x' % fac, 'distanceM': round(D),
                         'projectedPx': round(px, 3), 'projectedCamera': {'B': np.round(Cc, 1).tolist(), 'UEcm': ue(Cc), 'pointImagePx': [round(pos[0]), round(pos[1])], 'lookB': np.round(Lf, 4).tolist()},
                         'skylinePx': round(sky, 3), 'skylineCamera': {'B': np.round(C, 1).tolist(), 'UEcm': ue(C), 'towardB': np.round(sbest['P'], 1).tolist()},
                         'verdict': 'candidate threshold stands' if worst <= 1.0 else 'push to %.0f m or keep the higher LOD' % (T * worst)})
            print('LOD%d %2d deg %4d px %.2fx  proj %.3f  sky %.3f' % (lod, h, w, fac, px, sky), flush=True)
    out['lods']['LOD%d' % lod] = {'projectedPlace': {'chunk': best['chunk'], 'pointB': np.round(best['Q'], 1).tolist(), 'pointUEcm': ue(best['Q']), 'dzM': round(best['dz'], 3), 'area': area(best['Q'])},
                                  'skylinePlace': {'chunk': sbest['chunk'], 'silhouetteB': np.round(sbest['P'], 1).tolist(), 'area': area(sbest['P']), 'bearingDeg': round(math.degrees(sbest['bearing']), 1)},
                                  'setups': rows, 'allWithin1px': all(max(r_['projectedPx'], r_['skylinePx']) <= 1.0 for r_ in rows)}
json.dump(out, open(REP, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('W03P1_FAR_JUMP', 'OK' if all(v['allWithin1px'] for v in out['lods'].values()) else 'PUSH', flush=True)
