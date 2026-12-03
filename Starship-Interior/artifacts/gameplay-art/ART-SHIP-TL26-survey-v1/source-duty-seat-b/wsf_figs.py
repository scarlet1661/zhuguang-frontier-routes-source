# TL26 duty watch seat B (bent tube), formal (Claude): figures of the formal step + frame comparison against the chosen study frames.
#   WSF_full_before_after.png  original camera B2_08_duty_approach, native 1280 x 720 tiles: now (study frame) | formal B
#   WSF_grey.png               grey: side rear now (study frame) | side rear formal B | side elevation formal B
#   WSF_collision.png          plan + side elevation drawn from data/collision-proposal.json / collision-diff.json: old boxes, new fixed boxes, routes + capsule edge
#   data/frame-compare.json    each formal frame against the study WSB frame of the same camera: pixels differing, per-channel max difference, MD5 of both
# Usage: python -B wsf_figs.py <preview-duty-seat dir> <work dir> <staging-p0 layout.json>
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
FC = [cmp(s('ws_approach_look_WSB'), r('ws_approach_look')), cmp(s('ws_rear_grey_WSB'), r('ws_rear_grey'))]
json.dump({'note': 'formal frames (r4_build_bl.py on data/pieces.npz) against the study frames of the chosen variant WSB of preview-duty-seat; same builder, cameras, lights and pieces (check.json study.formalVsStudy.equalsWSB). '
           'ws_side is new in the formal step and has no study frame', 'frames': FC}, open(j(W, 'data', 'frame-compare.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for c in FC: print('CMP', c['formal'], c['pixelsDiffering'], c['maxDiffPerChannel'])
FB = CK['fbx']['SM_TL26_Interior_Crew']
sheet([(s('ws_approach_look_now'), '现状 · 通道走近（实心座箱 + 悬空椅背板）'), (r('ws_approach_look'), 'B 正式件 · 通道走近：两侧弯管托两片独立软垫，四个脚座')],
      '听澜 TL-26 · 副船员值班椅 B 弯管架正式件 · 装船前后（原机位，同光照、原尺寸 1280×720）',
      ['机位：B2_08_duty_approach (300, −300, 162) → (560, −150, 100)，hfov 80，各门打开；值班台 B、观察窗、舱内配色不变',
       '全部是 SM_TL26_Interior_Crew 里的固定件（%d → %d 三角，与底本相同 %d 面，删 %d 加 %d）；和选稿 WSB 原帧逐通道比较见 data/frame-compare.json' % (FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'], FB['polygonsRemoved'], FB['polygonsAdded']),
       '碰撞盒 R1_analyst / R3 余量：旧盒 %.1f → 新盒 %.1f cm' % (RM['old']['R3_rest_to_watch'], RM['fixed']['R3_rest_to_watch']), SRC + ' · 现状 = Interior_Crew d05a4562', FLAGS], 'WSF_full_before_after.png', 2)
sheet([(s('ws_rear_grey_now'), '现状灰模 · 侧后'), (r('ws_rear_grey'), 'B 正式件灰模 · 侧后：背管、座下横管、焊接后腿、脚座'),
       (r('ws_side_grey'), 'B 正式件灰模 · 侧立面：背管 → 弯 → 座轨 → 弯 → 前腿，两块垫各在托板上')],
      '听澜 TL-26 · 副船员值班椅 B 正式件 · 靠背、座下支撑与地脚（灰模）',
      ['侧后：作者机位 (395, −335, 110) → (520, −210, 50)，hfov 64；侧立面：(320, −212, 55) → (520, −212, 50)，hfov 58，从连接厅一侧看 +x；曝光 −1.6，玻璃隐藏',
       '管 r 1.6；座轨顶 z 40，座垫托板压进座轨 0.12、背垫托板压进背管 0.12；夹块 4 + 4 只；脚板 8.4 × 6.4，压进地板 0.3，各两只螺栓',
       'Blender CPU 灰模渲染（Claude），不是客户端实拍 · ' + FLAGS], 'WSF_grey.png', 3)
# ---------------- collision: plan (left) + side elevation (right)
C_OLD, C_FIX, C_RT, C_OT = (235, 90, 80), (110, 170, 255), (140, 220, 140), (120, 122, 126)
CP = json.load(open(j(W, 'data', 'collision-proposal.json'), encoding='utf-8')); NEWN = {b['name'] for b in CD['added']}
S = 6.0; G = 40; TOP = 90
PX0, PX1, PY0, PY1 = 440.0, 600.0, -300.0, -140.0                                 # plan window: x up, y right
EZ0, EZ1 = -10.0, 115.0                                                           # elevation window: y right, z up
PW, PH = int((PY1 - PY0) * S), int((PX1 - PX0) * S); EW, EH = PW, int((EZ1 - EZ0) * S)
im = Image.new('RGB', (G + PW + G + EW + G, TOP + max(PH, EH) + 30 * 12), BG); d = ImageDraw.Draw(im)
ox1, ox2 = G, G + PW + G
pl = lambda x, y: (ox1 + (y - PY0) * S, TOP + (PX1 - x) * S)
el = lambda y, z: (ox2 + (y - PY0) * S, TOP + (EZ1 - z) * S)
def rect(p0, p1, col, wd, box, dash=False):
    a0, c0 = sorted([p0[0], p1[0]]); a1, c1 = sorted([p0[1], p1[1]]); a0, c0 = max(a0, box[0]), min(c0, box[2]); a1, c1 = max(a1, box[1]), min(c1, box[3])
    if a0 >= c0 or a1 >= c1: return
    if not dash: d.rectangle([a0, a1, c0, c1], outline=col, width=wd); return
    for (p, q) in (((a0, a1), (c0, a1)), ((c0, a1), (c0, c1)), ((c0, c1), (a0, c1)), ((a0, c1), (a0, a1))):
        L = max(abs(q[0] - p[0]), abs(q[1] - p[1])); k = max(int(L // 8), 1)
        for i in range(0, k, 2): t0, t1 = i / k, min((i + 1) / k, 1); d.line([(p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0), (p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1)], fill=col, width=wd)
PB = (ox1, TOP, ox1 + PW, TOP + PH); EB = (ox2, TOP, ox2 + EW, TOP + EH)
def plan(b, col, wd, dash=False): rect(pl(b['max'][0], b['min'][1]), pl(b['min'][0], b['max'][1]), col, wd, PB, dash)
def elev(b, col, wd, dash=False): rect(el(b['min'][1], b['max'][2]), el(b['max'][1], b['min'][2]), col, wd, EB, dash)
for cat in ('bulkheads', 'furniture', 'hull'):
    for b in CP[cat]:
        if b['name'] not in NEWN: plan(b, C_OT, 1)
        if b['name'].startswith('duty_') and b['name'] not in NEWN: elev(b, C_OT, 1)
for b in CD['removed']: plan(b, C_OLD, 2, True); elev(b, C_OLD, 2, True)
for b in CD['added']: plan(b, C_FIX, 2); elev(b, C_FIX, 2)
for nm, rt in L0['routes'].items():
    R = [p[:2] for p in rt['points']]
    for a, c in zip(R[:-1], R[1:]): d.line([pl(*a), pl(*c)], fill=C_RT, width=3)
    for p in R:
        if PX0 - 32 <= p[0] <= PX1 + 32 and PY0 - 32 <= p[1] <= PY1 + 32: q = pl(*p); d.ellipse([q[0] - 32 * S, q[1] - 32 * S, q[0] + 32 * S, q[1] + 32 * S], outline=(80, 140, 80), width=1)
H = im.size[1]
im.paste(BG, (0, 0, ox1, H)); im.paste(BG, (ox1 + PW + 1, 0, ox2, H)); im.paste(BG, (ox2 + EW + 1, 0, im.size[0], H)); im.paste(BG, (0, 0, im.size[0], TOP)); im.paste(BG, (0, TOP + max(PH, EH) + 1, im.size[0], H))
d.rectangle(PB, outline=(70, 72, 76)); d.rectangle(EB, outline=(70, 72, 76))
d.text((G, 14), '听澜 TL-26 · 副船员值班椅 B 正式件 · 碰撞提案示意（data/collision-proposal.json，按元件的盒，不是渲染）', font=F(24), fill=INK)
d.text((ox1, 56), '平面：向右 = +y（右舷），向上 = +x（船头）；cm', font=F(16), fill=SUB); d.text((ox2, 56), '侧立面（从 −x 一侧看，与侧立面灰模同向）：向右 = +y，向上 = z；只画 duty_ 盒', font=F(16), fill=SUB)
for v in range(int(PY0), int(PY1) + 1, 20):
    q = pl(PX0, v); d.text((q[0] - 14, q[1] - 18), str(v), font=F(13), fill=SUB); q = el(v, EZ0); d.text((q[0] - 14, q[1] - 18), str(v), font=F(13), fill=SUB)
for v in range(int(PX0), int(PX1) + 1, 20): q = pl(v, PY0); d.text((q[0] + 3, q[1] - 8), str(v), font=F(13), fill=SUB)
for v in range(0, int(EZ1) + 1, 20): q = el(PY0, v); d.text((q[0] + 3, q[1] - 8), str(v), font=F(13), fill=SUB)
y = TOP + max(PH, EH) + 24
NA = [b['name'][10:] for b in CD['added']]
LEG = [(C_OLD, '红虚线 = 删除的旧盒 duty_seat / duty_seat_back'), (C_FIX, '蓝 = 新增固定盒 %d 只（furniture，名称前缀 duty_seat_）：%s' % (len(NA), ', '.join(NA[:8]))), (None, ', '.join(NA[8:])),
       (C_OT, '灰 = 其他已有盒（不变，含值班台 B 的 duty_ 盒）'), (C_RT, '绿 = staging-p0 路线及路点处胶囊半径 32 的圆（R1_analyst / R3 终点在椅后 (520, −278)）'),
       (SUB, '最近两条路线余量（盒到路线减 32，cm）：')]
LEG += [(None, '%s：%s' % ('旧盒' if k == 'old' else '新盒', '，'.join('%s %.1f' % (r_, v) for r_, v in sorted(RM[k].items(), key=lambda kv: kv[1])[:2]))) for k in ('old', 'fixed')]
for i, (c, t) in enumerate(LEG):
    if c: d.rectangle([G, y + 30 * i + 4, G + 22, y + 30 * i + 20], outline=c, width=3)
    d.text((G + 32, y + 30 * i), t, font=F(16), fill=SUB)
im = im.crop((0, 0, im.size[0], y + 30 * len(LEG) + 16)); im.save(j(OUT, 'WSF_collision.png')); print('WSF_collision.png', im.size)
