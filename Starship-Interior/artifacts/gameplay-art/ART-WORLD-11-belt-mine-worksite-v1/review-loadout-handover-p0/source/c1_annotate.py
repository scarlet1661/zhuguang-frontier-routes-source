# MAIN662 annotated berth frame (review sheet, not a player image): the canonical BerthContact641 720p original with the 001 gallery (seen part solid,
# hidden part dashed), the 001 head end = where the ore leaves 001 (hidden by the 000 receiving hopper), the 000 receiving hopper outline and the 000
# spout, from handover-rays.json. Header and a 2x crop outside the image area.   Usage: python c1_annotate.py <rays json> <out dir>
import os, sys, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
RJ, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
R = json.load(open(RJ, encoding='utf-8')); cam = R['camera']; E = np.array(cam['eye']); FW, RT, UP = [np.array(x, float) for x in cam['basis']]; FPX = 640 / math.tan(math.radians(cam['fov'] / 2))
def P(p): d = np.asarray(p, float) - E; z = d @ FW; return (640 + FPX * (d @ RT) / z, 360 - FPX * (d @ UP) / z)
PH = os.path.join(r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\BerthContact641\terminal\shipping\720', 'berth-wide.png'); im = Image.open(PH).convert('RGB'); d = ImageDraw.Draw(im, 'RGBA')
def dash(a, b, col, w=3, on=7, off=5):
    a, b = np.array(a), np.array(b); L = np.linalg.norm(b - a); t = 0.0
    while t < L: d.line([tuple(a + (b - a) * t / L), tuple(a + (b - a) * min(t + on, L) / L)], fill=col, width=w); t += on + off
CY, OR, MG = (80, 230, 255), (255, 170, 60), (255, 90, 220)
g = R['001 gallery whole (|x| <= 2.5, z > 22)']['detail']; seen = [r for r in g if r['seen']]; last = min(seen, key=lambda r: r['site'][1])
top = lambda y: 27.0 + (35.02 - 27.0) * (109.09 - y) / (109.09 - 80.41)
d.line([P((0, 105.0, top(105.0))), P((0, last['site'][1], top(last['site'][1])))], fill=CY, width=4); dash(P((0, last['site'][1], top(last['site'][1]))), P((0, 80.41, 35.02)), CY, 3)
hx = [(-7, 64.876, 25.678), (7, 64.876, 25.678), (7, 81, 25.678), (-7, 81, 25.678), (-7, 64.876, 34), (7, 64.876, 34), (7, 81, 34), (-7, 81, 34)]; Q = [P(p) for p in hx]
for a, b in ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)): d.line([Q[a], Q[b]], fill=OR + (230,), width=2)
for a, b in (((0, 69.5, 25.7), (0, 60.3, 14.1)),): d.line([P(a), P(b)], fill=MG, width=3)
o = P((0, 80.41, 33.0)); d.ellipse([o[0] - 9, o[1] - 9, o[0] + 9, o[1] + 9], outline=CY, width=3); l = (last['px'][0], last['px'][1]); d.ellipse([l[0] - 6, l[1] - 6, l[0] + 6, l[1] + 6], outline=(255, 255, 255), width=3)
t = P((0, 60.3, 14.1)); d.ellipse([t[0] - 6, t[1] - 6, t[0] + 6, t[1] + 6], outline=MG, width=3)
f13 = F(14)
def tag(anchor, at, lines, col):
    w = max(d.textlength(x, font=f13) for x in lines) + 12; h = 20 * len(lines) + 8; d.rectangle([at[0], at[1], at[0] + w, at[1] + h], fill=(10, 12, 14, 215), outline=col + (255,), width=1)
    for k, x in enumerate(lines): d.text((at[0] + 6, at[1] + 4 + 20 * k), x, font=f13, fill=col)
    d.line([anchor, (at[0], at[1] + h / 2)], fill=col + (255,), width=2)
tag(o, (430, 110), ['① 001 出料口：廊道端头 (0, 80.4, z 31–35)', '   被 000 接料斗挡住，端面 0 / 42 样点可见'], CY)
tag(l, (40, 300), ['② 001 最后可见于 y≈%.1f（原图 %.0f, %.0f）' % (last['site'][1], l[0], l[1]), '   之后没入接料斗'], (255, 255, 255))
tag(Q[5], (430, 176), ['③ 000 接料斗 x ±7, y 64.9–81, z 25.7–34', '   深色，朝相机的面约 30% 可见'], OR)
tag(t, (430, 242), ['④ 000 溜嘴下端 (0, 60.3, 14.1)'], MG)
crop = im.crop((150, 20, 560, 300)).resize((820, 560), Image.LANCZOS)
sh = Image.new('RGB', (1280 + 20 + 820, 720 + 150), (18, 22, 26)); s = ImageDraw.Draw(sh); sh.paste(im, (0, 110)); sh.paste(crop, (1300, 110))
s.text((10, 8), 'MAIN662 · 泊位原图（BerthContact641 720p，原机位，未改）标注：破碎机出料线 001 → 装船门架 000 的交料位置（审图标注，非玩家图）', font=F(22), fill=(240, 240, 240))
s.text((10, 44), '结论：001 的出料口（廊道端头）被门架 000 的接料斗挡住，玩家看到黄色输送廊在 y≈89 处没入深色料斗；画面里没有可见断口。按停止条件不做溜槽，到此收口。', font=F(17), fill=(255, 220, 140))
s.text((10, 74), '依据：MineMouth.blend（000 / 001 为现装 Gantry619 / Connections577 显示件）+ Rim619 岩体 + MAIN622 北墙，从正本泊位眼点逐点射线；右侧为左上区域 2 倍放大。', font=F(15), fill=(190, 196, 202))
s.text((1300, 84), '左上区域 2×（同一标注）', font=F(15), fill=(200, 200, 200))
sh.save(os.path.join(OUT, 'handover-annotated.png')); print('ok', last['site'], last['px'], [round(v, 1) for v in o])
