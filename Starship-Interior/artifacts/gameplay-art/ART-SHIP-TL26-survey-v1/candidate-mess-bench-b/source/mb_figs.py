# TL26 mess bench study (Claude): figures, three columns now | A | B, same camera / exposure / frame per sheet.
#   MB_full_now_A_B.png      the standing frames (camera of preview-mess-galley)
#   MB_low_now_A_B.png       the low table-edge oblique, material preview
#   MB_lowgrey_now_A_B.png   the same oblique, mid grey
# Usage: python mb_figs.py <raw dir> <shots json> <layout json> <out dir>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
RAW, SHJ, LJ, OUT = sys.argv[1:5]; SH = {s['name']: s for s in json.load(open(SHJ, encoding='utf-8'))['shots']}; LAY = json.load(open(LJ, encoding='utf-8')); E = LAY['ergonomics']
F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
SRC = '图像来源：Blender CPU 设计预览（Claude），不是客户端实拍 · P0 预览灯组 · 曝光 0 · 1280×720 原图在 views/raw · 现状 = 当前累计装配（Interior_Crew b684ae82，含餐桌 / 备餐台 A、上下铺 A）'
LAB = {'now': '现状（灰模方盒）', 'A': 'A 贴墙薄壳长凳', 'B': 'B 悬臂长凳'}
DIM = '两版同一坐面：坐垫前沿顶 %.1f（实测 44.9）、比桌面低 %.0f，前沿在桌边后 %.0f cm，大腿到桌边下沿 %.1f；靠垫贴舷壁、压入坐垫 0.3 收口，坐深 %.1f' % (E['seatHeightFront'], E['tableTopAboveSeatCm'], E['seatFrontBehindTableEdgeCm'], E['thighClearanceUnderTableEdgeCm'], E['seatDepthFromBackPadAtZ50Cm'])
def cam(s): return '机位：眼点 (%s) → 目标 (%s)，hfov %s，16:9' % (', '.join('%g' % v for v in s['eye']), ', '.join('%g' % v for v in s['target']), s['hfov'])
def sheet(shot, kind, title, note, fn, W1=840):
    H1 = W1 * 9 // 16; G = 12; im = Image.new('RGB', (3 * W1 + 4 * G, 56 + 44 + H1 + 144), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, tag in enumerate(('now', 'A', 'B')):
        x = G + k * (W1 + G); d.text((x + 4, 62), LAB[tag], font=F(22), fill=YEL if k else INK)
        im.paste(Image.open(os.path.join(RAW, 'M1_%s_%s_%s.png' % (shot, kind, tag))).convert('RGB').resize((W1, H1), Image.LANCZOS), (x, 100))
    d.text((G, im.height - 136), cam(SH[shot]) + ' · ' + note, font=F(18), fill=SUB); d.text((G, im.height - 104), DIM, font=F(18), fill=SUB); d.text((G, im.height - 72), SRC, font=F(18), fill=SUB)
    d.text((G, im.height - 40), '只是选稿预览：未装船、未进 Unreal、未做 GPU 验证（installed / unrealVerified / gpuVerified = false）', font=F(18), fill=SUB); im.save(os.path.join(OUT, fn)); print(fn, im.size)
os.makedirs(OUT, exist_ok=True)
sheet('full', 'look', '听澜 TL-26 · 值班室舷窗下长凳选稿 · 站姿全图（沿用餐桌选稿的站姿原机位，同曝光、同画幅）', '值班室后端可站点，站姿眼高 162', 'MB_full_now_A_B.png')
sheet('low', 'look', '听澜 TL-26 · 值班室舷窗下长凳选稿 · 桌边斜低机位（同机位、同尺度）', '餐桌后端外侧离地 85 cm，顺长凳斜看座面、近端收边和安装根部', 'MB_low_now_A_B.png')
sheet('lowgrey', 'grey', '听澜 TL-26 · 值班室舷窗下长凳选稿 · 桌边斜低机位灰模（同机位，全部中灰）', 'A：座盆端板高出坐盆 3.5、前缘下卷到 z 30、底部 10×12 踢脚凹；B：2.4 cm 支座板、16×30 墙板 4 颗螺栓、凳下到桌脚全空', 'MB_lowgrey_now_A_B.png')
