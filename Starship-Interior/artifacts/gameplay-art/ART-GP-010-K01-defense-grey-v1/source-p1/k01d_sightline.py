# ART-GP-010-P0 (Claude): own-ship sightline hint from the ready trunnion axis of each site (mounting plane + 100 cm). For every 2 deg of
# azimuth (0 = nose, +90 = starboard, UE yaw sense) the highest elevation of current-import geometry beyond 90 cm horizontal radius
# (triangle vertices and every edge split in 16). A HINT for comparing T1 and T2 only - not a firing arc, no line-of-fire or safety rule.
# Usage: python k01d_sightline.py <source dir> <work dir>
import sys, os, json, math
import numpy as np
SRC, WORK = sys.argv[1:3]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k01d_design as D
SITES = json.load(open(os.path.join(WORK, 'data', 'sites.json'), encoding='utf-8'))
Z = np.load(os.path.join(WORK, 'data', 'ship-current-B.npz')); T = Z['tris'].astype(np.float64) * np.array([1.0, -1.0, 1.0])      # back to UE
OBJ, NAMES = Z['obj'], Z['names']
k = np.linspace(0, 1, 17)[:-1]
pts, own = [], []
for a, b in ((0, 1), (1, 2), (2, 0)):
    seg = T[:, a][:, None] + (T[:, b] - T[:, a])[:, None] * k[None, :, None]
    pts.append(seg.reshape(-1, 3)); own.append(np.repeat(OBJ, len(k)))
P_, O_ = np.vstack(pts), np.concatenate(own)
out = {'schema': 'k01def-sightline-hint/1', 'status': 'hint only: highest own-ship elevation seen from the ready trunnion axis; NOT a firing arc', 'binDeg': 2,
       'excludedRadiusCm': 90.0, 'sampling': 'triangle vertices + 16 points per edge of all current-import triangles', 'sites': {}}
for key, s in SITES.items():
    o = np.array(s['originUeCm']); piv = o + [0, 0, D.P['hingeZ'] + D.P['armL']]
    d = P_ - piv; rho = np.hypot(d[:, 0], d[:, 1]); m = rho > 90.0
    az = (np.degrees(np.arctan2(d[m, 1], d[m, 0])) + 360.0) % 360.0; el = np.degrees(np.arctan2(d[m, 2], rho[m])); ob = O_[m]
    b = np.floor(az / 2).astype(int) % 180; best = np.full(180, -90.0); who = np.full(180, -1)
    order = np.argsort(el)
    best[b[order]] = el[order]; who[b[order]] = ob[order]                     # last write per bin = highest elevation
    i = int(np.argmax(best))
    out['sites'][key] = {'pivotUeCm': piv.round(3).tolist(), 'maxMaskDeg': round(float(best[i]), 3), 'atAzimuthDeg': [2 * i, 2 * i + 2], 'object': str(NAMES[who[i]]),
                         'binsDeg': best.round(3).tolist(), 'binObjects': [str(NAMES[w]) if w >= 0 else None for w in who],
                         'binsAboveMinusFiveDeg': int((best > -5.0).sum()), 'gp007ReferenceMaxMaskDeg': s['axes']['gp007MaxMaskDeg']}
json.dump(out, open(os.path.join(WORK, 'data', 'sightline.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('K01D_SIGHTLINE_OK', {k_: (v['maxMaskDeg'], v['atAzimuthDeg'], v['object']) for k_, v in out['sites'].items()}, flush=True)
