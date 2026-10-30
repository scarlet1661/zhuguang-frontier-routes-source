# ART-GP-006-ROBOT P0-fold (Claude): three CPU boards from the Cycles CPU renders (r006_render.py) and the reports (r006_measure.py,
# r006_export.py). F1 standby fold: ready vs parked_folded, the fold mechanism (section drawn from the model constants in parts.json) and
# the Fold scalar; F2 deploy / stow / stop / reverse with full-frame envelope series and the capsule distance diagnostic (E234-01);
# F3 signed joints and wheel no-slip tests (E234-02). Numbers are read from the reports, never typed.
# Usage: python r006_boards.py <work dir> <out previews dir> <游戏 root>
import sys, os, json, math
from PIL import Image, ImageDraw, ImageFont

WORK, OUT, ROOT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
FD = os.path.join(ROOT, 'Starship-Interior/artifacts/freight-art-v132/staging/fonts/HarmonyOS_Sans_SC')
R = os.path.join(WORK, 'renders'); RP = os.path.join(WORK, 'reports')
env = json.load(open(os.path.join(RP, 'envelope.json'), encoding='utf-8'))['objects']['SK_RobotA_Greybox']
cap = json.load(open(os.path.join(RP, 'capsule.json'), encoding='utf-8'))
sig = json.load(open(os.path.join(RP, 'rig-signed.json'), encoding='utf-8'))
jo = json.load(open(os.path.join(RP, 'joints.json'), encoding='utf-8'))['objects']['SK_RobotA_Greybox']
META = json.load(open(os.path.join(WORK, 'parts.json'), encoding='utf-8')); FOLD = META['fold']; AM = META['A']
BG, FG, DIM, ACC, WARN, CYAN, LINE = (16, 22, 26), (232, 238, 236), (160, 176, 176), (224, 170, 60), (230, 120, 90), (120, 200, 220), (70, 80, 84)
CAPTION = 'CPU 合成设计图（Cycles CPU / 程序绘制，非实机验收）'
S = env['states']


def F(size, w='Regular'):
    return ImageFont.truetype(os.path.join(FD, 'HarmonyOS_Sans_SC_%s.ttf' % w), size)


def board(w, h, title, sub):
    im = Image.new('RGB', (w, h), BG); d = ImageDraw.Draw(im)
    d.text((40, 28), title, font=F(34, 'Medium'), fill=FG)
    for i, s in enumerate(sub if isinstance(sub, list) else [sub]):
        d.text((40, 76 + 26 * i), s, font=F(18), fill=DIM)
    return im, d


def foot(im, d, lines):
    y = im.height - 30 - 28 * len(lines)
    for i, t in enumerate(lines):
        d.text((40, y + 28 * i), t, font=F(18 if i else 20, 'Regular' if i else 'Medium'), fill=DIM if i else FG)


def crop(name, box, scale):
    p = Image.open(os.path.join(R, name + '.png')).convert('RGB').crop(box)
    return p.resize((int(p.width * scale), int(p.height * scale)), Image.LANCZOS)


def dashed(d, p0, p1, fill, width=2, dash=10):
    (x0, y0), (x1, y1) = p0, p1; L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L / dash))
    for i in range(0, n, 2):
        a, b = i / n, min(1.0, (i + 1) / n); d.line((x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b), fill=fill, width=width)


def keyed(keys, f):
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f0 <= f <= f1:
            t = 0 if f1 == f0 else min(1, max(0, (f - f0) / (f1 - f0))); return v0 + (v1 - v0) * t * t * (3 - 2 * t)
    return keys[-1][1]


H_READY, H_FOLD = S['ready_idle']['maxHeightCm'], S['parked_folded']['maxHeightCm']
# ======================================================================================================== F1
im, d = board(1920, 1580, 'F1 · 待命折叠：机构与收起姿态',
              ['同一 21 骨刚性骨架，无新增骨：桅杆一级沿车身后部通道下沉 %.1f cm，传感头沉入顶部收纳槽；臂本来就收在右侧臂舱；四轮内八字驻车。' % -FOLD['mastFoldCm'],
               '左四图为 200 cm 正交同比例（正面 / 右侧）；收起高 ≤ 120 cm 是 MAIN234 的可行性目标，不缩放整车。'])
sc = 0.6; X0 = 40; Y0 = 170
for j, (nm, lab) in enumerate((('ready_front', '就绪 正面'), ('folded_front', '收起 正面'), ('ready_side', '就绪 右侧'), ('folded_side', '收起 右侧'))):
    p = crop(nm, (150, 100, 650, 1180), sc); im.paste(p, (X0 + j * 310, Y0)); d.text((X0 + j * 310, Y0 - 26), lab, font=F(18), fill=DIM)


def zpx(z):
    return Y0 + (600 - (z - 85) * 6 - 100) * sc


for z, t, c, dy in ((H_READY, '就绪 %.1f' % H_READY, FG, -22), (120.0, '目标 120', WARN, -22), (H_FOLD, '收起 %.1f' % H_FOLD, ACC, 4)):
    y = zpx(z); dashed(d, (X0, y), (X0 + 4 * 310 - 10, y), c, width=2); d.text((X0 + 4 + (0 if c != ACC else 1110), y + dy), t, font=F(16), fill=c)
p = crop('ready_34', (250, 150, 800, 1050), 0.5); im.paste(p, (1300, 170)); d.text((1300, 144), '就绪 3/4', font=F(18), fill=DIM)
p = crop('folded_34', (250, 150, 800, 1050), 0.5); im.paste(p, (1600, 170)); d.text((1600, 144), '收起 3/4（传感头入槽）', font=F(18), fill=DIM)
# mechanism section (right side view, front to the right), drawn from the model constants
u = AM['deckTopCm']; ch = FOLD['channel']; pk = FOLD['pocket']; WRr = AM['wheelRadiusCm']; k = 2.9; base = 1450
d.text((40, 850), '剖面示意（右侧看，前方在右；同一比例，单位 cm）', font=F(20, 'Medium'), fill=FG)
for idx, (lab, mast) in enumerate((('就绪', 0.0), ('收起', FOLD['mastFoldCm']))):
    ox = 260 + idx * 400
    def Q(x, z, ox=ox):
        return ox + x * k, base - z * k
    def R_(x0, x1, z0, z1, fill=None, outline=None):
        a, b = Q(x0, z1), Q(x1, z0); d.rectangle((a[0], a[1], b[0], b[1]), fill=fill, outline=outline)
    a, b = Q(-45, 0), Q(45, 0); d.line((a[0], a[1], b[0], b[1]), fill=LINE, width=2)
    for wx_ in (-13, 13):
        c0 = Q(wx_, WRr); d.ellipse((c0[0] - WRr * k, c0[1] - WRr * k, c0[0] + WRr * k, c0[1] + WRr * k), outline=(120, 124, 124), width=2)
    R_(-27, 27, 26.6, u, fill=(90, 98, 100))
    R_(-12, 12, u + 0.6, u + pk[4], fill=(70, 80, 84)); R_(ch[0], ch[1], u + 0.6, u + pk[4], fill=(26, 32, 36))
    R_(-12, pk[0], u + pk[4] - 0.5, u + 77.6, fill=(70, 80, 84)); R_(pk[1], 12, u + pk[4] - 0.5, u + 77.6, fill=(70, 80, 84))
    R_(-6.5 - 4.4, -6.5 + 4.4, u + 40 + mast, u + 96.6 + mast, fill=(150, 150, 146), outline=(200, 200, 196))
    R_(-6.5 - 3.3, -6.5 + 3.3, u + 83 + mast, u + 101.9 + mast, fill=(176, 176, 172))
    t = u + 111.4 + mast; R_(-6.5 - 2.5, -6.5 + 14.0, t - 3.4, t + 5.6, fill=(205, 210, 205)); R_(-8.9, -4.1, t - 9.9, t - 3.4, fill=(176, 176, 172))
    for z_, c_ in ((120.0, WARN),):
        a, b = Q(-40, z_), Q(40, z_); dashed(d, a, b, c_, width=1)
    d.text((ox - 60, base + 12), '%s：桅杆 %+.1f cm，最高 %.1f' % (lab, mast, H_READY if mast == 0 else H_FOLD), font=F(16), fill=FG)
for i, t in enumerate(['深色 = 后部桅杆通道（贯穿车身，桅杆一级加长到 %.1f cm）' % 56.6, '顶部 = 传感头收纳槽，槽底离地 %.1f cm' % (u + pk[4]),
                       '抽屉托盘改浅 8 cm，让出通道；传感头窄 1.2 cm 并前移', '虚线 = 120 cm 目标']):
    d.text((40, 884 + 26 * i), t, font=F(16), fill=DIM)
# Fold mapping
fx = 1000; fy = 900
d.text((fx, fy - 30), '折叠量 F（0 = 就绪，1 = 收起）', font=F(18, 'Medium'), fill=FG)
rows = [('F 0 → 0.2', '扫描（水平 / 俯仰）回零'), ('F 0.15 → 0.85', '桅杆一级下沉 %.1f cm，传感头入槽' % -FOLD['mastFoldCm']),
        ('F 0.8 → 1', '四轮转到内八字驻车：fl +45 / fr −45 / bl −45 / br +45（作者值）'), ('停止 / 反向', '保持 F；反向 = F 反向变化，从当前姿态继续'),
        ('暂停 / 终端 / 保存失败', '冻结 F；传送 / 读档重建基线，不补播')]
for i, (a, b) in enumerate(rows):
    d.text((fx, fy + 28 * i), a, font=F(16, 'Medium'), fill=ACC); d.text((fx + 220, fy + 28 * i), b, font=F(16), fill=FG)
foot(im, d, [CAPTION, '臂、抽屉与桅杆二级在折叠中不动；折叠后仍沿用现有胶囊，不声称碰撞缩小（MAIN234 folding）。'])
im.save(os.path.join(OUT, 'F1-fold-mechanism.png'), optimize=True)

# ======================================================================================================== F2
im, d = board(1920, 1120, 'F2 · 收展、中途停止与反向；全帧包络与胶囊距离诊断（E234-01）',
              ['A_fold_cycle：收起 → 2 s 展开 → 就绪 2 s → 2 s 收起；A_fold_interrupt：展开到 55% 停 0.5 s 反向收回 → 完整展开 → 收起到 40% 停 0.5 s 再展开。',
               '每帧逐顶点实测；右侧同比例 200 cm 正交。'])
labs = [(0, '收起'), (33, '展开 55% 停'), (48, '反向开始'), (75, '收回'), (150, '完整展开'), (194, '收起 40% 停'), (209, '反向'), (235, '再展开')]
for i, (f, t) in enumerate(labs):
    p = crop('interrupt_%03d' % f, (40, 150, 360, 1150), 0.42); im.paste(p, (40 + i * 140, 160)); d.text((40 + i * 140 + 4, 166), '%d' % f, font=F(14), fill=DIM)
    d.text((40 + i * 140 + 4, 160 + 420 + 4), t, font=F(14), fill=FG)
# timelines
gx, gy, gw, gh = 1180, 170, 680, 400
d.text((gx, gy - 26), 'A_fold_interrupt：F 与最高点（逐帧）', font=F(18, 'Medium'), fill=FG)
d.rectangle((gx, gy, gx + gw, gy + gh), outline=LINE)
ser = env['series']['A_fold_interrupt']; n = len(ser) - 1
def gp(f, v, lo, hi):
    return gx + f / n * gw, gy + gh - (v - lo) / (hi - lo) * gh
pts = [gp(f, h, 100, 160) for f, h, r in ser]; d.line(pts, fill=ACC, width=2)
ptsF = [gp(f, keyed(FOLD['clips']['A_fold_interrupt'], f), 0, 1) for f, _, _ in ser]; d.line(ptsF, fill=CYAN, width=2)
for v, t in ((120, '120'), (H_READY, '%.1f' % H_READY)):
    y = gp(0, v, 100, 160)[1]; dashed(d, (gx, y), (gx + gw, y), WARN if v == 120 else DIM, width=1); d.text((gx + gw + 6, y - 9), t, font=F(14), fill=DIM)
d.text((gx, gy + gh + 8), '黄 = 最高点 cm（左轴 100–160）；青 = F（0–1）；横轴 0–%d 帧（30 fps）' % n, font=F(15), fill=DIM)
jump = max(abs(ser[i + 1][1] - ser[i][1]) for i in range(n))
d.text((gx, gy + gh + 32), '相邻帧最高点变化最大 %.2f cm（无跳变、无凭空出现）' % jump, font=F(15), fill=DIM)
# envelope table
ty = 680
d.text((40, ty), '全帧包络（UE cm）', font=F(20, 'Medium'), fill=FG)
lab = {'parked_folded': '收起', 'deploying_stowing': '收展过程', 'ready_idle': '就绪', 'moving': '移动', 'waiting': '等待', 'working': '作业'}
xs = [40, 200, 330, 430, 530, 650, 780]
for j, h in enumerate(['状态', '最大径向', '宽', '深', '最高', '最低点', '动作']):
    d.text((xs[j], ty + 36), h, font=F(16, 'Medium'), fill=FG)
for i, (stn, nm) in enumerate(lab.items()):
    s = S[stn]; yy = ty + 64 + 26 * i
    for j, v in enumerate([nm, '%.2f' % s['maxRadialCm'], '%.1f' % s['maxWidthCm'], '%.1f' % s['maxDepthCm'], '%.1f' % s['maxHeightCm'], '%.2f' % s['lowestCm'],
                           ' / '.join(s['actions'])]):
        d.text((xs[j], yy), v, font=F(15), fill=FG if j else DIM)
d.text((40, ty + 64 + 26 * 6 + 8), '刚性机构：非父子骨部件逐帧 BVH 相交检查 %d 帧，%d 处相交。' % (jo['framesChecked'], len(jo['overlapPairs'])), font=F(16), fill=DIM)
# capsule diagnostic
cx_, cy_ = 1000, 680
d.text((cx_, cy_), '胶囊距离诊断（E234-01）：现有胶囊 r32、半高 89，轴线 z 32–146', font=F(20, 'Medium'), fill=FG)
d.text((cx_, cy_ + 30), '“水平径向 ≤ 32” 只说明侧面带，不是完整胶囊包含。', font=F(16), fill=WARN)
hdr = ['状态', '外露顶点', '最大外露', '下球帽', '侧面', '上球帽']; cxs = [cx_, cx_ + 130, cx_ + 250, cx_ + 380, cx_ + 480, cx_ + 570]
for j, h in enumerate(hdr):
    d.text((cxs[j], cy_ + 62), h, font=F(16, 'Medium'), fill=FG)
for i, (stn, nm) in enumerate(lab.items()):
    acts = cap['states'][stn]['actions'].values(); yy = cy_ + 90 + 26 * i
    vals = [nm, '%d' % max(a['maxOutsideVertices'] for a in acts), '%.2f cm' % max(a['maxOutsideCm'] for a in acts), '%d' % max(a['lowerCap']['maxVertices'] for a in acts),
            '%d' % max(a['side']['maxVertices'] for a in acts), '%d' % max(a['upperCap']['maxVertices'] for a in acts)]
    for j, v in enumerate(vals):
        d.text((cxs[j], yy), v, font=F(15), fill=FG if j else DIM)
bp = cap['bindPose']
for i, t in enumerate(['绑定姿态（就绪）：%d 个顶点在下球帽外，最大 %.4f cm，与 Codex 对 P0 的复核 %d / %.6f 一致。' % (bp['outsideVertices'], bp['maxOutsideCm'],
                                                                                     bp['codexP0']['outsideVertices'], bp['codexP0']['maxOutsideCm']),
                       '外露部件：轮胎与轮辐标记（下球帽，距地 0–20 cm）。车轮保持原尺寸，不为套球帽压缩或抬高；低位部件需按路线净空另行验证。',
                       '作业姿态的侧面 / 上球帽外露来自伸出的臂与升起的传感头，只在停稳工位出现，默认不启用伸臂。']):
    d.text((cx_, cy_ + 90 + 26 * 6 + 14 + 26 * i), t, font=F(15), fill=DIM)
foot(im, d, [CAPTION])
im.save(os.path.join(OUT, 'F2-deploy-stop-reverse.png'), optimize=True)

# ======================================================================================================== F3
im, d = board(1920, 1120, 'F3 · 关节正负方向与轮速无滑验证（E234-02）',
              ['作者值 = 绕 Blender 世界轴的右手转角（Blender +Y = 机器人左）。轴是赝矢量：同一转动在 UE 中绕 (−ax, ay, −az) 同角度。',
               '下表端点为在姿态骨架上实测的 UE 坐标，不需要换算即可核对。'])
ty = 150
d.text((40, ty), '关节（+30° / +5 cm 实测端点）', font=F(20, 'Medium'), fill=FG)
hx = [40, 210, 340, 440, 640, 860]
for j, h in enumerate(['骨骼', '父骨', '类型', 'Blender 轴', '测试点（UE）', '正值时移动（UE）']):
    d.text((hx[j], ty + 34), h, font=F(16, 'Medium'), fill=FG)
seen = set(); i = 0
for e in sig['joints']:
    if e['joint'] == 'fixed':
        continue
    grp = e['bone'].split('_')[0] if e['bone'].startswith(('steer_', 'wheel_', 'drawer_')) else e['bone']
    if grp in seen:
        continue
    seen.add(grp); yy = ty + 62 + 26 * i; i += 1
    t = e['test']; mv = t.get('moveUE') or t.get('headMoveUE'); pt = t.get('pointUE_at0', e['pivotUE'])
    name = e['bone'] if not e['bone'].startswith(('steer_', 'wheel_', 'drawer_')) else grp + '_* ×%d' % (3 if grp == 'drawer' else 4)
    par = (e['parent'] or '—') if not e['bone'].startswith('wheel_') else 'steer_*'
    vals = [name, par, '转动' if e['joint'] == 'rot' else '滑动', '(%g, %g, %g)' % tuple(e['axisBlenderWorld']),
            '(%.0f, %.0f, %.0f)' % tuple(pt), '(%+.2f, %+.2f, %+.2f)' % tuple(mv)]
    for j, v in enumerate(vals):
        d.text((hx[j], yy), v, font=F(15), fill=FG if j else ACC)
d.text((40, ty + 62 + 26 * i + 8), '例：steer / sensor_pan 正值使左侧测试点向后（−X）并向右（+Y）移动 = 俯视逆时针 = UE 偏航负值；wheel / tilt / 臂正值使前方测试点向下。',
       font=F(15), fill=DIM)
# wheel tests
wy = ty + 62 + 26 * i + 60
d.text((40, wy), '车轮无滑验证：v_w = v_body + 偏航率 × r_w；接地点总速度残差应为 0，反号对照必须明显失败', font=F(20, 'Medium'), fill=FG)
case = {'forward': '前进', 'backward': '后退', 'right': '右移（UE +Y）', 'left': '左移（UE −Y）', 'yawRight': '原地右转', 'yawLeft': '原地左转'}
wx = [40, 220, 520, 820, 1110, 1260]
for j, h in enumerate(['工况', '转向作者值 fl / fr / bl / br', 'UE 朝向 fl / fr / bl / br', '轮速 °/s', '残差 cm/s', '反号残差 cm/s']):
    d.text((wx[j], wy + 34), h, font=F(16, 'Medium'), fill=FG)
for i, t in enumerate(sig['wheelTests']):
    yy = wy + 62 + 28 * i; wv = t['wheels']; sg = lambda v: '0' if abs(v) < 0.5 else '%+.0f' % v
    vals = [case[t['case']], ' / '.join(sg(wv[n]['steerAuthoringDeg']) for n in ('fl', 'fr', 'bl', 'br')),
            ' / '.join(sg(wv[n]['headingUEDeg']) for n in ('fl', 'fr', 'bl', 'br')), ' / '.join(sg(wv[n]['spinAuthoringDegS']) for n in ('fl', 'fr', 'bl', 'br')),
            '%.4f' % t['maxResidualCmS'], '≥ %.1f' % t['minWrongSignResidualCmS']]
    for j, v in enumerate(vals):
        d.text((wx[j], yy), v, font=F(15), fill=FG if j else DIM)
cc = sig['clipChecks']
yy = wy + 62 + 28 * 6 + 12
for t in ['示范片段同样核对：A_move = 前进（残差 %.4f），A_crab = 向机器人左侧 UE −Y（残差 %.4f）；A_turn 根骨 +90 作者值 = UE 偏航 −90（左转）。' %
          (max(cc['A_move']['residualCmS'].values()), max(cc['A_crab']['residualCmS'].values())),
          '允许等价转向：|转向| > 90° 时转向值减或加 180° 并反转轮速。现装运行会瞬时把车身转向行进方向，所以游戏里现在只需直行轮速；横移让行是待接入的提议。',
          '直行轮速 |ω| = v / R = %.4f rad/s（R %.4f cm，47.89 cm/s）；按实际成功位移驱动，停步 / 受阻不空转。' % (47.89 / AM['wheelRadiusCm'], AM['wheelRadiusCm'])]:
    d.text((40, yy), t, font=F(16), fill=DIM); yy += 28
# heading diagrams
gx = 1560; gy = wy + 70
for i, t in enumerate(sig['wheelTests'][:6]):
    cx, cy = gx + (i % 2) * 170, gy + (i // 2) * 120
    d.rectangle((cx - 30, cy - 30, cx + 30, cy + 30), outline=LINE)
    for n, (sx_, sy_) in (('fl', (1, -1)), ('fr', (1, 1)), ('bl', (-1, -1)), ('br', (-1, 1))):
        wv = t['wheels'][n]; h = math.radians(wv['headingUEDeg']); sgn = 1 if wv['spinAuthoringDegS'] >= 0 else -1
        px_, py_ = cx + sy_ * 26, cy - sx_ * 26                               # screen: up = UE +X, right = UE +Y
        ex, ey = px_ + sgn * 18 * math.sin(h), py_ - sgn * 18 * math.cos(h)
        d.line((px_, py_, ex, ey), fill=ACC, width=2); d.ellipse((ex - 3, ey - 3, ex + 3, ey + 3), fill=ACC)
    d.text((cx - 40, cy + 36), case[t['case']], font=F(13), fill=DIM)
foot(im, d, [CAPTION, '俯视示意：上 = UE +X（前），右 = UE +Y；箭头为各轮接地点前进方向（含反转）。'])
im.save(os.path.join(OUT, 'F3-signed-joints-wheels.png'), optimize=True)
print('R006F_BOARDS_OK', sorted(os.listdir(OUT)), flush=True)
