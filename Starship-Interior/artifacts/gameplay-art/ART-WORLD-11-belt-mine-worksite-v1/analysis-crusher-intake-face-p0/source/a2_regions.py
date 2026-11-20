# MAIN703 (Claude): visible regions of the crusher parts nearest the cut face, in the berth-wide frame: pixel bbox, pixel count, site extents,
# native size (px per m at the part), and what covers the rest (first hit along rays to sample points of the part's faces).
# Usage: python a2_regions.py <site.npz> <idmap.npz> <out json>
import sys, json, math
import numpy as np
NPZ, IDM, OUT = sys.argv[1:4]; S = np.load(NPZ); M = np.load(IDM); names = list(M['names']); PID, TID, HP = M['pid'], M['tid'], M['hit']
E, F_, f = M['eye'], M['fwd'], float(M['fpx']); T = S['002'].astype(float); ci = names.index('002')
HUD = np.zeros(PID.shape, bool); HUD[:52, :] = True; HUD[612:695, 412:868] = True
groups = {'body (112-155)': range(112, 156), 'head unit top-north (156-183)': range(156, 184), 'head frame (944-971)': range(944, 972), 'north legs (28-55, 84-111)': list(range(28, 56)) + list(range(84, 112)),
          'north ring beams (412-439, 524-551)': list(range(412, 440)) + list(range(524, 552))}
def outward(ts):
    c = T[list(ts)].reshape(-1, 3).mean(0); out = []
    for t in ts:
        n = np.cross(T[t][1] - T[t][0], T[t][2] - T[t][0]); n /= np.linalg.norm(n) + 1e-12
        out.append(n if n @ (T[t].mean(0) - c) >= 0 else -n)
    return np.array(out)
rep = {}
for g, ts in groups.items():
    ts = list(ts); N = outward(ts)
    for side, cond in (('north (+Y, faces the cut face)', lambda n: n[1] > 0.5), ('east (+X)', lambda n: n[0] > 0.5), ('south (-Y)', lambda n: n[1] < -0.5), ('up', lambda n: n[2] > 0.5)):
        sel = [t for t, n in zip(ts, N) if cond(n)]
        if not sel: continue
        m = (PID == ci) & np.isin(TID, sel) & ~HUD; ys, xs = np.nonzero(m); P = HP[m]
        area = sum(np.linalg.norm(np.cross(T[t][1] - T[t][0], T[t][2] - T[t][0])) / 2 for t in sel); c = T[sel].reshape(-1, 3).mean(0); depth = float((c - E) @ F_)
        e = {'tris': len(sel), 'areaM2': round(area, 1), 'visPx': int(m.sum()), 'pxPerM': round(f / depth, 2), 'depthM': round(depth, 1)}
        if m.any():
            e.update({'bboxPx': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], 'visibleSiteMin': P.min(0).round(2).tolist(), 'visibleSiteMax': P.max(0).round(2).tolist()})
        # first occluder for 25 samples per triangle
        cov = {}
        for t in sel:
            for a in np.linspace(0.1, 0.8, 5):
                for b in np.linspace(0.1, 0.8, 5):
                    if a + b > 0.95: continue
                    p = T[t][0] + (T[t][1] - T[t][0]) * a + (T[t][2] - T[t][0]) * b; d = p - E; z = d @ F_
                    q = np.array([640 + f * d @ M['right'] / z, 360 - f * d @ M['up'] / z]); xi, yi = int(q[0]), int(q[1])
                    if not (0 <= xi < 1280 and 0 <= yi < 720): k = 'out of frame'
                    elif HUD[yi, xi]: k = 'HUD'
                    else:
                        pid = PID[yi, xi]; k = names[pid] if pid >= 0 else 'none'
                        if k == '002': k = 'self (back-facing or own part)' if TID[yi, xi] not in sel else 'visible'
                        elif np.linalg.norm(HP[yi, xi] - p) < 0.3: k = 'visible'
                    cov[k] = cov.get(k, 0) + 1
        e['samplesBy'] = cov; rep['%s / %s' % (g, side)] = e
rep['cutFace004'] = {'minY': float(S['004'].reshape(-1, 3)[:, 1].min()), 'note': 'crusher body reaches y 127.0, head unit 130.0'}
json.dump(rep, open(OUT, 'w'), indent=1)
for k, v in rep.items(): print(k, v)
