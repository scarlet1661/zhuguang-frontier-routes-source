# TL26 prep cold store study (Claude): figures.
#   C1_starboard_A.png / C1_starboard_B.png  B2_05_prep_starboard full frame (1280 x 720, untouched) with a caption strip under it: camera and image source
#   C1_close_now_A_B.png                      the close-up at one camera and scale: now | A | B
# Usage: python c1_cold_figs.py <raw dir> <out dir>
import sys, os
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
RAW, OUT = sys.argv[1:3]; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
LAB = {'now': '现状：单扇平板门凸出柜体，长黄色拉杆',
       'A': 'A · 平嵌隔热门：门与柜口框齐平，厚门边藏在柜口里；短压紧把手压在框上的挡块；把手旁露出一小段密封唇；三只外挂铰链',
       'B': 'B · 上下分仓：上下两扇门之间是一条凹进的横带，门缝和两道拉唇都在横带里（黄色段是握位）；每扇门两只铰链'}
SRC = '图像来源：Blender CPU 预览（Claude），非客户端实拍 · 底本 SM_TL26_Interior_Sample 0cf67e37（沥水板 A 累计版）· 舱内原材质、B3 预览灯组、曝光 0 · 闭门状态'
CAM = '机位：B2_05_prep_starboard_mat（工程 B2 机位）眼点 (500, 372, 162) → 目标 (505, 520, 98)，hfov 83，1280 × 720 · 客户端底图 Starship-Unreal-Lab/Automation/Evidence/TL26Batch02/shipping/after/{720,1080}/B2_05_prep_starboard_mat.png'
ld = lambda shot, v: Image.open(os.path.join(RAW, 'M1_%s_mat_%s.png' % (shot, v))).convert('RGB')
def wrap(s, f, w):
    """break s into lines no wider than w, preferring a break after a clause mark"""
    out = []
    while f.getlength(s) > w:
        k = max(i for i in range(1, len(s)) if f.getlength(s[:i]) <= w); m = [i + 1 for i in range(k) if s[i] in '；，·）' and i > k * 0.5]
        k = m[-1] if m else k; out.append(s[:k].rstrip()); s = s[k:].lstrip()
    return out + [s]
for v in ('A', 'B'):
    rows = [(l, F(19), YEL) for l in wrap('听澜 TL-26 · 准备间冷藏柜外观选稿 · ' + LAB[v], F(19), 1256)] + [(l, F(15), SUB) for l in wrap(CAM, F(15), 1256) + wrap(SRC, F(15), 1256)]
    hgt = sum(30 if f.size == 19 else 24 for _, f, _ in rows) + 16
    fr = ld('prep_starboard', v); im = Image.new('RGB', (1280, 720 + hgt), BG); im.paste(fr, (0, 0)); d = ImageDraw.Draw(im); y = 728
    for l, f, c in rows: d.text((12, y), l, font=f, fill=c); y += 30 if f.size == 19 else 24
    im.save(os.path.join(OUT, 'C1_starboard_%s.png' % v)); print('C1_starboard_%s.png' % v, im.size)
W1 = 1024; H1 = W1 * 9 // 16; G = 12; T = 56; L = 64
im = Image.new('RGB', (3 * W1 + 4 * G, T + L + H1 + 84), BG); d = ImageDraw.Draw(im)
d.text((G, 12), '听澜 TL-26 · 准备间冷藏柜外观选稿 · 近景对照 现状 / A / B（同机位、同尺度、闭门）', font=F(26), fill=INK)
for k, v in enumerate(('now', 'A', 'B')):
    x = G + k * (W1 + G); words = LAB[v]; cut = [i for i, ch in enumerate(words) if ch == '；' and 20 < i < 48]           # break after a clause, not inside one
    lines = [words[:cut[-1] + 1], words[cut[-1] + 1:]] if len(words) > 44 and cut else [words]
    for i, s in enumerate(lines): d.text((x + 4, T + 2 + i * 28), s, font=F(20), fill=YEL if v != 'now' else INK)
    im.paste(ld('close_latch', v).resize((W1, H1), Image.LANCZOS), (x, T + L))
d.text((G, im.height - 72), '近景机位：作者斜上近景，从通道一侧看把手侧（眼点 (512, 412, 156) → 目标 (448, 480, 112)，hfov 56），客户端没有这个机位', font=F(18), fill=SUB)
d.text((G, im.height - 40), SRC, font=F(18), fill=SUB); im.save(os.path.join(OUT, 'C1_close_now_A_B.png')); print('C1_close_now_A_B.png', im.size)
