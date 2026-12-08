# ART-UI-11 MAIN356 (Claude): writes next-order.html (whole chain from the 麦穗 ledger) and haven-next.html (short: 启明港 arrival -> settlement ->
# next order), and their state files. Starts from the frozen staging-main355 states; changes only the 启明港 part:
#   hv-unloading / -why: 结算 +910 CR (native) | hv-unloaded, hv-ledger: no notice after the cart returned (native), ledger values (native)
#   E356-01: F2 and 查看新订单 from the 作业 page land on 船坞 for this damaged ship (card: no yard capture for this state yet), 账本 5 / 委托 2
#   next order at 启明港: hv-orders-a (精密仪器转运) <-> hv-orders-b (石脊矿场备件补给) -> 接取 -> 本趟委托 (B frame; A card: its post-accept
#   background - display pointing to 远望站 - has no capture) -> 一键装货 (card: the 麦穗 loading flow, already accepted, applies).
# Usage: python hn_html.py <source dir> <work dir> <ART-UI-11 dir>
import sys, os, json
SRC, W, K = sys.argv[1:4]
B = json.load(open(os.path.join(W, 'data', 'haven-next.json'), encoding='utf-8'))
P355 = json.load(open(os.path.join(K, 'staging-main355', 'data', 'next-order-states.json'), encoding='utf-8'))
STATES = json.loads(json.dumps(P355['states'])); del STATES['next-offers']
WAIT = '货量、等级、风险与报酬待工程数据；不固定去向的委托去向也待数据'
DLV = ['delivered']
STATES['hv-unloading'].update({'facts': [('通知', '结算 +910 CR · 卸货中（交付先保存结算，余额已是 4871 CR）'), ('还要卸', '8 U · 1 个货位'), ('查看新订单 / 启航', '等搬运车')],
                               'note': '交付先成功保存结算，再开始卸货（MAIN356 原生）。', 'implies': DLV})
STATES['hv-unloading-why'].update({'implies': DLV})
STATES['hv-unloaded'] = {'img': 'hv-unloaded', 'fresh': True, 'title': '作业 · 装卸 · 已归位', 'primary': 'act:next', 'implies': DLV,
                         'on': {'act:next': 'hv-yard-next', 'tab:F2': 'hv-yard'}, 'refuse': {'act:depart': '空舱离港不在本段；下一步从「查看新订单」或 F2 开始'},
                         'facts': [('通知', '无：搬运车归位不是再次入账'), ('已入库', '8 U'), ('在船', '0 / 24 U')], 'note': '查看新订单为主按钮；启航 C 可用但不是主键。'}
NAVREF = {'nav:升级': '升级页不在本段', 'nav:船员': '船员页不在本段', 'nav:补给': '补给页不在本段', 'nav:委托加工': '委托加工不在本段'}
# 自营交易 is the other way to spend the next trip (MAIN356): the 交易 page is reachable from the ledger, the cards and the list; its 启明港
# capture (generic buy, not the ore processing purchase) and this cycle's prices are missing -> a card; quote / confirm / load are the
# accepted trade pages of 麦穗 / 远望.
STATES_TRADE = {'kind': 'text', 'title': '启明港 · 交易（自营）', 'cardTitle': '启明港 · 交易', 'implies': DLV,
                'cardLines': ['持货全部 0 U，余额 4871 CR。', '买入报价、确认与装货沿用已验交易页；启明港本周期价格待工程数据，原图待拍。'],
                'cardActions': [['委托 2', 'hv-orders-a'], ['账本 5', 'hv-ledger']], 'keys': {'2': ['委托 2', 'hv-orders-a'], '5': ['账本 5', 'hv-ledger']},
                'note': '与委托对比的另一条路；本样板选委托这条走到装货。'}
STATES['hv-ledger'] = {'img': 'hv-ledger', 'fresh': True, 'title': '启明港 · 账本 · 最近结算', 'implies': DLV,
                       'on': {'tab:F3': 'hv-unloaded', 'nav:委托': 'hv-settled', 'nav:船坞': 'hv-yard', 'nav:交易': 'hv-trade'},
                       'refuse': dict(NAVREF, **{'nav:账本': '已在账本', 'sp': '−402：最近结算从 BR-002 之后算起，含配件两笔卖出（MAIN356 原生）；点开流水待原图',
                                                 'hist': '历史流水待原图', 'brs': 'BR-003 结算单：报酬 980、服务费 −70、净 910（原生），展开态待原图'}),
                       'facts': [('委托净收（实收）', '910 CR'), ('售货损益', '−402 CR'), ('已实现 / 期间净变动', '508 CR'), ('当前余额（结算后）', '4871 CR'), ('当前在船成本', '0 CR')],
                       'note': '数值为 MAIN356 原生账本；F3 回作业页。'}
STATES['hv-yard'] = {'kind': 'text', 'title': '启明港 · 船坞（F2 默认）', 'cardTitle': '启明港 · 船坞', 'implies': DLV, 'on': {'tab:F3': 'hv-unloaded'},
                     'cardLines': ['本船推进舱有未彻修损伤，靠港页先打开船坞。', '船坞页原图待拍。'],
                     'cardActions': [['账本 5', 'hv-ledger'], ['委托 2', 'hv-settled'], ['交易 1', 'hv-trade']],
                     'keys': {'5': ['账本 5', 'hv-ledger'], '2': ['委托 2', 'hv-settled'], '1': ['交易 1', 'hv-trade']},
                     'note': 'E356-01：原生确认 F2 先选船坞，再点现有的账本。'}
STATES['hv-yard-next'] = {'kind': 'text', 'title': '查看新订单后 · 船坞', 'cardTitle': '启明港 · 船坞', 'implies': ['delivered', 'nexted'], 'sets': ['nexted'],
                          'cardLines': ['订单已刷新。本船带伤，靠港页先打开船坞。', '船坞页原图待拍。'],
                          'cardActions': [['委托 2', 'hv-orders-a'], ['交易 1', 'hv-trade']], 'keys': {'2': ['委托 2', 'hv-orders-a'], '1': ['交易 1', 'hv-trade']},
                          'note': '现装 Switch298:205-210：从作业页切到靠港页时，有损伤即选船坞，查看新订单也走这条路。请工程确认这一步是否应直达委托。'}
STATES['hv-settled'] = {'kind': 'text', 'title': '委托 · 本趟委托（已结算）', 'cardTitle': '本趟委托 · 合作社收成回运 · 已结算', 'implies': DLV, 'redirect': {'nexted': 'hv-orders-a'},
                        'cardLines': ['报酬 980 CR · 服务费 −70 CR · 已结算净收入 910 CR（MAIN356 原生）。', '这一页原图待拍。'],
                        'cardActions': [['查看新订单', 'hv-orders-a'], ['账本 5', 'hv-ledger']], 'keys': {'5': ['账本 5', 'hv-ledger']},
                        'note': '从靠港页点查看新订单，不经过作业页，直接是委托列表。'}
ORDREF = {'tab:local': '已在本港委托', 'tab:away': WAIT, 'order:surface_supply': '去青禾地表港；' + WAIT,
          'order:relief': WAIT, 'order:bulk': WAIT, 'order:medical': '冷藏；' + WAIT, 'order:cold_bulk': '冷藏；' + WAIT,
          'order:greenhouse': '地区补给需求已满足，此时不可接（按测试档）', 'nav:账本': '查看新订单后账本换成本期，原图待拍', 'nav:船坞': '船坞页原图待拍'}
ORDREF.update(NAVREF)
for x, sel, other, oname in (('a', 'precision', 'mine_supply', '精密仪器转运'), ('b', 'mine_supply', 'precision', '石脊矿场备件补给')):
    STATES['hv-orders-' + x] = {'img': 'hv-orders-' + x, 'fresh': True, 'title': '启明港 · 委托 · 选中' + oname, 'primary': 'act:accept',
                                'implies': ['delivered', 'nexted'], 'sets': ['nexted'], 'redirect': {'accepted': 'hv-taken-{c}'},
                                'on': {'act:accept': 'hv-taken-' + x, 'order:' + other: 'hv-orders-' + ('b' if x == 'a' else 'a'), 'nav:交易': 'hv-trade'},
                                'refuse': dict(ORDREF, **{'order:' + sel: '已选中', 'nav:委托': '已在委托'}),
                                'facts': [('去向', '远望站' if x == 'a' else '石脊矿港'), ('储运', '常温'), ('货量 / 风险 / 报酬 / 服务费 / 净收入上限', '待工程数据')],
                                'note': '查看新订单清空选中，默认是排序第一的精密仪器转运；点石脊矿场备件补给对照去向。'}
STATES['hv-taken-a'] = {'kind': 'text', 'title': '本趟委托 · 精密仪器转运', 'cardTitle': '已接取委托 · 精密仪器转运 → 远望站', 'sets': ['accepted'], 'choice': 'a',
                        'implies': ['delivered', 'nexted', 'accepted'], 'redirect': {'loaded': 'hv-loading'},
                        'cardLines': ['委托页转为「本趟委托」：已接单，下一步一键装货。', '接单后背后驾驶仪指向远望站，这一页的背景待原图。'],
                        'cardActions': [['一键装货', 'hv-loading']], 'note': '接单只提交一次。'}
STATES['hv-taken-b'] = {'img': 'hv-taken-b', 'fresh': True, 'title': '本趟委托 · 石脊矿场备件补给 · 已接单', 'primary': 'act:load', 'sets': ['accepted'], 'choice': 'b',
                        'implies': ['delivered', 'nexted', 'accepted'], 'redirect': {'loaded': 'hv-loading'},
                        'on': {'act:load': 'hv-loading'}, 'refuse': dict(NAVREF, **{'nav:委托': '已在委托', 'nav:账本': '本期账本原图待拍', 'nav:船坞': '船坞页原图待拍',
                                                                                     'nav:交易': '已接单；交易页本段不再展开'}),
                        'facts': [('去向', '石脊矿港'), ('背景', '原生在途图，驾驶仪「石脊矿港」与去向一致')], 'note': '接单只提交一次；再进委托页仍是这张已接单页。'}
STATES['hv-trade'] = STATES_TRADE
STATES['hv-loading'] = {'kind': 'text', 'title': '一键装货', 'cardTitle': '一键装货 → 作业页装货', 'sets': ['loaded'], 'implies': ['delivered', 'nexted', 'accepted', 'loaded'],
                        'cardLines': ['装货中按 C 只给原因、已归位、启航：与麦穗已验流程相同（MAIN355）。', '本段到此为止。「从头」重来。'], 'note': '流程终点。'}
LABELS = dict(P355['labels'], **{'order:precision': '精密仪器转运', 'order:surface_supply': '青禾地表补给', 'order:mine_supply': '石脊矿场备件补给',
                                 'order:greenhouse': '温室循环泵补给', 'nav:升级': '升级', 'nav:船员': '船员', 'nav:补给': '补给', 'nav:船坞': '船坞', 'nav:委托加工': '委托加工'})
TIERS = ('720', '1080')
IMG = dict(P355['img'])
for k in ('hv-arrive', 'nx-loading-why'): IMG[k] = {t: '../staging-main355/player/%s-%s.png' % (k, t) for t in TIERS}
for k in ('hv-unloading', 'hv-unloading-why', 'hv-unloaded', 'hv-ledger', 'hv-orders-a', 'hv-orders-b', 'hv-taken-b'): IMG[k] = {t: 'player/%s-%s.png' % (k, t) for t in TIERS}
HOT = {t: dict({k: v for k, v in P355['hot'][t].items() if k not in B['hot'][t]}, **B['hot'][t]) for t in TIERS}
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
         'hv-taken-a', 'hv-taken-b', 'hv-loading')
D = {'start': 'ledger', 'states': STATES, 'img': IMG, 'hot': HOT, 'labels': LABELS}
DS = {'start': 'hv-arrive', 'states': {k: STATES[k] for k in SHORT}, 'img': {k: v for k, v in IMG.items() if k.startswith('hv-')},
      'hot': {t: {k: v for k, v in HOT[t].items() if k.startswith('hv-')} for t in TIERS}, 'labels': LABELS}
for name, data, js in (('next-order.html', D, 'next-order-states.json'), ('haven-next.html', DS, 'haven-next-states.json')):
    open(os.path.join(W, name), 'w', encoding='utf-8').write(tpl.replace('/*@DATA@*/{}', json.dumps(data, ensure_ascii=False)))
    json.dump(data, open(os.path.join(W, 'data', js), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('HN_HTML_OK states', len(STATES), 'short', len(DS['states']))
