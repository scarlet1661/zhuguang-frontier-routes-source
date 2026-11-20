# ART-WORLD-13 reshape-c00-cluster-p1 (Claude): unannotated native 720p full frame at the MAIN713 approach-far camera. Inside the cluster
# window (x 240-480, y 0-200, HUD buttons excluded) rock pixels are the single-grey CPU render (2x2 samples averaged); every other pixel is the
# real frame's. Also writes a native-size (1:1) side-by-side read sheet: installed grey | selected placement | reshaped grey, same window.
# Usage: python k9_compose.py <survey.json> <before buf> <after buf> <placement png> <out dir> <tag>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
SVJ, BB, BA, PLC, OUT, TAG = sys.argv[1:7]; os.makedirs(OUT, exist_ok=True)
S = json.load(open(SVJ, encoding='utf-8')); real = np.asarray(Image.open(S['camera']['image']).convert('RGB'), float)
bB, bA = np.load(BB), np.load(BA)
def cov(b): return (b['oid'] >= 0).reshape(720, 2, 1280, 2).mean((1, 3))
cB, cA = cov(bB), cov(bA); sky = np.median(real[(cB == 0) & (real.sum(2) < 30)], 0)
WIN = np.zeros((720, 1280), bool); WIN[0:200, 240:480] = True; HUD = np.zeros((720, 1280), bool); HUD[12:50, 15:295] = True; USE = WIN & ~HUD
def comp(b, c):
    hit = b['oid'] >= 0; g = np.where(hit, b['grey'], 0).reshape(720, 2, 1280, 2).mean((1, 3))
    bg = np.where((cB == 0)[..., None], real, sky); out = np.clip(g[..., None] + (1 - c)[..., None] * bg, 0, 255)
    return np.where(USE[..., None], out, real).round().astype(np.uint8)
before, after = comp(bB, cB), comp(bA, cA)
Image.fromarray(before).save(os.path.join(OUT, 'approach-far_grey_installed_720.png')); Image.fromarray(after).save(os.path.join(OUT, 'approach-far_grey_%s_720.png' % TAG))
box = (240, 0, 480, 200); pl = Image.open(PLC).convert('RGB')
tiles = [Image.fromarray(before).crop(box), pl.crop(box), Image.fromarray(after).crop(box)]
sheet = Image.new('RGB', (3 * 240 + 16, 200), (255, 255, 255))
for k, t in enumerate(tiles): sheet.paste(t, (k * 248, 0))
sheet.save(os.path.join(OUT, 'read-sheet-native_%s.png' % TAG))
d = np.abs(before.astype(int) - after.astype(int)).max(2) > 0; ys, xs = np.nonzero(d)
json.dump(dict(sky=[float(v) for v in sky], changedPixels=int(d.sum()), changedBox=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]), open(os.path.join(OUT, 'compose_%s.json' % TAG), 'w'), indent=1)
print('changed', int(d.sum()), [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1])
