# ART-SHIP-TL26 TL26-BATCH-04 group 1c (Claude): section drawing of the sill, door closed, drawn from data/pieces.npz and data/group.json
# (model coordinates; looking along the ship towards the bow: outboard on the left, inboard on the right, up is up).
# Left panel: candidate-b4-g1b, the wedge of lines that pass through the gap. Right panel: with the sill lip.
# Usage: python w1_section.py <work dir> <out.png>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
WORK, OUT = sys.argv[1:3]; G = json.load(open(os.path.join(WORK, 'data', 'group.json'), encoding='utf-8')); CK = json.load(open(os.path.join(WORK, 'data', 'check.json'), encoding='utf-8')); C = B.Pieces(os.path.join(WORK, 'data', 'pieces.npz'))
FR = G['frame']; ORG, U3, N3 = np.array(FR['originUECm']), np.array(FR['tAxisUE']), np.array(FR['nAxisUE']); LIP, SLOT = G['lip'], G['slot']; yz = lambda t, n: (ORG + t * U3 + n * N3)[1:]
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', n); PW, PH, K, TOP = 800, 560, 36.0, 100; CY, CZ = -451.0, -3.6
INK, MUTE, HULLC, INTC, DOORC, LIPC, RAYC, DIM = (28, 30, 34), (104, 108, 114), (70, 74, 82), (150, 154, 160), (36, 92, 160), (196, 72, 36), (238, 196, 60), (20, 120, 96)
def section(x0, parts):
    T, O = C.tris(np.isin(C.part, parts)); m = (T[:, :, 0].min(1) <= x0) & (T[:, :, 0].max(1) >= x0); out = []
    for t, o in zip(T[m], O[m]):
        p = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if (t[a][0] - x0) * (t[b][0] - x0) < 0: p.append(t[a] + (t[b] - t[a]) * (x0 - t[a][0]) / (t[b][0] - t[a][0]))
        if len(p) == 2: out.append((C.part[o], C.piece[o], p[0][1:], p[1][1:]))
    return out
SEG = section(765.3, ['SM_TL26_Hull_Crew', 'SM_TL26_Interior_Crew', 'SM_TL26_BoardingRamp', 'SM_TL26_BoardingRampLower']); WEB = [s for s in section(743.0, ['SM_TL26_BoardingRamp']) if s[1].startswith('side_')]
im = Image.new('RGB', (PW * 2 + 60, PH + TOP + 96), (247, 247, 245)); top = ImageDraw.Draw(im)
top.text((20, 14), '听澜 TL-26 · 左舷登船门门槛 · 遮缝回边 · 截面示意（沿船体向船首看，门关闭）', fill=INK, font=F(26))
top.text((20, 58), '按模型坐标绘制的作者示意图，不是渲染图。黄色 = 能穿过 0.5 cm 运行间隙的全部直线所占的范围；橙色 = 新增的固定回边 SM_TL26_BoardingSillLip。', fill=MUTE, font=F(17))
for k in range(2):
    pn = Image.new('RGB', (PW, PH), (255, 255, 255)); dr = ImageDraw.Draw(pn); X = lambda p: (PW / 2 + (p[0] - CY) * K, PH / 2 - (p[1] - CZ) * K); withlip = k == 1
    tend = LIP['outboardFaceAtT'] if withlip else 30.0; km = SLOT['steepestLineNPerT']; g = SLOT['gapCm']
    dr.polygon([X(yz(0, 0)), X(yz(tend, 0)), X(yz(tend, min(km * tend, 99))), X(yz(SLOT['toT'], g)), X(yz(SLOT['fromT'], g)), X(yz(-6, g + 6 * 0.02)), X(yz(-6, -6 * 0.35))], fill=(250, 232, 150))             # the wedge, and its spread outside the mouth
    for part, piece, a, b in SEG:
        col, w = (HULLC, 4) if part.endswith('Hull_Crew') else (INTC, 3) if part.endswith('Interior_Crew') else (DOORC, 3); dr.line([X(a), X(b)], fill=col, width=w)
    for part, piece, a, b in WEB:
        p, q = np.array(X(a)), np.array(X(b)); L = np.linalg.norm(q - p)
        if L < 1: continue
        u = (q - p) / L
        for i in range(int(L // 10) + 1): dr.line([tuple(p + u * i * 10), tuple(p + u * min(i * 10 + 5, L))], fill=(110, 150, 200), width=2)
    for tt in (0.25, 0.5, 0.75) if not withlip else ():                                                                             # three of the lines, drawn through to the room
        n1 = g * tt; a = yz(-5, n1 * 0.2); b = yz(26, n1 * 0.2 + (n1 - n1 * 0.2) / SLOT['toT'] * 26); dr.line([X(a), X(b)], fill=(200, 150, 20), width=2)
    if withlip:
        P = [yz(*p) for p in LIP['profileTN']]; dr.polygon([X(p) for p in P], fill=(240, 170, 130)); dr.line([X(P[0]), X(P[1]), X(P[2]), X(P[3])], fill=LIPC, width=4)
        for tt in (0.25, 0.5, 0.75):
            n1 = g * tt; a = yz(-5, n1 * 0.2); te = LIP['outboardFaceAtT']; b = yz(te, n1 * 0.2 + (n1 - n1 * 0.2) / SLOT['toT'] * te); dr.line([X(a), X(b)], fill=(200, 150, 20), width=2); q = X(b); dr.ellipse([q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4], fill=LIPC)
    def T(p, s, col=INK, f=17, anchor='l', dx=0, dy=0, lead=None):
        w = dr.textlength(s, font=F(f)); x, y = X(p); x = x + dx - (w if anchor == 'r' else 0); y += dy
        if lead is not None: dr.line([X(lead), (x + (w + 4 if anchor == 'r' else -4), y + f * 0.7)], fill=MUTE, width=1)
        dr.text((x, y), s, fill=col, font=F(f))
    q = X(yz(0, 0)); dr.ellipse([q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6], outline=INK, width=2)
    T(yz(0, 0), '枢轴线', MUTE, 16, 'r', -12, 10); T(yz(9.5, 0), '船壳门槛斜面', HULLC, 17, 'l', 6, 26, lead=yz(9.5, 0)); T((-442.6, 0.0), '甲板 Z 0', INTC, 16, 'l', 0, -26)
    T((-461.7, 1.9), '上段门体', DOORC, 18); T((-461.7, 1.2), '（关门位）', DOORC, 16); T((-462.0, -8.9), '船外', MUTE, 17); T((-444.4, 3.5), '舱内', MUTE, 17)
    T((-462.0, -2.9), '运行间隙 0.5 cm', DIM, 16, lead=yz(1.3, 0.25)); T(yz(8.5, 2.1), '门两侧槽钢下端（虚线）', (80, 120, 180), 15, 'l', 10, -30, lead=yz(8.5, 2.12))
    if withlip:
        T((-456.4, -6.2), '遮缝回边：高 %.1f cm，根部与两端各埋入船壳 %.1f cm' % (LIP['heightOffTheFaceCm'], LIP['letIntoTheHullCm']), LIPC, 17, lead=yz(5.6, 0.5))
        T((-456.4, -7.5), '高出最陡的穿缝直线 %.2f cm' % LIP['heightAboveTheSteepestLineCm'], LIPC, 16, lead=yz(4.6, 1.12))
        T((-456.4, -8.8), '离门体最近 %.2f cm（关门位；开门时门体只会离开）' % CK['info']['sweep']['upper']['closedNearestCm'], DIM, 16, lead=yz(5.0, 1.72))
    else: T((-456.4, -6.2), '黄色范围内的直线从船外直通舱内', (150, 110, 10), 17, lead=yz(11.0, 1.0))
    dr.text((14, 10), '加回边后（本次）' if withlip else '现状（candidate-b4-g1b）', fill=INK, font=F(21)); dr.line([20, PH - 26, 20 + K, PH - 26], fill=INK, width=3); dr.text((26 + K, PH - 38), '1 cm', fill=INK, font=F(15))
    dr.rectangle([0, 0, PW - 1, PH - 1], outline=(206, 208, 212)); im.paste(pn, (20 + k * (PW + 20), TOP))
px = CK['info']['pixels']['cameras']; sw = CK['info']['sweep']['upper']; ln = CK['info']['lines']
top.text((20, TOP + PH + 14), '原机位逐像素求交（几何，不是实拍）：sill_inside 720p 穿出全船的像素 %d → %d，1080p %d → %d；站位低头 1080p %d → %d。工程 15 + 15 条复核视线：全部先命中实体。'
         % (px['sill_inside 720p']['seeOutBefore']['pixels'], px['sill_inside 720p']['seeOutAfter']['pixels'], px['sill_inside 1080p']['seeOutBefore']['pixels'], px['sill_inside 1080p']['seeOutAfter']['pixels'], px['standing-sill 1080p']['seeOutBefore']['pixels'], px['standing-sill 1080p']['seeOutAfter']['pixels']), fill=INK, font=F(16))
top.text((20, TOP + PH + 44), '完整上段对回边：0–134.03° 每 0.125° 共 %d 个姿态交线 %d，float32 顶点交线 %d；穿缝随机直线 %d 条中原有 %d 条通入舱内，现为 %d 条。'
         % (sw['poses'], sw['crossings'], sw['float32']['crossings'], ln['linesTried'], ln['runFreeBefore'], ln['runFreeAfter']), fill=INK, font=F(16))
im.save(OUT); print('W1_SECTION', OUT, im.size)
