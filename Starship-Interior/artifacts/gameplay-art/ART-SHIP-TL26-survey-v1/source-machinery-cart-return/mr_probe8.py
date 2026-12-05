# TL26 loaded-cart route study (Claude): probe 8: what the operator can see of the fixing: visible pixels of every new piece in the hand / park shots,
# and for B the visible pixels of the far (hook) end of each hold-down arm (polygons in the last 15 % of the arm's length away from the pedal end).
# Usage: python -B mr_probe8.py <work dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from cf_ras import raster
W = sys.argv[1]; j = os.path.join; SH = {s['name']: s for s in json.load(open(j(W, 'mr_shots.json'), encoding='utf-8'))['shots']}; PL = json.load(open(j(W, 'data', 'placements.json'), encoding='utf-8'))
for name in ('hand_a', 'hand_b', 'door_park_a', 'door_park_b'):
    s = SH[name]; tag = s['tags'][0]; xf = {'SM_TL26_DoorMachinery': [[1, 0, 0, 0], [0, 1, 0, -93.0], [0, 0, 1, 0], [0, 0, 0, 1]]}; xf.update(PL['states'][s['xf']])
    r = raster(j(W, 'data', 'pieces_%s.npz' % tag), s['eye'], s['target'], s['hfov'], 1280, 720, xf=xf); FB = r['FB']; fpc = np.asarray(r['piece']); vis = FB[FB >= 0]; cnt = {}
    for pc in sorted(set(p for p in fpc.tolist() if p.startswith('mr_'))):
        cnt[pc] = int(np.isin(vis, np.flatnonzero(fpc == pc)).sum())
    print(name, json.dumps(cnt))
    if tag == 'B':
        P, n, off = np.asarray(r['P']), np.asarray(r['n']), np.asarray(r['off']); print('   P', P.shape, 'polys', len(n), 'FB max', int(FB.max()))
        ids = np.flatnonzero(fpc == 'mr_b_arm'); C = np.array([P[off[i]:off[i] + n[i]].mean(0)[:3] for i in ids]); print('   arm centroid box', C.min(0).round(1).tolist(), C.max(0).round(1).tolist())
        ax = 0; lo, hi = C[:, ax].min(), C[:, ax].max()        # landed on the end-wall dock the arms run along world X: pedal end high x, hook end low x (towards the end wall)
        for nm, m in (('low 15 %% of axis %d' % ax, C[:, ax] <= lo + 0.15 * (hi - lo)), ('high 15 %% of axis %d' % ax, C[:, ax] >= hi - 0.15 * (hi - lo)), ('middle', (C[:, ax] > lo + 0.15 * (hi - lo)) & (C[:, ax] < hi - 0.15 * (hi - lo)))):
            print('   arm', nm, 'polys', int(m.sum()), 'visible px', int(np.isin(vis, ids[m]).sum()))
