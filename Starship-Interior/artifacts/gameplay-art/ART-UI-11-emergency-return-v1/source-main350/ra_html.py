# ART-UI-11 MAIN350 / MAIN351 (Claude): writes relay-sample.html (clickable, 720p / 1080p) and data/relay-states.json from ra_build.py output.
# The departure frame is staging-main349r1 ps-sold, loaded by relative path (../staging-main349r1/player/); its hot areas come from that
# package's data. Amounts: MAIN350 (start, departure estimates) and MAIN351 (远望站 cycle 7 quote / proceeds, 启明 156 branch).
# Usage: python ra_html.py <source dir> <work dir> <ART-UI-11 dir>
import sys, os, json
SRC, W, K = sys.argv[1:4]
B = json.load(open(os.path.join(W, 'data', 'relay-arrival.json'), encoding='utf-8')); X = B['measured']
R1J = json.load(open(os.path.join(K, 'staging-main349r1', 'data', 'partial-sale-r1.json'), encoding='utf-8'))
h3, r3, m3 = (tuple(X['depart'][k]) for k in ('haven', 'relay', 'meadow')); bal, cost, left = X['balance'], X['cost'], X['left']
RV, HV = X['main351']['relay'], X['main351']['haven']
QTY_MINUS = '改小后「卖出」按新数量报价（未实测）'; QTY_PLUS = '超过持货 3 U 时报价被拒：「自营货物不足；委托货物不能出售。」'
ARRIVE_REFUSE = {'买入': '本样板不演示买入', 'qty:−': QTY_MINUS, 'qty:+': QTY_PLUS, 'disc:收起比较港口 · 3 U': '本样板保持展开',
                 'tab:航行': '带 3 U 离开远望站：去麦穗站，出发时约 352；从远望出发的预估待测，本样板到此'}
ARRIVE_FACTS = [('远望站 3 U（MAIN351 实测）', '报价 %d CR = 实收 %d CR，损益 %+d' % (RV['quote'], RV['proceeds'], RV['profit'])),
                ('启明出发时预估', '约 %d CR（%+d）——与到港报价相同' % r3), ('麦穗站', '启明出发时约 %d；从远望出发的预估待测' % m3[0]), ('余额', '%d CR' % RV['balanceBefore'])]
STATES = {
    'depart': {'img': 'ps-sold', 'title': '启明港 · 离港前（已卖 1 U）', 'next': 'voyage', 'nextLine': '带余货离港',
               'on': {'tab:航行': 'voyage', 'nav:账本': 'ledger-start'},
               'refuse': {'卖出': '留在启明卖余货：3 U 报价 = 实收 %d CR（%+d），售后余额 %d CR（MAIN351 实测；画面见 staging-main349r1 ps-rest）。本段带余货去远望站'
                                  % (HV['quote'], HV['profit'], HV['balanceAfter']), '买入': '本样板不演示买入', 'qty:−': QTY_MINUS, 'qty:+': QTY_PLUS, 'disc:收起比较港口 · 3 U': '本样板保持展开'},
               'facts': [('余额', '%d CR' % bal), ('余下', '工程配件 %d U，剩余持货成本 %d CR' % (left, cost)),
                         ('出发时比较（同一售后状态）', '启明 %d（%+d）· 远望约 %d（%+d）· 麦穗约 %d（%+d）' % (h3 + r3 + m3))],
               'note': '复用 staging-main349r1 的 ps-sold（与 MAIN350 Shipping 实拍 parts-sold 逐字串一致）。离港前看到远望站约 264，麦穗站约 352 作备选。点「航行 F1」或「下一时刻」离港。'},
    'ledger-start': {'kind': 'text', 'title': '账本 · 启明港（离港前）', 'cardTitle': '账本 · 启明港', 'esc': 'depart',
                     'cardLines': ['本期账本：委托净收 0 CR，售货损益 −148 CR，维修支出 0 CR，已实现 −148 CR。',
                                   '现金：期间净变动 −754 CR，当前余额 %d CR，当前在船成本 %d CR（工程配件 3 U）。' % (bal, cost), 'Esc 回到交易页'],
                     'note': '数字照 MAIN350 Shipping 实拍 parts-ledger（两档）。'},
    'voyage': {'kind': 'text', 'title': '离港 · 直达远望站', 'cardTitle': '离港 · 直达远望站', 'next': 'arrive', 'nextLine': '到港', 'esc': 'depart',
               'cardLines': ['出发时比较：启明当场 %d CR（%+d）；远望站约 %d CR（%+d）；麦穗站约 %d CR（%+d），备选。直达估价，运费另计。' % (h3 + r3 + m3),
                             '直达远望站，第 7 周期到港。航程不扣款，到港余额仍为 %d CR。' % RV['balanceBefore'], '下一时刻 → 到港'],
               'note': 'MAIN351 实测：取消报价时余额 3609；航程本身不改余额（源码：余额只在交易、结算、改装、维修、船员、加工时变动）。'},
    'arrive': {'img': 'rv-arrive', 'fresh': True, 'title': '远望站 · 到港查看当地报价', 'primary': '卖出',
               'on': {'卖出': 'quote', 'nav:账本': 'ledger-hold'}, 'refuse': ARRIVE_REFUSE, 'facts': ARRIVE_FACTS,
               'note': '到港后的交易页：比较港口按持有 3 U 报价，远望站一行是本港报价 264（不带「约」），启明港和麦穗站是从远望出发的直达预估（待测，留空）；成本 606 只在表末出现一次。'},
    'quote': {'img': 'rv-quote', 'fresh': True, 'title': '远望站 · 卖出 3 U 的报价', 'primary': '确认卖出 3 U', 'esc': 'hold',
              'on': {'确认卖出 3 U': 'sold', '取消报价': 'hold'},
              'refuse': {'qty:−': QTY_MINUS, 'disc:收起比较港口 · 3 U': '本样板保持展开'},
              'facts': [('应收（同档报价）', '%d CR' % RV['quote']), ('本批成本', '%d CR（全部余货）' % RV['cost']), ('亏损', '%d CR' % RV['profit']),
                        ('出发时预估', '约 %d CR（%+d）' % r3), ('确认后余额', '%d CR' % RV['balanceAfter'])],
              'note': '确认前：本次 3 U、应收 264、本批成本 606、亏损 342。报价时比较港口不列本港。Esc 或「取消报价」= 继续持有。'},
    'sold': {'img': 'rv-sold', 'fresh': True, 'title': '远望站 · 已卖出 3 U', 'next': 'ledger-sold', 'nextLine': '查看账本',
             'on': {'nav:账本': 'ledger-sold'},
             'refuse': {'买入': '本样板不演示买入', '卖出': '持货 0 U，不能再卖', 'qty:−': '本样板不演示买入', 'qty:+': '本样板不演示买入'},
             'facts': [('实收（同档）', '%d CR = 报价' % RV['proceeds']), ('出发时预估', '约 %d CR' % r3[0]), ('余额', '%d → %d CR' % (RV['balanceBefore'], RV['balanceAfter'])),
                       ('本批 808 CR 成本', '启明 1 U 202 ＋ 远望 3 U 606，已全部计入')],
             'note': '成交回执（搬运结束后）：实收 264，持货 0 U；持货为零时不列剩余持货成本，也不显示比较港口；「买入」排第一。成交只提交一次，回看远望站交易页回到这里。'},
    'ledger-sold': {'kind': 'text', 'title': '账本 · 远望站（卖出后）', 'cardTitle': '账本 · 远望站',
                    'cardLines': ['现金：当前余额 %d CR；当前在船成本 0 CR。' % RV['balanceAfter'],
                                  '两次卖出合计实收 %d CR（启明 1 U 54 ＋ 远望 3 U 264），本批成本 808 CR，合计损益 %+d CR。' % (54 + RV['proceeds'], 54 + RV['proceeds'] - 808),
                                  '历史流水新增：远望站 · 卖出 工程配件 3 U · %d CR · 利润 %d。' % (RV['proceeds'], RV['profit'])],
                    'note': 'MAIN351 实测：清仓后在船成本为零、余额 3873。合计数由两笔实测相加；流水写法沿用 ART-UI-05 账本口径。'},
    'hold': {'img': 'rv-arrive', 'title': '远望站 · 取消报价，继续持有', 'primary': '卖出', 'next': 'ledger-hold', 'nextLine': '查看账本',
             'on': {'卖出': 'quote', 'nav:账本': 'ledger-hold'}, 'refuse': ARRIVE_REFUSE, 'facts': ARRIVE_FACTS,
             'note': '取消报价后回到交易页：仍持有 3 U，成本 606（表末），余额 3609，没有流水（MAIN351 实测）。画面与到港时相同（同一张 rv-arrive）。'},
    'ledger-hold': {'kind': 'text', 'title': '账本 · 远望站（继续持有）', 'cardTitle': '账本 · 远望站', 'esc': 'hold',
                    'cardLines': ['当前余额 %d CR；当前在船成本 %d CR（工程配件 3 U）；这次停靠没有新流水。' % (RV['balanceBefore'], cost), 'Esc 回到远望站交易页'],
                    'note': '与离港前的账本相同：航程不扣款，没有成交。'},
}
LABELS = {'卖出': '卖出', '买入': '买入', '确认卖出 3 U': '确认卖出 3 U', '取消报价': '取消报价', 'qty:−': '减少数量', 'qty:+': '增加数量', 'nav:账本': '账本',
          'tab:航行': '航行 F1', 'disc:收起比较港口 · 3 U': '收起比较港口'}
IMG = {'ps-sold': {t: '../staging-main349r1/player/ps-sold-%s.png' % t for t in ('720', '1080')}, **{k: {t: 'player/%s-%s.png' % (k, t) for t in ('720', '1080')} for k in ('rv-arrive', 'rv-quote', 'rv-sold')}}
HOT = {}
for t in ('720', '1080'):
    HOT[t] = {'ps-sold': dict(R1J['hot'][t]['ps-sold'], **{'tab:航行': B['hot'][t]['tab:航行']}),
              'rv-arrive': dict(B['hot'][t]['rv-arrive'], **{'tab:航行': B['hot'][t]['tab:航行']}), 'rv-quote': dict(B['hot'][t]['rv-quote']), 'rv-sold': dict(B['hot'][t]['rv-sold'])}
for sid, st in STATES.items():
    if st.get('img'):
        for a in list(st.get('on', {})) + list(st.get('refuse', {})):
            for t in ('720', '1080'): assert a in HOT[t][st['img']], (sid, a, t)
    for t_ in list(st.get('on', {}).values()) + [st.get('esc'), st.get('next')]: assert t_ is None or t_ in STATES, (sid, t_)
D = {'start': 'depart', 'states': STATES, 'img': IMG, 'hot': HOT, 'labels': LABELS}
tpl = open(os.path.join(SRC, 'ra.template.html'), encoding='utf-8').read()
open(os.path.join(W, 'relay-sample.html'), 'w', encoding='utf-8').write(tpl.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'relay-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('RA_HTML_OK states', len(STATES))
