# ART-OPT-01 (Claude): review board - original vs candidate, same camera and exposure, front / oblique / working distance (CPU Cycles stills),
# with the measured change per part beside each row. No text is drawn on the stills themselves.
# Usage: python opt01_sheet.py <work dir> <游戏 root>
import sys, os, json
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
ST = json.load(open(os.path.join(W, 'opt01-stats.json'), encoding='utf-8'))
IW, IH, X0, GX, ROWH, SIDE = 800, 450, 40, 16, 450 + 70, 560
im = Image.new('RGB', (X0 * 2 + 2 * IW + GX * 2 + SIDE, 150 + 3 * ROWH + 150), BG); d = ImageDraw.Draw(im)
T(d, (40, 26), 'ART-OPT-01（候选 staging-p0）· 系统诊断台边框材质层次 · 第一小样', 'Medium', 28)
T(d, (40, 72), 'CPU 重建静帧（Cycles CPU，按 batch_013.fbx 原网格与游戏材质公式），非 Unreal、非实机；同机位、同灯光、同曝光。候选未验证。', 'Regular', 17, SUB)
T(d, (X0, 112), '原状（MI_mat_0246 原值）', 'Medium', 18, DIM); T(d, (X0 + IW + GX, 112), '候选 OPT01_c1_frame（只换屏幕四周的边框 / 密封）', 'Medium', 18, ACC)
NAMES = {'front': '正面 · 约 0.95 m', 'oblique': '斜侧 45° · 约 1 m', 'work': '常用工作距离 · 约 0.45 m，FOV 64'}
y = 150
for cam in ('front', 'oblique', 'work'):
    for i, v in enumerate(('original', 'c1')):
        im.paste(Image.open(os.path.join(W, 'renders', '%s_%s.png' % (v, cam))).convert('RGB').resize((IW, IH), Image.LANCZOS), (X0 + i * (IW + GX), y))
    s = ST[cam]; x = X0 + 2 * (IW + GX) + 10
    T(d, (x, y), NAMES[cam], 'Medium', 19, INK)
    rows = [('边框 / 密封亮度', '%+.0f%%' % s['frame']['meanChangePct'], ACC), ('外壳亮度', '%+.1f%%' % s['shell']['meanChangePct'], SUB), ('把手亮度', '%+.1f%%' % s['grip']['meanChangePct'], SUB),
            ('屏幕青边亮度', '%+.1f%%' % s['screen']['meanChangePct'], SUB), ('台面发白面积', '%.0f%% → %.0f%%' % (s['face']['paleSharePctOriginal'], s['face']['paleSharePctCandidate']), ACC),
            ('外壳 / 边框明度比', '%.2f → %.2f' % (s['face']['shellToFrameOriginal'], s['face']['shellToFrameCandidate']), ACC), ('诊断台以外像素', '最大差 %d / 255' % s['outside']['maxAbsDiff8bit'], SUB)]
    for j, (a, b, c) in enumerate(rows): T(d, (x, y + 40 + 30 * j), a, 'Regular', 16, DIM); T(d, (x + 220, y + 40 + 30 * j), b, 'Medium', 16, c)
    y += ROWH
foot = ['只改一个新材质实例：part_02611 用 OPT01_c1_frame（Family 0、Tint ×0.4 同色相、Roughness 0.70）；外壳 / 把手 / 屏幕板及原 MI 都不变，mat_0246 另被货位部件共用，不改原件。',
        '依据：边框原设色为深色密封 #182428，导入时 sRGB 值按线性传入，游戏中显示为中浅灰，与外壳几乎同明度。网格、UV、屏幕、灯光、碰撞未动；屏幕区为运行时控件位置的深色占位（两组相同）。',
        '亮度为线性相对亮度均值，按同几何角色遮罩内部像素统计；发白面积 = 台面像素线性亮度 > 0.30 的比例。详见 opt01-notes.md 与 data/opt01-stats.json。']
for j, l in enumerate(foot): T(d, (40, y + 10 + 30 * j), l, 'Regular', 15, DIM)
im.save(os.path.join(W, 'opt01-01-诊断台边框材质对照.png')); print('OPT01_SHEET_OK', im.size)
