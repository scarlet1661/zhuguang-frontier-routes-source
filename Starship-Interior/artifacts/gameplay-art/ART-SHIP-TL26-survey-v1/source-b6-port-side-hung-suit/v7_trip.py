# TL26 vestibule, port side study (Claude): frames side by side at original size with one title and a label under each. Usage: python v7_trip.py <out png> <title> <crop x0,y0,x1,y1> <png>=<label> [<png>=<label> ...]
import sys
from PIL import Image, ImageDraw, ImageFont
out, title, crop = sys.argv[1], sys.argv[2], tuple(int(v) for v in sys.argv[3].split(','))
def font(sz):
    for f in (r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simhei.ttf'):
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default()
T = [(Image.open(a.split('=', 1)[0]).convert('RGB').crop(crop), a.split('=', 1)[1]) for a in sys.argv[4:]]; G, HT, HC = 10, 54, 44; w, h = T[0][0].size
im = Image.new('RGB', (len(T) * w + (len(T) - 1) * G, HT + h + HC), (24, 26, 28)); d = ImageDraw.Draw(im); d.text((14, 12), title, font=font(24), fill=(236, 236, 232))
for k, (t, lab) in enumerate(T): im.paste(t, (k * (w + G), HT)); d.text((k * (w + G) + 14, HT + h + 8), lab, font=font(22), fill=(236, 236, 232))
im.save(out); print('trip', out, im.size)
