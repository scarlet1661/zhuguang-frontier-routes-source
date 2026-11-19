# MAIN648 dimensioned section with clear heights: (a) cross-section through the first break at y 74 (installed connector outer_hub/005 + W05 connector
# floor), with the minimum opening of option A and the 3-riser step; (b) height profile along the walking route from the dock airlock landing to the hall,
# with every installed door opening and clear height on the S0 continuation (W05 interior boxes / modules).   Usage: python c2_section.py <proposal dir> <out dir>
import os, sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
PP, OUT = sys.argv[1], sys.argv[2]; F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s); J = json.load(open(os.path.join(PP, 'passage-proposal.json'), encoding='utf-8')); FA = J['facts']
def RECT(dr, box, **kw):
    (a, b), (c, e2) = box; dr.rectangle([min(a, c), min(b, e2), max(a, c), max(b, e2)], **kw)
W, H = 1900, 1180; sh = Image.new('RGB', (W, H), (18, 24, 28)); d = ImageDraw.Draw(sh, 'RGBA')
d.text((24, 14), '北辰东侧接驳 · 断点剖面与净高（站点 UE 米；方案，未建模）', font=F(26), fill=(240, 240, 240))
d.text((24, 52), '来源：现装 outer_hub/005 连接廊与 006 航站楼三角面、W05 室内墙 / 地板框（MAIN559 现装同组空间）；虚线 = 方案 A 所需最小开口与台阶', font=F(15), fill=(170, 180, 186))
# (a) cross-section at y 74 looking +y: x to the RIGHT is +x (east)
S = 70.0; ox, oy = 560, 560; P = lambda x, z: (ox + x * S, oy - (z + 2.05) * S)
d.text((40, 96), '(a) 横剖面 y = 74（朝 +y 看，右 = 东 / 气闸来向）', font=F(18), fill=(230, 230, 230))
RECT(d, [P(-6.5, -2.45), P(9.5, -2.05)], fill=(90, 94, 100)); d.text(P(5.2, -2.3), '北甲板 顶面 −2.05', font=F(14), fill=(220, 220, 220))
for x0, x1 in ((-2.8, -2.5), (2.5, 2.8)): RECT(d, [P(x0, -2.17), P(x1, 2.30)], fill=(150, 152, 156))
RECT(d, [P(-2.8, 1.90), P(2.8, 2.42)], fill=(120, 122, 126)); RECT(d, [P(-2.4, -2.03), P(2.4, -1.65)], fill=(176, 178, 182))
d.text(P(-2.3, -1.45), '连接廊地面 −1.65（W05）', font=F(14), fill=(30, 30, 30) if False else (235, 235, 235))
# option A opening + steps (dashed)
def dashed(p0, p1, col, w=3, on=10, off=7):
    a, b = np.array(p0, float), np.array(p1, float); L = np.linalg.norm(b - a); t = 0.0
    while t < L: s_, e_ = t, min(t + on, L); d.line([tuple(a + (b - a) * s_ / L), tuple(a + (b - a) * e_ / L)], fill=col, width=w); t += on + off
for a, b in ((P(2.45, -1.65), P(2.85, -1.65)), (P(2.45, 0.85), P(2.85, 0.85)), (P(2.45, -1.65), P(2.45, 0.85)), (P(2.85, -1.65), P(2.85, 0.85))): dashed(a, b, (255, 230, 90))
for k in range(3):
    x0 = 2.8 + (2 - k) * 0.30; z1 = -2.05 + (k + 1) * 0.40 / 3; RECT(d, [P(x0, -2.05), P(x0 + 0.30, z1)], outline=(255, 230, 90), width=2)
def dimv(x, z0, z1, txt, col=(255, 255, 255)):
    d.line([P(x, z0), P(x, z1)], fill=col, width=2)
    for z in (z0, z1): d.line([(P(x, z)[0] - 7, P(x, z)[1]), (P(x, z)[0] + 7, P(x, z)[1])], fill=col, width=2)
    d.text((P(x, z0)[0] + 10, (P(x, z0)[1] + P(x, z1)[1]) / 2 - 10), txt, font=F(15), fill=col)
def dimh(x0, x1, z, txt, col=(255, 255, 255), dy=8):
    d.line([P(x0, z), P(x1, z)], fill=col, width=2)
    for x in (x0, x1): d.line([(P(x, z)[0], P(x, z)[1] - 7), (P(x, z)[0], P(x, z)[1] + 7)], fill=col, width=2)
    d.text(((P(x0, z)[0] + P(x1, z)[0]) / 2 - 70, P(x0, z)[1] + dy), txt, font=F(15), fill=col)
dimv(-1.2, -1.65, 1.90, '连接廊净高 3.55'); dimh(-2.5, 2.5, -2.75, '墙间净宽 5.00（地板 4.80）'); dimv(4.6, -2.05, -1.65, '高差 0.40（3 级 × 0.133）', (255, 230, 120)); dimv(3.3, -1.65, 0.85, '开口 2.5 高', (255, 230, 120))
d.text(P(3.1, 1.6), '方案 A：东墙 y 73–75 开 2.0 宽 × 2.5 高', font=F(15), fill=(255, 230, 120)); d.text(P(2.0, 2.75), '连接廊东墙 x 2.5–2.8（现装实墙，z −2.17–2.30）', font=F(15), fill=(255, 130, 130))
# person
px = 6.5; d.ellipse([P(px - 0.13, -2.05 + 1.80), P(px + 0.13, -2.05 + 1.54)], outline=(200, 230, 255), width=2); d.line([P(px, -2.05 + 1.54), P(px, -2.05 + 0.9)], fill=(200, 230, 255), width=3); d.line([P(px, -2.05 + 0.9), P(px - 0.2, -2.05)], fill=(200, 230, 255), width=3); d.line([P(px, -2.05 + 0.9), P(px + 0.2, -2.05)], fill=(200, 230, 255), width=3)
d.text(P(6.0, -2.05 + 2.2), '断点外站立处 (3.4…6.5, 74)，人高 1.8', font=F(14), fill=(200, 230, 255))
# (b) height profile along the route: deck run compressed (4.4 px/m), the S0 continuation expanded (24 px/m)
bx, by, SZ = 60, 1000, 70.0; Lr = FA['firstImpassable']['routeLengthFromAirlockM']; K1, K2 = 4.4, 24.0
Q = lambda s, z: ((bx + s * K1) if s <= Lr else (bx + Lr * K1 + (s - Lr) * K2), by - (z + 2.05) * SZ)
d.text((40, 742), '(b) 人行方向高程展开（路程 m；甲板段压缩，并入 S0 后放大）', font=F(18), fill=(230, 230, 230))
d.line([Q(0, -2.05), Q(Lr, -2.05)], fill=(140, 220, 160), width=5); d.line([Q(Lr, -2.05), Q(Lr, -1.65)], fill=(255, 90, 90), width=5); d.line([Q(Lr, -1.65), Q(Lr + 30, -1.65)], fill=(255, 230, 120), width=4)
pts = [(Lr + 0.0, '并入 S0 连接廊（方案 A 门洞，y 74）'), (Lr + 9.0, '航站楼门：宽 6.1，门头 z 2.50（地面上 4.15）'), (Lr + 11.2, 'W05 气闸门 1.92 × 2.47'), (Lr + 16.1, '内廊：宽 4.0，净高 3.0'), (Lr + 25.0, '大厅 y 99：净高 4.5，地面 −1.65')]
for i, (sv, txt) in enumerate(pts):
    x, y0 = Q(sv, -1.65); lift = 34 + i * 30; d.line([(x, y0), (x, y0 - lift + 18)], fill=(255, 230, 120), width=1); d.text((x - 6, y0 - lift), txt, font=F(14), fill=(255, 230, 140))
d.text((Q(0, -2.05)[0], Q(0, -2.05)[1] + 10), '气闸落点 (113, 133–137)，甲板 −2.05；船侧接口高度待船型', font=F(14), fill=(170, 230, 180))
d.text((Q(Lr, -2.05)[0] + 12, Q(Lr, -2.05)[1] + 10), '断点：连接廊东墙 (2.8, 74)，高差 0.40', font=F(14), fill=(255, 130, 130))
d.text((Q(10, -2.05)[0], Q(10, -2.05)[1] - 30), '甲板人行段 %.0f m：连续、可达（净高 ≥ 2.2，半径 0.32，栅格核对）' % Lr, font=F(14), fill=(170, 230, 180))
d.text((40, 1080), '两端：气闸落点在可达甲板（−2.05）；大厅在 −1.65。中间唯一断点是连接廊东墙 + 0.40 m 高差。方案 A 只开一个 2.0 × 2.5 m 门洞、加 3 级台阶即可连续；方案 B（独立）见平面图。', font=F(15), fill=(220, 225, 228))
d.text((40, 1108), '现装门洞净尺寸：航站楼门宽 6.1、门头 z 2.50；W05 室内门 1.92 × 2.47（结构 2.0 × 2.5）；连接廊净高 3.55、墙间 5.00。船侧接口与实船高度待船型。', font=F(15), fill=(220, 225, 228))
sh.save(os.path.join(OUT, 'passage-section.png')); print('section ok')
