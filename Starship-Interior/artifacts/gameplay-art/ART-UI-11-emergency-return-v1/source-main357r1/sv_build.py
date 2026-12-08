# ART-UI-11 MAIN357 r1 · 自营配件到港后：比较报价 → 部分出售／清仓 → 账本 (Claude, 2026-11-05). Unannotated, 720p / 1080p.
# The trip: 8 U 工程配件 bought at 启明港 for 597 CR (MAIN357 receipt, native), carried to 远望站 (the settled default destination).
# Installed behaviour (read only):
#   Trade298 (WayfarerWorkbench298.inl:316-389): browsing with parts held -> 持货 / quantity / 「收起比较港口 · N U」 (报价 table, this port
#     without 约, footer 「成本 N CR · 直达估价，运费另计」) / 卖出 primary + 买入. Sale quote: 卖出 N U / 应收 / 本批成本 (all) or 分摊成本 +
#     剩余持货成本 (part) / a gain-or-loss row (label 预计收益 / 亏损 by sign: unknown here -> not drawn) / 比较港口 (预估, this port left out,
#     footer 「直达估价，运费另计」) / 确认卖出 N U + 取消报价. Receipt: 已成交 / 实收 / 持货 / 剩余持货成本 (part) / quantity = what is left /
#     比较港口 while parts remain / 卖出 primary + 买入; sold out: 买入 primary, 卖出 disabled.
#   Cost share (WayfarerEconomy.cpp:145): all -> the held cost; part -> floor(cost * qty / held): 4 of 8 U -> 298, 299 left.
#   Ledger298 (:390-423): 「最近结算」 only right after a settlement with nothing after it; once anything follows, a save whose first industrial
#     run is complete shows 「首趟工业运输」 with that run's window (WFBusiness::FirstIndustrialRun); this trip appears in 历史流水 (newest first,
#     「港 · 卖出 货 N U   损益 ±N CR   +N CR」, WayfarerClientHUD.cpp:668-692).
# Values: cost 597 (MAIN357 receipt purchaseTotal); 分摊成本 298 / 剩余 299 by code; the first industrial run of this save from the native
#   麦穗 ledger (3444 / -402 / 91 / 2951 / 2951, checked by fitting); history rows below this trip from the native Orders357 history;
#   every 远望站 price, 实收, 损益 and the balance after the buy are unmeasured -> blank.
# Plates (native, current client): 远望站 browse / quote / sold-out receipt (Relay352 rv-*), the partial receipt's right panel from the
#   启明港 partial receipt (partial<tier> parts-sold), 远望站 ledger with history open (relayledger lg-r-hist) and its right panel from the
#   Orders357 history capture (20 rows, scroll bar), the clean right column from rv-sold.
# Usage: python sv_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
K11 = sys.argv[3]
sys.path.insert(0, HERE)
from fitkit import fit, put, erase_glyphs, render, erase
FNH = {w_: HOS % w_ for w_ in ('Medium', 'Regular', 'Bold')}; FNB = {'Barlow': BARLOW}
EVR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence')
PARTIAL = {'1080': '20261104-200612-playable273-partial1080-a1b3e935', '720': '20261104-200510-playable273-partial720-e9eadd1b'}
RLEDGER = {'1080': '20261105-120718-playable273-relayledger1080-d4db74fb', '720': '20261105-120621-playable273-relayledger720-890e54a4'}
R357 = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-trade-main357-review.json')
O357 = os.path.join(EVR, 'Orders357', 'originals-for-claude.json')
RV = json.load(open(R357, encoding='utf-8'))['native']['values']; assert RV['partsUnits'] == 8 and RV['purchaseTotal'] == 597 and RV['port'] == 'haven'
ORIG = {k.replace('\\', '/'): v for k, v in json.load(open(O357, encoding='utf-8'))['images'].items()}
QTY, COST, PART = 8, RV['purchaseTotal'], 4
SHARE = int(COST * PART // QTY); REST = COST - SHARE; assert (SHARE, REST) == (298, 299)
FIRST = {'委托净收': '3444 CR', '售货损益': '-402 CR', '维修支出': '91 CR', '已实现': '2951 CR', '期间净变动': '2951 CR'}
MUTED = np.array(C['Muted'], float)


def amber(A): return (np.abs(A[..., 0] - 255) < 40) & (A[..., 1] > 120) & (A[..., 1] < 200) & (A[..., 2] < 110)
def blank_line(A, x0, x1, base, col=None): A[int(base) - 1:int(base) + 1, int(round(x0)):int(round(x1))] = MUTED if col is None else np.array(col, float)
def bbox(m):
    yy, xx = np.nonzero(m); return (int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1)


for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'sv_build.py', 'receipt357': {'path': os.path.relpath(R357, ROOT).replace('\\', '/'), 'sha256': sha(R357), 'purchaseTotal': COST},
       'values': {'held': QTY, 'cost': COST, 'part': PART, 'share': SHARE, 'rest': REST, 'firstIndustrialRun': FIRST}, 'captures': {}, 'fits': {}, 'images': {}, 'hot': {}}
run = {}
for r in ('1080', '720'):
    L = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
    CAP = {'rv-arrive': os.path.join(EVR, 'Relay352', 'shipping', r, 'rv-arrive.png'), 'rv-quote': os.path.join(EVR, 'Relay352', 'shipping', r, 'rv-quote.png'),
           'rv-sold': os.path.join(EVR, 'Relay352', 'shipping', r, 'rv-sold.png'), 'parts-sold': os.path.join(EV, PARTIAL[r], 'parts-sold.png'),
           'lg-r-hist': os.path.join(EV, RLEDGER[r], 'lg-r-hist.png'), 'hv-history': os.path.join(EVR, 'Orders357', 'shipping-r4', r, 'meadow_return', 'hv-history.png'),
           'md-ledger': os.path.join(EVR, 'Meadow353', 'shipping', r, 'md-ledger.png')}
    ra, rq, rs, ps, lh, hh, ml = (L(CAP[k]) for k in ('rv-arrive', 'rv-quote', 'rv-sold', 'parts-sold', 'lg-r-hist', 'hv-history', 'md-ledger'))
    s = ra.shape[0] / 1080.0; HS, WS = ra.shape[0], ra.shape[1]
    px = lambda b: tuple(int(round(v * s)) for v in b)
    OUT['captures'][r] = {k: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for k, p in CAP.items()}
    for k in ('lg-r-hist', 'hv-history'):
        rel = os.path.relpath(CAP[k], os.path.join(ROOT, 'Starship-Unreal-Lab')).replace('\\', '/')
        run['%s: %s is the MAIN357 original handed to Claude (SHA %s…)' % (r, k, ORIG[rel][:8])] = sha(CAP[k]) == ORIG[rel]
    F = {}
    def F_(key, img, win, text, faces=FNH, dark=False, thr=100):
        F[key] = fit(img, s, win, text, faces, dark=dark, thr=thr); return F[key]
    # ---- the first industrial run of this save, as the native 麦穗 ledger shows it
    for k_, (win, t_) in {'m1': ((1060, 186, 1200, 226), '3444 CR'), 'm2': ((1060, 242, 1200, 282), '-402 CR'), 'm3': ((1100, 298, 1200, 338), '91 CR'),
                          'm4': ((1060, 354, 1200, 394), '2951 CR'), 'm5': ((1740, 186, 1870, 226), '2951 CR')}.items():
        F_(k_, ml, win, t_, FNB, thr=60)
    run['%s: the native 麦穗 ledger reads 3444 / -402 / 91 / 2951 / 2951 (worst residual %.2f)' % (r, max(F[k]['res'] for k in ('m1', 'm2', 'm3', 'm4', 'm5')))] = max(
        F[k]['res'] for k in ('m1', 'm2', 'm3', 'm4', 'm5')) < 2.0
    # ---- 远望站 browse (rv-arrive)
    F_('a_sel', ra, (1120, 238, 1200, 280), '3 U', FNB); F_('a_bal', ra, (1070, 978, 1200, 1022), '3609 CR', FNB)
    F_('a_held', ra, (1800, 182, 1870, 220), '3 U'); F_('a_qty', ra, (1500, 236, 1620, 280), '3 U'); F_('a_disc', ra, (1255, 298, 1470, 334), '收起比较港口 · 3 U')
    F_('a_c01', ra, (1430, 384, 1520, 420), '约 156'); F_('a_c02', ra, (1658, 384, 1760, 420), '约 -450'); F_('a_c11', ra, (1430, 421, 1500, 457), '264')
    F_('a_c12', ra, (1658, 421, 1730, 457), '-342'); F_('a_c21', ra, (1430, 458, 1520, 494), '约 352'); F_('a_c22', ra, (1658, 458, 1760, 494), '约 -254')
    F_('a_foot', ra, (1244, 494, 1600, 528), '成本 606 CR · 直达估价，运费另计')
    # ---- 远望站 sale quote (rv-quote)
    F_('q_qty', rq, (1500, 190, 1620, 232), '3 U'); F_('q_v卖出', rq, (1800, 248, 1870, 286), '3 U'); F_('q_v应收', rq, (1760, 302, 1870, 342), '264 CR', FNB)
    F_('q_l本批', rq, (1245, 358, 1350, 394), '本批成本'); F_('q_v本批', rq, (1760, 358, 1870, 398), '606 CR', FNB)
    F_('q_l亏损', rq, (1245, 414, 1300, 450), '亏损'); F_('q_v亏损', rq, (1740, 414, 1870, 454), '-342 CR', FNB)
    F_('q_disc', rq, (1255, 466, 1470, 502), '收起比较港口 · 3 U'); F_('q_h0', rq, (1244, 515, 1330, 550), '港口'); F_('q_h1', rq, (1430, 515, 1560, 550), '预估 / CR')
    F_('q_h2', rq, (1658, 515, 1790, 550), '损益 / CR'); F_('q_r0', rq, (1244, 552, 1330, 588), '启明港'); F_('q_r1', rq, (1244, 589, 1330, 625), '麦穗站')
    F_('q_c01', rq, (1430, 552, 1520, 588), '约 156'); F_('q_c02', rq, (1658, 552, 1760, 588), '约 -450'); F_('q_c11', rq, (1430, 589, 1520, 625), '约 352')
    F_('q_c12', rq, (1658, 589, 1760, 625), '约 -254'); F_('q_foot', rq, (1244, 624, 1450, 658), '直达估价，运费另计')
    F_('q_confirm', rq, (1255, 925, 1420, 962), '确认卖出 3 U', dark=True)
    # ---- 远望站 sold-out receipt (rv-sold) and the 启明港 partial receipt (parts-sold)
    F_('s_v实收', rs, (1760, 232, 1870, 272), '264 CR', FNB); F_('s_qty', rs, (1500, 338, 1620, 382), '3 U'); F_('s_bal', rs, (1070, 978, 1200, 1022), '3873 CR', FNB)
    F_('p_v实收', ps, (1770, 232, 1870, 272), '54 CR', FNB); F_('p_v持货', ps, (1800, 284, 1870, 322), '3 U'); F_('p_v剩余', ps, (1760, 336, 1870, 378), '606 CR', FNB)
    F_('p_qty', ps, (1500, 394, 1620, 438), '3 U'); F_('p_disc', ps, (1255, 458, 1470, 494), '收起比较港口 · 3 U')
    F_('p_c01', ps, (1430, 548, 1500, 585), '156'); F_('p_c02', ps, (1658, 548, 1730, 585), '-450'); F_('p_c11', ps, (1430, 585, 1530, 622), '约 264')
    F_('p_c12', ps, (1658, 585, 1770, 622), '约 -342'); F_('p_c21', ps, (1430, 620, 1530, 652), '约 352'); F_('p_c22', ps, (1658, 620, 1770, 652), '约 -254')
    # ---- 远望站 ledger (lg-r-hist) and the 启明港 history panel (hv-history)
    F_('l_v售货', lh, (1060, 242, 1200, 282), '-490 CR', FNB, thr=60); F_('l_v已实现', lh, (1060, 354, 1200, 394), '2863 CR', FNB); F_('l_bill', lh, (365, 408, 600, 444), '展开BR-002 结算单')
    F_('l_note', lh, (770, 40, 1060, 70), '卖出3 U 工程配件 · 264 CR')
    F_('h_v期间', hh, (1740, 186, 1856, 226), '508 CR', FNB); F_('h_v余额', hh, (1730, 242, 1856, 282), '4871 CR', FNB)
    F_('h_r0', hh, (1245, 398, 1400, 427), 'BR-003 · 运输'); F_('h_a0', hh, (1760, 398, 1848, 427), '+910 CR'); F_('h_r1', hh, (1245, 431, 1380, 460), '抵达 启明港')
    F_('h_r3', hh, (1245, 497, 1500, 526), '麦穗站 · 卖出 工程配件 3 U'); F_('h_p3', hh, (1628, 497, 1760, 526), '损益 -254 CR', thr=70); F_('h_a3', hh, (1764, 497, 1848, 526), '+352 CR')
    F_('h_c7', hh, (1735, 629, 1852, 658), '成本 808 CR', thr=70)
    worst = max(v['res'] for v in F.values())
    run['%s: %d strings of the native captures fitted (worst residual %.2f)' % (r, len(F), worst)] = worst < 4.5
    # ---- geometry
    def box_in(img, win, thr=10):
        X0, Y0, X1, Y1 = px(win); Lw = img[Y0:Y1, X0:X1].mean(axis=2); D = np.abs(Lw - np.median(Lw)) > thr
        rows = np.nonzero(D.mean(axis=1) > 0.5)[0]; t, b = int(rows.min()), int(rows.max()); cols = np.nonzero(D[t:b + 1].mean(axis=0) > 0.5)[0]
        return (X0 + int(cols.min()), Y0 + t, X0 + int(cols.max()) + 1, Y0 + b + 1)
    ya = np.nonzero(amber(rq)[px((0, 900, 0, 0))[1]:, px((1600, 0, 0, 0))[0]])[0] + px((0, 900, 0, 0))[1]           # the quote's primary row
    BTOP = (px((1249, 0, 0, 0))[0], int(ya.min()), px((1867, 0, 0, 0))[0], int(ya.max()) + 1); BBOT = box_in(rq, (1240, 970, 1876, 1030))
    D_ = int(round(F['q_v本批']['oy'] - F['q_v应收']['oy']))                                                   # one data row
    run['%s: quote rows evenly pitched (应收-本批 %d, 本批-亏损 %d px)' % (r, D_, F['q_v亏损']['oy'] - F['q_v本批']['oy'])] = abs((F['q_v亏损']['oy'] - F['q_v本批']['oy']) - D_) <= 1
    qd = box_in(rq, (1240, 456, 1876, 512)); qplus_en = box_in(ra, (1814, 226, 1876, 292)); qplus_dis = box_in(rq, (1814, 178, 1876, 242))
    run['%s: enabled / disabled + boxes have one size (%s / %s)' % (r, (qplus_en[2] - qplus_en[0], qplus_en[3] - qplus_en[1]), (qplus_dis[2] - qplus_dis[0], qplus_dis[3] - qplus_dis[1]))] = (
        abs((qplus_en[2] - qplus_en[0]) - (qplus_dis[2] - qplus_dis[0])) <= 1 and abs((qplus_en[3] - qplus_en[1]) - (qplus_dis[3] - qplus_dis[1])) <= 1)
    def teal_box(img):
        t = (img[..., 1] > img[..., 0] + 25) & (img[..., 1] > 55); b = bbox(t[px((0, 160, 0, 0))[1]:px((0, 240, 0, 0))[1], px((1300, 0, 0, 0))[0]:px((1880, 0, 0, 0))[0]])
        return (px((1300, 0, 0, 0))[0] + b[0], px((0, 160, 0, 0))[1] + b[1], px((1300, 0, 0, 0))[0] + b[2], px((0, 160, 0, 0))[1] + b[3])
    TS, TP = teal_box(rs), teal_box(ps)
    def amber_mask(A): return (np.abs(A[..., 0] - 255) < 12) & (np.abs(A[..., 1] - 181) < 14) & (np.abs(A[..., 2] - 71) < 18)
    yy_, _ = np.nonzero(amber_mask(ra)[int(150 * s):int(500 * s), :int(70 * s)]); navTop = int(150 * s) + int(yy_.min()); navH = int(yy_.max() - yy_.min() + 1)
    x0n, x1n = col_x('left'); bh = navH / s; NAV6 = ['交易', '委托', '升级', '船员', '账本', '补给']
    navhot = {('nav:' + c): [int(round((x0n - 1) * s)), int(round(navTop + i * (bh + 6) * s)), int(round((x1n + 1) * s)), int(round(navTop + (i * (bh + 6) + bh) * s))] for i, c in enumerate(NAV6)}
    ch = (np.abs(ra - np.array(C['Chosen'], float)).max(axis=2) < 6)[:, px((800, 0, 0, 0))[0]]
    ys_ = np.nonzero(ch[px((0, 220, 0, 0))[1]:px((0, 300, 0, 0))[1]])[0] + px((0, 220, 0, 0))[1]; selT, selB = int(ys_.min()), int(ys_.max()) + 1; pitch = 62 * s
    goodhot = {('good:%d' % k): [int(round(col_x('mid')[0] * s)), int(selT + round(k * pitch)), int(round(col_x('mid')[1] * s)), int(selB + round(k * pitch))] for k in range(5)}
    tabs = {'tab:F1': list(px((32, 24, 160, 71))), 'tab:F2': list(px((165, 24, 293, 71))), 'tab:F3': list(px((298, 24, 426, 71)))}
    RP = (px((1222, 0, 0, 0))[0], px((0, 96, 0, 0))[1], px((1894, 0, 0, 0))[0], px((0, 1052, 0, 0))[1])                 # the right panel with its edge
    EMPTY = (slice(px((0, 700, 0, 0))[1], px((0, 900, 0, 0))[1]), slice(px((1240, 0, 0, 0))[0], px((1880, 0, 0, 0))[0]))
    dpr = float(np.abs(ps[EMPTY] - rs[EMPTY]).mean()); run['%s: the 启明港 receipt\'s right panel matches the 远望站 one where both are empty (|d| %.2f)' % (r, dpr)] = dpr < 2.0
    TOPB = (slice(px((0, 104, 0, 0))[1], px((0, 140, 0, 0))[1]), slice(px((1400, 0, 0, 0))[0], px((1880, 0, 0, 0))[0]))
    dph = float(np.abs(hh[TOPB] - lh[TOPB]).mean()); run['%s: the 启明港 history panel matches the 远望站 ledger panel above the strings (|d| %.2f)' % (r, dph)] = dph < 2.0
    # ---- helpers
    def right_val(A, f, text, dy=0, col=None):
        e = f['ex']; erase_glyphs(A, A.copy(), (e[0], e[1] + dy, e[2], e[3] + dy)); right = f['ox'] + f['f'].getlength(f['text'])
        return put(A, text, f['f'], f['col'] if col is None else col, right - f['f'].getlength(text), f['oy'] + dy)
    def right_blank(A, f, dy=0):
        e = f['ex']; erase_glyphs(A, A.copy(), (e[0], e[1] + dy, e[2], e[3] + dy)); right = f['ox'] + f['f'].getlength(f['text']); ff = f['f']; a2, _ = ff.getmetrics()
        xc = right - ff.getlength('CR'); put(A, 'CR', ff, f['col'], xc, f['oy'] + dy); w = ff.getlength('0000'); x1 = xc - ff.getlength(' '); blank_line(A, x1 - w, x1, f['oy'] + dy + a2)
    def cell(A, f, prefix, dy=0, erase_first=True):
        """a table cell 「prefix____」 at f's pen (the old string erased)"""
        if erase_first: e = f['ex']; erase_glyphs(A, A.copy(), (e[0], e[1] + dy, e[2], e[3] + dy))
        ff = f['f']; a2, _ = ff.getmetrics(); x0 = f['ox']
        if prefix: put(A, prefix, ff, f['col'], x0, f['oy'] + dy); x0 += ff.getlength(prefix)
        blank_line(A, x0, x0 + ff.getlength('000'), f['oy'] + dy + a2)
    def relabel(A, f, text, dy=0, col=None):
        e = f['ex']; erase_glyphs(A, A.copy(), (e[0], e[1] + dy, e[2], e[3] + dy)); return put(A, text, f['f'], f['col'] if col is None else col, f['ox'], f['oy'] + dy)
    def centred(A, f, text, dy=0):
        e = f['ex']; erase_glyphs(A, A.copy(), (e[0], e[1] + dy, e[2], e[3] + dy)); c0 = f['ox'] + f['f'].getlength(f['text']) / 2.0
        return put(A, text, f['f'], f['col'], c0 - f['f'].getlength(text) / 2.0, f['oy'] + dy)
    def mid(A, f_sel, f_bal, held):
        right_val(A, f_sel, '%d U' % held); right_blank(A, f_bal)
    hot = {}; IM = {}
    def save(cv, key, h):
        name = '%s-%s.png' % (key, r); cv.save(os.path.join(W, 'player', name)); hot[key] = h
        OUT['images'][name] = {'texts': dict(cv.txt), 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}}
        IM[key] = np.asarray(Image.open(os.path.join(W, 'player', name)).convert('RGB')).astype(float)
    # the ledger's sale notice box (notice brush, ~86 % opaque) moves alone; inside it the 14 % of scene that shows through gets the quote
    # capture's brighter scene (the mean difference on a ring around the box); everything outside the box stays the quote capture's
    lmh = lh.mean(axis=2); rowh = lmh[px((0, 55, 0, 0))[1]]
    nxl = next(x for x in range(px((700, 0, 0, 0))[0], px((760, 0, 0, 0))[0]) if rowh[x] > rowh[x - 1] + 8)
    nxr = next(x for x in range(px((1220, 0, 0, 0))[0], px((1160, 0, 0, 0))[0], -1) if rowh[x] > rowh[x + 1] + 8); colh = lmh[:, nxl + px((8, 0, 0, 0))[0]]
    nyt = next(y for y in range(px((0, 20, 0, 0))[1], px((0, 45, 0, 0))[1]) if colh[y] > colh[y - 1] + 8)
    nyb = next(y for y in range(px((0, 95, 0, 0))[1], px((0, 62, 0, 0))[1], -1) if colh[y] > colh[y + 1] + 8)
    NB = (nxl, nyt, nxr + 1, nyb + 1); k6 = int(round(6 * s)); NR = (NB[0] - k6, NB[1] - k6, NB[2] + k6, NB[3] + k6)
    nm_ = np.ones(rq.shape[:2], bool); nm_[NB[1]:NB[3], NB[0]:NB[2]] = False; NR_ = (slice(NR[1], NR[3]), slice(NR[0], NR[2]))
    NOFF = 0.14 * (rq[NR_] - lh[NR_])[nm_[NR_]].mean(axis=0)
    NCUT = next(x for x in range(NB[0], NB[0] + px((20, 0, 0, 0))[0]) if lmh[NB[1], x] > lmh[NB[1] - 2, x] + 8) - NB[0]   # the top edge starts after the cut
    run['%s: the ledger\'s sale notice box %s moves onto the quote capture (scene shows through by %s)' % (r, list(NB), np.round(NOFF, 1).tolist())] = (
        NB[2] - NB[0] > 300 * s and float(np.abs(NOFF).max()) < 3.0)
    TABLE_ARRIVE ='港口 | 报价 / CR | 损益 / CR / 启明港 约 ____ 约 ____ / 远望站 ____ ____ / 麦穗站 约 ____ 约 ____'
    TABLE_QUOTE = '港口 | 预估 / CR | 损益 / CR / 启明港 约 ____ 约 ____ / 麦穗站 约 ____ 约 ____ / 直达估价，运费另计'
    # ================================================================ sv-arrive: 远望站, 8 U held, comparison open
    cv = Canvas(ra, s, {}); A = cv.A; mid(A, F['a_sel'], F['a_bal'], QTY)
    right_val(A, F['a_held'], '%d U' % QTY); centred(A, F['a_qty'], '%d U' % QTY); relabel(A, F['a_disc'], '收起比较港口 · %d U' % QTY)
    for k_, pre in (('a_c01', '约 '), ('a_c02', '约 '), ('a_c11', ''), ('a_c12', ''), ('a_c21', '约 '), ('a_c22', '约 ')): cell(A, F[k_], pre)
    relabel(A, F['a_foot'], '成本 %d CR · 直达估价，运费另计' % COST)
    cv.txt.update({'mid': '工程配件 %d U (selected)' % QTY, 'balance': '余额 ____ CR', 'held': '持货 %d U' % QTY, 'qty': '%d U' % QTY, 'disc': '收起比较港口 · %d U' % QTY,
                   'table': TABLE_ARRIVE, 'foot': '成本 %d CR · 直达估价，运费另计' % COST, 'buttons': '卖出 (primary) / 买入', 'notice': '已停靠'})
    DA = box_in(ra, (1240, 288, 1876, 344))
    h = dict(navhot, **goodhot, **tabs); h.update({'qty:-': list(box_in(ra, (1240, 226, 1300, 292))), 'qty:+': list(qplus_en), 'trade:disc': list(DA), 'trade:sell': list(BTOP), 'trade:buy': list(BBOT)})
    save(cv, 'sv-arrive', h)
    # ================================================================ sale quotes (rv-quote): all 8 U, part 4 U, the rest 4 U after the part
    clean = rs                                                                                                     # rv-sold: empty right column below its quantity row
    def quote(held, qty, cost_label, cost, rest, notice):
        cv = Canvas(rq, s, {}); A = cv.A; mid(A, F['a_sel'], F['a_bal'], held)                                     # the mid column sits as on the browse capture
        centred(A, F['q_qty'], '%d U' % qty); right_val(A, F['q_v卖出'], '%d U' % qty); right_blank(A, F['q_v应收'])
        if qty < held:                                                                                           # + is enabled below the held units
            A[qplus_dis[1]:qplus_dis[3], qplus_dis[0]:qplus_dis[2]] = ra[qplus_en[1]:qplus_en[1] + (qplus_dis[3] - qplus_dis[1]), qplus_en[0]:qplus_en[0] + (qplus_dis[2] - qplus_dis[0])]
        relabel(A, F['q_l本批'], cost_label); right_val(A, F['q_v本批'], '%d CR' % cost)
        if rest is not None:                                                                                     # 剩余持货成本 takes the gain-or-loss row's place
            relabel(A, F['q_l亏损'], '剩余持货成本', col=F['q_l本批']['col']); right_val(A, F['q_v亏损'], '%d CR' % rest, col=F['q_v本批']['col']); dy = 0
        else:                                                                                                    # one row less: the disclosure and table move up
            y0 = F['q_l亏损']['ex'][1] - int(round(4 * s)); y1 = BTOP[1] - int(round(10 * s)); X0, X1 = px((1236, 0, 1881, 0))[0], px((1236, 0, 1881, 0))[2]
            A[y0:y1, X0:X1] = clean[y0:y1, X0:X1]; dy = -D_
            A[qd[1] + dy:qd[3] + dy, qd[0]:qd[2]] = rq[qd[1]:qd[3], qd[0]:qd[2]]
        relabel(A, F['q_disc'], '收起比较港口 · %d U' % qty, dy=dy)
        if dy:
            for k_, t_ in (('q_h0', '港口'), ('q_h1', '预估 / CR'), ('q_h2', '损益 / CR'), ('q_r0', '启明港'), ('q_r1', '麦穗站'), ('q_foot', '直达估价，运费另计')):
                put(A, t_, F[k_]['f'], F[k_]['col'], F[k_]['ox'], F[k_]['oy'] + dy)
        for k_ in ('q_c01', 'q_c02', 'q_c11', 'q_c12'): cell(A, F[k_], '约 ', dy=dy, erase_first=not dy)
        f = F['q_confirm']; bx = (BTOP[0] + 2, BTOP[1] + 2, BTOP[2] - 2, BTOP[3] - 2); sub = A[bx[1]:bx[3], bx[0]:bx[2]]
        gm = sub.mean(axis=2) < 120; gm = gm | np.roll(gm, 1, 0) | np.roll(gm, -1, 0) | np.roll(gm, 1, 1) | np.roll(gm, -1, 1); sub[gm] = np.median(sub[~gm], axis=0)
        put(A, '确认卖出 %d U' % qty, f['f'], f['col'], f['ox'], f['oy'])
        if notice:                                                                                               # the sale notice of the previous sale (as lg-r-hist)
            sub = np.clip(lh[NB[1]:NB[3], NB[0]:NB[2]] + NOFF, 0, 255); yy_, xx_ = np.mgrid[0:sub.shape[0], 0:sub.shape[1]]
            cut = (xx_ + yy_ < NCUT) | ((sub.shape[1] - 1 - xx_) + (sub.shape[0] - 1 - yy_) < NCUT)            # outside the two cut corners: the quote's scene
            sub[cut] = rq[NB[1]:NB[3], NB[0]:NB[2]][cut]; A[NB[1]:NB[3], NB[0]:NB[2]] = sub; note(A, notice)
        cv.txt.update({'mid': '工程配件 %d U (selected)' % held, 'balance': '余额 ____ CR', 'qty': '%d U' % qty, '卖出': '%d U' % qty, '应收': '____ CR',
                       cost_label: '%d CR' % cost, 'disc': '收起比较港口 · %d U' % qty, 'table': TABLE_QUOTE, 'confirm': '确认卖出 %d U' % qty, 'cancel': '取消报价',
                       'notice': notice or '已停靠'})
        if rest is not None: cv.txt['剩余持货成本'] = '%d CR' % rest
        h = dict(navhot, **goodhot, **tabs); h.update({'qty:-': list(box_in(rq, (1240, 178, 1300, 242))), 'qty:+': list(qplus_dis), 'trade:disc': [qd[0], qd[1] + dy, qd[2], qd[3] + dy],
                                                       'trade:confirm': list(BTOP), 'trade:cancel': list(BBOT)})
        return cv, h
    def note(A, text):
        f = F['l_note']; e = f['ex']; erase_glyphs(A, A.copy(), (e[0], e[1], e[2], e[3]))
        parts = text.split('____'); x = f['ox']; ff = f['f']; a2, _ = ff.getmetrics()                       # the blank keeps the old amount's width,
        put(A, parts[0], ff, f['col'], x, f['oy']); x += ff.getlength(parts[0])                                  # so the notice box keeps its size
        blank_line(A, x, x + ff.getlength('264'), f['oy'] + a2, col=f['col']); x += ff.getlength('264'); put(A, parts[1], ff, f['col'], x, f['oy'])
    cv, h = quote(QTY, QTY, '本批成本', COST, None, None); save(cv, 'sv-quote-all', h)
    cv, h = quote(QTY, PART, '分摊成本', SHARE, REST, None); save(cv, 'sv-quote-part', h)
    cv, h = quote(QTY - PART, QTY - PART, '本批成本', REST, None, '卖出%d U 工程配件 · ____ CR' % PART); save(cv, 'sv-quote-rest', h)
    # ================================================================ sv-sold-part: 远望站 receipt after 4 U (right panel of the 启明港 partial receipt)
    cv = Canvas(rs, s, {}); A = cv.A; A[RP[1]:RP[3], RP[0]:RP[2]] = ps[RP[1]:RP[3], RP[0]:RP[2]]; mid(A, F['a_sel'], F['s_bal'], QTY - PART)
    erase(A, (TP[0] - 2, TP[1] - 2, TP[2] + 2, TP[3] + 2)); right_blank(A, F['p_v实收']); right_val(A, F['p_v持货'], '%d U' % (QTY - PART))
    right_val(A, F['p_v剩余'], '%d CR' % REST); centred(A, F['p_qty'], '%d U' % (QTY - PART)); relabel(A, F['p_disc'], '收起比较港口 · %d U' % (QTY - PART))
    for k_, pre in (('p_c01', '约 '), ('p_c02', '约 '), ('p_c11', ''), ('p_c12', ''), ('p_c21', '约 '), ('p_c22', '约 ')): cell(A, F[k_], pre)
    cv.txt.update({'mid': '工程配件 %d U (selected)' % (QTY - PART), 'balance': '余额 ____ CR', 'done': '已成交', '实收': '____ CR', 'held': '持货 %d U' % (QTY - PART),
                   '剩余持货成本': '%d CR' % REST, 'qty': '%d U' % (QTY - PART), 'disc': '收起比较港口 · %d U' % (QTY - PART),
                   'table': '港口 | 报价 / CR | 损益 / CR / 启明港 约 ____ 约 ____ / 远望站 ____ ____ / 麦穗站 约 ____ 约 ____ / 直达估价，运费另计', 'buttons': '卖出 (primary) / 买入', 'notice': ''})
    h = dict(navhot, **goodhot, **tabs); h.update({'qty:-': list(box_in(ps, (1240, 380, 1300, 452))), 'qty:+': list(box_in(ps, (1814, 380, 1876, 452))),
                                                   'trade:disc': list(box_in(ps, (1240, 448, 1876, 506))), 'trade:sell': list(BTOP), 'trade:buy': list(BBOT)})
    save(cv, 'sv-sold-part', h)
    # ================================================================ sold out (rv-sold): after the rest (4 U) or after all at once (8 U)
    for key, q_ in (('sv-sold-all', QTY - PART), ('sv-sold-all8', QTY)):
        cv = Canvas(rs, s, {}); A = cv.A; right_blank(A, F['s_bal']); erase(A, (TS[0] - 2, TS[1] - 2, TS[2] + 2, TS[3] + 2)); right_blank(A, F['s_v实收'])
        centred(A, F['s_qty'], '%d U' % q_)
        cv.txt.update({'mid': '工程配件 0 U (selected)', 'balance': '余额 ____ CR', 'done': '已成交', '实收': '____ CR', 'held': '持货 0 U', 'qty': '%d U' % q_,
                       'buttons': '买入 (primary) / 卖出 (disabled)', 'notice': ''})
        h = dict(navhot, **goodhot, **tabs); h.update({'qty:-': list(box_in(rs, (1240, 326, 1300, 396))), 'qty:+': list(box_in(rs, (1814, 326, 1876, 396))), 'trade:buy': list(BTOP), 'trade:sell': list(BBOT)})
        save(cv, key, h)
    # ================================================================ ledger at 远望站, 历史流水 open (lg-r-hist + the 20-row history panel of hv-history)
    pitch_h = F['h_r1']['oy'] - F['h_r0']['oy']; gap_pa = F['h_a3']['ox'] - (F['h_p3']['ox'] + F['h_p3']['f'].getlength('损益 -254 CR'))
    AR_ = F['h_a0']['ox'] + F['h_a0']['f'].getlength('+910 CR')                                                    # amounts end here (scroll bar on the right)
    OLD = [('BR-003 · 运输', None, '+910 CR'), ('抵达 启明港', None, None), ('BR-003 · 预留委托货', None, None), ('麦穗站 · 卖出 工程配件 3 U', ('损益 -254 CR', 'loss'), '+352 CR'),
           ('抵达 麦穗站', None, None), ('抵达 远望站', None, None), ('启明港 · 卖出 工程配件 1 U', ('损益 -148 CR', 'loss'), '+54 CR'), ('领取工程配件 4 U', ('成本 808 CR', 'cost'), None),
           ('抵达 启明港', None, None), ('抵达 石脊矿港', None, None), ('委托加工 · 矿料 → 工程配件', None, '-80 CR'), ('启明港 · 买入 矿料 4 U', None, '-728 CR'),
           ('BR-002 · 运输', None, '+1827 CR'), ('抵达 启明港', None, None), ('BR-002 · 接单', None, None), ('BR-001 · 运输', None, '+1617 CR'), ('抵达 石脊矿港', None, None),
           ('右推进临修 · 抢修包 1 件', None, '0 CR'), ('启明港 · 抢修包 1 件', None, '-91 CR')]
    COST_R = F['h_c7']['ox'] + F['h_c7']['f'].getlength('成本 808 CR')                                              # a cost note with no cash ends here
    def ledger(new_rows, notice):
        cv = Canvas(lh, s, {}); A = cv.A; A[RP[1]:RP[3], RP[0]:RP[2]] = hh[RP[1]:RP[3], RP[0]:RP[2]]
        right_val(A, F['l_v售货'], FIRST['售货损益']); right_val(A, F['l_v已实现'], FIRST['已实现']); relabel(A, F['l_bill'], '展开BR-003 结算单')
        right_val(A, F['h_v期间'], FIRST['期间净变动']); right_blank(A, F['h_v余额']); note(A, notice)
        X0, X1 = px((1240, 0, 0, 0))[0], px((1853, 0, 0, 0))[0]; Y0 = F['h_r0']['ex'][1] - int(round(3 * s)); Y1 = px((0, 1028, 0, 0))[1]   # up to the scroll bar
        erase_glyphs(A, A.copy(), (X0, Y0, X1, Y1), thr=60)
        rows = (new_rows + OLD)[:20]; shown = []
        for i, (capt, side, amt) in enumerate(rows):
            oy = F['h_r0']['oy'] + i * pitch_h
            if oy + F['h_r0']['f'].getmetrics()[0] > Y1: break
            fc = F['h_r0']; put(A, capt, fc['f'], fc['col'], fc['ox'], oy); fa = F['h_a0']; ff = fa['f']; a2, _ = ff.getmetrics(); xl = AR_
            if amt == '+____ CR':
                xl = AR_ - ff.getlength('+0000 CR'); put(A, '+', ff, fa['col'], xl, oy); blank_line(A, xl + ff.getlength('+'), xl + ff.getlength('+0000'), oy + a2)
                put(A, ' CR', ff, fa['col'], xl + ff.getlength('+0000'), oy)
            elif amt: xl = AR_ - ff.getlength(amt); put(A, amt, ff, fa['col'], xl, oy)
            if side:
                txt, kind = side; fp = F['h_p3'] if kind != 'cost' else F['h_c7']; fpf = fp['f']; xr = xl - gap_pa if amt else COST_R
                if txt == '损益 ____ CR':
                    w = fpf.getlength('损益 -0000 CR'); x_ = xr - w; put(A, '损益 ', fpf, MUTED, x_, oy); bl = x_ + fpf.getlength('损益 ')
                    blank_line(A, bl, bl + fpf.getlength('-0000'), oy + fpf.getmetrics()[0]); put(A, ' CR', fpf, MUTED, bl + fpf.getlength('-0000'), oy)
                else: put(A, txt, fpf, fp['col'], xr - fpf.getlength(txt), oy)
            shown.append(capt + (' | ' + side[0] if side else '') + (' | ' + amt if amt else ''))
        SB = (slice(px((0, 110, 0, 0))[1], px((0, 1010, 0, 0))[1]), slice(px((1854, 0, 0, 0))[0], px((1866, 0, 0, 0))[0])); A[SB] = hh[SB]       # the scroll bar, untouched
        cv.txt.update({'title': '首趟工业运输', 'mid':' / '.join('%s %s' % kv for kv in list(FIRST.items())[:4]), 'bill': '展开BR-003 结算单',
                       'cash': '期间净变动 %s | 当前余额 ____ CR | 当前在船成本 0 CR' % FIRST['期间净变动'], 'history': ' ; '.join(shown), 'notice': notice})
        h = dict(navhot, **tabs); h.update({'ledger:bill': list(box_in(lh, (352, 398, 1200, 456))), 'ledger:hist': list(box_in(hh, (1240, 340, 1866, 400))),
                                            'ledger:profit': list(px((358, 240, 1196, 284)))})
        return cv, h, shown
    SALE = lambda q: ('远望站 · 卖出 工程配件 %d U' % q, ('损益 ____ CR', 'blank'), '+____ CR')
    TRIP = [('抵达 远望站', None, None), ('启明港 · 买入 工程配件 %d U' % QTY, None, '-%d CR' % COST)]
    cv, h, shown = ledger([SALE(QTY - PART), SALE(PART)] + TRIP, '卖出%d U 工程配件 · ____ CR' % (QTY - PART)); save(cv, 'sv-ledger', h); n_two = len(shown)
    cv, h, shown = ledger([SALE(QTY)] + TRIP, '卖出%d U 工程配件 · ____ CR' % QTY); save(cv, 'sv-ledger8', h); n_one = len(shown)
    for key in ('sv-ledger', 'sv-ledger8'):                                                                      # no old glyph left beside the scroll bar
        col_ = IM[key][F['h_r0']['ex'][1]:px((0, 1020, 0, 0))[1], int(COST_R) + 2:px((1853, 0, 0, 0))[0]].mean(axis=2)
        run['%s %s: the strip left of the scroll bar is clean (%d bright px)' % (r, key, int((col_ > 60).sum()))] = int((col_ > 60).sum()) == 0
        sb = float(np.abs(IM[key][px((0, 130, 0, 0))[1]:px((0, 990, 0, 0))[1], px((1854, 0, 0, 0))[0]:px((1866, 0, 0, 0))[0]] - hh[px((0, 130, 0, 0))[1]:px((0, 990, 0, 0))[1], px((1854, 0, 0, 0))[0]:px((1866, 0, 0, 0))[0]]).max())
        run['%s %s: the scroll bar is the native one (max |d| %.0f)' % (r, key, sb)] = sb == 0
    run['%s: the open history shows the same number of rows as the native panel (%d / %d)' % (r, n_two, n_one)] = n_two == n_one == 19
    # ---- checks
    for key in ('sv-quote-all', 'sv-quote-part', 'sv-quote-rest', 'sv-arrive', 'sv-sold-part', 'sv-sold-all', 'sv-sold-all8'):
        A_ = IM[key]; top = amber(A_[BTOP[1] + 4:BTOP[3] - 4, BTOP[0] + 4:BTOP[2] - 4]).mean(); bot = amber(A_[BBOT[1] + 2:BBOT[3] - 2, BBOT[0] + 2:BBOT[2] - 2]).mean()
        run['%s %s: one primary on the top action row (%.2f / %.2f amber)' % (r, key, top, bot)] = top > 0.6 and bot < 0.01
    for key, tb_ in (('sv-sold-part', TP), ('sv-sold-all', TS), ('sv-sold-all8', TS)):
        lit = int(((IM[key][..., 1] > IM[key][..., 0] + 25) & (IM[key][..., 1] > 55))[tb_[1]:tb_[3], tb_[0]:tb_[2]].sum())
        run['%s %s: the save cue box next to 已成交 is gone (%d teal px)' % (r, key, lit)] = lit == 0
    for key in ('sv-quote-all', 'sv-quote-rest'):
        y0 = F['q_l亏损']['ex'][1] - int(round(4 * s)); seam = float(np.abs(IM[key][y0, px((1236, 0, 0, 0))[0]:px((1881, 0, 0, 0))[0]] - IM[key][y0 - 1, px((1236, 0, 0, 0))[0]:px((1881, 0, 0, 0))[0]]).mean())
        run['%s %s: the clean column joins the quote (row step %.2f)' % (r, key, seam)] = seam < 3.0
        lit = int((IM[key][F['q_foot']['ex'][3] - D_ + int(round(4 * s)):BTOP[1] - int(round(8 * s)), px((1240, 0, 0, 0))[0]:px((1880, 0, 0, 0))[0]].mean(axis=2) > 90).sum())
        run['%s %s: nothing under the moved table (%d bright px)' % (r, key, lit)] = lit == 0
    OUT['hot'][r] = hot
    OUT['fits'][r] = {k: {'face': v['face'], 'px': v['px'], 'ox': int(v['ox']), 'oy': int(v['oy']), 'res': round(v['res'], 2), 'text': v['text']} for k, v in F.items()}
KEYS = ('sv-arrive', 'sv-quote-all', 'sv-quote-part', 'sv-sold-part', 'sv-quote-rest', 'sv-sold-all', 'sv-sold-all8', 'sv-ledger', 'sv-ledger8')
for key in KEYS:
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
T = {k: OUT['images']['%s-1080.png' % k]['texts'] for k in KEYS}
run['quotes: 8 U 本批成本 597; 4 U 分摊成本 298 + 剩余持货成本 299; the rest 4 U 本批成本 299; 应收 blank'] = (T['sv-quote-all']['本批成本'] == '597 CR' and T['sv-quote-part']['分摊成本'] == '298 CR'
    and T['sv-quote-part']['剩余持货成本'] == '299 CR' and T['sv-quote-rest']['本批成本'] == '299 CR' and all(T[k]['应收'] == '____ CR' for k in ('sv-quote-all', 'sv-quote-part', 'sv-quote-rest')))
run['receipts: 4 U left with 剩余持货成本 299; sold out keeps the sold quantity (4 / 8 U); 实收 blank'] = (T['sv-sold-part']['held'] == '持货 4 U' and T['sv-sold-part']['剩余持货成本'] == '299 CR'
    and T['sv-sold-all']['qty'] == '4 U' and T['sv-sold-all8']['qty'] == '8 U' and all(T[k]['实收'] == '____ CR' for k in ('sv-sold-part', 'sv-sold-all', 'sv-sold-all8')))
run['ledger: 首趟工业运输 3444 / -402 / 91 / 2951, 期间净变动 2951, balance blank; this trip on top of the history'] = (T['sv-ledger']['history'].startswith('远望站 · 卖出 工程配件 4 U')
    and '启明港 · 买入 工程配件 8 U | -597 CR' in T['sv-ledger']['history'] and T['sv-ledger8']['history'].startswith('远望站 · 卖出 工程配件 8 U') and '当前余额 ____ CR' in T['sv-ledger']['cash'])
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '设定', '未实测', '实测']
run['player images carry no annotation words'] = not any(w_ in t_ for v_ in OUT['images'].values() for t_ in v_['texts'].values() for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'sale-trip.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else (o.tolist() if hasattr(o, 'tolist') else str(o)))
json.dump(res, open(os.path.join(W, 'sv-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('SV checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
