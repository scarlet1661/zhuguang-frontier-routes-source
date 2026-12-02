# TL26 prep glovebox glove ports, formal A (Claude): before | after figures (same camera, light, exposure and size), original 1280 x 720 frames.
#   G2_gloves_before_after.png (07_prep_gloves), G2_work_before_after.png (B2_04_prep_work), G2_grey_before_after.png (the two grey obliques, before row / after row)
# Usage: python g2_figs.py <raw dir> <out dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
RAW, OUT = sys.argv[1:3]; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
NOTE = '作者图（Claude）· Blender CPU 渲染，非客户端实拍 · B3 原光照、曝光 0、舱内原色区 · 两只手套口为 A（折边压环），匣面 B、手套、通径与工作盘净空不变'
ld = lambda shot, kind, v: Image.open(os.path.join(RAW, 'M1_%s_%s_%s.png' % (shot, kind, v))).convert('RGB')
for shot, title, out in (('prep_gloves', 'B3_07_prep_gloves 原机位：操作员站在手套箱正前方', 'G2_gloves_before_after.png'), ('prep_work', 'B2_04_prep_work 原机位：操作员在前工作台', 'G2_work_before_after.png')):
    G = 12; T = 56; L = 38; W, H = 1280, 720
    im = Image.new('RGB', (2 * W + 3 * G, T + L + H + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), '听澜 TL-26 · 手套口 A 正式件 · ' + title + '（同机位、同曝光、同画幅）', font=F(26), fill=INK)
    for k, (v, lab) in enumerate((('now', '改前（黑色橡胶圈 + 压环）'), ('A', '改后（翻出的橡胶袖口压在折边压环下）'))):
        x = G + k * (W + G); d.text((x + 4, T + 4), lab, font=F(22), fill=YEL if k else INK); im.paste(ld(shot, 'mat', v), (x, T + L))
    d.text((G, im.height - 36), NOTE, font=F(19), fill=SUB); im.save(os.path.join(OUT, out)); print(out, im.size)
G = 12; T = 56; w2, h2 = 960, 540; LW = 170
im = Image.new('RGB', (LW + 2 * w2 + 3 * G, T + 34 + 2 * (h2 + G) + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), '听澜 TL-26 · 手套口 A 正式件 · 斜侧灰模（同机位、同灯光）', font=F(26), fill=INK)
for c_, t_ in enumerate(('左口近看（左前方）', '两只口（左前方）')): d.text((LW + G + c_ * (w2 + G) + 4, T), t_, font=F(21), fill=INK)
for r, v in enumerate(('now', 'A')):
    y = T + 34 + r * (h2 + G); d.text((G, y + 8), ('改前', '改后 A')[r], font=F(22), fill=YEL if r else SUB)
    for c_, shot in enumerate(('grey_left', 'grey_both')): im.paste(ld(shot, 'grey', v).resize((w2, h2), Image.LANCZOS), (LW + G + c_ * (w2 + G), y))
d.text((G, im.height - 36), '作者灰模（Claude）· Blender CPU 渲染 · 演示用灯光', font=F(19), fill=SUB); im.save(os.path.join(OUT, 'G2_grey_before_after.png')); print('G2_grey_before_after.png', im.size)
