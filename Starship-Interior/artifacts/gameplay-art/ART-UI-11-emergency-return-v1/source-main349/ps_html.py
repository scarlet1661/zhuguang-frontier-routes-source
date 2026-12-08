# ART-UI-11 MAIN349 (Claude): writes partial-sale-sample.html (clickable, 720p / 1080p) and data/partial-sale-states.json from ps_build.py output.
# Usage: python ps_html.py <source dir> <work dir>
import sys, os, json
SRC, W = sys.argv[1:3]
B = json.load(open(os.path.join(W, 'data', 'partial-sale.json'), encoding='utf-8')); X = B['measured349']
HOLD = lambda u, c: [('持货', '工程配件 %d U' % u), ('持货成本', '%d CR' % c)]
STATES = {
    'quote': {'img': 'ps-quote', 'fresh': True, 'title': '交易 · 卖出 1 U 的报价', 'primary': '确认卖出 1 U',
              'on': {'确认卖出 1 U': 'sold', '取消报价': 'cancelled'},
              'refuse': {'qty:+': '数量改变要按同港同量重新报价；2–4 U 的报价未实测，本样板演示 1 U', 'disc:展开比较港口 · 1 U': '异港预估按所选数量重报（未实测）；成交后对余货展开'},
              'facts': HOLD(4, X['cost']) + [('余额', '%d CR（实测，领取时）' % X['pickupBalance']), ('分摊成本', '%d CR = floor(808 × 1 / 4)' % X['alloc']),
                                              ('整批对照（实测）', '4 U 实收 %d CR（%+d）——不能按件平摊成 1 U 售价' % (X['batchPrice'], X['batchProfit']))],
              'note': '确认前：本次数量 1 U、应收（同港同量报价，未实测，留空）、分摊成本 202 CR、剩余持货成本 606 CR。售价逐件下降（TradeTotal），整批 210 CR 不能除以 4。'},
    'cancelled': {'kind': 'text', 'title': '取消报价', 'cardTitle': '报价已取消', 'cardLines': ['持货仍是工程配件 4 U，成本 808 CR；没有成交，没有流水。', 'Esc 回到报价'], 'esc': 'quote',
                  'note': '尚未成交的报价可以取消（E349-01 口径）。'},
    'sold': {'img': 'ps-sold', 'fresh': True, 'title': '成交后 · 余货 3 U', 'primary': '卖出', 'next': 'ledger', 'nextLine': '查看账本',
             'on': {'卖出': 'sell-rest'},
             'refuse': {'买入': '本样板不演示买入', 'disc:收起比较港口 · 3 U': '表已展开（现装可收起）', 'qty:+': '卖余货先点「卖出」，按 3 U 重新报价'},
             'facts': HOLD(3, X['remaining']) + [('实收', '未实测（1 U 同港报价）'), ('余额', '3555 + 实收，留空')],
             'note': '成交后：持货 3 U 与剩余持货成本 606 CR（提案：现装成交回执不列成本）。下方比较表对余下 3 U 给异港预估（未实测，留空），末行不再重复成本。'},
    'sell-rest': {'kind': 'text', 'title': '卖出余货的报价', 'cardTitle': '卖出余下 3 U · 启明港',
                  'cardLines': ['重新报价：卖出 3 U，应收 ____ CR（同港 3 U 报价未实测）；本批成本为全部剩余 606 CR，不再显示剩余持货成本。', '确认前仍可取消：Esc 回到成交页。'],
                  'esc': 'sold', 'note': '卖出全部余货时 cost = 持货成本（WayfarerEconomy.cpp:145），本批成本 606 CR。'},
    'ledger': {'kind': 'text', 'title': '账本 · 剩余持货成本', 'cardTitle': '账本 · 启明港',
               'cardLines': ['现金：当前余额 ____ CR（3555 + 实收）；当前在船成本 606 CR（工程配件 3 U）。',
                             '历史流水新增一行：启明港 · 卖出 工程配件 1 U · ____ CR · 利润 ____；领取工程配件 4 U 一行不变。',
                             '下一时刻 → 决定余货去向'], 'next': 'hold',
               'note': 'ART-UI-05 账本复盘口径：领取时 808 CR 记入配件成本，卖出时按件分摊扣除；未卖的 606 CR 留在在船成本，尚未实现。'},
    'hold': {'kind': 'text', 'title': '余货去向', 'cardTitle': '继续持有 3 U 或在启明卖出',
             'cardLines': ['在启明卖出：回交易页按 3 U 重新报价。', '继续持有：按比较港口的预估去远望站或麦穗站；到站后以当地报价为准，运费另计。地表港不收购配件。', 'Esc 回到成交页'],
             'esc': 'sold', 'note': '整批对照（实测，4 U）：远望约 348（−460），麦穗约 465（−343）。3 U 的预估需按数量重报，未实测。'},
}
LABELS = {'确认卖出 1 U': '确认卖出 1 U', '取消报价': '取消报价', '卖出': '卖出', '买入': '买入', 'qty:+': '增加数量', 'disc:展开比较港口 · 1 U': '展开比较港口', 'disc:收起比较港口 · 3 U': '收起比较港口'}
IMG = {k: {t: 'player/%s-%s.png' % (k, t) for t in ('720', '1080')} for k in ('ps-quote', 'ps-sold')}
HOT = {t: {k: B['hot'][t][k] for k in IMG} for t in ('720', '1080')}
for sid, st in STATES.items():
    if st.get('img'):
        for a in list(st.get('on', {})) + list(st.get('refuse', {})):
            for t in ('720', '1080'): assert a in HOT[t][st['img']], (sid, a, t)
D = {'start': 'quote', 'states': STATES, 'img': IMG, 'hot': HOT, 'labels': LABELS}
tpl = open(os.path.join(SRC, 'ps.template.html'), encoding='utf-8').read()
open(os.path.join(W, 'partial-sale-sample.html'), 'w', encoding='utf-8').write(tpl.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'partial-sale-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('PS_HTML_OK states', len(STATES))
