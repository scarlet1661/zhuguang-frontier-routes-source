import json, sys, os
from PIL import Image, ImageDraw, ImageFont
D = sys.argv[1]; R = json.load(open(os.path.join(D, 'eye-report.json'), encoding='utf-8')); F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
im = Image.open(os.path.join(D, 'eye_break_720.png')).convert('RGB'); a = im.copy(); d = ImageDraw.Draw(a, 'RGBA')
op = [tuple(p[:2]) for p in R['openingPx']]; st = [tuple(p[:2]) for p in R['stairPx']]
d.polygon(op, outline=(255, 230, 90), fill=(255, 230, 90, 50)); d.polygon(st, outline=(255, 230, 90))
sh = Image.new('RGB', (1280 * 2 + 24, 720 + 92), (18, 24, 28)); e = ImageDraw.Draw(sh); sh.paste(im, (0, 86)); sh.paste(a, (1304, 86))
e.text((10, 8), '人眼视角（CPU，现装站体灰盒）：站在断点外前坪 (14, 70)，眼高离甲板 1.60 m，FOV 76°，看向连接廊东墙', font=F(22), fill=(240, 240, 240))
e.text((6, 52), '现状：连接廊东侧是整面实墙，没有门洞', font=F(18), fill=(220, 220, 220)); e.text((1310, 52), '标注副本：黄框 = 方案 A 最小开口 2.0 × 2.5 m（y 73–75）与 3 级台阶占地（方案，未建模）', font=F(18), fill=(255, 220, 120))
sh.save(os.path.join(D, 'passage-eye.png')); print('ok', op)
