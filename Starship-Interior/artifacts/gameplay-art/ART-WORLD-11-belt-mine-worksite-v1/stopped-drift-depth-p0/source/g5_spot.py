import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
H = sys.argv[1]; sys.path.insert(0, H); import g1_scene as G
C = G.cameras(); cam = C['approach-near']; b = np.load(os.path.join(H, 'buf_approach-near.npz')); oid, depth = b['oid'], b['depth']; names = json.loads(str(b['names']))
img = np.asarray(Image.open(cam['image']).convert('RGB'), float); lum = img @ [.2126, .7152, .0722]
for p in ([-174, 111.5, 2], [-174, 111, 17], [-150, 100, 10], [-315, 0, 20], [-60, 0, 0], [-100, -60, 10], [-100, 80, 10]):
    xy, z = G.proj(cam, np.array(p, float)); x, y = int(xy[0]), int(xy[1])
    inside = 0 <= x < 1280 and 0 <= y < 720
    print(p, 'screen', xy.round(1), 'dist', round(float(z), 1), ('front obj ' + (names[oid[y, x]] if oid[y, x] >= 0 else 'EMPTY') + ' depth %.0f lum %.0f' % (depth[y, x], lum[y, x])) if inside else 'off')
