# TL26 duty observation-window lining study (Claude): review sheets.
#   OW_approach_now_A_B.png  original camera B2_08_duty_approach: now | A | B (native 1280 x 720) + a row of 1:1 crops of the window section behind / under the console
#   OW_seated_now_A_B.png    original camera B2_08_duty_seated: now | A | B + 1:1 crops of the fore jamb by the console end
#   OW_behind_grey.png       author greys: inside the seam under the top looking fore (row 1) and past the fore end of the console (row 2): now | A | B
#   OW_install.png           how the section behind the console is fitted: elevation of the wall below z 95 seen from the room (orthographic, looking +y),
#                            and sections at x 510 (mid sill; x 520 is B's sill joint) and x 596.2 (through the console fore strut), now | A | B, drawn from the pieces
# Usage: python -B ow_figs.py <work dir (now/ OWA/ OWB/ check.json layout.json vis/)> <now pieces.npz>
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W, NOW = sys.argv[1:3]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
CK = json.load(open(j(W, 'check.json'), encoding='utf-8')); LAY = json.load(open(j(W, 'layout.json'), encoding='utf-8')); OUT = j(W, 'views'); os.makedirs(OUT, exist_ok=True)
VIS = {(c, t): json.load(open(j(W, 'vis', 'vis_%s_%s.json' % (c, t)), encoding='utf-8')) for c in ('ow_approach', 'ow_seated') for t in ('OWA', 'OWB')}
VN = {c: json.load(open(j(W, 'vis', 'vis_%s_now.json' % c.split('_')[1]), encoding='utf-8')) for c in ('ow_approach', 'ow_seated')}
SRC = '作者预览：Blender Cycles CPU 渲染（Claude），64 采样 · AgX · P0 预览灯组 · 汐原现有色板，不是客户端实拍'
FLAGS = '选稿预览，没有 FBX；未装船、未进 Unreal、未做 GPU 验证（installed / unrealVerified / gpuVerified = false）'
CROP_AP = (660, 340, 1060, 700)        # approach: fore jamb, sill run and the wall under the console
CROP_SE = (0, 0, 400, 360)             # seated: fore jamb beside the console end and the head corner
def sheet(rows, title, foot, fn, crop=None):
    W1, H1, G, LH = 1280, 720, 12, 40; cw, chh = (crop[2] - crop[0], crop[3] - crop[1]) if crop else (0, 0); CH = (LH + chh + G) if crop else 0
    Hrow = LH + H1 + G
    im = Image.new('RGB', (3 * W1 + 4 * G, 56 + len(rows) * Hrow + CH + 30 * len(foot) + 12), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for ri, tiles in enumerate(rows):
        y0 = 56 + ri * Hrow
        for k, (p, lab, clab) in enumerate(tiles):
            x = G + k * (W1 + G); d.text((x + 4, y0 + 4), lab, font=F(22), fill=YEL if k else INK)
            src = Image.open(p).convert('RGB'); assert src.size == (W1, H1), src.size; im.paste(src, (x, y0 + LH))
            if crop:
                yc = 56 + len(rows) * Hrow; d.text((x + 4, yc + 4), clab, font=F(20), fill=YEL if k else INK)
                im.paste(src.crop(crop), (x, yc + LH)); d.rectangle([x + crop[0], y0 + LH + crop[1], x + crop[2] - 1, y0 + LH + crop[3] - 1], outline=(255, 214, 120) if k else (200, 200, 200), width=2)
    y = 56 + len(rows) * Hrow + CH
    for i, t in enumerate(foot): d.text((G, y + 30 * i), t, font=F(16), fill=SUB)
    im.save(j(OUT, fn)); print(fn, im.size)
r = lambda tag, nm, kind: j(W, tag, 'views', 'raw', 'M1_%s_%s_%s.png' % (nm, kind, tag))
A, B = CK['OWA'], CK['OWB']
CHK = ('核对（check.json）：两版与舱内现有面无穿插（内衬、窗洞回边、玻璃、值班台、椅子都不动）；离台子最近 A %.1f / B %.1f cm（前端斜撑），离屏幕支架 ≥ %.1f cm；'
       '坐姿看窗 / 看屏被挡射线与现状相同（窗 %d / %d，屏 0 / %d）；净口：两版回边都只比旧回边往里 0.1 cm，A 四角 R1.5 另遮 %.1f cm²（玻璃 %.0f cm² 的 %.3f%%）；无共面、无退化面') % (
    A['console']['minDistCm']['duty_end_strut'], B['console']['minDistCm']['duty_end_strut'], min(A['console']['minDistCm']['duty_screen'], B['console']['minDistCm']['duty_screen']),
    CK['now']['sight']['window']['blocked'], CK['now']['sight']['window']['rays'], CK['now']['sight']['screen']['rays'], A['opening']['coveredCm2'], A['opening']['paneAreaCm2'], A['opening']['coveredPct'])
va, vb = VIS[('ow_approach', 'OWA')], VIS[('ow_approach', 'OWB')]; sa, sb = VIS[('ow_seated', 'OWA')], VIS[('ow_seated', 'OWB')]
VISL = ('可见性（同机位 CPU 光栅，玻璃不挡）：通道机位新内衬 A %d px（台面高度以下、从台下看见的 %d px）/ B %d px（%d px）；坐姿机位 A %d / B %d px，台面以下只剩左缘 %d / %d px —— '
        '台后这一段坐着基本看不到，走近时从台下和台端能看到，所以没有转去查通道侧窗柱') % (va['newLiningPx'], va['newLiningBelowTopPx'], vb['newLiningPx'], vb['newLiningBelowTopPx'],
                                                       sa['newLiningPx'], sb['newLiningPx'], sa['newLiningBelowTopPx'], sb['newLiningBelowTopPx'])
sheet([[(r('now', 'ow_approach', 'look'), '现状：内衬直接开洞，14 cm 深的黑色回边', '现状 · 原大截取（未放大）'),
        (r('OWA', 'ow_approach', 'look'), 'A 连续折板：窗下墙板折进窗台，再转进两侧窗边', 'A · 原大截取：窗台、前侧窗边、台下墙板'),
        (r('OWB', 'ow_approach', 'look'), 'B 分段压框：窗台两段、侧边各三段，角块 + 螺钉', 'B · 原大截取：压框段缝、角块、台下盖板')]],
      '听澜 TL-26 · 值班台后观察窗内衬 · 通道走近（原机位 B2_08_duty_approach，同光照、原尺寸 1280×720）',
      ['机位：B2_08_duty_approach (300, −300, 162) → (560, −150, 100)，hfov 80，各门打开；底本 = 37b2041e（值班台 B + 弯管椅 B，Interior_Crew 117e231e），台子、椅子、玻璃、舱壳不动',
       '下排是同一张图里窗下与台下区域的原像素截取（x %d–%d, y %d–%d）' % (CROP_AP[0], CROP_AP[2], CROP_AP[1], CROP_AP[3]), VISL, CHK, SRC + ' · 现状 = candidate-duty-seat-b 装配', FLAGS],
      'OW_approach_now_A_B.png', crop=CROP_AP)
sheet([[(r('now', 'ow_seated', 'look'), '现状（坐姿）', '现状 · 原大截取'),
        (r('OWA', 'ow_seated', 'look'), 'A（坐姿）：浅色回边，台端下看不到窗台', 'A · 原大截取：前侧窗边'),
        (r('OWB', 'ow_seated', 'look'), 'B（坐姿）：深色压框、螺钉', 'B · 原大截取：前侧窗边')]],
      '听澜 TL-26 · 值班台后观察窗内衬 · 坐姿（原机位 B2_08_duty_seated，同光照、原尺寸）',
      ['机位：B2_08_duty_seated (520, −206, 118) → (505, −112, 92)，hfov 76；窗台和窗下墙全部在台面和屏幕后面，坐着只看得到两侧窗边的上段和窗头',
       '下排原像素截取 x %d–%d, y %d–%d' % (CROP_SE[0], CROP_SE[2], CROP_SE[1], CROP_SE[3]), CHK, SRC, FLAGS], 'OW_seated_now_A_B.png', crop=CROP_SE)
sheet([[(r('now', 'ow_seam', 'grey'), '现状灰模：台面下沿墙往前看，窗台边、前侧窗边、斜撑落墙', ''),
        (r('OWA', 'ow_seam', 'grey'), 'A：窗台和侧窗边是同一片折板，圆角转过，无缝无螺钉', ''),
        (r('OWB', 'ow_seam', 'grey'), 'B：窗台压框在 x 520 断开，螺钉朝房间；侧窗边分段缝可见', '')],
       [(r('now', 'ow_end', 'grey'), '现状灰模：台端看前斜撑落在窗台下墙面', ''),
        (r('OWA', 'ow_end', 'grey'), 'A：斜撑穿过折板开槽，两块压板四颗螺钉夹住', ''),
        (r('OWB', 'ow_end', 'grey'), 'B：窗台压框在斜撑前断开，斜撑落在段与角块之间；下面是独立盖板', '')]],
      '听澜 TL-26 · 值班台后观察窗内衬 · 台后这一段怎么装（作者灰模机位，同机位）',
      ['上排：作者机位，在台面下、台后 20 cm 缝隙里靠后框沿墙往前看 (450, −92, 58) → (600, −83, 38)，hfov 75，玻璃保留；下排：台子前端外侧低位往后看 (640, −150, 75) → (585, −86, 38)，hfov 60，玻璃隐藏；曝光都是 −1.0',
       'A：一整片折板离墙 1.0 cm（垫块），从地面起，过 R1.0 折边进窗台回边，窗台转角 R1.5 接两侧窗边，绕过窗头；斜撑穿过折板上的槽（%.1f × %.1f cm），两块压板夹住。拆折板前要先松开台子前端斜撑' % (
           LAY['strut']['wallSlotS'][1] - LAY['strut']['wallSlotS'][0], 2.0),
       'B：L 形压框 5 cm 面宽、凸出 1.2 cm，自带回边腿伸到玻璃，腿端密封条压住玻璃；窗台两段、窗头两段、两侧各三段（按舱壁折面分段），石墨色角块；窗台第二段停在斜撑前 0.8 cm，'
       '角块从斜撑后 0.8 cm 起。每段可从台后缝隙单独拧下取出，不动台子；窗下盖板四个快拆扣，拆开可查斜撑底座和线缆', SRC, FLAGS], 'OW_behind_grey.png')
# ---------------------------------------------------------------- OW_install.png: elevation + sections drawn from the pieces
def load(p):
    D = np.load(p); n = D['n']; off = np.r_[0, np.cumsum(n)]; return D['pts'], off, D['part'].astype(str), D['piece'].astype(str), D['zone'].astype(str)
COL = {'liner': (150, 150, 146), 'reveal': (52, 52, 52), 'glass': (110, 180, 215), 'shell': (95, 95, 92), 'console': (92, 124, 170), 'strut': (70, 160, 255),
       'a_sheet': (236, 158, 72), 'a_pad': (200, 92, 44), 'screw': (255, 230, 150), 'b_bar': (236, 158, 72), 'b_corner': (150, 82, 40), 'b_seal': (20, 20, 20), 'b_panel': (214, 196, 128)}
def cat(part, pc):
    if part == 'SM_TL26_Glass': return 'glass'
    if pc == 'reveal_duty_starboard': return 'reveal'
    if pc == 'shell': return 'shell'
    if pc == 'liner': return 'liner'
    if pc == 'duty_end_strut': return 'strut'
    if pc.startswith('duty_') and not pc.startswith('duty_seat'): return 'console'
    if pc.startswith('ow_a_sheet'): return 'a_sheet'
    if pc.startswith('ow_a_strut_pad'): return 'a_pad'
    if 'screw' in pc or 'qturn' in pc: return 'screw'
    if pc.startswith('ow_b_bar'): return 'b_bar'
    if pc.startswith('ow_b_corner'): return 'b_corner'
    if pc.startswith('ow_b_seal'): return 'b_seal'
    if pc.startswith('ow_b_panel'): return 'b_panel'
    return None
def section(npz, X, box):
    P, off, part, pc, zn = load(npz); segs = []
    for f in range(len(off) - 1):
        V = P[off[f]:off[f + 1]]
        if V[:, 0].min() > X or V[:, 0].max() < X: continue
        if V[:, 1].max() < box[0] - 2 or V[:, 1].min() > box[1] + 2 or V[:, 2].max() < box[2] - 2 or V[:, 2].min() > box[3] + 2: continue
        c = cat(part[f], pc[f])
        if c is None: continue
        d = V[:, 0] - X; Q = []
        for i in range(len(V)):
            a, b, da, db = V[i], V[(i + 1) % len(V)], d[i], d[(i + 1) % len(V)]
            if abs(da) < 1e-9: Q.append(a)
            elif da * db < 0: Q.append(a + (b - a) * (da / (da - db)))
        if len(Q) >= 2: segs.append((c, np.array(Q)[:, 1:]))
    return segs
def elevation(npz, box, newonly_prefix=None):
    P, off, part, pc, zn = load(npz); polys = []
    for f in range(len(off) - 1):
        V = P[off[f]:off[f + 1]]
        if V[:, 0].max() < box[0] or V[:, 0].min() > box[1] or V[:, 2].max() < box[2] or V[:, 2].min() > box[3] or V[:, 1].max() < -125: continue
        c = cat(part[f], pc[f])
        if c is None or c in ('shell', 'glass'): continue
        if c == 'console' and V[:, 1].mean() < -112: continue                    # only the console parts near the wall (stringer, strut, cable strip, web foot)
        polys.append((float(V[:, 1].mean()), c, V[:, [0, 2]]))
    polys.sort(key=lambda t: -t[0]); return polys
TH = 30   # title strip above each panel's drawing area
def panel(d, x0, y0, w, h, bx, by, draw_fn, title):
    # each panel draws into its own image (clipped to the panel), centred, then pasted under its title strip
    d.rectangle([x0, y0, x0 + w, y0 + TH], fill=(26, 28, 30)); d.text((x0 + 6, y0 + 5), title, font=F(18), fill=INK)
    sub = Image.new('RGB', (w, h - TH), (34, 36, 38)); dd = ImageDraw.Draw(sub); hh = h - TH
    k = min(w / (bx[1] - bx[0]), hh / (by[1] - by[0])); ox, oy = (w - (bx[1] - bx[0]) * k) / 2, (hh - (by[1] - by[0]) * k) / 2
    T = lambda u, v: (ox + (u - bx[0]) * k, hh - oy - (v - by[0]) * k)
    draw_fn(T, k, dd, sub); im.paste(sub, (x0, y0 + TH))
TAGS = [('now', NOW), ('OWA', j(W, 'OWA', 'data', 'pieces.npz')), ('OWB', j(W, 'OWB', 'data', 'pieces.npz'))]
PW, PH, PS, G = 760, 440, 640, 14
im = Image.new('RGB', (3 * PW + 4 * G, 70 + PH + 2 * (PS + G) + G + 10 * 26 + 20), BG); d = ImageDraw.Draw(im)
d.text((G, 14), '听澜 TL-26 · 值班台后观察窗内衬 · 台后这一段怎么装（从部件数据直接画的立面与剖面，单位 cm）', font=F(26), fill=INK)
names = {'now': '现状', 'OWA': 'A 连续折板', 'OWB': 'B 分段压框'}
EB = (425.0, 615.0, 0.0, 95.0)
for ci, (tag, npz) in enumerate(TAGS):
    x0 = G + ci * (PW + G)
    polys = elevation(npz, EB)
    def dr(T, k, dd, sub, polys=polys):
        for _, c, Q in polys:
            pts_ = [T(u, v) for u, v in Q]; dd.polygon(pts_, fill=COL[c], outline=(20, 20, 20))
        for zz, lab in ((76.0, '台面顶 z 76'), (34.27, '窗台（内衬开口）z 34.3')):
            a, b = T(EB[0], zz), T(EB[1], zz); dd.line([a, b], fill=(255, 255, 255), width=1); dd.text((a[0] + 4, a[1] - 20), lab, font=F(14), fill=(255, 255, 255))
        for xx in (440.0, 520.0, 600.0):
            a = T(xx, EB[2]); dd.text((a[0] - 14, a[1] - 18), 'x%d' % xx, font=F(13), fill=(255, 255, 255))
    panel(d, x0, 70, PW, PH, EB[:2], EB[2:], dr, '%s · 立面：从舱内看窗下这一段（台面以下，正投影，台子蓝色）' % names[tag])
SB = {510.0: (-113.0, -66.0, 12.0, 80.0), 596.2: (-113.0, -66.0, 12.0, 80.0)}
ZI = {510.0: (-85.0, -69.0, 27.0, 43.0), 596.2: (-91.0, -75.0, 18.0, 34.0)}     # magnified detail (y0, y1, z0, z1), drawn 4x-ish in the empty left of the panel
SORD = ['shell', 'liner', 'reveal', 'glass', 'console', 'strut', 'b_panel', 'a_sheet', 'b_bar', 'b_corner', 'a_pad', 'b_seal', 'screw']
def draw_segs(dd, T, segs, scale=1):
    for c in SORD:
        for cc, Q in segs:
            if cc != c: continue
            pts_ = [T(u, v) for u, v in Q]; dd.line(pts_ + [pts_[0]] if len(pts_) > 2 else pts_, fill=COL[c], width=(3 if c not in ('liner', 'shell') else 2) * scale)
for ri, X in enumerate((510.0, 596.2)):
    for ci, (tag, npz) in enumerate(TAGS):
        x0 = G + ci * (PW + G); y0 = 70 + PH + G + ri * (PS + G); bx = SB[X]
        segs = section(npz, X, bx)
        def dr(T, k, dd, sub, segs=segs, bx=bx, X=X):
            draw_segs(dd, T, segs)
            zi = ZI[X]; a, b = T(zi[0], zi[3]), T(zi[1], zi[2]); dd.rectangle([a, b], outline=(255, 255, 255), width=1)
            IW = 300; ins = Image.new('RGB', (IW, IW), (22, 24, 26)); di = ImageDraw.Draw(ins); ki = IW / (zi[1] - zi[0])
            Ti = lambda u, v: ((u - zi[0]) * ki, IW - (v - zi[2]) * ki)
            draw_segs(di, Ti, segs, 2); q0, q1 = Ti(zi[0] + 1, zi[2] + 1), Ti(zi[0] + 3, zi[2] + 1); di.line([q0, q1], fill=(255, 255, 255), width=3); di.text((q0[0], q0[1] - 20), '2 cm', font=F(14), fill=(255, 255, 255))
            di.rectangle([0, 0, IW - 1, IW - 1], outline=(255, 255, 255), width=1); di.text((6, 4), '放大 ×%.0f（白框处）' % (ki / k), font=F(14), fill=(255, 255, 255))
            px, py = 14, int(T(bx[0], 70.0)[1]); sub.paste(ins, (px, py)); dd.line([(px + IW, py + IW // 2), ((a[0] + b[0]) / 2, a[1])], fill=(255, 255, 255), width=1)
            a, b = T(bx[0], 76.0), T(bx[1], 76.0); dd.line([a, b], fill=(120, 120, 120), width=1); dd.text((a[0] + 4, a[1] - 18), 'z 76 台面顶', font=F(13), fill=SUB)
            a, b = T(bx[0], 34.27), T(bx[1], 34.27); dd.line([a, b], fill=(90, 90, 90), width=1); dd.text((a[0] + 4, a[1] - 18), 'z 34.3 内衬开口', font=F(13), fill=SUB)
            p0, p1 = T(bx[0], bx[2]), T(bx[1], bx[2]); dd.text((p0[0] + 6, p0[1] - 24), '← 舱内（台子一侧）', font=F(14), fill=SUB); dd.text((p1[0] - 70, p1[1] - 24), '舱壳 →', font=F(14), fill=SUB)
            q0, q1 = T(bx[0] + 2, bx[2] + 6), T(bx[0] + 12, bx[2] + 6); dd.line([q0, q1], fill=(255, 255, 255), width=2); dd.text((q0[0], q0[1] - 18), '10 cm', font=F(13), fill=(255, 255, 255))
        lab = '剖面 x %.1f（%s）' % (X, '窗台中段' if X == 510.0 else '穿过台子前端斜撑')
        panel(d, x0, y0, PW, PS, bx[:2], bx[2:], dr, '%s · %s' % (names[tag], lab))
leg = [('liner', '舱内内衬'), ('reveal', '旧窗洞回边（壳件，留着）'), ('glass', '玻璃'), ('shell', '舱壳'), ('console', '值班台'), ('strut', '台子前端斜撑'),
       ('a_sheet', 'A 折板 / B 压框'), ('a_pad', 'A 斜撑压板'), ('b_corner', 'B 角块'), ('b_seal', 'B 密封条'), ('b_panel', 'B 窗下盖板'), ('screw', '螺钉 / 快拆扣')]
yl = 70 + PH + G + 2 * (PS + G) + 6
for i, (c, t) in enumerate(leg):
    xx = G + (i % 6) * 380; yy = yl + (i // 6) * 26; d.rectangle([xx, yy + 4, xx + 22, yy + 18], fill=COL[c]); d.text((xx + 30, yy), t, font=F(15), fill=SUB)
NOTE = ['A：折板离墙 1.0（垫块固定在舱壁骨架上），回边比旧回边往里 0.1，止于玻璃前 0.4（旧黑回边留成一道细缝）；窗下墙板 → R1.0 折边 → 窗台回边 → R1.5 转角 → 两侧窗边，一片到顶；'
        '斜撑在 x 595.6–596.8 穿过折板上的槽，两侧压板各两颗螺钉。安装顺序：先挂折板，再装台子、拧斜撑压板；拆折板要先松斜撑。',
        'B：每段压框面 5 × 1.2，回边腿伸到玻璃，腿端密封条离玻璃 0.05；压框面螺钉进舱壁骨架，段缝 0.4；窗台第二段止于 x 594.8，角块从 x 597.6 起，斜撑落在两者之间的墙上；'
        '窗下盖板 x 444–592、四个快拆扣。安装顺序：先装台子，再从台后缝隙逐段放入压框拧紧；换段、查玻璃密封都不动台子。',
        SRC.replace('Blender Cycles CPU 渲染', 'CPU 由部件数据直接画出') + '；' + FLAGS]
for i, t in enumerate(NOTE): d.text((G, yl + 60 + 26 * i), t, font=F(15), fill=SUB)
im.save(j(OUT, 'OW_install.png')); print('OW_install.png', im.size)
print('OW_FIGS ok')
