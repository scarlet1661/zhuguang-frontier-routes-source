# TL26 rest cabin wash cell B, formal (Claude): figures.
#   WCF_full_before_after.png    the R3 standing view, before | after (the now / B frames of preview-rest-wash-cell: same builder r4_build_bl, same pieces)
#   WCF_close_before_after.png   the close-up, before | after (same source)
#   WCF_grey_before_after.png    grey sheet, rows: R3 standing view, toe recess, front (wash pieces alone, hull hidden), the user's own eye on the pad
# Usage: python -B wcf_figs.py <study raw dir> <grey raw dir> <out dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
SR, GR, OUT = sys.argv[1:4]; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
SRC = '图像来源：Blender CPU 渲染（Claude），不是客户端实拍 · P0 预览灯组 · 曝光 0 · 装船前 = 当前累计装配（Interior_Crew 5063baba）· 装船后 = 本件（洗漱位 B 一体浅盆）'
def pair(a, b, title, cam, fn, W1=1024):
    H1 = W1 * 9 // 16; G = 12; im = Image.new('RGB', (2 * W1 + 3 * G, 56 + 44 + H1 + 84), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, (p, lab) in enumerate(((a, '装船前（原状灰模方盒）'), (b, '装船后（B 一体浅盆 + 两侧挡水板）'))):
        x = G + k * (W1 + G); d.text((x + 4, 62), lab, font=F(22), fill=YEL if k else INK); im.paste(Image.open(p).convert('RGB').resize((W1, H1), Image.LANCZOS), (x, 100))
    d.text((G, im.height - 72), cam, font=F(18), fill=SUB); d.text((G, im.height - 40), SRC, font=F(18), fill=SUB); im.save(os.path.join(OUT, fn)); print(fn, im.size)
os.makedirs(OUT, exist_ok=True)
pair(os.path.join(SR, 'M1_full_look_now.png'), os.path.join(SR, 'M1_full_look_B.png'), '听澜 TL-26 · 休息舱洗漱位 B 正式件 · R3 站姿装船前后（同机位、同光照）',
     '机位：选稿全幅 R3 休息舱门内路点 (110, −270, 162) → (−125, −140, 75)，hfov 70；作者机位，不是工程已有机位', 'WCF_full_before_after.png')
pair(os.path.join(SR, 'M1_close_look_now.png'), os.path.join(SR, 'M1_close_look_B.png'), '听澜 TL-26 · 休息舱洗漱位 B 正式件 · 近景装船前后',
     '作者机位：眼点 (−15, −210, 148) → (−125, −140, 100)，hfov 55', 'WCF_close_before_after.png')
ROWS = [('M1_grey_full_grey_%s.png', 'R3 站姿机位（整船灰模）：管井、浅盆、两侧挡水板、盆下柜体和站垫', '眼点 (110, −270, 162) → (−125, −140, 75)，hfov 70'),
        ('M1_grey_toe_grey_%s.png', '踢脚凹（整船灰模，低处）：柜体下 8 × 10 凹口、石墨踢脚板、格栅站垫', '眼点 (−20, −205, 32) → (−120, −140, 10)，hfov 60'),
        ('M1_grey_front_grey_%s.png', '正面（只显示洗漱位件，船壳和内衬隐藏，从前往后看）：画面左边（右舷）管井和侧板的边沿着弧形墙线', '眼点 (150, −132, 100) → (−150, −132, 100)，hfov 64'),
        ('M1_grey_user_grey_%s.png', '使用者视角（整船灰模，站在垫上低头）：出水口在盆上方、浅盆和两侧挡水板（地漏只高出盆底 0.1–0.2，灰模里看不出，见材质近景）', '眼点 (−62, −141, 160) → (−130, −141, 96)，hfov 60')]
W1 = 960; H1 = 540; G = 12; RH = 40 + H1 + 30; im = Image.new('RGB', (2 * W1 + 3 * G, 60 + 40 + len(ROWS) * RH + 50), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '听澜 TL-26 · 休息舱洗漱位 B 正式件 · 灰模装船前后（左 = 装船前，右 = 装船后）', font=F(26), fill=INK)
for r, (pat, lab, cam) in enumerate(ROWS):
    y = 60 + r * RH; d.text((G + 4, y + 8), lab, font=F(20), fill=YEL)
    for k, tag in enumerate(('prev', 'cand')): im.paste(Image.open(os.path.join(GR, pat % tag)).convert('RGB').resize((W1, H1), Image.LANCZOS), (G + k * (W1 + G), y + 40))
    d.text((G + 4, y + 40 + H1 + 4), cam + ' · 装船前 | 装船后', font=F(16), fill=SUB)
d.text((G, im.height - 40), 'Blender CPU 灰模渲染（Claude），P0 预览灯组，不是客户端实拍 · 装船前 = 当前累计装配，装船后 = 本件', font=F(18), fill=SUB)
im.save(os.path.join(OUT, 'WCF_grey_before_after.png')); print('WCF_grey_before_after.png', im.size)
