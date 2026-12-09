# -*- coding: utf-8 -*-
# TL26 机务舱检修车: 连指手套对真实零件的抓面 (Claude, ZG-TL26-CART-SERVICE-CREW-PERFORMANCE.1)
# Each placement: the rigid mitten of the engineer (no finger bones) laid on the real part; hand-local point g = (cm along the hand, cm toward the palm, cm toward the thumb) on a point of the part.
#   lab: <blender python> -B cp_grips.py <ART-SHIP-TL26-survey-v1 dir> [asbuilt|fix]     gap of the hand to every box near it, for every placement
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cp_core import *
LID, LATCH, PLUG, GRIP = Scene.MOVING
HOLD = 112                                                                               # parent frame held during the service (both hands off the bar, both feet down; parent frames 108..114 are one still pose)
M1 = 32                                                                                  # mechanism frame of the first hand-over (lid 62.4 deg)
def setup(art, variant='fix'):
    out = os.path.join(art, 'candidate-cart-service-crew-performance-r2'); rig = Rig(os.path.join(out, 'work', 'engineer_dump.npz'), 0); sc = Scene(art, HOLD, variant); HS = {}
    for k in 'lr':
        ti = np.flatnonzero((rig.W[:, rig.bi('hand_' + k)][rig.TRI] > 0.5).all(1)); P = tri_samples(rig.V0[rig.TRI[ti]], 0.3); a, nn, th = rig.HA[k]; X = (P - rig.H['hand_' + k]) @ np.stack([a, nn, th], 1)
        reg = np.where(X[:, 2] > 4.45, 'thumb', np.where(X[:, 0] > 14.6, 'tip', np.where(X[:, 0] < 3.0, 'heel', np.where((X[:, 2] > 3.2) & (X[:, 0] > 5.5), 'edge', np.where(X[:, 1] > 0.5, 'palm', np.where(X[:, 1] < -0.5, 'back', 'side')))))); HS[k] = (P, reg, X)
    return out, rig, sc, HS
def hand_M(rig, k, A, N, g, Pw, roll=0.0, pitch=0.0, yaw=0.0):
    # hand bone matrix: hand axis A, palm normal N (world); then turned about the palm normal (yaw), about the hand axis (roll) and about the thumb line (pitch); hand-local point g lies on the world point Pw
    Q = rig.hand_q(k, np.array(A, float), np.array(N, float)); a, nn, th = rig.HA[k]; Q = Rot(Q @ nn, yaw) @ Q; Q = Rot(Q @ a, roll) @ Q; Q = Rot(Q @ th, pitch) @ Q; w = np.array(Pw, float) - Q @ rig.hl(k, g); return M4(Q, w - Q @ rig.H['hand_' + k])
def wp(sc, part, m, p): return hp(sc.M(part, m), np.array(p, float))
def gaps(rig, sc, HS, k, Mh, m, lim=0.25):
    P, reg, _ = HS[k]; Pw = hp(Mh, P); idx = sc.near(m, Pw.min(0) - 2, Pw.max(0) + 2); D = sc.sd(Pw, m, idx); rows = []
    for j, i in enumerate(idx):
        d = D[:, j]
        if d.min() > lim: continue
        q = int(np.argmin(d)); rows.append((sc.name(i).split('/')[1], r3(d.min()), str(reg[q]), int((d < 0.15).sum())))
    return sorted(rows, key=lambda r: r[1])

PAR = {'asbuilt': {}, 'fix': {}}
def placements(rig, sc, P=None):
    # returns {name: {'hand', 'part', 'frames': (first, last) of the first half, 'M': callable(m) -> hand bone world matrix, 'kind', 'what', 'touch': boxes it is meant to touch}}
    p = {'c1g': (7.1, 1.55, 4.2), 'c1pitch': -3.0, 'c1roll': 4.0, 'c2g': (14.7, 1.3, 0.0), 'c2roll': 0.0, 'c2p': (-283.7, -355.0, 85.7), 'c3a': (-0.62, -0.22, -0.75), 'c3p': (-293.4, -351.65, 84.45), 'c4a': (-0.30, 0.25, -0.92), 'c5g': (6.5, 1.1, 4.33), 'c5roll': 6.0, 'c5pitch': 0.0}
    p.update(PAR[sc.variant]); p.update(P or {}); fix = sc.variant == 'fix'; out = {}
    def rides(part, ref, Mref): X = inv4(sc.M(part, ref)) @ Mref; return lambda m: sc.M(part, m) @ X
    # C1 left hand on the latch wing: flat over the lid, pointing to the operator's right when locked; wing in the web of the thumb (forefinger edge on the far face, thumb round the left end). Rides the latch: turns it a quarter, then lifts the lid by it.
    M = hand_M(rig, 'l', (0, -1, 0), (0, 0, -1), p['c1g'], wp(sc, LATCH, 6, (-289.9, -356.0, 87.9)), roll=p['c1roll'], pitch=p['c1pitch'])
    out['C1'] = {'hand': 'l', 'part': LATCH, 'frames': (6, M1), 'M': rides(LATCH, 6, M), 'kind': 'wedge', 'touch': ['mq_r_wing'], 'what': 'latch wing in the web of the thumb: forefinger edge of the mitten on the far face, thumb round the end; the hand turns with the wing and lifts the lid by it'}
    # C2 right fingertips in the corner between the inner face of the lid and its lip: a pushing contact, nothing is closed on
    def nook(k, pt, a0, a1):
        def f(m):
            lid = sc.STATE[m]['lid']; l0 = sc.STATE[M1]['lid']; u = float(np.clip((lid - l0) / (100.0 - l0), 0, 1)); A = nz(np.array(a0) * (1 - u) + np.array(a1) * u); return hand_M(rig, k, A, (0, 0, -1), (15.9, 0.0, 0.0), wp(sc, LID, m, pt))
        return f
    th = math.radians(sc.STATE[M1]['lid']); M = hand_M(rig, 'r', (0, 1, 0), (-math.sin(th), 0, math.cos(th)), p['c2g'], wp(sc, LID, M1, p['c2p']), roll=p['c2roll'])
    out['C2'] = {'hand': 'r', 'part': LID, 'frames': (M1, 42), 'M': rides(LID, M1, M), 'kind': 'push', 'touch': ['mq_t_lid'], 'what': 'pads of the right fingers flat under the inner face of the lid at its right end: carries the lid over to its stop, the forearm turning with it'}
    out['C3'] = {'hand': 'l', 'part': LID, 'frames': (42, 100), 'M': nook('l', p['c3p'], p['c3a'], p['c3a']), 'kind': 'push', 'touch': ['mq_t_lid', 'mq_t_lid_lip'], 'what': 'left fingertips under the lip at the left end of the open lid: keeps it against its stop while the right hand works'}
    # C4 right fingertips on the lip of the folded grip plate, lifting it upright
    if fix: pt = (-288.0, -356.3, 85.45)
    else: pt = (-288.0, -351.85, 85.3)
    out['C4'] = {'hand': 'r', 'part': GRIP, 'frames': (51, 60), 'M': (lambda m: hand_M(rig, 'r', p['c4a'], (-0.6, 0, -0.8), (15.9, 0.0, 0.0), wp(sc, GRIP, m, pt))), 'kind': 'push', 'touch': ['mq_g_lip', 'mq_g_plate'], 'what': 'fingertips on the lip of the grip plate: tips it upright'}
    # C5 right hand on the standing grip plate, hand pointing to the operator's left so that turning the plug over is a turn of the forearm
    if fix: M = hand_M(rig, 'r', (0, 1, 0), (0, 0, -1), p['c5g'], wp(sc, PLUG, 60, (-285.8, -351.7, 88.3)), roll=p['c5roll'], pitch=p['c5pitch'])
    else: M = hand_M(rig, 'r', (0, 1, 0), (0, 0, -1), p['c5g'], wp(sc, PLUG, 60, (-285.8, -355.7, 87.2)), roll=p['c5roll'], pitch=p['c5pitch'])
    out['C5'] = {'hand': 'r', 'part': GRIP, 'frames': (60, 100), 'M': rides(GRIP, 60, M), 'kind': 'wedge', 'touch': ['mq_g_plate'], 'what': 'standing grip plate in the web of the thumb, palm down, thumb on the operator side: pull, then turn over by the forearm'}
    return out, p

if __name__ == '__main__':
    art = os.path.abspath(sys.argv[1]); var = sys.argv[2] if len(sys.argv) > 2 else 'fix'; out, rig, sc, HS = setup(art, var); PL, p = placements(rig, sc, json.loads(sys.argv[3]) if len(sys.argv) > 3 else None)
    for nm, g in PL.items():
        a, b = g['frames']
        for m in sorted(set([a, (2 * a + b) // 3, (a + 2 * b) // 3, b] + ([10, 13, 16, 18] if nm == 'C1' else []) + ([78, 86, 93] if nm == 'C5' else []))): print(var, nm, m, gaps(rig, sc, HS, g['hand'], g['M'](m), m), flush=True)
