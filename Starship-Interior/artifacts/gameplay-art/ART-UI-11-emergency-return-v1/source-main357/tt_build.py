# ART-UI-11 MAIN357 · 启明港自营采购 → 装货 → 选择出售地 → 启航 (Claude, 2026-11-05). Unannotated, 720p / 1080p.
# Installed behaviour (read only):
#   WayfarerGameplay.cpp:94 Trade -> Session.Trade then Cargo.Enqueue: the cart loads the bought units right away (Cargo.Busy).
#   WayfarerWorkbench298.inl Trade298 receipt (:374-387): 已成交 / 实付 (Good) / 持货 / quantity row / actions / PartsOutlets when parts are held.
#     While the cart works, QuantityRow - + are disabled and BenchAction (:136-141) turns both 买入 and 卖出 into explain buttons whose press
#     shows 「装卸进行中，请等待搬运完成。」 (bench toast, :973-975, bottom 146).
#   PartsOutlets (WayfarerClientHUD.cpp:596-618): 「展开 / 收起比较港口 · N U」; table 港口 | 报价 / CR | 损益 / CR (no quote open), rows only for
#     ports that buy parts (here, as on the native 启明港 receipt: 启明港, 远望站 约, 麦穗站 约); footer 「成本 N CR · 直达估价，运费另计」.
#   F2 has no 启航 (C only on F1 / F3, :254). F1 docked plate (:883-927): 停靠 / 目的地 / 货舱 (on board, WFView::CargoOnboard) and
#     「启航   C」 (primary when DockReady) or 「待启航   C」 (explain; press -> DepartureCause 「还要装 N U。」).
#   After the settlement the free-flight destination is Other(haven) = 远望站 (WFEconomy.cpp:108; native Orders356 unload-complete:
#     navigationDestination relay, instrument0 「已停靠 — 远望站」). Another port is chosen in 航线与船务 -> 航行 (port:<id>, ChooseDestination,
#     disabled while the cart works); no native capture of that panel -> text card.
# Values: hold 8 U 工程配件 (MAIN356 r1 quantity, one bay), capacity 24 U, prices unmeasured (实付, 余额 after the buy, the comparison table, 成本).
# Plates:
#   F2: the native 启明港 parts receipt parts-sold (partial<tier>, destination 远望站 as after a settlement); the clean right column below
#       持货 from parts-ready of the same run; disabled - / + from parts-sell / parts-remainder; collapsed disclosure from parts-sell; explain
#       buttons from the 启明港 unloading capture (as MAIN356 r1).
#   F1: the native 启明港 docked helm ore-arrived (ore<tier>): notice band replaced by the 麦穗 F2 band (as MAIN356); display mode chip
#       「已着陆」 -> 「已停靠」 (the current build's station mode, WayfarerFlight.cpp:59) as a rectangle of the native docked-seat capture
#       (approach-yaw-04-docked-seat; at 720p equal to the current build's Orders357 hv-arrive chip); destination 「启明港」 -> the native
#       「远望站」 glyphs of flight274 (luminance matte) or 「麦穗站」 drawn with the display font fitted on the native strings; the plate rebuilt
#       with the 目的地 column and the departure button, its layout checked on the native plate.
# Usage: python tt_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
K11 = sys.argv[3]
sys.path.insert(0, HERE)
from fitkit import fit, put, erase_glyphs, render, erase
FNH = {w_: HOS % w_ for w_ in ('Medium', 'Regular', 'Bold')}; FNB = {'Barlow': BARLOW}
PARTIAL = {'1080': '20261104-200612-playable273-partial1080-a1b3e935', '720': '20261104-200510-playable273-partial720-e9eadd1b'}
ORE = {'1080': '20261104-144359-playable273-ore1080-fd4ded2d', '720': '20261104-144456-playable273-ore720-e03f7cb5'}
APQ = {'1080': '20261102-133547-playable273-yaw1080-91a30c22', '720': '20261102-125825-playable273-yaw720-7f70dcab'}     # docked seat: 已停靠 chip
FLT = {'1080': '20261104-144640-flight274-1080-319107f4', '720': '20261102-175855-flight274-720-745a49b9'}           # display reading 远望站
from PIL import ImageFilter
EVR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence')
EVM = os.path.join(EVR, 'Meadow353', 'shipping')
O357_720 = os.path.join(EVR, 'Orders357', 'shipping-r2', '720', 'meadow_return', 'hv-arrive.png')       # check only, not used in a frame
NATIVE356 = os.path.join(EVR, 'Orders356', 'native', '235050-225808', 'native.json')
R356 = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-haven-main356-review.json')
RV = json.load(open(R356, encoding='utf-8'))['sameSaveValues']; assert RV['creditsAfter'] == 4871
NV = {s_['name']: s_ for s_ in json.load(open(NATIVE356, encoding='utf-8'))['states']}
DEST0 = NV['unload-complete']['navigationDestination']; assert DEST0 == 'relay' and '远望站' in NV['unload-complete']['instrument0'], 'settled destination changed'
QTY, CAPACITY = 8, 24
PORT = {'relay': '远望站', 'meadow': '麦穗站'}
MUTED = np.array(C['Muted'], float)


def amber(A): return (np.abs(A[..., 0] - 255) < 40) & (A[..., 1] > 120) & (A[..., 1] < 200) & (A[..., 2] < 110)
def blank_line(A, x0, x1, base): A[int(base) - 1:int(base) + 1, int(round(x0)):int(round(x1))] = MUTED
def dilate(m, n):
    for _ in range(n):
        e = m.copy(); e[1:] |= m[:-1]; e[:-1] |= m[1:]; e[:, 1:] |= m[:, :-1]; e[:, :-1] |= m[:, 1:]; m = e
    return m
def bbox(m):
    yy, xx = np.nonzero(m); return (int(xx.min()), int(yy.min()), int(xx.max()) + 1, int(yy.max()) + 1)
for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'tt_build.py', 'receipt': {'path': os.path.relpath(R356, ROOT).replace('\\', '/'), 'sha256': sha(R356)},
       'native': {'path': os.path.relpath(NATIVE356, ROOT).replace('\\', '/'), 'sha256': sha(NATIVE356), 'settledDestination': DEST0},
       'quantity': QTY, 'capacity': CAPACITY, 'captures': {}, 'checksOnly': {}, 'fits': {}, 'display': {}, 'plate': {}, 'images': {}, 'hot': {}}
run = {}
for r in ('1080', '720'):
    L = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
    P_ = lambda k: os.path.join(EV, PARTIAL[r], k + '.png')
    CAP = {'parts-sold': P_('parts-sold'), 'parts-ready': P_('parts-ready'), 'parts-sell': P_('parts-sell'), 'parts-remainder': P_('parts-remainder'),
           'ore-arrived': os.path.join(EV, ORE[r], 'ore-arrived.png'), 'ore-unloading': os.path.join(EV, ORE[r], 'ore-unloading.png'),
           'md-quote': os.path.join(EVM, r, 'md-quote.png')}
    ps, pr, pe, pm = L(CAP['parts-sold']), L(CAP['parts-ready']), L(CAP['parts-sell']), L(CAP['parts-remainder'])
    ar, un, md = L(CAP['ore-arrived']), L(CAP['ore-unloading']), L(CAP['md-quote'])
    s = ps.shape[0] / 1080.0; HS, WS = ps.shape[0], ps.shape[1]
    px = lambda b: tuple(int(round(v * s)) for v in b)
    OUT['captures'][r] = {k: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for k, p in CAP.items()}
    F = {}
    def F_(key, img, win, text, faces=FNH, dark=False, thr=100):
        F[key] = fit(img, s, win, text, faces, dark=dark, thr=thr); return F[key]
    # ================================================================ F2: fits on the native 启明港 receipt and its neighbours
    F_('sel_v', ps, (1120, 238, 1200, 280), '3 U', FNB); F_('bal', ps, (1070, 978, 1200, 1022), '3609 CR', FNB)
    F_('g1', ps, (366, 238, 480, 272), '工程配件'); F_('g5', ps, (366, 486, 430, 520), '矿料')
    F_('l实收', ps, (1245, 232, 1300, 268), '实收'); F_('v实收', ps, (1770, 232, 1870, 272), '54 CR', FNB)
    F_('l持货', ps, (1245, 284, 1300, 320), '持货'); F_('v持货', ps, (1800, 284, 1870, 322), '3 U')
    F_('l剩余', ps, (1245, 336, 1400, 374), '剩余持货成本'); F_('v剩余', ps, (1760, 336, 1870, 378), '606 CR', FNB)
    F_('qty', ps, (1500, 394, 1620, 438), '3 U'); F_('disc_o', ps, (1255, 458, 1470, 494), '收起比较港口 · 3 U')
    F_('disc_c', pe, (1255, 522, 1470, 558), '展开比较港口 · 1 U')
    F_('h0', ps, (1244, 512, 1330, 548), '港口'); F_('h1', ps, (1430, 512, 1560, 548), '报价 / CR'); F_('h2', ps, (1658, 512, 1790, 548), '损益 / CR')
    F_('r0', ps, (1244, 548, 1330, 585), '启明港'); F_('r1', ps, (1244, 585, 1330, 622), '远望站'); F_('r2', ps, (1244, 620, 1330, 652), '麦穗站')
    F_('c01', ps, (1430, 548, 1500, 585), '156'); F_('c02', ps, (1658, 548, 1730, 585), '-450'); F_('c11', ps, (1430, 585, 1530, 622), '约 264')
    F_('c12', ps, (1658, 585, 1770, 622), '约 -342'); F_('foot', ps, (1244, 655, 1450, 690), '直达估价，运费另计')
    F_('dis', un, (1255, 925, 1400, 962), '查看新订单', thr=40)                                       # disabled ink is <= 59 levels
    # ================================================================ F1: fits on the native docked helm (plate strings)
    F_('pc1', ar, (720, 944, 782, 976), '停靠'); F_('pv1', ar, (720, 974, 846, 1020), '启明港'); F_('pc2', ar, (856, 944, 914, 976), '货舱')
    F_('pv2', ar, (856, 974, 1022, 1020), '12 / 24 U'); F_('pb', ar, (1048, 948, 1188, 990), '交付并卸货', dark=True)
    worst = max(v['res'] for v in F.values())
    run['%s: %d strings of the native captures fitted (worst residual %.2f)' % (r, len(F), worst)] = worst < 4.5
    # ---- geometry: the receipt's rows, boxes, buttons
    D_ = int(round(F['l剩余']['oy'] - F['l持货']['oy']))
    run['%s: receipt rows evenly pitched (实收-持货 %d, 持货-剩余 %d px)' % (r, F['l持货']['oy'] - F['l实收']['oy'], D_)] = abs((F['l持货']['oy'] - F['l实收']['oy']) - D_) <= 1
    def box_in(img, win, thr=10):
        """a button box inside win: its edge rows / columns are the ones that differ from the panel along most of the window"""
        X0, Y0, X1, Y1 = px(win); Lw = img[Y0:Y1, X0:X1].mean(axis=2); D = np.abs(Lw - np.median(Lw)) > thr
        rows = np.nonzero(D.mean(axis=1) > 0.5)[0]; t, b = int(rows.min()), int(rows.max()); cols = np.nonzero(D[t:b + 1].mean(axis=0) > 0.5)[0]
        return (X0 + int(cols.min()), Y0 + t, X0 + int(cols.max()) + 1, Y0 + b + 1)
    qm, qp = box_in(ps, (1240, 380, 1300, 452)), box_in(ps, (1814, 380, 1876, 452))                     # enabled - / + on the receipt
    dm, dp = box_in(pe, (1240, 176, 1300, 244)), box_in(pm, (1814, 176, 1876, 244))                     # disabled - (parts-sell) / + (parts-remainder)
    run['%s: disabled - / + boxes match the receipt boxes in size (%s %s vs %s %s)' % (r, (dm[2] - dm[0], dm[3] - dm[1]), (dp[2] - dp[0], dp[3] - dp[1]),
        (qm[2] - qm[0], qm[3] - qm[1]), (qp[2] - qp[0], qp[3] - qp[1]))] = (abs((dm[2] - dm[0]) - (qm[2] - qm[0])) <= 1 and abs((dm[3] - dm[1]) - (qm[3] - qm[1])) <= 1
        and abs((dp[2] - dp[0]) - (qp[2] - qp[0])) <= 1 and dm[0] == qm[0] and dp[2] == qp[2])
    do_ = box_in(ps, (1240, 448, 1876, 506)); dc_ = box_in(pe, (1240, 512, 1876, 572))
    run['%s: open / closed disclosure boxes have one size (%s / %s)' % (r, (do_[2] - do_[0], do_[3] - do_[1]), (dc_[2] - dc_[0], dc_[3] - dc_[1]))] = (do_[2] - do_[0], do_[3] - do_[1]) == (dc_[2] - dc_[0], dc_[3] - dc_[1])
    eb = un[:, px((1600, 0, 0, 0))[0]].mean(axis=1) > 38; yb = list(np.nonzero(eb[px((0, 900, 0, 0))[1]:px((0, 1035, 0, 0))[1]])[0] + px((0, 900, 0, 0))[1])
    BTOP, BBOT = (px((1249, 0, 0, 0))[0], int(yb[0]), px((1867, 0, 0, 0))[0], int(yb[1]) + 1), (px((1249, 0, 0, 0))[0], int(yb[2]), px((1867, 0, 0, 0))[0], int(yb[3]) + 1)
    ya = np.nonzero(amber(ps)[px((0, 900, 0, 0))[1]:, px((1600, 0, 0, 0))[0]])[0] + px((0, 900, 0, 0))[1]
    run['%s: the receipt\'s primary sits on the top action row (%d-%d vs %d-%d)' % (r, ya.min(), ya.max() + 1, BTOP[1], BTOP[3])] = abs(int(ya.min()) - BTOP[1]) <= 1 and abs(int(ya.max()) + 1 - BTOP[3]) <= 1
    teal = (ps[..., 1] > ps[..., 0] + 25) & (ps[..., 1] > 55); tb_ = bbox(teal[px((0, 160, 0, 0))[1]:px((0, 240, 0, 0))[1], px((1300, 0, 0, 0))[0]:px((1700, 0, 0, 0))[0]])
    TEAL = (px((1300, 0, 0, 0))[0] + tb_[0], px((0, 160, 0, 0))[1] + tb_[1], px((1300, 0, 0, 0))[0] + tb_[2], px((0, 160, 0, 0))[1] + tb_[3])
    # nav rows and goods rows (hot areas)
    def amber_mask(A): return (np.abs(A[..., 0] - 255) < 12) & (np.abs(A[..., 1] - 181) < 14) & (np.abs(A[..., 2] - 71) < 18)
    yy_, _ = np.nonzero(amber_mask(ps)[int(150 * s):, :int(70 * s)]); navTop = int(150 * s) + int(yy_.min()); navH = int(yy_.max() - yy_.min() + 1)
    x0n, x1n = col_x('left'); bh = navH / s
    NAV8 = ['交易', '委托', '升级', '船员', '账本', '补给', '船坞', '委托加工']
    navhot = {('nav:' + c): [int(round((x0n - 1) * s)), int(round(navTop + i * (bh + 6) * s)), int(round((x1n + 1) * s)), int(round(navTop + (i * (bh + 6) + bh) * s))] for i, c in enumerate(NAV8)}
    ch = (np.abs(ps - np.array(C['Chosen'], float)).max(axis=2) < 6)[:, px((800, 0, 0, 0))[0]]
    ys_ = np.nonzero(ch[px((0, 220, 0, 0))[1]:px((0, 300, 0, 0))[1]])[0] + px((0, 220, 0, 0))[1]; selT, selB = int(ys_.min()), int(ys_.max()) + 1
    pitch = (F['g5']['oy'] - F['g1']['oy']) / 4.0
    goodhot = {('good:%d' % k): [int(round(col_x('mid')[0] * s)), int(selT + round(k * pitch)), int(round(col_x('mid')[1] * s)), int(selB + round(k * pitch))] for k in range(5)}
    tabs = {'tab:F1': list(px((32, 24, 160, 71))), 'tab:F2': list(px((165, 24, 293, 71))), 'tab:F3': list(px((298, 24, 426, 71)))}
    # ---- helpers
    def right_val(A, f, text, dy=0):
        e = f['ex']; erase_glyphs(A, A.copy(), e); right = f['ox'] + f['f'].getlength(f['text']); return put(A, text, f['f'], f['col'], right - f['f'].getlength(text), f['oy'] + dy)
    def right_blank(A, f, col=None):
        e = f['ex']; erase_glyphs(A, A.copy(), e); right = f['ox'] + f['f'].getlength(f['text']); ff = f['f']; a2, _ = ff.getmetrics()
        xc = right - ff.getlength('CR'); put(A, 'CR', ff, f['col'] if col is None else col, xc, f['oy']); w = ff.getlength('0000'); x1 = xc - ff.getlength(' '); blank_line(A, x1 - w, x1, f['oy'] + a2)
        return (int(x1 - w), int(f['oy']), int(right), int(f['oy'] + a2))
    def text_blank(A, f, prefix, nchar, dy, x=None):
        """「prefix____」 on f's pen line moved by dy (prefix may be empty)"""
        ff = f['f']; a2, _ = ff.getmetrics(); x0 = f['ox'] if x is None else x
        if prefix: put(A, prefix, ff, f['col'], x0, f['oy'] + dy); x0 += ff.getlength(prefix)
        w = ff.getlength('0' * nchar); blank_line(A, x0, x0 + w, f['oy'] + dy + a2); return x0 + w
    hot = {}; IM = {}
    def save(cv, key, h):
        name = '%s-%s.png' % (key, r); cv.save(os.path.join(W, 'player', name)); hot[key] = h
        OUT['images'][name] = {'texts': dict(cv.txt), 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}}
        IM[key] = np.asarray(Image.open(os.path.join(W, 'player', name)).convert('RGB')).astype(float)
    # ---- the bench toast (as staging-main356 hn_build: notice brush 9-sliced from ore-arrived, 86 % fill, Style(20), bottom 146)
    lum = ar.mean(axis=2); ym = px((0, 55, 0, 0))[1]; row = lum[ym]
    xl = next(x for x in range(px((770, 0, 0, 0))[0], px((815, 0, 0, 0))[0]) if row[x] > row[x - 1] + 8)
    xr = next(x for x in range(px((1150, 0, 0, 0))[0], px((1105, 0, 0, 0))[0], -1) if row[x] > row[x + 1] + 8)
    colm = lum[:, xl + px((8, 0, 0, 0))[0]]
    yt = next(y for y in range(px((0, 20, 0, 0))[1], px((0, 45, 0, 0))[1]) if colm[y] > colm[y - 1] + 8)
    ybt = next(y for y in range(px((0, 95, 0, 0))[1], px((0, 62, 0, 0))[1], -1) if colm[y] > colm[y + 1] + 8)
    SRC = ar[yt:ybt + 1, xl:xr + 1].copy(); bgS = ar[yt - px((0, 8, 0, 0))[1]:yt - 1, xl:xr + 1].reshape(-1, 3).mean(axis=0); ALPHA = 0.86
    cE = max(2, int(round(8 * s))); fillc = cE + int(round(4 * s)); fillr = SRC.shape[0] // 2
    nf = fit(ar, s, (832, 40, 1040, 70), '已停靠 · 可卸货结算', FNH); TF = {'f': font('Medium', 20, s), 'col': nf['col']}
    def toast(cv, text):
        A = cv.A; ff = TF['f']; a2, d2 = ff.getmetrics(); tw = ff.getlength(text); pad = 12 * s
        Wt = int(round(tw + 2 * pad)); Ht = int(round(a2 + d2 + 2 * pad)); y1 = HS - int(round(146 * s)); y0 = y1 - Ht; x0 = int(round(WS / 2 - Wt / 2)); hs, ws = SRC.shape[:2]
        rmap = np.array([i if i < cE else hs - (Ht - i) if i >= Ht - cE else fillr for i in range(Ht)]); cmap = np.array([j if j < cE else ws - (Wt - j) if j >= Wt - cE else fillc for j in range(Wt)])
        S_ = SRC[rmap][:, cmap]; T_ = A[y0:y0 + Ht, x0:x0 + Wt]; clear = np.abs(S_ - bgS).max(axis=2) < 4
        out = S_ + (1 - ALPHA) * (T_ - bgS); out[clear] = T_[clear]; A[y0:y0 + Ht, x0:x0 + Wt] = out
        cv.ink['toast'] = put(A, text, ff, TF['col'], x0 + pad, y0 + pad); cv.txt['toast'] = text; return (x0, y0, x0 + Wt, y0 + Ht)
    # ================================================================ F2 frames
    clr0 = F['l剩余']['ex'][1] - int(round(4 * s)); clr1 = BTOP[1] - int(round(10 * s)); RC = (px((1236, 0, 0, 0))[0], px((1881, 0, 0, 0))[0])
    seam_ref = float(np.abs(ps[clr0, RC[0]:RC[1]] - ps[clr0 - 1, RC[0]:RC[1]]).mean())
    def receipt(expanded):
        cv = Canvas(ps, s, {}); A = cv.A
        # mid: 工程配件 8 U (selected), balance after the buy unmeasured
        cv.ink['sel'] = right_val(A, F['sel_v'], '%d U' % QTY); cv.ink['bal'] = right_blank(A, F['bal'])
        # right: 已成交 without the save cue, 实付 (unmeasured), 持货 8 U
        erase(A, (TEAL[0] - 2, TEAL[1] - 2, TEAL[2] + 2, TEAL[3] + 2))
        f = F['l实收']; erase_glyphs(A, A.copy(), f['ex']); cv.ink['l实付'] = put(A, '实付', f['f'], f['col'], f['ox'], f['oy'])
        cv.ink['v实付'] = right_blank(A, F['v实收']); cv.ink['v持货'] = right_val(A, F['v持货'], '%d U' % QTY)
        # below 持货: the clean column of the same run, then the moved quantity row, disclosure and (open) table
        A[clr0:clr1, RC[0]:RC[1]] = pr[clr0:clr1, RC[0]:RC[1]]
        for b_, src in ((dm, pe), (dp, pm)):
            y0q = qm[1] - D_; A[y0q:y0q + (b_[3] - b_[1]), b_[0]:b_[2]] = src[b_[1]:b_[3], b_[0]:b_[2]]
        f = F['qty']; c0 = f['ox'] + f['f'].getlength(f['text']) / 2.0; cv.ink['qty'] = put(A, '%d U' % QTY, f['f'], f['col'], c0 - f['f'].getlength('%d U' % QTY) / 2.0, f['oy'] - D_)
        src, b_, fd = (ps, do_, F['disc_o']) if expanded else (pe, dc_, F['disc_c'])
        y0d = do_[1] - D_; A[y0d:y0d + (b_[3] - b_[1]), b_[0]:b_[2]] = src[b_[1]:b_[3], b_[0]:b_[2]]; dyd = y0d - b_[1]
        e = fd['ex']; erase_glyphs(A, A.copy(), (e[0], e[1] + dyd, e[2], e[3] + dyd))
        cap = ('收起' if expanded else '展开') + '比较港口 · %d U' % QTY; cv.ink['disc'] = put(A, cap, fd['f'], fd['col'], fd['ox'], fd['oy'] + dyd); cv.txt['disc'] = cap
        DISC = [b_[0], y0d, b_[2], y0d + (b_[3] - b_[1])]
        if expanded:
            for k_, t_ in (('h0', '港口'), ('h1', '报价 / CR'), ('h2', '损益 / CR'), ('r0', '启明港'), ('r1', '远望站'), ('r2', '麦穗站')):
                f = F[k_]; cv.ink['t:' + k_] = put(A, t_, f['f'], f['col'], f['ox'], f['oy'] - D_)
            text_blank(A, F['c01'], '', 3, -D_); text_blank(A, F['c02'], '', 4, -D_)
            for rr in (1, 2):
                dyr = int(round((rr - 1) * (F['r2']['oy'] - F['r1']['oy']))) - D_
                text_blank(A, F['c11'], '约 ', 3, dyr); text_blank(A, F['c12'], '约 ', 4, dyr)
            f = F['foot']; x_ = text_blank(A, f, '成本 ', 3, -D_); cv.ink['foot'] = put(A, ' CR · 直达估价，运费另计', f['f'], f['col'], x_, f['oy'] - D_)
            cv.txt['table'] = '港口 | 报价 / CR | 损益 / CR / 启明港 ____ ____ / 远望站 约 ____ 约 ____ / 麦穗站 约 ____ 约 ____ / 成本 ____ CR · 直达估价，运费另计'
        # actions while the cart loads: 买入 / 卖出 as explain buttons (the 启明港 unloading capture's explain button, re-lettered)
        fd = F['dis']; dyb = BBOT[1] - BTOP[1]
        for bx_, t_, dy_ in ((BTOP, '买入', 0), (BBOT, '卖出', dyb)):
            A[bx_[1]:bx_[3], bx_[0]:bx_[2]] = un[BTOP[1]:BTOP[3], BTOP[0]:BTOP[2]]; e = fd['ex']; erase_glyphs(A, A.copy(), (e[0], e[1] + dy_, e[2], e[3] + dy_), thr=40)
            cv.ink['btn:' + t_] = put(A, t_, fd['f'], fd['col'], fd['ox'], fd['oy'] + dy_)
        cv.txt.update({'mid': '交易 / 货品 | 持货 / 工程配件 8 U (selected) · 净水 · 食品 · 药品 · 矿料 0 U', 'balance': '余额 ____ CR', 'done': '已成交', 'l实付': '实付',
                       'v实付': '____ CR', 'held': '持货 %d U' % QTY, 'qty': '%d U (- + disabled)' % QTY, 'buttons': '买入 / 卖出 (explain: loading)', 'notice': ''})
        h = dict(navhot, **goodhot, **tabs); h.update({'qty:-': [dm[0], qm[1] - D_, dm[2], qm[1] - D_ + (dm[3] - dm[1])], 'qty:+': [dp[0], qm[1] - D_, dp[2], qm[1] - D_ + (dp[3] - dp[1])],
                                                       'trade:disc': DISC, 'trade:buy': list(BTOP), 'trade:sell': list(BBOT)})
        return cv, h
    for key, ex_ in (('tr-bought', False), ('tr-compare', True)):
        cv, h = receipt(ex_); save(cv, key, h)
        cv2 = Canvas(IM[key], s, {}); cv2.txt.update(OUT['images']['%s-%s.png' % (key, r)]['texts']); tbx = toast(cv2, '装卸进行中，请等待搬运完成。'); save(cv2, key + '-why', h)
        d = np.abs(IM[key + '-why'] - IM[key]).max(axis=2) > 0; yy, xx = np.nonzero(d)
        run['%s %s-why: only the toast box differs, %d px above the edge' % (r, key, HS - tbx[3])] = xx.min() >= tbx[0] and xx.max() < tbx[2] and yy.min() >= tbx[1] and yy.max() < tbx[3] and HS - tbx[3] == int(round(146 * s))
    for key in ('tr-bought', 'tr-compare'):
        A_ = IM[key]
        seam = float(np.abs(A_[clr0, RC[0]:RC[1]] - A_[clr0 - 1, RC[0]:RC[1]]).mean())
        run['%s %s: the clean column joins the receipt below 持货 (row step %.2f vs %.2f on the capture)' % (r, key, seam, seam_ref)] = abs(seam - seam_ref) < 2.0
        lit = int(((A_[..., 1] > A_[..., 0] + 25) & (A_[..., 1] > 55))[TEAL[1]:TEAL[3], TEAL[0]:TEAL[2]].sum())
        run['%s %s: the save cue box next to 已成交 is gone (%d teal px)' % (r, key, lit)] = lit == 0
        run['%s %s: no primary while the cart works (amber px %d on the action rows)' % (r, key, int(amber(A_[BTOP[1]:BBOT[3], BTOP[0]:BTOP[2]]).sum()))] = int(amber(A_[BTOP[1]:BBOT[3], BTOP[0]:BTOP[2]]).sum()) == 0
        lit = int((A_[px((0, 36, 0, 0))[1]:px((0, 72, 0, 0))[1], px((800, 0, 0, 0))[0]:px((1120, 0, 0, 0))[0]].mean(axis=2) > 150).sum())
        run['%s %s: no notice (%d bright px)' % (r, key, lit)] = lit < 120 * s
    yl = hot['tr-bought']['trade:disc'][3] + int(round(6 * s))
    lit = int((IM['tr-bought'][yl:BTOP[1] - int(round(6 * s)), px((1240, 0, 0, 0))[0]:px((1880, 0, 0, 0))[0]].mean(axis=2) > 90).sum())
    run['%s tr-bought: nothing under the closed disclosure (%d bright px)' % (r, lit)] = lit == 0
    # ================================================================ F1: notice band, display, plate
    TB1 = px((780, 26, 1142, 97)); RING1 = px((770, 18, 1152, 99))
    m_ = np.ones(ar.shape[:2], bool); m_[TB1[1]:TB1[3], TB1[0]:TB1[2]] = False; R_ = (slice(RING1[1], RING1[3]), slice(RING1[0], RING1[2]))
    OFF1 = (ar[R_] - md[R_])[m_[R_]].mean(axis=0); rd0 = float(np.abs(ar[R_] - md[R_])[m_[R_]].mean()); rd = float(np.abs(ar[R_] - md[R_] - OFF1)[m_[R_]].mean())
    run['%s: 麦穗 notice band matches the helm capture around it after a %s offset (ring |d| %.2f -> %.2f)' % (r, np.round(OFF1, 1).tolist(), rd0, rd)] = rd < 3.0
    H0 = ar.copy(); H0[TB1[1]:TB1[3], TB1[0]:TB1[2]] = np.clip(md[TB1[1]:TB1[3], TB1[0]:TB1[2]] + OFF1, 0, 255)
    # -- display (WayfarerInstrument225.h:133-149): an emissive screen at one place in every seat capture
    PAQ = os.path.join(EV, APQ[r], 'approach-yaw-04-docked-seat.png'); PFL = os.path.join(EV, FLT[r], 'flight-28-00-on.png'); aq, fl = L(PAQ), L(PFL)
    OUT['captures'][r].update({'approach-docked-seat': {'path': os.path.relpath(PAQ, ROOT).replace('\\', '/'), 'sha256': sha(PAQ)},
                               'flight-28-00-on': {'path': os.path.relpath(PFL, ROOT).replace('\\', '/'), 'sha256': sha(PFL)}})
    CHB, DB = px((430, 815, 712, 893)), px((975, 815, 1200, 895))
    def ring_d(a, b, box, k=4):
        X0, Y0, X1, Y1 = box; m = np.zeros(a.shape[:2], bool); m[Y0:Y1, X0:X1] = True; m[Y0 + k:Y1 - k, X0 + k:X1 - k] = False; return float(np.abs(a - b)[m].mean())
    # mode chip: the native docked-seat capture's 「已停靠」 (WayfarerFlight.cpp:59, a station) replaces the older capture's 「已着陆」 as a rectangle
    rc = ring_d(ar, aq, CHB); run['%s: the docked capture\'s chip rectangle joins the helm capture (edge ring |d| %.2f)' % (r, rc)] = rc < 3.0
    if r == '720':
        o7 = L(O357_720); OUT['checksOnly']['orders357-hv-arrive-720'] = {'path': os.path.relpath(O357_720, ROOT).replace('\\', '/'), 'sha256': sha(O357_720)}
        d7 = float(np.abs(aq - o7)[CHB[1]:CHB[3], CHB[0]:CHB[2]].mean())
        run['720: that chip equals the current build\'s chip (Orders357 hv-arrive, |d| %.2f)' % d7] = d7 < 3.0
    # destination: the native 「远望站」 (flight274) as a luminance matte on the erased 「启明港」; 「麦穗站」 drawn with the font fitted on the native strings
    X0, Y0, X1, Y1 = DB; gA = ar[Y0:Y1, X0:X1].mean(axis=2); bgA = float(np.median(gA)); gF = fl[Y0:Y1, X0:X1].mean(axis=2); bgF = float(np.median(gF))
    TXT = ar[Y0:Y1, X0:X1][gA > 225].mean(axis=0); LT = float(TXT.mean())
    nA, nF = np.clip((gA - bgA) / (LT - bgA), 0, 1), np.clip((gF - bgF) / (LT - bgF), 0, 1)
    def disp_render(text, p):
        f = ImageFont.truetype(HOS % p['face'], p['px']); im = Image.new('L', (X1 - X0 + 80, int((Y1 - Y0) / p['sy']) + 80), 0); ImageDraw.Draw(im).text((40 + p['ox'], 40 + p['oy']), text, font=f, fill=255)
        im = im.filter(ImageFilter.GaussianBlur(p['blur'])) if p['blur'] else im; im = im.resize((im.size[0], int(round(im.size[1] * p['sy']))), Image.BILINEAR)
        a = np.asarray(im, float) / 255.0; yo = int(round(40 * p['sy'])); return a[yo:yo + (Y1 - Y0), 40:40 + (X1 - X0)]
    yy, xx = np.nonzero(nA > 0.5); ia = (xx.min(), yy.min()); dfit = None
    for face in ('Regular', 'Medium', 'Bold'):
        for px_ in range(int(48 * s), int(72 * s)):
            bb = ImageFont.truetype(HOS % face, px_).getbbox('启明港')
            if abs((bb[2] - bb[0]) - (xx.max() - xx.min() + 1)) > 2: continue
            for sy in np.arange(0.94, 1.10, 0.02):
                for blur in (0, 0.4, 0.7, 1.0):
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            p = {'face': face, 'px': px_, 'sy': float(sy), 'blur': blur, 'ox': ia[0] - bb[0] + dx, 'oy': ia[1] / sy - bb[1] + dy / sy}
                            e = float(np.abs(disp_render('启明港', p) - nA).mean())
                            if dfit is None or e < dfit[0]: dfit = (e, p)
    eS, DP = dfit; eY = float(np.abs(disp_render('远望站', DP) - nF).mean()); mY, mF = disp_render('远望站', DP) > 0.5, nF > 0.5; iouY = float((mY & mF).sum() / (mY | mF).sum())
    run['%s: the display font fitted on the native 「启明港」 (%s %d px, stretch %.2f, blur %.1f, |d| %.3f) draws 「远望站」 like the native one (|d| %.3f, IoU %.2f)' % (
        r, DP['face'], DP['px'], DP['sy'], DP['blur'], eS, eY, iouY)] = eY < 0.08 and iouY > (0.78 if r == '1080' else 0.72)
    def dest_on(A, name):
        erase_glyphs(A, A.copy(), DB, thr=int(bgA + 6), dil=3); left_ = int((np.abs(A[Y0:Y1, X0:X1].mean(axis=2) - bgA) > 8).sum())
        al = nF if name == '远望站' else disp_render(name, DP); sub = A[Y0:Y1, X0:X1]; A[Y0:Y1, X0:X1] = sub * (1 - al[..., None]) + TXT[None, None] * al[..., None]; return left_
    chk = H0.copy(); lf_ = dest_on(chk, '远望站'); dY = float(np.abs(chk - fl)[Y0:Y1, X0:X1].mean())
    run['%s: 「启明港」 erased (%d px left) and the native 「远望站」 composited like the flight capture (|d| %.2f)' % (r, lf_, dY)] = lf_ == 0 and dY < 3.0
    OUT['display'][r] = {'chip': 'approach-docked-seat rectangle %s' % list(CHB), 'destination': {'远望站': 'flight-28-00-on matte', '麦穗站': 'fitted font'},
                         'font': {k_: (round(v_, 3) if isinstance(v_, float) else v_) for k_, v_ in DP.items()}, 'fitResidual': round(eS, 3), 'checkOn远望站': {'d': round(eY, 3), 'iou': round(iouY, 3)}}
    # -- plate: measured on the native plate
    pl = ar.mean(axis=2); pxc = px((760, 0, 0, 0))[0]
    am_ = amber(ar[px((0, 930, 0, 0))[1]:px((0, 1030, 0, 0))[1], px((1000, 0, 0, 0))[0]:px((1240, 0, 0, 0))[0]]); ab = bbox(am_)
    BOLD = (px((1000, 0, 0, 0))[0] + ab[0], px((0, 930, 0, 0))[1] + ab[1], px((1000, 0, 0, 0))[0] + ab[2], px((0, 930, 0, 0))[1] + ab[3])
    ys2 = [y for y in range(px((0, 900, 0, 0))[1], px((0, 960, 0, 0))[1]) if pl[y, pxc] > pl[y - 1, pxc] + 15]; PY0 = ys2[0]
    ys3 = [y for y in range(px((0, 1060, 0, 0))[1], px((0, 1010, 0, 0))[1], -1) if pl[y, pxc] > pl[y + 1, pxc] + 15]; PY1 = ys3[0] + 1
    pyc = PY0 + int(round(30 * s))                                                                               # a plate row with no string on it
    xs_ = [x for x in range(px((640, 0, 0, 0))[0], px((720, 0, 0, 0))[0]) if pl[pyc, x] > pl[pyc, x - 1] + 12 and pl[pyc, x] > 30]; PX0 = xs_[-1]
    xs4 = [x for x in range(px((1260, 0, 0, 0))[0], BOLD[2], -1) if pl[pyc, x] > pl[pyc, x + 1] + 12 and pl[pyc, x] > 25]; PX1 = xs4[0] + 1
    fcap, fval, fbtn = F['pc1']['f'], F['pv1']['f'], F['pb']['f']
    W1o = max(fcap.getlength('停靠'), fval.getlength('启明港')); W2o = max(fcap.getlength('货舱'), F['pv2']['f'].getlength('12 / 24 U'))
    padb = F['pb']['ox'] - BOLD[0]
    lay = {'col1': F['pc1']['ox'] - PX0, 'gap12': F['pc2']['ox'] - (F['pc1']['ox'] + W1o), 'btn': BOLD[0] - (F['pc2']['ox'] + W2o), 'right': PX1 - BOLD[2],
           'btnPad': padb, 'btnW': (BOLD[2] - BOLD[0]) - fbtn.getlength('交付并卸货')}
    S_ = lambda v: v * s
    run['%s: the native plate follows the installed layout (pad %.1f / gap %.1f / to button %.1f / right %.1f px; 22+14, 14+14, 14+12, 12+22 Slate)' % (
        r, lay['col1'], lay['gap12'], lay['btn'], lay['right'])] = (abs(lay['col1'] - S_(36)) <= 2.5 and abs(lay['gap12'] - S_(28)) <= 2.5 and abs(lay['btn'] - S_(26)) <= 2.5
                                                                 and abs(lay['right'] - S_(34)) <= 2.5)
    OUT['plate'][r] = {'box': [PX0, PY0, PX1, PY1], 'button': list(BOLD), 'layout': {k_: round(float(v_), 2) for k_, v_ in lay.items()}}
    inner = ar[PY0 + 3:PY1 - 3, PX0 + int(round(12 * s)):PX0 + int(round(26 * s))]; CIN = np.median(inner.reshape(-1, 3), axis=0)
    bgd = np.median(ar[PY1 + 4:PY1 + int(round(24 * s)), px((720, 0, 0, 0))[0]:px((900, 0, 0, 0))[0]].reshape(-1, 3), axis=0)
    # what of the display shows through the plate: fitted where the native docked-seat plate (one column wider) covers the display the
    # helm capture shows bare (the two captures' displays agree, see the destination check)
    RB = (slice(PY0 + 4, PY1 - 4), slice(px((659, 0, 0, 0))[0], PX0 - 3)); xd = (ar[RB] - bgd).mean(axis=2).ravel(); yd = (aq[RB] - CIN).mean(axis=2).ravel()
    TR = float((xd * yd).sum() / (xd * xd).sum()); rT = float(np.abs(aq[RB] - (CIN + TR * (ar[RB] - bgd))).mean())
    run['%s: the plate panel lets %.3f of the display through (fitted on the native wider plate, |d| %.2f)' % (r, TR, rT)] = 0.0 <= TR < 0.1 and rT < 2.0
    OUT['plate'][r].update({'fill': [round(float(v), 1) for v in CIN], 'displayBg': [round(float(v), 1) for v in bgd], 'showThrough': round(TR, 3)})
    TL = ar[PY0:PY0 + int(round(16 * s)), PX0:PX0 + int(round(16 * s))].copy(); BR = ar[PY1 - int(round(16 * s)):PY1, PX1 - int(round(16 * s)):PX1].copy()
    TRc = ar[PY0:PY0 + int(round(16 * s)), PX1 - int(round(16 * s)):PX1].copy(); BLc = ar[PY1 - int(round(16 * s)):PY1, PX0:PX0 + int(round(16 * s))].copy()
    topc = np.median(ar[PY0, PX0 + int(round(30 * s)):PX1 - int(round(30 * s))], axis=0); botr = [np.median(ar[y, PX0 + int(round(30 * s)):PX1 - int(round(30 * s))], axis=0) for y in range(PY1 - 3, PY1)]
    leftc = np.median(ar[PY0 + int(round(20 * s)):PY1 - int(round(20 * s)), PX0], axis=0); rightc = np.median(ar[PY0 + int(round(20 * s)):PY1 - int(round(20 * s)), PX1 - 1], axis=0)
    BTNP = ar[BOLD[1]:BOLD[3], BOLD[0]:BOLD[2]].copy(); bi = BTNP[2:-2, 2:-2]; gmb = dilate(bi.mean(axis=2) < 120, 2); ambc = np.median(bi[~gmb], axis=0)
    ex_f, ex_e = np.median(un[BTOP[1] + 4:BTOP[3] - 4, px((1700, 0, 0, 0))[0]:px((1850, 0, 0, 0))[0]].reshape(-1, 3), axis=0), un[BTOP[1], px((1700, 0, 0, 0))[0]]
    def plate(A, dest_name, onboard, ready):
        """the docked plate (WayfarerWorkbench298.inl:883-927): 停靠 / 目的地 / 货舱 columns and the departure button, centred, 86 % panel"""
        cols = [('停靠', '启明港'), ('目的地', dest_name), ('货舱', '%d / %d U' % (onboard, CAPACITY))]
        ws = [max(fcap.getlength(a_), (fval if i < 2 else F['pv2']['f']).getlength(b_)) for i, (a_, b_) in enumerate(cols)]
        cap = '启航   C' if ready else '待启航   C'; bw = int(round(fbtn.getlength(cap) + lay['btnW']))
        Wn = lay['col1'] + sum(ws) + 2 * lay['gap12'] + lay['btn'] + bw + lay['right']; x0 = int(round(WS / 2.0 - Wn / 2.0)); x1 = int(round(x0 + Wn))
        # clear the old plate's strings and button, then lay the 86 % panel over the display where the new plate is wider
        for k_ in ('pc1', 'pv1', 'pc2', 'pv2'): erase_glyphs(A, A.copy(), F[k_]['ex'])
        A[BOLD[1] - 1:BOLD[3] + 1, BOLD[0] - 1:BOLD[2] + 1] = CIN
        old = np.zeros(A.shape[:2], bool); old[PY0 + 1:PY1 - 3, PX0 + 1:PX1 - 1] = True
        new = np.zeros(A.shape[:2], bool); new[PY0:PY1, x0:x1] = True
        add = new & ~old; A[add] = CIN + TR * (A[add] - bgd)
        k16 = TL.shape[0]; A[PY0 + 1:PY0 + k16, PX0:PX0 + k16] = CIN; A[PY1 - k16:PY1 - 3, PX1 - k16:PX1] = CIN          # the old cut corners lie inside now
        for xs_, xin in ((range(PX0 - 1, PX0 + 2), PX0 + 3), (range(PX1 - 2, PX1 + 1), PX1 - 4)):           # the old side edges (anti-aliased) now lie inside
            for xb in xs_:
                if x0 < xb < x1 - 1: A[PY0 + 1:PY1 - 3, xb] = A[PY0 + 1:PY1 - 3, xin]
        A[PY0, x0:x1] = topc
        for i, y in enumerate(range(PY1 - 3, PY1)): A[y, x0:x1] = botr[i]
        A[PY0:PY1, x0] = leftc; A[PY0:PY1, x1 - 1] = rightc
        k16 = TL.shape[0]; A[PY0:PY0 + k16, x0:x0 + k16] = TL; A[PY1 - k16:PY1, x1 - k16:x1] = BR; A[PY0:PY0 + k16, x1 - k16:x1] = TRc; A[PY1 - k16:PY1, x0:x0 + k16] = BLc
        x = x0 + lay['col1']; ink = {}
        for i, (a_, b_) in enumerate(cols):
            fc, fv = F['pc1' if i == 0 else 'pc2'], F['pv1' if i < 2 else 'pv2']
            ink['cap:' + a_] = put(A, a_, fc['f'], fc['col'], x, fc['oy']); ink['val:' + a_] = put(A, b_, fv['f'], fv['col'], x, fv['oy']); x += ws[i] + lay['gap12']
        bx0 = int(round(x - lay['gap12'] + lay['btn'])); bx1 = bx0 + bw
        if ready:
            P_ = np.zeros((BOLD[3] - BOLD[1], bw, 3)); P_[:] = ambc; e_ = 2; P_[:, :e_] = BTNP[:, :e_]; P_[:, -e_:] = BTNP[:, -e_:]; P_[:e_, e_:-e_] = BTNP[:e_, e_:e_ + 1]; P_[-e_:, e_:-e_] = BTNP[-e_:, e_:e_ + 1]
            A[BOLD[1]:BOLD[3], bx0:bx1] = P_; ink['btn'] = put(A, cap, fbtn, F['pb']['col'], bx0 + padb, F['pb']['oy'])
        else:
            A[BOLD[1]:BOLD[3], bx0:bx1] = ex_f; A[BOLD[1], bx0:bx1] = ex_e; A[BOLD[3] - 1, bx0:bx1] = ex_e; A[BOLD[1]:BOLD[3], bx0] = ex_e; A[BOLD[1]:BOLD[3], bx1 - 1] = ex_e
            ink['btn'] = put(A, cap, fbtn, F['dis']['col'], bx0 + padb, F['pb']['oy'])
        return ink, (x0, PY0, x1, PY1), [bx0, BOLD[1], bx1, BOLD[3]], cap
    SERV = list(px((1616, 24, 1769, 71)))
    for key, dname, onboard, ready in (('tr-helm-wait', '远望站', 0, False), ('tr-helm', '远望站', QTY, True), ('tr-helm-meadow', '麦穗站', QTY, True)):
        cv = Canvas(H0, s, {}); A = cv.A; A[CHB[1]:CHB[3], CHB[0]:CHB[2]] = aq[CHB[1]:CHB[3], CHB[0]:CHB[2]]; dest_on(A, dname)
        ink, pb_, bt_, cap = plate(A, dname, onboard, ready); cv.ink.update(ink)
        cv.txt.update({'display': '已停靠 | %s 空间站 下一程' % dname, 'plate': '停靠 启明港 | 目的地 %s | 货舱 %d / %d U' % (dname, onboard, CAPACITY), 'button': cap,
                       'tabs': '航行 F1 (selected) | 靠港 F2 | 作业 F3 | 限速', 'controls': '航线与船务 | 离座 · E', 'notice': ''})
        h = dict(tabs); h.update({'act:depart': bt_, 'services': SERV}); save(cv, key, h); OUT['plate'][r][key] = {'plate': list(map(int, pb_)), 'button': bt_}
        run['%s %s: plate centred on the screen (%d..%d)' % (r, key, pb_[0], pb_[2])] = abs((pb_[0] + pb_[2]) / 2.0 - WS / 2.0) <= 1.0
    cv = Canvas(IM['tr-helm-wait'], s, {}); cv.txt.update(OUT['images']['tr-helm-wait-%s.png' % r]['texts']); tbx = toast(cv, '还要装 %d U。' % QTY); save(cv, 'tr-helm-wait-why', hot['tr-helm-wait'])
    d = np.abs(IM['tr-helm-wait-why'] - IM['tr-helm-wait']).max(axis=2) > 0; yy, xx = np.nonzero(d)
    run['%s tr-helm-wait-why: only the toast box differs, %d px above the edge' % (r, HS - tbx[3])] = xx.min() >= tbx[0] and xx.max() < tbx[2] and yy.min() >= tbx[1] and yy.max() < tbx[3]
    for key in ('tr-helm-wait', 'tr-helm', 'tr-helm-meadow'):
        A_ = IM[key]; lit = int((A_[px((0, 36, 0, 0))[1]:px((0, 72, 0, 0))[1], px((800, 0, 0, 0))[0]:px((1120, 0, 0, 0))[0]].mean(axis=2) > 150).sum())
        run['%s %s: no notice (%d bright px)' % (r, key, lit)] = lit < 120 * s
        nam = int(amber(A_[hot[key]['act:depart'][1]:hot[key]['act:depart'][3], hot[key]['act:depart'][0]:hot[key]['act:depart'][2]]).mean() * 100)
        run['%s %s: departure button %s (%d %% amber)' % (r, key, 'primary' if key != 'tr-helm-wait' else 'explain', nam)] = (nam > 60) == (key != 'tr-helm-wait')
        same = np.abs(A_ - ar).max(axis=2) > 0; yy, xx = np.nonzero(same)
        outside = same.copy(); outside[TB1[1]:TB1[3], TB1[0]:TB1[2]] = False
        for b_ in (CHB, DB): outside[b_[1]:b_[3], b_[0]:b_[2]] = False
        pbx = OUT['plate'][r][key]['plate']; outside[pbx[1]:pbx[3], min(pbx[0], PX0):max(pbx[2], PX1)] = False
        run['%s %s: outside the notice band, the display strings and the plate every pixel is the capture\'s (%d px differ)' % (r, key, int(outside.sum()))] = int(outside.sum()) == 0
    OUT['hot'][r] = hot
    OUT['fits'][r] = {k: {'face': v['face'], 'px': v['px'], 'ox': int(v['ox']), 'oy': int(v['oy']), 'res': round(v['res'], 2), 'text': v['text']} for k, v in F.items()}
KEYS = ('tr-bought', 'tr-bought-why', 'tr-compare', 'tr-compare-why', 'tr-helm-wait', 'tr-helm-wait-why', 'tr-helm', 'tr-helm-meadow')
for key in KEYS:
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
T = {k: OUT['images']['%s-1080.png' % k]['texts'] for k in KEYS}
run['tr-bought: 已成交 / 实付 ____ / 持货 8 U / 8 U / 展开比较港口 · 8 U / 买入 卖出 explain; 余额 blank'] = (T['tr-bought']['v实付'] == '____ CR' and T['tr-bought']['held'] == '持货 8 U'
    and T['tr-bought']['disc'] == '展开比较港口 · 8 U' and T['tr-bought']['balance'] == '余额 ____ CR')
run['tr-compare: 收起比较港口 · 8 U, three ports, every amount blank'] = T['tr-compare']['disc'] == '收起比较港口 · 8 U' and '156' not in T['tr-compare']['table'] and T['tr-compare']['table'].count('____') == 7
run['tr-helm*: destination 远望站 by default (native settled state), 麦穗站 after the route choice; 货舱 0 while loading, 8 after'] = (
    T['tr-helm-wait']['plate'] == '停靠 启明港 | 目的地 远望站 | 货舱 0 / 24 U' and T['tr-helm']['plate'] == '停靠 启明港 | 目的地 远望站 | 货舱 8 / 24 U'
    and T['tr-helm-meadow']['plate'] == '停靠 启明港 | 目的地 麦穗站 | 货舱 8 / 24 U' and T['tr-helm-wait']['button'] == '待启航   C' and T['tr-helm']['button'] == '启航   C')
run['toasts: 装卸进行中，请等待搬运完成。 on F2, 还要装 8 U。 on F1'] = T['tr-bought-why']['toast'] == '装卸进行中，请等待搬运完成。' and T['tr-helm-wait-why']['toast'] == '还要装 8 U。'
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '设定', '未实测', '实测']
run['player images carry no annotation words'] = not any(w_ in t_ for v_ in OUT['images'].values() for t_ in v_['texts'].values() for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'trade-trip.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else (o.tolist() if hasattr(o, 'tolist') else str(o)))
json.dump(res, open(os.path.join(W, 'tt-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('TT checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
