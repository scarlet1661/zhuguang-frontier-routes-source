# ART-WORLD-14 candidate-cavern-station-p0 (Claude, MAIN613): one annotated section sheet of the candidate (design drawing, not a player image).
# Three cuts, 1 px = 1 m: across the berth (x = 0), along the flight band (y = 0), plan at z = +12 m. Fill = the implicit solid of g1_design.py
# with the engineering drift cutter opened; the dark outline = the actual MESH cut by the same plane (data/mesh.npz), so differences between the two show.
# Boxes: installed rows (bounds of assembly.json), keep-clear volumes, pad bases.
# Usage: python g1_section.py <work dir> <out png>
import os, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True
from g1_design import *
WORK, OUTP = sys.argv[1:3]; Z = np.load(os.path.join(WORK, 'data', 'mesh.npz'), allow_pickle=True); MV, MT = Z['v'], Z['tri']
def font(sz):
    for f in (r'C:\Windows\Fonts\msyh.ttc', r'C:\Windows\Fonts\simhei.ttf'):
        if os.path.exists(f): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()
F1, F2 = font(22), font(15); ROCKC, AIR, LINE = (120, 108, 92), (22, 30, 36), (20, 16, 12)
def adit_open(P): return in_drift(P)                             # the engineering drift cutter, opened in the fill
CUTPLAN = [(DRIFT['xWest'][0], DRIFT['y'][0]), (DRIFT['xWest'][0] + DRIFT['width'], DRIFT['y'][0]), (DRIFT['xWest'][1] + DRIFT['width'], DRIFT['y'][1]), (DRIFT['xWest'][1], DRIFT['y'][1])]
def panel(axes, fixed, lo, hi, title, notes):
    a, b = axes; c = [k for k in range(3) if k not in axes][0]; ua = np.arange(lo[0], hi[0], 1.0) + 0.5; ub = np.arange(lo[1], hi[1], 1.0) + 0.5; A, Bq = np.meshgrid(ua, ub); P = np.zeros(A.shape + (3,)); P[..., a] = A; P[..., b] = Bq; P[..., c] = fixed
    m = rock(P) & ~adit_open(P); im = Image.fromarray(np.where(m[..., None], np.array(ROCKC, np.uint8), np.array(AIR, np.uint8))[::-1].copy(), 'RGB'); d = ImageDraw.Draw(im); X = lambda v: v - lo[0]; Y = lambda v: hi[1] - v
    T = MV[MT]; s = T[..., c] - fixed
    for t, sv in zip(T[(s.min(1) < 0) & (s.max(1) > 0)], s[(s.min(1) < 0) & (s.max(1) > 0)]):
        pts = []
        for i in range(3):
            j = (i + 1) % 3
            if sv[i] * sv[j] < 0: w = sv[i] / (sv[i] - sv[j]); q = t[i] + w * (t[j] - t[i]); pts.append((X(q[a]), Y(q[b])))
        if len(pts) == 2: d.line(pts, fill=LINE, width=2)
    def rect(bx, col, w=1):
        if bx[0][c] <= fixed <= bx[1][c]: d.rectangle([X(bx[0][a]), Y(bx[1][b]), X(bx[1][a]), Y(bx[0][b])], outline=col, width=w)
    for k, bx in BOX.items(): rect(bx, (214, 160, 80))
    for k, bx in BASES.items(): rect(bx, (240, 240, 120))
    for k, bx in KEEP.items(): rect(bx, (90, 220, 210), 2)
    if axes == (0, 1): d.line([(X(px_), Y(py_)) for px_, py_ in CUTPLAN + CUTPLAN[:1]], fill=(255, 120, 60), width=2)
    d.text((14, 10), title, font=F1, fill=(240, 236, 226))
    for (u, v, txt) in notes: d.text((X(u), Y(v)), txt, font=F2, fill=(245, 222, 170))
    return im
p1 = panel((1, 2), 0.0, (-380, -310), (420, 290), '横剖面  x = 0（穿过泊位，面向 −X，北在右）', [(-40, 150, '天然岩顶'), (-45, 30, '进近保护带 90 × 40 m'), (62, -12, '北岩台 −4.05'), (-150, -12, '南岩台 −4.05'), (150, 60, '北侧设备'), (-40, 205, '岩顶'), (150, -30, '甲板以北齐平 −2.05')])
p2 = panel((0, 2), 0.0, (-470, -310), (470, 290), '纵剖面  y = 0（沿航道，+X 进港方向在右）', [(205, 150, '眉檐（岩顶口 x ≈ 197）'), (300, 20, '矿口前庭'), (-60, 52, '泊位'), (-400, 55, '背侧通廊'), (352, -40, '下颌断面')])
p3 = panel((0, 1), 12.0, (-470, -360), (470, 400), '平面  z = +12 m（+X 在右，北在上）', [(-200, 218, '西端斜采巷（橙线 = 工程切割体，工作面 y = 194）'), (-60, 8, '泊位 140 × 120 m'), (128, -128, '南壁凸岩'), (150, 215, '北翼（短）'), (150, -240, '南翼（长）'), (-40, -108, '南侧矿仓'), (-25, 112, '破碎与转运'), (300, 8, '主矿口')])
W_ = max(p1.width + p2.width + 10, p3.width); sheet = Image.new('RGB', (W_, p1.height + p3.height + 46), (12, 16, 20)); sheet.paste(p1, (0, 0)); sheet.paste(p2, (p1.width + 10, 0)); sheet.paste(p3, (0, p1.height + 10)); d = ImageDraw.Draw(sheet)
d.text((p3.width + 24, p1.height + 30), 'MAIN613 岩腹矿站候选 · 剖面（设计图，1 像素 = 1 米）', font=F1, fill=(240, 236, 226))
leg = [('灰褐填色：隐式实体（设计）', ROCKC), ('深色细线：实际网格被同一平面切出的轮廓', (200, 190, 170)), ('青色框：进近保护带、泊位保护盒、运行时泊位板', (90, 220, 210)), ('橙色框：现装设备行的包围盒', (214, 160, 80)), ('黄色框：两条泊位基座', (240, 240, 120)), ('橙红线：工程给的西端斜采巷切割体（平面）', (255, 120, 60)), ('旧岩 /005–/007 的包围盒按现装画出；/007 保留，由工程按切割体开口', (214, 160, 80))]
for i, (t, col) in enumerate(leg): d.text((p3.width + 24, p1.height + 76 + 28 * i), t, font=F2, fill=col)
sheet.save(OUTP); print('G1_SECTION', sheet.size)
