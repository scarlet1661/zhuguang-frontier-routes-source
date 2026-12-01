# TL26 archive cores (Claude): the two review figures.
#   K1_near_now_A_B.png   camera B2_06_archive_near, cassette at full travel, bars open: now | A | B at the same size, under each the cassette area cut from the same frame
#   K1_fracture_now_A_B.png  the two fracture close views (master | control) per row: now, A, B; each 960 x 540 (downsized from 1280 x 720)
# Usage: python k1_figs.py <raw dir> <out dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
RAW, OUT = sys.argv[1:3]; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
LAB = {'now': '现状（B3 平色岩样）', 'A': 'A · 浅色层理岩芯 · 侧面细层接到新鲜断面', 'B': 'B · 深色细粒岩芯 · 一条浅色矿脉穿过断端'}
NOTE = '作者预览（Claude）· Blender CPU 渲染，非客户端实拍 · B3 原光照、曝光 0 · 匣全抽（28 cm）、两条压条打开 · 托座、压条、抽匣不变 · 主样在左、对照样在右'
ld = lambda shot, v: Image.open(os.path.join(RAW, 'K1_%s_mat_%s.png' % (shot, v))).convert('RGB')
# ---- figure 1: now | A | B at the same size (1024 x 576, downsized from 1280 x 720), under each the cassette area cut from the same frame (original pixels x 1.25)
G = 12; T = 56; L = 38; W1_, H1_ = 1024, 576; CROP = (400, 410, 880, 690); cw = W1_; ch = round((CROP[3] - CROP[1]) * cw / (CROP[2] - CROP[0]))
im = Image.new('RGB', (3 * W1_ + 4 * G, T + L + H1_ + G + 30 + ch + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), '听澜 TL-26 · 留样匣主样与对照岩芯 · 现状 / A / B · B2_06_archive_near 原机位，正常站姿（同曝光、同画幅）', font=F(26), fill=INK)
sx = W1_ / 1280.0
for k, v in enumerate(('now', 'A', 'B')):
    x = G + k * (W1_ + G); fr = ld('archive_near_open', v); d.text((x + 4, T + 4), LAB[v], font=F(22), fill=YEL if v != 'now' else INK); im.paste(fr.resize((W1_, H1_), Image.LANCZOS), (x, T + L))
    d.rectangle([x + CROP[0] * sx, T + L + CROP[1] * sx, x + CROP[2] * sx, T + L + CROP[3] * sx], outline=YEL, width=2)
    y = T + L + H1_ + G; d.text((x + 2, y), '同帧放大（框内）', font=F(19), fill=SUB); im.paste(fr.crop(CROP).resize((cw, ch), Image.LANCZOS), (x, y + 30)); d.rectangle([x, y + 30, x + cw - 1, y + 30 + ch - 1], outline=YEL, width=2)
d.text((G, im.height - 36), NOTE, font=F(19), fill=SUB); im.save(os.path.join(OUT, 'K1_near_now_A_B.png')); print('K1_near_now_A_B.png', im.size)
# ---- figure 2
w2, h2 = 960, 540; LW = 200
im = Image.new('RGB', (LW + 2 * w2 + 3 * G, T + 34 + 3 * (h2 + G) + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), '听澜 TL-26 · 留样匣岩芯 · 断口近景（匣全抽、压条打开，同一光照与曝光）', font=F(26), fill=INK)
for c_, t_ in enumerate(('主样断端（顺层理阶梯断开）', '对照样断端（横切层理，两斜面成脊）')): d.text((LW + G + c_ * (w2 + G) + 4, T), t_, font=F(21), fill=INK)
for r, v in enumerate(('now', 'A', 'B')):
    y = T + 34 + r * (h2 + G); d.multiline_text((G, y + 8), {'now': '现状\nB3 平色岩样', 'A': 'A\n浅色层理', 'B': 'B\n深色细粒\n浅色矿脉'}[v], font=F(22), fill=YEL if v != 'now' else SUB, spacing=8)
    for c_, shot in enumerate(('frac_main', 'frac_ctrl')): im.paste(ld(shot, v).resize((w2, h2), Image.LANCZOS), (LW + G + c_ * (w2 + G), y))
d.text((G, im.height - 36), NOTE, font=F(19), fill=SUB); im.save(os.path.join(OUT, 'K1_fracture_now_A_B.png')); print('K1_fracture_now_A_B.png', im.size)
