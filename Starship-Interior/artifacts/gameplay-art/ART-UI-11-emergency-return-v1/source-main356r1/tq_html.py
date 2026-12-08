# ART-UI-11 MAIN356 r1 (Claude): the two entries of staging-main356 with the 自营交易 branch drawn: 交易 (工程配件, 8 U) -> 买入报价 ->
# 确认买入 (once) -> 成交 / 装货 card; 取消报价 or Esc goes back to the page. Every other state and frame is staging-main356's, by path.
# Usage: python tq_html.py <source dir> <work dir> <ART-UI-11 dir>
import sys, os, json
SRC, W, K = sys.argv[1:4]
B = json.load(open(os.path.join(W, 'data', 'haven-trade.json'), encoding='utf-8'))
P356 = json.load(open(os.path.join(K, 'staging-main356', 'data', 'next-order-states.json'), encoding='utf-8'))
STATES = json.loads(json.dumps(P356['states']))
WAITP = '价格待工程数据'
NAVREF = {'nav:升级': '升级页不在本段', 'nav:船员': '船员页不在本段', 'nav:补给': '补给页不在本段', 'nav:委托加工': '委托加工不在本段', 'nav:船坞': '船坞页原图待拍', 'nav:交易': '已在交易'}
GOODREF = {'good:0': '已选中', 'good:1': '净水：' + WAITP, 'good:2': '食品：' + WAITP, 'good:3': '药品：' + WAITP, 'good:4': '矿料：启明港库存 0 U，此时买不到（按测试档）'}
STATES['hv-trade'] = {'img': 'hv-trade', 'fresh': True, 'title': '启明港 · 交易 · 工程配件', 'primary': 'trade:buy', 'implies': ['delivered'], 'redirect': {'bought': 'hv-trade-done'},
                      'on': {'trade:buy': 'hv-trade-buy', 'nav:委托': 'hv-settled', 'nav:账本': 'hv-ledger'},
                      'refuse': dict(NAVREF, **GOODREF, **{'trade:sell': '持货 0 U，没有可卖的', 'qty:-': '数量默认 1 U；本样板按 8 U（一个货位）展示',
                                                          'qty:+': '数量默认 1 U；本样板按 8 U（一个货位）展示'}),
                      'facts': [('持货', '0 U（卸空后）'), ('余额', '4871 CR（MAIN356 回执）'), ('数量', '8 U，一个货位（MAIN355：货位 1 = 8 U）')],
                      'note': '与委托对比的另一条路：按「买入」看报价。'}
STATES['hv-trade-buy'] = {'img': 'hv-trade-buy', 'fresh': True, 'title': '启明港 · 交易 · 买入报价', 'primary': 'trade:confirm', 'esc': 'hv-trade', 'implies': ['delivered'],
                          'redirect': {'bought': 'hv-trade-done'},
                          'on': {'trade:confirm': 'hv-trade-done', 'trade:cancel': 'hv-trade'},
                          'refuse': dict(NAVREF, **GOODREF, **{'nav:委托': '先确认或取消报价', 'nav:账本': '先确认或取消报价', 'nav:交易': '已在交易',
                                                              'qty:-': '数量按 8 U 展示', 'qty:+': '数量按 8 U 展示'}),
                          'facts': [('买入', '8 U'), ('应付 / 交易后余额', '待工程数据'), ('交易后余舱', '16 U（24 − 8）'), ('盈亏行', '预计收益或亏损，正负待数据，未画')],
                          'note': '确认只提交一次；取消或 Esc 回到交易页。'}
STATES['hv-trade-done'] = {'kind': 'text', 'title': '已买入 · 工程配件 8 U', 'cardTitle': '已成交 · 买入 8 U 工程配件', 'sets': ['bought'],
                           'implies': ['delivered', 'bought'],
                           'cardLines': ['实付与成交后余额待工程数据。', '搬运车把 8 U 装入货舱：装货中按 C 只给原因、归位后启航，与已验装货流程相同。', '本段到此为止。「从头」重来。'],
                           'note': '流程终点（自营交易这条路）。'}
LABELS = dict(P356['labels'], **{'trade:buy': '买入', 'trade:sell': '卖出', 'trade:confirm': '确认买入', 'trade:cancel': '取消报价', 'qty:-': '减少数量', 'qty:+': '增加数量',
                                 'good:0': '工程配件', 'good:1': '净水', 'good:2': '食品', 'good:3': '药品', 'good:4': '矿料'})
TIERS = ('720', '1080')
IMG = {}
for k, v in P356['img'].items():
    IMG[k] = {t: ('../staging-main356/' + p if p.startswith('player/') else p) for t, p in v.items()}
for k in ('hv-trade', 'hv-trade-buy'): IMG[k] = {t: 'player/%s-%s.png' % (k, t) for t in TIERS}
HOT = {t: dict(P356['hot'][t], **B['hot'][t]) for t in TIERS}
for sid, st in STATES.items():
    if st.get('img'):
        for a in list(st.get('on', {})) + list(st.get('refuse', {})) + list(st.get('why', {})):
            for t in TIERS: assert a in HOT[t][st['img']], (sid, a, t)
        if st.get('primary'): assert st['primary'] in st['on'], sid
    targets = list(st.get('on', {}).values()) + [st.get('esc'), st.get('next'), st.get('expire')] + [w[0] for w in st.get('why', {}).values()]
    targets += [a[1] for a in st.get('cardActions', [])] + [v[1] for v in st.get('keys', {}).values()] + [v.replace('{c}', 'a') for v in st.get('redirect', {}).values()]
    for t_ in targets: assert t_ is None or t_ in STATES or t_ == 'departed', (sid, t_)
tpl = open(os.path.join(SRC, 'nn.template.html'), encoding='utf-8').read()
SHORT = ('hv-arrive', 'hv-unloading', 'hv-unloading-why', 'hv-unloaded', 'hv-yard', 'hv-ledger', 'hv-settled', 'hv-yard-next', 'hv-orders-a', 'hv-orders-b', 'hv-trade',
         'hv-trade-buy', 'hv-trade-done', 'hv-taken-a', 'hv-taken-b', 'hv-loading')
D = {'start': 'ledger', 'states': STATES, 'img': IMG, 'hot': HOT, 'labels': LABELS}
DS = {'start': 'hv-arrive', 'states': {k: STATES[k] for k in SHORT}, 'img': {k: v for k, v in IMG.items() if k.startswith('hv-')},
      'hot': {t: {k: v for k, v in HOT[t].items() if k.startswith('hv-')} for t in TIERS}, 'labels': LABELS}
for name, data, js in (('next-order.html', D, 'next-order-states.json'), ('haven-next.html', DS, 'haven-next-states.json')):
    open(os.path.join(W, name), 'w', encoding='utf-8').write(tpl.replace('/*@DATA@*/{}', json.dumps(data, ensure_ascii=False)))
    json.dump(data, open(os.path.join(W, 'data', js), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('TQ_HTML_OK states', len(STATES), 'short', len(DS['states']))
