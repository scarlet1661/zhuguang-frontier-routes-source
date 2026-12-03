# TL26 helm side locker A, formal (Claude): frame comparison with the study and the figures.
#   data/frame-compare.json      each formal frame against the study A frame of the same camera (closed = A, half = A_open): per-channel max difference and pixels over 8
#   HLF_before_after.png         same camera, native 1280 x 720 tiles: standing spot beside the jump seat (material) now | A closed | A open (door 95, sled 25);
#                                detail grey now | A closed | A half open (door 95, sled 12.5)
#   HLF_collision.png            collision schematic drawn from data/collision-proposal.json: plan (x right, y down) and front elevation from the aisle (x right, z up), old box, fixed boxes,
#                                moving boxes closed and open, R2_pilot with its capsule edge
# Usage: python -B hlf_figs.py <study package dir> <work dir> <staging-p0 layout.json> <out views dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ST, W, P0L, OUT = sys.argv[1:5]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); CD = json.load(open(j(W, 'data', 'collision-diff.json'), encoding='utf-8')); L0 = json.load(open(P0L, encoding='utf-8'))
SR, RW = j(ST, 'views', 'raw'), j(W, 'views', 'raw'); C1 = json.load(open(j(ST, 'data', 'check.json'), encoding='utf-8'))
# ---------------- frame comparison
PAIRS = [('hl_walkin_look', 'hl_walkin_look_A'), ('hl_stand_look', 'hl_stand_look_A'), ('hl_stand_grey', 'hl_stand_grey_A'), ('hl_standhalf_grey', 'hl_stand_grey_A_open'),
         ('hl_detail_grey', 'hl_detail_grey_A'), ('hl_detailhalf_grey', 'hl_detail_grey_A_open')]
FC = {}
for a, b in PAIRS:
    x = np.asarray(Image.open(j(RW, 'M1_%s_cand.png' % a)).convert('RGB')).astype(int); y = np.asarray(Image.open(j(SR, 'M1_%s.png' % b)).convert('RGB')).astype(int); dd = np.abs(x - y)
    FC['M1_%s_cand.png' % a] = {'study': 'preview-helm-side-locker/views/raw/M1_%s.png' % b, 'maxChannelDiff': int(dd.max()), 'pixelsOver8': int((dd.max(2) > 8).sum()), 'pixels': int(dd.shape[0] * dd.shape[1])}
json.dump({'note': 'formal frames (pieces.npz, moving parts posed by data/placements.json) against the study A frames of the same camera, per channel 0..255', 'frames': FC},
          open(j(W, 'data', 'frame-compare.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for k, v in FC.items(): print(k, v['maxChannelDiff'], v['pixelsOver8'])
SRC = '图像来源：Blender CPU 渲染（Claude），不是客户端实拍 · Cycles 64 采样 · P0 预览灯组 · 现状 = 当前累计装配（Interior_Crew 79c8b3e2）'
FLAGS = '未装船、未进 Unreal、未做 GPU 验证（installed / unrealVerified / gpuVerified = false）'
def sheet(tiles, title, foot, fn, cols):
    W1, H1, G, LH = 1280, 720, 12, 40; rows = (len(tiles) + cols - 1) // cols
    im = Image.new('RGB', (cols * W1 + (cols + 1) * G, 56 + rows * (LH + H1 + G) + 30 * len(foot) + 12), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, (p, lab) in enumerate(tiles):
        x = G + (k % cols) * (W1 + G); y = 56 + (k // cols) * (LH + H1 + G); d.text((x + 4, y + 4), lab, font=F(22), fill=YEL if k % cols else INK)
        src = Image.open(p).convert('RGB'); assert src.size == (W1, H1), src.size; im.paste(src, (x, y + LH))
    y = 56 + rows * (LH + H1 + G)
    for i, t in enumerate(foot): d.text((G, y + 30 * i), t, font=F(16), fill=SUB)
    im.save(j(OUT, fn)); print(fn, im.size)
os.makedirs(OUT, exist_ok=True)
A = CK['study']['A']; RM = CK['collision']['routeMarginCm']; CL = A['clearanceFullOpen']
mx = max(v['maxChannelDiff'] for v in FC.values()); npx = max(v['pixelsOver8'] for v in FC.values())
sheet([(j(SR, 'M1_hl_stand_look_now.png'), '现状（整块侧柜，正面一整块板）'), (j(RW, 'M1_hl_stand_look_cand.png'), 'A 正式件 · 关门（导出姿态）'), (j(RW, 'M1_hl_standopen_look_cand.png'), 'A 正式件 · 全开（门 95° 靠止挡、托架抽出 25 cm）'),
       (j(SR, 'M1_hl_detail_grey_now.png'), '现状 · 灰模近看'), (j(RW, 'M1_hl_detail_grey_cand.png'), 'A 正式件 · 灰模关门'), (j(RW, 'M1_hl_detailhalf_grey_cand.png'), 'A 正式件 · 灰模半开（门 95°、托架 12.5 cm）')],
      '听澜 TL-26 · 驾驶舱侧柜 A 齐平侧开检修门正式件 · 同机位装船前后（同光照、原尺寸 1280×720）',
      ['上排：副座旁站位材质视图（选稿 hl_stand 机位）；下排：选稿 hl_detail 灰模近看机位，船壳与内衬外的其他件隐藏；都是作者机位，不是工程已有机位。原 walk-in 机位看不到侧柜（0 像素），前后无差别',
       '正式帧用正式件 pieces 渲染，门、托架、中节导轨是三个单独部件，按 data/placements.json 摆姿；和选稿 A 同机位原帧比：逐通道最大差 %d，超过 8 的像素最多 %d 个（data/frame-compare.json）' % (mx, npx),
       '全开时：门到驾驶台侧板 %.2f cm，托架到门 %.2f cm，托架到副座铰座 %.2f cm；R2 余量 现状 %.1f → 关门 %.1f / 全开 %.1f（几何）' % (CL['doorToHelmConsole'], CL['sledToDoor'], CL['sledToJumpSeatT0'], C1['routes']['now_locker']['R2_pilot']['marginCm'], A['routesClosed']['R2_pilot']['marginCm'], A['routesFullOpen']['R2_pilot']['marginCm']),
       SRC, FLAGS], 'HLF_before_after.png', 3)
# ---------------- collision schematic
S = 6.0; G = 40; X0, X1, Y0, Y1, Z0, Z1 = 890.0, 1075.0, -470.0, -285.0, -5.0, 65.0
PW, PH = int((X1 - X0) * S), int((Y1 - Y0) * S); EW, EH = PW, int((Z1 - Z0) * S)
LEGN = 7
im = Image.new('RGB', (2 * PW + 3 * G + 80, 70 + PH + 50 + 30 * LEGN + 20), BG); d = ImageDraw.Draw(im)
d.text((G, 14), '听澜 TL-26 · 驾驶舱侧柜 A 正式件 · 碰撞提案示意（data/collision-proposal.json，按元件的盒，不是渲染）', font=F(24), fill=INK)
ox, oy1 = G + 40, 70; oy2 = oy1; ox2 = ox + PW + G + 40
PIM = Image.new('RGB', (PW + 1, PH + 1), BG); EIM = Image.new('RGB', (EW + 1, EH + 1), BG); dP = ImageDraw.Draw(PIM); dE = ImageDraw.Draw(EIM)
pl = lambda x, y: ((x - X0) * S, (y - Y0) * S)            # plan from above: x to the right (forward), y down (starboard, the aisle)
el = lambda x, z: ((x - X0) * S, (Z1 - z) * S)            # front elevation from the aisle (looking -y): x to the right, z up
def rect(f, b, col, wd=2, dash=False):
    dr = dP if f == 'pl' else dE
    if f == 'pl': a, c = pl(b['min'][0], b['min'][1]), pl(b['max'][0], b['max'][1])
    else: a, c = el(b['min'][0], b['max'][2]), el(b['max'][0], b['min'][2])
    if not dash: dr.rectangle([a, c], outline=col, width=wd); return
    x0, y0 = a; x1, y1 = c
    for (p, q) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        L = max(abs(q[0] - p[0]), abs(q[1] - p[1])); k = int(L // 8)
        for i in range(0, k, 2): t0, t1 = i / max(k, 1), min((i + 1) / max(k, 1), 1); dr.line([(p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0), (p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1)], fill=col, width=wd)
C_OLD, C_FIX, C_DN, C_UP, C_RT = (235, 90, 80), (110, 170, 255), (255, 214, 120), (255, 140, 60), (140, 220, 140)
for f in ('pl', 'el'):
    for b in CD['added']: rect(f, b, C_FIX, 1)
    for b in CD['addedMoving']: rect(f, b['states']['t0'], C_DN, 2)
    for b in CD['addedMoving']: rect(f, b['states']['t1'], C_UP, 2)
    for b in CD['removed']: rect(f, b, C_OLD, 2, dash=True)
dE.line([el(X0, 0), el(X1, 0)], fill=(150, 150, 150), width=1)
R2 = [p[:2] for p in L0['routes']['R2_pilot']['points']]
for a, c in zip(R2[:-1], R2[1:]):                          # clip the route to the panel by sampling
    seg = [pl(*(np.array(a) + (np.array(c) - np.array(a)) * t)) for t in np.linspace(0, 1, 400)]
    seg = [p for p in seg if 0 <= p[0] <= PW and 0 <= p[1] <= PH]
    if len(seg) > 1: dP.line(seg, fill=C_RT, width=3)
for p in R2:
    q = pl(*p)
    if -32 * S <= q[0] <= PW + 32 * S and -32 * S <= q[1] <= PH + 32 * S: dP.ellipse([q[0] - 32 * S, q[1] - 32 * S, q[0] + 32 * S, q[1] + 32 * S], outline=(80, 140, 80), width=1)
im.paste(PIM, (ox, oy1)); im.paste(EIM, (ox2, oy2)); d.rectangle([ox, oy1, ox + PW, oy1 + PH], outline=(70, 72, 76)); d.rectangle([ox2, oy2, ox2 + EW, oy2 + EH], outline=(70, 72, 76))
d.text((ox + 6, oy1 + 4), '平面（俯视）：向右 = +x（船头），向下 = +y（过道）；门向过道转出', font=F(18), fill=SUB); d.text((ox2 + 6, oy2 + 4), '正立面（从过道沿 −y 看）：向右 = +x，向上 = +z；灰线 = 甲板', font=F(18), fill=SUB)
for v in range(900, 1071, 20): q = pl(v, Y1); d.text((ox + q[0] - 16, oy1 + q[1] + 4), str(v), font=F(14), fill=SUB); q = el(v, Z0); d.text((ox2 + q[0] - 16, oy2 + q[1] + 4), str(v), font=F(14), fill=SUB)
for v in range(-460, -289, 20): q = pl(X0, v); d.text((ox + q[0] - 40, oy1 + q[1] - 10), str(v), font=F(14), fill=SUB)
for v in range(0, 61, 20): q = el(X0, v); d.text((ox2 + q[0] - 26, oy2 + q[1] - 10), str(v), font=F(14), fill=SUB)
y = oy1 + PH + 40
LEG = [(C_OLD, '红虚线 = 删除的旧盒 helm_side_locker（x 900–1060，y −446…−412，z −0.6…58）'),
       (C_FIX, '蓝 = 新增固定盒 17 只，归 furniture：后段实体、舱底、舱顶、背板、前端板、门楣、两根门框立柱、框侧铰链、两根固定导轨、止挡块、缓冲块、两只地脚角码、两只墙码'),
       (C_DN, '黄 = 活动盒 10 只关门 / 收回（t0）：门板、门侧铰链（门 SM_TL26_HelmLockerDoor），托盘、止挡片、前脸、设备模块、两根内节导轨（SM_TL26_HelmLockerSled），两根中节导轨（SM_TL26_HelmLockerRailMid）'),
       (C_UP, '橙 = 同 10 只活动盒全开（t1）：门转 −95°（绕 z，过 (1055.85, −411.2)），托架 +y 25 cm，中节 +y 12.5 cm'),
       (C_RT, '绿 = R2_pilot 路线及路点处胶囊半径 32 的圆；碰撞盒 R2 余量 旧 %.1f → 关门 %.1f / 全开 %.1f，其他路线不变' % (RM['old']['R2_pilot'], RM['closed']['R2_pilot'], RM['open']['R2_pilot'])),
       (None, '全部新面和保留的柜体面，关门 / 全开都被盒覆盖；托架盒只在门 t1 时才能动（placements.json requires）'),
       (None, '示意图，不是渲染 · ' + FLAGS)]
for i, (c, t) in enumerate(LEG):
    if c: d.rectangle([G, y + 30 * i + 4, G + 22, y + 30 * i + 20], outline=c, width=3)
    d.text((G + 32, y + 30 * i), t, font=F(16), fill=SUB)
im.save(j(OUT, 'HLF_collision.png')); print('HLF_collision.png', im.size)
