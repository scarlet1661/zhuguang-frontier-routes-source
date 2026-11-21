# base for the whole-rock build = the 721 station-side stage (p7_out: V, F, M, UV, N, SM, BK); faces added by 719 / 721 (BK > 0) get the
# template slot-0 box UV and flat normals exactly as written into SM_MineRock_Foreground721 by m5_fbx (so the base equals the delivered 721 FBX)
# Usage: python r6_base.py <p7_out npz> <out npz>
import sys
import numpy as np
R = np.load(sys.argv[1]); V, F = R['V'], R['F']; UV, N = R['UV'].copy(), R['N'].copy(); new = R['BK'] > 0
ns = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ns /= np.linalg.norm(ns, axis=1)[:, None]
for k in np.flatnonzero(new):
    ax = np.argmax(np.abs(ns[k])); pl = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[ax]; UV[k] = V[F[k]][:, pl] / 1260.0; N[k] = ns[k]
np.savez(sys.argv[2], V=V, F=F, UV=UV, N=N, M=np.where(new, 0, R['M']), SM=np.where(new, 0, R['SM']))
print('base', len(F), 'tris; 721 faces recomputed', int(new.sum()))
