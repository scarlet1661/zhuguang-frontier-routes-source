# ART-UI-11 MAIN352 (Claude): writes meadow-sample.html (clickable, 720p / 1080p) and data/meadow-states.json from mw_build.py output.
# Amounts: MAIN352 review (远望站 native). 麦穗站: nothing measured - its quote, the proceeds and the balance after a sale stay blank; 352 appears
# only as the departure estimate on the 远望站 pages. Usage: python mw_html.py <source dir> <work dir>
import sys, os, json
SRC, W = sys.argv[1:3]
B = json.load(open(os.path.join(W, 'data', 'meadow-arrival.json'), encoding='utf-8')); X = B['measured']
loc, hv, md = (tuple(X['relay'][k]) for k in ('local', 'haven', 'meadow')); CAN, SOLD, cost = X['cancel'], X['sold'], X['cost']
QM = '改小后「卖出」按新数量报价（未实测）'; QP = '超过持货 3 U 时报价被拒：「自营货物不足；委托货物不能出售。」'; DISC = '本样板保持展开'
R_FACTS = [('远望站 3 U', '报价 = 实收 %d CR（%+d）' % loc), ('出港预估（远望站比较表）', '麦穗站约 %d（%+d）· 启明港约 %d（%+d）' % (md + hv)),
           ('持货 / 成本 / 余额', '%d U / %d CR / %d CR' % (CAN['units'], CAN['inventoryCost'], CAN['balance']))]
M_FACTS = [('麦穗站 3 U 报价', '____（待同档实测）'), ('出港时的预估', '约 %d CR（%+d），只写在远望站比较表' % md), ('余额', '%d CR（航程不扣款）' % CAN['balance']), ('持货成本', '%d CR' % cost)]
STATES = {
    'r-quote': {'img': 'rv-quote', 'title': '远望站 · 卖出 3 U 的报价（实拍）', 'primary': '确认卖出 3 U', 'esc': 'r-hold',
                'on': {'确认卖出 3 U': 'r-sold', '取消报价': 'r-hold'}, 'refuse': {'qty:−': QM, 'disc:收起比较港口 · 3 U': DISC}, 'facts': R_FACTS,
                'note': 'MAIN352 原生截图（远望站驾驶舱）。应收 264、本批成本 606、亏损 342；比较表里麦穗站约 352 就是出港预估。取消报价 = 不在远望卖。'},
    'r-hold': {'img': 'rv-arrive', 'title': '远望站 · 取消出售，准备离港（实拍）', 'primary': '卖出', 'next': 'voyage', 'nextLine': '离港去麦穗站',
               'on': {'卖出': 'r-quote', 'tab:航行': 'voyage', 'nav:账本': 'ledger-r'},
               'refuse': {'买入': '本样板不演示买入', 'qty:−': QM, 'qty:+': QP, 'disc:收起比较港口 · 3 U': DISC}, 'facts': R_FACTS,
               'note': '取消后（MAIN352 实测）：持货 3 U、成本 606、余额 3609。比较表给出港预估：麦穗站约 352（−254），启明港约 156（−450）。点「航行 F1」或「下一时刻」离港。'},
    'r-sold': {'img': 'rv-sold', 'title': '远望站 · 已卖出（实拍，另一分支）', 'next': 'ledger-r-sold', 'nextLine': '查看账本', 'on': {'nav:账本': 'ledger-r-sold'},
               'refuse': {'买入': '本样板不演示买入', '卖出': '持货 0 U，不能再卖', 'qty:−': '本样板不演示买入', 'qty:+': '本样板不演示买入'},
               'facts': [('实收', '%d CR' % SOLD['received']), ('余额', '%d → %d CR' % (CAN['balance'], SOLD['balance']))],
               'note': '在远望卖出的分支（MAIN352 原生截图）。卖出后不能再带货去麦穗。'},
    'ledger-r': {'kind': 'text', 'title': '账本 · 远望站（继续持有）', 'cardTitle': '账本 · 远望站', 'esc': 'r-hold',
                 'cardLines': ['当前余额 %d CR；当前在船成本 %d CR（工程配件 3 U）；这次停靠没有新流水。' % (CAN['balance'], cost), 'Esc 回到交易页'],
                 'note': 'MAIN352：取消后余额与持货不变。'},
    'ledger-r-sold': {'kind': 'text', 'title': '账本 · 远望站（卖出后）', 'cardTitle': '账本 · 远望站',
                      'cardLines': ['当前余额 %d CR；当前在船成本 0 CR。' % SOLD['balance'], '历史流水新增：远望站 · 卖出 工程配件 3 U · %d CR · 利润 %d。' % (SOLD['received'], SOLD['realizedProfit'])],
                      'note': 'MAIN352 实测。'},
    'voyage': {'kind': 'text', 'title': '离港 · 远望站 → 麦穗站', 'cardTitle': '离港 · 前往麦穗站', 'next': 'm-arrive', 'nextLine': '到港', 'esc': 'r-hold',
               'cardLines': ['出港时的预估（远望站比较表）：麦穗站约 %d CR（%+d）；启明港约 %d CR（%+d）。直达估价，运费另计。' % (md + hv),
                             '带工程配件 3 U，持货成本 %d CR，余额 %d CR。航程不扣款。' % (cost, CAN['balance']), '下一时刻 → 到港'],
               'note': '352 只在出港这一步出现；到港后以麦穗站当地报价为准（待测）。'},
    'm-arrive': {'img': 'mw-arrive', 'fresh': True, 'title': '麦穗站 · 到港查看当地报价', 'primary': '卖出',
                 'on': {'卖出': 'm-quote', 'nav:账本': 'ledger-m-hold'},
                 'refuse': {'买入': '本样板不演示买入', 'qty:−': QM, 'qty:+': QP, 'disc:收起比较港口 · 3 U': DISC, 'tab:航行': '带 3 U 离开麦穗站：去别处的预估待测，本样板到此'},
                 'facts': M_FACTS, 'note': '到港交易页：比较港口按持有 3 U 报价，麦穗站一行是本港报价（不带「约」），启明港、远望站是从麦穗出发的预估，均待同档实测，留空；成本 606 只在表末。'},
    'm-quote': {'img': 'mw-quote', 'fresh': True, 'title': '麦穗站 · 卖出 3 U 的报价', 'primary': '确认卖出 3 U', 'esc': 'm-hold',
                'on': {'确认卖出 3 U': 'm-sold', '取消报价': 'm-hold'}, 'refuse': {'qty:−': QM, 'disc:收起比较港口 · 3 U': DISC},
                'facts': [('应收', '____（麦穗站同档报价待测）'), ('本批成本', '%d CR' % cost), ('亏损', '____；按出港预估 352 < 606 推定为亏损'), ('余额', '%d CR' % CAN['balance'])],
                'note': '确认前：本次 3 U、应收、本批成本 606、亏损。报价时比较港口不列本港。Esc 或「取消报价」= 继续持有。'},
    'm-sold': {'img': 'mw-sold', 'fresh': True, 'title': '麦穗站 · 已卖出 3 U', 'next': 'ledger-m-sold', 'nextLine': '查看账本', 'on': {'nav:账本': 'ledger-m-sold'},
               'refuse': {'买入': '本样板不演示买入', '卖出': '持货 0 U，不能再卖', 'qty:−': '本样板不演示买入', 'qty:+': '本样板不演示买入'},
               'facts': [('实收', '____（成交后才有；待同档实测）'), ('余额', '____（%d ＋ 实收）' % CAN['balance'])],
               'note': '成交回执：实收与余额留空；持货 0 U，不列剩余持货成本和比较港口，「买入」排第一。成交只提交一次。'},
    'm-hold': {'img': 'mw-arrive', 'title': '麦穗站 · 取消报价，继续持有', 'primary': '卖出', 'next': 'ledger-m-hold', 'nextLine': '查看账本',
               'on': {'卖出': 'm-quote', 'nav:账本': 'ledger-m-hold'},
               'refuse': {'买入': '本样板不演示买入', 'qty:−': QM, 'qty:+': QP, 'disc:收起比较港口 · 3 U': DISC, 'tab:航行': '带 3 U 离开麦穗站：去别处的预估待测，本样板到此'},
               'facts': M_FACTS, 'note': '取消后回到交易页（与到港同一画面）：3 U、成本 606、余额 3609，没有流水。'},
    'ledger-m-hold': {'kind': 'text', 'title': '账本 · 麦穗站（继续持有）', 'cardTitle': '账本 · 麦穗站', 'esc': 'm-hold',
                      'cardLines': ['当前余额 %d CR；当前在船成本 %d CR（工程配件 3 U）；这次停靠没有新流水。' % (CAN['balance'], cost), 'Esc 回到交易页'],
                      'note': '航程不扣款、没有成交，所以与远望站取消后相同。'},
    'ledger-m-sold': {'kind': 'text', 'title': '账本 · 麦穗站（卖出后）', 'cardTitle': '账本 · 麦穗站',
                      'cardLines': ['当前余额 ____ CR（%d ＋ 实收）；当前在船成本 0 CR。' % CAN['balance'], '历史流水新增：麦穗站 · 卖出 工程配件 3 U · ____ CR · 利润 ____。'],
                      'note': '麦穗站成交价与余额待同档实测回填；流水写法沿用 ART-UI-05 账本口径。'},
}
LABELS = {'卖出': '卖出', '买入': '买入', '确认卖出 3 U': '确认卖出 3 U', '取消报价': '取消报价', 'qty:−': '减少数量', 'qty:+': '增加数量', 'nav:账本': '账本',
          'tab:航行': '航行 F1', 'disc:收起比较港口 · 3 U': '收起比较港口'}
IMG = {k: {t: 'player/%s-%s.png' % (k, t) for t in ('720', '1080')} for k in ('rv-arrive', 'rv-quote', 'rv-sold', 'mw-arrive', 'mw-quote', 'mw-sold')}
HOT = {t: {k: B['hot'][t][k] for k in IMG} for t in ('720', '1080')}
for sid, st in STATES.items():
    if st.get('img'):
        for a in list(st.get('on', {})) + list(st.get('refuse', {})):
            for t in ('720', '1080'): assert a in HOT[t][st['img']], (sid, a, t)
    for t_ in list(st.get('on', {}).values()) + [st.get('esc'), st.get('next')]: assert t_ is None or t_ in STATES, (sid, t_)
D = {'start': 'r-quote', 'states': STATES, 'img': IMG, 'hot': HOT, 'labels': LABELS}
tpl = open(os.path.join(SRC, 'mw.template.html'), encoding='utf-8').read()
open(os.path.join(W, 'meadow-sample.html'), 'w', encoding='utf-8').write(tpl.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'meadow-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('MW_HTML_OK states', len(STATES))
