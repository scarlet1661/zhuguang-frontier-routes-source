# TL26 prep wash station drain surface (Claude): figures, now | A | B per camera (same camera, light, exposure and size).
#   W1_starboard_now_A_B.png  B2_05_prep_starboard full frames at 1280 x 720
#   W1_close_top_now_A_B.png  oblique from the front above the drain area (support, water path)
#   W1_close_rim_now_A_B.png  oblique from above the basin (the edge at the basin rim)
# Usage: python w1_wash_figs.py <raw dir> <out dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
RAW, OUT = sys.argv[1:3]; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
LAB = {'now': '现状（盆右四根平行凸条）', 'A': 'A · 与台面齐平的可拆沥水板：浅鞍槽、指扣、板边落在盆沿上', 'B': 'B · 盆右沿折成斜沥水台：压筋托芯、挡边留水口、一整张折板'}
NOTE = 'CPU 预览（Claude）· Blender CPU 渲染，非客户端实拍 · 舱内原材质、B3 原光照、曝光 0 · 两版同一段临时湿岩芯（直径 12.9 cm、长 22 cm）只示范尺度 · 冷藏柜、手套口 A、留样架、通道和碰撞不变'
ld = lambda shot, v: Image.open(os.path.join(RAW, 'M1_%s_mat_%s.png' % (shot, v))).convert('RGB')
for shot, title, out, W1 in (('prep_starboard', 'B2_05_prep_starboard 原机位，正常站姿全幅', 'W1_starboard_now_A_B.png', 1280), ('close_top', '斜上近景：岩芯支承与排水路径（同机位、同尺度）', 'W1_close_top_now_A_B.png', 1024),
                             ('close_rim', '斜上近景：盆沿收边（同机位、同尺度）', 'W1_close_rim_now_A_B.png', 1024)):
    G = 12; T = 56; L = 38; H1 = W1 * 9 // 16
    im = Image.new('RGB', (3 * W1 + 4 * G, T + L + H1 + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), '听澜 TL-26 · 准备间洗样台沥水面选稿 · 现状 / A / B · ' + title, font=F(26), fill=INK)
    for k, v in enumerate(('now', 'A', 'B')):
        x = G + k * (W1 + G); fr = ld(shot, v); d.text((x + 4, T + 4), LAB[v], font=F(21 if W1 < 1280 else 22), fill=YEL if v != 'now' else INK); im.paste(fr if W1 == 1280 else fr.resize((W1, H1), Image.LANCZOS), (x, T + L))
    d.text((G, im.height - 36), NOTE, font=F(19), fill=SUB); im.save(os.path.join(OUT, out)); print(out, im.size)
