# ART-UI-11 MAIN349 · 4 U 工程配件先卖一部分 → 查看剩余持货成本 → 决定继续持有或出售 (Claude, 2026-11-04)
# This is pf_build.py of staging-main348 (same plate, kit, calibration and both validations) with two new trade frames instead of pf-*:
#   ps-quote  启明港 第 6 周期 交易 · 工程配件, 卖出 1 U of 4 U: 应收 blank (a 1 U quote is not measured; the batch price falls unit by unit,
#             TradeTotal, so 210 / 4 is not a 1 U price), 分摊成本 = floor(808 · 1 / 4) = 202 CR and 剩余持货成本 606 CR (WFEconomy::Quote cost rule),
#             亏损 blank, 比较港口 · 1 U collapsed; 确认卖出 1 U / 取消报价. Balance 3555 CR (MAIN349 measured at pickup).
#   ps-sold   after the sale (Trade298 Receipt): 已成交 / 实收 blank / 持货 3 U / 剩余持货成本 606 CR (proposal: the installed receipt shows no
#             cost), 比较港口 · 3 U expanded (预估 blank, footer without the cost: it is on screen once), 卖出 (primary) / 买入; notice
#             「卖出1 U 工程配件 · ____ CR」 (WayfarerSession.cpp:143 wording, amount blank). Balance blank.
# MAIN349 measured (ArtContracts/ART-UI-11-parts-flow-main349-review.json, native parts349): pickup 3555 CR, cost 808, 启明 4 U 实收 210 (−598),
#   远望 约 348 (−460), 麦穗 约 465 (−343), end 3765 CR. Those are whole-batch figures; no partial quote is measured.
# (pf_build.py header follows)
# Measured save (MAIN348 r2 Shipping, ore1080 7bd66225 / ore720 fb1fcad9, fixture save_package_7bd66225…/campaign-unreal.json):
#   BR-002 settled +1827 (4363 CR), 4 U ore bought 728 CR, processing job id 1 accepted at market cycle 4, ready_cycle 6, input_cost 728,
#   fee 80 → 3555 CR, own hold empty. Collect adds parts cost input_cost + fee = 808 CR (WayfarerProcessing.cpp CollectEntry).
#   Each port arrival is one market cycle: the next port shows 1 voyage left, the return to 启明港 (cycle 6) is ready.
# Installed now (WayfarerWorkbench298.inl Factory348 13:58+, ClientHUD ProcessingPanel, PartsOutlets, Trade298):
#   no job: mid 加工原料 / 自营矿料 N U (+ 委托矿料 12 U · 已交客户 right after the ore delivery); right 工程配件 + quote rows + 确认加工 / 买入矿料.
#   active job: the old ProcessingPanel - 委托加工 (20) / 加工中 · 还需完成 N 段航程 (16) / reason (15, at outer ports 「请回启明港领取。」) /
#   an inline 领取成品 button that stays visible (disabled) until it can be used; the accept notice is three lines and truncates at 720 / 1080.
#   parts sell quote: 卖出 / 应收 / 本批成本 / 预计收益 or 亏损, then 比较港口 · N U (港口 | 应收 / CR | 损益 / CR, other ports prefixed 约).
# Frames (only what changes; everything else is referenced by path + SHA):
#   pf-accepted  启明港 after 确认加工: right = 工程配件 + 加工中 · 还需完成 2 段航程, no action; one-line notice 「加工已受理，已付 80 CR。」
#   pf-away      石脊矿港 one arrival later: right = 工程配件 + 加工中 · 还需完成 1 段航程 only (no reason, no action)
#   pf-ready     启明港, cycle 6: right = 工程配件 + 4 U 已完工, primary 领取成品 (the only state that shows the action)
#   pf-sell      启明港 交易 · 工程配件 4 U after 领取: 本港 quote rows (应收 blank, 本批成本 808 CR) apart from the other ports' estimates
#                (比较港口 table, column 「预估 / CR」, values blank), 确认卖出 4 U / 取消报价
# Bases: the 启明港 frames on a clean plate of the MAIN348 r3 captures (ore1080 fd4ded2d / ore720 e03f7cb5; the save values are the same) (same cockpit scene pixel for pixel; F2 panels and toasts removed
# glyph by glyph or taken from the capture that has nothing there); pf-away on the MAIN347 石脊 captures (offers 46fd35d3 / e72cb9c8).
# Usage: python pf_build.py <游戏 root> <work dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
exec(open(os.path.join(HERE, 'wb_badge.py'), encoding='utf-8').read())
sys.path.insert(0, HERE)
from fitkit import fit, put, erase_glyphs, render
FN = {'Barlow': BARLOW, **{w_: HOS % w_ for w_ in ('Medium', 'Regular', 'Bold')}}
ORE = {'1080': os.path.join(EV, '20261104-144359-playable273-ore1080-fd4ded2d'), '720': os.path.join(EV, '20261104-144456-playable273-ore720-e03f7cb5')}   # MAIN348 r3 (exe 7359ae6b)
MINE = {'1080': os.path.join(EV, '20261104-140850-playable273-offers1080-46fd35d3'), '720': os.path.join(EV, '20261104-140942-playable273-offers720-e72cb9c8')}
TREF = {'1080': os.path.join(EV, '20261103-012618-playable273-workbench1080-a31c9fda', 'c2-trade.png'), '720': os.path.join(EV, '20261103-012916-playable273-workbench720-5a62b091', 'c2-trade.png')}
FIX = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Builds', 'Wayfarer-Playable-348-r2', 'Windows', 'WayfarerCandidate', 'Automation', 'Verification',
                   'save_package_7bd66225a0e243bd99262a59ad5ac582', 'campaign-unreal.json')
SAVE = json.loads(json.loads(open(FIX, 'rb').read().decode('utf-8'))['payload']); JOB = SAVE['economy']['processing']['job']
M = {'credits': SAVE['credits'], 'cycle': SAVE['economy']['market']['cycle'], 'ready': JOB['ready_cycle'], 'inputCost': JOB['input_cost'], 'fee': JOB['fee'],
     'receipt': SAVE['receipt'], 'own': {k: v['units'] for k, v in SAVE['economy']['hold'].items()}}
M['partsCost'] = M['inputCost'] + M['fee']
REV = json.load(open(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-parts-flow-main349-review.json'), encoding='utf-8'))['native']['parts349']
ALLOC = lambda q, held, cost: cost if q == held else int(math.floor(cost * q / max(1, held)))      # WayfarerEconomy.cpp:145 (sell)
SELL_Q, HELD = 1, 4
M349 = {'pickupBalance': REV['pickupBalance'], 'endBalance': REV['endBalance'], 'batchPrice': REV['price'], 'batchProfit': REV['profit'], 'cost': REV['cost'],
        'ports': {r_['name']: (r_.get('total'), r_.get('profit')) for r_ in REV['ports']['rows'] if r_.get('canSell')}, 'sellQty': SELL_Q,
        'alloc': ALLOC(SELL_Q, HELD, REV['cost']), 'remaining': REV['cost'] - ALLOC(SELL_Q, HELD, REV['cost'])}
BL = '{blank} CR'; DISC_EDGE = (64, 88, 94)
NAV_H = ['交易    1', '委托    2', '升级    3', '船员    4', '账本    5', '补给    6', '船坞    7', '委托加工']        # 启明港 (captured)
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
    cv.buttons['good:' + tag] = [int(round(x0 * s)), int(round(y0 * s)), int(round(x1 * s)), int(round(y1 * s))]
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
    """the installed MarketColumns table under the expanded disclosure: header + rows, three columns, Regular 15; offsets measured on c2-trade"""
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
                cv.ink['tbl:%d:%d' % (k, j)] = put(cv.A, txt, f, C['Text'] if k else C['Text'], tg['cols'][j], oy); cv.txt['tbl:%d:%d' % (k, j)] = txt
    oy = ybox * s + tg['row0'] + len(rows) * tg['pitch'] + tg['footGap']
    cv.ink['tbl:foot'] = put(cv.A, footer, tg['ffont'], C['Text'], tg['cols'][0], oy); cv.txt['tbl:foot'] = footer
    cv.boxes.append((int(tg['cols'][0]) - 2, int(ybox * s), int(col_x('right')[1] * s) + 2, int(oy + 40 * s)))


def amber_mask(A):
    A = np.asarray(A, float); return (np.abs(A[..., 0] - 255) < 12) & (np.abs(A[..., 1] - 181) < 14) & (np.abs(A[..., 2] - 71) < 18)


def calib(A, s, title):
    bright = np.asarray(A, float).mean(axis=2) > 150; X0, Y0, X1, Y1 = [int(round(v * s)) for v in (340, 110, 900, 180)]; yyb, _ = np.nonzero(bright[Y0:Y1, X0:X1])
    probe = Canvas(np.asarray(A, float), s, {'dy': 0.0}); stack_at(probe, 'mid', [('line', title, 30, C['Text'])]); return float(Y0 + yyb.min() - probe.ink['mid:' + title][1])


def compare(cv, capA, tags):
    out = {}
    for tag in tags:
        x0, y0, x1, y1 = cv.ink[tag]; p = 3 if tag.startswith('btn:') else 8; win = (x0 - p, y0 - p, x1 + p + 1, y1 + p + 1); reg = capA[win[1]:win[3], win[0]:win[2]]
        dark = tag.startswith('btn:') and amber_mask(reg).mean() > 0.3; amb = (np.abs(reg - np.array(C['Amber'], float)).max(axis=2) < 25)
        m = (reg.mean(axis=2) < 90) & ~amb if dark else (reg.mean(axis=2) > 100) & ~amb
        yy, xx = np.nonzero(m); out[tag] = None if not len(yy) else [int(win[0] + xx.min() - x0), int(win[1] + yy.min() - y0), int(win[0] + xx.max() - x1), int(win[1] + yy.max() - y1)]
    return out


def toast_box(A, s):
    """the notice box: its width from the rows just under its top border, its height from rows that fill most of that width (the 航道 sign
    under the box is narrower and stays out)"""
    fill = np.array([18, 32, 38], float); m = (np.abs(np.asarray(A, float) - fill).max(axis=2) < 6); Y0, Y1, X0, X1 = int(15 * s), int(150 * s), int(600 * s), int(1320 * s)
    sub = m[Y0:Y1, X0:X1]; first = np.nonzero(sub.sum(axis=1) > 40 * s)[0][0]; cols = np.nonzero(sub[first:first + int(10 * s)].any(axis=0))[0]
    w = cols.max() - cols.min(); rows = np.nonzero(sub.sum(axis=1) > 0.6 * w)[0]
    return int(X0 + cols.min()) - 2, int(Y0 + rows.min()) - 2, int(X0 + cols.max()) + 3, int(Y0 + rows.max()) + 3


def toast(cv, src, tf, text):
    """one-line installed notice composed from the captured single-line box: left piece (border + icon) + fill + text + right piece ('J 日志',
    padding, cut corner), centred where the captured box is; the plate under it has no notice"""
    A = cv.A; o = tf['msg']; f = o['f']; mx0 = o['ox'] + o['bb'][0]; mend = o['ox'] + int(round(f.getlength(o['text']))); x0b, y0b, x1b, y1b = tf['box']
    head, _, tail = text.partition('{blank}'); gap = int(round(f.getlength('000'))) + 6 if '{blank}' in text else 0     # MAIN349: an unmeasured amount
    adv = int(round(f.getlength(head))) + gap + (int(round(f.getlength(tail))) if tail else 0)
    lw, rw = mx0 - 2 - x0b, x1b - (mend + 3); bb, _ = render(head, f); tw = adv - bb[0] - 3    # pen advance: 「。」 keeps its space
    W_ = lw + tw + 4 + rw; cx = (x0b + x1b) / 2.0; nx0 = int(round(cx - W_ / 2.0)); nx1 = nx0 + W_
    A[y0b:y1b, nx0:nx0 + lw] = src[y0b:y1b, x0b:x0b + lw]; A[y0b:y1b, nx0 + lw:nx1 - rw] = src[y0b:y1b, x0b + lw - 1:x0b + lw]
    A[y0b:y1b, nx1 - rw:nx1] = src[y0b:y1b, x1b - rw:x1b]
    ox = nx0 + lw + 2 - bb[0]; ink = put(A, head, f, o['col'], ox, o['oy'])
    if gap:
        a_, _ = f.getmetrics(); base = o['oy'] + a_; ux0 = ox + int(round(f.getlength(head))) + 3
        A[base - 1:base + 1, ux0:ux0 + gap - 6] = np.array(C['Muted'], float)
        if tail: t_ = put(A, tail, f, o['col'], ux0 + gap - 3, o['oy']); ink = (ink[0], min(ink[1], t_[1]), t_[2], max(ink[3], t_[3]))
    cv.ink['toast'] = ink; cv.txt['toast'] = text.replace('{blank}', '____'); cv.boxes.append((nx0, y0b, nx1, y1b))


for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'pf_build.py', 'measured': M, 'captures': {}, 'validation': {}, 'images': {}, 'hot': {}}
run = {}; BANDS = {}
for r in ('1080', '720'):
    L = lambda d, n: np.asarray(Image.open(os.path.join(d, n)).convert('RGB')).astype(float)
    fac, quo, pro = L(ORE[r], 'ore-factory.png'), L(ORE[r], 'ore-quote.png'), L(ORE[r], 'ore-processing.png')
    mset, moff, mload = L(MINE[r], 'mine-settled.png'), L(MINE[r], 'mine-offer.png'), L(MINE[r], 'mine-loading.png')
    TR = np.asarray(Image.open(TREF[r]).convert('RGB')).astype(float); s = fac.shape[0] / 1080.0
    OUT['captures'][r] = {k: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for k, p in (
        ('ore-factory', os.path.join(ORE[r], 'ore-factory.png')), ('ore-quote', os.path.join(ORE[r], 'ore-quote.png')), ('ore-processing', os.path.join(ORE[r], 'ore-processing.png')),
        ('mine-settled', os.path.join(MINE[r], 'mine-settled.png')), ('mine-offer', os.path.join(MINE[r], 'mine-offer.png')), ('mine-loading', os.path.join(MINE[r], 'mine-loading.png')),
        ('c2-trade', TREF[r]))}
    px = lambda b: tuple(int(round(v * s)) for v in b)
    MX0, MX1, RX0, RX1, BOT = px((337, 0, 1216, 0))[0], px((337, 0, 1216, 0))[2], px((1229, 0, 1888, 0))[0], px((1229, 0, 1888, 0))[2], int(round(1047 * s))
    # ---- 启明港 clean plate (cockpit scene identical in the three captures)
    P = fac.copy(); eb = []
    eb += erase_glyphs(P, fac, px((350, 118, 1204, 280))); eb += erase_glyphs(P, fac, px((1242, 118, 1874, 262)))
    cut = int(round(300 * s)); P[cut:BOT, RX0:RX1] = pro[cut:BOT, RX0:RX1]                                    # 查看矿料买价 → clean from ore-processing
    fb, pb = toast_box(fac, s), toast_box(pro, s)                                                               # notices: the bigger (3-line) one from ore-factory,
    P[fb[3]:pb[3], pb[0]:pb[2]] = fac[fb[3]:pb[3], pb[0]:pb[2]]                                                 # what is left of it under ore-factory's box by interpolation
    top, bo = P[fb[1] - 1, fb[0]:fb[2]].copy(), P[fb[3], fb[0]:fb[2]].copy(); t_ = ((np.arange(fb[1], fb[3]) - (fb[1] - 1)) / (fb[3] - fb[1] + 1))[:, None, None]
    P[fb[1]:fb[3], fb[0]:fb[2]] = top[None] * (1 - t_) + bo[None] * t_
    seam = float(np.abs(P[cut, RX0:RX1] - P[cut - 1, RX0:RX1]).mean()); run['%s: 启明 plate joins ore-factory and ore-processing without a seam (%.2f)' % (r, seam)] = seam < 3
    old_ui = np.zeros(fac.shape[:2], bool); old_ui[cut:BOT, RX0:RX1] = np.abs(fac[cut:BOT, RX0:RX1] - pro[cut:BOT, RX0:RX1]).max(axis=2) > 4
    old_ui[pb[1]:pb[3], pb[0]:pb[2]] = True
    if r == '1080':                                             # the 720 captures wrap this notice onto two lines over the 航道 sign: 720 bands come from 1080
        tf = {'msg': fit(fac, s, (824, 36, 1049, 70), '交付完成 · +1827 CR', {k_: v_ for k_, v_ in FN.items() if k_ != 'Barlow'}, thr=110), 'box': fb}
        run['%s: notice face %s %d px (residual %.2f)' % (r, tf['msg']['face'], tf['msg']['px'], tf['msg']['res'])] = tf['msg']['res'] < 1.0
    # ---- calibration (as qm_build.py): nav and button geometry, title offset
    am = amber_mask(fac); yy, _ = np.nonzero(am[int(150 * s):, :int(70 * s)]); yy2, xx2 = np.nonzero(am[int(900 * s):, int(1200 * s):])
    bb_ = (int(1200 * s) + xx2.min(), int(900 * s) + yy2.min(), int(1200 * s) + xx2.max(), int(900 * s) + yy2.max())
    cal = {'navTop': int(150 * s) + int(yy.min()), 'navH': int(yy.max() - yy.min() + 1), 'buttonH': bb_[3] - bb_[1] + 1, 'buttonBottom': bb_[3] + 1, 'dy': calib(fac, s, '加工原料')}
    # ---- validation 1: the installed ore-quote trade page rebuilt on the plate
    V = Canvas(P.copy(), s, dict(cal, dy=calib(quo, s, '交易'))); V.A[:, :MX0 - 2] = quo[:, :MX0 - 2]
    y = stack_at(V, 'mid', [('line', '交易', 30, C['Text']), ('row', '货品', '持货', False, C['Text'])])
    for g, nm in GOODS: y = trade_row(V, y, nm, '0 U', g == 'ore', g)
    balance_row(V, 4363)
    y = stack_at(V, 'right', [('line', '矿料 · 加工采购', 30, C['Text'])]); y = qty_row(V, y, 4, True, True)
    stack_at(V, 'right', [('row', '买入', '4 U', False, C['Text']), ('row', '应付', '728 CR', True, C['Text']), ('row', '交易后余额', '3635 CR', True, C['Text']), ('row', '交易后余舱', '20 U', False, C['Text'])], y)
    actions(V, 'right', [('确认买入 4 U', 'primary'), ('取消报价', 'action')])
    dq = compare(V, quo, [t_ for t_ in V.ink if not t_.startswith('qty:') or t_ == 'qty:amount']); wq = max(max(map(abs, d)) for d in dq.values() if d)
    run['%s: the installed ore-quote page rebuilt by the kit matches the capture, every text box within 2 px (worst %d)' % (r, wq)] = all(dq.values()) and wq <= 2
    # ---- validation 2: c2-trade parts sell quote with the expanded 比较港口 table: disclosure gap and table offsets measured here
    calT = dict(cal, dy=calib(TR, s, '交易')); VT = Canvas(TR.copy(), s, calT)
    y = stack_at(VT, 'right', [('line', '工程配件', 30, C['Text'])]); y = qty_row(VT, y, 4, True, False)
    y = stack_at(VT, 'right', [('row', '卖出', '4 U', False, C['Text']), ('row', '应收', '274 CR', True, C['Text']), ('row', '本批成本', '326 CR', True, C['Text']),
                               ('row', '亏损', '-52 CR', True, C['Loss'])], y)
    edge = np.abs(TR - np.array(DISC_EDGE, float)).max(axis=2) < 22; xc = int(round(1700 * s)); rows_ = np.nonzero(edge[int(y * s):int((y + 80) * s), xc])[0] + int(y * s); bt = int(rows_.min()); bbm = int(rows_[rows_ > bt + 10 * s].min())   # top and bottom border only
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
    VT2 = Canvas(TR.copy(), s, calT); y2 = stack_at(VT2, 'right', [('line', '工程配件', 30, C['Text'])]); y2 = qty_row(VT2, y2, 4, True, False)
    y2 = stack_at(VT2, 'right', [('row', '卖出', '4 U', False, C['Text']), ('row', '应收', '274 CR', True, C['Text']), ('row', '本批成本', '326 CR', True, C['Text']), ('row', '亏损', '-52 CR', True, C['Loss'])], y2)
    disclosure(VT2, 'right', y2, '收起比较港口 · 4 U', cd)
    dt = compare(VT2, TR, [t_ for t_ in VT2.ink if not t_.startswith('qty:') or t_ == 'qty:amount']); wt = max(max(map(abs, d)) for d in dt.values() if d)
    run['%s: the installed parts sell quote and its 比较港口 box rebuilt by the kit match c2-trade within 2 px (worst %d)' % (r, wt)] = all(dt.values()) and wt <= 2
    OUT['validation'][r] = {'cal': cal, 'oreQuote': dq, 'c2trade': dt, 'disclosure': cd, 'table': {'cols': tg['cols'], 'row0': tg['row0'], 'pitch': tg['pitch'], 'footGap': tg['footGap'],
                            'face': fits['h0']['face'], 'px': fits['h0']['px'], 'footFace': fits['foot']['face'], 'footPx': fits['foot']['px']}}
    # ---- 石脊 plate for pf-away: ledger panels glyph-erased, the two boxes replaced from captures that are empty there
    Q = mset.copy(); eq = []
    eq += erase_glyphs(Q, mset, px((350, 118, 1204, 400))); b0, b1 = int(round(400 * s)), int(round(455 * s))
    Q[b0:b1, MX0:MX1] = moff[b0:b1, MX0:MX1]; eq += erase_glyphs(Q, moff, (px((350, 0, 0, 0))[0], b0, px((1204, 0, 0, 0))[0], b1))   # 展开BR-001 box → offer row band
    Q[:int(round(400 * s)), RX0:RX1] = mload[:int(round(400 * s)), RX0:RX1]; eq += erase_glyphs(Q, mload, px((1242, 118, 1874, 230)))
    seamQ = max(float(np.abs(Q[b0, MX0:MX1] - Q[b0 - 1, MX0:MX1]).mean()), float(np.abs(Q[b1, MX0:MX1] - Q[b1 - 1, MX0:MX1]).mean()), float(np.abs(Q[int(round(400 * s)), RX0:RX1] - Q[int(round(400 * s)) - 1, RX0:RX1]).mean()))
    run['%s: 石脊 plate joins mine-settled / offer / loading without a seam (%.2f)' % (r, seamQ)] = seamQ < 3
    LX1 = px((326, 0, 0, 0))[0]; Q[:, :LX1] = moff[:, :LX1]                                                       # left nav: 委托 selected in offer ...
    am2 = amber_mask(moff); yy3, _ = np.nonzero(am2[int(150 * s):, :int(70 * s)]); selT = int(150 * s) + int(yy3.min()); selB = int(150 * s) + int(yy3.max()) + 1
    Q[selT - 2:selB + 2, :LX1] = mset[selT - 2:selB + 2, :LX1]                                                  # ... and unselected in settled
    am3 = amber_mask(mset); yy4, _ = np.nonzero(am3[int(150 * s):, :int(70 * s)]); calS = {'navTop': int(150 * s) + int(yy4.min()), 'navH': int(yy4.max() - yy4.min() + 1),
                                                                                          'buttonH': cal['buttonH'], 'buttonBottom': cal['buttonBottom'], 'dy': calib(mset, s, '最近结算')}
    old_q = np.zeros(mset.shape[:2], bool); old_q[:, :LX1] = np.abs(moff[:, :LX1] - mset[:, :LX1]).max(axis=2) > 4
    old_q[b0:b1, MX0:MX1] = np.abs(moff[b0:b1, MX0:MX1] - mset[b0:b1, MX0:MX1]).max(axis=2) > 4
    old_q[:int(round(400 * s)), RX0:RX1] = np.abs(mload[:int(round(400 * s)), RX0:RX1] - mset[:int(round(400 * s)), RX0:RX1]).max(axis=2) > 4
    # ---- frames
    q_, left_ = M349['sellQty'], HELD - M349['sellQty']; T_ = C['Text']
    FR = {
        'ps-quote': {'base': 'qiming', 'nav': 'quo', 'toast': '已领取 4 U 工程配件。', 'trade': {
            'held': HELD, 'balance': '%d CR' % M349['pickupBalance'], 'qty': (q_, q_ > 1, q_ < HELD),
            'rows': [('row', '卖出', '%d U' % q_, False, T_), ('row', '应收', BL, True, T_), ('row', '分摊成本', '%d CR' % M349['alloc'], True, T_),
                     ('row', '剩余持货成本', '%d CR' % M349['remaining'], True, T_), ('row', '亏损', BL, True, C['Loss'])],
            'disc': ('展开比较港口 · %d U' % q_, None)}, 'actions': [('确认卖出 %d U' % q_, 'primary'), ('取消报价', 'action')]},
        'ps-sold': {'base': 'qiming', 'nav': 'quo', 'toast': '卖出%d U 工程配件 · {blank} CR' % q_, 'trade': {
            'held': left_, 'balance': BL, 'qtyAfter': True, 'qty': (q_, q_ > 1, True),
            'pre': [('line', '已成交', 24, T_), ('row', '实收', BL, True, C['Good']), ('row', '持货', '%d U' % left_, False, T_),
                    ('row', '剩余持货成本', '%d CR' % M349['remaining'], True, T_)],
            'disc': ('收起比较港口 · %d U' % left_, [('港口', '预估 / CR', '损益 / CR'), ('远望站', '约 {blank}', '约 {blank}'), ('麦穗站', '约 {blank}', '约 {blank}')])},
            'actions': [('卖出', 'primary'), ('买入', 'action')]},
    }
    for key, st in FR.items():
        if st['base'] == 'qiming':
            cv = Canvas(P.copy(), s, cal); src_nav = fac if st['nav'] == 'fac' else quo; cv.A[:, :MX0 - 2] = src_nav[:, :MX0 - 2]; oldm = old_ui; ebx = eb
            ref = fac.copy(); ref[:, :MX0 - 2] = src_nav[:, :MX0 - 2]                                   # the plate's sources: nav from the capture that selects it
        else:
            cv = Canvas(Q.copy(), s, calS); ref = mset; oldm = old_q; ebx = eq
            x0n, x1n = col_x('left'); bh = calS['navH'] / s; y6 = calS['navTop'] / s + 2 * (bh + 6)              # 账本 (index 4) selected in settled → 委托加工 at index 6
            cv.rect(x0n - 1, y6, x1n + 1, y6 + bh, C['Chosen']); cv.rect(x0n - 1, y6, x0n + 3, y6 + bh, C['Amber']); cv.text('委托加工', 'Medium', 19, C['Text'], x0n + 13, y6 + bh / 2, tag='nav:委托加工')
        if st.get('trade'):
            tr = st['trade']; cv.cal = dict(cal, dy=calib(quo, s, '交易'))
            y = stack_at(cv, 'mid', [('line', '交易', 30, C['Text']), ('row', '货品', '持货', False, C['Text'])])
            for g, nm in GOODS: y = trade_row(cv, y, nm, '%d U' % (tr['held'] if g == 'parts' else 0), g == 'parts', g)
            balance_row(cv, tr['balance'])
            y = stack_at(cv, 'right', [('line', '工程配件', 30, C['Text'])])
            if tr.get('qtyAfter'):                                                                      # Receipt: 已成交 / 实收 / 持货 first, then the amount row
                y = stack_at(cv, 'right', tr['pre'], y); y = qty_row(cv, y, *tr['qty'])
            else:                                                                                       # Quote: the amount row first, then the quote rows
                y = qty_row(cv, y, *tr['qty']); y = stack_at(cv, 'right', tr['rows'], y)
            cap_, rows_ = tr['disc']; yb = disclosure(cv, 'right', y, cap_, cd)
            if rows_: table(cv, yb, rows_, '直达估价，运费另计', tg)                                    # the cost is on screen once (staging-main348r1)
        else:
            stack_at(cv, 'mid', st['mid']); stack_at(cv, 'right', st['right'])
        if st['actions']: actions(cv, 'right', st['actions'])
        if st.get('keepToast'):                                                                   # the installed accept notice, as captured
            X0_, Y0_, X1_, Y1_ = px((770, 15, 1150, 135)); cv.A[Y0_:Y1_, X0_:X1_] = pro[Y0_:Y1_, X0_:X1_]; cv.boxes.append((X0_, Y0_, X1_, Y1_))
            cv.txt['toast'] = '(ore-processing 实拍提示)'
        elif st.get('toast'):
            if r == '1080': toast(cv, fac, tf, st['toast']); BANDS[key] = cv.A[15:99, 762:1158].copy()
            else:
                band = np.asarray(Image.fromarray(np.clip(np.round(BANDS[key]), 0, 255).astype(np.uint8)).resize((264, 56), Image.LANCZOS), float)
                cv.A[10:66, 508:772] = band; cv.boxes.append((508, 10, 772, 66)); cv.ink['toast'] = (508, 10, 772, 66); cv.txt['toast'] = st['toast'].replace('{blank}', '____')
        name = '%s-%s.png' % (key, r); dst = os.path.join(W, 'player', name); cv.save(dst)
        img = np.asarray(Image.open(dst).convert('RGB')).astype(int); changed = np.abs(img - ref.astype(int)).max(axis=2) > 0; allowed = oldm.copy()
        if st['base'] == 'qiming': allowed |= np.abs(P.astype(int) - fac.astype(int)).max(axis=2) > 0
        else: allowed |= np.abs(Q.astype(int) - mset.astype(int)).max(axis=2) > 0
        for X0_, Y0_, X1_, Y1_ in ebx + cv.boxes: allowed[Y0_:Y1_, X0_:X1_] = True
        for t_, (X0_, Y0_, X1_, Y1_) in cv.ink.items(): allowed[Y0_ - 3:Y1_ + 4, X0_ - 3:X1_ + 4] = True
        run['%s: only the edited controls differ from the capture' % name] = int((changed & ~allowed).sum()) == 0
        lo_, hi_ = int(round(col_x('right')[0] * s)) - 2, int(round(col_x('right')[1] * s)) + 2
        run['%s: the right column text stays in its column' % name] = all(lo_ <= b[0] and b[2] <= hi_ for t_, b in cv.ink.items() if t_.startswith('right:') or t_.startswith('tbl:'))
        prim = [a for a, k in st['actions'] if k == 'primary']
        run['%s: %s' % (name, ('one primary action ' + prim[0]) if prim else 'no action at all')] = (len(prim) == 1 and amber_mask(img[cv.buttons[prim[0]][1]:cv.buttons[prim[0]][3], cv.buttons[prim[0]][0]:cv.buttons[prim[0]][2]]).mean() > 0.6) if prim else (
            not any(k_.startswith('btn:') for k_ in cv.ink) and amber_mask(img[int(900 * s):, int(1240 * s):]).mean() < 0.001)
        if st['actions']:
            top_ = min(cv.buttons[a][1] for a, _ in st['actions'])
            run['%s: the content ends above the actions' % name] = max(b[3] for t_, b in cv.ink.items() if t_.startswith('right:') or t_.startswith('tbl:') or t_.startswith('qty:')) < top_ - 16 * s
        OUT['images'][name] = {'texts': dict(cv.txt), 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}}
        hot = dict(cv.buttons)
        if st['base'] == 'qiming':
            bh = cal['navH'] / s; tsel = cal['navTop'] / s; x0n, x1n = col_x('left')                            # ore-factory: 委托加工 (index 7) selected
            for k_i, cap in enumerate(NAV_H):
                yt = tsel - (7 - k_i) * (bh + 6); hot['nav:' + cap.split()[0]] = [int(round((x0n - 1) * s)), int(round(yt * s)), int(round((x1n + 1) * s)), int(round((yt + bh) * s))]
        OUT['hot'].setdefault(r, {})[key] = hot
for key in ('ps-quote', 'ps-sold'):
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
OUT['measured349'] = M349
run['MAIN349 measured: pickup 3555, cost 808, 启明 4 U 210 (−598), 远望 348 (−460), 麦穗 465 (−343), end 3765 = 3555 + 210'] = (
    M349['pickupBalance'] == 3555 and M349['cost'] == 808 == M['partsCost'] and (M349['batchPrice'], M349['batchProfit']) == (210, -598)
    and M349['ports'].get('远望站') == (348, -460) and M349['ports'].get('麦穗站') == (465, -343) and M349['endBalance'] == M349['pickupBalance'] + M349['batchPrice'])
run['cost split by the installed sell rule: 1 of 4 U → 202 CR, 606 CR stay with the 3 U; the 4 U sale would carry all 808'] = (
    M349['alloc'] == 202 and M349['remaining'] == 606 and ALLOC(4, 4, 808) == 808 and ALLOC(3, 4, 808) == 606)
q1 = OUT['images']['ps-quote-1080.png']['texts']; s1 = OUT['images']['ps-sold-1080.png']['texts']
run['before confirming: amount 1 U, 应收 blank, 分摊成本 202, 剩余持货成本 606, no measured batch price anywhere'] = (
    q1.get('right:卖出=') == '1 U' and q1.get('right:分摊成本=') == '202 CR' and q1.get('right:剩余持货成本=') == '606 CR' and 'right:应收=tail' in q1
    and not any('210' in t_ for t_ in list(q1.values()) + list(s1.values())))
run['after the sale: 持货 3 U and 剩余持货成本 606 shown once; 实收 and balance blank; the table footer carries no cost'] = (
    s1.get('right:持货=') == '3 U' and s1.get('right:剩余持货成本=') == '606 CR' and sum('606' in t_ for t_ in s1.values()) == 1 and 'right:实收=tail' in s1
    and s1.get('tbl:foot') == '直达估价，运费另计' and s1.get('list:parts=') == '3 U')
run['measured save: BR-002 +1827, job 4 U ore (input 728) + 80 CR fee at cycle 4, ready at cycle 6, 3555 CR, own hold empty'] = (
    M['receipt']['net'] == 1827 and M['receipt']['id'] == 'BR-002' and M['inputCost'] == 728 and M['fee'] == 80 and M['cycle'] == 4 and M['ready'] == 6 and M['credits'] == 3555
    and all(v == 0 for v in M['own'].values()))
run['parts cost after 领取 = input_cost + fee = 808 CR (CollectEntry)'] = M['partsCost'] == 808
TX = [t_ for v_ in OUT['images'].values() for t_ in v_['texts'].values()]
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '设定', '未实测', '实测']
run['player images carry no annotation words'] = not any(w_ in t_ for t_ in TX for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'partial-sale.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
json.dump(res, open(os.path.join(W, 'ps-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('PS checks', len(run), 'passed', res['passed'], [k_ for k_, v_ in run.items() if not v_])
for r in ('1080', '720'): print(r, {k: v for k, v in OUT['validation'][r]['oreQuote'].items() if v and max(map(abs, v)) > 1}, {k: v for k, v in OUT['validation'][r]['c2trade'].items() if v and max(map(abs, v)) > 1}, OUT['validation'][r]['table'])
