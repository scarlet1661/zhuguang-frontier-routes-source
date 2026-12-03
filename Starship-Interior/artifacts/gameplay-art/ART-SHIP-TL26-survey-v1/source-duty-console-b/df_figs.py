# TL26 duty console B (side frame), formal (Claude): figures of the formal step + frame comparison against the chosen study frames.
#   DC_full_before_after.png   original cameras B2_08_duty_approach / B2_08_duty_seated, native 1280 x 720 tiles: now (study frame) | formal B
#   DC_grey.png                grey oblique: now (study frame) | formal B
#   DC_collision.png           plan schematic drawn from data/collision-proposal.json / collision-diff.json: old box, new fixed boxes, routes + capsule edge
#   data/frame-compare.json    each formal frame against the study DTB frame of the same camera: pixels differing, per-channel max difference, MD5 of both
# Usage: python -B df_figs.py <preview-duty-console dir> <work dir> <staging-p0 layout.json>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
STUDY, W, P0L = sys.argv[1:4]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); CD = json.load(open(j(W, 'data', 'collision-diff.json'), encoding='utf-8')); L0 = json.load(open(P0L, encoding='utf-8'))
SR = j(STUDY, 'views', 'raw'); RW = j(W, 'views', 'raw'); OUT = j(W, 'views'); RM = CD['routeMarginCm']; os.makedirs(OUT, exist_ok=True)
SRC = '作者预览：Blender Cycles CPU 渲染（Claude），不是客户端实拍 · 64 采样 · AgX · P0 预览灯组'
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
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
def cmp(a, b):
    A = np.asarray(Image.open(a).convert('RGB')).astype(int); B = np.asarray(Image.open(b).convert('RGB')).astype(int); D = np.abs(A - B)
    return {'study': os.path.basename(a), 'formal': os.path.basename(b), 'pixelsDiffering': int((D.max(2) > 0).sum()), 'maxDiffPerChannel': D.reshape(-1, 3).max(0).tolist(), 'md5Study': md5(a), 'md5Formal': md5(b)}
r = lambda nm: j(RW, 'M1_%s_cand.png' % nm); s = lambda nm: j(SR, 'M1_%s.png' % nm)
FC = [cmp(s('dt_approach_look_DTB'), r('dt_approach_look')), cmp(s('dt_seated_look_DTB'), r('dt_seated_look')), cmp(s('dt_obl_grey_DTB'), r('dt_obl_grey'))]
json.dump({'note': 'formal frames (r4_build_bl.py on data/pieces.npz) against the study frames of the chosen variant DTB of preview-duty-console; same builder, cameras, lights and pieces (check.json study.formalVsStudy.equalsDTB)', 'frames': FC},
          open(j(W, 'data', 'frame-compare.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for c in FC: print('CMP', c['formal'], c['pixelsDiffering'], c['maxDiffPerChannel'])
FB = CK['fbx']['SM_TL26_Interior_Crew']; MO = RM
sheet([(s('dt_approach_look_now'), '现状 · 走近（封闭箱体台、孤立黄柱）'), (r('dt_approach_look'), 'B 正式件 · 走近：通道端折弯骨架，扶握孔 + 黄套握杆'),
       (s('dt_seated_look_now'), '现状 · 坐姿'), (r('dt_seated_look'), 'B 正式件 · 坐姿：屏由骨架侧托，记录夹在浅导边间，前端黄色压扣')],
      '听澜 TL-26 · 副船员值班台 B 侧骨架正式件 · 装船前后（原机位，同光照、原尺寸 1280×720）',
      ['机位：B2_08_duty_approach (300, −300, 162) → (560, −150, 100)，hfov 80，各门打开；B2_08_duty_seated (520, −206, 118) → (505, −112, 92)，hfov 76',
       '全部是 SM_TL26_Interior_Crew 里的固定件（%d → %d 三角，与底本相同 %d 面，删 %d 加 %d）；原屏 duty_screen、座位不变；和选稿 DTB 原帧逐通道比较见 data/frame-compare.json' % (FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'], FB['polygonsRemoved'], FB['polygonsAdded']),
       '碰撞盒 R3 余量：旧盒 %.1f → %.1f cm（骨架台脚伸到 y −176）' % (MO['old']['R3_rest_to_watch'], MO['fixed']['R3_rest_to_watch']), SRC + ' · 现状 = Interior_Crew ff982ee0', FLAGS], 'DC_full_before_after.png', 2)
sheet([(s('dt_obl_grey_now'), '现状灰模'), (r('dt_obl_grey'), 'B 正式件灰模：台脚—上腹板—扶握孔—屏塔，导边唇口、压扣')], '听澜 TL-26 · 副船员值班台 B 正式件 · 支承与夹扣（斜侧灰模，同机位）',
      ['机位：作者机位 (400, −225, 118) → (505, −128, 66)，hfov 60，曝光 −1.0，玻璃隐藏', '承力：台面 → 骨架搁板 / 后纵梁 → 骨架落地；远端后角 → 斜撑 → 窗下内衬；前沿折边挡板', 'Blender CPU 灰模渲染（Claude），不是客户端实拍 · ' + FLAGS], 'DC_grey.png', 2)
# ---------------- collision plan
CEN = (520.0, -170.0); HALF = (100.0, 110.0)
S = 5.0; G = 40; X0, X1 = CEN[0] - HALF[0], CEN[0] + HALF[0]; Y0, Y1 = CEN[1] - HALF[1], CEN[1] + HALF[1]
PW, PH = int((Y1 - Y0) * S), int((X1 - X0) * S); im = Image.new('RGB', (max(PW + 2 * G, 1500), 70 + PH + 40 + 30 * 12), BG); d = ImageDraw.Draw(im)
TT = '听澜 TL-26 · 副船员值班台 B 正式件 · 碰撞提案平面示意（data/collision-proposal.json，按元件的盒，不是渲染）'
ox, oy = G, 70; pl = lambda x, y: (ox + (y - Y0) * S, oy + (X1 - x) * S)
def rect(b, col, wd=2, dash=False):
    (a0, a1), (c0, c1) = pl(b['max'][0], b['min'][1]), pl(b['min'][0], b['max'][1]); a0, c0 = max(min(a0, c0), ox), min(max(a0, c0), ox + PW); a1, c1 = max(min(a1, c1), oy), min(max(a1, c1), oy + PH)
    if a0 >= c0 or a1 >= c1: return
    if not dash: d.rectangle([a0, a1, c0, c1], outline=col, width=wd); return
    for (p, q) in (((a0, a1), (c0, a1)), ((c0, a1), (c0, c1)), ((c0, c1), (a0, c1)), ((a0, c1), (a0, a1))):
        L = max(abs(q[0] - p[0]), abs(q[1] - p[1])); k = max(int(L // 8), 1)
        for i in range(0, k, 2): t0, t1 = i / k, min((i + 1) / k, 1); d.line([(p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0), (p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1)], fill=col, width=wd)
C_OLD, C_FIX, C_RT, C_OT = (235, 90, 80), (110, 170, 255), (140, 220, 140), (120, 122, 126)
CP = json.load(open(j(W, 'data', 'collision-proposal.json'), encoding='utf-8')); NEWN = {b['name'] for b in CD['added']}
for cat in ('bulkheads', 'furniture', 'hull'):
    for b in CP[cat]:
        if b['name'] not in NEWN: rect(b, C_OT, 1)
for b in CD['removed']: rect(b, C_OLD, 2, dash=True)
for b in CD['added']: rect(b, C_FIX, 2)
for nm, rt in L0['routes'].items():
    R = [p[:2] for p in rt['points']]
    for a, c in zip(R[:-1], R[1:]): d.line([pl(*a), pl(*c)], fill=C_RT, width=3)
    for p in R:
        if X0 - 32 <= p[0] <= X1 + 32 and Y0 - 32 <= p[1] <= Y1 + 32: q = pl(*p); d.ellipse([q[0] - 32 * S, q[1] - 32 * S, q[0] + 32 * S, q[1] + 32 * S], outline=(80, 140, 80), width=1)
im.paste(BG, (0, 0, ox, im.size[1])); im.paste(BG, (ox + PW + 1, 0, im.size[0], im.size[1])); im.paste(BG, (0, oy + PH + 1, im.size[0], im.size[1])); im.paste(BG, (0, 0, im.size[0], oy))
d.rectangle([ox, oy, ox + PW, oy + PH], outline=(70, 72, 76)); d.text((G, 14), TT, font=F(24), fill=INK)
d.text((ox, 44), '向右 = +y（右舷），向上 = +x（船头）；刻度 cm', font=F(16), fill=SUB)
for v in range(int(np.ceil(Y0 / 20) * 20), int(Y1) + 1, 20): q = pl(X0, v); d.text((q[0] - 14, q[1] + 4), str(v), font=F(13), fill=SUB)
for v in range(int(np.ceil(X0 / 20) * 20), int(X1) + 1, 20):
    q = pl(v, Y0)
    if q[1] - 8 > oy + 4: d.text((q[0] + 3, q[1] - 8), str(v), font=F(13), fill=SUB)
y = oy + PH + 30
NA = [b['name'][5:] for b in CD['added']]
LEG = [(C_OLD, '红虚线 = 删除的旧盒 duty_console'), (C_FIX, '蓝 = 新增固定盒 %d 只（furniture，名称前缀 duty_）：%s' % (len(NA), ', '.join(NA[:7]))), (None, ', '.join(NA[7:])),
       (C_OT, '灰 = 其他已有盒（不变，含 duty_screen / duty_seat / duty_seat_back）'), (C_RT, '绿 = staging-p0 路线及路点处胶囊半径 32 的圆'), (SUB, '最近两条路线余量（盒到路线减 32，cm）：')]
LEG += [(None, '%s：%s' % ('旧盒' if k == 'old' else '新盒', '，'.join('%s %.1f' % (r_, v) for r_, v in sorted(RM[k].items(), key=lambda kv: kv[1])[:2]))) for k in ('old', 'fixed')]
for i, (c, t) in enumerate(LEG):
    if c: d.rectangle([G, y + 30 * i + 4, G + 22, y + 30 * i + 20], outline=c, width=3)
    d.text((G + 32, y + 30 * i), t, font=F(16), fill=SUB)
im = im.crop((0, 0, im.size[0], y + 30 * len(LEG) + 16)); im.save(j(OUT, 'DC_collision.png')); print('DC_collision.png', im.size)
