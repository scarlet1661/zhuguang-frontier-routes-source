# TL26 loaded-cart return A formal (Claude): probe 3: which mover piece is nearest to which fixed piece in a demo frame (per mover piece, exact triangle distance, deck plates left out).
# Usage: python -B mrf_probe3.py <work dir> <state> [state ...]
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
W = sys.argv[1]; j = os.path.join; LO = B.jl(j(W, 'data', 'layout.json')); PL = B.jl(j(W, 'data', 'placements.json')); C = B.Pieces(j(W, 'data', 'pieces.npz')); FP = LO['formalParts']
movers = tuple(LO['cart']['group'] + [LO['module']['part']] + LO['module']['hooks'] + FP['ride']); I4 = np.eye(4)
TFa, OFa = C.tris(~np.isin(C.part, movers)); sel = ((TFa.max(1) >= [-402, -445, -5]) & (TFa.min(1) <= [-190, -100, 240])).all(1) & (TFa.max(1)[:, 2] > 1.0); TF, OF = TFa[sel], OFa[sel]
for nm in sys.argv[2:]:
    xf = {p: np.array(PL['states'][nm].get(p, I4), float) for p in movers}; Tm, Om = C.tris(np.isin(C.part, movers), xf); rows = []
    for key in sorted({(C.part[o], C.piece[o]) for o in Om}):
        m = (C.part[Om] == key[0]) & (C.piece[Om] == key[1]); A = Tm[m]; lo, hi = A.reshape(-1, 3).min(0), A.reshape(-1, 3).max(0); nb = ((TF.max(1) >= lo - 6) & (TF.min(1) <= hi + 6)).all(1)
        if not nb.any(): continue
        best = (1e9, None)
        for k in np.flatnonzero(nb):
            d = B.tri_dist(A, TF[k:k + 1])
            if d < best[0]: best = (d, k)
        rows.append((best[0], key[0].replace('SM_TL26_', '') + '/' + key[1], C.part[OF[best[1]]].replace('SM_TL26_', '') + '/' + C.piece[OF[best[1]]], TF[best[1]].round(2).tolist()))
    rows.sort(); print(nm)
    for r in rows[:6]: print('   %.3f  %s  x  %s  %s' % r)
