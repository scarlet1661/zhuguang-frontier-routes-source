import sys, os, json
import numpy as np
out = sys.argv[1]; Z = np.load(os.path.join(out, 'work', 'perf_fix.npz')); M = json.loads(str(Z['meas'])); HL, HR = Z['HL'], Z['HR']
D = np.load(os.path.join(out, 'work', 'engineer_dump.npz')); NB = [str(b) for b in D['bones']]; S3 = np.array([1., -1, 1]); H = {b: D['restM'][i][:3, 3] * S3 for i, b in enumerate(NB)}
for p in (0, 40, 62, 68, 90, 100, 112, 125, 134, 170, 203):
    m = M[p]; wl = HL[p][:3, :3] @ H['hand_l'] + HL[p][:3, 3]; wr = HR[p][:3, :3] @ H['hand_r'] + HR[p][:3, 3]
    print(p, 'pelvis', np.round(m['pelvis'], 1), 'shL', np.round(m['arm_l']['shoulder'], 1), 'wrL', np.round(wl, 1), 'short', round(m['arm_l']['short'], 1), '| shR', np.round(m['arm_r']['shoulder'], 1), 'wrR', np.round(wr, 1), 'short', round(m['arm_r']['short'], 1))
print('short frames L', [p for p in range(len(M)) if M[p]['arm_l']['short'] > 0][:40]); print('short frames R', [p for p in range(len(M)) if M[p]['arm_r']['short'] > 0][:60])
