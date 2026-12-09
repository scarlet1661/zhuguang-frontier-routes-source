# -*- coding: utf-8 -*-
import sys, os, json
import numpy as np
ART = sys.argv[1]; RX = os.path.join(ART, 'candidate-cart-relay-exchange'); OUT = os.path.join(ART, 'candidate-cart-service-crew-performance')
D = np.load(os.path.join(OUT, 'work', 'engineer_dump.npz'), allow_pickle=False)
print({k: D[k].shape for k in D.files if k[-1] in '012' and k[:1] in 'vtwu'}, 'cmPerUnit', D['cmPerUnit'], 'zones', {i: np.bincount(D['zone%d' % i]).tolist() for i in range(3)})
for i in (0, 2):
    W = D['w%d' % i]; NB = [str(b) for b in D['bones']]; print('lod', i, 'hand_r verts', int((W[:, NB.index('hand_r')] > 0.5).sum()))
R = json.load(open(os.path.join(RX, 'data', 'relay_exchange.json'), encoding='utf-8')); print([k for k in R.keys()]); F0 = R['frames'][0]; print('frame keys', list(F0.keys()), {k: (list(v.keys()) if isinstance(v, dict) else v) for k, v in F0.items() if k != 'local'}); print('local parts', list(F0['local'].keys()))
Mm = np.array(R['moduleAtParkedFrame']); print('Mm', np.round(Mm, 3).tolist()); print('phases', [(p['name'], p['frames']) for p in R['phases']])
S = json.load(open(os.path.join(RX, 'data', 'shots.json'), encoding='utf-8')); sh = {s['name']: s for s in S['shots']}; print(list(sh)[:16], len(sh)); s = sh['k1_locked_mech']; print({k: v for k, v in s.items() if k != 'xf'}); print('xf', list(s['xf'].keys())); print('top', {k: v for k, v in S.items() if k != 'shots'})
Z = np.load(os.path.join(RX, 'data', 'pieces_relay.npz'), allow_pickle=False); n = Z['n'].astype(np.int64); off = np.r_[0, np.cumsum(n)]; pts = Z['pts'].astype(float); part = Z['part'].astype(str); piece = Z['piece'].astype(str)
print('files', Z.files, 'parts', sorted(set(part)))
def bb(mask): P = np.concatenate([pts[off[f]:off[f + 1]] for f in np.flatnonzero(mask)]); return np.round(P.min(0), 2).tolist(), np.round(P.max(0), 2).tolist(), int(mask.sum())
for p in ('SM_TL26_PumpBoxLid', 'SM_TL26_PumpBoxLatch', 'SM_TL26_PumpRelayPlug', 'SM_TL26_PumpRelayPlugGrip', 'SM_TL26_PumpRelaySeat'):
    for pc in sorted(set(piece[part == p])): print(p, pc, bb((part == p) & (piece == pc)))
# module pieces near the box (authored frame)
for p in sorted(set(part)):
    if p.startswith('PV_'): continue
    for pc in sorted(set(piece[part == p])):
        lo, hi, c = bb((part == p) & (piece == pc))
        if hi[0] > -300 and lo[0] < -276 and hi[1] > -366 and lo[1] < -330 and hi[2] > 60: print('NEAR(local)', p, pc, lo, hi, c)
C = json.load(open(os.path.join(ART, 'candidate-cart-operator-retime', 'data', 'cycle_retimed.json'), encoding='utf-8')); PARTS = C['mechanism']['parts']; MN = np.array(C['mechanism']['frames'][112])
print('parent keys', {k: v for k, v in C.items() if k not in ('mechanism', 'operator', 'frameMap')})
for i, p in enumerate(PARTS):
    M = MN[i]
    for pc in sorted(set(piece[part == p])):
        m = (part == p) & (piece == pc); P = np.concatenate([pts[off[f]:off[f + 1]] for f in np.flatnonzero(m)]) @ M[:3, :3].T + M[:3, 3]
        if P[:, 0].max() > -400 and P[:, 0].min() < -280 and P[:, 1].max() > -330 and P[:, 1].min() < -230: print('W112', p, pc, np.round(P.min(0), 1).tolist(), np.round(P.max(0), 1).tolist())
print('module same as Mm', [p for i, p in enumerate(PARTS) if np.allclose(MN[i], Mm, atol=1e-5)])
