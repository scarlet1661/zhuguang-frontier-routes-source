# probe: right arm while the plug is turned over and shown: which shoulder displacement / elbow swivel brings pronation and side bend inside the limits, with the forearm clear of the parts
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'source'))
from cp_core import *
from cp_grips import setup
art = os.path.abspath(sys.argv[1]); out, rig, sc, HS = setup(art, 'fix'); Z = np.load(os.path.join(out, 'work', 'perf_fix.npz')); HR = Z['HR']; MECH = Z['MECH']; M = json.loads(str(Z['meas']))
AR = np.linspace(0, 2 * math.pi, 48, endpoint=False)
def best(p, d, k='r', HT=HR):
    sh = np.array(M[p]['arm_' + k]['shoulder']) + np.array(d, float); Mh = HT[p]; wr = hp(Mh, rig.H['hand_' + k]); u = nz(wr - sh); e1 = nz(np.cross(u, [0, 0, 1.0])); e2 = np.cross(u, e1); rows = []
    for a in AR:
        w = rig.arm(k, sh, Mh, math.cos(a) * e1 + math.sin(a) * e2); S = np.concatenate([w['elbow'][None] + np.outer(np.linspace(0.15, 0.85, 5), w['wr'] - w['elbow']), w['sh'][None] + np.outer(np.linspace(0.3, 1.0, 4), w['elbow'] - w['sh'])]); idx = sc.near(int(MECH[p]), S.min(0) - 6, S.max(0) + 6); cl = float(sc.sd(S, int(MECH[p]), idx).min()) if idx else 99.0
        over = max(0, -20 - w['side'], w['side'] - 35) + max(0, -90 - w['pron'], w['pron'] - 85) + max(0, -75 - w['ext'], w['ext'] - 70) + 3 * max(0, 4.6 - cl) + 100 * w['short']
        rows.append((over, round(w['ext'], 1), round(w['side'], 1), round(w['pron'], 1), round(w['bend'], 1), round(cl, 1), [round(float(v), 1) for v in w['elbow']], round(w['reach'], 2)))
    rows.sort(key=lambda r: (r[0], abs(r[2]) + abs(r[3]) * 0.3)); return rows[0]
for p in [int(a) for a in sys.argv[2].split(',')]:
    print('frame', p, 'now', [round(M[p]['arm_r'][x], 1) for x in ('ext', 'side', 'pron', 'elbow')], 'elbow', [round(v, 1) for v in M[p]['arm_r']['elbowPos']], 'sh', [round(v, 1) for v in M[p]['arm_r']['shoulder']], 'wrist', [round(float(v), 1) for v in hp(HR[p], rig.H['hand_r'])])
    for d in ((-6, 0, 0), (-10, 0, 0), (-14, 0, 0), (-10, -6, 0), (-10, 0, -5), (-10, -6, -5), (-14, -6, -5), (-8, -4, -8), (-6, -10, 0), (-6, -14, 0), (-12, -12, 0), (-6, 0, -8), (-14, 0, -8)): print('   d', d, best(p, d))
