# TL26 machinery-room loaded-cart return study (Claude): the route drawing, made from the real geometry and route.json (orthographic plan, painter's order), 1280 x 720.
#   MR_route.png   plan of the machinery room: loaded cart docked at the bay and landed on the end-wall dock (real geometry), outlines of the cart and the operator capsule along the
#                  presented manoeuvre (back off, quarter turn about a floor point, straight in), the narrowest places, the numbers
# The plan outline of the loaded cart is the same for A and B (the fixing parts stay inside it), so one drawing serves both; drawn with the A pieces.
# Usage: python -B mr_plan.py <work dir>
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
WORK = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
LO = B.jl(j(WORK, 'data', 'layout.json')); RT = B.jl(j(WORK, 'data', 'route.json')); PL = B.jl(j(WORK, 'data', 'placements.json'))['states']; V = RT['versions']['A']; VB = RT['versions']['B']; SP = V['simplePivot']; WP = V['widestPath']
MOD = LO['module']['part']; HK = tuple(LO['module']['hooks']); GROUP = tuple(LO['cart']['group']); RIDE = tuple(LO['ride']['A']); movers = GROUP + (MOD,) + HK + RIDE; C = B.Pieces(j(WORK, 'data', 'pieces_A.npz')); C0 = np.array(RT['cartCentreBay'])
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (170, 172, 170); YEL = (255, 214, 120); WALL = (70, 74, 80); DIM = (120, 200, 255); ORG = (240, 150, 60); GRN = (70, 200, 100); RED = (255, 110, 90)
def colour(pt, pc):
    if pt.startswith('SM_TL26_PV_'): return (240, 150, 60)
    if pc in ('mh_l_lever', 'mh_l_grip'): return (245, 215, 50)
    if pc in ('mh_b_cone_rnd', 'mh_b_latch', 'mh_b_pedal'): return GRN
    if pc in ('mh_b_wheel_rnd', 'mh_b_stem'): return (70, 175, 205)
    if pc.startswith('mh_'): return (196, 198, 202)
    if pt == MOD: return (105, 135, 175)
    if pt in HK: return (80, 100, 140)
    return (110, 114, 120)
def polys(mask, xf):
    out = []
    for f in np.flatnonzero(mask):
        P = C.pts[C.off[f]:C.off[f + 1]].astype(float); M = xf.get(C.part[f])
        if M is not None: M = np.asarray(M, float); P = P @ M[:3, :3].T + M[:3, 3]
        out.append((P, C.part[f], C.piece[f]))
    return out
def hull(P):
    P = sorted(set(map(tuple, np.round(P, 4).tolist()))); cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]); lo = []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    up = []
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1])
def rot(th): c, s = math.cos(math.radians(th)), math.sin(math.radians(th)); return np.array([[c, s], [-s, c]])
def dash(d, a, b, fill, w=1, n=6):
    L = math.hypot(b[0] - a[0], b[1] - a[1]); k = max(1, int(L / n))
    for i in range(0, k, 2): d.line([(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k), (a[0] + (b[0] - a[0]) * min(i + 1, k) / k, a[1] + (b[1] - a[1]) * min(i + 1, k) / k)], fill=fill, width=w)
def label(d, at, to, text, font, col=INK):
    d.line([at, to], fill=col, width=1); d.ellipse([at[0] - 2, at[1] - 2, at[0] + 2, at[1] + 2], fill=col); tw = font.getlength(text); d.text((to[0] - (tw + 4 if to[0] < at[0] else -4), to[1] - 10), text, font=font, fill=col)
sec = {p: np.array(M, float) for p, M in PL['a_secured'].items()}; lan = {p: np.array(M, float) for p, M in PL['a_landed'].items()}
BODY = hull(np.concatenate([P[:, :2] for P, _, _ in polys(np.isin(C.part, movers), sec)])) - C0                    # plan outline of the loaded cart, about its centre
u = SP['operatorOffsetCm']; PERS = np.array([V['body']['operatorBay'][0] + u, V['body']['operatorBay'][1]]) - C0; d0 = SP['backOffCm']; CW = np.array(SP['pivotWorld']); gx, gy = V['goal']['pose'][:2]
def world(X, Y, th, P): return P @ rot(th).T + np.array([X, Y])
cs = np.array([C0[0], C0[1] + d0]); turn = lambda ph: tuple((CW + rot(ph) @ (cs - CW)).tolist()) + (ph,)
S = 3.0; im = Image.new('RGB', (1280, 720), BG); d = ImageDraw.Draw(im); f13, f14, f15, f18 = F(13), F(14), F(15), F(18)
X = lambda x: (x + 406.0) * S + 8; Y = lambda y: (y + 374.0) * S + 46; pr = lambda p: (X(p[0]), Y(p[1]))
d.text((12, 8), '汐原「听澜」TL-26 机务舱 · 载泵检修车从泵柜推回端墙的路线（平面，真实几何正投影，1 cm = 3 px；上 = 左舷，右 = 舱门）', font=f18, fill=INK)
d.rectangle([X(-404), Y(-374), X(-190), Y(-345)], fill=WALL); d.rectangle([X(-404), Y(-195), X(-190), Y(-186)], fill=WALL); d.rectangle([X(-406), Y(-374), X(-400), Y(-186)], fill=WALL)        # port block, starboard block, end wall
d.rectangle([X(-204), Y(-374), X(-196), Y(-315)], fill=WALL); d.rectangle([X(-204), Y(-225), X(-196), Y(-186)], fill=WALL); d.rectangle([X(-201.5), Y(-374), X(-198.5), Y(-318)], fill=(120, 90, 80))  # door bulkhead + slid leaf
d.rectangle([X(-366), Y(-374), X(-234), Y(-345)], fill=(40, 43, 48)); d.rectangle([X(-335), Y(-195), X(-265), Y(-186)], fill=(40, 43, 48))                                                      # bay, niche
d.rectangle([X(-369.8), Y(-345.1), X(-230.2), Y(-343.5)], fill=(150, 152, 158)); d.rectangle([X(-337.8), Y(-196), X(-262.2), Y(-194.9)], fill=(150, 152, 158))                                  # lips
for o in RT['obstacles']:
    if o['name'].startswith('dock_'): d.rectangle([X(o['min'][0]), Y(o['min'][1]), X(o['max'][0]), Y(o['max'][1])], fill=GRN)
d.text((X(-398), Y(-372)), '左舷机柜', font=f13, fill=SUB); d.text((X(-300) - 60, Y(-372)), '泵组柜口（泵已抽出）', font=f13, fill=SUB); d.text((X(-398), Y(-193.5)), '右舷机柜', font=f13, fill=SUB); d.text((X(-322), Y(-193.5)), '隔离手柄龛', font=f13, fill=SUB)
d.text((X(-195), Y(-285)), '舱', font=f13, fill=SUB); d.text((X(-195), Y(-270)), '门', font=f13, fill=SUB)
for xf, sh in ((sec, 0.55), (lan, 0.9)):
    for P, pt, pc in sorted(polys(np.isin(C.part, movers), xf), key=lambda it: it[0][:, 2].mean()):
        q = [pr(p) for p in P]; c = tuple(int(v * sh) for v in colour(pt, pc)); d.polygon(q, fill=c); d.line(q + [q[0]], fill=(20, 22, 24), width=1)
def tag(xy, text, font, col, anchor='l'):
    tw = font.getlength(text); x = xy[0] - (tw if anchor == 'r' else tw / 2 if anchor == 'm' else 0); d.rectangle([x - 3, xy[1] - 1, x + tw + 3, xy[1] + font.size + 5], fill=(14, 15, 17)); d.text((x, xy[1]), text, font=font, fill=col)
def outline(X_, Y_, th, col, w=1, person=False, pcol=None):
    q = [pr(p) for p in world(X_, Y_, th, BODY)]; d.line(q + [q[0]], fill=col, width=w)
    if person: c = world(X_, Y_, th, PERS[None])[0]; r = RT['operator']['capsuleR'] * S; d.ellipse([X(c[0]) - r, Y(c[1]) - r, X(c[0]) + r, Y(c[1]) + r], outline=pcol or ORG, width=w)
for ph in (15, 30, 60, 75): outline(*turn(ph), (96, 100, 108))
outline(gx, gy, 90.0, (96, 100, 108)); outline(*turn(0), INK, 2, True, ORG); outline(*turn(90), INK, 2, True, ORG); outline(*turn(45), DIM, 2, True, DIM)
npz = SP['narrowest']; outline(*npz['pose'][:3], YEL, 2, True, YEL)
cen = [pr((C0[0], C0[1]))] + [pr(turn(ph)[:2]) for ph in range(0, 91, 3)] + [pr((gx, gy)), pr((gx - 15.0, gy))]; d.line(cen, fill=GRN, width=3)
b = cen[-1]; d.polygon([(b[0] - 4, b[1]), (b[0] + 9, b[1] - 7), (b[0] + 9, b[1] + 7)], fill=GRN)
px, py = pr(CW); d.line([(px - 10, py), (px + 10, py)], fill=RED, width=2); d.line([(px, py - 10), (px, py + 10)], fill=RED, width=2); d.ellipse([px - 6, py - 6, px + 6, py + 6], outline=RED, width=2)
tag((px + 12, py - 24), '转轴（地面定点）', f14, RED)
# narrowest: operator's back to the starboard niche lip; cart: lever grip to the port bay lip
oc = npz['operator']['at']; r = RT['operator']['capsuleR']; d.line([(X(oc[0]), Y(oc[1] + r)), (X(oc[0]), Y(-196.0))], fill=YEL, width=4)
tag((X(oc[0]) + 10, Y(-193.6)), '最窄 %.1f cm：人背到右舷龛口框' % npz['operator']['cm'], f14, YEL)
cp = npz['cart']['pose']; lev = V['body']['loweredLever']; gpt = world(cp[0], cp[1], cp[2], (np.array([[lev[2], lev[1]]]) - C0))[0]
outline(cp[0], cp[1], cp[2], (200, 160, 90), 1); d.line([pr(gpt), (X(gpt[0]), Y(-343.5))], fill=YEL, width=4)
tag((X(gpt[0]) + 10, Y(-357)), '车体最近 %.1f cm：扳杆握柄到柜口下框' % npz['cart']['cm'], f14, YEL, 'm')
m1 = pr((C0[0], C0[1] + d0 / 2)); tag((m1[0] - 26, m1[1] - 12), '①', f18, INK); m2 = pr(turn(45)[:2]); tag((m2[0] + 8, m2[1] - 26), '②', f18, DIM); m3 = pr(((turn(90)[0] + gx) / 2, (turn(90)[1] + gy) / 2)); tag((m3[0] - 8, m3[1] - 30), '③', f18, GRN)
tag((X(-399), Y(-203.5)), '端墙坞位：落位、锁车', f13, GRN); tag((X(-364), Y(-296)), '柜口坞位：出发', f13, SUB)
p90 = world(*turn(90), PERS[None])[0]; into = float(p90[0] + r + 204.0); RC = B.jl(j(WORK, 'data', 'route_closed.json'))['versions']['A']['simplePivot'] if os.path.exists(j(WORK, 'data', 'route_closed.json')) else None
# ---- right panel
x0 = 672; y = 50; fam = V['twoFixedCastors']; bd = V['body']; wpn = WP['narrowest']; taus = WP['bottleneckByOperatorOffsetCm']
def line(t, f=None, col=INK, dy=22):
    global y
    d.text((x0, y), t, font=f or f15, fill=col); y += dy
line('结论：原舱内能转过去，最窄处余 %.1f cm' % npz['clearanceCm'], f18, YEL, 30)
line('转向方法（A、B 外形相同，同一条路线）', f15, INK, 24)
line('① 踩脚踏解锁，直退 %.0f cm，定位锥离开柜口坞' % d0)
line('② 原地转 90°：转轴落在地面一点，距车心沿车长向舱门侧 %.0f cm、' % SP['pivotFromCartCentreCm']['alongLengthTowardDoor'])
line('    向踏板端 %.0f cm；人跟着踏板端走四分之一圆（半径约 %.0f cm）' % (SP['pivotFromCartCentreCm']['towardPedalEnd'], SP['pivotFromOperatorCm']))
line('③ 朝端墙直推 %.0f cm 到坞前 15 cm，最后 15 cm 是已验收的入坞行程' % SP['finalStraightCm'], dy=30)
line('最窄处', f15, INK, 24)
line('· 人背到右舷隔离手柄龛口框 %.1f cm（车刚转到 %.1f°）' % (npz['operator']['cm'], npz['operator']['pose'][2]), col=YEL)
line('· 车体：放倒的扳杆握柄到左舷柜口下框 %.1f cm（转到 %.1f°）' % (npz['cart']['cm'], npz['cart']['pose'][2]), col=YEL)
line('· 换成边转边横移的最宽路线也只有 %.1f cm，余量就是这么多' % wpn['clearanceCm'], col=SUB)
line('· 舱门开着时，转完那一刻人后背退进门洞 %.0f cm；' % into, col=SUB)
if RC: line('    门关着改用更靠人的转轴（退 %.0f、直推 %.0f），最窄 %.1f cm' % (RC['backOffCm'], RC['finalStraightCm'], RC['narrowest']['clearanceCm']), col=SUB, dy=30)
line('算进去的外形', f15, INK, 24)
line('· 载泵车平面 %.1f × %.1f cm，高 %.0f；最宽处是泵两端放下的挂钩' % (bd['lengthCm'], bd['depthCm'], bd['heightCm']))
line('· 放倒的升降扳杆握柄在舱门侧车角，高 %.1f…%.1f，正好在柜口下框的高度' % (bd['loweredLever'][4], bd['loweredLever'][5]))
line('· 操作人：胶囊 r 32、高 178，站踏板端外 2 cm、偏舱门侧 %.0f cm，' % u)
line('    连人深 %.1f cm；全程站位不变。偏端墙侧 30 cm 就转不过（%.1f）' % (bd['withOperatorDepthCm'], taus['-30.0']), dy=30)
line('脚轮（改件前提）', f15, INK, 24)
line('· 底本四只轮是固定直行轮，只能沿入坞方向滚：现车转不了向', col=RED)
line('· 四只万向脚轮：上面的路线成立（A、B 都按此改）')
fp, fd = fam['fixedAtPedalEnd']['best'], fam['fixedAtDockEnd']['best']
line('· 只换两只：固定轮留踏板端可行，但余量降到 %.1f cm（退 %.0f 再转）；' % (fp['cm'], fp['d']))
line('    固定轮留柜端则差 %.1f cm：人先撞舱门隔墙' % (-fd['cm']), dy=30)
d.text((12, 646), '粗白 = 退出后 / 转完的车体外廓，蓝 = 转到 45°，黄 = 最窄姿态，细灰 = 每 15° 一格；圆 = 操作人胶囊；绿线 = 车心轨迹；实体着色 = 柜口坞位（暗）与端墙落位（亮）。', font=f14, fill=SUB)
d.text((12, 668), '间隙按部件包围盒逐件计算（只与高度重叠的障碍比较），1 cm / 1° 网格搜索后以 0.5 cm / 0.5° 复算；未计质量、摩擦、地面坡度与脚轮回转偏距。', font=f14, fill=SUB)
d.text((12, 690), '作者 CPU 绘制（numpy + PIL），不是客户端画面；A、B 固定件都不超出载泵车平面外廓，所以路线对两案相同（B 复算结果一致：%.1f cm）。' % VB['simplePivot']['narrowest']['clearanceCm'], font=f14, fill=SUB)
os.makedirs(j(WORK, 'views'), exist_ok=True); im.save(j(WORK, 'views', 'MR_route.png')); print('MR_route.png', im.size)
