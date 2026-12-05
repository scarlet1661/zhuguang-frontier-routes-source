# TL26 machinery handover study (Claude): read-only probe of the formal scene (candidate-machinery-starboard-b pieces) for the real sizes the screening needs.
# Usage: python -B mh_probe.py <pieces.npz> <placements.json>
import sys, json
import numpy as np
sys.dont_write_bytecode = True
D = np.load(sys.argv[1]); PL = json.load(open(sys.argv[2], encoding='utf-8'))
n = D['n']; off = np.r_[0, np.cumsum(n)]; pts = D['pts']; part = D['part'].astype(str); piece = D['piece'].astype(str)
def bb(mask, M=None):
    idx = np.flatnonzero(mask)
    if not len(idx): return None
    P = np.concatenate([pts[off[i]:off[i + 1]] for i in idx])
    if M is not None: M = np.asarray(M, float); P = P @ M[:3, :3].T + M[:3, 3]
    return [[round(float(v), 2) for v in P.min(0)], [round(float(v), 2) for v in P.max(0)]]
MOD, HL, HR = 'SM_TL26_ServiceModule', 'SM_TL26_ServiceHookL', 'SM_TL26_ServiceHookR'
print('states', list(PL['states'])); ST = PL['states']['pulled']
print('module latched', bb(part == MOD), 'pulled', bb(part == MOD, ST[MOD]))
for h in (HL, HR): print(h, 'latched', bb(part == h), 'pulled', bb(part == h, ST[h]))
# volume centroid of the module (closed solids per piece; equal density)
def vol_centroid(mask):
    V = 0.0; C = np.zeros(3)
    for i in np.flatnonzero(mask):
        P = pts[off[i]:off[i + 1]]
        for k in range(1, len(P) - 1):
            v = np.dot(P[0], np.cross(P[k], P[k + 1])) / 6.0; V += v; C += v * (P[0] + P[k] + P[k + 1]) / 4.0
    return V, C / V
tot = 0.0; acc = np.zeros(3)
for pc in sorted(set(piece[part == MOD])):
    V, C = vol_centroid((part == MOD) & (piece == pc)); tot += V; acc += V * C; print('  %-22s vol %9.1f centroid %s bbox %s' % (pc, V, np.round(C, 1).tolist(), bb((part == MOD) & (piece == pc))))
print('module volume cm3', round(tot, 1), 'volume centroid latched', np.round(acc / tot, 2).tolist())
for pc in ('mq_b_rail', 'mq_b_stop_block', 'mq_lip', 'mq_b_keeper_pin', 'mq_b_spigot_supply', 'mq_bay_floor', 'ms_b_lip', 'machine_port', 'machine_starboard', 'machinery_end_wall'):
    print(pc, bb(piece == pc))
for pc in ('mq_m_stop_lug', 'mq_m_tray', 'mq_m_cheek', 'mq_m_handle', 'mq_m_front_bar'): print(pc, 'pulled', bb((part == MOD) & (piece == pc), ST[MOD]))
# what stands in the machinery room and just outside its door
def near(x0, x1, y0, y1, z0, z1, label):
    print(label)
    seen = {}
    for i in range(len(n)):
        P = pts[off[i]:off[i + 1]]; lo, hi = P.min(0), P.max(0)
        if hi[0] > x0 and lo[0] < x1 and hi[1] > y0 and lo[1] < y1 and hi[2] > z0 and lo[2] < z1: seen.setdefault((part[i], piece[i]), []).append(i)
    for (p, pc), idx in sorted(seen.items()): print('  %-28s %-28s %s' % (p, pc, bb(np.isin(np.arange(len(n)), idx))))
near(-402, -194, -440, -100, -5, 240, 'machinery room x -402..-194')
near(-194, -40, -400, -140, 0, 120, 'rest room side of the door x -194..-40, y -400..-140, z 0..120')
