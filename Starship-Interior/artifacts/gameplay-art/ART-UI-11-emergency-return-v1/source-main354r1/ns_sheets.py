# ART-UI-11 MAIN354 r1 (Claude): review board - compare two 本港委托, accept, load, depart (values blank until the same-save captures).
# Usage: python ns_sheets.py <work dir> <游戏 root> <ART-UI-11 dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT, K = sys.argv[1:4]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
P = lambda k, t: os.path.join(W, 'player', '%s-%s.png' % (k, t))
im = Image.new('RGB', (1900, 1720), BG); d = ImageDraw.Draw(im)
def paste(path, x, y, w, h, frame=True):
    im.paste(Image.open(path).convert('RGB').resize((w, h), Image.LANCZOS), (x, y))
    if frame: d.rectangle((x, y, x + w - 1, y + h - 1), outline=DIM, width=1)
T(d, (40, 26), 'ART-UI-11 MAIN354 r1（候选）· 麦穗清仓后接下一单：比较 → 接取 → 装货 → 启航', 'Medium', 28)
T(d, (40, 72), '起点余额 3961 CR、空货舱（MAIN353 实测）。沿用现装工作台：F2 委托页逐行比较，接单后一键装货，F3 作业页装完再启航。运行时数值未实拍，全部留空。', 'Regular', 17, SUB)
y = 116; T(d, (40, y), '① F2 委托：点列表换选中项，右栏同一位置对照去向、货量、航线风险和报酬', 'Medium', 18, ACC); y += 32
BW, BH = 900, 506
paste(os.path.join(K, 'staging-main354', 'player', 'nx-orders-1080.png'), 40, y, BW, BH); paste(P('nx-orders-b', '1080'), 40 + BW + 20, y, BW, BH)
T(d, (40, y + BH + 8), '合作社收成回运（staging-main354 帧，按路径复用）· 去向 启明港（目录固定）', 'Regular', 15, SUB)
T(d, (40 + BW + 20, y + BH + 8), '边境补给（新增）· 去向随当前航线目的地，待实拍；储运 常温', 'Regular', 15, AMB)
y += BH + 44; T(d, (40, y), '② 接取委托 → 本趟委托 · 一键装货 → 作业 · 装货中（启航暗显）→ 已归位 · 启航 C', 'Medium', 18, ACC); y += 32
SW, SH = 560, 315; FLOW = [('nx-taken-a', '本趟委托 · 已接单 · 一键装货'), ('nx-loading', '装货中：还要装 __ U，启航 C 暗显'), ('nx-ready', '已归位：启航 C 为唯一主按钮')]
for j, (k, cap) in enumerate(FLOW):
    x = 40 + j * (SW + 70); paste(P(k, '1080'), x, y, SW, SH); T(d, (x, y + SH + 8), cap, 'Regular', 15, SUB)
    if j < 2: T(d, (x + SW + 22, y + SH // 2 - 16), '→', 'Medium', 26, ACC)
y += SH + 44; T(d, (40, y), '720p（同一组画面）', 'Medium', 18, ACC); y += 32
TW, TH = 445, 250
for j, k in enumerate(('nx-orders-b', 'nx-taken-b', 'nx-loading', 'nx-ready')):
    x = 40 + j * (TW + 13); paste(P(k, '720'), x, y, TW, TH); T(d, (x, y + TH + 6), k + '-720', 'Regular', 14, DIM)
y += TH + 40
for l in ['做法：麦穗 Meadow353 原生底板去字；委托页版式按石脊委托页、「已接单」行和标题行按启明港「在途委托」原生页拟合；作业页左栏、页签、货舱图从石脊原生作业页搬入（差分蒙版，背景仍是麦穗）。',
          '每次提交只发生一次：按住回车只接一次单、只装一次货、只启航一次；装货中按 C 只给原因。接单后再进委托页仍是已接单。',
          '待同档实拍：两单的货量、等级、航线风险及说明行、报酬三项；边境补给去向；还要装 / 货位 / 在船读数；接单后背后驾驶仪是否改显交付地。']:
    T(d, (40, y), l, 'Regular', 16, SUB); y += 30
y += 6; T(d, (40, y), '入口 next-order.html；数据出处、字段表与开发日志见 next-order-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm354r1-01-接下一单.png')); print('M354R1_SHEET_OK')
