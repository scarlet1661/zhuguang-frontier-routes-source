# native-size side by side (no scaling): original | composite, crop box, for judging at 1x
import sys
from PIL import Image
a = Image.open(sys.argv[1]).convert('RGB'); b = Image.open(sys.argv[2]).convert('RGB'); x0, y0, x1, y1 = [int(v) for v in sys.argv[4:8]] if len(sys.argv) > 7 else (700, 120, 1280, 560)
w, h = x1 - x0, y1 - y0; o = Image.new('RGB', (w * 2 + 8, h), (0, 0, 0)); o.paste(a.crop((x0, y0, x1, y1)), (0, 0)); o.paste(b.crop((x0, y0, x1, y1)), (w + 8, 0)); o.save(sys.argv[3])
