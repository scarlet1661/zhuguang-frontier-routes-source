# ART-COMBAT-08 (Claude): review boards for 巡逻接应区识别. Player frames stay unannotated in player/; every label lives here.
#   rv-01-驾驶座.png   A / B / C x 远望 / 临近 / 进入, seat, 720p, with a 3x crop of the zone
#   rv-02-追尾.png     the same for the candidate chase, plus where the zone falls in the installed drill camera (real Shipping captures)
#   rv-03-识别检验.png far crops (720p seat) in colour, grey, protan, deutan and at 640 x 360, beside an installed lane gate and the enemy
#                      marker at the same place; the rhythms on one time axis
#   rv-04-挂点与触发.png zone geometry, lamp hooks, states and triggers, camera note
# Usage: python rv_sheets.py <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT, W = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC')
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
CMP = json.load(open(os.path.join(W, 'data', 'compose.json'), encoding='utf-8')); BEA = json.load(open(os.path.join(W, 'data', 'beacons.json'), encoding='utf-8'))
EXT = json.load(open(os.path.join(W, 'data', 'beacons-extras.json'), encoding='utf-8'))['extras']
SIM = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8'))
font = lambda w, px: ImageFont.truetype(os.path.join(FONTS, 'HarmonyOS_Sans_SC_%s.ttf' % w), int(px))
BG, PANEL, INK, SUB, DIM, ACC, WARN = (14, 18, 22), (22, 28, 34), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 154, 77)
VARS = {'A': 'A 现装', 'B': 'B 节奏', 'C': 'C 三灯'}
VDESC = {'A': ['两灯 ±38 m', '左琥珀 / 右青绿', '每秒单闪 0.18 s', '平时 1，闪时 6', '远景卡最小 3 px'],
         'B': ['同 A 两灯同色', '两灯同步长亮短灭', '1.2 s 一周，灭 0.3 s', '远景卡最小 6 px', '进入后常亮'],
         'C': ['B 的节奏', '左 / 右 / 顶三灯', '各在半径 38 m', '灯与色带白光', '不新增网格']}
MOM = {'far': '远处辨认', 'near': '接近边界', 'enter': '进入接应'}
OUTD = os.path.join(W, 'boards'); os.makedirs(OUTD, exist_ok=True)


def T(d, xy, s, w='Regular', px=22, col=INK, anchor='la'):
    d.text(xy, s, font=font(w, px), fill=col, anchor=anchor)


def frame(name):
    return Image.open(os.path.join(W, 'player', name)).convert('RGB')


def crop_zoom(img, cx, cy, w, h, k):
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2)); w, h = int(round(w)), int(round(h))
    return img.crop((x0, y0, x0 + w, y0 + h)).resize((int(round(w * k)), int(round(h * k))), Image.NEAREST if k >= 1 else Image.LANCZOS), (x0, y0)


def mom_line(view, key):
    m = CMP['images']['%s-%s-A-720.png' % (view, key)]; e = max(0.0, m['zoneM'] - 38.0)
    return '%s · %.2f s · 距边界 %s' % (MOM[key], m['t'], ('%.2f km' % (e / 1000)) if e >= 1000 else ('%.0f m' % e))


def zone_px(view, key, var, r='720'):
    L = CMP['images']['%s-%s-%s-%s.png' % (view, key, var, r)]['lamps']; xs = [l['xy'][0] for l in L]; ys = [l['xy'][1] for l in L]
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2


# ================================================================= 01 / 02 grids
def grid_board(view, title, sub, extra_top=0):
    TW, TH = 600, 338; CW, CH = 600, 200; LW = 210; GAP = 22; ROWH = TH + CH + 70
    Wd = LW + 3 * (TW + GAP) + 30; Ht = 170 + extra_top + 3 * ROWH + 230
    im = Image.new('RGB', (Wd, Ht), BG); d = ImageDraw.Draw(im)
    T(d, (40, 34), title, 'Medium', 40); T(d, (40, 92), sub, 'Regular', 21, SUB)
    y0 = 150 + extra_top
    for j, key in enumerate(('far', 'near', 'enter')):
        T(d, (LW + j * (TW + GAP), y0), mom_line(view, key), 'Medium', 22, ACC)
    for i, var in enumerate(('A', 'B', 'C')):
        y = y0 + 40 + i * ROWH
        T(d, (40, y + 6), VARS[var], 'Medium', 30)
        for k, ln in enumerate(VDESC[var]): T(d, (40, y + 52 + 26 * k), ln, 'Regular', 17, SUB)
        for j, key in enumerate(('far', 'near', 'enter')):
            x = LW + j * (TW + GAP); f = frame('%s-%s-%s-720.png' % (view, key, var)); im.paste(f.resize((TW, TH), Image.LANCZOS), (x, y))
            info = CMP['images']['%s-%s-%s-720.png' % (view, key, var)]
            inframe = [l for l in info['lamps'] if l['inFrame'] and (view != 'seat' or l.get('inSky'))]
            if key == 'far' or not inframe:
                cx, cy = zone_px(view, key, var) if inframe else (640, 300); k = 3 if key == 'far' else 2
            else:                                                            # fit every lamp in view (with its 6 m buoy) into the crop
                xs = [l['xy'][0] for l in inframe]; ys = [l['xy'][1] for l in inframe]; cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2 + 8
                k = min(2.0, CW / (max(xs) - min(xs) + 90), CH / (max(ys) - min(ys) + 70))
            cz, (cx0, cy0) = crop_zoom(f, cx, cy, CW / k, CH / k, k); im.paste(cz, (x, y + TH + 8))
            sx, sy = TW / 1280, TH / 720; d.rectangle((x + cx0 * sx, y + cy0 * sy, x + (cx0 + CW / k) * sx, y + (cy0 + CH / k) * sy), outline=DIM, width=1)
            note = ('放大 %.1f×（720p）' % k).replace('.0×', '×') if inframe else '画面中部 2×（720p）'
            vis = '窗内可见 %d / %d 灯' % (len(inframe), len(info['lamps'])) if view == 'seat' else '画面内 %d / %d 灯' % (len(inframe), len(info['lamps']))
            T(d, (x, y + TH + CH + 14), note + ' · ' + vis, 'Regular', 16, DIM)
    return im, d, Ht


SEAT_SUB = '推进舱抢修演练（配平 + 派轮机员，47.72 s 进入，与 Shipping 767e3c72 / f7840875 一致）· 接应区中心 (4600, 0, 0) m，半径 38 m · 驾驶座机位 = ART-COMBAT-01 座位相机 76°'
im, d, Ht = grid_board('seat', 'ART-COMBAT-08 · 巡逻接应区识别 — 驾驶座同机位对照', SEAT_SUB)
yb = Ht - 200
for k, ln in enumerate(['A 平时是两颗 3 px 暗点，和星点同色同大；B 两点长亮，脱离星场但仍是「两点」；C 三灯成三角，不靠颜色也读成接应门。',
                        '进入接应：三灯在侧向 51° 外，窗内看不到——驾驶座只能在进入前一秒看到灯门。三灯都在驾驶卡上方（不用菱形：底灯会落到卡后）。',
                        '驾驶卡、主仪表与身后来袭标记沿用 ART-COMBAT-06 座位合成；演练没有驾驶座视角，此为同一航迹的座位相机。']):
    T(d, (40, yb + 30 * k), ln, 'Regular', 19, SUB)
im.save(os.path.join(OUTD, 'rv-01-驾驶座.png'))

# ---- chase board with the installed-camera evidence on top
TOP = 470
CHASE_SUB = '追尾机位提案：船后 40 m、上 11 m，沿航向，下俯 9°，水平视角 64°（与演练外视同视角）· 其余同驾驶座板'
im, d, Ht = grid_board('chase', 'ART-COMBAT-08 · 巡逻接应区识别 — 追尾同机位对照', CHASE_SUB, extra_top=TOP)
FI = CMP['installedFirstInFrame']
y = 140; T(d, (40, y), '现装演练外视（实拍）：机位在船左后上方 (−35, −32, 15.5) m、对准船身；接应区在画面左缘外，进入前 %.1f s（距中心 %.0f m）右灯才从左缘进画面。' % (
    SIM['shipping']['arrival'] - FI['t'], FI['zoneM']), 'Medium', 21, WARN)
for j, key in enumerate(('limited', 'enter')):
    e = CMP['installed']['%s-720' % key]; cap = Image.open(os.path.join(LAB, *e['capture'].split('/'))).convert('RGB'); x = 190 + j * 640; TW, TH = 600, 338
    im.paste(cap.resize((TW, TH), Image.LANCZOS), (x, y + 44)); sx = TW / 1280
    if key == 'limited':
        yy = y + 44 + TH - 40; d.polygon([(x + 6, yy), (x + 30, yy - 14), (x + 30, yy + 14)], fill=WARN)
        T(d, (x + 38, yy), '接应区在左侧画外 %.0f°（半视角 32°）' % abs(e['zoneYawFromAxisDeg']), 'Medium', 18, WARN, 'lm')
    else:
        px, py = e['px']['right']; d.ellipse((x + px * sx - 22, y + 44 + py * sx - 22, x + px * sx + 22, y + 44 + py * sx + 22), outline=WARN, width=3)
    T(d, (x, y + 44 + TH + 10), ('%s · %.2f s · 距接应区 %.0f m（实拍 %s）' % ('限功后' if key == 'limited' else '进入', e['t'], e['zoneM'], e['capture'].split('/')[1][:15])), 'Regular', 16, DIM)
# top-down sketch to scale (2.6 px / m): +X right, ship's starboard (+Y) down; the zone, 4.6 km ahead, shown as a direction
def ray(ax, ay, ang, L, col, w=2):                                              # ang in image degrees, clockwise from +x (y down)
    d.line((ax, ay, ax + L * math.cos(math.radians(ang)), ay + L * math.sin(math.radians(ang))), fill=col, width=w)
d.rectangle((1330, y + 44, 1930, y + 44 + 338), fill=PANEL)
T(d, (1345, y + 54), '俯视（+X 向右，右舷向下，2.6 px/m）', 'Regular', 16, DIM)
S2 = 2.6; sx0, sy0 = 1600, y + 230                                                # ship at the origin
d.polygon([(sx0 + 22, sy0), (sx0 - 22, sy0 - 12), (sx0 - 22, sy0 + 12)], fill=INK); T(d, (sx0, sy0 + 18), '船', 'Regular', 15, SUB, 'ma')
d.line((sx0 + 30, sy0, 1915, sy0), fill=ACC, width=1); d.polygon([(1915, sy0), (1903, sy0 - 6), (1903, sy0 + 6)], fill=ACC)
T(d, (1912, sy0 - 8), '接应区 4.6 km', 'Regular', 15, ACC, 'rb')
ix, iy = sx0 - 35 * S2, sy0 - 32 * S2; a0 = math.degrees(math.atan2(32, 35))   # installed eye (-35, -32) m, aimed at the ship
for da in (-32, 32): ray(ix, iy, a0 + da, 220, WARN)
d.ellipse((ix - 4, iy - 4, ix + 4, iy + 4), fill=WARN); T(d, (ix - 8, iy), '现装外视', 'Regular', 15, WARN, 'rm')
for k in range(0, 300, 12): d.line((ix + k, iy, ix + k + 6, iy), fill=WARN, width=1)               # its line of sight to the zone, outside the cone
T(d, (ix + 300, iy - 4), '看接应区的方向（视野外）', 'Regular', 14, WARN, 'rb')
cx2, cy2 = sx0 - 40 * S2, sy0
for da in (-32, 32): ray(cx2, cy2, da, 260, ACC)
d.ellipse((cx2 - 4, cy2 - 4, cx2 + 4, cy2 + 4), fill=ACC); T(d, (cx2 - 8, cy2), '追尾提案', 'Regular', 15, ACC, 'rm')
yb = Ht - 200
for k, ln in enumerate(['提案机位让接应区一直在船身上方；接近边界时 C 的三灯框出船要穿过的门。',
                        '进入接应：船停在中心前 38 m，左右灯在画面两侧（C 顶灯出画）；推进停止、风扇待机，破口贴花沿用 ART-COMBAT-07。',
                        '未叠加左上演练面板（实拍中只占左上，不覆盖接应区所在的上中部）。']):
    T(d, (40, yb + 30 * k), ln, 'Regular', 19, SUB)
im.save(os.path.join(OUTD, 'rv-02-追尾.png'))


# ================================================================= 03 identification under colour loss and low resolution
def lin(a): a = a / 255.0; return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def enc(a): a = np.clip(a, 0, 1); return np.clip(np.where(a <= 0.0031308, 12.92 * a, 1.055 * a ** (1 / 2.4) - 0.055) * 255 + 0.5, 0, 255).astype(np.uint8)
MP = np.array([[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]])     # Machado 2009, severity 1
MD = np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]])
def cvd(img, M): return Image.fromarray(enc(lin(np.asarray(img).astype(float)) @ M.T))
def grey(img): L = lin(np.asarray(img).astype(float)) @ [0.2126, 0.7152, 0.0722]; return Image.fromarray(enc(np.repeat(L[..., None], 3, axis=2)))
def lowres(img): return img.resize((640, 360), Image.BOX).resize((1280, 720), Image.NEAREST)


def enemy_marker(base, cx, cy):
    """the installed ContactMarker (WayfarerInterceptor317.inl): 65 x 65 frame of 19 x 4 corner bars, linear (1, .075, .028), on screen at
    0.66 x width / 1920 per widget px (28.6 px at 720p) around a 12 m GP007 at the same range"""
    im = base.copy(); d = ImageDraw.Draw(im); k = 0.66 * 1280 / 1920; h = 65 * k / 2; red = (255, 77, 46)
    d.rectangle((cx - 3, cy - 1, cx + 3, cy + 1), fill=(46, 48, 52))
    for sx in (-1, 1):
        for sy in (-1, 1):
            X, Y = cx + sx * h, cy + sy * h
            d.rectangle(sorted((X, X - sx * 19 * k))[:1] + [min(Y, Y - sy * 4 * k)] + sorted((X, X - sx * 19 * k))[1:] + [max(Y, Y - sy * 4 * k)], fill=red)
            d.rectangle((min(X, X - sx * 4 * k), min(Y, Y - sy * 19 * k), max(X, X - sx * 4 * k), max(Y, Y - sy * 19 * k)), fill=red)
    return im


def ext(key, kind): return Image.open(os.path.join(W, 'renders', 'seat-%s-x%s-720.png' % (key, kind))).convert('RGBA')


def ext_frame(key, kind):
    """an extras render laid into the A seat frame's window (the frame without its own beacons is rebuilt from the B dark phase = stars only)"""
    basef = frame('seat-%s-A-720.png' % key); A0 = np.asarray(basef).astype(float)
    # remove A's own lamps: take the B-dark extras (no lamp at far) where A differs only by the beacon layer
    rA = np.asarray(Image.open(os.path.join(W, 'renders', 'seat-%s-A-720.png' % key)).convert('RGBA')).astype(float); aA = rA[..., 3:] / 255
    premA = np.where(aA > 0, rA[..., :3] * aA, rA[..., :3]); win = np.clip((A0 - premA) / np.maximum(1 - aA, 1e-3), 0, 255)
    r = np.asarray(ext(key, kind)).astype(float); a = r[..., 3:] / 255; prem = np.where(a > 0, r[..., :3] * a, r[..., :3])
    return Image.fromarray(np.clip(win * (1 - a) + prem, 0, 255).astype(np.uint8)), Image.fromarray(np.clip(win, 0, 255).astype(np.uint8))


cols = [('A 暗相（82%）', lambda: frame('seat-far-A-720.png')), ('A 闪相（18%）', lambda: ext_frame('far', 'A-lit')[0]),
        ('B 亮相（75%）', lambda: frame('seat-far-B-720.png')), ('B 灭相（25%）', lambda: ext_frame('far', 'B-dark')[0]),
        ('C 亮相（75%）', lambda: frame('seat-far-C-720.png')), ('C 灭相（25%）', lambda: ext_frame('far', 'C-dark')[0]),
        ('航道门 暗相', lambda: ext_frame('far', 'lane-dim')[0]), ('航道门 闪相', lambda: ext_frame('far', 'lane-lit')[0]),
        ('敌艇标记', lambda: enemy_marker(ext_frame('far', 'B-dark')[1], *zone_px('seat', 'far', 'A')))]
rows = [('原色', lambda x: x), ('灰度', grey), ('红色弱（Protan）', lambda x: cvd(x, MP)), ('绿色弱（Deutan）', lambda x: cvd(x, MD)), ('640 × 360', lowres)]
CWd, CHt, K = 120, 64, 3; cx, cy = zone_px('seat', 'far', 'C'); cy -= 4
LW = 240; PW = CWd * K; Wd = LW + len(cols) * (PW + 12) + 30
im = Image.new('RGB', (Wd, 1900), BG); d = ImageDraw.Draw(im)
T(d, (40, 34), 'ART-COMBAT-08 · 识别检验：远处辨认 2.98 km，驾驶座 720p 窗中央 120 × 64 px 放大 3×', 'Medium', 38)
T(d, (40, 90), '同一窗口与星场，每列只换信标。航道门 = 现装航道对（±52 m，低 12 m，单闪）放在接应区位置；敌艇 = 现装红色角框（720p 约 29 px）围住 12 m 截击艇。色弱按 Machado 2009 模拟。', 'Regular', 19, SUB)
y0 = 160
for j, (cn, _) in enumerate(cols): T(d, (LW + j * (PW + 12), y0), cn, 'Medium', 19, ACC)
src = [fn() for _, fn in cols]
for i, (rn, fx) in enumerate(rows):
    y = y0 + 36 + i * (CHt * K + 18); T(d, (40, y + CHt * K / 2), rn, 'Medium', 21, INK, 'lm')
    for j, s in enumerate(src):
        im.paste(crop_zoom(fx(s), cx, cy, CWd, CHt, K)[0], (LW + j * (PW + 12), y))
yy = y0 + 36 + len(rows) * (CHt * K + 18) + 20
notes = ['A 与航道门几乎一样，平时与星点无从区分；B 亮于星场，但仍是「两点」，与航道门只差节奏。',
         'C 在灰度、色弱、640 × 360 下仍是三角门；敌艇是无灯的暗点加角框，形状和节奏都不同。灭相 0.3 s 只剩星场，节奏本身说明「不是星」。',
         '结论：三灯三角 + 同步长亮短灭，不读 HUD、不靠颜色可认出接应方向；现有浮标与远景卡够用，不补新件。']
for k, ln in enumerate(notes): T(d, (40, yy + 30 * k), ln, 'Regular', 19, SUB if k < 3 else INK)
# rhythm on one axis
ry = yy + 30 * len(notes) + 40; T(d, (40, ry), '节奏（同一时间轴，0–3.6 s；条高 = 亮度）', 'Medium', 24, ACC); ry += 44
TL = [('航道门（现装）', lambda t: 6 if math.fmod(t + 0.5, 1) < 0.18 else 1, WARN), ('航道末门（现装双闪）', lambda t: 6 if (math.fmod(t + 0.25, 1) < 0.18 or 0.35 <= math.fmod(t + 0.25, 1) < 0.53) else 1, WARN),
      ('接应 A 现装（相位 +0.75 s）', lambda t: 6 if math.fmod(t + 0.75, 1) < 0.18 else 1, WARN), ('接应 B / C 提案（三灯同步）', lambda t: 0 if math.fmod(t, 1.2) < 0.3 else 6, ACC),
      ('进入后（提案：常亮）', lambda t: 6, ACC), ('敌艇', lambda t: 0, (255, 77, 46))]
X0, X1, Hb = LW + 120, Wd - 80, 34
for i, (nm, fn, col) in enumerate(TL):
    yb = ry + i * (Hb + 22); T(d, (40, yb + Hb / 2), nm, 'Regular', 19, INK, 'lm'); d.line((X0, yb + Hb, X1, yb + Hb), fill=DIM, width=1)
    ts = np.linspace(0, 3.6, 1441)
    for t0, t1 in zip(ts[:-1], ts[1:]):
        v = fn(t0)
        if v > 0: d.rectangle((X0 + (X1 - X0) * t0 / 3.6, yb + Hb - Hb * v / 6, X0 + (X1 - X0) * t1 / 3.6, yb + Hb), fill=col)
    if nm == '敌艇': T(d, (X0 + 8, yb + Hb / 2), '无灯；HUD 红色角框 + 红色弹迹', 'Regular', 17, SUB, 'lm')
for k in range(0, 4): T(d, (X0 + (X1 - X0) * k / 3.6, ry + len(TL) * (Hb + 22) + 2), '%d s' % k, 'Regular', 15, DIM, 'ma')
im = im.crop((0, 0, Wd, ry + len(TL) * (Hb + 22) + 40)); im.save(os.path.join(OUTD, 'rv-03-识别检验.png'))

# ================================================================= 04 hooks and triggers
HK = json.load(open(os.path.join(W, 'data', 'rendezvous-beacons.json'), encoding='utf-8'))
im = Image.new('RGB', (1920, 1500), BG); d = ImageDraw.Draw(im)
T(d, (40, 34), 'ART-COMBAT-08 · 挂点、状态与触发（提案 C）', 'Medium', 40)
T(d, (40, 92), '单位 m，演练惯性系（+X 船出发时航向，+Y 右，+Z 上，UE 方向）；中心 = Field.Patrol，R = Field.PatrolRadius（现装 38 m）。只改信标参数与一个参考点，不改判定、航速、碰撞与存档。', 'Regular', 19, SUB)
# front view (looking along +X)
fx0, fy0, s = 330, 520, 4.6
d.rectangle((40, 150, 620, 880), fill=PANEL); T(d, (60, 166), '正视（沿 +X 看向接应区）', 'Medium', 21, ACC)
d.ellipse((fx0 - 38 * s, fy0 - 38 * s, fx0 + 38 * s, fy0 + 38 * s), outline=DIM, width=2); d.line((fx0 - 6, fy0, fx0 + 6, fy0), fill=DIM); d.line((fx0, fy0 - 6, fx0, fy0 + 6), fill=DIM)
for nm, (yy_, zz) in (('left', (-38, 0)), ('right', (38, 0)), ('top', (0, 38))):
    px, py = fx0 + yy_ * s, fy0 - zz * s; d.ellipse((px - 11, py - 11, px + 11, py + 11), fill=INK); T(d, (px, py - 18 if nm == 'top' else py + 18), {'left': '左 (0, −R, 0)', 'right': '右 (0, +R, 0)', 'top': '顶 (0, 0, +R)'}[nm], 'Regular', 17, INK, 'md' if nm == 'top' else 'ma')
T(d, (fx0, fy0 + 38 * s + 40), '半径 R = 38 m 的判定球；三灯立在球面上', 'Regular', 17, SUB, 'ma')
T(d, (60, 840), '现装只有左 / 右两点（琥珀 / 青绿）；顶灯是新增参考点 range/patrol/0/top', 'Regular', 16, DIM)
# side view with the entry point and the seat field of view
d.rectangle((640, 150, 1880, 880), fill=PANEL); T(d, (660, 166), '侧视（进入判定瞬间，不按比例的 X 轴压缩）', 'Medium', 21, ACC)
cx0, cy0, sx = 1500, 560, 3.4
d.ellipse((cx0 - 38 * sx, cy0 - 38 * sx, cx0 + 38 * sx, cy0 + 38 * sx), outline=DIM, width=2); T(d, (cx0, cy0 + 38 * sx + 12), '接应区（R 38 m）', 'Regular', 16, SUB, 'ma')
d.ellipse((cx0 - 9, cy0 - 38 * sx - 9, cx0 + 9, cy0 - 38 * sx + 9), fill=INK); T(d, (cx0 + 14, cy0 - 38 * sx), '顶灯', 'Regular', 16, INK, 'lm')
ex = cx0 - 38 * sx; d.polygon([(ex + 10, cy0), (ex - 26, cy0 - 9), (ex - 26, cy0 + 9)], fill=WARN); T(d, (ex - 34, cy0 + 16), '船（中心前 38 m 触发）', 'Regular', 16, WARN, 'ra')
for a in (23.7, -23.7): d.line((ex + 10, cy0, ex + 10 + 330 * math.cos(math.radians(a)), cy0 - 330 * math.sin(math.radians(a))), fill=WARN, width=1)
T(d, (cx0 + 140, cy0 + 150), '驾驶座竖向视野 ±23.7°', 'Regular', 15, WARN)
d.line((700, cy0, ex - 30, cy0), fill=DIM, width=1); T(d, (710, cy0 - 26), '航迹 +X（配平导航，横偏 0）', 'Regular', 16, DIM)
T(d, (660, 790), '左 / 右 / 顶灯此刻都在侧向 51° 外：驾驶座窗内看不到；追尾提案中左右灯在画面两侧边缘。', 'Regular', 17, SUB)
T(d, (660, 820), '所以「已进入」的视觉确认放在进入前：灯在最后 1 秒仍在窗内，状态以判定结果切换为常亮（追尾可见）。', 'Regular', 17, SUB)
# table
ty = 910; T(d, (40, ty), '挂点与参数', 'Medium', 24, ACC); ty += 40
for k, (a, b) in enumerate(HK['table']):
    T(d, (40, ty + 30 * k), a, 'Medium', 18, INK); T(d, (430, ty + 30 * k), b, 'Regular', 18, SUB)
im = im.crop((0, 0, 1920, ty + 30 * len(HK['table']) + 40)); im.save(os.path.join(OUTD, 'rv-04-挂点与触发.png'))
print('RV_SHEETS_OK', sorted(os.listdir(OUTD)))
