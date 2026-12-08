# ART-UI-11 MAIN349 r1 · 先卖一部分配件，改用 r2 实拍底板 (Claude, 2026-11-04)
# Why r1: staging-main349 drew its two frames on the MAIN348 r3 ore captures. Codex's MAIN349 r2 Shipping run (exe 9e72cc0d) now has the real
# parts pages of this same save at 启明港 cycle 6: parts-sell (the 4 U quote) and parts-sold (the receipt). Three things there differ from the
# r3 plate and the frames follow them: the world signs behind the mid panel (已停靠 / 远望站 下一程, not 已着陆 / 启明港), the pickup notice
# (r2 ShortText: 「已领配件 4 U」), and no notice at all on the receipt. Right after a sale the cargo transfer runs (FWayfarerGameplay::Trade ->
# Cargo.Enqueue, Cargo.Busy): the amount buttons and both actions are grey (as captured); when it ends the receipt stays (TradePanel.Completed)
# with 卖出 first and primary (Trade298: SellFirst = Held > 0 && CanSell). The decision frame is that later state.
# MAIN350 (ArtRequests 19:38, ART-UI-11-partial-main350-review.json): E349-01 closed; E350-01 = staging-main349 ps-sold showed 1 U in the
# amount row while 卖出 quoted 3 U. The game now has (Workbench298.inl:338-384): 「分摊成本」 when qty < held, 剩余持货成本 on the sale receipt,
# Quantity = Remaining after a partial sale, 比较港口 on the receipt titled by the hold with column 「报价 / CR」, footer without the cost when
# the cost is on screen (PartsOutlets CostShown). Measured on the same save (native, cycle 6): 1 U quoted and received 54 (cost 202, -148),
# balance 3555 -> 3609; then 3 U: 启明 156 (-450), 远望 约 264 (-342), 麦穗 约 352 (-254); ledger inventory cost 606.
# Frames (720p / 1080p), each one a decision, every amount measured:
#   ps-quote  卖出 1 U of 4 U, on parts-sell: amount 1 U, 应收 54, 分摊成本 202, 剩余持货成本 606, 亏损 -148; 比较港口 · 1 U collapsed as in the
#             accepted staging-main349 (1 U estimates elsewhere are not measured); notice 「已领配件 4 U」 and balance 3555 CR as captured.
#   ps-sold   the receipt once the transfer is done, on parts-sold: 已成交, 实收 54, 持货 3 U, 剩余持货成本 606, amount row 3 U (E350-01),
#             比较港口 · 3 U opened (报价 / CR: 启明港 156 -450, 远望站 约 264 约 -342, 麦穗站 约 352 约 -254), 卖出 (primary) / 买入;
#             list 3 U, balance 3609 CR, no notice.
#   ps-rest   卖出 3 U (everything left) = the quote 卖出 opens from ps-sold: 应收 156, 本批成本 606 (qty == held), 亏损 -450, 比较港口 · 3 U
#             (预估: 远望站 约 264, 麦穗站 约 352), 确认卖出 3 U / 取消报价; list 3 U, balance 3609 CR, no notice.
# Plate: the r2 capture itself. The right column below its title comes from the MAIN348 r3 clean plate (ore-factory glyph-erased +
# ore-processing), whose backdrop equals r2 there within 2 levels (checked below). Mid column: only changed values are erased and re-lettered.
# Kit: yr_build.py as frozen; the 比较港口 box / table offsets are measured on c2-trade (independent), then the kit must rebuild r2 parts-sell
# and parts-sold within 2 px before any frame is drawn.
# Usage: python ps1_build.py <游戏 root> <work dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
sys.path.insert(0, HERE)
from fitkit import fit, put, erase_glyphs, render
FN = {'Barlow': BARLOW, **{w_: HOS % w_ for w_ in ('Medium', 'Regular', 'Bold')}}
R2 = {'1080': os.path.join(EV, '20261104-155457-playable273-parts1080-5cb5ed1a'), '720': os.path.join(EV, '20261104-155312-playable273-parts720-6fb5478a')}   # MAIN349 r2
ORE = {'1080': os.path.join(EV, '20261104-144359-playable273-ore1080-fd4ded2d'), '720': os.path.join(EV, '20261104-144456-playable273-ore720-e03f7cb5')}       # MAIN348 r3
TREF = {'1080': os.path.join(EV, '20261103-012618-playable273-workbench1080-a31c9fda', 'c2-trade.png'), '720': os.path.join(EV, '20261103-012916-playable273-workbench720-5a62b091', 'c2-trade.png')}
REVP = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-parts-flow-main349-review.json')
REVJ = json.load(open(REVP, encoding='utf-8')); REV = REVJ['native']['parts349']; SHIP = REVJ['shipping']
ALLOC = lambda q, held, cost: cost if q == held else int(math.floor(cost * q / max(1, held)))      # WayfarerEconomy.cpp:145 (sell)
HELD = REV['ports']['quantity']; SELL_Q = 1; LEFT = HELD - SELL_Q
M349 = {'pickupBalance': REV['pickupBalance'], 'endBalance': REV['endBalance'], 'batchPrice': REV['price'], 'batchProfit': REV['profit'], 'cost': REV['cost'],
        'ports': {r_['name']: (r_.get('total'), r_.get('profit')) for r_ in REV['ports']['rows'] if r_.get('canSell')}, 'held': HELD, 'sellQty': SELL_Q, 'left': LEFT,
        'alloc': ALLOC(SELL_Q, HELD, REV['cost']), 'remaining': REV['cost'] - ALLOC(SELL_Q, HELD, REV['cost']),
        'restCost': ALLOC(LEFT, LEFT, REV['cost'] - ALLOC(SELL_Q, HELD, REV['cost'])), 'exe': SHIP['executableSHA'],
        'shipping': {r: SHIP['runs']['parts' + r]['localAndForecast'] for r in ('720', '1080')}}
REV350P = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-partial-main350-review.json')
N350 = json.load(open(REV350P, encoding='utf-8'))['native']; MK = {m_['port']: m_ for m_ in N350['markets']}
M350 = {'sold1': N350['soldOne'], 'left': N350['remainingUnits'], 'ledgerInventoryCost': N350['ledgerInventoryCost'], 'save': N350['sameOrderSHA256'], 'cycle': N350['cycle'],
        'haven3': (MK['haven']['total'], MK['haven']['profit']), 'relay3': (MK['relay']['total'], MK['relay']['profit']), 'meadow3': (MK['meadow']['total'], MK['meadow']['profit'])}
S1 = M350['sold1']; CRs = lambda v: '%d CR' % v
BL = '{blank} CR'; DISC_EDGE = (64, 88, 94); YC = 176                       # YC: the right column is replaced from here down (1080 units)
NAV_H = ['交易    1', '委托    2', '升级    3', '船员    4', '账本    5', '补给    6', '船坞    7', '委托加工']        # 启明港 (captured), 交易 selected
GOODS = [('parts', '工程配件'), ('water', '净水'), ('food', '食品'), ('medicine', '药品'), ('ore', '矿料')]


def stack_at(cv, col, items, y=None):
    x0, x1 = col_x(col); s = cv.s; y = TOP + PAD + cv.cal['dy'] / s if y is None else y
    for it in items:
        if it[0] == 'line':
            _, txt, size, color = it; f = font(style(size), size, s); h = line_h(f) / s
            cv.text(txt, style(size), size, color, x0, y + 4 + h / 2, tag='%s:%s' % (col, txt)); y += h + 8
        else:
            _, label, value, numeric, color = it; fl = font('Medium', 18, s); fv = font('Barlow', 26, s) if numeric else font('Medium', 22, s)
            h = max(line_h(fl), line_h(fv)) / s; cy = y + 7 + h / 2
            cv.text(label, 'Medium', 18, C['Secondary'], x0, cy, tag='%s:%s' % (col, label))
            if value is not None: value_cell(cv, value, numeric, color, x1, cy, '%s:%s=' % (col, label))
            y += h + 14
    return y


def trade_row(cv, y, label, value, selected, tag):
    x0, x1 = col_x('mid'); s = cv.s; h = max(line_h(font('Medium', 18, s)), line_h(font('Barlow', 26, s))) / s; y0 = y + 3; y1 = y0 + 7 + h + 7
    if selected: cv.rect(x0, y0, x1, y1, C['Chosen']); cv.rect(x0, y0, x0 + 4, y1, C['Amber'])
    cy = y0 + 7 + h / 2; cv.text(label, 'Medium', 18, C['Secondary'], x0 + 14, cy, tag='list:' + tag)
    value_cell(cv, value, True, C['Text'], x1 - 14, cy, 'list:' + tag + '=')
    cv.__dict__.setdefault('rowcy', {})['list:' + tag + '='] = cy
    return y1 + 3


def qty_row(cv, y, qty, can_minus, can_plus):
    x0, x1 = col_x('right'); s = cv.s; f = font('Medium', 19, s); h = line_h(f) / s + 18; t = y + 10
    for cap, x, on in (('−', x0, can_minus), ('+', None, can_plus)):
        w = f.getlength(cap) / s + 28; xa = x if x is not None else x1 - w
        if on: cv.rect(xa, t, xa + w, t + h, C['ActionFill'], alpha=0.9, edge=C['ActionEdge']); ink = C['Text']
        else: cv.rect(xa, t, xa + w, t + h, C['OffFill'], edge=C['OffEdge']); ink = C['Disabled']
        cv.text(cap, 'Medium', 19, ink, xa + 14, t + h / 2, tag='qty:' + cap); cv.buttons['qty:' + cap] = [int(round(xa * s)), int(round(t * s)), int(round((xa + w) * s)), int(round((t + h) * s))]
    fq = font('Medium', 22, s); cv.text('%d U' % qty, 'Medium', 22, C['Text'], (x0 + x1) / 2 - fq.getlength('%d U' % qty) / s / 2, t + h / 2, tag='qty:amount')
    return t + h + 7                                                                          # measured: the rows under it sit 3 units higher than padding 10 gives


def disclosure(cv, col, y, caption, cd):
    x0, x1 = col_x(col); s = cv.s; t = y + cd['gap']; b = t + cd['h']
    cv.rect(x0, t, x1 + 1 / s, b, C['ActionFill'], alpha=0.9, edge=DISC_EDGE)
    cv.text(caption, 'Regular', 17, C['Text'], x0 + cd['dx'], (t + b) / 2 + cd['dcy'], tag='%s:disc:%s' % (col, caption))
    cv.buttons['disc:' + caption] = [int(round(x0 * s)), int(round(t * s)), int(round((x1 + 1 / s) * s)), int(round(b * s))]
    return b


def table(cv, ybox, rows, footer, tg):
    """the installed MarketColumns table under the expanded disclosure: header + rows, three columns; offsets measured on c2-trade"""
    s = cv.s; f = tg['font']
    for k, cells in enumerate(rows):
        oy = ybox * s + tg['row0'] + k * tg['pitch']
        for j, txt in enumerate(cells):
            if '{blank}' in txt:
                head = txt.split('{blank}')[0]; ox = tg['cols'][j]; x = ox
                if head: put(cv.A, head, f, C['Text'], ox, oy); x = ox + int(round(f.getlength(head)))
                bb, _ = render('000', f); a_, _ = f.getmetrics(); base = oy + a_
                cv.A[int(base - 1):int(base + 1), int(x):int(x + bb[2] - bb[0] + 4)] = np.array(C['Muted'], float)
                cv.ink['tbl:%d:%d' % (k, j)] = (int(ox), int(oy), int(x + bb[2] - bb[0] + 4), int(base + 1)); cv.txt['tbl:%d:%d' % (k, j)] = txt.replace('{blank}', '____')
            else:
                cv.ink['tbl:%d:%d' % (k, j)] = put(cv.A, txt, f, C['Text'], tg['cols'][j], oy); cv.txt['tbl:%d:%d' % (k, j)] = txt
    oy = ybox * s + tg['row0'] + len(rows) * tg['pitch'] + tg['footGap']
    cv.ink['tbl:foot'] = put(cv.A, footer, tg['ffont'], C['Text'], tg['cols'][0], oy); cv.txt['tbl:foot'] = footer
    cv.boxes.append((int(tg['cols'][0]) - 2, int(ybox * s), int(col_x('right')[1] * s) + 2, int(oy + 40 * s)))


def amber_mask(A):
    A = np.asarray(A, float); return (np.abs(A[..., 0] - 255) < 12) & (np.abs(A[..., 1] - 181) < 14) & (np.abs(A[..., 2] - 71) < 18)


def calib(A, s, title):
    bright = np.asarray(A, float).mean(axis=2) > 150; X0, Y0, X1, Y1 = [int(round(v * s)) for v in (340, 110, 900, 180)]; yyb, _ = np.nonzero(bright[Y0:Y1, X0:X1])
    probe = Canvas(np.asarray(A, float), s, {'dy': 0.0}); stack_at(probe, 'mid', [('line', title, 30, C['Text'])]); return float(Y0 + yyb.min() - probe.ink['mid:' + title][1])


def compare(cv, capA, tags, dim=()):
    """ink box of each drawn string against the capture's bright (or, on amber, dark) pixels around it; dim = tags drawn in the Disabled ink"""
    out = {}
    for tag in tags:
        x0, y0, x1, y1 = cv.ink[tag]; p = 3 if tag.startswith('btn:') else 8; win = (x0 - p, y0 - p, x1 + p + 1, y1 + p + 1); reg = capA[win[1]:win[3], win[0]:win[2]]
        dark = tag.startswith('btn:') and amber_mask(reg).mean() > 0.3; amb = (np.abs(reg - np.array(C['Amber'], float)).max(axis=2) < 25)
        m = (reg.mean(axis=2) < 90) & ~amb if dark else (reg.mean(axis=2) > (62 if tag in dim else 100)) & ~amb
        yy, xx = np.nonzero(m); out[tag] = None if not len(yy) else [int(win[0] + xx.min() - x0), int(win[1] + yy.min() - y0), int(win[0] + xx.max() - x1), int(win[1] + yy.max() - y1)]
    return out


def worst(d): return max(max(map(abs, v)) for v in d.values() if v)


def mid_probe(cap, s, cal, held_parts, balance):
    """the installed trade list and balance drawn by the kit over the capture (positions only, never shipped)"""
    pr = Canvas(cap.copy(), s, dict(cal, dy=calib(cap, s, '交易')))
    y = stack_at(pr, 'mid', [('line', '交易', 30, C['Text']), ('row', '货品', '持货', False, C['Text'])])
    for g, nm in GOODS: y = trade_row(pr, y, nm, '%d U' % (held_parts if g == 'parts' else 0), g == 'parts', g)
    balance_row(pr, balance); return pr


def balance_cy(s):
    h = max(line_h(font('Medium', 18, s)), line_h(font('Barlow', 26, s))) / s; return BOTTOM - PAD - 7 - h / 2


def action_edges(cv, cap, keys):
    """the installed buttons' 1 px edge (primary: a darker amber; action: the panel-blended 4e6c72), taken from the capture that has the same
    two buttons at the same place (parts-sell: 确认卖出 4 U / 取消报价)"""
    for k in keys:
        X0, Y0, X1, Y1 = cv.buttons[k]
        cv.A[Y0, X0:X1] = cap[Y0, X0:X1]; cv.A[Y1 - 1, X0:X1] = cap[Y1 - 1, X0:X1]; cv.A[Y0:Y1, X0] = cap[Y0:Y1, X0]; cv.A[Y0:Y1, X1 - 1] = cap[Y0:Y1, X1 - 1]


for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'ps1_build.py', 'captures': {}, 'validation': {}, 'images': {}, 'hot': {}}
run = {}
for r in ('1080', '720'):
    L = lambda d, n: np.asarray(Image.open(os.path.join(d, n)).convert('RGB')).astype(float)
    sell, sold = L(R2[r], 'parts-sell.png'), L(R2[r], 'parts-sold.png'); fac, pro = L(ORE[r], 'ore-factory.png'), L(ORE[r], 'ore-processing.png')
    TR = np.asarray(Image.open(TREF[r]).convert('RGB')).astype(float); s = sell.shape[0] / 1080.0
    OUT['captures'][r] = {k: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for k, p in (
        ('parts-sell', os.path.join(R2[r], 'parts-sell.png')), ('parts-sold', os.path.join(R2[r], 'parts-sold.png')),
        ('ore-factory', os.path.join(ORE[r], 'ore-factory.png')), ('ore-processing', os.path.join(ORE[r], 'ore-processing.png')), ('c2-trade', TREF[r]))}
    px = lambda b: tuple(int(round(v * s)) for v in b)
    RX0, RX1, BOT, Y_C = px((1229, 0, 1888, 0))[0], px((1229, 0, 1888, 0))[2], int(round(1047 * s)), int(round(YC * s))
    # ---- right column clean plate (MAIN348 r3, as staging-main349): ore-factory glyph-erased above 300, ore-processing below
    RP = fac.copy(); erase_glyphs(RP, fac, px((1242, 118, 1874, 262))); cut = int(round(300 * s)); RP[cut:BOT, RX0:RX1] = pro[cut:BOT, RX0:RX1]
    for nm_, cap_, y0_ in (('parts-sold', sold, 400), ('parts-sell', sell, 670)):
        a_, b_ = int(round(y0_ * s)), int(round(900 * s)); dmax = int(np.abs(RP[a_:b_, px((1232, 0, 0, 0))[0]:px((1885, 0, 0, 0))[0]] - cap_[a_:b_, px((1232, 0, 0, 0))[0]:px((1885, 0, 0, 0))[0]]).max())
        run['%s: the r3 right-column plate equals r2 %s where that capture is empty (y %d-900, max %d levels)' % (r, nm_, y0_, dmax)] = dmax <= 3
    lit = RP[Y_C:BOT, px((1232, 0, 0, 0))[0]:px((1885, 0, 0, 0))[0]].mean(axis=2) > 90
    run['%s: the right-column plate carries no text or control below the title (%d bright px)' % (r, int(lit.sum()))] = int(lit.sum()) == 0
    PQ, PS = sell.copy(), sold.copy()
    for P_, cap_ in ((PQ, sell), (PS, sold)):
        P_[Y_C:BOT, RX0:RX1] = RP[Y_C:BOT, RX0:RX1]
    seam = max(float(np.abs(RP[Y_C, RX0:RX1] - sell[Y_C - 1, RX0:RX1]).mean()), float(np.abs(RP[Y_C, RX0:RX1] - sold[Y_C - 1, RX0:RX1]).mean()))
    run['%s: the plate joins the captured title band without a seam (%.2f)' % (r, seam)] = seam < 3
    # ---- calibration: nav from the selected 交易 row, button geometry from the amber primary of parts-sell, title offset
    am = amber_mask(sell); yy, _ = np.nonzero(am[int(150 * s):, :int(70 * s)]); yy2, xx2 = np.nonzero(am[int(900 * s):, int(1200 * s):])
    bb_ = (int(1200 * s) + xx2.min(), int(900 * s) + yy2.min(), int(1200 * s) + xx2.max(), int(900 * s) + yy2.max())     # amber fill (its 1 px edge is darker)
    edge = np.abs(sell - np.array(C['ActionEdge'], float)).max(axis=2) < 22; ec = np.nonzero(edge[bb_[3] + 2:int(1047 * s), int(1260 * s):int(1850 * s)].mean(axis=1) > 0.5)[0] + bb_[3] + 2
    ctop, cbot = int(ec.min()), int(ec.max()); bh_ = cbot - ctop + 1                                  # 取消报价: top and bottom edge rows
    xm_ = (bb_[0] + bb_[2]) // 2; colp = sell[int(900 * s):ctop, xm_]; pr_ = np.nonzero((colp[:, 0] > 180) & (colp[:, 1] > 120) & (colp[:, 2] < 100))[0] + int(900 * s)
    ptop, pbot = int(pr_.min()), int(pr_.max())                                                        # primary with its darker edge
    cal = {'navTop': int(150 * s) + int(yy.min()), 'navH': int(yy.max() - yy.min() + 1), 'buttonH': bh_, 'buttonBottom': cbot + 1, 'dy': calib(sell, s, '交易')}
    run['%s: both actions are %d px high and 8 units apart (primary %d-%d with its edge, 取消报价 %d-%d)' % (r, bh_, ptop, pbot, ctop, cbot)] = (
        pbot - ptop + 1 == bh_ and abs((ctop - pbot - 1) - 8 * s) <= 1)
    # ---- 比较港口 box and table offsets measured on c2-trade (MAIN298 workbench capture, independent of r2)
    calT = dict(cal, dy=calib(TR, s, '交易')); VT = Canvas(TR.copy(), s, calT)
    y = stack_at(VT, 'right', [('line', '工程配件', 30, C['Text'])]); y = qty_row(VT, y, 4, True, False)
    y = stack_at(VT, 'right', [('row', '卖出', '4 U', False, C['Text']), ('row', '应收', '274 CR', True, C['Text']), ('row', '本批成本', '326 CR', True, C['Text']), ('row', '亏损', '-52 CR', True, C['Loss'])], y)
    edT = np.abs(TR - np.array(DISC_EDGE, float)).max(axis=2) < 22; xc = int(round(1700 * s)); rows_ = np.nonzero(edT[int(y * s):int((y + 80) * s), xc])[0] + int(y * s); bt = int(rows_.min()); bbm = int(rows_[rows_ > bt + 10 * s].min())
    od = fit(TR, s, (1256, bt / s + 4, 1500, bbm / s - 4), '收起比较港口 · 4 U', FN, thr=100)
    cd = {'gap': bt / s - y, 'h': (bbm + 1 - bt) / s, 'dx': (od['ox'] + od['bb'][0]) / s - col_x('right')[0], 'dcy': 0.0}
    pr = Canvas(TR.copy(), s, calT); disclosure(pr, 'right', y, '收起比较港口 · 4 U', cd); cd['dx'] -= (pr.ink['right:disc:收起比较港口 · 4 U'][0] - od['ink'][0]) / s
    cd['dcy'] = (od['ink'][1] - pr.ink['right:disc:收起比较港口 · 4 U'][1]) / s
    fits = {k_: fit(TR, s, w_, t_, FN, thr=100) for k_, (w_, t_) in {'h0': ((1244, 515, 1330, 550), '港口'), 'h1': ((1430, 515, 1560, 550), '应收 / CR'), 'h2': ((1658, 515, 1790, 550), '损益 / CR'),
                                                                   'r0': ((1244, 553, 1330, 588), '远望站'), 'r1': ((1244, 590, 1330, 625), '麦穗站'),
                                                                   'v0': ((1430, 553, 1560, 588), '约 348'), 'foot': ((1244, 625, 1600, 660), '成本 326 CR · 直达估价，运费另计')}.items()}
    tg = {'font': fits['h0']['f'], 'ffont': fits['foot']['f'], 'cols': [fits['h0']['ox'], fits['h1']['ox'], fits['h2']['ox']], 'row0': fits['h0']['oy'] - (bbm + 1),
          'pitch': fits['r0']['oy'] - fits['h0']['oy'], 'footGap': fits['foot']['oy'] - fits['r1']['oy'] - (fits['r1']['oy'] - fits['r0']['oy'])}
    run['%s: c2-trade table rows are evenly pitched (%d / %d px)' % (r, fits['r0']['oy'] - fits['h0']['oy'], fits['r1']['oy'] - fits['r0']['oy'])] = abs((fits['r0']['oy'] - fits['h0']['oy']) - (fits['r1']['oy'] - fits['r0']['oy'])) <= 1
    run['%s: the table is set in one face (header %s %d, rows %s %d)' % (r, fits['h0']['face'], fits['h0']['px'], fits['r0']['face'], fits['r0']['px'])] = (fits['h0']['face'], fits['h0']['px']) == (fits['r0']['face'], fits['r0']['px'])
    # ---- the kit must rebuild both r2 pages before drawing anything new
    Y0 = Canvas(PQ.copy(), s, cal); yt = stack_at(Canvas(sell.copy(), s, cal), 'right', [('line', '工程配件', 30, C['Text'])])     # rows start under the captured title
    y = qty_row(Y0, yt, 4, True, False)
    y = stack_at(Y0, 'right', [('row', '卖出', '4 U', False, C['Text']), ('row', '应收', '210 CR', True, C['Text']), ('row', '本批成本', '808 CR', True, C['Text']), ('row', '亏损', '-598 CR', True, C['Loss'])], y)
    yb = disclosure(Y0, 'right', y, '收起比较港口 · 4 U', cd)
    table(Y0, yb, [('港口', '预估 / CR', '损益 / CR'), ('远望站', '约 348', '约 -460'), ('麦穗站', '约 465', '约 -343')], '成本 808 CR · 直达估价，运费另计', tg)
    actions(Y0, 'right', [('确认卖出 4 U', 'primary'), ('取消报价', 'action')]); action_edges(Y0, sell, ('确认卖出 4 U', '取消报价'))
    dS = compare(Y0, sell, [t_ for t_ in Y0.ink if not t_.startswith('qty:') or t_ == 'qty:amount'])
    run['%s: the kit rebuilds r2 parts-sell (4 U quote, 比较港口 table, actions) within 2 px (worst %d)' % (r, worst(dS))] = all(dS.values()) and worst(dS) <= 2
    bd = []
    for k in ('确认卖出 4 U', '取消报价'):
        X0_, Y0_, X1_, Y1_ = Y0.buttons[k]; m_ = np.ones((Y1_ - Y0_, X1_ - X0_), bool); i_ = Y0.ink['btn:' + k]
        m_[i_[1] - 3 - Y0_:i_[3] + 4 - Y0_, i_[0] - 3 - X0_:i_[2] + 4 - X0_] = False
        bd.append(float(np.abs(Y0.A[Y0_:Y1_, X0_:X1_] - sell[Y0_:Y1_, X0_:X1_]).max(axis=2)[m_].mean()))
    run['%s: the drawn action buttons equal the captured ones outside their captions (mean %.2f / %.2f levels)' % (r, bd[0], bd[1])] = max(bd) <= 1.5
    Y1 = Canvas(PS.copy(), s, cal); y = stack_at(Y1, 'right', [('line', '已成交', 24, C['Text']), ('row', '实收', '210 CR', True, C['Good']), ('row', '持货', '0 U', False, C['Text'])], yt)
    y = qty_row(Y1, y, 4, False, False); actions(Y1, 'right', [('买入', 'disabled'), ('卖出', 'disabled')])
    dR = compare(Y1, sold, [t_ for t_ in Y1.ink if not t_.startswith('qty:') or t_ == 'qty:amount'], dim=('btn:买入', 'btn:卖出'))
    run['%s: the kit rebuilds r2 parts-sold (receipt during the transfer) within 2 px (worst %d)' % (r, worst(dR))] = all(dR.values()) and worst(dR) <= 2
    mq, ms = mid_probe(sell, s, cal, HELD, M349['pickupBalance']), mid_probe(sold, s, cal, 0, M349['endBalance'])
    dMq = compare(mq, sell, [t_ for t_ in mq.ink if t_.startswith('list:') or t_.startswith('mid:')]); dMs = compare(ms, sold, [t_ for t_ in ms.ink if t_.startswith('list:') or t_.startswith('mid:')])
    lw_ = max(worst({k: v for k, v in d.items() if k.startswith('list:')}) for d in (dMq, dMs))
    run['%s: the kit places the r2 trade list within 2 px on both pages (worst %d)' % (r, lw_)] = all(dMq.values()) and all(dMs.values()) and lw_ <= 2
    run['%s: the 余额 row at rest (parts-sell) is where the kit puts it, label and value within 2 px' % r] = max(map(abs, dMq['mid:余额'] + dMq['mid:余额='])) <= 2
    mot = dMs['mid:余额'][1]                                    # parts-sold was taken while Cue::Balance plays (row lower, ink dimmer); the frame shows it at rest
    run['%s: on parts-sold the 余额 row is caught mid-animation: %d px below its rest place, label and value alike' % (r, mot)] = (
        mot >= 2 and abs(dMs['mid:余额='][1] - mot) <= 1 and abs(dMs['mid:余额'][3] - dMs['mid:余额='][3]) <= 1)
    def shift(d, label, value): return ((d[label][1] + d[label][3]) / 2.0 / s, d[value][2] / s)                     # (dy, dx) in 1080 units
    OUT['validation'][r] = {'cal': cal, 'disclosure': cd, 'table': {'cols': tg['cols'], 'row0': tg['row0'], 'pitch': tg['pitch'], 'footGap': tg['footGap'], 'face': fits['h0']['face'],
                            'px': fits['h0']['px'], 'footFace': fits['foot']['face'], 'footPx': fits['foot']['px']}, 'partsSell': dS, 'partsSold': dR, 'midSell': dMq, 'midSold': dMs}
    # ---- frames
    T_ = C['Text']
    h3, r3, m3 = M350['haven3'], M350['relay3'], M350['meadow3']; est = lambda v: '约 %d' % v
    FR = {
        'ps-quote': {'base': 'sell', 'list': None, 'balance': None, 'qty': (SELL_Q, SELL_Q > 1, SELL_Q < HELD),
                     'rows': [('row', '卖出', '%d U' % SELL_Q, False, T_), ('row', '应收', CRs(S1['quoted']), True, T_), ('row', '分摊成本', CRs(S1['allocatedCost']), True, T_),
                              ('row', '剩余持货成本', CRs(M349['remaining']), True, T_), ('row', '亏损' if S1['profit'] < 0 else '预计收益', CRs(S1['profit']), True, C['Loss'] if S1['profit'] < 0 else C['Good'])],
                     'disc': ('展开比较港口 · %d U' % SELL_Q, None),
                     'actions': [('确认卖出 %d U' % SELL_Q, 'primary'), ('取消报价', 'action')]},
        'ps-sold': {'base': 'sold', 'list': '%d U' % LEFT, 'balance': CRs(S1['balance']), 'qty': (LEFT, LEFT > 1, True),
                    'pre': [('line', '已成交', 24, T_), ('row', '实收', CRs(S1['received']), True, C['Good']), ('row', '持货', '%d U' % LEFT, False, T_),
                            ('row', '剩余持货成本', CRs(M350['ledgerInventoryCost']), True, T_)],
                    'disc': ('收起比较港口 · %d U' % LEFT, [('港口', '报价 / CR', '损益 / CR'), ('启明港', '%d' % h3[0], '%+d' % h3[1]), ('远望站', est(r3[0]), '约 %+d' % r3[1]),
                                                       ('麦穗站', est(m3[0]), '约 %+d' % m3[1])]),
                    'actions': [('卖出', 'primary'), ('买入', 'action')]},
        'ps-rest': {'base': 'sold', 'list': '%d U' % LEFT, 'balance': CRs(S1['balance']), 'qty': (LEFT, LEFT > 1, False),
                    'rows': [('row', '卖出', '%d U' % LEFT, False, T_), ('row', '应收', CRs(h3[0]), True, T_), ('row', '本批成本', CRs(M349['restCost']), True, T_),
                             ('row', '亏损' if h3[1] < 0 else '预计收益', CRs(h3[1]), True, C['Loss'] if h3[1] < 0 else C['Good'])],
                    'disc': ('收起比较港口 · %d U' % LEFT, [('港口', '预估 / CR', '损益 / CR'), ('远望站', est(r3[0]), '约 %+d' % r3[1]), ('麦穗站', est(m3[0]), '约 %+d' % m3[1])]),
                    'actions': [('确认卖出 %d U' % LEFT, 'primary'), ('取消报价', 'action')]},
    }
    for key, st in FR.items():
        ref, plate, probe, dM = (sell, PQ, mq, dMq) if st['base'] == 'sell' else (sold, PS, ms, dMs)
        cv = Canvas(plate.copy(), s, cal); ebx = []
        for tag, val in (('list:parts=', st['list']), ('mid:余额=', st['balance'])):        # mid column: re-letter only what changed
            if val is None: continue
            X0_, Y0_, X1_, Y1_ = probe.ink[tag]; d_ = dM[tag]; X0_, Y0_, X1_, Y1_ = X0_ + d_[0], Y0_ + d_[1], X1_ + d_[2], Y1_ + d_[3]       # the captured glyphs
            box = (X0_ - 6, Y0_ - 6, X1_ + 7, Y1_ + 7); ebx += erase_glyphs(cv.A, ref, box)
            left_ = int((cv.A[box[1]:box[3], box[0]:box[2]].mean(axis=2) > 90).sum())
            run['%s-%s: the old %s is gone before re-lettering (%d bright px left)' % (key, r, tag, left_)] = left_ == 0
            if tag == 'list:parts=':
                dy_, dx_ = shift(dM, tag[:-1], tag)                                               # on the captured label's line, right edge where the old value ended
                value_cell(cv, val, True, C['Text'], col_x('mid')[1] - 14 + dx_, probe.rowcy[tag] + dy_, tag)
            else:                                                                                 # 余额: the whole row at rest, placed as on parts-sell
                if st['base'] == 'sold':
                    X0_, Y0_, X1_, Y1_ = probe.ink['mid:余额']; d_ = dM['mid:余额']; lb_ = (X0_ + d_[0] - 6, Y0_ + d_[1] - 6, X1_ + d_[2] + 7, Y1_ + d_[3] + 7)
                    ebx += erase_glyphs(cv.A, ref, lb_, thr=60); res_ = int((cv.A[lb_[1]:lb_[3], lb_[0]:lb_[2]].mean(axis=2) > 60).sum())
                    run['%s-%s: the dimmed 余额 label of the capture is gone before it is set at rest (%d px left)' % (key, r, res_)] = res_ == 0
                dy_, dx_ = shift(dMq, 'mid:余额', 'mid:余额=')
                if st['base'] == 'sold': cv.text('余额', 'Medium', 18, C['Secondary'], col_x('mid')[0] + dMq['mid:余额'][0] / s, balance_cy(s) + dy_, tag='mid:余额')
                value_cell(cv, val, True, C['Text'], col_x('mid')[1] + dx_, balance_cy(s) + dy_, tag)
        if 'pre' in st: y = stack_at(cv, 'right', st['pre'], yt); y = qty_row(cv, y, *st['qty'])          # Receipt: 已成交 / 实收 / 持货 first
        else: y = qty_row(cv, yt, *st['qty']); y = stack_at(cv, 'right', st['rows'], y)                    # Quote: the amount row first
        cap_, rows_ = st['disc']; yb = disclosure(cv, 'right', y, cap_, cd)
        if rows_: table(cv, yb, rows_, '直达估价，运费另计', tg)                                   # PartsOutlets CostShown: the cost is on screen once
        actions(cv, 'right', st['actions']); action_edges(cv, sell, [a for a, _ in st['actions']])   # same two-button stack as parts-sell
        name = '%s-%s.png' % (key, r); dst = os.path.join(W, 'player', name); cv.save(dst)
        img = np.asarray(Image.open(dst).convert('RGB')).astype(int); changed = np.abs(img - ref.astype(int)).max(axis=2) > 0
        allowed = np.zeros(changed.shape, bool); ui = np.abs(RP.astype(int) - ref.astype(int)).max(axis=2) > 4; allowed[Y_C:BOT, RX0:RX1] = ui[Y_C:BOT, RX0:RX1]
        noise = changed.copy(); noise[:Y_C] = False; noise[:, :RX0] = False; noise[:, RX1:] = False; noise[BOT:] = False                     # plate noise (<= 4 levels) where the capture is empty
        allowed |= noise & (np.abs(img - ref.astype(int)).max(axis=2) <= 4)
        for X0_, Y0_, X1_, Y1_ in ebx + cv.boxes: allowed[Y0_:Y1_, X0_:X1_] = True
        for t_, (X0_, Y0_, X1_, Y1_) in cv.ink.items(): allowed[Y0_ - 3:Y1_ + 4, X0_ - 3:X1_ + 4] = True
        run['%s: only the edited controls differ from the r2 capture' % name] = int((changed & ~allowed).sum()) == 0
        outside = changed.copy(); outside[Y_C:BOT, RX0:RX1] = False; ob = np.zeros(changed.shape, bool)
        for X0_, Y0_, X1_, Y1_ in ebx + cv.boxes: ob[Y0_ - 3:Y1_ + 4, X0_ - 3:X1_ + 4] = True
        for t_, (X0_, Y0_, X1_, Y1_) in cv.ink.items():
            if t_.startswith('list:') or t_.startswith('mid:'): ob[Y0_ - 3:Y1_ + 4, X0_ - 3:X1_ + 4] = True
        run['%s: outside the right column only the re-lettered values change (nav, notice band and world signs as captured)' % name] = int((outside & ~ob).sum()) == 0
        lo_, hi_ = int(round(col_x('right')[0] * s)) - 2, int(round(col_x('right')[1] * s)) + 2
        run['%s: the right column text stays in its column' % name] = all(lo_ <= b[0] and b[2] <= hi_ for t_, b in cv.ink.items() if t_.startswith('right:') or t_.startswith('tbl:'))
        prim = [a for a, k in st['actions'] if k == 'primary']
        run['%s: one primary action %s' % (name, prim[0])] = len(prim) == 1 and amber_mask(img[cv.buttons[prim[0]][1]:cv.buttons[prim[0]][3], cv.buttons[prim[0]][0]:cv.buttons[prim[0]][2]]).mean() > 0.6
        top_ = min(cv.buttons[a][1] for a, _ in st['actions'])
        run['%s: the content ends above the actions' % name] = max(b[3] for t_, b in cv.ink.items() if t_.startswith('right:') or t_.startswith('tbl:') or t_.startswith('qty:')) < top_ - 16 * s
        OUT['images'][name] = {'base': OUT['captures'][r]['parts-' + st['base']], 'texts': dict(cv.txt), 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}}
        hot = dict(cv.buttons); bh = cal['navH'] / s; x0n, x1n = col_x('left')
        for k_i, cap in enumerate(NAV_H):                                                         # 交易 (index 0) selected in both r2 pages
            yt_ = cal['navTop'] / s + k_i * (bh + 6); hot['nav:' + cap.split()[0]] = [int(round((x0n - 1) * s)), int(round(yt_ * s)), int(round((x1n + 1) * s)), int(round((yt_ + bh) * s))]
        OUT['hot'].setdefault(r, {})[key] = hot
    # nav pitch: the 账本 hot area must hold the captured 账本 glyphs
    hb = OUT['hot'][r]['ps-sold']['nav:账本']; g_ = sold[hb[1]:hb[3], hb[0]:hb[2]].mean(axis=2) > 120; gy = np.nonzero(g_.any(axis=1))[0]
    run['%s: the 账本 hot area is centred on the captured 账本 row (glyph rows %d-%d of %d)' % (r, gy.min(), gy.max(), hb[3] - hb[1])] = len(gy) and abs((gy.min() + gy.max()) / 2 - (hb[3] - hb[1]) / 2) <= 3
for key in ('ps-quote', 'ps-sold', 'ps-rest'):
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
OUT['measured349'] = M349
run['MAIN349 measured (native and both Shipping runs): pickup 3555, cost 808, 启明 4 U 210 (-598), 远望 348 (-460), 麦穗 465 (-343), end 3765 = 3555 + 210'] = (
    M349['pickupBalance'] == 3555 and M349['cost'] == 808 and (M349['batchPrice'], M349['batchProfit']) == (210, -598)
    and M349['ports'].get('远望站') == (348, -460) and M349['ports'].get('麦穗站') == (465, -343) and M349['endBalance'] == M349['pickupBalance'] + M349['batchPrice']
    and all(M349['shipping'][t]['haven']['proceeds'] == 210 and M349['shipping'][t]['relay']['proceeds'] == 348 and M349['shipping'][t]['meadow']['proceeds'] == 465 for t in ('720', '1080'))
    and all(SHIP['runs']['parts' + t]['cost'] == 808 and SHIP['runs']['parts' + t]['pickupBalance'] == 3555 for t in ('720', '1080')))
run['cost split by the installed sell rule: 1 of 4 U -> 202 CR, 606 CR stay with the 3 U; selling those 3 U then carries all 606'] = (
    M349['alloc'] == 202 and M349['remaining'] == 606 and M349['restCost'] == 606 and ALLOC(4, 4, 808) == 808 and M349['alloc'] + M349['restCost'] == 808)
q1, s1, t1 = (OUT['images']['%s-1080.png' % k]['texts'] for k in ('ps-quote', 'ps-sold', 'ps-rest'))
OUT['measured350'] = M350
run['MAIN350 measured (one post-sale state): 1 U quoted = received = 54, cost 202, -148, 3555 -> 3609; 3 U: 156 / 264 / 352 against 606; ledger 606'] = (
    S1['quoted'] == S1['received'] == 54 and S1['allocatedCost'] == M349['alloc'] and S1['profit'] == S1['received'] - S1['allocatedCost'] == -148
    and S1['balance'] == M349['pickupBalance'] + S1['received'] == 3609 and M350['left'] == LEFT and M350['ledgerInventoryCost'] == M349['remaining'] == 606
    and all(v_[1] == v_[0] - 606 for v_ in (M350['haven3'], M350['relay3'], M350['meadow3'])) and M350['haven3'][0] == 156 and M350['save'] == REVJ['native']['inputSHA'])
run['1 U now + the other 3 U here = 54 + 156 = 210, the MAIN349 whole-batch price (same curve), so selling in two steps here changes nothing'] = S1['received'] + M350['haven3'][0] == M349['batchPrice']
run['ps-quote: amount 1 U, 应收 54, 分摊成本 202, 剩余持货成本 606, 亏损 -148, 比较港口 · 1 U collapsed (1 U estimates not measured)'] = (
    q1.get('right:卖出=') == '1 U' and q1.get('qty:amount') == '1 U' and q1.get('right:应收=') == '54 CR' and q1.get('right:分摊成本=') == '202 CR'
    and q1.get('right:剩余持货成本=') == '606 CR' and q1.get('right:亏损=') == '-148 CR' and 'right:disc:展开比较港口 · 1 U' in q1 and not any(k_.startswith('tbl:') for k_ in q1))
run['ps-sold: 实收 54, 持货 3 U, 剩余持货成本 606 once, amount row 3 U, 报价 / CR with 启明港 156 -450, 远望站 约 264, 麦穗站 约 352, list 3 U, balance 3609'] = (
    s1.get('right:实收=') == '54 CR' and s1.get('right:持货=') == '3 U' and s1.get('right:剩余持货成本=') == '606 CR' and sum('606' in t_ for t_ in s1.values()) == 1
    and s1.get('qty:amount') == '3 U' and s1.get('tbl:0:1') == '报价 / CR' and (s1.get('tbl:1:0'), s1.get('tbl:1:1'), s1.get('tbl:1:2')) == ('启明港', '156', '-450')
    and (s1.get('tbl:2:1'), s1.get('tbl:2:2'), s1.get('tbl:3:1'), s1.get('tbl:3:2')) == ('约 264', '约 -342', '约 352', '约 -254')
    and s1.get('list:parts=') == '3 U' and s1.get('mid:余额=') == '3609 CR' and s1.get('tbl:foot') == '直达估价，运费另计')
run['ps-rest: 卖出 3 U = the amount row of ps-sold, 应收 156, 本批成本 606 once, no 剩余持货成本 row, 亏损 -450, estimates 264 / 352, balance 3609'] = (
    t1.get('right:卖出=') == '3 U' == s1.get('qty:amount') and t1.get('right:应收=') == '156 CR' and t1.get('right:本批成本=') == '606 CR'
    and sum('606' in t_ for t_ in t1.values()) == 1 and 'right:剩余持货成本' not in t1 and t1.get('right:亏损=') == '-450 CR' and t1.get('tbl:0:1') == '预估 / CR'
    and (t1.get('tbl:1:1'), t1.get('tbl:2:1')) == ('约 264', '约 352') and t1.get('list:parts=') == '3 U' and t1.get('mid:余额=') == '3609 CR')
TX = [t_ for v_ in OUT['images'].values() for t_ in v_['texts'].values()]
run['no frame shows a blank amount or the whole-batch figures 210 / 348 / 465'] = not any('____' in t_ or '{blank}' in t_ for t_ in TX) and not any(n_ in t_ for t_ in TX for n_ in ('210', '348', '465'))
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '设定', '未实测', '实测']
run['player images carry no annotation words'] = not any(w_ in t_ for t_ in TX for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'partial-sale-r1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
json.dump(res, open(os.path.join(W, 'ps1-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('PS1 checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
for r in ('1080', '720'):
    v_ = OUT['validation'][r]; print(r, 'sell', {k: d for k, d in v_['partsSell'].items() if d and max(map(abs, d)) > 1}, 'sold', {k: d for k, d in v_['partsSold'].items() if d and max(map(abs, d)) > 1},
                                     'mid', {k: d for k, d in list(v_['midSell'].items()) + list(v_['midSold'].items()) if d and max(map(abs, d)) > 1})
