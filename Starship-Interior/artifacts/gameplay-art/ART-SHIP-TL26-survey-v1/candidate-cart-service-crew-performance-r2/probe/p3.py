# probe: per-frame gaps of one hand to the nearest pieces, hands apart, wrist and tip positions
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
np.set_printoptions(precision=1, suppress=True, linewidth=220)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'source'))
from cp_core import *
from cp_grips import setup
art = os.path.abspath(sys.argv[1]); out, rig, sc, HS = setup(art, 'fix'); Z = np.load(os.path.join(out, 'work', sys.argv[5] if len(sys.argv) > 5 else 'perf_fix.npz')); HT = {'l': Z['HL'], 'r': Z['HR']}; MECH = Z['MECH']; DM = Z['DM']
k = sys.argv[2]; a, b = int(sys.argv[3]), int(sys.argv[4]); o = 'l' if k == 'r' else 'r'
for p in range(a, b + 1):
    m = int(MECH[p]); P, reg, _ = HS[k]; Pw = hp(HT[k][p], P); idx = sc.near(m, Pw.min(0) - 2, Pw.max(0) + 2); D = sc.sd(Pw, m, idx); order = np.argsort(D.min(0))[:4]
    Po = hp(HT[o][p], HS[o][0][::5]); ha = float(np.sqrt(((Pw[::5, None] - Po[None]) ** 2).sum(-1)).min())
    v = np.linalg.norm(hp(HT[k][p], rig.H['hand_' + k]) - hp(HT[k][p - 1], rig.H['hand_' + k])) * 30 if p else 0
    print(p, 'm', m, 'lid', sc.STATE[m]['lid'], 'wrist', hp(HT[k][p], rig.H['hand_' + k]), 'tip', hp(HT[k][p], rig.TL['hand_' + k]), 'v', round(v), 'apart', round(ha, 2), [(sc.name(idx[j]).split('/')[1], round(float(D[:, j].min()), 2), str(reg[int(np.argmin(D[:, j]))])) for j in order])
