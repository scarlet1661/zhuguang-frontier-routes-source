# TL26 helm jump seat study (Claude): figures, now | A | B down | B up in a 2 x 2 grid with the same camera / lights / exposure per sheet, native 1280 x 720 tiles (no resampling).
#   JS_full_now_A_B.png    material preview, standing eye at the helm door sill on R2 (880, -270, 162)
#   JS_side_grey.png       grey, whole ship, low from aft-inboard: how the pan is carried and fixed to the wall
#   JS_prof_grey.png       grey, the jump seat pieces and the side locker alone, seen along +x from aft
# Usage: python -B js_figs.py <raw dir> <work dir (js_shots.json, layout.json, check.json, data/cams_now.json)> <out dir>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
RAW, W, OUT = sys.argv[1:4]; SH = {s['name']: s for s in json.load(open(os.path.join(W, 'js_shots.json'), encoding='utf-8'))['shots']}
CK = json.load(open(os.path.join(W, 'check.json'), encoding='utf-8')); LAY = json.load(open(os.path.join(W, 'layout.json'), encoding='utf-8'))
CA = {tuple(a['eye'][:2]): a for a in json.load(open(os.path.join(W, 'data', 'cams_now.json'), encoding='utf-8'))['eyes']}
F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
SRC = '图像来源：Blender CPU 设计预览（Claude），不是客户端实拍 · Cycles 64 采样 · P0 预览灯组 · 现状 = 当前累计装配（Interior_Crew 5cfc4996，含洗漱位 B）'
FLAGS = '只是选稿预览：未装船、未进 Unreal、未做 GPU 验证（installed / unrealVerified / gpuVerified = false）'
LAB = {'now': '现状（P0 灰模：落地方块座 45 × 48 × 45 + 靠背板）', 'A': 'A 薄壳壁挂副座', 'Bd': 'B 侧臂收折副座 · 放下', 'Bu': 'B 侧臂收折副座 · 收起'}
c = CA[(880.0, -270.0)]; pn = CK['now']['passage']; pa, pd, pu = CK['A']['passage'], CK['Bd']['passage'], CK['Bu']['passage']
rt = lambda v: CK[v]['routes']['R2_pilot']['marginToCapsuleCm']
VIS = ('机位选择：沿 R2 每 10 cm 一个站姿眼点（眼高 162）朝副座看；x ≤ 850 时被驾驶舱隔墙挡住，驾驶舱门槛 (880, −270) 处朝向玩家的各面 100%% 可见、无遮挡，'
       '再往里副座侧面背过去、画面也装不下整座。俯角 %.0f°，水平距离 %.0f cm' % (c['depressionDeg'], c['horizontalDistanceCm']))
WALL = '壁座（两版共用）：副座后面原本只有 58 高的侧柜，柜顶以上离舷侧内衬约 50 cm，没有墙可挂；两版都加一块 liner_tech 壁座板（宽 53、厚 2.7、z 20–118，贴侧柜正面），上面用罩板斜接到内衬（z 140）'
LA = ('A：一体薄壳 1.2 厚（liner），靠背直立、离壁座板 1.8，坐盆顶 z 41.4，前缘 r 4 下卷到 z 33.6；两侧 1.2 折边沿坐盆下方越往后越深（壁座处到 z 24），'
      '沿整条靠背上去，末端向外折成 4 片耳板，各两颗螺栓压在壁座板上；坐垫 3.5 厚包过下卷前缘，靠垫 z 47.5–100；坐盆下面是空的地面')
LB = ('B：壁座板上两只铝合金铰座夹一根 r 1.6 铰管（y −403.5, z 43.5）；两只 2 厚短侧臂套在铰管上，沿托盘两侧伸到 y −375.5，各两颗螺栓托住 1.2 厚托盘；'
      '收起时托盘、坐垫和侧臂绕铰管转 90°：坐垫面贴向固定靠垫（间隙 0.9），托盘底面朝外，侧臂端头的销钉滑进壁座上黄色挂钩的弧形槽（以铰管为圆心）扣住')
ENV = ('包络核对（驾驶椅 0–80° 每 1° 一档）：三种状态和驾驶椅都不相交；副座前缘到驾驶椅扫过范围的平面净宽 现状 %.1f → A %.1f / B 放下 %.1f / B 收起 %.1f（胶囊直径 64）；'
       'R2 余量 %.1f → %.1f / %.1f / %.1f；驾驶员看采样区 81 点可见 %d → %d / %d / %d' % (pn['clearPlanWidthCm'], pa['clearPlanWidthCm'], pd['clearPlanWidthCm'], pu['clearPlanWidthCm'],
       rt('now'), rt('A'), rt('Bd'), rt('Bu'), CK['now']['sight']['seatDrawn'], CK['A']['sight']['seatDrawn'], CK['Bd']['sight']['seatDrawn'], CK['Bu']['sight']['seatDrawn']))
SEAT = ('有人坐在副座上时小腿会伸进 R2 走道（按前缘向外 30 cm 估：现状 %.1f、A %.1f、B 放下 %.1f）；B 收起后前缘退到 y %.1f，走道余量 %.1f'
        % (CK['now']['seated']['R2marginToCapsuleCm'], CK['A']['seated']['R2marginToCapsuleCm'], CK['Bd']['seated']['R2marginToCapsuleCm'], pu['jumpSeatFrontY'], rt('Bu')))
def cam(s): return '机位：眼点 (%s) → 目标 (%s)，hfov %s，16:9' % (', '.join('%g' % v for v in s['eye']), ', '.join('%g' % v for v in s['target']), s['hfov'])
def grid(shot, kind, title, notes, fn):
    W1, H1, G, LH = 1280, 720, 12, 40; foot = [cam(SH[shot])] + notes + [SRC, FLAGS]
    im = Image.new('RGB', (2 * W1 + 3 * G, 56 + 2 * (LH + H1 + G) + 30 * len(foot) + 12), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(26), fill=INK)
    for k, tag in enumerate(('now', 'A', 'Bd', 'Bu')):
        x = G + (k % 2) * (W1 + G); y = 56 + (k // 2) * (LH + H1 + G); d.text((x + 4, y + 4), LAB[tag], font=F(22), fill=YEL if k else INK)
        src = Image.open(os.path.join(RAW, 'M1_%s_%s_%s.png' % (shot, kind, tag))).convert('RGB'); assert src.size == (W1, H1), src.size; im.paste(src, (x, y + LH))
    y = 56 + 2 * (LH + H1 + G)
    for i, t in enumerate(foot): d.text((G, y + 30 * i), t, font=F(16), fill=SUB)
    im.save(os.path.join(OUT, fn)); print(fn, im.size)
os.makedirs(OUT, exist_ok=True)
grid('full', 'look', '听澜 TL-26 · 驾驶舱副座 helm_jump_seat 选稿 · R2 驾驶舱门槛站姿全幅（同机位、同光照、原尺寸 1280×720）', [VIS, WALL, LA, LB, ENV, SEAT], 'JS_full_now_A_B.png')
grid('side', 'grey', '听澜 TL-26 · 驾驶舱副座选稿 · 斜侧灰模（整船，同机位、同尺度）：坐盆怎么承托、座椅怎么固定到墙上', [
    '从驾驶舱内靠船头、偏中线的低处看副座朝船头的一侧（两侧做法相同）：A 看折边从坐盆下方连到靠背、耳板压在壁座板上；B 看铰座、铰管、侧臂托住托盘，收起时侧臂端头销钉进挂钩槽', WALL], 'JS_side_grey.png')
grid('prof', 'grey', '听澜 TL-26 · 驾驶舱副座选稿 · 侧立面灰模（只显示副座件和侧柜，从船尾沿 +x 看，同机位）', [
    '侧柜（z 0–58）在后，壁座板贴柜面、罩板接到内衬；A 薄壳 + 折边 + 坐垫 / 靠垫的板厚和间隙；B 放下时侧臂水平托盘，收起时托盘立在靠垫前、侧臂竖起进挂钩'], 'JS_prof_grey.png')
