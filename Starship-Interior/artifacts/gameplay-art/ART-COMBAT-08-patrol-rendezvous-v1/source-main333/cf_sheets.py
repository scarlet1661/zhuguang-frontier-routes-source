# ART-COMBAT-08 MAIN333 / 334 (Claude): review boards for the conflict check. Player frames stay unannotated in player/; labels live here.
#   cf-01-真实航迹.png    the GP007's real bearing, co-occurrence on all six drill branches, and branch-D evidence crops (K1-K3; not player images)
#   cf-02-诊断构图.png    the independent diagnostic composition (lanes ahead + C triangle + GP007 ahead-right): the one new player image per view
#   cf-03-遮挡与节奏.png  occlusion conditions, lamp prominence (C vs C2), rhythms at the three instants, hooks, reuse list, the 0.02 s sampling note
# Usage: python cf_sheets.py <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC')
CMP = json.load(open(os.path.join(W, 'data', 'compose-conflict.json'), encoding='utf-8'))['images']; CF = json.load(open(os.path.join(W, 'data', 'conflict.json'), encoding='utf-8'))
SCAN = json.load(open(os.path.join(W, 'data', 'scan.json'), encoding='utf-8')); MEAS = json.load(open(os.path.join(W, 'data', 'prominence.json'), encoding='utf-8'))
font = lambda w, px: ImageFont.truetype(os.path.join(FONTS, 'HarmonyOS_Sans_SC_%s.ttf' % w), int(px))
BG, PANEL, INK, SUB, DIM, ACC, WARN = (14, 18, 22), (22, 28, 34), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 154, 77)
VN = {'A': 'A 现装', 'C': 'C 三灯', 'C2': 'C2 三灯 + 中距光晕'}
OUTD = os.path.join(W, 'boards'); os.makedirs(OUTD, exist_ok=True)


def T(d, xy, s, w='Regular', px=20, col=INK, anchor='la'):
    d.text(xy, s, font=font(w, px), fill=col, anchor=anchor)


def frame(n): return Image.open(os.path.join(W, 'player', n)).convert('RGB')


def pts(info, key, view):
    flag = 'inSky' if view == 'seat' else 'inFrame'
    return [p['xy'] for p in info[key] if p[flag]]


def fit_crop(img, P, CW, CH, kmax=4.0, pad=(70, 50)):
    """crop around points P (720p px) scaled to CW x CH, zoom <= kmax, nearest when enlarging"""
    xs, ys = [p[0] for p in P], [p[1] for p in P]; cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    k = min(kmax, CW / (max(xs) - min(xs) + 2 * pad[0]), CH / (max(ys) - min(ys) + 2 * pad[1])); w, h = CW / k, CH / k
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    return img.crop((x0, y0, x0 + int(round(w)), y0 + int(round(h)))).resize((CW, CH), Image.NEAREST if k >= 1 else Image.LANCZOS), k


def lanes_of(view, key, var):
    """the lane gate whose two lamps are both in view, nearest the frame centre (one gate per crop keeps the zoom useful)"""
    info = CMP['%s-%s-%s-720.png' % (view, key, var)]; flag = 'inSky' if view == 'seat' else 'inFrame'; gates = {}
    for p in info['lanes']:
        if p[flag]: gates.setdefault(p['side'].split('_')[0], []).append(p['xy'])
    full = [v for v in gates.values() if len(v) == 2] or list(gates.values())
    return min(full, key=lambda v: abs(sum(q[0] for q in v) / len(v) - 640)) if full else []


def enemy_box(view, key, var):
    i = CMP['%s-%s-%s-720.png' % (view, key, var)]
    if view == 'seat' and i['marker'][0] == 'bracket': x, y = i['marker'][1], i['marker'][2]; return [[x - 40, y - 30], [x + 40, y + 60]]
    if view == 'chase' and i['marker']: x0, y0, x1, y1 = i['marker']; return [[x0 - 10, y0 - 10], [x1 + 10, y1 + 10]]
    return []


EB = SCAN['enemyBearing']; IV = SCAN['branches']['D']['intervals']; F002 = SCAN['installedFirstInFrame002']
fmt = lambda spans: ' / '.join('%.1f–%.1f s' % (a, b) for a, b in spans if b - a >= 0.15)


def crop_cell(im, d, x, y, name, P, lab, CW=500, CH=280, kmax=3.5):
    f = frame(name); cz, k = fit_crop(f, P, CW, CH, kmax=kmax, pad=(60, 45)); im.paste(cz, (x, y)); T(d, (x, y + CH + 8), '%s · %.1f×' % (lab, k), 'Regular', 16, DIM)


# ================================================================= 01 real track (evidence crops; no new player image)
im = Image.new('RGB', (2200, 1600), BG); d = ImageDraw.Draw(im)
T(d, (40, 30), 'ART-COMBAT-08 · 真实航迹：航道灯、接应、敌艇同框情况（MAIN333 / 334）', 'Medium', 36)
facts = ['敌艇真实方位：配平航迹（A）全程在正后方 %.0f°、平飞，距离 %.2f → %.2f km，驾驶座和追尾都看不到；未配平打转（D）时船头会扫过它（%.1f s 方位约 %.0f°），最近 %.2f km。' % (
            EB['A']['minAbsBearingDeg'], EB['A']['rangeM'][1] / 1000, EB['A']['rangeM'][0] / 1000, EB['D']['atT'], EB['D']['minAbsBearingDeg'], EB['D']['rangeM'][0] / 1000),
         '同框（六分支每 0.1 s）：航道灯 + 敌艇只在 D %s（背向，接应在船后）；接应 + 航道灯在 D %s；接应 + 敌艇在全部分支为 0。三者从不同时出现，故另做独立诊断构图（图板 02）。' % (
            fmt(IV['seat lane+enemy']), fmt(IV['seat zone+lane'])),
         '下面是真实航迹（分支 D）的证据裁切，只作说明，不作为玩家图交付。已有实帧（staging-p0 player/ 的 C 帧与 Shipping 实拍）只列路径，见 cf-conflict.md。']
for k, ln in enumerate(facts): T(d, (40, 90 + 30 * k), ln, 'Regular', 19, SUB)
y0 = 200; cells = [('seat-k1-C-720.png', lanes_of('seat', 'k1', 'C') + enemy_box('seat', 'k1', 'C'), 'K1 驾驶座 33.86 s：航道门 9 与敌艇括角，无白色三角'),
                   ('chase-k1-C-720.png', lanes_of('chase', 'k1', 'C') + enemy_box('chase', 'k1', 'C'), 'K1 追尾：航道门与敌艇角框，无白色三角'),
                   ('seat-k2-C-720.png', pts(CMP['seat-k2-C-720.png'], 'zone', 'seat'), 'K2 驾驶座 41.44 s：左窗框立柱拆开三角'),
                   ('seat-k3-C-720.png', pts(CMP['seat-k3-C-720.png'], 'zone', 'seat'), 'K3 驾驶座 43.90 s：离开立柱，三角完整'),
                   ('chase-k2-C-720.png', pts(CMP['chase-k2-C-720.png'], 'zone', 'chase'), 'K2 追尾：三角完整（无窗框）'),
                   ('seat-k2-A-720.png', pts(CMP['seat-k2-A-720.png'], 'zone', 'seat'), 'K2 驾驶座 · A 现装：两点与航道对同色同形')]
for i, (n, P, lab) in enumerate(cells): crop_cell(im, d, 40 + (i % 3) * 720, y0 + (i // 3) * 340, n, P, lab, CW=680, CH=290)
y = y0 + 2 * 340 + 20
for k, ln in enumerate(['读法：背向时窗里只有成对的琥珀 / 青绿航道灯和红色括角，没有白色三角 → 接应不在前方；A 的接应两点与航道对同色同形，会被误认。',
                        '转向扫过窗沿时立柱可瞬时拆开三角，靠白光、亮度和三灯同步长亮短灭仍能认出；离开立柱后三角完整。']):
    T(d, (40, y + 30 * k), ln, 'Regular', 19, INK if k == 0 else SUB)
im.crop((0, 0, 2200, y + 80)).save(os.path.join(OUTD, 'cf-01-真实航迹.png'))

# ================================================================= 02 independent diagnostic composition (the one new player image per view)
DG = json.load(open(os.path.join(W, 'data', 'diag.json'), encoding='utf-8')); e = DG['diagnostic']['enemy']
im = Image.new('RGB', (2200, 1500), BG); d = ImageDraw.Draw(im)
T(d, (40, 30), 'ART-COMBAT-08 · 独立诊断构图：航道门、接应三灯、敌艇同框（非演练航迹）', 'Medium', 36)
T(d, (40, 88), '真实部分：分支 A %.2f s（接应 %.2f km 正前方，配平 39 %%，C 亮相），机位、船况、星场同 staging-p0。诊断部分：接应前方三道航道门（X 4500 / 4200 / 3900 m，±52 m，低 12 m，按现装进近规则闪），' % (
    DG['diagnostic']['t'], DG['frames']['seat-diag-C-720.png']['zoneDistanceM'] / 1000), 'Regular', 18, SUB)
T(d, (40, 116), 'GP007 放在前右 %.0f°、高 %.0f°、%.1f km 横越（真实航迹里它在正后方 180°）。每个视角只交这一张无标注玩家图（player/*-diag-C-720 / 1080）。' % (
    e['bearingDeg'], e['elevationDeg'], e['rangeM'] / 1000), 'Regular', 18, SUB)
for j, view in enumerate(('seat', 'chase')):
    x = 40 + j * 1070; n = '%s-diag-C-720.png' % view; f = frame(n); im.paste(f.resize((1040, 585), Image.LANCZOS), (x, 170)); T(d, (x, 160), {'seat': '驾驶座', 'chase': '追尾'}[view], 'Medium', 20, INK, 'lb')
    info = CMP[n]; zp = pts(info, 'zone', view); lp = pts(info, 'lanes', view); eb = enemy_box(view, 'diag', 'C')
    crop_cell(im, d, x, 775, n, zp + lp, '接应三角与航道门', CW=510, CH=290); crop_cell(im, d, x + 530, 775, n, eb, '敌艇与标记', CW=510, CH=290)
y = 775 + 290 + 50
for k, ln in enumerate(['读法：白色三灯三角在航道门汇聚的尽头，同步长亮短灭；航道门是成对的琥珀 / 青绿点，短闪；敌艇是无灯的暗点加红色括角（驾驶座）/ 角框（追尾），会移动。',
                        '玩家不读 HUD 也能直接选对方向：朝白色三角飞。三者在两个视角里都不重叠（检查：标记框与任何灯的间距 ≥ 8 px）。',
                        '只换过诊断元素的位置；接应灯、航道灯、敌艇的资源与参数都是现装或 staging-p0 原样。']):
    T(d, (40, y + 30 * k), ln, 'Regular', 19, INK if k == 1 else SUB)
im.crop((0, 0, 2200, y + 110)).save(os.path.join(OUTD, 'cf-02-诊断构图.png'))

# ================================================================= 03 occlusion, rhythm, hooks
im = Image.new('RGB', (2200, 2200), BG); d = ImageDraw.Draw(im)
T(d, (40, 30), 'ART-COMBAT-08 · 遮挡条件、节奏、挂点与复用（MAIN333 / 334）', 'Medium', 38)
T(d, (40, 86), 'C 三灯在六个演练分支上每 0.02 s 的可见性（1080p；驾驶座 = 窗口天空区且不在驾驶卡下；追尾 = 画面内且不被船体椭球挡住）。', 'Regular', 19, SUB)
cols = ['分支', '结果', '驾驶座可见', '船后', '画外', '窗框立柱', '驾驶卡', '三灯最后同时可见', '追尾可见', '船体遮挡', '三灯最后同时可见', '航道灯离接应灯最近']
NAME = {'A': 'A 配平 + 派轮机员', 'T': 'T 只配平', 'P': 'P 配平 + 船长抢修', 'D': 'D 只派轮机员', 'N': 'N 不处理', 'M': 'M 船长抢修不配平'}
xs = [40, 290, 420, 560, 660, 760, 880, 990, 1200, 1330, 1460, 1680]; y = 140
for x, c in zip(xs, cols): T(d, (x, y), c, 'Medium', 17, ACC)
y += 34
for b in ('A', 'T', 'P', 'D', 'N', 'M'):
    o = SCAN['occlusion'][b]; s, c = o['seat'], o['chase']; ss, cs = s['lampStepsByState'], c['lampStepsByState']
    pc = lambda dct, k: '%.1f %%' % (100 * dct.get(k, 0.0))
    row = [NAME[b], '%s %.2f s' % ({'Patrol': '进入', 'MissedGate': '错过'}[o['result']], o['end']), pc(ss, 'visible'), pc(ss, 'behind'), pc(ss, 'outside'), pc(ss, 'pillar'), pc(ss, 'card'),
           '%.2f s' % s['allThreeVisibleUntil'] if s['allThreeVisibleUntil'] else '—', pc(cs, 'visible'), pc(cs, 'hull'), '%.2f s' % c['allThreeVisibleUntil'] if c['allThreeVisibleUntil'] else '—',
           ('%.0f / %.0f px' % (s['closestLaneToZonePx1080'][0], c['closestLaneToZonePx1080'][0])) if s['closestLaneToZonePx1080'] and c['closestLaneToZonePx1080'] else '从不同框']
    for x, v in zip(xs, row): T(d, (x, y), v, 'Regular', 17, INK if b in 'ATP' else SUB)
    y += 30
y += 10
occ = ['配平各分支：三灯从远处起始终在窗内与画面内，只在进入前 0.5 s（驾驶座，侧向 51° 外）/ 0.66 s（追尾，顶灯出画上沿）离开；从不落到驾驶卡下，追尾从不被船体遮挡。',
       '未配平各分支（D / N / M）船会打转：接应灯只有 1/5–1/3 的时间在窗内，其余在船后或画外；扫过窗沿时左右立柱会把三角瞬时拆开（立柱占比 0.3–1.2 %）。',
       '同框统计（每 0.1 s）：航道灯 + 敌艇只在未配平分支背向时出现（D 31.8–34.7 s）；接应 + 航道灯在 D 40.6–41.8、43.9–44.1 s；接应 + 敌艇在全部分支为 0。']
for k, ln in enumerate(occ): T(d, (40, y + 30 * k), ln, 'Regular', 18, SUB)
y += 30 * len(occ) + 30
# prominence
T(d, (40, y), '灯点显眼程度（720p，峰值亮度 / 比背景亮 40 以上的像素数）', 'Medium', 24, ACC); y += 40
for k, (lab, v) in enumerate(MEAS['rows']): T(d, (40, y + 28 * k), lab, 'Regular', 18, INK); T(d, (560, y + 28 * k), v, 'Regular', 18, SUB)
y += 28 * len(MEAS['rows']) + 30
# rhythm at the three instants
T(d, (40, y), '节奏（三帧前后各 1.5 s；竖线 = 帧时刻；条高 = 亮度）', 'Medium', 24, ACC); y += 44
TL = [('航道门 · 槽位 0/1（船后第二对，现装双闪）', lambda t: 6 if (math.fmod(t + 0.25, 1) < 0.18 or 0.35 <= math.fmod(t + 0.25, 1) < 0.53) else 1, WARN),
      ('航道门 · 槽位 2/3（现装单闪）', lambda t: 6 if math.fmod(t + 0.5, 1) < 0.18 else 1, WARN),
      ('接应 A 现装（单闪，相位 +0.75 s）', lambda t: 6 if math.fmod(t + 0.75, 1) < 0.18 else 1, WARN),
      ('接应 C / C2（三灯同步长亮短灭）', lambda t: 0 if math.fmod(t, 1.2) < 0.3 else 6, ACC), ('敌艇（无灯，红色角框常显）', lambda t: 0, (255, 77, 46))]
X0 = 560; seg = 520; gap = 30
for i, (nm, fn, col) in enumerate(TL):
    yb = y + i * 50; T(d, (40, yb + 16), nm, 'Regular', 17, INK, 'lm')
    for j, (key, _, t0, _) in enumerate(CF['moments']):
        xa = X0 + j * (seg + gap); d.line((xa, yb + 32, xa + seg, yb + 32), fill=DIM, width=1)
        for t in np.linspace(t0 - 1.5, t0 + 1.5, 601)[:-1]:
            v = fn(t)
            if v > 0: d.rectangle((xa + seg * (t - t0 + 1.5) / 3.0, yb + 32 - 28 * v / 6, xa + seg * (t - t0 + 1.5 + 0.005) / 3.0, yb + 32), fill=col)
        d.line((xa + seg / 2, yb - 2, xa + seg / 2, yb + 34), fill=INK, width=1)
        if i == 0: T(d, (xa + seg / 2, y - 8), '%s  %.2f s' % (key.upper(), t0), 'Medium', 16, ACC, 'mb')
y += len(TL) * 50 + 30
# hooks
T(d, (40, y), '挂点与参数（在 staging-p0 rendezvous-beacons.json 之上只加一条）', 'Medium', 24, ACC); y += 40
HK = json.load(open(os.path.join(W, 'data', 'conflict-hooks.json'), encoding='utf-8'))
for k, (a, b) in enumerate(HK['table']): T(d, (40, y + 30 * k), a, 'Medium', 18, INK); T(d, (430, y + 30 * k), b, 'Regular', 18, SUB)
y += 30 * len(HK['table']) + 20
T(d, (40, y), '复用清单与采样说明', 'Medium', 24, ACC); y += 40
for k, ln in enumerate(['复用（不重渲）：staging-p0 player/seat- 与 chase-{far, near, enter}-C-{720, 1080}.png（远处辨认 / 接近边界 / 进入接应），路径与 SHA 见 cf-conflict.md。',
                        '新交玩家图：每个视角一张独立诊断构图（seat-diag-C、chase-diag-C，720p / 1080p）。真实航迹 K1–K3 只作图板 01 的证据裁切。',
                        '采样说明：现装外视右灯首次进画框在 %.2f s（距球心 %.2f m，0.02 s 步长复算，与 Codex 一致）；staging-p0 写的 45.02 s 是每 0.5 s 采样的首个命中。' % (
                            F002['t'], F002['zoneM'])]):
    T(d, (40, y + 30 * k), ln, 'Regular', 18, SUB)
y += 30 * 3 + 30
im = im.crop((0, 0, 2200, y)); im.save(os.path.join(OUTD, 'cf-03-遮挡与节奏.png'))
print('CF_SHEETS_OK', sorted(os.listdir(OUTD)))
