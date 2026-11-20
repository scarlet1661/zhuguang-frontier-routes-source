# MAIN702 (Claude): extra values with the same two-level method as m1_heel.py (its definitions are reused verbatim): the east-side crossings of
# the heel clearance (0 and 5 cm) and the clearance at the edges of the W1 / E1 zones. Usage: python m1b_extra.py <m1_heel.py> <MAIN701 src> <out json>
import sys, json, math
import numpy as np
M1, SRC, OUT = sys.argv[1:4]; sys.argv = [M1, SRC, OUT]
exec(open(M1, encoding='utf-8').read().split('out = {')[0])
rows = np.array([[th, d_at(th)[0]] for th in np.arange(-82.0, -70.0 + 1e-9, 0.005)])
def crossing(rows, level):
    th, d = rows[:, 0], rows[:, 1]; idx = np.where((d[:-1] - level) * (d[1:] - level) <= 0)[0]
    return [round(float(th[i] + (level - d[i]) * (th[i + 1] - th[i]) / (d[i + 1] - d[i])), 4) for i in idx if d[i + 1] != d[i]]
bE = H2 * math.sqrt(2) + RMAX * math.radians(0.005) / 2
ex = {'eastSide': {'scanDeg': [-82.0, -70.0], 'cross_0_deg': crossing(rows, 0.0), 'cross_5cm_deg': crossing(rows, 0.05), 'cross_5cm_plus_bound_deg': crossing(rows, 0.05 + bE), 'boundM': round(bE, 5)},
      'zoneEdges': {}}
for th in (-123.438, -121.6, -115.7, -110.699, -109.646, -106.528, -105.5, -99.364, -99.31, -94.45, -93.46):
    d, p, b = d_at(th); ex['zoneEdges']['%.3f' % th] = {'dM': round(d, 5), 'boomPoint': p.round(4).tolist(), 'beamPoint': np.clip(p, LO, HI).round(4).tolist()}
json.dump(ex, open(OUT, 'w'), indent=1); print('EXTRA_OK', json.dumps(ex))
