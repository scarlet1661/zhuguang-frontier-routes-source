# ART-UI-11 MAIN354 r1 (Claude): writes next-order.html (clickable, 720p / 1080p) and data/next-order-states.json.
# Reused by path: the 麦穗 ledger (MAIN353 native lg-m, staging-main353) and the 合作社收成回运 委托 frame (staging-main354 nx-orders, rebuilt
# byte for byte by ns_build.py). Usage: python ns_html.py <source dir> <work dir> <ART-UI-11 dir>
import sys, os, json
SRC, W, K = sys.argv[1:4]
B = json.load(open(os.path.join(W, 'data', 'next-order-r1.json'), encoding='utf-8'))
B353 = json.load(open(os.path.join(K, 'staging-main353', 'data', 'ledger-states.json'), encoding='utf-8'))
B354 = json.load(open(os.path.join(K, 'staging-main354', 'data', 'next-order.json'), encoding='utf-8'))
WAIT = '去向、货量、风险与报酬由运行时报价给出，待同档订单实拍回填'
ORD_REFUSE = {'tab:local': '已在本港委托', 'tab:away': '异地机会（接单港不在麦穗）：' + WAIT, 'order:bulk': '工程物资：' + WAIT,
              'order:medical': '医疗专送（冷藏）：' + WAIT, 'order:cold_bulk': '整批冷链（冷藏）：' + WAIT}
STATES = {
    'ledger': {'img': 'lg-m', 'title': '麦穗站 · 清仓后的账本（MAIN353 原生，复用）', 'on': {'nav:委托': 'orders-a'},
               'refuse': {'nav:交易': '本段从账本直接进委托；交易页见 staging-main353', 'sp': '点售货损益展开流水（已采纳）：待 MAIN354 原图替换账本帧',
                          'hist': '展开流水待 MAIN354 原图替换账本帧', 'brs': 'BR-002 结算单与本单无关'},
               'facts': [('当前余额', '3961 CR'), ('当前在船成本', '0 CR（空货舱）')], 'note': '起点：余额 3961 CR、空货舱。点「委托」看本港委托。'},
    'orders-a': {'img': 'nx-orders', 'title': '麦穗站 · 委托 · 选中合作社收成回运（staging-main354 帧，复用）', 'primary': 'act:accept',
                 'on': {'act:accept': 'taken-a', 'order:relief': 'orders-b', 'nav:账本': 'ledger'},
                 'refuse': dict(ORD_REFUSE, **{'order:meadow_return': '已选中'}),
                 'facts': [('去向', '启明港（目录固定）'), ('储运', '常温'), ('货量 / 航线风险 / 报酬 / 服务费 / 净收入上限', '待同档订单实拍')],
                 'note': '比较：列表每行是货量和净收入上限；去向和航线风险在右栏，点另一行即换成那一单。'},
    'orders-b': {'img': 'nx-orders-b', 'fresh': True, 'title': '麦穗站 · 委托 · 选中边境补给', 'primary': 'act:accept',
                 'on': {'act:accept': 'taken-b', 'order:meadow_return': 'orders-a', 'nav:账本': 'ledger'},
                 'refuse': dict(ORD_REFUSE, **{'order:relief': '已选中'}),
                 'facts': [('去向', '待实拍：不固定去向的委托发往当前航线目的地'), ('储运', '常温'), ('货量 / 航线风险 / 报酬 / 服务费 / 净收入上限', '待同档订单实拍')],
                 'note': '同一位置换成边境补给的去向、货量、风险和报酬，与合作社收成回运逐行对照。'},
    'taken-a': {'img': 'nx-taken-a', 'fresh': True, 'title': '本趟委托 · 合作社收成回运 · 已接单', 'primary': 'act:load',
                'on': {'act:load': 'loading', 'nav:账本': 'ledger'}, 'refuse': {'nav:交易': '本段只演示接单、装货与启航'},
                'facts': [('下一步', '一键装货（转到作业页）')], 'note': '接单只提交一次；再进委托页仍是这张已接单页。'},
    'taken-b': {'img': 'nx-taken-b', 'fresh': True, 'title': '本趟委托 · 边境补给 · 已接单', 'primary': 'act:load',
                'on': {'act:load': 'loading', 'nav:账本': 'ledger'}, 'refuse': {'nav:交易': '本段只演示接单、装货与启航'},
                'facts': [('下一步', '一键装货（转到作业页）')], 'note': '接单只提交一次；再进委托页仍是这张已接单页。'},
    'loading': {'img': 'nx-loading', 'fresh': True, 'title': '作业 · 装卸 · 装货中', 'next': 'ready', 'nextLine': '货物装完，搬运车归位',
                'on': {}, 'refuse': {'act:depart': '还要装 __ U。装完、搬运车归位后可启航'},
                'facts': [('在船', '0 / 24 U（装货开始时）'), ('还要装', '待实拍')], 'note': '启航 C 暗显：按下只给原因，不启航。「下一时刻」= 装完。'},
    'ready': {'img': 'nx-ready', 'fresh': True, 'title': '作业 · 装卸 · 已归位', 'primary': 'act:depart', 'on': {'act:depart': 'departed'},
              'facts': [('货位 / 在船', '待实拍'), ('动作', '启航 C（回车或 C）')], 'note': '启航只提交一次。'},
    'departed-a': {'kind': 'text', 'title': '已启航 · 合作社收成回运', 'cardTitle': '已启航 · 合作社收成回运 → 启明港',
                   'cardLines': ['工作台转到航行（F1），按导航飞往启明港。', '到港交付后按接单时的报价结算（金额待同档实拍回填）。'], 'note': '流程终点。「从头」重来。'},
    'departed-b': {'kind': 'text', 'title': '已启航 · 边境补给', 'cardTitle': '已启航 · 边境补给',
                   'cardLines': ['工作台转到航行（F1），按导航飞往交付地。', '去向与结算金额待同档实拍回填。'], 'note': '流程终点。「从头」重来。'},
}
LABELS = {'act:accept': '接取委托', 'act:load': '一键装货', 'act:depart': '启航', 'nav:委托': '委托', 'nav:账本': '账本', 'nav:交易': '交易', 'tab:local': '本港委托',
          'tab:away': '异地机会', 'order:meadow_return': '合作社收成回运', 'order:relief': '边境补给', 'order:bulk': '工程物资', 'order:medical': '医疗专送',
          'order:cold_bulk': '整批冷链', 'hist': '历史流水', 'brs': 'BR-002 结算单', 'sp': '售货损益'}
TIERS = ('720', '1080')
IMG = {'lg-m': {t: '../staging-main353/player/lg-m-%s.png' % t for t in TIERS}, 'nx-orders': {t: '../staging-main354/player/nx-orders-%s.png' % t for t in TIERS}}
for k in ('nx-orders-b', 'nx-taken-a', 'nx-taken-b', 'nx-loading', 'nx-ready'): IMG[k] = {t: 'player/%s-%s.png' % (k, t) for t in TIERS}
HOT = {}
for t in TIERS:
    h = B['hot'][t]; assert h['nx-orders-a'] == B354['hot'][t]['nx-orders'], ('orders-a hot areas differ from staging-main354', t)
    HOT[t] = {'lg-m': B353['hot'][t]['lg-m'], 'nx-orders': h['nx-orders-a'], **{k: h[k] for k in ('nx-orders-b', 'nx-taken-a', 'nx-taken-b', 'nx-loading', 'nx-ready')}}
for sid, st in STATES.items():
    if st.get('img'):
        for a in list(st.get('on', {})) + list(st.get('refuse', {})):
            for t in TIERS: assert a in HOT[t][st['img']], (sid, a, t)
        if st.get('primary'): assert st['primary'] in st['on'], sid
    for t_ in list(st.get('on', {}).values()) + [st.get('esc'), st.get('next')]: assert t_ is None or t_ in STATES or t_ == 'departed', (sid, t_)
D = {'start': 'ledger', 'states': STATES, 'img': IMG, 'hot': HOT, 'labels': LABELS}
tpl = open(os.path.join(SRC, 'ns.template.html'), encoding='utf-8').read()
open(os.path.join(W, 'next-order.html'), 'w', encoding='utf-8').write(tpl.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'next-order-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('NS_HTML_OK states', len(STATES))
