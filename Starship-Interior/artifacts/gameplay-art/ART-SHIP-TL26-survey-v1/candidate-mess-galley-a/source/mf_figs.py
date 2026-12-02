# TL26 mess table + galley A, formal (Claude): figures.
#   MF_full_before_after.png   the standing view, before | after (the now / A frames of preview-mess-galley, SHA256 equal: same builder r4_build_bl, same pieces)
#   MF_near_before_after.png   the table-edge close-up, before | after (same source)
#   MF_grey_before_after.png   grey sheet, rows: side (study frames), root (whole ship, under the table), back (kit alone, hull hidden), galley end (whole ship); before | after
# Usage: python mf_figs.py <study raw dir> <grey raw dir> <out dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
SR, GR, OUT = sys.argv[1:4]; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
SRC = '图像来源：Blender CPU 渲染（Claude），不是客户端实拍 · P0 预览灯组 · 曝光 0 · 装船前 = 当前累计装配（Interior_Crew 33f0efbb）· 装船后 = 本件（Interior_Crew b684ae82）'
def pair(a, b, title, cam, fn, W1=1024):
    H1 = W1 * 9 // 16; G = 12; im = Image.new('RGB', (2 * W1 + 3 * G, 56 + 44 + H1 + 84), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, (p, lab) in enumerate(((a, '装船前（原状）'), (b, '装船后（A 短停用餐位）'))):
        x = G + k * (W1 + G); d.text((x + 4, 62), lab, font=F(22), fill=YEL if k else INK); im.paste(Image.open(p).convert('RGB').resize((W1, H1), Image.LANCZOS), (x, 100))
    d.text((G, im.height - 72), cam, font=F(18), fill=SUB); d.text((G, im.height - 40), SRC, font=F(18), fill=SUB); im.save(os.path.join(OUT, fn)); print(fn, im.size)
pair(os.path.join(SR, 'M1_full_look_now.png'), os.path.join(SR, 'M1_full_look_A.png'), '听澜 TL-26 · 值班室餐桌与备餐台 A 正式件 · 站姿装船前后（同机位、同光照）',
     '机位：值班室后端可站点 (300, −240)，站姿眼高 162，看向 (565, −400, 80)，hfov 70；不是工程已有的机位', 'MF_full_before_after.png')
pair(os.path.join(SR, 'M1_near_look_now.png'), os.path.join(SR, 'M1_near_look_A.png'), '听澜 TL-26 · 值班室餐桌与备餐台 A 正式件 · 桌边斜近景装船前后',
     '近景机位：作者机位，通道里站在餐桌靠备餐台一端，眼点 (612, −262, 140) → (566, −396, 80)，hfov 60', 'MF_near_before_after.png')
ROWS = [(SR, 'side', 'M1_side_grey_%s.png', ('now', 'A'), '侧面（中灰，只显示值班室内衬 / 甲板 / 舱壁 / 舷窗和餐桌、备餐件）：桌面折边、台面板厚和挡边、柜体踢脚、吊柜', '眼点 (562, −130, 82) → (562, −420, 82)，hfov 66'),
        (GR, 'root', 'M1_grey_root_grey_%s.png', ('prev', 'cand'), '安装根部（整船灰模，通道低处看桌下）：石墨地板座和四颗螺栓、立柱、十字托板、两根斜撑', '眼点 (585, −292, 38) → (500, −372, 28)，hfov 62'),
        (GR, 'back', 'M1_grey_back_grey_%s.png', ('prev', 'cand'), '背面（从舷壁外看，只显示餐桌、长凳和备餐件）：柜体和吊柜背面顺着舷壁弧面', '眼点 (560, −790, 120) → (560, −410, 92)，hfov 46'),
        (GR, 'end', 'M1_grey_end_grey_%s.png', ('prev', 'cand'), '备餐台端头（整船灰模）：杯托臂根接在柜体端面、台面 4 cm 板厚和圆顶挡边、保温槽沿口', '眼点 (522, −372, 112) → (612, −418, 90)，hfov 56')]
W1 = 960; H1 = 540; G = 12; RH = 40 + H1 + 30; im = Image.new('RGB', (2 * W1 + 3 * G, 60 + 40 + len(ROWS) * RH + 50), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '听澜 TL-26 · 值班室餐桌与备餐台 A 正式件 · 灰模装船前后（左 = 装船前，右 = 装船后）', font=F(26), fill=INK)
for r, (root, shot, pat, tags, lab, cam) in enumerate(ROWS):
    y = 60 + r * RH; d.text((G + 4, y + 8), lab, font=F(20), fill=YEL)
    for k, tag in enumerate(tags): im.paste(Image.open(os.path.join(root, pat % tag)).convert('RGB').resize((W1, H1), Image.LANCZOS), (G + k * (W1 + G), y + 40))
    d.text((G + 4, y + 40 + H1 + 4), cam + ' · 装船前 | 装船后', font=F(16), fill=SUB)
d.text((G, im.height - 40), 'Blender CPU 灰模渲染（Claude），P0 预览灯组，不是客户端实拍 · 侧面一行取自 preview-mess-galley 原帧 · 装船前 = 当前累计装配，装船后 = 本件', font=F(18), fill=SUB)
im.save(os.path.join(OUT, 'MF_grey_before_after.png')); print('MF_grey_before_after.png', im.size)
