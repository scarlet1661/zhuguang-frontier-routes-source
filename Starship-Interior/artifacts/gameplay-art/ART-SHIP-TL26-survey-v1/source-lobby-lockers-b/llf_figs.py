# TL26 lobby lockers B, formal (Claude): figures.
#   LLF_full_before_after.png    the standing view, before | after (the now / B frames of preview-lobby-lockers: same builder r4_build_bl, same pieces)
#   LLF_close_before_after.png   the oblique side close-up, before | after (same source)
#   LLF_grey_before_after.png    grey sheet, rows: standing view, toe recess (whole ship), side (locker pieces alone, hull hidden), niche (whole ship)
# Usage: python llf_figs.py <study raw dir> <grey raw dir> <out dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
SR, GR, OUT = sys.argv[1:4]; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
SRC = '图像来源：Blender CPU 渲染（Claude），不是客户端实拍 · P0 预览灯组 · 曝光 0 · 装船前 = 当前累计装配（Interior_Crew f96af800）· 装船后 = 本件（储物柜 B 快取龛）'
def pair(a, b, title, cam, fn, W1=1024):
    H1 = W1 * 9 // 16; G = 12; im = Image.new('RGB', (2 * W1 + 3 * G, 56 + 44 + H1 + 84), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, (p, lab) in enumerate(((a, '装船前（原状灰模方盒）'), (b, '装船后（B 门口侧快取龛 + 值班袋）'))):
        x = G + k * (W1 + G); d.text((x + 4, 62), lab, font=F(22), fill=YEL if k else INK); im.paste(Image.open(p).convert('RGB').resize((W1, H1), Image.LANCZOS), (x, 100))
    d.text((G, im.height - 72), cam, font=F(18), fill=SUB); d.text((G, im.height - 40), SRC, font=F(18), fill=SUB); im.save(os.path.join(OUT, fn)); print(fn, im.size)
os.makedirs(OUT, exist_ok=True)
pair(os.path.join(SR, 'M1_full_look_now.png'), os.path.join(SR, 'M1_full_look_B.png'), '听澜 TL-26 · 休息舱 / 值班室交界储物柜 B 正式件 · 站姿装船前后（同机位、同光照）',
     '机位：选稿站姿 (450, −255, 162) → (255, −424, 80)，hfov 70，R3 通道值班室一侧回望；作者机位，不是工程已有机位', 'LLF_full_before_after.png')
pair(os.path.join(SR, 'M1_close_look_now.png'), os.path.join(SR, 'M1_close_look_B.png'), '听澜 TL-26 · 休息舱 / 值班室交界储物柜 B 正式件 · 前端斜侧近景装船前后',
     '作者机位：眼点 (380, −285, 160) → (262, −420, 105)，hfov 55', 'LLF_close_before_after.png')
ROWS = [('M1_grey_full_grey_%s.png', '站姿机位（整船灰模）：顶盖接墙、前端侧板、门缝和拉口、踢脚凹', '眼点 (450, −255, 162) → (255, −424, 80)，hfov 70'),
        ('M1_grey_toe_grey_%s.png', '踢脚凹（整船灰模，通道低处）：踢脚板退到 y −410.3，端板下角 8 × 10 缺口', '眼点 (370, −330, 32) → (262, −414, 14)，hfov 60'),
        ('M1_grey_side_grey_%s.png', '侧面（只显示柜体件，船壳和内衬隐藏，从前向后看）：端板、顶盖和隔板的背面顺舷壁弧线', '眼点 (620, −430, 78) → (255, −432, 76)，hfov 52'),
        ('M1_grey_niche_grey_%s.png', '快取龛（整船灰模，站在龛前）：3 cm 挡边、龛底、值班袋和提手、龛下柜门', '眼点 (250, −300, 150) → (212, −420, 108)，hfov 50')]
W1 = 960; H1 = 540; G = 12; RH = 40 + H1 + 30; im = Image.new('RGB', (2 * W1 + 3 * G, 60 + 40 + len(ROWS) * RH + 50), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '听澜 TL-26 · 休息舱 / 值班室交界储物柜 B 正式件 · 灰模装船前后（左 = 装船前，右 = 装船后）', font=F(26), fill=INK)
for r, (pat, lab, cam) in enumerate(ROWS):
    y = 60 + r * RH; d.text((G + 4, y + 8), lab, font=F(20), fill=YEL)
    for k, tag in enumerate(('prev', 'cand')): im.paste(Image.open(os.path.join(GR, pat % tag)).convert('RGB').resize((W1, H1), Image.LANCZOS), (G + k * (W1 + G), y + 40))
    d.text((G + 4, y + 40 + H1 + 4), cam + ' · 装船前 | 装船后', font=F(16), fill=SUB)
d.text((G, im.height - 40), 'Blender CPU 灰模渲染（Claude），P0 预览灯组，不是客户端实拍 · 装船前 = 当前累计装配，装船后 = 本件', font=F(18), fill=SUB)
im.save(os.path.join(OUT, 'LLF_grey_before_after.png')); print('LLF_grey_before_after.png', im.size)
