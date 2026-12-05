# TL26 machinery starboard cabinet study (Claude): PIL figure 1280 x 720. Left: plan of the machinery room (both blocks, door, aisle, port module latched + pulled envelope,
# the operating point capsule r 32, the door / aisle / close stations). Right: elevations of the starboard face (A flush panel, B niche) from the aisle. Usage: python -B ms_plan.py <work>
import sys, os, json, math
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
LO = json.load(open(j(W, 'data', 'layout.json'), encoding='utf-8')); CK = json.load(open(j(W, 'check.json'), encoding='utf-8'))
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120); GRY = (120, 124, 128); ALY = (170, 174, 176); PER = (220, 120, 60); DRK = (70, 74, 78); BLU = (120, 170, 220); DKE = (48, 50, 54); CER = (210, 206, 190); LT = (92, 96, 100)
im = Image.new('RGB', (1280, 720), BG); d = ImageDraw.Draw(im)
d.text((12, 10), '听澜 TL-26 · 机务舱右舷机柜 电源隔离位 · 平面（UE cm，+X 向右 = 朝舱门，+Y 向上 = 朝右舷）与右舷面立面 · A 齐平面板 | B 内凹龛', font=F(18), fill=INK)
# ---- plan
X0, X1, Y0, Y1 = -412.0, -140.0, -440.0, -100.0; S = 1.7; ox, oy = 30, 70
P = lambda x, y: (ox + (x - X0) * S, oy + (Y1 - y) * S)
R = lambda x0, x1, y0, y1, **k: d.rectangle([P(x0, y1), P(x1, y0)], **k)
R(-412, -400, Y0, Y1, fill=DRK); R(-204, -196, Y0, -315, fill=DRK); R(-204, -196, -225, Y1, fill=DRK); d.line([P(-200, -315), P(-200, -225)], fill=BLU, width=2); d.text(P(-196, -232), '舱门（开）', font=F(12), fill=BLU)
MF = CK['versions']['A']['stand']['moduleFrontPulledY']
R(-390, -215, -430, -345, outline=GRY, width=2, fill=(40, 42, 44)); d.text(P(-388, -350), 'machine_port + 检修设备 B 抽出模块（已交 57de9824，锁止）', font=F(12), fill=SUB)
R(-360, -240, -367.8, -339.5, outline=ALY, width=1); tr = 18.3; R(-360, -240, -367.8 + tr, -339.5 + tr, outline=BLU, width=2); d.line([P(-362, MF), P(-238, MF)], fill=BLU, width=1); d.text(P(-358, MF + 3), '模块抽到止挡（+Y %.1f）：含拉手前缘 y %.1f' % (tr, MF), font=F(12), fill=BLU)
R(-390, -215, -195, -115, outline=GRY, width=2, fill=(40, 42, 44)); d.text(P(-388, -120), 'machine_starboard（现装光板箱 x −390…−215 / y −195…−115 / z −0.6…170）', font=F(12), fill=SUB)
R(-332, -268, -201, -195, fill=YEL); d.text(P(-266, -195), 'A 面板 x −332…−268 齐平，手柄凸出面 ≤ 7.6', font=F(12), fill=YEL)
R(-335, -265, -195, -175, outline=ALY, width=2); d.text(P(-263, -177), 'B 龛 x −335…−265 深 20，折板 y −180，口沿凸 1', font=F(12), fill=ALY)
sx, sy = LO['service']['standing']
d.ellipse([P(sx - 32, sy + 32), P(sx + 32, sy - 32)], outline=PER, width=3); d.line([P(sx, sy), P(sx, sy + 40)], fill=PER, width=3)
d.text(P(sx + 36, sy + 10), '操作站位 (%d, %d) 面向 +Y：离面 %d，离抽出模块前缘 %.1f' % (sx, sy, -195 - (sy + 32), CK['versions']['A']['stand']['toPulledModule']), font=F(12), fill=PER)
d.text(P(-320, -300), '过道 y −345…−115（模块抽出后 −317.3…−115）', font=F(12), fill=SUB)
for (cx, cy, nm) in ((-150, -270, '门口站位 (−150, −270)'), (-245, -255, '过道站位 (−245, −255) 转身'), (-250, -222, '灰模近景 (−250, −222)')):
    d.ellipse([P(cx - 10, cy + 10), P(cx + 10, cy - 10)], outline=BLU, width=2); d.text(P(cx + 12, cy + 8), nm, font=F(11), fill=BLU)
d.text((ox, oy + (Y1 - Y0) * S + 8), '比例 %.1f px/cm；人形 r 32；蓝圈 = 机位；黄 = A 面板位置，灰框 = B 龛位置（同一右舷面 y −195）' % S, font=F(13), fill=SUB)
# ---- elevations (looking +Y at the face: -X on the right... drawn as seen from the aisle: +X to the LEFT, so the door side is left)
def elev(ox, oy, tag):
    EX0, EX1, EZ0, EZ1 = -350.0, -250.0, 76.0, 164.0; E = 2.7
    Q = lambda x, z: (ox + (EX1 - x) * E, oy + (EZ1 - z) * E)
    RR = lambda x0, x1, z0, z1, **k: d.rectangle([Q(x1, z1), Q(x0, z0)], **k)
    EL = lambda x, z, r, **k: d.ellipse([Q(x + r, z + r), Q(x - r, z - r)], **k)
    RR(EX0, EX1, EZ0, EZ1, fill=(40, 42, 44), outline=GRY); d.text((ox, oy - 22), ('A 齐平隔离面板（从过道看，舱门侧在左）' if tag == 'A' else 'B 内凹操作龛（从过道看，舱门侧在左）'), font=F(16), fill=YEL)
    XH, ZH = LO[tag]['shaft']
    if tag == 'A':
        px0, px1, pz0, pz1 = LO['A']['panel']; XP, ZP = LO['A']['pointer']
        RR(px0, px1, pz0, pz1, fill=DKE, outline=LT)
        for xs_ in (px0 + 3, px1 - 3):
            for zs_ in (pz0 + 3, pz1 - 3): EL(xs_, zs_, 0.9, fill=ALY)
        EL(XH, ZH, 3.5, fill=ALY); EL(XH, ZH, 2.6, fill=(200, 204, 206)); RR(XH - 1.2, XH + 1.2, ZH - 15, ZH + 1, fill=YEL); EL(XH, ZH - 14, 1.7, fill=YEL)
        d.pieslice([Q(XP + 10.5, ZP + 10.5), Q(XP - 10.5, ZP - 10.5)], 90, 180, fill=CER); d.pieslice([Q(XP + 6.5, ZP + 6.5), Q(XP - 6.5, ZP - 6.5)], 90, 180, fill=DKE)
        EL(XP, ZP, 2.4, fill=ALY); RR(XP - 0.3, XP + 10, ZP - 0.5, ZP + 0.5, fill=YEL)
        d.line([Q(XH, ZH - 4), Q(XP, ZP - 4)], fill=ALY, width=3); EL(XH, ZH - 4, 0.7, fill=(230, 232, 234)); EL(XP, ZP - 4, 0.7, fill=(230, 232, 234))
        d.text(Q(EX1, EZ0 - 2), '0.4 折边薄板嵌在 6 深的凹槽里，4 只螺钉；轴座 (−315, 118) + 黄色手柄 15，曲柄销 r 4', font=F(11), fill=SUB)
        d.text(Q(EX1, EZ0 - 7), '指针座 (−290, 118)，连杆 25 在轮毂前方；陶瓷扇形刻度在指针座舱门侧：OFF 指针朝舱门 (+X) ← / ON 朝下 ↓', font=F(11), fill=SUB)
        d.text(Q(XH - 4, ZH - 15), 'OFF 手柄朝下', font=F(11), fill=YEL); d.text(Q(XH - 4, ZH + 3), 'ON 手柄朝端墙 (−X) →', font=F(11), fill=YEL)
        d.text(Q(XP + 10, ZP + 6), '← OFF', font=F(11), fill=YEL); d.text(Q(XP + 3, ZP - 11), 'ON ↓', font=F(11), fill=YEL)
    else:
        nx0, nx1, nz0, nz1 = LO['B']['niche']; pl = LO['B']['plate']
        RR(nx0 - 2.8, nx1 + 2.8, nz0 - 2.8, nz1 + 2.8, fill=ALY); RR(nx0, nx1, nz0, nz1, fill=(30, 32, 34)); RR(pl['x'][0], pl['x'][1], pl['z'][0], pl['z'][1], fill=DKE, outline=LT)
        bx0, bx1, bz0, bz1 = LO['B']['body']; RR(bx0, bx1, bz0, bz1, fill=(60, 62, 66), outline=LT)
        EL(XH, ZH, 13.7, outline=ALY, width=3); EL(XH, ZH, 3.5, fill=ALY); RR(XH - 1.2, XH + 1.2, ZH - 10, ZH + 1, fill=YEL); EL(XH, ZH - 9, 1.7, fill=YEL)
        hz = LO['B']['harness']; RR(XH - 1.6, XH + 1.6, hz['elbowZ'] + 2, hz['glandZ'], fill=(36, 36, 40)); RR(XH - 2.6, XH + 2.6, hz['clampZ'] - 0.8, hz['clampZ'] + 0.8, fill=ALY)
        RR(XH - 2.5, XH + 2.5, hz['elbowZ'] - 2.5, hz['elbowZ'] + 2.5, fill=ALY); EL(XH, hz['elbowZ'], 3.0, outline=(230, 232, 234), width=2)
        d.text(Q(EX1, EZ0 - 2), '龛 70 × 62 × 20，合金口沿；一块 0.4 折板（背板 + 顶/底/两侧折边）靠 4 只隔套螺钉装在龛壁', font=F(11), fill=SUB)
        d.text(Q(EX1, EZ0 - 7), '隔离开关体 + 黄色手柄 10 在 r 13 护圈里；线束经压线夹 → 90° 弯头 → 从背板的锁紧螺母进入柜体', font=F(11), fill=SUB)
        d.text(Q(XH + 26, ZH + 16), '护圈 r 13', font=F(11), fill=ALY); d.text(Q(XH - 4, hz['clampZ'] + 1), '压线夹', font=F(11), fill=ALY); d.text(Q(XH - 4, hz['elbowZ'] + 1), '弯头 + 螺母', font=F(11), fill=ALY)
elev(720, 90, 'A'); elev(720, 400, 'B')
d.text((12, 690), 'CPU 示意图（PIL），不是客户端实拍；尺寸取自 data/layout.json，站位距离取自 data/check.json。', font=F(14), fill=SUB)
os.makedirs(j(W, 'views'), exist_ok=True); im.save(j(W, 'views', 'MS_plan.png')); print('MS_plan.png', im.size)
