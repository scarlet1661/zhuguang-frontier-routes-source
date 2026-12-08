# ART-UI-11 MAIN349 r1 (Claude): review board - the three decision frames (1080p large, 720p small). Usage: python ps1_sheets.py <work dir> <游戏 root>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT = sys.argv[1:3]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
PL = os.path.join(W, 'player'); im = Image.new('RGB', (1900, 1420), BG); d = ImageDraw.Draw(im)
T(d, (40, 28), 'ART-UI-11 MAIN349 r1 / E350-01 · 4 U 工程配件先卖 1 U → 余货 3 U 与成本 → 继续持有或卖出余货（启明港 第 6 周期）', 'Medium', 28)
T(d, (40, 76), '本档 4 U 成本 808 CR。MAIN350 实测：卖 1 U 实收 54（分摊 202，−148），余额 3609；余下 3 U 成本 606，启明报价 156（−450），远望约 264，麦穗约 352。', 'Regular', 18, SUB)
y = 118; BW, BH = 594, 334
for j, (f, cap, act) in enumerate([('ps-quote', '确认前：本次 1 U · 应收 54 · 分摊成本 202 · 剩余持货成本 606 · 亏损 148', '确认卖出 1 U'),
                                   ('ps-sold', '成交后：实收 54 · 持货 3 U · 剩余持货成本 606 · 余货三港报价', '卖出（数量行 = 余货 3 U，E350-01）'),
                                   ('ps-rest', '卖出余货：3 U · 应收 156 · 本批成本 606 · 亏损 450', '确认卖出 3 U')]):
    x = 40 + j * (BW + 22); im.paste(Image.open(os.path.join(PL, f + '-1080.png')).convert('RGB').resize((BW, BH), Image.LANCZOS), (x, y))
    T(d, (x, y + BH + 8), cap, 'Regular', 15, SUB); T(d, (x, y + BH + 30), '主动作：' + act, 'Regular', 15, AMB)
y += BH + 70; T(d, (40, y), '720p', 'Medium', 20, ACC); y += 32; SW, SH = 594, 334
for j, f in enumerate(('ps-quote', 'ps-sold', 'ps-rest')):
    x = 40 + j * (SW + 22); im.paste(Image.open(os.path.join(PL, f + '-720.png')).convert('RGB').resize((SW, SH), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + SW - 1, y + SH - 1), outline=DIM, width=1)
y += SH + 24
for l in ['底板改用 MAIN349 r2 实拍（parts-sell / parts-sold）：背景牌「已停靠 · 远望站 下一程」、通知「已领配件 4 U」、成交页无通知都照实拍。成交页画搬运结束后的静止状态（实拍为搬运中，按钮全灰、余额行在动画中）。',
          '规则按 MAIN350 现装：分摊成本、回执剩余持货成本、卖后数量 = 余货、回执比较表「报价 / CR」、同屏已有成本时末行不重复。1 U 的异港预估未实测，报价页比较港口保持收起。两笔成交各只提交一次。']:
    T(d, (40, y), l, 'Regular', 16, SUB); y += 28
y += 10; T(d, (40, y), '玩家图不带标注：player/。入口 partial-sale-sample.html；字段出处与开发日志见 partial-sale-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm349r1-01-先卖一部分配件.png')); print('M349R1_SHEET_OK')
