# pixel probe: original vs after colour, and the new rock's face normal / position / block at given pixels of a review camera.
# Usage: python r23_pix.py <cam> <after png> <out npz> x,y x,y ...
import os, sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import r1_cams as R
cam = R.cameras()[sys.argv[1]]; A = np.asarray(Image.open(sys.argv[2]).convert('RGB')); O = np.asarray(Image.open(cam['image']).convert('RGB'))
Z = np.load(sys.argv[3]); T = Z['V'][Z['F']]; BK = Z['BK']; S = R.scene(); names = list(S); KR = names.index('foundation574/rock00'); S['foundation574/rock00'] = T
d, o, t = R.raster(cam, [S[k] for k in names])
for a in sys.argv[4:]:
    x, y = map(int, a.split(',')); k = t[y, x]
    if o[y, x] == KR:
        TT = T[k]; n = np.cross(TT[1] - TT[0], TT[2] - TT[0]); n /= np.linalg.norm(n); n *= np.sign((cam['eye'] - TT.mean(0)) @ n)
        print(x, y, 'orig', O[y, x], 'after', A[y, x], 'centroid', TT.mean(0).round(1), 'n', n.round(2), 'BK', BK[k])
    else: print(x, y, 'orig', O[y, x], 'after', A[y, x], 'obj', o[y, x])
