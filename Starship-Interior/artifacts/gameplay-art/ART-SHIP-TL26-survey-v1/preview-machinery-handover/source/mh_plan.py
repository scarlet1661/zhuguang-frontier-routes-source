# TL26 machinery handover study (Claude): two measured drawings made from the real geometry (orthographic, painter's order), 1280 x 720 each.
#   MH_plan.png     plan of the machinery room, A | B: support + module at the seat, standing point (capsule r 32), lane to the door, isolator handle; stowed / parked / landed outlines
#   MH_section.png  side elevation from the door side (+X), A | B, at the lift: rail end, stop block, raised lug, strips on the two cam rows, hinge + legs / wheels + cone; module centroid
# Usage: python -B mh_plan.py <work dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
WORK = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
LO = json.load(open(j(WORK, 'data', 'layout.json'), encoding='utf-8')); CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8'))['versions']; PL = json.load(open(j(WORK, 'data', 'placements.json'), encoding='utf-8'))['states']
MOD = LO['module']['part']; HK = tuple(LO['module']['hooks']); ACC = LO['accepted']
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (170, 172, 170); YEL = (255, 214, 120); WALL = (70, 74, 80); DIM = (120, 200, 255); ORG = (240, 150, 60)
def colour(pt, pc):
    if pc.startswith('mh_l_strip'): return (240, 140, 40)
    if pc == 'mh_l_cam': return (235, 70, 50)
    if pc in ('mh_l_lever', 'mh_l_grip'): return (245, 215, 50)
    if pc in ('mh_l_shaft', 'mh_l_crank', 'mh_l_link'): return (200, 120, 110)
    if pc in ('mh_a_hinge_bracket', 'mh_a_hinge_pin', 'mh_a_knuckle', 'mh_b_cone_rnd', 'mh_b_socket', 'mh_b_keeper_bar', 'mh_b_keeper_lug', 'mh_b_latch', 'mh_b_pedal', 'mh_b_latch_plate', 'mh_b_latch_pin') or pc.startswith('mh_b_park_'): return (70, 200, 100)
    if pc in ('mh_a_leg', 'mh_a_leg_foot', 'mh_a_leg_bolt', 'mh_b_wheel_rnd', 'mh_b_stem'): return (70, 175, 205)
    if pc.startswith('mh_'): return (200, 202, 206)
    if pc == 'mq_m_stop_lug': return (255, 255, 255)
    if pc == 'mq_b_stop_block': return (215, 80, 215)
    if pc == 'mq_b_rail': return (165, 120, 85)
    if pt == MOD: return (105, 135, 175)
    if pt in HK: return (80, 100, 140)
    return (110, 114, 120)
def polys(C, mask, xf=None):
    out = []
    for f in np.flatnonzero(mask):
        P = C.pts[C.off[f]:C.off[f + 1]].astype(float); M = (xf or {}).get(C.part[f])
        if M is not None: M = np.asarray(M, float); P = P @ M[:3, :3].T + M[:3, 3]
        out.append((P, C.part[f], C.piece[f]))
    return out
def bbox(C, mask, xf=None):
    P = np.concatenate([p for p, _, _ in polys(C, mask, xf)]); return P.min(0), P.max(0)
def paint(d, items, proj, depth, shade=1.0, outline=(20, 22, 24)):
    for P, pt, pc in sorted(items, key=lambda it: depth(it[0])):
        q = [proj(p) for p in P]; c = tuple(int(v * shade) for v in colour(pt, pc)); d.polygon(q, fill=c); d.line(q + [q[0]], fill=outline, width=1)
def dash(d, a, b, fill, w=1, n=6):
    L = math.hypot(b[0] - a[0], b[1] - a[1]); k = max(1, int(L / n))
    for i in range(0, k, 2): d.line([(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k), (a[0] + (b[0] - a[0]) * min(i + 1, k) / k, a[1] + (b[1] - a[1]) * min(i + 1, k) / k)], fill=fill, width=w)
def drect(d, p0, p1, fill, w=1):
    x0, y0 = min(p0[0], p1[0]), min(p0[1], p1[1]); x1, y1 = max(p0[0], p1[0]), max(p0[1], p1[1])
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))): dash(d, a, b, fill, w)
def dimline(d, a, b, text, font, col=DIM, off=(6, -9)):
    d.line([a, b], fill=col, width=1)
    for p in (a, b):
        if abs(a[0] - b[0]) < abs(a[1] - b[1]): d.line([(p[0] - 5, p[1]), (p[0] + 5, p[1])], fill=col, width=1)
        else: d.line([(p[0], p[1] - 5), (p[0], p[1] + 5)], fill=col, width=1)
    d.text(((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1]), text, font=font, fill=col)
def label(d, at, to, text, font, col=INK):
    d.line([at, to], fill=col, width=1); d.ellipse([at[0] - 2, at[1] - 2, at[0] + 2, at[1] + 2], fill=col); tw = font.getlength(text); d.text((to[0] - (tw + 4 if to[0] < at[0] else -4), to[1] - 10), text, font=font, fill=col)
CS = {t: B.Pieces(j(WORK, 'data', 'pieces_%s.npz' % t)) for t in ('A', 'B')}
# ------------------------------------------------------------------ plan
S = 2.6; PW, PH = 620, 530
def plan(tag):
    C = CS[tag]; P = LO['parts'][tag]; grp = tuple(P['group']) + tuple(P.get('legs', ())); V = CK[tag]; sp = V['space']; im = Image.new('RGB', (PW, PH), BG); d = ImageDraw.Draw(im); f14, f13 = F(14), F(13)
    X = lambda x: (x + 404.0) * S + 6; Y = lambda y: (y + 372.0) * S + 4; pr = lambda p: (X(p[0]), Y(p[1]))
    d.rectangle([X(-404), Y(-372), X(-190), Y(-345)], fill=WALL); d.rectangle([X(-404), Y(-195), X(-190), Y(-188)], fill=WALL); d.rectangle([X(-404), Y(-372), X(-400), Y(-188)], fill=WALL)                 # port block, starboard block, end wall
    d.rectangle([X(-204), Y(-372), X(-196), Y(-315)], fill=WALL); d.rectangle([X(-204), Y(-225), X(-196), Y(-188)], fill=WALL); d.rectangle([X(-201.5), Y(-372), X(-198.5), Y(-318)], fill=(120, 90, 80))          # door bulkhead + slid leaf
    d.rectangle([X(-366), Y(-380), X(-234), Y(-345)], fill=(40, 43, 48)); d.rectangle([X(-345), Y(-195), X(-275), Y(-188)], fill=(40, 43, 48))                                                               # bay, niche
    d.text((X(-398), Y(-370)), '左舷机柜（泵组柜口 x −366…−234）', font=f13, fill=SUB); d.text((X(-398), Y(-194.5) + 1), '右舷机柜', font=f13, fill=SUB)
    hx, hy = X(-315), Y(-192.5); d.ellipse([hx - 6, hy - 6, hx + 6, hy + 6], outline=(255, 230, 0), width=2); d.text((hx + 10, hy - 9), '隔离手柄', font=f13, fill=(255, 230, 0))
    seat = PL['%s_seated' % tag.lower()]; drect(d, pr((-360, -367.8)), pr((-240, -339.5)), SUB)                                                                                                             # module latched (dashed)
    items = polys(C, np.isin(C.part, grp) | (C.new & (C.part == 'SM_TL26_Interior_Crew')), seat) + polys(C, np.isin(C.part, (MOD,) + HK), seat)
    paint(d, items, pr, lambda Pp: Pp[:, 2].mean(), 0.92)
    st = sp['stand']['capsule']['at']; r = 32 * S; cx, cy = X(st[0]), Y(st[1]); d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ORG, width=2); d.text((cx - 28, cy - 9), '站位 r32', font=f13, fill=ORG)
    d.line([(cx + r, cy), (X(-212), Y(-270))], fill=ORG, width=2); ax, ay = X(-206), Y(-270); d.line([(X(-212), Y(-270)), (ax + 22, ay)], fill=ORG, width=2); d.polygon([(ax + 30, ay), (ax + 20, ay - 6), (ax + 20, ay + 6)], fill=ORG); d.text((X(-262), Y(-270) - 20), '退路 → 门', font=f13, fill=ORG)
    oy = sp['deployed']['withModuleSeatedOuterY']; dimline(d, (X(-226), Y(oy)), (X(-226), Y(-196)), '净道 %.1f' % sp['deployed']['laneToStarboardLipCm'], f13, off=(-66, -9))
    dimline(d, (X(-193), Y(max(oy, -315))), (X(-193), Y(-225)), '', f13); d.text((X(-204) - 96, Y(-225) + 4), '门洞可用 %.1f / 90' % sp['deployed']['doorOpeningLeftFreeCm'], font=f13, fill=DIM)
    if tag == 'A': dimline(d, (X(-382), Y(-343.5)), (X(-382), Y(-196)), '柜口沿间 147.5', f13, off=(6, 44))
    if tag == 'A':
        lo, hi = bbox(C, np.isin(C.part, grp), PL['a_stowed']); drect(d, pr((lo[0], lo[1])), pr((hi[0], hi[1])), (70, 200, 100), 1)
        label(d, (X(-330), Y(hi[1])), (X(-352), Y(-300)), '收起：贴柜面，凸 %.1f' % sp['stowed']['proudOfFaceCm'], f13, (70, 200, 100))
        label(d, (X(-250), Y(-313.8)), (X(-236), Y(-296)), '支腿落甲板', f13, (70, 175, 205)); label(d, (X(-253.3), Y(-342)), (X(-228), Y(-352)), '铰座', f13, (70, 200, 100))
        d.text((8, PH - 40), 'A 折出承托架：模块落座后外沿 y %.1f；架子不能离柜，模块后端离柜口沿 %.1f' % (oy, V['load']['seat']['moduleRearToLipCm']), font=f14, fill=INK)
        d.text((8, PH - 20), '站位到拉手：未抽 %.0f / 止挡 %.0f / 落座 %.0f cm（小腿贴架 %.0f / %.0f / %.0f）' % tuple(sp['stand'][k][m] for k in ('capsule', 'shinsAgainstSupport') for m in ('reachToHandleLatchedCm', 'reachToHandleAtStopCm', 'reachToHandleAtSeatCm')), font=f14, fill=SUB)
    else:
        for stn, colr, txt, tx in (('b_parked', (70, 200, 100), '空车停放坞', -396), ('b_landed', (105, 135, 175), '', -396)):
            lo, hi = bbox(C, np.isin(C.part, grp + ((MOD,) if stn == 'b_landed' else ())), PL[stn]); drect(d, pr((lo[0], lo[1])), pr((hi[0], hi[1])), colr, 1)
        ld = sp['landedWithModule']; d.text((X(-398), Y(-262)), '端墙坞位', font=f13, fill=(70, 200, 100)); d.text((X(-398), Y(-262) + 16), '落位后占', font=f13, fill=SUB); d.text((X(-398), Y(-262) + 32), '过道 %.1f' % ld['aisleTakenFromEndWallCm'], font=f13, fill=SUB)
        tn = sp['turning']; rr = tn['loadedDiagonalCm'] / 2 * S; tcx, tcy = X(-292), Y(-269.75); n = 72
        for i in range(0, n, 2): d.line([(tcx + rr * math.cos(2 * math.pi * i / n), tcy + rr * math.sin(2 * math.pi * i / n)), (tcx + rr * math.cos(2 * math.pi * (i + 1) / n), tcy + rr * math.sin(2 * math.pi * (i + 1) / n))], fill=(150, 150, 220), width=1)
        d.text((X(-352), Y(-212)), '载物掉头圆 直径 %.0f，两侧各余 %.1f' % (tn['loadedDiagonalCm'], tn['marginEachSideLoadedCm']), font=f13, fill=(150, 150, 220))
        label(d, (X(-250), Y(-304.5)), (X(-236), Y(-290)), '前轮', f13, (70, 175, 205)); label(d, (X(-250), Y(-342.5)), (X(-228), Y(-352)), '定位锥入座', f13, (70, 200, 100)); label(d, (X(-300), Y(-300)), (X(-318), Y(-288)), '脚踏解锁', f13, (70, 200, 100))
        d.text((8, PH - 40), 'B 矮检修车：车深 %.0f，落座后外沿 y %.1f；解锁后推到端墙坞位锁住，模块后端离端墙 %.1f' % (tn['emptyPlan'][1], oy, ld['moduleRearToEndWallCm']), font=f14, fill=INK)
        d.text((8, PH - 20), '站位到拉手：未抽 %.0f / 止挡 %.0f / 落座 %.0f cm（小腿贴车 %.0f / %.0f / %.0f）' % tuple(sp['stand'][k][m] for k in ('capsule', 'shinsAgainstSupport') for m in ('reachToHandleLatchedCm', 'reachToHandleAtStopCm', 'reachToHandleAtSeatCm')), font=f14, fill=SUB)
    return im
im = Image.new('RGB', (1280, 720), BG); d = ImageDraw.Draw(im); d.text((12, 8), '平面（真实几何正投影，1 cm = 2.6 px，上 = 左舷，右 = 舱门）· 模块落座姿态 · 虚线 = 模块锁定位 / 收起 / 停放 / 落位', font=F(18), fill=INK)
for i, t in enumerate(('A', 'B')): im.paste(plan(t), (12 + i * 636, 44)); d.text((16 + i * 636, 44 + 530 + 4), ('A 随柜折出承托架' if t == 'A' else 'B 矮检修车 + 柜口坞位 + 端墙坞位'), font=F(18), fill=YEL)
d.text((12, 612), '站位规则：人形胶囊 r 32 离支承 / 模块 2 cm；括号内为小腿贴着支承外沿（躯干中心距外沿 15）时的伸手距离。净道 = 落座后最外沿到右舷柜口沿。', font=F(15), fill=SUB)
d.text((12, 636), '门口净宽 90（y −315…−225）；支承外沿伸进门洞投影的部分已从“门洞可用”里扣除。隔离手柄在右舷龛内 (−315, −192.5, 118)，两案都在人背后 %.0f / %.0f cm。' % (CK['A']['space']['stand']['capsule']['isolatorKnobBehindCm'], CK['B']['space']['stand']['capsule']['isolatorKnobBehindCm']), font=F(15), fill=SUB)
d.text((12, 660), '质量未定义：重心按模块实体等密度体积重心估算 (−301.6, −355.8, 68.9)（锁定位）。CPU 绘制（numpy + PIL），不是客户端画面。', font=F(15), fill=SUB)
im.save(j(WORK, 'views', 'MH_plan.png')); print('MH_plan.png', im.size)
# ------------------------------------------------------------------ side elevation at the lift (seen from +X: cabinet on the right, aisle on the left)
S2 = 6.4; SW, SH = 620, 560; YL, ZT = -283.0, 76.0
def section(tag):
    C = CS[tag]; P = LO['parts'][tag]; grp = tuple(P['group']) + tuple(P.get('legs', ())); V = CK[tag]; ld = V['load']; im = Image.new('RGB', (SW, SH), BG); d = ImageDraw.Draw(im); f14, f13 = F(14), F(13)
    Yp = lambda y: (YL - y) * S2 + 4; Zp = lambda z: (ZT - z) * S2 + 4; pr = lambda p: (Yp(p[1]), Zp(p[2])); lift = PL['%s_lifted' % tag.lower()]; seat = PL['%s_seated' % tag.lower()]
    d.rectangle([Yp(-345), Zp(35), Yp(-380), Zp(0)], fill=WALL); d.rectangle([Yp(-345), Zp(35), Yp(-380), Zp(31)], fill=(86, 90, 96)); d.line([(0, Zp(0)), (SW, Zp(0))], fill=SUB, width=2)                               # cabinet below the sill, deck
    for k in range(0, 60, 6): d.line([(Yp(-345) + k, Zp(0)), (Yp(-345) + k + 30, Zp(0) - 30)], fill=(58, 61, 66), width=1)
    near = lambda Pp: Pp[:, 0].mean() > -300.0
    fixed = [it for it in polys(C, np.isin(C.piece, ('mq_b_rail', 'mq_b_stop_block', 'mq_lip', 'mq_bay_floor'))) if near(it[0]) and it[0][:, 2].max() < 60]
    newfix = [it for it in polys(C, C.new & (C.part == 'SM_TL26_Interior_Crew')) if near(it[0]) and it[0][:, 1].max() < -330]
    mov = [it for it in polys(C, np.isin(C.part, grp), lift) if near(it[0])]; mod = [it for it in polys(C, C.part == MOD, lift) if it[0][:, 0].max() > -262.0]
    paint(d, fixed + newfix + mov + mod, pr, lambda Pp: Pp[:, 0].max())
    lo, hi = bbox(C, (C.part == MOD) & np.isin(C.piece, ('mq_m_tray', 'mq_m_stop_lug')), seat); drect(d, (Yp(lo[1]), Zp(lo[2])), (Yp(hi[1]), Zp(hi[2])), (150, 180, 220), 1); d.text((Yp(-326), Zp(52)), '虚线 = 落座后的托盘', font=f13, fill=(200, 220, 245))
    cy = ld['atStop']['centroidY']; cz = ld['volumeCentroidLatched'][2] + 3.0; gx, gy = Yp(cy), Zp(cz); d.ellipse([gx - 6, gy - 6, gx + 6, gy + 6], outline=YEL, width=2); d.line([(gx - 9, gy), (gx + 9, gy)], fill=YEL); d.line([(gx, gy - 9), (gx, gy + 9)], fill=YEL)
    dash(d, (gx, gy + 9), (gx, Zp(42)), YEL, 1, 5); d.text((gx - 150, gy - 26), '估算重心（止挡处 y %.1f）' % cy, font=f13, fill=YEL)
    yc1, yc2 = ld['lift']['camShaftsY']
    ca, cb = ((Yp(-330), Zp(12)), (Yp(-322), Zp(22))) if tag == 'A' else ((Yp(-350), Zp(29.5)), (Yp(-296), Zp(47))); label(d, (Yp(yc1), Zp(33.0)), ca, '① 后凸轮', f14, (255, 120, 100)); label(d, (Yp(yc2), Zp(33.0)), cb, '② 前凸轮', f14, (255, 120, 100))
    label(d, (Yp(-346.2), Zp(37.2)), (Yp(-357), Zp(27.5)) if tag == 'A' else (Yp(-362), Zp(22)), '止挡块 顶 37.8', f13, (215, 80, 215)); label(d, (Yp(-348.0), Zp(40.0)), (Yp(-352), Zp(52)), '凸耳抬到 39.0（过止挡 +%.1f）' % ld['lift']['lugOverStopBlockCm'], f13, (255, 255, 255))
    label(d, (Yp(-362), Zp(37.6)), (Yp(-362), Zp(46)), '导轨 顶 38.0', f13, (200, 150, 110)); se = LO[tag]['strip']['y'][1]; label(d, (Yp(se + 1.5), Zp(40.6)), (Yp(se) - 26, Zp(54)), '承托条抬 3.0', f13, (240, 140, 40))
    lev = LO[tag]['lever']; label(d, (Yp(yc2), Zp(55)), (Yp(yc2) - 16, Zp(64)), '扳杆竖起 = 抬起', f13, (245, 215, 50))
    if tag == 'A':
        pth = ld['path']; label(d, (Yp(-343.0), Zp(27.0)), (Yp(-350), Zp(20)), '铰座（挂在柜面）', f14, (70, 200, 100)); label(d, (Yp(-313.0), Zp(12)), (Yp(-313.0) - 12, Zp(12)), '支腿（落甲板）', f14, (70, 175, 205))
        t1 = 'A：模块重量 → 承托条 → ①② 两排凸轮 → 架梁 → 柜面铰座 + 甲板支腿（跨 %.1f）' % pth['spanCm']; t2 = '支腿分担：止挡处 %.0f%%，落座 %.0f%%（其余在铰座）；重心距后凸轮 %.2f' % (100 * pth['shareOnLegsAtStop'], 100 * pth['shareOnLegsAtSeat'], ld['lift']['centroidFromRearCamCm'])
    else:
        pth = ld['path']; wy = LO['B']['wheels']['y']; label(d, (Yp(wy[0]), Zp(3.6)), (Yp(-350), Zp(7)), '后轮', f14, (70, 175, 205)); label(d, (Yp(wy[1]), Zp(3.6)), (Yp(-298), Zp(8)), '前轮', f14, (70, 175, 205))
        label(d, (Yp(-343.2), Zp(22)), (Yp(-350), Zp(16)), '定位锥入座', f14, (70, 200, 100)); label(d, (Yp(-299.0), Zp(22.5)), (Yp(-296), Zp(33)), '脚踏', f13, (70, 200, 100))
        t1 = 'B：模块重量 → 承托条 → ①② 两排凸轮 → 车梁 → 四只脚轮；柜口两锥 + 锁钩防滚防翻'; t2 = '止挡处重心只在后轮线内 %.2f：必须先入坞再抬；落座后距后 / 前轮 %.1f / %.1f，横向倾翻角 %.1f°' % (pth['centroidAtStopInsideRearWheelsCm'], pth['centroidAtSeatFromRearWheelsCm'], pth['centroidAtSeatFromFrontWheelsCm'], pth['tipAngleAcrossDegAtSeat'])
    d.rectangle([0, SH - 46, SW, SH], fill=BG); d.text((6, SH - 44), t1, font=f14, fill=INK); d.text((6, SH - 23), t2, font=f14, fill=SUB)
    return im
im = Image.new('RGB', (1280, 720), BG); d = ImageDraw.Draw(im); d.text((12, 8), '侧立面（从舱门一侧看，真实几何正投影，1 cm = 6.4 px；右 = 机柜，左 = 过道）· 抬起瞬间：扳杆竖起，模块离开导轨', font=F(18), fill=INK)
for i, t in enumerate(('A', 'B')): im.paste(section(t), (12 + i * 636, 44)); d.text((16 + i * 636, 44 + 560 + 6), ('A 随柜折出承托架' if t == 'A' else 'B 矮检修车'), font=F(18), fill=YEL)
d.text((12, 642), '止挡处不加支承：托盘只压在导轨末端 %.1f cm，估算重心已在导轨末端之外 %.1f cm。两案共用同一套抬升：前后两根凸轮轴由连杆同步，扳杆转 90° 把承托条抬 3.0，凸耳越过止挡 %.1f；' % (CK['A']['load']['atStop']['trayOnRailsCm'], CK['A']['load']['atStop']['centroidBeyondRailEndsCm'], CK['A']['load']['lift']['lugOverStopBlockCm']), font=F(15), fill=SUB)
d.text((12, 666), '沿抬起的承托条再滑 A %.0f / B %.0f cm 到行程挡片，放倒扳杆，凸耳落进承托梁上的限位挡片之间（前后各 0.4 间隙）。质量未定义，重心为等密度估算。CPU 绘制，不是客户端画面。' % (CK['A']['load']['seat']['slideBeyondStopCm'], CK['B']['load']['seat']['slideBeyondStopCm']), font=F(15), fill=SUB)
im.save(j(WORK, 'views', 'MH_section.png')); print('MH_section.png', im.size)
