# ART-WORLD-13 analysis-c00-cluster-p0 (Claude): engineering numbered figure for the upper-left C00 cluster (annotated, not a player
# image). Left: the MAIN713 approach-far 720p original at native size with visible-region outlines and instance IDs. Right: the same
# cluster at 3x (nearest neighbour). Reads k7_cluster.py outputs (cluster.json, owner.npz).
# Usage: python k7_figure.py <k7 out dir> <figure png>
import sys, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
D, OUTP = sys.argv[1:3]
r = json.load(open(D + r'\cluster.json', encoding='utf-8')); z = np.load(D + r'\owner.npz'); ids = json.loads(str(z['ids'])); own = z['owner']
img = Image.open(r['image']['path']).convert('RGB'); W, H = img.size
font = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 15); big = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 22); sm = ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', 13)
ROLE = {'C00': ('C00 主岩（已发布缺口，边界）', (255, 255, 255)),
        'C02': ('画面压住 C00，实际在前 235 m', (255, 70, 200)), 'C10': ('画面压住 C00，实际在前 218 m', (255, 70, 200)),
        'C07': ('最近真邻块 38 m', (60, 230, 90)), 'C09': ('近邻 62 m', (60, 230, 90)), 'C01': ('近邻 73 m', (60, 230, 90)),
        'C08': ('隔开 118 m', (255, 210, 60)), 'C04': ('隔开 110 m', (255, 210, 60)), 'C05': ('隔开 125 m', (255, 210, 60)),
        'D10': ('在 C00 后 4.6 km（远层）', (90, 170, 255)), 'D03': ('远层 10.3 km', (90, 170, 255))}
def edges(m):
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)); return e
full = img.copy(); d = ImageDraw.Draw(full)
for i, (txt, col) in ROLE.items():
    m = own == ids.index(i); ys, xs = np.nonzero(edges(m))
    for x, y in zip(xs, ys): d.point((int(x), int(y)), fill=col)
X0, Y0, X1, Y1 = 250, 0, 480, 255; S = 3
crop = img.crop((X0, Y0, X1, Y1)).resize(((X1 - X0) * S, (Y1 - Y0) * S), Image.NEAREST); dc = ImageDraw.Draw(crop)
for i, (txt, col) in ROLE.items():
    m = own == ids.index(i); e = edges(m); ys, xs = np.nonzero(e)
    for x, y in zip(xs, ys):
        if X0 <= x < X1 and Y0 <= y < Y1: dc.rectangle(((x - X0) * S, (y - Y0) * S, (x - X0) * S + S - 1, (y - Y0) * S + S - 1), fill=col)
t = {q['id']: q for q in r['instances']}
def label(draw, i, sx, sy, scale, f, off=(0, 0)):
    b = t[i]['visibleBox']; cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    x, y = (cx - sx) * scale + off[0], (cy - sy) * scale + off[1]
    draw.text((x, y), i, font=f, fill=ROLE[i][1], stroke_width=3, stroke_fill=(0, 0, 0), anchor='mm')
for i in ROLE:
    label(d, i, 0, 0, 1, font, {'C10': (0, 12), 'C02': (0, 0), 'C00': (18, -10)}.get(i, (0, 0)))
    if t[i]['visibleBox'][0] < X1 and t[i]['visibleBox'][2] > X0: label(dc, i, X0, Y0, S, big, {'C10': (0, 30), 'C00': (60, -40), 'D10': (-20, 20)}.get(i, (0, 0)))
for n, b in enumerate(r.get('concept', {}).get('conceptAddedWherNoPlacedRock', []), 1):
    x0, y0, x1, y1 = [(b['box'][0] - X0) * S, (b['box'][1] - Y0) * S, (b['box'][2] - X0) * S, (b['box'][3] - Y0) * S]
    for k in range(0, x1 - x0, 8): dc.line((x0 + k, y0, min(x0 + k + 4, x1), y0), fill=(255, 120, 40), width=2); dc.line((x0 + k, y1, min(x0 + k + 4, x1), y1), fill=(255, 120, 40), width=2)
    for k in range(0, y1 - y0, 8): dc.line((x0, y0 + k, x0, min(y0 + k + 4, y1)), fill=(255, 120, 40), width=2); dc.line((x1, y0 + k, x1, min(y0 + k + 4, y1)), fill=(255, 120, 40), width=2)
    dc.text((x1 + 4, y0), f'U{n}', font=sm, fill=(255, 120, 40), stroke_width=2, stroke_fill=(0, 0, 0))
out = Image.new('RGB', (W + crop.width + 12, max(H, crop.height) + 150), (20, 24, 28)); out.paste(full, (0, 0)); out.paste(crop, (W + 12, 0))
dl = ImageDraw.Draw(out); y = max(H, crop.height) + 8
dl.text((10, y), 'MAIN713 普通客户端 approach-far.png 720p 原大（左）与左上簇 3 倍（右，x 250–480，y 0–255）。轮廓 = 该实例在画面中实际可见的像素边界（CPU 逐像素深度，现装网格）。工程标注图，非玩家图。', font=sm, fill=(230, 230, 230))
x = 10; y += 26
for i, (txt, col) in ROLE.items():
    s = f'{i}：{txt}'; dl.text((x, y), s, font=sm, fill=col); x += int(dl.textlength(s, font=sm)) + 22
    if x > out.width - 300: x = 10; y += 22
y += 26; dl.text((10, y), '品红 = 只在画面上与 C00 重叠（三维不相邻）；绿 = 三维最近的真邻块；黄 = 画面与三维都隔开；蓝 = 远层背景。C00 中心距相机 3347 m，约 2.55 m/px。', font=sm, fill=(200, 200, 200))
y += 22; dl.text((10, y), '橙色虚框 U1–U5（仅右侧放大图）= Codex 构图 concept-720.png 在没有任何现装实例投影处新画的岩块，未归属。', font=sm, fill=(255, 140, 60))
out.save(OUTP); print(out.size)
