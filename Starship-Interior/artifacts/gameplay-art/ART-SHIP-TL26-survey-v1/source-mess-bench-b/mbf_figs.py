# TL26 mess bench B, formal (Claude): figures.
#   MBF_full_before_after.png   the standing view, before | after (the now / B frames of preview-mess-bench: same builder r4_build_bl, same pieces)
#   MBF_low_before_after.png    the low table-edge oblique, before | after (same source)
#   MBF_grey_before_after.png   grey sheet, rows: low oblique (study frames), root (whole ship, under the seat), back (table and bench alone, hull hidden), bench end (whole ship)
# Usage: python mbf_figs.py <study raw dir> <grey raw dir> <out dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
SR, GR, OUT = sys.argv[1:4]; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
SRC = '图像来源：Blender CPU 渲染（Claude），不是客户端实拍 · P0 预览灯组 · 曝光 0 · 装船前 = 当前累计装配（Interior_Crew b684ae82）· 装船后 = 本件（悬臂长凳 B）'
def pair(a, b, title, cam, fn, W1=1024):
    H1 = W1 * 9 // 16; G = 12; im = Image.new('RGB', (2 * W1 + 3 * G, 56 + 44 + H1 + 84), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, (p, lab) in enumerate(((a, '装船前（原状灰模方盒）'), (b, '装船后（B 悬臂长凳）'))):
        x = G + k * (W1 + G); d.text((x + 4, 62), lab, font=F(22), fill=YEL if k else INK); im.paste(Image.open(p).convert('RGB').resize((W1, H1), Image.LANCZOS), (x, 100))
    d.text((G, im.height - 72), cam, font=F(18), fill=SUB); d.text((G, im.height - 40), SRC, font=F(18), fill=SUB); im.save(os.path.join(OUT, fn)); print(fn, im.size)
os.makedirs(OUT, exist_ok=True)
pair(os.path.join(SR, 'M1_full_look_now.png'), os.path.join(SR, 'M1_full_look_B.png'), '听澜 TL-26 · 值班室舷窗下长凳 B 正式件 · 站姿装船前后（同机位、同光照）',
     '机位：餐桌选稿的站姿原机位 (300, −240, 162) → (565, −400, 80)，hfov 70；不是工程已有的机位', 'MBF_full_before_after.png')
pair(os.path.join(SR, 'M1_low_look_now.png'), os.path.join(SR, 'M1_low_look_B.png'), '听澜 TL-26 · 值班室舷窗下长凳 B 正式件 · 桌边斜低机位装船前后',
     '作者机位：餐桌后端外侧离地 85 cm，眼点 (350, −330, 85) → (475, −432, 30)，hfov 60', 'MBF_low_before_after.png')
ROWS = [(SR, 'M1_lowgrey_grey_%s.png', ('now', 'B'), '桌边斜低机位（全部中灰）：坐垫、靠垫和舷壁的收口，座板折边，近端支座', '眼点 (350, −330, 85) → (475, −432, 30)，hfov 60'),
        (GR, 'M1_grey_root_grey_%s.png', ('prev', 'cand'), '安装根部（整船灰模，通道低处看凳下）：两块 2.4 cm 支座板、石墨墙板和螺栓，凳下地面全空', '眼点 (430, −345, 25) → (500, −445, 20)，hfov 62'),
        (GR, 'M1_grey_back_grey_%s.png', ('prev', 'cand'), '背面（从舷壁外看，只显示餐桌和长凳）：靠垫和墙板顺舷壁线', '眼点 (500, −790, 60) → (500, −430, 40)，hfov 46'),
        (GR, 'M1_grey_end_grey_%s.png', ('prev', 'cand'), '长凳靠备餐台一端（整船灰模）：座板 1.2 面板和 4.5 下折、坐垫挑出 2 cm、远端支座和螺栓', '眼点 (612, −365, 70) → (565, −430, 36)，hfov 50')]
W1 = 960; H1 = 540; G = 12; RH = 40 + H1 + 30; im = Image.new('RGB', (2 * W1 + 3 * G, 60 + 40 + len(ROWS) * RH + 50), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '听澜 TL-26 · 值班室舷窗下长凳 B 正式件 · 灰模装船前后（左 = 装船前，右 = 装船后）', font=F(26), fill=INK)
for r, (root, pat, tags, lab, cam) in enumerate(ROWS):
    y = 60 + r * RH; d.text((G + 4, y + 8), lab, font=F(20), fill=YEL)
    for k, tag in enumerate(tags): im.paste(Image.open(os.path.join(root, pat % tag)).convert('RGB').resize((W1, H1), Image.LANCZOS), (G + k * (W1 + G), y + 40))
    d.text((G + 4, y + 40 + H1 + 4), cam + ' · 装船前 | 装船后', font=F(16), fill=SUB)
d.text((G, im.height - 40), 'Blender CPU 灰模渲染（Claude），P0 预览灯组，不是客户端实拍 · 斜低机位一行取自 preview-mess-bench 原帧 · 装船前 = 当前累计装配，装船后 = 本件', font=F(18), fill=SUB)
im.save(os.path.join(OUT, 'MBF_grey_before_after.png')); print('MBF_grey_before_after.png', im.size)
