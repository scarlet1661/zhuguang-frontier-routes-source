# TL26 prep glovebox glove ports (Claude): figures.
#   G1_work_now_A_B.png  camera 07_prep_gloves, 1280 x 720 originals side by side (now | A | B), under each the two ports cut from the same frame
#   G1_grey_now_A_B.png  grey model: close at the left port and both ports from the front left, rows now / A / B
# Usage: python g1_figs.py <raw dir> <out dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
RAW, OUT = sys.argv[1:3]; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
LAB = {'now': '现状（黑色橡胶圈 + 压环，看不出怎样固定）', 'A': 'A · 折边金属压环把翻出的橡胶袖口压在环下', 'B': 'B · 可拆对开卡箍：内侧铰接，外侧贴壁短扣收紧'}
NOTE = '作者预览（Claude）· Blender CPU 渲染，非客户端实拍 · B3 原光照、曝光 0、舱内原色区 · 底本为匣面 B 的累计 Interior_Sample · 手套、通径（直径 13.7 cm）与工作盘净空不变'
ld = lambda shot, kind, v: Image.open(os.path.join(RAW, 'M1_%s_%s_%s.png' % (shot, kind, v))).convert('RGB')
G = 12; T = 56; L = 38; W, H = 1280, 720; CROP = (230, 370, 1050, 610); cw = W; ch = round((CROP[3] - CROP[1]) * cw / (CROP[2] - CROP[0]))
im = Image.new('RGB', (3 * W + 4 * G, T + L + H + G + 30 + ch + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), '听澜 TL-26 · 准备间手套箱手套口 · 现状 / A / B · B3_07_prep_gloves 原机位，正常工作距离 720p（同曝光、同画幅）', font=F(26), fill=INK)
for k, v in enumerate(('now', 'A', 'B')):
    x = G + k * (W + G); fr = ld('prep_gloves', 'mat', v); d.text((x + 4, T + 4), LAB[v], font=F(22), fill=YEL if v != 'now' else INK); im.paste(fr, (x, T + L)); d.rectangle([x + CROP[0], T + L + CROP[1], x + CROP[2], T + L + CROP[3]], outline=YEL, width=2)
    y = T + L + H + G; d.text((x + 2, y), '同帧放大（框内两只手套口）', font=F(19), fill=SUB); im.paste(fr.crop(CROP).resize((cw, ch), Image.LANCZOS), (x, y + 30)); d.rectangle([x, y + 30, x + cw - 1, y + 30 + ch - 1], outline=YEL, width=2)
d.text((G, im.height - 36), NOTE, font=F(19), fill=SUB); im.save(os.path.join(OUT, 'G1_work_now_A_B.png')); print('G1_work_now_A_B.png', im.size)
w2, h2 = 960, 540; LW = 200
im = Image.new('RGB', (LW + 2 * w2 + 3 * G, T + 34 + 3 * (h2 + G) + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), '听澜 TL-26 · 手套口 · 斜侧灰模对照（同机位、同灯光）', font=F(26), fill=INK)
for c_, t_ in enumerate(('左口近看（左前方）：橡胶、压环 / 卡箍、舱壁的层次', '两只口（左前方）：B 的铰链在两口之间，短扣在外侧')): d.text((LW + G + c_ * (w2 + G) + 4, T), t_, font=F(21), fill=INK)
for r, v in enumerate(('now', 'A', 'B')):
    y = T + 34 + r * (h2 + G); d.multiline_text((G, y + 8), {'now': '现状', 'A': 'A\n折边压环', 'B': 'B\n对开卡箍'}[v], font=F(22), fill=YEL if v != 'now' else SUB, spacing=8)
    for c_, shot in enumerate(('grey_left', 'grey_both')): im.paste(ld(shot, 'grey', v).resize((w2, h2), Image.LANCZOS), (LW + G + c_ * (w2 + G), y))
d.text((G, im.height - 36), '作者灰模（Claude）· Blender CPU 渲染 · 演示用灯光', font=F(19), fill=SUB); im.save(os.path.join(OUT, 'G1_grey_now_A_B.png')); print('G1_grey_now_A_B.png', im.size)
