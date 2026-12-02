# TL26 rest cabin bunk study (Claude): figures.
#   R3_stand_now.png / R3_stand_A.png / R3_stand_B.png  the R3 standing view full frame (1280 x 720, untouched) with a caption strip: camera, image source
#   R3_foot_now_A_B.png                                  the foot-end close-up at one camera and scale: now | A | B
# Usage: python r3_figs.py <raw dir> <out dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
RAW, OUT = sys.argv[1:3]; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
LAB = {'now': '原状：P0 灰盒铺位，上铺是一块悬空的板，没有支承；两张床垫都离弧形舱壁 12–20 cm；没有上铺的踏脚和抓手',
       'A': 'A · 壁挂上下铺：上铺薄承台从舱壁挑出，三根变截面梁，根部压板贴舱壁，梁端在通道侧露出；床尾两级踏脚和黄色抓手做成一组',
       'B': 'B · 侧框铺位：床头、床尾各一副端框，从床基接到上铺，同时承托两层；从床尾端框里踩两级横踏上去；通道一侧大开口，只在床头留一段短护栏'}
SRC = '图像来源：Blender CPU 设计预览（Claude），不是客户端实拍。现有 160 个客户端实拍机位都看不到铺位：16 个机位朝向铺位，但都被舱壁或船壳挡住 · 底本：当前累计装配（Interior_Crew 45b3c05f，Interior_Sample 91466bf9）· P0 预览灯组（休息舱顶灯）· 曝光 0'
CAM = '机位：R3 第二个路点，在休息舱门内侧 (110, −270)，站姿眼高 162，看向 (−30, −400, 92)，hfov 83，1280 × 720。这里可以走到，但不是工程已有的机位'
ld = lambda shot, v: Image.open(os.path.join(RAW, 'M1_%s_mat_%s.png' % (shot, v))).convert('RGB')
def wrap(s, f, w):
    out = []
    while f.getlength(s) > w:
        k = max(i for i in range(1, len(s)) if f.getlength(s[:i]) <= w); m = [i + 1 for i in range(k) if s[i] in '；，·）。：' and i > k * 0.5]
        k = m[-1] if m else k; out.append(s[:k].rstrip()); s = s[k:].lstrip()
    return out + [s]
for v in ('now', 'A', 'B'):
    rows = [(l, F(19), YEL if v != 'now' else INK) for l in wrap('听澜 TL-26 · 休息舱上下铺选稿 · ' + LAB[v], F(19), 1256)] + [(l, F(15), SUB) for l in wrap(CAM, F(15), 1256) + wrap(SRC, F(15), 1256)]
    hgt = sum(30 if f.size == 19 else 24 for _, f, _ in rows) + 16
    fr = ld('r3_stand', v); im = Image.new('RGB', (1280, 720 + hgt), BG); im.paste(fr, (0, 0)); d = ImageDraw.Draw(im); y = 728
    for l, f, c in rows: d.text((12, y), l, font=f, fill=c); y += 30 if f.size == 19 else 24
    im.save(os.path.join(OUT, 'R3_stand_%s.png' % v)); print('R3_stand_%s.png' % v, im.size)
W1 = 1024; H1 = W1 * 9 // 16; G = 12; T = 56; L = 64
im = Image.new('RGB', (3 * W1 + 4 * G, T + L + H1 + 84), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '听澜 TL-26 · 休息舱上下铺选稿 · 床尾斜视近景 现状 / A / B（同机位、同尺度、同光照）', font=F(26), fill=INK)
SHORT = {'now': '现状：悬空上铺，床垫离舱壁有缝', 'A': 'A：挑梁承台 + 床尾两级踏脚 + 黄色抓手', 'B': 'B：床尾端框，框里两级横踏，黄色立柱作抓手'}
for k, v in enumerate(('now', 'A', 'B')):
    x = G + k * (W1 + G); d.text((x + 4, T + 8), SHORT[v], font=F(22), fill=YEL if v != 'now' else INK)
    im.paste(ld('foot_close', v).resize((W1, H1), Image.LANCZOS), (x, T + L))
d.text((G, im.height - 72), '近景机位：作者机位，从通道一侧斜看床尾，眼点 (118, −318, 150) → 目标 (48, −388, 100)，hfov 60。客户端没有这个机位', font=F(18), fill=SUB)
d.text((G, im.height - 40), '图像来源：Blender CPU 设计预览（Claude），不是客户端实拍 · 当前累计装配 · P0 预览灯组 · 曝光 0', font=F(18), fill=SUB); im.save(os.path.join(OUT, 'R3_foot_now_A_B.png')); print('R3_foot_now_A_B.png', im.size)
