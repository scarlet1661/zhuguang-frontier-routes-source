# ART-UI-11 MAIN349 (Claude): review board - the two decision frames (1080p large, 720p small). Usage: python ps_sheets.py <work dir> <游戏 root>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
PL = os.path.join(W, 'player'); im = Image.new('RGB', (1860, 1500), BG); d = ImageDraw.Draw(im)
T(d, (40, 28), 'ART-UI-11 MAIN349 · 4 U 工程配件先卖 1 U → 剩余持货成本 → 继续持有或出售（启明港 第 6 周期）', 'Medium', 30)
T(d, (40, 78), '本档 4 U 成本 808 CR（原料 728 + 加工费 80）。按现装规则分摊：卖 1 U 计 202 CR，余 3 U 留 606 CR。整批实收 210 CR 不按件平摊；1 U 与 3 U 报价未实测，留空。', 'Regular', 18, SUB)
y = 120; BW, BH = 896, 504
for j, (f, cap, act) in enumerate([('ps-quote', '确认前：本次 1 U · 应收（留空） · 分摊成本 202 · 剩余持货成本 606', '确认卖出 1 U'),
                                   ('ps-sold', '成交后：持货 3 U · 剩余持货成本 606 · 余货的异港预估（留空）', '卖出（按 3 U 重新报价）')]):
    x = 40 + j * (BW + 28); im.paste(Image.open(os.path.join(PL, f + '-1080.png')).convert('RGB').resize((BW, BH), Image.LANCZOS), (x, y))
    T(d, (x, y + BH + 8), cap, 'Regular', 16, SUB); T(d, (x, y + BH + 32), '主动作：' + act, 'Regular', 16, AMB)
y += BH + 74; T(d, (40, y), '720p', 'Medium', 20, ACC); y += 32; SW, SH = 640, 360
for j, f in enumerate(('ps-quote', 'ps-sold')):
    x = 40 + j * (SW + 28); im.paste(Image.open(os.path.join(PL, f + '-720.png')).convert('RGB').resize((SW, SH), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + SW - 1, y + SH - 1), outline=DIM, width=1)
y += SH + 24
for l in ['每屏只放当下决定要看的数：确认前是本次数量、应收与分摊成本（含卖后剩下多少成本）；成交后是余货数量与成本，异港预估在比较表里，末行不再重复成本。',
          '提案：部分卖出时「本批成本」改称「分摊成本」；成交回执加一行「剩余持货成本」（现装回执只列持货）。成交只提交一次（沿用 staging-main348r2 的 E349-01 修正）。']:
    T(d, (40, y), l, 'Regular', 17, SUB); y += 30
y += 10; T(d, (40, y), '玩家图不带标注：player/。入口 partial-sale-sample.html；字段出处见 partial-sale-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm349-01-先卖一部分配件.png')); print('M349_SHEET_OK')
