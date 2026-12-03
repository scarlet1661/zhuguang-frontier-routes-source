# TL26 helm jump seat B, formal (Claude): figures.
#   JSF_full_before_after.png   R2 helm door sill standing view, native 1280 x 720 tiles: now (study frame) | B down | B stowed (formal pieces, pan posed by placements.json)
#   JSF_parts.png               grey, fixed pieces in SM_TL26_Interior_Crew + side locker (clay) and the moving part SM_TL26_JumpSeatPan (tinted), down | stowed
#   JSF_collision.png           collision schematic drawn from data/collision-proposal.json: plan (x, y) and port elevation (y, z) with the old boxes, the fixed boxes,
#                               the moving boxes down and stowed, the side locker, the liner line and R2 with its capsule edge
# Usage: python -B jsf_figs.py <study raw dir> <work dir> <staging-p0 layout.json> <out dir>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
SR, W, P0L, OUT = sys.argv[1:5]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); CD = json.load(open(j(W, 'data', 'collision-diff.json'), encoding='utf-8')); CP = json.load(open(j(W, 'data', 'collision-proposal.json'), encoding='utf-8'))
LAY = json.load(open(j(SR, '..', '..', 'data', 'layout.json'), encoding='utf-8')); L0 = json.load(open(P0L, encoding='utf-8'))
SRC = '图像来源：Blender CPU 渲染（Claude），不是客户端实拍 · Cycles 64 采样 · P0 预览灯组 · 现状 = 当前累计装配（Interior_Crew 5cfc4996）'
FLAGS = '未装船、未进 Unreal、未做 GPU 验证（installed / unrealVerified / gpuVerified = false）'
def sheet(tiles, title, foot, fn, cols):
    W1, H1, G, LH = 1280, 720, 12, 40; rows = (len(tiles) + cols - 1) // cols
    im = Image.new('RGB', (cols * W1 + (cols + 1) * G, 56 + rows * (LH + H1 + G) + 30 * len(foot) + 12), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, (p, lab) in enumerate(tiles):
        x = G + (k % cols) * (W1 + G); y = 56 + (k // cols) * (LH + H1 + G); d.text((x + 4, y + 4), lab, font=F(22), fill=YEL if k else INK)
        src = Image.open(p).convert('RGB'); assert src.size == (W1, H1), src.size; im.paste(src, (x, y + LH))
    y = 56 + rows * (LH + H1 + G)
    for i, t in enumerate(foot): d.text((G, y + 30 * i), t, font=F(16), fill=SUB)
    im.save(j(OUT, fn)); print(fn, im.size)
os.makedirs(OUT, exist_ok=True); RW = j(W, 'views', 'raw')
P = CK['study']; RM = CK['collision']['routeMarginCm']
sheet([(j(SR, 'M1_full_look_now.png'), '现状（P0 灰模：落地方块座 + 靠背板）'), (j(RW, 'M1_full_down_look_cand.png'), 'B 正式件 · 放下（t0，按导出姿态）'), (j(RW, 'M1_full_up_look_cand.png'), 'B 正式件 · 收起（t1，placements.json 的变换）')],
      '听澜 TL-26 · 驾驶舱副座 B 侧臂收折正式件 · R2 驾驶舱门槛站姿装船前后（同机位、同光照、原尺寸 1280×720）',
      ['机位：选稿全幅 R2 驾驶舱门槛路点 (880, −270, 162) → (962, −385, 62)，hfov 70，驾驶舱门打开、玻璃隐藏；作者机位，不是工程已有机位',
       '放下 / 收起两帧用正式件 pieces 渲染，座盘作为单独部件 SM_TL26_JumpSeatPan 按 data/placements.json 摆姿；和选稿 B 放下 / B 收起原帧比：收起帧逐通道最大差 6，'
       '放下帧只有侧臂端头销钉帽一处 114 px 不同（销钉嵌进侧臂 0.1，拆成两个对象后的渲染自交噪点；两份 FBX 的 270 个座盘面逐角点位置和法线与整体导出完全相同）',
       'R2 余量 现状 %.1f → 放下 %.1f / 收起 %.1f（几何）；碰撞盒 R2 余量 旧 %.1f → 放下 %.1f / 收起 %.1f' % (CK['now']['routes']['R2_pilot']['marginToCapsuleCm'], P['Bd']['routes']['R2_pilot']['marginToCapsuleCm'], P['Bu']['routes']['R2_pilot']['marginToCapsuleCm'], RM['old']['R2_pilot'], RM['down']['R2_pilot'], RM['stowed']['R2_pilot']),
       SRC, FLAGS], 'JSF_full_before_after.png', 3)
sheet([(j(RW, 'M1_parts_down_grey_cand.png'), '放下：浅灰 = Interior_Crew 里的固定件和侧柜，橙色 = 新部件 SM_TL26_JumpSeatPan'), (j(RW, 'M1_parts_up_grey_cand.png'), '收起：座盘绕铰管转 +90°，侧臂端头销钉进黄色挂钩（灰模里同为浅灰）')],
      '听澜 TL-26 · 驾驶舱副座 B 正式件 · 固定件和活动件怎么分（只显示副座件和侧柜，斜侧灰模）',
      ['机位：选稿斜侧灰模 (1055, −318, 88) → (953, −392, 55)，hfov 58，曝光 −1.3；船壳、内衬和其他件隐藏',
       '固定件（留在 SM_TL26_Interior_Crew）：壁座板、罩板、两只铰座、铰管、固定靠垫、两只挂钩和板上螺栓；活动件（SM_TL26_JumpSeatPan，270 面 / 464 三角形）：托盘、坐垫、两只侧臂、两颗端头销钉、四颗臂螺栓',
       '机构 helm_jump_seat：绕 +x 轴、过 (y −403.5, z 43.5) 的铰管轴线；t0 = 放下（导出姿态），t1 = 收起（+90°，前缘朝上）；范围 0–90°', 'Blender CPU 灰模渲染（Claude），不是客户端实拍 · ' + FLAGS], 'JSF_parts.png', 2)
# ---------------- collision schematic
S = 6.0; G = 40; X0, X1, Y0, Y1, Z0, Z1 = 896.0, 1006.0, -470.0, -255.0, -5.0, 150.0
PW, PH = int((Y1 - Y0) * S), int((X1 - X0) * S); EW, EH = int((Y1 - Y0) * S), int((Z1 - Z0) * S)
im = Image.new('RGB', (PW + EW + 3 * G, 70 + max(PH, EH) + 60 + 30 * 6), BG); d = ImageDraw.Draw(im)
d.text((G, 14), '听澜 TL-26 · 驾驶舱副座 B 正式件 · 碰撞提案示意（data/collision-proposal.json，按元件的盒，不是渲染）', font=F(26), fill=INK)
ox1, oy = G, 70; ox2 = 2 * G + PW
PIM = Image.new('RGB', (PW + 1, PH + 1), BG); EIM = Image.new('RGB', (EW + 1, EH + 1), BG); dP = ImageDraw.Draw(PIM); dE = ImageDraw.Draw(EIM)
pl = lambda x, y: ((y - Y0) * S, (X1 - x) * S)            # plan: y to the right (starboard), x up (forward)
el = lambda y, z: ((y - Y0) * S, (Z1 - z) * S)            # port elevation seen from aft: y to the right, z up
def rect(f, b, col, wd=2, dash=False):
    d = dP if f is pl else dE
    if f is pl: a, c = pl(b['max'][0], b['min'][1]), pl(b['min'][0], b['max'][1])
    else: a, c = el(b['min'][1], b['max'][2]), el(b['max'][1], b['min'][2])
    if not dash: d.rectangle([a, c], outline=col, width=wd); return
    x0, y0 = a; x1, y1 = c
    for (p, q) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        L = max(abs(q[0] - p[0]), abs(q[1] - p[1])); k = int(L // 8)
        for i in range(0, k, 2): t0, t1 = i / max(k, 1), min((i + 1) / max(k, 1), 1); d.line([(p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0), (p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1)], fill=col, width=wd)
LOCK = [b for b in CP['furniture'] if b['name'] == 'helm_side_locker'][0]
C_OLD, C_FIX, C_DN, C_UP, C_LK, C_RT = (235, 90, 80), (110, 170, 255), (255, 214, 120), (255, 140, 60), (120, 122, 126), (140, 220, 140)
for f in (pl, el):
    rect(f, LOCK, C_LK, 2)
    for b in CD['removed']: rect(f, b, C_OLD, 2, dash=True)
    for b in CD['added']: rect(f, b, C_FIX, 2)
    for b in CD['addedMoving']: rect(f, b['states']['t0'], C_DN, 2); rect(f, b['states']['t1'], C_UP, 2)
WL = LAY['wall']; dE.line([el(y, z) for y, z in zip(WL['y'], WL['z'])], fill=(200, 200, 200), width=2); dE.line([el(Y0, 0), el(Y1, 0)], fill=(150, 150, 150), width=1)
R2 = [p[:2] for p in L0['routes']['R2_pilot']['points']]
for a, c in zip(R2[:-1], R2[1:]): dP.line([pl(*a), pl(*c)], fill=C_RT, width=3)
for p in R2:
    if X0 <= p[0] <= X1: q = pl(*p); dP.ellipse([q[0] - 32 * S, q[1] - 32 * S, q[0] + 32 * S, q[1] + 32 * S], outline=(80, 140, 80), width=1)
im.paste(PIM, (ox1, oy)); im.paste(EIM, (ox2, oy)); d.rectangle([ox1, oy, ox1 + PW, oy + PH], outline=(70, 72, 76)); d.rectangle([ox2, oy, ox2 + EW, oy + EH], outline=(70, 72, 76))
pl0, el0 = pl, el; pl = lambda x, y: (ox1 + pl0(x, y)[0], oy + pl0(x, y)[1]); el = lambda y, z: (ox2 + el0(y, z)[0], oy + el0(y, z)[1])
d.text((ox1 + 6, oy + 6), '平面（俯视）：向右 = +y（右舷），向上 = +x（船头）', font=F(18), fill=SUB); d.text((ox2 + 6, oy + 6), '左舷立面（从船尾沿 +x 看）：向右 = +y，向上 = +z；灰线 = 舷侧内衬、甲板', font=F(18), fill=SUB)
for v in range(900, 1001, 20): q = pl(v, Y0); d.text((q[0] - 34, q[1] - 10), str(v), font=F(14), fill=SUB)
for v in range(-460, -259, 20): q = pl(X0, v); d.text((q[0] - 16, q[1] + 4), str(v), font=F(14), fill=SUB); q = el(v, Z0); d.text((q[0] - 16, q[1] + 4), str(v), font=F(14), fill=SUB)
for v in range(0, 151, 25): q = el(Y0, v); d.text((q[0] - 30, q[1] - 10), str(v), font=F(14), fill=SUB)
y = oy + max(PH, EH) + 30
LEG = [(C_OLD, '红虚线 = 删除的旧盒 helm_jump_seat / helm_jump_back'), (C_FIX, '蓝 = 新增固定盒 8 只（壁座板、罩板、两只铰座、铰管、固定靠垫、两只挂钩），归 furniture'),
       (C_DN, '黄 = 活动盒 4 只放下（托盘、坐垫、两只侧臂），归 moving，跟 SM_TL26_JumpSeatPan 走'), (C_UP, '橙 = 同 4 只活动盒收起（t1）'),
       (C_LK, '灰 = 侧柜 helm_side_locker（不变）'), (C_RT, '绿 = R2_pilot 路线及路点处胶囊半径 32 的圆；碰撞盒 R2 余量 旧 %.1f → 放下 %.1f / 收起 %.1f；全部新面放下 / 收起都被盒覆盖' % (RM['old']['R2_pilot'], RM['down']['R2_pilot'], RM['stowed']['R2_pilot']))]
for i, (c, t) in enumerate(LEG): d.rectangle([G, y + 30 * i + 4, G + 22, y + 30 * i + 20], outline=c, width=3); d.text((G + 32, y + 30 * i), t, font=F(17), fill=SUB)
im.save(j(OUT, 'JSF_collision.png')); print('JSF_collision.png', im.size)
