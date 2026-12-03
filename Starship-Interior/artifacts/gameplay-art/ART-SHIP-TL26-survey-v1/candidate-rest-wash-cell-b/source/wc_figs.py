# TL26 rest cabin wash cell study (Claude): figures, now | A | B with the same camera / exposure / frame per sheet, stacked at native 1280 x 720 (no resampling).
#   WC_full_now_A_B.png    standing frames on R3 (110, -270, 162)
#   WC_close_now_A_B.png   the author close-up beside the stand pad
# Usage: python -B wc_figs.py <raw dir> <shots json> <work dir (layout.json, check.json, cams_now.json)> <out dir>
import sys, os, json
sys.dont_write_bytecode = True
from PIL import Image, ImageDraw, ImageFont
RAW, SHJ, W, OUT = sys.argv[1:5]; SH = {s['name']: s for s in json.load(open(SHJ, encoding='utf-8'))['shots']}
CK = json.load(open(os.path.join(W, 'check.json'), encoding='utf-8')); LAY = json.load(open(os.path.join(W, 'layout.json'), encoding='utf-8'))
CA = {tuple(a['eye'][:2]): a for a in json.load(open(os.path.join(W, 'cams_now.json'), encoding='utf-8'))['eyes']}[(110.0, -270.0)]
F = lambda sz: ImageFont.truetype(r'C:\Windows\Fonts\msyh.ttc', sz); BG = (24, 26, 28); INK = (236, 236, 232); SUB = (196, 196, 192); YEL = (255, 214, 120)
SRC = '图像来源：Blender CPU 设计预览（Claude），不是客户端实拍 · P0 预览灯组 · 曝光 0 · 现状 = 当前累计装配（Interior_Crew 5063baba，含储物柜 B、长凳 B、餐桌 / 备餐台 A、上下铺 A）'
LAB = {'now': '现状（灰模方盒 94 × 93 × 200）', 'A': 'A 嵌进湿墙的紧凑洗漱龛', 'B': 'B 带侧挡水板的一体浅盆'}
wa, wb = CK['A']['water'], CK['B']['water']; la, lb = LAY['A'], LAY['B']
LA = ('A：龛宽 %.0f × 高 %.0f × 深 %.0f；陶瓷槽盆沿 z %.0f、凸出墙面 2，深 %.1f–%.1f，槽底向后降 %.1f 到后沿黑色条形排水口；水龙头从龛后壁 z 124 伸出后朝下，出水口高出盆沿 %.0f；黄色按压阀在它右舷侧上方'
      % (la['niche']['widthCm'], la['niche']['z'][1] - la['niche']['z'][0], la['niche']['depthCm'], wa['rimZ'], wa['depthCm']['front'], wa['depthCm']['back'], la['basin']['fallCm'], wa['nozzle']['clearAboveRimCm']))
LB = ('B：一体浅盆 %.0f × %.0f，盆沿 z %.0f，深 %.1f–%.1f，盆底向后降 %.1f 到后部圆形地漏；两侧挡水板从后端 z 152 斜降到前端 108；水龙头从后部管井 z 121 伸出，出水口高出盆沿 %.0f；盆下柜体退后 4'
      % (lb['basin']['y'][1] - lb['basin']['y'][0], lb['basin']['x'][1] - lb['basin']['x'][0], wb['rimZ'], wb['depthCm']['front'], wb['depthCm']['back'], lb['basin']['fallCm'], wb['nozzle']['clearAboveRimCm']))
ST = '站位：两版盆前地面同一块格栅站垫（宽 52、深 53），人站在垫上面朝船尾，脚尖伸进 8 × 10 踢脚凹；两版主体都在原方盒占地内（A 盆沿凸出墙面 2），R3 通道余量 %.1f / %.1f（现状 %.1f）' % (
    CK['A']['routes']['R3_rest_to_watch']['marginToCapsuleCm'], CK['B']['routes']['R3_rest_to_watch']['marginToCapsuleCm'], CK['now']['routes']['R3_rest_to_watch']['marginToCapsuleCm'])
def vis(v, k): g = CK[v]['sight'][k]['groups']; return g['bowlFloor']['share'] * 100, g['drainTop']['share'] * 100, g['standPadTop']['share'] * 100
SG = lambda k: '本机位射线可见比例：A 盆底 %.0f%%、排水口 %.0f%%、站垫 %.0f%% · B 盆底 %.0f%%、地漏 %.0f%%、站垫 %.0f%%（A 龛的左舷侧壁、B 左舷挡水板各挡住盆底靠左舷的后部一条）' % (*vis('A', k), *vis('B', k))
FLAGS = '只是选稿预览：未装船、未进 Unreal、未做 GPU 验证（installed / unrealVerified / gpuVerified = false）'
def cam(s): return '机位：眼点 (%s) → 目标 (%s)，hfov %s，16:9' % (', '.join('%g' % v for v in s['eye']), ', '.join('%g' % v for v in s['target']), s['hfov'])
def stack(shot, title, note, fn, sight=True):
    W1, H1, G, LH = 1280, 720, 12, 40; foot = [cam(SH[shot]), note, LA, LB, ST] + ([SG(shot)] if sight else []) + [SRC, FLAGS]
    im = Image.new('RGB', (W1 + 2 * G, 56 + 3 * (LH + H1 + G) + 30 * len(foot) + 12), BG); d = ImageDraw.Draw(im); d.text((G, 12), title, font=F(24), fill=INK)
    for k, tag in enumerate(('now', 'A', 'B')):
        y = 56 + k * (LH + H1 + G); d.text((G + 4, y + 4), LAB[tag], font=F(22), fill=YEL if k else INK)
        src = Image.open(os.path.join(RAW, 'M1_%s_look_%s.png' % (shot, tag))).convert('RGB'); assert src.size == (W1, H1), src.size; im.paste(src, (G, y + LH))
    y = 56 + 3 * (LH + H1 + G)
    for i, t in enumerate(foot): d.text((G, y + 30 * i), t, font=F(14), fill=SUB)
    im.save(os.path.join(OUT, fn)); print(fn, im.size)
os.makedirs(OUT, exist_ok=True)
stack('full', '听澜 TL-26 · 休息舱洗漱位选稿 · R3 站姿全幅（同机位、同曝光、原尺寸 1280×720）',
      'R3 休息舱门内路点，眼高 162，朝船尾右舷：玩家看到的主要是洗漱位朝前那一面（x −100，斜 %.0f°，%.0f%% 采样点可见）；z 85 盆面处俯角 %.1f°，中间没有遮挡' % (
          __import__('math').degrees(__import__('math').atan2(270.0 - 143.5, 110.0 + 100.0)), CA['faceX']['share'] * 100, CA['basinFwd']['depressionDeg']), 'WC_full_now_A_B.png')
stack('close', '听澜 TL-26 · 休息舱洗漱位选稿 · 近景（同机位、同尺度、原尺寸 1280×720）', '作者近景：站垫前方偏左舷的空地，眼高 148；看出水口、盆底坡向和排水口（站垫在画面下方以外，看全幅）', 'WC_close_now_A_B.png')
