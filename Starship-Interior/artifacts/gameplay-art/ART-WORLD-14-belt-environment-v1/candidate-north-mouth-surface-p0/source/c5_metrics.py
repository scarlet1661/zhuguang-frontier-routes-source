import sys, os, json, numpy as np
from PIL import Image
D = sys.argv[1]; out = {}
for cam in ('approach-near', 'berth-wide'):
    b = np.asarray(Image.open(os.path.join(D, 'north-wall_%s_before_720.png' % cam)).convert('RGB'), float); a = np.asarray(Image.open(os.path.join(D, 'north-wall_%s_after_720.png' % cam)).convert('RGB'), float)
    lb = b @ [0.2126, 0.7152, 0.0722]; la = a @ [0.2126, 0.7152, 0.0722]; d = np.abs(la - lb); m = d > 6
    ys, xs = np.where(m); out[cam] = {'pixelsChangedOver6': int(m.sum()), 'box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if m.any() else None, 'medianLumaInChanged': {'before': round(float(np.median(lb[m])), 1), 'after': round(float(np.median(la[m])), 1)} if m.any() else None}
    if cam == 'berth-wide':
        r = (slice(80, 260), slice(480, 900)); out[cam]['benchRegion480_80_900_260'] = {'meanLumaBefore': round(float(lb[r].mean()), 1), 'meanLumaAfter': round(float(la[r].mean()), 1), 'p95After': round(float(np.percentile(la[r], 95)), 1)}
print(json.dumps(out, indent=1)); json.dump(out, open(os.path.join(D, 'frame-metrics.json'), 'w'), indent=1)
