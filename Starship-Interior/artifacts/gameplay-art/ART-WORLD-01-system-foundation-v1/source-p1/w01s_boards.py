# ART-WORLD-01-P1 (Claude, MAIN257): preview boards of the approach slice (CPU concept, not Unreal / GPU):
#   previews/W01S-1-approach-pairs.png   five fixed poses, cockpit (FOV 76) | default external (FOV 52)
#   previews/W01S-2-dragged-views.png    the separately labelled dragged external views (HND, PAD)
#   previews/W01S-3-handoff.png          terrain loaded vs far-fill stand-in at 60 / 20 / 6 km + the height cross-section across the edge
#   previews/W01S-4-layers.png           independently selectable layers (star + star field, planet, moon, giant, rings experimental, all)
#   previews/W01S-5-sequence-sheet.png   every third frame of the 3 s descent, cockpit and external
#   previews/W01S-SEQ-descent-cockpit-720p.gif / -external-720p.gif   the 36-frame 3 s sequence, 1280 x 720, 12 fps
# Usage: python w01s_boards.py <source dir> <游戏 root> <work dir>
import sys, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC, ROOT, WORK = sys.argv[1:4]
FONT = 'C:/Windows/Fonts/msyh.ttc'; FR = os.path.join(WORK, 'frames'); OUT = os.path.join(WORK, 'previews'); os.makedirs(OUT, exist_ok=True)
J = lambda *p: json.load(open(os.path.join(WORK, *p), encoding='utf-8'))
f = lambda s: ImageFont.truetype(FONT, s); BG = (14, 16, 20); FG = (232, 236, 240); DIM = (160, 168, 178)


def fit(d, text, size, width):
    while size > 11 and d.textlength(text, font=f(size)) > width:
        size -= 1
    return f(size)


def header(w, title, sub):
    im = Image.new('RGB', (w, 92), BG); d = ImageDraw.Draw(im)
    d.text((24, 14), title, font=fit(d, title, 28, w - 48), fill=FG); d.text((24, 58), sub, font=fit(d, sub, 16, w - 48), fill=DIM); return im


def stack(parts):
    w = max(p.width for p in parts); out = Image.new('RGB', (w, sum(p.height for p in parts)), BG); y = 0
    for p in parts:
        out.paste(p, (0, y)); y += p.height
    return out


def grid(names, cols, tw=640, th=360):
    rows = (len(names) + cols - 1) // cols; im = Image.new('RGB', (cols * tw, rows * th), BG)
    for i, n in enumerate(names):
        im.paste(Image.open(os.path.join(FR, n + '.png')).convert('RGB').resize((tw, th), Image.LANCZOS), ((i % cols) * tw, (i // cols) * th))
    return im


CPU = 'CPU 概念：真实比例；大气为 FLIGHT-01 参数的 CPU 估算；非 Unreal / GPU，unrealVerified / gpuVerified / installed = false'
stack([header(1280, 'WORLD-01 P1 · 启明港 → 青禾港进近切片：五个固定位姿（左 座舱 FOV 76 · 右 外部默认机位 FOV 52）',
              '大气外 399 km → 大气边界 60 km → 大气内 20 km → 近地形交接 4 km → 本地门；位姿是合成视觉测试输入，不是飞行控制。' + 'CPU 概念，非 Unreal / GPU'),
       grid(['OUT-cp', 'OUT-ext', 'BND-cp', 'BND-ext', 'INT-cp', 'INT-ext', 'HND-cp', 'HND-ext', 'PAD-cp', 'PAD-ext'], 2)]).save(os.path.join(OUT, 'W01S-1-approach-pairs.png'), optimize=True)
stack([header(1280, 'WORLD-01 P1 · 外部拖拽机位（非默认，单列）', '玩家拖拽半圈后的视角；默认机位见 W01S-1。CPU 概念，非 Unreal / GPU'),
       grid(['HND-drag', 'PAD-drag'], 2)]).save(os.path.join(OUT, 'W01S-2-dragged-views.png'), optimize=True)
# ---------------------------------------------------------------- handoff board + cross-section
P = J('data', 'slice-composites-probes.json')['frames']; QH = J('data', 'qinghe-handoff.json')
H = {k: np.asarray(Image.open(os.path.join(WORK, 'textures', n)), float) / 65535 * 4000 for k, n in (('loaded', 'T_W01_qinghe_plateau_height.png'), ('far', 'T_W01_qinghe_plateau_height_far.png'))}
N = H['loaded'].shape[0]; EXT = QH['textures']['height']['extent_m']; TX = 2 * EXT / N; HALF = QH['rule']['squareHalf_m']; row = int(EXT / TX)
xs = (np.arange(N) + 0.5) * TX - EXT; sel = (xs >= 8000) & (xs <= 90000)
cw, ch_ = 1280, 440; cs = Image.new('RGB', (cw, ch_), BG); d = ImageDraw.Draw(cs); x0, x1, y0, y1 = 90, 1250, 50, 370
X = lambda x: x0 + (x - 8000) / (90000 - 8000) * (x1 - x0); Y = lambda z: y1 - z / 4000 * (y1 - y0)
d.rectangle((X(HALF - 500), y0, X(HALF), y1), fill=(40, 36, 28)); d.rectangle((X(HALF - 200), y0, X(HALF), y1), fill=(60, 52, 34))
for z in range(0, 4001, 1000):
    d.line((x0, Y(z), x1, Y(z)), fill=(45, 50, 58)); d.text((20, Y(z) - 9), '%d m' % z, font=f(13), fill=DIM)
for xk in range(10, 91, 10):
    d.text((X(xk * 1000) - 14, y1 + 8), '%d km' % xk, font=f(13), fill=DIM)
for key, col, wdt in (('far', (120, 200, 255), 2), ('loaded', (255, 180, 90), 2)):
    pts = [(X(x), Y(z)) for x, z in zip(xs[sel], H[key][row][sel])]; d.line(pts, fill=col, width=wdt)
d.text((x0, 4), '沿 +x 轴（y = 0）的行星壳海拔。橙 = 地形已加载：方块内落到地板，边带内收 15 m，外侧延续边缘高度 + 起伏，60 km 内降到海平面', font=f(14), fill=FG)
d.text((x0, 22), '蓝 = 地形未加载时的替身：方块内即冻结地形在纹素中心的高度，外侧与橙线相同', font=f(14), fill=FG)
d.text((X(HALF - 500) - 118, y1 - 24), '← 方块内：地形归属', font=f(12), fill=(230, 200, 140)); d.text((X(HALF) + 6, y1 - 24), '18 km 方块边 → 外侧：行星壳归属', font=f(12), fill=(230, 200, 140))
chk = QH['checks']['terrainOverShellSampled']
d.text((x0, y1 + 32), '实测：边带内行星壳始终比冻结地形低 ≥ %.1f m（%d 个三角形采样点）；方块内地板比最低地形顶点低 %.0f m；原始 FBX → 场地 = (-y, x, z)，36 块逐顶点一致'
       % (chk['minTerrainOverShell_m'], chk['samples'], -QH['checks']['innerFloorUnderLowestTerrain_m']), font=f(14), fill=DIM)
lines = []
for k in ('PRB-60k', 'PRB-20k', 'PRB-6k'):
    p = P[k]['pop']; lines.append('%s：切换差异 平均 %.1f / 99%% %.0f（sRGB 8 位，地形像素）；已加载帧方块内外亮度差 %s' % (k, p['meanAbsSrgb8_owned'], p['p99AbsSrgb8_owned'],
                                                                                     '%.1f' % p['loadedEdgeStepLumaSrgb8'] if p.get('loadedEdgeStepLumaSrgb8') is not None else '—'))
tx = Image.new('RGB', (1280, 30 * len(lines) + 20), BG); dt = ImageDraw.Draw(tx)
for i, l in enumerate(lines):
    dt.text((24, 10 + 30 * i), l, font=f(16), fill=FG)
stack([header(1280, 'WORLD-01 P1 · 青禾远近层交接（左 地形已加载 · 右 未加载替身）',
              '交接探针，非玩法机位。同一行星壳 + 区域反照率（冻结地形漫反射烘焙）+ 起伏法线；直接切换，不淡出地球、不露洞。CPU 概念，非 Unreal / GPU'),
       grid(['PRB-60k-loaded', 'PRB-60k-unloaded', 'PRB-20k-loaded', 'PRB-20k-unloaded', 'PRB-6k-loaded', 'PRB-6k-unloaded'], 2), tx, cs]).save(os.path.join(OUT, 'W01S-3-handoff.png'), optimize=True)
# ---------------------------------------------------------------- layers
stack([header(1280, 'WORLD-01 P1 · 可独立开关的层（位于量子门，无近景层）', '恒星 + 星野 · 青禾行星 · 矿业月体 · 母巨星（光环关 = 默认）· 光环（实验层，默认关）· 全部默认层。放大检视视场仅用于检查，不是玩法视场。'),
       grid(['LAY-star', 'LAY-agri', 'LAY-moon', 'LAY-giant', 'LAY-giant-rings', 'LAY-all'], 2)]).save(os.path.join(OUT, 'W01S-4-layers.png'), optimize=True)
# ---------------------------------------------------------------- sequence
SQ = J('data', 'slice-shots.json')['sequence']['frames']; idx = list(range(0, len(SQ), 3))
sheet = Image.new('RGB', (4 * 320 * 2, ((len(idx) + 3) // 4) * 180), BG)
for i, k in enumerate(idx):
    for j, v in enumerate(('coc', 'ext')):
        sheet.paste(Image.open(os.path.join(FR, 'SEQ_%s_%03d.png' % (v, k))).convert('RGB').resize((320, 180), Image.LANCZOS), ((i % 4) * 640 + j * 320, (i // 4) * 180))
stack([header(2560, 'WORLD-01 P1 · 进近序列 3 s / 12 fps（港上方 6000 → 1500 m，每 3 帧一格：左 座舱 · 右 外部默认机位）', '合成位姿；远景地形边缘与行星壳同屏的交接段。CPU 概念，非 Unreal / GPU'),
       sheet]).save(os.path.join(OUT, 'W01S-5-sequence-sheet.png'), optimize=True)
for v, name in (('coc', 'cockpit'), ('ext', 'external')):                 # the short 720p sequences (1280 x 720, 12 fps)
    gif = [Image.open(os.path.join(FR, 'SEQ_%s_%03d.png' % (v, k))).convert('RGB').quantize(colors=224, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
           for k in range(len(SQ))]
    gif[0].save(os.path.join(OUT, 'W01S-SEQ-descent-%s-720p.gif' % name), save_all=True, append_images=gif[1:], duration=83, loop=0, optimize=False)
print('W01S_BOARDS', sorted(os.listdir(OUT)), flush=True)
