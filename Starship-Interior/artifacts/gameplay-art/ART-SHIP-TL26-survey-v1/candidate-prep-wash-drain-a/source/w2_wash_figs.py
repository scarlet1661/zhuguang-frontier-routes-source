# TL26 prep wash station drain board A, formal (Claude): before | after figures per camera (same camera, light, exposure and size). The frames are the study's now / A frames:
# the A geometry is the chosen study A point for point, so they show this asset (the temporary demo core stays in the after frames, for scale only).
#   W2_starboard_before_after.png (B2_05_prep_starboard, 1280 x 720), W2_close_top_before_after.png, W2_close_rim_before_after.png
# Usage: python w2_wash_figs.py <raw dir> <out dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
RAW, OUT = sys.argv[1:3]; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
NOTE = '作者图（Claude）· Blender CPU 渲染，非客户端实拍 · 舱内原材质、B3 原光照、曝光 0 · 临时湿岩芯只示范尺度，不在 FBX 里 · 冷藏柜、手套口 A、留样架、通道和碰撞不变'
for shot, title, out, W1 in (('prep_starboard', 'B2_05_prep_starboard 原机位，正常站姿', 'W2_starboard_before_after.png', 1280), ('close_top', '斜上近景：岩芯支承与排水', 'W2_close_top_before_after.png', 1280),
                             ('close_rim', '斜上近景：盆沿收边', 'W2_close_rim_before_after.png', 1280)):
    ims = [Image.open(os.path.join(RAW, 'M1_%s_mat_%s.png' % (shot, v))).convert('RGB') for v in ('now', 'A')]; G = 12; T = 56; L = 38; H = 720
    im = Image.new('RGB', (2 * W1 + 3 * G, T + L + H + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), '听澜 TL-26 · 洗样台沥水板 A 正式件 · ' + title + '（同机位、同曝光、同画幅）', font=F(26), fill=INK)
    for k, lab in enumerate(('改前（盆右四根平行凸条）', '改后（与台面齐平的可拆沥水板：浅鞍槽、指扣、板边搭在盆沿上）')):
        x = G + k * (W1 + G); d.text((x + 4, T + 4), lab, font=F(22), fill=YEL if k else INK); im.paste(ims[k], (x, T + L))
    d.text((G, im.height - 36), NOTE, font=F(19), fill=SUB); im.save(os.path.join(OUT, out)); print(out, im.size)
