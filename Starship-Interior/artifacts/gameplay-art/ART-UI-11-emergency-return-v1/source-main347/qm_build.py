# ART-UI-11 MAIN347 · 石脊矿料运抵启明港 → 卸货结算 → 下一笔生意 (Claude, 2026-11-04)
# The 12 U of 石脊矿料外运 are contract cargo: unloading at 启明港 hands them to the client and they never enter the player's own hold
# (economy.hold.ore). 委托加工 at 启明港 takes only the player's own ore (WayfarerProcessing.cpp: Input 4 U ore from economy.hold, Fee 80 CR,
# 2 voyages, collect at 启明港; refusals 「需要自带 4 U 矿料。」 / 「加工费不足，需要 80 CR。」 / 「已有加工单，领取成品后可再下单。」...). In the measured
# MAIN346/347 save the own hold is empty (water / food / medicine / ore / parts 0 U), so after delivery the player has no ore to process
# and must buy it (启明港 is a station: WFEconomy::CanTrade buys and sells every listed good; 石脊 only sells ore).
# Frames (installed F2 workbench controls drawn with the yr kit on the real 启明港 F2 capture, supply1080 bb6ec164 / supply720 e98f4cce):
#   qm-ledger          账本 right after the BR-002 settlement: 委托净收 / 已实现 / 期间净变动 / 当前余额 blank (not measured), 售货损益 0, 维修支出 0
#   qm-factory-none    委托加工, own ore 0 U: the contract ore is shown as handed over, one reason beside the blocked 确认加工, exit 买入矿料
#   qm-trade-buy       交易 · 矿料, buy quote for the 4 U the job needs: 应付 and 交易后余额 blank (port price not measured), 交易后余舱 20 U
#   qm-factory-quote   委托加工 with 4 U own ore aboard: 加工费 80 CR (installed constant), 付款后余额 blank, 确认加工
# Proposal (what differs from the installed ProcessingPanel): the mid column lists 自营矿料 (the only ore that can be processed) and the
# contract ore as 「已交客户」; the right column shows the recipe as rows and the refusal at once beside the blocked action with one exit,
# instead of a button that reveals 「需要自带 4 U 矿料。」 only after a click.
# Checks: the kit layout is first rebuilt against current-build captures (mine-settled ledger, c2-trade goods list) text box by text box.
# Usage: python qm_build.py <游戏 root> <work dir>
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
_src = open(os.path.join(HERE, 'yr_build.py'), encoding='utf-8').read()
exec(_src[_src.index('import sys, os, json, math, hashlib'):_src.index('\nERASE = [')])        # the kit, as frozen in yr_build.py
exec(open(os.path.join(HERE, 'wb_badge.py'), encoding='utf-8').read())                               # tab geometry, 限速 badge, nav rows
sys.path.insert(0, HERE)
from fitkit import fit
FN = {'Barlow': BARLOW, **{w_: HOS % w_ for w_ in ('Medium', 'Regular', 'Bold')}}
REF = {'settled': {'1080': os.path.join(EV, '20261104-140850-playable273-offers1080-46fd35d3', 'mine-settled.png'),
                   '720': os.path.join(EV, '20261104-140942-playable273-offers720-e72cb9c8', 'mine-settled.png')},
       'trade': {'1080': os.path.join(EV, '20261103-012618-playable273-workbench1080-a31c9fda', 'c2-trade.png'),
                 '720': os.path.join(EV, '20261103-012916-playable273-workbench720-5a62b091', 'c2-trade.png')}}
FIXTURE = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Builds', 'Wayfarer-Playable-346', 'Windows', 'WayfarerCandidate', 'Automation', 'Verification',
                       'save_package_a4d5e1a3aeab425ba0ec0d818a061780', 'settled-mine.json')
DISC_EDGE = (64, 88, 94)                                                                          # measured disclosure border (mine-settled)


def load_json(p):
    b = open(p, 'rb').read()
    for enc in ('utf-16', 'utf-8-sig'):
        try: return json.loads(b.decode(enc))
        except Exception: pass
    raise ValueError(p)


STATE = load_json(FIXTURE); ECO = STATE['economy']
OWN = {k: v['units'] for k, v in ECO['hold'].items()}
FACTS = {'own': OWN, 'credits_before': STATE['credits'], 'industry': 'industry' in ECO, 'processing': ECO.get('processing'), 'contractUnits': 12, 'contractNetCap': 1827,
         'fee': 80, 'input': 4, 'output': 4, 'cycles': 2, 'capacity': 24}
NAV = ['交易    1', '委托    2', '升级    3', '船员    4', '账本    5', '补给    6', '船坞    7', '委托加工']
GOODS = [('parts', '工程配件'), ('water', '净水'), ('food', '食品'), ('medicine', '药品'), ('ore', '矿料')]        # Goods298: parts first, then the 启明港 list
ERASE_Q = [(50, 116, 320, 176), (50, 176, 312, 612), (352, 120, 1202, 224), (1244, 120, 1872, 230), (1244, 968, 1872, 1028), (762, 926, 1158, 986)]
BL = '{blank} CR'


# ---------------------------------------------------------------- layout helpers on top of the kit
def stack_at(cv, col, items, y=None):
    x0, x1 = col_x(col); s = cv.s; y = TOP + PAD + cv.cal['dy'] / s if y is None else y
    for it in items:
        if it[0] == 'line':
            _, txt, size, color = it; f = font(style(size), size, s); h = line_h(f) / s
            cv.text(txt, style(size), size, color, x0, y + 4 + h / 2, tag='%s:%s' % (col, txt)); y += h + 8
        else:
            _, label, value, numeric, color = it; fl = font('Medium', 18, s); fv = font('Barlow', 26, s) if numeric else font('Medium', 22, s)
            h = max(line_h(fl), line_h(fv)) / s; cy = y + 7 + h / 2
            cv.text(label, 'Medium', 18, C['Secondary'], x0, cy, tag='%s:%s' % (col, label))
            if value is not None: value_cell(cv, value, numeric, color, x1, cy, '%s:%s=' % (col, label))
            y += h + 14
    return y


def disclosure(cv, col, y, caption, cal_d):
    """installed Disclosure button (HUD Button): Action fill, measured border, caption Style(17) Text (fit: Regular 23 / 15 px); geometry measured on mine-settled"""
    x0, x1 = col_x(col); s = cv.s; t = y + cal_d['gap']; b = t + cal_d['h']
    cv.rect(x0, t, x1 + 1 / s, b, C['ActionFill'], alpha=0.9, edge=DISC_EDGE)
    cv.text(caption, 'Regular', 17, C['Text'], x0 + cal_d['dx'], (t + b) / 2 + cal_d['dcy'], tag='%s:disc:%s' % (col, caption))
    cv.buttons['disc:' + caption] = [int(round(x0 * s)), int(round(t * s)), int(round((x1 + 1 / s) * s)), int(round(b * s))]
    return b + cal_d['after']


def trade_row(cv, y, label, value, selected, tag):
    """installed Trade298 goods row: SButton Row, content padding 14 / 7, slot padding 0 / 3, DataRow numeric (Barlow 26)"""
    x0, x1 = col_x('mid'); s = cv.s; h = max(line_h(font('Medium', 18, s)), line_h(font('Barlow', 26, s))) / s; y0 = y + 3; y1 = y0 + 7 + h + 7
    if selected: cv.rect(x0, y0, x1, y1, C['Chosen']); cv.rect(x0, y0, x0 + 4, y1, C['Amber'])
    cy = y0 + 7 + h / 2
    cv.text(label, 'Medium', 18, C['Secondary'], x0 + 14, cy, tag='list:' + tag)
    value_cell(cv, value, True, C['Text'], x1 - 14, cy, 'list:' + tag + '=')
    cv.buttons['good:' + tag] = [int(round(x0 * s)), int(round(y0 * s)), int(round(x1 * s)), int(round(y1 * s))]
    return y1 + 3


def qty_row(cv, y, qty, can_minus, can_plus):
    """installed QuantityRow: − / + BenchButtons (Style 19, padding 14 / 9), the amount Plain(22) centred, slot padding 0 / 10"""
    x0, x1 = col_x('right'); s = cv.s; f = font('Medium', 19, s); h = line_h(f) / s + 18; t = y + 10
    for cap, x, on in (('−', x0, can_minus), ('+', None, can_plus)):
        w = f.getlength(cap) / s + 28; xa = x if x is not None else x1 - w
        if on: cv.rect(xa, t, xa + w, t + h, C['ActionFill'], alpha=0.9, edge=C['ActionEdge']); ink = C['Text']
        else: cv.rect(xa, t, xa + w, t + h, C['OffFill'], edge=C['OffEdge']); ink = C['Disabled']
        cv.text(cap, 'Medium', 19, ink, xa + 14, t + h / 2, tag='qty:' + cap); cv.buttons['qty:' + cap] = [int(round(xa * s)), int(round(t * s)), int(round((xa + w) * s)), int(round((t + h) * s))]
    fq = font('Medium', 22, s); cv.text('%d U' % qty, 'Medium', 22, C['Text'], (x0 + x1) / 2 - fq.getlength('%d U' % qty) / s / 2, t + h / 2, tag='qty:amount')
    return t + h + 10


def amber_mask(A):
    A = np.asarray(A, float); return (np.abs(A[..., 0] - 255) < 12) & (np.abs(A[..., 1] - 181) < 14) & (np.abs(A[..., 2] - 71) < 18)


def compare(cv, capA, tags):
    """captured ink box of every drawn tag (bright text, window +-8 px) against the drawn ink box"""
    out = {}
    for tag in tags:
        x0, y0, x1, y1 = cv.ink[tag]; win = (x0 - 8, y0 - 8, x1 + 9, y1 + 9); reg = capA[win[1]:win[3], win[0]:win[2]]; m = reg.mean(axis=2) > 100
        yy, xx = np.nonzero(m); out[tag] = None if not len(yy) else [int(win[0] + xx.min() - x0), int(win[1] + yy.min() - y0), int(win[0] + xx.max() - x1), int(win[1] + yy.max() - y1)]
    return out


def calib(A, s, title):
    bright = np.asarray(A, float).mean(axis=2) > 150; X0, Y0, X1, Y1 = [int(round(v * s)) for v in (340, 110, 900, 180)]; yyb, _ = np.nonzero(bright[Y0:Y1, X0:X1])
    probe = Canvas(np.asarray(A, float), s, {'dy': 0.0}); stack_at(probe, 'mid', [('line', title, 30, C['Text'])]); return float(Y0 + yyb.min() - probe.ink['mid:' + title][1])


# ---------------------------------------------------------------- frames
STATES = {
    'qm-ledger': {'nav': '账本    5',
                  'mid': [('line', '最近结算', 30, C['Text']), ('row', '委托净收', BL, True, C['Good']), ('row', '售货损益', '0 CR', True, C['Good']),
                          ('row', '维修支出', '0 CR', True, C['Text']), ('row', '已实现', BL, True, C['Text'])], 'midDisc': '展开BR-002 结算单',
                  'right': [('line', '现金', 30, C['Text']), ('row', '期间净变动', BL, True, C['Text']), ('row', '当前余额', BL, True, C['Text']),
                            ('row', '当前在船成本', '0 CR', True, C['Text'])], 'rightDisc': '展开历史流水', 'actions': []},
    'qm-factory-none': {'nav': '委托加工',
                        'mid': [('line', '委托加工', 30, C['Text']), ('row', '自营矿料', '0 U', False, C['Text']), ('row', '委托矿料', '已交客户', False, C['Secondary'])],
                        'right': [('line', '工程配件', 30, C['Text']), ('row', '投入', '自营矿料 4 U', False, C['Text']), ('row', '产出', '工程配件 4 U', False, C['Text']),
                                  ('row', '工期', '两段航程', False, C['Text']), ('row', '领取', '启明港', False, C['Text'])],
                        'actions': [('确认加工', 'disabled'), ('买入矿料', 'primary')], 'reason': '需要自带 4 U 矿料。'},
    'qm-trade-buy': {'nav': '交易    1', 'trade': {'sel': 'ore', 'held': {g: 0 for g, _ in GOODS}},
                     'right': [('line', '矿料', 30, C['Text'])], 'qty': 4,
                     'after': [('row', '买入', '4 U', False, C['Text']), ('row', '应付', BL, True, C['Text']), ('row', '交易后余额', BL, True, C['Text']),
                               ('row', '交易后余舱', '20 U', False, C['Text'])],
                     'actions': [('确认买入 4 U', 'primary'), ('取消报价', 'action')]},
    'qm-factory-quote': {'nav': '委托加工',
                         'mid': [('line', '委托加工', 30, C['Text']), ('row', '自营矿料', '4 U', False, C['Text']), ('row', '委托矿料', '已交客户', False, C['Secondary'])],
                         'right': [('line', '工程配件', 30, C['Text']), ('row', '投入', '自营矿料 4 U', False, C['Text']), ('row', '产出', '工程配件 4 U', False, C['Text']),
                                   ('row', '工期', '两段航程', False, C['Text']), ('row', '领取', '启明港', False, C['Text']), ('row', '加工费', '80 CR', True, C['Text']),
                                   ('row', '付款后余额', BL, True, C['Text'])],
                         'actions': [('确认加工', 'primary')]},
}
for d_ in ('player', 'data'): os.makedirs(os.path.join(W, d_), exist_ok=True)
OUT = {'generator': 'qm_build.py', 'facts': FACTS, 'bases': {r: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for r, p in BASES.items()},
       'references': {k: {r: {'path': os.path.relpath(p, ROOT).replace('\\', '/'), 'sha256': sha(p)} for r, p in v.items()} for k, v in REF.items()},
       'validation': {}, 'images': {}, 'hot': {}, 'states': {k: {kk: vv for kk, vv in v.items() if kk not in ('mid', 'right', 'after')} for k, v in STATES.items()}}
run = {}
for r, path in BASES.items():
    base = np.asarray(Image.open(path).convert('RGB')).astype(float); s = base.shape[0] / 1080.0
    # ---- calibration on the 启明港 补给 capture (as nx_build.py / yr_build.py)
    am = amber_mask(base); yy, _ = np.nonzero(am[int(150 * s):, :int(70 * s)])
    yy2, xx2 = np.nonzero(am[int(900 * s):, int(1200 * s):]); bb = (int(1200 * s) + xx2.min(), int(900 * s) + yy2.min(), int(1200 * s) + xx2.max(), int(900 * s) + yy2.max())
    cal = {'navTop': int(150 * s) + int(yy.min()), 'navH': int(yy.max() - yy.min() + 1), 'buttonH': bb[3] - bb[1] + 1, 'buttonBottom': bb[3] + 1, 'dy': calib(base, s, '随船备件')}
    dv = tab_check(base, s); run['%s: tab labels sit where the badge geometry predicts, within 3 px' % r] = max(abs(v) for d in dv for v in d) <= 3
    # ---- validation 1: the current-build 账本 (mine-settled, MAIN347 run) rebuilt with the kit; disclosure geometry measured on it
    S_ = np.asarray(Image.open(REF['settled'][r]).convert('RGB')).astype(float); calS = dict(cal, dy=calib(S_, s, '最近结算'))
    V = Canvas(S_.copy(), s, calS)
    ym = stack_at(V, 'mid', [('line', '最近结算', 30, C['Text']), ('row', '委托净收', '1617 CR', True, C['Good']), ('row', '售货损益', '0 CR', True, C['Good']),
                             ('row', '维修支出', '91 CR', True, C['Text']), ('row', '已实现', '1526 CR', True, C['Text'])])
    yr_ = stack_at(V, 'right', [('line', '现金', 30, C['Text']), ('row', '期间净变动', '1526 CR', True, C['Text']), ('row', '当前余额', '2536 CR', True, C['Text']),
                                ('row', '当前在船成本', '0 CR', True, C['Text'])])
    edge = S_.mean(axis=2) > 45; X0 = int(round(600 * s))                                        # the border rows (fill ~29, panel ~22, edge ~82)
    rows = np.nonzero(edge[int(380 * s):int(470 * s), X0])[0] + int(380 * s); bt, bbm = int(rows.min()), int(rows.max())
    od = fit(S_, s, (364, 410, 600, 442), '展开BR-001 结算单', FN, thr=100)
    hc = (bt + bbm + 1) / 2.0 / s; f19 = font('Regular', 17, s); a_, d_ = f19.getmetrics()
    cal_d = {'gap': bt / s - ym, 'h': (bbm + 1 - bt) / s, 'dx': (od['ox'] + od['bb'][0]) / s - col_x('mid')[0] - (f19.getbbox('展')[0]) / s, 'dcy': 0.0, 'after': 4.0}
    probe = Canvas(S_.copy(), s, calS); disclosure(probe, 'mid', ym, '展开BR-001 结算单', cal_d); cal_d['dcy'] = (od['ink'][1] - probe.ink['mid:disc:展开BR-001 结算单'][1]) / s
    rows_r = np.nonzero(edge[int(330 * s):int(410 * s), int(round(1500 * s))])[0] + int(330 * s)
    run['%s: the 历史流水 box sits the same gap below the cash rows (%.1f vs %.1f units)' % (r, rows_r.min() / s - yr_, cal_d['gap'])] = abs(rows_r.min() / s - yr_ - cal_d['gap']) <= 2
    V2 = Canvas(S_.copy(), s, calS); stack_at(V2, 'mid', [('line', '最近结算', 30, C['Text']), ('row', '委托净收', '1617 CR', True, C['Good']), ('row', '售货损益', '0 CR', True, C['Good']),
                                                       ('row', '维修支出', '91 CR', True, C['Text']), ('row', '已实现', '1526 CR', True, C['Text'])])
    disclosure(V2, 'mid', ym, '展开BR-001 结算单', cal_d); stack_at(V2, 'right', [('line', '现金', 30, C['Text']), ('row', '期间净变动', '1526 CR', True, C['Text']),
                                                                        ('row', '当前余额', '2536 CR', True, C['Text']), ('row', '当前在船成本', '0 CR', True, C['Text'])])
    disclosure(V2, 'right', yr_, '展开历史流水', cal_d)
    devL = compare(V2, S_, list(V2.ink)); worstL = max(max(abs(v) for v in d) for d in devL.values() if d)
    run['%s: the installed 账本 rebuilt by the kit matches mine-settled, every text box within 2 px (worst %d)' % (r, worstL)] = all(devL.values()) and worstL <= 2
    # ---- validation 2: the 交易 goods list (c2-trade at 启明港) rebuilt with the kit rows
    T_ = np.asarray(Image.open(REF['trade'][r]).convert('RGB')).astype(float); calT = dict(cal, dy=calib(T_, s, '交易'))
    V3 = Canvas(T_.copy(), s, calT); y = stack_at(V3, 'mid', [('line', '交易', 30, C['Text']), ('row', '货品', '持货', False, C['Text'])])
    for g, nm in GOODS: y = trade_row(V3, y, nm, '%d U' % {'parts': 4, 'ore': 4}.get(g, 0), g == 'parts', g)
    balance_row(V3, 2388)
    devT = compare(V3, T_, list(V3.ink)); worstT = max(max(abs(v) for v in d) for d in devT.values() if d)
    run['%s: the installed 交易 goods list rebuilt by the kit matches c2-trade, every text box within 2 px (worst %d)' % (r, worstT)] = all(devT.values()) and worstT <= 2
    OUT['validation'][r] = {'cal': cal, 'disclosure': cal_d, 'ledgerDev': devL, 'tradeDev': devT, 'discFit': {'face': od['face'], 'px': od['px'], 'res': round(od['res'], 2)}}
    # ---- frames
    for key, st in STATES.items():
        cv = Canvas(base, s, cal)
        for b in ERASE_Q: cv.erase(*b)
        stack_at(cv, 'left', [('line', '启明港', 28, C['Text'])]); nav_rows(cv, NAV, st['nav'])
        if 'trade' in st:
            y = stack_at(cv, 'mid', [('line', '交易', 30, C['Text']), ('row', '货品', '持货', False, C['Text'])])
            for g, nm in GOODS: y = trade_row(cv, y, nm, '%d U' % st['trade']['held'][g], g == st['trade']['sel'], g)
            balance_row(cv, BL)
            y = stack_at(cv, 'right', st['right']); y = qty_row(cv, y, st['qty'], st['qty'] > 1, True); stack_at(cv, 'right', st['after'], y)
        else:
            y = stack_at(cv, 'mid', st['mid'])
            if st.get('midDisc'): disclosure(cv, 'mid', y, st['midDisc'], cal_d)
            y = stack_at(cv, 'right', st['right'])
            if st.get('rightDisc'): disclosure(cv, 'right', y, st['rightDisc'], cal_d)
        if st['actions']: actions(cv, 'right', st['actions'], st.get('reason'))
        badge(cv)
        name = '%s-%s.png' % (key, r); dst = os.path.join(W, 'player', name); cv.save(dst)
        img = np.asarray(Image.open(dst).convert('RGB')).astype(int); changed = np.abs(img - base.astype(int)).max(axis=2) > 0; allowed = np.zeros(changed.shape, bool)
        for X0_, Y0_, X1_, Y1_ in cv.boxes: allowed[Y0_:Y1_, X0_:X1_] = True
        for t_, (X0_, Y0_, X1_, Y1_) in cv.ink.items(): allowed[Y0_ - 3:Y1_ + 4, X0_ - 3:X1_ + 4] = True
        run['%s: only the edited controls differ from the capture' % name] = int((changed & ~allowed).sum()) == 0
        for col in ('mid', 'right'):
            lo_, hi_ = int(round(col_x(col)[0] * s)) - 2, int(round(col_x(col)[1] * s)) + 2
            run['%s: every %s text stays in its column' % (name, col)] = all(lo_ <= b[0] and b[2] <= hi_ for t_, b in cv.ink.items() if t_.split(':')[0] in (col, 'list' if col == 'mid' else 'btn'))
        if st['actions']:
            top = min(cv.buttons[a][1] for a, _ in st['actions']); reason_top = min([b[1] for t_, b in cv.ink.items() if t_.startswith('reason:')] or [top])
            run['%s: the content ends above the reason and the actions' % name] = max(b[3] for t_, b in cv.ink.items() if t_.startswith('right:') or t_.startswith('qty:')) < reason_top - 16 * s
            prim = [a for a, k in st['actions'] if k == 'primary']
            run['%s: one primary action (%s)' % (name, prim[0])] = len(prim) == 1 and all(
                (amber_mask(img[cv.buttons[a][1]:cv.buttons[a][3], cv.buttons[a][0]:cv.buttons[a][2]]).mean() > 0.6) == (k == 'primary') for a, k in st['actions'])
        OUT['images'][name] = {'texts': dict(cv.txt), 'ink': {k_: list(map(int, b)) for k_, b in cv.ink.items()}}
        hot = {k_: v_ for k_, v_ in cv.buttons.items()}
        # nav hot areas (rows drawn by nav_rows: top5 = cal navTop, pitch navH + 6)
        bh = cal['navH'] / s; top5 = cal['navTop'] / s; x0n, x1n = col_x('left')
        for k_i, cap in enumerate(NAV):
            yt = top5 - (5 - k_i) * (bh + 6); hot['nav:' + cap.split()[0]] = [int(round((x0n - 1) * s)), int(round(yt * s)), int(round((x1n + 1) * s)), int(round((yt + bh) * s))]
        OUT['hot'].setdefault(r, {})[key] = hot
for key in STATES:
    run['%s: 720p and 1080p carry the same strings' % key] = OUT['images']['%s-720.png' % key]['texts'] == OUT['images']['%s-1080.png' % key]['texts']
run['measured save (MAIN346 fixture): own hold empty (water / food / medicine / ore / parts 0 U), 2536 CR before BR-002, no processing job'] = (
    all(v == 0 for v in OWN.values()) and FACTS['credits_before'] == 2536 and not (FACTS['processing'] or {}).get('job'))
run['processing constants as installed: 4 U ore -> 4 U parts, 80 CR, 2 voyages, 启明港 only'] = (FACTS['fee'], FACTS['input'], FACTS['output'], FACTS['cycles']) == (80, 4, 4, 2)
run['the trade quote leaves 20 U free (24 U hold, 0 U own cargo after the 12 U contract left, 4 U bought)'] = FACTS['capacity'] - sum(OWN.values()) - 4 == 20
TX = [t_ for v_ in OUT['images'].values() for t_ in v_['texts'].values()]
BANNED = ['样板', '建议', '现装', '提案', '未定', '待定', '占位', 'TODO', '方案', '测试', '演练', '设定', '未实测', '实测']
run['player images carry no annotation words'] = not any(w_ in t_ for t_ in TX for w_ in BANNED)
run['unmeasured amounts are blank, never a number: 委托净收, 已实现, 期间净变动, 当前余额, 余额, 应付, 交易后余额, 付款后余额'] = all(
    any(t_.startswith(k_) for t_ in OUT['images']['%s-1080.png' % f_]['ink']) for f_, k_ in (('qm-ledger', 'mid:委托净收=tail'), ('qm-ledger', 'right:当前余额=tail'),
                                                                                          ('qm-trade-buy', 'right:应付=tail'), ('qm-factory-quote', 'right:付款后余额=tail')))
run = {k_: bool(v_) for k_, v_ in run.items()}
res = {'checks': len(run), 'passed': all(run.values()), 'run': run}
json.dump(OUT, open(os.path.join(W, 'data', 'next-business.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
json.dump(res, open(os.path.join(W, 'qm-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('QM checks', len(run), 'passed', res['passed'], [k_ for k_, v_ in run.items() if not v_])
for r in BASES: print(r, 'ledger dev', {k: v for k, v in OUT['validation'][r]['ledgerDev'].items() if v and max(map(abs, v)) > 1}, 'trade dev', {k: v for k, v in OUT['validation'][r]['tradeDev'].items() if v and max(map(abs, v)) > 1}, OUT['validation'][r]['disclosure'])
