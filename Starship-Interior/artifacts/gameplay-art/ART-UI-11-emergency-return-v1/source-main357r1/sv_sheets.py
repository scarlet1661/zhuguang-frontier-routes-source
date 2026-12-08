# ART-UI-11 MAIN357 r1 (Claude): review board - 自营配件到远望站：比较报价 → 部分出售／清仓 → 账本.
# Usage: python sv_sheets.py <work dir> <游戏 root> <ART-UI-11 dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT, K = sys.argv[1:4]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
P = lambda k, t: os.path.join(W, 'player', '%s-%s.png' % (k, t))
im = Image.new('RGB', (1900, 3000), BG); d = ImageDraw.Draw(im)
def paste(path, x, y, w, h):
    im.paste(Image.open(path).convert('RGB').resize((w, h), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + w - 1, y + h - 1), outline=DIM, width=1)
T(d, (40, 26), 'ART-UI-11 MAIN357 r1（候选 staging-main357r1）· 自营配件到远望站：比较报价 → 部分出售／清仓 → 账本', 'Medium', 28)
T(d, (40, 72), '8 U 工程配件在启明港买入 597 CR（MAIN357 回执原生值），运到结算后的默认目的地远望站。成本按现装公式分摊；远望站报价、实收、损益与余额未实测，留空。', 'Regular', 17, SUB)
BW, BH = 900, 506; y = 116
rows = [('① 到港比较，默认报价即清仓', 'sv-arrive', '持货 8 U · 比较港口：启明港 约 / 远望站 / 麦穗站 约，金额留空 · 成本 597 CR', 'sv-quote-all',
         '卖出 8 U · 应收 ____ · 本批成本 597 CR（盈亏行正负未知，未画）· 预估两港 约 ____'),
        ('② 部分出售：按「−」到 4 U', 'sv-quote-part', '卖出 4 U · 分摊成本 298 CR = floor(597×4/8) · 剩余持货成本 299 CR', 'sv-sold-part',
         '已成交 · 实收 ____ · 持货 4 U · 剩余持货成本 299 CR · 比较港口仍可看；留货去别港或在此卖完'),
        ('③ 清仓剩下的 4 U → 账本', 'sv-quote-rest', '卖出 4 U · 本批成本 299 CR；顶部是上一笔的成交通知', 'sv-ledger',
         '账本：首趟工业运输 3444 / −402 / 91 / 2951（现装规则）；这一趟在历史流水顶部：抵达、买入 −597、两笔卖出')]
for title, a, ca, b, cb in rows:
    T(d, (40, y), title, 'Medium', 18, ACC); y += 32
    paste(P(a, '1080'), 40, y, BW, BH); T(d, (40, y + BH + 8), ca, 'Regular', 15, AMB)
    paste(P(b, '1080'), 40 + BW + 20, y, BW, BH); T(d, (40 + BW + 20, y + BH + 8), cb, 'Regular', 15, AMB)
    y += BH + 48
T(d, (40, y), '一次清仓的另一条路（720p）与收据', 'Medium', 18, ACC); y += 32
TW, TH = 445, 250
for j, k in enumerate(('sv-sold-all8', 'sv-ledger8', 'sv-sold-all', 'sv-quote-part')):
    x = 40 + j * (TW + 13); paste(P(k, '720'), x, y, TW, TH); T(d, (x, y + TH + 6), k + '-720', 'Regular', 14, DIM)
y += TH + 40
for i, l in enumerate(['底图都是原生图：远望站到港 / 报价 / 售罄收据（Relay352）；部分收据右栏取启明港部分出售原图；账本取 11-05 远望站账本原图，历史流水面板取 Orders357 原图（20 行、滚动条）。',
                       '待工程确认：现装账本在结算后一旦有新流水，就回到「首趟工业运输」那一段（WFBusiness::FirstIndustrialRun 一直命中），这一趟的收益只在历史流水里。',
                       '入口 sale-trip.html；依据、留空项与开发日志见 sale-trip-fields.md。']):
    T(d, (40, y + i * 28), l, 'Regular', 16, DIM if i != 1 else AMB)
y += 3 * 28 + 20
im.crop((0, 0, im.size[0], y)).save(os.path.join(W, 'm357r1-01-到港出售与账本.png')); print('M357R1_SHEET_OK')
