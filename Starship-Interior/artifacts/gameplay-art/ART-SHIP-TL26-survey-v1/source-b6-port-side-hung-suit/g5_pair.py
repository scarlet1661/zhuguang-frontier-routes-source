# TL26-BATCH-05 (Claude): two frames side by side with captions (author image). Usage: python g5_pair.py <out png> <title> <left png> <left label> <right png> <right label> [crop x0 y0 x1 y1] [scale]
import sys
from PIL import Image, ImageDraw, ImageFont
out, title, lp, ll, rp, rl = sys.argv[1:7]; crop = tuple(int(v) for v in sys.argv[7:11]) if len(sys.argv) > 10 else None; sc = float(sys.argv[11]) if len(sys.argv) > 11 else 1.0
def font(sz):
    for f in (r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simhei.ttf'):
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default()
A, Bm = [Image.open(p).convert('RGB') for p in (lp, rp)]
if crop: A, Bm = A.crop(crop), Bm.crop(crop)
if sc != 1.0: A, Bm = [im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS) for im in (A, Bm)]
G, T, C = 12, 54, 44; W = A.width + Bm.width + G; H = T + A.height + C; im = Image.new('RGB', (W, H), (24, 26, 28)); d = ImageDraw.Draw(im); im.paste(A, (0, T)); im.paste(Bm, (A.width + G, T))
d.text((14, 12), title, font=font(24), fill=(236, 236, 232)); d.text((14, T + A.height + 8), ll, font=font(22), fill=(236, 236, 232)); d.text((A.width + G + 14, T + A.height + 8), rl, font=font(22), fill=(236, 236, 232)); im.save(out); print('pair', out, im.size)
