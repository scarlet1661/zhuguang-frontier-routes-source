# ART-WORLD-13 greybox-c00-cluster-p0 (Claude): unannotated native 720p comparison at the MAIN713 approach-far camera. Rock pixels of both pictures
# are the same single-grey CPU render (k8_view.py, 2x2 samples averaged); every non-rock pixel (ship, station, HUD, stars, sky) is the real
# frame's. Pixels that held rock before and are open after take the real frame's median sky. Also checks that the written FBX, mapped back to
# the site, give the same vertices as the previewed meshes.
# Usage: python k8_compose.py <survey.json> <views dir> <before tag> <after tag> <build dir> <cut dir> <out dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
SVJ, VW, TB, TA, BLD, CUT, OUT = sys.argv[1:8]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k8_attr as KA
S = json.load(open(SVJ, encoding='utf-8')); real = np.asarray(Image.open(S['camera']['image']).convert('RGB'), float)
bB, bA = np.load(os.path.join(VW, TB + '_buf.npz')), np.load(os.path.join(VW, TA + '_buf.npz'))
def cov(b): return (b['oid'] >= 0).reshape(720, 2, 1280, 2).mean((1, 3))
cB, cA = cov(bB), cov(bA)
sky = np.median(real[(cB == 0) & (real.sum(2) < 30)], 0)
# grey only inside the cluster window; the HUD buttons stay the real frame's (they are drawn over the rocks)
WIN = np.zeros((720, 1280), bool); WIN[0:200, 240:480] = True
HUD = np.zeros((720, 1280), bool); HUD[12:50, 15:295] = True
USE = WIN & ~HUD
def comp(b, c):
    hit = b['oid'] >= 0; g = np.where(hit, b['grey'], 0).reshape(720, 2, 1280, 2).mean((1, 3))
    bg = np.where((cB == 0)[..., None], real, sky)               # behind partly covered / formerly rock pixels: sky
    out = np.clip(g[..., None] + (1 - c)[..., None] * bg, 0, 255)
    return np.where(USE[..., None], out, real).round().astype(np.uint8)
before, after = comp(bB, cB), comp(bA, cA)
Image.fromarray(before).save(os.path.join(OUT, 'approach-far_grey_before_720.png')); Image.fromarray(after).save(os.path.join(OUT, 'approach-far_grey_after_720.png'))
diff = np.abs(before.astype(int) - after.astype(int)).max(2) > 0; ys, xs = np.nonzero(diff)
# FBX round trip
rt = {}
B = json.load(open(os.path.join(BLD, 'build-report.json'), encoding='utf-8'))
for iid, r in B.items():
    row = S['instances'][iid]['row']; AX = np.array([row[k + 'AxisUe'] for k in 'xyz']); m = KA.unpack(os.path.join(BLD, r['fbx']))
    W = (np.array(row['locationUeCm']) + m['vertices'][:, [1, 0, 2]] * row['scale'] @ AX) / 100.0; V = np.load(os.path.join(CUT, iid + '.npz'))['V']
    rt[iid] = round(float(np.abs(np.sort(W, 0) - np.sort(V, 0)).max()) * 1000, 4)
rep = dict(sky=[round(float(v), 1) for v in sky], changedPixels=int(diff.sum()), changedBox=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1], fbxRoundTripMaxMm=rt)
json.dump(rep, open(os.path.join(OUT, 'compose.json'), 'w'), indent=1); print(rep)
