# TL26 archive rack cassette face study (Claude): figures.
#   M1_turn_now_A_B.png   B2_06_archive_turn: now | A | B at the same size, under each the chosen cassette and its two neighbours cut from the same frame
#   M1_near_now_A_B.png   B2_06_archive_near: likewise (the close look at how the hand takes the face)
#   M1_grey_A_B.png       grey model, the new cassette alone: front-left oblique (sheet thickness, joints) and front-left at grip height with the glove proxy (orange)
# The enlargement boxes come from projecting the slot with the shot camera (same maths as the renders).
# Usage: python m1_figs.py <raw dir> <shots json> <out dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
RAW, SHJ, OUT = sys.argv[1:4]; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
SH = {s['name']: s for s in json.load(open(SHJ, encoding='utf-8'))['shots']}
LAB = {'now': '现状（B2 静态匣，黄色小拉手块）', 'A': 'A · 上缘折回的通长内凹握槽 · 黄色解锁拨片', 'B': 'B · 短桥形拉手，两端沉入冲压座 · 黄色解锁扳机'}
NOTE = '作者预览（Claude）· Blender CPU 渲染，非客户端实拍 · B3 原光照、曝光 0 · 改件：中列自下第 3 行静态匣，左右两只原匣作对照 · 岩芯、导轨、活动匣行程与通道不变'
ld = lambda shot, v: Image.open(os.path.join(RAW, 'M1_%s_%s_%s.png' % (shot, SH[shot]['kind'], v))).convert('RGB')
def proj(shot, P, W=1280, H=720):
    s = SH[shot]; e = np.array(s['eye'], float); t = np.array(s['target'], float); fw = (t - e) / np.linalg.norm(t - e); rt = np.cross(fw, [0, 0, 1.0]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); f = (W / 2) / math.tan(math.radians(s['hfov']) / 2)
    d = np.asarray(P, float) - e; return np.c_[W / 2 + f * (d @ rt) / (d @ fw), H / 2 - f * (d @ up) / (d @ fw)]
XR = {'archive_turn': (202.0, 328.0), 'archive_near': (232.0, 298.0)}                  # turn: the whole row of three cassettes; near: the chosen one and part of each neighbour
def crop_box(shot, aspect):
    xa, xb = XR[shot]; C = proj(shot, [[xa, 498.0, 114.0], [xb, 498.0, 114.0], [xa, 498.0, 140.0], [xb, 498.0, 140.0]])
    x0, y0 = C.min(0); x1, y1 = C.max(0); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; w = (x1 - x0) * 1.08; h = max((y1 - y0) * 1.3, w / aspect); w = h * aspect
    w, h = min(w, 1280.0), min(h, 720.0); cx = min(max(cx, w / 2), 1280 - w / 2); cy = min(max(cy, h / 2), 720 - h / 2)
    return tuple(int(round(v)) for v in (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
def fig(shot, title, out):
    G = 12; T = 56; L = 38; W1, H1 = 1024, 576; sx = W1 / 1280.0; cw = W1; ch = 384; box = crop_box(shot, cw / ch)
    im = Image.new('RGB', (3 * W1 + 4 * G, T + L + H1 + G + 30 + ch + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, v in enumerate(('now', 'A', 'B')):
        x = G + k * (W1 + G); fr = ld(shot, v); d.text((x + 4, T + 4), LAB[v], font=F(21), fill=YEL if v != 'now' else INK); im.paste(fr.resize((W1, H1), Image.LANCZOS), (x, T + L))
        d.rectangle([x + box[0] * sx, T + L + box[1] * sx, x + box[2] * sx, T + L + box[3] * sx], outline=YEL, width=2)
        y = T + L + H1 + G; d.text((x + 2, y), '同帧放大（框内：改件在中间，左右为原匣）', font=F(19), fill=SUB); im.paste(fr.crop(box).resize((cw, ch), Image.LANCZOS), (x, y + 30)); d.rectangle([x, y + 30, x + cw - 1, y + 30 + ch - 1], outline=YEL, width=2)
    d.text((G, im.height - 36), NOTE, font=F(19), fill=SUB); im.save(os.path.join(OUT, out)); print(out, im.size, box)
fig('archive_turn', '听澜 TL-26 · 留样架匣面选稿 · 现状 / A / B · B2_06_archive_turn 原机位：分析员站位看整架（同曝光、同画幅）', 'M1_turn_now_A_B.png')
fig('archive_near', '听澜 TL-26 · 留样架匣面选稿 · 现状 / A / B · B2_06_archive_near 原机位：近看手怎么抓（同曝光、同画幅）', 'M1_near_now_A_B.png')
G = 12; T = 56; w2, h2 = 960, 540; LW = 170
im = Image.new('RGB', (LW + 2 * w2 + 3 * G, T + 34 + 2 * (h2 + G) + 50), BG); d = ImageDraw.Draw(im); d.text((G, 12), '听澜 TL-26 · 留样架匣面选稿 · 斜侧灰模（只显示改件匣）· 板厚 0.4 cm 与接点', font=F(26), fill=INK)
for c_, t_ in enumerate(('左前上方斜视：折边、板厚、端部与解锁件', '左前方平视（握位高度）：橙色为戴手套手指的代理块，看手从哪里伸进去')): d.text((LW + G + c_ * (w2 + G) + 4, T), t_, font=F(21), fill=INK)
for r, v in enumerate(('A', 'B')):
    y = T + 34 + r * (h2 + G); d.multiline_text((G, y + 8), {'A': 'A\n折边握槽', 'B': 'B\n短桥拉手'}[v], font=F(22), fill=YEL, spacing=8)
    for c_, shot in enumerate(('grey_oblique', 'grey_side_glove')): im.paste(ld(shot, v).resize((w2, h2), Image.LANCZOS), (LW + G + c_ * (w2 + G), y))
d.text((G, im.height - 36), '作者灰模（Claude）· Blender CPU 渲染 · 手套代理只用于说明手位，不是资产', font=F(19), fill=SUB); im.save(os.path.join(OUT, 'M1_grey_A_B.png')); print('M1_grey_A_B.png', im.size)
