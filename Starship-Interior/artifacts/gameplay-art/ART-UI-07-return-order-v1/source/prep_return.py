# ART-UI-07-RETURN-ORDER (Claude, MAIN309): reads the Return309 final review (14 client frames per resolution, one BR-002 -> BR-003
# run on Wayfarer-Preview-309-r2) and writes work/frames.json for the sample:
# - every PNG checked against the review's SHA; the two resolutions' records (contract, stage, dock, balance, ore, on board, carrier
#   busy, received, paid counts, visible texts) must be equal, and equal to the capture's own phase-61 / phase-62 records;
# - the action that led to each frame, tied to WayfarerReturnOrder309.inl by asserted source lines (never typed from memory);
# - the lit (amber) buttons found in each picture, the grey ones placed from the lit rows, each with its text brightness;
# - the order-list rows, the slots, the return point, the 限速 badge, the cart icon, each measured on both resolutions;
# - the changed regions between each pair of pictures the sample can show one after the other (|diff| > 24 on any channel).
# Usage: python prep_return.py <游戏 root> <work dir>
import sys, os, json, hashlib, re
from collections import deque
import numpy as np
from PIL import Image
ROOT, W = sys.argv[1:3]
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
REVIEW = 'Automation/Evidence/Return309/final/return-frames.json'
INSTALLED = 'Automation/Evidence/Return309/installed-final.json'
SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
HARNESS, BENCH, IFACE, SESSION = SRC + 'WayfarerReturnOrder309.inl', SRC + 'WayfarerWorkbench298.inl', SRC + 'WayfarerInterface225.cpp', SRC + 'WayfarerSession.cpp'
lab = lambda rel: os.path.join(LAB, *rel.split('/'))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
rd = lambda rel: open(lab(rel), encoding='utf-8').read()
review = json.load(open(lab(REVIEW), encoding='utf-8'))
installed = json.load(open(lab(INSTALLED), encoding='utf-8'))
TIERS = ('720', '1080')
# ---------- the capture's own order and actions (asserted against the harness source) ----------
h = rd(HARNESS)
# Return309/final was recorded by Wayfarer-Preview-309-r2. The harness has since grown MAIN310 steps (the source is untracked, the
# 309-r2 text is not kept): phase 61 is unchanged, phase 62 keeps the 309 steps in order with four more in between, which this
# round's pictures do not have. Only lines still present verbatim are used below.
assert 'const TCHAR* Next[]={TEXT("unloading"),TEXT("final-return"),TEXT("parked"),TEXT("refresh-failed"),TEXT("orders"),TEXT("preview"),TEXT("accepted")};' in h
load_now = re.findall(r'TEXT\("([a-z-]+)"\)', re.search(r'const TCHAR\* Load\[\]=\{(.*?)\};', h, re.S)[1])
ORDER = ['unloading', 'final-return', 'parked', 'refresh-failed', 'orders', 'preview', 'accepted', 'reopened', 'load-failed', 'loading', 'ready', 'arrived', 'paid', 'complete']
assert list(review['720']['frames']) == ORDER and list(review['1080']['frames']) == ORDER
it = iter(load_now); assert all(e in it for e in ORDER[7:]), load_now          # the 309 steps, in order, inside today's list
NOT_RECORDED = [e for e in load_now if e not in ORDER]
assert NOT_RECORDED == ['last-return', 'depart-failed', 'departed', 'work-in-flight'], NOT_RECORDED
ACT = {  # what was done before each picture; each line below must be in the harness verbatim
    'unloading': ('Click(TEXT("helm:deliver"))&&C.TransferOutbound()&&C.PendingUnits()==20&&Credits()==2388', '航行台「交付并卸货」，BR-002 结算，自动切到作业台'),
    'final-return': ('WaitUntil([&](){return C.FinalReturn();})&&C.PendingUnits()==0&&C.Busy()&&!G.Act(TEXT("next"));\n            Click(TEXT("act:next"));Ok&=G.Session.ContractId()==TEXT("BR-002")',
                     '等到最后一车回程（待卸 0、搬运车仍忙）；此时点「查看新订单」，不响应，仍是 BR-002'),
    'parked': ('WaitUntil([&](){return !C.Busy();})&&C.ReceivedThisBatch()==20&&Paid(TEXT("BR-002"))==1', '等搬运车归位：本批入库 20 U，BR-002 只结算一次'),
    'refresh-failed': ('RefuseWrite(TEXT("act:next"))&&G.Session.ContractId()==TEXT("BR-002")&&G.Session.Stage()==TEXT("settled")&&Credits()==2388',
                       '锁住存档后点「查看新订单」：写盘失败，存档不变，仍是 BR-002'),
    'orders': ('Press(Pilot,EKeys::Enter)&&G.Session.ContractId()==TEXT("BR-003")&&G.Session.Stage()==TEXT("available")', 'Enter（原位重试）：订单刷新，打开远望委托页'),
    'preview': ('Click(TEXT("order:bulk"))&&Json(G.Session.Data())==Before', '点「工程物资」：只预览，存档不变'),
    'accepted': ('Click(TEXT("act:accept"))&&G.Session.Stage()==TEXT("loading")&&!C.Busy()&&I(G.Session.Data(),"loaded")==0', '点「接取委托」：阶段 loading，已装 0'),
    'reopened': ('S(G.Session.Data(),"order_key")==TEXT("bulk")&&Press(Pilot,EKeys::F2)&&Press(Pilot,EKeys::Two)', '保存退出后重开（第二段），F2 → 2 回到委托页'),
    'load-failed': ('RefuseWrite(TEXT("act:load"))&&G.Session.Stage()==TEXT("loading")&&I(G.Session.Data(),"loaded")==0&&Credits()==2388',
                    '锁住存档后点「一键装货」：写盘失败，已装仍 0'),
    'loading': ('Press(Pilot,EKeys::Enter)&&C.Busy()&&!C.TransferOutbound()&&G.Session.Stage()==TEXT("rendezvous")&&\n            !G.Act(TEXT("load"))&&Press(Pilot,EKeys::C)&&G.Flight.State.Dock==TEXT("relay")&&!G.Flight.Cruise',
                '原位 Enter 重试：保存成功，搬运车开始装货，自动切到作业台；此时按 C，不启航'),
    'ready': ('WaitUntil([&](){return !C.Busy();})&&G.Flight.CanTravel&&G.Session.Dock()==TEXT("relay")', '等装完：搬运车空闲，可以启航'),
    'arrived': ('WaitUntil([&](){return G.Flight.State.Dock==TEXT("haven");})&&G.Session.Allowed(TEXT("deliver"))',
                '按 C 启航，航行到启明停靠（本段未录画面），F1 回航行台'),
    'paid': ('Click(TEXT("helm:deliver"))&&C.TransferOutbound()&&C.PendingUnits()==20&&Credits()==4018&&Paid(TEXT("BR-003"))==1', '「交付并卸货」：BR-003 结算 +1630 CR，待卸 20 U'),
    'complete': ('WaitUntil([&](){return !C.Busy();})&&C.ReceivedThisBatch()==20&&Paid(TEXT("BR-002"))==1&&\n            Paid(TEXT("BR-003"))==1&&!G.Act(TEXT("deliver"))&&G.Session.Stage()==TEXT("settled")',
                 '等卸完：入库 20 U；测试随后再调用一次交付（被拒）'),
}
for e, (line, _) in ACT.items():
    assert line in h, (e, line)
assert 'const bool First=Phase==61;' in h
# the notice in the last picture is the refusal of that extra delivery call: with the cargo idle, Act() reaches Session.Act(), whose
# refusal becomes the message; in final-return the cargo was busy, so the same kind of call returned before touching the message
GAMEPLAY = SRC + 'WayfarerGameplay.cpp'
assert 'if(!Allowed(Action))return Failure(TEXT("当前条件不满足。"));' in rd(SESSION)
assert 'return !Blocked()&&!Cargo.Busy()&&(Remote||Nearby);' in rd(GAMEPLAY) and 'auto Result=Session.Act(Action);Message=Result.Message;' in rd(GAMEPLAY)
# the 限速 badge: CargoBadge shows it whenever the flight UI is limited, and a failed save counts as limited
bench, iface = rd(BENCH), rd(IFACE)
BADGE_LINE = 'if(UI.Limited&&!ShowDeliveryRetry())return TEXT("限速");'
LIMIT_LINE = 'R.Limited=R.Limit<180||F.SaveFailed||G.EmergencyLighting()||Bypass||Deferred;'
assert BADGE_LINE in bench and LIMIT_LINE in iface
lineno = lambda text, s: text[:text.index(s)].count('\n') + 1
SOURCE_LINES = {'badge': [BENCH, lineno(bench, BADGE_LINE)], 'limited': [IFACE, lineno(iface, LIMIT_LINE)],
                'refreshFailure': [BENCH, lineno(bench, 'return TEXT("订单刷新未保存，仍保留上一单。");')],
                'loadFailure': [BENCH, lineno(bench, 'return TEXT("装货未保存，货物尚未转运。");')],
                'retryLabel': [BENCH, lineno(bench, 'return Action==TEXT("next")?TEXT("重试刷新订单"):TEXT("重试装货");')],
                'finalReturn': [BENCH, lineno(bench, 'case Phase::FinalReturn:return FString(TEXT("搬运车归位中"));')],
                'refused': [SESSION, lineno(rd(SESSION), 'return Failure(TEXT("当前条件不满足。"))')],
                'actMessage': [GAMEPLAY, lineno(rd(GAMEPLAY), 'auto Result=Session.Act(Action);Message=Result.Message;')]}
# MAIN310 departure rules in today's source (the four steps this round has no picture of)
HUD = SRC + 'WayfarerClientHUD.cpp'
DEP = {'cause': (BENCH, 'if(C.FinalReturn())return TEXT("搬运车归位后可启航。");'), 'busyCause': (BENCH, 'if(C.Busy())return FString::Printf(TEXT("还要%s %d U。")'),
       'refuse': (BENCH, 'Refusal=Why.IsEmpty()?TEXT("暂不能启航"):Why;'), 'leave': (BENCH, 'if(LeavingCargo&&G.Flight.State.Dock.IsEmpty()&&G.Flight.Cruise){'),
       'toHelm': (BENCH, '            Switch298(EBench::Helm);\n        }else{\n            if(LeavingCargo&&G.Flight.SaveFailed)UnsavedOrderStep=TEXT("travel");'),
       'retryLabel': (BENCH, 'RetryWorkDeparture()?TEXT("重试启航   C"):TEXT("启航   C")'), 'notice': (HUD, 'RetryWorkDeparture()?FString(TEXT("启航未保存，仍在泊位。"))'),
       'f3InFlight': (HARNESS, 'case 7: Ok=Press(Pilot,EKeys::F3)&&G.Flight.Cruise&&!C.Busy();'), 'pumps': (HARNESS, 'TEXT("冷却泵组")')}
for k, (f, s_) in DEP.items():
    assert s_ in rd(f), (k, s_)
    SOURCE_LINES['dep.' + k] = [f, lineno(rd(f), s_)]
# ---------- frames and records ----------
REC = ('contract', 'stage', 'dock', 'balance', 'ore', 'onBoard', 'cargoBusy', 'received', 'paidPrevious', 'paidReturn', 'texts')
frames, src = {}, {}
for t in TIERS:
    T = review[t]; folder = T['folder']; status = json.load(open(lab(folder + '/status.json'), encoding='utf-8'))
    assert status['passed'] and status['sha256'] == installed['shippingExeSHA256'] and status['phases'] == [61, 62, 63]
    assert not status['personalSaveAccessed'] and status['resolution'] == ([1280, 720] if t == '720' else [1920, 1080])
    phase = {}
    for p in (61, 62):
        J = json.load(open(lab('%s/phase-%d.json' % (folder, p)), encoding='utf-8')); assert J['passed'] and J['actualPackagedClient']
        for im in J['presentationMetrics']['images']:
            phase[im['event']] = (p, im)
    p63 = json.load(open(lab(folder + '/phase-63.json'), encoding='utf-8')); assert p63['passed']
    src[t] = {'folder': folder, 'status': folder + '/status.json', 'exeSha256': status['sha256'], 'phase63': [c['name'] for c in p63['checks']]}
    for e in ORDER:
        r = T['frames'][e]; path = lab(folder + '/' + r['file']); d = sha(path)
        assert d == r['sha256'], (t, e)
        assert {k: phase[e][1][k] for k in REC} == {k: r[k] for k in REC}, (t, e, 'differs from the capture record')
        im = Image.open(path); assert im.size == ((1280, 720) if t == '720' else (1920, 1080))
        frames.setdefault(e, {'event': e, 'segment': phase[e][0], **{k: r[k] for k in REC}, 'res': {}})
        assert {k: frames[e][k] for k in REC} == {k: r[k] for k in REC}, (e, 'the two resolutions differ')
        frames[e]['res'][t] = {'png': folder + '/' + r['file'], 'sha256': d}
for e in ORDER:
    frames[e]['did'] = ACT[e][1]
# ---------- measurements ----------
px = {t: {e: np.asarray(Image.open(lab(frames[e]['res'][t]['png'])).convert('RGB')).astype(np.int16) for e in ORDER} for t in TIERS}
S = {'720': 2 / 3, '1080': 1.0}
def comps(mask, minarea):
    H, Wd = mask.shape; lab_ = np.zeros((H, Wd), np.int32); out = []; n = 0
    for y0, x0 in zip(*np.nonzero(mask)):
        if lab_[y0, x0]: continue
        n += 1; q = deque([(y0, x0)]); lab_[y0, x0] = n; x1 = x2 = x0; y1 = y2 = y0; c = 0
        while q:
            y, x = q.popleft(); c += 1; x1 = min(x1, x); x2 = max(x2, x); y1 = min(y1, y); y2 = max(y2, y)
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < H and 0 <= xx < Wd and mask[yy, xx] and not lab_[yy, xx]:
                    lab_[yy, xx] = n; q.append((yy, xx))
        if c >= minarea: out.append([int(x1), int(y1), int(x2) + 1, int(y2) + 1])
    return out
amber = lambda a: (abs(a[..., 0] - 255) <= 12) & (abs(a[..., 1] - 181) <= 14) & (abs(a[..., 2] - 71) <= 20)
def lit_rects(a):
    m = amber(a); out = []
    for x1, y1, x2, y2 in comps(m[::4, ::4], 30):
        x1, y1, x2, y2 = x1 * 4 - 4, y1 * 4 - 4, x2 * 4 + 4, y2 * 4 + 4
        sub = m[max(0, y1):y2, max(0, x1):x2]; ys, xs = np.nonzero(sub)
        r = [int(max(0, x1) + xs.min()), int(max(0, y1) + ys.min()), int(max(0, x1) + xs.max()) + 1, int(max(0, y1) + ys.max()) + 1]
        if r[3] - r[1] >= 20 * a.shape[0] / 1080 and r[2] - r[0] >= 120 * a.shape[0] / 1080: out.append(r)
    return out
lum = lambda a: a[..., 0] * .2126 + a[..., 1] * .7152 + a[..., 2] * .0722
def text_peak(a, r):
    sub = lum(a[r[1]:r[3], r[0]:r[2]]); base = np.median(sub); return round(float(np.percentile(sub, 99.7)), 1), round(float(base), 1)
lay = {}
for t in TIERS:
    s = S[t]; P = px[t]; L = {}
    lit = {e: lit_rects(P[e]) for e in ORDER}
    L['lit'] = lit
    rowA, = lit['parked']; rowB, = lit['ready']; helm, = lit['arrived']; order_btn, = lit['preview']
    assert rowB == order_btn, (t, 'the order button sits on the 启航 row')
    for e in ('refresh-failed', 'complete'): assert lit[e] == [rowA], (t, e)
    for e in ('orders', 'accepted', 'reopened', 'load-failed'): assert lit[e] == [rowB], (t, e)
    for e in ('unloading', 'final-return', 'loading', 'paid'): assert lit[e] == [], (t, e)
    L['rowA'], L['rowB'], L['helm'] = rowA, rowB, helm
    # the order list: row bands down a column inside the list
    def bands(a):
        x = int(800 * s); col = lum(a[int(200 * s):int(1030 * s), x - 3:x + 3]).mean(1)
        out = []; inb = False
        for i, v in enumerate(col):
            if v > 33 and not inb: s0 = i; inb = True
            if v <= 33 and inb: out.append([int(200 * s) + s0, int(200 * s) + i]); inb = False
        return [b for b in out if b[1] - b[0] >= 40 * s]
    bo, bp = bands(P['orders']), bands(P['preview'])
    assert len(bo) == 10 and len(bp) == 10, (t, len(bo), len(bp))   # 11 rows, the selected one is drawn dark
    # orders: row 1 (边境补给) selected, so the bands are rows 2-11; preview: row 2 (工程物资) selected, bands = row 1 + rows 3-11
    step = (bo[-1][0] - bo[0][0]) / 9
    y = lambda a: int(round(a))
    top = bp[0][0]
    rows = [[top + y(i * step), top + y(i * step) + (bo[0][1] - bo[0][0])] for i in range(11)]
    assert all(abs(rows[i + 1][0] - b[0]) <= 2 for i, b in enumerate(bo)), (t, 'orders: row 1 selected', rows, bo)
    assert abs(rows[0][0] - bp[0][0]) <= 2 and all(abs(rows[i + 2][0] - b[0]) <= 2 for i, b in enumerate(bp[1:])), (t, 'preview: row 2 selected', rows, bo, bp)
    # the row's own extent: the run of row fill around x = 600 (1080 units), ended by more than 3 px of panel background
    rowmid = (rows[0][0] + rows[0][1]) // 2; bright = lum(P['preview'][rowmid - 6:rowmid + 7]).max(0) > 33
    def run_end(x, dx):
        gap = 0
        while 0 < x < len(bright) - 1 and gap <= 3:
            x += dx; gap = 0 if bright[x] else gap + 1
        return x - dx * gap
    x0 = run_end(int(600 * s), -1); x1 = run_end(int(600 * s), 1) + 1
    L['listRows'] = [[x0, r[0], x1, r[1]] for r in rows]
    # fixed regions (1080 units, measured on the 1080 pictures), scaled
    R = lambda b: [y(v * s) for v in b]
    L['slot1'], L['slot2'], L['slot4'] = R([380, 427, 652, 560]), R([674, 427, 960, 560]), R([380, 594, 652, 728])
    L['hold'] = R([360, 400, 990, 760]); L['retpt'] = R([990, 585, 1140, 652]); L['intake'] = R([995, 685, 1140, 764])
    L['head'] = R([1262, 118, 1880, 250]); L['onboard'] = R([360, 985, 560, 1030]); L['detail'] = R([1262, 100, 1880, 760])
    lay[t] = L
# the two resolutions put everything in the same place (720 = 1080 x 2/3, within 2 px)
for k in ('rowA', 'rowB', 'helm'):
    assert all(abs(a - b * 2 / 3) <= 2 for a, b in zip(lay['720'][k], lay['1080'][k])), k
assert all(abs(a - b * 2 / 3) <= 2 for ra, rb in zip(lay['720']['listRows'], lay['1080']['listRows']) for a, b in zip(ra, rb))
# the badge and the cart icon
meas = {}
for t in TIERS:
    s = S[t]; P = px[t]; L = lay[t]; M = {}
    # the 限速 badge: what changes right of the tab row (the notice starts further right)
    d = np.abs(P['refresh-failed'] - P['parked']).max(-1) > 24
    ys, xs = np.nonzero(d[:int(110 * s), :int(600 * s)])
    M['badge'] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
    d2 = np.abs(P['load-failed'] - P['reopened']).max(-1) > 24; ys2, xs2 = np.nonzero(d2[:int(110 * s), :int(600 * s)])
    assert [int(xs2.min()), int(ys2.min()), int(xs2.max()) + 1, int(ys2.max()) + 1] == M['badge'], (t, 'the badge sits in one place')
    assert '限速' in frames['refresh-failed']['texts'] and '限速' in frames['load-failed']['texts'] and all('限速' not in frames[e]['texts'] for e in ORDER if e not in ('refresh-failed', 'load-failed'))
    r = L['retpt']; sub = lum(P['final-return'][r[1]:r[3], r[0]:r[2]]) > 150; ys, xs = np.nonzero(sub[int(30 * s):, :])
    M['cart'] = [r[0] + int(xs.min()), r[1] + int(30 * s) + int(ys.min()), r[0] + int(xs.max()) + 1, r[1] + int(30 * s) + int(ys.max()) + 1]
    sub2 = lum(P['parked'][r[1]:r[3], r[0]:r[2]]) > 150; assert not sub2[int(30 * s):, :].any(), (t, 'no cart after it parks')
    # text brightness inside the grey and white buttons (99.7th percentile luminance vs the median fill)
    M['textPeak'] = {f'{e}:{k}': text_peak(P[e], L[k]) for e, k in (('final-return', 'rowA'), ('final-return', 'rowB'), ('parked', 'rowB'),
                                                                    ('loading', 'rowB'), ('refresh-failed', 'rowB'), ('complete', 'rowB'), ('paid', 'rowB'))}
    meas[t] = M
for t in TIERS:
    tp = meas[t]['textPeak']
    assert all(tp[k][0] < 160 for k in ('final-return:rowA', 'final-return:rowB', 'loading:rowB', 'paid:rowB')), (t, tp)   # grey text
    assert all(tp[k][0] > 200 for k in ('parked:rowB', 'refresh-failed:rowB', 'complete:rowB')), (t, tp)                   # white text
# ---------- buttons per picture ----------
def buttons(e, t):
    L = lay[t]; tx = frames[e]['texts']; lit = L['lit'][e]; out = []
    def add(i, label, r):
        amb = r in lit; peak = None if amb else text_peak(px[t][e], r)[0]
        assert amb or peak < 160 or peak > 200, (e, t, label, peak)
        # amber = the primary action; white text on slate = can be pressed; grey text = cannot
        out.append({'id': i, 'label': label, 'rect': r, 'state': 'primary' if amb else 'enabled' if peak > 200 else 'disabled', 'textPeak': peak})
    if '作业' in tx and '装卸' in tx:   # the work bench
        for lab_ in ('查看新订单', '重试刷新订单'):
            if lab_ in tx: add('next', lab_, L['rowA'])
        if '启航   C' in tx: add('depart', '启航 C', L['rowB'])
    elif '委托' in tx and '可选委托' in tx:
        for lab_, i in (('接取委托', 'accept'), ('一键装货', 'load'), ('重试装货', 'load')):
            if lab_ in tx: add(i, lab_, L['rowB'])
    elif '交付并卸货' in tx:
        add('deliver', '交付并卸货', L['helm'])
    assert sorted(map(str, lit)) == sorted(str(b['rect']) for b in out if b['state'] == 'primary'), (e, t, 'every lit rect is a known button')
    return out
for e in ORDER:
    frames[e]['buttons'] = {t: buttons(e, t) for t in TIERS}
    assert [(b['id'], b['label'], b['state']) for b in frames[e]['buttons']['720']] == [(b['id'], b['label'], b['state']) for b in frames[e]['buttons']['1080']]
B = lambda e: [(b['label'], b['state']) for b in frames[e]['buttons']['1080']]
assert B('unloading') == B('final-return') == B('paid') == [('查看新订单', 'disabled'), ('启航 C', 'disabled')]
assert B('parked') == B('complete') == [('查看新订单', 'primary'), ('启航 C', 'enabled')] and B('refresh-failed') == [('重试刷新订单', 'primary'), ('启航 C', 'enabled')]
assert B('orders') == B('preview') == [('接取委托', 'primary')] and B('accepted') == B('reopened') == [('一键装货', 'primary')] and B('load-failed') == [('重试装货', 'primary')]
assert B('loading') == [('启航 C', 'disabled')] and B('ready') == [('启航 C', 'primary')] and B('arrived') == [('交付并卸货', 'primary')]
# ---------- changed regions between pictures shown one after the other ----------
PAIRS = [('unloading', 'final-return'), ('final-return', 'parked'), ('parked', 'refresh-failed'), ('parked', 'orders'), ('refresh-failed', 'orders'),
         ('orders', 'preview'), ('preview', 'accepted'), ('accepted', 'reopened'), ('accepted', 'load-failed'), ('reopened', 'load-failed'),
         ('accepted', 'loading'), ('reopened', 'loading'), ('load-failed', 'loading'), ('loading', 'ready'), ('ready', 'arrived'),
         ('arrived', 'paid'), ('paid', 'complete')]
def merge(bs):
    bs = [list(b) for b in bs]; changed = True
    while changed:
        changed = False
        for i in range(len(bs)):
            for j in range(i + 1, len(bs)):
                a, b = bs[i], bs[j]
                if a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]:
                    bs[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]; del bs[j]; changed = True; break
            if changed: break
    return sorted(bs, key=lambda b: (b[1], b[0]))
changes = {}
for t in TIERS:
    s = S[t]; changes[t] = {}
    for a, b in PAIRS:
        d = np.abs(px[t][a] - px[t][b]).max(-1) > 24; frac = float(d.mean())
        if frac > .08:
            changes[t][a + '>' + b] = {'page': True, 'fraction': round(frac, 4)}; continue
        g = 3 if t == '1080' else 2
        H, Wd = d.shape; dd = d[:H // g * g, :Wd // g * g].reshape(H // g, g, Wd // g, g).any(axis=(1, 3))
        pad = max(1, int(round(6 * s / g)))
        dil = dd.copy()
        for _ in range(pad):
            dil[1:] |= dil[:-1]; dil[:-1] |= dil[1:]; dil[:, 1:] |= dil[:, :-1]; dil[:, :-1] |= dil[:, 1:]
        bs = [[x1 * g, y1 * g, x2 * g, y2 * g] for x1, y1, x2, y2 in comps(dil, 4)]
        bs = [b for b in merge(bs) if d[b[1]:b[3], b[0]:b[2]].sum() >= 12 * s * s]
        changes[t][a + '>' + b] = {'page': False, 'fraction': round(frac, 4), 'boxes': bs}
# regions taken from the measured changes: the 已接单 line, the notice of a picture (union with the one before it), the hovered row
for t in TIERS:
    s = S[t]; L = lay[t]; C = changes[t]
    L['acceptedLine'], = [b for b in C['preview>accepted']['boxes'] if b[0] > 1200 * s and b[1] > 400 * s and b[3] < 600 * s]
    # the chip under the hold in 'loading' is the refusal of the C the run pressed while loading ("还要装 20 U。", DepartureCause)
    L['refusal'], = [b for b in C['loading>ready']['boxes'] if b[1] > 800 * s and 700 * s < b[0] and b[2] < 1240 * s]
    assert '还要装 20 U。' in frames['loading']['texts']
    top = lambda k: [b for b in C[k]['boxes'] if b[1] < 60 * s and b[0] > 600 * s]
    L['notice'] = {e: top(k)[0] for e, k in (('parked', 'final-return>parked'), ('refresh-failed', 'parked>refresh-failed'), ('accepted', 'preview>accepted'),
                                              ('reopened', 'accepted>reopened'), ('load-failed', 'reopened>load-failed'), ('complete', 'paid>complete'))}
    hover, = [b for b in C['accepted>reopened']['boxes'] if b[1] > 400 * s]
    L['hoverRow'] = L['listRows'][5]
    assert abs(hover[1] - L['hoverRow'][1]) <= 10 * s and abs(hover[3] - L['hoverRow'][3]) <= 10 * s, (t, hover, L['hoverRow'])
    assert hover in C['accepted>load-failed']['boxes'] and not any(b[1] > 400 * s and b[3] < 700 * s and b[0] < 400 * s for b in C['reopened>load-failed']['boxes'])
json.dump({'review': REVIEW, 'reviewSha256': sha(lab(REVIEW)), 'installed': INSTALLED, 'installedSha256': sha(lab(INSTALLED)),
           'harness': HARNESS, 'harnessSha256': sha(lab(HARNESS)), 'harnessStepsNow': ORDER[:7] + load_now, 'notRecorded': NOT_RECORDED,
           'sourceLines': SOURCE_LINES, 'tiers': src, 'order': ORDER,
           'frames': frames, 'layout': lay, 'measure': meas, 'changes': changes},
          open(os.path.join(W, 'frames.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for t in TIERS:
    print(t, 'rowA', lay[t]['rowA'], 'rowB', lay[t]['rowB'], 'helm', lay[t]['helm'], 'rows', lay[t]['listRows'][0], lay[t]['listRows'][1])
    print('   badge', meas[t]['badge'], 'cart', meas[t]['cart'], 'text', meas[t]['textPeak'])
    for k, v in changes[t].items():
        print('  ', k, 'PAGE %.3f' % v['fraction'] if v['page'] else v['boxes'])
print('PREP_RETURN frames', len(ORDER), 'x', len(TIERS))
