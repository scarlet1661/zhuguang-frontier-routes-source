# probe: hand axes over a frame range; effect of rolling a hand about its own axis on the wrist angles (elbow kept)
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
np.set_printoptions(precision=2, suppress=True, linewidth=220)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'source'))
from cp_core import *
from cp_grips import setup
art = os.path.abspath(sys.argv[1]); out, rig, sc, HS = setup(art, 'fix'); Z = np.load(os.path.join(out, 'work', 'perf_fix.npz')); HT = {'l': Z['HL'], 'r': Z['HR']}; M = json.loads(str(Z['meas'])); DM = Z['DM']
k = sys.argv[2]
for p in [int(x) for x in sys.argv[3].split(',')]:
    Mh = HT[k][p]; a, nn, th = rig.HA[k]; Q = Mh[:3, :3]; sh = np.array(M[p]['arm_' + k]['shoulder']); el = np.array(M[p]['arm_' + k]['elbowPos']); wr = hp(Mh, rig.H['hand_' + k])
    print(p, 'axis', Q @ a, 'palm', Q @ nn, 'thumb', Q @ th, 'wrist', wr, 'elbow', el, [round(M[p]['arm_' + k][x], 1) for x in ('ext', 'side', 'pron', 'elbow')], 'elbow speed', round(float(np.linalg.norm(el - np.array(M[p - 1]['arm_' + k]['elbowPos'])) * 30)))
    if len(sys.argv) > 4:
        for r in (-12, -6, 6, 12):
            Qr = Rot(Q @ a, r) @ Q; w = rig.arm(k, sh, M4(Qr, wr - Qr @ rig.H['hand_' + k]), el - sh); print('    roll', r, [round(w[x], 1) for x in ('ext', 'side', 'pron')])
        for r in (-12, -6, 6, 12):
            Qr = Rot(Q @ nn, r) @ Q; w = rig.arm(k, sh, M4(Qr, wr - Qr @ rig.H['hand_' + k]), el - sh); print('    yaw(about palm normal)', r, [round(w[x], 1) for x in ('ext', 'side', 'pron')])
