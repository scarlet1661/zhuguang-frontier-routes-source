# ART-UI-11 · 麦穗清仓后接下一单：F2 委托页骨架 (Claude, 2026-11-04). Values wait for the same-save 麦穗 order captures.
# Installed page (WayfarerWorkbench298.inl:472-567 Orders299): mid = 委托 / tabs 本港委托 · 异地机会 / 可选委托 | 货量 / 上限 CR / rows
# 「[Ⅱ|Ⅲ　]name   N U     net」 (selected row Chosen + amber bar); right = name / 去向 / 货量 / 储运 / 航线风险 (+ 中弹 or 津贴 line) / 报酬 /
# 服务费 / 净收入上限 / 接取委托 (primary).
# 麦穗站 local offers (Catalog.cpp:22-35 + Orders299 local rule: FixedOrigin empty or == dock; greenhouse picks up at 启明 / 远望 only):
#   合作社收成回运 (fixed origin 麦穗 -> 启明港, 常温), 边境补给, 工程物资, 医疗专送 (冷藏), 整批冷链 (冷藏). Fixed-origin offers sort first.
#   Destinations of the four open offers, units, tiers, premiums, rewards, fees and nets are computed at run time (OrderOffer) -> blank here.
# Frame nx-orders (720p / 1080p): 麦穗站 委托 page, 本港委托, 合作社收成回运 selected (the fixed-origin offer sorts first; the native capture
# decides): 去向 启明港, 货量 __ U, 储运 常温, 航线风险 __, 报酬 __ CR, 服务费 __ CR, 净收入上限 __ CR, 接取委托. The 中弹 / 津贴 line is left
# out (it appears only for a risky route; the capture decides).
# Plate: MAIN353 native 麦穗 captures (md-quote base: no notice; md-ledger bands where md-quote has boxes), every glyph erased. Layout: every
# string's face / px / pen and the tab and button boxes measured on the native 石脊 委托 page (offers<tier> mine-offer, same Orders299 layout).
# Usage: python nx_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
K11 = sys.argv[3]
sys.path.insert(0, HERE)
from fitkit import fit, put, erase_glyphs, render
FNH = {w_: HOS % w_ for w_ in ('Medium', 'Regular', 'Bold')}; FNB = {'Barlow': BARLOW}
EVM = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Meadow353', 'shipping')
MINE = {'1080': os.path.join(EV, '20261104-140850-playable273-offers1080-46fd35d3', 'mine-offer.png'), '720': os.path.join(EV, '20261104-140942-playable273-offers720-e72cb9c8', 'mine-offer.png')}
LOCAL = [('合作社收成回运', 'meadow_return'), ('边境补给', 'relief'), ('工程物资', 'bulk'), ('医疗专送', 'medical'), ('整批冷链', 'cold_bulk')]
MUTED = np.array(C['Muted'], float)


def amber(A): return (np.abs(A[..., 0] - 255) < 40) & (A[..., 1] > 120) & (A[..., 1] < 200) & (A[..., 2] < 110)


def amber_mask(A):                                                                                   # as ps1_build.py
    A = np.asarray(A, float); return (np.abs(A[..., 0] - 255) < 12) & (np.abs(A[..., 1] - 181) < 14) & (np.abs(A[..., 2] - 71) < 18)


def blank_line(A, x0, x1, base): A[int(base) - 1:int(base) + 1, int(x0):int(x1)] = MUTED


for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'nx_build.py', 'captures': {}, 'fits': {}, 'images': {}, 'hot': {}}
run = {}
for r in ('1080', '720'):
    L = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
    mo = L(MINE[r]); quo = L(os.path.join(EVM, r, 'md-quote.png')); led = L(os.path.join(EVM, r, 'md-ledger.png')); s = quo.shape[0] / 1080.0
    px = lambda b: tuple(int(round(v * s)) for v in b)
    OUT['captures'][r] = {k: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for k, p in (('mine-offer', MINE[r]), ('md-quote', os.path.join(EVM, r, 'md-quote.png')),
                                                                                                        ('md-ledger', os.path.join(EVM, r, 'md-ledger.png')))}
    # ---- every string of the native 石脊 委托 page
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
    pitch = [F['row%d' % (k + 1)]['oy'] - F['row%d' % k]['oy'] for k in range(4)]
    run['%s: list rows evenly pitched %s px' % (r, pitch)] = max(pitch) - min(pitch) <= 1
    vr = F['val0']['ox'] + F['val0']['f'].getlength('12 U     1827')                       # right edge (advance) of the row values
    # boxes measured on the capture: selected list row (Chosen), tab strip, primary button
    ch = (np.abs(mo - np.array(C['Chosen'], float)).max(axis=2) < 6); rows_c = np.nonzero(ch[px((0, 270, 0, 0))[1]:px((0, 345, 0, 0))[1], px((800, 0, 0, 0))[0]])[0] + px((0, 270, 0, 0))[1]
    selT, selB = int(rows_c.min()), int(rows_c.max()) + 1
    am = amber(mo); bar = np.nonzero(am[selT + 2, px((350, 0, 0, 0))[0]:px((380, 0, 0, 0))[0]])[0] + px((350, 0, 0, 0))[0]
    TAB = px((352, 172, 630, 228)); colp = am[px((0, 900, 0, 0))[1]:, px((1600, 0, 0, 0))[0]]; brows = np.nonzero(colp)[0] + px((0, 900, 0, 0))[1]
    BTN = (px((1249, 0, 0, 0))[0], int(brows.min()), px((1867, 0, 0, 0))[0], int(brows.max()) + 1)
    run['%s: boxes measured (selected row %d-%d, amber bar %d-%d, button %s)' % (r, selT, selB, bar.min(), bar.max(), BTN)] = selB - selT > 30 * s and bar.max() - bar.min() <= 6 and BTN[3] - BTN[1] > 30 * s
    OUT['fits'][r] = {k: {'face': v['face'], 'px': v['px'], 'ox': int(v['ox']), 'oy': int(v['oy']), 'res': round(v['res'], 2), 'col': [int(c) for c in v['col']]} for k, v in F.items()}
    # ---- 麦穗 plate: md-quote, with md-ledger where md-quote has filled boxes; all glyphs erased in the mid and right columns
    P = quo.copy()
    sb = px((0, 222, 0, 290)); P[sb[1]:sb[3], px((337, 0, 0, 0))[0]:px((1216, 0, 0, 0))[0]] = led[sb[1]:sb[3], px((337, 0, 0, 0))[0]:px((1216, 0, 0, 0))[0]]      # mid: selected trade row -> ledger rows
    RX0, RX1 = px((1229, 0, 0, 0))[0], px((1888, 0, 0, 0))[0]
    P[px((0, 176, 0, 0))[1]:px((0, 1046, 0, 0))[1], RX0:RX1] = led[px((0, 176, 0, 0))[1]:px((0, 1046, 0, 0))[1], RX0:RX1]       # right: ledger column below its title
    hb = px((0, 340, 0, 402)); P[hb[1]:hb[3], RX0:RX1] = quo[hb[1]:hb[3], RX0:RX1]                                                   # ... minus the 历史流水 button band
    eb = []
    eb += erase_glyphs(P, P.copy(), px((346, 112, 1208, 1040))); eb += erase_glyphs(P, P.copy(), px((1240, 112, 1880, 1040)))
    lit = sum(int((P[px((0, 112, 0, 0))[1]:px((0, 1040, 0, 0))[1], px((a, 0, 0, 0))[0]:px((b, 0, 0, 0))[0]].mean(axis=2) > 90).sum()) for a, b in ((346, 1208), (1240, 1880)))   # the gap between the panels shows a lit scene strip
    run['%s: the 麦穗 plate has no text left in the mid and right columns (%d bright px)' % (r, lit)] = lit == 0
    seams = [float(np.abs(P[sb[1], px((340, 0, 0, 0))[0]:px((1210, 0, 0, 0))[0]] - P[sb[1] - 1, px((340, 0, 0, 0))[0]:px((1210, 0, 0, 0))[0]]).mean()),
             float(np.abs(P[hb[1], RX0:RX1] - P[hb[1] - 1, RX0:RX1]).mean()), float(np.abs(P[px((0, 176, 0, 0))[1], RX0:RX1] - P[px((0, 176, 0, 0))[1] - 1, RX0:RX1]).mean())]
    run['%s: the plate bands join without seams %s' % (r, [round(v, 2) for v in seams])] = max(seams) < 3
    # left nav: 委托 selected (kit nav style, calibrated on md-quote where 交易 is selected)
    amq = amber_mask(quo); yy, _ = np.nonzero(amq[int(150 * s):, :int(70 * s)]); navTop = int(150 * s) + int(yy.min()); navH = int(yy.max() - yy.min() + 1)
    cv = Canvas(P, s, {'navTop': navTop, 'navH': navH, 'buttonH': 47 * s, 'buttonBottom': int(1022 * s), 'dy': 0.0})
    bh = navH / s; x0n, x1n = col_x('left'); y0n, y1n = navTop / s, navTop / s + bh                 # unselect 交易 (row 0) with md-ledger's pixels, select 委托 (row 1)
    r0 = (int(round((x0n - 2) * s)), int(round(y0n * s)) - 1, int(round((x1n + 2) * s)), int(round(y1n * s)) + 1); cv.A[r0[1]:r0[3], r0[0]:r0[2]] = led[r0[1]:r0[3], r0[0]:r0[2]]
    y1 = navTop / s + bh + 6; X0_, Y0_, X1_, Y1_ = int(round((x0n - 1) * s)), int(round(y1 * s)), int(round((x1n + 1) * s)), int(round((y1 + bh) * s))
    eb += erase_glyphs(cv.A, cv.A.copy(), (X0_, Y0_, X1_, Y1_))
    cv.rect(x0n - 1, y1, x1n + 1, y1 + bh, C['Chosen']); cv.rect(x0n - 1, y1, x0n + 3, y1 + bh, C['Amber']); cv.text('委托    2', 'Medium', 19, C['Text'], x0n + 13, y1 + bh / 2, tag='nav:委托')
    run['%s: nav row 交易 unselected from md-ledger (same pixels as there)' % r] = float(np.abs(cv.A[r0[1] + 2:r0[3] - 2, r0[0] + 2:r0[2] - 2] - led[r0[1] + 2:r0[3] - 2, r0[0] + 2:r0[2] - 2]).max()) == 0
    # mid column
    def P_(key, text, col=None, ox=None, oy=None):
        f = F[key]; cv.ink[key] = put(cv.A, text, f['f'], f['col'] if col is None else col, f['ox'] if ox is None else ox, f['oy'] if oy is None else oy); cv.txt[key] = text
    P_('title', '委托'); cv.A[TAB[1]:TAB[3], TAB[0]:TAB[2]] = mo[TAB[1]:TAB[3], TAB[0]:TAB[2]]; cv.boxes.append(TAB); cv.txt['tabs'] = '本港委托 / 异地机会'
    td = float(np.abs(mo[TAB[1] - 3:TAB[1] - 1, TAB[0]:TAB[2]] - P[TAB[1] - 3:TAB[1] - 1, TAB[0]:TAB[2]]).mean())
    run['%s: the tab strip copied from 石脊 sits on the 麦穗 panel without a visible edge (row above differs by %.2f)' % (r, td)] = td < 6
    P_('hdr', '可选委托'); P_('hdrv', '货量 / 上限 CR')
    cv.rect(col_x('mid')[0], selT / s, col_x('mid')[1], selB / s, C['Chosen']); cv.A[selT:selB, int(bar.min()):int(bar.max()) + 1] = np.array(C['Amber'], float)
    fv = F['val0']['f']; a_, _ = fv.getmetrics()
    for k, (nm, oid) in enumerate(LOCAL):
        fr = F['row%d' % k]; oy = fr['oy']; P_('row%d' % k, nm, ox=F['row0']['ox'], oy=oy)
        tx0 = int(F['row0']['ox'] - 34 * s); blank_line(cv.A, tx0, tx0 + 18 * s, oy + fr['f'].getmetrics()[0])                 # tier mark: blank
        base = F['val0']['oy'] + (oy - F['row0']['oy']) + a_; w4, wsp, wU, w2 = fv.getlength('0000'), fv.getlength('     '), fv.getlength('U'), fv.getlength('00')
        blank_line(cv.A, vr - w4, vr, base); xU = vr - w4 - wsp - wU; put(cv.A, 'U', fv, F['val0']['col'], xU, F['val0']['oy'] + (oy - F['row0']['oy']))
        blank_line(cv.A, xU - fv.getlength(' ') - w2, xU - fv.getlength(' '), base)
        cv.ink['row%d=' % k] = (int(xU - fv.getlength(' ') - w2), int(oy), int(vr), int(base + 2)); cv.txt['row%d=' % k] = '__ U     ____'; cv.txt['row%d:tier' % k] = '__'
    # right column
    P_('dtitle', '合作社收成回运')
    for lab in ('去向', '货量', '储运', '航线风险', '报酬', '服务费', '净收入上限'): pass
    hl = line_h(font('Regular', 17, s)) + 8 * s; dyr = -int(round(hl))                                # the 津贴 line is left out: rows below move up
    for lab in ('去向', '货量', '储运', '航线风险'): P_('l' + lab, lab)
    for lab in ('报酬', '服务费', '净收入上限'): P_('l' + lab, lab, oy=F['l' + lab]['oy'] + dyr)
    def right_text(key, text, dy=0):
        f = F[key]; right = f['ox'] + f['f'].getlength(f['text']); P_(key, text, ox=right - f['f'].getlength(text), oy=f['oy'] + dy)
    right_text('v去向', '启明港'); right_text('v储运', '常温')
    def right_blank(key, tail, dy=0, ref=None):
        f = F[key if ref is None else ref]; right = f['ox'] + f['f'].getlength(f['text']); ff = f['f']; a2, _ = ff.getmetrics(); x = right
        if tail: x = right - ff.getlength(tail); put(cv.A, tail, ff, f['col'], x, f['oy'] + dy); x -= ff.getlength(' ')
        w = ff.getlength('0000'); blank_line(cv.A, x - w, x, f['oy'] + dy + a2); cv.ink[key] = (int(x - w), int(f['oy'] + dy), int(right), int(f['oy'] + dy + a2 + 2)); cv.txt[key] = ('____ ' + tail).strip()
    right_blank('v货量', 'U'); right_blank('v航线风险', '', ref='v储运', dy=F['l航线风险']['oy'] - F['l储运']['oy'])   # on the 航线风险 line
    for key in ('v报酬', 'v服务费', 'v净收入上限'): right_blank(key, 'CR', dy=dyr)
    cv.A[BTN[1]:BTN[3], BTN[0]:BTN[2]] = mo[BTN[1]:BTN[3], BTN[0]:BTN[2]]; cv.boxes.append(BTN); cv.txt['btn'] = '接取委托'
    name = 'nx-orders-%s.png' % r; cv.save(os.path.join(W, 'player', name))
    img = np.asarray(Image.open(os.path.join(W, 'player', name)).convert('RGB')).astype(int)
    lo_, hi_ = int(round(col_x('right')[0] * s)) - 2, int(round(col_x('right')[1] * s)) + 2
    run['%s: the right column text stays in its column' % name] = all(lo_ <= b[0] and b[2] <= hi_ for k_, b in cv.ink.items() if k_.startswith('v') or k_.startswith('l') or k_ == 'dtitle')
    run['%s: content ends above 接取委托' % name] = max(b[3] for k_, b in cv.ink.items() if k_.startswith('v') or k_.startswith('l')) < BTN[1] - 16 * s
    run['%s: one primary action (接取委托)' % name] = amber(img[BTN[1] + 4:BTN[3] - 4, BTN[0] + 4:BTN[2] - 4].astype(float)).mean() > 0.6
    OUT['images'][name] = {'texts': dict(cv.txt), 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}}
    hot = {('nav:' + c.split()[0]): [int(round((x0n - 1) * s)), int(round((navTop / s + i * (bh + 6)) * s)), int(round((x1n + 1) * s)), int(round((navTop / s + i * (bh + 6) + bh) * s))]
           for i, c in enumerate(['交易    1', '委托    2', '升级    3', '船员    4', '账本    5', '补给    6'])}
    tabw = (TAB[2] - TAB[0]) // 2
    hot['tab:local'] = [TAB[0], TAB[1], TAB[0] + tabw - 4, TAB[3]]; hot['tab:away'] = [TAB[0] + tabw + 4, TAB[1], TAB[2], TAB[3]]
    for k, (nm, oid) in enumerate(LOCAL):
        oy = F['row%d' % k]['oy']; hot['order:' + oid] = [int(round(col_x('mid')[0] * s)), int(selT + (oy - F['row0']['oy'])), int(round(col_x('mid')[1] * s)), int(selB + (oy - F['row0']['oy']))]
    hot['act:accept'] = list(BTN); OUT['hot'][r] = {'nx-orders': hot}
run['nx-orders: 720p and 1080p carry the same strings'] = OUT['images']['nx-orders-720.png']['texts'] == OUT['images']['nx-orders-1080.png']['texts']
t1 = OUT['images']['nx-orders-1080.png']['texts']
run['nx-orders: 麦穗 local offers in order, 合作社收成回运 selected; 去向 启明港, 储运 常温; units, tier, risk, reward, fee, net blank; no number anywhere'] = (
    [t1['row%d' % k] for k in range(5)] == [n for n, _ in LOCAL] and t1['dtitle'] == '合作社收成回运' and t1['v去向'] == '启明港' and t1['v储运'] == '常温'
    and t1['v货量'] == '____ U' and t1['v航线风险'] == '____' and (t1['v报酬'], t1['v服务费'], t1['v净收入上限']) == ('____ CR',) * 3
    and not any(ch_.isdigit() for k_, v_ in t1.items() if not k_.startswith('nav:') for ch_ in v_))
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '设定', '未实测', '实测']
run['player images carry no annotation words'] = not any(w_ in t_ for v_ in OUT['images'].values() for t_ in v_['texts'].values() for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'next-order.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
json.dump(res, open(os.path.join(W, 'nx-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('NX checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
