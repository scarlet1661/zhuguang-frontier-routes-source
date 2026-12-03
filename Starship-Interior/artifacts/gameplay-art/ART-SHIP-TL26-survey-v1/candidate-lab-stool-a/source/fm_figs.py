# TL26 wardrobe B / record desk A / lab stool A, formal (Claude): figures of one formal step + frame comparison against the chosen study frames.
#   <X>F_full_before_after.png   standing view, native 1280 x 720 tiles: now (study frame) | formal state(s)
#   <X>F_grey.png                grey view: now (study frame) | formal state(s), moving parts tinted
#   <X>F_collision.png           plan schematic drawn from data/collision-proposal.json / collision-diff.json: old box, fixed boxes, moving boxes per state, routes + capsule edge
#   data/frame-compare.json      each formal frame against the study frame of the same variant / state: pixels differing, per-channel max difference, MD5 of both
# Usage: python -B fm_figs.py <W|D|S> <study package dir> <work dir> <staging-p0 layout.json>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
MODE, STUDY, W, P0L = sys.argv[1:5]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); CD = json.load(open(j(W, 'data', 'collision-diff.json'), encoding='utf-8')); L0 = json.load(open(P0L, encoding='utf-8'))
SR = j(STUDY, 'views', 'raw'); RW = j(W, 'views', 'raw'); OUT = j(W, 'views'); RM = CD['routeMarginCm']
SRC = '图像来源：Blender CPU 渲染（Claude），不是客户端实拍 · Cycles 64 采样 · AgX · P0 预览灯组'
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
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
def cmp(a, b):
    A = np.asarray(Image.open(a).convert('RGB')).astype(int); B = np.asarray(Image.open(b).convert('RGB')).astype(int); D = np.abs(A - B)
    return {'study': os.path.basename(a), 'formal': os.path.basename(b), 'pixelsDiffering': int((D.max(2) > 0).sum()), 'maxDiffPerChannel': D.reshape(-1, 3).max(0).tolist(), 'md5Study': md5(a), 'md5Formal': md5(b)}
r = lambda nm: j(RW, 'M1_%s_cand.png' % nm); s = lambda nm: j(SR, 'M1_%s.png' % nm)
if MODE == 'W':
    X = 'WF'; FC = [cmp(s('w_full_look_WB'), r('w_full_closed_look')), cmp(s('w_full_look_WBo'), r('w_full_open_look')), cmp(s('w_obl_grey_WB'), r('w_obl_closed_grey')), cmp(s('w_obl_grey_WBo'), r('w_obl_open_grey'))]
    MO = CK['collision']['routeMarginCm']
    sheet([(s('w_full_look_now'), '现状（P0 灰模：整块方柜）'), (r('w_full_closed_look'), 'B 正式件 · 关门（t0，导出姿态）'), (r('w_full_open_look'), 'B 正式件 · 打开（t1，placements.json 摆姿）')],
          '听澜 TL-26 · 休息舱衣柜 B 联动折叠门正式件 · R3 起点站姿装船前后（同机位、同光照、原尺寸 1280×720）',
          ['机位：选稿全幅 R3_rest_to_watch 起点 (−50, −305, 162) → (111, −125, 95)，hfov 83，休息舱门打开、玻璃隐藏；作者机位，不是工程已有机位',
           '两扇门是两个新部件 SM_TL26_WardrobeLeafFore / _Aft，按 data/placements.json 的 wardrobe_bifold 摆姿；和选稿 WB / WBo 原帧逐通道比较见 data/frame-compare.json',
           '碰撞盒 R3 余量：旧盒 %.1f → 关门 %.1f / 打开 %.1f（打开为临时状态，按 ≥ 0 判）' % (MO['old']['R3_rest_to_watch'], MO['closed']['R3_rest_to_watch'], MO['open']['R3_rest_to_watch']), SRC + ' · 现状 = Interior_Crew 05c34182', FLAGS], X + '_full_before_after.png', 3)
    sheet([(s('w_obl_grey_now'), '现状灰模'), (r('w_obl_closed_grey'), '关门：浅灰 = Interior_Crew 固定件，橙色 = 两扇门部件'), (r('w_obl_half_grey'), 't = 45°（tHalf：前扇 +45°，后扇再绕折页 −90°）'), (r('w_obl_open_grey'), '打开 t1：两扇折叠贴在船头端，叠厚 3.8，伸出 47 cm')],
          '听澜 TL-26 · 衣柜 B 正式件 · 固定件和两扇活动门（斜侧灰模，同机位）',
          ['机位：选稿斜侧灰模 (160, −335, 115) → (100, −145, 105)，hfov 90，曝光 −1.6，休息舱门打开、玻璃隐藏',
           '机构 wardrobe_bifold：前扇绕枢轴（+z，过 (158.8, −151.1)）转 +t；后扇先绕折页轴（+z，过导出姿态的 (111.0, −150.1)）转 −2t，再随前扇转 +t；t = 0–90°；导向销中心 y 始终在 −151.4..−151.1，在轨道 −151.9..−150.15 内',
           'Blender CPU 灰模渲染（Claude），不是客户端实拍 · ' + FLAGS], X + '_grey.png', 2)
    CEN = (110.0, -170.0); HALF = (95.0, 140.0)
elif MODE == 'D':
    X = 'DF'; FC = [cmp(s('d_full_look_DA'), r('d_full_formal_look')), cmp(s('d_obl_grey_DA'), r('d_obl_formal_grey'))]
    sheet([(s('d_full_look_now'), '现状（P0 灰模：落地方块桌）'), (r('d_full_formal_look'), 'A 正式件 · 壁挂悬臂')],
          '听澜 TL-26 · 实验室记录桌 A 壁挂悬臂正式件 · R1 分析员站姿装船前后（同机位、同光照、原尺寸 1280×720）',
          ['机位：选稿全幅 R1_analyst 颈口 (250, 150, 162) → (26.8, 350, 55.7)，hfov 70，玻璃隐藏；作者机位',
           '全部是 SM_TL26_Interior_Sample 里的固定件（台面 + 软前缘、墙轨、走线槽、三片折板托架、记录板座和记录板），屏幕 lab_desk_screen 不变；和选稿 DA 原帧逐通道比较见 data/frame-compare.json',
           SRC + ' · 现状 = Interior_Sample 91466bf9', FLAGS], X + '_full_before_after.png', 2)
    sheet([(s('d_obl_grey_now'), '现状灰模'), (r('d_obl_formal_grey'), 'A 正式件灰模：软前缘断面、托架、地面全空')], '听澜 TL-26 · 记录桌 A 正式件 · 斜侧灰模（同机位）',
          ['机位：选稿斜侧灰模 (120, 235, 110) → (25, 300, 55)，hfov 70，曝光 −1.0', '托架下沿 离墙 20 / 30 / 44 cm 处 z 61.9 / 65.5 / 70.6；贴墙处 53.6', 'Blender CPU 灰模渲染（Claude），不是客户端实拍 · ' + FLAGS], X + '_grey.png', 2)
    CEN = (30.0, 350.0); HALF = (70.0, 110.0)
else:
    X = 'SF'; FC = [cmp(s('s_full_look_SAp'), r('s_full_parked_look')), cmp(s('s_full_look_SAu'), r('s_full_use_look')), cmp(s('s_obl_grey_SAp'), r('s_obl_parked_grey')), cmp(s('s_obl_grey_SAu'), r('s_obl_use_grey'))]
    MO = CK['collision']['routeMarginCm']
    sheet([(s('s_full_look_now'), '现状（P0 灰模：方块凳）'), (r('s_full_parked_look'), 'A 正式件 · 停放（t0，贴分析台）'), (r('s_full_use_look'), 'A 正式件 · 使用（t1，−30.5 x）')],
          '听澜 TL-26 · 工作凳 A 单柱带脚圈正式件 · R1 分析员站姿装船前后（同机位、同光照、原尺寸 1280×720）',
          ['机位：选稿全幅 R1_analyst 颈口 (250, 150, 162) → (305, 292, 45)，hfov 60，玻璃隐藏；作者机位',
           '凳子是新部件 SM_TL26_LabStool，按 data/placements.json 的 lab_stool 摆姿；和选稿 SAp / SAu 原帧逐通道比较见 data/frame-compare.json',
           '碰撞盒 R1_analyst 余量：旧盒 %.1f → 停放 %.1f / 使用 %.1f；R1_sample 停放 %.1f（样品路线末段跨过台面，按 ≥ 0 判，见 README）' % (MO['old']['R1_analyst'], MO['parked']['R1_analyst'], MO['use']['R1_analyst'], MO['parked']['R1_sample']),
           SRC + ' · 现状 = Interior_Sample 91466bf9', FLAGS], X + '_full_before_after.png', 3)
    sheet([(s('s_obl_grey_now'), '现状灰模'), (r('s_obl_parked_grey'), '停放：橙色 = 新部件 SM_TL26_LabStool'), (r('s_obl_use_grey'), '使用：同一部件平移 −30.5 x')], '听澜 TL-26 · 工作凳 A 正式件 · 斜侧灰模（同机位）',
          ['机位：选稿斜侧灰模 (215, 360, 110) → (300, 292, 35)，hfov 62，曝光 −1.0', 'Blender CPU 灰模渲染（Claude），不是客户端实拍 · ' + FLAGS], X + '_grey.png', 3)
    CEN = (305.0, 292.0); HALF = (70.0, 70.0)
NOTE_X = {'S': '. Exception for the stool: the study scenes SAp / SAu still hold the P0 lab_desk and P0 wardrobe, the formal scene holds record desk A and wardrobe B (by piece counts these are the only differences; every stool face is equal point for point, see check.json). Desk A stands in the same lab, out of frame, and changes the indirect light: the formal look frames are about 0.37 / 255 darker on average (mean abs 0.66), only 10 / 23 pixels differ by 8 or more'}
json.dump({'note': 'formal frames (r4_build_bl.py on the formal pieces, moving parts posed by data/placements.json) against the study frames of the chosen variant; same builder, cameras and lights. The formal grey frames draw the new moving parts in the tint colour (orange), the study grey frames do not: their differences are that tint, not geometry; the look frames compare like for like' + NOTE_X.get(MODE, ''), 'frames': FC},
          open(j(W, 'data', 'frame-compare.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for c in FC: print('CMP', c['formal'], c['pixelsDiffering'], c['maxDiffPerChannel'])
# ---------------- collision plan
S = 5.0; G = 40; X0, X1 = CEN[0] - HALF[0], CEN[0] + HALF[0]; Y0, Y1 = CEN[1] - HALF[1], CEN[1] + HALF[1]
PW, PH = int((Y1 - Y0) * S), int((X1 - X0) * S); im = Image.new('RGB', (max(PW + 2 * G, 1240), 70 + PH + 40 + 30 * 12), BG); d = ImageDraw.Draw(im)
NAME = {'W': '衣柜 B', 'D': '记录桌 A', 'S': '工作凳 A'}[MODE]
d.text((G, 14), '听澜 TL-26 · %s 正式件 · 碰撞提案平面示意（data/collision-proposal.json，按元件的盒，不是渲染）' % NAME, font=F(24), fill=INK)
ox, oy = G, 70; pl = lambda x, y: (ox + (y - Y0) * S, oy + (X1 - x) * S)
d.rectangle([ox, oy, ox + PW, oy + PH], outline=(70, 72, 76))
def rect(b, col, wd=2, dash=False):
    (a0, a1), (c0, c1) = pl(b['max'][0], b['min'][1]), pl(b['min'][0], b['max'][1]); a0, c0 = max(min(a0, c0), ox), min(max(a0, c0), ox + PW); a1, c1 = max(min(a1, c1), oy), min(max(a1, c1), oy + PH)
    if a0 >= c0 or a1 >= c1: return
    if not dash: d.rectangle([a0, a1, c0, c1], outline=col, width=wd); return
    for (p, q) in (((a0, a1), (c0, a1)), ((c0, a1), (c0, c1)), ((c0, c1), (a0, c1)), ((a0, c1), (a0, a1))):
        L = max(abs(q[0] - p[0]), abs(q[1] - p[1])); k = max(int(L // 8), 1)
        for i in range(0, k, 2): t0, t1 = i / k, min((i + 1) / k, 1); d.line([(p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0), (p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1)], fill=col, width=wd)
C_OLD, C_FIX, C_T0, C_T1, C_RT, C_OT = (235, 90, 80), (110, 170, 255), (255, 214, 120), (255, 140, 60), (140, 220, 140), (120, 122, 126)
CP = json.load(open(j(W, 'data', 'collision-proposal.json'), encoding='utf-8')); NEWN = {b['name'] for b in CD['added']} | {b['name'] for b in CD['addedMoving']}
for cat in ('bulkheads', 'furniture', 'hull'):
    for b in CP[cat]:
        if b['name'] not in NEWN: rect(b, C_OT, 1)
for b in CD['removed']: rect(b, C_OLD, 2, dash=True)
for b in CD['added']: rect(b, C_FIX, 2)
for b in CD['addedMoving']: rect(b['states']['t0'], C_T0, 2); rect(b['states']['t1'], C_T1, 2)
for nm, rt in L0['routes'].items():
    R = [p[:2] for p in rt['points']]
    for a, c in zip(R[:-1], R[1:]): d.line([pl(*a), pl(*c)], fill=C_RT, width=3)
    for p in R:
        if X0 - 32 <= p[0] <= X1 + 32 and Y0 - 32 <= p[1] <= Y1 + 32: q = pl(*p); d.ellipse([q[0] - 32 * S, q[1] - 32 * S, q[0] + 32 * S, q[1] + 32 * S], outline=(80, 140, 80), width=1)
im.paste(BG, (0, 0, ox, im.size[1])); im.paste(BG, (ox + PW + 1, 0, im.size[0], im.size[1])); im.paste(BG, (0, oy + PH + 1, im.size[0], im.size[1])); im.paste(BG, (0, 0, im.size[0], oy))
d.rectangle([ox, oy, ox + PW, oy + PH], outline=(70, 72, 76)); d.text((G, 14), '听澜 TL-26 · %s 正式件 · 碰撞提案平面示意（data/collision-proposal.json，按元件的盒，不是渲染）' % NAME, font=F(24), fill=INK)
d.text((ox, 44), '向右 = +y（右舷），向上 = +x（船头）；刻度 cm', font=F(16), fill=SUB)
for v in range(int(np.ceil(Y0 / 20) * 20), int(Y1) + 1, 20): q = pl(X0, v); d.text((q[0] - 14, q[1] + 4), str(v), font=F(13), fill=SUB)
for v in range(int(np.ceil(X0 / 20) * 20), int(X1) + 1, 20):
    q = pl(v, Y0)
    if q[1] - 8 > oy + 4: d.text((q[0] + 3, q[1] - 8), str(v), font=F(13), fill=SUB)
y = oy + PH + 30; st = [k for k in RM if k not in ('old', 'perNewBox', 'exemptions', 'ok', 'note')]
LEG = [(C_OLD, '红虚线 = 删除的旧盒 %s' % ', '.join(b['name'] for b in CD['removed'])), (C_FIX, '蓝 = 新增固定盒 %d 只（furniture）' % len(CD['added']))]
if CD['addedMoving']: LEG += [(C_T0, '黄 = 活动盒 %d 只 t0（%s）' % (len(CD['addedMoving']), '关门' if MODE == 'W' else '停放')), (C_T1, '橙 = 同一批活动盒 t1（%s）' % ('打开' if MODE == 'W' else '使用'))]
LEG += [(C_OT, '灰 = 其他已有盒（不变）'), (C_RT, '绿 = staging-p0 路线及路点处胶囊半径 32 的圆'),
        (SUB, '最近两条路线余量（盒到路线减 32，cm）：')]
LEG += [(None, '%s：%s' % (k, '，'.join('%s %.1f' % (r_, v) for r_, v in sorted(RM[k].items(), key=lambda kv: kv[1])[:2]))) for k in ['old'] + st]
for i, (c, t) in enumerate(LEG):
    if c: d.rectangle([G, y + 30 * i + 4, G + 22, y + 30 * i + 20], outline=c, width=3)
    d.text((G + 32, y + 30 * i), t, font=F(16), fill=SUB)
im = im.crop((0, 0, im.size[0], y + 30 * len(LEG) + 16))
im.save(j(OUT, X + '_collision.png')); print(X + '_collision.png', im.size)
