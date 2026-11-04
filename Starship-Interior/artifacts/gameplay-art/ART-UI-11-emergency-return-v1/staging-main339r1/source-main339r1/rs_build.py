# ART-UI-11 MAIN339 r1 · 石脊落坪后的结果画面 (Claude, 2026-11-03): the moments of 远望临停续运 -> 石脊 where the player sees a result,
# drawn on real installed captures of the same controls and filled with the voyage's own data (BR-001 青禾至石脊食品直运, 8 U food,
# right drive 0.6666 -> 限速, credits 0 before settlement, receipt 1687 / 70 / 1617 from Codex's native Emergency339 run):
#   rs-unload-start  F3 装卸 right after 「交付并卸货」: 本次卸货 · 空车取货 · 还要卸 8 U · 1 个货位, notice 结算 +1617 CR · 卸货中, 在船 8 / 24 U
#   rs-unload-done   F3 after the last trip: 已归位 · 已入库 8 U, 收货区 8 U, 在船 0 / 24 U, notice 交付完成 · +1617 CR, 查看新订单
#   rs-reload-ledger F2 账本 5 after 退出重进 at 石脊矿港: 最近结算 · 委托净收 1617 CR, 当前余额 1617 CR, notice 已载入 · 石脊矿港 · 已停靠
# Bases: the installed F3 unload run (c4-unload-1 / -4, Shipping unload1080 3e3de997 / unload720 fe63afb3, BR-002 at 远望站) and the installed
# F2 ledger (c2-ledger, workbench1080 a31c9fda / workbench720 5a62b091). Same camera, same panels as the supply capture of the kit.
# Methods: every replaced string is first rebuilt in place from its own capture (font, size and pen origin fitted on the old string, ink box
# checked); a hold bay emptied in the run (货位 2) is copied from the frame of the same run where it is empty; 货位 4 never empties in that
# run, so its 「0 / 8 U」 is the luminance matte of 货位 2 moved by the bay offset; the notice boxes are opaque fills, so text there is
# repainted on the sampled fill. The 限速 tab badge (CargoBadge, Workbench298.inl) is added: the right drive is limited (170 < 180).
# Usage: python rs_build.py <游戏 root> <work dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
exec(open(os.path.join(HERE, 'wb_badge.py'), encoding='utf-8').read())                               # tab geometry + 限速 badge
SA = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'ShippingAcceptance')
RUNS = {'1080': (os.path.join(SA, '20261103-012739-playable273-unload1080-3e3de997'), os.path.join(SA, '20261103-012618-playable273-workbench1080-a31c9fda')),
        '720': (os.path.join(SA, '20261103-013000-playable273-unload720-fe63afb3'), os.path.join(SA, '20261103-012916-playable273-workbench720-5a62b091'))}
VOY = {'id': 'BR-001', 'units': 8, 'net': 1617, 'gross': 1687, 'service': 70, 'creditsAfter': 1617, 'capacity': 24, 'bay': 1}
HP = {'origin': (357, 379), 'X': [24, 317, 317, 24, 470], 'Y': [48, 48, 215, 215, 215], 'W': [270, 284, 132, 270, 131], 'H': 133}   # SWayfarerHoldPlan, K = 1
FILL = np.array([19, 33, 40])
for d_ in ('player', 'data', 'rebuild'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'rs_build.py', 'voyage': VOY, 'bases': {}, 'fits': {}, 'images': {}, 'hot': {}}
run = {}


def P(cv, x, y): return x * cv.s, y * cv.s                                    # 1080 units -> px
def bay(j): x0, y0 = HP['origin']; L, T = x0 + HP['X'][j], y0 + HP['Y'][j]; return L, T, L + HP['W'][j], T + HP['H']


def erase_px(cv, X0, Y0, X1, Y1):
    X0, Y0, X1, Y1 = int(X0), int(Y0), int(X1), int(Y1)
    top, bot = cv.A[Y0 - 1, X0:X1].copy(), cv.A[Y1, X0:X1].copy(); t = ((np.arange(Y0, Y1) - (Y0 - 1)) / (Y1 - Y0 + 1))[:, None, None]
    cv.A[Y0:Y1, X0:X1] = top[None] * (1 - t) + bot[None] * t; cv.boxes.append((X0, Y0, X1, Y1))


def fill_px(cv, X0, Y0, X1, Y1, col):
    X0, Y0, X1, Y1 = int(X0), int(Y0), int(X1), int(Y1); cv.A[Y0:Y1, X0:X1] = col; cv.boxes.append((X0, Y0, X1, Y1))


def ink_box(A, X0, Y0, X1, Y1, thr=120):
    m = np.asarray(A, float)[int(Y0):int(Y1), int(X0):int(X1)].mean(axis=2) > thr; yy, xx = np.nonzero(m)
    return (int(X0) + xx.min(), int(Y0) + yy.min(), int(X0) + xx.max(), int(Y0) + yy.max())


def render(text, f):
    """ink bbox of text drawn with pen origin (0, 0) and the alpha image (origin at pad)"""
    w = int(f.getlength(text)) + 40; a, d = f.getmetrics(); im = Image.new('L', (w, a + d + 40), 0); ImageDraw.Draw(im).text((20, 20), text, font=f, fill=255)
    al = np.asarray(im, float) / 255.0; yy, xx = np.nonzero(al > 0.5); return (xx.min() - 20, yy.min() - 20, xx.max() - 20, yy.max() - 20), al


def put(cv, text, f, color, ox, oy, tag):
    """draw text with its pen origin at (ox, oy) px"""
    bb, al = render(text, f); X0, Y0 = int(round(ox)) - 20, int(round(oy)) - 20; h, w = al.shape
    cv.A[Y0:Y0 + h, X0:X0 + w] = cv.A[Y0:Y0 + h, X0:X0 + w] * (1 - al[..., None]) + np.array(color, float) * al[..., None]
    ink = (int(round(ox)) + bb[0], int(round(oy)) + bb[1], int(round(ox)) + bb[2], int(round(oy)) + bb[3]); cv.ink[tag] = ink; cv.txt[tag] = text; return ink


def fit(capA, box, old, cands, s, align='left', thr=120):
    """pick the (face, px) whose rendering of the old string matches the captured ink box; return font, pen origin, deviation"""
    cb = ink_box(capA, *[v * s for v in box], thr=thr); best = None
    for face, px in cands:
        f = ImageFont.truetype(BARLOW if face == 'Barlow' else HOS % face, px); bb, _ = render(old, f)
        err = abs((bb[2] - bb[0]) - (cb[2] - cb[0])) + abs((bb[3] - bb[1]) - (cb[3] - cb[1]))
        if best is None or err < best[0]: best = (err, face, px, f, bb)
    err, face, px, f, bb = best
    oy = cb[1] - bb[1]; ox = cb[0] - bb[0] if align == 'left' else cb[2] - bb[2]
    return {'font': f, 'face': face, 'px': px, 'ox': ox, 'oy': oy, 'cap': cb, 'err': int(err), 'adv': f.getlength(old)}


def retext(cv, capA, box, old, new, cands, color, tag, align='left', erase='interp', pad=3, thr=120, fillcol=None, oldcolor=None):
    """rebuild `old` in place and keep the font / size / pen origin (+-1 px) whose rebuild differs least from the capture, pixel by pixel;
    then erase it and draw `new` from the same pen origin (left) or the same ink right edge (right-aligned values)"""
    oldcolor = color if oldcolor is None else oldcolor
    cb = ink_box(capA, *[v * cv.s for v in box], thr=thr); ex = (cb[0] - pad, cb[1] - pad, cb[2] + pad + 1, cb[3] + pad + 1)
    clear = (erase_px if erase == 'interp' else (lambda c, *b: fill_px(c, *b, fillcol)))
    probe = Canvas(capA, cv.s, cv.cal); clear(probe, *ex); E = probe.A.copy(); CAP = np.asarray(capA, float); reg = (slice(ex[1], ex[3]), slice(ex[0], ex[2]))
    scored = []
    for face, px in cands:
        f = ImageFont.truetype(BARLOW if face == 'Barlow' else HOS % face, px); bb, _ = render(old, f)
        scored.append((abs((bb[2] - bb[0]) - (cb[2] - cb[0])) + abs((bb[3] - bb[1]) - (cb[3] - cb[1])), face, px, f, bb))
    m = min(x[0] for x in scored); best = None
    for err, face, px, f, bb in [x for x in scored if x[0] <= m + 2]:
        oy0 = cb[1] - bb[1]; ox0 = cb[0] - bb[0] if align == 'left' else cb[2] - bb[2]
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                probe.A = E.copy(); ink = put(probe, old, f, oldcolor, ox0 + dx, oy0 + dy, 'p'); resid = float(np.abs(probe.A[reg] - CAP[reg]).mean())
                if best is None or resid < best[0]: best = (resid, face, px, f, ox0 + dx, oy0 + dy, ink)
    resid, face, px, f, ox, oy, rb = best
    OUT['fits'].setdefault(cv.r, {})[tag] = {'old': old, 'new': new, 'face': face, 'px': px, 'capInk': list(map(int, cb)), 'rebuildInk': list(map(int, rb)),
                                            'inkDevPx': int(max(abs(a - b) for a, b in zip(cb, rb))), 'meanAbsResidual': round(resid, 2)}
    clear(cv, *ex)
    if new:
        if align == 'right': ox = ox + render(old, f)[0][2] - render(new, f)[0][2]
        put(cv, new, f, color, ox, oy, tag)
    return {'font': f, 'face': face, 'px': px, 'ox': ox, 'oy': oy, 'cap': cb}


def matte_move(cv, src, sbox, dx, dy, ink=(233, 239, 237)):
    """move light-on-dark text from src box (px) by (dx, dy) px as a luminance matte over cv's (already erased) background"""
    X0, Y0, X1, Y1 = [int(v) for v in sbox]; S = np.asarray(src, float)[Y0:Y1, X0:X1]
    top, bot = S[0], S[-1]; t = (np.arange(Y1 - Y0) / (Y1 - Y0 - 1))[:, None, None]; bg = top[None] * (1 - t) + bot[None] * t
    lum = lambda a: a @ np.array([0.299, 0.587, 0.114]); inkv = np.array(ink, float)
    al = np.clip((lum(S) - lum(bg)) / (lum(inkv[None, None]) - lum(bg)), 0, 1)[..., None]
    TX0, TY0 = X0 + int(round(dx)), Y0 + int(round(dy)); T = cv.A[TY0:TY0 + (Y1 - Y0), TX0:TX0 + (X1 - X0)]
    cv.A[TY0:TY0 + (Y1 - Y0), TX0:TX0 + (X1 - X0)] = T * (1 - al) + inkv * al; cv.boxes.append((TX0, TY0, TX0 + X1 - X0, TY0 + Y1 - Y0))


def empty_bay4(cv, src_empty_bay2):
    """货位 4 -> 「0 / 8 U」 without bar: erase its count and bar, then move the empty 货位 2 count of the same run by the bay offset"""
    s = cv.s; L4, T4, R4, B4 = bay(3); L2, T2, R2, B2 = bay(1)
    erase_px(cv, (L4 + 6) * s, (T4 + 48) * s, (R4 - 6) * s, (T4 + 112) * s); erase_px(cv, (L4 + 6) * s, (B4 - 17) * s, (R4 - 6) * s, (B4 - 3) * s)
    matte_move(cv, src_empty_bay2, ((L2 + 8) * s, (T2 + 50) * s, (L2 + 150) * s, (T2 + 110) * s), (L4 - L2) * s, (T4 - T2) * s)


MED = [('Medium', p) for p in range(10, 46)] + [('Regular', p) for p in range(10, 46)]
BOLD = [('Bold', p) for p in range(14, 50)]; BAR_ = [('Barlow', p) for p in range(14, 46)]
for r, (urun, lrun) in RUNS.items():
    U1 = np.asarray(Image.open(os.path.join(urun, 'c4-unload-1.png')).convert('RGB')); U4 = np.asarray(Image.open(os.path.join(urun, 'c4-unload-4.png')).convert('RGB'))
    LG = np.asarray(Image.open(os.path.join(lrun, 'c2-ledger.png')).convert('RGB')); s = U1.shape[0] / 1080.0
    OUT['bases'][r] = {n: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for n, p in
                       (('c4-unload-1', os.path.join(urun, 'c4-unload-1.png')), ('c4-unload-4', os.path.join(urun, 'c4-unload-4.png')), ('c2-ledger', os.path.join(lrun, 'c2-ledger.png')))}
    cal = {'dy': 0.0}
    # ================= rs-unload-start (from c4-unload-1)
    cv = Canvas(U1, s, cal); cv.r = r
    L2, T2, R2, B2 = bay(1)                                                      # 货位 2: the same run has it empty in c4-unload-4 -> copy that region
    Y0_, Y1_, X0_, X1_ = int((T2 + 40) * s), int((B2 - 3) * s), int((L2 + 4) * s), int((R2 - 4) * s)
    cv.A[Y0_:Y1_, X0_:X1_] = U4[Y0_:Y1_, X0_:X1_]; cv.boxes.append((X0_, Y0_, X1_, Y1_))
    empty_bay4(cv, U4)
    retext(cv, U1, (1244, 212, 1700, 254), '还要卸 20 U  ·  3 个货位', '还要卸 8 U  ·  1 个货位', MED, C['Text'], 'right:pending')
    erase_px(cv, 1244 * s, 293 * s, 1700 * s, 372 * s)                           # the 货位 2 and 货位 4 rows (only 货位 1 carries this cargo)
    retext(cv, U1, (352, 985, 760, 1032), '在船   24 / 24 U', '在船   8 / 24 U', MED, C['Text'], 'mid:onboard')
    retext(cv, U1, (812, 938, 1060, 972), '结算 +1630 CR · 卸货中', '结算 +%d CR · 卸货中' % VOY['net'], MED, C['Text'], 'toast:settled', erase='fill',
           fillcol=np.asarray(U1, float)[int(940 * s), int(780 * s)], pad=2)
    badge(cv)
    starts = cv
    # ================= rs-unload-done (from c4-unload-4)
    cv = Canvas(U4, s, cal); cv.r = r
    empty_bay4(cv, U4)
    x0, y0 = HP['origin']
    erase_px(cv, (x0 + 645 + 4 * VOY['units'] - 2) * s, (y0 + 370) * s, (x0 + 645 + 4 * 20 + 2) * s, (y0 + 383) * s)    # 收货区 bars 9..20 (one per U received)
    retext(cv, U4, (x0 + 640, y0 + 333, x0 + 735, y0 + 368), '20 U', '%d U' % VOY['units'], MED, C['Text'], 'hold:received')
    retext(cv, U4, (1244, 212, 1700, 254), '已入库 20 U', '已入库 %d U' % VOY['units'], MED, C['Text'], 'right:received')
    erase_px(cv, 1244 * s, 293 * s, 1700 * s, 372 * s)
    retext(cv, U4, (352, 985, 760, 1032), '在船   4 / 24 U', '在船   0 / 24 U', MED, C['Text'], 'mid:onboard')
    if r == '1080':
        retext(cv, U4, (826, 938, 1047, 972), '交付完成 · +1630 CR', '交付完成 · +%d CR' % VOY['net'], MED, C['Text'], 'toast:delivered', erase='fill',
               fillcol=np.asarray(U4, float)[int(940 * s), int(795 * s)], pad=2)
    else:                                                                        # at 720p the installed notice wraps 「CR」 to a second line
        retext(cv, U4, (838, 915, 1030, 943), '交付完成 · +1630', '交付完成 · +%d' % VOY['net'], MED, C['Text'], 'toast:delivered', erase='fill',
               fillcol=np.asarray(U4, float)[int(912 * s), int(795 * s)], pad=2)
        cv.txt['toast:delivered'] = '交付完成 · +%d CR' % VOY['net']               # the captured second line 「CR」 stays
    badge(cv)
    done = cv
    # ================= rs-reload-ledger (from c2-ledger)
    cv = Canvas(LG, s, cal); cv.r = r
    BAR = (np.abs(LG[..., 0].astype(int) - 255) < 12) & (np.abs(LG[..., 1].astype(int) - 181) < 14) & (np.abs(LG[..., 2].astype(int) - 71) < 18)
    yy, _ = np.nonzero(BAR[int(150 * s):, :int(70 * s)]); top4 = int(150 * s) + int(yy.min()); navH = int(yy.max() - yy.min() + 1)
    cal = {'dy': 0.0, 'navTop': top4 + navH + 6 * s, 'navH': navH}; cv.cal = cal          # the 账本 row (index 4) fixes the grid; row 5 follows
    retext(cv, LG, (50, 116, 320, 176), '启明港', '石脊矿港', BOLD, C['Text'], 'left:port')
    erase_px(cv, 50 * s, 176 * s, 312 * s, 545 * s)
    nav_rows(cv, ['交易    1', '委托    2', '升级    3', '船员    4', '账本    5', '补给    6'], '账本    5')
    retext(cv, LG, (352, 118, 1100, 178), '首趟工业运输', '最近结算', BOLD, C['Text'], 'mid:title')
    for (y0b, y1b, old, new, oc, col) in ((182, 230, '2960 CR', '%d CR' % VOY['net'], C['Good'], C['Good']), (238, 286, '-52 CR', '0 CR', C['Loss'], C['Good']),
                                          (350, 398, '2908 CR', '%d CR' % VOY['net'], C['Text'], C['Text'])):
        retext(cv, LG, (900, y0b, 1202, y1b), old, new, BAR_, col, 'mid:' + old, align='right', thr=90, oldcolor=oc)
    retext(cv, LG, (365, 410, 900, 444), '展开BR-002 结算单', '展开%s 结算单' % VOY['id'], MED, C['Text'], 'mid:bill')
    for (y0b, y1b, old, new) in ((182, 230, '2662 CR', '%d CR' % VOY['creditsAfter']), (238, 286, '2662 CR', '%d CR' % VOY['creditsAfter']), (294, 342, '246 CR', '0 CR')):
        retext(cv, LG, (1600, y0b, 1872, y1b), old, new, BAR_, C['Text'], 'right:%d' % y0b, align='right', thr=90)
    # the 已载入 notice: the box is an opaque fill; it widens by the extra character, both halves move out by half of it
    F = fit(LG, (900, 938, 975, 972), '启明港', MED, s); wide = F['font'].getlength('石脊矿港') - F['font'].getlength('启明港'); h2 = wide / 2
    rows = np.nonzero(np.abs(LG[int(900 * s):int(1000 * s), int(900 * s)].astype(int) - FILL).sum(axis=1) < 8)[0] + int(900 * s)
    cols = np.nonzero(np.abs(LG[int(955 * s), int(700 * s):int(1250 * s)].astype(int) - FILL).sum(axis=1) < 8)[0] + int(700 * s)
    bx0, bx1, by0, by1 = cols.min() - 1, cols.max() + 2, rows.min() - 1, rows.max() + 2      # box incl. its 1 px edge
    split_l, split_r = int(F['cap'][0] - 6 * s), int(F['cap'][2] + 7 * s)                        # around 「启明港」
    old = np.asarray(LG, float).copy(); nl, nr = int(round(bx0 - h2)), int(round(bx1 + h2))
    cv.A[by0:by1, nl:nl + (split_l - bx0)] = old[by0:by1, bx0:split_l]                          # left half, moved left
    cv.A[by0:by1, nr - (bx1 - split_r):nr] = old[by0:by1, split_r:bx1]                           # right half, moved right
    mid0, mid1 = nl + (split_l - bx0), nr - (bx1 - split_r)
    cv.A[by0:by1, mid0:mid1] = old[by0:by1, split_l:split_l + 1]                                 # the middle: one text-free column of the box, repeated
    cv.boxes.append((nl, by0, nr, by1))
    put(cv, '石脊矿港', F['font'], C['Text'], F['ox'] - h2, F['oy'], 'toast:port')
    OUT['fits'].setdefault(r, {})['toast:port'] = {'old': '启明港', 'new': '石脊矿港', 'face': F['face'], 'px': F['px'], 'inkErrPx': F['err'], 'boxWidenPx': round(wide, 1)}
    badge(cv)
    ledger = cv
    # ================= save + checks
    for nm, base in (('c4-unload-1', U1), ('c4-unload-4', U4), ('c2-ledger', LG)):
        dv = tab_check(base, s); OUT.setdefault('tabs', {}).setdefault(r, {})[nm] = dv
        run['%s %s: tab labels sit where the badge geometry predicts (within 3 px)' % (r, nm)] = max(abs(v) for d in dv for v in d) <= 3
    for key, cv_, base in (('rs-unload-start', starts, U1), ('rs-unload-done', done, U4), ('rs-reload-ledger', ledger, LG)):
        name = '%s-%s.png' % (key, r); dst = os.path.join(W, 'player', name); cv_.save(dst)
        img = np.asarray(Image.open(dst).convert('RGB')).astype(int); changed = np.abs(img - base.astype(int)).max(axis=2) > 0
        allowed = np.zeros(changed.shape, bool)
        for X0, Y0, X1, Y1 in cv_.boxes: allowed[max(0, Y0):Y1, max(0, X0):X1] = True
        for t, (X0, Y0, X1, Y1) in cv_.ink.items(): allowed[Y0 - 3:Y1 + 4, X0 - 3:X1 + 4] = True
        run['%s: only the edited controls differ from the capture' % name] = int((changed & ~allowed).sum()) == 0
        OUT['images'][name] = {'ink': {k_: list(map(int, b)) for k_, b in cv_.ink.items()}, 'texts': dict(cv_.txt), 'changedPx': int(changed.sum())}
    for tag, f_ in OUT['fits'][r].items():
        if 'inkDevPx' in f_: run['%s %s: the old string rebuilds on its capture within 2 px (residual %.1f)' % (r, tag, f_['meanAbsResidual'])] = f_['inkDevPx'] <= 2 and f_['meanAbsResidual'] < 8
        else: run['%s %s: notice font fitted within 2 px' % (r, tag)] = f_['inkErrPx'] <= 2
    # the 查看新订单 primary on the done frame (hot area for the sample)
    am = (np.abs(U4[..., 0].astype(int) - 255) < 12) & (np.abs(U4[..., 1].astype(int) - 181) < 14) & (np.abs(U4[..., 2].astype(int) - 71) < 18)
    yy, xx = np.nonzero(am[int(880 * s):, int(1200 * s):]); OUT['hot'][r] = {'rs-unload-done': {'neworders': [int(1200 * s) + int(xx.min()), int(880 * s) + int(yy.min()),
                                                                                                         int(1200 * s) + int(xx.max()) + 1, int(880 * s) + int(yy.max()) + 1]}}
for k_ in ('rs-unload-start', 'rs-unload-done', 'rs-reload-ledger'):
    a, b = OUT['images']['%s-720.png' % k_]['texts'], OUT['images']['%s-1080.png' % k_]['texts']
    run['%s: 720p and 1080p carry the same strings' % k_] = a == b
TX = {k_: ' | '.join(v['texts'].values()) for k_, v in OUT['images'].items()}
run['voyage data: 8 U, +1617 CR, BR-001, 石脊矿港, 限速 on every frame'] = all('限速' in TX['%s-%s.png' % (k_, r)] for k_ in ('rs-unload-start', 'rs-unload-done', 'rs-reload-ledger') for r in RUNS) and \
    '还要卸 8 U' in TX['rs-unload-start-1080.png'] and '+1617 CR' in TX['rs-unload-start-1080.png'] and '已入库 8 U' in TX['rs-unload-done-1080.png'] and '+1617 CR' in TX['rs-unload-done-1080.png'] \
    and 'BR-001' in TX['rs-reload-ledger-1080.png'] and '石脊矿港' in TX['rs-reload-ledger-1080.png'] and '1617 CR' in TX['rs-reload-ledger-1080.png']
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试']
run['player images carry no annotation words'] = not any(w_ in t for t in TX.values() for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'shiji.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
json.dump(res, open(os.path.join(W, 'rs-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RS checks', len(run), 'passed', res['passed'], [k_ for k_, v_ in run.items() if not v_])
for r in RUNS:
    for tag, f_ in OUT['fits'][r].items(): print(r, tag, {k_: f_[k_] for k_ in f_ if k_ not in ('old', 'new')})
