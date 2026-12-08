# ART-UI-11 MAIN356 r1 · 启明港结算后的自营交易：交易页（工程配件）→ 买入报价 (Claude, 2026-11-05). Unannotated, 720p / 1080p.
# Installed trade page (WayfarerWorkbench298.inl:316-389 Trade298, read only):
#   mid  交易 / 货品 | 持货 / goods (工程配件 first, then the market's goods) with held units / 余额 at the bottom; the first good is selected.
#   right, browsing  good name / 持货 N U / quantity row (- N U +) / [比较港口 only when holding parts] / actions 买入 + 卖出 (買入 primary when
#        nothing is held; 卖出 disabled: Held 0).
#   right, buy quote  good name / quantity row / 买入 N U / 应付 / 交易后余额 / 交易后余舱 / a gain-or-loss row against the destination port
#        (label 预计收益 or 亏损 by sign: unknown here -> not drawn) / 确认买入 N U (primary) / 取消报价.
# State: 启明港 after BR-003 (MAIN356 receipt): hold empty (every good 0 U), balance 4871 CR, capacity 24 U. The sample shows 8 U (one bay,
#   the size of the competing 8 U orders): 交易后余舱 = 24 - 8 = 16 U (code). 应付 / 交易后余额 / gain wait for engineering data.
# Plates: the native 启明港 buy quote (ore<tier> ore-quote: 交易 selected in the 8-row nav, all goods 0 U, display 启明港); its notice band
#   is replaced like MAIN356 (麦穗 F2 top band); selection moved from 矿料 to 工程配件 on native 启明港 panel pixels; browsing right column
#   head (title / 持货 / quantity row) from the native 麦穗 browse capture md-arrive; buttons: the 石脊 primary at rest and the native
#   disabled action of the 启明港 unloading capture (查看新订单, disabled while the cart works).
# Usage: python tq_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
K11 = sys.argv[3]
sys.path.insert(0, HERE)
from fitkit import fit, put, erase_glyphs, render
FNH = {w_: HOS % w_ for w_ in ('Medium', 'Regular', 'Bold')}; FNB = {'Barlow': BARLOW}
ORE = {'1080': '20261104-144359-playable273-ore1080-fd4ded2d', '720': '20261104-144456-playable273-ore720-e03f7cb5'}
PORTKIT = {'1080': '20261104-130621-playable273-portkit1080-b1f50c08', '720': '20261104-130711-playable273-portkit720-500de6cb'}
OFFERS = {'1080': '20261104-140850-playable273-offers1080-46fd35d3', '720': '20261104-140942-playable273-offers720-e72cb9c8'}
EVM = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Meadow353', 'shipping')
R356 = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-haven-main356-review.json')
RV = json.load(open(R356, encoding='utf-8'))['sameSaveValues']; BAL = RV['creditsAfter']; QTY = 8; CAPACITY = 24
assert BAL == 4871 and RV['onboardCost'] == 0
GOODS = ['工程配件', '净水', '食品', '药品', '矿料']
NAV8 = ['交易    1', '委托    2', '升级    3', '船员    4', '账本    5', '补给    6', '船坞    7', '委托加工']
MUTED = np.array(C['Muted'], float)


def amber(A): return (np.abs(A[..., 0] - 255) < 40) & (A[..., 1] > 120) & (A[..., 1] < 200) & (A[..., 2] < 110)
def amber_mask(A):
    A = np.asarray(A, float); return (np.abs(A[..., 0] - 255) < 12) & (np.abs(A[..., 1] - 181) < 14) & (np.abs(A[..., 2] - 71) < 18)
def blank_line(A, x0, x1, base): A[int(base) - 1:int(base) + 1, int(round(x0)):int(round(x1))] = MUTED
def dilate(m, n):
    for _ in range(n):
        e = m.copy(); e[1:] |= m[:-1]; e[:-1] |= m[1:]; e[:, 1:] |= m[:, :-1]; e[:, :-1] |= m[:, 1:]; m = e
    return m


for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'tq_build.py', 'receipt': {'path': os.path.relpath(R356, ROOT).replace('\\', '/'), 'sha256': sha(R356), 'balance': BAL},
       'quantity': QTY, 'freeAfter': CAPACITY - QTY, 'captures': {}, 'fits': {}, 'images': {}, 'hot': {}}
run = {}
for r in ('1080', '720'):
    L = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
    CAP = {'ore-quote': os.path.join(EV, ORE[r], 'ore-quote.png'), 'ore-unloading': os.path.join(EV, ORE[r], 'ore-unloading.png'),
           'ore-ledger': os.path.join(EV, ORE[r], 'ore-ledger.png'), 'return-stopover-order': os.path.join(EV, PORTKIT[r], 'return-stopover-order.png'),
           'mine-offer': os.path.join(EV, OFFERS[r], 'mine-offer.png'), 'md-arrive': os.path.join(EVM, r, 'md-arrive.png'), 'md-quote': os.path.join(EVM, r, 'md-quote.png')}
    oq = L(CAP['ore-quote']); un = L(CAP['ore-unloading']); lg = L(CAP['ore-ledger']); rs = L(CAP['return-stopover-order']); mo = L(CAP['mine-offer'])
    ma = L(CAP['md-arrive']); md = L(CAP['md-quote'])
    s = oq.shape[0] / 1080.0; HS, WS = oq.shape[0], oq.shape[1]
    px = lambda b: tuple(int(round(v * s)) for v in b)
    OUT['captures'][r] = {k: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for k, p in CAP.items()}
    TB = px((780, 24, 1142, 108)); RING = px((768, 14, 1154, 116))
    m_ = np.ones(oq.shape[:2], bool); m_[TB[1]:TB[3], TB[0]:TB[2]] = False; R_ = (slice(RING[1], RING[3]), slice(RING[0], RING[2]))
    OFF = (oq[R_] - md[R_])[m_[R_]].mean(axis=0)                                                    # this capture's scene is a little brighter: match it
    rd0 = float(np.abs(oq[R_] - md[R_])[m_[R_]].mean()); rd = float(np.abs(oq[R_] - md[R_] - OFF)[m_[R_]].mean())
    run['%s: 麦穗 notice band matches the 启明港 trade capture around it after a %s level offset (ring |d| %.2f -> %.2f)' % (r, np.round(OFF, 1).tolist(), rd0, rd)] = rd < 2.6
    F = {}
    def F_(key, img, win, text, faces=FNH, dark=False, thr=100):
        F[key] = fit(img, s, win, text, faces, dark=dark, thr=thr); return F[key]
    # ---- native strings: 启明港 buy quote (ore-quote) and 麦穗 browse (md-arrive)
    F_('title', oq, (1240, 118, 1560, 176), '矿料 · 加工采购'); F_('qty', oq, (1500, 192, 1620, 232), '4 U')
    F_('l买入', oq, (1240, 250, 1310, 284), '买入'); F_('v买入', oq, (1800, 248, 1870, 286), '4 U')
    F_('v应付', oq, (1760, 302, 1870, 342), '728 CR', FNB); F_('v交易后余额', oq, (1740, 358, 1870, 398), '3635 CR', FNB); F_('v交易后余舱', oq, (1790, 410, 1870, 446), '20 U')
    F_('confirm', oq, (1255, 925, 1420, 962), '确认买入 4 U', dark=True)
    F_('g1', oq, (366, 238, 480, 272), '工程配件'); F_('g5', oq, (366, 486, 430, 520), '矿料'); F_('g4', oq, (366, 424, 430, 458), '药品')
    F_('h1', oq, (1120, 238, 1200, 278), '0 U', FNB); F_('h5', oq, (1120, 486, 1200, 526), '0 U', FNB); F_('h4', oq, (1120, 424, 1200, 464), '0 U', FNB)
    F_('bal', oq, (1070, 978, 1200, 1022), '4363 CR', FNB)
    F_('ma_held', ma, (1800, 182, 1870, 220), '3 U'); F_('ma_qty', ma, (1500, 238, 1620, 278), '3 U')
    F_('dis', un, (1255, 925, 1400, 962), '查看新订单', thr=40)                                       # disabled ink is <= 59 levels
    worst = max(v['res'] for v in F.values())
    run['%s: %d strings of the native captures fitted (worst residual %.2f)' % (r, len(F), worst)] = worst < 4.0
    # ---- geometry: selected goods row on the quote capture, nav, buttons
    ch = (np.abs(oq - np.array(C['Chosen'], float)).max(axis=2) < 6); colc = ch[:, px((800, 0, 0, 0))[0]]
    ys = np.nonzero(colc[px((0, 220, 0, 0))[1]:px((0, 560, 0, 0))[1]])[0] + px((0, 220, 0, 0))[1]; selT, selB = int(ys.min()), int(ys.max()) + 1
    am = amber(oq); barx = np.nonzero(am[(selT + selB) // 2, px((350, 0, 0, 0))[0]:px((380, 0, 0, 0))[0]])[0] + px((350, 0, 0, 0))[0]
    pitch = (F['g5']['oy'] - F['g1']['oy']) / 4.0; dsel = int(round(F['g1']['oy'] - F['g5']['oy']))
    run['%s: 矿料 is the selected row on the capture (%d-%d), goods evenly pitched (%.2f px)' % (r, selT, selB, pitch)] = selT < F['g5']['oy'] + 10 * s < selB and abs((F['g4']['oy'] - F['g1']['oy']) / 3.0 - pitch) < 1.0
    eb = un[:, px((1600, 0, 0, 0))[0]].mean(axis=1) > 38; yb = list(np.nonzero(eb[px((0, 900, 0, 0))[1]:px((0, 1035, 0, 0))[1]])[0] + px((0, 900, 0, 0))[1])
    BTOP, BBOT = (px((1249, 0, 0, 0))[0], int(yb[0]), px((1867, 0, 0, 0))[0], int(yb[1]) + 1), (px((1249, 0, 0, 0))[0], int(yb[2]), px((1867, 0, 0, 0))[0], int(yb[3]) + 1)
    am_o = amber(oq)[:, px((1600, 0, 0, 0))[0]]; ya = np.nonzero(am_o[px((0, 900, 0, 0))[1]:])[0] + px((0, 900, 0, 0))[1]
    run['%s: the quote capture\'s primary sits on the top action row (%d-%d vs %d-%d)' % (r, ya.min(), ya.max() + 1, BTOP[1], BTOP[3])] = abs(int(ya.min()) - BTOP[1]) <= 1 and abs(int(ya.max()) + 1 - BTOP[3]) <= 1
    bm = amber(mo); colp = bm[px((0, 900, 0, 0))[1]:, px((1600, 0, 0, 0))[0]]; brows = np.nonzero(colp)[0] + px((0, 900, 0, 0))[1]
    MBTN = (px((1249, 0, 0, 0))[0], int(brows.min()), px((1867, 0, 0, 0))[0], int(brows.max()) + 1)
    bi = mo[MBTN[1] + 2:MBTN[3] - 2, MBTN[0] + 2:MBTN[2] - 2]; gm = dilate(bi.mean(axis=2) < 120, 2); ambc = np.median(bi[~gm], axis=0)
    PRIM = mo[MBTN[1]:MBTN[3], MBTN[0]:MBTN[2]].copy(); PRIM[2:-2, 2:-2][gm] = ambc
    run['%s: primary and action rows are the same height (%d / %d / %d)' % (r, MBTN[3] - MBTN[1], BTOP[3] - BTOP[1], BBOT[3] - BBOT[1])] = MBTN[3] - MBTN[1] == BTOP[3] - BTOP[1] == BBOT[3] - BBOT[1]
    amr_ = amber_mask(oq); yy_, _ = np.nonzero(amr_[int(150 * s):, :int(70 * s)]); r0t = int(150 * s) + int(yy_.min()); navH = int(yy_.max() - yy_.min() + 1)
    bh = navH / s; x0n, x1n = col_x('left'); navTop = r0t
    navhot = {('nav:' + c.split()[0]): [int(round((x0n - 1) * s)), int(round(navTop + i * (bh + 6) * s)), int(round((x1n + 1) * s)), int(round(navTop + (i * (bh + 6) + bh) * s))]
              for i, c in enumerate(NAV8)}
    # ---- shared mid column: 工程配件 selected, 余额 4871 (native 启明港 panel pixels where the old selection was)
    def mid(A):
        A[TB[1]:TB[3], TB[0]:TB[2]] = np.clip(md[TB[1]:TB[3], TB[0]:TB[2]] + OFF, 0, 255)
        x0m, x1m = px((338, 0, 0, 0))[0], px((1214, 0, 0, 0))[0]
        A[selT - 1:selB + 1, x0m:x1m] = rs[selT - 1:selB + 1, x0m:x1m]
        for k, kv, name in (('g5', 'h5', '矿料'),):
            put(A, name, F[k]['f'], F['g4']['col'], F[k]['ox'], F[k]['oy']); put(A, '0 U', F[kv]['f'], F['h4']['col'], F[kv]['ox'], F[kv]['oy'])
        t1, b1 = selT + dsel, selB + dsel; A[t1:b1, px((col_x('mid')[0], 0, 0, 0))[0]:px((col_x('mid')[1], 0, 0, 0))[0]] = np.array(C['Chosen'], float)
        A[t1:b1, int(barx.min()):int(barx.max()) + 1] = np.array(C['Amber'], float)
        put(A, '工程配件', F['g1']['f'], F['g5']['col'], F['g1']['ox'], F['g1']['oy']); put(A, '0 U', F['h1']['f'], F['h5']['col'], F['h1']['ox'], F['h1']['oy'])
        g = F['bal']; e = g['ex']; erase_glyphs(A, A.copy(), e); right = g['ox'] + g['f'].getlength(g['text']); txt = '%d CR' % BAL
        put(A, txt, g['f'], g['col'], right - g['f'].getlength(txt), g['oy'])
        return t1, b1
    def centred(A, f, text):
        e = f['ex']; erase_glyphs(A, A.copy(), e); c0 = f['ox'] + f['f'].getlength(f['text']) / 2.0; ox = c0 - f['f'].getlength(text) / 2.0
        return put(A, text, f['f'], f['col'], ox, f['oy'])
    def right_val(A, f, text):
        e = f['ex']; erase_glyphs(A, A.copy(), e); right = f['ox'] + f['f'].getlength(f['text']); return put(A, text, f['f'], f['col'], right - f['f'].getlength(text), f['oy'])
    def right_blank(A, f):
        e = f['ex']; erase_glyphs(A, A.copy(), e); right = f['ox'] + f['f'].getlength(f['text']); ff = f['f']; a2, _ = ff.getmetrics()
        xc = right - ff.getlength('CR'); put(A, 'CR', ff, f['col'], xc, f['oy']); w = ff.getlength('0000'); x1 = xc - ff.getlength(' '); blank_line(A, x1 - w, x1, f['oy'] + a2)
        return (int(x1 - w), int(f['oy']), int(right), int(f['oy'] + a2))
    hot = {}; IM = {}
    def save(cv, key, h):
        name = '%s-%s.png' % (key, r); cv.save(os.path.join(W, 'player', name)); hot[key] = h
        OUT['images'][name] = {'texts': dict(cv.txt), 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}}
        IM[key] = np.asarray(Image.open(os.path.join(W, 'player', name)).convert('RGB')).astype(float)
    goodhot = {('good:%d' % k): [int(round(col_x('mid')[0] * s)), int(selT + dsel + round(k * pitch)), int(round(col_x('mid')[1] * s)), int(selB + dsel + round(k * pitch))] for k in range(5)}
    # ================================================================ hv-trade-buy: the buy quote (8 U)
    cv = Canvas(oq, s, {}); A = cv.A; t1, b1 = mid(A)
    for key, text in (('title', '工程配件'),):
        f = F[key]; e = f['ex']; erase_glyphs(A, A.copy(), e); cv.ink[key] = put(A, text, f['f'], f['col'], f['ox'], f['oy']); cv.txt[key] = text
    cv.ink['qty'] = centred(A, F['qty'], '%d U' % QTY); cv.txt['qty'] = '%d U' % QTY
    cv.ink['v买入'] = right_val(A, F['v买入'], '%d U' % QTY); cv.txt['v买入'] = '%d U' % QTY
    cv.ink['v应付'] = right_blank(A, F['v应付']); cv.txt['v应付'] = '____ CR'
    cv.ink['v交易后余额'] = right_blank(A, F['v交易后余额']); cv.txt['v交易后余额'] = '____ CR'
    cv.ink['v交易后余舱'] = right_val(A, F['v交易后余舱'], '%d U' % (CAPACITY - QTY)); cv.txt['v交易后余舱'] = '%d U' % (CAPACITY - QTY)
    f = F['confirm']; bx = (BTOP[0] + 2, BTOP[1] + 2, BTOP[2] - 2, BTOP[3] - 2); sub = A[bx[1]:bx[3], bx[0]:bx[2]]; gmask = dilate(sub.mean(axis=2) < 120, 2); sub[gmask] = np.median(sub[~gmask], axis=0)
    cv.ink['confirm'] = put(A, '确认买入 %d U' % QTY, f['f'], f['col'], f['ox'], f['oy']); cv.txt['confirm'] = '确认买入 %d U' % QTY
    cv.txt.update({'mid': '交易 / 货品 | 持货 / 工程配件 0 U (selected) · 净水 · 食品 · 药品 · 矿料 0 U', 'balance': '余额 %d CR' % BAL, 'l买入': '买入', 'l应付': '应付',
                   'l交易后余额': '交易后余额', 'l交易后余舱': '交易后余舱', 'cancel': '取消报价', 'notice': ''})
    hb = dict(navhot, **goodhot); hb.update({'qty:-': list(px((1249, 186, 1292, 232))), 'qty:+': list(px((1824, 186, 1866, 232))), 'trade:confirm': list(BTOP), 'trade:cancel': list(BBOT)})
    save(cv, 'hv-trade-buy', hb)
    # ================================================================ hv-trade: browsing, 工程配件 selected, nothing held, 8 U chosen
    cv = Canvas(oq, s, {}); A = cv.A; mid(A)
    RH = px((1229, 106, 1888, 292)); A[RH[1]:RH[3], RH[0]:RH[2]] = ma[RH[1]:RH[3], RH[0]:RH[2]]
    plain = px((1560, 112, 1860, 175)); pdiff = float(np.abs(ma[plain[1]:plain[3], plain[0]:plain[2]] - oq[plain[1]:plain[3], plain[0]:plain[2]]).mean())
    seam = float(np.abs(A[RH[3], RH[0]:RH[2]] - A[RH[3] - 1, RH[0]:RH[2]]).mean() - np.abs(oq[RH[3], RH[0]:RH[2]] - oq[RH[3] - 1, RH[0]:RH[2]]).mean())
    run['%s hv-trade: the 麦穗 browse head sits on the 启明港 panel (plain |d| %.2f, seam change %.2f)' % (r, pdiff, seam)] = pdiff < 3.0 and abs(seam) < 3.0
    erase_glyphs(A, A.copy(), px((1240, 292, 1880, 900)))
    BOT = px((1229, 900, 1888, 1034)); A[BOT[1]:BOT[3], BOT[0]:BOT[2]] = lg[BOT[1]:BOT[3], BOT[0]:BOT[2]]
    cv.ink['held'] = right_val(A, F['ma_held'], '0 U'); cv.txt['held'] = '持货 0 U'
    cv.ink['qty'] = centred(A, F['ma_qty'], '%d U' % QTY); cv.txt['qty'] = '%d U' % QTY; cv.txt['title'] = '工程配件'
    A[BTOP[1]:BTOP[3], BTOP[0]:BTOP[2]] = PRIM; f = F['confirm']; cv.ink['buy'] = put(A, '买入', f['f'], f['col'], f['ox'], f['oy']); cv.txt['buy'] = '买入'
    A[BBOT[1]:BBOT[3], BBOT[0]:BBOT[2]] = un[BTOP[1]:BTOP[3], BTOP[0]:BTOP[2]]; fd = F['dis']; dy = BBOT[1] - BTOP[1]
    e = fd['ex']; erase_glyphs(A, A.copy(), (e[0], e[1] + dy, e[2], e[3] + dy), thr=40)
    cv.ink['sell'] = put(A, '卖出', fd['f'], fd['col'], fd['ox'], fd['oy'] + dy); cv.txt['sell'] = '卖出 (disabled)'
    cv.txt.update({'mid': OUT['images']['hv-trade-buy-%s.png' % r]['texts']['mid'], 'balance': '余额 %d CR' % BAL, 'notice': ''})
    hb2 = dict(navhot, **goodhot); hb2.update({'qty:-': list(px((1249, 236, 1292, 281))), 'qty:+': list(px((1824, 236, 1866, 281))), 'trade:buy': list(BTOP), 'trade:sell': list(BBOT)})
    save(cv, 'hv-trade', hb2)
    # ---- checks
    for key in ('hv-trade', 'hv-trade-buy'):
        A_ = IM[key]
        run['%s %s: one primary action at rest on the top row' % (r, key)] = amber(A_[BTOP[1] + 4:BTOP[3] - 4, BTOP[0] + 4:BTOP[2] - 4]).mean() > 0.6 and amber(A_[BBOT[1] + 2:BBOT[3] - 2, BBOT[0] + 2:BBOT[2] - 2]).mean() < 0.01
        sel = A_[t1:b1, px((800, 0, 0, 0))[0]]; old = A_[selT:selB, px((800, 0, 0, 0))[0]]
        run['%s %s: 工程配件 row selected, 矿料 row plain panel' % (r, key)] = float(np.abs(sel - np.array(C['Chosen'], float)).max()) < 6 and float(np.abs(old - rs[selT:selB, px((800, 0, 0, 0))[0]]).max()) < 1
        lit = int((A_[px((0, 36, 0, 0))[1]:px((0, 72, 0, 0))[1], px((800, 0, 0, 0))[0]:px((1120, 0, 0, 0))[0]].mean(axis=2) > 150).sum())
        run['%s %s: no notice text left (%d bright px)' % (r, key, lit)] = lit < 120 * s
    lit = int((IM['hv-trade'][px((0, 300, 0, 0))[1]:px((0, 900, 0, 0))[1], px((1240, 0, 0, 0))[0]:px((1880, 0, 0, 0))[0]].mean(axis=2) > 90).sum())
    run['%s hv-trade: nothing under the quantity row (held 0: no port comparison) (%d bright px)' % (r, lit)] = lit == 0
    OUT['hot'][r] = hot
    OUT['fits'][r] = {k: {'face': v['face'], 'px': v['px'], 'ox': int(v['ox']), 'oy': int(v['oy']), 'res': round(v['res'], 2), 'text': v['text']} for k, v in F.items()}
for key in ('hv-trade', 'hv-trade-buy'):
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
T = {k: OUT['images']['%s-1080.png' % k]['texts'] for k in ('hv-trade', 'hv-trade-buy')}
run['hv-trade: 工程配件 / 持货 0 U / 8 U / 买入 primary, 卖出 disabled; 余额 4871 (receipt)'] = (T['hv-trade']['held'] == '持货 0 U' and T['hv-trade']['qty'] == '8 U' and T['hv-trade']['buy'] == '买入'
    and T['hv-trade']['balance'] == '余额 4871 CR')
run['hv-trade-buy: 买入 8 U / 应付 blank / 交易后余额 blank / 交易后余舱 16 U / 确认买入 8 U'] = (T['hv-trade-buy']['title'] == '工程配件' and T['hv-trade-buy']['v买入'] == '8 U'
    and T['hv-trade-buy']['v应付'] == '____ CR' and T['hv-trade-buy']['v交易后余额'] == '____ CR' and T['hv-trade-buy']['v交易后余舱'] == '16 U' and T['hv-trade-buy']['confirm'] == '确认买入 8 U')
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '设定', '未实测', '实测']
run['player images carry no annotation words'] = not any(w_ in t_ for v_ in OUT['images'].values() for t_ in v_['texts'].values() for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'haven-trade.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
json.dump(res, open(os.path.join(W, 'tq-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('TQ checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
