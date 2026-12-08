# ART-UI-11 MAIN357 (Claude): the short entry trade-trip.html. 交易 (工程配件, 8 U) -> 买入报价 -> 确认买入 (once; the cart starts loading) ->
# 已成交 receipt (买入 / 卖出 explain the loading) -> 比较港口 -> F1: 待启航 (C explains 还要装 8 U。) -> 下一时刻: loaded -> 启航 C to 远望站 (the
# settled default), or 航线与船务 (card) -> 麦穗站 -> 启航 C. Each departure happens once. hv-trade / hv-trade-buy are staging-main356r1's, by path.
# Usage: python tt_html.py <source dir> <work dir> <ART-UI-11 dir>
import sys, os, json
SRC, W, K = sys.argv[1:4]
B = json.load(open(os.path.join(W, 'data', 'trade-trip.json'), encoding='utf-8'))
R1 = json.load(open(os.path.join(K, 'staging-main356r1', 'data', 'haven-trade.json'), encoding='utf-8'))
L1 = json.load(open(os.path.join(K, 'staging-main356r1', 'data', 'next-order-states.json'), encoding='utf-8'))['labels']
TIERS = ('720', '1080')
NAV = {'nav:' + n: '本段只走交易页' for n in ('委托', '升级', '船员', '账本', '补给', '船坞', '委托加工')}; NAV['nav:交易'] = '已在交易'
GOODS = {'good:0': '已选中', 'good:1': '本段只看工程配件', 'good:2': '本段只看工程配件', 'good:3': '本段只看工程配件', 'good:4': '本段只看工程配件'}
LOADING = '装卸进行中，请等待搬运完成。'
F1REF = {'tab:F2': '本船带伤：按 F2 先到船坞（E356-01），本段不再回靠港页', 'tab:F3': '作业页的装货进度沿用已验流程，本段未画'}
F2REF = {'tab:F2': '已在靠港', 'tab:F3': '作业页的装货进度沿用已验流程，本段未画', 'qty:-': '装货中数量不可调', 'qty:+': '装货中数量不可调'}
S = {}
S['hv-trade'] = {'img': 'hv-trade', 'title': '启明港 · 交易 · 工程配件', 'primary': 'trade:buy', 'redirect': {'bought': 'tr-bought'},
                 'on': {'trade:buy': 'hv-trade-buy'}, 'refuse': dict(NAV, **GOODS, **{'trade:sell': '持货 0 U，没有可卖的', 'qty:-': '本段按 8 U', 'qty:+': '本段按 8 U'}),
                 'facts': [('持货', '0 U'), ('余额', '4871 CR（MAIN356 回执）'), ('帧', 'staging-main356r1，按路径')], 'note': '起点：结算后的交易页。'}
S['hv-trade-buy'] = {'img': 'hv-trade-buy', 'title': '启明港 · 交易 · 买入报价', 'primary': 'trade:confirm', 'esc': 'hv-trade', 'redirect': {'bought': 'tr-bought'},
                     'on': {'trade:confirm': 'tr-bought', 'trade:cancel': 'hv-trade'}, 'refuse': dict(NAV, **GOODS, **{'qty:-': '本段按 8 U', 'qty:+': '本段按 8 U'}),
                     'facts': [('买入', '8 U'), ('应付 / 交易后余额', '待工程数据'), ('交易后余舱', '16 U')], 'note': '确认只提交一次。'}
def f2(img, title, note, disc_to, why_to, facts):
    return {'img': img, 'fresh': True, 'title': title, 'primary': 'trade:buy', 'implies': ['bought'], 'sets': ['bought'],
            'on': {'trade:disc': disc_to, 'tab:F1': 'tr-helm-wait'}, 'why': {'trade:buy': [why_to, LOADING], 'trade:sell': [why_to, LOADING]},
            'refuse': dict(NAV, **GOODS, **F2REF), 'facts': facts, 'note': note}
FB = [('实付 / 余额', '待工程数据'), ('持货', '8 U'), ('装货', '搬运车随成交开始装，买入 / 卖出此时只给原因')]
S['tr-bought'] = f2('tr-bought', '启明港 · 已成交 · 装货中', '比较港口默认收起。', 'tr-compare', 'tr-bought-why', FB)
S['tr-bought-why'] = dict(f2('tr-bought-why', '启明港 · 已成交 · 装货中（原因）', '只显示当前原因，2.6 秒后消失。', 'tr-compare', 'tr-bought-why', FB), expire='tr-bought', fresh=True)
FC = [('比较港口', '启明港 / 远望站 约 / 麦穗站 约，价格待数据'), ('成本', '待数据')]
S['tr-compare'] = f2('tr-compare', '启明港 · 已成交 · 比较港口', '选卖到哪里：远望站是结算后的默认目的地。', 'tr-bought', 'tr-compare-why', FC)
S['tr-compare-why'] = dict(f2('tr-compare-why', '启明港 · 比较港口（原因）', '只显示当前原因。', 'tr-bought', 'tr-compare-why', FC), expire='tr-compare')
def f1(img, title, note, ready, facts, extra=None):
    st = {'img': img, 'fresh': True, 'title': title, 'implies': ['bought'], 'facts': facts, 'note': note, 'refuse': dict(F1REF),
          'redirect': {'departedRelay': 'tr-departed-relay', 'departedMeadow': 'tr-departed-meadow'}}
    if ready: st.update({'primary': 'act:depart', 'on': {'act:depart': extra, 'services': 'tr-route'}})
    else: st.update({'primary': 'act:depart', 'why': {'act:depart': ['tr-helm-wait-why', '还要装 8 U。']}, 'next': 'tr-helm', 'nextLine': '装货完成',
                     'on': {}, 'refuse': dict(F1REF, services='装卸中不能改航线：航线页的港口在装卸完成后才可选')})
    return st
S['tr-helm-wait'] = f1('tr-helm-wait', '启明港 · 航行 · 待启航', '货舱随装货从 0 U 增到 8 U；「下一时刻」= 装完。', False, [('目的地', '远望站（结算后默认）'), ('货舱', '0 / 24 U，装货中')])
S['tr-helm-wait-why'] = dict(f1('tr-helm-wait-why', '启明港 · 航行 · 待启航（原因）', '只显示当前原因。', False, [('原因', '还要装 8 U。')]), expire='tr-helm-wait')
S['tr-helm'] = f1('tr-helm', '启明港 · 航行 · 启航到远望站', '直接启航即卖到远望站；改去麦穗站走「航线与船务」。', True, [('目的地', '远望站'), ('货舱', '8 / 24 U')], 'tr-departed-relay')
S['tr-helm-meadow'] = f1('tr-helm-meadow', '启明港 · 航行 · 启航到麦穗站', '目的地已改为麦穗站。', True, [('目的地', '麦穗站'), ('货舱', '8 / 24 U')], 'tr-departed-meadow')
S['tr-route'] = {'kind': 'text', 'title': '航线与船务 · 航行', 'esc': 'tr-helm', 'implies': ['bought'], 'cardTitle': '航线与船务 · 航行',
                 'cardLines': ['目的地：远望站', '启明港 · 当前停靠', '远望站 · 空间站 · 量子 __ 秒', '麦穗站 · 空间站 · 量子 __ 秒', '青禾地表港 · 地表港 · 量子 __ 秒',
                               '石脊矿港 · 地表港 · 量子 __ 秒', '这块面板没有原图，等原图替换。'],
                 'cardActions': [['远望站', 'tr-helm'], ['麦穗站', 'tr-helm-meadow']], 'note': '选港即改目的地（ChooseDestination），不启航、不扣费。'}
for k_, port in (('relay', '远望站'), ('meadow', '麦穗站')):
    flag = 'departedRelay' if k_ == 'relay' else 'departedMeadow'
    S['tr-departed-' + k_] = {'kind': 'text', 'title': '已启航 · 前往' + port, 'cardTitle': '已启航 · 前往' + port, 'sets': [flag], 'implies': ['bought', flag],
                              'cardLines': ['持货：工程配件 8 U。', '到港后在交易页出售。', '本段到此为止。「从头」重来。'], 'note': '流程终点。'}
LABELS = dict(L1, **{'trade:disc': '比较港口', 'act:depart': '启航', 'services': '航线与船务', 'tab:F1': '航行 F1', 'tab:F2': '靠港 F2', 'tab:F3': '作业 F3',
                     'trade:buy': '买入', 'trade:sell': '卖出', 'trade:confirm': '确认买入', 'trade:cancel': '取消报价', 'qty:-': '减少数量', 'qty:+': '增加数量',
                     'good:0': '工程配件', 'good:1': '净水', 'good:2': '食品', 'good:3': '药品', 'good:4': '矿料'})
IMG = {k: {t: '../staging-main356r1/player/%s-%s.png' % (k, t) for t in TIERS} for k in ('hv-trade', 'hv-trade-buy')}
for k in ('tr-bought', 'tr-bought-why', 'tr-compare', 'tr-compare-why', 'tr-helm-wait', 'tr-helm-wait-why', 'tr-helm', 'tr-helm-meadow'):
    IMG[k] = {t: 'player/%s-%s.png' % (k, t) for t in TIERS}
HOT = {t: dict({k: R1['hot'][t][k] for k in ('hv-trade', 'hv-trade-buy')}, **B['hot'][t]) for t in TIERS}
for sid, st in S.items():
    if st.get('img'):
        for a in list(st.get('on', {})) + list(st.get('refuse', {})) + list(st.get('why', {})):
            for t in TIERS: assert a in HOT[t][st['img']], (sid, a, t)
        if st.get('primary'): assert st['primary'] in st.get('on', {}) or st['primary'] in st.get('why', {}), sid
    targets = list(st.get('on', {}).values()) + [st.get('esc'), st.get('next'), st.get('expire')] + [w[0] for w in st.get('why', {}).values()]
    targets += [a[1] for a in st.get('cardActions', [])] + list(st.get('redirect', {}).values())
    for t_ in targets: assert t_ is None or t_ in S, (sid, t_)
tpl = open(os.path.join(SRC, 'tt.template.html'), encoding='utf-8').read()
D = {'start': 'hv-trade', 'states': S, 'img': IMG, 'hot': HOT, 'labels': LABELS}
open(os.path.join(W, 'trade-trip.html'), 'w', encoding='utf-8').write(tpl.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'trade-trip-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('TT_HTML_OK states', len(S))
