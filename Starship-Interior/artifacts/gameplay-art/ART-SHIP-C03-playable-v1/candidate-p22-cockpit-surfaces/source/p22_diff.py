# ART-SHIP-C03 candidate-p22-cockpit-surfaces (Claude): numbers for the two 720p pairs. Pixel numbers are a record, not the benefit.
# Usage: python p22_diff.py <work dir>
import sys, os, json
import numpy as np
from PIL import Image
W = sys.argv[1]; R = {}
for v in ('approach', 'seated'):
    a = np.asarray(Image.open(os.path.join(W, 'views', 'C03P22_%s_before.png' % v)).convert('RGB')).astype(np.int16); b = np.asarray(Image.open(os.path.join(W, 'views', 'C03P22_%s_after.png' % v)).convert('RGB')).astype(np.int16)
    d = np.abs(a - b).max(2); ch = d > 6; ys, xs = np.nonzero(ch); l = lambda x: (x / 255.0) @ [0.2126, 0.7152, 0.0722]
    R[v] = {'pixels': int(d.size), 'changedOver6': int(ch.sum()), 'changedShare': round(float(ch.mean()), 4), 'changedOver24': int((d > 24).sum()),
            'changedBox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None,
            'meanLumaInChanged': [round(float(l(a[ch]).mean()), 3), round(float(l(b[ch]).mean()), 3)] if ch.any() else None}
json.dump(R, open(os.path.join(W, 'visual-diff.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('P22_DIFF', json.dumps(R))
