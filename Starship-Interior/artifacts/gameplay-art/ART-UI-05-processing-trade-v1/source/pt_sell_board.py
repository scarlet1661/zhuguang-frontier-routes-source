# ART-UI-05 (Claude): "collected the parts - where to sell them" on the trade page. Left: the installed page at Qiming with 4 U parts held
# (market row + the installed 4 U sell quote). Right: the same page with one comparison block in an existing info / disclosure control.
# Side column: where every number comes from and the gaps. Numbers come from sell-quotes.json (pt_sell_quotes.py on Codex's MAIN291 native
# end state). PIL only. Usage: python pt_sell_board.py <sell-quotes.json> <out png>
import sys, json
from PIL import Image, ImageDraw, ImageFont
Q = json.load(open(sys.argv[1], encoding='utf-8')); OUT = sys.argv[2]
FONT = 'C:/Windows/Fonts/msyh.ttc'; F = {s: ImageFont.truetype(FONT, s) for s in (15, 16, 17, 18, 20, 21, 24, 26, 30)}
BG, PANEL, EDGE, TXT, DIM, TEAL, AMBER, ERR, GOOD = (12, 15, 18), (19, 31, 38), (54, 74, 82), (226, 233, 231), (112, 126, 131), (96, 214, 200), (255, 196, 92), (240, 120, 100), (120, 210, 140)
BTN, BTN_EDGE, TAG, CHIP = (28, 44, 52), (82, 110, 118), (128, 142, 148), (34, 52, 60)
R = {r['port']: r for r in Q['quotes']}; held = Q['held']; ic = Q['installedColumn']
W, H = 2420, 1040; im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
d.text((28, 16), '领回工程配件后卖到哪里 · 贸易页样板（启明港，在船 4 U 工程配件，成本 %d CR）' % held['cost'], font=F[30], fill=TXT)
d.text((28, 60), '数字按 Codex MAIN291 原生回执的领件后终态，用现装定价公式算出（pt_sell_quotes.py）。启明港按当前行情；远望、麦穗按抵达后的下一周期预估，与现装"到目的地差价"同一算法。', font=F[18], fill=DIM)


def panel(x, y, w, h, title, tcol):
    d.text((x, y), title, font=F[26], fill=tcol); y += 40
    d.rounded_rectangle([x, y, x + w, y + h], radius=6, fill=PANEL, outline=EDGE, width=2)
    for j, t in enumerate(['航行', '委托', '贸易', '升级', '账本']):
        cx = x + w / 5 * j + w / 10; d.text((cx, y + 8), t, font=F[17], fill=TXT if t == '贸易' else DIM, anchor='mt')
        if t == '贸易':
            d.line([(cx - 22, y + 32), (cx + 22, y + 32)], fill=TEAL, width=3)
    return y + 46


def btn(x, y, w, cap, on=True, hi=False, h=34):
    d.rounded_rectangle([x, y, x + w, y + h], radius=5, fill=BTN, outline=TEAL if hi else BTN_EDGE, width=2 if hi else 1); d.text((x + w / 2, y + h / 2), cap, font=F[18], fill=TXT if on else DIM, anchor='mm')


def tag(x, y, t):
    d.text((x, y), t, font=F[15], fill=TAG, anchor='ra')


def market_and_quote(x, y, w):
    btn(x + 12, y, w - 24, '贸易规则', True); y += 44
    d.text((x + 12, y), '数量', font=F[18], fill=TXT); btn(x + 70, y - 2, 60, '−'); d.text((x + 168, y + 1), '4 U', font=F[20], fill=TXT, anchor='mt'); btn(x + 210, y - 2, 60, '+'); y += 42
    d.text((x + 12, y), '货品', font=F[16], fill=DIM); d.text((x + 130, y), '买 · 卖（首件）', font=F[16], fill=DIM); d.text((x + 290, y), '到目的地差价', font=F[16], fill=DIM); y += 28
    d.text((x + 12, y), '…净水 / 食品 / 药品 / 矿料', font=F[16], fill=DIM); y += 28
    d.text((x + 12, y), '工程配件', font=F[20], fill=TXT); d.text((x + 130, y + 2), '%d · %d' % (ic['buyHereFirstUnit'], R['haven']['firstUnit']), font=F[20], fill=TXT)
    d.text((x + 290, y + 2), '▼ %+d' % ic['marginToDestinationFirstUnit']['relay'], font=F[20], fill=ERR); tag(x + w - 10, y + 28, '货品行'); y += 30
    d.text((x + 12, y), '库存 %d U · 持货 %d U' % (R['haven']['stockAtSale'] - 0, held['units']), font=F[17], fill=TXT); y += 26
    d.rounded_rectangle([x + 12, y, x + 64, y + 24], radius=4, fill=CHIP, outline=EDGE); d.text((x + 38, y + 12), '平稳', font=F[15], fill=TXT, anchor='mm'); y += 34
    bw = (w - 30) / 2; btn(x + 12, y, bw, '买入'); btn(x + 18 + bw, y, bw, '卖出', True, True); y += 46
    d.text((x + 12, y), '工程配件 %d U · 应收 %d CR' % (held['units'], R['haven']['total']), font=F[21], fill=TXT); y += 30
    d.text((x + 12, y), '成交后利润 %+d CR' % R['haven']['profit'], font=F[21], fill=ERR); tag(x + w - 10, y + 6, '卖出报价'); y += 32
    d.text((x + 12, y), '交易后余额 %d CR · 余舱 20 U' % (Q['credits'] + R['haven']['total']), font=F[17], fill=TXT); y += 30
    btn(x + 12, y, w - 24, '确认交易', True); y += 46
    return y


# ---- left: installed
xL, wP = 28, 560; y = panel(xL, 100, wP, 760, '现装：只看得到本港', DIM); y = market_and_quote(xL, y, wP)
d.text((xL + 12, y), '…委托加工块（已领件，回到"查看加工价格"）', font=F[16], fill=DIM)
def para(x, y, text, width, col, size=17):
    line = ''
    for ch in text:
        if d.textlength(line + ch, font=F[size]) > width:
            d.text((x, y), line, font=F[size], fill=col); y += size + 8; line = ''
        line += ch
    d.text((x, y), line, font=F[size], fill=col); return y + size + 12


notes = [('看得到：在启明港整批卖 4 U 实收 274、亏 52（卖出报价已按持货成本算利润）。', TXT),
         ('看不到：远望、麦穗能卖多少。"到目的地差价"只给当前航线目的地的首件差，而且是"本港买价 → 目的地卖价"：远望显示 ▼−1、麦穗显示 ▲+104，'
          '与手里这批货的实际利润（远望约 +22、麦穗约 +454）对不上。', AMBER)]
yy = 100 + 40 + 760 + 14
for n, col in notes:
    yy = para(xL, yy, n, wP, col)
# ---- middle: sample
xM = xL + wP + 30; y = panel(xM, 100, wP, 760, '样板：同一页加一块"卖到哪里"', TEAL); y = market_and_quote(xM, y, wP)
d.rounded_rectangle([xM + 10, y - 4, xM + wP - 10, y + 214], radius=6, outline=TEAL, width=2)
d.text((xM + 22, y + 4), '卖到哪里 · 工程配件 %d U' % held['units'], font=F[21], fill=TXT); tag(xM + wP - 20, y + 10, '现有信息块（Info / 展开）')
d.text((xM + 22, y + 34), '在船成本 %d CR（%.1f CR/U）' % (held['cost'], held['perUnit']), font=F[18], fill=DIM)
rows = [('启明港 · 现在', R['haven'], ''), ('远望站 · 到站后', R['relay'], '约'), ('麦穗站 · 到站后', R['meadow'], '约')]
yy = y + 64
for name, r, approx in rows:
    d.text((xM + 22, yy), name, font=F[19] if 19 in F else F[18], fill=TXT); d.text((xM + 200, yy), '%s应收 %d' % (approx, r['total']), font=F[19] if 19 in F else F[18], fill=TXT)
    d.text((xM + wP - 24, yy), '%s%+d' % (approx, r['profit']), font=F[20], fill=GOOD if r['profit'] > 0 else ERR, anchor='ra'); yy += 30
d.text((xM + 22, yy), '麦穗温室缺件加价中，卖出计入补给 4 / 8 U', font=F[16], fill=AMBER); yy += 24
d.text((xM + 22, yy), '地表港不收购 · 到站价按整批逐件下降，运费另计', font=F[16], fill=DIM)
yy = 100 + 40 + 760 + 14
for n in ['玩家一眼比较：现在卖亏 52；去远望约 +22；去麦穗约 +454。', '控件：货品行、卖出报价、信息块都已有；只新增这块的文字内容。', '只在持有该货品时出现；三个轨道港都列，不只当前航线目的地。']:
    yy = para(xM, yy, n, wP, TXT)
# ---- right: sources and gaps
xR = xM + wP + 40; wR = W - xR - 28
d.text((xR, 100), '报价来源核对（全部现装）', font=F[26], fill=TXT); yy = 148
src = [('首件买 · 卖', 'MarketRow226 → WFEconomy::TradeTotal(E, 本港, 1)'), ('到目的地差价', 'TradeTotal(ProjectedMarket(E, 目的地), 1, 卖) − 本港首件买价'),
       ('整批应收 274', '卖出报价 TradeTotal(E, 启明, 4, 卖)，逐件按库存 +1 降价'), ('成交后利润 −52', 'QuoteSummary：应收 − 持货成本（hold.parts.cost 326）'),
       ('远望 348 · 麦穗 780', '同一 TradeTotal(ProjectedMarket(E, 港), 4, 卖)：抵达推进一周期'), ('麦穗加价', 'UnitPrice：温室缺件且未承包时需求 +0.4，库存不计已补给件'),
       ('在船成本 326', '领件时 processing_collect 写入：矿 246 + 加工费 80'), ('地表港不收购', 'CanTrade：地表港只卖食品 / 矿料')]
for a, b in src:
    d.text((xR, yy), a, font=F[18], fill=TEAL); yy += 24
    line = ''
    for ch in b:
        if d.textlength(line + ch, font=F[16]) > wR:
            d.text((xR + 14, yy), line, font=F[16], fill=TXT); yy += 21; line = ''
        line += ch
    d.text((xR + 14, yy), line, font=F[16], fill=TXT); yy += 30
d.text((xR, yy + 6), '缺口（工程，无美术）', font=F[26], fill=AMBER); yy += 50
gaps = ['1 没有"其他港整批实收"的显示：函数都在，缺一段把 3 个轨道港的 TradeTotal(ProjectedMarket) 和持货成本拼成文字的逻辑。',
        '2 "到目的地差价"对持货玩家会误读（本港买价对首件卖价，不含持货成本）；样板不改它，靠新块给实际利润。',
        '3 预估只看下一周期：途中多停一港、或温室被别人补齐，价格会变；块内标"约"，成交以到站报价为准。',
        '4 账本"在船成本"是各货品合计（矿 246 + 配件 326 = 572），卖配件要看的只是 326；新块单列。']
for g in gaps:
    line = ''
    for ch in g:
        if d.textlength(line + ch, font=F[16]) > wR:
            d.text((xR, yy), line, font=F[16], fill=TXT); yy += 22; line = ''
        line += ch
    d.text((xR, yy), line, font=F[16], fill=TXT); yy += 32
im.save(OUT); print('PT_SELL_BOARD', OUT, im.size)
