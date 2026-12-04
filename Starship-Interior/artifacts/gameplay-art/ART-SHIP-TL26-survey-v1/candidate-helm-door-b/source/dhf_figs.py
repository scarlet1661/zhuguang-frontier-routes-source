# TL26 helm door B, formal (Claude): frame comparison with the study and the figures.
#   data/frame-compare.json   each formal frame against the study B frame of the same camera (closed = B, half = B_half, near = B_near): per-channel max difference and pixels over 8
#   DHF_before_after.png      same cameras, native 1280 x 720 tiles: R2 standing now | B closed | B fully open; R2 B half open | grey edge close-up now | B (leaf 10 cm short of closed)
#   DHF_head_section.png      true vertical section at y -300 (door closed) and y -240 cut from the formal pieces: leaf top, hanger cheeks, track rail, head channel, head lips, casing
#   DHF_collision.png         collision schematic from data/collision-diff.json: elevation from the vestibule (looking +x, +y to the right) and plan, bulkhead_helm boxes, the 6 casing boxes
# Usage: python -B dhf_figs.py <study package dir> <work dir> <base collision-proposal.json> <out views dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ST, W, BASEC, OUT = sys.argv[1:5]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); CD = json.load(open(j(W, 'data', 'collision-diff.json'), encoding='utf-8')); CB = json.load(open(BASEC, encoding='utf-8'))
SR, RW = j(ST, 'views', 'raw'), j(W, 'views', 'raw')
PAIRS = [('dh_r2_look', 'dh_r2_look_B'), ('dh_r2half_look', 'dh_r2_look_B_half'), ('dh_edgenear_grey', 'dh_edge_grey_B_near')]
FC = {}
for a, b in PAIRS:
    x = np.asarray(Image.open(j(RW, 'M1_%s_cand.png' % a)).convert('RGB')).astype(int); y = np.asarray(Image.open(j(SR, 'M1_%s.png' % b)).convert('RGB')).astype(int); dd = np.abs(x - y)
    FC['M1_%s_cand.png' % a] = {'study': 'preview-helm-door/views/raw/M1_%s.png' % b, 'maxChannelDiff': int(dd.max()), 'pixelsOver8': int((dd.max(2) > 8).sum()), 'pixels': int(dd.shape[0] * dd.shape[1])}
json.dump({'note': 'formal frames (pieces.npz, leaf and pane posed by data/placements.json) against the study B frames of the same camera, per channel 0..255; M1_dh_r2open_look_cand.png has no study frame',
           'frames': FC}, open(j(W, 'data', 'frame-compare.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for k, v in FC.items(): print(k, v['maxChannelDiff'], v['pixelsOver8'])
SRC = '图像来源：Blender CPU 渲染（Claude），不是客户端实拍 · Cycles 64 采样 · P0 预览灯组 · 材质图曝光 0、灰模曝光 −1.3 · 现状 = 当前累计装配（Interior_Crew 12f4ad30）'
FLAGS = '未装船、未进 Unreal、未做 GPU 验证（installed / unrealVerified / gpuVerified = false）'
def sheet(tiles, title, foot, fn, cols):
    W1, H1, G, LH = 1280, 720, 12, 40; rows = (len(tiles) + cols - 1) // cols
    im = Image.new('RGB', (cols * W1 + (cols + 1) * G, 56 + rows * (LH + H1 + G) + 30 * len(foot) + 12), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, (p, lab, now) in enumerate(tiles):
        x = G + (k % cols) * (W1 + G); y = 56 + (k // cols) * (LH + H1 + G); d.text((x + 4, y + 4), lab, font=F(22), fill=INK if now else YEL)
        src = Image.open(p).convert('RGB'); assert src.size == (W1, H1), src.size; im.paste(src, (x, y + LH))
    y = 56 + rows * (LH + H1 + G)
    for i, t in enumerate(foot): d.text((G, y + 30 * i), t, font=F(16), fill=SUB)
    im.save(j(OUT, fn)); print(fn, im.size)
os.makedirs(OUT, exist_ok=True)
S1 = CK['study']['studyRulesOnFormal']; RM = CK['collision']['routeMarginCm']; mx = max(v['maxChannelDiff'] for v in FC.values()); npx = max(v['pixelsOver8'] for v in FC.values())
sheet([(j(SR, 'M1_dh_r2_look_now.png'), '现状 · R2 站姿 · 关门（P0 平板门扇、三块平回边）', True), (j(RW, 'M1_dh_r2_look_cand.png'), 'B 正式件 · R2 站姿 · 关门（导出姿态）', False),
       (j(RW, 'M1_dh_r2open_look_cand.png'), 'B 正式件 · R2 站姿 · 全开（门退 93 cm 进墙袋）', False),
       (j(RW, 'M1_dh_r2half_look_cand.png'), 'B 正式件 · R2 站姿 · 半开（−46.5）', False), (j(SR, 'M1_dh_edge_grey_now_near.png'), '现状 · 斜侧灰模 · 门边离合拢 10 cm', True),
       (j(RW, 'M1_dh_edgenear_grey_cand.png'), 'B 正式件 · 斜侧灰模 · 门边离合拢 10 cm，正进入接收框', False)],
      '听澜 TL-26 · 驾驶舱滑门 B 窄观察窗门正式件 · 同机位装船前后（同光照、原尺寸 1280×720）',
      ['R2 站姿：staging-p0 R2_pilot 前室路点 (790, −300) + 眼高 162 → (880, −268, 149)，hfov 76；斜侧灰模 (848, −258, 150) → (879, −229, 118)，hfov 42；现状帧取自 preview-helm-door',
       '正式帧用正式件 pieces 渲染，门扇和窗玻璃是两个单独部件，按 data/placements.json 摆姿；和选稿 B 同机位原帧比：逐通道最大差 %d，超过 8 的像素最多 %d 个（data/frame-compare.json）；门顶吊挂小车在门头槽里，这些机位看不到' % (mx, npx),
       '核对：向袋里滑到 %.2f 才碰袋底，合门方向 +%.2f 碰槽底；净宽 90.0；碰撞盒 R2 余量 %.1f → %.1f；从 R2 站姿看到坐着的驾驶员头部 %s 个点（现状 0）'
       % (S1['slideOpen']['formal'][0], S1['slideClose']['formal'][0], RM['old']['R2_pilot'], RM['new']['R2_pilot'], json.load(open(j(W, 'data', 'check-study-rules.json'), encoding='utf-8'))['B']['sightClosed']['0.0']['pilotHead']),
       SRC, FLAGS], 'DHF_before_after.png', 3)
# ---------------- vertical sections through the head (planes y = const)
COL = {'door': (230, 230, 225), 'alloy': (150, 190, 240), 'liner_tech': (170, 170, 160), 'gasket': (110, 110, 110), 'graphite': (255, 170, 90), 'glass': (120, 210, 230), 'bulkhead': (200, 160, 110), 'liner': (190, 190, 180)}
D = np.load(j(W, 'data', 'pieces.npz')); n = D['n']; off = np.r_[0, np.cumsum(n)]; P = D['pts']; ZN = D['zone'].astype(str); PCn = D['piece'].astype(str)
def cut(yc, box):
    out = []
    for f in range(len(n)):
        V = P[off[f]:off[f + 1]]
        if V[:, 1].min() > yc or V[:, 1].max() < yc or V[:, 0].max() < box[0] or V[:, 0].min() > box[1] or V[:, 2].max() < box[2] or V[:, 2].min() > box[3]: continue
        q = []
        for a, b in zip(V, np.roll(V, -1, 0)):
            if (a[1] - yc) * (b[1] - yc) < 0: t = (yc - a[1]) / (b[1] - a[1]); q.append(a + t * (b - a))
            elif a[1] == yc: q.append(a)
        if len(q) >= 2: out.append((np.array(q)[:, [0, 2]], ZN[f], PCn[f]))
    return out
def panel(segs, box, s, title, notes):
    x0, x1, z0, z1 = box; pw, ph = int((x1 - x0) * s), int((z1 - z0) * s); im = Image.new('RGB', (pw + 70, ph + 80 + 24 * len(notes)), BG); d = ImageDraw.Draw(im); d.text((10, 6), title, font=F(20), fill=INK)
    m = lambda x, z: (50 + (x - x0) * s, 40 + (z1 - z) * s); d.rectangle([50, 40, 50 + pw, 40 + ph], outline=(70, 72, 76))
    for g in range(int(np.ceil(x0)), int(x1) + 1):
        if g % 2 == 0: d.line([m(g, z0), m(g, z1)], fill=(40, 42, 46)); d.text((m(g, z0)[0] - 14, 40 + ph + 4), str(g), font=F(12), fill=SUB)
    for g in range(int(np.ceil(z0)), int(z1) + 1):
        d.line([m(x0, g), m(x1, g)], fill=(40, 42, 46)); d.text((8, m(x0, g)[1] - 8), str(g), font=F(12), fill=SUB)
    PIM = Image.new('RGB', (pw + 1, ph + 1), (0, 0, 0)); dp = ImageDraw.Draw(PIM); mm = lambda x, z: ((x - x0) * s, (z1 - z) * s)     # own sub-image: lines leaving the box are cut off
    for q, z_, p_ in segs:
        pts = [mm(x, z) for x, z in q]
        for a, b in zip(pts, pts[1:]): dp.line([a, b], fill=COL.get(z_, (200, 200, 200)), width=3)
    msk = Image.eval(PIM.convert('L'), lambda v: 255 if v else 0); im.paste(PIM, (50, 40), msk)
    d.text((56, 44), '前室（x 小）', font=F(14), fill=SUB); lab = '驾驶舱（x 大）'; d.text((50 + pw - 6 - d.textlength(lab, font=F(14)), 44), lab, font=F(14), fill=SUB)
    for i, t in enumerate(notes): d.text((10, 40 + ph + 26 + 24 * i), t, font=F(15), fill=SUB)
    return im
BX = (873.0, 887.0, 196.0, 206.0); G1 = CK['study']['studyRulesOnFormal']['gapsClosed']['formal']
ins = [panel(cut(-300.0, BX), BX, 44, '门顶截面 y −300（门关，后一组吊挂小车的中心）', ['门扇 878.4–881.6，顶面 z 201.5；小车两片侧板 878.6–879.1 / 880.9–881.4，高到 203.2', '侧板离吊轨 %.2f，离槽顶 %.2f；吊轨 879.3–880.7，z 202–203.5' % (G1['dh_track_rail'], G1['dh_head_channel']), '滚轮装在侧板内、走吊轨两侧槽（厘米以下，未建模）']),
       panel(cut(-270.0, BX), BX, 44, '门顶截面 y −270（门关，两组小车之间）', ['门头槽两壁 x 877 / 883（liner_tech），槽顶 z 203.5；门头边 876–877 / 883–884 在 z 200', '门套 1.2 × 5.0 两面各一圈，门头段 z 200–205', '颜色：浅白 门皮 · 蓝 铝 · 灰褐 liner_tech · 深灰 密封 · 橙 石墨（吊挂小车） · 橙褐 原舱壁'])]
Wt = sum(i.size[0] for i in ins) + 12 * (len(ins) + 1); Ht = max(i.size[1] for i in ins) + 90
im = Image.new('RGB', (max(Wt, 1640), Ht), BG); d = ImageDraw.Draw(im); d.text((12, 12), '听澜 TL-26 · 驾驶舱滑门 B 正式件 · 门顶吊挂真实截面（由正式件网格切出，每个面一条线，按色区着色；不是渲染）', font=F(22), fill=INK); x = 12
for i in ins: im.paste(i, (x, 50)); x += i.size[0] + 12
d.text((12, Ht - 34), '网格线 x 每 2 cm、z 每 1 cm；小车中心 y −300 / −240（门关），全开时随门到 y −393 / −333，一直在吊轨（y −411.5…−223.95）上 · ' + FLAGS, font=F(15), fill=SUB)
im.save(j(OUT, 'DHF_head_section.png')); print('DHF_head_section.png', im.size)
# ---------------- collision schematic: elevation from the vestibule (looking +x: +y to the right) and plan
BH = [b for b in CB['bulkheads'] if b['name'] == 'bulkhead_helm']; S = 3.0; Y0, Y1, Z0, Z1, X0, X1 = -480.0, -60.0, -5.0, 240.0, 862.0, 898.0
EW, EH = int((Y1 - Y0) * S), int((Z1 - Z0) * S); PH = int((X1 - X0) * S * 3)
im = Image.new('RGB', (max(EW + 120, 1640), 70 + EH + 40 + PH + 40 + 30 * 5 + 20), BG); d = ImageDraw.Draw(im)
d.text((20, 14), '听澜 TL-26 · 驾驶舱滑门 B 正式件 · 碰撞提案示意（data/collision-proposal.json，按元件的盒，不是渲染）', font=F(24), fill=INK)
ox, oy = 60, 70; el = lambda y, z: (ox + (y - Y0) * S, oy + (Z1 - z) * S); py0 = oy + EH + 40; pl = lambda y, x: (ox + (y - Y0) * S, py0 + (x - X0) * S * 3)
d.rectangle([ox, oy, ox + EW, oy + EH], outline=(70, 72, 76)); d.rectangle([ox, py0, ox + EW, py0 + PH], outline=(70, 72, 76))
C_BH, C_NEW, C_OP, C_RT = (200, 160, 110), (110, 170, 255), (140, 220, 140), (255, 214, 120)
for b in BH: d.rectangle([el(b['min'][1], b['max'][2]), el(b['max'][1], b['min'][2])], outline=C_BH, width=2); d.rectangle([pl(b['min'][1], b['min'][0]), pl(b['max'][1], b['max'][0])], outline=C_BH, width=2)
for b in CD['added']: d.rectangle([el(b['min'][1], b['max'][2]), el(b['max'][1], b['min'][2])], outline=C_NEW, width=2); d.rectangle([pl(b['min'][1], b['min'][0]), pl(b['max'][1], b['max'][0])], outline=C_NEW, width=2)
d.rectangle([el(-315.0, 200.0), el(-225.0, 0.0)], outline=C_OP, width=1); d.line([el(Y0, 178.0), el(Y1, 178.0)], fill=(90, 90, 90), width=1); d.line([el(Y0, 0.0), el(Y1, 0.0)], fill=(150, 150, 150), width=1)
for v in range(-420, -109, 30): q = el(v, Z0); d.text((q[0] - 18, q[1] + 4), str(v), font=F(13), fill=SUB)
for v in range(0, 241, 40): q = el(Y0, v); d.text((q[0] - 34, q[1] - 9), str(v), font=F(13), fill=SUB)
for v in (870, 880, 890): q = pl(Y0, v); d.text((q[0] - 34, q[1] - 9), str(v), font=F(13), fill=SUB)
d.text((ox + 6, oy + 4), '立面（从前室沿 +x 看）：向右 = +y，向上 = +z；灰线 = 甲板，深灰线 = 胶囊高 178', font=F(16), fill=SUB); d.text((ox + 6, py0 + 4), '平面（x 放大 3 倍）：向右 = +y，向下 = +x（驾驶舱）', font=F(16), fill=SUB)
y = py0 + PH + 40; LEG = [(C_BH, '橙褐 = 原有 bulkhead_helm 两只盒（不变）：门洞两侧 x 876–884、z 0–230；新墙袋、接收槽、刮条、导向柱、门框边都在这两只盒里；门扇全开时也在里面'),
                          (C_NEW, '蓝 = 新增 6 只门套盒（bulkheads）：两面各两条门套腿（z 0–205）+ 门头条（z 200–205，在胶囊高度以上）；碰撞盒总数 235 → 241'),
                          (C_OP, '绿 = 门洞净空 y −315…−225、z 0–200：按规则不放盒（门扇和窗玻璃没有盒，门的碰撞由工程建）'),
                          (None, '碰撞盒 R2 余量 %.1f → %.1f（门套腿凸出 1.2）；R4 %.1f → %.1f；其他路线不变；新盒和其他盒不重叠' % (RM['old']['R2_pilot'], RM['new']['R2_pilot'], RM['old']['R4_probe_service'], RM['new']['R4_probe_service'])),
                          (None, '示意图，不是渲染 · ' + FLAGS)]
for i, (c, t) in enumerate(LEG):
    if c: d.rectangle([20, y + 30 * i + 4, 42, y + 30 * i + 20], outline=c, width=3)
    d.text((52, y + 30 * i), t, font=F(16), fill=SUB)
im.save(j(OUT, 'DHF_collision.png')); print('DHF_collision.png', im.size)
