# MAIN634 石脊露天货运停车区试排（Claude，讨论稿）。
# Base photo: Session373 Shipping 720p mine-landed.png (real player camera after landing at 石脊矿港). Camera: eye = the recorded player-chase
# eye of the same port (MineMaterial285 phase-37 mine285-12: UE root-local (22.56, -18.24, 11.92) m, horizontal FOV 52), rotation solved
# from six ground markings of the installed pad (a5_pnp.py, residual <= 2.4 px). Measured geometry = installed AGP005B source FBX
# (SourceData/SurfacePorts162/AGP005B/fbx, FBX raw m = (UE.X, -UE.Y, UE.Z)). Proposed items are estimates.
# Usage: python b1_layout.py <work dir>
import sys, os, json, math, hashlib, numpy as np
from PIL import Image, ImageDraw, ImageFont
WD = sys.argv[1]; G, SRC = np.load(os.path.join(WD, 'geom.npy'), allow_pickle=True); POSE = json.load(open(os.path.join(WD, 'pose.json')))
PHOTO = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Session373\shipping\720\mine-landed.png'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
FN = r'C:\Windows\Fonts\msyh.ttc'; F = lambda s: ImageFont.truetype(FN, s)
Z = -1.65                                                                                   # painted ground level, UE root-local m (measured)
# ---- measured (from the source FBX) ----
BOX = (-13.73, 11.98, -7.72, 7.72)                                                          # player touchdown box (yellow), x = nose
STRIP = (-1.6, 1.6, 5.4, 29.6)                                                              # cargo guide strip (to the boarding side +Y)
FENCE = (-70.23, 70.23, -60.23, 60.23)
CHEV = [(-27.96, -16.75)]                                                                   # approach chevrons x range on the centreline
DESK = (5.2, 12.0)
# ---- proposed (estimates) ----
CX = (BOX[0] + BOX[1]) / 2; PITCH = 42.0                                                    # bay pitch along x (box 25.7 m + 16.3 m gap)
BAYS = {'01': CX - PITCH, '02': CX, '03': CX + PITCH}
LANE = (-57.0, 56.0, 29.6, 37.6)                                                            # shared lane, 8 m (two 4 m cart lanes)
SPUR = (-4.0, 4.0, 37.6, 60.23)                                                             # lane to the fence opening, toward the yard
GATE = (-4.0, 4.0)
def bay_box(c): return (c - (BOX[1] - BOX[0]) / 2, c + (BOX[1] - BOX[0]) / 2, BOX[2], BOX[3])
def bay_strip(c): return (c + (STRIP[0] - CX), c + (STRIP[1] - CX), STRIP[2], STRIP[3])
par = np.array(POSE['fixedEye']['par']); eye = par[3:6]
def basis(yaw, pitch, roll):
    Fw = np.array([math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch)]); R = np.array([-math.sin(yaw), math.cos(yaw), 0.0]); U = np.cross(Fw, R)
    return Fw, R * math.cos(roll) + U * math.sin(roll), U * math.cos(roll) - R * math.sin(roll)
Fw, Rt, Up = basis(*par[:3]); FPX = 640 / math.tan(math.radians(26))
def cam(p): d = np.asarray(p, float) - eye; return np.array([d @ Fw, d @ Rt, d @ Up])
def scr(c): return (640 + FPX * c[1] / c[0], 360 - FPX * c[2] / c[0])
def proj_poly(pts, near=0.5):
    C = [cam(p) for p in pts]; out = []
    for i in range(len(C)):
        a, b = C[i], C[(i + 1) % len(C)]
        if a[0] >= near: out.append(a)
        if (a[0] >= near) != (b[0] >= near): t = (near - a[0]) / (b[0] - a[0]); out.append(a + t * (b - a))
    return [scr(c) for c in out]
def rect(r, z=Z): return [(r[0], r[2], z), (r[1], r[2], z), (r[1], r[3], z), (r[0], r[3], z)]
def seg(p, q, n=40): return [tuple(np.array(p) * (1 - t) + np.array(q) * t) for t in np.linspace(0, 1, n)]
def ppm_at(x, y):                                                                          # pixels per metre along ground x at a point
    a, b = cam((x - 0.5, y, Z)), cam((x + 0.5, y, Z)); return math.dist(scr(a), scr(b)) if a[0] > 0.5 and b[0] > 0.5 else None
# ---------------------------------------------------------------- photo overlay
ph = Image.open(PHOTO).convert('RGB'); assert ph.size == (1280, 720)
ov = Image.new('RGBA', ph.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
MEAS = (255, 255, 255, 235); PRO = (64, 220, 200, 255); OCC = (240, 170, 60, 255); LANEC = (120, 200, 255, 255)
def dashed(pts, col, w=3, on=10, off=7):
    for i in range(len(pts) - 1):
        a, b = np.array(pts[i]), np.array(pts[i + 1]); L = np.linalg.norm(b - a); t = 0.0
        while t < L: s, e = t, min(t + on, L); d.line([tuple(a + (b - a) * s / L), tuple(a + (b - a) * e / L)], fill=col, width=w); t += on + off
def ring(r, col, w=3, dash=False, fill=None):
    pts = []
    for k in range(4): pts += seg(rect(r)[k], rect(r)[(k + 1) % 4])
    P = proj_poly(pts)
    if len(P) < 3: return
    if fill: d.polygon(P, fill=fill)
    (dashed if dash else (lambda pp, c, w: d.line(pp, fill=c, width=w)))(P + [P[0]], col, w)
ring(LANE, LANEC, 3, True, (120, 200, 255, 60)); ring(SPUR, LANEC, 3, True, (120, 200, 255, 60))
ring(bay_box(BAYS['01']), OCC, 3, True, (240, 170, 60, 50)); ring(bay_strip(BAYS['01']), OCC, 2, True)
ring(bay_box(BAYS['03']), PRO, 3, True, (64, 220, 200, 40)); ring(bay_strip(BAYS['03']), PRO, 2, True)
ring(BOX, MEAS, 3); ring(STRIP, MEAS, 2)
# hide ground overlays where the ship body and the HUD panels cover the ground (hand-traced from the photo, photo pixels)
SHIP = [(240,450),(275,385),(300,350),(350,330),(400,290),(560,250),(640,215),(700,170),(860,163),(945,195),(1050,215),(1080,258),(1088,300),(1072,332),(1052,360),(1030,376),(1000,388),(812,410),(800,432),(760,470),(640,540),(560,566),(470,600),(400,622),(380,642),(320,612),(222,578),(212,520)]
HUD = [(18,14,800,52),(1038,14,1262,52),(455,615,824,694)]
mk = Image.new('L', ph.size, 255); md = ImageDraw.Draw(mk); md.polygon(SHIP, fill=0)
for r in HUD: md.rectangle(r, fill=0)
ov.putalpha(Image.composite(ov.getchannel('A'), Image.new('L', ph.size, 0), mk))
ph2 = Image.alpha_composite(ph.convert('RGBA'), ov); d = ImageDraw.Draw(ph2)
def label(xyz, text, col, dx=0, dy=0, size=17):
    c = cam(xyz)
    if c[0] < 1: return None
    u, v = scr(c); u += dx; v += dy
    if not (0 <= u <= 1280 and 0 <= v <= 720): return None
    f = F(size); w = d.textlength(text, font=f); u = min(u, 1272 - w); d.rectangle([u - 4, v - 3, u + w + 4, v + size + 5], fill=(12, 18, 22, 215)); d.text((u, v), text, font=f, fill=col); return (u, v)
LBL = {}
LBL['02'] = label((CX - 4, -7.0, Z), '02 你的泊位 · 实测 25.7 × 15.4 m', (255, 255, 255))
LBL['strip'] = label((0.0, 27.0, Z), '货运引导条 3.2 m · 实测', (255, 255, 255), dx=-10, dy=-30, size=15)
LBL['01'] = label((BAYS['01'] + 6, -2.0, Z), '01 相邻装卸位（他船作业）· 估算', (255, 200, 120))
LBL['lane'] = label((-30.0, 33.6, Z), '共用车道 8 m · 估算', (170, 225, 255))
LBL['spur'] = label((0.0, 50.0, Z), '接出护栏去作业场 · 估算', (170, 225, 255), size=15)
LBL['03'] = label((BAYS['03'], 0.0, Z), '03 相邻装卸位 · 估算', (140, 240, 225))
# scale bar from measured chevron spacing: 4.0 m between chevrons on the strip
a, b = scr(cam((0.0, 15.87, Z))), scr(cam((0.0, 19.87, Z)))
PPM = {'strip y 12 m': ppm_at(0.0, 12.0), 'box centre': ppm_at(CX, 0.0), 'bay 01 centre': ppm_at(BAYS['01'], 0.0), 'lane x -30': ppm_at(-30.0, 33.6)}
ph2 = ph2.convert('RGB'); ph2.save(os.path.join(WD, 'photo_annotated.png'))
# ---------------------------------------------------------------- plan (top-down, x = nose to the right, +Y = boarding side down)
S = 4.0; X0, X1, Y0, Y1 = -75, 75, -64, 80; W, H = int((X1 - X0) * S), int((Y1 - Y0) * S)
pl = Image.new('RGB', (W, H), (52, 54, 56)); q = ImageDraw.Draw(pl, 'RGBA'); P = lambda x, y: ((x - X0) * S, (y - Y0) * S)
q.rectangle([P(FENCE[0], FENCE[2]), P(FENCE[1], FENCE[3])], fill=(74, 74, 76), outline=(200, 200, 200), width=2)
def prect(r, col, w=2, fill=None, dash=False):
    if fill: q.rectangle([P(r[0], r[2]), P(r[1], r[3])], fill=fill)
    pts = [P(r[0], r[2]), P(r[1], r[2]), P(r[1], r[3]), P(r[0], r[3]), P(r[0], r[2])]
    if not dash: q.line(pts, fill=col, width=w); return
    for i in range(4):
        a_, b_ = np.array(pts[i]), np.array(pts[i + 1]); L = np.linalg.norm(b_ - a_); t = 0.0
        while t < L: s_, e_ = t, min(t + 8, L); q.line([tuple(a_ + (b_ - a_) * s_ / L), tuple(a_ + (b_ - a_) * e_ / L)], fill=col, width=w); t += 14
prect(LANE, LANEC, 2, (120, 200, 255, 70), True); prect(SPUR, LANEC, 2, (120, 200, 255, 70), True)
prect(bay_box(BAYS['01']), OCC, 2, (240, 170, 60, 60), True); prect(bay_strip(BAYS['01']), OCC, 1, None, True)
prect(bay_box(BAYS['03']), PRO, 2, (64, 220, 200, 50), True); prect(bay_strip(BAYS['03']), PRO, 1, None, True)
prect(BOX, (255, 255, 255), 2); prect(STRIP, (255, 255, 255), 1)
for x in (-27.96, -23.46, -18.96): q.line([P(x, -1.96), P(x + 2.2, 0), P(x, 1.96)], fill=(255, 255, 255), width=2)
q.ellipse([P(DESK[0] - 0.8, DESK[1] - 0.8), P(DESK[0] + 0.8, DESK[1] + 0.8)], fill=(226, 172, 32))
q.line([P(GATE[0], FENCE[3]), P(GATE[1], FENCE[3])], fill=(52, 54, 56), width=6)
q.polygon([P(5, 72), P(9, 72), P(9, 76), P(5, 76)], fill=(204, 152, 40)); q.line([P(7, 74), P(20, 80)], fill=(204, 152, 40), width=3)
f12, f14 = F(13), F(15)
q.text(P(CX - 11, -2.5), '02 你的泊位', font=f14, fill=(255, 255, 255)); q.text(P(BAYS['01'] - 11, -2.5), '01 他船作业', font=f14, fill=(255, 200, 120)); q.text(P(BAYS['03'] - 7, -2.5), '03 空位', font=f14, fill=(140, 240, 225))
q.text(P(-50, 31.0), '共用车道', font=f14, fill=(170, 225, 255)); q.text(P(5, 63.0), '护栏开口 → 作业场输送机头', font=f12, fill=(170, 225, 255)); q.text(P(-29, 8.6), '现装进近箭头', font=f12, fill=(255, 255, 255)); q.text(P(-60, -24), '开阔侧（−Y）：01 有船时的进出方向交工程定', font=f12, fill=(200, 205, 210))
q.text(P(-68, -58.5), '港坪护栏 140.5 × 120.5 m（实测）', font=f12, fill=(220, 220, 220))
# dimension marks
def dim(p0, p1, text, off=(0, -2.2), col=(255, 255, 255)):
    q.line([P(*p0), P(*p1)], fill=col, width=1); q.text(P((p0[0] + p1[0]) / 2 + off[0], (p0[1] + p1[1]) / 2 + off[1]), text, font=f12, fill=col)
dim((BOX[0], -10.5), (BOX[1], -10.5), '25.7 m 实测', (-6, -3.6)); dim((BAYS['02'], -15.5), (BAYS['01'], -15.5), '中心间距 42 m 估算', (-12, -3.6), (255, 200, 120)); dim((BOX[1] + 1.5, BOX[2]), (BOX[1] + 1.5, BOX[3]), '', (0, 0)); q.text(P(BOX[1] + 2.2, -1.5), '15.4 m', font=f12, fill=(255, 255, 255))
dim((-59, LANE[2]), (-59, LANE[3]), '', (0, 0), (170, 225, 255)); q.text(P(-68.5, 31.5), '8 m', font=f12, fill=(170, 225, 255))
for m in range(0, 50, 10): q.line([P(X1 - 52 + m, Y1 - 4), P(X1 - 52 + m + 10, Y1 - 4)], fill=(255, 255, 255) if m % 20 == 0 else (120, 120, 120), width=4)
q.text(P(X1 - 52, Y1 - 9.5), '0          20          40 m', font=f12, fill=(255, 255, 255))
pl.save(os.path.join(WD, 'plan_layout.png'))
# ---------------------------------------------------------------- sheet
SW = 1280 + 24 + W + 24; SH = 64 + max(720, H) + 210
sh = Image.new('RGB', (SW, SH), (18, 24, 28)); e = ImageDraw.Draw(sh)
e.text((24, 14), '石脊矿港 · 露天货运停车区试排（讨论稿）', font=F(26), fill=(240, 240, 240)); e.text((620, 22), '白色实线 = 现装实测；虚线 = 试排估算（青 = 空位，琥珀 = 他船作业，蓝 = 共用车道）', font=F(16), fill=(170, 180, 186))
sh.paste(ph2, (24, 64)); sh.paste(pl, (24 + 1280 + 24, 64))
e.text((24 + 1280 + 24, 64 + H + 6), '俯视（x 向右 = 船首，向下 = 登船 / 货运侧）', font=F(14), fill=(170, 180, 186))
y0 = 64 + max(720, H) + 14; f = F(15)
notes = [
 '原图：Automation/Evidence/Session373/shipping/720/mine-landed.png（SHA %s…）· MAIN373 Shipping 测试客户端 f24f5ee0…（基于 372 版正式代码与资源）· 玩家落坪后的外部跟随机位' % sha(PHOTO)[:12],
 '机位：眼点取同港 MineMaterial285 记录的跟随机位（UE 局部 22.56, −18.24, 11.92 m，水平 FOV 52°），朝向由 6 处现装地面标线反解（偏航 141.1°、俯仰 −20.7°，误差 ≤ 2.4 px）',
 '实测（现装 AGP005B 源 FBX）：落坪框 25.7 × 15.4 m · 货运引导条 3.2 × 24.2 m，箭头间距 4 m · 进近箭头在船尾方向中线 · 服务台 (5.2, 12.0) m · 护栏 140.5 × 120.5 m，高 2 m',
 '估算（本稿试排）：01 / 03 与 02 同尺寸、中心间距 42 m（净空 16.3 m）· 共用车道宽 8 m，贴在三条引导条末端 · 车道中段 8 m 支路接到护栏开口，去作业场输送机头（约 12 m 外）',
 '冲突（交工程）：现装进近箭头在 02 船尾中线（x −28…−17 m），离 01 框只差约 2 m；01 有船作业时，02 进近应改从开阔的 −Y 侧进入 · 03 在相机身后，原图看不到，只见俯视',
 '原图比例：引导条处约 %.1f px/m，落坪框中心约 %.1f px/m，01 中心约 %.1f px/m · 航路、净空、装卸干涉与驾驶座视线留给工程实拍判断' % (PPM['strip y 12 m'], PPM['box centre'], PPM['bay 01 centre'] or 0)]
for i, t in enumerate(notes): e.text((24, y0 + i * 26), t, font=f, fill=(206, 212, 216))
sh.save(os.path.join(WD, 'shiji-yard-layout-sheet.png'))
REC = {'photo': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Session373/shipping/720/mine-landed.png', 'sha256': sha(PHOTO), 'client': 'MAIN373 Shipping test client f24f5ee0677d5855c998f9fb731a86a3fb18e2369c15ac7cb092b657b5c6df26 (base version 372)'},
       'camera': {'eyeUeLocalM': eye.tolist(), 'eyeSource': 'Automation/Evidence/ShippingAcceptance/20261101-143041-mine285-720-4d5a8fd0/phase-37.json mine285-12 (playerChase, FOV 52)', 'yawPitchRollDeg': np.degrees(par[:3]).round(3).tolist(), 'residualPx': np.round(POSE['fixedEye']['res'], 2).tolist(), 'freeSixDof': {'yawPitchRollDeg': np.degrees(POSE['free']['par'][:3]).round(3).tolist(), 'eye': np.round(POSE['free']['par'][3:], 2).tolist(), 'residualPx': np.round(POSE['free']['res'], 2).tolist()}},
       'measured': {'source': 'Starship-Unreal-Lab/SourceData/SurfacePorts162/AGP005B/fbx', 'sha256': SRC, 'frame': 'UE root-local metres, x = ship nose, y = boarding / cargo side; FBX raw = (UE.X, -UE.Y, UE.Z)', 'touchdownBox': BOX, 'cargoStrip': STRIP, 'chevronSpacingM': 4.0, 'approachChevronsX': CHEV[0], 'serviceDesk': DESK, 'fence': FENCE, 'groundZ': Z, 'yard': 'VistaYard conveyor head at about (5..9, 72..76) m beyond the +Y fence'},
       'estimated': {'bayPitchM': PITCH, 'bays': {k: bay_box(v) for k, v in BAYS.items() if k != '02'}, 'bayStrips': {k: bay_strip(v) for k, v in BAYS.items() if k != '02'}, 'lane': LANE, 'spurToFenceOpening': SPUR, 'fenceOpeningX': GATE},
       'pixelsPerMetre': {k: (round(v, 2) if v else None) for k, v in PPM.items()}, 'labelsDrawn': {k: v is not None for k, v in LBL.items()}}
json.dump(REC, open(os.path.join(WD, 'layout-record.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print(json.dumps({'ppm': REC['pixelsPerMetre'], 'labels': REC['labelsDrawn'], 'sheet': sh.size}, ensure_ascii=False))
