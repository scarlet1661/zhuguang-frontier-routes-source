# ART-UI-11 MAIN354 r1 · 麦穗清仓后接下一单：比较两份本港委托 → 接取 → 装货 → 启航 (Claude, 2026-11-04). Values wait for the same-save
# 麦穗 order captures (MAIN354 queue); every runtime number is a blank line.
# Installed flow (WayfarerWorkbench298.inl, read only):
#   F2 委托 (Orders299, stage available): list 本港委托, selecting a row shows its detail; 接取委托 (primary).
#   After 接取委托 the same page is 本趟委托 (title) + the order name (Line 22) in the mid column; the detail stays, then 「已接单」 (Line 22)
#   and 一键装货 (act:load, primary; :548-551). LoadFromOrders (:87-95) switches to F3 once the batches are booked.
#   F3 作业 · 装卸 (:754-800): mid 货舱 + hold plan (WayfarerHoldPlan298.h) + 「在船   n / 24 U」; right 本次装货 / 「还要装 N U」 while the cart
#   moves, then 装卸 / 已归位; 启航   C is shown disabled with the reason while busy and becomes the primary when DockReady (:798-800).
# Frames (720p / 1080p, unannotated):
#   nx-orders-a  = 合作社收成回运 selected: rebuilt with the frozen staging-main354 code and required to match its nx-orders byte for byte,
#                  so the sample reuses that file by path.
#   nx-orders-b  = 边境补给 selected: 去向 blank (an open-destination offer goes to the current route destination; the 麦穗 capture's cockpit
#                  display and the test save disagree, so the capture decides), 储运 常温 (catalog), everything else blank.
#   nx-taken-a/b = 本趟委托 · <order> · 已接单 · 一键装货. Title / name line / 已接单 line / button text measured on the native 启明港
#                  「在途委托」 page (portkit<tier> return-stopover-order, same Orders299 code path) and the 石脊 委托 button.
#   nx-loading   = F3 装卸 at the first cart trip: 本次装货 / 还要装 __ U, hold plan with 货位 1 转运中 and the empty bays, 在船 0 / 24 U
#                  (empty hold, test save: capacity 24 = 24 + 4 x hold level 0), 启航 C disabled.
#   nx-ready     = F3 装卸 after the cart returned: 装卸 / 已归位, bays __ / 8 U, 在船 __ / 24 U, 启航 C primary at rest.
# F3 build: the 麦穗 plate (as nx-orders); the left column head (作业 / 装卸 / 维修) and the F2/F3 tabs are copied from the native 石脊 F3
# capture (offers<tier> mine-loading); the mid column UI (货舱, hold plan) is moved as a difference matte (F3 capture minus the 石脊 F2
# capture with its glyphs erased: same seat, same scene, panels nearly opaque), so the 麦穗 scene behind the panel stays. The bays and the
# ready-state button are rebuilt from mine-ready / mine-offer (the ready capture caught the 启航 highlight mid-sweep).
# Usage: python ns_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
K11 = sys.argv[3]
sys.path.insert(0, HERE)
from fitkit import fit, put, erase_glyphs, render
FNH = {w_: HOS % w_ for w_ in ('Medium', 'Regular', 'Bold')}; FNB = {'Barlow': BARLOW}
EVM = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Meadow353', 'shipping')
RUN = {'1080': '20261104-140850-playable273-offers1080-46fd35d3', '720': '20261104-140942-playable273-offers720-e72cb9c8'}
PORTKIT = {'1080': '20261104-130621-playable273-portkit1080-b1f50c08', '720': '20261104-130711-playable273-portkit720-500de6cb'}
LOCAL = [('合作社收成回运', 'meadow_return'), ('边境补给', 'relief'), ('工程物资', 'bulk'), ('医疗专送', 'medical'), ('整批冷链', 'cold_bulk')]
DETAIL = {'meadow_return': {'name': '合作社收成回运', 'dest': '启明港', 'store': '常温'}, 'relief': {'name': '边境补给', 'dest': None, 'store': '常温'}}
MUTED = np.array(C['Muted'], float)
FROZEN354 = os.path.join(K11, 'staging-main354', 'player')


def amber(A): return (np.abs(A[..., 0] - 255) < 40) & (A[..., 1] > 120) & (A[..., 1] < 200) & (A[..., 2] < 110)


def amber_mask(A):                                                                                   # as ps1_build.py
    A = np.asarray(A, float); return (np.abs(A[..., 0] - 255) < 12) & (np.abs(A[..., 1] - 181) < 14) & (np.abs(A[..., 2] - 71) < 18)


def blank_line(A, x0, x1, base): A[int(base) - 1:int(base) + 1, int(x0):int(x1)] = MUTED


def dilate(m, n):
    for _ in range(n):
        e = m.copy(); e[1:] |= m[:-1]; e[:-1] |= m[1:]; e[:, 1:] |= m[:, :-1]; e[:, :-1] |= m[:, 1:]; m = e
    return m


for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'ns_build.py', 'captures': {}, 'fits': {}, 'images': {}, 'hot': {}}
run = {}
for r in ('1080', '720'):
    L = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
    CAP = {'mine-offer': os.path.join(EV, RUN[r], 'mine-offer.png'), 'mine-loading': os.path.join(EV, RUN[r], 'mine-loading.png'),
           'mine-ready': os.path.join(EV, RUN[r], 'mine-ready.png'), 'return-stopover-order': os.path.join(EV, PORTKIT[r], 'return-stopover-order.png'),
           'md-quote': os.path.join(EVM, r, 'md-quote.png'), 'md-ledger': os.path.join(EVM, r, 'md-ledger.png')}
    mo = L(CAP['mine-offer']); quo = L(CAP['md-quote']); led = L(CAP['md-ledger']); s = quo.shape[0] / 1080.0
    ml = L(CAP['mine-loading']); mr = L(CAP['mine-ready']); rso = L(CAP['return-stopover-order'])
    px = lambda b: tuple(int(round(v * s)) for v in b)
    OUT['captures'][r] = {k: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for k, p in CAP.items()}
    # ================================================================ as staging-main354 nx_build.py (unchanged order of operations)
    F = {}
    def F_(key, win, text, faces=FNH, dark=False, thr=100):
        F[key] = fit(mo, s, win, text, faces, dark=dark, thr=thr); return F[key]
    F_('title', (352, 120, 450, 175), '委托'); F_('hdr', (352, 238, 470, 272), '可选委托'); F_('hdrv', (990, 236, 1200, 274), '货量 / 上限 CR')
    names = ['石脊矿料外运', '边境补给', '工程物资', '医疗专送', '整批冷链']; ys = [292, 350, 408, 466, 524]
    for k, (nm, y0) in enumerate(zip(names, ys)): F_('row%d' % k, (400, y0, 580, y0 + 36), nm)
    F_('val0', (1010, 290, 1192, 330), '12 U     1827', FNB)
    F_('dtitle', (1240, 120, 1500, 175), '石脊矿料外运')
    for key, win, text in (('l去向', (1240, 184, 1310, 216), '去向'), ('v去向', (1760, 180, 1870, 220), '启明港'), ('l货量', (1240, 232, 1310, 264), '货量'),
                           ('v货量', (1790, 228, 1870, 268), '12 U'), ('l储运', (1240, 280, 1310, 312), '储运'), ('v储运', (1795, 278, 1870, 314), '常温'),
                           ('l航线风险', (1240, 328, 1360, 361), '航线风险'), ('reason', (1240, 370, 1700, 402), '沿线巡逻稀疏，报酬含 247 CR 风险津贴。'),
                           ('l报酬', (1240, 416, 1310, 448), '报酬'), ('l服务费', (1240, 472, 1335, 504), '服务费'), ('l净收入上限', (1240, 528, 1385, 560), '净收入上限')):
        F_(key, win, text)
    for key, win, text in (('v报酬', (1740, 412, 1870, 455), '1897 CR'), ('v服务费', (1755, 468, 1870, 510), '-70 CR'), ('v净收入上限', (1740, 524, 1870, 566), '1827 CR')):
        F_(key, win, text, FNB)
    worstres = max(v['res'] for v in F.values())
    run['%s: %d strings of the native 石脊 委托 page fitted (worst residual %.2f)' % (r, len(F), worstres)] = worstres < 4.0
    vr = F['val0']['ox'] + F['val0']['f'].getlength('12 U     1827')
    ch = (np.abs(mo - np.array(C['Chosen'], float)).max(axis=2) < 6); rows_c = np.nonzero(ch[px((0, 270, 0, 0))[1]:px((0, 345, 0, 0))[1], px((800, 0, 0, 0))[0]])[0] + px((0, 270, 0, 0))[1]
    selT, selB = int(rows_c.min()), int(rows_c.max()) + 1
    am = amber(mo); bar = np.nonzero(am[selT + 2, px((350, 0, 0, 0))[0]:px((380, 0, 0, 0))[0]])[0] + px((350, 0, 0, 0))[0]
    TAB = px((352, 172, 630, 228)); colp = am[px((0, 900, 0, 0))[1]:, px((1600, 0, 0, 0))[0]]; brows = np.nonzero(colp)[0] + px((0, 900, 0, 0))[1]
    BTN = (px((1249, 0, 0, 0))[0], int(brows.min()), px((1867, 0, 0, 0))[0], int(brows.max()) + 1)
    P = quo.copy()
    sb = px((0, 222, 0, 290)); P[sb[1]:sb[3], px((337, 0, 0, 0))[0]:px((1216, 0, 0, 0))[0]] = led[sb[1]:sb[3], px((337, 0, 0, 0))[0]:px((1216, 0, 0, 0))[0]]
    RX0, RX1 = px((1229, 0, 0, 0))[0], px((1888, 0, 0, 0))[0]
    P[px((0, 176, 0, 0))[1]:px((0, 1046, 0, 0))[1], RX0:RX1] = led[px((0, 176, 0, 0))[1]:px((0, 1046, 0, 0))[1], RX0:RX1]
    hb = px((0, 340, 0, 402)); P[hb[1]:hb[3], RX0:RX1] = quo[hb[1]:hb[3], RX0:RX1]
    eb = []
    eb += erase_glyphs(P, P.copy(), px((346, 112, 1208, 1040))); eb += erase_glyphs(P, P.copy(), px((1240, 112, 1880, 1040)))
    amq = amber_mask(quo); yy, _ = np.nonzero(amq[int(150 * s):, :int(70 * s)]); navTop = int(150 * s) + int(yy.min()); navH = int(yy.max() - yy.min() + 1)
    CAL = {'navTop': navTop, 'navH': navH, 'buttonH': 47 * s, 'buttonBottom': int(1022 * s), 'dy': 0.0}
    bh = navH / s; x0n, x1n = col_x('left'); y0n, y1n = navTop / s, navTop / s + bh
    r0 = (int(round((x0n - 2) * s)), int(round(y0n * s)) - 1, int(round((x1n + 2) * s)), int(round(y1n * s)) + 1)
    NAV = ['交易    1', '委托    2', '升级    3', '船员    4', '账本    5', '补给    6']
    navhot = {('nav:' + c.split()[0]): [int(round((x0n - 1) * s)), int(round((navTop / s + i * (bh + 6)) * s)), int(round((x1n + 1) * s)), int(round((navTop / s + i * (bh + 6) + bh) * s))]
              for i, c in enumerate(NAV)}
    hl = line_h(font('Regular', 17, s)) + 8 * s; dyr = -int(round(hl))                                # the 津贴 line is left out: rows below move up
    fv = F['val0']['f']; a_, _ = fv.getmetrics()

    def dock_canvas():
        """the 麦穗 F2 plate with 委托 selected in the nav (as nx_build)"""
        cv = Canvas(P, s, dict(CAL))
        cv.A[r0[1]:r0[3], r0[0]:r0[2]] = led[r0[1]:r0[3], r0[0]:r0[2]]
        y1 = navTop / s + bh + 6; X0_, Y0_, X1_, Y1_ = int(round((x0n - 1) * s)), int(round(y1 * s)), int(round((x1n + 1) * s)), int(round((y1 + bh) * s))
        erase_glyphs(cv.A, cv.A.copy(), (X0_, Y0_, X1_, Y1_))
        cv.rect(x0n - 1, y1, x1n + 1, y1 + bh, C['Chosen']); cv.rect(x0n - 1, y1, x0n + 3, y1 + bh, C['Amber']); cv.text('委托    2', 'Medium', 19, C['Text'], x0n + 13, y1 + bh / 2, tag='nav:委托')
        return cv

    def P_(cv, key, text, col=None, ox=None, oy=None, fd=None):
        f = (F if fd is None else fd)[key]; cv.ink[key] = put(cv.A, text, f['f'], f['col'] if col is None else col, f['ox'] if ox is None else ox, f['oy'] if oy is None else oy); cv.txt[key] = text

    def right_text(cv, key, text, dy=0):
        f = F[key]; right = f['ox'] + f['f'].getlength(f['text']); P_(cv, key, text, ox=right - f['f'].getlength(text), oy=f['oy'] + dy)

    def right_blank(cv, key, tail, dy=0, ref=None):
        f = F[key if ref is None else ref]; right = f['ox'] + f['f'].getlength(f['text']); ff = f['f']; a2, _ = ff.getmetrics(); x = right
        if tail: x = right - ff.getlength(tail); put(cv.A, tail, ff, f['col'], x, f['oy'] + dy); x -= ff.getlength(' ')
        w = ff.getlength('0000'); blank_line(cv.A, x - w, x, f['oy'] + dy + a2); cv.ink[key] = (int(x - w), int(f['oy'] + dy), int(right), int(f['oy'] + dy + a2 + 2)); cv.txt[key] = ('____ ' + tail).strip()

    def detail(cv, oid):
        d = DETAIL[oid]; P_(cv, 'dtitle', d['name'])
        for lab in ('去向', '货量', '储运', '航线风险'): P_(cv, 'l' + lab, lab)
        for lab in ('报酬', '服务费', '净收入上限'): P_(cv, 'l' + lab, lab, oy=F['l' + lab]['oy'] + dyr)
        if d['dest']: right_text(cv, 'v去向', d['dest'])
        else: right_blank(cv, 'v去向', '')
        right_text(cv, 'v储运', d['store'])
        right_blank(cv, 'v货量', 'U'); right_blank(cv, 'v航线风险', '', ref='v储运', dy=F['l航线风险']['oy'] - F['l储运']['oy'])
        for key in ('v报酬', 'v服务费', 'v净收入上限'): right_blank(cv, key, 'CR', dy=dyr)

    def orders_frame(sel):
        cv = dock_canvas()
        P_(cv, 'title', '委托'); cv.A[TAB[1]:TAB[3], TAB[0]:TAB[2]] = mo[TAB[1]:TAB[3], TAB[0]:TAB[2]]; cv.boxes.append(TAB); cv.txt['tabs'] = '本港委托 / 异地机会'
        P_(cv, 'hdr', '可选委托'); P_(cv, 'hdrv', '货量 / 上限 CR')
        dsel = F['row%d' % sel]['oy'] - F['row0']['oy']
        cv.rect(col_x('mid')[0], (selT + dsel) / s, col_x('mid')[1], (selB + dsel) / s, C['Chosen']); cv.A[selT + dsel:selB + dsel, int(bar.min()):int(bar.max()) + 1] = np.array(C['Amber'], float)
        for k, (nm, oid) in enumerate(LOCAL):
            fr = F['row%d' % k]; oy = fr['oy']; P_(cv, 'row%d' % k, nm, ox=F['row0']['ox'], oy=oy)
            tx0 = int(F['row0']['ox'] - 34 * s); blank_line(cv.A, tx0, tx0 + 18 * s, oy + fr['f'].getmetrics()[0])
            base = F['val0']['oy'] + (oy - F['row0']['oy']) + a_; w4, wsp, wU, w2 = fv.getlength('0000'), fv.getlength('     '), fv.getlength('U'), fv.getlength('00')
            blank_line(cv.A, vr - w4, vr, base); xU = vr - w4 - wsp - wU; put(cv.A, 'U', fv, F['val0']['col'], xU, F['val0']['oy'] + (oy - F['row0']['oy']))
            blank_line(cv.A, xU - fv.getlength(' ') - w2, xU - fv.getlength(' '), base)
            cv.ink['row%d=' % k] = (int(xU - fv.getlength(' ') - w2), int(oy), int(vr), int(base + 2)); cv.txt['row%d=' % k] = '__ U     ____'; cv.txt['row%d:tier' % k] = '__'
        detail(cv, LOCAL[sel][1])
        cv.A[BTN[1]:BTN[3], BTN[0]:BTN[2]] = mo[BTN[1]:BTN[3], BTN[0]:BTN[2]]; cv.boxes.append(BTN); cv.txt['btn'] = '接取委托'
        hot = dict(navhot); tabw = (TAB[2] - TAB[0]) // 2
        hot['tab:local'] = [TAB[0], TAB[1], TAB[0] + tabw - 4, TAB[3]]; hot['tab:away'] = [TAB[0] + tabw + 4, TAB[1], TAB[2], TAB[3]]
        for k, (nm, oid) in enumerate(LOCAL):
            oy = F['row%d' % k]['oy']; hot['order:' + oid] = [int(round(col_x('mid')[0] * s)), int(selT + (oy - F['row0']['oy'])), int(round(col_x('mid')[1] * s)), int(selB + (oy - F['row0']['oy']))]
        hot['act:accept'] = list(BTN); return cv, hot

    # ---- primary button at rest without its caption (the 石脊 委托 page's 接取委托, glyphs filled with the button's own amber)
    G = {}
    def G_(key, img, win, text, faces=FNH, dark=False, thr=100):
        G[key] = fit(img, s, win, text, faces, dark=dark, thr=thr); return G[key]
    G_('btn', mo, (1255, 980, 1380, 1018), '接取委托', dark=True); G_('btnC', mr, (1255, 980, 1365, 1018), ['启航   C', '启航  C', '启航 C'], dark=True)
    bi = mo[BTN[1] + 2:BTN[3] - 2, BTN[0] + 2:BTN[2] - 2]; gm = dilate(bi.mean(axis=2) < 120, 2); amb = np.median(bi[~gm], axis=0)
    flat = float(np.abs(bi[~gm] - amb).max(axis=1).mean())
    run['%s: the primary button is a flat fill (mean deviation %.2f) - caption replaceable' % (r, flat)] = flat < 2.0
    PRIM = mo[BTN[1]:BTN[3], BTN[0]:BTN[2]].copy(); sub = PRIM[2:-2, 2:-2]; sub[gm] = amb
    run['%s: 启航 C caption sits where 接取委托 does (dx %d, dy %d)' % (r, G['btnC']['ox'] - G['btn']['ox'], G['btnC']['oy'] - G['btn']['oy'])] = abs(G['btnC']['ox'] - G['btn']['ox']) <= 1 and abs(G['btnC']['oy'] - G['btn']['oy']) <= 1

    def primary(cv, caption, key):
        cv.A[BTN[1]:BTN[3], BTN[0]:BTN[2]] = PRIM; cv.boxes.append(BTN)
        f = G['btn']; cv.ink[key] = put(cv.A, caption, f['f'], f['col'], f['ox'], f['oy']); cv.txt[key] = caption

    # ---- 本趟委托 (accepted): measured on the native 启明港 在途委托 page
    G_('rs_title', rso, (352, 120, 540, 175), '在途委托'); G_('rs_name', rso, (352, 178, 640, 216), '青禾至石脊食品直运')
    G_('rs_l净收入上限', rso, (1240, 528, 1385, 560), '净收入上限'); G_('rs_status', rso, (1240, 574, 1560, 612), '货物仍在船上，未交付')
    run['%s: 在途委托 title on the 委托 title line (dx %d, dy %d, %s %d px)' % (r, G['rs_title']['ox'] - F['title']['ox'], G['rs_title']['oy'] - F['title']['oy'], G['rs_title']['face'], G['rs_title']['px'])] = (
        abs(G['rs_title']['ox'] - F['title']['ox']) <= 1 and abs(G['rs_title']['oy'] - F['title']['oy']) <= 1 and G['rs_title']['px'] == F['title']['px'])
    run['%s: 净收入上限 on the same line in both captures (dy %d; both carry a 津贴 line)' % (r, G['rs_l净收入上限']['oy'] - F['l净收入上限']['oy'])] = abs(G['rs_l净收入上限']['oy'] - F['l净收入上限']['oy']) <= 1
    dstat = G['rs_status']['oy'] - G['rs_l净收入上限']['oy']

    def taken_frame(oid):
        cv = dock_canvas(); P_(cv, 'title', '本趟委托'); P_(cv, 'mname', DETAIL[oid]['name'], fd={'mname': G['rs_name']})
        detail(cv, oid)
        P_(cv, 'status', '已接单', ox=G['rs_status']['ox'], oy=F['l净收入上限']['oy'] + dyr + dstat, fd={'status': G['rs_status']})
        primary(cv, '一键装货', 'btn'); hot = dict(navhot); hot['act:load'] = list(BTN); return cv, hot

    # ---- F3 作业 · 装卸 on the 麦穗 plate
    H = {}
    def H_(key, img, win, text, faces=FNH, dark=False, thr=100):
        H[key] = fit(img, s, win, text, faces, dark=dark, thr=thr); return H[key]
    H_('r_load', ml, (1240, 118, 1420, 176), '本次装货'); H_('r_left', ml, (1240, 176, 1440, 216), '还要装 12 U')
    H_('r_idle', mr, (1240, 118, 1345, 176), '装卸'); H_('r_back', mr, (1240, 176, 1360, 216), '已归位')
    H_('onb0', ml, (352, 985, 570, 1032), ['在船   0 / 24 U', '在船  0 / 24 U', '在船 0 / 24 U']); H_('onb12', mr, (352, 985, 590, 1032), ['在船   12 / 24 U', '在船  12 / 24 U', '在船 12 / 24 U'])
    H_('bay1', mr, (386, 488, 530, 532), '8 / 8 U'); H_('bay2', mr, (680, 488, 820, 532), '4 / 8 U'); H_('bay4', mr, (386, 655, 530, 699), '0 / 8 U')
    H_('bay2_0', ml, (680, 488, 820, 532), '0 / 8 U')
    worst = max(v['res'] for k, v in list(H.items()) + list(G.items()) if k != 'btnC')
    run['%s: %d strings of the native F3 / 在途委托 / button captures fitted (worst residual %.2f)' % (r, len(H) + len(G) - 1, worst)] = worst < 4.0
    run['%s: the 启航 C caption (caught on the moving highlight, residual %.2f) has the 接取委托 face and size' % (r, G['btnC']['res'])] = (G['btnC']['face'], G['btnC']['px']) == (G['btn']['face'], G['btn']['px'])
    run['%s: bay values share one face and size (%s)' % (r, sorted({(v['face'], v['px']) for k, v in H.items() if k.startswith('bay')}))] = len({(v['face'], v['px']) for k, v in H.items() if k.startswith('bay')}) == 1
    # tabs: the F2 / F3 tab boxes as on the native F3 capture
    tb = px((20, 10, 500, 82)); dd = np.abs(ml[tb[1]:tb[3], tb[0]:tb[2]] - mo[tb[1]:tb[3], tb[0]:tb[2]]).max(axis=2) > 8; ty, tx = np.nonzero(dd)
    TABS = (tb[0] + int(tx.min()) - 2, tb[1] + int(ty.min()) - 2, tb[0] + int(tx.max()) + 3, tb[1] + int(ty.max()) + 3)
    # left column head (作业 / 装卸 / 维修) from the F3 capture; the 麦穗 nav below is erased
    LH = px((34, 108, 324, 286)); LR = px((40, 286, 320, 1040))
    # mid column UI as a difference matte over the 石脊 F2 capture with its glyphs erased
    BANDS = [px((346, 112, 700, 170)), px((346, 368, 1208, 792))]                                      # the title band stops above the 石脊 tab strip (172)
    bgm = mo.copy()
    for b in BANDS: erase_glyphs(bgm, bgm.copy(), b)
    def matte(img):
        M = np.zeros_like(img)
        for b in BANDS:
            d = img[b[1]:b[3], b[0]:b[2]] - bgm[b[1]:b[3], b[0]:b[2]]; keep = np.abs(d).max(axis=2) >= 3; M[b[1]:b[3], b[0]:b[2]] = d * keep[..., None]
        return M
    Ml, Mr = matte(ml), matte(mr); MATS = {'nx-loading': Ml}
    BAYBOX = {1: px((381, 427, 653, 562)), 2: px((674, 427, 960, 562)), 4: px((381, 594, 653, 729))}

    def work_canvas(mat):
        A = P.copy(); A[LH[1]:LH[3], LH[0]:LH[2]] = ml[LH[1]:LH[3], LH[0]:LH[2]]; erase_glyphs(A, A.copy(), LR)
        A[TABS[1]:TABS[3], TABS[0]:TABS[2]] = ml[TABS[1]:TABS[3], TABS[0]:TABS[2]]
        A = A + mat; cv = Canvas(A, s, dict(CAL)); cv.txt['left'] = '作业 / 装卸 / 维修'; cv.txt['tabs'] = '航行 F1 / 靠港 F2 / 作业 F3'; return cv

    def blank_then(cv, key, f, head, tail, ox, oy, wblank):
        """head, a blank line wblank wide on the baseline, tail - one string on one pen line"""
        a2, _ = f['f'].getmetrics(); x = ox
        if head: put(cv.A, head, f['f'], f['col'], x, oy); x += f['f'].getlength(head)
        blank_line(cv.A, x, x + wblank, oy + a2); x += wblank; put(cv.A, tail, f['f'], f['col'], x, oy)
        cv.ink[key] = (int(ox), int(oy), int(x + f['f'].getlength(tail)), int(oy + a2 + 2)); cv.txt[key] = head + '__' + tail

    def loading_frame():
        cv = work_canvas(Ml); cv.txt['mid'] = '货舱 / HOLD PLAN / 货位 1 转运中 / 货位 2、4 0 / 8 U / 货位 3、5 未安装 / 归位点'
        f = H['onb0']; P_(cv, 'onboard', f['text'], fd={'onboard': f})
        P_(cv, 'rtitle', '本次装货', fd={'rtitle': H['r_load']})
        f = H['r_left']; blank_then(cv, 'rsub', f, '还要装 ', ' U', f['ox'], f['oy'], f['f'].getlength('00'))
        cv.A[BTN[1]:BTN[3], BTN[0]:BTN[2]] = ml[BTN[1]:BTN[3], BTN[0]:BTN[2]]; cv.boxes.append(BTN); cv.txt['btn'] = '启航   C'
        return cv, {'act:depart': list(BTN)}

    def ready_frame():
        M = Mr.copy()
        for k, b in BAYBOX.items():
            fb = H['bay%d' % k]; e = fb['ex']; M[e[1]:e[3], e[0]:e[2]] = 0
            am_ = amber(mr[b[1]:b[3], b[0]:b[2]]); sub_ = M[b[1]:b[3], b[0]:b[2]]
            if am_.any():                                                                            # the fill bar, with its soft ends
                by, bx = np.nonzero(am_); sub_[max(0, by.min() - 3):by.max() + 4, max(0, bx.min() - 4):bx.max() + 5] = 0
        MATS['nx-ready'] = M; cv = work_canvas(M); cv.txt['mid'] = '货舱 / HOLD PLAN / 货位 3、5 未安装 / 已归位'
        for k in BAYBOX:
            fb = H['bay%d' % k]; blank_then(cv, 'bay%d' % k, fb, '', ' / 8 U', fb['ox'], fb['oy'], fb['f'].getlength('0'))
        f = H['onb12']; head = f['text'].split('12')[0]; blank_then(cv, 'onboard', f, head, f['text'].split('12')[1], f['ox'], f['oy'], f['f'].getlength('00'))
        P_(cv, 'rtitle', '装卸', fd={'rtitle': H['r_idle']}); P_(cv, 'rsub', '已归位', fd={'rsub': H['r_back']})
        cv.A[BTN[1]:BTN[3], BTN[0]:BTN[2]] = PRIM; cv.boxes.append(BTN); f = G['btnC']
        cv.ink['btn'] = put(cv.A, f['text'], f['f'], f['col'], G['btn']['ox'], G['btn']['oy']); cv.txt['btn'] = f['text']
        return cv, {'act:depart': list(BTN)}

    # ================================================================ frames
    hots = {}
    for key, (cv, hot) in (('nx-orders-a', orders_frame(0)), ('nx-orders-b', orders_frame(1)), ('nx-taken-a', taken_frame('meadow_return')),
                           ('nx-taken-b', taken_frame('relief')), ('nx-loading', loading_frame()), ('nx-ready', ready_frame())):
        name = '%s-%s.png' % (key, r); cv.save(os.path.join(W, 'player', name)); hots[key] = hot
        OUT['images'][name] = {'texts': dict(cv.txt), 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}}
    OUT['hot'][r] = hots; OUT['fits'][r] = {k: {'face': v['face'], 'px': v['px'], 'ox': int(v['ox']), 'oy': int(v['oy']), 'res': round(v['res'], 2), 'col': [int(c) for c in v['col']]}
                                            for k, v in list(F.items()) + list(G.items()) + list(H.items())}
    IM = {k: np.asarray(Image.open(os.path.join(W, 'player', '%s-%s.png' % (k, r))).convert('RGB')).astype(float) for k in hots}
    fa = os.path.join(W, 'player', 'nx-orders-a-%s.png' % r); fz = os.path.join(FROZEN354, 'nx-orders-%s.png' % r)
    run['%s: nx-orders-a rebuilt byte for byte = staging-main354 nx-orders (reused by path)' % r] = sha(fa) == sha(fz)
    d = np.abs(IM['nx-orders-b'] - IM['nx-orders-a']).max(axis=2) > 0; yy, xx = np.nonzero(d)
    lst = (px((336, 0, 0, 0))[0], selT, px((1216, 0, 0, 0))[0], selB + F['row1']['oy'] - F['row0']['oy']); dbox = px((1228, 101, 1888, 1048))
    inside = ((xx >= lst[0]) & (xx < lst[2]) & (yy >= lst[1]) & (yy < lst[3])) | ((xx >= dbox[0]) & (xx < dbox[2]) & (yy >= dbox[1]) & (yy < dbox[3]))
    run['%s: nx-orders-b differs from -a only in the two selected rows and the detail column (%d px)' % (r, int(d.sum()))] = bool(inside.all())
    for key in ('nx-taken-a', 'nx-taken-b'):
        lit = int((IM[key][px((0, 228, 0, 0))[1]:px((0, 1040, 0, 0))[1], px((346, 0, 0, 0))[0]:px((1208, 0, 0, 0))[0]].mean(axis=2) > 90).sum())
        run['%s %s: mid column holds only 本趟委托 and the order name (%d bright px below)' % (r, key, lit)] = lit == 0
        ink = OUT['images']['%s-%s.png' % (key, r)]['ink']
        run['%s %s: 已接单 under 净收入上限, content above 一键装货' % (r, key)] = ink['status'][1] > ink['v净收入上限'][3] and max(b[3] for k_, b in ink.items() if k_ != 'btn' and not k_.startswith('nav')) < BTN[1] - 16 * s
    for key in ('nx-taken-a', 'nx-taken-b', 'nx-ready'):
        run['%s %s: one primary action at rest' % (r, key)] = amber(IM[key][BTN[1] + 4:BTN[3] - 4, BTN[0] + 4:BTN[2] - 4]).mean() > 0.6
    run['%s nx-loading: 启航 C shown disabled (no amber)' % r] = amber(IM['nx-loading'][BTN[1] + 2:BTN[3] - 2, BTN[0] + 2:BTN[2] - 2]).mean() < 0.01
    # F3: copies and matte
    for key, img in (('nx-loading', ml), ('nx-ready', mr)):
        A = IM[key]; M = MATS[key]
        run['%s %s: left column head and tabs = the native F3 capture' % (r, key)] = float(np.abs(A[LH[1]:LH[3], LH[0]:LH[2]] - ml[LH[1]:LH[3], LH[0]:LH[2]]).max()) <= 0.5 and float(np.abs(A[TABS[1]:TABS[3], TABS[0]:TABS[2]] - ml[TABS[1]:TABS[3], TABS[0]:TABS[2]]).max()) <= 0.5
        lit = int((A[LR[1]:LR[3], LR[0]:LR[2]].mean(axis=2) > 90).sum())
        run['%s %s: no 麦穗 nav left below 维修 (%d bright px)' % (r, key, lit)] = lit == 0
        seam = max(float(np.abs(A[LH[3], LH[0]:LH[2]] - A[LH[3] - 1, LH[0]:LH[2]]).mean()), float(np.abs(A[LH[1], LH[0]:LH[2]] - A[LH[1] - 1, LH[0]:LH[2]]).mean()))
        run['%s %s: the copied left head joins the 麦穗 panel (row step %.2f)' % (r, key, seam)] = seam < 3
        ui = np.abs(M).max(axis=2) >= 3; err = float(np.abs(A[ui] - img[ui]).mean())
        run['%s %s: hold plan strokes land on the capture values (mean |d| %.2f over %d px)' % (r, key, err, int(ui.sum()))] = err < 4 and ui.sum() > 2000 * s * s
    am_t = amber_mask(IM['nx-loading'][TABS[1]:TABS[3], TABS[0]:TABS[2]]); cx = np.nonzero(am_t.any(axis=0))[0] + TABS[0]
    run['%s: 作业 F3 tab underlined, 靠港 F2 not (amber x %d-%d)' % (r, cx.min(), cx.max())] = cx.min() > px((296, 0, 0, 0))[0]
    for k, b in BAYBOX.items():
        n_am = int(amber(IM['nx-ready'][b[1]:b[3], b[0]:b[2]]).sum())
        run['%s nx-ready: bay %d has no fill bar (amber px %d)' % (r, k, n_am)] = n_am == 0
        e = H['bay%d' % k]['ex']; ins = IM['nx-ready'][e[3] + 2:b[3] - 4, b[0] + 6:b[2] - 6]; lit = int((np.abs(ins - P[e[3] + 2:b[3] - 4, b[0] + 6:b[2] - 6]).max(axis=2) > 6).sum())
        run['%s nx-ready: bay %d is plain panel below its value (%d px off)' % (r, k, lit)] = lit == 0
    t0 = px((346, 168, 700, 186)); off = int((np.abs(IM['nx-loading'][t0[1]:t0[3], t0[0]:t0[2]] - P[t0[1]:t0[3], t0[0]:t0[2]]).max(axis=2) > 6).sum())
    run['%s: no 石脊 tab edge under 货舱 (%d px off the plate)' % (r, off)] = off == 0
for key in ('nx-orders-a', 'nx-orders-b', 'nx-taken-a', 'nx-taken-b', 'nx-loading', 'nx-ready'):
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
T = {k: OUT['images']['%s-1080.png' % k]['texts'] for k in ('nx-orders-a', 'nx-orders-b', 'nx-taken-a', 'nx-taken-b', 'nx-loading', 'nx-ready')}
run['nx-orders-b: 边境补给 selected; 去向 blank, 储运 常温; units, risk, reward, fee, net blank'] = (T['nx-orders-b']['dtitle'] == '边境补给' and T['nx-orders-b']['v去向'] == '____'
    and T['nx-orders-b']['v储运'] == '常温' and T['nx-orders-b']['v货量'] == '____ U' and T['nx-orders-b']['v航线风险'] == '____' and (T['nx-orders-b']['v报酬'], T['nx-orders-b']['v服务费'], T['nx-orders-b']['v净收入上限']) == ('____ CR',) * 3)
run['nx-taken-a/b: 本趟委托 + order name, the same detail, 已接单, 一键装货'] = all(T[k]['title'] == '本趟委托' and T[k]['mname'] == n and T[k]['dtitle'] == n and T[k]['status'] == '已接单' and T[k]['btn'] == '一键装货'
                                                                          for k, n in (('nx-taken-a', '合作社收成回运'), ('nx-taken-b', '边境补给')))
run['nx-taken-a/b: detail rows equal to the selected offer'] = all(T['nx-taken-' + x][k] == T['nx-orders-' + x][k] for x in 'ab' for k in T['nx-orders-' + x] if k[0] in 'lv' or k == 'dtitle')
ALLOWED = {('nx-loading', 'onboard'), ('nx-loading', 'mid'), ('nx-ready', 'onboard'), ('nx-ready', 'bay1'), ('nx-ready', 'bay2'), ('nx-ready', 'bay4'), ('nx-ready', 'mid'),
           ('nx-loading', 'tabs'), ('nx-ready', 'tabs'), ('nx-loading', 'btn'), ('nx-ready', 'btn')}
digits = [(k, kk, v) for k, t in T.items() for kk, v in t.items() if any(c.isdigit() for c in v) and not kk.startswith('nav:') and (k, kk) not in ALLOWED]
run['no runtime number anywhere (only bay / hold capacities, the empty hold and labels) %s' % digits] = not digits
run['F3 numbers: 在船 0 / 24 U before loading, __ / 24 U and __ / 8 U after'] = (T['nx-loading']['onboard'].replace(' ', '') == '在船0/24U' and T['nx-ready']['onboard'].replace(' ', '') == '在船__/24U'
                                                                              and all(T['nx-ready']['bay%d' % k] == '__ / 8 U' for k in (1, 2, 4)) and T['nx-loading']['rsub'] == '还要装 __ U')
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '设定', '未实测', '实测']
run['player images carry no annotation words'] = not any(w_ in t_ for v_ in OUT['images'].values() for t_ in v_['texts'].values() for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'next-order-r1.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
json.dump(res, open(os.path.join(W, 'ns-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('NS checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
