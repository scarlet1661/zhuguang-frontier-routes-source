import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
D = sys.argv[1]; b = Image.open(os.path.join(D, 'workface_berth-wide_before_720.png')).convert('RGB'); a = Image.open(os.path.join(D, 'workface_berth-wide_after_720.png')).convert('RGB')
lb = np.asarray(b, float) @ [0.2126, 0.7152, 0.0722]; la = np.asarray(a, float) @ [0.2126, 0.7152, 0.0722]; m = np.abs(la - lb) > 6; ys, xs = np.where(m)
print('changed px', int(m.sum()), 'box', (xs.min(), ys.min(), xs.max(), ys.max()) if m.any() else None, 'roi mean before/after', round(lb[102:204, 720:882].mean(), 1), round(la[102:204, 720:882].mean(), 1))
c = Image.new('RGB', (1280 + 12 + 1280, 760), (24, 27, 32)); d = ImageDraw.Draw(c); F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18); c.paste(b, (0, 40)); c.paste(a, (1292, 40))
d.text((10, 8), '泊位回望 720p · 前：MAIN622 北壁', font=F, fill=(235, 235, 235)); d.text((1302, 8), '泊位回望 720p · 后：采台缺口（错开的平整采面 + 天然岩肩）· CPU 设计光，非游戏光照', font=F, fill=(235, 235, 235)); c.save(os.path.join(D, 'workface_berth-wide_pair_720.png'), optimize=True)
cr = Image.new('RGB', ((882 - 640) * 3 * 2 + 12, (240 - 60) * 3), (24, 27, 32)); cr.paste(b.crop((640, 60, 882, 240)).resize(((882 - 640) * 3, 180 * 3), Image.LANCZOS), (0, 0)); cr.paste(a.crop((640, 60, 882, 240)).resize(((882 - 640) * 3, 180 * 3), Image.LANCZOS), ((882 - 640) * 3 + 12, 0)); cr.save(os.path.join(D, 'workface_crop_3x.png'))
