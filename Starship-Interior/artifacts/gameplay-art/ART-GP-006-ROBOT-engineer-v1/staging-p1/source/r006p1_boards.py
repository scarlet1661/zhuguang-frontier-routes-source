# ART-GP-006-ROBOT P1 (Claude): six CPU boards from the Cycles CPU renders, the texture set and the measured reports (Pillow only).
#   P1-1 overview (ready / parked, heights), P1-2 LOD comparison (same camera and light, shaded + wire), P1-3 deploy / stop / reverse,
#   P1-4 motion and wheel clock (sequence, wheel close-ups, displacement vs wheel angle), P1-5 materials / textures / UV, P1-6 envelopes,
#   clearances, capsule diagnostic and E236-01 axes. Every board says that it is a CPU render, not an Unreal or GPU image.
# Usage: python r006p1_boards.py <work dir> <renders dir> <textures dir> <out previews dir> <font regular> <font medium>
import sys, os, json, math
from PIL import Image, ImageDraw, ImageFont
W, RD, TD, OUT, FR_, FM_ = sys.argv[1:7]; os.makedirs(OUT, exist_ok=True)
META = json.load(open(os.path.join(W, 'meta.json'), encoding='utf-8'))
REP = lambda n: json.load(open(os.path.join(W, 'reports', n), encoding='utf-8'))
ENV, CAP, JNT, SIG = REP('envelope.json'), REP('capsule.json'), REP('joints.json'), REP('rig-signed.json')
BGc, FG, MUTED, ACC, GRID = (22, 25, 28), (232, 232, 228), (150, 156, 160), (232, 160, 40), (60, 66, 72)
f = lambda size, med=False: ImageFont.truetype(FM_ if med else FR_, size)
NOTE = 'CPU 渲染（Blender Cycles CPU）与 CPU 测量；不是 Unreal、GPU 或实机画面。unrealVerified / gpuVerified / installed = false'


def board(title, sub):
    im = Image.new('RGB', (2400, 1500), BGc); d = ImageDraw.Draw(im)
    d.text((40, 26), title, font=f(44, True), fill=FG); d.text((40, 88), sub, font=f(24), fill=MUTED)
    d.text((40, 1462), NOTE, font=f(20), fill=MUTED)
    return im, d


def paste(im, name, box, label=None, d=None, src=RD):
    p = os.path.join(src, name)
    t = Image.open(p).convert('RGB'); x0, y0, x1, y1 = box; bw, bh = x1 - x0, y1 - y0
    s = min(bw / t.width, bh / t.height); t = t.resize((max(1, int(t.width * s)), max(1, int(t.height * s))), Image.LANCZOS)
    ox, oy = x0 + (bw - t.width) // 2, y0 + (bh - t.height) // 2; im.paste(t, (ox, oy))
    if label and d:
        d.text((x0 + 6, y1 + 6), label, font=f(22), fill=FG)
    return ox, oy, t.width, t.height


def chart(d, box, series, xlab, ylab, title, yr=None, xr=None, hl=None):
    x0, y0, x1, y1 = box; d.rectangle(box, outline=GRID); d.text((x0, y0 - 34), title, font=f(24, True), fill=FG)
    xs = [x for s in series for x in s['x']]; ys = [y for s in series for y in s['y']]
    xa, xb = xr or (min(xs), max(xs)); ya, yb = yr or (min(ys), max(ys))
    if yb - ya < 1e-9:
        yb = ya + 1
    X = lambda v: x0 + (v - xa) / (xb - xa) * (x1 - x0); Yp = lambda v: y1 - (v - ya) / (yb - ya) * (y1 - y0)
    for k in range(5):
        yv = ya + (yb - ya) * k / 4; d.line([(x0, Yp(yv)), (x1, Yp(yv))], fill=GRID); d.text((x0 - 70, Yp(yv) - 10), '%.1f' % yv, font=f(16), fill=MUTED)
    if hl:
        for a, b, c in hl:
            d.rectangle([X(a), y0 + 1, X(b), y1 - 1], fill=c)
    for s in series:
        pts = [(X(a), Yp(b)) for a, b in zip(s['x'], s['y'])]
        d.line(pts, fill=s['c'], width=s.get('w', 3))
    ly = y0 + 8
    for s in series:
        d.line([(x1 - 300, ly + 10), (x1 - 260, ly + 10)], fill=s['c'], width=4); d.text((x1 - 250, ly), s['name'], font=f(18), fill=FG); ly += 26
    d.text((x0 + (x1 - x0) // 2 - 60, y1 + 8), xlab, font=f(18), fill=MUTED); d.text((x0 + 4, y0 + 4), ylab, font=f(18), fill=MUTED)


L = META['lods']
# ---------------------------------------------------------------- P1-1 overview
im, d = board('ART-GP-006-ROBOT P1 · A 轮式维修设备 · 正式候选',
              '冻结 21 骨 / 轴心 / 单位 / 单一 F 收展不变；就绪 153.6 cm，收起 119.1 cm；涂层金属、裸金属、橡胶、琥珀识别色各有用途')
paste(im, 'hero_ready_34.png', (30, 140, 760, 1080), '就绪（LOD0，前右 3/4）', d)
paste(im, 'hero_ready_back34.png', (780, 140, 1360, 1080), '就绪（后左 3/4）：工具导轨与插套、状态牌、提手', d)
paste(im, 'hero_folded_34.png', (1380, 140, 1960, 1080), '收起（F = 1）：传感头沉入顶槽，四轮内八字', d)
for k, (nm, lab) in enumerate((('ortho_ready_side.png', '就绪 侧'), ('ortho_folded_side.png', '收起 侧'))):
    ox, oy, tw, th = paste(im, nm, (1980 + k * 205, 300, 2175 + k * 205, 1000), lab, d)
    for hcm, col in ((153.6, ACC), (119.1, (120, 200, 230))):
        yy = oy + th * (1 - (hcm - (85 - 100)) / 200.0)
        d.line([(ox, yy), (ox + tw, yy)], fill=col, width=2)
d.text((1985, 230), '153.6 cm', font=f(20), fill=ACC); d.text((1985, 258), '119.1 cm', font=f(20), fill=(120, 200, 230))
facts = ['三档 LOD：%d / %d / %d 三角（预算 24000 / 12000 / 4500）' % tuple(x['triangles'] for x in L),
         '2 个不透明单面材质槽；一套 2048 贴图：BaseColor / DirectX Normal / ORM；全 UV（%d 个 UV 岛，%.2f px/cm）' % (len(META['islands']), META['texelPerCm']),
         '刚性单骨蒙皮，绑定 = 就绪；无物理、无碰撞、无根运动；伸臂作业只是机构候选，默认不启用',
         '新增功能件：车身转角橡胶护角、甲板吊装点（琥珀标记）、传感头散热鳍片、抽屉托盘与抽屉槽、工具插套中的两把工具']
for k, t in enumerate(facts):
    d.text((40, 1150 + k * 40), '· ' + t, font=f(26), fill=FG)
im.save(os.path.join(OUT, 'P1-1-robot-overview.png'), optimize=True)
# ---------------------------------------------------------------- P1-2 LOD comparison
im, d = board('P1-2 · 三档 LOD 同相机同灯光对比', '上排着色（同一套贴图），下排线框；三档共用一个 Skeleton 与一张 UV 图集')
for l in range(3):
    paste(im, 'lod%d.png' % l, (40 + l * 790, 140, 790 + l * 790, 790), 'LOD%d：%d 三角（≤ %d），%d 个部件' % (l, L[l]['triangles'], L[l]['budget'], L[l]['parts']), d)
    paste(im, 'lod%d_wire.png' % l, (40 + l * 790, 840, 790 + l * 790, 1420), None, d)
im.save(os.path.join(OUT, 'P1-2-lod-comparison.png'), optimize=True)
# ---------------------------------------------------------------- P1-3 deploy / stop / reverse
mo = META['motion']
im, d = board('P1-3 · 收起 / 展开 / 中途停止 / 反向（单一折叠量 F）',
              'F 速率 0.5/s；停止 = 保持 F，反向 = F 从当前值反向变化；桅杆 −34.5·s((F−0.15)/0.7)，扫描 入口角×(1−s(F/0.2))，转向 驻车角×s((F−0.8)/0.2)')
for k, fr in enumerate((0, 15, 30, 45, 60)):
    paste(im, 'deploy_%03d.png' % fr, (40 + k * 190, 150, 220 + k * 190, 720), 'F %.2f' % mo['A_fold_cycle'][fr]['F'], d)
d.text((40, 770), 'A_fold_cycle：收起 → 2 s 展开（左至右）', font=f(22), fill=MUTED)
for k, fr in enumerate((0, 33, 48, 81, 96, 156, 200, 215, 239)):
    paste(im, 'interrupt_%03d.png' % fr, (1000 + k * 150, 150, 1140 + k * 150, 720), 'f%d F%.2f' % (fr, abs(round(mo['A_fold_interrupt'][fr]['F'], 2))), d)
d.text((1000, 770), 'A_fold_interrupt：展开到 0.45 停 0.5 s → 反向收回 → 完整展开 → 收起到 0.4 停 → 再展开', font=f(22), fill=MUTED)
ia = mo['A_fold_interrupt']; fr_ = list(range(len(ia)))
ser = ENV['objects']['SK_RobotA_LOD0']['series']['A_fold_interrupt']
chart(d, (120, 880, 1150, 1380), [{'x': fr_, 'y': [r['F'] for r in ia], 'c': ACC, 'name': 'F'}], '帧（30 fps）', 'F', 'F 曲线：停止段水平、反向处连续', yr=(0, 1))
chart(d, (1300, 880, 2330, 1380), [{'x': [s[0] for s in ser], 'y': [s[1] for s in ser], 'c': (120, 200, 230), 'name': 'LOD0 最高点 cm'}], '帧', 'cm',
      '最高点逐帧：无跳变（相邻帧最大 %.2f cm）' % max(abs(ser[i + 1][1] - ser[i][1]) for i in range(len(ser) - 1)), yr=(110, 160))
im.save(os.path.join(OUT, 'P1-3-fold-stop-reverse.png'), optimize=True)
# ---------------------------------------------------------------- P1-4 motion and wheel clock
sq = mo['A_P1_sequence']
im, d = board('P1-4 · 就绪 / 移动 / 等待 / 受阻停止 / 收展 与轮速', '轮角 = 累计实际位移 / R（R 12.1951 cm）；停止不空转；收展期间轮角保持，不归零；无根运动')
for k, fr in enumerate((10, 60, 105, 180, 280, 368, 385, 505, 560)):
    paste(im, 'seq_%03d.png' % fr, (30 + k * 262, 140, 282 + k * 262, 520), '%d %s' % (fr, sq[fr]['phase']), d)
for k, fr in enumerate((121, 140, 160, 180)):
    paste(im, 'wheel_%03d.png' % fr, (40 + k * 240, 600, 260 + k * 240, 820), 's %.1f cm · 轮角 %.0f°' % (sq[fr]['sCm'], sq[fr]['wheelDeg']), d)
d.text((40, 870), '右前轮侧视：琥珀轮辐标记随位移转动', font=f(22), fill=MUTED)
xs = list(range(len(sq)))
hl = []
cur = None
for i, r in enumerate(sq):
    ph = r['phase']
    if ph != cur:
        hl.append([i, i, ph]); cur = ph
    hl[-1][1] = i
COLS = {'parked': (40, 48, 60), 'fold': (60, 52, 34), 'ready': (34, 44, 40), 'move': (30, 42, 58), 'wait': (44, 40, 54), 'blocked': (70, 36, 36), 'hold': (34, 44, 40)}
chart(d, (1100, 640, 2330, 1000), [{'x': xs, 'y': [r['sCm'] for r in sq], 'c': (120, 200, 230), 'name': '位移 s cm'},
                                     {'x': xs, 'y': [(r['wheelDeg'] - sq[0]['wheelDeg']) * math.pi / 180 * META['A']['wheelRadiusCm'] for r in sq], 'c': ACC,
                                      'name': '轮角×R cm', 'w': 2}],
      '帧（30 fps）', 'cm', '位移与轮角×R 重合（停止段两者都水平）', hl=[(a, b, COLS.get(p, GRID)) for a, b, p in hl])
chart(d, (1100, 1100, 2330, 1400), [{'x': xs, 'y': [r['vCmS'] for r in sq], 'c': (150, 220, 150), 'name': '速度 cm/s'},
                                      {'x': xs, 'y': [r['F'] * 50 for r in sq], 'c': ACC, 'name': 'F×50'}], '帧', 'cm/s', '速度（受阻处一帧内降为 0）与 F',
      hl=[(a, b, COLS.get(p, GRID)) for a, b, p in hl])
legend = [('parked', '收起'), ('fold', '收展'), ('ready', '就绪'), ('move', '移动'), ('wait', '等待'), ('blocked', '受阻')]
for k, (p, lab) in enumerate(legend):
    d.rectangle([40 + k * 160, 960, 70 + k * 160, 985], fill=COLS[p]); d.text((78 + k * 160, 958), lab, font=f(20), fill=FG)
d.text((40, 1020), '顺序：收起 1 s → 展开 2 s → 就绪 → 前进 150 cm → 等待扫描 3 s → 前进 60 cm 受阻 → 停 1 s', font=f(22), fill=FG)
d.text((40, 1056), '→ 续行 40 cm → 就绪 → 收起 2 s → 收起保持。轮角起点 37°，收展前后保持。', font=f(22), fill=FG)
d.text((40, 1110), '运行时公式（motion.json）：Δθ = (Δx_前向 − Δψ·y_接地)/R；暂停、终端、保存失败、只读冻结 F、扫描与轮角；', font=f(21), fill=MUTED)
d.text((40, 1142), '读档 / 传送重建位移基线，从安全姿态开始，不补播展开。现装移动按 Travel 转身，转向保持 0。', font=f(21), fill=MUTED)
im.save(os.path.join(OUT, 'P1-4-motion-wheels.png'), optimize=True)
# ---------------------------------------------------------------- P1-5 materials, textures, UV
im, d = board('P1-5 · 材质、贴图与 UV', '2 个材质槽共用一套 2048 贴图；BaseColor sRGB，Normal DirectX，ORM = AO / 粗糙 / 金属；三档 LOD 共用 UV 图集')
for k, (nm, lab) in enumerate((('T_RobotA_BaseColor.png', 'BaseColor（sRGB）'), ('T_RobotA_Normal.png', 'Normal（DirectX）'), ('T_RobotA_ORM.png', 'ORM（R AO · G 粗糙 · B 金属）'))):
    paste(im, nm, (40 + k * 400, 150, 420 + k * 400, 530), lab, d, src=TD)
paste(im, 'uv-layout.png', (1240, 150, 1620, 530), 'UV 岛轮廓（%d 岛，6 px 间隙）' % len(META['islands']), d, src=W)
for k, (nm, lab) in enumerate((('close_sensor.png', '传感头：热成像 / 测距镜、灯缝、散热鳍片'), ('close_drawers.png', '抽屉 01–03：琥珀拉手、编号'),
                               ('close_wheel.png', '转向模块：叉架、轴座、铸铝轮、胎面'), ('close_back.png', '后部：工具导轨、插套、百叶'))):
    paste(im, nm, (40 + k * 590, 640, 600 + k * 590, 1100), lab, d)
PAL = json.load(open(os.path.join(W, 'texture-stats.json'), encoding='utf-8'))['palette']
ROLE = {'coat_light': '车身涂层：主壳体', 'coat_dark': '石墨涂层：底盘、护杠、壳座', 'steel': '钢：承力件、紧固件', 'steel_polished': '抛光钢：伸缩桅杆',
        'alloy': '铸铝：轮毂', 'rubber': '橡胶：防撞、握把、插套', 'tyre': '轮胎胶', 'amber': '琥珀：拉手、色箍、吊点、警示',
        'glass': '深色传感玻璃', 'lamp': '灯罩'}
for k, (pn, v) in enumerate(PAL.items()):
    x = 1700 + (k % 2) * 340; y = 150 + (k // 2) * 76
    c = tuple(int(round(255 * a)) for a in v['baseColorSRGB']); d.rectangle([x, y, x + 50, y + 50], fill=c, outline=GRID)
    d.text((x + 62, y), ROLE[pn], font=f(17), fill=FG); d.text((x + 62, y + 24), '粗糙 %.2f · 金属 %.0f' % (v['roughness'], v['metallic']), font=f(16), fill=MUTED)
d.text((40, 1170), '磨损只出现在倒角（越靠近地面越多），污渍来自按骨烘焙的 AO（只算同骨遮蔽，活动件不会印上邻件阴影）。细节在高度场：面板缝、螺钉、百叶、胎纹、滚花、刻度。', font=f(22), fill=FG)
d.text((40, 1206), '法线约定已用 Blender 自身烘焙校准：R 通道相关 +，G 通道与 OpenGL 相反（reports/normal-calibration.json）。', font=f(22), fill=MUTED)
im.save(os.path.join(OUT, 'P1-5-materials-uv.png'), optimize=True)
# ---------------------------------------------------------------- P1-6 envelopes, clearances, capsule, E236-01
im, d = board('P1-6 · 全档全帧包络、关节净空、胶囊诊断与 E236-01', '与冻结灰模在同一组帧上对比；父子骨之间的部件对也纳入相交检查（P0-fold 未检查）')
COL = {'SK_RobotA_LOD0': ACC, 'SK_RobotA_LOD1': (150, 220, 150), 'SK_RobotA_LOD2': (120, 200, 230), 'SK_RobotA_GreyRef': (200, 200, 200)}
for k, (an, ttl, idx, yr) in enumerate((('A_P1_sequence', '完整顺序：最高点 cm', 1, (110, 160)), ('A_P1_sequence', '完整顺序：最大水平径向 cm', 2, (28.5, 31.0)))):
    chart(d, (120 + k * 1160, 180, 1180 + k * 1160, 560),
          [{'x': [s[0] for s in ENV['objects'][o]['series'][an]], 'y': [s[idx] for s in ENV['objects'][o]['series'][an]], 'c': c, 'name': o.replace('SK_RobotA_', ''),
            'w': 2} for o, c in COL.items()], '帧', 'cm', ttl, yr=yr)
hdr = ['状态', 'LOD0 高/径向', 'LOD1 高/径向', 'LOD2 高/径向', '灰模 高/径向']
y = 640; d.text((40, y - 40), '各状态包络（cm）', font=f(26, True), fill=FG)
for k, h in enumerate(hdr):
    d.text((40 + k * 250, y), h, font=f(20, True), fill=MUTED)
for st in ('parked_folded', 'deploying_stowing', 'ready_idle', 'moving', 'waiting', 'sequence', 'working_candidate'):
    y += 34; d.text((40, y), st, font=f(19), fill=FG)
    for k, o in enumerate(('SK_RobotA_LOD0', 'SK_RobotA_LOD1', 'SK_RobotA_LOD2', 'SK_RobotA_GreyRef')):
        s = ENV['objects'][o]['states'][st]; d.text((290 + k * 250, y), '%.1f / %.2f' % (s['maxHeightCm'], s['maxRadialCm']), font=f(19), fill=FG)
j0 = JNT['objects']['SK_RobotA_LOD0']
y = 640; d.text((1300, y - 40), '最小净空（LOD0，全动作全帧）', font=f(26, True), fill=FG)
for e in j0['clearanceSmallest'][:10]:
    d.text((1300, y), '%.3f cm  %s  （%s f%d）' % (e['cm'], e['pair'], e['action'], e['frame']), font=f(18), fill=FG); y += 28
d.text((1300, y + 6), '相交：%s；监测部件对 %d，帧数 %d；设计内嵌（父子骨轴承 / 嵌座）%d 处' % (
    '无' if j0['pass'] else '有', j0['pairsMonitored'], j0['framesChecked'], len(j0['bindContacts'])), font=f(19), fill=ACC if j0['pass'] else (230, 90, 90))
cb = CAP['objects']['SK_RobotA_LOD0']['bindPose']
d.text((40, 1000), '胶囊（r32 / 半高 89）真实距离诊断：就绪绑定外露 %d 顶点、最大 %.2f cm，全部在下球帽（车轮）；除作业候选外侧面 / 上球帽外露 0。这不是完整胶囊包含。' % (
    cb['outsideVertices'], cb['maxOutsideCm']), font=f(21), fill=FG)
y = 1060; d.text((40, y), 'E236-01 旋转轴赝矢量（UE）：', font=f(24, True), fill=FG); y += 38
rows = [jj for jj in SIG['joints'] if jj['joint'] == 'rot' and abs(jj['axisBlenderWorld'][1]) > 0.5]
for k, jj in enumerate(rows):
    t = jj['test']; x = 40 + (k % 4) * 580; yy = y + (k // 4) * 34
    d.text((x, yy), '%s (%+.0f, %+.0f, %+.0f)  误差 %.4f / 旧 %.1f cm' % (jj['bone'], *t['ueRightHandAxisSameAngle'], t['pseudoVectorPredictionErrCm'],
                                                                     t['p0FoldFormulaPredictionErrCm']), font=f(18), fill=FG)
d.text((40, y + 80), '误差 = 绕新轴把 +30° 测试点转过去，与姿态骨架实测端点的距离；“旧”为 P0-fold rig.json 的 (0, −1, 0)。', font=f(19), fill=MUTED)
im.save(os.path.join(OUT, 'P1-6-envelope-clearance.png'), optimize=True)
print('R006P1_BOARDS_OK', sorted(os.listdir(OUT)), flush=True)
