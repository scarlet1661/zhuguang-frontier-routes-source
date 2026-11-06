# ART-OPT-02 (Claude): the proposal board - A native seat frame with the two strut islands of part_01838 outlined, B 2x crop of the
# left strut (as captured / outlined), C section schematic (current strip vs candidates C / A / B, glass line), D on-screen width table.
# Review board, not a player image; no asset is made. Usage: python o2_board.py <游戏 root> <proposal dir>
import sys, os, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT, P = sys.argv[1:3]
S = json.load(open(os.path.join(P, 'data', 'strut.json'), encoding='utf-8'))
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
F = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, RED, AMB = (14, 18, 22), (232, 238, 236), (176, 190, 190), (112, 128, 132), (94, 211, 197), (255, 80, 70), (255, 181, 71)
BW = 2200; im = Image.new('RGB', (BW, 2400), BG); d = ImageDraw.Draw(im)
def T(xy, s, w='Regular', px=17, col=INK): d.text(xy, s, font=F(w, px), fill=col)
T((40, 26), 'ART-OPT-02 提案 · 驾驶座正前方两根窗柱（只交问题与分件范围，未改模型）', 'Medium', 28)
T((40, 68), '原生 Shipping 驾驶座画面（2026-11-05 flight274，1080p / 720p）；机位 UE (725, 0, 187) cm、俯仰 0、水平视角 76°。玩家航行时这两根柱子始终在画面里。', 'Regular', 17, SUB)
EYE = np.array(S['camera']['eye_ue_cm']); f1080 = 960 / math.tan(math.radians(38))
def pr(p): return (960 + (p[1] - EYE[1]) / (p[0] - EYE[0]) * f1080, 540 - (p[2] - EYE[2]) / (p[0] - EYE[0]) * f1080)
fr = Image.open(os.path.join(ROOT, S['sources']['frames']['1080']['path'])).convert('RGB'); raw = fr.copy(); dd = ImageDraw.Draw(fr)
for side, info in S['struts'].items():
    top, bot = np.array(info['top_ue']), np.array(info['bottom_ue']); lat = np.array([0, 1, 0]) * info['width_cm'] / 2
    q = [pr(top - lat), pr(top + lat), pr(bot + lat), pr(bot - lat)]; dd.line(q + [q[0]], fill=RED, width=3)
y = 110
T((40, y), 'A  原生画面，红框 = part_01838 Finish_canopy_inner 中的两条斜条（各 2 个三角形）', 'Medium', 19); y += 34
im.paste(fr.resize((1100, 619), Image.LANCZOS), (40, y))
T((1170, y), 'B  左柱 2 倍（原样 / 红框）', 'Medium', 19)
cr = (150, 380, 470, 800); im.paste(raw.crop(cr).resize((480, 630), Image.LANCZOS), (1170, y + 34)); im.paste(fr.crop(cr).resize((480, 630), Image.LANCZOS), (1670, y + 34))
y += 680
T((40, y), '问题：两根窗柱各只是一条 4.5 cm 宽、零厚度的平面条（2 个三角形），贴在挡风玻璃内侧 0.4 cm，长 148 cm；没有截面、棱边和收口，', 'Regular', 18, INK); y += 30
T((40, y), '整根同一明暗，在驾驶座常用视距（1.1–1.8 m）读成一片「纸条 / 盒块」。下端插到仪表遮光罩后面。实测屏宽 1080p 36–46 px，其中约 6–7 px 的亮边不属于这四个部件（见问题 2）。', 'Regular', 18, INK); y += 50
# ---- C section schematic ----
T((40, y), 'C  截面示意（沿柱长看，单位 cm；上方为玻璃，下方朝驾驶员；只是尺寸草图，不是资源）', 'Medium', 19); y += 40
SC = 38.0; boxes = [('现状', 'current', DIM), ('推荐 C', 'C', ACC), ('参考 A', 'A', AMB), ('参考 B', 'B', AMB)]
for i, (cap, key, col) in enumerate(boxes):
    x0 = 80 + i * 520; cy = y + 60
    d.line((x0 - 20, cy - 0.4 * SC, x0 + 360, cy - 0.4 * SC), fill=(90, 140, 170), width=2); T((x0 + 300, cy - 0.4 * SC - 26), '玻璃', 'Regular', 13, (120, 160, 190))
    pts = [(x0 + 170 + u * SC, cy + v * SC) for u, v in S['sections_cm'][key]]
    if len(pts) == 2: d.line(pts, fill=col, width=4)
    else: d.polygon(pts, outline=col, fill=(30, 44, 48))
    T((x0, cy + 90), cap, 'Medium', 16, col)
    if key == 'current': T((x0, cy + 114), '宽 4.5、厚 0、离玻璃 0.4', 'Regular', 14, SUB)
    else:
        s = S['sections_cm'][key]; back = s[1][0] - s[0][0]; depth = max(v for _, v in s); ch = s[2][1]
        T((x0, cy + 114), '背宽 %.1f、深 %.1f（朝驾驶员）、倒角 %.1f' % (back, depth, ch), 'Regular', 14, SUB)
y += 200
# ---- D width table ----
T((40, y), 'D  驾驶座屏宽（px，垂直于柱线，取可见段 25 / 50 / 75 % 处；数值为模型几何，不含那条亮边）', 'Medium', 19); y += 36
cols = [('截面', 40), ('1080p 左柱', 260), ('1080p 右柱', 560), ('720p 左柱', 860), ('720p 右柱', 1160), ('判断', 1460)]
for c, x in cols: T((x, y), c, 'Medium', 16, ACC)
y += 30
W = S['screenWidth_px']; NAT = S['nativeWidth_px']
for key, judge in (('current', '基准'), ('C', '不超过现状 → 推荐'), ('A', '比现状宽 4–5 px'), ('B', '比现状宽 7–9 px')):
    T((40, y), {'current': '现状平面条', 'C': '推荐 C', 'A': '参考 A', 'B': '参考 B'}[key], 'Regular', 16)
    for (res, side), x in zip((('1080', 'left'), ('1080', 'right'), ('720', 'left'), ('720', 'right')), (260, 560, 860, 1160)):
        T((x, y), ' / '.join('%.0f' % v for v in W[side][res][key]), 'Regular', 16, SUB)
    T((1460, y), judge, 'Regular', 16, ACC if key == 'C' else (AMB if key in 'AB' else SUB)); y += 28
T((40, y), '原生画面实测（含亮边）', 'Regular', 16, DIM)
for (res, side), x in zip((('1080', 'left'), ('1080', 'right'), ('720', 'left'), ('720', 'right')), (260, 560, 860, 1160)):
    T((x, y), ' / '.join('%.0f' % v for v in NAT[side][res]), 'Regular', 16, DIM)
y += 50
# ---- E scope ----
T((40, y), 'E  分件替换范围（待批准后才动手）', 'Medium', 19); y += 34
SCOPE = ['只换 part_01838 里的两条斜条（左柱为第 70–71 面、右柱为第 68–69 面，共 4 个三角形）；同件 102 面主框、part_01839 密封条、三块玻璃都不动。',
         '截面按推荐 C：背面留在现在的平面（离玻璃 0.4 cm），朝驾驶员加深 1.0 cm，两侧 0.5 cm 倒角，两端封口；驾驶座 720p / 1080p 屏宽不超过现状。',
         '保留：部件原点与变换、单一材质槽 mat_0202、投影开、可视件无碰撞；下端仍藏在遮光罩后，不加看得见的新底座。',
         '面数：每根约 20 个三角形（6 边棱柱 + 两端封口），part_01838 由 106 增到约 140；不加看不见的细节。',
         '自检：与玻璃、密封条、主框无大于 1 mm² 的共面重叠；外部追尾视角不受影响（件在玻璃内侧）。']
for s in SCOPE: T((60, y), '· ' + s, 'Regular', 16, INK); y += 28
y += 14
T((40, y), 'F  请工程确认', 'Medium', 19); y += 34
QS = ['1  范围是否只限这两条斜条、保持单一材质槽；还是要连带同件主框或密封条。',
      '2  原生画面里每根柱右侧约 6–7 px 的亮边，不属于 part_01838 / 01839 / 三块玻璃 / 外部座舱件。请用单件显隐确认是哪个组件，决定是否一并纳入。',
      '3  验收口径：驾驶座 720p / 1080p 屏宽不超过现状，是否同意；朝驾驶员加深 1.0 cm 是否可接受。',
      '4  原生资源路径与 SHA、由谁导入替换（作者只交候选 FBX 与对照）。']
for s in QS: T((60, y), s, 'Regular', 16, SUB); y += 28
im = im.crop((0, 0, BW, y + 30)); im.save(os.path.join(P, 'o2-01-驾驶座窗柱提案.png')); print('O2_BOARD_OK', im.size)
