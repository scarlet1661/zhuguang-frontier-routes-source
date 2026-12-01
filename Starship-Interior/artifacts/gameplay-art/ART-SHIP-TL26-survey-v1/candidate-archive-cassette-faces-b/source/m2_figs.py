# TL26 archive rack cassette faces B rolled out (Claude): one before | after figure per camera (same camera, light, exposure and size), original 1280 x 720 frames.
#   M2_turn_before_after.png, M2_near_before_after.png, M2_oblique_before_after.png
# Usage: python m2_figs.py <raw dir> <out dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
RAW, OUT = sys.argv[1:3]; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
NOTE = '作者图（Claude）· Blender CPU 渲染，非客户端实拍 · B3 原光照、曝光 0 · 14 只静态匣换成 B 面（短桥拉手、冲压座、黄色仅在解锁扳机）· 活动母件、导轨、岩芯与通道不变'
for shot, title, out in (('archive_turn', 'B2_06_archive_turn 原机位：分析员站位看整架', 'M2_turn_before_after.png'), ('archive_near', 'B2_06_archive_near 原机位：架前近看', 'M2_near_before_after.png'),
                         ('rack_oblique', '架子左前角斜看：架口、拉手、匣面的前后层次', 'M2_oblique_before_after.png')):
    ims = [Image.open(os.path.join(RAW, 'M1_%s_mat_%s.png' % (shot, v))).convert('RGB') for v in ('now', 'B')]; G = 12; T = 56; L = 38; W, H = ims[0].size
    im = Image.new('RGB', (2 * W + 3 * G, T + L + H + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), '听澜 TL-26 · 留样架匣面 B 铺开 · ' + title + '（同机位、同曝光、同画幅）', font=F(26), fill=INK)
    for k, lab in enumerate(('改前（静态匣：平面 + 黄色小拉手块）', '改后（全部 14 只静态匣为 B 面）')):
        x = G + k * (W + G); d.text((x + 4, T + 4), lab, font=F(22), fill=YEL if k else INK); im.paste(ims[k], (x, T + L))
    d.text((G, im.height - 36), NOTE, font=F(19), fill=SUB); im.save(os.path.join(OUT, out)); print(out, im.size)
