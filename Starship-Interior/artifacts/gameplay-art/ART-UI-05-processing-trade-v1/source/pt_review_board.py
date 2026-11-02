# ART-UI-05 (Claude, MAIN293): business review sample for the first industrial run, inside the existing ledger disclosure "经营明细".
# Left: what the installed disclosure shows after the parts are sold at Qiming (Python port of WFBusiness::Summary / Window, WFView::Business
# and WFView::Receipt on the MAIN291 native ledger plus the MAIN293 sale row). Middle: the same disclosure with one trip-scoped review block
# on top that follows the real ledger rows: contract settlements, self-funded ore, processing fee, cost kept in the collected parts, and the
# profit realised only at the sale. Right: the four MAIN293 sale endings, each reviewed on its own (mutually exclusive, never summed), plus
# the collected-not-sold state. PIL only, no game files written.
# Usage: python pt_review_board.py <flight291-native.json> <Trade293 verified.json> <out png> <out json>
import sys, json
from PIL import Image, ImageDraw, ImageFont
NATIVE, SALES, OUT, OUTJ = sys.argv[1:5]
FONT = 'C:/Windows/Fonts/msyh.ttc'; F = {s: ImageFont.truetype(FONT, s) for s in (14, 15, 16, 17, 18, 20, 22, 24, 26, 30)}
BG, PANEL, EDGE, TXT, DIM, TEAL, AMBER, ERR, GOOD = (12, 15, 18), (19, 31, 38), (54, 74, 82), (226, 233, 231), (112, 126, 131), (96, 214, 200), (255, 196, 92), (240, 120, 100), (120, 210, 140)
BLUE, VIOLET, TAG = (130, 170, 255), (196, 160, 255), (128, 142, 148)
NAMES = {'haven': '启明港', 'relay': '远望站', 'meadow': '麦穗站', 'mine_surface': '石脊矿港', 'agri_surface': '青禾地表港'}

D = json.load(open(NATIVE, encoding='utf-8'))['finalState']; E = D['economy']; L = E['ledger']; OPEN0 = E.get('opening', 0)
S293 = json.load(open(SALES, encoding='utf-8'))['sales']


# ---- installed rules (Python port; the engine is authoritative)
def window(rows, b, e, opening):
    w = dict(cash=0, freight=0, buys=0, sales=0, cost=0, maint=0, inv=0, trades=0)
    for r in rows[b:e + 1]:
        k, dl = r['kind'], r.get('delta', 0); w['cash'] += dl
        if k == 'contract':
            w['freight'] += dl
        elif k == 'buy':
            w['buys'] -= dl; w['trades'] += 1
        elif k == 'sell':
            w['sales'] += dl; w['cost'] += r.get('cost', 0); w['trades'] += 1
        elif k == 'maintenance':
            w['maint'] -= dl
        elif k == 'upgrade':
            w['inv'] -= dl
    w.update(opening=opening, closing=opening + w['cash'], profit=w['sales'] - w['cost'], realized=w['freight'] + w['sales'] - w['cost'] - w['maint']); return w


def summary(rows):
    last = prior = -1
    for j, r in enumerate(rows):
        if r['kind'] == 'contract':
            prior, last = last, j
    opening = OPEN0 + sum(r.get('delta', 0) for r in rows[:prior + 1])
    done = window(rows, prior + 1, last, opening) if last >= 0 else None
    return rows[last], done, window(rows, last + 1, len(rows) - 1, done['closing'] if done else OPEN0)


def business_text(rows, credits, held_cost):
    bill, w, o = summary(rows); t = bill['terms']
    out = ['最近已结算 · %s · %s' % (bill['id'], t['name']), '%s → %s' % (NAMES[t['origin']], NAMES[t['destination']]),
           '报酬 +%d · 服务费 −%d · 泵芯 −%d' % (t['gross'], t['service'], bill.get('parts', 0)),
           '货损 −%d · 交付品质 %d%% · 委托净收入 %d CR' % (bill.get('loss', 0), bill.get('quality', 100), bill['delta']),
           '经营区间：上次结算后 → 本次结算', '购货支出 %d · 卖货收入 %d · 已售成本 %d' % (w['buys'], w['sales'], w['cost']),
           '已实现贸易利润 %+d · 另付维护 %d · 改装投入 %d' % (w['profit'], w['maint'], w['inv']),
           '现金净变动 %+d CR（%d → %d）' % (w['cash'], w['opening'], w['closing']), '已实现经营收益 %+d CR（改装投入另列）' % w['realized']]
    if o['trades'] > 0 or o['maint'] > 0 or o['inv'] > 0:
        out += ['该单结算之后：现金 %+d · 已实现贸易利润 %+d' % (o['cash'], o['profit']),
                '购货 %d · 卖货 %d · 已售成本 %d · 维护 %d · 改装 %d' % (o['buys'], o['sales'], o['cost'], o['maint'], o['inv'])]
    out.append('当前余额 %d CR · 在船购货成本 %d CR 尚未兑现' % (credits, held_cost)); return out, w


# ---- the trip: first mining_accept up to the sale of the collected parts
def row(kind, **kw):
    return next(r for r in L if r['kind'] == kind and all(r.get(k) == v for k, v in kw.items()))


start = next(j for j, r in enumerate(L) if r['kind'] == 'mining_accept')
c1, c2, buy, pstart, coll = row('contract', order='mine_supply'), row('contract', order='bulk'), row('buy', good='ore'), row('processing_start'), row('processing_collect')
freight = c1['delta'] + c2['delta']; ore_left = E['hold']['ore']['cost']; credits0 = D['credits']


def ending(s):
    ticks = [{'kind': 'market_tick', 'delta': 0, 'port': 'relay'}] if s['viaRelay'] else []
    ticks += [] if s['port'] == 'haven' else [{'kind': 'market_tick', 'delta': 0, 'port': s['port']}]
    rows = L + ticks + [{'kind': 'sell', 'port': s['port'], 'good': 'parts', 'qty': 4, 'delta': s['proceeds'], 'cost': s['cost'], 'profit': s['profit']}]
    trip = rows[start:]; cash = sum(r.get('delta', 0) for r in trip); realized = freight + s['profit']
    assert cash == realized - ore_left, 'trip cash must equal realized minus the ore still held'
    return dict(port=s['port'], viaRelay=s['viaRelay'], cycle=s['cycle'], proceeds=s['proceeds'], cost=s['cost'], profit=s['profit'], realized=realized,
                cashFrom=OPEN0 + sum(r.get('delta', 0) for r in L[:start]), cashTo=credits0 + s['proceeds'], tripCash=cash, greenhouse=s['greenhouseSupplied'], rows=rows)


ENDS = [ending(s) for s in S293]; HV = ENDS[0]
inst, inst_w = business_text(HV['rows'], HV['cashTo'], ore_left)
receipt = ['已结算 · %s' % c2['id'], '报酬 +%d · 服务费 −%d' % (c2['terms']['gross'], c2['terms']['service']), '泵芯 −%d · 货损 −%d · 品质 %d%%' % (c2['parts'], c2['loss'], c2['quality']),
           '净收入 %d CR · 自营货物另行出售' % c2['delta']]
gap80 = inst_w['freight'] - inst_w['buys'] - inst_w['cash']


def review(e):
    """the proposed block, after the parts are sold (e) or before (None)"""
    head = ['首趟工业运输复盘 · %s 接单 → 配件%s' % (c1['id'], '卖出' if e else '待售')]
    lines = [('委托结算（已到账）', TEAL, None), ('  %s %s' % (c1['id'], c1['terms']['name']), TXT, '+%d' % c1['delta']), ('  %s %s' % (c2['id'], c2['terms']['name']), TXT, '+%d' % c2['delta']),
             ('自费购矿（付现，成本留在货里）', TEAL, None), ('  石脊 矿料 %d U' % buy['qty'], TXT, '%d' % buy['delta']),
             ('  4 U 进厂 %d · 4 U 在船 %d' % (pstart['input_cost'], buy['cost'] - pstart['input_cost']), DIM, None),
             ('加工费（付现，计入配件成本）', TEAL, None), ('  委托加工 4 U 矿 → 4 U 配件', TXT, '%d' % pstart['delta']),
             ('领件（不动现金，成本留在货里）', TEAL, None), ('  工程配件 4 U · 成本 %d' % coll['cost'], TXT, '±0'), ('  = 矿 %d + 加工费 %d' % (pstart['input_cost'], pstart['fee']), DIM, None),
             ('出售（这时才实现利润）', TEAL, None)]
    if e:
        lines += [('  %s 4 U · 实收 %d · 成本 %d' % (NAMES[e['port']], e['proceeds'], e['cost']), TXT, '+%d' % e['proceeds']), ('  配件利润', TXT, '%+d' % e['profit'])]
        tot = [('本趟已实现经营收益 %+d' % e['realized'], GOOD if e['realized'] > 0 else ERR), ('= 运输 %d + 配件利润 %+d' % (freight, e['profit']), DIM),
               ('现金 %d → %d（%+d）' % (e['cashFrom'], e['cashTo'], e['tripCash']), TXT), ('= 已实现 %d − 在船矿料 %d' % (e['realized'], ore_left), DIM),
               ('在船未兑现：矿料 4 U · 成本 %d' % ore_left, AMBER)]
    else:
        lines += [('  尚未出售 · 配件成本 %d 未实现' % coll['cost'], AMBER, None), ('  各港预计见贸易页「卖到哪里」', DIM, None)]
        tot = [('本趟已实现经营收益 %+d' % freight, GOOD), ('= 运输 %d（配件尚未卖）' % freight, DIM), ('现金 %d → %d（%+d）' % (HV['cashFrom'], credits0, credits0 - HV['cashFrom']), TXT),
               ('在船未兑现：配件 %d + 矿料 %d = %d' % (coll['cost'], ore_left, coll['cost'] + ore_left), AMBER)]
    return head, lines, tot


json.dump({'source': {'native291': NATIVE, 'sales293': SALES}, 'tripStartLedgerIndex': start, 'freight': freight, 'ore': {'qty': buy['qty'], 'paid': -buy['delta'], 'toFactory': pstart['input_cost'], 'held': ore_left},
           'processingFee': pstart['fee'], 'partsCost': coll['cost'], 'collectedNotSold': {'realized': freight, 'cash': [HV['cashFrom'], credits0], 'heldCost': coll['cost'] + ore_left},
           'endings': [{k: v for k, v in e.items() if k != 'rows'} for e in ENDS],
           'installedAfterHavenSale': {'lines': inst, 'completedWindowCash': inst_w['cash'], 'freight': inst_w['freight'], 'purchases': inst_w['buys'], 'unexplained': gap80}},
          open(OUTJ, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ---- board
W, H = 2600, 1230; im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)


def wrap(text, font, width):
    # ASCII runs (numbers, ids) stay whole; closing punctuation hangs at the line end.
    out, line, toks, cur = [], '', [], ''
    for ch in text:
        if ch.isascii() and (ch.isalnum() or ch in '-+_.:/'):
            cur += ch; continue
        if cur:
            toks.append(cur); cur = ''
        toks.append(ch)
    toks += [cur] if cur else []
    for tk in toks:
        if d.textlength(line + tk, font=font) > width and tk not in '，。；、）' and line:
            out.append(line); line = ''
        line += tk
    return out + [line] if line else out


def para(x, y, text, size, col, width, lh=None):
    for ln in wrap(text, F[size], width):
        d.text((x, y), ln, font=F[size], fill=col); y += lh or size + 8
    return y


def tabs(x, y, w):
    for j, t in enumerate(['航行', '委托', '贸易', '升级', '船员', '账本']):
        cx = x + w / 6 * j + w / 12; d.text((cx, y), t, font=F[16], fill=TXT if t == '账本' else DIM, anchor='mt')
        if t == '账本':
            d.line([(cx - 20, y + 24), (cx + 20, y + 24)], fill=TEAL, width=3)
    return y + 36


def ledger_top(x, y, w, credits, held):
    d.text((x + 12, y), '余额', font=F[16], fill=DIM); d.text((x + 12, y + 20), '%d CR' % credits, font=F[30], fill=TXT); y += 62
    d.text((x + 12, y), '在船货物成本 %d CR（未兑现）' % held, font=F[16], fill=TXT); y += 26
    d.text((x + 12, y), '最近委托 %s · 净收入 %d CR' % (c2['id'], c2['delta']), font=F[17], fill=TXT); y += 32
    d.rounded_rectangle([x + 10, y, x + w - 10, y + 30], radius=5, fill=(28, 44, 52), outline=TEAL, width=2); d.text((x + w / 2, y + 15), '收起经营明细', font=F[17], fill=TXT, anchor='mm')
    d.text((x + w - 20, y + 15), '现有展开区 Disclosure', font=F[14], fill=TAG, anchor='rm'); return y + 40


d.text((28, 16), '首次工业运输 · 经营复盘样板：沿实际流水分开委托结算、加工费、留在货里的成本和出售时才实现的利润', font=F[30], fill=TXT)
d.text((28, 60), '数字取自 Codex MAIN291 原生账本（14 行）与 MAIN293 原生出售回执；现装文本由 WFBusiness::Summary / WFView::Business 的 Python 移植生成，以引擎为准。只用账本页现有「经营明细」展开区，不加新控件。', font=F[18], fill=DIM)

# left: installed
xL, wP = 28, 600; d.text((xL, 100), '现装：卖在启明后，展开「经营明细」', font=F[24], fill=DIM)
d.rounded_rectangle([xL, 140, xL + wP, 930], radius=6, fill=PANEL, outline=EDGE, width=2); y = tabs(xL, 150, wP); y = ledger_top(xL, y, wP, HV['cashTo'], ore_left)
for t in receipt:
    d.text((xL + 22, y), t, font=F[16], fill=DIM); y += 23
y += 6
for t in inst:
    col = AMBER if t.startswith('现金净变动') or t.startswith('最近已结算') else TXT
    d.text((xL + 22, y), t, font=F[16], fill=col); y += 23
d.text((xL + wP - 14, 912), 'WFView::Receipt + WFView::Business', font=F[14], fill=TAG, anchor='rb')
yy = 946
for t, col in [('看不到：BR-001 +%d 属于上一个结算区间；本页的经营区间从它结算之后才开始。' % c1['delta'], AMBER),
               ('对不上：现金 %+d，可分项只有运输 %d − 购货 %d = %d，差的 %d 是加工费，现装不列。' % (inst_w['cash'], inst_w['freight'], inst_w['buys'], inst_w['freight'] - inst_w['buys'], gap80), AMBER),
               ('分不开：领件时 %d 的配件成本没有单列；卖出后只剩"已售成本"，看不出含 %d 加工费。' % (coll['cost'], pstart['fee']), AMBER),
               ('BR-002 的报酬在结算单和经营区间里各出现一次（重复，可删一处）。', DIM)]:
    yy = para(xL, yy, t, 17, col, wP) + 4

# middle: sample
xM = xL + wP + 30; d.text((xM, 100), '样板：同一展开区顶部加一块"本趟复盘"', font=F[24], fill=TEAL)
d.rounded_rectangle([xM, 140, xM + wP, 930], radius=6, fill=PANEL, outline=EDGE, width=2); y = tabs(xM, 150, wP); y = ledger_top(xM, y, wP, HV['cashTo'], ore_left)


def draw_review(x, y, w, e, big=True):
    head, lines, tot = review(e); fs = 17 if big else 15; lh = 25 if big else 21
    d.text((x, y), head[0], font=F[20 if big else 16], fill=TXT); y += 34 if big else 26
    for t, col, amt in lines:
        d.text((x, y), t, font=F[fs], fill=col)
        if amt:
            d.text((x + w, y), amt, font=F[fs], fill=GOOD if amt.startswith('+') and amt != '+0' else ERR if amt.startswith('-') else TXT, anchor='ra')
        y += lh
    d.line([(x, y + 4), (x + w, y + 4)], fill=EDGE); y += 12
    for t, col in tot:
        d.text((x, y), t, font=F[fs + (1 if big and col in (GOOD, ERR) else 0)], fill=col); y += lh
    return y


y = draw_review(xM + 22, y, wP - 44, HV) + 8
d.text((xM + 22, y), '（以下原经营明细不变：结算单、经营区间、余额）', font=F[15], fill=DIM)
yy = 946
for t in ['每行只来自一条实际流水；四类分开：委托结算到账即实现；买矿、加工费付现但成本进货；领件不动现金；出售时才有利润。',
          '本趟从第一次接取矿场补给（mining_accept）算到这批配件卖出，跨过 BR-002 的结算，不再被结算切开。',
          '现金和收益差多少就写差在哪：差额 = 仍在船的矿料成本，账能对上。']:
    yy = para(xM, yy, t, 17, TXT, wP) + 4

# right: endings
xR = xM + wP + 40; wR = W - xR - 28
d.text((xR, 100), '出售结局：四选一，互斥，各自复盘，不相加', font=F[24], fill=TXT)
d.text((xR, 134), '游戏里只会出现实际发生的那一个；下面四栏是 MAIN293 从同一领件终态分别飞抵成交的回执。', font=F[16], fill=DIM)
cw = (wR - 3 * 16) / 4
for i, e in enumerate(ENDS):
    x = xR + i * (cw + 16); y = 170
    d.rounded_rectangle([x, y, x + cw, y + 300], radius=6, fill=PANEL, outline=TEAL if i == 0 else EDGE, width=2)
    title = ('先远望再%s' if e['viaRelay'] else '%s') % NAMES[e['port']]
    d.text((x + 14, y + 10), title, font=F[20], fill=TXT); d.text((x + 14, y + 40), '第 %d 周期%s' % (e['cycle'], ' · 现卖' if e['port'] == 'haven' else ' · 直达' if not e['viaRelay'] else ''), font=F[15], fill=DIM)
    rows_ = [('实收', '%d' % e['proceeds'], TXT), ('配件成本', '%d' % e['cost'], TXT), ('配件利润', '%+d' % e['profit'], GOOD if e['profit'] > 0 else ERR),
             ('本趟已实现', '%+d' % e['realized'], GOOD), ('现金', '%d → %d' % (e['cashFrom'], e['cashTo']), TXT)]
    yy = y + 72
    for a, b, col in rows_:
        d.text((x + 14, yy), a, font=F[17], fill=DIM); d.text((x + cw - 14, yy), b, font=F[18], fill=col, anchor='ra'); yy += 30
    note = '计入温室补给 4 / 8 U' if e['greenhouse'] else '第 6 周期外援已补齐，温室加价结束' if e['viaRelay'] else '在本港就地成交' if e['port'] == 'haven' else '无加价，按到站行情成交'
    para(x + 14, yy + 6, note, 15, AMBER if e['greenhouse'] or e['viaRelay'] else DIM, cw - 28, 20)
d.text((xR, 486), '四栏共用同一段前置流水（运输 +%d、买矿 %d、加工费 %d），只换最后一行出售；把四栏收入加起来没有意义。' % (freight, buy['delta'], pstart['delta']), font=F[16], fill=AMBER)
# right: collected, not sold
d.text((xR, 524), '同一块在领件后、出售前', font=F[22], fill=TXT)
d.rounded_rectangle([xR, 560, xR + 600, 1000], radius=6, fill=PANEL, outline=EDGE, width=2); draw_review(xR + 20, 576, 560, None, big=False)
# right: sources
xs = xR + 630; ws = W - xs - 28; d.text((xs, 524), '每行出处（账本字段）', font=F[22], fill=TXT); yy = 562
for a, b in [('委托结算', 'contract · id / terms.name / delta'), ('自费购矿', 'buy · port / good / qty / delta / cost'), ('进厂 / 在船', 'processing_start.input_cost；hold.ore.cost'),
             ('加工费', 'processing_start · fee / delta'), ('领件成本', 'processing_collect · qty / cost（= input_cost + fee）'), ('出售', 'sell · port / qty / delta / cost / profit'),
             ('已实现收益', 'Σ contract.delta + Σ sell.profit − 维护（同 Window.realized）'), ('现金', '本趟各行 delta 之和（同 Window.cashDelta）'),
             ('在船未兑现', 'hold.<货品>.cost，按货品分列'), ('本趟范围', '第一条 mining_accept → 这批配件卖出')]:
    d.text((xs, yy), a, font=F[17], fill=TEAL); yy = para(xs + 110, yy, b, 15, TXT, ws - 110, 21) + 6
yy += 6; d.text((xs, yy), '美术缺口：无，全部复用。', font=F[18], fill=TXT)
im.save(OUT); print('PT_REVIEW_BOARD', OUT, im.size, 'unexplained', gap80, 'endings', [(e['port'], e['viaRelay'], e['realized'], e['cashTo']) for e in ENDS])
