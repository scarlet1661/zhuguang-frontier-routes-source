import sys, numpy as np
from PIL import Image
a = Image.open(sys.argv[1]).convert('RGB'); b = Image.open(sys.argv[2]).convert('RGB'); x0, y0, x1, y1 = 715, 225, 795, 305
w, h = x1 - x0, y1 - y0; o = Image.new('RGB', (w * 10 + 10, h * 5)); o.paste(a.crop((x0, y0, x1, y1)).resize((w * 5, h * 5), Image.NEAREST), (0, 0)); o.paste(b.crop((x0, y0, x1, y1)).resize((w * 5, h * 5), Image.NEAREST), (w * 5 + 10, 0)); o.save(sys.argv[3])
A = np.asarray(a).astype(int)[y0:y1, x0:x1]
for yy in range(0, h, 8): print(y0 + yy, ' '.join('%d,%d,%d' % tuple(A[yy, xx]) for xx in range(0, w, 10)))
