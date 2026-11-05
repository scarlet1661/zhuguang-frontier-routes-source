# ART-UI-11 MAIN357 r1 (Claude): the short entry sale-trip.html. 远望站 · 交易 (8 U 工程配件, comparison open) -> 卖出: the quote for all 8 U
# (清仓) -> confirm once -> sold out -> 账本 5; or - (to 4 U, 分摊成本 / 剩余持货成本) -> confirm once -> receipt (4 U left) -> 卖出 the rest ->
# confirm once -> sold out -> 账本 5. Each sale commits once; a page already passed redirects to where the sales are.
# Usage: python sv_html.py <source dir> <work dir> <ART-UI-11 dir>
import sys, os, json
SRC, W, K = sys.argv[1:4]
B = json.load(open(os.path.join(W, 'data', 'sale-trip.json'), encoding='utf-8'))
TIERS = ('720', '1080')
NAV = {'nav:' + n: '本段只走交易页' for n in ('委托', '升级', '船员', '补给')}; NAV['nav:交易'] = '已在交易'; NAV['nav:账本'] = '本段卖完再看账本'
GOODS = {'good:0': '已选中', **{'good:%d' % k: '本段只卖工程配件' for k in range(1, 5)}}
TABS = {'tab:F1': '本段停在靠港页', 'tab:F2': '已在靠港', 'tab:F3': '卸货进度在作业页，沿用已验流程，本段未画'}
DONE = {'soldAll': 'sv-sold-all', 'soldAll8': 'sv-sold-all8', 'soldPart': 'sv-sold-part'}
S = {}
S['sv-arrive'] = {'img': 'sv-arrive', 'fresh': True, 'title': '远望站 · 交易 · 持货 8 U', 'primary': 'trade:sell', 'redirect': dict(DONE),
                  'on': {'trade:sell': 'sv-quote-all'}, 'refuse': dict(NAV, **GOODS, **TABS, **{'trade:buy': '本段只卖', 'qty:-': '先按卖出看报价，再在报价里调数量',
                                                                                              'qty:+': '先按卖出看报价，再在报价里调数量', 'trade:disc': '本段保持展开'}),
                  'facts': [('持货', '8 U，成本 597 CR（MAIN357 回执）'), ('比较港口', '远望站报价与另两港估价待数据'), ('余额', '待数据')], 'note': '到港：先比较三港，再决定在这里卖多少。'}
QREF = dict(NAV, **GOODS, **TABS, **{'trade:disc': '本段保持展开'})
S['sv-quote-all'] = {'img': 'sv-quote-all', 'fresh': True, 'title': '远望站 · 卖出报价 · 8 U（清仓）', 'primary': 'trade:confirm', 'esc': 'sv-arrive',
                     'redirect': {'soldAll8': 'sv-sold-all8', 'soldPart': 'sv-sold-part'},
                     'on': {'trade:confirm': 'sv-sold-all8', 'trade:cancel': 'sv-arrive', 'qty:-': 'sv-quote-part'}, 'refuse': dict(QREF, **{'qty:+': '已是全部持货 8 U'}),
                     'facts': [('本批成本', '597 CR'), ('应收', '待数据'), ('盈亏行', '预计收益或亏损，正负待数据，未画')], 'note': '默认数量 = 全部持货。按「−」改为部分出售（本段按到 4 U）。'}
S['sv-quote-part'] = {'img': 'sv-quote-part', 'fresh': True, 'title': '远望站 · 卖出报价 · 4 U（部分）', 'primary': 'trade:confirm', 'esc': 'sv-arrive',
                      'redirect': {'soldAll8': 'sv-sold-all8', 'soldPart': 'sv-sold-part'},
                      'on': {'trade:confirm': 'sv-sold-part', 'trade:cancel': 'sv-arrive', 'qty:+': 'sv-quote-all'}, 'refuse': dict(QREF, **{'qty:-': '本段按 4 U 展示'}),
                      'facts': [('分摊成本', '298 CR = floor(597 × 4 / 8)'), ('剩余持货成本', '299 CR'), ('应收', '待数据')], 'note': '「+」回到 8 U 清仓。'}
S['sv-sold-part'] = {'img': 'sv-sold-part', 'fresh': True, 'title': '远望站 · 已成交 · 剩 4 U', 'primary': 'trade:sell', 'sets': ['soldPart'], 'implies': ['soldPart'],
                     'redirect': {'soldAll': 'sv-sold-all'}, 'on': {'trade:sell': 'sv-quote-rest'},
                     'refuse': dict(NAV, **GOODS, **TABS, **{'trade:buy': '本段只卖', 'qty:-': '本段卖剩下的 4 U', 'qty:+': '本段卖剩下的 4 U', 'trade:disc': '本段保持展开'}),
                     'facts': [('实收', '待数据'), ('剩余持货成本', '299 CR'), ('卸货', '卖出后搬运车卸下 4 U，卸完前按钮只给原因（同 MAIN357 装货）')],
                     'note': '可以留着另 4 U 去别处卖，也可以在这里清仓。'}
S['sv-quote-rest'] = {'img': 'sv-quote-rest', 'fresh': True, 'title': '远望站 · 卖出报价 · 剩下 4 U', 'primary': 'trade:confirm', 'implies': ['soldPart'],
                      'redirect': {'soldAll': 'sv-sold-all'}, 'on': {'trade:confirm': 'sv-sold-all'},
                      'refuse': dict(QREF, **{'trade:cancel': '取消后回到持货 4 U 的交易页，本段未画', 'qty:-': '本段按剩下的 4 U', 'qty:+': '已是全部持货 4 U'}),
                      'facts': [('本批成本', '299 CR'), ('应收', '待数据')], 'note': '上一笔的成交通知还在顶部。'}
for key, qty, ledger, flag in (('sv-sold-all', 4, 'sv-ledger', 'soldAll'), ('sv-sold-all8', 8, 'sv-ledger8', 'soldAll8')):
    S[key] = {'img': key, 'fresh': True, 'title': '远望站 · 已成交 · 清仓（这一笔 %d U）' % qty, 'sets': [flag], 'implies': [flag] + (['soldPart'] if qty == 4 else []),
              'on': {'nav:账本': ledger}, 'refuse': dict({k: v for k, v in NAV.items() if k != 'nav:账本'}, **GOODS, **TABS, **{'trade:buy': '本段到此：看账本 5',
                                                         'trade:sell': '持货 0 U，没有可卖的', 'qty:-': '持货 0 U', 'qty:+': '持货 0 U'}),
              'facts': [('实收', '待数据'), ('持货', '0 U；数量行保留刚卖的 %d U' % qty)], 'note': '下一步：账本 5。'}
LREF = dict({k: '本段只看账本' for k in NAV if k not in ('nav:交易', 'nav:账本')}, **TABS, **{'nav:账本': '已在账本', 'ledger:bill': 'BR-003 结算单见 MAIN356',
            'ledger:hist': '本段保持展开', 'ledger:profit': '这一栏是首趟工业运输那一段；这一趟的买卖在右侧历史流水'})
for key, back, rows in (('sv-ledger', 'sv-sold-all', '两笔各 4 U'), ('sv-ledger8', 'sv-sold-all8', '一笔 8 U')):
    S[key] = {'img': key, 'fresh': True, 'title': '远望站 · 账本（%s）' % rows, 'implies': ['soldAll' if key == 'sv-ledger' else 'soldAll8'], 'on': {'nav:交易': back},
              'refuse': dict(LREF), 'facts': [('标题', '首趟工业运输（现装：结算后再有流水即回到这一段）'), ('这一趟', '历史流水顶部：抵达、买入 -597、卖出 %s' % rows),
                                              ('当前余额', '待数据'), ('当前在船成本', '0 CR')], 'note': '流程终点。'}
LABELS = {'trade:sell': '卖出', 'trade:buy': '买入', 'trade:confirm': '确认卖出', 'trade:cancel': '取消报价', 'trade:disc': '比较港口', 'qty:-': '减少数量', 'qty:+': '增加数量',
          'tab:F1': '航行 F1', 'tab:F2': '靠港 F2', 'tab:F3': '作业 F3', 'ledger:bill': 'BR-003 结算单', 'ledger:hist': '历史流水', 'ledger:profit': '售货损益',
          'good:0': '工程配件', 'good:1': '净水', 'good:2': '食品', 'good:3': '药品', 'good:4': '矿料', **{'nav:' + n: n for n in ('交易', '委托', '升级', '船员', '账本', '补给')}}
IMG = {k: {t: 'player/%s-%s.png' % (k, t) for t in TIERS} for k in S}
HOT = {t: B['hot'][t] for t in TIERS}
for sid, st in S.items():
    for a in list(st.get('on', {})) + list(st.get('refuse', {})) + list(st.get('why', {})):
        for t in TIERS: assert a in HOT[t][st['img']], (sid, a, t)
    if st.get('primary'): assert st['primary'] in st.get('on', {}), sid
    for t_ in list(st.get('on', {}).values()) + [st.get('esc')] + list(st.get('redirect', {}).values()): assert t_ is None or t_ in S, (sid, t_)
tpl = open(os.path.join(SRC, 'sv.template.html'), encoding='utf-8').read()
D = {'start': 'sv-arrive', 'states': S, 'img': IMG, 'hot': HOT, 'labels': LABELS}
open(os.path.join(W, 'sale-trip.html'), 'w', encoding='utf-8').write(tpl.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'sale-trip-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('SV_HTML_OK states', len(S))
