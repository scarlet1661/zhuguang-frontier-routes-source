# ART-SHIP-TL26 TL26-BATCH-04 group 1d (Claude): section drawing of the head of the boarding door, door closed, drawn from data/pieces.npz and
# data/group.json (model coordinates; looking along the ship towards the bow: outboard on the left, inboard on the right, up is up).
# Left panel: candidate-b4-g1c, the wedge of lines that pass through the gap. Right panel: with the head lip.
# Usage: python w2_section.py <work dir> <out.png>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
WORK, OUT = sys.argv[1:3]; G = json.load(open(os.path.join(WORK, 'data', 'group.json'), encoding='utf-8')); CK = json.load(open(os.path.join(WORK, 'data', 'check.json'), encoding='utf-8')); C = B.Pieces(os.path.join(WORK, 'data', 'pieces.npz'))
FR = G['frame']; ORG, U3, N3 = np.array(FR['originUECm']), np.array(FR['tAxisUE']), np.array(FR['nAxisUE']); RO, SA, VA = np.array(FR['rampOriginUECm']), np.array(FR['sAxisUE']), np.array(FR['vAxisUE']); LIP, SLOT = G['lip'], G['slot']
yz = lambda t, n: (ORG + t * U3 + n * N3)[1:]; sv = lambda s, v: (RO + s * SA + v * VA)[1:]
F = lambda n: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', n); PW, PH, K, TOP = 800, 600, 34.0, 100; CY, CZ = -427.6, 207.2
INK, MUTE, HULLC, INTC, DOORC, LOWC, LIPC, DIM = (28, 30, 34), (104, 108, 114), (70, 74, 82), (150, 154, 160), (36, 92, 160), (96, 150, 200), (196, 72, 36), (20, 120, 96)
def section(x0, parts):
    T, O = C.tris(np.isin(C.part, parts)); m = (T[:, :, 0].min(1) <= x0) & (T[:, :, 0].max(1) >= x0); out = []
    for t, o in zip(T[m], O[m]):
        p = [t[i] + (t[j] - t[i]) * (x0 - t[i][0]) / (t[j][0] - t[i][0]) for i, j in ((0, 1), (1, 2), (2, 0)) if (t[i][0] - x0) * (t[j][0] - x0) < 0]
        if len(p) == 2: out.append((C.part[o], C.piece[o], p[0][1:], p[1][1:]))
    return out
SEG = section(765.3, ['SM_TL26_Hull_Crew', 'SM_TL26_Interior_Crew', 'SM_TL26_BoardingRamp', 'SM_TL26_BoardingRampLower']); WEB = [s for s in section(743.0, ['SM_TL26_BoardingRamp']) if s[1].startswith('side_')]; WALL = [s for s in section(739.0, ['SM_TL26_Interior_Crew']) if s[1] == 'liner']
im = Image.new('RGB', (PW * 2 + 60, PH + TOP + 96), (247, 247, 245)); top = ImageDraw.Draw(im)
top.text((20, 14), '听澜 TL-26 · 左舷登船门门楣 · 遮缝回边 · 截面示意（沿船体向船首看，门关闭）', fill=INK, font=F(26))
top.text((20, 58), '按模型坐标绘制的作者示意图，不是渲染图。黄色 = 能穿过 0.5 cm 运行间隙的全部直线所占的范围；橙色 = 新增的固定回边 SM_TL26_BoardingHeadLip。', fill=MUTE, font=F(17))
def dashed(dr, p, q, col, w=2, on=6, off=5):
    p, q = np.array(p, float), np.array(q, float); L = np.linalg.norm(q - p)
    if L < 1: return
    u = (q - p) / L
    for i in range(int(L // (on + off)) + 1): dr.line([tuple(p + u * i * (on + off)), tuple(p + u * min(i * (on + off) + on, L))], fill=col, width=w)
for k in range(2):
    pn = Image.new('RGB', (PW, PH), (255, 255, 255)); dr = ImageDraw.Draw(pn); X = lambda p: (PW / 2 + (p[0] - CY) * K, PH / 2 - (p[1] - CZ) * K); withlip = k == 1; km = SLOT['steepestLineNPerT']; g = SLOT['gapCm']
    # where a line of slope q off the face (through the outer edge, n = q t) meets the plane of the lip face: v = V0
    def t_at_plane(q):
        d = (ORG + 1.0 * U3 + q * N3 - ORG); dv = float(d @ VA); v_org = float((ORG - RO) @ VA); return (LIP['faceTowardsTheDoorAtV'] - v_org) / dv
    tend = 30.0; poly = [X(yz(0, 0)), X(yz(tend, 0)), X(yz(tend, km * tend)), X(yz(SLOT['toT'], g)), X(yz(SLOT['fromT'], g)), X(yz(-6, g + 6 * 0.02)), X(yz(-6, -6 * 0.35))]
    if withlip: tf, ts = t_at_plane(0.0), t_at_plane(km); poly = [X(yz(0, 0)), X(yz(tf, 0)), X(yz(ts, km * ts)), X(yz(SLOT['toT'], g)), X(yz(SLOT['fromT'], g)), X(yz(-6, g + 6 * 0.02)), X(yz(-6, -6 * 0.35))]
    dr.polygon(poly, fill=(250, 232, 150))
    for part, piece, a, b in SEG:
        col, w = (HULLC, 4) if part.endswith('Hull_Crew') else (INTC, 3) if part.endswith('Interior_Crew') else (LOWC, 2) if part.endswith('Lower') else (DOORC, 3); dr.line([X(a), X(b)], fill=col, width=w)
    for part, piece, a, b in WEB: dashed(dr, X(a), X(b), (110, 150, 200))
    for part, piece, a, b in WALL: dashed(dr, X(a), X(b), (170, 174, 180), 2, 3, 5)
    for tt in (0.3, 0.6, 0.9):
        q = km * tt; te = t_at_plane(q) if withlip else 26.0; a = yz(-5, -5 * q * 0.2); b = yz(te, q * te); dr.line([X(a), X(b)], fill=(200, 150, 20), width=2)
        if withlip: e = X(b); dr.ellipse([e[0] - 4, e[1] - 4, e[0] + 4, e[1] + 4], fill=LIPC)
    if withlip: P = [sv(*p) for p in LIP['profileSV']]; dr.polygon([X(p) for p in P], fill=(240, 170, 130)); dr.line([X(P[0]), X(P[1]), X(P[2]), X(P[3])], fill=LIPC, width=4)
    def T(p, s, col=INK, f=17, lead=None):
        x, y = X(p); w = dr.textlength(s, font=F(f))
        if lead is not None: dr.line([X(lead), ((x - 4) if X(lead)[0] < x else (x + w + 4), y + f * 0.7)], fill=MUTE, width=1)
        dr.text((x, y), s, fill=col, font=F(f))
    T((-439.0, 214.6), '船外', MUTE, 17); T((-419.0, 199.6), '舱内', MUTE, 17); T((-439.0, 209.4), '上段门体', DOORC, 18); T((-439.0, 208.6), '（关门位）', DOORC, 16)
    T((-439.0, 212.2), '运行间隙 0.5 cm', DIM, 16, lead=yz(1.3, 0.25)); T((-430.6, 212.6), '船壳门楣斜面', HULLC, 17, lead=yz(6.0, 0)); T((-421.4, 214.2), '内衬', INTC, 16, lead=sv(218.0, 15.1))
    T((-439.0, 203.4), '门两侧槽钢上端（虚线）', (80, 120, 180), 15, lead=sv(212.6, 9.6)); T((-439.0, 201.2), '门侧墙面内衬（灰点线）', (130, 134, 140), 15, lead=sv(208.6, 9.33))
    if withlip:
        T((-422.9, 207.6), '遮缝回边', LIPC, 18, lead=sv(212.6, 10.9)); T((-422.9, 206.7), '自门楣斜面垂下 %.1f cm' % LIP['hangsBelowTheFaceCm'], LIPC, 15); T((-422.9, 206.0), '根部与两端各埋入 %.1f cm' % LIP['letIntoTheHullCm'], LIPC, 15)
        T((-422.9, 204.4), '伸过最陡的穿缝直线 %.2f cm' % LIP['reachesBeyondTheSteepestLineCm'], LIPC, 15, lead=sv(LIP['freeEdgeAtS'] + 0.25, LIP['faceTowardsTheDoorAtV']))
        T((-422.9, 203.2), '离门体最近 %.2f cm' % CK['info']['sweep']['upper']['closedNearestCm'], DIM, 15, lead=sv(212.8, 9.9)); T((-422.9, 202.5), '（关门位；开门时门体只会离开）', DIM, 14)
        T((-422.9, 201.4), '朝舱内一面收在墙面内衬之内', MUTE, 14)
    else: T((-422.9, 204.6), '黄色范围内的直线', (150, 110, 10), 16, lead=yz(11.0, 1.0)); T((-422.9, 203.8), '从船外直通舱内', (150, 110, 10), 16)
    dr.text((14, 10), '加回边后（本次）' if withlip else '现状（candidate-b4-g1c）', fill=INK, font=F(21)); dr.line([20, PH - 26, 20 + K, PH - 26], fill=INK, width=3); dr.text((26 + K, PH - 38), '1 cm', fill=INK, font=F(15))
    dr.rectangle([0, 0, PW - 1, PH - 1], outline=(206, 208, 212)); im.paste(pn, (20 + k * (PW + 20), TOP))
px = CK['info']['pixels']['cameras']; sw = CK['info']['sweep']['upper']; ln = CK['info']['lines']; ry = CK['info']['rays']
top.text((20, TOP + PH + 14), '原机位逐像素求交（几何，不是实拍）：head_inside 720p 穿出全船的像素 %d → %d，1080p %d → %d；站位抬头 1080p %d → %d。两档各 15 条复核视线：原全部穿出全船，现全部先命中实体。'
         % (px['head_inside 720p']['seeOutBefore']['pixels'], px['head_inside 720p']['seeOutAfter']['pixels'], px['head_inside 1080p']['seeOutBefore']['pixels'], px['head_inside 1080p']['seeOutAfter']['pixels'], px['standing-head 1080p']['seeOutBefore']['pixels'], px['standing-head 1080p']['seeOutAfter']['pixels']), fill=INK, font=F(16))
top.text((20, TOP + PH + 44), '完整上段对回边：0–134.03° 每 0.125° 共 %d 个姿态交线 %d，float32 顶点交线 %d；穿缝随机直线 %d 条中原有 %d 条通入舱内，现为 %d 条。'
         % (sw['poses'], sw['crossings'], sw['float32']['crossings'], ln['linesTried'], ln['runFreeBefore'], ln['runFreeAfter']), fill=INK, font=F(16))
im.save(OUT); print('W2_SECTION', OUT, im.size)
