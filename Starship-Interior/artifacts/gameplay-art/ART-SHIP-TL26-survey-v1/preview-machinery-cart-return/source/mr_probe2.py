# TL26 loaded-cart route study (Claude): probe 2: the module's own hooks and the bay keeper pins (profile in Y-Z), the bay pieces, scipy availability.
# Usage: python -B mr_probe2.py <candidate-machinery-handover-b dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
BASE = sys.argv[1]; j = os.path.join; S = K.Pieces(j(BASE, 'data', 'pieces.npz')); PL = K.jl(j(BASE, 'data', 'placements.json'))
r1 = lambda v: [round(float(q), 2) for q in v]
try:
    import scipy; print('scipy', scipy.__version__)
except Exception as e: print('no scipy', e)
IC = 'SM_TL26_Interior_Crew'
print('-- Interior_Crew mq_* pieces')
for pc in sorted(set(S.piece[(S.part == IC)])):
    if not pc.startswith('mq_'): continue
    m = (S.part == IC) & (S.piece == pc); P = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(m)]); print(pc, int(m.sum()), r1(P.min(0)), r1(P.max(0)), sorted(set(S.zone[m])))
print('-- hook L faces')
for f in np.flatnonzero(S.part == 'SM_TL26_ServiceHookL'):
    P = S.pts[S.off[f]:S.off[f + 1]]
    if S.piece[f] == 'mq_h_plate' and np.ptp(P[:, 0]) < 0.01: print(S.piece[f], 'x', round(float(P[0, 0]), 2), [(round(float(a), 2), round(float(b), 2)) for a, b in P[:, 1:]])
print('zones hook', {pc: sorted(set(S.zone[(S.part == 'SM_TL26_ServiceHookL') & (S.piece == pc)])) for pc in set(S.piece[S.part == 'SM_TL26_ServiceHookL'])})
print('zones module', {pc: sorted(set(S.zone[(S.part == 'SM_TL26_ServiceModule') & (S.piece == pc)])) for pc in sorted(set(S.piece[S.part == 'SM_TL26_ServiceModule']))})
print('zones all', sorted(set(S.zone)))
for m in PL['mechanisms']:
    if m['id'].startswith('service_hook_l') or m['id'] == 'service_module': print(json.dumps(m, ensure_ascii=False)[:1500])
print('released L', PL['states']['released']['SM_TL26_ServiceHookL'])
