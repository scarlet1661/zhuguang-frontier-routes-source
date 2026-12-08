# ART-UI-11 MAIN357 r2 · 远望站 (Claude, 2026-11-05): E358-01 / E358-02 on the Sale358 originals, then the main flow 清仓卸货 → 搬运车归位 →
# 比较下一份委托 → 接单装货. Unannotated, 720p / 1080p.
# Sale358 (ART-UI-11-sale-main358-review.json, 13:28; originals-for-claude.json, 42 images, SHA checked): the sale at 远望站 in two save
# branches - whole (8 U at once: 669 CR, balance 4943) and split (4 U 348 CR -> 4622, then 4 U 321 CR -> 4943) - with the busy receipt
# (both buttons disabled, 装卸进行中 toast), the F3 unloading from 货位 4, the cart returning, the returned receipt (sold out: 买入 primary,
# 卖出 disabled; 4 U left: 卖出 primary) and the 本期账本 (0 / 72 / 0 / 72, 72 / 4943 / 0; E358-01).
# Derived here (plain state = the original with its toast box taken back from a sibling original of the same page, checked around the box):
#   d-sw-sold, d-sw-unloading, d-ss-sold, d-ss-unloading, d-ss-rest; d-sw-returning-why = the cart returning with the native
#   搬运车归位后可启航。 toast box of the Orders357 启明港 original. No digit is drawn on an original (MAIN358 user rule).
# 委托 at 远望站 (installed code, read only): the stage is available, the 本港委托 list is acceptable at once with 边境补给 selected
#   (order_key relief); rows = contracts without a fixed origin, acceptable first in catalog order (Catalog.cpp:23-34): 边境补给 12 U,
#   工程物资 20 U, 医疗专送 4 U, 整批冷链 12 U, then 温室循环泵补给 8 U (region supply full); 去向 = Other(dock) = 启明港; service 70.
#   Reward, net limit and route grade depend on the route grade: blank. Plates: the native 麦穗 list / relief 已接单 page with the
#   远望站 header and top band of the Sale358 idle original; the five rows are the native glyphs of the same contracts on the 启明港
#   eight-order original (coverage composited), the grade mark left out. Only 边境补给 gets a detail page (the native relief one).
# Usage: python rl_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os, shutil
HERE =os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
K11 = sys.argv[3]
sys.path.insert(0, HERE)
from fitkit import fit, put, erase_glyphs, erase
FNH = {w_: HOS % w_ for w_ in ('Medium', 'Regular', 'Bold')}; FNB = {'Barlow': BARLOW}
UL = os.path.join(ROOT, 'Starship-Unreal-Lab'); R7 = os.path.join(UL, 'Automation', 'Evidence', 'Orders357', 'shipping-r7')
REV = os.path.join(UL, 'Docs', 'ArtContracts', 'ART-UI-11-sale-main358-review.json'); RV = json.load(open(REV, encoding='utf-8'))
V = RV['native']['values']
assert RV['packageSha256sums'].startswith('fe61b3a7') and [e['id'] for e in RV['nextRevision']] == ['E358-01', 'E358-02'] and not RV['blockingAuthorRepairs']
assert (V['whole']['received'], V['whole']['creditsAfter'], [x['received'] for x in V['split']], [x['creditsAfter'] for x in V['split']]) == (669, 4943, [348, 321], [4622, 4943])
OL = os.path.join(UL, 'Automation', 'Evidence', 'Sale358', 'originals-for-claude.json'); ORIG = {k.replace('\\', '/'): v for k, v in json.load(open(OL, encoding='utf-8'))['images'].items()}
assert len(ORIG) == 42
H1 = {t: json.load(open(os.path.join(K11, 'staging-main357r1', 'data', 'sale-trip-states.json'), encoding='utf-8'))['hot'][t] for t in ('720', '1080')}
H6 = {t: json.load(open(os.path.join(K11, 'staging-main356r1', 'data', 'next-order-states.json'), encoding='utf-8'))['hot'][t] for t in ('720', '1080')}
SW = ['arrive', 'quote-all', 'sold-first', 'unloading-first', 'returning-first', 'idle-first', 'ledger', 'history']
SS = ['arrive', 'quote-all', 'quote-part', 'sold-first', 'unloading-first', 'returning-first', 'idle-first', 'quote-rest', 'sold-rest', 'returning-rest', 'sold-all', 'ledger', 'history']
MUTED = np.array(C['Muted'], float)
def blank_line(A, x0, x1, base): A[int(base) - 1:int(base) + 1, int(round(x0)):int(round(x1))] = MUTED
def amber(A): return (np.abs(A[..., 0] - 255) < 40) & (A[..., 1] > 120) & (A[..., 1] < 200) & (A[..., 2] < 110)
OUT = {'generator': 'rl_build.py', 'review': {'path': os.path.relpath(REV, ROOT).replace('\\', '/'), 'sha256': sha(REV)},
       'originalsList': {'path': os.path.relpath(OL, ROOT).replace('\\', '/'), 'sha256': sha(OL)}, 'captures': {}, 'fits': {}, 'images': {}, 'hot': {}}; run = {}
os.makedirs(os.path.join(W, 'player'), exist_ok=True)
L = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
def wr(A, name): Image.fromarray(np.clip(np.round(A), 0, 255).astype(np.uint8)).save(os.path.join(W, 'player', name))
for r in ('1080', '720'):
    s = int(r) / 1080.0; px = lambda b: tuple(int(round(v * s)) for v in b)
    I = {}
    # ---- the Sale358 originals, byte copies
    for pre, br, names in (('sw-', 'whole', SW), ('ss-', 'split', SS)):
        for n in names:
            rel = 'Automation/Evidence/Sale358/shipping-r2/%s/%s/sv-%s.png' % (r, br, n); p = os.path.join(UL, rel); want = ORIG[rel]
            run['%s: %s%s is the original listed for Claude (SHA %s…)' % (r, pre, n, want[:8])] = sha(p) == want
            shutil.copyfile(p, os.path.join(W, 'player', '%s%s-%s.png' % (pre, n, r))); I[pre + n] = L(p)
            OUT['images']['%s%s-%s.png' % (pre, n, r)] = {'native': rel, 'sha256': want}
    CAP = {k: os.path.join(R7, r, 'meadow_return', k + '.png') for k in ('hv-returning-why', 'hv-unloaded', 'nx-orders-b', 'hv-next-orders')}
    CAP['r-nx-taken'] = os.path.join(R7, r, 'relief', 'nx-taken.png')
    for k, p in CAP.items(): I[k] = L(p)
    OUT['captures'][r] = {k: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for k, p in CAP.items()}
    TW = px((560, 820, 1214, 960))
    def toast_box(a, b):
        d = np.abs(a - b).max(axis=2) > 12; yy, xx = np.nonzero(d[TW[1]:TW[3], TW[0]:TW[2]]); m = int(round(3 * s))
        return (TW[0] + int(xx.min()) - m, TW[1] + int(yy.min()) - m, TW[0] + int(xx.max()) + 1 + m, TW[1] + int(yy.max()) + 1 + m)
    def ring(a, b, bx, k=None):
        k = k or int(round(8 * s)); m = np.zeros(a.shape[:2], bool); m[bx[1] - k:bx[3] + k, bx[0] - k:bx[2] + k] = True; m[bx[1]:bx[3], bx[0]:bx[2]] = False; return float(np.abs(a - b)[m].mean())
    def derive(name, base, src, toast_from, toast_vs, why):
        bx = toast_box(I[toast_from], I[toast_vs]); out = I[base].copy(); out[bx[1]:bx[3], bx[0]:bx[2]] = I[src][bx[1]:bx[3], bx[0]:bx[2]]; rg = ring(I[base], I[src], bx)
        I[name] = out; wr(out, '%s-%s.png' % (name, r))
        OUT['images']['%s-%s.png' % (name, r)] = {'derived': why, 'base': base, 'box': [int(v) for v in bx], 'from': src, 'ringDiff': round(rg, 3)}
        run['%s: %s = %s with the toast box %s from %s (the two agree around it, |d| %.2f)' % (r, name, base, [int(v) for v in bx], src, rg)] = rg < 1.5 and (bx[2] - bx[0]) < 520 * s
    derive('d-sw-sold', 'sw-sold-first', 'sw-idle-first', 'sw-sold-first', 'sw-idle-first', 'sold out, cart busy, without the 装卸进行中 toast')
    derive('d-sw-unloading', 'sw-unloading-first', 'sw-returning-first', 'sw-unloading-first', 'sw-returning-first', 'unloading 货位 4, without the 还要卸 8 U。 toast')
    derive('d-ss-sold', 'ss-sold-first', 'ss-idle-first', 'ss-sold-first', 'ss-idle-first', '4 U sold, cart busy, without the 装卸进行中 toast')
    derive('d-ss-unloading', 'ss-unloading-first', 'ss-returning-first', 'ss-unloading-first', 'ss-returning-first', 'unloading 4 U, without the 还要卸 4 U。 toast')
    derive('d-ss-rest', 'ss-sold-rest', 'ss-sold-all', 'ss-sold-rest', 'ss-sold-all', 'the rest sold, cart busy, without the 装卸进行中 toast')
    derive('d-sw-returning-why', 'sw-returning-first', 'hv-returning-why', 'hv-returning-why', 'hv-unloaded', 'the cart returning with the native 搬运车归位后可启航。 toast box (启明港 original)')
    OUT['images']['d-sw-returning-why-%s.png' % r]['toast'] = '搬运车归位后可启航。'
    F = {}; MISS = []
    def F_(key, img, win, text, faces=FNH, thr=100, dark=False):
        try: F[key] = fit(I[img], s, win, text, faces, dark=dark, thr=thr); return F[key]
        except (AssertionError, ValueError) as e_: MISS.append((key, img, win, text, repr(e_)[:80]))
    for k, (win, t) in {'n1': ((366, 292, 560, 326), '合作社收成回运'), 'n2': ((366, 350, 480, 384), '边境补给'), 'n3': ((366, 408, 480, 442), '工程物资'), 'n5': ((366, 524, 480, 558), '整批冷链'),
                        'u1': ((1040, 294, 1100, 330), '8 U'), 'u2': ((1020, 352, 1100, 388), '12 U'), 'u3': ((1010, 410, 1100, 446), '20 U'), 'u4': ((1040, 468, 1100, 504), '4 U'),
                        'u5': ((1020, 526, 1100, 562), '12 U'), 'v1': ((1120, 294, 1190, 330), '910'), 'v2': ((1110, 352, 1190, 388), '1130'), 'v3': ((1110, 410, 1190, 446), '1630'),
                        'v4': ((1120, 468, 1190, 504), '965'), 'v5': ((1110, 526, 1190, 562), '1830'), 'n4': ((400, 466, 520, 500), '医疗专送')}.items():
        F_(k, 'nx-orders-b', win, t, FNB if k[0] in 'uv' else FNH)
    for k, (win, t) in {'title': ((1245, 120, 1500, 176), '边境补给'), 'go': ((1760, 184, 1870, 218), '启明港'), 'units': ((1790, 232, 1870, 266), '12 U'), 'cold': ((1800, 280, 1870, 314), '常温'),
                        'risk': ((1780, 328, 1870, 362), 'I 常规'), 'gross': ((1740, 382, 1870, 418), '1200 CR'), 'fee': ((1760, 438, 1870, 474), '-70 CR'), 'net': ((1750, 494, 1870, 530), '1130 CR')}.items():
        F_('o_' + k, 'nx-orders-b', win, t, dict(FNH, **FNB) if k in ('units', 'gross', 'fee', 'net') else FNH)
    for k, (win, t) in {'go': ((1760, 184, 1870, 218), '启明港'), 'gross': ((1740, 334, 1870, 370), '1200 CR'), 'net': ((1750, 446, 1870, 482), '1130 CR')}.items():
        F_('k_' + k, 'r-nx-taken', win, t, FNB if k != 'go' else FNH)
    if MISS: [print('  NO FIT', m_) for m_ in MISS]; sys.exit(2)
    worst = max(v['res'] for v in F.values()); run['%s: %d native strings fitted (worst residual %.2f)' % (r, len(F), worst)] = worst < 4.5
    def relabel(A, f, text): e = f['ex']; erase_glyphs(A, A.copy(), e); return put(A, text, f['f'], f['col'], f['ox'], f['oy'])
    def blank_right(A, f, cr):
        e = f['ex']; erase_glyphs(A, A.copy(), e); right = f['ox'] + f['f'].getlength(f['text']); ff = f['f']; a2, _ = ff.getmetrics(); x1 = right
        if cr: xc = right - ff.getlength('CR'); put(A, 'CR', ff, f['col'], xc, f['oy']); x1 = xc - ff.getlength(' ')
        blank_line(A, x1 - ff.getlength('0000'), x1, f['oy'] + a2)
    def block(A, box, src, name, base):
        A[box[1]:box[3], box[0]:box[2]] = I[src][box[1]:box[3], box[0]:box[2]]; rg = ring(I[base], I[src], box)
        run['%s %s: the %s block %s from %s joins the original around it (|d| %.2f)' % (r, name, src, list(box), src, rg)] = rg < 3.0
    TOPB = px((700, 16, 1220, 99)); HEAD = px((40, 116, 324, 172)); BTN = px((1236, 900, 1881, 1032)); DEP = list(px((1249, 975, 1867, 1022)))
    hot = {}; IM = {}
    def save(cv, key, h, why):
        name = '%s-%s.png' % (key, r); cv.save(os.path.join(W, 'player', name)); hot[key] = h
        OUT['images'][name] = {'derived': why, 'texts': dict(cv.txt)}; IM[key] = np.asarray(Image.open(os.path.join(W, 'player', name)).convert('RGB')).astype(float)
    tabs = {'tab:F1': list(px((32, 24, 160, 71))), 'tab:F2': list(px((165, 24, 293, 71))), 'tab:F3': list(px((298, 24, 426, 71)))}
    # ================================================================ F2 委托 at 远望站
    sel = (np.abs(I['nx-orders-b'] - np.array(C['Chosen'], float)).max(axis=2) < 6)[:, px((800, 0, 0, 0))[0]]
    ys = np.nonzero(sel[px((0, 270, 0, 0))[1]:px((0, 580, 0, 0))[1]])[0] + px((0, 270, 0, 0))[1]
    PITCH = [int(F['n%d' % (k + 1)]['oy'] - F['n2']['oy']) for k in range(5)]                             # the native rows' pen lines, row 2 = 0
    run['%s: the native list rows are evenly spaced (pen offsets %s)' % (r, PITCH)] = max(np.diff(PITCH)) - min(np.diff(PITCH)) <= 1
    run['%s: the native list\'s selected band is one block on row 2 (%d-%d)' % (r, ys.min(), ys.max())] = len(ys) == ys.max() - ys.min() + 1 and ys.min() < F['n2']['ink'][1] and F['n2']['ink'][3] < ys.max()
    _x0, _x1 = px((352, 0, 1198, 0))[0::2]; ROWS = [(_x0, int(ys.min()) + PITCH[k], _x1, int(ys.max()) + 1 + PITCH[k]) for k in range(5)]
    LIST = [('边境补给', '12 U'), ('工程物资', '20 U'), ('医疗专送', '4 U'), ('整批冷链', '12 U'), ('温室循环泵补给', '8 U')]
    # Each row's name and units are the native glyphs of the same contract on the 启明港 eight-order original (hv-next-orders rows 4-8; the
    # list widget, row pitch and fonts are the same; units = batches x 4 do not depend on the port): the glyph layer (original minus its
    # glyph-erased copy) moves to the 远望站 row, aligned on the units' ink top. The route grade mark (Ⅱ before 医疗专送 at 麦穗 and 启明港)
    # and the net limits depend on the route: the mark is left out (the name moves back by the mark's width), the limits are blank.
    def lines(img, x0, x1, y0, y1, gap):
        m = I[img][int(y0 * s):int(y1 * s), int(x0 * s):int(x1 * s)].mean(axis=2) > 100; rows_ = np.nonzero(m.any(axis=1))[0] + int(y0 * s); out = [[rows_[0], rows_[0]]]
        for y in rows_[1:]:
            if y - out[-1][1] <= gap: out[-1][1] = y
            else: out.append([y, y])
        return out
    UXR = (int(1000 * s), int(1105 * s)); NX0 = ROWS[0][0] + int(round(14 * s)); NX1 = int(990 * s)
    UT = lines('nx-orders-b', 1000, 1105, 285, 600, 4); US = lines('hv-next-orders', 1000, 1105, 285, 760, 4)   # below the 货量 / 上限 CR header
    if len(UT) != 5 or len(US) != 8: print('  units lines', r, UT, US); sys.exit(2)
    run['%s: units lines found: 5 on the 麦穗 list, 8 on the 启明港 list' % r] = len(UT) == 5 and len(US) == 8
    SE = I['hv-next-orders'].copy()
    for t0, t1 in US: erase_glyphs(SE, I['hv-next-orders'], (NX0, t0 - int(14 * s), UXR[1], t1 + int(14 * s)), thr=60)   # 60: the thin grade mark at 720p
    GLY = I['hv-next-orders'] - SE
    def clusters(j):                                                                                        # ink column groups of the 启明港 row j's name
        t0, t1 = US[j]; c = np.nonzero((np.abs(GLY[t0 - int(10 * s):t1 + int(10 * s), NX0:NX1]).max(axis=2) > 30).any(axis=0))[0] + NX0; out = [[c[0], c[0]]]
        for x in c[1:]:
            if x - out[-1][1] <= int(10 * s): out[-1][1] = x
            else: out.append([x, x])
        return out
    norm = clusters(3)[0][0]; med = clusters(5); shift = int(med[1][0] - norm)
    run['%s: the 启明港 医疗专送 row is mark + name (%d groups), the name sits %d px right of the unmarked names' % (r, len(med), shift)] = len(med) >= 2 and 20 * s < shift < 60 * s
    def orders():
        cv = Canvas(I['nx-orders-b'], s, {}); A = cv.A; block(A, TOPB, 'sw-idle-first', 'rl-orders', 'nx-orders-b'); block(A, HEAD, 'sw-idle-first', 'rl-orders', 'nx-orders-b')
        r1, r2 = A[ROWS[0][1]:ROWS[0][3], ROWS[0][0]:ROWS[0][2]].copy(), A[ROWS[1][1]:ROWS[1][3], ROWS[1][0]:ROWS[1][2]].copy()      # the selected band moves to row 1
        A[ROWS[0][1]:ROWS[0][3], ROWS[0][0]:ROWS[0][2]] = r2; A[ROWS[1][1]:ROWS[1][3], ROWS[1][0]:ROWS[1][2]] = r1
        for k, rb in enumerate(ROWS): erase_glyphs(A, A.copy(), (NX0, rb[1], rb[2], rb[3]), thr=60)      # right of the amber selection stripe
        left = max(float(A[rb[1]:rb[3], NX0:rb[2]].mean(axis=2).max()) for rb in ROWS); run['%s rl-orders: the 麦穗 rows are gone, grade mark included (max lum %.0f)' % (r, left)] = left < 60
        fv = F['v2']; a2, _ = fv['f'].getmetrics(); right_v = fv['ox'] + fv['f'].getlength('1130')
        for k in range(5):
            j = k + 3; dy = int(UT[k][0] - US[j][0]); y0, y1 = ROWS[k][1], ROWS[k][3]
            parts = [(UXR[0], UXR[1], 0)]                                                                   # (source x0, x1, x shift)
            parts.append((med[1][0] - int(3 * s), NX1, shift) if j == 5 else (NX0, NX1, 0))
            for sx0, sx1, sh in parts:                                                                      # coverage from the original over its own erased background
                src_, bgs = I['hv-next-orders'][y0 - dy:y1 - dy, sx0:sx1], SE[y0 - dy:y1 - dy, sx0:sx1]; Ls, Lb = src_.mean(axis=2), bgs.mean(axis=2)
                col = src_.reshape(-1, 3)[int(np.argmax(Ls))]; a_ = np.clip((Ls - Lb) / max(col.mean() - Lb.mean(), 1.0), 0, 1)[..., None]
                A[y0:y1, sx0 - sh:sx1 - sh] = A[y0:y1, sx0 - sh:sx1 - sh] * (1 - a_) + col * a_
            blank_line(A, right_v - fv['f'].getlength('0000'), right_v, fv['oy'] + PITCH[k] + a2)
        blank_right(A, F['o_risk'], False)
        for k in ('gross', 'net'): blank_right(A, F['o_' + k], True)
        cv.txt.update({'header': '远望站', 'list': ' / '.join('%s %s ____' % x for x in LIST), 'selected': '边境补给',
                       'detail': '去向 启明港 | 货量 12 U | 储运 常温 | 航线风险 ____ | 报酬 ____ CR | 服务费 -70 CR | 净收入上限 ____ CR', 'notice': '', 'button': '接取委托'})
        return cv
    h6o = H6[r]['nx-orders-b']
    oh = {'order:relief': list(ROWS[0]), 'order:bulk': list(ROWS[1]), 'order:medical': list(ROWS[2]), 'order:cold_bulk': list(ROWS[3]), 'order:greenhouse': list(ROWS[4]),
          'act:accept': list(h6o['act:accept']), 'tab:local': list(h6o['tab:local']), 'tab:away': list(h6o['tab:away'])}
    nav = {k: list(v) for k, v in h6o.items() if k.startswith('nav:')}
    save(orders(), 'rl-orders', dict(oh, **nav, **tabs), '远望站 本港委托: 麦穗 list original, rows = native glyphs of the 启明港 list, amounts and grade mark blank')
    # the moved glyphs match their source rows (same widget, so a row's glyph pixels agree with the 启明港 original over the ink)
    for k in (0, 1, 3, 4):
        j = k + 3; dy = int(UT[k][0] - US[j][0]); y0, y1 = ROWS[k][1], ROWS[k][3]; ink = np.abs(GLY[y0 - dy:y1 - dy, NX0:UXR[1]]).max(axis=2) > 120   # opaque glyph cores
        d_ = float(np.abs(IM['rl-orders'][y0:y1, NX0:UXR[1]] - I['hv-next-orders'][y0 - dy:y1 - dy, NX0:UXR[1]]).max(axis=2)[ink].mean())
        run['%s rl-orders row %d (%s): glyphs agree with the 启明港 original row %d (|d| %.1f over the glyph cores)' % (r, k + 1, LIST[k][0], j + 1, d_)] = d_ < 12
    # ================================================================ 本趟委托 · 边境补给 · 已接单 (native relief page, 远望站 header, unknown amounts blank)
    cv = Canvas(I['r-nx-taken'], s, {}); A = cv.A; block(A, HEAD, 'sw-idle-first', 'rl-taken', 'r-nx-taken')
    blank_right(A, F['k_gross'], True); blank_right(A, F['k_net'], True)
    cv.txt.update({'header': '远望站', 'mid': '本趟委托 / 边境补给', 'detail': '去向 启明港 | 货量 12 U | 储运 常温 | 报酬 ____ CR | 服务费 -70 CR | 净收入上限 ____ CR | 已接单',
                   'notice': '委托已接取，可一键装货。', 'button': '一键装货'})
    save(cv, 'rl-taken', dict(nav, **tabs, **{'act:load': list(H6[r]['nx-taken-b']['act:load'])}), '本趟委托 on the relief 已接单 original (远望站 header, amounts blank)')
    # ================================================================ hot areas of the Sale358 originals: the 357r1 sample's (same layouts), the comparison row measured
    h1 = H1[r]
    def bordered(img, y0, y1):                                                                              # a box edge row: brighter than 3 px above and below, flat
        A_ = I[img].mean(axis=2)[:, int(1300 * s):int(1800 * s)]; mn, sd = A_.mean(axis=1), A_.std(axis=1)
        return [y for y in range(int(y0 * s), int(y1 * s)) if sd[y] < 6 and mn[y] > mn[y - 3] + 4 and mn[y] > mn[y + 3] + 4]
    BUY_TOP = {'trade:buy': list(px((1249, 920, 1867, 967))), 'trade:sell': list(px((1240, 975, 1866, 1022)))}
    SELL_TOP = {'trade:sell': list(px((1249, 920, 1867, 967))), 'trade:buy': list(px((1240, 975, 1866, 1022)))}
    for n, src, extra in (('sw-arrive', 'sv-arrive', {}), ('sw-quote-all', 'sv-quote-all', {}), ('ss-quote-part', 'sv-quote-part', {}), ('ss-quote-rest', 'sv-quote-rest', {}),
                          ('sw-sold-first', 'sv-sold-all8', BUY_TOP), ('d-sw-sold', 'sv-sold-all8', BUY_TOP), ('sw-idle-first', 'sv-sold-all8', BUY_TOP),
                          ('ss-sold-first', 'sv-sold-part', BUY_TOP), ('d-ss-sold', 'sv-sold-part', BUY_TOP), ('ss-idle-first', 'sv-sold-part', SELL_TOP),
                          ('ss-sold-rest', 'sv-sold-all', BUY_TOP), ('d-ss-rest', 'sv-sold-all', BUY_TOP), ('ss-sold-all', 'sv-sold-all', BUY_TOP),
                          ('sw-ledger', 'sv-ledger', {}), ('ss-ledger', 'sv-ledger', {}), ('sw-history', 'sv-ledger', {}), ('ss-history', 'sv-ledger', {})):
        hot[n] = dict({k: list(v) for k, v in h1[src].items()}, **extra)
    for n, want in (('sw-arrive', (296, 338)), ('sw-quote-all', (464, 506)), ('ss-quote-part', (520, 562)), ('ss-quote-rest', (464, 506)), ('ss-idle-first', (454, 496)), ('ss-sold-first', (454, 496))):
        e = bordered(n, 150, 620); run['%s %s: the comparison row is the bordered box %s' % (r, n, e)] = len(e) == 2 and all(abs(a - b * s) <= 3 for a, b in zip(e, want))
        if len(e) == 2: hot[n]['trade:disc'] = [hot[n]['trade:disc'][0], e[0], hot[n]['trade:disc'][2], e[1] + 1]
    hot['d-ss-sold']['trade:disc'] = list(hot['ss-sold-first']['trade:disc'])
    for n in ('sw-ledger', 'ss-ledger', 'sw-history', 'ss-history'):
        e = bordered(n, 330, 420); run['%s %s: 展开 / 收起历史流水 sits on the bordered box %s' % (r, n, e)] = len(e) == 2 and abs(e[0] - hot[n]['ledger:hist'][1]) <= 2 * s + 1
    for n in ('sw-unloading-first', 'd-sw-unloading', 'sw-returning-first', 'd-sw-returning-why', 'ss-unloading-first', 'd-ss-unloading', 'ss-returning-first', 'ss-returning-rest'):
        hot[n] = dict(tabs, **{'act:depart': DEP})
    for n in ('d-sw-sold', 'd-sw-unloading', 'd-ss-sold', 'd-ss-unloading', 'd-ss-rest', 'd-sw-returning-why'): IM[n] = I[n]
    for n in list(hot): IM.setdefault(n, I.get(n))
    # ---- checks
    PRIM = {'sw-arrive': 'trade:sell', 'sw-quote-all': 'trade:confirm', 'ss-quote-part': 'trade:confirm', 'ss-quote-rest': 'trade:confirm', 'ss-idle-first': 'trade:sell',
            'sw-idle-first': 'trade:buy', 'ss-sold-all': 'trade:buy', 'rl-orders': 'act:accept', 'rl-taken': 'act:load'}
    for n, k in PRIM.items():
        b = hot[n][k]; a = amber(IM[n][b[1] + 3:b[3] - 3, b[0] + 3:b[2] - 3]).mean(); run['%s %s: %s sits on the amber primary (%.2f)' % (r, n, k, a)] = a > 0.55
    for n in ('d-sw-sold', 'sw-sold-first', 'd-ss-sold', 'ss-sold-first', 'd-ss-rest', 'ss-sold-rest'):
        a = max(amber(IM[n][b[1] + 3:b[3] - 3, b[0] + 3:b[2] - 3]).mean() for b in (hot[n]['trade:buy'], hot[n]['trade:sell']))
        run['%s %s: busy receipt, neither 买入 nor 卖出 is primary (%.2f)' % (r, n, a)] = a < 0.02
    for n in ('d-sw-unloading', 'sw-returning-first', 'd-sw-returning-why', 'd-ss-unloading', 'ss-returning-first', 'ss-returning-rest'):
        b = hot[n]['act:depart']; a = amber(IM[n][b[1] + 3:b[3] - 3, b[0] + 3:b[2] - 3]).mean(); run['%s %s: 启航 C explains while the cart works (%.2f)' % (r, n, a)] = a < 0.02
    for key in ('rl-orders',):
        sel2 = (np.abs(IM[key] - np.array(C['Chosen'], float)).max(axis=2) < 6)[:, px((800, 0, 0, 0))[0]]; want = ROWS[0]
        ys2 = np.nonzero(sel2[px((0, 270, 0, 0))[1]:px((0, 580, 0, 0))[1]])[0] + px((0, 270, 0, 0))[1]
        run['%s %s: one selected band, row 1 (边境补给)' % (r, key)] = want[1] <= ys2.min() and ys2.max() < want[3]
        lit = int((IM[key][px((0, 36, 0, 0))[1]:px((0, 72, 0, 0))[1], px((800, 0, 0, 0))[0]:px((1120, 0, 0, 0))[0]].mean(axis=2) > 150).sum()); run['%s %s: no notice (%d)' % (r, key, lit)] = lit < 120 * s
    for n, hb in hot.items():
        run['%s %s: hot areas inside the frame' % (r, n)] = all(b[0] >= 0 and b[1] >= 0 and b[2] <= 1920 * s and b[3] <= int(r) for b in hb.values())
    OUT['hot'][r] = hot
    OUT['fits'][r] = {k: {'face': v['face'], 'px': v['px'], 'res': round(v['res'], 2), 'text': v['text']} for k, v in F.items()}
for key in ('rl-orders', 'rl-taken'):
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '设定', '未实测', '实测']
run['player images carry no annotation words'] = not any(w_ in t_ for v_ in OUT['images'].values() for t_ in v_.get('texts', {}).values() for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'relay-next.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
json.dump(res, open(os.path.join(W, 'rl-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RL checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
