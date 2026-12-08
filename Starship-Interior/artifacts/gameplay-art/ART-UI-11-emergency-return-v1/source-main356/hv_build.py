# ART-UI-11 MAIN354 r2 · 续单抵达启明港 → 卸货 → 结算, plus the refusal toast for 启航 while the cart is busy (Claude, 2026-11-04).
# Values wait for the same-save captures; every runtime number is a blank line.
# Installed flow (read only): helm plate at the delivery port 「交付并卸货」 (DeliverFromHelm -> act:deliver: the order settles, cargo goes out,
# the bench switches to F3); F3 装卸 while unloading = 本次卸货 / phase (空车取货 ...) / 「还要卸 N U  ·  M 个货位」 / one row per bay
# 「●|○|✓   货位 n     N U」, hold plan with the fetched bay dashed amber and 收货区; 查看新订单 (act:next) and 启航 C wait for the cart;
# after it: 装卸 / 已归位 / 「已入库 N U」 / rows, 查看新订单 primary, 启航 C a plain action (WayfarerWorkbench298.inl:754-800,
# WayfarerHoldPlan298.h). 启航 while busy shows DepartureCause() 「还要装|卸 N U。」 in the bench toast: toast brush, padding 12, Style(20),
# bottom centre 146 above the frame edge (:964-966), cleared after 2.6 s or when the cause changes (WayfarerClientHUD.cpp:424-425).
# Frames (720p / 1080p, unannotated):
#   nx-loading-why    staging-main354r1 nx-loading + toast 「还要装 __ U。」
#   hv-arrive         native 启明港 helm (ore<tier> ore-arrived, same ship): 货舱 __ / 24 U, 交付并卸货
#   hv-unloading      native 启明港 F3 (ore-unloading): first cart trip; notice 「结算 +____ CR · 卸货中」, 还要卸 __ U · __ 个货位, row for 货位 1,
#                     bays __ / 8 U (no fill bars), 收货区 0 U, 在船 __ / 24 U, both actions waiting
#   hv-unloading-why  hv-unloading + toast 「还要卸 __ U。」
#   hv-unloaded       after the cart returned: notice 「交付完成 · +____ CR」 (as on the native 启明港 ledger capture ore-ledger and the
#                     11-03 unload capture), 装卸 / 已归位 / 已入库 __ U / 货位 1 row (✓ has no glyph in HarmonyOS Sans: drawn as the game
#                     draws it, nothing), bays 0 / 8 U, 已归位, 收货区 __ U (received ticks need the count), 在船 0 / 24 U, 查看新订单 primary,
#                     启航 C plain.
# 启明港 panels are pixel-identical across the native captures (mean |d| <= 0.12), so cleared areas take the native 启明港 在途委托 page
# (portkit return-stopover-order) or ledger (ore-ledger) pixels.
# Usage: python hv_build.py <游戏 root> <work dir> <ART-UI-11 dir>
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
R1 = os.path.join(K11, 'staging-main354r1', 'player')
MUTED = np.array(C['Muted'], float)


def amber(A): return (np.abs(A[..., 0] - 255) < 40) & (A[..., 1] > 120) & (A[..., 1] < 200) & (A[..., 2] < 110)
def blank_line(A, x0, x1, base): A[int(base) - 1:int(base) + 1, int(round(x0)):int(round(x1))] = MUTED


def parts(cv, key, f, seq, ox, oy, col=None):
    """one pen line of text pieces and blanks: seq = ['text', ('_', width_text), ...]; a blank is a Muted line on the baseline"""
    ff = f['f']; a2, _ = ff.getmetrics(); x = ox; txt = ''; c = f['col'] if col is None else col
    for p in seq:
        if isinstance(p, tuple): w = ff.getlength(p[1]); blank_line(cv.A, x, x + w, oy + a2); x += w; txt += '_' * len(p[1])
        else: put(cv.A, p, ff, c, x, oy); x += ff.getlength(p); txt += p
    cv.ink[key] = (int(ox), int(oy), int(x), int(oy + a2 + 2)); cv.txt[key] = txt


for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'hv_build.py', 'captures': {}, 'fits': {}, 'images': {}, 'hot': {}, 'toast': {}}
run = {}
for r in ('1080', '720'):
    L = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
    CAP = {'ore-arrived': os.path.join(EV, ORE[r], 'ore-arrived.png'), 'ore-unloading': os.path.join(EV, ORE[r], 'ore-unloading.png'),
           'ore-ledger': os.path.join(EV, ORE[r], 'ore-ledger.png'), 'return-stopover-order': os.path.join(EV, PORTKIT[r], 'return-stopover-order.png'),
           'mine-offer': os.path.join(EV, OFFERS[r], 'mine-offer.png'), 'mine-ready': os.path.join(EV, OFFERS[r], 'mine-ready.png')}
    ar = L(CAP['ore-arrived']); un = L(CAP['ore-unloading']); lg = L(CAP['ore-ledger']); rs = L(CAP['return-stopover-order']); mo = L(CAP['mine-offer'])
    s = un.shape[0] / 1080.0; HS, WS = un.shape[0], un.shape[1]
    px = lambda b: tuple(int(round(v * s)) for v in b)
    OUT['captures'][r] = {k: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for k, p in CAP.items()}
    F = {}
    def F_(key, img, win, text, faces=FNH, dark=False, thr=100):
        F[key] = fit(img, s, win, text, faces, dark=dark, thr=thr); return F[key]
    # ---- fits on the native captures
    F_('notice', ar, (832, 40, 1040, 70), '已停靠 · 可卸货结算')
    F_('hold', ar, (856, 972, 1022, 1020), '12 / 24 U', dict(FNH, **FNB))
    # the notices wrap where the native captures wrap them (720p: 「卸」 and 「CR」 go to the second line - the short-notice wrap of MAIN354)
    SET1 = {'1080': ((834, 40, 1040, 70), '结算 +1827 CR · 卸', ' CR · 卸'), '720': ((843, 40, 1026, 66), '结算 +1827 CR ·', ' CR ·')}[r]
    DONE = {'1080': ((826, 40, 1048, 70), '交付完成 · +1827 CR', ' CR'), '720': ((840, 40, 1028, 66), '交付完成 · +1827', '')}[r]
    F_('settle1', un, SET1[0], SET1[1]); F_('done', lg, DONE[0], DONE[1])
    F_('t_unl', un, (1240, 118, 1420, 176), '本次卸货'); F_('t_phase', un, (1240, 176, 1392, 214), '空车取货')
    F_('t_left', un, (1240, 214, 1615, 254), ['还要卸 12 U  ·  2 个货位', '还要卸 12 U · 2 个货位', '还要卸 12 U  ·  2 个货位 '])
    F_('row1', un, (1245, 254, 1470, 292), ['●   货位 1     8 U', '●  货位 1     8 U', '●   货位 1    8 U'])
    F_('row2', un, (1245, 294, 1470, 332), ['○   货位 2     4 U', '○  货位 2     4 U', '○   货位 2    4 U'])
    F_('bay1', un, (386, 486, 530, 534), '8 / 8 U'); F_('bay2', un, (680, 486, 822, 534), '4 / 8 U'); F_('bay4', un, (386, 653, 530, 701), '0 / 8 U')
    F_('recv', un, (998, 715, 1062, 752), '0 U'); F_('home', un, (1036, 588, 1112, 616), '归位点')
    F_('onb', un, (352, 985, 590, 1032), ['在船   12 / 24 U', '在船  12 / 24 U', '在船 12 / 24 U'])
    F_('btn', mo, (1255, 980, 1380, 1018), '接取委托', dark=True)
    worst = max(v['res'] for v in F.values())
    run['%s: %d strings of the native 启明港 / 石脊 captures fitted (worst residual %.2f)' % (r, len(F), worst)] = worst < 4.0
    run['%s: bays share one face and size, 归位点 / 收货区 / rows as captured' % r] = len({(F[k]['face'], F[k]['px']) for k in ('bay1', 'bay2', 'bay4')}) == 1
    # ---- buttons: primary from the 石脊 委托 page (flat amber, caption replaced), boxes measured on ore-unloading against ore-ledger
    am = amber(mo); colp = am[px((0, 900, 0, 0))[1]:, px((1600, 0, 0, 0))[0]]; brows = np.nonzero(colp)[0] + px((0, 900, 0, 0))[1]
    BTN = (px((1249, 0, 0, 0))[0], int(brows.min()), px((1867, 0, 0, 0))[0], int(brows.max()) + 1)
    bi = mo[BTN[1] + 2:BTN[3] - 2, BTN[0] + 2:BTN[2] - 2]; gm = bi.mean(axis=2) < 120
    for _ in range(2):
        e_ = gm.copy(); e_[1:] |= gm[:-1]; e_[:-1] |= gm[1:]; e_[:, 1:] |= gm[:, :-1]; e_[:, :-1] |= gm[:, 1:]; gm = e_
    amb = np.median(bi[~gm], axis=0); PRIM = mo[BTN[1]:BTN[3], BTN[0]:BTN[2]].copy(); PRIM[2:-2, 2:-2][gm] = amb
    cx_ = px((1600, 0, 0, 0))[0]; edge = un[:, cx_].mean(axis=1) > 38; ys_ = list(np.nonzero(edge[px((0, 900, 0, 0))[1]:px((0, 1035, 0, 0))[1]])[0] + px((0, 900, 0, 0))[1])
    BOX = [(BTN[0], int(ys_[i]), BTN[2], int(ys_[i + 1]) + 1) for i in range(0, len(ys_) - 1, 2)]                    # top / bottom edge pairs of the waiting buttons
    run['%s: two waiting actions under the unloading page (%s), each as tall as the primary (%d)' % (r, [(b[1], b[3]) for b in BOX], BTN[3] - BTN[1])] = len(BOX) == 2 and all(b[3] - b[1] == BTN[3] - BTN[1] for b in BOX)
    BNEXT, BDEP = BOX
    run['%s: 启航 C sits where the 石脊 primary does' % r] = BDEP[1] == BTN[1] and BDEP[3] == BTN[3]
    def caption(cv, box, text, col, key):
        f = F['btn']; cv.ink[key] = put(cv.A, text, f['f'], col, box[0] + (f['ox'] - BTN[0]), box[1] + (f['oy'] - BTN[1])); cv.txt[key] = text
    # ---- the bench toast (refusal): the notice toast brush measured on ore-arrived, 9-sliced; 86 % fill (measured over the 航道 sign)
    lum = ar.mean(axis=2); ym = px((0, 55, 0, 0))[1]; row = lum[ym]
    xl = next(x for x in range(px((770, 0, 0, 0))[0], px((815, 0, 0, 0))[0]) if row[x] > row[x - 1] + 8)
    xr = next(x for x in range(px((1150, 0, 0, 0))[0], px((1105, 0, 0, 0))[0], -1) if row[x] > row[x + 1] + 8)
    colm = lum[:, xl + px((8, 0, 0, 0))[0]]
    yt = next(y for y in range(px((0, 20, 0, 0))[1], px((0, 45, 0, 0))[1]) if colm[y] > colm[y - 1] + 8)
    yb = next(y for y in range(px((0, 95, 0, 0))[1], px((0, 62, 0, 0))[1], -1) if colm[y] > colm[y + 1] + 8)
    SRC = ar[yt:yb + 1, xl:xr + 1].copy(); bgS = ar[yt - px((0, 8, 0, 0))[1]:yt - 1, xl:xr + 1].reshape(-1, 3).mean(axis=0); ALPHA = 0.86
    cE = max(2, int(round(8 * s))); fillc = cE + int(round(4 * s)); fillr = SRC.shape[0] // 2
    OUT['toast'][r] = {'source': 'ore-arrived notice box', 'box': [int(xl), int(yt), int(xr), int(yb)], 'edgeWidth': cE, 'fill': [round(v, 1) for v in SRC[fillr, fillc]], 'alpha': ALPHA}
    TF = {'f': font('Medium', 20, s), 'col': F['notice']['col']}
    def toast(A, seq, key, cv):
        ff = TF['f']; a2, d2 = ff.getmetrics(); tw = sum(ff.getlength(p[1] if isinstance(p, tuple) else p) for p in seq)
        pad = 12 * s; Wt = int(round(tw + 2 * pad)); Ht = int(round(a2 + d2 + 2 * pad)); y1 = HS - int(round(146 * s)); y0 = y1 - Ht; x0 = int(round(WS / 2 - Wt / 2))
        hs, ws = SRC.shape[:2]
        rmap = np.array([i if i < cE else hs - (Ht - i) if i >= Ht - cE else fillr for i in range(Ht)])
        cmap = np.array([j if j < cE else ws - (Wt - j) if j >= Wt - cE else fillc for j in range(Wt)])
        S_ = SRC[rmap][:, cmap]; T_ = A[y0:y0 + Ht, x0:x0 + Wt]
        clear = np.abs(S_ - bgS).max(axis=2) < 4                                           # outside the rounded corner: the scene shows
        out = S_ + (1 - ALPHA) * (T_ - bgS); out[clear] = T_[clear]; A[y0:y0 + Ht, x0:x0 + Wt] = out
        parts(cv, key, {'f': ff, 'col': TF['col']}, seq, x0 + pad, y0 + pad); cv.boxes.append((x0, y0, x0 + Wt, y0 + Ht)); return (x0, y0, x0 + Wt, y0 + Ht)
    # ---- helpers on the 启明港 base
    def from_rs(A, b): A[b[1]:b[3], b[0]:b[2]] = rs[b[1]:b[3], b[0]:b[2]]
    def blank_digits(cv, key, f, before, digits, after, A=None):
        """re-letter one fitted string with its number replaced by a blank line of the same width"""
        A_ = cv.A; ff = f['f']; x = f['ox'] + ff.getlength(before); w = ff.getlength(digits); a2, d2 = ff.getmetrics()
        erase_glyphs(A_, A_.copy(), (int(x) - 1, int(f['oy']), int(x + w) + 2, int(f['oy'] + a2 + d2)))
        blank_line(A_, x, x + w, f['oy'] + a2); cv.ink[key] = (int(f['ox']), int(f['oy']), int(x + w + ff.getlength(after)), int(f['oy'] + a2)); cv.txt[key] = before + '_' * len(digits) + after
    def relabel(cv, key, f, text, col=None):
        """erase one fitted string and write text with the same face, size and pen origin"""
        e = f['ex']; erase_glyphs(cv.A, cv.A.copy(), (e[0], e[1], e[2], e[3])); cv.ink[key] = put(cv.A, text, f['f'], f['col'] if col is None else col, f['ox'], f['oy']); cv.txt[key] = text
    INNER = {1: px((386, 478, 648, 557)), 2: px((679, 478, 955, 557)), 4: px((386, 645, 648, 724))}
    TAB2, TAB3 = list(px((166, 25, 292, 70))), list(px((299, 25, 425, 70)))                            # 靠港 F2 / 作业 F3 tab boxes (click targets)
    hot = {}; IM = {}
    def save(cv, key, h):
        name = '%s-%s.png' % (key, r); cv.save(os.path.join(W, 'player', name)); hot[key] = h
        OUT['images'][name] = {'texts': dict(cv.txt), 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}}
        IM[key] = np.asarray(Image.open(os.path.join(W, 'player', name)).convert('RGB')).astype(float)

    # ================================================================ nx-loading-why (frozen r1 frame + toast)
    nl = L(os.path.join(R1, 'nx-loading-%s.png' % r)); cv = Canvas(nl, s, {}); cv.txt['base'] = 'staging-main354r1 nx-loading'
    tb = toast(cv.A, ['还要装 ', ('_', '00'), ' U。'], 'toast', cv); save(cv, 'nx-loading-why', {'act:depart': list(BDEP)})
    run['%s nx-loading-why: toast bottom-centred %d px above the edge, clear of 启航 C (box %s)' % (r, HS - tb[3], tb)] = HS - tb[3] == int(round(146 * s)) and tb[3] < BDEP[1] and abs((tb[0] + tb[2]) / 2 - WS / 2) <= 1
    dd = np.abs(IM['nx-loading-why'] - nl).max(axis=2) > 0; yy, xx = np.nonzero(dd)
    run['%s nx-loading-why: only the toast box differs from nx-loading' % r] = xx.min() >= tb[0] and xx.max() < tb[2] and yy.min() >= tb[1] and yy.max() < tb[3]
    # ================================================================ hv-arrive
    cv = Canvas(ar, s, {}); f = F['hold']; relabel(cv, 'hold', f, '8 / 24 U'); cv.txt['plate'] = '停靠 启明港 / 货舱 / 交付并卸货'      # MAIN355: 8 U in bay 1
    ab = amber(ar[px((0, 930, 0, 0))[1]:px((0, 1030, 0, 0))[1], px((1020, 0, 0, 0))[0]:px((1210, 0, 0, 0))[0]]); ay, ax = np.nonzero(ab)
    DELIV = [px((1020, 0, 0, 0))[0] + int(ax.min()), px((0, 930, 0, 0))[1] + int(ay.min()), px((1020, 0, 0, 0))[0] + int(ax.max()) + 1, px((0, 930, 0, 0))[1] + int(ay.max()) + 1]
    save(cv, 'hv-arrive', {'act:deliver': DELIV})
    eh = F['hold']['ex']; dy_, dx_ = np.nonzero(np.abs(IM['hv-arrive'] - ar).max(axis=2) > 0)
    run['%s hv-arrive: 交付并卸货 measured (%s), the only change is the hold number' % (r, DELIV)] = DELIV[2] - DELIV[0] > 100 * s and dy_.min() >= eh[1] - 1 and dy_.max() <= eh[3] + 1 and dx_.min() >= eh[0] - 1 and dx_.max() <= eh[2] + 1
    # ================================================================ hv-unloading
    def unloading_canvas():
        cv = Canvas(un, s, {}); A = cv.A
        blank_digits(cv, 'notice', F['settle1'], '结算 +', '1827', SET1[2]); cv.txt['notice'] = '结算 +____ CR · 卸货中'      # logical text; the wrap is native
        # MAIN355: 8 U all in bay 1 -> first cart trip: 还要卸 8 U · 1 个货位, one row (bay 1, as captured), bay 1 8 / 8 U fetched (as captured)
        erase_glyphs(A, A.copy(), px((1240, 214, 1880, 254))); erase_glyphs(A, A.copy(), px((1240, 294, 1880, 336)))
        cv.ink['t_left'] = put(A, '还要卸 8 U  ·  1 个货位', F['t_left']['f'], F['t_left']['col'], F['t_left']['ox'], F['t_left']['oy']); cv.txt['t_left'] = '还要卸 8 U  ·  1 个货位'
        cv.txt['row1'] = F['row1']['text']; cv.txt['t_unl'] = '本次卸货'; cv.txt['t_phase'] = '空车取货'; cv.txt['bay1'] = '8 / 8 U'; cv.txt['bay4'] = '0 / 8 U'
        from_rs(A, INNER[2]); fb = F['bay2']; cv.ink['bay2'] = put(A, '0 / 8 U', fb['f'], F['bay4']['col'], fb['ox'], fb['oy']); cv.txt['bay2'] = '0 / 8 U'
        f = F['onb']; head = f['text'].split('12')[0]; x0_ = f['ox'] + f['f'].getlength(head); a2, d2 = f['f'].getmetrics()
        from_rs(A, (int(x0_) - 1, int(f['oy']), int(f['ox'] + f['f'].getlength(f['text'])) + 3, int(f['oy'] + a2 + d2)))
        cv.ink['onboard'] = put(A, '8 / 24 U', f['f'], f['col'], x0_, f['oy']); cv.txt['onboard'] = head + '8 / 24 U'
        cv.txt['recv'] = '收货区 0 U'; cv.txt['home'] = '归位点'; cv.txt['btns'] = '查看新订单 / 启航   C (waiting)'
        return cv
    cv = unloading_canvas()
    save(cv, 'hv-unloading', {'act:depart': list(BDEP)}); base_unl = IM['hv-unloading'].copy()
    cv = Canvas(base_unl, s, {}); cv.txt.update(OUT['images']['hv-unloading-%s.png' % r]['texts'])
    tb2 = toast(cv.A, ['还要卸 8 U。'], 'toast', cv); save(cv, 'hv-unloading-why', {'act:depart': list(BDEP)})
    dd = np.abs(IM['hv-unloading-why'] - base_unl).max(axis=2) > 0; yy, xx = np.nonzero(dd)
    run['%s hv-unloading-why: only the toast box differs from hv-unloading' % r] = xx.min() >= tb2[0] and xx.max() < tb2[2] and yy.min() >= tb2[1] and yy.max() < tb2[3]
    # ================================================================ hv-unloaded
    cv = Canvas(un, s, {}); A = cv.A
    nb = px((760, 0, 1160, 110)); A[nb[1]:nb[3], nb[0]:nb[2]] = lg[nb[1]:nb[3], nb[0]:nb[2]]                       # the 交付完成 notice as on ore-ledger
    seam = max(float(np.abs(A[nb[1]:nb[3], nb[0]] - A[nb[1]:nb[3], nb[0] - 1]).mean()), float(np.abs(A[nb[1]:nb[3], nb[2] - 1] - A[nb[1]:nb[3], nb[2]]).mean()), float(np.abs(A[nb[3]] [nb[0]:nb[2]] - A[nb[3] - 1][nb[0]:nb[2]]).mean()))
    run['%s hv-unloaded: notice band from ore-ledger joins the scene (step %.2f)' % (r, seam)] = seam < 4
    blank_digits(cv, 'notice', F['done'], '交付完成 · +', '1827', DONE[2]); cv.txt['notice'] = '交付完成 · +____ CR'
    erase_glyphs(A, A.copy(), px((1240, 112, 1880, 345)))
    P_ = lambda key, fk, text: (cv.ink.__setitem__(key, put(A, text, F[fk]['f'], F[fk]['col'], F[fk]['ox'], F[fk]['oy'])), cv.txt.__setitem__(key, text))
    P_('t_unl', 't_unl', '装卸'); P_('t_phase', 't_phase', '已归位')
    P_('t_left', 't_left', '已入库 8 U')
    fr = F['row1']                                                                                                       # ✓ has no glyph in HarmonyOS Sans: the game draws nothing there
    cv.ink['row1'] = put(A, '   货位 1     8 U', fr['f'], fr['col'], fr['ox'], fr['oy']); cv.txt['row1'] = '✓   货位 1     8 U'
    # bay 1 (solid, not fetched): the native 石脊 已归位 capture draws it at the same place - moved as a difference matte over the 启明港
    # panel (the 石脊 委托 page with its glyphs erased is the background), its value and fill bar left out, then 0 / 8 U
    mr = L(CAP['mine-ready']); s1 = px((376, 420, 660, 570)); bgm = mo.copy(); erase_glyphs(bgm, bgm.copy(), s1)
    d_ = mr[s1[1]:s1[3], s1[0]:s1[2]] - bgm[s1[1]:s1[3], s1[0]:s1[2]]; keep = np.abs(d_).max(axis=2) >= 3
    v1 = fit(mr, s, (386, 486, 530, 534), '8 / 8 U', FNH); e_ = v1['ex']; keep[e_[1] - s1[1]:e_[3] - s1[1], e_[0] - s1[0]:e_[2] - s1[0]] = False
    amr = amber(mr[s1[1]:s1[3], s1[0]:s1[2]]); by_, bx_ = np.nonzero(amr); keep[max(0, by_.min() - 3):by_.max() + 4, max(0, bx_.min() - 4):bx_.max() + 5] = False
    A[s1[1]:s1[3], s1[0]:s1[2]] = rs[s1[1]:s1[3], s1[0]:s1[2]] + d_ * keep[..., None]
    fb1 = F['bay1']; cv.ink['bay1'] = put(A, '0 / 8 U', fb1['f'], F['bay4']['col'], fb1['ox'], fb1['oy'])
    top2 = px((0, 415, 0, 0))[1] + int(np.argmax(un[px((0, 415, 0, 0))[1]:px((0, 440, 0, 0))[1], px((820, 0, 0, 0))[0]].mean(axis=1)))
    e2 = un[top2 - 1:top2 + 2, px((700, 0, 0, 0))[0]:px((900, 0, 0, 0))[0]].mean(axis=(1, 2)); e1 = A[top2 - 1:top2 + 2, px((420, 0, 0, 0))[0]:px((620, 0, 0, 0))[0]].mean(axis=(1, 2))
    run['%s hv-unloaded: bay-1 solid top edge renders like bay 2 on the same row (%s vs %s)' % (r, np.round(e1, 1).tolist(), np.round(e2, 1).tolist())] = float(np.abs(e1 - e2).max()) < 6
    from_rs(A, INNER[2]); fb = F['bay2']; P_('bay2', 'bay2', '0 / 8 U'); cv.txt['bay1'] = '0 / 8 U'; cv.txt['bay4'] = '0 / 8 U'
    from_rs(A, px((1032, 584, 1116, 620))); fh = F['home']; cv.ink['home'] = put(A, '已归位', fh['f'], C['Text'], fh['ox'], fh['oy']); cv.txt['home'] = '已归位'
    from_rs(A, px((996, 712, 1066, 762))); fv = F['recv']; cv.ink['recv'] = put(A, '8 U', fv['f'], fv['col'], fv['ox'], fv['oy']); cv.txt['recv'] = '收货区 8 U'
    # 8 received ticks (WayfarerHoldPlan298.h:50-53: x = 645 + 4 J, from y 380 up 7, 2.5 wide, amber), plan -> px from the two rules
    # Line(631..774, 259) and Line(642..774, 304) measured on the unloading capture
    cl = px((1080, 0, 0, 0))[0]; colv = un[:, cl].mean(axis=1) - rs[:, cl].mean(axis=1)
    def centroid(ya, yb):
        Y0_, Y1_ = px((0, ya, 0, 0))[1], px((0, yb, 0, 0))[1]; w_ = np.clip(colv[Y0_:Y1_], 0, None); return Y0_ + float((w_ * np.arange(Y1_ - Y0_)).sum() / w_.sum())
    y259, y304 = centroid(625, 650), centroid(672, 696); KP = (y304 - y259) / 45.0; OY = y259 - 259 * KP + 0.5
    rowv = un[int(round(y304)), :].mean(axis=1) - rs[int(round(y304)), :].mean(axis=1); xs_ = np.nonzero(rowv[px((990, 0, 0, 0))[0]:px((1145, 0, 0, 0))[0]] > 6)[0] + px((990, 0, 0, 0))[0]
    OX = (xs_.max() + 1) - 774 * KP
    SS = 8; tick = np.zeros(((int(12 * KP) + 2) * SS, (int(40 * KP) + 2) * SS))
    tx0, ty0 = int(OX + 643 * KP) - 1, int(OY + 372 * KP) - 1
    for J in range(8):
        cxs = (OX + (645 + 4 * J) * KP - tx0) * SS; hw = 1.25 * KP * SS; ya_ = (OY + 373 * KP - ty0) * SS; yb_ = (OY + 380 * KP - ty0) * SS
        tick[int(round(ya_)):int(round(yb_)), int(round(cxs - hw)):int(round(cxs + hw))] = 1
    al = tick.reshape(tick.shape[0] // SS, SS, tick.shape[1] // SS, SS).mean(axis=(1, 3))
    reg = A[ty0:ty0 + al.shape[0], tx0:tx0 + al.shape[1]]; reg[:] = reg * (1 - al[..., None]) + np.array(C['Amber'], float) * al[..., None]
    cv.ink['ticks'] = (tx0, ty0, tx0 + al.shape[1], ty0 + al.shape[0]); cv.txt['ticks'] = '8'
    run['%s hv-unloaded: hold-plan scale from the rules %.3f px/unit (rule y %.1f / %.1f, right end %d)' % (r, KP, y259, y304, xs_.max())] = abs(KP - s * 0.99) < 0.05 * s
    f = F['onb']; head = f['text'].split('12')[0]; x0_ = f['ox'] + f['f'].getlength(head); a2, d2 = f['f'].getmetrics()
    from_rs(A, (int(x0_) - 1, int(f['oy']), int(f['ox'] + f['f'].getlength(f['text'])) + 3, int(f['oy'] + a2 + d2)))
    cv.ink['onboard'] = put(A, '0 / 24 U', f['f'], f['col'], x0_, f['oy']); cv.txt['onboard'] = head + '0 / 24 U'
    cb = px((1240, 905, 1880, 1032)); A[cb[1]:cb[3], cb[0]:cb[2]] = lg[cb[1]:cb[3], cb[0]:cb[2]]
    A[BNEXT[1]:BNEXT[3], BNEXT[0]:BNEXT[2]] = PRIM; caption(cv, BNEXT, '查看新订单', F['btn']['col'], 'btn_next')
    cv.rect(BDEP[0] / s, BDEP[1] / s, BDEP[2] / s, BDEP[3] / s, C['ActionFill'], alpha=0.9, edge=C['ActionEdge']); caption(cv, BDEP, '启航   C', C['Text'], 'btn_depart')
    save(cv, 'hv-unloaded', {'act:next': list(BNEXT), 'act:depart': list(BDEP), 'tab:F2': TAB2})
    # ---- checks on the 启明港 frames
    U = IM['hv-unloaded']
    run['%s hv-unloaded: 查看新订单 is the one primary, 启航 C plain' % r] = amber(U[BNEXT[1] + 4:BNEXT[3] - 4, BNEXT[0] + 4:BNEXT[2] - 4]).mean() > 0.6 and amber(U[BDEP[1] + 2:BDEP[3] - 2, BDEP[0] + 2:BDEP[2] - 2]).mean() < 0.01
    for key, ks in (('hv-unloading', (2, 4)), ('hv-unloaded', (1, 2, 4))):
        n_am = sum(int(amber(IM[key][INNER[k][1]:INNER[k][3], INNER[k][0]:INNER[k][2]]).sum()) for k in ks)
        run['%s %s: empty bays have no fill bar (amber px %d)' % (r, key, n_am)] = n_am == 0
    b1 = px((376, 420, 660, 570))
    run['%s hv-unloading: bay 1 (8 / 8 U, fetched, full bar) is the capture pixel for pixel' % r] = float(np.abs(IM['hv-unloading'][b1[1]:b1[3], b1[0]:b1[2]] - un[b1[1]:b1[3], b1[0]:b1[2]]).max()) == 0
    lv = float(np.abs(U[px((0, 436, 0, 0))[1]:px((0, 472, 0, 0))[1], px((388, 0, 0, 0))[0]:px((474, 0, 0, 0))[0]] - un[px((0, 436, 0, 0))[1]:px((0, 472, 0, 0))[1], px((388, 0, 0, 0))[0]:px((474, 0, 0, 0))[0]]).mean())
    run['%s hv-unloaded: bay-1 label 货位 1 as on the 启明港 capture (mean |d| %.2f)' % (r, lv)] = lv < 3
    lit = int((U[px((0, 340, 0, 0))[1]:px((0, 900, 0, 0))[1], px((1240, 0, 0, 0))[0]:px((1880, 0, 0, 0))[0]].mean(axis=2) > 90).sum())
    run['%s hv-unloaded: right column holds only 装卸 / 已归位 / 已入库 / one bay row (%d bright px below)' % (r, lit)] = lit == 0
    lit = int((IM['hv-unloading'][px((0, 296, 0, 0))[1]:px((0, 900, 0, 0))[1], px((1240, 0, 0, 0))[0]:px((1880, 0, 0, 0))[0]].mean(axis=2) > 90).sum())
    run['%s hv-unloading: one bay row only (%d bright px below it)' % (r, lit)] = lit == 0
    # ================================================================ hv-ledger: 结算 on the native 启明港 ledger (ore-ledger, 最近结算 just after a settlement)
    cv = Canvas(lg, s, {}); A = cv.A
    G = {}
    def G_(key, win, text, faces=FNB, thr=100):
        G[key] = fit(lg, s, win, text, faces, thr=thr); return G[key]
    for key, win, text in (('委托净收', (1080, 186, 1200, 228), '1827 CR'), ('售货损益', (1120, 242, 1200, 284), '0 CR'), ('维修支出', (1110, 298, 1200, 340), '0 CR'),
                           ('已实现', (1080, 354, 1200, 396), '1827 CR'), ('期间净变动', (1750, 186, 1870, 228), '1827 CR'), ('当前余额', (1740, 242, 1870, 284), '4363 CR'),
                           ('当前在船成本', (1790, 298, 1870, 340), '0 CR')):
        G_(key, win, text)
    G_('brs', (366, 412, 575, 442), '收起BR-002 结算单', FNH, thr=120)                                    # the button ink is dimmer at its edges
    worst = max(v['res'] for v in G.values())
    run['%s hv-ledger: %d strings of the native 启明港 ledger fitted (worst residual %.2f)' % (r, len(G), worst)] = worst < 4.0
    blank_digits(cv, 'notice', F['done'], '交付完成 · +', '1827', DONE[2]); cv.txt['notice'] = '交付完成 · +____ CR'
    for key in ('委托净收', '售货损益', '维修支出', '已实现', '期间净变动', '当前余额'):
        g = G[key]; e = g['ex']; erase_glyphs(A, A.copy(), e); right = g['ox'] + g['f'].getlength(g['text'])
        xc = right - g['f'].getlength('CR'); put(A, 'CR', g['f'], C['Text'] if key == '售货损益' else g['col'], xc, g['oy']); a2, _ = g['f'].getmetrics(); w = g['f'].getlength('0000')   # 售货损益: sign unknown -> neutral ink
        blank_line(A, xc - g['f'].getlength(' ') - w, xc - g['f'].getlength(' '), g['oy'] + a2); cv.ink[key] = (int(xc - w), int(g['oy']), int(right), int(g['oy'] + a2)); cv.txt[key] = '____ CR'
    cv.txt['当前在船成本'] = '0 CR'; cv.txt['caption'] = '最近结算'; cv.txt['cash'] = '现金'; cv.txt['hist'] = '展开历史流水'
    relabel(cv, 'brs', G['brs'], '展开BR-003 结算单')                                                               # collapsed by default; BR-003 = serial 3 of the test save
    erase_glyphs(A, A.copy(), px((352, 452, 700, 512)))
    save(cv, 'hv-ledger', {'tab:F3': TAB3})                                                                 # nav / 售货损益 / 流水 / 结算单: staging-main353 ledger hot areas (same layout)
    run['%s hv-ledger: the 结算单 lines are gone (collapsed)' % r] = int((IM['hv-ledger'][px((0, 452, 0, 0))[1]:px((0, 512, 0, 0))[1], px((352, 0, 0, 0))[0]:px((700, 0, 0, 0))[0]].mean(axis=2) > 90).sum()) == 0
    OUT['hot'][r] = hot
    OUT['fits'][r] = {k: {'face': v['face'], 'px': v['px'], 'ox': int(v['ox']), 'oy': int(v['oy']), 'res': round(v['res'], 2), 'col': [int(c) for c in v['col']], 'text': v['text']} for k, v in F.items()}
KEYS = ('nx-loading-why', 'hv-arrive', 'hv-unloading', 'hv-unloading-why', 'hv-unloaded', 'hv-ledger')
for key in KEYS:
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
T = {k: OUT['images']['%s-1080.png' % k]['texts'] for k in KEYS}
run['toasts read exactly the current cause: 还要装 __ U。 (frozen blank base) / 还要卸 8 U。'] = T['nx-loading-why']['toast'] == '还要装 __ U。' and T['hv-unloading-why']['toast'] == '还要卸 8 U。'
run['notices keep their wording with 实收 blank'] = T['hv-unloading']['notice'] == '结算 +____ CR · 卸货中' and T['hv-unloaded']['notice'] == '交付完成 · +____ CR' and T['hv-ledger']['notice'] == '交付完成 · +____ CR'
run['arrive: 货舱 8 / 24 U (MAIN355)'] = T['hv-arrive']['hold'] == '8 / 24 U'
run['unloading: 还要卸 8 U · 1 个货位, row 货位 1 8 U, bays 8 / 0 / 0, 在船 8 / 24 U, 收货区 0 U'] = (T['hv-unloading']['t_left'] == '还要卸 8 U  ·  1 个货位' and T['hv-unloading']['row1'].replace(' ', '') == '●货位18U'
    and [T['hv-unloading']['bay%d' % k] for k in (1, 2, 4)] == ['8 / 8 U', '0 / 8 U', '0 / 8 U'] and T['hv-unloading']['onboard'].replace(' ', '') == '在船8/24U' and T['hv-unloading']['recv'] == '收货区 0 U')
run['unloaded: 装卸 / 已归位 / 已入库 8 U / 货位 1 8 U, bays 0 / 8 U, 收货区 8 U + 8 ticks, 在船 0 / 24 U, 查看新订单 + 启航 C'] = (T['hv-unloaded']['t_unl'] == '装卸' and T['hv-unloaded']['t_phase'] == '已归位'
    and T['hv-unloaded']['t_left'] == '已入库 8 U' and T['hv-unloaded']['row1'] == '✓   货位 1     8 U' and T['hv-unloaded']['bay1'] == T['hv-unloaded']['bay2'] == '0 / 8 U'
    and T['hv-unloaded']['recv'] == '收货区 8 U' and T['hv-unloaded']['ticks'] == '8' and T['hv-unloaded']['onboard'].replace(' ', '') == '在船0/24U'
    and T['hv-unloaded']['btn_next'] == '查看新订单' and T['hv-unloaded']['btn_depart'] == '启航   C' and T['hv-unloaded']['home'] == '已归位')
run['ledger: 最近结算, 实收 / 售货损益 / 维修 / 已实现 / 净变动 / 余额 blank, 在船成本 0 CR, 展开BR-003 结算单'] = (all(T['hv-ledger'][k] == '____ CR' for k in ('委托净收', '售货损益', '维修支出', '已实现', '期间净变动', '当前余额'))
    and T['hv-ledger']['当前在船成本'] == '0 CR' and T['hv-ledger']['brs'] == '展开BR-003 结算单' and T['hv-ledger']['caption'] == '最近结算')
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '设定', '未实测', '实测']
run['player images carry no annotation words'] = not any(w_ in t_ for v_ in OUT['images'].values() for t_ in v_['texts'].values() for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'haven-arrival.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
json.dump(res, open(os.path.join(W, 'hv-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('HV checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
