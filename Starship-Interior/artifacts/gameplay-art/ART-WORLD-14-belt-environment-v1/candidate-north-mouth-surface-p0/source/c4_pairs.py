import sys, os
from PIL import Image, ImageDraw, ImageFont
D = sys.argv[1]; F = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 18)
for cam, title in (('approach-near', '734 米进港'), ('berth-wide', '靠泊回望')):
    b = Image.open(os.path.join(D, 'north-wall_%s_before_720.png' % cam)).convert('RGB'); a = Image.open(os.path.join(D, 'north-wall_%s_after_720.png' % cam)).convert('RGB')
    s = Image.new('RGB', (1280 * 2 + 12, 720 + 40), (24, 27, 32)); d = ImageDraw.Draw(s); s.paste(b, (0, 40)); s.paste(a, (1292, 40))
    d.text((10, 8), '%s · 前：北壁单一灰模' % title, font=F, fill=(235, 235, 235)); d.text((1302, 8), '%s · 后：北壁分天然岩 / 采切面槽 + 母岩同规则 UV0（CPU，槽用同尺度程序纹理代替照片）' % title, font=F, fill=(235, 235, 235))
    s.save(os.path.join(D, 'north-wall_%s_pair_720.png' % cam), optimize=True)
print('ok')
