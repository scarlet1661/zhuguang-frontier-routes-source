# ART-GP-010-P0 (Claude): five CPU boards from the Cycles CPU renders (k01d_render.py) and the numpy data (sites / motion / sightline /
# joints / markers). Overlays on orthographic renders use the recorded camera; sections and plans are drawn from the same triangles the
# motion study uses. Every board says it is a CPU design image, not Unreal / GPU evidence, and that ray results are not a firing arc.
# Usage: python k01d_boards.py <source dir> <work dir> <font file (CJK)>
import sys, os, json, math, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC, WORK, FONT = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k01d_design as D
R = os.path.join(WORK, 'renders'); OUT = os.path.join(WORK, 'previews'); os.makedirs(OUT, exist_ok=True)
CAMS = json.load(open(os.path.join(R, 'cameras.json'), encoding='utf-8'))
SITES = json.load(open(os.path.join(WORK, 'data', 'sites.json'), encoding='utf-8'))
MOT = json.load(open(os.path.join(WORK, 'data', 'motion.json'), encoding='utf-8'))
SL = json.load(open(os.path.join(WORK, 'data', 'sightline.json'), encoding='utf-8'))
REF = json.load(open(os.path.join(WORK, 'data', 'reference.json'), encoding='utf-8'))
Z = np.load(os.path.join(WORK, 'data', 'ship-current-B.npz')); SHIP = Z['tris'].astype(np.float64) * np.array([1.0, -1.0, 1.0]); CAT = Z['cat']; CATS = [str(c) for c in Z['cats']]
BG, FG, MUTED, ACC, WARN, OK_, GRID = (16, 18, 22), (232, 234, 238), (150, 156, 166), (96, 196, 220), (240, 170, 70), (120, 200, 130), (52, 56, 64)
CAPTION = 'CPU 设计图（Cycles CPU 渲染 + numpy 绘制），不是 Unreal / GPU 实机；灰模射线与扫掠结果不是最终射界'
_f = {}


def font(sz, bold=False):
    k = (sz, bold)
    if k not in _f:
        _f[k] = ImageFont.truetype(FONT.replace('msyh.ttc', 'msyhbd.ttc') if bold and os.path.isfile(FONT.replace('msyh.ttc', 'msyhbd.ttc')) else FONT, sz)
    return _f[k]


def canvas(w, h, title, sub):
    im = Image.new('RGB', (w, h), BG); d = ImageDraw.Draw(im)
    d.text((40, 26), title, font=font(34, True), fill=FG); d.text((40, 76), sub, font=font(19), fill=MUTED)
    d.text((40, h - 40), CAPTION, font=font(17), fill=MUTED)
    return im, d


def paste(im, path, x, y, w, label=None, d=None):
    s = Image.open(path).convert('RGB'); h = round(s.height * w / s.width); im.paste(s.resize((w, h), Image.LANCZOS), (x, y))
    if label and d is not None:
        d.rectangle((x, y, x + min(w, 14 + len(label) * 19), y + 32), fill=(0, 0, 0)); d.text((x + 8, y + 4), label, font=font(18), fill=FG)
    return h


def proj(cam, P_, w):
    """ortho camera: B-frame points -> pixels of an image scaled to width w"""
    P_ = np.atleast_2d(np.asarray(P_, float)); c = np.array(cam['look']); r, u = np.array(cam['right']), np.array(cam['up']); W, H = cam['res']; s = w / W
    x = W / 2 + ((P_ - c) @ r) / cam['ortho'] * W; y = H / 2 - ((P_ - c) @ u) / cam['ortho'] * W
    return np.stack([x * s, y * s], 1)


def site_b(key):
    o = SITES[key]['originUeCm']; return np.array([o[0], -o[1], o[2]])


def world_b(key, j, pid, p):
    Rm, t = D.world(j)[pid]; return site_b(key) + Rm @ np.asarray(p, float) + t


def fmt(v):
    return '≥30' if v is None or v >= 29.999 else '%.1f' % v


def table(d, x, y, rows, widths, sz=18, head=True, rowh=None):
    rowh = rowh or sz + 12
    for i, r in enumerate(rows):
        cx = x
        for c, w in zip(r, widths):
            d.text((cx, y), str(c), font=font(sz, head and i == 0), fill=FG if (i > 0 or not head) else ACC); cx += w
        y += rowh
    return y


def arrow(d, p, q, col, wdt=3):
    d.line([tuple(p), tuple(q)], fill=col, width=wdt); v = np.array(q) - np.array(p); n = np.linalg.norm(v)
    if n > 1e-6:
        v = v / n; o = np.array([-v[1], v[0]]); a = np.array(q) - v * 12
        d.polygon([tuple(q), tuple(a + o * 6), tuple(a - o * 6)], fill=col)


# ---------------------------------------------------------------- board 1: normal play views
def board1():
    im, d = canvas(2460, 1380, 'K01-1 · 两处候选安装位：默认轨道视角与放大（展开 / 收纳）',
                   '默认轨道机位 eye (2256, −1824, 1192) cm、中心 (0, 0, 100)、FOV 52°（Codex 工程数据）；放大图沿同一视线、FOV 9°。展开姿态瞄准 yaw +30（右舷）、俯仰 +15。')
    y = 120
    for key in ('T1', 'T2'):
        s = SITES[key]; h1 = paste(im, os.path.join(R, 'orbit_full_%s.png' % key), 40, y, 900, '%s 默认轨道视角（全船）' % key, d)
        h2 = paste(im, os.path.join(R, 'orbit_zoom_%s_ready.png' % key), 960, y, 720, '%s 展开' % key, d)
        paste(im, os.path.join(R, 'orbit_zoom_%s_stowed.png' % key), 1700, y, 720, '%s 收纳（高 %.0f cm）' % (key, MOT['sites'][key]['envelope']['stowedHeightAboveMountingPlaneCm']), d)
        d.text((40, y + max(h1, h2) + 8), '%s：轴线 UE X %.0f cm（GP007 %s）；安装面 Z %.1f cm；随形底座 %.1f–%.1f cm 厚，离船顶最近 %.2f cm；展开俯仰轴高于安装面 100 cm' % (
            key, s['originUeCm'][0], s['axes']['gp007Name'], s['mountingPlaneZCm'], s['plinth']['heightRangeCm'][0], s['plinth']['heightRangeCm'][1], s['plinth']['exactMinDistanceToShipCm']),
            font=font(19), fill=MUTED)
        y += max(h1, h2) + 60
    im.save(os.path.join(OUT, 'K01-1-sites-orbit.png'))


# ---------------------------------------------------------------- board 2: parts / joints / markers / collision
def board2():
    im, d = canvas(2460, 1500, 'K01-2 · 分件、关节轴与行程、炮口挂点',
                   '一套机构：底座（固定，含随形底座与座圈外圈）→ 回转体 yaw → 升降臂 arm → 俯仰托架 carrier → 双管 barrels（刚接）。厘米制，UE 轴：+X 前、+Y 右、+Z 上。')
    w = 760; x0 = 40; y0 = 120
    h = paste(im, os.path.join(R, 'parts_34_ready.png'), x0, y0, w, '展开（瞄准 yaw −40 左舷 / 俯仰 +20）', d)
    paste(im, os.path.join(R, 'parts_34_stowed.png'), x0, y0 + h + 20, w, '收纳 S = 1（臂向后平放，炮管平放于托垫上方 1 cm）', d)
    for k, (tag, S) in enumerate((('ready', 0.0), ('stowed', 1.0))):
        cam = CAMS['parts_side_%s' % tag]; X = 840; Y = y0 + k * 560; ww = 800
        paste(im, os.path.join(R, 'parts_side_%s.png' % tag), X, Y, ww, '右舷侧视（正交）· %s' % ('展开' if S == 0 else '收纳'), d)
        j = D.stow_joints(S); off = np.array([X, Y])
        base0 = proj(cam, site_b('T1'), ww)[0] + off
        hinge = proj(cam, world_b('T1', j, 'arm', (0, 0, 0)), ww)[0] + off
        piv = proj(cam, world_b('T1', j, 'carrier', (0, 0, 0)), ww)[0] + off
        for p, lab, col in ((base0, '安装面原点', MUTED), (hinge, '臂铰轴 z 30', WARN), (piv, '俯仰轴 z %.0f' % (world_b('T1', j, 'carrier', (0, 0, 0))[2] - site_b('T1')[2]), ACC)):
            d.ellipse((p[0] - 7, p[1] - 7, p[0] + 7, p[1] + 7), outline=col, width=3); d.text((p[0] + 10, p[1] - 30), lab, font=font(17), fill=col)
        for name, p in D.muzzles().items():
            if name == 'muzzle_r':
                q = proj(cam, world_b('T1', j, 'barrels', p), ww)[0] + off; f = proj(cam, world_b('T1', j, 'barrels', p + np.array([30.0, 0, 0])), ww)[0] + off
                arrow(d, q, f, (250, 110, 110))
                d.text((f[0] - 230, f[1] - 40) if S else (q[0] - 330, q[1] + 14), '炮口 muzzle_l / _r（+X 沿管）', font=font(17), fill=(250, 110, 110))
        top = world_b('T1', j, 'carrier', (0, 0, 0))[2] - site_b('T1')[2]
        env_ = MOT['sites']['T1']['envelope']; zmax = (env_['stowedUeCm'] if S else env_['deployedReadyUeCm'])[1][2] - SITES['T1']['mountingPlaneZCm']
        d.text((X + 10, Y + 500), '俯仰轴高于安装面 %.0f cm；整体最高 %.0f cm' % (top, zmax), font=font(18), fill=FG)
    X = 1680; Y = y0
    rows = [('关节', '轴（UE）', '正向', '原型行程 °', '展开', '收纳')]
    rows += [('yaw', '+Z', '+X→+Y（右舷）', '−175 … +175', '0', '0'), ('arm', '+Y', '+X→+Z（抬头）', '0 … +90', '0', '+90'), ('pitch', '+Y', '+X→+Z（抬头）', '−90 … +75', '0', '−90')]
    Y = table(d, X, Y, rows, [80, 90, 170, 150, 70, 70], sz=17) + 8
    d.text((X, Y), '炮管仰角 = arm + pitch；S = 0 时瞄准范围 yaw ±175、仰角 −5 … +75（原型，不是最终射界）', font=font(16), fill=MUTED); Y += 40
    rows = [('分件', '父级', '三角形', '枢轴')]
    for p in ('base', 'yaw', 'arm', 'carrier', 'barrels'):
        tri = {'base': '%d / %d' % (len(D.tris_of(sum([s.F for s in D.parts(SITES['T1']['plinth']['bottomVertexZSiteCm'])['base']], []))), len(D.tris_of(sum([s.F for s in D.parts(SITES['T2']['plinth']['bottomVertexZSiteCm'])['base']], []))))}.get(p)
        if tri is None:
            tri = str(sum(len(D.tris_of(s.F)) for s in D.parts()[p]))
        rows.append((p, D.PARENT[p] or '—', tri, {'base': '安装面中心', 'yaw': 'z 9.5', 'arm': 'z 30 铰轴', 'carrier': '臂端耳轴', 'barrels': '同托架'}[p]))
    Y = table(d, X, Y, rows, [110, 100, 130, 150], sz=17) + 10
    lines = ['设计间隙（所有姿态恒定，分隔面证明）：', '· 座圈外圈与回转体 0.5 cm（水平面 z 9.0 / 9.5）', '· 耳轴端面与臂内侧 0.5 cm（y 22.5 / 23）',
             '· 臂与铰支座 1.0 cm（y 30 / 31）', '采样间隙：收纳时托架底与转盘顶 1.0 cm，', '  炮管与托垫 1.0 cm（轴向平放，托垫深色）',
             '初版带横向扭力管，臂折到约 82° 时被平放的炮管', '穿过；已删去，两臂由铰支座内的驱动同步。', '',
             '碰撞建议：底座座圈盒 + 底座平板（不含随形楔块）、', '转盘 16 边凸体、铰支座/托垫盒、两臂盒、托架盒、', '两管胶囊 r 6.5；均随所属分件运动。']
    for t in lines:
        d.text((X, Y), t, font=font(17), fill=FG if t.endswith('：') else MUTED); Y += 28
    im.save(os.path.join(OUT, 'K01-2-parts-joints.png'))


# ---------------------------------------------------------------- board 3: stow sequence + stop / reverse
def plot(d, x, y, w, h, series, ymin, ymax, title, labels):
    d.rectangle((x, y, x + w, y + h), outline=GRID); d.text((x, y - 28), title, font=font(18), fill=FG)
    for v in np.linspace(ymin, ymax, 5):
        yy = y + h - (v - ymin) / (ymax - ymin) * h; d.line((x, yy, x + w, yy), fill=GRID); d.text((x - 62, yy - 10), '%.0f' % v, font=font(14), fill=MUTED)
    for (vals, col), lab in zip(series, labels):
        n = len(vals); pts = [(x + i / (n - 1) * w, y + h - (min(max(v, ymin), ymax) - ymin) / (ymax - ymin) * h) for i, v in enumerate(vals)]
        d.line(pts, fill=col, width=3)
    lx = x + 10
    for (vals, col), lab in zip(series, labels):
        d.line((lx, y + 14, lx + 26, y + 14), fill=col, width=4); d.text((lx + 32, y + 4), lab, font=font(15), fill=col); lx += 40 + len(lab) * 15


def board3():
    im, d = canvas(2460, 1500, 'K01-3 · 单一收纳量 S：收展序列、中途停止与反向',
                   'S 0→0.3：回转与仰角从保持的瞄准平滑回到 0；S 0.3→1：臂向后折 90°，俯仰同步 −arm 使炮管保持水平。smoothstep 两端导数为 0；任何 S 处暂停都保持姿态，反向沿原路返回。')
    SEQ = [0, 15, 30, 45, 60, 75, 90, 100]; w = 282
    for r, key in enumerate(('T1', 'T2')):
        y = 130 + r * 270
        d.text((40, y + 90), key, font=font(30, True), fill=ACC)
        for i, s in enumerate(SEQ):
            paste(im, os.path.join(R, 'seq_%s_%03d.png' % (key, s)), 110 + i * (w + 8), y, w, 'S = %.2f' % (s / 100), d)
    sr = MOT['sites']['T1']['stopReverse']; ser = sr['series']; c = sr['continuity']
    f = [s['frame'] for s in ser]
    plot(d, 120, 740, 1100, 330, [([s['yaw'] for s in ser], (120, 180, 250)), ([s['arm'] for s in ser], WARN), ([s['pitch'] for s in ser], (250, 110, 110)),
                                  ([s['elevation'] for s in ser], OK_)], -95, 95, 'T1 停止 / 反向样例：关节角（°）随帧', ['yaw', 'arm', 'pitch', '仰角'])
    plot(d, 120, 1130, 1100, 260, [([s['S'] * 100 for s in ser], FG)], 0, 100, 'S ×100：0 → 0.62 停 8 帧 → 反向至 0.20 停 6 帧 → 1（与 .blend 动作相同）', ['S×100'])
    for k, key in enumerate(('T1', 'T2')):
        s2 = MOT['sites'][key]['stopReverse']['series']
        plot(d, 1340, 740 + k * 330, 1080, 250, [([v['minClearanceCm'] for v in s2], OK_ if k == 0 else ACC)], 0, 30, '%s 停止 / 反向全程：运动件到船体与候选箱的最小距离（cm，≥30 截顶）' % key, [key])
    d.text((1340, 1420 - 60), '连续性：单帧关节最大变化 %.2f°，|Δ关节| / |ΔS| ≤ %.0f°；暂停帧 %d 个，暂停期间关节变化 %.6f°；方向反转 %d 次。曲线最低处为转盘到船顶的恒定间隙。' % (
        c['maxJointStepDeg'], c['maxJointStepPerDS'], c['heldFrames'], c['stepsWhileHeldDeg'], c['reversals']), font=font(18), fill=FG)
    im.save(os.path.join(OUT, 'K01-3-stow-stop-reverse.png'))


# ---------------------------------------------------------------- board 4: section and plan per site
def section(im, key, x0, y0, w, h):
    """drawn into its own panel image so nothing spills outside the frame"""
    pn = Image.new('RGB', (w, h), BG); d = ImageDraw.Draw(pn); x, y = 0, 0
    o = np.array(SITES[key]['originUeCm']); X0, X1, Z0 = o[0] - 330, o[0] + 330, o[2] - 140; sc = w / (X1 - X0)
    T = SHIP; m = (T[:, :, 1].min(1) <= 0) & (T[:, :, 1].max(1) >= 0) & (T[:, :, 0].max(1) >= X0) & (T[:, :, 0].min(1) <= X1) & (T[:, :, 2].max(1) >= Z0) & (T[:, :, 2].min(1) <= Z0 + h / sc)
    P2 = lambda X, Zz: (x + (X - X0) * sc, y + h - (Zz - Z0) * sc)
    Pp = D.parts(SITES[key]['plinth']['bottomVertexZSiteCm'])
    for S, col in ((0.0, (40, 92, 112)), (1.0, (56, 104, 70))):              # filled side silhouettes: ready, then stowed on top
        W_ = D.world(D.stow_joints(S, (0.0, 0.0)))
        for pid in D.ORDER:
            Rm, t = W_[pid]
            if pid == 'base':
                continue
            for s in Pp[pid]:
                for f in s.F:
                    q = (s.V[list(f)] @ Rm.T + t) * [1, -1, 1] + o; d.polygon([P2(p[0], p[2]) for p in q], fill=col)
    for s in Pp['base']:
        for f in s.F:
            q = s.V[list(f)] * [1, -1, 1] + o; d.polygon([P2(p[0], p[2]) for p in q], fill=(120, 122, 128))
    for t, ct in zip(T[m], CAT[m]):
        pts = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            ya, yb = t[a, 1], t[b, 1]
            if (ya <= 0 <= yb or yb <= 0 <= ya) and ya != yb:
                s = ya / (ya - yb); pts.append(t[a] + s * (t[b] - t[a]))
        if len(pts) >= 2:
            col = {'interior': (110, 120, 135), 'antenna': WARN}.get(CATS[ct], (170, 176, 186))
            d.line([P2(pts[0][0], pts[0][2]), P2(pts[1][0], pts[1][2])], fill=col, width=2)
    for zz, lab in ((o[2], '安装面 Z %.1f' % o[2]), (o[2] + 100, '展开俯仰轴 +100'), (o[2] + MOT['sites'][key]['envelope']['stowedHeightAboveMountingPlaneCm'], '收纳最高 +%.0f' % MOT['sites'][key]['envelope']['stowedHeightAboveMountingPlaneCm'])):
        p = P2(X1 - 5, zz); d.line((w - 120, p[1], w, p[1]), fill=MUTED); d.text((w - 290, p[1] - 22), lab, font=font(15), fill=MUTED)
    d.rectangle((0, 0, w - 1, h - 1), outline=GRID)
    d.text((8, 6), '%s 中线剖切（UE Y = 0，左 = 机尾，右 = 机头）：浅灰线 = 船壳 / 外部，深灰线 = 舱内；灰 = 底座，蓝 = 展开侧影，绿 = 收纳侧影' % key, font=font(16), fill=FG)
    im.paste(pn, (x0, y0))


def plan(im, key, x0, y0, w, h):
    pn = Image.new('RGB', (w, h), BG); d = ImageDraw.Draw(pn)
    o = np.array(SITES[key]['originUeCm']); X0, X1 = o[0] - 330, o[0] + 330; sc = w / (X1 - X0)
    P2 = lambda X, Yy: ((X - X0) * sc, h / 2 - Yy * sc)                    # +Y (starboard) up on the page
    T = SHIP; m = (T[:, :, 0].max(1) >= X0) & (T[:, :, 0].min(1) <= X1) & (np.abs(T[:, :, 1]).min(1) <= h / 2 / sc) & (T[:, :, 2].max(1) > o[2] - 60)
    order = np.argsort(T[m][:, :, 2].max(1))                               # top view: higher faces last
    COLS = {'antenna': WARN, 'radiator': (220, 120, 120), 'door_stairs': (170, 120, 200), 'freight_lift': (170, 120, 200), 'cockpit': (110, 160, 200)}
    for t, ct in zip(T[m][order], CAT[m][order]):
        d.polygon([P2(p[0], p[1]) for p in t], fill=COLS.get(CATS[ct], (52, 57, 66)))
    for tag, lab, col in (('A2', 'A2 / A2f（同一平面投影，高度不同）', (240, 200, 90)), ('C2', 'C2', (240, 200, 90))):
        c = REF['candidates'][tag]; a = P2(c['ueMinCm'][0], c['ueMaxCm'][1]); b = P2(c['ueMaxCm'][0], c['ueMinCm'][1])
        d.rectangle((min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])), outline=col, width=2)
        if max(a[0], b[0]) > 0 and min(a[0], b[0]) < w:
            d.text((max(min(a[0], b[0]), 4) + 6, min(a[1], b[1]) + 6), lab, font=font(16), fill=col)
    env = MOT['sites'][key]['envelope']; r = env['maxHorizontalRadiusFromAxisCm']; c0 = P2(o[0], o[1])
    d.ellipse((c0[0] - r * sc, c0[1] - r * sc, c0[0] + r * sc, c0[1] + r * sc), outline=ACC, width=2)
    d.ellipse((c0[0] - 86 * sc, c0[1] - 86 * sc, c0[0] + 86 * sc, c0[1] + 86 * sc), outline=FG, width=2)
    st = env['stowedUeCm']; a = P2(st[0][0], st[1][1]); b = P2(st[1][0], st[0][1]); d.rectangle((a[0], a[1], b[0], b[1]), outline=OK_, width=2)
    d.rectangle((0, 0, w - 1, h - 1), outline=GRID)
    d.text((8, 6), '%s 俯视（上 = 右舷 +Y，右 = 机头 +X）：白圈 = 底座 r 86，蓝圈 = 全行程水平半径 %.0f cm，绿框 = 收纳包络' % (key, r), font=font(16), fill=FG)
    d.text((8, 30), '橙 = 天线 n01894，紫 = 门梯 / 货梯，蓝灰 = 驾驶舱，红 = 散热件，黄框 = 候选箱（只画安装面以下 60 cm 以上的几何）', font=font(15), fill=MUTED)
    im.paste(pn, (x0, y0))


def board4():
    im, d = canvas(2460, 1560, 'K01-4 · 剖切与平面包络：座圈承接、收纳空间与受保护件',
                   '两处都用同一套炮塔；底座随船顶外形制作（底面离当前导入船顶 ≥1 cm），不切船壳、不占舱内。舱内顶板与船顶之间的承力结构未知：待工程验证。')
    for k, key in enumerate(('T1', 'T2')):
        section(im, key, 40 + k * 1210, 130, 1170, 640)
        plan(im, key, 40 + k * 1210, 800, 1170, 640)
    s1, s2 = SITES['T1'], SITES['T2']
    d.text((40, 1460), 'T1：底座 %.1f–%.1f cm 厚、与船顶缝隙 %.1f–%.1f cm、跨脊轨；走廊顶板低于船顶约 23 cm。 T2：约 11° 坡面，楔形底座 %.1f–%.1f cm、缝隙 %.1f–%.1f cm；前缘到 A2 / A2f 195 cm。' % (
        *s1['plinth']['heightRangeCm'], s1['plinth']['gapToRoofCm']['min'], s1['plinth']['gapToRoofCm']['max'], *s2['plinth']['heightRangeCm'], s2['plinth']['gapToRoofCm']['min'],
        s2['plinth']['gapToRoofCm']['max']), font=font(18), fill=FG)
    im.save(os.path.join(OUT, 'K01-4-section-plan.png'))


# ---------------------------------------------------------------- board 5: interference and comparison
def barrel_map(key):
    """exact minimum distance of the aim-driven parts (carrier + barrels) to everything in the site environment, per aim-grid node;
    cached in renders/ (regenerable). The yaw body's constant roof gap is left out so the map shows what aiming changes."""
    cache = os.path.join(R, 'aimmap-carrier-barrels-%s.json' % key)
    if os.path.isfile(cache):
        return np.array(json.load(open(cache, encoding='utf-8')))
    import k01d_motion as Mo, k01d_geom as G
    env, lab, eobj = Mo.site_env(key); L, _ = Mo.local_tris(key); A = np.full((len(Mo.ELS), len(Mo.YAWS)), 30.0)
    for iy, yv in enumerate(Mo.YAWS):
        for ie, ev in enumerate(Mo.ELS):
            P_ = Mo.posed(L, D.stow_joints(0.0, (yv, ev)))
            for pid in ('carrier', 'barrels'):
                r = G.soup(P_[pid], env, 30.0)
                if r['min'] is not None:
                    A[ie, iy] = min(A[ie, iy], r['min'])
    json.dump(A.tolist(), open(cache, 'w', encoding='utf-8'))
    return A


def heat(d, im, key, x, y, w, h):
    A = barrel_map(key); ny, nx = A.shape
    img = np.zeros((ny, nx, 3), np.uint8)
    for i in range(ny):
        for j in range(nx):
            v = min(A[i, j], 30.0) / 30.0
            img[ny - 1 - i, j] = (np.array([215, 70, 55]) * (1 - v) + np.array([230, 190, 80]) * v) if A[i, j] < 30 else (38, 84, 70)
    im.paste(Image.fromarray(img).resize((w, h), Image.NEAREST), (x, y))
    d.rectangle((x, y, x + w, y + h), outline=GRID)
    ys, es = MOT['sites'][key]['aimMap']['yaw'], MOT['sites'][key]['aimMap']['elevation']
    for yy in (-175, -90, 0, 90, 175):
        px = x + (yys := ys.index(yy)) / (len(ys) - 1) * w; d.text((px - 18, y + h + 6), '%+d' % yy, font=font(14), fill=MUTED)
    for ee in (-5, 30, 75):
        py = y + h - es.index(ee) / (len(es) - 1) * h; d.text((x - 48, py - 10), '%+d' % ee, font=font(14), fill=MUTED)
    mn = float(A.min()); i, j = np.unravel_index(int(A.argmin()), A.shape)
    d.text((x, y - 30), ('%s 瞄准网格（yaw × 仰角，5° 步）托架 + 炮管到船体 / 候选箱：最低 %.1f cm @ yaw %+d / 仰角 %+d' % (key, mn, ys[j], es[i])) if mn < 30 else
           '%s 瞄准网格（yaw × 仰角，5° 步）托架 + 炮管到船体 / 候选箱：全部 ≥30 cm' % key, font=font(17), fill=FG)
    d.text((x + w + 12, y), '红 0\n黄 30\n绿 ≥30', font=font(14), fill=MUTED)


def sight(d, key, x, y, w, h):
    s = SL['sites'][key]; b = np.array(s['binsDeg']); lo, hi = -40.0, 5.0
    d.rectangle((x, y, x + w, y + h), outline=GRID)
    for v in (-40, -20, -5, 0):
        yy = y + h - (v - lo) / (hi - lo) * h; d.line((x, yy, x + w, yy), fill=(WARN if v == -5 else GRID)); d.text((x - 44, yy - 9), '%+d' % v, font=font(13), fill=MUTED)
    pts = [(x + (2 * k + 1) / 360 * w, y + h - (min(max(v, lo), hi) - lo) / (hi - lo) * h) for k, v in enumerate(b)]; d.line(pts, fill=ACC, width=2)
    for az in (0, 90, 180, 270, 360):
        d.text((x + az / 360 * w - 12, y + h + 4), str(az), font=font(13), fill=MUTED)
    d.text((x, y - 28), '%s 视线遮挡提示（非射界；0 = 机头、90 = 右舷；橙 = −5°）：最高 %.1f° @ %d°' % (key, s['maxMaskDeg'], s['atAzimuthDeg'][0]),
           font=font(16), fill=FG)


def board5():
    im, d = canvas(2460, 1560, 'K01-5 · 全行程干涉证据与 T1 / T2 比较',
                   '精确三角形求交（SAT）与三角形间最短距离，样本处为精确值；样本之间用位移上界给出连续下界：路径段 (c1 + c2 − δ) / 2，瞄准格 min(角点) − δ(半格)；下界不为正处自动细分复算。')
    heat(d, im, 'T1', 110, 160, 700, 300); heat(d, im, 'T2', 110, 540, 700, 300)
    LBL = ['hull', 'interior', 'cockpit', 'door_stairs', 'freight_lift', 'antenna', 'radiator', 'landing_gear', 'drives_rcs', 'C2', 'A2', 'A2f']
    ZH = {'hull': '船壳', 'interior': '舱内', 'cockpit': '驾驶舱 / 座舱罩', 'door_stairs': '舱门 / 登船梯', 'freight_lift': '货梯', 'antenna': '天线 n01894', 'radiator': '散热件',
          'landing_gear': '起落架', 'drives_rcs': '主驱 / RCS', 'C2': 'C2 候选箱', 'A2': 'A2 候选箱', 'A2f': 'A2f 候选箱'}
    rows = [('受保护项（运动件 + 底座）', 'T1 采样最小', 'T1 连续下界', 'T2 采样最小', 'T2 连续下界')]
    for l in LBL:
        r = []
        for key in ('T1', 'T2'):
            bl = MOT['sites'][key]['byLabel'][l]; mv = [bl[p] for p in ('yaw', 'arm', 'carrier', 'barrels')]
            smin = min((v['sampledMinCm'] for v in mv if v['sampledMinCm'] is not None), default=None)
            lbv = min(min(v['pathLowerBoundCm'], v['aimCellLowerBoundCm']) for v in mv)
            r += [fmt(smin), '—' if smin is None else '%.1f' % lbv]
        rows.append((ZH[l],) + tuple(r))
    y = table(d, 900, 150, rows, [330, 200, 200, 200, 200], sz=18)
    d.text((900, y + 6), '单位 cm；≥30 = 任何样本 30 cm 内都没有该类几何（样本之间的下界仍 ≥10 cm）。底座不动：T1 离船顶 %.2f、T2 %.2f（精确）。' % (
        SITES['T1']['plinth']['exactMinDistanceToShipCm'], SITES['T2']['plinth']['exactMinDistanceToShipCm']), font=font(16), fill=MUTED)
    y += 50
    ov = MOT['sites']['T1']['overlapCount'] + MOT['sites']['T2']['overlapCount']
    d.text((900, y), '穿插样本：%d（两处合计，含 1207 个瞄准点 × 2、27 条收纳路径 × 101 步 × 2、停止 / 反向样例）' % ov, font=font(18), fill=OK_ if ov == 0 else WARN); y += 40
    s1, s2 = SL['sites']['T1'], SL['sites']['T2']

    def nearest(key):
        best = None
        for l in LBL:
            if l == 'hull':
                continue
            for p in ('yaw', 'arm', 'carrier', 'barrels'):
                v = MOT['sites'][key]['byLabel'][l][p]
                if v['sampledMinCm'] is not None and (best is None or v['sampledMinCm'] < best[0]):
                    best = (v['sampledMinCm'], l, p, v['atPose'])
        if best is None:
            return '船壳以外 30 cm 内无受保护件'
        m_ = re.match(r'aim y([+-][\d.]+) e([+-][\d.]+)', best[3] or '')
        where = 'yaw %.1f° / 仰角 %.0f°' % (float(m_.group(1)), float(m_.group(2))) if m_ else best[3]
        return '%s %.1f cm（%s，%s）' % (ZH[best[1]], best[0], best[2], where)

    def below(key):
        v = MOT['sites'][key]['byLabel']['interior']['base']
        return '30 cm 内没有舱内几何' if v['sampledMinCm'] is None else '底座到舱内最近 %.1f cm（%s）' % (v['sampledMinCm'], v['nearestObject'])
    rows = [('比较项', 'T1 前背（X 150）', 'T2 中背（X −300）'),
            ('安装面 Z / 俯仰轴 Z', '%.1f / %.1f' % (SITES['T1']['mountingPlaneZCm'], SITES['T1']['mountingPlaneZCm'] + 100), '%.1f / %.1f' % (SITES['T2']['mountingPlaneZCm'], SITES['T2']['mountingPlaneZCm'] + 100)),
            ('随形底座厚度', '%.1f–%.1f cm（跨脊轨）' % tuple(SITES['T1']['plinth']['heightRangeCm']), '%.1f–%.1f cm（11° 楔块）' % tuple(SITES['T2']['plinth']['heightRangeCm'])),
            ('最近非船壳受保护件', nearest('T1'), nearest('T2')),
            ('自身视线遮挡提示（非射界）', '%.1f° @ 方位 %d°（%s）' % (s1['maxMaskDeg'], s1['atAzimuthDeg'][0], s1['object']), '%.1f° @ 方位 %d°（%s）' % (s2['maxMaskDeg'], s2['atAzimuthDeg'][0], s2['object'])),
            ('全行程水平半径', '%.0f cm' % MOT['sites']['T1']['envelope']['maxHorizontalRadiusFromAxisCm'], '%.0f cm；A2 / A2f 前缘离轴 195 cm' % MOT['sites']['T2']['envelope']['maxHorizontalRadiusFromAxisCm']),
            ('底座下方', below('T1'), below('T2'))]
    y = table(d, 900, y + 10, rows, [330, 600, 600], sz=17) + 10
    ok_all = ov == 0 and all(min(v['pathLowerBoundCm'], v['aimCellLowerBoundCm']) > 0 for k in ('T1', 'T2') for rows in MOT['sites'][k]['byLabel'].values() for v in rows.values())
    ant = MOT['sites']['T1']['byLabel']['antenna']['barrels']
    lines = [('结论（灰模阶段，非最终）：两处在不改船壳、不挪部件的前提下，全部采样姿态无穿插，连续下界均为正。' if ok_all else
              '结论：存在穿插或非正下界，见 motion.json；不能宣称可装。'),
             'T1：底座薄（%.1f–%.1f cm）；最贴近的是左前方天线：yaw %.1f°、仰角 −5° 时炮管距天线 %.1f cm（连续下界 %.1f cm）。' % (
                 *SITES['T1']['plinth']['heightRangeCm'], float(ant['atPose'].split()[1][1:]), ant['sampledMinCm'], min(ant['pathLowerBoundCm'], ant['aimCellLowerBoundCm'])),
             'T2：需 %.0f cm 楔形底座，30 cm 内没有船壳以外的受保护件；全行程半径 %.0f cm 小于到 A2 / A2f 前缘的 195 cm。' % (
                 SITES['T2']['plinth']['heightRangeCm'][1], MOT['sites']['T2']['envelope']['maxHorizontalRadiusFromAxisCm']),
             '承力（D7）、热区（D5）、检修口、驱动与线缆走线都未知：待工程验证。下一步测量：船顶下框架位置与板厚、天线工作净空、A2 / A2f 定案复核、尾流热区。']
    for t in lines:
        d.text((900, y), t, font=font(17), fill=FG); y += 30
    for k, key in enumerate(('T1', 'T2')):
        sight(d, key, 110, 960 + k * 270, 700, 190)
    im.save(os.path.join(OUT, 'K01-5-interference-compare.png'))


board1(); board2(); board3(); board4(); board5()
print('K01D_BOARDS_OK', sorted(os.listdir(OUT)), flush=True)
