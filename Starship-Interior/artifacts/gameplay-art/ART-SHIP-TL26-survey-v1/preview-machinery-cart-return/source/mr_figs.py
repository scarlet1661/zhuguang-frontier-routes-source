# TL26 machinery-room loaded-cart return study (Claude): the A / B comparison sheet from the grey author renders (Blender Cycles, CPU).
#   MR_ab.png (3888 x 1864): row A (lift-up yoke) | row B (hold-down arms); columns: door station mid turn | door station landed and locked | at the operator's hands
# Call-outs are anchored on the real pieces: each shot is rasterised on the CPU with the same camera and the visible pixels of the named piece give the anchor.
# Usage: python -B mr_figs.py <work dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from cf_ras import raster
WORK = sys.argv[1]; j = os.path.join; F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); FB_ = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyhbd.ttc', sz)
SH = {s['name']: s for s in json.load(open(j(WORK, 'mr_shots.json'), encoding='utf-8'))['shots']}; PL = json.load(open(j(WORK, 'data', 'placements.json'), encoding='utf-8')); CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8'))
LO = json.load(open(j(WORK, 'data', 'layout.json'), encoding='utf-8')); RT = json.load(open(j(WORK, 'data', 'route.json'), encoding='utf-8')); DOOR = 'SM_TL26_DoorMachinery'
BG = (24, 26, 28); INK = (236, 236, 232); SUB = (176, 178, 176); YEL = (255, 214, 120); ORG = (255, 170, 90); DARK = (14, 15, 17)
# piece, which end of its visible pixels (l / r / m / t / b), text, label offset from the anchor
CALL = {'door_turn_a': [('mr_a_pushbar', 'm', '推把', (-30, -70)), ('mh_b_wheel_rnd', 'b', '四只固定轮须改万向脚轮', (-380, 10))],
        'door_park_a': [('mr_a_pushbar', 'r', '推把：手推在车架上，高 104', (40, -90)), ('mr_a_fork_prong', 'l', '叉口：从下托住泵拉手', (-330, -110)), ('mr_a_pin', 'l', '弹簧销：锁住叉架高度', (-380, 30)), ('mr_a_lock_plate', 'm', '驻车脚撑：踩下顶住甲板', (60, 90))],
        'hand_a': [('mr_a_pushbar', 'm', '推把（手在这里）', (-120, -90)), ('mr_a_fork_prong', 'l', '叉口托住泵拉手、卡住前杆', (-40, 120)), ('mr_a_pin', 'r', '弹簧销', (50, -20)), ('mr_a_lock_plate', 'm', '驻车脚撑', (60, 50))],
        'door_turn_b': [('mq_m_handle', 'm', '手推泵的拉手', (-60, -90)), ('mh_b_wheel_rnd', 'b', '四只固定轮须改万向脚轮', (-380, 10))],
        'door_park_b': [('mq_m_handle', 'r', '手推泵自带的拉手，高 92', (60, -110)), ('mr_b_arm', 'l', '压臂：压住托盘、钩住后沿', (-400, -20)), ('mr_b_pin_knob', 'r', '拉销：锁住压臂', (70, 10)), ('mr_b_prop', 'm', '踏板保险撑：撑着时踩不下脚踏', (40, 110))],
        'hand_b': [('mq_m_handle', 'm', '手推泵的拉手', (-80, -100)), ('mr_b_arm', 'l', '压臂压住托盘（另一根在右端）', (-60, 130)), ('mr_b_pin_knob', 'r', '拉销', (60, -40)), ('mr_b_prop', 'm', '踏板保险撑', (70, 60))]}
def anchors(name):
    s = SH[name]; tag = s['tags'][0]; xf = {DOOR: [[1, 0, 0, 0], [0, 1, 0, -93.0], [0, 0, 1, 0], [0, 0, 0, 1]]}; xf.update(PL['states'][s['xf']])
    r = raster(j(WORK, 'data', 'pieces_%s.npz' % tag), s['eye'], s['target'], s['hfov'], 1280, 720, xf=xf); FB = r['FB']; fpc = np.asarray(r['piece']); out = []
    for pc, side, text, off in CALL[name]:
        ys, xs = np.nonzero((FB >= 0) & np.isin(FB, np.flatnonzero(fpc == pc)))
        if len(xs) < 12: print('   no anchor', name, pc, len(xs)); continue
        if side == 'l': m = xs <= np.percentile(xs, 20)
        elif side == 'r': m = xs >= np.percentile(xs, 80)
        elif side == 't': m = ys <= np.percentile(ys, 20)
        elif side == 'b': m = ys >= np.percentile(ys, 80)
        else: m = np.ones(len(xs), bool)
        cx, cy = np.median(xs[m]), np.median(ys[m]); k = int(np.argmin((xs[m] - cx) ** 2 + (ys[m] - cy) ** 2)); out.append((int(xs[m][k]), int(ys[m][k]), text, off, int(len(xs))))
    return out
def frame(name):
    s = SH[name]; im = Image.open(j(WORK, 'views', 'raw', 'M1_%s_%s_%s.png' % (name, s['kind'], s['tags'][0]))).convert('RGB'); assert im.size == (1280, 720), im.size; d = ImageDraw.Draw(im); f = FB_(26)
    for x, y, text, off, n in anchors(name):
        tw = f.getlength(text); tx = min(max(x + off[0], 8), 1280 - tw - 12); ty = min(max(y + off[1], 8), 720 - 44); ex = tx + (tw / 2 if abs(tx + tw / 2 - x) < tw / 2 else (0 if tx > x else tw)); ey = ty + (36 if ty < y else 0)
        d.line([(x, y), (ex, ey)], fill=DARK, width=5); d.line([(x, y), (ex, ey)], fill=YEL, width=2); d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=YEL, outline=DARK, width=2)
        d.rectangle([tx - 8, ty - 2, tx + tw + 8, ty + 38], fill=DARK); d.text((tx, ty), text, font=f, fill=YEL)
    return im
W, H = 3888, 1864; sheet = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(sheet); X0 = [12 + i * 1292 for i in range(3)]; ra, rb = CK['versions']['A'], CK['versions']['B']; nA, nB = LO['rep']['A']['newTris'], LO['rep']['B']['newTris']
sp = RT['versions']['A']['simplePivot']
d.text((12, 12), '汐原「听澜」TL-26 机务舱 · 载泵检修车：泵怎样束紧、手推在哪里、停车怎样锁住 —— A / B 选稿（灰模，橙色 = 新增预览件）', font=FB_(40), fill=INK)
ROWS = (('A', 76, 'A 升降叉架：踏板端抬起叉架，叉口托住泵拉手 → 黄色顶杆当推把 → 驻车脚撑踩下锁车', ('door_turn_a', 'door_park_a', 'hand_a')),
        ('B', 908, 'B 压臂 + 拉销：两根压臂翻下压住托盘、钩住后沿 → 直接推泵的拉手 → 保险撑顶住脚踏，坞锁打不开', ('door_turn_b', 'door_park_b', 'hand_b')))
CAP = ('舱门机位 · 原地转到 45°（操作人胶囊在镜头前约 1 m，未画；站位见路线图）', '舱门机位 · 推回端墙坞位，束紧并锁车', '操作人手边 · 落位后俯看踏板端')
CAPX = {'hand_b': '操作人手边 · 落位后俯看踏板端（压臂远端的钩鼻在泵体下面，从这个站位看不到）'}
for tag, y0, head, names in ROWS:
    d.text((12, y0), head, font=FB_(34), fill=YEL)
    for i, nm in enumerate(names): sheet.paste(frame(nm), (X0[i], y0 + 52)); d.text((X0[i] + 4, y0 + 52 + 726), CAPX.get(nm, CAP[i]), font=F(26), fill=SUB)
ha, hb = ra['hold'], rb['hold']; y = 1744
d.text((12, y), 'A：叉架沿踏板端两根立柱升 %.0f cm，叉口离拉手 %.2f cm，托住泵的上部防前后倾倒；推力走车架，手高 %.0f、离身 %.0f cm。不压托盘：泵竖直方向只靠自重。新增 3 件 %d 三角。'
       % (LO['A']['yoke']['stroke'], ha['yokeToModuleSecuredCm'], ha['hands']['heightCm'], ha['hands']['fromCapsuleAxisCm'], nA), font=F(27), fill=INK)
d.text((12, y + 38), 'B：压臂在两根车梁内侧，离托盘面 %.1f cm，压住托盘并钩住后沿，拉销拔出 3 cm 后翻起；推力经泵拉手传给压臂，手高 %.0f、离身 %.0f cm。不管泵的上部。新增 6 件 %d 三角。'
       % (hb['armsToModuleSecuredCm'], hb['hands']['heightCm'], hb['hands']['fromCapsuleAxisCm'], nB), font=F(27), fill=INK)
d.text((12, y + 76), '两案都只在踏板端操作（入坞时柜端离柜面 5 cm，够不到）；路线相同：退 %.0f、原地转 90°、直推 %.0f，最窄 %.1f cm；底本四只固定直行轮须改万向脚轮。作者渲染（Blender Cycles，CPU），不是客户端画面。'
       % (sp['backOffCm'], sp['finalStraightCm'], sp['narrowest']['clearanceCm']), font=F(27), fill=SUB)
os.makedirs(j(WORK, 'views'), exist_ok=True); sheet.save(j(WORK, 'views', 'MR_ab.png')); print('MR_ab.png', sheet.size)
