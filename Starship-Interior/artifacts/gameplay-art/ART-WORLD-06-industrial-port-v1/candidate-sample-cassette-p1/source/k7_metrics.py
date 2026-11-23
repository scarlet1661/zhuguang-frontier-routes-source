# Clevis pose selection (Claude): readability numbers on the 720p frames - real installed clevis vs the design composites.
# Per view: clevis px (coverage >= 0.5), outline px that border the hall wall (background) vs the rack, see-through bore px (wall pixels enclosed by the
# clevis silhouette), mean display luminance of the clevis and of the 2 px ring around it (contrast), and for the support part its px.
# Also a coarse contact check: cassette triangles that reach into each new part's box above the cassette floor (z > -23.85).
# Usage: python k7_metrics.py <installed rack_render.npz> <fit dir> <variant dir> <compose dir> <out json> <variant,variant>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k1_common as K
RN, FD, VD, CD, OJ, NAMES = sys.argv[1:7]
FR = json.load(open(os.path.join(FD, 'fit-report.json'))); z = np.load(RN); IT, IP = z['T'], z['part']; keep = ~np.isin(IP, ['clevis', 'pad'])
LW = np.array([0.2126, 0.7152, 0.0722])
def fill_holes(m):
    # background pixels not connected to the frame border through background = enclosed holes
    H, W = m.shape; bg = ~m; seen = np.zeros_like(bg); stack = [(y, x) for y in range(H) for x in (0, W - 1) if bg[y, x]] + [(y, x) for x in range(W) for y in (0, H - 1) if bg[y, x]]
    for p in stack: seen[p] = True
    while stack:
        y, x = stack.pop()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < H and 0 <= xx < W and bg[yy, xx] and not seen[yy, xx]: seen[yy, xx] = True; stack.append((yy, xx))
    return bg & ~seen
def analyse(img, T_all, part_all, clevis_name, view, extra=()):
    vw = K.VIEWS[view]; off = tuple(FR['views'][view]['offsetUsedPx']); d, o, t, s, b, cam = K.raster([T_all], vw['eye'], vw['target'], off=off); h = o == 0
    pc = np.zeros(h.shape, bool); pc[h] = part_all[t[h]] == clevis_name; cov = K.down(pc.astype(float)); m = cov >= 0.5
    bgm = K.down((~h).astype(float)) >= 0.5
    ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min() - 3, ys.max() + 4, xs.min() - 3, xs.max() + 4
    sub = m[y0:y1, x0:x1]; holes = fill_holes(sub) & bgm[y0:y1, x0:x1]
    ring = np.zeros_like(m)
    for dy in range(-2, 3):
        for dx in range(-2, 3): ring |= np.roll(np.roll(m, dy, 0), dx, 1)
    ring &= ~m & ~K.HUD
    edge = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)); nbw = np.roll(bgm, 1, 0) | np.roll(bgm, -1, 0) | np.roll(bgm, 1, 1) | np.roll(bgm, -1, 1)
    L = np.asarray(img, float) @ LW
    r = dict(clevisPx=int(m.sum()), bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], outlinePx=int(edge.sum()), outlineOnWallPx=int((edge & nbw).sum()),
             seeThroughBorePx=int(holes.sum()), clevisMeanL=round(float(L[m].mean()), 1), ringMeanL=round(float(L[ring].mean()), 1), contrast=round(float(abs(L[m].mean() - L[ring].mean())), 1))
    for p in extra:
        pm = np.zeros(h.shape, bool); pm[h] = part_all[t[h]] == p; r[p + 'Px'] = int((K.down(pm.astype(float)) >= 0.5).sum())
    return r
REP = {}
for view, vw in K.VIEWS.items():
    real = np.asarray(Image.open(os.path.join(K.CAP720, vw['file'])).convert('RGB')); REP.setdefault('installed', {})[view] = analyse(real, IT, IP, 'clevis', view, ('pad',))
for name in NAMES.split(','):
    v = np.load(os.path.join(VD, name + '.npz')); AT = np.concatenate([IT[keep], v['T']]); AP = np.concatenate([IP[keep], v['part']]); extra = [p for p in sorted(set(v['part'].tolist())) if p != 'clevis']
    REP[name] = {}
    for view in K.VIEWS:
        img = np.asarray(Image.open(os.path.join(CD, '%s_%s_720.png' % (name, view))).convert('RGB')); REP[name][view] = analyse(img, AT, AP, 'clevis', view, extra)
    cs = IT[IP == 'cassetteShort'].reshape(-1, 3, 3); contact = {}
    for p in extra + ['clevis']:
        Q = v['T'][v['part'] == p].reshape(-1, 3); lo, hi = Q.min(0), Q.max(0)
        tb_lo, tb_hi = cs.min(1), cs.max(1); ov = ((tb_hi > lo) & (tb_lo < hi)).all(1) & (tb_hi[:, 2] > -23.85)
        contact[p] = int(ov.sum())
    REP[name]['cassetteTrianglesInBoxAboveFloor'] = contact
    print(name, json.dumps(REP[name]), flush=True)
print('installed', json.dumps(REP['installed']), flush=True)
json.dump(REP, open(OJ, 'w'), indent=1)
