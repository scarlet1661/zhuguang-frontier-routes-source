# TL26 rest cabin bunk study (Claude): the current cumulative ship as pieces. Starts from candidate-b6-r1-suit-drape (Interior_Crew 45b3c05f = the editing base, same file as
# engineering's latest isolated assembly) and swaps whole parts for the newer deliveries that exist as pieces: SM_TL26_Interior_Sample from candidate-prep-cold-store-a
# (91466bf9) and SM_TL26_HelmSeat from candidate-b8-helm-seat-grey (geometry of material A f29cba13). B9 cores and the B5 standby foot exist only as FBX; they sit in the
# sample hull / outside and cannot be seen from the crew hull rest cabin.
# Usage: python -B r3_base.py <art dir> <out npz>
import sys, os, json, collections
import numpy as np
sys.dont_write_bytecode = True
ART, OUT = sys.argv[1:3]; j = os.path.join
def load(p):
    Z0 = np.load(p); D = {k: Z0[k] for k in ('n', 'pts', 'part', 'piece', 'zone')}; n = D['n']; off = np.r_[0, np.cumsum(n)]; return D, n, off       # decompress once
SRC = [('candidate-b6-r1-suit-drape', None), ('candidate-prep-cold-store-a', 'SM_TL26_Interior_Sample'), ('candidate-b8-helm-seat-grey', 'SM_TL26_HelmSeat')]
base, nb, ob = load(j(ART, SRC[0][0], 'data', 'pieces.npz')); pb = base['part'].astype(str)
swap = {p: s for s, p in SRC[1:]}
N, P, PA, PI, Z = [], [], [], [], []
for f in range(len(nb)):
    if pb[f] in swap: continue
    N.append(nb[f]); P.append(base['pts'][ob[f]:ob[f + 1]]); PA.append(base['part'][f]); PI.append(base['piece'][f]); Z.append(base['zone'][f])
rep = {}
for part, src in swap.items():
    D, n, off = load(j(ART, src, 'data', 'pieces.npz')); pp = D['part'].astype(str); k = 0
    for f in np.flatnonzero(pp == part):
        N.append(n[f]); P.append(D['pts'][off[f]:off[f + 1]]); PA.append(D['part'][f]); PI.append(D['piece'][f]); Z.append(D['zone'][f]); k += 1
    rep[part] = {'from': src, 'faces': k, 'triangles': int(sum(n[f] - 2 for f in np.flatnonzero(pp == part))), 'replacedFaces': int((pb == part).sum())}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
np.savez_compressed(OUT, n=np.array(N), pts=np.concatenate(P), part=np.array(PA), piece=np.array(PI), zone=np.array(Z), isNew=np.zeros(len(N), bool))
print(json.dumps(rep), 'faces', len(N), 'crew tris', int(sum(N[i] - 2 for i in range(len(N)) if str(PA[i]) == 'SM_TL26_Interior_Crew')))
