# 北辰 neighbour hangar (MAIN644): ship-fit table + section sheet + master plan (site UE m, top view x right / +y down).
# Ships (installed data only):  C-03 雪鸮 = Content/Vessels/C03/bindings.json (outerSkin, cargo lift + ramps t1, airlock stair t1; the t1 extents come from the
#   frozen MAIN640 package data/c03-footprint.json);  K-01 红隼 = the runtime surface hull bounds the game logs (SURFACE_HULL, BridgeFreight639 native log,
#   2026-11-18) - an axis box; K-01 has no deployable stair or cargo lift in SourceData/RuntimeCabin/ship.json (BoardingPressureDoor only) -> its loading
#   envelope is left blank. Cart = MAIN643 E-L1 (1.70 m square sweep).  Large ship for the off-station dock = ASSUMED 80 x 24 m (dashed).
# Usage: python c1_drawings.py <scene dir> <hangar dir> <out dir>
import os, sys, json, math, hashlib, re, numpy as np
from PIL import Image, ImageDraw, ImageFont
SCN, HG, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); F = lambda s: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', s)
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
L = json.load(open(os.path.join(HG, 'layout.json'), encoding='utf-8')); X0, X1, Y0, Y1 = L['dimensions']['outer']; IX0, IX1, IY0, IY1 = L['dimensions']['inner']; DECK = L['dimensions']['deckTopM']; ROOF = L['dimensions']['roofUndersideM']
OPEN_W, OPEN_H = L['dimensions']['openingClearM']['width'], L['dimensions']['openingClearM']['height']; DEPTH = L['dimensions']['innerClearM']['depth']; AXIS_Y = (IY0 + IY1) / 2
BIND = os.path.join(LAB, 'Content', 'Vessels', 'C03', 'bindings.json'); SK = np.array(json.load(open(BIND, encoding='utf-8'))['scene']['outerSkin']['vertices'], float) / 100.0
C3F = json.load(open(os.path.join(GA, 'ART-LAYOUT-634-port-berths', 'candidate-yard-markings-p0', 'data', 'c03-footprint.json'), encoding='utf-8')); LP = C3F['loadingPartsSiteM']
LOG = os.path.join(LAB, 'Automation', 'Evidence', 'BridgeFreight639', 'native', '20261118-182804', 'UserData', 'Saved', 'Logs', 'WayfarerCandidate.log')
line = [l for l in open(LOG, encoding='utf-8', errors='replace') if 'SURFACE_HULL min=' in l][0]; nums = [float(v) for v in re.findall(r'[-\d.]+(?=\s|$)', line.replace('Y=', ' ').replace('Z=', ' ').replace('X=', ' ').replace('max=', ' '))[-6:]]
K1 = {'min': np.array(nums[:3]) / 100.0, 'max': np.array(nums[3:]) / 100.0}; K1['size'] = K1['max'] - K1['min']
GROUND_C3 = 2.60; GROUND_K1 = -K1['min'][2]                                             # ship origin height above the pad (C-03 ground z -260 cm; K-01 hull bottom)
C3 = {'L': float(np.ptp(SK[:, 0])), 'W': float(np.ptp(SK[:, 1])), 'H': float(SK[:, 2].max()) + GROUND_C3}; KK = {'L': float(K1['size'][0]), 'W': float(K1['size'][1]), 'H': float(K1['size'][2])}
CART = 1.70
def RECT(dr, box, **kw):
    (a, b), (c, e2) = box; dr.rectangle([min(a, c), min(b, e2), max(a, c), max(b, e2)], **kw)
# parked poses: nose 2.0 m from the back wall, on the hangar axis, yaw 0 (nose +x)
o3 = (IX1 - 2.0 - float(SK[:, 0].max()), AXIS_Y); ok = (IX1 - 2.0 - float(K1['max'][0]), AXIS_Y)
lift_out = -min(LP['SM_C03_CargoLift_RampGround']['extent'][2], LP['SM_C03_CargoLift_Platform']['extent'][2]); stair_out = LP['SM_C03_AirlockStair_Lower']['extent'][3]
c3_lift_edge_y = AXIS_Y - lift_out; c3_stair_y = AXIS_Y + stair_out
FIT = {
 'C03 雪鸮': {'size': [round(C3['L'], 2), round(C3['W'], 2), round(C3['H'], 2)], 'source': 'Content/Vessels/C03/bindings.json (%s…) outerSkin; lift / ramps / stair t1 from candidate-yard-markings-p0 data/c03-footprint.json' % sha(BIND)[:12],
            'door': {'pass': OPEN_W > C3['W'] and OPEN_H > C3['H'], 'sideClearM': round((OPEN_W - C3['W']) / 2, 2), 'headClearM': round(OPEN_H - C3['H'], 2)},
            'park': {'pass': DEPTH >= C3['L'] + 2.0, 'noseToBackWallM': 2.0, 'tailInsideOpeningM': round(o3[0] + float(SK[:, 0].min()) - IX0, 2), 'underRoofM': round(ROOF - DECK - C3['H'], 2)},
            'load': {'pass': (c3_lift_edge_y - IY0) >= CART and (IY1 - c3_stair_y) > 0, 'liftWorkWidthFromAxisM': round(lift_out, 2), 'liftFlapToSouthWallM': round(c3_lift_edge_y - IY0, 2), 'cartSweepM': CART, 'cartSpareEachSideM': round((c3_lift_edge_y - IY0 - CART) / 2, 2),
                     'stairFootToNorthWallM': round(IY1 - c3_stair_y, 2), 'doorsOpenOverheadM': 4.66},
            'decidingNarrowest': '货梯着地翻板外缘 到 南墙 %.2f m（搬运车扫掠 1.70 m，每侧余 %.2f m）' % (c3_lift_edge_y - IY0, (c3_lift_edge_y - IY0 - CART) / 2)},
 'K01 红隼': {'size': [round(KK['L'], 2), round(KK['W'], 2), round(KK['H'], 2)], 'source': 'runtime SURFACE_HULL bounds, Automation/Evidence/BridgeFreight639/native/20261118-182804/UserData/Saved/Logs/WayfarerCandidate.log (%s…)' % sha(LOG)[:12],
            'door': {'pass': OPEN_W > KK['W'] and OPEN_H > KK['H'], 'sideClearM': round((OPEN_W - KK['W']) / 2, 2), 'headClearM': round(OPEN_H - KK['H'], 2)},
            'park': {'pass': DEPTH >= KK['L'] + 2.0, 'noseToBackWallM': 2.0, 'tailInsideOpeningM': round(ok[0] + float(K1['min'][0]) - IX0, 2), 'underRoofM': round(ROOF - DECK - KK['H'], 2)},
            'load': {'pass': None, 'note': 'no deployable stair or cargo lift in SourceData/RuntimeCabin/ship.json (BoardingPressureDoor + AirlockCollar only); boarding side +y inferred from the installed pads (北辰 S0 connector and 石脊 walk guide both on +y); hull side to the north wall %.2f m' % (IY1 - (AXIS_Y + K1['max'][1]))},
            'decidingNarrowest': '库门两侧各 %.2f m（船宽 %.2f m 对 20 m 净宽）；装卸包络缺数据，留空' % ((OPEN_W - KK['W']) / 2, KK['W'])}}
# ---------------------------------------------------------------- section sheet
W, H = 1900, 1180; sh = Image.new('RGB', (W, H), (18, 24, 28)); d = ImageDraw.Draw(sh, 'RGBA')
d.text((24, 14), '北辰邻库 · 船型适配剖面（灰盒，站点 UE 米）', font=F(26), fill=(240, 240, 240)); d.text((24, 52), '实线 = 现装实测包络；红隼只有引擎记录的船体外廓盒，货梯 / 登船包络无数据留空；搬运车扫掠取 MAIN643 的 1.70 m', font=F(15), fill=(170, 180, 186))
# (a) cross-section through the C-03 lift, looking +x (towards the back wall): UE +y is to the RIGHT
S1 = 26.0; ox, oy = 90, 640; PA = lambda y, z: (ox + (y - (IY0 - 2)) * S1, oy - (z - DECK) * S1)
d.text((ox, 96), '(a) 横剖面：过雪鸮货梯（x = %.1f），朝后墙看（右 = +y 北墙）' % (o3[0] - 7.6), font=F(17), fill=(230, 230, 230))
RECT(d, [PA(IY0 - 1, DECK - 0.8), PA(IY1 + 1, DECK)], fill=(110, 112, 116)); RECT(d, [PA(IY0 - 1, DECK), PA(IY0, ROOF)], fill=(110, 112, 116)); RECT(d, [PA(IY1, DECK), PA(IY1 + 1, ROOF)], fill=(110, 112, 116)); RECT(d, [PA(IY0 - 1.5, ROOF), PA(IY1 + 1.5, ROOF + 1)], fill=(110, 112, 116))
d.line([PA(IY0, DECK + OPEN_H), PA(IY1, DECK + OPEN_H)], fill=(255, 210, 120), width=2); d.text(PA(IY1 - 6.5, DECK + OPEN_H + 0.7), '门楣下沿（开口净高 %.0f m）' % OPEN_H, font=F(14), fill=(255, 210, 120))
yz = SK[:, [1, 2]] + np.array([AXIS_Y, DECK + GROUND_C3])
def hull2(pts):
    pts = sorted(set((round(float(a), 3), round(float(b), 3)) for a, b in pts)); cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]
d.polygon([PA(*p) for p in hull2(yz)], fill=(80, 220, 255, 70), outline=(80, 220, 255))
RECT(d, [PA(AXIS_Y + K1['min'][1], DECK), PA(AXIS_Y + K1['max'][1], DECK + KK['H'])], outline=(255, 255, 255))
for x0_ in np.arange(AXIS_Y + K1['min'][1], AXIS_Y + K1['max'][1], 0.8): d.line([PA(x0_, DECK + KK['H']), PA(min(x0_ + 0.4, AXIS_Y + K1['max'][1]), DECK + KK['H'])], fill=(18, 24, 28), width=2)
RECT(d, [PA(c3_lift_edge_y, DECK), PA(AXIS_Y - LP['SM_C03_CargoLift_Platform']['extent'][3] * -1 if False else AXIS_Y - 5.0, DECK + 0.08)], fill=(255, 110, 40))
RECT(d, [PA(c3_lift_edge_y - CART, DECK), PA(c3_lift_edge_y, DECK + 1.5)], outline=(120, 255, 160), width=2); d.text(PA(c3_lift_edge_y - CART - 0.1, DECK + 2.6), '搬运车 1.70', font=F(13), fill=(120, 255, 160))
d.polygon([PA(AXIS_Y + LP['SM_C03_AirlockStair']['extent'][2], DECK + 2.35), PA(c3_stair_y, DECK), PA(c3_stair_y - 0.3, DECK)], fill=(170, 140, 255))
def dim(p0, p1, txt, col=(255, 255, 255), off=(0, -22)):
    d.line([p0, p1], fill=col, width=2)
    for p in (p0, p1): d.line([(p[0], p[1] - 6), (p[0], p[1] + 6)], fill=col, width=2)
    d.text(((p0[0] + p1[0]) / 2 - 60 + off[0], (p0[1] + p1[1]) / 2 + off[1]), txt, font=F(14), fill=col)
dim(PA(IY0, DECK - 2.2), PA(IY1, DECK - 2.2), '库门 / 库内净宽 %.0f m' % OPEN_W); dim(PA(IY0, DECK - 3.6), PA(c3_lift_edge_y, DECK - 3.6), '翻板 到 南墙 %.2f m（最窄）' % (c3_lift_edge_y - IY0), (255, 170, 120), (30, 6))
dim(PA(c3_lift_edge_y, DECK - 4.9), PA(AXIS_Y, DECK - 4.9), '货梯作业宽 %.2f m（船轴起）' % lift_out, (255, 170, 120), (20, 6)); dim(PA(c3_stair_y, DECK - 3.6), PA(IY1, DECK - 3.6), '梯脚 到 北墙 %.2f' % (IY1 - c3_stair_y), (190, 170, 255), (40, 6))
d.text(PA(AXIS_Y - 3.6, DECK + C3['H'] + 0.6), '雪鸮 宽 %.2f 高 %.2f' % (C3['W'], C3['H']), font=F(14), fill=(120, 225, 255)); d.text(PA(AXIS_Y - 3.2, DECK + KK['H'] - 1.2), '红隼盒 宽 %.2f 高 %.2f' % (KK['W'], KK['H']), font=F(14), fill=(255, 255, 255))
d.text(PA(IY0 + 0.3, ROOF - 0.9), '南墙', font=F(14), fill=(200, 200, 200)); d.text(PA(IY1 - 2.4, ROOF - 0.9), '北墙', font=F(14), fill=(200, 200, 200))
# (b) long section on the axis, x to the right (opening on the left)
S2 = 15.5; bx, by = 1010, 640; PB = lambda x, z: (bx + (x - (X0 - 14)) * S2, by - (z - DECK) * S2)
d.text((bx, 96), '(b) 纵剖面：库轴 y = %.1f（左 = 开口 / 进港来向）' % AXIS_Y, font=F(17), fill=(230, 230, 230))
RECT(d, [PB(X0 - 12, DECK - 0.8), PB(X1, DECK)], fill=(110, 112, 116)); RECT(d, [PB(IX1, DECK), PB(X1, ROOF)], fill=(110, 112, 116)); RECT(d, [PB(X0 - 0.5, ROOF), PB(X1 + 0.5, ROOF + 1)], fill=(110, 112, 116)); RECT(d, [PB(X0 - 0.8, DECK + OPEN_H), PB(X0, ROOF + 1)], fill=(60, 62, 66))
xz = SK[:, [0, 2]] + np.array([o3[0], DECK + GROUND_C3]); d.polygon([PB(*p) for p in hull2(xz)], fill=(80, 220, 255, 70), outline=(80, 220, 255))
RECT(d, [PB(ok[0] + K1['min'][0], DECK), PB(ok[0] + K1['max'][0], DECK + KK['H'])], outline=(255, 255, 255))
dim(PB(IX0, DECK - 2.2), PB(IX1, DECK - 2.2), '库内净深 %.0f m（开口内沿 → 后墙）' % DEPTH); dim(PB(IX1 - 2.0, DECK + 9.2), PB(IX1, DECK + 9.2), '2.0', (255, 255, 255), (52, -20))
dim(PB(o3[0] + SK[:, 0].min(), DECK - 3.8), PB(o3[0] + SK[:, 0].max(), DECK - 3.8), '雪鸮长 %.2f m' % C3['L'], (120, 225, 255), (30, 6)); dim(PB(ok[0] + K1['min'][0], DECK - 5.4), PB(ok[0] + K1['max'][0], DECK - 5.4), '红隼长 %.2f m' % KK['L'], (255, 255, 255), (30, 6))
dim(PB(X0 - 12, DECK + 1.0), PB(X0, DECK + 1.0), '前坪 12 m', (200, 200, 200), (20, -22))
# table
ty = 790; d.text((24, ty), '逐船判断（按已装数据）', font=F(20), fill=(240, 240, 240)); ty += 36
hdr = ['船型（长 × 宽 × 高）', '过库门', '停妥', '装卸', '决定结果的最窄处']; cx = [24, 300, 520, 760, 1000]
for i, h_ in enumerate(hdr): d.text((cx[i], ty), h_, font=F(16), fill=(170, 180, 186))
ty += 30
mark = lambda b: ('可以', (120, 255, 160)) if b else (('待定', (255, 210, 120)) if b is None else ('不行', (255, 110, 110)))
for nm, f in FIT.items():
    sz = '%s（%.2f × %.2f × %.2f）' % (nm, *f['size']); d.text((cx[0], ty), sz, font=F(16), fill=(240, 240, 240))
    for i, k in enumerate(('door', 'park', 'load')):
        t, c = mark(f[k]['pass']); extra = {'door': ' 侧 %.2f / 顶 %.2f' % (f['door']['sideClearM'], f['door']['headClearM']), 'park': ' 鼻距后墙 2.0', 'load': ''}[k]
        d.text((cx[i + 1], ty), t + extra, font=F(16), fill=c)
    d.text((cx[4], ty), f['decidingNarrowest'], font=F(15), fill=(230, 230, 230)); ty += 34
d.text((24, ty + 10), '雪鸮货门全开在头顶（最低离地 4.66 m，不占地面）；登船梯落北侧，梯脚距北墙 %.2f m。红隼登船门在右舷（+y，按北辰 S0 连接廊和石脊步行引导推定），船侧到北墙 %.2f m；现装数据没有它的登船梯 / 货梯机构。' % (IY1 - c3_stair_y, IY1 - (AXIS_Y + K1['max'][1])), font=F(14), fill=(200, 205, 210))
d.text((24, ty + 36), '库门净宽 %.0f m × 净高 %.0f m；库内净深 %.0f m、净宽 %.0f m、净高 %.0f m；本轮为外观灰盒，关闭运营，不含停泊 / 碰撞 / 装卸逻辑。' % (OPEN_W, OPEN_H, DEPTH, IY1 - IY0, ROOF - DECK), font=F(14), fill=(200, 205, 210))
sh.save(os.path.join(OUT, 'neighbour-hangar-sections.png'))
# ---------------------------------------------------------------- master plan
Z = np.load(os.path.join(SCN, 'scene.npz'), allow_pickle=True); bt, bi, bs = Z['b_tris'] / 100.0, Z['b_inst'], Z['b_slot']; HT = np.load(os.path.join(HG, 'hangar_tris_m.npy'))
S = 2.2; PX0, PX1, PY0, PY1 = -175, 300, -140, 248; PW, PH = int((PX1 - PX0) * S), int((PY1 - PY0) * S)
im = Image.new('RGB', (PW, PH), (40, 44, 48)); q = ImageDraw.Draw(im, 'RGBA'); P = lambda x, y: ((x - PX0) * S, (y - PY0) * S)
RECT(q, [P(-500, -45), P(500, 45)], fill=(80, 140, 255, 28)); q.text(P(-172, -43), 'S0 进近走廊 |y| < 45 m（W04 契约净空）', font=F(13), fill=(150, 190, 255))
order = np.argsort(bt[:, :, 2].max(1))
for k in order:
    t = bt[k]; nm = bi[k]
    if nm == 'REF_Pad': col = (70, 72, 76, 255)
    elif nm == 'REF_Ship': col = (230, 228, 220, 255)
    elif str(nm).startswith('outer_hub/reuse'): col = (140, 118, 80, 255)
    elif bs[k] == 'MI_W04_GreyDark': col = (60, 62, 66, 255)
    else: col = (120, 124, 130, 255)
    q.polygon([P(*v[:2]) for v in t], fill=col)
for t in HT[np.argsort(HT[:, :, 2].max(1))]: q.polygon([P(*v[:2]) for v in t], fill=(255, 170, 90, 255))
# ships parked inside (outline)
xy = SK[:, :2] + np.array(o3); q.polygon([P(*p) for p in hull2(xy)], outline=(80, 220, 255), fill=(80, 220, 255, 60))
RECT(q, [P(ok[0] + K1['min'][0], AXIS_Y + K1['min'][1]), P(ok[0] + K1['max'][0], AXIS_Y + K1['max'][1])], outline=(255, 255, 255))
# S0 walking route (W05 markers main path) and its spaces
for a, b in (((0, 60), (0, 85)), ((0, 85), (0, 99)), ((0, 99), (0, 108.3))): q.line([P(*a), P(*b)], fill=(60, 230, 120), width=4)
q.text(P(4, 70), 'S0 步行：泊位 → 连接廊 → 气闸 → 大厅（48 m，保留）', font=F(13), fill=(90, 240, 140))
# entry arrow for the hangar
def arrow(a, b, col, w=4):
    q.line([P(*a), P(*b)], fill=col, width=w); A = np.array(P(*a)); Bp = np.array(P(*b)); u = (Bp - A) / np.linalg.norm(Bp - A); v = np.array([-u[1], u[0]])
    q.polygon([tuple(Bp), tuple(Bp - u * 14 + v * 8), tuple(Bp - u * 14 - v * 8)], fill=col)
arrow((-172, AXIS_Y), (X0 - 13, AXIS_Y), (255, 190, 110)); q.text(P(-172, 36.0), '邻库进库：从西侧开阔区沿库轴进入 →', font=F(13), fill=(255, 200, 130))
# off-station large-ship dock (ASSUMED envelope, dashed)
LS = {'x': (120.0, 144.0), 'y': (95.0, 175.0)}; tube = ((113.0, 133.0), (120.0, 137.0))
def dashed_rect(x0, x1, y0, y1, col, w=3, on=10, off=7):
    pts = [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1), P(x0, y0)]
    for i in range(4):
        a, b = np.array(pts[i]), np.array(pts[i + 1]); Ln = np.linalg.norm(b - a); t = 0.0
        while t < Ln: s_, e_ = t, min(t + on, Ln); q.line([tuple(a + (b - a) * s_ / Ln), tuple(a + (b - a) * e_ / Ln)], fill=col, width=w); t += on + off
dashed_rect(LS['x'][0], LS['x'][1], LS['y'][0], LS['y'][1], (255, 120, 200)); RECT(q, [P(*tube[0]), P(*tube[1])], fill=(255, 120, 200))
arrow((260, 135), (147, 135), (255, 120, 200)); q.text(P(146, 178), '站外对接预留（大型船，假设包络 80 × 24 m）', font=F(13), fill=(255, 150, 215))
q.text(P(146, 186.5), '自东（+x）靠近，左舷贴站；气闸管 7 m 接北甲板东缘 x 113', font=F(13), fill=(255, 150, 215)); q.text(P(146, 195), '去大厅的通道未连通（东侧仅 4 m 缝），需补', font=F(13), fill=(255, 150, 215))
q.text(P(X0 - 2, Y1 + 3), '邻库（灰盒，关闭运营）', font=F(14), fill=(255, 190, 120)); q.text(P(X0 - 2, Y1 + 10.5), '短桥 7 m + 桁架接北甲板西缘', font=F(13), fill=(255, 190, 120))
# cameras
CAMS = {'进港机位': ((-260, -26), (30, 52), 62), '泊位回望': ((-32, 18), (-125, 62), 62)}
for nm, (e, t, fov) in CAMS.items():
    yaw = math.atan2(t[1] - e[1], t[0] - e[0])
    for a in (-fov / 2, fov / 2):
        th = yaw + math.radians(a); end = (e[0] + 140 * math.cos(th), e[1] + 140 * math.sin(th)); q.line([P(*e), P(*end)], fill=(255, 255, 255, 120), width=1)
    q.ellipse([P(e[0] - 1.5, e[1] - 1.5), P(e[0] + 1.5, e[1] + 1.5)], fill=(255, 255, 255)); q.text(P(max(e[0], PX0 + 2) + 2, e[1] - 6), nm + ('（眼点在图外 x −260）' if e[0] < PX0 else ''), font=F(13), fill=(255, 255, 255))
for x in range(-160, 221, 40): q.text(P(x, PY1 - 6), str(x), font=F(12), fill=(200, 200, 200))
for y in range(-120, 241, 40): q.text(P(PX0 + 1, y), str(y), font=F(12), fill=(200, 200, 200))
for m in range(0, 60, 20): q.line([P(PX0 + 50 + m, PY1 - 14), P(PX0 + 70 + m, PY1 - 14)], fill=(255, 255, 255) if m % 40 == 0 else (130, 130, 130), width=5)
q.text(P(PX0 + 50, PY1 - 22), '0          20          40          60 m', font=F(12), fill=(255, 255, 255))
NEAR = L['nearest']
SW = PW + 40 + 620; SH = max(PH, 900) + 100; sm = Image.new('RGB', (SW, SH), (18, 24, 28)); e_ = ImageDraw.Draw(sm)
e_.text((20, 14), '北辰补给站 · 总图：邻库灰盒 + 站外对接预留（俯视，站点 UE 米，x 向右，+y 向下）', font=F(24), fill=(240, 240, 240))
e_.text((20, 50), '橙 = 新邻库灰盒；褐 = 现装复用单元；白框 = 泊位上的红隼参考盒；青 = 雪鸮停妥轮廓；粉虚线 = 假设大船；蓝带 = S0 进近走廊', font=F(14), fill=(170, 180, 186))
sm.paste(im, (20, 80)); x0 = PW + 50; y = 92
def para(t, col=(206, 212, 216), size=15, gap=8):
    global y
    line_ = ''
    for ch in t:
        line_ += ch
        if e_.textlength(line_, font=F(size)) > 590: e_.text((x0, y), line_, font=F(size), fill=col); y += size + 8; line_ = ''
    if line_: e_.text((x0, y), line_, font=F(size), fill=col); y += size + 8
    y += gap
para('选址', (240, 240, 240), 19, 2)
para('库体 x %.0f…%.0f、y %.0f…%.0f（外廓 %.0f × %.0f m，净深 %.0f、净宽 %.0f、净高 %.0f），开口朝西对着进港来向；前坪 12 m；短桥 7 m 接北甲板西缘（x −104）。装配变换：站点根下 (%.0f, %.0f, %.0f) cm，不旋转。' % (X0, X1, Y0, Y1, X1 - X0, Y1 - Y0, DEPTH, IY1 - IY0, ROOF - DECK, *L['transform']['locationUeCm']), gap=10)
para('与现装和 S0 的距离（实测）', (240, 240, 240), 19, 2)
para('南墙（含肋）到 S0 进近走廊北缘 %.1f m，不占走廊；离泊位坪净空（x ±70）%.0f m；离最近浮标 033 %.1f m，离储罐组 reuse00 %.1f m；无任何现装顶点落在库体范围内。S0 步行路线（泊位 → 连接廊 → 气闸 → 内廊 → 大厅）不动。' % (L['keepClear']['approachCorridor']['gapToCorridorM'], L['keepClear']['pad']['gapM'], dict(NEAR)['outer_hub/033'], dict(NEAR)['outer_hub/reuse00']), gap=10)
para('冲突提示', (255, 200, 120), 19, 2)
para('邻库船若沿 S0 进近走廊来，要在 x < −161（前坪西缘以西）横移出走廊北缘；库体本身不占走廊，但进出航线与 S0 走廊在 x −250…−161 段相邻，航路由工程定。', (255, 215, 160), gap=10)
para('站外对接预留（假设）', (255, 150, 215), 19, 2)
para('大型船尺寸未定，按 80 × 24 m 虚线占位，x 120…144、y 95…175（离北甲板东缘 7 m、离堆场 10 m、离 S0 走廊 50 m）；自东（+x）靠近，左舷贴站，气闸管在 y 133…137。去大厅需补通道（东侧现只有 4 m 缝）。', (255, 180, 225), gap=10)
para('来源：assembly.json（%s…）；雪鸮 bindings.json（%s…）；红隼 SURFACE_HULL 日志（%s…）。' % (sha(os.path.join(LAB, 'Content', 'World428', 'Data', 'assembly.json'))[:12], sha(BIND)[:12], sha(LOG)[:12]), (150, 160, 166), 13, 0)
sm.save(os.path.join(OUT, 'beichen-master-plan.png'))
REC = {'fit': FIT, 'parkedOrigins': {'C03': o3, 'K01': ok}, 'k01HullBoundsM': {'min': K1['min'].round(3).tolist(), 'max': K1['max'].round(3).tolist(), 'logLine': line.strip()[:200]},
       'offStationDock': {'assumedEnvelopeM': [80, 24], 'xRange': LS['x'], 'yRange': LS['y'], 'approach': 'from +x (east), port side to the station', 'airlockTube': {'from': tube[0], 'to': tube[1], 'landsOn': 'DeckNorth east edge x 113'}, 'toHall': 'not connected (east gap 4 m); a passage must be added', 'status': 'assumption, dashed'},
       's0': 'S0 walking route kept: pad edge y 60 -> connector -> airlock -> spine -> hall (48.3 m, W05 markers)', 'sources': {'bindings': sha(BIND), 'k01Log': sha(LOG)}}
json.dump(REC, open(os.path.join(OUT, 'ship-fit.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
print(json.dumps({k: {kk: f[kk]['pass'] if isinstance(f[kk], dict) and 'pass' in f[kk] else None for kk in ('door', 'park', 'load')} for k, f in FIT.items()}, ensure_ascii=False)); print(FIT['C03 雪鸮']['load'], FIT['K01 红隼']['door'], FIT['K01 红隼']['park'])
