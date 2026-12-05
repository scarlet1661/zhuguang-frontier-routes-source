# TL26 loaded-cart return A formal (Claude): figures from the author renders (Blender Cycles, CPU) and the placements states.
#   MRF_demo.png   : the 19 demonstration frames from the machinery-door station; beside each frame a plan drawn from the same placements state (cart, pump, castor headings, operator capsule, pivot)
#   MRF_demo.gif   : the same 19 tiles as one loop (1.6 s a step)
#   MRF_detail.png : close-ups with call-outs anchored on the real pieces (each shot rasterised on the CPU with the same camera): both ends of the fixing, hand points, castor steering, floor lock, two material frames
# Usage: python -B mrf_figs.py <work dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from cf_ras import raster
import b2_kit as B
W = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); FB_ = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc', sz)
SH = {s['name']: s for s in json.load(open(j(W, 'mrf_shots.json'), encoding='utf-8'))['shots']}; PL = B.jl(j(W, 'data', 'placements.json')); LO = B.jl(j(W, 'data', 'layout.json')); DM = B.jl(j(W, 'data', 'demo.json')); CK = B.jl(j(W, 'data', 'check.json'))
GE = CK['geometry']; RT = DM['route']; FR = {f['i']: f for f in DM['frames']}; FP = LO['formalParts']; C = B.Pieces(j(W, 'data', 'pieces.npz')); DOOR = 'SM_TL26_DoorMachinery'; MOD = LO['module']['part']; I4 = np.eye(4)
BG = (24, 26, 28); PAN = (32, 35, 38); INK = (236, 236, 232); SUB = (176, 178, 176); YEL = (255, 214, 120); ORG = (255, 150, 70); DARK = (14, 15, 17); BLU = (120, 160, 215); GRN = (110, 215, 130); RED = (255, 96, 80); WALL = (104, 110, 118)
PHC = {'取车': (150, 190, 235), '接泵': (130, 215, 190), '固定': (255, 170, 90), '推回': (240, 215, 110), '锁车': (240, 130, 120)}
C0 = np.array(RT['cartCentreBay'], float); CARTG = tuple(LO['cart']['group']); RIDE = tuple(FP['ride']); MODG = tuple([MOD] + LO['module']['hooks']); MOVERS = CARTG + RIDE + MODG
def carry(p, cp):
    c, s = math.cos(math.radians(cp[2])), math.sin(math.radians(cp[2])); return np.array(cp[:2]) + np.array([[c, s], [-s, c]]) @ (np.array(p[:2], float) - C0)
def hull(P):
    P = sorted(set(map(tuple, np.round(P, 2).tolist())))
    if len(P) < 3: return P
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]
# ---- plan: up = towards the end wall (-X), right = port / pump bay (-Y): the way the door camera sees the room
PW, PH = 300, 282; YL, XT = -190.0, -408.0; K = PW / 234.0; S2 = 3                                   # drawn 3x and reduced
px = lambda x, y: ((YL - y) * K * S2, (x - XT) * K * S2)
def plan_bg():
    im = Image.new('RGB', (PW * S2, PH * S2), PAN); d = ImageDraw.Draw(im); T, O = C.tris(~np.isin(C.part, MOVERS + (DOOR,))); lo, hi = T.min(1), T.max(1)
    m = (hi[:, 0] >= XT) & (lo[:, 0] <= XT + 220) & (lo[:, 1] <= YL) & (hi[:, 1] >= YL - 234) & (hi[:, 2] > 6.0) & (lo[:, 2] < 110.0) & (hi[:, 2] - lo[:, 2] > 4.0)
    for t in T[m]:
        q = [px(v[0], v[1]) for v in t]; d.line(q + [q[0]], fill=WALL, width=3)
    f = F(15 * S2); d.text(px(-404, -236), '端墙', font=f, fill=SUB); d.text(px(-300, -352), '泵柜', font=f, fill=SUB); d.text(px(-214, -252), '舱门', font=f, fill=SUB); d.text(px(-300, -193), '右舷', font=f, fill=SUB); return im
PBG = plan_bg()
def plan(i):
    f = FR[i]; st = {p: np.array(PL['states'][f['state']].get(p, I4), float) for p in MOVERS}; im = PBG.copy(); d = ImageDraw.Draw(im, 'RGBA'); foot = lambda parts: [px(*p) for p in hull(C.tris(np.isin(C.part, parts), st)[0].reshape(-1, 3)[:, :2])]
    d.polygon(foot(MODG), fill=BLU + (150,), outline=BLU); d.polygon(foot(CARTG), outline=INK, fill=(236, 236, 232, 40)); d.line(foot(CARTG) + foot(CARTG)[:1], fill=INK, width=3)
    T, O = C.tris((C.part == FP['yoke']) & (C.piece == 'mr_a_pushbar'), st); P = T.reshape(-1, 3); a = P[np.argmin(P[:, 0] + P[:, 1] * 1e-3)]; b = P[np.argmax(P[:, 0] + P[:, 1] * 1e-3)]
    hb = hull(P[:, :2]); d.polygon([px(*p) for p in hb], fill=ORG, outline=ORG); d.line([px(*p) for p in hb] + [px(*hb[0])], fill=ORG, width=5 if f['yoke'] == 'raised' else 3)
    for cpart, ax in LO['castor']['axisBay'].items():
        w = carry(ax, f['cartPose']); u = np.array(f['castorTrailWorld'][cpart], float); e = w + u * 9.0; d.line([px(*w), px(*e)], fill=GRN, width=4); d.ellipse([px(*e)[0] - 6, px(*e)[1] - 6, px(*e)[0] + 6, px(*e)[1] + 6], fill=GRN)
    lk = carry(LO['floorLock']['at'], f['cartPose']); q = px(*lk); r = 7; d.rectangle([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=YEL if f['floorLock'] == 'set' else None, outline=YEL, width=3)
    o = f['operatorWorld']; q = px(*o); r = 32 * K * S2; d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], outline=YEL, width=4, fill=(255, 214, 120, 46))
    if f['motion'] and 'turn' in str(f['motion']) or i in (4, 5, 14, 15, 16):
        q = px(*RT['pivotWorld']); d.line([q[0] - 9, q[1], q[0] + 9, q[1]], fill=RED, width=4); d.line([q[0], q[1] - 9, q[0], q[1] + 9], fill=RED, width=4)
    return im.resize((PW, PH), Image.LANCZOS)
LUT = [int(round(255.0 * (v / 255.0) ** 2.2)) for v in range(256)] * 3                               # sheets only: one fixed tone curve (gamma 2.2) on the grey frames, which render very light at exposure 0; views/raw keeps the frames as rendered
def raw(name):
    s = SH[name]; im = Image.open(j(W, 'views', 'raw', 'M1_%s_%s_%s.png' % (name, s['kind'], s['tags'][0]))).convert('RGB'); assert im.size == (1280, 720), im.size; return im.point(LUT) if s['kind'] == 'grey' else im
TW, TH, IW, IH = 1100, 502, 800, 450
def tile(i):
    f = FR[i]; t = Image.new('RGB', (TW, TH), PAN); t.paste(raw('door_%02d' % i).resize((IW, IH), Image.LANCZOS), (0, 0)); t.paste(plan(i), (IW, 0)); d = ImageDraw.Draw(t); c = PHC[f['phase']]
    d.rectangle([0, 0, 150, 44], fill=DARK); d.text((10, 4), '%02d' % i, font=FB_(28), fill=c); d.text((56, 6), f['phase'], font=FB_(26), fill=c)
    y = PH + 8; rows = (('叉架', '提起 28 cm，销住' if f['yoke'] == 'raised' else '放下', ORG), ('驻车脚撑', '踩下，顶住甲板' if f['floorLock'] == 'set' else '抬起', YEL), ('泵', '在车上' if f['loaded'] else ('转移中' if i in (8, 9, 10) else '在泵柜内'), BLU),
                        ('车', '入坞锁住' if (i in (1, 7, 8, 9, 10, 11, 12, 18, 19)) else '脚踏松开，走行中', INK))
    for k, (a, b, col) in enumerate(rows): d.text((IW + 10, y + k * 39), a, font=FB_(22), fill=col); d.text((IW + 112, y + k * 39), b, font=F(22), fill=INK)
    d.rectangle([0, IH, IW - 1, TH - 1], fill=DARK); d.text((10, IH + 9), f['caption'], font=F(24), fill=INK); return t
def demo():
    tiles = [tile(i) for i in sorted(FR)]; G = 14; cols = 4; rows = 5; HEAD = 96; FOOT = 136; Wd = cols * TW + (cols + 1) * G; Hd = HEAD + rows * (TH + G) + FOOT; sheet = Image.new('RGB', (Wd, Hd), BG); d = ImageDraw.Draw(sheet)
    d.text((G, 14), '汐原「听澜」TL-26 机务舱 · A 升降叉架：一个人取车 → 接泵 → 固定 → 推回 → 锁车（19 步连续演示，舱门机位，灰模，橙色 = 本批新增件）', font=FB_(42), fill=INK)
    for k, t in enumerate(tiles): sheet.paste(t, (G + (k % cols) * (TW + G), HEAD + (k // cols) * (TH + G)))
    x0, y0 = G + 3 * (TW + G), HEAD + 4 * (TH + G); d.rectangle([x0, y0, x0 + TW - 1, y0 + TH - 1], fill=PAN); f = F(25); nar = RT['narrowest']; y = y0 + 14
    d.text((x0 + 16, y), '平面图图例（由同一机构状态绘出，上 = 端墙，右 = 泵柜）', font=FB_(26), fill=YEL); y += 46
    for col, txt in ((INK, '白框：检修车外廓'), (BLU, '蓝：泵组（柜内 / 转移 / 车上）'), (ORG, '橙线：叉架顶杆 = 推把（粗 = 已提起）'), (GRN, '绿线：脚轮拖曳方向（画长了，实长 1.5 cm）'), (YEL, '黄圈：操作人胶囊 r 32（渲染里不画，会挡镜头）；黄方块：驻车脚撑（实心 = 踩下）'), (RED, '红十字：转向中心（世界 %.0f, %.0f）' % tuple(RT['pivotWorld']))):
        d.rectangle([x0 + 18, y + 8, x0 + 40, y + 26], fill=col); d.text((x0 + 52, y), txt, font=f, fill=INK); y += 40
    d.text((x0 + 16, y + 6), '最窄 %.1f cm：操作人后背 对 右舷隔离龛口（航向 %.1f°）' % (nar['clearanceCm'], nar['pose'][2]), font=f, fill=INK); d.text((x0 + 16, y + 46), '车体最近 %.2f cm：扳杆握柄 对 泵柜口下沿（航向 %.1f°）' % (nar['cart']['cm'], nar['cart']['pose'][2]), font=f, fill=INK)
    d.text((x0 + 16, y + 86), '19 帧车体与舱体 0 交叉；各帧实测间隙见 data/check.json', font=f, fill=SUB)
    y = HEAD + rows * (TH + G) + 6; f = F(28); ho = GE['hold']; wl = ho['wheelContactLine']['centroidInsideDockEndWheelsAtStopCm']
    d.text((G, y), '路线与选稿相同：退 %.0f cm → 绕转向中心原地转 90°（人走半径 55 cm 圆弧，退进开着的门洞）→ 直推 %.0f cm → 15 cm 入坞。四只固定轮换成万向脚轮（拖距 1.5 cm，整圈回转离端墙 / 柜面最近 %.2f cm）；行走高度不变，两端对接与升降沿用已验收状态。'
           % (RT['backOffCm'], abs(RT['finalStraightVector'][0]), ho['castors']['toFixedRoomOverFullCircleCm']['bayDock']['minCm']), font=f, fill=INK)
    d.text((G, y + 40), '顺序要求不变：先入坞锁住再抽泵。泵停在止挡时重心在柜端轮线内 %.2f cm（原固定轮 %.2f cm，脚轮朝内拖时变小）。叉架只管泵的上部（防倾、防滑向人），不压托盘；泵的质量底本未定义，重心为等密度估算。' % (wl['castorsTrailingIn'], wl['accepted']), font=f, fill=INK)
    d.text((G, y + 80), '作者渲染（Blender Cycles，CPU，64 采样），不是客户端画面；图里的灰模帧统一过一条固定色阶（gamma 2.2）压暗，views/raw 是原始帧。installed / unrealVerified / gpuVerified 均为 false。', font=f, fill=SUB)
    os.makedirs(j(W, 'views'), exist_ok=True); sheet.save(j(W, 'views', 'MRF_demo.png')); print('MRF_demo.png', sheet.size)
    gf = [t.resize((880, 402), Image.LANCZOS).quantize(colors=160, method=Image.MEDIANCUT, dither=Image.NONE) for t in tiles]
    gf[0].save(j(W, 'views', 'MRF_demo.gif'), save_all=True, append_images=gf[1:], duration=[1600] * 18 + [3200], loop=0, optimize=False); print('MRF_demo.gif', os.path.getsize(j(W, 'views', 'MRF_demo.gif')))
# ---- close-ups: call-outs anchored on the visible pixels of the named piece (optionally of one part)
CALL = {'c_fix_low': [('mr_a_pushbar', None, 'm', '叉架放下：顶杆高 76，叉口在泵拉手下方 3 cm 以上', (-420, -120)), ('mr_a_sleeve', None, 'm', '套管焊在踏板端立柱上', (-330, 60))],
        'c_fix_up': [('mr_a_fork_prong', None, 'r', '上端：叉口托住泵拉手、卡住前杆', (-300, 150)), ('mr_a_sleeve', None, 't', '下端：套管上的弹簧销把立杆锁住（近看见第四格）', (40, 70)), ('mr_a_pushbar', None, 'r', '顶杆升到 104 = 推把', (-520, -30))],
        'c_fork': [('mr_a_fork_prong', None, 'm', '前叉齿：挡在泵拉手前', (60, 110)), ('mq_m_handle', None, 'm', '泵拉手（管 r 1.8）在托垫上方 0.29', (-330, -170)), ('mq_m_front_bar', None, 'm', '前杆：后叉齿卡在它后面', (70, -90))],
        'c_socket': [('mr_a_upright', None, 't', '立柱：提起后仍插在套管里 18 cm', (-560, 20)), ('mr_a_pin', None, 'm', '弹簧销（z 52）', (70, -10)), ('mr_a_sleeve', None, 'm', '套管 z 12…56', (-330, 60)), ('mr_a_lock_plate', None, 'm', '驻车脚撑踏板', (-60, -80))],
        'c_castor_straight': [('mrf_c_wheel_rnd', 'SM_TL26_CartCastorPedalLever', 'm', '直退：轮拖在转轴后面，四只同向', (-430, 70))],
        'c_castor_turn': [('mrf_c_wheel_rnd', 'SM_TL26_CartCastorPedalLever', 'm', '转向：每只轮各自摆到切线方向', (-460, 70)), ('mrf_c_wheel_rnd', 'SM_TL26_CartCastorPedalFar', 'm', '转轴在底架四角（0.25 cm 入管为轴承）', (40, -110))],
        'c_lock_up': [('mr_a_lock_pad', None, 'm', '抬起：脚垫离甲板 2.5 cm', (60, 40)), ('mr_a_lock_plate', None, 'm', '黄色踏板（脚踩在这里）', (60, -70))],
        'c_lock_set': [('mr_a_lock_pad', None, 'm', '踩下 2.3 cm：脚垫顶住甲板', (60, 40)), ('mr_a_lock_body', None, 'm', '导套在踏板端底管上，坞锁脚踏旁', (-470, -40))]}
CAPD = {'c_fix_low': '固定前（第 11 步）：泵已落座，叉架还在下位', 'c_fix_up': '固定后（第 12 步）：扣具两端 —— 上端叉口、下端弹簧销', 'c_fork': '上端近看：叉口与泵拉手、前杆', 'c_socket': '下端近看：套管、弹簧销、立柱',
        'c_hand': '手柄受力点（第 13 步，操作人眼位）：双手握顶杆', 'c_castor_straight': '脚轮 · 直退 25 cm（第 13 步，门洞低机位）', 'c_castor_turn': '脚轮 · 原地转向到 60°（第 15 步，同一机位）',
        'c_lock_up': '锁车前（第 18 步）：已入端墙坞，脚撑未踩', 'c_lock_set': '锁车（第 19 步）：脚撑踩下', 'look_fix': '材质预览 · 固定后（第 12 步）', 'look_parked': '材质预览 · 锁车后操作人眼位（第 19 步）'}
def ras(name):
    s = SH[name]; xf = {DOOR: [[1, 0, 0, 0], [0, 1, 0, -93.0], [0, 0, 1, 0], [0, 0, 0, 1]]}; xf.update(PL['states'][s['xf']]); return raster(j(W, 'data', 'pieces.npz'), s['eye'], s['target'], s['hfov'], 1280, 720, xf=xf)
def proj(name, p):                                                                                 # ship frame is the left-handed UE one (X fore, Y starboard, Z up): screen right = up x forward
    s = SH[name]; e = np.array(s['eye'], float); f = np.array(s['target'], float) - e; f /= np.linalg.norm(f); r = np.cross([0, 0, 1.0], f); r /= np.linalg.norm(r); u = np.cross(f, r); v = np.array(p, float) - e; t = math.tan(math.radians(s['hfov']) / 2)
    return 640 + (v @ r) / (v @ f) / t * 640, 360 - (v @ u) / (v @ f) / t * 640
def label(d, x, y, text, off, f):
    tw = f.getlength(text); tx = min(max(x + off[0], 8), 1280 - tw - 12); ty = min(max(y + off[1], 8), 720 - 44); ex = tx + (tw / 2 if abs(tx + tw / 2 - x) < tw / 2 else (0 if tx > x else tw)); ey = ty + (36 if ty < y else 0)
    d.line([(x, y), (ex, ey)], fill=DARK, width=5); d.line([(x, y), (ex, ey)], fill=YEL, width=2); d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=YEL, outline=DARK, width=2); d.rectangle([tx - 8, ty - 2, tx + tw + 8, ty + 38], fill=DARK); d.text((tx, ty), text, font=f, fill=YEL)
def closeup(name):
    im = raw(name); d = ImageDraw.Draw(im); f = FB_(26)
    if name in CALL:
        r = ras(name); FBf = r['FB']; fpc = np.asarray(r['piece']); fpt = np.asarray(r['part'])
        for pc, part, side, text, off in CALL[name]:
            sel = (fpc == pc) if part is None else ((fpc == pc) & (fpt == part)); ys, xs = np.nonzero((FBf >= 0) & np.isin(FBf, np.flatnonzero(sel)))
            if len(xs) < 12: print('   no anchor', name, pc, len(xs)); continue
            m = {'l': xs <= np.percentile(xs, 20), 'r': xs >= np.percentile(xs, 80), 't': ys <= np.percentile(ys, 20), 'b': ys >= np.percentile(ys, 80)}.get(side, np.ones(len(xs), bool))
            cx, cy = np.median(xs[m]), np.median(ys[m]); k = int(np.argmin((xs[m] - cx) ** 2 + (ys[m] - cy) ** 2)); label(d, int(xs[m][k]), int(ys[m][k]), text, off, f)
    if name == 'c_hand':                                                                             # hand points: shoulder width about the operator's standing line, on the push bar (bay x -290 +- 22, y -299, z 104; facing -Y in the left-handed frame the right hand is at +X), carried to the frame's cart pose
        fr = FR[SH[name]['demoFrame']]; pb = LO['yoke']['pushBar']; ho = GE['hold']['hands']
        for dx, text, off in ((22.0, '右手', (80, -120)), (-22.0, '左手', (-260, -120))):
            w = carry([-290.0 + dx, pb['y']], fr['cartPose']); x, y = proj(name, [w[0], w[1], pb['zRaised']]); d.ellipse([x - 26, y - 26, x + 26, y + 26], outline=YEL, width=5); label(d, int(x), int(y) - 26, text + '：握在顶杆上，高 %.0f' % ho['heightCm'], off, f)
        t = '推力走车架：顶杆 → 立柱 → 套管 → 踏板端立柱 → 底架 → 脚轮（不经过泵）'; tw = f.getlength(t); d.rectangle([20, 660, 36 + tw, 704], fill=DARK); d.text((28, 662), t, font=f, fill=YEL)
    return im
def steer_panel(size):
    Wp, Hp = size; im = Image.new('RGB', (Wp, Hp), PAN); d = ImageDraw.Draw(im); d.text((18, 12), '脚轮转向（平面，绿线 = 拖曳方向，画长了）', font=FB_(26), fill=YEL); kk = 3.0; sub = (('直退 25 cm', 13), ('载泵转向 30°→60°', 15), ('空车回转', 4))
    for n, (ttl, i) in enumerate(sub):
        f = FR[i]; ox, oy = 30 + n * (Wp - 40) // 3, 70; cw = (Wp - 40) // 3 - 20; cx, cy = ox + cw / 2, oy + 250
        th = math.radians(f['cartPose'][2]); c, s = math.cos(th), math.sin(th); Rm = np.array([[c, s], [-s, c]]); Pw = lambda b: (cx - (Rm @ (np.array(b, float) - C0))[1] * kk, cy + (Rm @ (np.array(b, float) - C0))[0] * kk)
        box = [(-352, -341), (-248, -341), (-248, -297), (-352, -297)]; d.line([Pw(b) for b in box] + [Pw(box[0])], fill=INK, width=3); a, b = Pw((-351.2, -299)), Pw((-248.8, -299)); d.line([a, b], fill=ORG, width=6)
        for cpart, ax in LO['castor']['axisBay'].items():
            u = np.array(f['castorTrailWorld'][cpart], float); q = Pw(ax); e = (q[0] - u[1] * 26, q[1] + u[0] * 26); d.line([q, e], fill=GRN, width=5); d.ellipse([e[0] - 8, e[1] - 8, e[0] + 8, e[1] + 8], fill=GRN); d.ellipse([q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4], fill=INK)
        if i in (15, 4):
            pv = np.array(RT['pivotWorld'], float) - np.array(f['cartPose'][:2]); q = (cx - pv[1] * kk, cy + pv[0] * kk); d.line([q[0] - 10, q[1], q[0] + 10, q[1]], fill=RED, width=4); d.line([q[0], q[1] - 10, q[0], q[1] + 10], fill=RED, width=4)
        d.text((ox, oy), '第 %d 步 · %s' % (i, ttl), font=F(24), fill=INK); d.text((ox, Hp - 100), '自转 ' + ' / '.join('%.0f' % f['castorOwnDeg'][cp] for cp in LO['castor']['axisBay']) + '°', font=F(20), fill=SUB)
    d.text((18, Hp - 62), '自转角顺序：柜端远侧 / 柜端扳杆侧 / 踏板端远侧 / 踏板端扳杆侧。红十字 = 转向中心。', font=F(21), fill=SUB); d.text((18, Hp - 34), '四只都不带方向锁；换向时轮子先摆过去的瞬态未建模。', font=F(21), fill=SUB); return im
def detail():
    order = ['c_fix_low', 'c_fix_up', 'c_fork', 'c_socket', 'c_hand', 'c_castor_straight', 'c_castor_turn', 'STEER', 'c_lock_up', 'c_lock_set', 'look_fix', 'look_parked']; cw, ch = 1120, 630; G = 14; cols = 4; HEAD = 96; CAPH = 46; FOOT = 140
    Wd = cols * cw + (cols + 1) * G; Hd = HEAD + 3 * (ch + CAPH + G) + FOOT; sheet = Image.new('RGB', (Wd, Hd), BG); d = ImageDraw.Draw(sheet)
    d.text((G, 14), '汐原「听澜」TL-26 机务舱 · A 升降叉架正式件：扣具两端 · 手柄受力点 · 脚轮转向 · 锁车（灰模，橙色 = 本批新增件；末两格为材质预览）', font=FB_(42), fill=INK)
    for k, nm in enumerate(order):
        x, y = G + (k % cols) * (cw + G), HEAD + (k // cols) * (ch + CAPH + G); im = steer_panel((cw, ch)) if nm == 'STEER' else closeup(nm).resize((cw, ch), Image.LANCZOS); sheet.paste(im, (x, y))
        d.text((x + 4, y + ch + 6), '脚轮各步的朝向（由机构状态绘出，不是渲染）' if nm == 'STEER' else CAPD[nm], font=F(27), fill=SUB)
    y = HEAD + 3 * (ch + CAPH + G) + 4; sp = CK['split']; f = F(28)
    d.text((G, y), '改件：SM_TL26_ServiceCart 重发（去掉 4 只固定轮和轮柱 %d 面，加套管 / 支座 / 弹簧销 / 脚撑导套）；新增 6 件：CartYoke、CartFloorLock、四只 CartCastor。新增三角 %d，对底本车净增 %+d。'
           % (CK['fbx']['SM_TL26_ServiceCart']['polygonsRemoved'], GE['newTriangles'], sp['triangleDelta']), font=f, fill=INK)
    d.text((G, y + 40), '舱体 Interior_Crew、锁钩、升降件和泵组不动。作者渲染（Blender Cycles，CPU，64 采样），不是客户端画面；灰模帧统一过一条固定色阶（gamma 2.2）压暗，views/raw 是原始帧。', font=f, fill=SUB)
    d.text((G, y + 80), '引线锚在同机位 CPU 光栅里该件的可见像素上；手部圈位由机位投影算出。installed / unrealVerified / gpuVerified 均为 false。', font=f, fill=SUB)
    sheet.save(j(W, 'views', 'MRF_detail.png')); print('MRF_detail.png', sheet.size)
if __name__ == '__main__':
    what = sys.argv[2] if len(sys.argv) > 2 else 'all'
    if what in ('all', 'demo'): demo()
    if what in ('all', 'detail'): detail()
    if what == 'tile': a = tile(4); b = tile(5); sh = Image.new('RGB', (TW, TH * 2 + 6), BG); sh.paste(a, (0, 0)); sh.paste(b, (0, TH + 6)); sh.save(j(W, 'views', 'ras', 'tile_test.png')); print('tile test')
    if what == 'plan':                                                                               # plans only (before the renders are there)
        ims = [plan(i) for i in sorted(FR)]; sh = Image.new('RGB', (PW * 7 + 8, PH * 3 + 4), BG)
        for k, im in enumerate(ims): sh.paste(im, ((k % 7) * (PW + 1), (k // 7) * (PH + 1)))
        sh.paste(steer_panel((1120, 630)).resize((PW * 2, int(630 * PW * 2 / 1120))), (5 * (PW + 1), 2 * (PH + 1))); os.makedirs(j(W, 'views', 'ras'), exist_ok=True); sh.save(j(W, 'views', 'ras', 'plans.png')); print('plans', sh.size)
