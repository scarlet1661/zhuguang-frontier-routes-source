# TL26 helm door study (Claude): figures.
#   DH_A.png / DH_B.png   per version, native 1280 x 720 tiles in one row: R2 standing closed | R2 half open | oblique grey close-up, leaf 10 cm short of closed
#                         (same cameras, lights, exposure)
#   DH_now.png            the same three frames of the current scene (P0 slab leaf in plain returns)
#   DH_A_section.png / DH_B_section.png   true plan section at z 140 cut from the layout pieces (every face crossing the plane drawn as its line, coloured by zone),
#                         insets at the pocket mouth, the window (B) and the receiving jamb, leaf closed; dimensions from data/layout.json and check.json
# Usage: python -B dh_figs.py <work> <out dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, OUT = sys.argv[1:3]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
CK = json.load(open(j(W, 'check.json'), encoding='utf-8')); LAY = json.load(open(j(W, 'layout.json'), encoding='utf-8')); RW = j(W, 'views', 'raw')
SRC = '图像来源：Blender CPU 渲染（Claude），不是客户端实拍 · Cycles 64 采样 · P0 预览灯组 · 材质图曝光 0、灰模曝光 −1.3，各版同机位同曝光'
CAM = 'R2 站姿：staging-p0 layout.json 的 R2_pilot 前室路点 (790, −300) + 站姿眼高 162，朝驾驶舱门路点看 (880, −268, 149)，hfov 76；斜侧灰模：前室一侧斜看门边近景 (848, −258, 150) → (879, −229, 118)，hfov 42，门扇停在离合拢 10 cm'
FLAGS = '选稿预览：未出 FBX、未装船、未进 Unreal、未做 GPU 验证（installed / unrealVerified / gpuVerified = false）'
def sheet(tiles, title, foot, fn, cols=3):
    W1, H1, G, LH = 1280, 720, 12, 40; rows = (len(tiles) + cols - 1) // cols
    im = Image.new('RGB', (cols * W1 + (cols + 1) * G, 56 + rows * (LH + H1 + G) + 28 * len(foot) + 12), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, (p, lab) in enumerate(tiles):
        x = G + (k % cols) * (W1 + G); y = 56 + (k // cols) * (LH + H1 + G); d.text((x + 4, y + 4), lab, font=F(22), fill=YEL)
        src = Image.open(p).convert('RGB'); assert src.size == (W1, H1), src.size; im.paste(src, (x, y + LH))
    y = 56 + rows * (LH + H1 + G)
    for i, t in enumerate(foot): d.text((G, y + 28 * i), t, font=F(16), fill=SUB)
    im.save(j(OUT, fn)); print(fn, im.size)
os.makedirs(OUT, exist_ok=True)
fr = lambda name, kind, tag: j(RW, 'M1_%s_%s_%s.png' % (name, kind, tag))
for tag, title, notes in (
        ('A', '听澜 TL-26 · 驾驶舱滑门 A 齐平折板门 · 同机位关门 / 半开 / 门边近景（P0 灯组、同曝光）',
         ['门扇 4.0 厚：一张门皮绕前缘折成三折面的鼻头（两道 18° 折 + 1.2 平面），合门时鼻头停在接收槽底 r 1.25 泡形密封条前 0.05，两条翅片密封搭在折边上；门面平，两面各一只凹拉手',
          '袋口：墙皮 1.0，槽宽 6.0（x 877–883），袋口两条刮条（离门皮 0.05）、袋口里地面两根导向柱（离门皮 0.1）；门框：两面各一圈 0.3 厚、3.5 宽的铝压条（不占净宽）',
          '核对：合门时与任何件不交叉；向袋里滑到 95.55 才碰袋底（行程 93 + 余量 2.55）；合门方向再走 0.06 碰密封条；净宽 90.0 不变；R2 余量 7.8 → 7.7；共面重叠 0',
          CAM, SRC, FLAGS]),
        ('B', '听澜 TL-26 · 驾驶舱滑门 B 窄观察窗门 · 同机位关门 / 半开 / 门边近景（P0 灯组、同曝光）',
         ['门扇 3.2 厚，窄窗 14 × 64（y −278…−264，z 112–176）正对 R2 眼点到驾驶座的视线；玻璃 0.6 居中，两面各一圈 0.6 厚、2.0 宽的压框，压过洞口 0.8，压框和玻璃之间是 1.3 的胶条',
          '门前缘装门上密封条，合门时离接收槽底 0.05；袋口：墙皮 1.0，槽宽 6.0，压框过袋口离刮条 0.05、离袋壁 0.8；门框：两面各一圈 1.2 厚、5.0 宽的门套',
          '核对：合门时不交叉；滑到 95.55 才碰袋底；合门方向 0.06 碰槽底；净宽 90.0 不变；R2 余量 7.8 → 7.3；从 R2 站姿看到坐着的驾驶员头部 24/36 个点（左右挪 15 cm：1/36、9/36）；A 和现状都是 0',
          CAM, SRC, FLAGS])):
    sheet([(fr('dh_r2', 'look', tag), '%s · R2 站姿 · 关门' % tag), (fr('dh_r2', 'look', tag + '_half'), '%s · R2 站姿 · 半开（门向 −Y 退 46.5 cm 进墙袋）' % tag),
           (fr('dh_edge', 'grey', tag + '_near'), '%s · 斜侧灰模 · 门边离合拢 10 cm，正进入接收框' % tag)], title, notes, 'DH_%s.png' % tag)
sheet([(fr('dh_r2', 'look', 'now'), '现状 · R2 站姿 · 关门'), (fr('dh_r2', 'look', 'now_half'), '现状 · R2 站姿 · 半开'), (fr('dh_edge', 'grey', 'now_near'), '现状 · 斜侧灰模 · 门边离合拢 10 cm')],
      '听澜 TL-26 · 驾驶舱滑门现状（P0 4 cm 平板门扇，门洞只有三块平回边，没有袋口和接收槽）· 同机位参照', [CAM, SRC], 'DH_now.png')
# ---------------- plan sections at z 140
ZC = 140.0
COL = {'door': (230, 230, 225), 'alloy': (150, 190, 240), 'liner_tech': (170, 170, 160), 'gasket': (90, 90, 90), 'graphite': (120, 120, 120), 'glass': (120, 210, 230), 'bulkhead': (200, 160, 110), 'liner': (190, 190, 180)}
def section(tag):
    D = np.load(j(W, tag, 'data', 'pieces.npz')); n = D['n']; off = np.r_[0, np.cumsum(n)]; P = D['pts']; zn = D['zone'].astype(str); pc = D['piece'].astype(str); out = []
    for f in range(len(n)):
        V = P[off[f]:off[f + 1]]
        if V[:, 0].max() < 868 or V[:, 0].min() > 892 or V[:, 1].max() < -330 or V[:, 1].min() > -210 or V[:, 2].min() > ZC or V[:, 2].max() < ZC: continue
        q = []
        for a, b in zip(V, np.roll(V, -1, 0)):
            if (a[2] - ZC) * (b[2] - ZC) < 0: t = (ZC - a[2]) / (b[2] - a[2]); q.append(a + t * (b - a))
            elif a[2] == ZC: q.append(a)
        if len(q) >= 2: out.append((np.array(q)[:, :2], zn[f], pc[f]))
    return out
def inset(segs, y0, y1, x0, x1, s, title, notes):
    pw, ph = int((y1 - y0) * s), int((x1 - x0) * s); im = Image.new('RGB', (pw + 20, ph + 70 + 24 * len(notes)), BG); d = ImageDraw.Draw(im); d.text((10, 6), title, font=F(20), fill=INK)
    m = lambda x, y: (10 + (y - y0) * s, 40 + (x1 - x) * s)               # y to the right (+y), x up (+x = helm side)
    d.rectangle([10, 40, 10 + pw, 40 + ph], outline=(70, 72, 76))
    for g in range(int(np.ceil(y0)), int(y1) + 1):
        if g % 5 == 0: d.line([m(x0, g), m(x1, g)], fill=(40, 42, 46)); d.text((m(x0, g)[0] - 14, 40 + ph + 2), str(g), font=F(12), fill=SUB)
    for g in range(int(np.ceil(x0)), int(x1) + 1):
        if g % 2 == 0: d.line([m(g, y0), m(g, y1)], fill=(40, 42, 46)); d.text((12, m(g, y0)[1] - 8), str(g), font=F(12), fill=SUB)
    for q, z_, p_ in segs:
        pts = [m(x, y) for x, y in q]; c = COL.get(z_, (200, 200, 200))
        for a, b in zip(pts, pts[1:]): d.line([a, b], fill=c, width=3)
    for lab, yy in (('驾驶舱一侧（x 大）', 44), ('前室一侧（x 小）', 40 + ph - 22)): d.text((10 + pw - 6 - d.textlength(lab, font=F(14)), yy), lab, font=F(14), fill=SUB)
    for i, t in enumerate(notes): d.text((10, 40 + ph + 22 + 24 * i), t, font=F(15), fill=SUB)
    return im
for tag in ('A', 'B'):
    sg = section(tag); g = CK[tag]['gapsClosed']; S_ = 30
    ins = [inset(sg, -322.0, -307.0, 873.5, 886.5, S_, '袋口（y −315 处，门关）', ['墙皮 876 / 884，袋壁 877 / 883 → 墙皮 1.0、槽宽 6.0', '刮条离门 %.2f；导向柱在地面（z 0–4，此截面看不到），离门 %.2f' % (g['dh_mouth_wiper'], g['dh_floor_guide']), '门尾进袋 1.5；全开时门头退到 y −316.5，袋底在 −412'])]
    if tag == 'B': ins.append(inset(sg, -282.0, -260.0, 873.5, 886.5, S_, '观察窗（y −278…−264）', ['门芯 878.4–881.6（3.2），压框面 877.8 / 882.2（各凸 0.6）', '压框压过洞口 0.8，胶条 1.3，玻璃 879.7–880.3（0.6）']))
    ins.append(inset(sg, -233.0, -218.0, 873.5, 886.5, S_, '接收框（y −225 处，门关）', (['门皮 4.0（878–882）折成三折面鼻头，鼻头平面 1.2', '鼻头离泡形密封条 %.2f，翅片密封离折边 %.2f；槽底 y −221.5' % (g['dh_receiver_seal_rnd'], g['dh_receiver_fin'])] if tag == 'A' else
                                                                                         ['门前缘倒角 0.4，门上密封条 1.6 × 0.8', '密封条离槽底 %.2f（y −223.45），翅片离门芯 %.2f' % (g['dh_receiver'], g['dh_receiver_fin'])])))
    Wt = max(1720, sum(i.size[0] for i in ins) + 12 * (len(ins) + 1)); Ht = max(i.size[1] for i in ins) + 120
    im = Image.new('RGB', (Wt, Ht), BG); d = ImageDraw.Draw(im); d.text((12, 12), '听澜 TL-26 · 驾驶舱滑门 %s · z 140 真实平面截面（由选稿网格切出，每个面一条线，按色区着色；不是渲染）' % tag, font=F(22), fill=INK); x = 12
    for i in ins: im.paste(i, (x, 50)); x += i.size[0] + 12
    leg = '色：浅白 = 门皮（door）· 蓝 = 铝框 / 接收槽（alloy）· 灰褐 = 袋壁 / 门套（liner_tech）· 深灰 = 密封 / 胶条（gasket）· 青 = 玻璃 · 橙褐 = 原舱壁墙皮（bulkhead）'
    d.text((12, Ht - 60), leg, font=F(15), fill=SUB); d.text((12, Ht - 34), '网格线 y 每 5 cm、x 每 2 cm；向右 = +y（门关的方向），向上 = +x（驾驶舱一侧）', font=F(15), fill=SUB)
    im.save(j(OUT, 'DH_%s_section.png' % tag)); print('DH_%s_section.png' % tag, im.size)
