# absolute enclosed volume of FBX rock meshes, all read the same way (raw cm [y, x, z] / 100 = site m), signed-tetra sum, |.|.
# Usage: python r21_volume.py <label=fbx> ...
import os, sys, hashlib, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import r1_cams as R
out = {}
for a in sys.argv[1:]:
    lab, p = a.split('=', 1); T = R.loadfbx(p); v = np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6.0
    out[lab] = dict(sha256=hashlib.sha256(open(p, 'rb').read()).hexdigest(), triangles=len(T), signedM3=round(float(v), 1), absM3=round(abs(float(v)), 1))
print(json.dumps(out, indent=1))
