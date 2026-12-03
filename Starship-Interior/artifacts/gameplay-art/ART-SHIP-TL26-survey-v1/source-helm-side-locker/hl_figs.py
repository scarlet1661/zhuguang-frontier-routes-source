# TL26 helm side locker study (Claude): figures.
#   HL_visibility.png   original walk-in camera and the standing spot beside the jump seat, now: render | which part of the locker the camera sees (hl_vis regions)
#   HL_A.png / HL_B.png per version: closed material view at the standing spot (native 1280 x 720) | half-open grey, same camera, jump seat in frame, travel drawn on,
#                       first interference (the designed stop) marked; second row: grey close-up closed | half-open
#   HL_walkin.png       the original walk-in camera: now | A | B (the locker is not in this view at all)
#   HL_A_drawing.png / HL_B_drawing.png  plan + elevation + section from layout.json: panel 1.2, folded pans 2.0, gaps 0.3, hinge / rails, stops, finger points, fixings to the ship
# Usage: python -B hl_figs.py <work dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, L0P = sys.argv[1:3]; j = os.path.join; ROUTES = json.load(open(L0P, encoding='utf-8'))['routes']; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120); CYA = (110, 210, 255); RED = (255, 90, 80); GRN = (120, 230, 130)
LAY = json.load(open(j(W, 'layout.json'), encoding='utf-8')); CK = json.load(open(j(W, 'check.json'), encoding='utf-8')); SH = json.load(open(j(W, 'hl_shots.json'), encoding='utf-8'))['shots']
RW = j(W, 'views', 'raw'); OUT = j(W, 'views'); VIS = j(W, 'vis')
SRC = '作者预览：Blender Cycles CPU 渲染（Claude），不是客户端实拍 · 64 采样 · AgX · P0 预览灯组'
FLAGS = '未装船、未进 Unreal、未做 GPU 验证（installed / unrealVerified / gpuVerified = false）'
raw = lambda shot, kind, tag: j(RW, 'M1_%s_%s_%s.png' % (shot, kind, tag))
def cam(name, kind):
    s = [x for x in SH if x['name'] == name and x['kind'] == kind][0]; E, T = np.array(s['eye'], float), np.array(s['target'], float)
    Fw = (T - E) / np.linalg.norm(T - E); R = np.cross([0.0, 0.0, 1.0], Fw); R /= np.linalg.norm(R); U = np.cross(Fw, R); FX = 640 / math.tan(math.radians(s['hfov']) / 2)
    def P(p):
        c = np.asarray(p, float) - E; z = c @ Fw; return (640 + (c @ R) / z * FX, 360 - (c @ U) / z * FX)
    return P, s
def arrow(d, pts, col, wd=4, head=16):
    d.line(pts, fill=col, width=wd, joint='curve'); (x0, y0), (x1, y1) = pts[-2], pts[-1]; a = math.atan2(y1 - y0, x1 - x0)
    d.polygon([(x1, y1), (x1 - head * math.cos(a - 0.45), y1 - head * math.sin(a - 0.45)), (x1 - head * math.cos(a + 0.45), y1 - head * math.sin(a + 0.45))], fill=col)
def label(d, xy, txt, col=INK, sz=20, anchor=None):
    f = F(sz); bb = d.textbbox((0, 0), txt, font=f); w, h = bb[2] - bb[0], bb[3] - bb[1]; x, y = xy
    if anchor == 'r': x -= w + 12
    d.rectangle([x - 6, y - 4, x + w + 6, y + h + 10], fill=(16, 18, 20)); d.text((x, y), txt, font=f, fill=col)
def ring(d, xy, col, r=14): d.ellipse([xy[0] - r, xy[1] - r, xy[0] + r, xy[1] + r], outline=col, width=4)
def lead(d, a, b, col): d.line([a, b], fill=col, width=2)
def sheet(tiles, title, foot, fn, cols):
    W1, H1, G, LH = 1280, 720, 12, 40; rows = (len(tiles) + cols - 1) // cols
    im = Image.new('RGB', (cols * W1 + (cols + 1) * G, 56 + rows * (LH + H1 + G) + 30 * len(foot) + 12), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, (src, lab) in enumerate(tiles):
        x = G + (k % cols) * (W1 + G); y = 56 + (k // cols) * (LH + H1 + G); d.text((x + 4, y + 4), lab, font=F(22), fill=YEL if lab[:1] in 'AB' else INK)
        src = src if isinstance(src, Image.Image) else Image.open(src).convert('RGB'); assert src.size == (W1, H1), src.size; im.paste(src, (x, y + LH))
    y = 56 + rows * (LH + H1 + G)
    for i, t in enumerate(foot): d.text((G, y + 30 * i), t, font=F(16), fill=SUB)
    im.save(j(OUT, fn)); print(fn, im.size)
def vis(tag, shot):
    return json.load(open(j(VIS, '%s_%s.json' % (tag, shot)), encoding='utf-8'))
A, B = LAY['A'], LAY['B']; CA, CB = CK['A'], CK['B']
def rotA(x, y, deg):
    AX, AY = A['door']['hingeAxis']; t = math.radians(-deg); dx, dy = x - AX, y - AY; return (AX + dx * math.cos(t) - dy * math.sin(t), AY + dx * math.sin(t) + dy * math.cos(t))
def wrap(d, x, y, lines, w, sz=16, gap=8):
    f = F(sz)
    for t in lines:
        cur = ''
        for ch in t:
            if d.textbbox((0, 0), cur + ch, font=f)[2] > w: d.text((x, y), cur, font=f, fill=SUB); y += sz + gap; cur = ''
            cur += ch
        d.text((x, y), cur, font=f, fill=SUB); y += sz + gap + 10
    return y
# ---------------------------------------------------------------- visibility
vw, vs = vis('now', 'hl_walkin'), vis('now', 'hl_stand')
rg = lambda v, k: v['regions'][k]['px']
sheet([(raw('hl_walkin', 'look', 'now'), '现状 · 原 walk-in 机位 r2-helm-walk-in'), (j(VIS, 'now_hl_walkin.png'), '原 walk-in 机位能看到的侧柜：0 像素（副座也 0）'),
       (raw('hl_stand', 'look', 'now'), '现状 · 副座旁正常站位（眼高 160）'), (j(VIS, 'now_hl_stand.png'), '站位能看到的侧柜分区（染色）：紫 = 正面前段，绿 = 前端面，黄 = 顶面，红 = 副座壁座段，蓝 = 副座')],
      '听澜 TL-26 · 驾驶舱侧柜 helm_side_locker · 哪一截露得出来（现状 candidate-duty-window-lining-b，原尺寸 1280×720）',
      ['walk-in：(922, −289, 155) → (1105, −255, 76)，hfov 76，取自 TL26Batch04Scope/before/inspection-plan.json；侧柜在这个机位画面外（被驾驶台和副座以外的舱内件挡住 / 出画），所以只能在站位判断',
       '站位：地面点 (1100, −370)（驾驶台侧、副座前端旁，胶囊不碰驾驶台和侧柜），眼 (1100, −370, 160) → (1005, −428, 26)，hfov 74；像素数（CPU z-buffer，玻璃不挡）：'
       '正面前段 x 979–1060 %d，前端面 x 1060 %d，顶面 %d，副座壁座段 x 926–979 %d，正面后段 %d，后端面 %d；副座 %d' % (rg(vs, 'front_fore'), rg(vs, 'end_fore'), rg(vs, 'top'), rg(vs, 'front_seat'), rg(vs, 'front_aft'), rg(vs, 'end_aft'), vs['jumpSeatPx']),
       '结论：正面被副座挡住的只有壁座段（x 926–979，壁座板压进柜面 0.1、罩板搭在柜顶）；壁座段之前 81 cm 正面（x 979–1060）和前端面都露着、蹲下手够得到 → 不需要备用的“只做柜端”',
       SRC + ' · 副座展开（t0），各门打开', FLAGS], 'HL_visibility.png', 2)
# ---------------------------------------------------------------- per version
def mark_A(im, kind):
    d = ImageDraw.Draw(im); P, s = cam('hl_stand', kind); AX, AY = A['door']['hingeAxis']; r = AX - A['door']['x'][0]
    arc = [P(rotA(A['door']['x'][0], -412.0, t) + (51.0,)) for t in np.linspace(3, 92, 24)]
    arrow(d, arc, YEL); label(d, (arc[len(arc) // 2][0] + 18, arc[len(arc) // 2][1] - 40), '检修门绕前缘铰链向舱内侧外开，95° 由止挡片顶住', YEL)
    a = P((1019.0, -416.0 + 12.5, 31.0)); b = P((1019.0, -416.0 + 40.0, 31.0)); arrow(d, [a, b], CYA, 5, 18); label(d, (max(10, b[0] - 120), b[1] + 24), '设备托架沿三节导轨 +y 抽出（图中 12.5，满行程 25 cm）', CYA)
    t = math.radians(76.2 - 95.0); tip = P((AX + 1.6 * math.cos(t), AY + 1.6 * math.sin(t), 10.5)); ring(d, tip, RED); label(d, (tip[0] + 20, tip[1] + 10), '第一干涉件 = 门止挡片 → 前框立边（95.0°，设计止挡）', RED)
    js = vis('A_open', 'hl_stand_grey')['jumpSeatBBox']
    if js: c = ((js[0] + js[2]) / 2, (js[1] + js[3]) / 2); label(d, (js[0] + 6, js[1] + 6), '副座（展开 t0）', GRN)
    return im
def mark_B(im, kind):
    d = ImageDraw.Draw(im); P, s = cam('hl_stand', kind)
    a = P((1062.0, -429.0, 50.5)); b = P((1060.0 + 23.0 + 22.0, -429.0, 50.5)); arrow(d, [a, b], YEL); label(d, (b[0] + 14, b[1] - 46), '工具匣从柜前端沿底导轨 +x 抽出（图中 23，满行程 46 cm）', YEL)
    c = P((1044.3, -427.0, 2.0)); ring(d, c, RED); label(d, (c[0] - 20, c[1] + 30), '第一干涉件 = 匣底止挡片 → 柜内止挡块（46.0 cm，设计止挡，在柜内）', RED, anchor='r')
    js = vis('B_open', 'hl_stand_grey')['jumpSeatBBox']
    if js: label(d, (js[0] + 6, js[1] + 6), '副座（展开 t0）：匣在壁座段之前 11 cm 起，不碰壁座', GRN)
    return im
NP = lambda v: v['regions']
for V, mk in (('A', mark_A), ('B', mark_B)):
    op = mk(Image.open(raw('hl_stand', 'grey', V + '_open')).convert('RGB'), 'grey')
    cv = vis(V, 'hl_stand'); newpx = sum(cv['newPiecesPx'].values())
    if V == 'A':
        t1 = 'A 闭合 · 齐平侧开检修门（正面前段 x 984–1056，门面与柜面齐平，缝 0.3）'; t2 = 'A 半开灰模 · 门开到 95°，设备托架抽出一半；副座在画面左'
        t3 = 'A 灰模近看 · 闭合：铰链节、门边指槽、底部固定角码'; t4 = 'A 灰模近看 · 半开：门止挡片、导轨、托架拉手'
        sw = CA['doorSweep']; ss = CA['sledSweep']; cl = CA['clearanceFullOpen']
        foot = ['机位：站位 (1100, −370, 160) → (1005, −428, 26)，hfov 74（灰模曝光 −1）；近看 (1105, −372, 95) → (1035, −425, 28)，hfov 62；同一套灯；副座展开 t0',
                '开合扫描（三角形逐边穿面，coplanar 接触不算）：门 0→180° 每 1°、首撞前 1° 每 0.1° → 首个干涉 %.1f°：门止挡片撞前框立边（就是止挡）；去掉止挡片再扫 0→180° 一路无干涉；'
                '托架 0→30 cm（门固定 95°）→ 首个干涉 %.2f cm：托架止挡片撞柜内止挡块' % (sw['firstValue'], ss['firstValue']),
                '全开净空（门 95° + 托架 25）：门到驾驶台侧板 %.1f cm，托架到门 %.1f cm，托架到副座（t0）%.1f cm；R2_pilot 路线余量 77.5 → %.1f cm（门开着时；规则 ≥ min(现有, 3)）' % (cl['doorToHelmConsole'], cl['sledToDoor'], cl['sledToJumpSeatT0'], CA['routesFullOpen']['R2_pilot']['marginCm']),
                '侧柜外包络 x 900–1060 / y −446…−412 / z −0.6…58 不变；只换掉正面一块面（顶、背、两端照旧）；壁座板压进前框 0.1、罩板搭在柜顶，接触照旧（data/check.json seatContacts）', SRC, FLAGS]
    else:
        t1 = 'B 闭合 · 端抽式工具匣（前端面 x 1060，端板与柜端齐平，缝 0.3）'; t2 = 'B 半开灰模 · 匣抽出 23 cm；副座在画面左，正面整块不动'
        t3 = 'B 灰模近看 · 闭合：端板横指槽、底部固定角码'; t4 = 'B 灰模近看 · 半开：匣内隔板、工具、底导轨'
        bs = CB['boxSweep']; cl = CB['clearanceFullOpen']
        foot = ['机位同 A：站位 (1100, −370, 160) → (1005, −428, 26)，hfov 74；近看 (1105, −372, 95) → (1035, −425, 28)，hfov 62；副座展开 t0',
                '开合扫描：匣 0→52 cm 每 0.5、首撞前每 0.05 → 首个干涉 %.2f cm：匣底止挡片撞柜内止挡块（就是止挡）；匣体和中节导轨一路不碰别的件' % bs['firstValue'],
                '全开净空（匣 +46）：到舱内最近件 %s %.1f cm（左舷内衬，斜墙外倾），到驾驶台 %.1f cm，到副座（t0）%.1f cm；所有路线余量不变（R2_pilot 77.5）' % (cl['boxNearestCabin'][0][0].split('/')[1], cl['boxNearestCabin'][0][1], cl['boxToHelmConsole'], cl['boxToJumpSeatT0']),
                '侧柜外包络不变；只换掉前端面一块面；正面（含壁座段）、顶面整块不动，壁座板与罩板接触与现状完全一样（data/check.json seatContacts）', SRC, FLAGS]
    sheet([(raw('hl_stand', 'look', V), t1), (op, t2), (raw('hl_detail', 'grey', V), t3), (raw('hl_detail', 'grey', V + '_open'), t4)],
          '听澜 TL-26 · 驾驶舱侧柜 %s 版（副座旁站位，同机位，原尺寸 1280×720）' % V, foot, 'HL_%s.png' % V, 2)
sheet([(raw('hl_walkin', 'look', t), lab) for t, lab in (('now', '现状'), ('A', 'A 版'), ('B', 'B 版'))], '听澜 TL-26 · 驾驶舱侧柜 · 原 walk-in 机位（侧柜不在画面里，三张一致）',
      ['r2-helm-walk-in：(922, −289, 155) → (1105, −255, 76)，hfov 76；这个机位看不到侧柜和副座（0 像素），A / B 两版在这里不改变画面', SRC, FLAGS], 'HL_walkin.png', 3)
# ---------------------------------------------------------------- drawings
C_OLD, C_NEW, C_MOV, C_SEAT, C_FIX, C_DIM = (150, 150, 150), (236, 236, 232), (255, 214, 120), (120, 230, 130), (110, 170, 255), (196, 196, 192)
class Panel:
    def __init__(s, d, box, u0, u1, v0, v1, flip_u=False, title=''):
        s.d, s.box = d, box; x0, y0, x1, y1 = box; s.S = min((x1 - x0) / (u1 - u0), (y1 - y0) / (v1 - v0)); s.u0, s.u1, s.v0, s.v1, s.fu = u0, u1, v0, v1, flip_u
        d.rectangle(box, fill=(32, 34, 36)); d.text((x0, y0 - 30), title, font=F(18), fill=INK)
    def p(s, u, v):
        x0, y0, x1, y1 = s.box; return (x0 + ((s.u1 - u) if s.fu else (u - s.u0)) * s.S, y0 + (s.v1 - v) * s.S)
    def rect(s, u0, u1, v0, v1, col, wd=2, fill=None, dash=False):
        a, b = s.p(u0, v1), s.p(u1, v0); xs = sorted([a[0], b[0]]); ys = sorted([a[1], b[1]]); X0, Y0, X1, Y1 = s.box
        if xs[1] < X0 or xs[0] > X1 or ys[1] < Y0 or ys[0] > Y1: return
        xs = [max(xs[0], X0), min(xs[1], X1)]; ys = [max(ys[0], Y0), min(ys[1], Y1)]
        if fill: s.d.rectangle([xs[0], ys[0], xs[1], ys[1]], fill=fill)
        if not dash: s.d.rectangle([xs[0], ys[0], xs[1], ys[1]], outline=col, width=wd); return
        for P0, P1 in (((xs[0], ys[0]), (xs[1], ys[0])), ((xs[1], ys[0]), (xs[1], ys[1])), ((xs[1], ys[1]), (xs[0], ys[1])), ((xs[0], ys[1]), (xs[0], ys[0]))):
            L = max(abs(P1[0] - P0[0]), abs(P1[1] - P0[1])); k = max(int(L // 8), 1)
            for i in range(0, k, 2): t0, t1 = i / k, min((i + 1) / k, 1); s.d.line([(P0[0] + (P1[0] - P0[0]) * t0, P0[1] + (P1[1] - P0[1]) * t0), (P0[0] + (P1[0] - P0[0]) * t1, P0[1] + (P1[1] - P0[1]) * t1)], fill=col, width=wd)
    def line(s, pts, col, wd=2): s.d.line([s.p(*q) for q in pts], fill=col, width=wd)
    def poly(s, pts, col, wd=2, fill=None): s.d.polygon([s.p(*q) for q in pts], outline=col, fill=fill, width=wd)
    def text(s, u, v, t, col=SUB, sz=14, dx=0, dy=0): q = s.p(u, v); s.d.text((q[0] + dx, q[1] + dy), t, font=F(sz), fill=col)
    def call(s, u, v, t, dx, dy, col=INK, sz=15):
        q = s.p(u, v); e = (q[0] + dx, q[1] + dy); s.d.line([q, e], fill=col, width=1); s.d.ellipse([q[0] - 3, q[1] - 3, q[0] + 3, q[1] + 3], fill=col)
        f = F(sz); bb = s.d.textbbox((0, 0), t, font=f); w = bb[2] - bb[0]; s.d.text((e[0] - (w + 4 if dx < 0 else -4), e[1] - 10), t, font=f, fill=col)
    def ticks(s, us, vs):
        for u in us: q = s.p(u, s.v0); s.d.text((q[0] - 12, q[1] + 4), '%g' % u, font=F(12), fill=C_DIM)
        for v in vs: q = s.p(s.u1 if s.fu else s.u0, v); s.d.text((q[0] - 40, q[1] - 8), '%g' % v, font=F(12), fill=C_DIM)
def route_in(P, p):
    q = np.concatenate([np.array(a, float) + (np.array(b, float) - a) * np.linspace(0, 1, 200)[:, None] for a, b in zip(p, p[1:])])
    m = (q[:, 0] >= P.u0) & (q[:, 0] <= P.u1) & (q[:, 1] >= P.v0) & (q[:, 1] <= P.v1)
    for k in range(len(q) - 1):
        if m[k] and m[k + 1]: P.line([tuple(q[k]), tuple(q[k + 1])], (230, 120, 255), 2)
def liner_y(z):
    pts = [(0.0, -446.61), (34.27, -459.32), (85.0, -466.0)]
    for (z0, y0), (z1, y1) in zip(pts, pts[1:]):
        if z <= z1: return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    return -466.0
def drawing_A():
    im = Image.new('RGB', (2600, 1720), BG); d = ImageDraw.Draw(im)
    d.text((20, 14), '听澜 TL-26 · 驾驶舱侧柜 A · 齐平侧开检修门 + 导轨设备托架 · 装配图（data/layout.json 的尺寸，cm；示意，不是渲染）', font=F(26), fill=INK)
    # plan, looking down: +x to the right, +y down (UE left-handed seen from above)
    P1 = Panel(d, (60, 110, 1300, 900), 880, 1140, -480, -290, title='平面（俯视，z ≈ 30 剖）：向右 = +x 船头，向下 = +y 通道；黄 = 活动件，绿 = 副座，蓝 = 固定到舱体')
    P1.p = (lambda S0: (lambda u, v: (S0.box[0] + (u - S0.u0) * S0.S, S0.box[1] + (v - S0.v0) * S0.S)))(P1)
    P1.line([(880, liner_y(30)), (1140, liner_y(30))], C_DIM, 1); P1.text(1085, liner_y(30), '左舷内衬（z 30）', dy=6)
    P1.rect(900, 1060, -446, -412, C_OLD, 2); P1.text(902, -444, '侧柜外包络 x 900–1060 / y −446…−412（不变）', C_OLD, 13)
    P1.rect(926, 979, -466.2, -411.9, C_SEAT, 1, dash=True); P1.rect(926, 979, -412.1, -409.4, C_SEAT, 2, fill=(40, 70, 44)); P1.text(928, -408, '副座壁座板（压进柜面 0.1）', C_SEAT, 13)
    P1.rect(932, 973, -399.6, -363.5, C_SEAT, 1, dash=True); P1.text(934, -380, '副座座盘 t0', C_SEAT, 13)
    P1.rect(982.8, 1058.8, -444.8, -413.2, C_DIM, 1, dash=True); P1.text(985, -443, '设备舱 x 982.8–1058.8（板厚 1.2）', C_DIM, 13)
    P1.rect(984.3, 1055.7, -414.0, -412.0, C_MOV, 2, fill=(70, 60, 30))
    AX, AY = A['door']['hingeAxis']; R0 = AX - 984.3
    def rot(x, y, deg): t = math.radians(-deg); dx, dy = x - AX, y - AY; return (AX + dx * math.cos(t) - dy * math.sin(t), AY + dx * math.sin(t) + dy * math.cos(t))
    P1.poly([rot(*q, 95) for q in ((984.3, -414.0), (1055.7, -414.0), (1055.7, -412.0), (984.3, -412.0))], C_MOV, 2, fill=(70, 60, 30))
    P1.line([rot(984.3, -412.0, t) for t in np.linspace(0, 95, 30)], C_MOV, 1); P1.call(*rot(984.3, -413.0, 95), '门开 95°（止挡）', -60, 30, C_MOV)
    P1.call(AX, AY, '铰链轴 (%.2f, %.1f)，节 r 0.8' % (AX, AY), 40, -40, C_MOV)
    P1.rect(986.0, 1050.0, -443.3, -416.6, C_MOV, 1, dash=True); P1.rect(986.0, 1050.0, -443.3 + 25, -416.6 + 25, C_MOV, 2); P1.text(990, -400, '托架全开 +25（止挡块）', C_MOV, 13)
    for cx in (992.0, 1042.0): P1.rect(cx, cx + 3.1, -443.5, -414.5, C_FIX, 1)
    P1.rect(1017, 1021, -417.2, -416.2, RED, 2); P1.call(1019, -416.7, '托架止挡块', -150, 70, RED); P1.rect(1016, 1022, -444.9, -443.4, RED, 2); P1.call(1019, -444.2, '闭合缓冲块（橡胶）', -150, -40, RED)
    P1.rect(1079, 1128, -338, -326, C_OLD, 2, fill=(50, 50, 50)); P1.text(1080, -335, '驾驶台侧板', C_OLD, 13)
    P1.line([rot(1055.7, -414.0, 95), (1079, -338)], RED, 1); P1.text(1066, -360, '%.1f' % CA['clearanceFullOpen']['doorToHelmConsole'], RED, 14)
    for xa in (1004.0, 1032.0): P1.rect(xa - 0.1, xa + 8.1, -412.0, -409.5, C_FIX, 2, fill=(30, 50, 80))
    P1.call(1036, -410.5, '地脚角码 ×2（8 cm，螺栓进甲板）', 40, 40, C_FIX)
    for xb in (940.0, 1040.0): P1.rect(xb, xb + 2, liner_y(50), -445.9, C_FIX, 2, fill=(30, 50, 80))
    P1.call(1041, -452, '背顶墙码 ×2（柜背 → 左舷墙骨，z 48–52）', 60, -26, C_FIX)
    p = [tuple(q[:2]) for q in ROUTES['R2_pilot']['points']]; route_in(P1, p); P1.text(960, -296, 'R2_pilot 路线（门开着余量 %.1f）' % CA['routesFullOpen']['R2_pilot']['marginCm'], (230, 120, 255), 13, dy=-22)
    for u in range(900, 1141, 40): q = P1.p(u, -290); d.text((q[0] - 14, q[1] + 4), str(u), font=F(12), fill=C_DIM)
    for v in range(-480, -289, 40): q = P1.p(880, v); d.text((q[0] - 44, q[1] - 8), str(v), font=F(12), fill=C_DIM)
    # elevation from the aisle looking -y: +x to the right
    P2 = Panel(d, (1380, 110, 2560, 900), 890, 1070, -5, 150, title='立面（从通道看柜正面，看 −y）：向右 = +x，向上 = z')
    P2.rect(900, 1060, -0.6, 58, C_OLD, 2); P2.rect(926, 979, 20, 118, C_SEAT, 2, fill=(40, 70, 44)); P2.rect(926.1, 978.9, 57.9, 140, C_SEAT, 1, dash=True)
    P2.text(928, 112, '壁座板 x 926–979 z 20–118', C_SEAT, 13); P2.text(928, 136, '罩板（搭在柜顶）', C_SEAT, 13)
    P2.rect(984, 1056, 6, 52, C_DIM, 1); P2.rect(984.3, 1055.7, 6.3, 51.7, C_MOV, 2, fill=(70, 60, 30)); P2.text(993, 49, '开口 x 984–1056 z 6–52', C_MOV, 13); P2.text(993, 46, '门 x 984.3–1055.7 z 6.3–51.7，四周缝 0.3', C_MOV, 13)
    pl = A['pull']; P2.rect(pl['x'][0], pl['x'][1], pl['z'][0], pl['z'][1], RED, 2); P2.call((pl['x'][0] + pl['x'][1]) / 2, pl['z'][1], '门边指槽 3.2 × 14，深 1.5（手指着力点，自由边）', 30, 60, RED)
    for z0, z1 in ((7.0, 18.0), (29.1, 40.0)): P2.rect(AX - 0.8, AX + 0.8, z0, z1, C_MOV, 2)
    for z0, z1 in ((18.1, 29.0), (40.1, 51.0)): P2.rect(AX - 0.8, AX + 0.8, z0, z1, C_FIX, 2)
    P2.call(AX + 0.8, 46, '明装合页：门节 / 框节交替，各 11 cm，节间 0.1', 18, -18, C_MOV); P2.rect(AX, AX + 2.0, 9, 12, RED, 2); P2.call(AX + 1.5, 10.5, '门止挡片 z 9–12（95° 顶到前框立边）', 18, 26, RED)
    P2.rect(1003.9, 1034.1, 28.2, 30.8, C_MOV, 1, dash=True); P2.call(1019, 28.2, '托架拉手（门后，z 28–31）', -10, 36, C_MOV)
    for cx in (992.0, 1042.0): P2.rect(cx, cx + 3.1, 5.9, 8.0, C_FIX, 1, dash=True)
    P2.text(985, 2.5, '导轨（门后）', C_FIX, 12)
    for xa in (1004.0, 1032.0): P2.rect(xa, xa + 8, 0.2, 3, C_FIX, 2, fill=(30, 50, 80))
    for u in range(900, 1061, 20): q = P2.p(u, -5); d.text((q[0] - 14, q[1] + 4), str(u), font=F(12), fill=C_DIM)
    for v in range(0, 141, 20): q = P2.p(890, v); d.text((q[0] - 30, q[1] - 8), str(v), font=F(12), fill=C_DIM)
    # section at x = 1020 looking +x: +y to the right (as seen), z up
    P3 = Panel(d, (60, 990, 1300, 1560), -470, -380, -5, 70, title='剖面 x = 1020（看 +x 船头）：向右 = +y 通道，向上 = z')
    P3.line([(liner_y(z), z) for z in np.linspace(-5, 70, 16)], C_DIM, 2); P3.text(-469, 66, '左舷内衬', C_DIM, 13)
    P3.rect(-446, -412, -0.6, 58, C_OLD, 2); P3.rect(-444.8, -413.2, 6.0, 56.8, C_DIM, 1, dash=True)
    P3.rect(-413.2, -412.0, -0.6, 6.0, C_NEW, 2, fill=(60, 60, 60)); P3.rect(-413.2, -412.0, 52.0, 58.0, C_NEW, 2, fill=(60, 60, 60)); P3.call(-412.6, 55, '前框 1.2', 30, -14, C_NEW)
    P3.rect(-414.0, -412.0, 6.3, 51.7, C_MOV, 2); P3.call(-413, 48, '门：翻边盒 2.0 深，门面齐平 y −412', 40, -40, C_MOV)
    P3.rect(-412.0 - 1.5, -412.0, 30, 44, RED, 2); P3.call(-412.7, 37, '指槽深 1.5', 110, -30, RED)
    P3.rect(-443.3, -417.5, 7.9, 8.9, C_MOV, 2); P3.rect(-442, -419, 8.8, 38, C_MOV, 1); P3.rect(-417.6, -416.6, 7.8, 34, C_MOV, 2); P3.text(-440, 22, '设备模块', C_MOV, 14)
    P3.rect(-415.7, -414.7, 28.2, 30.8, C_MOV, 2); P3.call(-415.2, 29.5, '托架拉手', 110, 10, C_MOV)
    P3.rect(-443.5, -414.5, 5.9, 7.7, C_FIX, 2); P3.call(-430, 6.8, '三节导轨：固定节进舱底 0.1，中节 / 内节高出门槛 0.3 / 0.6', 140, 46, C_FIX)
    P3.rect(-444.9, -443.4, 7.6, 10.2, RED, 2); P3.rect(-443.2, -442.2, 6.5, 8.0, RED, 2); P3.call(-443.9, 10.2, '缓冲块 / 托架止挡片', 60, -110, RED)
    P3.poly([(-445.9, 48), (liner_y(48) - 0.1, 48), (liner_y(52) - 0.1, 52), (-445.9, 52)], C_FIX, 2, fill=(30, 50, 80)); P3.call(-450, 52, '背顶墙码进墙骨 0.1', -10, -30, C_FIX)
    P3.rect(-412.1, -411.7, 0.2, 3.0, C_FIX, 2); P3.rect(-411.8, -409.5, -0.1, 0.3, C_FIX, 2); P3.call(-410.5, 0.3, '地脚角码（螺栓）', 30, 30, C_FIX)
    for u in range(-470, -379, 10): q = P3.p(u, -5); d.text((q[0] - 16, q[1] + 4), str(u), font=F(12), fill=C_DIM)
    for v in range(0, 71, 10): q = P3.p(-470, v); d.text((q[0] - 26, q[1] - 8), str(v), font=F(12), fill=C_DIM)
    T = ['板厚：柜框与舱内壁 1.2；门是 2.0 深的翻边盒（四边折回 2.0，背板朝柜内）；门与开口四周缝 0.3；指槽 3.2 × 14 × 1.5',
         '活动：门绕前缘竖轴转 0→95°（明装合页 4 节，门 / 框交替），95° 由门节上的止挡片压到前框立边；托架在 95° 的门旁沿 +y 抽 25 cm，止挡片撞柜内止挡块；闭合时托架背靠橡胶缓冲块（留 0.1）',
         '手：门边指槽在自由边（后缘，x 986.5–989.7，z 30–44）；托架横拉手 z 28–31；跪姿肩点 (1005, −380, 90) 到指槽 %.1f、到拉手（闭合 / 全开）%.1f / %.1f cm；站着（肩 140）都够不到，要蹲 / 跪' % tuple(CK['reach']['distances']['kneeling_in_front_of_A shoulder (1005,-380,90)'][k] for k in ('A_door_pocket', 'A_sled_bar_closed', 'A_sled_bar_open')),
         '固定到舱体：正面地脚角码 2 只（x 1004 / 1032，立腿进柜框 0.1，平腿进甲板 0.1，各一颗螺栓）+ 柜背顶部墙码 2 只（x 940 / 1040，z 48–52，伸到左舷墙骨进 0.1）；x 900–982.8 留作实心柜体，承接副座壁座螺栓',
         '不动：外包络、柜顶、柜背、两端面；副座全部件、驾驶台、值班窗、路线（门关时 R2_pilot 余量 77.5，与现状 78.0 只差地脚角码）']
    wrap(d, 1380, 990, T, 1180)
    im.save(j(OUT, 'HL_A_drawing.png')); print('HL_A_drawing.png', im.size)
def drawing_B():
    im = Image.new('RGB', (2600, 1720), BG); d = ImageDraw.Draw(im)
    d.text((20, 14), '听澜 TL-26 · 驾驶舱侧柜 B · 端抽式工具匣 · 装配图（data/layout.json 的尺寸，cm；示意，不是渲染）', font=F(26), fill=INK)
    P1 = Panel(d, (60, 110, 1300, 900), 880, 1140, -480, -290, title='平面（俯视，z ≈ 30 剖）：向右 = +x 船头，向下 = +y 通道；黄 = 活动件，绿 = 副座，蓝 = 固定到舱体')
    P1.p = (lambda S0: (lambda u, v: (S0.box[0] + (u - S0.u0) * S0.S, S0.box[1] + (v - S0.v0) * S0.S)))(P1)
    P1.line([(880, liner_y(30)), (1140, liner_y(30))], C_DIM, 1); P1.text(1085, liner_y(30), '左舷内衬（z 30）', dy=6)
    P1.rect(900, 1060, -446, -412, C_OLD, 2); P1.text(902, -444, '侧柜外包络（不变）；正面整块不动', C_OLD, 13)
    P1.rect(926, 979, -466.2, -411.9, C_SEAT, 1, dash=True); P1.rect(926, 979, -412.1, -409.4, C_SEAT, 2, fill=(40, 70, 44)); P1.text(928, -408, '副座壁座板', C_SEAT, 13)
    P1.rect(932, 973, -399.6, -363.5, C_SEAT, 1, dash=True); P1.text(934, -380, '副座座盘 t0', C_SEAT, 13)
    P1.rect(990, 1058.8, -444.8, -413.2, C_DIM, 1, dash=True); P1.call(990, -429, '匣舱 x 990 起（离壁座段 11 cm）', -20, 60, C_DIM)
    P1.rect(996, 1060, -442.7, -415.3, C_MOV, 2, fill=(70, 60, 30)); P1.rect(996 + 46, 1060 + 46, -442.7, -415.3, C_MOV, 2, dash=True); P1.text(1064, -440, '全开 +46', C_MOV, 13)
    q0, q1 = P1.p(1062, -429), P1.p(1104, -429); arrow(d, [q0, q1], C_MOV, 3, 12)
    for cy in (-439.5, -419.6): P1.rect(993, 1057.5, cy, cy + 3.1, C_FIX, 1)
    P1.rect(1043.8, 1044.8, -429, -425, RED, 2); P1.call(1044.3, -427, '止挡块（匣底止挡片 46 cm 撞上）', 40, 64, RED); P1.rect(989.9, 995.9, -430, -424, RED, 2); P1.call(993, -424, '闭合缓冲块', -70, -90, RED)
    P1.rect(1079, 1128, -338, -326, C_OLD, 2, fill=(50, 50, 50)); P1.text(1080, -335, '驾驶台侧板（匣全开时 %.1f）' % CB['clearanceFullOpen']['boxToHelmConsole'], C_OLD, 13)
    for xa in (1004.0, 1032.0): P1.rect(xa - 0.1, xa + 8.1, -412.0, -409.5, C_FIX, 2, fill=(30, 50, 80))
    P1.call(1036, -410.5, '地脚角码 ×2', 40, 40, C_FIX)
    for xb in (940.0, 1040.0): P1.rect(xb, xb + 2, liner_y(50), -445.9, C_FIX, 2, fill=(30, 50, 80))
    P1.call(941, -452, '背顶墙码 ×2', -30, -26, C_FIX)
    p = [tuple(q[:2]) for q in ROUTES['R2_pilot']['points']]; route_in(P1, p); P1.text(960, -296, 'R2_pilot 路线（余量 77.5 不变）', (230, 120, 255), 13, dy=-22)
    for u in range(900, 1141, 40): q = P1.p(u, -290); d.text((q[0] - 14, q[1] + 4), str(u), font=F(12), fill=C_DIM)
    for v in range(-480, -289, 40): q = P1.p(880, v); d.text((q[0] - 44, q[1] - 8), str(v), font=F(12), fill=C_DIM)
    # end elevation looking -x (from fore): +y on the LEFT as seen
    P2 = Panel(d, (1380, 110, 2560, 900), -480, -400, -5, 70, flip_u=True, title='端立面（从船头往后看柜前端，看 −x）：向左 = +y 通道，向上 = z')
    P2.line([(liner_y(z), z) for z in np.linspace(-5, 70, 16)], C_DIM, 2); P2.text(-460, 66, '左舷内衬', C_DIM, 13)
    P2.rect(-446, -412, -0.6, 58, C_OLD, 2); P2.rect(-443, -415, 1.2, 50, C_DIM, 1); P2.rect(-442.7, -415.3, 1.5, 49.7, C_MOV, 2, fill=(70, 60, 30))
    P2.text(-413, 55.5, '开口 z 1.2–50，端板四周缝 0.3', C_MOV, 13)
    pl = B['pull']; P2.rect(pl['y'][0], pl['y'][1], pl['z'][0], pl['z'][1], RED, 2); P2.call((pl['y'][0] + pl['y'][1]) / 2, pl['z'][1], '横指槽 12 × 4，深 1.5（端板上部）', -40, 120, RED)
    for xa in (1004.0, 1032.0): pass
    P2.rect(-412.1, -409.5, -0.1, 3.0, C_FIX, 2, fill=(30, 50, 80)); P2.call(-410.8, 3, '地脚角码（在柜正面）', -20, -30, C_FIX)
    P2.poly([(-445.9, 48), (liner_y(48) - 0.1, 48), (liner_y(52) - 0.1, 52), (-445.9, 52)], C_FIX, 2, fill=(30, 50, 80)); P2.call(-452, 52, '背顶墙码', 20, -30, C_FIX)
    P2.rect(-466.2, -411.9, 57.9, 70, C_SEAT, 1, dash=True); P2.text(-440, 62, '副座罩板（更后，x 926–979）', C_SEAT, 13)
    for u in range(-480, -399, 10): q = P2.p(u, -5); d.text((q[0] - 16, q[1] + 4), str(u), font=F(12), fill=C_DIM)
    for v in range(0, 71, 10): q = P2.p(-400, v); d.text((q[0] + 6, q[1] - 8), str(v), font=F(12), fill=C_DIM)
    # section at y = -427 looking +y: +x on the LEFT as seen
    P3 = Panel(d, (60, 990, 1300, 1560), 970, 1120, -5, 65, flip_u=True, title='剖面 y = −427（看 +y 通道）：向左 = +x 船头，向上 = z')
    P3.rect(900, 1060, -0.6, 58, C_OLD, 2); P3.rect(990, 1058.8, 1.2, 56.8, C_DIM, 1, dash=True)
    P3.rect(1058.8, 1060, 50, 58, C_NEW, 2, fill=(60, 60, 60)); P3.rect(1058.8, 1060, -0.6, 1.2, C_NEW, 2, fill=(60, 60, 60)); P3.call(1059.4, 55, '端框 1.2', -20, -24, C_NEW)
    for dx, al in ((0, 1.0), (46, 0.5)):
        c = C_MOV if dx == 0 else (150, 130, 80)
        P3.rect(1058 + dx, 1060 + dx, 1.5, 49.7, c, 2); P3.rect(996 + dx, 1058.1 + dx, 3.1, 3.9, c, 2); P3.rect(996.15 + dx, 996.95 + dx, 3.95, 35.9, c, 1)
        for xd in (1018.0, 1038.0): P3.rect(xd + dx, xd + 0.6 + dx, 3.83, 28, c, 1)
    P3.call(1059, 30, '端板：翻边盒 2.0 深，面与柜端齐平 x 1060', -30, 40, C_MOV); P3.text(1104, 52, '全开 +46', (150, 130, 80), 13)
    P3.rect(1060 - 1.5, 1060, 41, 45, RED, 2); P3.call(1059.2, 45, '指槽深 1.5', -40, -26, RED)
    P3.rect(993, 1057.5, 1.1, 2.9, C_FIX, 2); P3.call(1020, 2, '三节底导轨（固定节进舱底 0.1；中节半行程）', 10, 40, C_FIX)
    P3.rect(996.8, 997.8, 2.3, 3.4, RED, 2); P3.rect(1043.8, 1044.8, 1.1, 3.0, RED, 2); P3.call(1044.3, 3.0, '止挡块', 10, -30, RED); P3.call(997.3, 3.4, '匣底止挡片', -10, -40, RED)
    P3.rect(989.9, 995.9, 10, 14, RED, 2); P3.call(992.9, 14, '缓冲块', 10, -26, RED)
    P3.text(1012, 22, '匣内：工具盒 / 扳手 / 滤芯', C_MOV, 13)
    for u in range(980, 1121, 20): q = P3.p(u, -5); d.text((q[0] - 14, q[1] + 4), str(u), font=F(12), fill=C_DIM)
    for v in range(0, 61, 10): q = P3.p(970, v); d.text((q[0] + 6, q[1] - 8), str(v), font=F(12), fill=C_DIM)
    T = ['板厚：端框与舱内壁 1.2；端板是 2.0 深的翻边盒（四边折回 2.0）；端板与开口四周缝 0.3；匣体托盘 0.8，隔板 0.6，横指槽 12 × 4 × 1.5',
         '活动：匣体连端板沿两条三节底导轨 +x 抽出 46 cm（中节走一半），匣底止挡片撞柜内止挡块；闭合时匣背靠橡胶缓冲块（留 0.1）；抽出后仍有 ≥ 40 cm 导轨重叠',
         '手：横指槽在端板上部（z 41–45）；蹲在柜前端旁（肩 (1088, −395, 85)）到指槽闭合 / 全开 %.1f / %.1f cm；站着（肩 140）够不到，要蹲' % tuple(CK['reach']['distances']['crouching_fore_of_B shoulder (1088,-395,85)'][k] for k in ('B_end_pocket_closed', 'B_end_pocket_open')),
         '固定到舱体：同 A，正面地脚角码 2 只 + 柜背顶部墙码 2 只；匣舱从 x 990 起，x 900–990 实心，副座壁座板与罩板接触和现状完全一样（正面、顶面不改）',
         '不动：外包络、正面、柜顶、柜背、后端；副座、驾驶台、值班窗；所有路线余量不变（R2_pilot 77.5）']
    wrap(d, 1380, 990, T, 1180)
    im.save(j(OUT, 'HL_B_drawing.png')); print('HL_B_drawing.png', im.size)
drawing_A(); drawing_B()
