# ART-UI-11 MAIN354 r2 (Claude): writes next-order.html (clickable, 720p / 1080p) and data/next-order-states.json for the whole chain
# 麦穗 ledger -> compare -> accept -> load -> depart -> 启明港 arrive -> deliver -> unload -> 查看新订单.
# Reused by path: staging-main353 lg-m, staging-main354 nx-orders, staging-main354r1 nx-orders-b / nx-taken-a / nx-taken-b / nx-loading / nx-ready
# (with their hot areas from staging-main354r1). New here: nx-loading-why, hv-arrive, hv-unloading, hv-unloading-why, hv-unloaded.
# Usage: python nr_html.py <source dir> <work dir> <ART-UI-11 dir>
import sys, os, json
SRC, W, K = sys.argv[1:4]
B = json.load(open(os.path.join(W, 'data', 'haven-arrival.json'), encoding='utf-8'))
R1 = json.load(open(os.path.join(K, 'staging-main354r1', 'data', 'next-order-states.json'), encoding='utf-8'))
STATES = json.loads(json.dumps(R1['states']))                                                        # the frozen r1 states, then the r2 changes
STATES['loading'].update({'refuse': {}, 'why': {'act:depart': ['loading-why', '还要装 __ U。']},
                          'note': '启航 C 暗显：按启航或 C 只在画面下方给出当前原因，不启航。「下一时刻」= 装完。'})
STATES['loading-why'] = {'img': 'nx-loading-why', 'fresh': True, 'title': '作业 · 装货中 · 按启航（当前原因）', 'on': {}, 'why': {'act:depart': ['loading-why', '还要装 __ U。']},
                         'expire': 'loading', 'next': 'ready', 'nextLine': '货物装完，搬运车归位',
                         'facts': [('提示', '还要装 __ U。（现装 DepartureCause）'), ('消失', '2.6 秒后，或原因变化时')], 'note': '再按只重新计时，不叠加。'}
STATES['departed-a'].update({'next': 'hv-arrive', 'nextLine': '抵达启明港，停靠',
                             'cardLines': ['工作台转到航行（F1），按导航飞往启明港。', '卡外「下一时刻」：抵达启明港。'], 'note': '「下一时刻」到港。'})
B353 = json.load(open(os.path.join(K, 'staging-main353', 'data', 'ledger-states.json'), encoding='utf-8'))
STATES['hv-arrive'] = {'img': 'hv-arrive', 'fresh': True, 'title': '启明港 · 停靠 · 交付并卸货', 'primary': 'act:deliver', 'on': {'act:deliver': 'hv-unloading'},
                       'facts': [('货舱', '8 / 24 U（MAIN355：货位 1 8 U）'), ('动作', '交付并卸货：结算并开始卸货')], 'note': '同一艘船 11-04 启明港原生到港图，只改货舱读数。'}
STATES['hv-unloading'] = {'img': 'hv-unloading', 'fresh': True, 'title': '作业 · 本次卸货', 'on': {}, 'why': {'act:depart': ['hv-unloading-why', '还要卸 8 U。']},
                          'next': 'hv-unloaded', 'nextLine': '货物卸完，搬运车归位',
                          'facts': [('通知', '结算 +____ CR · 卸货中（实收待同档验证）'), ('还要卸', '8 U · 1 个货位'), ('查看新订单 / 启航', '等搬运车')], 'note': '交付即结算；卸货期间两个按钮都在等。'}
STATES['hv-unloading-why'] = {'img': 'hv-unloading-why', 'fresh': True, 'title': '作业 · 卸货中 · 按启航（当前原因）', 'on': {}, 'why': {'act:depart': ['hv-unloading-why', '还要卸 8 U。']},
                              'expire': 'hv-unloading', 'next': 'hv-unloaded', 'nextLine': '货物卸完，搬运车归位',
                              'facts': [('提示', '还要卸 8 U。'), ('消失', '2.6 秒后，或原因变化时')], 'note': '再按只重新计时，不叠加。'}
STATES['hv-unloaded'] = {'img': 'hv-unloaded', 'fresh': True, 'title': '作业 · 装卸 · 已归位', 'primary': 'act:next', 'on': {'act:next': 'next-offers', 'tab:F2': 'hv-ledger'},
                         'refuse': {'act:depart': '空舱离港不在本段；下一步从「查看新订单」或 F2 账本开始'},
                         'facts': [('通知', '交付完成 · +____ CR'), ('已入库', '8 U'), ('在船', '0 / 24 U'), ('F2', '看结算（样板直达账本；实际先停哪一页待实拍）')],
                         'note': '查看新订单为主按钮；启航 C 可用但不是主键。'}
STATES['hv-ledger'] = {'img': 'hv-ledger', 'fresh': True, 'title': '启明港 · 账本 · 最近结算', 'on': {'tab:F3': 'hv-unloaded'},
                       'refuse': {'nav:委托': '委托页此时是「本趟委托 · 已结算净收入 · 查看新订单」，待实拍；查看新订单也在作业页',
                                  'sp': '售货损益：本窗口从 BR-002 之后算起，含配件两笔卖出（按测试档为 −402），待同档验证',
                                  'hist': '历史流水待 MAIN354 / 同档原图', 'brs': 'BR-003 结算单明细待实拍'},
                       'facts': [('委托净收（实收）', '待同档验证'), ('当前余额（结算后）', '待同档验证'), ('当前在船成本', '0 CR')],
                       'note': '结算看这一页：实收和结算后余额同档验证后再填。F3 回作业页。'}
STATES['next-offers'] = {'kind': 'text', 'title': '启明港 · 下一步经营', 'cardTitle': '启明港 · 委托',
                         'cardLines': ['「查看新订单」把委托页刷新为启明港本港委托，回到 F2。', '列表与数值待同档实拍。'], 'note': '流程终点。「从头」重来。'}
LABELS = dict(R1['labels'], **{'act:deliver': '交付并卸货', 'act:next': '查看新订单', 'tab:F2': '靠港 F2', 'tab:F3': '作业 F3'})
TIERS = ('720', '1080')
IMG = dict(R1['img'])
for k in ('nx-orders-b', 'nx-taken-a', 'nx-taken-b', 'nx-loading', 'nx-ready'): IMG[k] = {t: '../staging-main354r1/player/%s-%s.png' % (k, t) for t in TIERS}
for k in ('nx-loading-why', 'hv-arrive', 'hv-unloading', 'hv-unloading-why', 'hv-unloaded', 'hv-ledger'): IMG[k] = {t: 'player/%s-%s.png' % (k, t) for t in TIERS}
HOT = {t: dict(R1['hot'][t], **B['hot'][t]) for t in TIERS}
for t in TIERS:                                                                                     # the 启明港 ledger has the 麦穗 ledger's layout: same nav / row / button boxes
    HOT[t]['hv-ledger'] = dict({k: v for k, v in B353['hot'][t]['lg-m'].items() if k in ('nav:委托', 'sp', 'hist', 'brs')}, **HOT[t]['hv-ledger'])
for t in TIERS: assert HOT[t]['nx-loading-why']['act:depart'] == R1['hot'][t]['nx-loading']['act:depart'], t     # the toast frame keeps the 启航 box
for sid, st in STATES.items():
    if st.get('img'):
        for a in list(st.get('on', {})) + list(st.get('refuse', {})) + list(st.get('why', {})):
            for t in TIERS: assert a in HOT[t][st['img']], (sid, a, t)
        if st.get('primary'): assert st['primary'] in st['on'], sid
    for t_ in list(st.get('on', {}).values()) + [st.get('esc'), st.get('next'), st.get('expire')] + [w[0] for w in st.get('why', {}).values()]:
        assert t_ is None or t_ in STATES or t_ == 'departed', (sid, t_)
tpl = open(os.path.join(SRC, 'nr.template.html'), encoding='utf-8').read()
# next-order.html: the whole chain from the 麦穗 ledger (with the r2 return-path fixes); haven-settle.html: the short MAIN355 flow from arrival
D = {'start': 'ledger', 'states': STATES, 'img': IMG, 'hot': HOT, 'labels': LABELS}
SHORT = ('hv-arrive', 'hv-unloading', 'hv-unloading-why', 'hv-unloaded', 'hv-ledger', 'next-offers')
DS = {'start': 'hv-arrive', 'states': {k: STATES[k] for k in SHORT}, 'img': {k: v for k, v in IMG.items() if k.startswith('hv-')},
      'hot': {t: {k: v for k, v in HOT[t].items() if k.startswith('hv-')} for t in TIERS}, 'labels': LABELS}
for name, data, js in (('next-order.html', D, 'next-order-states.json'), ('haven-settle.html', DS, 'haven-settle-states.json')):
    open(os.path.join(W, name), 'w', encoding='utf-8').write(tpl.replace('/*@DATA@*/{}', json.dumps(data, ensure_ascii=False)))
    json.dump(data, open(os.path.join(W, 'data', js), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('NR_HTML_OK states', len(STATES), 'short', len(DS['states']))
