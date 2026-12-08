# ART-UI-11 (Claude): writes next-order.html (clickable, 720p / 1080p) and data/next-order-states.json. The 麦穗 ledger and receipt are the
# MAIN353 natives reused by path from staging-main353. Usage: python nx_html.py <source dir> <work dir> <ART-UI-11 dir>
import sys, os, json
SRC, W, K = sys.argv[1:4]
B = json.load(open(os.path.join(W, 'data', 'next-order.json'), encoding='utf-8')); B353 = json.load(open(os.path.join(K, 'staging-main353', 'data', 'ledger-states.json'), encoding='utf-8'))
WAIT = '去向、货量、风险与报酬由运行时报价给出，待同档订单实拍回填'
STATES = {
    'ledger': {'img': 'lg-m', 'title': '麦穗站 · 清仓后的账本（原生，复用）', 'on': {'nav:委托': 'orders', 'nav:交易': 'sold'},
               'refuse': {'hist': '历史流水见 staging-main353', 'brs': 'BR-002 结算单与本单无关', 'sp': '历史流水见 staging-main353'},
               'facts': [('当前余额', '3961 CR'), ('当前在船成本', '0 CR（清仓完毕，船舱空出）')], 'note': 'MAIN353 原生账本。点「委托」看下一单。'},
    'sold': {'img': 'mw-sold', 'title': '麦穗站 · 成交页（原生，复用）', 'on': {'nav:账本': 'ledger', 'nav:委托': 'orders'},
             'refuse': {'买入': '本样板不演示买入', '卖出': '持货 0 U', 'qty:−': '本样板不演示买入', 'qty:+': '本样板不演示买入'},
             'facts': [('实收', '352 CR'), ('余额', '3961 CR')], 'note': 'MAIN353 原生截图。'},
    'orders': {'img': 'nx-orders', 'fresh': True, 'title': '麦穗站 · 委托（本港委托）', 'primary': 'act:accept',
               'on': {'act:accept': 'accepted', 'nav:账本': 'ledger', 'nav:交易': 'sold'},
               'refuse': {'tab:local': '已在本港委托', 'tab:away': '异地机会（如温室循环泵补给，在启明 / 远望接货）：' + WAIT,
                          'order:meadow_return': '已选中', 'order:relief': '边境补给：' + WAIT, 'order:bulk': '工程物资：' + WAIT,
                          'order:medical': '医疗专送（冷藏）：' + WAIT, 'order:cold_bulk': '整批冷链（冷藏）：' + WAIT},
               'facts': [('去向', '启明港（合作社收成回运固定由麦穗发往启明）'), ('储运', '常温'), ('货量 / 航线风险 / 报酬 / 服务费 / 净收入上限', '待同档订单实拍'),
                         ('船舱', '清仓后 0 U 在船，空舱接单')],
               'note': '接单前要看的三件事都在右栏：去向、航线风险（有风险时下面多一行中弹或津贴说明）、报酬与净收入上限。列表顺序、默认选中项、等级标记以实拍为准。'},
    'accepted': {'kind': 'text', 'title': '已接单', 'cardTitle': '已接取委托 · 合作社收成回运 → 启明港', 'esc': 'ledger',
                 'cardLines': ['委托页转为「本趟委托」：显示「已接单」，下一步一键装货。', '报酬、服务费与净收入上限照接单时的报价（待同档订单实拍回填）。', 'Esc 回到账本；再点「委托」仍是这张已接单页'],
                 'note': '接单只提交一次；再进委托页仍是已接单状态（WayfarerWorkbench298.inl:533-546）。'},
}
LABELS = {'act:accept': '接取委托', 'nav:委托': '委托', 'nav:账本': '账本', 'nav:交易': '交易', 'tab:local': '本港委托', 'tab:away': '异地机会', 'order:meadow_return': '合作社收成回运',
          'order:relief': '边境补给', 'order:bulk': '工程物资', 'order:medical': '医疗专送', 'order:cold_bulk': '整批冷链', 'hist': '历史流水', 'brs': 'BR-002 结算单', 'sp': '售货损益',
          '买入': '买入', '卖出': '卖出', 'qty:−': '减少数量', 'qty:+': '增加数量'}
IMG = {'nx-orders': {t: 'player/nx-orders-%s.png' % t for t in ('720', '1080')}, 'lg-m': {t: '../staging-main353/player/lg-m-%s.png' % t for t in ('720', '1080')},
       'mw-sold': {t: '../staging-main353/player/mw-sold-%s.png' % t for t in ('720', '1080')}}
HOT = {t: {'nx-orders': B['hot'][t]['nx-orders'], 'lg-m': B353['hot'][t]['lg-m'], 'mw-sold': dict(B353['hot'][t]['mw-sold'], **{k: v for k, v in B353['hot'][t]['lg-m'].items() if k.startswith('nav:')})}
       for t in ('720', '1080')}
for sid, st in STATES.items():
    if st.get('img'):
        for a in list(st.get('on', {})) + list(st.get('refuse', {})):
            for t in ('720', '1080'): assert a in HOT[t][st['img']], (sid, a, t)
    for t_ in list(st.get('on', {}).values()) + [st.get('esc'), st.get('next')]: assert t_ is None or t_ in STATES, (sid, t_)
D = {'start': 'ledger', 'states': STATES, 'img': IMG, 'hot': HOT, 'labels': LABELS}
tpl = open(os.path.join(SRC, 'nx.template.html'), encoding='utf-8').read()
open(os.path.join(W, 'next-order.html'), 'w', encoding='utf-8').write(tpl.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'next-order-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('NX_HTML_OK states', len(STATES))
