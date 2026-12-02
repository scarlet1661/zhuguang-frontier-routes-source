# TL26 rest cabin bunks A, formal (Claude): figures.
#   R4_r3_stand_before_after.png   the R3 standing view, before | after (the now / A frames of preview-rest-cabin-bunks, SHA256 equal: the asset is the study A point for point)
#   R4_foot_before_after.png       the foot-end close-up, before | after (same source)
#   R4_grey_before_after.png       grey sheet, rows: foot end (bunks alone), back (bunks alone, hull hidden), mount (whole ship, under the upper bunk); columns before | after
# Usage: python r4_figs.py <study raw dir> <grey raw dir> <out dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
SR, GR, OUT = sys.argv[1:4]; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
SRC = '图像来源：Blender CPU 渲染（Claude），不是客户端实拍 · P0 预览灯组（休息舱顶灯）· 曝光 0 · 装船前 = 当前累计装配（Interior_Crew 45b3c05f）· 装船后 = 本件（Interior_Crew 33f0efbb）'
def pair(a, b, title, cam, fn, W1=1024):
    H1 = W1 * 9 // 16; G = 12; im = Image.new('RGB', (2 * W1 + 3 * G, 56 + 44 + H1 + 84), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, (p, lab) in enumerate(((a, '装船前（原状）'), (b, '装船后（A 壁挂上下铺）'))):
        x = G + k * (W1 + G); d.text((x + 4, 62), lab, font=F(22), fill=YEL if k else INK); im.paste(Image.open(p).convert('RGB').resize((W1, H1), Image.LANCZOS), (x, 100))
    d.text((G, im.height - 72), cam, font=F(18), fill=SUB); d.text((G, im.height - 40), SRC, font=F(18), fill=SUB); im.save(os.path.join(OUT, fn)); print(fn, im.size)
pair(os.path.join(SR, 'M1_r3_stand_mat_now.png'), os.path.join(SR, 'M1_r3_stand_mat_A.png'), '听澜 TL-26 · 休息舱上下铺 A 正式件 · R3 站位装船前后（同机位、同光照）',
     '机位：R3 第二个路点 (110, −270)，休息舱门内侧，站姿眼高 162，看向 (−30, −400, 92)，hfov 83。可步行到，但不是工程已有的机位：现有客户端机位都看不到铺位', 'R4_r3_stand_before_after.png')
pair(os.path.join(SR, 'M1_foot_close_mat_now.png'), os.path.join(SR, 'M1_foot_close_mat_A.png'), '听澜 TL-26 · 休息舱上下铺 A 正式件 · 床尾斜视近景装船前后',
     '近景机位：作者机位，从通道一侧斜看床尾，眼点 (118, −318, 150) → 目标 (48, −388, 100)，hfov 60', 'R4_foot_before_after.png')
ROWS = [('grey_end', '床尾端面（只显示铺位件，船体隐藏）：挑梁变截面、梯柱、两级踏脚、黄色抓手的走向', '眼点 (440, −380, 112) → (−50, −410, 96)，hfov 44'),
        ('grey_back', '背面（从舷壁外看，船体隐藏）：三块梁根压板、靠墙软垫、床垫靠墙边', '眼点 (−40, −780, 120) → (−50, −405, 95)，hfov 44'),
        ('grey_mount', '安装处（整船灰模，从通道低处仰看上铺下方）：梁根压板贴在内衬上，梁从压板挑出', '眼点 (−5, −338, 62) → (−55, −458, 118)，hfov 58')]
W1 = 960; H1 = 540; G = 12; RH = 40 + H1 + 30; im = Image.new('RGB', (2 * W1 + 3 * G, 60 + 40 + len(ROWS) * RH + 50), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '听澜 TL-26 · 休息舱上下铺 A 正式件 · 灰模装船前后（左 = 装船前，右 = 装船后）', font=F(26), fill=INK)
for r, (shot, lab, cam) in enumerate(ROWS):
    y = 60 + r * RH; d.text((G + 4, y + 8), lab, font=F(20), fill=YEL)
    for k, tag in enumerate(('prev', 'cand')):
        im.paste(Image.open(os.path.join(GR, 'M1_%s_grey_%s.png' % (shot, tag))).convert('RGB').resize((W1, H1), Image.LANCZOS), (G + k * (W1 + G), y + 40))
    d.text((G + 4, y + 40 + H1 + 4), cam + ' · ' + ('装船前' + ' | ' + '装船后'), font=F(16), fill=SUB)
d.text((G, im.height - 40), 'Blender CPU 灰模渲染（Claude），黏土灰、P0 预览灯组，不是客户端实拍 · 装船前 = 当前累计装配，装船后 = 本件', font=F(18), fill=SUB)
im.save(os.path.join(OUT, 'R4_grey_before_after.png')); print('R4_grey_before_after.png', im.size)
