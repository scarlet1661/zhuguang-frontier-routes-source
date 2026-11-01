# ART-WORLD-03 P1 terrain trial (Claude): reproducibility check of two trial work directories, read-only. Every LOD mesh array
# (V, F, S, UV, N of lod<N>/mesh/*.npz) must be bit-identical; FBX files are not compared byte for byte (the exporter writes
# per-export ids and times). Exit 1 on any difference.
# Usage: python w03p1_compare_runs.py <work A> <work B>
import sys, os, glob
import numpy as np
A, B = sys.argv[1:3]; diff = []; n = 0
for p in sorted(glob.glob(os.path.join(A, 'lod*', 'mesh', '*.npz'))):
    rel = os.path.relpath(p, A); q = os.path.join(B, rel); n += 1
    if not os.path.isfile(q):
        diff.append((rel, 'missing in B')); continue
    za, zb = np.load(p), np.load(q)
    for k in za.files:
        if k not in zb.files or za[k].shape != zb[k].shape or not np.array_equal(za[k], zb[k]):
            diff.append((rel, k))
n_b = len(glob.glob(os.path.join(B, 'lod*', 'mesh', '*.npz')))
print('W03P1_COMPARE', 'IDENTICAL' if not diff and n == n_b and n == 24 else 'DIFFERENT', 'meshes', n, n_b, 'differences', diff[:8], flush=True)
sys.exit(0 if not diff and n == n_b and n == 24 else 1)
