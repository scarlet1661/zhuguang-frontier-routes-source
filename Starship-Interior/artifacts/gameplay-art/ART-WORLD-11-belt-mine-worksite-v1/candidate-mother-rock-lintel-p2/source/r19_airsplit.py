# which grid air points (r9 tunnel-region grid) became solid, restricted to the AABBs of the added blocks (only adds can fill air), and
# whether each lies in ENCLOSED air (base rock both straight above and straight below = tunnel / cavity) or in OPEN air outside the rock.
# Usage: python r19_airsplit.py <base tris npz> <new tris npz> <params json>
import os, sys, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.argv_saved = list(sys.argv)
import importlib.util
src = open(os.path.join(HERE, 'r9_cavity_check.py'), encoding='utf-8').read().split('A = np.load')[0]; ns = {'__file__': os.path.join(HERE, 'r9_cavity_check.py')}; exec(src, ns)
A = np.load(sys.argv[1])['T']; B = np.load(sys.argv[2])['T']; BL = [b for b in json.load(open(sys.argv[3]))['blocks'] if b['kind'] == 'add']
X, Y, Z = np.meshgrid(np.arange(-435, 381, 10.0), np.arange(-200, 201, 10.0), np.arange(-12, 171, 10.0), indexing='ij'); P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
m = np.zeros(len(P), bool); tag = np.full(len(P), -1)
for i, b in enumerate(BL):
    Q = np.array(b['points']); k = (P >= Q.min(0) - 1).all(1) & (P <= Q.max(0) + 1).all(1); m |= k; tag[k & (tag < 0)] = i
P, tag = P[m], tag[m]; sa, amb = ns['solid'](A, P); air = ~sa & ~amb; P, tag = P[air], tag[air]; sb, _ = ns['solid'](B, P); bad, tb = P[sb], tag[sb]
up = ns['crossings'](A, bad + [0.013, 0.017, 0.011], np.array([0.0007, 0.0011, 1.0])) > 0; dn = ns['crossings'](A, bad + [0.013, 0.017, 0.011], np.array([0.0007, 0.0011, -1.0])) > 0
enc = up & dn
print('air points in add-block boxes', len(P), 'now solid', len(bad), 'enclosed (rock above and below in base)', int(enc.sum()), 'open air', int((~enc).sum()))
for i, b in enumerate(BL):
    s = tb == i
    if s.any(): print(' %-28s solid %4d enclosed %4d  open %4d  bbox %s %s' % (b['name'], s.sum(), (s & enc).sum(), (s & ~enc).sum(), bad[s].min(0).tolist(), bad[s].max(0).tolist()))
if enc.any(): print('enclosed points', bad[enc][:40].tolist())
# station / scene vertices (all non-rock objects) inside any add-block box: in air in the base -> must stay in air
import r1_cams as RC
S = RC.scene(); OV = np.concatenate([S[k].reshape(-1, 3) for k in S if k != 'foundation574/rock00']); k = np.zeros(len(OV), bool)
for b in BL:
    Q = np.array(b['points']); k |= (OV >= Q.min(0) - 1).all(1) & (OV <= Q.max(0) + 1).all(1)
OV = OV[k]; so, ao = ns['solid'](A, OV); fr = OV[~so & ~ao]; sn, _ = ns['solid'](B, fr)
print('station / scene vertices inside add-block boxes', len(OV), 'in air in base', len(fr), 'now inside new rock', int(sn.sum()), fr[sn][:10].round(1).tolist())
