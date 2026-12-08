# ART-UI-11 MAIN347 (Claude): writes next-business-sample.html (clickable, 720p / 1080p) and data/next-business-states.json from
# qm_build.py output. Usage: python qm_html.py <source dir> <work dir>
import sys, os, json
SRC, W = sys.argv[1:3]
B = json.load(open(os.path.join(W, 'data', 'next-business.json'), encoding='utf-8'))
NOTE_BLANK = '金额未实测，留空。'
STATES = {
    'arrive': {'kind': 'text', 'title': '抵达启明港 · 卸货结算', 'cardTitle': '抵达启明港 · 卸货结算',
               'cardLines': ['BR-002 石脊矿料外运的 12 U 由搬运车卸给启明港客户，不进入自营货舱。', '卸货与结算画面沿用已交的卸货版式；本趟实收与余额未实测，下一屏账本对应行留空。',
                             '下一时刻 → 账本'], 'next': 'ledger', 'nextLine': '卸货完成 · 结算已保存', 'own': 0,
               'note': '卸货进度条与结算提示是现装画面（货位 1 8 U、货位 2 4 U 依次卸空）；这一步不改变玩家的选择，不另出帧。'},
    'ledger': {'img': 'qm-ledger', 'fresh': True, 'title': '账本 · 最近结算', 'own': 0,
               'on': {'nav:委托加工': 'factory-none', 'nav:委托': 'orders', 'nav:交易': 'trade-buy'},
               'refuse': {'disc:展开BR-002 结算单': '结算单金额未实测（字段表）', 'disc:展开历史流水': '新增一行 BR-002 · 运输 +____ CR（未实测）'},
               'next': 'factory-none', 'note': '现装账本版式。委托净收、已实现、期间净变动、当前余额' + NOTE_BLANK + '售货损益与维修支出本趟为 0（无售货、无维修）。'},
    'factory-none': {'img': 'qm-factory-none', 'fresh': True, 'title': '委托加工 · 自营矿料 0 U', 'own': 0,
                     'on': {'买入矿料': 'trade-buy', 'nav:账本': 'ledger', 'nav:委托': 'orders', 'nav:交易': 'trade-buy'}, 'refuse': {'确认加工': '需要自带 4 U 矿料。'},
                     'primary': '买入矿料',
                     'note': '提案：中栏只列能加工的自营矿料，并把刚交付的委托矿料标为「已交客户」；右栏把配方写成行，不能加工的原因直接放在「确认加工」旁，出口是「买入矿料」。现装需先点「查看加工价格」才出现同一句原因。'},
    'trade-buy': {'img': 'qm-trade-buy', 'fresh': True, 'title': '交易 · 买入矿料 4 U', 'own': 0,
                  'on': {'确认买入 4 U': 'bought', '取消报价': 'factory-none', 'nav:委托加工': 'factory-none', 'nav:账本': 'ledger', 'nav:委托': 'orders'},
                  'refuse': {'qty:−': '本样板只演示一单加工所需的 4 U', 'qty:+': '本样板只演示一单加工所需的 4 U'}, 'primary': '确认买入 4 U',
                  'note': '现装交易报价版式；从「买入矿料」进入时数量预置为加工所需 4 U（提案）。应付与交易后余额取启明港当时矿料报价，' + NOTE_BLANK + '交易后余舱 20 U（24 U 货舱，委托矿料已卸）。'},
    'bought': {'kind': 'text', 'title': '已成交', 'cardTitle': '已成交 · 自营矿料 4 U', 'cardLines': ['实付 ____ CR（启明港矿料价未实测）；持货 矿料 4 U，可送去委托加工。', '下一时刻 → 委托加工'],
               'next': 'factory-quote', 'own': 4, 'note': '成交回执是现装交易画面（已成交 · 实付）；金额未实测，不另出帧。'},
    'factory-quote': {'img': 'qm-factory-quote', 'fresh': True, 'title': '委托加工 · 自营矿料 4 U', 'own': 4,
                      'on': {'确认加工': 'started', 'nav:账本': 'ledger', 'nav:委托': 'orders', 'nav:交易': 'trade-buy'}, 'primary': '确认加工',
                      'note': '提案：自营矿料够 4 U 时直接给出加工费（现装常数 80 CR）和付款后余额，一键确认；付款后余额' + NOTE_BLANK},
    'started': {'kind': 'text', 'title': '加工中', 'cardTitle': '已下加工单', 'cardLines': ['自营矿料 4 U 已交加工厂；还需完成 2 段航程，回启明港领取工程配件 4 U。',
                                                                                      '付款 80 CR，余额 ____ CR（未实测）。下一笔生意：委托或交易。'], 'esc': 'factory-quote', 'own': 0,
                'note': '现装 ProcessingPanel 在下单后显示「加工中 · 还需完成 2 段航程」与「领取成品」（未到期时不可用）。'},
    'orders': {'kind': 'text', 'title': '委托（启明港）', 'cardTitle': '委托 · 启明港',
               'cardLines': ['默认「本港委托」，异地按接单港列出（MAIN347 现装分组）。', '启明港的本港报价未实测，本样板不出帧；Esc 返回。'],
               'note': '石脊的本港 / 异地分组已有 MAIN347 实拍（引用见字段表）。'},
}
LABELS = {'nav:委托加工': '委托加工', 'nav:委托': '委托', 'nav:交易': '交易', 'nav:账本': '账本', 'disc:展开BR-002 结算单': '展开BR-002 结算单', 'disc:展开历史流水': '展开历史流水',
          'qty:−': '减少数量', 'qty:+': '增加数量'}
IMG = {k: {t: 'player/%s-%s.png' % (k, t) for t in ('720', '1080')} for k in ('qm-ledger', 'qm-factory-none', 'qm-trade-buy', 'qm-factory-quote')}
HOT = {t: {k: B['hot'][t][k] for k in IMG} for t in ('720', '1080')}
for sid, st in STATES.items():
    if st.get('img'):
        for a in list(st.get('on', {})) + list(st.get('refuse', {})):
            for t in ('720', '1080'): assert a in HOT[t][st['img']], (sid, a, t)
D = {'start': 'arrive', 'states': STATES, 'img': IMG, 'hot': HOT, 'labels': LABELS}
tpl = open(os.path.join(SRC, 'qm.template.html'), encoding='utf-8').read()
open(os.path.join(W, 'next-business-sample.html'), 'w', encoding='utf-8').write(tpl.replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump(D, open(os.path.join(W, 'data', 'next-business-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('QM_HTML_OK states', len(STATES))
