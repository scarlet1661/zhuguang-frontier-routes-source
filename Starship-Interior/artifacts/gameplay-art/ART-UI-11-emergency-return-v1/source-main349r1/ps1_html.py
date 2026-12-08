# ART-UI-11 MAIN349 r1 / E350-01 (Claude): writes partial-sale-sample.html (clickable, 720p / 1080p) and data/partial-sale-states.json from
# ps1_build.py output. Amounts: MAIN349 / MAIN350 measured (see partial-sale-r1.json measured349 / measured350).
# Usage: python ps1_html.py <source dir> <work dir>
import sys, os, json
SRC, W = sys.argv[1:3]
B = json.load(open(os.path.join(W, 'data', 'partial-sale-r1.json'), encoding='utf-8')); X, Y = B['measured349'], B['measured350']; S1 = Y['sold1']
h3, r3, m3 = Y['haven3'], Y['relay3'], Y['meadow3']
STATES = {
    'quote': {'img': 'ps-quote', 'fresh': True, 'title': '交易 · 卖出 1 U 的报价', 'primary': '确认卖出 1 U',
              'on': {'确认卖出 1 U': 'sold', '取消报价': 'cancelled'},
              'refuse': {'qty:+': '数量改动后按同港同量重新报价；2–4 U 的报价未实测，本样板只演示 1 U', 'disc:展开比较港口 · 1 U': '1 U 的异港预估未实测；成交后在成交页对余下 3 U 比较'},
              'facts': [('持货', '工程配件 %d U，成本 %d CR' % (X['held'], X['cost'])), ('余额', '%d CR' % X['pickupBalance']),
                        ('应收（实测）', '%d CR' % S1['quoted']), ('分摊成本', '%d CR = floor(808 × 1 ÷ 4)' % S1['allocatedCost']), ('亏损（实测）', '%d CR' % S1['profit'])],
              'note': '确认前：本次数量 1 U、应收 54 CR、分摊成本 202 CR、卖后剩余持货成本 606 CR、亏损 148 CR（MAIN350 实测）。比较港口保持收起：1 U 的异港预估没有实测。'
                      '底板为 MAIN349 r2 实拍 parts-sell，「已领配件 4 U」通知照实保留。'},
    'cancelled': {'kind': 'text', 'title': '取消报价', 'cardTitle': '报价已取消', 'cardLines': ['持货仍是工程配件 4 U，成本 808 CR；没有成交，没有流水。', 'Esc 回到报价'], 'esc': 'quote',
                  'note': '尚未成交的报价可以取消。'},
    'sold': {'img': 'ps-sold', 'fresh': True, 'title': '成交后 · 余货 3 U', 'primary': '卖出', 'next': 'ledger', 'nextLine': '不卖，查看账本',
             'on': {'卖出': 'rest', 'nav:账本': 'ledger'},
             'refuse': {'买入': '本样板不演示买入', 'qty:−': '改小后「卖出」按新数量报价（未实测）', 'qty:+': '超过持货 3 U 时报价被拒：「自营货物不足；委托货物不能出售。」',
                        'disc:收起比较港口 · 3 U': '本样板保持展开'},
             'facts': [('实收（实测）', '%d CR' % S1['received']), ('余额（实测）', '%d CR' % S1['balance']), ('持货', '工程配件 %d U' % Y['left']),
                       ('剩余持货成本（实测）', '%d CR，账本在船成本相同' % Y['ledgerInventoryCost']),
                       ('余下 3 U（实测，同一售后状态）', '启明 %d（%+d）· 远望约 %d（%+d）· 麦穗约 %d（%+d）' % (h3[0], h3[1], r3[0], r3[1], m3[0], m3[1]))],
             'note': 'E350-01：数量行显示余下 3 U，「卖出」打开的就是 3 U 报价（现装：部分卖出后 Quantity = Remaining）。'
                     '画的是搬运结束后的成交页；实拍 parts-sold 是搬运进行中，数量键和两个动作都灰。比较表在回执里按持货 3 U 报价，列名「报价 / CR」，末行不重复成本。'},
    'rest': {'img': 'ps-rest', 'fresh': True, 'title': '卖出余货 3 U 的报价', 'primary': '确认卖出 3 U', 'esc': 'sold',
             'on': {'确认卖出 3 U': 'all-sold', '取消报价': 'kept'},
             'refuse': {'qty:−': '改数量会按同港同量重新报价（未实测）', 'disc:收起比较港口 · 3 U': '本样板保持展开'},
             'facts': [('卖出', '%d U（全部余货，与成交页数量行一致）' % Y['left']), ('应收（实测报价）', '%d CR' % h3[0]), ('本批成本', '%d CR' % X['restCost']), ('亏损', '%d CR' % h3[1])],
             'note': '卖出全部余货时 cost = 持货成本（WayfarerEconomy.cpp:145），标签为「本批成本」，不显示剩余持货成本。Esc 取消报价。'},
    'kept': {'kind': 'text', 'title': '继续持有', 'cardTitle': '报价已取消 · 继续持有 3 U', 'primary': '卖出', 'on': {'卖出': 'rest'}, 'next': 'ledger', 'nextLine': '查看账本',
             'cardLines': ['持货 3 U，剩余持货成本 606 CR；仍只有 1 U 一笔成交。', '交易页回到货品状态：持货 3 U、数量行和卖出 / 买入；已成交、实收和剩余持货成本行不再显示，展开的比较表末行写「成本 606 CR · 直达估价，运费另计」。', 'Enter 重新报价卖出余货 · 下一时刻 → 账本'],
             'note': '取消报价后 TradePanel 清空，回执行不再显示（Trade298）。'},
    'ledger': {'kind': 'text', 'title': '账本 · 剩余持货成本', 'cardTitle': '账本 · 启明港', 'next': 'hold', 'nextLine': '余货去向',
               'cardLines': ['现金：当前余额 %d CR；当前在船成本 %d CR（工程配件 3 U）。' % (S1['balance'], Y['ledgerInventoryCost']),
                             '历史流水新增一行：启明港 · 卖出 工程配件 1 U · %d CR · 利润 %d；领取工程配件 4 U 一行不变。' % (S1['received'], S1['profit']), '下一时刻 → 余货去向'],
               'note': 'MAIN350 实测：实收流水一笔，账本在船成本 606 CR。流水行写法沿用 ART-UI-05 账本口径。'},
    'hold': {'kind': 'text', 'title': '余货去向', 'cardTitle': '继续持有 3 U 或在启明卖出', 'esc': 'sold',
             'cardLines': ['在启明卖出：回交易页点「卖出」，3 U 报价 %d CR（%+d）。' % (h3[0], h3[1]),
                           '继续持有：远望站约 %d（%+d）、麦穗站约 %d（%+d）；直达估价，运费另计，到港以当地报价为准。青禾地表港、石脊矿港不收购自营货物。' % (r3[0], r3[1], m3[0], m3[1]),
                           'Esc 回到交易页'],
             'note': '三个数字来自同一笔售后状态（MAIN350）。到港实际报价是下一段（MAIN350 主流程），未实测。'},
    'all-sold': {'kind': 'text', 'title': '已全部卖出', 'cardTitle': '工程配件已全部卖出 · 启明港',
                 'cardLines': ['两笔卖出：1 U 实收 %d CR ＋ 3 U 按报价 %d CR；持货 0 U，余额 %d CR。' % (S1['received'], h3[0], S1['balance'] + h3[0]),
                               '合计 %d CR、亏损 %d CR，与 4 U 一次卖出相同；808 CR 成本分两次计入（202 ＋ 606）。' % (S1['received'] + h3[0], -(S1['profit'] + h3[1]))],
                 'note': '第二笔按同一售后状态的报价计；这笔成交本身未单独实测。两笔各提交一次。'},
}
LABELS = {'确认卖出 1 U': '确认卖出 1 U', '确认卖出 3 U': '确认卖出 3 U', '取消报价': '取消报价', '卖出': '卖出', '买入': '买入', 'qty:+': '增加数量', 'qty:−': '减少数量',
          'nav:账本': '账本', 'disc:展开比较港口 · 1 U': '展开比较港口', 'disc:收起比较港口 · 3 U': '收起比较港口'}
IMG = {k: {t: 'player/%s-%s.png' % (k, t) for t in ('720', '1080')} for k in ('ps-quote', 'ps-sold', 'ps-rest')}
HOT = {t: {k: B['hot'][t][k] for k in IMG} for t in ('720', '1080')}
for sid, st in STATES.items():
    if st.get('img'):
        for a in list(st.get('on', {})) + list(st.get('refuse', {})):
            for t in ('720', '1080'): assert a in HOT[t][st['img']], (sid, a, t)
    for t_ in list(st.get('on', {}).values()) + [st.get('esc'), st.get('next')]: assert t_ is None or t_ in STATES, (sid, t_)
D = {'start': 'quote', 'states': STATES, 'img': IMG, 'hot': HOT, 'labels': LABELS}
tpl = open(os.path.join(SRC, 'ps1.template.html'), encoding='utf-8').read()
open(os.path.join(W, 'partial-sale-sample.html'), 'w', encoding='utf-8').write(tpl.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'partial-sale-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('PS1_HTML_OK states', len(STATES))
