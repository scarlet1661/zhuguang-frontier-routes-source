# ART-UI-11 MAIN353 · 首趟委托加工到最终清仓：F2 账本复盘 (Claude, 2026-11-04)
# Sources: Codex's Meadow353 Shipping run (Automation/Evidence/Meadow353/shipping/<tier>): native md-arrive / md-quote / md-sold / md-ledger of
# the 麦穗站 sale (3 U for 352, balance 3609 -> 3961) and the post-sale test fixture whose economy.ledger holds every journal entry.
#   1) mw-arrive / mw-quote / mw-sold become those native captures (the staging-main352 re-lettered frames are superseded).
#   2) Ledger review, two exclusive endings of the same batch (4 U parts, cost 808 = ore 728 + fee 80, counted once in that cost):
#      麦穗 ending  lg-m       = native md-ledger: 首趟工业运输 委托净收 3444 / 售货损益 -402 / 维修支出 91 / 已实现 2951; 现金 期间净变动 2951 /
#                                当前余额 3961 / 当前在船成本 0 (WFBusiness::FirstIndustrialRun closes the window on the sale that clears the batch)
#                   lg-m-hist  = md-ledger with 历史流水 opened: the fixture's last 20 entries, newest first, as ReadLedgerRows / LedgerHistory
#                                write them (caption + cash), plus the proposal: 损益 on the two sale rows, 成本 808 on the 领取 row
#      远望 ending  lg-r       = md-ledger re-lettered for the relay sale (MAIN352 measured: +264, cost 606, -342, balance 3873, hold 0):
#                                售货损益 -490, 已实现 2863, 期间净变动 2863 come from the same Window() formula over the measured entries
#                   lg-r-hist  = lg-r with 历史流水 opened (the fixture journal up to 抵达 远望站 + the relay sale)
#   History row geometry (font, pitch, first row, cash right edge, colours) is measured on the native 石脊 ledger with 历史流水 open
#   (ledger<tier> mine-history, 2026-11-04), and the button position checked against md-ledger.
# Usage: python lg_build.py <游戏 root> <work dir> <ART-UI-11 dir>
import sys, os, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
K11 = sys.argv[3]
sys.path.insert(0, HERE)
from fitkit import fit, put, erase_glyphs, render
FN = {'Barlow': BARLOW, **{w_: HOS % w_ for w_ in ('Medium', 'Regular', 'Bold')}}
FNH = {w_: HOS % w_ for w_ in ('Medium', 'Regular', 'Bold')}
GOODS = [('parts', '工程配件'), ('water', '净水'), ('food', '食品'), ('medicine', '药品'), ('ore', '矿料')]
DISC_EDGE = (64, 88, 94); YC = 176
_p1 = open(os.path.join(HERE, 'ps1_build.py'), encoding='utf-8').read()
exec(_p1[_p1.index('\ndef stack_at'):_p1.index('\nfor d_ in (')])                                    # helpers as frozen in staging-main349r1
def shift(d, label, value): return ((d[label][1] + d[label][3]) / 2.0 / s, d[value][2] / s)
EVM = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Meadow353', 'shipping')
HIST = {'1080': os.path.join(EV, '20261104-134753-playable273-ledger1080-a4d5e1a3', 'mine-history.png'), '720': os.path.join(EV, '20261104-134845-playable273-ledger720-2b57b743', 'mine-history.png')}
REV352 = json.load(open(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-relay-main352-review.json'), encoding='utf-8'))
PORT = {'haven': '启明港', 'relay': '远望站', 'meadow': '麦穗站', 'agri_surface': '青禾地表港', 'mine_surface': '石脊矿港'}
GOOD = {'parts': '工程配件', 'ore': '矿料', 'food': '食品', 'water': '净水', 'medicine': '药品'}


def caption(e):
    """WayfarerUILayout.cpp LedgerCaption for the kinds in this journal ('' = not listed)"""
    k = e['kind']
    if k in ('buy', 'sell'): return '%s · %s %s %d U' % (PORT[e['port']], '买入' if k == 'buy' else '卖出', GOOD[e['good']], e['qty'])
    if k == 'contract': return e['id'] + ' · 运输'
    if k in ('agriculture_accept', 'mining_accept'): return e['id'] + ' · 接单'
    if k == 'processing_start': return '委托加工 · 矿料 → 工程配件'
    if k == 'processing_collect': return '领取工程配件 %d U' % e['qty']
    if k == 'kit_buy': return PORT[e['port']] + ' · 抢修包 1 件'
    if k == 'kit_install': return {'starboard_drive': '右推进临修 · 抢修包 1 件', 'port_drive': '左推进临修 · 抢修包 1 件'}.get(e.get('side'), '推进临修 · 抢修包 1 件')
    if k == 'maintenance': return '换泵维护'
    if k == 'market_tick': return '抵达 ' + PORT[e['port']]
    return e.get('id', '') if isinstance(e.get('id', ''), str) else ''


def history(entries, n=20):
    """ReadLedgerRows (newest first, last n, duplicate accept ids blanked) + LedgerHistory (cash shown when delta != 0 or kit_install)"""
    rows, seen = [], set()
    for e in reversed(entries[-n:]):
        c = caption(e)
        if e['kind'] in ('agriculture_accept', 'mining_accept'):
            if e['id'] in seen: c = ''
            else: seen.add(e['id'])
        if not c: continue
        d = e.get('delta'); cash = ('%+d CR' % d if d else '0 CR') if isinstance(d, (int, float)) and (d != 0 or e['kind'] == 'kit_install') else None
        mid = None                                                                                   # proposal: the batch's numbers on its own rows
        if e['kind'] == 'sell' and e.get('good') == 'parts': mid = ('损益 %+d CR' % e['profit'], 'Loss' if e['profit'] < 0 else 'Good')
        if e['kind'] == 'processing_collect': mid = ('成本 %d CR' % e['cost'], 'Secondary')
        rows.append({'caption': c, 'cash': cash, 'mid': mid, 'kind': e['kind']})
    return rows


def window(entries, begin, end):
    """WayfarerBusiness.cpp Window(): the ledger page numbers"""
    cash = fr = sales = cost = mt = 0
    for e in entries[begin:end + 1]:
        d = e.get('delta', 0); cash += d
        if e['kind'] == 'contract': fr += d
        elif e['kind'] == 'sell': sales += d; cost += e.get('cost', 0)
        elif e['kind'] in ('maintenance', 'kit_buy'): mt -= d
    return {'cashDelta': cash, 'freightNet': fr, 'sales': sales, 'soldCost': cost, 'tradeProfit': sales - cost, 'maintenance': mt, 'realized': fr + sales - cost - mt}


def first_industrial(entries):
    begin = next(j for j, e in enumerate(entries) if e['kind'] == 'mining_accept'); left = None
    for j, e in enumerate(entries):
        if e['kind'] == 'processing_collect': left = e['qty']
        if e['kind'] == 'sell' and e.get('good') == 'parts' and left:
            left -= e['qty']
            if left == 0: return begin, j
    return None


def boxes_of(A, s, x0, x1, y0, y1):
    """bordered boxes (button / disclosure) in a column: rows where the 1 px edge colour spans most of the column"""
    e = np.abs(A - np.array(DISC_EDGE, float)).max(axis=2) < 24; X0, X1 = int(round(x0 * s)), int(round(x1 * s))
    rows = np.nonzero(e[int(y0 * s):int(y1 * s), X0:X1].mean(axis=1) > 0.6)[0] + int(y0 * s); out = []; grp = []
    for y in rows:
        if grp and y > grp[-1] + 2: out.append(grp); grp = []
        grp.append(int(y))
    if grp: out.append(grp)
    edges = [g[0] for g in out]                                                                      # top edge, bottom edge, top edge, ...
    return edges[0::2], edges[1::2]


for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'lg_build.py', 'captures': {}, 'validation': {}, 'images': {}, 'hot': {}, 'ledger': {}}
run = {}
FIX = {}
for r in ('1080', '720'):
    L = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float)
    P = {k: os.path.join(EVM, r, k + '.png') for k in ('md-arrive', 'md-quote', 'md-sold', 'md-ledger')}
    led, hist = L(P['md-ledger']), L(HIST[r]); s = led.shape[0] / 1080.0
    fx = json.load(open(os.path.join(EVM, r, 'post-sale-test-fixture.json'), encoding='utf-8')); D_ = json.loads(fx['payload']); FIX[r] = D_
    OUT['captures'][r] = {k: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for k, p in list(P.items()) + [('mine-history', HIST[r]),
                          ('post-sale-test-fixture', os.path.join(EVM, r, 'post-sale-test-fixture.json'))]}
    R353 = json.load(open(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-meadow-main353-review.json'), encoding='utf-8'))
    for k, nm in (('md-arrive', 'mw-arrive'), ('md-quote', 'mw-quote'), ('md-sold', 'mw-sold'), ('md-ledger', 'lg-m')):
        shutil.copyfile(P[k], os.path.join(W, 'player', '%s-%s.png' % (nm, r)))                                # natives, unchanged (E353-01)
        run['%s: %s is the MAIN353 receipt capture %s (SHA %s…)' % (r, nm, k, R353['screens']['%s/%s.png' % (r, k)]['sha256'][:8])] = sha(P[k]) == R353['screens']['%s/%s.png' % (r, k)]['sha256']
    ent = D_['economy']['ledger']
    # ---- journal facts
    b, e_ = first_industrial(ent); wm = window(ent, b, e_)
    run['%s: fixture journal: 1 U at 启明 +54 (cost 202, -148), 3 U at 麦穗 +352 (cost 606, -254), collect 4 U at cost 808 = 728 + 80, credits 3961' % r] = (
        [(x['port'], x['qty'], x['delta'], x['cost'], x['profit']) for x in ent if x['kind'] == 'sell'] == [('haven', 1, 54, 202, -148), ('meadow', 3, 352, 606, -254)]
        and [x for x in ent if x['kind'] == 'processing_collect'][0]['cost'] == 808 == [x for x in ent if x['kind'] == 'processing_start'][0]['input_cost'] + [x for x in ent if x['kind'] == 'processing_start'][0]['fee']
        and D_['credits'] == 3961)
    run['%s: Window() over the first industrial run reproduces the native md-ledger numbers (3444 / -402 / 91 / 2951 / 2951)' % r] = (
        (wm['freightNet'], wm['tradeProfit'], wm['maintenance'], wm['realized'], wm['cashDelta']) == (3444, -402, 91, 2951, 2951))
    RS = REV352['sold']; ent_r = [x for x in ent[:-2]] + [{'kind': 'sell', 'port': 'relay', 'good': 'parts', 'qty': 3, 'delta': RS['received'], 'cost': REV352['inventoryCost'], 'profit': RS['realizedProfit'], 'cycle': 7}]
    run['%s: the relay ending journal = the same entries up to 抵达 远望站 + the MAIN352 sale (+264, cost 606, -342)' % r] = ent[-2]['kind'] == 'market_tick' and ent[-2]['port'] == 'meadow' and ent[-3]['port'] == 'relay'
    b2, e2 = first_industrial(ent_r); wr = window(ent_r, b2, e2)
    run['%s: relay ending by the same formula: 售货损益 -490, 已实现 2863, 期间净变动 2863, balance 3961 - 352 + 264 = 3873 = MAIN352 measured' % r] = (
        (wr['tradeProfit'], wr['realized'], wr['cashDelta']) == (-490, 2863, 2863) and D_['credits'] - 352 + RS['received'] == RS['balance'] == 3873)
    OUT['ledger'][r] = {'meadow': wm, 'relay': wr}
    HM, HR = history(ent), history(ent_r)
    # ---- calibration
    am = amber_mask(led); yy, _ = np.nonzero(am[int(150 * s):, :int(70 * s)])
    cal = {'navTop': int(150 * s) + int(yy.min()), 'navH': int(yy.max() - yy.min() + 1), 'buttonH': 47 * s, 'buttonBottom': int(1022 * s), 'dy': calib(led, s, '首趟工业运输')}
    MID = [('line', '首趟工业运输', 30, C['Text']), ('row', '委托净收', '3444 CR', True, C['Good']), ('row', '售货损益', '-402 CR', True, C['Loss']), ('row', '维修支出', '91 CR', True, C['Text']), ('row', '已实现', '2951 CR', True, C['Text'])]
    RGT = [('line', '现金', 30, C['Text']), ('row', '期间净变动', '2951 CR', True, C['Text']), ('row', '当前余额', '3961 CR', True, C['Text']), ('row', '当前在船成本', '0 CR', True, C['Text'])]
    PL = Canvas(led.copy(), s, cal); stack_at(PL, 'mid', MID); stack_at(PL, 'right', RGT); stack_at(PL, 'left', [('line', '麦穗站', 28, C['Text'])])
    dL = compare(PL, led, list(PL.ink)); run['%s: the kit lands on every string of the native md-ledger within 2 px (worst %d)' % (r, worst(dL))] = all(dL.values()) and worst(dL) <= 2
    tb, bb2 = boxes_of(hist, s, 1250, 1865, 330, 420); tl, bl = boxes_of(led, s, 1250, 1865, 330, 420)
    run['%s: 历史流水 button: native md-ledger %s-%s, 石脊 history capture %s-%s (same place)' % (r, tl, bl, tb, bb2)] = len(tl) == 1 and len(tb) == 1 and abs(tl[0] - tb[0]) <= 1 and abs(bl[0] - bb2[0]) <= 1
    BTN = (int(round(1249 * s)), tl[0], int(round(1867 * s)), bl[0] + 1)
    f0 = fit(hist, s, (1244, bb2[0] / s + 6, 1480, bb2[0] / s + 33), 'BR-001 · 运输', FNH, thr=100); f1 = fit(hist, s, (1244, bb2[0] / s + 39, 1480, bb2[0] / s + 66), '抵达 石脊矿港', FNH, thr=100)
    fc = fit(hist, s, (1740, bb2[0] / s + 6, 1870, bb2[0] / s + 33), '+1617 CR', FNH, thr=100)
    fb = fit(hist, s, (1256, tb[0] / s + 6, 1460, bb2[0] / s - 5), '收起历史流水', FNH, thr=100); fo = fit(led, s, (1256, tl[0] / s + 6, 1460, bl[0] / s - 5), '展开历史流水', FNH, thr=100)
    HG = {'f': f0['f'], 'face': f0['face'], 'px': f0['px'], 'x': f0['ox'], 'row0': f0['oy'] - bb2[0], 'pitch': f1['oy'] - f0['oy'], 'right': fc['ox'] + fc['f'].getlength('+1617 CR'),
          'col': [float(v) for v in f0['col']], 'cashCol': [float(v) for v in fc['col']], 'clip': int(round((1047 - 22) * s))}
    run['%s: history rows measured on 石脊: %s %d px, pitch %d, first row %d px under the button, residual %.2f / %.2f / %.2f' % (
        r, f0['face'], f0['px'], HG['pitch'], HG['row0'], f0['res'], f1['res'], fc['res'])] = max(f0['res'], f1['res'], fc['res']) < 3.0 and (f0['face'], f0['px']) == (f1['face'], f1['px']) == (fc['face'], fc['px'])
    run['%s: the button caption faces match (收起 on 石脊 %s %d, 展开 on md-ledger %s %d)' % (r, fb['face'], fb['px'], fo['face'], fo['px'])] = (fb['face'], fb['px']) == (fo['face'], fo['px'])
    OUT['validation'][r] = {'cal': cal, 'ledger': dL, 'history': {k: v for k, v in HG.items() if k != 'f'}, 'button': BTN}
    SEC = np.array(C['Secondary'], float); LOSS = np.array(C['Loss'], float); GOODC = np.array(C['Good'], float)

    def open_history(cv, base, rows, tag0):
        """button caption 展开 -> 收起 at the fitted pen, then the rows (clipped at the scroll box bottom)"""
        ebx = erase_glyphs(cv.A, base, (fo['ex'][0], fo['ex'][1], fo['ex'][2], fo['ex'][3])); cv.boxes += ebx
        cv.ink['right:hist'] = put(cv.A, '收起历史流水', fo['f'], fo['col'], fo['ox'], fo['oy']); cv.txt['right:hist'] = '收起历史流水'
        f = HG['f']; y = bl[0] + HG['row0']; shown = 0; Atmp = cv.A.copy()
        for k, rw in enumerate(rows):
            oy = y + k * HG['pitch']; a_, d_ = f.getmetrics()
            if oy + a_ + d_ - 20 > HG['clip'] + 60: break
            put(Atmp, rw['caption'], f, HG['col'], HG['x'], oy); cv.txt['hist:%d:caption' % k] = rw['caption']
            xr = HG['right']
            if rw['cash']:
                put(Atmp, rw['cash'], f, HG['cashCol'], xr - f.getlength(rw['cash']), oy); cv.txt['hist:%d:cash' % k] = rw['cash']; xr -= f.getlength(rw['cash']) + 20 * s
            if rw['mid']:
                t_, c_ = rw['mid']; put(Atmp, t_, f, {'Loss': LOSS, 'Good': GOODC, 'Secondary': SEC}[c_], xr - f.getlength(t_), oy); cv.txt['hist:%d:mid' % k] = t_
            shown = k + 1
        clip = HG['clip']; cv.A[bl[0] + 1:clip] = Atmp[bl[0] + 1:clip]; cv.boxes.append((int(round(1240 * s)), bl[0] + 1, int(round(1880 * s)), clip))
        last = bl[0] + HG['row0'] + (len(rows) - 1) * HG['pitch'] + f.getmetrics()[0]
        return shown, last

    def relabel_relay(cv, base):
        """the 远望 ending numbers on md-ledger: header, 售货损益, 已实现, 期间净变动, 当前余额; the notice 352 -> 264"""
        ebx = []
        X0, Y0, X1, Y1 = PL.ink['left:麦穗站']; d_ = dL['left:麦穗站']; ebx += erase_glyphs(cv.A, base, (X0 + d_[0] - 6, Y0 + d_[1] - 6, X1 + d_[2] + 7, Y1 + d_[3] + 7))
        hh = line_h(font('Bold', 28, s)) / s; cv.text('远望站', 'Bold', 28, C['Text'], col_x('left')[0] + d_[0] / s, TOP + PAD + cal['dy'] / s + 4 + hh / 2 + (d_[1] + d_[3]) / 2.0 / s, tag='left:远望站')
        for col, items, lab, val, colr in (('mid', MID, '售货损益', '%d CR' % wr['tradeProfit'], C['Loss']), ('mid', MID, '已实现', '%d CR' % wr['realized'], C['Text']),
                                           ('right', RGT, '期间净变动', '%d CR' % wr['cashDelta'], C['Text']), ('right', RGT, '当前余额', '%d CR' % RS['balance'], C['Text'])):
            tag = '%s:%s=' % (col, lab); X0, Y0, X1, Y1 = PL.ink[tag]; d_ = dL[tag]; box = (X0 + d_[0] - 6, Y0 + d_[1] - 6, X1 + d_[2] + 7, Y1 + d_[3] + 7); ebx += erase_glyphs(cv.A, base, box)
            left_ = int((cv.A[box[1]:box[3], box[0]:box[2]].mean(axis=2) > 90).sum()); run['%s: %s erased (%d px left)' % (r, tag, left_)] = left_ == 0
            y = TOP + PAD + cal['dy'] / s; cy = None
            for it in items:
                if it[0] == 'line': f = font(style(it[2]), it[2], s); y += line_h(f) / s + 8
                else:
                    h = max(line_h(font('Medium', 18, s)), line_h(font('Barlow', 26, s))) / s
                    if it[1] == lab: cy = y + 7 + h / 2
                    y += h + 14
            dl = dL['%s:%s' % (col, lab)]; value_cell(cv, val, True, colr, col_x(col)[1] + d_[2] / s, cy + (dl[1] + dl[3]) / 2.0 / s, tag)
        win = (1000, 38, 1046, 74) if r == '1080' else (1008, 36, 1056, 74)
        ft = fit(base, s, win, '352', FNH, thr=110); ebx += erase_glyphs(cv.A, base, (ft['ex'][0] - 1, ft['ex'][1] - 1, ft['ex'][2] + 1, ft['ex'][3] + 1), thr=110)
        cv.ink['toast:amount'] = put(cv.A, '264', ft['f'], ft['col'], ft['ox'], ft['oy']); cv.txt['toast:amount'] = '264'
        run['%s: notice amount fitted (%s %d px, residual %.2f) and rewritten in place' % (r, ft['face'], ft['px'], ft['res'])] = ft['res'] < 3.0
        cv.boxes += ebx

    FR = {'lg-m-hist': ('meadow', True), 'lg-r': ('relay', False), 'lg-r-hist': ('relay', True)}
    for key, (ending, opened) in FR.items():
        cv = Canvas(led.copy(), s, cal)
        if ending == 'relay': relabel_relay(cv, led)
        if opened:
            rows = HM if ending == 'meadow' else HR; shown, last = open_history(cv, led, rows, key)
            run['%s-%s: all %d history rows fit above the scroll box bottom (last baseline %d < %d)' % (key, r, len(rows), last, HG['clip'])] = shown == len(rows) and last < HG['clip']
        name = '%s-%s.png' % (key, r); dst = os.path.join(W, 'player', name); cv.save(dst)
        img = np.asarray(Image.open(dst).convert('RGB')).astype(int); changed = np.abs(img - led.astype(int)).max(axis=2) > 0; allowed = np.zeros(changed.shape, bool)
        for X0b, Y0b, X1b, Y1b in cv.boxes: allowed[Y0b:Y1b, X0b:X1b] = True
        for tb_, (X0b, Y0b, X1b, Y1b) in cv.ink.items(): allowed[Y0b - 3:Y1b + 4, X0b - 3:X1b + 4] = True
        run['%s: only the edited strings / opened rows differ from the native md-ledger (%d other px)' % (name, int((changed & ~allowed).sum()))] = int((changed & ~allowed).sum()) == 0
        texts = {t2: x2 for t2, x2 in PL.txt.items()}
        if ending == 'relay':
            texts.pop('left:麦穗站', None); texts.update({'mid:售货损益=': '%d CR' % wr['tradeProfit'], 'mid:已实现=': '%d CR' % wr['realized'], 'right:期间净变动=': '%d CR' % wr['cashDelta'], 'right:当前余额=': '%d CR' % RS['balance']})
        texts.update(cv.txt); texts['right:hist'] = '收起历史流水' if opened else '展开历史流水'
        OUT['images'][name] = {'base': OUT['captures'][r]['md-ledger'], 'texts': texts, 'ink': {k_: list(map(int, b_)) for k_, b_ in cv.ink.items()}}
    # hot areas: nav, 历史流水 button, BR-002 disclosure (ledger frames); the md-* natives reuse staging-main352's positions
    tm, bm = boxes_of(led, s, 360, 1194, 380, 470); BR = (int(round(358 * s)), tm[0], int(round(1196 * s)), bm[0] + 1)
    bh = cal['navH'] / s; x0n, x1n = col_x('left')
    navh = {('nav:' + cap.split()[0]): [int(round((x0n - 1) * s)), int(round((cal['navTop'] / s + k_i * (bh + 6)) * s)), int(round((x1n + 1) * s)), int(round((cal['navTop'] / s + k_i * (bh + 6) + bh) * s))]
            for k_i, cap in enumerate(['交易    1', '委托    2', '升级    3', '船员    4', '账本    5', '补给    6'])}
    lx0, ly0, _, ly1 = PL.ink['mid:售货损益']; vx0, vy0, vx1, vy1 = PL.ink['mid:售货损益=']; d1, d2 = dL['mid:售货损益'], dL['mid:售货损益=']   # the 售货损益 row (proposal: opens the journal)
    SP = [int(round(col_x('mid')[0] * s)), min(ly0 + d1[1], vy0 + d2[1]) - int(10 * s), int(round(col_x('mid')[1] * s)), max(ly1 + d1[3], vy1 + d2[3]) + int(10 * s)]
    for key in ('lg-m', 'lg-m-hist', 'lg-r', 'lg-r-hist'): OUT['hot'].setdefault(r, {})[key] = dict(navh, **{'hist': list(BTN), 'brs': list(BR), 'sp': SP})
OUT['images']['lg-m-1080.png'] = {'base': OUT['captures']['1080']['md-ledger'], 'texts': {'native': 'md-ledger'}}
for key in ('lg-m-hist', 'lg-r', 'lg-r-hist'):
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
mh, r1_, rh = (OUT['images']['%s-1080.png' % k]['texts'] for k in ('lg-m-hist', 'lg-r', 'lg-r-hist'))
caps = lambda t: [t['hist:%d:caption' % k] for k in range(40) if 'hist:%d:caption' % k in t]
run['lg-m-hist: newest first - 麦穗 3 U +352 (损益 -254), 抵达 麦穗 / 远望, 启明 1 U +54 (损益 -148), 领取 4 U (成本 808), …, 委托加工 -80, 买入矿料 -728'] = (
    caps(mh)[:5] == ['麦穗站 · 卖出 工程配件 3 U', '抵达 麦穗站', '抵达 远望站', '启明港 · 卖出 工程配件 1 U', '领取工程配件 4 U']
    and (mh['hist:0:cash'], mh['hist:0:mid'], mh['hist:3:cash'], mh['hist:3:mid'], mh['hist:4:mid']) == ('+352 CR', '损益 -254 CR', '+54 CR', '损益 -148 CR', '成本 808 CR')
    and '委托加工 · 矿料 → 工程配件' in caps(mh) and mh['hist:%d:cash' % caps(mh).index('委托加工 · 矿料 → 工程配件')] == '-80 CR'
    and mh['hist:%d:cash' % caps(mh).index('启明港 · 买入 矿料 4 U')] == '-728 CR' and len(caps(mh)) == 18)
run['the fee is counted once: 售货损益 = (54 + 352) - 808 = -402 and 808 = 728 + 80; no history row adds the fee to a profit'] = (
    54 + 352 - 808 == -402 == OUT['ledger']['1080']['meadow']['tradeProfit'] and not any('损益' in v and '80' in v and 'CR' in v and v.startswith('损益 -80') for v in mh.values()))
run['lg-r: 远望站, 售货损益 -490, 已实现 2863, 期间净变动 2863, 当前余额 3873, 在船成本 0, notice 264; lg-r-hist: 远望 3 U +264 (损益 -342) on top, no 麦穗 row'] = (
    r1_.get('left:远望站') == '远望站' and (r1_['mid:售货损益='], r1_['mid:已实现='], r1_['right:期间净变动='], r1_['right:当前余额='], r1_['right:当前在船成本=']) == ('-490 CR', '2863 CR', '2863 CR', '3873 CR', '0 CR')
    and r1_['toast:amount'] == '264' and caps(rh)[:4] == ['远望站 · 卖出 工程配件 3 U', '抵达 远望站', '启明港 · 卖出 工程配件 1 U', '领取工程配件 4 U']
    and (rh['hist:0:cash'], rh['hist:0:mid']) == ('+264 CR', '损益 -342 CR') and not any('麦穗' in c for c in caps(rh)) and len(caps(rh)) == 17)
TX = [t_ for v_ in OUT['images'].values() for t_ in v_['texts'].values()]
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '设定', '未实测', '实测']
run['player images carry no annotation words'] = not any(w_ in t_ for t_ in TX for w_ in BANNED)
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'ledger-review.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
json.dump(res, open(os.path.join(W, 'lg-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('LG checks', len(run), 'passed', res['passed']); [print('  FAIL', k_) for k_, v_ in run.items() if not v_]
for r in ('1080', '720'): print(r, 'hist', OUT['validation'][r]['history'], 'ledger>1', {k: d for k, d in OUT['validation'][r]['ledger'].items() if d and max(map(abs, d)) > 1})
