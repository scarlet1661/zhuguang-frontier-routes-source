# ART-UI-11 MAIN345 (Claude): builds settle-next-sample.html and data/settle-next-states.json from data/ledger.json and data/next-order.json.
# Usage: python nx_html.py <游戏 root> <work dir> <template>
import sys, os, json
ROOT, W, TPL = sys.argv[1:4]
LG = json.load(open(os.path.join(W, 'data', 'ledger.json'), encoding='utf-8')); NX = json.load(open(os.path.join(W, 'data', 'next-order.json'), encoding='utf-8'))
IMG = {'rs-unload-start': {r: '../staging-main339r1/player/rs-unload-start-%s.png' % r for r in ('720', '1080')}}
IMG.update({k: {r: 'player/%s-%s.png' % (k, r) for r in ('720', '1080')} for k in ('lg-direct', 'lg-patched', 'lg-patched-open', 'nx-relief', 'nx-ore', 'nx-medical', 'nx-accepted')})
for v in IMG.values():
    for p in v.values(): assert os.path.exists(os.path.normpath(os.path.join(W, p))), p
sc = lambda r, b: [int(round(v * int(r) / 1080.0)) for v in b]
HOT = {}
for r in ('720', '1080'):
    H = HOT.setdefault(r, {})
    for k in ('lg-direct', 'lg-patched', 'lg-patched-open'): H[k] = {**LG['hot'][r][k], 'nav-orders': sc(r, [53, 229, 304, 275])}
    for k in ('nx-relief', 'nx-ore', 'nx-medical', 'nx-accepted'):
        h = NX['hot'][r][k]; H[k] = {kk: v for kk, v in h.items() if kk.startswith('row:')}; H[k]['load' if k == 'nx-accepted' else 'accept'] = h['act']
OFF = {o['id']: o for o in NX['offers']}; NAMES = {o['id']: o['name'] for o in NX['offers']}
DRAWN = {'relief': 'b-relief', 'mine_ore': 'b-ore', 'medical': 'b-medical'}
def rows_for(sel, accepted=False):
    on, refuse = {}, {}
    for o in NX['offers']:
        a = 'row:' + o['id']
        if accepted: refuse[a] = '请先完成当前委托。'
        elif o['id'] in DRAWN and o['id'] != sel: on[a] = DRAWN[o['id']]
        elif o['id'] != sel: refuse[a] = o['reason'] or '可接（%s，%d U，净收入上限 %d CR）；本例未画这一单的详情。' % ({3: 'Ⅲ', 2: 'Ⅱ', 1: 'Ⅰ'}[o['tier']], o['units'], o['net'])
    return on, refuse
ST = {}
for t, name in (('a', '带伤直达'), ('b', '经启明补件')):
    ST[t + '-unload'] = dict(img='rs-unload-start', next=t + '-exit', nextLine='卸货中保存并退出', title='卸货中（%s）' % name, note='「结算 +1617 CR · 卸货中」：两条路线的合同净收都实测为 1617（staging-main339r1 已交帧）。')
    ST[t + '-exit'] = dict(kind='text', cardTitle='卸货中退出，再进入', cardLines=(['交付确认时已入账，卸货动画中保存并退出。'] if t == 'a' else ['实测在卸完后退出；卸货中退出结果相同：交付确认时已入账。']) +
                           ['重进：已载入 · 石脊矿港 · 已停靠；货舱 0 / 24 U，BR-001 只结算一次。'], next=t + '-ledger', nextLine='打开 F2 账本', title='退出与重进（文字卡）', note='第二进程重读，两档均不可再领（Supply345 reopen）。')
ST['a-ledger'] = dict(img='lg-direct', fresh=True, on={'flow': 'a-flow', 'receipt': 'a-receipt', 'nav-orders': 'a-settled'}, title='账本：本趟净赚 1617 CR', note='期初 1010 → 期末 2627；没有购包与安装。')
ST['a-flow'] = dict(kind='text', cardTitle='本趟流水', cardLines=['BR-001 · 运输　+1617 CR'], esc='a-ledger', title='本趟流水（文字卡）', note='直达只有运输一行。')
ST['a-receipt'] = ST['b-receipt'] = None
for t in ('a', 'b'):
    ST[t + '-receipt'] = dict(kind='text', cardTitle='BR-001 结算单', cardLines=['报酬　1687 CR', '服务费　−70 CR'], esc=t + '-ledger', title='结算单（文字卡）', note='现装结算单展开内容（JustPaid 时不再列实收）。')
ST['a-settled'] = dict(kind='text', cardTitle='委托 · 已结算', cardLines=['青禾至石脊食品直运　已结算净收入 1617 CR', '主动作「查看新订单」。', '直达路线的下一单比较与「经启明补件」相同，只是详情里右推进写「受损 67%　上限 170 m/s」。'],
                       esc='a-ledger', title='委托（文字卡）', note='下一单的画面按经启明补件路线出。')
ST['b-ledger'] = dict(img='lg-patched', fresh=True, on={'flow': 'b-ledger-open', 'receipt': 'b-receipt', 'nav-orders': 'b-settled'}, title='账本：本趟净赚 1526 CR', note='期初 1010 → 期末 2536；购包与安装要展开「本趟流水」才看到。')
ST['b-ledger-open'] = dict(img='lg-patched-open', fresh=True, on={'flow': 'b-ledger', 'receipt': 'b-receipt', 'nav-orders': 'b-settled'}, title='本趟流水已展开',
                           note='运输 +1617、临修 +0（用掉 1 件，不收费）、购包 -91。')
ST['b-settled'] = dict(kind='text', cardTitle='委托 · 已结算', cardLines=['青禾至石脊食品直运　已结算净收入 1617 CR', '主动作「查看新订单」。'], next='b-relief', nextLine='查看新订单', esc='b-ledger',
                       title='委托（文字卡）', note='现装：已结算时委托页只有这一单和「查看新订单」。')
for key, sel, frame in (('b-relief', 'relief', 'nx-relief'), ('b-ore', 'mine_ore', 'nx-ore'), ('b-medical', 'medical', 'nx-medical')):
    on, refuse = rows_for(sel); q = OFF[sel]
    on['accept'] = 'b-accepted' if sel == 'mine_ore' else 'card-accept-other'
    ST[key] = dict(img=frame, fresh=True, sel=sel, on=on, refuse=refuse, primary='accept', title='%s（%s，净收入上限 %d CR）' % (q['name'], {3: 'Ⅲ', 2: 'Ⅱ'}[q['tier']], q['net']),
                   note={'relief': '查看新订单后默认选中（Fresh：边境补给，去向启明港）。', 'mine_ore': '石脊本地出货；Ⅱ，无中弹风险，只写已有伤情与限速。',
                         'medical': 'Ⅲ：可能再中弹；柜内无抢修包，石脊也不卖。'}[sel])
on, refuse = rows_for('mine_ore', True)
ST['b-accepted'] = dict(img='nx-accepted', fresh=True, sel='mine_ore', on={'load': 'card-load'}, refuse=refuse, primary='load', title='已接单：石脊矿料外运', note='详情写「已接单」，主动作「一键装货」（现装 act:load）。')
ST['card-accept-other'] = dict(kind='text', cardTitle='已接单', cardLines=['接单后的页面同「石脊矿料外运」：详情写「已接单」，主动作「一键装货」。', '本例只画矿料外运这一单的接单画面。'], esc='b-relief', title='接单（文字卡）', note='')
ST['card-load'] = dict(kind='text', cardTitle='一键装货', cardLines=['F3 装卸：12 U 矿料装入货位（现装 LoadFromOrders 与搬运动画）。', '装完后 F1 启航去启明港；右推进 83% · 临修，上限 175 m/s。'],
                       title='开始装货（文字卡）', note='本包到装货开始为止。')
for v in ST.values(): v.setdefault('kind', 'img')
m = LG['measured']['journey']
RECON = {'a': {'name': '带伤直达', 'opening': m['direct']['opening'], 'freight': m['direct']['freightNet'], 'kit': 0, 'install': '无', 'net': m['direct']['realized'], 'closing': m['direct']['credits']},
         'b': {'name': '经启明补件', 'opening': m['afterRepair']['opening'], 'freight': m['afterRepair']['freightNet'], 'kit': -m['afterRepair']['maintenance'], 'install': '0 CR（柜内件）',
               'net': m['afterRepair']['realized'], 'closing': m['afterRepair']['credits']}}
LABELS = {'flow': '展开 / 收起本趟流水', 'receipt': '展开结算单', 'nav-orders': '委托', 'accept': '接取委托', 'load': '一键装货', **{'row:' + k: v for k, v in NAMES.items()}}
LINES = {'flow': '本趟流水', 'receipt': '结算单', 'nav-orders': '打开委托', 'accept': '接取委托', 'load': '一键装货', **{'row:' + k: '选中 ' for k in NAMES}}
DATA = {'states': ST, 'img': IMG, 'hot': HOT, 'recon': RECON, 'labels': LABELS, 'lines': LINES, 'names': NAMES}
html = open(TPL, encoding='utf-8').read().replace('/*@DATA@*/{}', json.dumps(DATA, ensure_ascii=False))
open(os.path.join(W, 'settle-next-sample.html'), 'w', encoding='utf-8', newline='\n').write(html)
json.dump(DATA, open(os.path.join(W, 'data', 'settle-next-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('NX_HTML', len(html), 'states', len(ST))
