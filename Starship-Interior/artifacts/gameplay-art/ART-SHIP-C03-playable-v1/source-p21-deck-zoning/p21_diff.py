# ART-SHIP-C03 candidate-p21-deck-zoning (Claude): numbers for the aisle before / after pair (720p). Pixel numbers are a record, not the benefit.
# Usage: python p21_diff.py <work dir>
import sys, os, json
import numpy as np
from PIL import Image
W = sys.argv[1]; R = {}
a = np.asarray(Image.open(os.path.join(W, 'views', 'C03P21_aisle_before.png')).convert('RGB')).astype(np.int16); b = np.asarray(Image.open(os.path.join(W, 'views', 'C03P21_aisle_after.png')).convert('RGB')).astype(np.int16)
d = np.abs(a - b).max(2); ch = d > 6; ys, xs = np.nonzero(ch)
R['aisle'] = {'pixels': int(d.size), 'changedOver6': int(ch.sum()), 'changedShare': round(float(ch.mean()), 4), 'changedOver24': int((d > 24).sum()),
              'changedBox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None}
json.dump(R, open(os.path.join(W, 'visual-diff.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('P21_DIFF', json.dumps(R))
