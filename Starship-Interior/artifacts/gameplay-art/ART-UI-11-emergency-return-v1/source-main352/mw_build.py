# ART-UI-11 MAIN352 · 远望取消出售 → 带 3 U 去麦穗站 → 到港再决定 (Claude, 2026-11-04)
# MAIN352 (ArtRequests 21:19, ART-UI-11-relay-main352-review.json): Codex shot the 远望站 cockpit F2 pages of this save natively at 720p and 1080p
# (Automation/Evidence/Relay352/shipping/<tier>/rv-arrive / rv-quote / rv-sold, same states as staging-main350's composites, with the estimates
# from 远望站 filled: 启明港 约 156 (-450), 麦穗站 约 352 (-254); local 264 (-342); cancel keeps 3 U / 606 / 3609; sold 264, 3873).
#   1) Those six captures replace the staging-main350 composites as they are (checked against the receipt SHA, not redrawn).
#   2) 麦穗站 has no capture at all, and nothing at 麦穗 is measured (review: untested). Its frames are the native 远望站 captures of the same state
#      with only what differs at 麦穗站 re-lettered:
#        left header 远望站 -> 麦穗站 (麦穗站 has no yard and no factory: the same 6 pages, Workbench298.inl:922-926, Catalog.cpp:14)
#        the cockpit destination display behind the mid panel (Instrument225.h:147-149: Destination + 下一程; DestinationType 空间站 stays):
#          远望站 -> 麦穗站, fitted on the capture (face, px, pen, colour) and checked by redrawing 远望站 first
#        mw-arrive (idle = on arrival and after 取消报价): 报价 / CR table 启明港 约 __, 远望站 约 __ (now an estimate), 麦穗站 __ (local quote, no 约);
#          footer 「成本 606 CR · …」 unchanged; balance 3609 (cancel kept it, travel changes no credits); notice 「已停靠」 as captured
#        mw-quote: 应收 __, 本批成本 606, 亏损 __ (label from the departure estimate 352 < 606), 预估 table 启明港 约 __, 远望站 约 __; balance 3609
#        mw-sold: 实收 __, 持货 0 U, balance __ (sale not measured); 买入 primary / 卖出 disabled as captured
# Kit: yr_build.py + ps1_build.py helpers as frozen; every re-lettered string is placed with the offset the kit measures on the capture itself.
# Usage: python mw_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
K11 = sys.argv[3]
sys.path.insert(0, HERE)
from fitkit import fit, put, erase_glyphs, render
FN = {'Barlow': BARLOW, **{w_: HOS % w_ for w_ in ('Medium', 'Regular', 'Bold')}}
GOODS = [('parts', '工程配件'), ('water', '净水'), ('food', '食品'), ('medicine', '药品'), ('ore', '矿料')]
DISC_EDGE = (64, 88, 94); YC = 176; BL = '{blank} CR'
_p1 = open(os.path.join(HERE, 'ps1_build.py'), encoding='utf-8').read()
exec(_p1[_p1.index('\ndef stack_at'):_p1.index('\nfor d_ in (')])                                    # helpers as frozen in staging-main349r1
def shift(d, label, value): return ((d[label][1] + d[label][3]) / 2.0 / s, d[value][2] / s)
EVR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Relay352', 'shipping')
TREF = {'1080': os.path.join(EV, '20261103-012618-playable273-workbench1080-a31c9fda', 'c2-trade.png'), '720': os.path.join(EV, '20261103-012916-playable273-workbench720-5a62b091', 'c2-trade.png')}
REVP = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-relay-main352-review.json'); REV = json.load(open(REVP, encoding='utf-8'))
MK = {m_['port']: m_ for m_ in REV['markets']}; CAN, SOLD = REV['cancel'], REV['sold']; COST = REV['inventoryCost']; Q3 = REV['quantity']
M = {'relay': {'local': (MK['relay']['total'], MK['relay']['profit']), 'haven': (MK['haven']['total'], MK['haven']['profit']), 'meadow': (MK['meadow']['total'], MK['meadow']['profit'])},
     'cancel': CAN, 'sold': SOLD, 'cost': COST, 'qty': Q3, 'cycle': REV['cycle'], 'meadowArrival': {'quote': None, 'received': None, 'balanceBefore': CAN['balance'], 'balanceAfter': None}}
CRs = lambda v: '%d CR' % v
T_ = None


def cys(items, y, s):
    """the kit's row centres for stack_at items (same arithmetic, nothing drawn)"""
    out = {}
    for it in items:
        if it[0] == 'line': f = font(style(it[2]), it[2], s); h = line_h(f) / s; out[it[1]] = y + 4 + h / 2; y += h + 8
        else:
            fl = font('Medium', 18, s); fv = font('Barlow', 26, s) if it[3] else font('Medium', 22, s); h = max(line_h(fl), line_h(fv)) / s; out[it[1]] = y + 7 + h / 2; y += h + 14
    return out, y


def erase_tag(cv, cap, probe, d, tag, ebx, pad=6, thr=90):
    X0, Y0, X1, Y1 = probe.ink[tag]; dd = d[tag]; box = (X0 + dd[0] - pad, Y0 + dd[1] - pad, X1 + dd[2] + pad + 1, Y1 + dd[3] + pad + 1)
    ebx += erase_glyphs(cv.A, cap, box, thr=thr); left_ = int((cv.A[box[1]:box[3], box[0]:box[2]].mean(axis=2) > thr).sum()); return box, left_


def draw_cell(cv, txt, ox, oy, f, tag):
    """a table cell as table() draws it, at a given pen origin (px)"""
    if '{blank}' in txt:
        head = txt.split('{blank}')[0]; x = ox
        if head: put(cv.A, head, f, C['Text'], ox, oy); x = ox + int(round(f.getlength(head)))
        bb, _ = render('000', f); a_, _ = f.getmetrics(); base = oy + a_
        cv.A[int(base - 1):int(base + 1), int(x):int(x + bb[2] - bb[0] + 4)] = np.array(C['Muted'], float)
        cv.ink[tag] = (int(ox), int(oy), int(x + bb[2] - bb[0] + 4), int(base + 1)); cv.txt[tag] = txt.replace('{blank}', '____')
    else:
        cv.ink[tag] = put(cv.A, txt, f, C['Text'], ox, oy); cv.txt[tag] = txt


def erase_mask(F, X0, Y0, m):
    """per-column interpolation over a given mask (as fitkit.erase_glyphs, mask supplied)"""
    sub = F[Y0:Y0 + m.shape[0], X0:X0 + m.shape[1]]
    for x in range(m.shape[1]):
        col = m[:, x]; y = 0
        while y < len(col):
            if not col[y]: y += 1; continue
            y0 = y
            while y < len(col) and col[y]: y += 1
            a = sub[y0 - 1, x].copy() if y0 > 0 else sub[y, x].copy(); b = sub[y, x].copy() if y < len(col) else a
            t = ((np.arange(y0, y) - (y0 - 1)) / (y - y0 + 1))[:, None]; sub[y0:y, x] = a[None] * (1 - t) + b[None] * t


def sign_cov(text, f, sy, ox, oyp, shape):
    """coverage of text in a box: rendered with pen origin (ox, oyp) in box px, stretched vertically by sy about the pen line"""
    bb, al = render(text, f); h, w = al.shape; hs = max(1, int(round(h * sy)))
    als = np.asarray(Image.fromarray((al * 255).astype(np.uint8)).resize((w, hs), Image.BILINEAR), float) / 255.0
    x0_, y0_ = int(round(ox)) - 20, int(round(oyp - 20 * sy)); cov = np.zeros(shape)
    xa, ya = max(0, x0_), max(0, y0_); xb, yb = min(shape[1], x0_ + w), min(shape[0], y0_ + hs)
    if xb > xa and yb > ya: cov[ya:yb, xa:xb] = als[ya - y0_:yb - y0_, xa - x0_:xb - x0_]
    return cov


def sign_fit(A, s, win, text):
    """the dim cockpit destination display: fit face / px / vertical stretch / pen on the capture; return the erased plate and the fit"""
    X0, Y0, X1, Y1 = [int(round(v * s)) for v in win]; reg = A[Y0:Y1, X0:X1].astype(float); Lr = reg.mean(axis=2)
    bgv = float(np.median(Lr)); m = Lr > bgv + 4.0; ys, xs = np.nonzero(m); ib = (xs.min(), ys.min(), xs.max(), ys.max()); best = None
    for face in ('Medium', 'Bold', 'Regular'):
        for px_ in range(int(40 * s), int(90 * s) + 1):
            f = ImageFont.truetype(HOS % face, px_); bb, al = render(text, f)
            if abs((bb[2] - bb[0]) - (ib[2] - ib[0])) > 2: continue
            sy0 = (ib[3] - ib[1] + 1) / float(bb[3] - bb[1] + 1)
            for sy in (sy0 - 0.02, sy0 - 0.01, sy0, sy0 + 0.01, sy0 + 0.02):
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        ox, oyp = ib[0] - bb[0] + dx, ib[1] + dy - sy * bb[1]; cov = sign_cov(text, f, sy, ox, oyp, Lr.shape)
                        iou = float(((cov > 0.5) & m).sum() / max(1, ((cov > 0.5) | m).sum()))
                        if best is None or iou > best['iou']: best = {'iou': iou, 'face': face, 'px': px_, 'f': f, 'sy': sy, 'ox': ox, 'oyp': oyp, 'cov': cov}
    cov = best['cov']; foot = cov > 0.02
    for _ in range(2): e = foot.copy(); e[1:] |= foot[:-1]; e[:-1] |= foot[1:]; e[:, 1:] |= foot[:, :-1]; e[:, :-1] |= foot[:, 1:]; foot = e
    P = A.astype(float).copy(); erase_mask(P, X0, Y0, foot); bgr = P[Y0:Y1, X0:X1]
    full = cov > 0.95; colr = ((reg[full] - bgr[full] * (1 - cov[full][:, None])) / cov[full][:, None]).mean(axis=0)
    redraw = bgr * (1 - cov[..., None]) + colr[None, None] * cov[..., None]; res = float(np.abs(redraw - reg).mean()); resg = float(np.abs(redraw - reg)[foot].mean())
    left_ = int((np.abs(bgr.mean(axis=2) - bgv) > 4.0)[foot].sum())
    best.update({'bg': bgv, 'col': [round(float(v), 1) for v in colr], 'res': res, 'resGlyph': resg, 'leftover': left_, 'box': (X0, Y0, X1, Y1), 'inkBox': [int(v) for v in ib]})
    return P, best


for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'mw_build.py', 'measured': M, 'captures': {}, 'validation': {}, 'images': {}, 'hot': {}, 'sign': {}}
run = {}
for r in ('1080', '720'):
    L = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
    paths = {k: os.path.join(EVR, r, k + '.png') for k in ('rv-arrive', 'rv-quote', 'rv-sold')}
    arr, quo, sol = L(paths['rv-arrive']), L(paths['rv-quote']), L(paths['rv-sold']); TR = L(TREF[r]); s = arr.shape[0] / 1080.0
    want = REV['captures'][r]
    for k, p in paths.items():
        rel = 'Automation/Evidence/Relay352/shipping/%s/%s.png' % (r, k)
        run['%s: %s is the capture of the MAIN352 receipt (SHA %s…)' % (r, k, want[rel][:8])] = sha(p) == want[rel]
        shutil_ = __import__('shutil'); shutil_.copyfile(p, os.path.join(W, 'player', '%s-%s.png' % (k, r)))   # 远望站: the native frames replace the composites
    OUT['captures'][r] = {k: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for k, p in list(paths.items()) + [('c2-trade', TREF[r])]}
    px = lambda b: tuple(int(round(v * s)) for v in b)
    # ---- calibration on the native 远望站 quote (amber primary + 取消报价), table offsets from c2-trade (as before)
    am = amber_mask(quo); yy, _ = np.nonzero(am[int(150 * s):, :int(70 * s)]); yy2, xx2 = np.nonzero(am[int(900 * s):, int(1200 * s):])
    bb_ = (int(1200 * s) + xx2.min(), int(900 * s) + yy2.min(), int(1200 * s) + xx2.max(), int(900 * s) + yy2.max())
    edge = np.abs(quo - np.array(C['ActionEdge'], float)).max(axis=2) < 22; ec = np.nonzero(edge[bb_[3] + 2:int(1047 * s), int(1260 * s):int(1850 * s)].mean(axis=1) > 0.5)[0] + bb_[3] + 2
    ctop, cbot = int(ec.min()), int(ec.max()); bh_ = cbot - ctop + 1
    cal = {'navTop': int(150 * s) + int(yy.min()), 'navH': int(yy.max() - yy.min() + 1), 'buttonH': bh_, 'buttonBottom': cbot + 1, 'dy': calib(quo, s, '交易')}
    calT = dict(cal, dy=calib(TR, s, '交易')); VT = Canvas(TR.copy(), s, calT)
    y = stack_at(VT, 'right', [('line', '工程配件', 30, C['Text'])]); y = qty_row(VT, y, 4, True, False)
    y = stack_at(VT, 'right', [('row', '卖出', '4 U', False, C['Text']), ('row', '应收', '274 CR', True, C['Text']), ('row', '本批成本', '326 CR', True, C['Text']), ('row', '亏损', '-52 CR', True, C['Loss'])], y)
    edT = np.abs(TR - np.array(DISC_EDGE, float)).max(axis=2) < 22; xc = int(round(1700 * s)); rows_ = np.nonzero(edT[int(y * s):int((y + 80) * s), xc])[0] + int(y * s); bt = int(rows_.min()); bbm = int(rows_[rows_ > bt + 10 * s].min())
    od = fit(TR, s, (1256, bt / s + 4, 1500, bbm / s - 4), '收起比较港口 · 4 U', FN, thr=100)
    cd = {'gap': bt / s - y, 'h': (bbm + 1 - bt) / s, 'dx': (od['ox'] + od['bb'][0]) / s - col_x('right')[0], 'dcy': 0.0}
    pr = Canvas(TR.copy(), s, calT); disclosure(pr, 'right', y, '收起比较港口 · 4 U', cd); cd['dx'] -= (pr.ink['right:disc:收起比较港口 · 4 U'][0] - od['ink'][0]) / s
    cd['dcy'] = (od['ink'][1] - pr.ink['right:disc:收起比较港口 · 4 U'][1]) / s
    fits = {k_: fit(TR, s, w_, t_, FN, thr=100) for k_, (w_, t_) in {'h0': ((1244, 515, 1330, 550), '港口'), 'r0': ((1244, 553, 1330, 588), '远望站'), 'r1': ((1244, 590, 1330, 625), '麦穗站'),
                                                                   'h1': ((1430, 515, 1560, 550), '应收 / CR'), 'h2': ((1658, 515, 1790, 550), '损益 / CR'), 'foot': ((1244, 625, 1600, 660), '成本 326 CR · 直达估价，运费另计')}.items()}
    tg = {'font': fits['h0']['f'], 'ffont': fits['foot']['f'], 'cols': [fits['h0']['ox'], fits['h1']['ox'], fits['h2']['ox']], 'row0': fits['h0']['oy'] - (bbm + 1),
          'pitch': fits['r0']['oy'] - fits['h0']['oy'], 'footGap': fits['foot']['oy'] - fits['r1']['oy'] - (fits['r1']['oy'] - fits['r0']['oy'])}
    yt = stack_at(Canvas(quo.copy(), s, cal), 'right', [('line', '工程配件', 30, C['Text'])]); T_ = C['Text']
    h_, l_, m_ = M['relay']['haven'], M['relay']['local'], M['relay']['meadow']
    # ---- kit probes on the three native captures (positions of every string; nothing of them is shipped)
    A_ROWS = [('row', '持货', '%d U' % Q3, False, T_)]
    PA = Canvas(arr.copy(), s, cal); yA = stack_at(PA, 'right', A_ROWS, yt); yA = qty_row(PA, yA, Q3, True, True); ybA = disclosure(PA, 'right', yA, '收起比较港口 · %d U' % Q3, cd)
    table(PA, ybA, [('港口', '报价 / CR', '损益 / CR'), ('启明港', '约 %d' % h_[0], '约 %+d' % h_[1]), ('远望站', '%d' % l_[0], '%+d' % l_[1]), ('麦穗站', '约 %d' % m_[0], '约 %+d' % m_[1])],
          '成本 %d CR · 直达估价，运费另计' % COST, tg); actions(PA, 'right', [('卖出', 'primary'), ('买入', 'action')])
    stack_at(PA, 'left', [('line', '远望站', 28, T_)])
    dA = compare(PA, arr, [t_ for t_ in PA.ink if not t_.startswith('qty:') or t_ == 'qty:amount'])
    Q_ROWS = [('row', '卖出', '%d U' % Q3, False, T_), ('row', '应收', CRs(l_[0]), True, T_), ('row', '本批成本', CRs(COST), True, T_), ('row', '亏损', CRs(l_[1]), True, C['Loss'])]
    PQ = Canvas(quo.copy(), s, cal); yQ0 = qty_row(PQ, yt, Q3, True, False); yQ = stack_at(PQ, 'right', Q_ROWS, yQ0); ybQ = disclosure(PQ, 'right', yQ, '收起比较港口 · %d U' % Q3, cd)
    table(PQ, ybQ, [('港口', '预估 / CR', '损益 / CR'), ('启明港', '约 %d' % h_[0], '约 %+d' % h_[1]), ('麦穗站', '约 %d' % m_[0], '约 %+d' % m_[1])], '直达估价，运费另计', tg)
    actions(PQ, 'right', [('确认卖出 %d U' % Q3, 'primary'), ('取消报价', 'action')]); stack_at(PQ, 'left', [('line', '远望站', 28, T_)])
    dQ = compare(PQ, quo, [t_ for t_ in PQ.ink if not t_.startswith('qty:') or t_ == 'qty:amount'])
    S_ROWS = [('line', '已成交', 24, T_), ('row', '实收', CRs(SOLD['received']), True, C['Good']), ('row', '持货', '0 U', False, T_)]
    PS = Canvas(sol.copy(), s, cal); yS = stack_at(PS, 'right', S_ROWS, yt); qty_row(PS, yS, Q3, True, True); actions(PS, 'right', [('买入', 'primary'), ('卖出', 'disabled')])
    stack_at(PS, 'left', [('line', '远望站', 28, T_)])
    dS = compare(PS, sol, [t_ for t_ in PS.ink if (not t_.startswith('qty:') or t_ == 'qty:amount') and t_ != 'btn:卖出'])
    x0d, y0d, x1d, y1d = PS.ink['btn:卖出']; wd = sol[y0d - 3:y1d + 4, x0d - 3:x1d + 4].mean(axis=2) > 40; yd, xd = np.nonzero(wd)     # disabled ink is dimmer in the game (<= 59)
    dS['btn:卖出'] = [int(x0d - 3 + xd.min() - x0d), int(y0d - 3 + yd.min() - y0d), int(x0d - 3 + xd.max() - x1d), int(y0d - 3 + yd.max() - y1d)] if len(yd) else None
    lim = 2 if r == '1080' else 3
    for nm_, dd_ in (('rv-arrive (idle, 报价 table)', dA), ('rv-quote (quote, 预估 table)', dQ), ('rv-sold (receipt, sold out)', dS)):
        run['%s: the kit lands on every string of the native %s within %d px (worst %d)' % (r, nm_, lim, worst(dd_))] = all(dd_.values()) and worst(dd_) <= lim
    mA, mS = mid_probe(arr, s, cal, Q3, CAN['balance']), mid_probe(sol, s, cal, 0, SOLD['balance'])
    dMa = compare(mA, arr, [t_ for t_ in mA.ink if t_.startswith('mid:') or t_.startswith('list:')]); dMs = compare(mS, sol, [t_ for t_ in mS.ink if t_.startswith('mid:') or t_.startswith('list:')])
    run['%s: the kit places the native trade list and balance within 3 px (worst %d / %d)' % (r, worst(dMa), worst(dMs))] = all(dMa.values()) and all(dMs.values()) and max(worst(dMa), worst(dMs)) <= 3
    # ---- the cockpit destination display: 远望站 fitted, erased, redrawn as a check, then 麦穗站
    SW = (975, 815, 1195, 895)
    SP = {}
    for nm_, cap_ in (('arr', arr), ('quo', quo), ('sol', sol)):
        Pn, sf = sign_fit(cap_, s, SW, '远望站'); SP[nm_] = (Pn, sf)
        run['%s-%s: cockpit display 「远望站」 fitted (%s %d px, IoU %.2f), redrawn within %.2f levels (glyph mean %.2f), nothing left after erasing (%d px)' % (
            r, nm_, sf['face'], sf['px'], sf['iou'], sf['res'], sf['resGlyph'], sf['leftover'])] = sf['iou'] > (0.8 if r == '1080' else 0.75) and sf['res'] < 1.0 and sf['resGlyph'] < 3.0 and sf['leftover'] < 6 * s * s
    OUT['sign'][r] = {k: {kk: vv for kk, vv in v[1].items() if kk not in ('f', 'cov')} for k, v in SP.items()}
    # ---- frames
    FR = {
        'mw-arrive': {'base': ('arr', arr), 'probe': (PA, dA), 'mid': (mA, dMa),
                      'cells': {(1, 1): '约 {blank}', (1, 2): '约 {blank}', (2, 1): '约 {blank}', (2, 2): '约 {blank}', (3, 1): '{blank}', (3, 2): '{blank}'}, 'rowsTop': ybA, 'values': {}},
        'mw-quote': {'base': ('quo', quo), 'probe': (PQ, dQ), 'mid': (mA, dMa),
                     'cells': {(1, 1): '约 {blank}', (1, 2): '约 {blank}', (2, 0): '远望站', (2, 1): '约 {blank}', (2, 2): '约 {blank}'}, 'rowsTop': ybQ,
                     'values': {'应收': (BL, T_, Q_ROWS, yQ0), '亏损': (BL, C['Loss'], Q_ROWS, yQ0)}},
        'mw-sold': {'base': ('sol', sol), 'probe': (PS, dS), 'mid': (mS, dMs), 'cells': {}, 'rowsTop': None,
                    'values': {'实收': (BL, C['Good'], S_ROWS, yt)}, 'balance': BL},
    }
    for key, st in FR.items():
        bn, base = st['base']; probe, d = st['probe']; Pn, sf = SP[bn]
        cv = Canvas(Pn.copy(), s, cal); ebx = []; X0s, Y0s, X1s, Y1s = sf['box']
        cov2 = sign_cov('麦穗站', sf['f'], sf['sy'], sf['ox'], sf['oyp'], (Y1s - Y0s, X1s - X0s)); col = np.array(sf['col'])
        sub = cv.A[Y0s:Y1s, X0s:X1s]; cv.A[Y0s:Y1s, X0s:X1s] = sub * (1 - cov2[..., None]) + col[None, None] * cov2[..., None]
        run['%s-%s: 麦穗站 stays inside the display box' % (key, r)] = cov2[:, :2].max() < 0.05 and cov2[:, -2:].max() < 0.05 and cov2[:2].max() < 0.05 and cov2[-2:].max() < 0.05
        cv.boxes.append((X0s, Y0s, X1s, Y1s)); cv.txt['cockpit:destination'] = '麦穗站'
        bx, lf = erase_tag(cv, base, probe, d, 'left:远望站', ebx); run['%s-%s: left header 远望站 erased (%d px left)' % (key, r, lf)] = lf == 0
        dd = d['left:远望站']; hh = line_h(font('Bold', 28, s)) / s; cyh = TOP + PAD + cal['dy'] / s + 4 + hh / 2
        cv.text('麦穗站', 'Bold', 28, T_, col_x('left')[0] + dd[0] / s, cyh + (dd[1] + dd[3]) / 2.0 / s, tag='left:麦穗站')
        for (k, j), txt in st['cells'].items():                                                   # table cells at the captured pen positions
            tag = 'tbl:%d:%d' % (k, j); bx, lf = erase_tag(cv, base, probe, d, tag, ebx, pad=4); run['%s-%s: %s erased (%d px left)' % (key, r, tag, lf)] = lf == 0
            dd = d[tag]; f = tg['font']; oy = st['rowsTop'] * s + tg['row0'] + k * tg['pitch']
            draw_cell(cv, txt, tg['cols'][j] + dd[0], int(round(oy + (dd[1] + dd[3]) / 2.0)), f, tag)
        for lab, (val, colr, items, y0) in st['values'].items():                                 # right-aligned values at the captured line
            tag = 'right:%s=' % lab; bx, lf = erase_tag(cv, base, probe, d, tag, ebx); run['%s-%s: %s erased (%d px left)' % (key, r, tag, lf)] = lf == 0
            cy, _ = cys(items, y0, s); dl = d['right:' + lab]; value_cell(cv, val, True, colr, col_x('right')[1] + d[tag][2] / s, cy[lab] + (dl[1] + dl[3]) / 2.0 / s, tag)
        if st.get('balance'):
            mp, dm = st['mid']; bx, lf = erase_tag(cv, base, mp, dm, 'mid:余额=', ebx); run['%s-%s: balance erased (%d px left)' % (key, r, lf)] = lf == 0
            dyb, dxb = shift(dm, 'mid:余额', 'mid:余额='); value_cell(cv, st['balance'], True, T_, col_x('mid')[1] + dxb, balance_cy(s) + dyb, 'mid:余额=')
        name = '%s-%s.png' % (key, r); dst = os.path.join(W, 'player', name); cv.save(dst)
        img = np.asarray(Image.open(dst).convert('RGB')).astype(int); changed = np.abs(img - base.astype(int)).max(axis=2) > 0; allowed = np.zeros(changed.shape, bool)
        for X0b, Y0b, X1b, Y1b in ebx + cv.boxes: allowed[Y0b:Y1b, X0b:X1b] = True
        for tb, (X0b, Y0b, X1b, Y1b) in cv.ink.items(): allowed[Y0b - 3:Y1b + 4, X0b - 3:X1b + 4] = True
        run['%s: only the re-lettered strings and the cockpit display differ from the native 远望站 capture (%d other px)' % (name, int((changed & ~allowed).sum()))] = int((changed & ~allowed).sum()) == 0
        texts = dict(cv.txt)
        redone = {'left:远望站'} | {'tbl:%d:%d' % kj for kj in st['cells']} | {'right:%s=' % lab for lab in st['values']} | ({'mid:余额='} if st.get('balance') else set())
        for tg_, txt in list(probe.txt.items()) + [(t2, x2) for t2, x2 in st['mid'][0].txt.items() if t2.startswith('mid:') or t2.startswith('list:')]:
            if tg_ in redone or tg_ in texts or (tg_.startswith('qty:') and tg_ != 'qty:amount') or tg_.startswith('left:'): continue
            texts[tg_] = txt                                                                      # the strings the frame keeps from the capture
        OUT['images'][name] = {'base': OUT['captures'][r][{'arr': 'rv-arrive', 'quo': 'rv-quote', 'sol': 'rv-sold'}[bn]], 'texts': texts, 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}}
        hot = {}
        for nm2, cvp in (('probe', probe),):
            hot.update(cvp.buttons)
        bh = cal['navH'] / s; x0n, x1n = col_x('left')
        for k_i, cap in enumerate(['交易    1', '委托    2', '升级    3', '船员    4', '账本    5', '补给    6']):
            yt_ = cal['navTop'] / s + k_i * (bh + 6); hot['nav:' + cap.split()[0]] = [int(round((x0n - 1) * s)), int(round(yt_ * s)), int(round((x1n + 1) * s)), int(round((yt_ + bh) * s))]
        tb_ = base[int(24 * s):int(72 * s), int(36 * s):int(158 * s)].mean(axis=2) > 120; ty, tx = np.nonzero(tb_)
        hot['tab:航行'] = [int(36 * s) + int(tx.min()) - int(10 * s), int(24 * s), int(36 * s) + int(tx.max()) + int(10 * s), int(71 * s)]
        OUT['hot'].setdefault(r, {})[key] = hot
    for k, (cvp, bn) in {'rv-arrive': (PA, 'arr'), 'rv-quote': (PQ, 'quo'), 'rv-sold': (PS, 'sol')}.items():   # hot areas of the native 远望站 frames
        hot = dict(cvp.buttons); bh = cal['navH'] / s; x0n, x1n = col_x('left')
        for k_i, cap in enumerate(['交易    1', '委托    2', '升级    3', '船员    4', '账本    5', '补给    6']):
            yt_ = cal['navTop'] / s + k_i * (bh + 6); hot['nav:' + cap.split()[0]] = [int(round((x0n - 1) * s)), int(round(yt_ * s)), int(round((x1n + 1) * s)), int(round((yt_ + bh) * s))]
        hot['tab:航行'] = OUT['hot'][r]['mw-arrive']['tab:航行']; OUT['hot'][r][k] = hot
    OUT['validation'][r] = {'cal': cal, 'arrive': dA, 'quote': dQ, 'sold': dS, 'midArrive': dMa, 'midSold': dMs}
for key in ('mw-arrive', 'mw-quote', 'mw-sold'):
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
a1, q1, z1 = (OUT['images']['%s-1080.png' % k]['texts'] for k in ('mw-arrive', 'mw-quote', 'mw-sold'))
run['mw-arrive: 麦穗站, 报价 table 启明港 约 __, 远望站 约 __, 麦穗站 __ (local, no 约), cost 606 only in the footer, balance 3609, list 3 U'] = (
    a1.get('left:麦穗站') == '麦穗站' and a1.get('cockpit:destination') == '麦穗站' and a1.get('tbl:0:1') == '报价 / CR'
    and (a1.get('tbl:1:0'), a1.get('tbl:2:0'), a1.get('tbl:3:0')) == ('启明港', '远望站', '麦穗站') and (a1.get('tbl:1:1'), a1.get('tbl:2:1'), a1.get('tbl:3:1')) == ('约 ____', '约 ____', '____')
    and a1.get('tbl:foot') == '成本 606 CR · 直达估价，运费另计' and sum('606' in t_ for t_ in a1.values()) == 1 and a1.get('mid:余额=') == '3609 CR' and a1.get('list:parts=') == '3 U')
run['mw-quote: 卖出 3 U, 应收 / 亏损 blank, 本批成本 606 once, 预估 table 启明港 / 远望站 (麦穗站 left out), balance 3609'] = (
    q1.get('right:卖出=') == '3 U' == q1.get('qty:amount') and q1.get('right:应收=') is None and 'right:应收=tail' in q1 and 'right:亏损=tail' in q1
    and q1.get('right:本批成本=') == '606 CR' and sum('606' in t_ for t_ in q1.values()) == 1 and (q1.get('tbl:1:0'), q1.get('tbl:2:0')) == ('启明港', '远望站')
    and q1.get('tbl:0:1') == '预估 / CR' and q1.get('mid:余额=') == '3609 CR')
run['mw-sold: 已成交, 实收 blank, 持货 0 U, balance blank, list 0 U'] = (
    'right:实收=tail' in z1 and z1.get('right:持货=') == '0 U' and 'mid:余额=tail' in z1 and z1.get('list:parts=') == '0 U' and z1.get('right:已成交') == '已成交')
run['measured (MAIN352): 远望站 cycle 7, local 264 (-342), estimates 启明 156 (-450) / 麦穗 352 (-254) against 606; cancel 3 U / 606 / 3609; sold 264 -> 3873'] = (
    M['relay']['local'] == (264, -342) and M['relay']['haven'] == (156, -450) and M['relay']['meadow'] == (352, -254) and COST == 606 and Q3 == 3
    and CAN['balance'] == 3609 and CAN['units'] == 3 and CAN['inventoryCost'] == 606 and SOLD['received'] == 264 and SOLD['balance'] == 3873 == CAN['balance'] + SOLD['received'])
TX = [t_ for k_, v_ in OUT['images'].items() for t_ in v_['texts'].values()]
run['no 麦穗站 frame shows a 远望站 number (264 / 156 / 352 / 342 / 450 / 254 / 3873) or a measured-looking 麦穗站 price'] = not any(n_ in t_ for t_ in TX for n_ in ('264', '156', '352', '342', '450', '254', '3873'))
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '设定', '未实测', '实测']
run['player images carry no annotation words'] = not any(w_ in t_ for t_ in TX for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'meadow-arrival.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
json.dump(res, open(os.path.join(W, 'mw-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('MW checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
for r in ('1080', '720'):
    v_ = OUT['validation'][r]; print(r, {nm: {k: d for k, d in v_[nm].items() if d and max(map(abs, d)) > 1} for nm in ('arrive', 'quote', 'sold', 'midArrive', 'midSold')})
    print(r, 'sign', {k: (v['face'], v['px'], round(v['sy'], 3), round(v['iou'], 3), round(v['res'], 2), round(v['resGlyph'], 2), v['col'], v['leftover']) for k, v in OUT['sign'][r].items()})
