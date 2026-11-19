# MAIN650 sheets: (1) same-camera 720p pairs for the deck eye and the berth look-back (Hub645 berth-orbit-toward-hall), captions outside the images, no
# magnification; (2) plan: installed walking-band footprint, the docking head, the assumed ship (dashed), the skew detail at the ship end, and - backup -
# the 3.4 m corridor footprint along the widest path with its first conflict and longest straight run.   Usage: python d1_sheets.py <out dir> <head dir> <backup dir>
import os, sys, json, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
OUT, HD, BK = sys.argv[1:4]; F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s); R = os.path.join(OUT, 'rnd'); os.makedirs(os.path.join(OUT, 'sheets'), exist_ok=True)
L = json.load(open(os.path.join(HD, 'layout.json'), encoding='utf-8')); BKJ = json.load(open(os.path.join(BK, 'corridor-backup.json'), encoding='utf-8')); RR = json.load(open(os.path.join(R, 'render-report.json'), encoding='utf-8'))
DIST = {'berth-back': 217.1, 'approach-east': 232.5, 'deck': 17.3, 'arrival': 409.7, 'overview': 613.3}
M = {}
for v in ('berth-back', 'deck', 'approach-east', 'arrival', 'overview'):
    b, a = Image.open(os.path.join(R, 'DH_%s_before.png' % v)).convert('RGB'), Image.open(os.path.join(R, 'DH_%s_after.png' % v)).convert('RGB')
    lb, la = np.asarray(b, float) @ [0.2126, 0.7152, 0.0722], np.asarray(a, float) @ [0.2126, 0.7152, 0.0722]; m = np.abs(la - lb) > 6; ys, xs = np.where(m)
    M[v] = {'pixelsChanged': int(m.sum()), 'box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if m.any() else None, 'distanceToHeadM': DIST[v], 'camera': RR['views'][v]['source']}
for v, title in (('deck', '甲板人眼（新机位，人在甲板上，眼高 1.60 m，距接驳头约 17 m）'), ('berth-back', '泊位外视回望（游戏外视 Hub645 berth-orbit-toward-hall，距接驳头约 217 m）')):
    b, a = Image.open(os.path.join(R, 'DH_%s_before.png' % v)).convert('RGB'), Image.open(os.path.join(R, 'DH_%s_after.png' % v)).convert('RGB')
    sh = Image.new('RGB', (1280 * 2 + 24, 720 + 92), (18, 24, 28)); d = ImageDraw.Draw(sh); sh.paste(b, (0, 86)); sh.paste(a, (1304, 86))
    d.text((10, 8), title + ' · 720p 原大 · CPU 同机位同光照（WORLD-04 预览太阳）', font=F(21), fill=(240, 240, 240)); d.text((6, 52), 'CPU 前：现装站体灰盒', font=F(18), fill=(220, 220, 220)); d.text((1310, 52), 'CPU 后：+ 东侧接驳头灰模（合成预览，非实拍）', font=F(18), fill=(255, 200, 120))
    sh.save(os.path.join(OUT, 'sheets', 'pair_%s_720.png' % v))
# ---------------------------------------------------------------- plan
Z = np.load(os.path.join(BK, 'corridor.npz')); OB, SU, PADm, xs, ys, PATH = Z['OBST'], Z['SUPP'], Z['PAD'], Z['xs'], Z['ys'], Z['path']; G = float(xs[1] - xs[0])
S = 6.0; PX0, PX1, PY0, PY1 = -5.0, 160.0, 55.0, 180.0; PW, PH = int((PX1 - PX0) * S), int((PY1 - PY0) * S); P = lambda x, y: ((x - PX0) * S, (y - PY0) * S)
A = np.zeros((len(ys), len(xs), 3), np.uint8); A[:] = (24, 28, 32); A[SU.T] = (66, 70, 76); A[(PADm & SU).T] = (48, 52, 80); A[OB.T] = (150, 104, 70)
base = Image.fromarray(A).resize((int(len(xs) * G * S), int(len(ys) * G * S)), Image.NEAREST); im = Image.new('RGB', (PW, PH), (24, 28, 32)); im.paste(base, (int((xs[0] - G / 2 - PX0) * S), int((ys[0] - G / 2 - PY0) * S))); d = ImageDraw.Draw(im, 'RGBA')
# corridor footprint along the widest path (3.4 m wide)
for k in range(len(PATH) - 1):
    a, b = PATH[k], PATH[k + 1]; d.line([P(*a), P(*b)], fill=(120, 200, 255, 70), width=int(3.4 * S))
d.line([P(*p) for p in PATH[::4]], fill=(120, 200, 255), width=2)
ls = BKJ['longestStraightFromTo']; d.line([P(*ls[0]), P(*ls[1])], fill=(255, 210, 90), width=3)
fc = BKJ['firstConflict']['atSiteM']; d.ellipse([P(fc[0] - 1.6, fc[1] - 1.6), P(fc[0] + 1.6, fc[1] + 1.6)], outline=(255, 90, 90), width=3)
# head
HT = np.load(os.path.join(HD, 'head_tris_m.npy'))
for t in HT[np.argsort(HT[:, :, 2].max(1))]: d.polygon([P(*v[:2]) for v in t], fill=(255, 170, 90))
# assumed ship (dashed) and the port side
def dash(p0, p1, col, w=3, on=10, off=7):
    a_, b_ = np.array(P(*p0)), np.array(P(*p1)); Ln = np.linalg.norm(b_ - a_); t = 0.0
    while t < Ln: s_, e_ = t, min(t + on, Ln); d.line([tuple(a_ + (b_ - a_) * s_ / Ln), tuple(a_ + (b_ - a_) * e_ / Ln)], fill=col, width=w); t += on + off
for p0, p1 in (((120, 95), (144, 95)), ((144, 95), (144, 175)), ((144, 175), (120, 175)), ((120, 175), (120, 95))): dash(p0, p1, (255, 120, 200))
d.line([P(120, 120), P(120, 150)], fill=(255, 120, 200), width=5); d.polygon([P(132, 97), P(129, 103), P(135, 103)], fill=(255, 120, 200))
f14, f16 = F(14), F(16)
d.text(P(121, 150.5), '假设大船 80×24 m', font=f14, fill=(255, 160, 215)); d.text(P(122, 153.5), '艏向 −Y，左舷 x 120 贴站', font=f14, fill=(255, 160, 215))
d.text(P(84, 140.0), '接驳头：前室 + 进站门（西面）', font=f16, fill=(255, 190, 120)); d.text(P(84, 143.3), '短管 8.06 m，轴偏东 29.7°', font=f14, fill=(255, 190, 120))
d.text(P(fc[0] + 2, fc[1] + 1.5), '首处冲突：005 连接廊东墙（终点，需开洞）', font=f14, fill=(255, 130, 130)); d.text(P(40, 96), '最长直段 %.1f m' % BKJ['longestStraightM'], font=f14, fill=(255, 220, 120))
d.text(P(52, 117.5), '密闭通道占地 3.4 m 宽 × %.1f m（备用，只画占地）' % BKJ['widestPathLengthM'], font=f14, fill=(150, 210, 255)); d.text(P(-3, 57), 'S0 坪（保护）', font=f14, fill=(150, 160, 230))
for x in range(0, 151, 20): d.text(P(x, PY1 - 3.2), str(x), font=F(12), fill=(210, 210, 210))
for y in range(60, 181, 20): d.text(P(PX0 + 0.5, y), str(y), font=F(12), fill=(210, 210, 210))
# skew detail inset (plan, 1 : 40 of the ship end)
INS = Image.new('RGB', (440, 420), (18, 24, 28)); di = ImageDraw.Draw(INS, 'RGBA'); SD = 40.0; ox, oy = 15, 40; Q = lambda x, y: (ox + (x - 111.0) * SD, oy + (y - 130.5) * SD)
di.rectangle([2, 2, 437, 417], outline=(200, 200, 200)); di.text((ox, oy - 26), '船侧端口细部（俯视，约 40 px/m）', font=f14, fill=(240, 240, 240))
A0, A1 = np.array([113.0, 133.0]), np.array([120.0, 137.0]); AX = (A1 - A0) / np.linalg.norm(A1 - A0); PERP = np.array([-AX[1], AX[0]])
sk = L['sizesM']['shipCollar']['skewAdaptorM']; tb = A1 - AX * sk
for sgn in (-1, 1): di.line([Q(*(A0 + PERP * 1.7 * sgn)), Q(*(tb + PERP * 1.7 * sgn))], fill=(255, 190, 120), width=3)
di.line([Q(*A0), Q(*A1)], fill=(255, 255, 255), width=1); di.rectangle([Q(119.6, 134.8), Q(120.4, 139.2)], outline=(255, 120, 200), width=3); di.line([Q(120.0, 135.8), Q(120.0, 138.2)], fill=(255, 230, 120), width=4)
di.line([Q(120.4, 131.0), Q(120.4, 141.0)], fill=(255, 120, 200), width=1); di.text(Q(118.0, 131.0), '船舷 x 120', font=F(13), fill=(255, 160, 215)); di.text(Q(113.2, 131.2), '管轴偏东 29.7°', font=F(13), fill=(255, 255, 255))
di.text(Q(111.2, 137.7), '斜接转接 %.2f m：管子止于远角触环处，' % sk, font=F(13), fill=(255, 220, 160)); di.text(Q(111.2, 138.3), '对接环正对船舷（法线 −X），由转接段吃掉 30°', font=F(13), fill=(255, 220, 160))
di.text(Q(111.2, 138.9), '黄线 = 船门 2.0 宽，门高参数（默认 %.1f m）' % L['parameters']['shipDoorHeightM'], font=F(13), fill=(255, 230, 120))
sh = Image.new('RGB', (PW + 40 + 470, PH + 160), (18, 24, 28)); e = ImageDraw.Draw(sh); sh.paste(im, (20, 80)); sh.paste(INS, (PW + 50, 80))
e.text((20, 14), '北辰东侧大型船站端接驳头 · 平面（站点 UE 米，x 右，+y 下；人行高度带占位）', font=F(24), fill=(240, 240, 240))
e.text((20, 50), '橙 = 接驳头灰模；褐 = 人行 / 通道高度内现装构件；粉虚线 = 假设大船；蓝带 = 备用密闭通道占地（未铺设）；红圈 = 首处冲突', font=F(14), fill=(170, 180, 186))
e.text((20, PH + 92), 'MAIN649 储罐支座在西侧 x −98…−48，离这条线东西向 ≥ 51 m（工程复核）；本 CPU 场景缺其源件，已在记录中注明。保留 S0、现装墙、航路，运营关闭。', font=F(14), fill=(200, 205, 210))
sh.save(os.path.join(OUT, 'sheets', 'east-dock-plan.png'))
json.dump(M, open(os.path.join(OUT, 'sheets', 'frame-metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print(json.dumps(M, ensure_ascii=False))
