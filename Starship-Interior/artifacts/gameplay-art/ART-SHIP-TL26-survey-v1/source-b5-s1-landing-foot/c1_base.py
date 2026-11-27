# ART-SHIP-TL26 TL26-BATCH-05 (Claude): the base ship of this batch as one pieces.npz = the isolated combination of Evidence/TL26Batch04RampLips
# (candidate-b4-g1d: ramp g1b + g1, both cover lips) with SM_TL26_Interior_Crew taken from candidate-b4-g2-helm-console (the editing base named by the brief).
# Usage: python c1_base.py <g1d pieces.npz> <g2 pieces.npz> <out npz>
import sys
sys.dont_write_bytecode = True
import numpy as np
A, B, OUT = sys.argv[1:4]; IC = 'SM_TL26_Interior_Crew'
def load(p):
    D = np.load(p); n = D['n']; off = np.r_[0, np.cumsum(n)]; return n, off, D['pts'], D['part'].astype(str), D['piece'].astype(str), D['zone'].astype(str)
na, oa, pa, parta, pca, za = load(A); nb, ob, pb, partb, pcb, zb = load(B)
ka = np.flatnonzero(parta != IC); kb = np.flatnonzero(partb == IC)
# every other part of the g2 ship that also exists in the g1d ship must be the same polygons, except the ramp parts and the lips (g1 line)
tri = lambda n: int((n - 2).sum())
np.savez_compressed(OUT, n=np.r_[na[ka], nb[kb]], pts=np.r_[np.concatenate([pa[oa[i]:oa[i + 1]] for i in ka]), np.concatenate([pb[ob[i]:ob[i + 1]] for i in kb])], part=np.r_[parta[ka], partb[kb]], piece=np.r_[pca[ka], pcb[kb]],
                    zone=np.r_[za[ka], zb[kb]], isNew=np.zeros(len(ka) + len(kb), bool))
print('C1_BASE parts', len(set(parta[ka]) | {IC}), 'tris', tri(na[ka]) + tri(nb[kb]), 'IC', tri(nb[kb]), 'g1d IC', tri(na[parta == IC]))
