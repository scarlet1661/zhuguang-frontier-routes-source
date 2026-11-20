# MAIN713 C02 shoulder (Claude): native-720p read of the shoulder attempt (CPU, same light): visible pixels per shoulder face kind, brightness of the
# new floors vs the kept main face, and how much of the 1x frame changed.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(HERE, 'views')
b = np.load(os.path.join(V, 'before_tex.npz')); a = np.load(os.path.join(V, 'after_tex.npz')); names = json.loads(str(a['names'])); k = names.index('C02')
z = np.load(os.path.join(HERE, 'out', 'c02_s_site.npz')); LAB = z['LAB']; par = z['parent']
SS = 2
def down(x): return x.reshape(720, SS, 1280, SS).mean((1, 3))
oid, tri = a['oid'], a['tri']; dispA = a['disp'].mean(-1); dispB = b['disp'].mean(-1)
c02 = oid == k
lab = np.full(tri.shape, -1); lab[c02] = LAB[tri[c02]]
pp = np.full(tri.shape, -2); pp[c02] = par[tri[c02]]
res = {}
for L, nm in ((100, 'S1_large'), (101, 'S2_medium'), (102, 'S3_small')):
    m = lab == L; res[nm] = dict(visiblePx720=round(float(m.sum()) / SS / SS, 1), meanDisplay=round(float(dispA[m].mean()), 1) if m.any() else None)
# main face = kept faces whose parent is P2 tri 6/7/8, i.e. the bright face
mf = c02 & np.isin(pp, [5, 6, 7, 8])
res['mainFaceKept'] = dict(visiblePx720=round(float(mf.sum()) / SS / SS, 1), meanDisplay=round(float(dispA[mf].mean()), 1))
bf = (b['oid'] == k) & np.isin(b['tri'], [5, 6, 7, 8]); res['brightFaceBefore'] = dict(visiblePx720=round(float(bf.sum()) / SS / SS, 1), meanDisplay=round(float(dispB[bf].mean()), 1))
ia = np.asarray(Image.open(os.path.join(V, 'approach-far_tex_after_720.png')).convert('RGB'), int); ib = np.asarray(Image.open(os.path.join(V, 'approach-far_tex_before_720.png')).convert('RGB'), int)
dd = np.abs(ia - ib).sum(2); ys, xs = np.nonzero(dd > 3)
res['frame720'] = dict(changedPx=int((dd > 3).sum()), changedPxOver24=int((dd > 24).sum()), bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])
# the visible new area as connected blobs at 1x (how they read: thin dark slots?)
m1 = down((lab >= 100).astype(np.float32)) > 0.5
from collections import deque
seen = np.zeros_like(m1); blobs = []
for y, x in zip(*np.nonzero(m1)):
    if seen[y, x]: continue
    q = deque([(y, x)]); seen[y, x] = True; pts = []
    while q:
        cy, cx = q.popleft(); pts.append((cy, cx))
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < 720 and 0 <= nx < 1280 and m1[ny, nx] and not seen[ny, nx]: seen[ny, nx] = True; q.append((ny, nx))
    P = np.array(pts, float); c = P - P.mean(0); ev = np.sqrt(np.maximum(np.linalg.eigvalsh(c.T @ c / len(P)), 0)) * 4
    blobs.append(dict(px=len(pts), centre=[round(float(P[:, 1].mean()), 1), round(float(P[:, 0].mean()), 1)], lengthPx=round(float(ev[1]), 1), widthPx=round(float(ev[0]), 1)))
res['newFaceBlobs720'] = sorted(blobs, key=lambda q: -q['px'])
json.dump(res, open(os.path.join(HERE, 'measure.json'), 'w'), indent=1); print(json.dumps(res, indent=1))
