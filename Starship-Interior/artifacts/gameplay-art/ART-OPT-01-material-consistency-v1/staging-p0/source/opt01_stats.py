# ART-OPT-01 (Claude): what the candidate changes on screen, measured per part on the CPU stills (same camera, same exposure), with the role
# masks rendered from the same geometry (red shell / green frame / blue handles / white screen slab). Interior pixels only (mask eroded 2 px, so
# edges and the 1-sample mask fringe do not count). Per role: mean relative luminance (linear, Rec.709 from the sRGB PNG), its change, the spread
# inside the role (std), and the share of highlight pixels (> mean + 2 std of the original) - the "plastic" read is a broad, uniform highlight.
# Usage: python opt01_stats.py <renders dir> <out json>
import sys, os, json
import numpy as np
from PIL import Image
R, OUTP = sys.argv[1:3]
def lin(a): a = a / 255.0; return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def Y(p): a = lin(np.asarray(Image.open(p).convert('RGB')).astype(float)); return a @ [0.2126, 0.7152, 0.0722]
def erode(m, k=2):
    out = m.copy()
    for dy in range(-k, k + 1):
        for dx in range(-k, k + 1): out &= np.roll(np.roll(m, dy, 0), dx, 1)
    return out
ROLES = {'shell': (255, 0, 0), 'frame': (0, 255, 0), 'grip': (0, 0, 255), 'screen': (255, 255, 255)}
res = {}
for cam in ('front', 'oblique', 'work'):
    mk = np.asarray(Image.open(os.path.join(R, 'mask_%s.png' % cam)).convert('RGB')).astype(int); yo, yc = Y(os.path.join(R, 'original_%s.png' % cam)), Y(os.path.join(R, 'c1_%s.png' % cam))
    res[cam] = {}
    for role, rgb in ROLES.items():
        m = erode((np.abs(mk - rgb).sum(axis=2) < 60)); n = int(m.sum())
        if n < 50: res[cam][role] = {'pixels': n}; continue
        o, c = yo[m], yc[m]; thr = o.mean() + 2 * o.std()
        res[cam][role] = {'pixels': n, 'meanOriginal': round(float(o.mean()), 4), 'meanCandidate': round(float(c.mean()), 4), 'meanChangePct': round(float((c.mean() / o.mean() - 1) * 100), 1),
                          'stdOriginal': round(float(o.std()), 4), 'stdCandidate': round(float(c.std()), 4), 'highlightShareOriginal': round(float((o > thr).mean() * 100), 2),
                          'highlightShareCandidate': round(float((c > thr).mean() * 100), 2), 'p99Original': round(float(np.percentile(o, 99)), 4), 'p99Candidate': round(float(np.percentile(c, 99)), 4)}
    face = erode(np.asarray(Image.open(os.path.join(R, 'mask_%s.png' % cam)).convert('RGB')).sum(axis=2) > 150)      # every console part (screen placeholder is held out)
    res[cam]['face'] = {'pixels': int(face.sum()), 'paleSharePctOriginal': round(float((yo[face] > 0.3).mean() * 100), 1), 'paleSharePctCandidate': round(float((yc[face] > 0.3).mean() * 100), 1),
                        'shellToFrameOriginal': round(res[cam]['shell']['meanOriginal'] / res[cam]['frame']['meanOriginal'], 2),
                        'shellToFrameCandidate': round(res[cam]['shell']['meanCandidate'] / res[cam]['frame']['meanCandidate'], 2)}
    nm = (np.asarray(Image.open(os.path.join(R, 'mask_%s.png' % cam)).convert('RGB')).sum(axis=2) < 30)
    res[cam]['outside'] = {'maxAbsDiff8bit': int(np.abs(np.asarray(Image.open(os.path.join(R, 'original_%s.png' % cam)).convert('RGB')).astype(int)
                                                       - np.asarray(Image.open(os.path.join(R, 'c1_%s.png' % cam)).convert('RGB')).astype(int))[erode(nm, 6)].max())}
json.dump(res, open(OUTP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for cam, v in res.items(): print(cam, json.dumps(v, ensure_ascii=False))
