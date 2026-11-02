# ART-UI-05 (Claude): ledger review of the first industrial run, second version. No new rows: every line is an installed "历史流水"
# row (text and amount as WayfarerClientHUD.cpp LedgerHistory writes them) on the MAIN291 native ledger plus the MAIN293 sale. Inside
# the trip (first mining_accept -> sale of the collected parts) the money rows are grouped as contract net income / processing cost /
# sale profit, with subtotals; zero-amount rows (arrivals, accept) fold away. The processing cost is shown, then deducted once - inside
# the sale profit. The other three MAIN293 endings only swap the sale group and are never summed. PIL only, no game files written.
# Usage: python pt_ledger_review.py <flight291-native.json> <Trade293 verified.json> <out png>
import sys, json
from PIL import Image, ImageDraw, ImageFont
NATIVE, SALES, OUT = sys.argv[1:4]
FONT = 'C:/Windows/Fonts/msyh.ttc'; F = {s: ImageFont.truetype(FONT, s) for s in (14, 15, 16, 17, 18, 20, 22, 24, 26, 30)}
BG, PANEL, EDGE, TXT, DIM, TEAL, AMBER, ERR, GOOD = (12, 15, 18), (19, 31, 38), (54, 74, 82), (226, 233, 231), (112, 126, 131), (96, 214, 200), (255, 196, 92), (240, 120, 100), (120, 210, 140)
TAG = (128, 142, 148)
PORT = {'haven': '启明港', 'relay': '远望站', 'meadow': '麦穗站', 'mine_surface': '石脊矿港', 'agri_surface': '青禾地表港'}
GOOD_NAME = {'water': '净水', 'food': '食品', 'medicine': '药品', 'ore': '矿料', 'parts': '工程配件'}
D = json.load(open(NATIVE, encoding='utf-8'))['finalState']; L = D['economy']['ledger']; S293 = json.load(open(SALES, encoding='utf-8'))['sales']


def history_text(r):
    """WayfarerClientHUD.cpp LedgerHistory, row caption"""
    k = r['kind']
    if k in ('buy', 'sell'):
        return '%s · %s %s %d U' % (PORT[r['port']], '买入' if k == 'buy' else '卖出', GOOD_NAME[r['good']], r['qty'])
    if k == 'contract':
        return '%s · 运输' % r['id']
    if k == 'market_tick':
        return '抵达 ' + PORT.get(r.get('port'), '')
    return {'processing_start': '委托加工 · 矿料 → 工程配件', 'processing_collect': '领取工程配件 4 U', 'maintenance': '换泵维护'}.get(k, str(r.get('id', '')))


amt = lambda r: '%+d CR' % r.get('delta', 0)
start = next(j for j, r in enumerate(L) if r['kind'] == 'mining_accept')
c1, c2 = [r for r in L if r['kind'] == 'contract']; buy = next(r for r in L if r['kind'] == 'buy'); ps = next(r for r in L if r['kind'] == 'processing_start')
pc = next(r for r in L if r['kind'] == 'processing_collect'); ore_held = D['economy']['hold']['ore']['cost']; credits0 = D['credits']


def sale_rows(s):
    ticks = ([{'kind': 'market_tick', 'port': 'relay', 'delta': 0}] if s['viaRelay'] else []) + ([] if s['port'] == 'haven' else [{'kind': 'market_tick', 'port': s['port'], 'delta': 0}])
    return ticks + [{'kind': 'sell', 'port': s['port'], 'good': 'parts', 'qty': 4, 'delta': s['proceeds'], 'cost': s['cost'], 'profit': s['profit']}]


def totals(s):
    net = c1['delta'] + c2['delta']; realized = net + s['profit']; cash = sum(r.get('delta', 0) for r in (L + sale_rows(s))[start:])
    assert realized - ore_held == cash, 'ledger does not reconcile'
    return net, realized, cash


W, H = 2600, 1060; im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)


def wrap(text, font, width):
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


def row(x, y, w, text, money, size=17, col=TXT, mcol=None):
    d.text((x, y), text, font=F[size], fill=col)
    if money:
        d.text((x + w, y), money, font=F[size], fill=mcol or (GOOD if money.startswith('+') and not money.startswith('+0') else ERR if money.startswith('-') else DIM), anchor='ra')
    return y + size + 10


def ledger_head(x, y, w, credits):
    for j, t in enumerate(['航行', '委托', '贸易', '升级', '船员', '账本']):
        cx = x + w / 6 * j + w / 12; d.text((cx, y), t, font=F[16], fill=TXT if t == '账本' else DIM, anchor='mt')
        if t == '账本':
            d.line([(cx - 20, y + 24), (cx + 20, y + 24)], fill=TEAL, width=3)
    y += 38; d.text((x + 12, y), '余额 %d CR · 在船货物成本 %d CR（未兑现）' % (credits, ore_held), font=F[16], fill=TXT); y += 30
    for cap in ('展开经营明细', '展开货舱清单'):
        d.rounded_rectangle([x + 10, y, x + w - 10, y + 28], radius=5, fill=(28, 44, 52), outline=(82, 110, 118)); d.text((x + w / 2, y + 14), cap, font=F[16], fill=DIM, anchor='mm'); y += 34
    d.rounded_rectangle([x + 10, y, x + w - 10, y + 30], radius=5, fill=(28, 44, 52), outline=TEAL, width=2); d.text((x + w / 2, y + 15), '收起历史流水', font=F[17], fill=TXT, anchor='mm')
    d.text((x + w - 20, y + 15), 'LedgerHistory', font=F[14], fill=TAG, anchor='rm'); return y + 44


HV = S293[0]; net, realized, cash = totals(HV); trip = (L + sale_rows(HV))[start:]
d.text((28, 16), '首趟工业运输 · 账本复盘（第二版）：沿用历史流水，分开委托净收、加工成本和售货利润', font=F[30], fill=TXT)
d.text((28, 60), '每行都是现装「历史流水」的原文和金额（MAIN291 原生账本 + MAIN293 在启明卖出那一行）；只加组标题、小计和一句"加工成本已在售货利润里扣过"。第一版（a74a604）在经营明细另拼一块，本版不新造行。', font=F[18], fill=DIM)

# left: installed history, newest first
xL, wL = 28, 560; d.text((xL, 100), '现装：卖在启明后，展开「历史流水」（最近在前）', font=F[22], fill=DIM)
d.rounded_rectangle([xL, 136, xL + wL, 770], radius=6, fill=PANEL, outline=EDGE, width=2); y = ledger_head(xL, 146, wL, HV['proceeds'] + credits0); shown = 0
for r in reversed(trip):
    t = history_text(r)
    if t:
        y = row(xL + 20, y, wL - 40, t, amt(r), 16); shown += 1
yy = 784
for t, col in [('按时间排的流水能逐笔对账，但要自己把这 %d 行拼起来：哪几行是委托、哪几行是加工、利润在哪一行都没写。' % shown, AMBER),
               ('"领取工程配件 4 U +0 CR"看不出 326 的成本；"卖出 +274 CR"看不出亏了 52。"BR-001 +0 CR"是接单行，看不出含义。', AMBER)]:
    yy = para(xL, yy, t, 16, col, wL) + 4

# middle: grouped
xM, wM = xL + wL + 30, 680; d.text((xM, 100), '样板：同一展开区，本趟的行按三组排列', font=F[22], fill=TEAL)
d.rounded_rectangle([xM, 136, xM + wM, 950], radius=6, fill=PANEL, outline=EDGE, width=2); y = ledger_head(xM, 146, wM, HV['proceeds'] + credits0)
x0, w0 = xM + 22, wM - 44
d.text((x0, y), '本趟 · %s 接单 → 工程配件卖出' % c1['id'], font=F[20], fill=TXT); y += 36


def group(y, title, sub, subcol):
    d.text((x0, y), title, font=F[19] if 19 in F else F[18], fill=TEAL); d.text((x0 + w0, y), sub, font=F[18], fill=subcol, anchor='ra'); return y + 30


def detail(y, text):
    d.text((x0 + 18, y - 4), text, font=F[15], fill=DIM); return y + 22


y = group(y, '委托净收', '%+d CR' % net, GOOD)
for c in (c1, c2):
    y = row(x0 + 18, y, w0 - 18, history_text(c), amt(c)); y = detail(y, '%s · 报酬 %d − 服务费 %d = 净收 %d' % (c['terms']['name'], c['terms']['gross'], c['terms']['service'], c['delta']))
y += 8; y = group(y, '加工成本（留在配件里，卖出时一次扣）', '%d CR' % pc['cost'], AMBER)
y = row(x0 + 18, y, w0 - 18, history_text(buy), amt(buy)); y = detail(y, '其中 4 U 进厂 %d；另 4 U 未加工，仍在船 %d' % (ps['input_cost'], buy['cost'] - ps['input_cost']))
y = row(x0 + 18, y, w0 - 18, history_text(ps), amt(ps)); y = detail(y, '加工费 %d' % ps['fee'])
y = row(x0 + 18, y, w0 - 18, history_text(pc), amt(pc)); y = detail(y, '配件成本 %d = 矿 %d + 加工费 %d' % (pc['cost'], ps['input_cost'], ps['fee']))
y += 8; sr = trip[-1]; y = group(y, '售货利润', '%+d CR' % sr['profit'], GOOD if sr['profit'] > 0 else ERR)
y = row(x0 + 18, y, w0 - 18, history_text(sr), amt(sr)); y = detail(y, '应收 %d − 配件成本 %d = %+d' % (sr['delta'], sr['cost'], sr['profit']))
d.line([(x0, y + 4), (x0 + w0, y + 4)], fill=EDGE); y += 16
y = row(x0, y, w0, '本趟已实现 = 委托净收 %d + 售货利润 %+d' % (net, sr['profit']), '%+d CR' % realized, 18, TXT, GOOD)
d.text((x0, y), '加工成本已在售货利润里扣过，不再另扣。', font=F[16], fill=AMBER); y += 28
y = row(x0, y, w0, '现金变动 = 已实现 %d − 在船矿料 %d' % (realized, ore_held), '%+d CR' % cash, 17, TXT, TXT)
d.text((x0, y), '在船：矿料 4 U · 成本 %d（未加工，未实现）' % ore_held, font=F[16], fill=AMBER); y += 34
d.text((x0, y), '以下照旧按时间：抵达、接单等 0 CR 行，以及本趟之前的流水', font=F[15], fill=DIM)
yy = 964
for t in ['只换排列，不改行：每行文字和金额与左边逐字相同，组内按时间。灰字是同一条流水已有的字段（报酬 / 服务费 / 成本）。',
          '三组正好对应玩家要问的三件事：委托挣了多少、这批配件花了多少、卖掉赚亏多少。']:
    yy = para(xM, yy, t, 16, TXT, wM) + 4

# right: other endings swap only the sale group
xR = xM + wM + 36; wR = W - xR - 28
d.text((xR, 100), '另外三种结局：只换"售货利润"一组', font=F[22], fill=TXT)
d.text((xR, 132), '游戏里只会有一种；四种互斥，各自成立，不相加。', font=F[16], fill=DIM); y = 168
for s in S293[1:]:
    n_, r_, c_ = totals(s); rows = sale_rows(s); srow = rows[-1]
    d.rounded_rectangle([xR, y, xR + wR, y + 158], radius=6, fill=PANEL, outline=EDGE, width=2)
    d.text((xR + 16, y + 10), ('先远望再%s' if s['viaRelay'] else '%s直达') % PORT[s['port']] + ' · 第 %d 周期' % s['cycle'], font=F[18], fill=TXT)
    yy = row(xR + 16, y + 42, wR - 32, history_text(srow), amt(srow), 16)
    yy = row(xR + 16, yy, wR - 32, '售货利润 %d − %d' % (srow['delta'], srow['cost']), '%+d CR' % srow['profit'], 16, DIM)
    row(xR + 16, yy, wR - 32, '本趟已实现 %d %+d' % (n_, srow['profit']), '%+d CR' % r_, 16, TXT, GOOD)
    note = '计入温室补给 4 / 8 U' if s['greenhouseSupplied'] else '外援已补齐，温室加价结束' if s['viaRelay'] else ''
    if note:
        d.text((xR + wR - 16, y + 12), note, font=F[14], fill=AMBER, anchor='ra')
    y += 172
d.text((xR, y + 4), '委托净收 %+d 和加工成本 %d 四种结局都一样。' % (net, pc['cost']), font=F[16], fill=AMBER); y += 40
d.text((xR, y), '每组出处（账本字段）', font=F[20], fill=TXT); y += 34
for a, b in [('委托净收', 'contract.delta；灰字 terms.gross / terms.service'), ('加工成本', 'buy.delta、buy.cost；processing_start.input_cost / fee / delta；processing_collect.cost'),
             ('售货利润', 'sell.delta / cost / profit'), ('在船未实现', 'hold.ore.units / cost'), ('本趟范围', '第一条 mining_accept → 这批配件卖出'), ('行文字', 'WayfarerClientHUD.cpp:531-535 原样')]:
    d.text((xR, y), a, font=F[16], fill=TEAL); y = para(xR + 96, y, b, 15, TXT, wR - 96, 21) + 6
y += 4; d.text((xR, y), '美术缺口：无，全部复用。', font=F[17], fill=TXT)
im.save(OUT); print('PT_LEDGER_REVIEW', OUT, im.size, 'net', net, 'processing', pc['cost'], 'endings', [(s['port'], s['viaRelay'], s['profit'], totals(s)[1]) for s in S293])
