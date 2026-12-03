# TL26 duty observation-window lining B, formal (Claude): figures of the formal step + frame comparison against the chosen study frames.
#   OWF_full_before_after.png  original cameras B2_08_duty_approach (row 1) and B2_08_duty_seated (row 2), native 1280 x 720 tiles: now (study frame) | formal B
#   OWF_grey.png               grey: frontal elevation over the console (new) | in the seam under the top looking fore | past the fore end looking aft (formal B)
#   OWF_collision.png          drawn from data/collision-proposal.json / collision-diff.json: elevation from the room + wall section, new boxes, element outlines without a box, the wall box
#   data/frame-compare.json    each formal frame against the study OWB frame of the same camera: pixels differing, per-channel max difference, MD5 of both
# Usage: python -B owf_figs.py <preview-duty-window-lining dir> <work dir>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
STUDY, W = sys.argv[1:3]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz)
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
CK = json.load(open(j(W, 'data', 'check.json'), encoding='utf-8')); CD = json.load(open(j(W, 'data', 'collision-diff.json'), encoding='utf-8'))
SR = j(STUDY, 'views', 'raw'); RW = j(W, 'views', 'raw'); OUT = j(W, 'views'); RM = CD['routeMarginCm']; os.makedirs(OUT, exist_ok=True)
SRC = '作者预览：Blender Cycles CPU 渲染（Claude），不是客户端实拍 · 64 采样 · AgX · P0 预览灯组'
FLAGS = '未装船、未进 Unreal、未做 GPU 验证（installed / unrealVerified / gpuVerified = false）'
def sheet(tiles, title, foot, fn, cols):
    W1, H1, G, LH = 1280, 720, 12, 40; rows = (len(tiles) + cols - 1) // cols
    im = Image.new('RGB', (cols * W1 + (cols + 1) * G, 56 + rows * (LH + H1 + G) + 30 * len(foot) + 12), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, (p, lab) in enumerate(tiles):
        x = G + (k % cols) * (W1 + G); y = 56 + (k // cols) * (LH + H1 + G); d.text((x + 4, y + 4), lab, font=F(22), fill=YEL if 'B' in lab[:6] else INK)
        src = Image.open(p).convert('RGB'); assert src.size == (W1, H1), src.size; im.paste(src, (x, y + LH))
    y = 56 + rows * (LH + H1 + G)
    for i, t in enumerate(foot): d.text((G, y + 30 * i), t, font=F(16), fill=SUB)
    im.save(j(OUT, fn)); print(fn, im.size)
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
def cmp(a, b):
    A = np.asarray(Image.open(a).convert('RGB')).astype(int); B = np.asarray(Image.open(b).convert('RGB')).astype(int); D = np.abs(A - B)
    return {'study': os.path.basename(a), 'formal': os.path.basename(b), 'pixelsDiffering': int((D.max(2) > 0).sum()), 'maxDiffPerChannel': D.reshape(-1, 3).max(0).tolist(), 'md5Study': md5(a), 'md5Formal': md5(b)}
r = lambda nm: j(RW, 'M1_%s_cand.png' % nm); s = lambda nm: j(SR, 'M1_%s.png' % nm)
FC = [cmp(s(x + '_OWB'), r(x)) for x in ('ow_approach_look', 'ow_seated_look', 'ow_seam_grey', 'ow_end_grey')]
json.dump({'note': 'formal frames (r4_build_bl.py on data/pieces.npz) against the study frames of the chosen variant OWB of preview-duty-window-lining; same builder, cameras, lights and pieces '
           '(check.json study.formalVsStudy.equalsOWB). owf_front is new in the formal step and has no study frame', 'frames': FC}, open(j(W, 'data', 'frame-compare.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for c in FC: print('CMP', c['formal'], c['pixelsDiffering'], c['maxDiffPerChannel'])
FB = CK['fbx']['SM_TL26_Interior_Crew']; CO = CK['collision']
sheet([(s('ow_approach_look_now'), '现状 · 通道走近：内衬直接开洞，黑色回边'), (r('ow_approach_look'), 'B 正式件 · 通道走近：分段压框、石墨角块、螺钉，窗下盖板'),
       (s('ow_seated_look_now'), '现状 · 坐姿'), (r('ow_seated_look'), 'B 正式件 · 坐姿：只看到两侧窗边上段的压框')],
      '听澜 TL-26 · 值班台后观察窗内衬 B 分段压框正式件 · 装船前后（原机位，同光照、原尺寸 1280×720）',
      ['机位：B2_08_duty_approach (300, −300, 162) → (560, −150, 100)，hfov 80，各门打开；B2_08_duty_seated (520, −206, 118) → (505, −112, 92)，hfov 76；值班台、椅子、玻璃、舱壳不变',
       '全部是 SM_TL26_Interior_Crew 里的固定件（%d → %d 三角，底本 %d 个多边形全部保留，加 %d 个）；和选稿 OWB 原帧逐通道比较见 data/frame-compare.json' % (FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'], FB['polygonsAdded']),
       SRC + ' · 现状 = candidate-duty-seat-b（Interior_Crew 117e231e）', FLAGS], 'OWF_full_before_after.png', 2)
sheet([(r('owf_front_grey'), 'B 正式件灰模 · 正立面：窗头两段、两侧分段、上角块（窗台在台面后）'), (r('ow_seam_grey'), 'B 正式件灰模 · 台面下沿墙往前看：窗台段缝、螺钉、侧窗边分段'),
       (r('ow_end_grey'), 'B 正式件灰模 · 台端往后看：窗台段止于斜撑前，角块在斜撑后，下面是盖板')],
      '听澜 TL-26 · 值班台后观察窗内衬 B 正式件 · 分段、角块与台后这一段（灰模）',
      ['正立面：作者机位 (520, −300, 140) → (520, −85, 118)，hfov 70，从舱内看 +y（画面左 = 船头 +x），玻璃保留；台面下：(450, −92, 58) → (600, −83, 38)，hfov 75，玻璃保留；台端：(640, −150, 75) → (585, −86, 38)，hfov 60',
       '压框面 5 × 1.2 cm，回边腿到玻璃前，腿端密封条；段缝 0.4，压框与角块之间 0.2；螺钉间距 ≤ 22 cm；窗下盖板 x 444–592，四个快拆扣；曝光 −1.0',
       'Blender CPU 灰模渲染（Claude），不是客户端实拍 · ' + FLAGS], 'OWF_grey.png', 3)
# ---------------- collision: elevation from the room (left; +x to the LEFT, as seen) + wall section looking fore (right)
C_FIX, C_NB, C_HB, C_OT, C_LN = (110, 170, 255), (150, 150, 150), (235, 150, 80), (90, 92, 96), (200, 200, 196)
CP = json.load(open(j(W, 'data', 'collision-proposal.json'), encoding='utf-8')); NEWB = CD['added']; HB = [b for b in CP['hull'] if b['name'] == 'crew_wall_starboard' and b['min'][0] <= 434 and b['max'][0] >= 606][0]
S = 5.0; G = 40; TOP = 96
EX0, EX1, EZ0, EZ1 = 425.0, 615.0, -5.0, 200.0
SY0, SY1 = -125.0, -55.0
EW, EH = int((EX1 - EX0) * S), int((EZ1 - EZ0) * S); SW = int((SY1 - SY0) * S * 1.6)
im = Image.new('RGB', (G + EW + G + SW + G, TOP + EH + 34 * 9), BG); d = ImageDraw.Draw(im)
ox1, ox2 = G, G + EW + G   # the section uses the elevation's vertical scale; its horizontal (y) is stretched x1.6 for legibility
el = lambda x, z: (ox1 + (EX1 - x) * S, TOP + (EZ1 - z) * S)
se = lambda y, z: (ox2 + (y - SY0) * S * 1.6, TOP + (EZ1 - z) * S)
EBX = (ox1, TOP, ox1 + EW, TOP + EH); SBX = (ox2, TOP, ox2 + SW, TOP + EH)
def rect(p, q, col, wd, box, dash=False, fill=None):
    a0, c0 = sorted([p[0], q[0]]); a1, c1 = sorted([p[1], q[1]]); a0, c0 = max(a0, box[0]), min(c0, box[2]); a1, c1 = max(a1, box[1]), min(c1, box[3])
    if a0 >= c0 or a1 >= c1: return
    if fill: d.rectangle([a0, a1, c0, c1], fill=fill)
    if not dash: d.rectangle([a0, a1, c0, c1], outline=col, width=wd); return
    for (u, v) in (((a0, a1), (c0, a1)), ((c0, a1), (c0, c1)), ((c0, c1), (a0, c1)), ((a0, c1), (a0, a1))):
        L = max(abs(v[0] - u[0]), abs(v[1] - u[1])); k = max(int(L // 7), 1)
        for i in range(0, k, 2): t0, t1 = i / k, min((i + 1) / k, 1); d.line([(u[0] + (v[0] - u[0]) * t0, u[1] + (v[1] - u[1]) * t0), (u[0] + (v[0] - u[0]) * t1, u[1] + (v[1] - u[1]) * t1)], fill=col, width=wd)
def E_(b, col, wd, dash=False, fill=None): rect(el(b['max'][0], b['max'][2]), el(b['min'][0], b['min'][2]), col, wd, EBX, dash, fill)
def S_(b, col, wd, dash=False, fill=None): rect(se(b['min'][1], b['max'][2]), se(b['max'][1], b['min'][2]), col, wd, SBX, dash, fill)
d.rectangle(EBX, fill=(32, 34, 36)); d.rectangle(SBX, fill=(32, 34, 36))
E_(HB, C_HB, 2, fill=(58, 46, 36)); S_(HB, C_HB, 2, fill=(58, 46, 36))
for b in CP['furniture']:
    if b['name'].startswith('duty_') and not b['name'].startswith('duty_window') and not b['name'].startswith('duty_seat'): E_(b, C_OT, 1); S_(b, C_OT, 1)
LIN = [(-93.39, 0.0), (-80.68, 34.27), (-74.0, 85.0), (-80.68, 135.73), (-100.26, 183.0), (-100.26 + (-115.03 + 100.26) * (EZ1 - 183.0) / 22.0, EZ1)]   # last facet stopped at the panel top
d.line([se(y, z) for y, z in LIN], fill=C_LN, width=2)
GL = [(-73.92, 32.46), (-67.0, 85.0), (-73.92, 137.54), (-94.2, 186.5)]; d.line([se(y, z) for y, z in GL], fill=(110, 180, 215), width=2)
rect(el(600, 183), el(440, 34.27), C_LN, 2, EBX)
for nm, e in CD['elements'].items():
    if nm in CD['noBox']: bx = {'min': e['min'], 'max': e['max']}; E_(bx, C_NB, 1, True); S_(bx, C_NB, 1, True)
for b in NEWB: E_(b, C_FIX, 2); S_(b, C_FIX, 2)
d.text((G, 14), '听澜 TL-26 · 值班台后观察窗内衬 B 正式件 · 碰撞提案示意（data/collision-proposal.json，按元件的盒，不是渲染）', font=F(24), fill=INK)
d.text((ox1, 58), '立面：从舱内看（向左 = +x 船头，与正立面灰模同向），向上 = z；cm', font=F(16), fill=SUB); d.text((ox2, 58), '墙剖面（沿 x 投影）：向右 = +y（舱壳），向上 = z；水平放大 1.6', font=F(16), fill=SUB)
for v in range(440, 601, 40): q = el(v, EZ0); d.text((q[0] - 14, q[1] - 18), str(v), font=F(13), fill=SUB)
for v in range(0, 201, 40): q = el(EX1, v); d.text((q[0] + 3, q[1] - 8), str(v), font=F(13), fill=SUB); q = se(SY0, v); d.text((q[0] + 3, q[1] - 8), str(v), font=F(13), fill=SUB)
for v in range(-120, -59, 20): q = se(v, EZ0); d.text((q[0] - 14, q[1] - 18), str(v), font=F(13), fill=SUB)
y = TOP + EH + 22
NB = sorted(CD['noBox']); FBN = sorted({b['name'].rsplit('_s', 1)[0] if b['name'][-3:-1] == '_s' else b['name'] for b in NEWB})
LEG = [(C_FIX, '蓝 = 新增固定盒 %d 只（furniture，前缀 duty_window_）：%s；上段侧窗边沿斜墙切成 7 层（每层 ≤ 8 cm）' % (len(NEWB), '、'.join(n[12:] for n in FBN))),
       (C_NB, '灰虚线 = 不加盒的元件（全部点都在舱壁盒 crew_wall_starboard 内）：%s' % '、'.join(n[12:] for n in NB)),
       (C_HB, '橙 = 已有舱壁盒 crew_wall_starboard（x 300–740，y ≥ −93.39），不变'), (C_OT, '深灰 = 值班台已有 duty_ 盒（不变）'), (C_LN, '浅灰线 = 内衬折线与开口；蓝线 = 玻璃'),
       (None, '螺钉、快拆扣、密封条都在所属元件的盒内；%d 个新面全部被新盒或舱壁盒包住；删除 0，盒数 %d → %d' % (CD['coverage']['newFaces'], CO['baseCounts']['total'], CO['counts']['total'])),
       (None, '路线余量（新盒到路线减 32，cm）：' + '，'.join('%s %.1f' % kv for kv in sorted(RM['fixed'].items(), key=lambda kv: kv[1])[:3]) + '；规则：≥ min(现有盒余量, 3)')]
for i, (c, t) in enumerate(LEG):
    if c: d.rectangle([G, y + 32 * i + 4, G + 22, y + 32 * i + 20], outline=c, width=3)
    d.text((G + 32, y + 32 * i), t, font=F(16), fill=SUB)
im = im.crop((0, 0, im.size[0], y + 32 * len(LEG) + 16)); im.save(j(OUT, 'OWF_collision.png')); print('OWF_collision.png', im.size)
