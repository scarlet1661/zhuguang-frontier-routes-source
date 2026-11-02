# ART-UI-05 (Claude, MAIN292): one-page player guide for the first cross-port industrial run - mine supply unlock, self-funded ore,
# processing at Qiming, collect, choose a buyer. One current-goal sentence per station; white = installed text already carries it, amber =
# the player loses the thread there and the sentence goes into the named installed prompt slot. Each row names the installed control that
# carries the next step, the cargo kind (contract / own) and the price kind (local deal / other-port estimate), plus the rule source.
# Numbers: Codex MAIN291 native run ledger (flight291-native.json) and sell-quotes.json (pt_sell_quotes.py). The bottom strip reuses the two
# delivered trade-page samples with station badges. PIL only, no game files written.
# Usage: python pt_route_guide.py <flight291-native.json> <sell-quotes.json> <processing-trade-sample.png> <parts-sell-sample.png> <out png>
import sys, json
from PIL import Image, ImageDraw, ImageFont
NATIVE, QUOTES, PROC_PNG, SELL_PNG, OUT = sys.argv[1:6]
FONT = 'C:/Windows/Fonts/msyh.ttc'; F = {s: ImageFont.truetype(FONT, s) for s in (14, 15, 16, 17, 18, 20, 22, 24, 26, 30)}
BG, PANEL, EDGE, TXT, DIM, TEAL, AMBER, ERR, GOOD = (12, 15, 18), (19, 31, 38), (54, 74, 82), (226, 233, 231), (112, 126, 131), (96, 214, 200), (255, 196, 92), (240, 120, 100), (120, 210, 140)
BLUE, VIOLET, ROW2 = (130, 170, 255), (196, 160, 255), (16, 24, 29)
KIND = {'合同货': BLUE, '自营货': GOOD, '本站成交价': TEAL, '异港预估价': VIOLET}

# ---- numbers from the native run and the sell quotes
L = json.load(open(NATIVE, encoding='utf-8'))['finalState']['economy']['ledger']
def entry(kind, **kw):
    return next(e for e in L if e['kind'] == kind and all(e.get(k) == v for k, v in kw.items()))
supply, ore, start, freight, collect = entry('contract', order='mine_supply'), entry('buy', good='ore'), entry('processing_start'), entry('contract', order='bulk'), entry('processing_collect')
SQ = json.load(open(QUOTES, encoding='utf-8')); R = {r['port']: r for r in SQ['quotes']}
left_ore, left_cost = ore['qty'] - start['input_units'], ore['cost'] - start['input_cost']

# ---- stations: (badge, place, goal, existing?, prompt note, next-step control, cargo [(kind, text)], price [(kind, text)], source)
ST = [
    ('①', '启明港 · 委托页', '接取「石脊矿场备件补给」并一键装货。', True,
     '现有：加工报价被拒时写"完成矿场补给委托后开放加工。"；石脊矿料行写"需先接矿场补给委托"',
     '委托页「石脊矿场备件补给」→「接取委托」→ 状态卡"一键装货" →「启航 · C」',
     [('合同货', '8 U 备件，从启明库存预留，只送不卖')], [('', '委托报酬，不是市价')],
     'Session.cpp:140 接单即开矿业与加工；Industry ReserveSupply 预留 8 U；Processing.cpp:46'),
    ('②', '石脊矿港 · 航行页', '点「卸货并结算」交付补给。', True,
     '现有：状态卡"卸货结算"；当前目标"已到站 · 右侧「航行」页点击「卸货并结算」"',
     '「卸货并结算」→ 日志"交付完成 · +%d CR"' % supply['delta'],
     [('合同货', '8 U 备件卸入矿场')], [('', '委托结算 +%d CR' % supply['delta'])],
     'View.cpp:52 Objective；Copy225 hud.next.deliver'),
    ('③', '石脊矿港 · 贸易页', '在贸易页自费买至少 4 U 矿料。', False,
     '断线：结算后状态卡"查看新订单"、委托页建议"查看新订单，或出售自营货物"——地表港不收购，也没提买矿 → 补到委托页「建议」行',
     '矿料行「买入」→ 报价"矿料 %d U · 应付 %d CR"→「确认交易」' % (ore['qty'], ore['delta'] * -1),
     [('自营货', '矿料 %d U，成本 = 应付 %d CR' % (ore['qty'], ore['cost']))], [('本站成交价', '「应付」'), ('异港预估价', '"整批预计差价"按目的地（默认启明）转卖矿料估，不是加工收益')],
     'Economy.cpp:94 石脊只卖矿料；:142 差价按目的地转卖；ViewTrade.cpp:82 低于 12 U 提示'),
    ('④', '石脊矿港 · 航行页', '选启明港启航，把矿料带回去加工。', False,
     '断线：买入回执"买入%d U 矿料 · %d CR"后没有去向 → 补到这条底部回执' % (ore['qty'], ore['cost']),
     '航行页港口行「启明港」→「启航 · C」→ 日志"自由航次：前往启明港"',
     [('自营货', '在船矿料 %d U · 成本 %d CR' % (ore['qty'], ore['cost']))], [('', '—')],
     'Processing.cpp:44 只在启明受理；View.cpp:40 选目的地提示'),
    ('⑤', '启明港 · 贸易页', '在贸易页顶部「委托加工」看价并确认。', False,
     '断线：到港状态卡仍是"查看新订单"；加工块虽已置顶（持矿 ≥ 4 U），要先点开贸易页 → 补到状态卡「下一步」',
     '「查看加工价格」→「确认加工」→ 日志"加工已受理：…两段航程后回启明港领取。"',
     [('自营货', '交 4 U 矿（成本 %d）+ %d CR；余 %d U 矿仍在船' % (start['input_cost'], start['fee'], left_ore))], [('', '加工费固定 %d CR · 含原料成本 %d CR' % (start['fee'], start['input_cost'] + start['fee']))],
     'Processing.cpp:41-52 报价门槛；HUD.cpp:564 持矿 ≥ 4 U 置顶；加工样板栏 1–2'),
    ('⑥', '远望站（或任一他港）', '接一单去别的港口再回启明，第二次到港即完工。', True,
     '现有：受理回执"两段航程后回启明港领取"；外港加工块"加工中 · 还需完成 1 段航程 / 请回启明港领取。"',
     '委托页选单「接取委托」（本例 工程物资 → 远望 +%d CR）→「启航 · C」→ 回启明' % freight['delta'],
     [('合同货', '这一程的委托'), ('', '配件在厂内，不占货位')], [('', '委托报酬')],
     'Processing.cpp:53-64 剩余段数；Copy226:49 不同港到站推进 1 周期；加工样板栏 3'),
    ('⑦', '启明港 · 贸易页', '在贸易页点「领取成品」。', False,
     '断线：完工回港没有"可领取"通知，状态卡仍是"查看新订单" → 补到同一状态卡位',
     '加工块"工程配件 4 U · 已完工"→「领取成品」→"已领取 · 工程配件 4 U 已装船"',
     [('自营货', '工程配件 4 U · 成本 %d CR（矿 %d + 加工费 %d）' % (collect['cost'], start['input_cost'], start['fee']))], [('', '—')],
     'Processing.cpp:20-25 领件；:61 货位不足保留在厂；加工样板栏 4–5'),
    ('⑧', '启明港 · 贸易页', '展开「卖到哪里」，比较各港应收和利润。', True,
     '现有：「卖到哪里 · 全部配件 4 U」（PartsOutlets）；可选：领件回执后半句指向它',
     '「卖到哪里」展开 → 启明 / 远望 / 麦穗各一行',
     [('自营货', '本批成本 %d CR' % SQ['held']['cost'])],
     [('本站成交价', '启明 现在应收 %d · 利润 %+d' % (R['haven']['total'], R['haven']['profit'])),
      ('异港预估价', '远望 约 %d（约 %+d）· 麦穗 约 %d（约 %+d）' % (R['relay']['total'], R['relay']['profit'], R['meadow']['total'], R['meadow']['profit']))],
     'TradeRoutes.cpp:8-43 直达后下一周期 + 整批 Quote；:48-62 PartsBrief；卖到哪里样板'),
    ('⑨a', '留在启明卖', '点「卖出」核对应收和成交后利润，再「确认交易」。', True,
     '现有：卖出报价"应收 / 成交后利润"；行情变了提示"价格已变化 · 请重新买入或卖出"',
     '工程配件行「卖出」→ 报价 →「确认交易」',
     [('自营货', '卖出 4 U')], [('本站成交价', '应收 %d · 成交后利润 %+d' % (R['haven']['total'], R['haven']['profit']))],
     'Economy.cpp:126-146 Quote（利润 = 应收 − 持货成本）；ViewTrade.cpp:112 QuoteSummary'),
    ('⑨b', '去远望 / 麦穗卖', '选好目的港启航，到站重新点「卖出」再成交。', True,
     '现有："异港按直达后的行情估算，运费另计"；到站卖出报价即成交价',
     '航行页港口行 →「启航 · C」→ 到站贸易页「卖出」→「确认交易」',
     [('自营货', '配件随船')], [('异港预估价', '出发前是估价'), ('本站成交价', '到站报价才算数')],
     'Economy ProjectedMarket 只推一周期；途中停别港或温室补齐会变'),
]

W = 2400
COLS = [(28, 196, '站 · 页面'), (236, 540, '当下目标（一句）'), (790, 600, '承接下一步的现有控件'), (1404, 300, '货物'), (1718, 330, '价格口径'), (2062, 310, '规则出处')]
scratch = ImageDraw.Draw(Image.new('RGB', (8, 8)))


OPEN, CLOSE = '“「（', '”」）。，；、：'


def cq(text):
    # Straight quotes in the copy above alternate open / close.
    out, k = '', 0
    for ch in text:
        if ch == '"':
            ch = '“' if k % 2 == 0 else '”'; k += 1
        out += ch
    return out


def wrap(text, font, width, first=None):
    # Closing punctuation hangs at the line end; an opening mark moves down with the next character.
    out, line = [], ''
    for ch in cq(text):
        if scratch.textlength(line + ch, font=font) > (width if out or first is None else first) and ch not in CLOSE:
            carry = line[-1] if line and line[-1] in OPEN else ''
            out.append(line[:len(line) - len(carry)]); line = carry
        line += ch
    return out + [line] if line else out


def chip_w(kind):
    return scratch.textlength(kind, font=F[15]) + 16


def chips_height(items, width):
    h = 0
    for kind, text in items:
        h += (22 * len(wrap(text, F[16], width, width - chip_w(kind) - 6)) + 6) if kind else 22 * len(wrap(text, F[16], width)) + 6
    return h


def row_height(s):
    _, _, goal, _, note, nxt, cargo, price, src = s
    hs = [24 + 30 * len(wrap(s[1], F[18], COLS[0][1])),
          30 * len(wrap(goal, F[22], COLS[1][1])) + 8 + 21 * len(wrap(note, F[15], COLS[1][1])),
          23 * len(wrap(nxt, F[17], COLS[2][1])), chips_height(cargo, COLS[3][1]), chips_height(price, COLS[4][1]),
          21 * len(wrap(src, F[15], COLS[5][1]))]
    return max(hs) + 24


proc, sell = Image.open(PROC_PNG).convert('RGB'), Image.open(SELL_PNG).convert('RGB')
SP = 1490 / proc.width; proc_s = proc.resize((1490, round(proc.height * SP)), Image.LANCZOS)
CROP = (608, 90, 1188, 1040); SS = proc_s.height / (CROP[3] - CROP[1]); sell_s = sell.crop(CROP).resize((round((CROP[2] - CROP[0]) * SS), proc_s.height), Image.LANCZOS)
heights = [row_height(s) for s in ST]
LEG = [('合同货 与 自营货', [('合同货', '接单时从港口库存预留、占你的货位；只能在目的地「卸货并结算」拿委托报酬，贸易页卖不了（"自营货物不足；委托货物不能出售。"）。"矿料外运 12 U"也是合同货：交给启明加工线库存，不进你的加工单。'),
                            ('自营货', '自己花钱买或领回的货，记入"持货"和"在船成本"；只在轨道港贸易页卖，地表港不收购。本线：③ 自购矿料、⑦ 领回的 4 U 工程配件。')]),
       ('本站成交价 与 异港预估价', [('本站成交价', '买入 / 卖出报价里的「应付 / 应收」和「成交后利润」：整批逐件算好，点「确认交易」即按此成交；行情变了会要求重新报价。'),
                                ('异港预估价', '「卖到哪里」的"预计应收 · 利润 约"、货品行"买后转售价差"（首件）、买入报价"整批预计差价"：按直达后下一周期行情估，运费另计；到站以新报价为准。')])]
LEG_H = max(50 + sum(25 * len(wrap(t, F[17], 1164 - 44 - chip_w(k))) + 10 for k, t in items) for _, items in LEG) + 6
Y_ROUTE = 100 + LEG_H + 26; Y_TABLE = Y_ROUTE + 128
H = Y_TABLE + 44 + sum(heights) + 40 + 60 + proc_s.height + 30
im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)


def text_block(x, y, text, font, width, fill, lh):
    for ln in wrap(text, font, width):
        d.text((x, y), ln, font=font, fill=fill); y += lh
    return y


def chip(x, y, kind):
    w = chip_w(kind)
    d.rounded_rectangle([x, y, x + w, y + 22], radius=4, fill=(24, 36, 42), outline=KIND[kind], width=2)
    d.text((x + w / 2, y + 11), kind, font=F[15], fill=KIND[kind], anchor='mm'); return w


def chips(x, y, items, width):
    for kind, text in items:
        if kind:
            w = chip(x, y, kind); lines = wrap(text, F[16], width, width - w - 6)
            d.text((x + w + 6, y + 1), lines[0], font=F[16], fill=TXT)
            for ln in lines[1:]:
                y += 22; d.text((x, y + 1), ln, font=F[16], fill=TXT)
            y += 28
        else:
            y = text_block(x, y + 1, text, F[16], width, DIM, 22) + 6
    return y


# ---- header
d.text((28, 16), '首趟跨港工业航线 · 玩家引导样板：矿场补给解锁 → 自费购矿 → 回启明加工 → 领件后选买家', font=F[30], fill=TXT)
d.text((28, 60), '每站一句当下目标。白字 = 现装文案已接上；琥珀 = 玩家会断线，这一句补进右侧注明的现有提示位（不加新控件）。数字取自 Codex MAIN291 原生回执；配件售价是 pt_sell_quotes.py 移植估算，待 Codex 核价。', font=F[18], fill=DIM)
# ---- legend
for j, (title, items) in enumerate(LEG):
    x = 28 + j * 1180; d.rounded_rectangle([x, 100, x + 1164, 100 + LEG_H], radius=6, fill=PANEL, outline=EDGE, width=2)
    d.text((x + 16, 110), title, font=F[24], fill=TXT); y = 150
    for kind, text in items:
        w = chip(x + 16, y + 2, kind); y = text_block(x + 28 + w, y, text, F[17], 1164 - 44 - w, TXT, 25) + 10
# ---- route strip
NODES = [('启明港', '①'), ('石脊矿港', '② ③ ④'), ('启明港', '⑤'), ('远望站等他港', '⑥'), ('启明港', '⑦ ⑧ ⑨a'), ('远望 / 麦穗', '⑨b')]
x, y = 28, Y_ROUTE
for k, (port, nums) in enumerate(NODES):
    w = max(d.textlength(port, font=F[22]), d.textlength(nums, font=F[20])) + 40
    d.rounded_rectangle([x, y, x + w, y + 84], radius=8, fill=PANEL, outline=TEAL if port == '启明港' else EDGE, width=2)
    d.text((x + w / 2, y + 24), port, font=F[22], fill=TXT, anchor='mm'); d.text((x + w / 2, y + 60), nums, font=F[20], fill=AMBER, anchor='mm')
    x += w
    if k < len(NODES) - 1:
        legs = ['补给委托', '自由航次带矿', '任一委托', '回启明', '可选']
        d.line([(x + 8, y + 42), (x + 124, y + 42)], fill=DIM, width=2); d.polygon([(x + 124, y + 36), (x + 136, y + 42), (x + 124, y + 48)], fill=DIM)
        d.text((x + 72, y + 30), legs[k], font=F[15], fill=DIM, anchor='mb'); x += 144
d.text((x + 24, y + 12), '加工工期 = 受理后两次到港（不同港口）', font=F[17], fill=DIM); d.text((x + 24, y + 44), '本例：启明受理 → 远望 → 启明完工', font=F[17], fill=DIM)
# ---- table
y = Y_TABLE
for cx, cw, title in COLS:
    d.text((cx, y), title, font=F[18], fill=DIM)
d.line([(28, y + 34), (W - 28, y + 34)], fill=EDGE, width=2); y += 44
for i, (s, h) in enumerate(zip(ST, heights)):
    badge, place, goal, ok, note, nxt, cargo, price, src = s
    if i % 2:
        d.rectangle([20, y - 6, W - 20, y + h - 14], fill=ROW2)
    d.text((COLS[0][0], y), badge, font=F[26], fill=AMBER if not ok else TEAL); text_block(COLS[0][0], y + 38, place, F[18], COLS[0][1], TXT, 30)
    yy = text_block(COLS[1][0], y, goal, F[22], COLS[1][1], TXT if ok else AMBER, 30)
    text_block(COLS[1][0], yy + 4, note, F[15], COLS[1][1], DIM if ok else AMBER, 21)
    text_block(COLS[2][0], y + 2, nxt, F[17], COLS[2][1], TXT, 23)
    chips(COLS[3][0], y + 2, cargo, COLS[3][1]); chips(COLS[4][0], y + 2, price, COLS[4][1])
    text_block(COLS[5][0], y + 2, src, F[15], COLS[5][1], DIM, 21)
    y += h
d.line([(28, y - 8), (W - 28, y - 8)], fill=EDGE, width=2)
# ---- reused samples
y += 24
d.text((28, y), '共用已交的两张贸易页样板（不重画）：', font=F[24], fill=TXT)
d.text((470, y + 4), cq('processing-trade-sample.png（左，MAIN292 已采用） · parts-sell-sample.png 中栏（右，现装已接 PartsOutlets，列名改为"买后转售价差"）'), font=F[17], fill=DIM)
y += 48; im.paste(proc_s, (28, y)); xs = 28 + proc_s.width + 24; im.paste(sell_s, (xs, y))


def badge(cx, cy, label, col=AMBER):
    w = d.textlength(label, font=F[20]) + 22
    d.rounded_rectangle([cx - w / 2, cy - 17, cx + w / 2, cy + 17], radius=17, fill=(40, 30, 10), outline=col, width=2); d.text((cx, cy), label, font=F[20], fill=col, anchor='mm')


# Badges sit at the right end of each sample column's title row, clear of its text.
for col, label in [(0, '⑤'), (1, '⑤'), (2, '⑥'), (3, '⑦'), (4, '⑦'), (5, '⑤ 失败'), (6, '⑦ 失败')]:
    badge(28 + (28 + col * 420 + 400) * SP - 40, y + 156 * SP, label, ERR if '失败' in label else AMBER)
badge(xs + sell_s.width + 26, y + (474 - CROP[1]) * SS, '⑨a'); badge(xs + sell_s.width + 26, y + (612 - CROP[1]) * SS, '⑧')
nx = xs + sell_s.width + 70; ny = y + 4
for t in ['样板里的 1240 CR / 192 CR 是示例数；', '本页数字按 MAIN291 原生回执：', '补给结算 +%d CR' % supply['delta'], '买矿 %d U · 应付 %d CR' % (ore['qty'], ore['cost']),
          '加工交 4 U 矿（成本 %d）+ %d CR' % (start['input_cost'], start['fee']), '领件 4 U 配件 · 成本 %d CR' % collect['cost'], '余 %d U 矿 · 成本 %d CR 仍在船' % (left_ore, left_cost), '',
          '美术缺口：无，全部复用。', '断线 4 处（③ ④ ⑤ ⑦）只补文案，', '放进现有提示位，由 Codex 接入。']:
    d.text((nx, ny), t, font=F[17], fill=TXT if t and not t.startswith('样板') else DIM); ny += 27
im.save(OUT); print('PT_ROUTE_GUIDE', OUT, im.size)
