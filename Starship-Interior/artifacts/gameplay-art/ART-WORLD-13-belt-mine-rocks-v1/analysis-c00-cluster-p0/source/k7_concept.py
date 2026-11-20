# ART-WORLD-13 analysis-c00-cluster-p0 (Claude): which placed instances the Codex concept (Notch713/rock-group/concept-720.png) changes,
# which concept pixels fall where no placed rock projects (unattributed), plus visible-surface depth per instance and real-frame bright
# blobs in the cluster window that no instance explains. Reads k7_cluster.py outputs and appends to cluster.json.
# Usage: python k7_concept.py <k7 out dir>
import sys, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
D = sys.argv[1]
LAB = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab'
CON = LAB + r'\Automation\Evidence\Notch713\rock-group\concept-720.png'
r = json.load(open(D + r'\cluster.json', encoding='utf-8')); z = np.load(D + r'\owner.npz'); ids = json.loads(str(z['ids'])); own = z['owner']; near = z['near']
L = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
a, c = L(r['image']['path']), L(CON)
diff = np.abs(a - c).max(-1)
lum_a = a @ [0.2126, 0.7152, 0.0722]; lum_c = c @ [0.2126, 0.7152, 0.0722]
X0, Y0, X1, Y1 = 250, 0, 480, 255
win = np.zeros(own.shape, bool); win[Y0:Y1, X0:X1] = True
changed = (diff > 12) & win
rows = {}
H, W = own.shape; f = 0.5 * W / np.tan(np.deg2rad(r['camera']['fov'] / 2))
yy, xx = np.mgrid[0:H, 0:W]; raylen = np.sqrt(1 + ((xx + .5 - W / 2) / f) ** 2 + ((yy + .5 - H / 2) / f) ** 2)
for t in r['instances']:
    m = own == ids.index(t['id'])
    d = near[m] * raylen[m] / 100   # camera depth -> distance from the eye along the pixel ray (visible surface)
    t['visibleSurfaceDepthM'] = dict(median=round(float(np.median(d)), 1), min=round(float(d.min()), 1)) if m.any() else None
    mw = m & win
    if mw.any(): rows[t['id']] = dict(visiblePxInWindow=int(mw.sum()), changedShare=round(float(changed[mw].mean()), 3), conceptBrightShare=round(float((lum_c[mw] > 16).mean()), 3))
norock = (own < 0) & win
added = changed & norock & (lum_c > 16)
removed = (own >= 0) & win & (lum_a > 16) & (lum_c <= 16)
def blobs(mask, minpx=6):
    lab = np.zeros(mask.shape, int); n = 0; out = []
    for y, x in zip(*np.nonzero(mask)):
        if lab[y, x]: continue
        n += 1; stack = [(y, x)]; lab[y, x] = n; pts = []
        while stack:
            p = stack.pop(); pts.append(p)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    q = (p[0] + dy, p[1] + dx)
                    if 0 <= q[0] < mask.shape[0] and 0 <= q[1] < mask.shape[1] and mask[q] and not lab[q]: lab[q] = n; stack.append(q)
        if len(pts) >= minpx:
            ys, xs = np.array(pts).T; out.append(dict(px=len(pts), box=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]))
    return out
# real-frame bright pixels (> 24) in the window that no placed rock explains (stars are 1-4 px, so >= 6 px)
hud = np.zeros(own.shape, bool); hud[12:50, 15:295] = True     # F1 / F2 / F3 buttons
station = np.zeros(own.shape, bool); station[:, 470:] = True    # mine station body (not a table rock) enters the window at x >= 470
unexplained = blobs((lum_a > 24) & norock & win & ~hud & ~station)
r['excludedFromUnattributed'] = dict(hudButtons=[15, 12, 295, 50], stationBodyFromX=470)
r['concept'] = dict(path=CON, sha256=hashlib.sha256(open(CON, 'rb').read()).hexdigest(), window=[X0, Y0, X1, Y1], threshold='max channel |concept - original| > 12',
                    perInstance=rows, conceptAddedWherNoPlacedRock=blobs(added), conceptRemovedPlacedRockPx=int(removed.sum()),
                    changedOutsideWindowPx=int(((diff > 12) & ~win).sum()))
r['unattributedRealBlobsInWindow'] = unexplained
json.dump(r, open(D + r'\cluster.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k, v in sorted(rows.items(), key=lambda kv: -kv[1]['changedShare']): print(k, v)
print('added where no rock', r['concept']['conceptAddedWherNoPlacedRock']); print('removed rock px', int(removed.sum()), 'changed outside window', r['concept']['changedOutsideWindowPx'])
print('unattributed real blobs', unexplained)
for t in r['instances']: print(t['id'], 'surface', t['visibleSurfaceDepthM'], 'centre', t['centreDistanceM'])
