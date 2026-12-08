# ART-UI-11 MAIN356 r1 (Claude): review board - after the 启明港 settlement, compare 委托 and 自营交易 on F2; the trade branch quote / confirm.
# Usage: python tq_sheets.py <work dir> <游戏 root> <ART-UI-11 dir>
import sys, os
from PIL import Image, ImageDraw, ImageFont
W, ROOT, K = sys.argv[1:4]
FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC', 'HarmonyOS_Sans_SC_%s.ttf')
font = lambda w, px: ImageFont.truetype(FONTS % w, int(px))
BG, INK, SUB, DIM, ACC, AMB = (14, 18, 22), (232, 238, 236), (170, 186, 186), (110, 126, 130), (94, 211, 197), (255, 181, 71)
def T(d, xy, s, w='Regular', px=18, col=INK): d.text(xy, s, font=font(w, px), fill=col)
P = lambda k, t: os.path.join(W, 'player', '%s-%s.png' % (k, t)); P6 = lambda k, t: os.path.join(K, 'staging-main356', 'player', '%s-%s.png' % (k, t))
im = Image.new('RGB', (1900, 2000), BG); d = ImageDraw.Draw(im)
def paste(path, x, y, w, h):
    im.paste(Image.open(path).convert('RGB').resize((w, h), Image.LANCZOS), (x, y)); d.rectangle((x, y, x + w - 1, y + h - 1), outline=DIM, width=1)
T(d, (40, 26), 'ART-UI-11 MAIN356 r1（候选 staging-main356r1）· 启明港结算后的下一趟：比较委托与自营交易', 'Medium', 28)
T(d, (40, 72), '沿用现有 F2：委托 2 与交易 1 各看一页；自营交易接现装报价、确认、装货。余额 4871、持货 0 U 来自 MAIN356 回执；价格未实测留空。', 'Regular', 17, SUB)
y = 116; T(d, (40, y), '① 两条路并排（同一时刻，靠港页的两个分页）', 'Medium', 18, ACC); y += 32
BW, BH = 900, 506
paste(P6('hv-orders-a', '1080'), 40, y, BW, BH); T(d, (40, y + BH + 8), '委托 2：本港八单，默认精密仪器转运 → 远望站（staging-main356，按路径复用）', 'Regular', 15, SUB)
paste(P('hv-trade', '1080'), 40 + BW + 20, y, BW, BH); T(d, (40 + BW + 20, y + BH + 8), '交易 1（新增）：工程配件，持货 0 U，数量 8 U，「买入」为主键，「卖出」不可用', 'Regular', 15, AMB)
y += BH + 48; T(d, (40, y), '② 自营交易：买入 → 报价 → 确认买入（只提交一次）→ 成交与装货', 'Medium', 18, ACC); y += 32
paste(P('hv-trade-buy', '1080'), 40, y, BW, BH); T(d, (40, y + BH + 8), '报价（新增）：买入 8 U · 应付 ____ · 交易后余额 ____ · 交易后余舱 16 U · 确认买入 8 U / 取消报价', 'Regular', 15, AMB)
x3 = 40 + BW + 30
for i, l in enumerate(['底图：启明港原生买入报价（ore-quote），导航停在交易，货品全部 0 U。', '选中行从矿料移到工程配件（排第一，默认选中）；余额 4871（回执）。',
                       '浏览态右栏上半取麦穗原生浏览页（md-arrive），无持货时不出比较港口。', '「卖出」用启明港原生的不可用按钮样式；「买入」为静止主按钮。',
                       '数量按 8 U 展示（一个货位，MAIN355 货位 1 = 8 U）：余舱 24 − 8 = 16 U。', '应付、交易后余额：未实测留空。',
                       '报价最后一行按现装为「预计收益」或「亏损」（对目的港估价），', '正负待数据，暂不画。',
                       '确认后：成交与装货用文字卡（实付待数据；装货沿用已验流程）。', '取消报价或 Esc 回到交易页；双击、按住回车只确认一次。']):
    T(d, (x3, y + 10 + i * 28), l, 'Regular', 15, SUB)
y += BH + 48; T(d, (40, y), '720p', 'Medium', 18, ACC); y += 32
TW, TH = 445, 250
for j, k in enumerate(('hv-trade', 'hv-trade-buy')):
    x = 40 + j * (TW + 13); paste(P(k, '720'), x, y, TW, TH); T(d, (x, y + TH + 6), k + '-720', 'Regular', 14, DIM)
y += TH + 40
T(d, (40, y), '入口 haven-next.html（短流程，到港起）、next-order.html（麦穗起的整条链）；数据出处、待数据清单与开发日志见 next-trade-fields.md。', 'Regular', 16, DIM)
im.crop((0, 0, im.size[0], y + 40)).save(os.path.join(W, 'm356r1-01-委托与自营交易.png')); print('M356R1_SHEET_OK')
