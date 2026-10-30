# ART-GP-006-ROBOT P0 (Claude): four CPU boards from the Cycles CPU renders (r006_render.py), the per-frame positions (r006_measure.py npz)
# and the reports. R1 three duty / structure proposals and the recommendation, R2 recommended greybox A (views, material zones, mechanism
# map), R3 real cabin scale (interior opening, engineering / pump station), R4 move / turn / yield / work deploy and the three-state
# envelope. Envelope numbers are read from the reports; cabin facts are the measured / collision values named in the README.
# Usage: python r006_boards.py <work dir> <out previews dir> <游戏 root>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

WORK, OUT, ROOT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
FD = os.path.join(ROOT, 'Starship-Interior/artifacts/freight-art-v132/staging/fonts/HarmonyOS_Sans_SC')
R = os.path.join(WORK, 'renders')
env = json.load(open(os.path.join(WORK, 'reports', 'envelope.json'), encoding='utf-8'))
joints = json.load(open(os.path.join(WORK, 'reports', 'joints.json'), encoding='utf-8'))
META = json.load(open(os.path.join(WORK, 'parts.json'), encoding='utf-8'))
NPZ = np.load(os.path.join(WORK, 'frames.npz'))
BG, FG, DIM, ACC, WARN, CYAN = (16, 22, 26), (232, 238, 236), (160, 176, 176), (224, 170, 60), (230, 120, 90), (120, 200, 220)
LINE = (70, 80, 84)
CAPTION = 'CPU 合成设计图（Cycles CPU / 程序绘制，非实机验收）'
ZRGB = {0: (107, 120, 117), 1: (158, 158, 153), 2: (40, 40, 40), 3: (199, 140, 31), 4: (13, 31, 36)}
O = {k: env['objects']['SK_Robot%s_Greybox' % k] for k in 'ABC'}
S = {k: O[k]['states'] for k in 'ABC'}
REF = env['references']; AM = META['A']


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


def dashed(d, p0, p1, fill, width=2, dash=12):
    (x0, y0), (x1, y1) = p0, p1; L = math.hypot(x1 - x0, y1 - y0); n = max(1, int(L / dash))
    for i in range(0, n, 2):
        a, b = i / n, min(1.0, (i + 1) / n)
        d.line((x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b), fill=fill, width=width)


def dcircle(d, cx, cy, r, fill, width=2, n=72, dash=True):
    pts = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    for i in range(n):
        if not dash or i % 2 == 0:
            d.line((*pts[i], *pts[i + 1]), fill=fill, width=width)


def plan(d, key, ob, cx, cy, sc):
    """Top view of a posed frame (UE: up = forward +X, right = right +Y), faces painted by zone, low to high."""
    P = NPZ[key]; idx = NPZ[ob + '|faceidx']; ln = NPZ[ob + '|facelen']; zn = NPZ[ob + '|zone']
    faces, k = [], 0
    for n in ln:
        faces.append(idx[k:k + n]); k += n
    order = sorted(range(len(faces)), key=lambda i: P[faces[i], 2].max())
    zmax = float(P[:, 2].max())
    for i in order:
        f = faces[i]; z = float(P[f, 2].mean()); sh = 0.55 + 0.45 * z / zmax
        col = tuple(int(c * sh) for c in ZRGB[int(zn[i])])
        d.polygon([(cx - P[v, 1] * sc, cy - P[v, 0] * sc) for v in f], fill=col)


def fmt(s):
    return '径向 %.1f · 宽 %.1f · 深 %.1f · 高 %.1f' % (s['maxRadialCm'], s['maxWidthCm'], s['maxDepthCm'], s['maxHeightCm'])


AISLE, CAP = REF['narrowestAisleCm'], REF['playerCapsuleRadiusCm']
# ======================================================================================================== R1
im, d = board(1920, 1600, 'R1 · 维修作业机器人 · 三种职责结构方案',
              ['职责：巡检设备、携带少量备件、到岗维修、停下等待、避让玩家。三案同一相机、同一比例；左图收纳 / 移动，右图作业。',
               '轮机员现有路线（代码与碰撞实测）：单层平甲板，内部开口 180 cm / 门额 250 cm，最窄过道 274 cm，只有 3–4 cm 的视觉压条；舷梯 34° 只供玩家使用。'])
cols = [('A', 'A · 轮式巡检柱（推荐）', ('A_34', 'A_34_work'), ('收纳', '作业'),
         ['四轮独立转向 + 驱动：原地转、侧移让行，不搓地', '三层备件抽屉在车身内；伸缩桅杆作业时升高 %.1f cm' % sum(AM['mastTravelCm']),
          '三关节维修臂收在右侧臂舱，作业时伸出']),
        ('B', 'B · 履带摆臂车', ('B_34_stow', 'B_34_work'), ('收纳', '作业'),
         ['两条主履带 + 前摆臂：越压条、可攀台阶', '车台上两只备件箱，容量最大', '折叠吊臂末端是传感 / 工具头']),
        ('C', 'C · 六足架', ('C_34_gait', 'C_34_work'), ('移动', '作业'),
         ['六条三关节腿，三角步态：跨越一切压条与台阶', '腹下吊篮装备件', '前部传感转台 + 短臂；站立宽度最大'])]
x0 = 40
for k, label, shots, caps, notes in cols:
    d.text((x0, 150), label, font=F(26, 'Medium'), fill=ACC if k == 'A' else FG)
    for j, (sh, cp) in enumerate(zip(shots, caps)):
        p = crop(sh, (250, 160, 750, 1060), 0.58); im.paste(p, (x0 + j * 300, 196))
        d.text((x0 + j * 300 + 8, 204), cp, font=F(16), fill=DIM)
    y = 196 + 522 + 12
    st = S[k]
    d.text((x0, y), '收纳 ' + fmt(st['stowed']), font=F(16), fill=FG); y += 24
    d.text((x0, y), ('移动* ' if k == 'B' else '移动 ') + fmt(st['moving']), font=F(16), fill=FG); y += 24
    d.text((x0, y), '作业 ' + fmt(st['working']), font=F(16), fill=FG); y += 30
    for t in notes:
        d.text((x0, y), '· ' + t, font=F(17), fill=DIM); y += 26
    x0 += 620
# duty-fit table
ty = 1020; cx = [40, 310, 850, 1370]
rB_flat = S['B']['moving']['actions']['B_move']['maxRadialCm']                # flat travel (the climb pose swings the flippers forward)
rows = [('沿用现有 r32 胶囊', '移动径向 %.1f ≤ 32：不改碰撞' % S['A']['moving']['maxRadialCm'], '平地径向 %.1f > 32：需要新碰撞' % rB_flat,
         '径向 %.1f > 32：需要新碰撞' % S['C']['moving']['maxRadialCm']),
        ('最窄过道 274 并排玩家', '余 %.0f cm（宽 %.1f + 胶囊 64）' % (AISLE - S['A']['moving']['maxWidthCm'] - 2 * CAP, S['A']['moving']['maxWidthCm']),
         '余 %.0f cm（宽 %.1f）' % (AISLE - S['B']['moving']['maxWidthCm'] - 2 * CAP, S['B']['moving']['maxWidthCm']),
         '余 %.0f cm（宽 %.1f）' % (AISLE - S['C']['moving']['maxWidthCm'] - 2 * CAP, S['C']['moving']['maxWidthCm'])),
        ('3–4 cm 视觉压条', '四驱，h/R = %.2f；估算可越，需实测' % (REF['decoPlateMaxCm'] / AM['wheelRadiusCm']), '履带 / 摆臂直接越过', '抬脚 8 cm 跨过'),
        ('原地转弯 / 让行侧移', '轮子转到切向 / 90°，扫掠 %.1f' % S['A']['moving']['maxRadialCm'], '差速搓地转，扫掠 %.1f；侧移要先转向' % rB_flat,
         '迈步转向，扫掠 %.1f；慢' % S['C']['moving']['maxRadialCm']),
        ('巡检视高 / 维修可达', '最高 %.0f（作业）；臂可达阀门高度' % S['A']['working']['maxHeightCm'], '最高 %.0f；高处屏幕需仰视' % S['B']['working']['maxHeightCm'],
         '最高 %.0f；够不到 120 cm 以上' % S['C']['working']['maxHeightCm']),
        ('舷梯 34°（仅玩家）', '不能上，现路线也不用', '摆臂可攀：远期备选', '可攀：远期'),
        ('噪声与甲板磨损', '低：滚动、不搓地', '履带搓地，磨防滑嵌条', '落足声'),
        ('绑定与动画成本', '低：%d 骨，轮速 / 转向 / 伸缩 / 三关节臂' % O['A']['bones'], '中：摆臂、吊臂', '高：%d 骨，18 个腿关节 + 足底锁定' % O['C']['bones'])]
d.text((40, ty - 40), '职责适配对比', font=F(22, 'Medium'), fill=FG)
for j, h in enumerate(('', 'A 轮式巡检柱', 'B 履带摆臂车', 'C 六足架')):
    d.text((cx[j], ty), h, font=F(17, 'Medium'), fill=ACC if j == 1 else FG)
d.line((40, ty + 28, 1880, ty + 28), fill=LINE, width=1)
for i, r in enumerate(rows):
    yy = ty + 38 + 30 * i
    for j, t in enumerate(r):
        d.text((cx[j], yy), t, font=F(16), fill=DIM if j == 0 else FG)
rec_y = ty + 38 + 30 * len(rows) + 18
d.text((40, rec_y), '推荐 A 的理由', font=F(22, 'Medium'), fill=ACC)
rec = ['路线是单层平甲板，碰撞层没有门槛；舷梯只给玩家用，B / C 的攀爬能力在现路线用不上，却要付出更宽车身、新碰撞、搓地或落足声和更高的动画成本。',
       'A 的移动径向不超过现有 r32 胶囊，能直接沿用现有碰撞和 40 cm 网格规划；四轮转到 90° 即可完成现有 ±80 cm 的让行侧移，车身朝向不变。',
       '桅杆把传感头抬到屏幕高度附近，维修臂够到泵组阀门高度；备件在抽屉里，不外挂。若以后要下舷梯或去机库，B 是远期备选。']
for i, t in enumerate(rec):
    d.text((40, rec_y + 36 + 27 * i), t, font=F(17), fill=FG)
foot(im, d, [CAPTION, '三案都是原创脚本网格；都不是人形，没有拟人脸、武装或悬浮 / 磁吸 / 飞行。数值来自 reports/envelope.json；* B 移动含摆臂前伸的攀台阶姿态。'])
im.save(os.path.join(OUT, 'R1-three-structures.png'), optimize=True)

# ======================================================================================================== R2
im, d = board(1920, 1680, 'R2 · 推荐方案 A · 可编辑活动灰模',
              'Robot_source.blend：SK_RobotA_Greybox 刚性绑定在自带机构骨架上（每个部件 100% 跟随一根骨）；收纳姿态 + 5 段示范动作（前进 / 横移 / 原地转 / 等待 / 作业）。正 / 背 / 侧为收纳 200 cm 正交')
for j, (sh, cp) in enumerate((('A_front', '正面'), ('A_back', '背面'), ('A_side', '右侧（臂舱）'))):
    p = crop(sh, (150, 100, 650, 1180), 0.6); im.paste(p, (40 + j * 320, 160)); d.text((40 + j * 320, 136), cp, font=F(18), fill=DIM)
p = crop('A_34_work', (180, 120, 820, 1100), 0.66); im.paste(p, (1020, 160)); d.text((1020, 136), '作业：桅杆升起、抽屉推出、臂伸向面板（不接触）', font=F(18), fill=DIM)
y2 = 160 + 648 + 40
d.text((40, y2), '材质分区（P0 只用分区色，不烘焙贴图）', font=F(22, 'Medium'), fill=FG)
zones = [(0, '涂装钢板', '车身、甲板、抽屉面、桅杆座：哑光工业涂层，边角磨损'), (1, '裸金属', '轮毂、转向叉、桅杆管、臂关节、工具头：拉丝钢'),
         (2, '橡胶', '轮胎、防撞垫、腰部护带、把手、夹爪垫'), (3, '识别色', '抽屉拉手、甲板色带、桅杆色环、状态灯座：克制的工程黄'),
         (4, '传感玻璃', '热像镜头、测距镜头、灯缝、状态窗：深色不透明')]
for i, (z, nm, ds) in enumerate(zones):
    yy = y2 + 46 + 38 * i
    d.rectangle((40, yy, 76, yy + 26), fill=ZRGB[z], outline=(90, 100, 100)); d.text((92, yy), nm, font=F(19, 'Medium'), fill=FG); d.text((210, yy + 2), ds, font=F(17), fill=DIM)
d.text((40, y2 + 46 + 38 * 5 + 10), '正式阶段：≤2 个不透明单面材质槽 + 一套 ≤2K BaseColor（sRGB）/ DirectX Normal / ORM（线性）', font=F(17), fill=DIM)
p = crop('A_bones', (300, 220, 700, 980), 0.44); im.paste(p, (40, y2 + 304))
d.text((40, y2 + 276), '机构分组（同色同组）', font=F(18), fill=DIM)
legend = [((149, 153, 160), '甲板 / 底盘'), ((242, 153, 51), '转向 ×4'), ((64, 64, 71), '车轮 ×4'), ((89, 153, 217), '车身'), ((140, 217, 115), '抽屉 ×3'),
          ((191, 115, 217), '桅杆 1 / 2'), ((242, 242, 242), '传感：水平 / 俯仰'), ((230, 89, 89), '维修臂：上臂 / 前臂 / 工具头')]
for i, (c, t) in enumerate(legend):
    yy = y2 + 310 + 30 * i
    d.rectangle((240, yy, 262, yy + 20), fill=c); d.text((272, yy - 1), t, font=F(16), fill=FG)
# joint table
tx = 1020; ty = y2
d.text((tx, ty), '骨骼与关节（%d 骨，UE 坐标，示范动作行程）' % O['A']['bones'], font=F(22, 'Medium'), fill=FG)
NAMES = {'root': '根（地面支撑中心）', 'chassis': '底盘 / 甲板', 'trunk': '车身', 'mast_1': '桅杆一级', 'mast_2': '桅杆二级', 'sensor_pan': '传感水平',
         'sensor_tilt': '传感俯仰', 'arm_upper': '上臂', 'arm_fore': '前臂', 'arm_tool': '工具头'}
rows = []
RIGA = META['rigs']['SK_RobotA_Greybox']
for b in RIGA:
    n = b['bone']; grp = None
    for pre, lab_g in (('steer_', '转向 ×4（fl/fr/bl/br）'), ('wheel_', '车轮 ×4'), ('drawer_', '抽屉 ×3')):
        if n.startswith(pre):
            grp = (pre, lab_g)
    if grp and not n.endswith(('_fl', '_1')):
        continue
    lab = grp[1] if grp else NAMES.get(n, n)
    rg = b['demoRange']
    if grp:                                                              # range over the whole group
        rgs_ = [x['demoRange'] for x in RIGA if x['bone'].startswith(grp[0]) and x['demoRange']]
        rg = [min(r[0] for r in rgs_), max(r[1] for r in rgs_)] if rgs_ else None
    j = b['joint']; ax = b['axisUE']
    axs = '—' if not ax else ('Z' if abs(ax[2]) > 0.9 else 'X' if abs(ax[0]) > 0.9 else 'Y')
    kind = {'rot': '转动', 'slide': '滑动', 'fixed': '固定'}[j]
    rgs = '—' if not rg else ('%.0f…%.0f°' % (rg[0] + 0.0, rg[1] + 0.0) if b['unit'] == 'deg' else '%.1f…%.1f cm' % tuple(rg))
    rgs = rgs.replace('-0…', '0…').replace('…-0°', '…0°')
    if n == 'wheel_fl':
        rgs = '连续（ω = v / R）'
    rows.append((lab, (grp[0] + '*') if grp else n, kind + ' ' + axs, rgs))
for i, (lab, n, kd, rg) in enumerate(rows):
    yy = ty + 46 + 30 * i
    d.text((tx, yy), lab, font=F(17), fill=FG); d.text((tx + 250, yy), n, font=F(16), fill=DIM); d.text((tx + 450, yy), kd, font=F(16), fill=FG); d.text((tx + 580, yy), rg, font=F(16), fill=DIM)
yy = ty + 46 + 30 * len(rows) + 12
for t in ['轮半径 %.2f cm：47.89 cm/s 时一圈正好 %.1f s，移动循环无缝。' % (AM['wheelRadiusCm'], AM['wheelRevolutionS']),
          '%d 个部件 · %d 三角面 · 2 个材质槽；关节护套只在父子骨之间重叠。' % (O['A']['parts'], O['A']['triangles'])]:
    d.text((tx, yy), t, font=F(16), fill=DIM); yy += 26
foot(im, d, [CAPTION, '灰模不含 UV / 贴图 / LOD；颜色是分区标记。骨骼名、轴与行程是候选，P0 确认后由 Codex 冻结运行接口。'])
im.save(os.path.join(OUT, 'R2-greybox-A.png'), optimize=True)

# ======================================================================================================== R3
im, d = board(1920, 1400, 'R3 · 舱内实际尺度',
              ['左：内部开口（宽 180 cm、门额 250 cm）正交 300 cm，左为现有人形 r3，右为方案 A 收纳；右：轮机 / 泵组工位侧视，A 作业姿态。',
               '尺寸取自代码与碰撞数据（README 列出处）；只是同尺度对照，没有在 Unreal 里摆放，也没有做净空扫掠。'])
s = 0.62; ox1, oy1 = 40, 150; ox2 = 40 + int(1300 * s) + 30
im.paste(crop('cabin_front', (0, 0, 1300, 1300), s), (ox1, oy1)); im.paste(crop('station_side', (0, 0, 1300, 1300), s), (ox2, oy1))
pc = 1300 / 300.0


def P1(y_bl, z):
    return ox1 + (650 + y_bl * pc) * s, oy1 + (650 - (z - 140) * pc) * s


def P2(x, z):
    return ox2 + (650 + (x - 20) * pc) * s, oy1 + (650 - (z - 130) * pc) * s


ax, ay = P1(48, 0)
cr = CAP * pc * s; ctop = P1(48, REF['playerCapsuleTopCm'])[1]; cbot = P1(48, 2)[1]
d.rounded_rectangle((ax - cr, ctop, ax + cr, cbot), radius=cr, outline=CYAN, width=2)
hA = S['A']['stowed']['maxHeightCm']; yh = P1(48, hA)[1]
for i, (t, c) in enumerate((('玩家 / 轮机员胶囊 r32 · 高 180', CYAN), ('A 收纳高 %.1f（黄线）' % hA, ACC))):
    d.text((ax - d.textlength(t, font=F(15)) / 2, ctop - 50 + 24 * i), t, font=F(15), fill=c)
d.line((ax - cr + 6, yh, ax - 30, yh), fill=ACC, width=2)
d.text((P1(-88, 250)[0] + 6, P1(0, 250)[1] + 6), '门额 250 · 开口净宽 180', font=F(15), fill=FG)
for z, t, c in ((REF['maintenanceLintelVisualCm'], '维修舱视觉门楣 240', WARN), (REF['pipeClampsOverStationsCm'], '工位上方管卡 229.3', WARN),
                (REF['playerCapsuleTopCm'], '胶囊顶 180', CYAN)):
    yy = P2(0, z)[1]; dashed(d, (ox2, yy), (ox2 + 1300 * s, yy), c, width=2); d.text((ox2 + 8, yy - 22), t, font=F(15), fill=c)
hw = S['A']['working']['maxHeightCm']; yw = P2(0, hw)[1]
d.line((P2(-30, 0)[0], yw, P2(-8, 0)[0], yw), fill=ACC, width=2); d.text((P2(-62, 0)[0] - 40, yw - 22), 'A 作业高 %.1f' % hw, font=F(15), fill=ACC)
gy = P2(0, 0)[1] + 14
for x, t in ((52.5, '泵组面 52.5'), (72.6, '屏幕 72.6')):
    d.line((P2(0, 0)[0], gy, P2(x, 0)[0], gy), fill=FG, width=1); d.line((P2(x, 0)[0], gy - 6, P2(x, 0)[0], gy + 6), fill=FG, width=1)
    tx_ = P2(x, 0)[0] - d.textlength(t, font=F(14)) - 4 if x < 60 else P2(x, 0)[0] + 6
    d.text((tx_, gy + 6), t, font=F(14), fill=FG)
d.line((P2(0, 0)[0], gy - 8, P2(0, 0)[0], gy + 8), fill=FG, width=1); d.text((P2(0, 0)[0] - 36, gy + 6), '站位', font=F(14), fill=FG)
sx_, sy_ = P2(73.3, 186.9); d.text((sx_ + 16, sy_ - 8), '状态屏中心 186.9', font=F(15), fill=FG)
tx = 40; ty = oy1 + int(1300 * s) + 30
col1 = ['路线与尺寸（代码 / 碰撞实测）',
        '单层甲板：碰撞地面 Z −1，轮机员脚底实测恒为 1.0 cm；路线上没有台阶、坡道或碰撞门槛。',
        '内部开口净宽 180、门额 250；登船门 178 / 267.5；最窄过道 274（货舱）；碰撞顶 290。',
        '视觉压条 3–4 cm：隔舱门口 35 cm 深压板、两条纵向地面条、检修盖板（只有视觉网格，没有碰撞）。',
        '工位：泵组碰撞面距站位 52.5；状态屏距 72.6、中心高 186.9；阀门 124–148、电机 81.5–144.5。']
col2 = ['三态包络（方案 A）',
        '收纳 ' + fmt(S['A']['stowed']), '移动 ' + fmt(S['A']['moving']), '作业 ' + fmt(S['A']['working']),
        '移动 / 收纳径向 ≤ 32：在现有轮机员胶囊之内；作业时停在工位，桅杆和臂才伸出。']
for i, t in enumerate(col1):
    d.text((tx, ty + 30 * i), t, font=F(20 if i == 0 else 17, 'Medium' if i == 0 else 'Regular'), fill=FG if i == 0 else DIM)
for i, t in enumerate(col2):
    d.text((tx + 1000, ty + 30 * i), t, font=F(20 if i == 0 else 17, 'Medium' if i == 0 else 'Regular'), fill=FG if i == 0 else DIM)
uy = ty + 30 * 5 + 16
d.text((tx, uy), '未知安装空间（P0 未核，不声称通过）', font=F(20, 'Medium'), fill=WARN)
for i, t in enumerate(['视觉压条的倒角、材质与摩擦系数：越压条只是几何估算；', '货舱置物架在各升级状态下是否都存在；门扇开合时的实时扫掠（规划时忽略门扇）；',
                       '维修接触点从未测量（本阶段也不做接触动作）；碰撞、避让和门禁仍由 Codex 负责。']):
    d.text((tx, uy + 32 + 27 * i), t, font=F(17), fill=DIM)
foot(im, d, [CAPTION])
im.save(os.path.join(OUT, 'R3-cabin-scale.png'), optimize=True)

# ======================================================================================================== R4
im, d = board(1920, 1640, 'R4 · 移动 / 转弯 / 让行 / 作业展开',
              '方案 A 俯视为 UE 坐标：上 = 前（+X），右 = 右（+Y）；实线圈为移动扫掠半径，虚线圈为现有轮机员胶囊 r32。原地动作，无 root motion（转弯示意除外）。')
sc = 4.4; panels = [('A_move|0', '前进：四轮朝前，1.6 s 一圈'), ('A_crab|12', '横移让行：四轮转 90°，车身朝向不变'), ('A_turn|32', '原地转：四轮转到切向，绕支撑中心')]
rA = S['A']['moving']['maxRadialCm']
for i, (key, t) in enumerate(panels):
    cx, cy = 40 + 170 + i * 380, 150 + 200
    an, fr = key.split('|')
    plan(d, 'SK_RobotA_Greybox|%s|%s' % (an, fr), 'SK_RobotA_Greybox', cx, cy, sc)
    dcircle(d, cx, cy, rA * sc, WARN, dash=False); dcircle(d, cx, cy, CAP * sc, CYAN)
    d.line((cx - 4, cy, cx + 4, cy), fill=FG); d.line((cx, cy - 4, cx, cy + 4), fill=FG)
    d.text((cx - 170, cy + 160), t, font=F(16), fill=FG)
d.text((40, 560), '扫掠半径 %.1f cm（实线）≤ 胶囊 32（虚线）；支撑面为 %.0f × %.0f cm 正方形，四轮接地点距中心 %.1f cm。' %
       (rA, O['A']['drive']['supportSquareSideCm'], O['A']['drive']['supportSquareSideCm'], O['A']['drive']['contactRadiusCm']), font=F(16), fill=DIM)
# threshold schematic
bx, by = 1200, 330; k = 5.0; wr = AM['wheelRadiusCm']; hp = REF['decoPlateMaxCm']
d.text((bx, 150), '越过视觉压条（几何估算，同一比例）', font=F(20, 'Medium'), fill=FG)
d.line((bx, by, bx + 660, by), fill=LINE, width=2)
px = bx + 420; d.rectangle((px, by - hp * k, px + 35 * k, by), fill=(90, 100, 104))
fx = px - math.sqrt(wr ** 2 - (wr - hp) ** 2) * k                           # front wheel touching the plate edge
wb = 2 * abs(AM['steerAxesCm'][0][0])
for xw in (fx, fx - wb * k):
    d.ellipse((xw - wr * k, by - 2 * wr * k, xw + wr * k, by), outline=FG, width=2); d.line((xw - 3, by - wr * k, xw + 3, by - wr * k), fill=FG)
d.line((fx, by - wr * k, px, by - hp * k), fill=ACC, width=2)
d.text((px + 6, by - hp * k - 24), '压条 %.0f cm（35 cm 深）' % hp, font=F(15), fill=WARN)
d.text((fx - wb * k - wr * k, by - 2 * wr * k - 24), '轴距 %.0f cm · 轮 R %.1f cm' % (wb, wr), font=F(15), fill=FG)
d.text((bx, by + 14), 'h / R = %.2f；四轮都驱动，后轮推前轮上台（黄线为前轮接触点）。' % (hp / wr), font=F(16), fill=DIM)
d.text((bx, by + 40), '这些压条没有碰撞，现运行仍是平地移动；倒角与摩擦未知，需实测。', font=F(16), fill=DIM)
# yield schematic (top view, narrowest aisle)
yx, yy0 = 1200, 430; kk = 0.95
d.text((yx, yy0), '让行：最窄过道 274 cm（俯视）', font=F(20, 'Medium'), fill=FG)
top = yy0 + 40; w = AISLE * kk; mid = top + w / 2
d.line((yx, top, yx + 660, top), fill=FG, width=2); d.line((yx, top + w, yx + 660, top + w), fill=FG, width=2)
r0 = (yx + 300, mid); r1 = (yx + 300, mid - 80 * kk)
dcircle(d, r0[0], r0[1], rA * kk, WARN, width=2); dcircle(d, r1[0], r1[1], rA * kk, WARN, width=2, dash=False)
d.line((r0[0], r0[1], r1[0], r1[1] + 8), fill=ACC, width=2); d.polygon([(r1[0] - 6, r1[1] + 12), (r1[0] + 6, r1[1] + 12), (r1[0], r1[1])], fill=ACC)
pl = (yx + 470, mid + 40 * kk)
dcircle(d, pl[0], pl[1], CAP * kk, CYAN, width=2, dash=False)
d.line((pl[0] + 60, pl[1], pl[0] - 60, pl[1]), fill=CYAN, width=1)
d.text((pl[0] + CAP * kk + 8, pl[1] - 10), '玩家', font=F(15), fill=CYAN); d.text((r1[0] + rA * kk + 8, r1[1] - 10), 'A 横移 80 cm（车身不转）', font=F(15), fill=ACC)
d.text((r1[0] + rA * kk + 8, r1[1] + 12), '离墙余 %.0f cm' % (AISLE / 2 - 80 - rA), font=F(15), fill=DIM)
d.text((yx, top + w + 10), '现有规则：玩家进入 150 cm 内，每 0.75 s 向 ±80 cm 的远离点挪一步。', font=F(15), fill=DIM)
# work deploy sequence
wy = 800
d.text((40, wy), '作业展开（7 s：0–2 s 桅杆升起、抽屉推出、臂展开；2.3–5 s 保持，工具头 ±1.5 cm 进退，不接触；5–7 s 收回）', font=F(20, 'Medium'), fill=FG)
for i, (f, t) in enumerate(((0, '0 s 收纳'), (20, '0.7 s'), (40, '1.3 s'), (60, '2.0 s'), (110, '3.7 s 作业'), (180, '6.0 s 收回中'))):
    p = crop('A_work_%03d' % f, (0, 40, 460, 760), 0.62); im.paste(p, (40 + i * 300, wy + 40)); d.text((40 + i * 300 + 8, wy + 46), t, font=F(15), fill=FG)
# envelope table
ey = wy + 40 + int(720 * 0.62) + 24
d.text((40, ey), '三态包络（UE cm，逐帧）', font=F(20, 'Medium'), fill=FG)
hdr = ['', '最大径向', '宽', '深', '高', '最低点', '动作']
xs = [40, 220, 380, 500, 620, 740, 880]
for j, h in enumerate(hdr):
    d.text((xs[j], ey + 36), h, font=F(16, 'Medium'), fill=FG)
lab = {'stowed': '收纳', 'moving': '移动', 'waiting': '等待', 'working': '作业'}
for i, stn in enumerate(('stowed', 'moving', 'waiting', 'working')):
    st = S['A'][stn]; yy = ey + 66 + 28 * i
    vals = [lab[stn], '%.2f' % st['maxRadialCm'], '%.1f' % st['maxWidthCm'], '%.1f' % st['maxDepthCm'], '%.1f' % st['maxHeightCm'], '%.2f' % st['lowestCm'],
            ' / '.join(st['actions'])]
    for j, v in enumerate(vals):
        d.text((xs[j], yy), v, font=F(16), fill=FG if j else DIM)
jA = joints['objects']['SK_RobotA_Greybox']
d.text((1200, ey + 36), '刚性机构检查：非父子骨部件逐帧 AABB + BVH 三角相交，', font=F(16), fill=DIM)
d.text((1200, ey + 62), 'A 共 %d 帧 0 处相交（B %d、C %d 帧也为 0）。' % (jA['framesChecked'], joints['objects']['SK_RobotB_Greybox']['framesChecked'],
                                                         joints['objects']['SK_RobotC_Greybox']['framesChecked']), font=F(16), fill=DIM)
wc = O['A']['wheelContact']
d.text((1200, ey + 88), '轮胎最低点 %.2f–%.2f cm（20 段圆周的离散误差）。' % (min(v['minCm'] for v in wc.values()), max(v['maxCm'] for v in wc.values())), font=F(16), fill=DIM)
d.text((1200, ey + 114), '刚性蒙皮与 Blender 骨架修改器复核误差 %.1e cm。' % O['A']['rigidVsBlenderMaxErrCm'], font=F(16), fill=DIM)
foot(im, d, [CAPTION])
im.save(os.path.join(OUT, 'R4-move-turn-work.png'), optimize=True)
print('R006_BOARDS_OK', sorted(os.listdir(OUT)), flush=True)
