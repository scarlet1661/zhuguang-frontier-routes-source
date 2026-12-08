# ART-UI-11 MAIN357 r2 (Claude): the merged chain on the originals, one state machine, three entries:
#   next-order.html (麦穗 ledger -> 委托 -> 接单 -> 装货 -> 启航 -> 启明港 -> 交付并卸货 -> 归位 -> 查看新订单 (E357-01: straight to 委托) -> 交易 ->
#   买入 -> 装货 -> 比较港口 -> F1 -> 启航 or 航线与船务 -> 麦穗站 -> 启航), haven-next.html (from 启明港 arrival), trade-trip.html (from 交易).
# F2 with the unrepaired ship still opens 船坞 (E357-01 keeps it). Each commit happens once; refusals with a frame show the native toast.
# Usage: python mg_html.py <source dir> <work dir> <ART-UI-11 dir>
import sys, os, json
SRC, W, K = sys.argv[1:4]
B = json.load(open(os.path.join(W, 'data', 'merge.json'), encoding='utf-8'))
RL = json.load(open(os.path.join(W, 'data', 'relay-next.json'), encoding='utf-8'))                     # Sale358 originals + 远望站 frames (rl_build.py)
for t_ in ('720', '1080'): B['hot'][t_].update(RL['hot'][t_])
B['images'].update(RL['images'])
L1 =json.load(open(os.path.join(K, 'staging-main356r1', 'data', 'next-order-states.json'), encoding='utf-8'))['labels']
TIERS = ('720', '1080')
def NAVR(img, allowed, text='本段不走这一页'):
    return {k: text for k in B['hot']['1080'][img] if k.startswith('nav:') and k not in allowed}
S = {}
def st(sid, img, title, note, **kw):
    d = {'img': img, 'title': title, 'note': note, 'native': not img.startswith('d-')}; d.update(kw); S[sid] = d
# ---------------------------------------------------------------- 麦穗：清仓后接下一单（MAIN354-355 chain on the Orders357 originals）
st('ledger', 'lg-m', '麦穗站 · 账本（首趟工业运输）', '麦穗清仓后的账本。', on={'nav:委托': 'orders-a'},
   refuse=dict(NAVR('lg-m', ('nav:委托',)), hist='本段不展开', brs='本段不展开', sp='本段不展开'))
ORDREF = {k: '本段比较这两单' for k in B['hot']['1080']['nx-orders-a'] if k.startswith('order:') and k not in ('order:meadow_return', 'order:relief')}
st('orders-a', 'nx-orders-a', '麦穗站 · 委托 · 合作社收成回运', '默认选中第一单。', primary='act:accept', redirect={'accA': 'taken-a', 'accB': 'taken-b'},
   on={'act:accept': 'taken-a', 'order:relief': 'orders-b', 'nav:账本': 'ledger'},
   refuse=dict(ORDREF, **NAVR('nx-orders-a', ('nav:账本', 'nav:委托')), **{k: '本段只看本港委托' for k in ('tab:local', 'tab:away') if k in B['hot']['1080']['nx-orders-a']}, **{'order:meadow_return': '已选中'}))
st('orders-b', 'nx-orders-b', '麦穗站 · 委托 · 边境补给', '对照另一单。', primary='act:accept', redirect={'accA': 'taken-a', 'accB': 'taken-b'},
   on={'act:accept': 'taken-b', 'order:meadow_return': 'orders-a', 'nav:账本': 'ledger'},
   refuse=dict(ORDREF, **NAVR('nx-orders-b', ('nav:账本', 'nav:委托')), **{k: '本段只看本港委托' for k in ('tab:local', 'tab:away') if k in B['hot']['1080']['nx-orders-b']}, **{'order:relief': '已选中'}))
for c, img, nxt, units in (('a', 'nx-taken', 'loading-a', 8), ('b', 'r-nx-taken', 'loading-b', 12)):
    st('taken-' + c, img, '麦穗站 · 本趟委托 · 已接单', '接取只提交一次。', primary='act:load', sets=['acc' + c.upper()], implies=['acc' + c.upper()], redirect={'load' + c.upper(): nxt},
       on={'act:load': nxt}, refuse=NAVR(img, ()))
for c, plain, why, ready, dep, units in (('a', 'd-nx-loading', 'nx-loading-why', 'nx-ready', 'nx-departed', 8), ('b', 'd-r-nx-loading', 'r-nx-loading-why', 'r-nx-ready', 'r-nx-departed', 12)):
    C = c.upper(); T = '还要装 %d U。' % units
    st('loading-' + c, plain, '麦穗站 · 装货中', '「下一时刻」= 装完。', sets=['load' + C], implies=['acc' + C, 'load' + C], why={'act:depart': ['loading-%s-why' % c, T]}, next='ready-' + c,
       redirect={'dep' + C: 'departed-' + c})
    st('loading-%s-why' % c, why, '麦穗站 · 装货中（按 C 的原因）', '只显示当前原因。', implies=['acc' + C, 'load' + C], why={'act:depart': ['loading-%s-why' % c, T]}, expire='loading-' + c,
       next='ready-' + c, redirect={'dep' + C: 'departed-' + c})
    st('ready-' + c, ready, '麦穗站 · 已归位', '启航只一次。', primary='act:depart', implies=['acc' + C, 'load' + C], on={'act:depart': 'departed-' + c}, redirect={'dep' + C: 'departed-' + c})
    st('departed-' + c, dep, '已启航', '下一时刻：抵达启明港。' if c == 'a' else '这一单到此为止。', sets=['dep' + C], implies=['acc' + C, 'load' + C, 'dep' + C],
       **({'next': 'hv-arrive', 'nextLine': '抵达启明港'} if c == 'a' else {}))
# ---------------------------------------------------------------- 启明港：交付 → 卸货 → 归位 → 新订单 / 账本 / 船坞
st('hv-arrive', 'hv-arrive', '启明港 · 已停靠', '交付并卸货只提交一次。', primary='act:deliver', on={'act:deliver': 'hv-unloading'}, redirect={'delivered': 'hv-unloaded'})
for sid, img, why, nxt, T, title in (('hv-unloading', 'd-hv-unloading', 'hv-unloading-why', 'hv-in-transit', '还要卸 8 U。', '卸货开始'),
                                    ('hv-in-transit', 'd-hv-in-transit', 'hv-in-transit', 'hv-returning', '还要卸 8 U。', '载货入库'),
                                    ('hv-returning', 'd-hv-returning', 'hv-returning-why', 'hv-unloaded', '搬运车归位后可启航。', '搬运车归位中')):
    st(sid, img, '启明港 · ' + title, '「下一时刻」推进卸货。', sets=['delivered'], implies=['delivered'], why={'act:depart': [sid + '-why', T]}, next=nxt)
    st(sid + '-why', why, '启明港 · %s（按 C 的原因）' % title, '只显示当前原因。', implies=['delivered'], why={'act:depart': [sid + '-why', T]}, expire=sid, next=nxt)
st('hv-unloaded', 'hv-unloaded', '启明港 · 已归位', '查看新订单直达委托（E357-01）；F2 带伤先到船坞。', primary='act:next', implies=['delivered'],
   on={'act:next': 'hv-orders', 'tab:F2': 'hv-yard'}, refuse={'act:depart': '本段先看新订单'})
st('hv-work', 'hv-work-before-next', '启明港 · 作业 · 已归位', '回到作业页：查看新订单仍直达委托。', primary='act:next', implies=['delivered'],
   on={'act:next': 'hv-orders', 'tab:F2': 'hv-yard'}, refuse={'act:depart': '本段先看新订单'})
YNAV = {'nav:账本': 'hv-ledger', 'nav:委托': 'hv-settled', 'nav:交易': 'hv-trade'}
st('hv-yard', 'hv-f2-yard', '启明港 · 船坞（F2 带伤默认）', '普通 F2 仍先到船坞。', implies=['delivered'], on=dict(YNAV, **{'tab:F3': 'hv-work'}),
   refuse=dict(NAVR('hv-f2-yard', tuple(YNAV) + ('nav:船坞',)), **{'nav:船坞': '已在船坞', 'yard:quote': '船坞报价不在本段'}))
for sid, img, other in (('hv-ledger', 'hv-ledger', 'hv-history'), ('hv-history', 'hv-history', 'hv-ledger')):
    st(sid, img, '启明港 · 账本 · 最近结算' + ('（历史流水）' if sid == 'hv-history' else ''), '910 / −402 / 0 / 508；余额 4871。', implies=['delivered'],
       on={'hist': other, 'tab:F3': 'hv-work', 'nav:委托': 'hv-settled', 'nav:船坞': 'hv-yard', 'nav:交易': 'hv-trade'},
       refuse=dict(NAVR(img, ('nav:委托', 'nav:船坞', 'nav:交易', 'nav:账本')), **{'nav:账本': '已在账本', 'sp': '售货损益见历史流水', 'brs': '本段不展开结算单'}))
S['hv-settled'] = {'kind': 'text', 'title': '启明港 · 委托 · 本趟委托（已结算）', 'cardTitle': '本趟委托 · BR-003 已结算', 'implies': ['delivered'],
                   'cardLines': ['从账本或船坞点「委托 2」，先看到刚结算的这一单。', '这一状态没有原图。'], 'cardActions': [['查看新订单', 'hv-orders']], 'note': '文字卡。'}
OREF = {k: '本段按列表比较货量与报酬上限' for k in B['hot']['1080']['hv-next-orders'] if k.startswith('order:') and k != 'order:precision'}
st('hv-orders', 'hv-next-orders', '启明港 · 委托 · 本港八单', '列表直接给出货量与报酬上限；默认精密仪器转运。', primary='act:accept', sets=['nexted'], implies=['delivered', 'nexted'],
   on={'act:accept': 'hv-taken', 'nav:交易': 'hv-trade'}, refuse=dict(OREF, **NAVR('hv-next-orders', ('nav:交易',)), **{'order:precision': '已选中'},
   **{k: '本段只看本港委托' for k in ('tab:local', 'tab:away') if k in B['hot']['1080']['hv-next-orders']}))
S['hv-taken'] = {'kind': 'text', 'title': '启明港 · 本趟委托 · 精密仪器转运', 'cardTitle': '已接单 · 精密仪器转运 → 远望站', 'implies': ['delivered', 'nexted'],
                 'cardLines': ['接单后的本趟委托页还没有原图。', '一键装货沿用已验流程。'], 'note': '文字卡。'}
# ---------------------------------------------------------------- 启明港：自营交易 → 装货 → 比较港口 → 启航
BREF = {'qty:-': '装货中数量不可调', 'qty:+': '装货中数量不可调'}
st('hv-trade', 'hv-trade', '启明港 · 交易 · 工程配件', '持货 0 U，余额 4871。', primary='trade:buy', on={'trade:buy': 'hv-trade-buy', 'nav:委托': 'hv-orders'}, redirect={'bought': 'tr-bought'},
   refuse=dict(NAVR('hv-trade', ('nav:委托',)), **{'trade:sell': '持货 0 U，没有可卖的', 'qty:-': '本段按 8 U', 'qty:+': '本段按 8 U'},
               **{k: '本段只买工程配件' for k in B['hot']['1080']['hv-trade'] if k.startswith('good:') and k != 'good:0'}, **{'good:0': '已选中'}))
st('hv-trade-buy', 'hv-trade-buy', '启明港 · 买入报价 · 8 U', '应付 597，交易后余额 4274，余舱 16 U，预计收益 72（对远望站的直达估价）。', primary='trade:confirm', esc='hv-trade',
   on={'trade:confirm': 'tr-bought', 'trade:cancel': 'hv-trade'}, redirect={'bought': 'tr-bought'},
   refuse=dict(NAVR('hv-trade-buy', ()), **{'qty:-': '本段按 8 U', 'qty:+': '本段按 8 U'}, **{k: '本段只买工程配件' for k in B['hot']['1080']['hv-trade-buy'] if k.startswith('good:')}))
TOAST = '装卸进行中，请等待搬运完成。'
for sid, img, disc, why, extra in (('tr-bought', 'hv-trade-done', 'tr-compare', 'tr-bought-why', {}), ('tr-bought-why', 'd-hv-trade-done-why', 'tr-compare', 'tr-bought-why', {'expire': 'tr-bought'}),
                                  ('tr-compare', 'd-tr-compare', 'tr-bought', 'tr-compare-why', {}), ('tr-compare-why', 'tr-compare', 'tr-bought', 'tr-compare-why', {'expire': 'tr-compare'})):
    st(sid, img, '启明港 · 已成交 · 装货中' + ('（比较港口）' if 'compare' in sid else '') + ('（原因）' if 'why' in sid else ''), '实付 597，余额 4274；比较港口：启明港 467 / −130，远望站 约 669 / 约 +72，麦穗站 约 894 / 约 +297。',
       primary='trade:buy', sets=['bought'], implies=['bought'], on={'trade:disc': disc, 'tab:F1': 'tr-helm-wait', 'tab:F3': 'parts-loading'},
       why={'trade:buy': [why, TOAST], 'trade:sell': [why, TOAST]}, refuse=dict(BREF, **NAVR(img, ()), **{k: '本段只看工程配件' for k in B['hot']['1080'][img] if k.startswith('good:')}), **extra)
st('parts-loading', 'hv-parts-loading', '启明港 · 作业 · 装货中（货位 4）', '自营 8 U 装进货位 4；「下一时刻」= 装完。', implies=['bought'], next='parts-ready', on={'tab:F1': 'tr-helm-wait'},
   refuse={'act:depart': '还要装 8 U。'})
st('parts-ready', 'hv-parts-ready', '启明港 · 作业 · 已归位', '启航只一次（默认去远望站）。', primary='act:depart', implies=['bought', 'loaded'], on={'act:depart': 'departed-relay', 'tab:F1': 'tr-helm'},
   redirect={'gone': 'departed-relay', 'goneM': 'departed-meadow'})
st('tr-helm-wait', 'tr-helm-wait', '启明港 · 航行 · 待启航', '货舱 0 / 24 U；「下一时刻」= 装完。', implies=['bought'], why={'act:depart': ['tr-helm-wait-why', '还要装 8 U。']}, next='tr-helm', nextLine='装货完成',
   on={'tab:F3': 'parts-loading'}, refuse={'services': '装卸中不能改航线', 'tab:F2': '本船带伤：F2 先到船坞，本段不回靠港页'})
st('tr-helm-wait-why', 'tr-helm-wait-why', '启明港 · 航行 · 待启航（原因）', '只显示当前原因。', implies=['bought'], why={'act:depart': ['tr-helm-wait-why', '还要装 8 U。']}, expire='tr-helm-wait',
   next='tr-helm', on={'tab:F3': 'parts-loading'}, refuse={'services': '装卸中不能改航线', 'tab:F2': '本船带伤：F2 先到船坞，本段不回靠港页'})
st('tr-helm', 'tr-helm', '启明港 · 航行 · 启航到远望站', '直接启航即去远望站；改港走航线与船务。', primary='act:depart', implies=['bought', 'loaded'],
   on={'act:depart': 'departed-relay', 'services': 'tr-route', 'tab:F3': 'parts-ready'}, refuse={'tab:F2': '本船带伤：F2 先到船坞，本段不回靠港页'},
   redirect={'gone': 'departed-relay', 'goneM': 'departed-meadow'})
st('tr-route', 'tr-route', '航线与船务 · 航行', '远望站 量子 34 秒，麦穗站 28 秒，青禾 28 秒，石脊 40 秒（本带伤档的菜单秒数）。', esc='tr-helm', implies=['bought', 'loaded'],
   on={'port:meadow': 'tr-helm-meadow', 'port:relay': 'tr-helm', 'act:depart': 'departed-relay'},
   refuse={'port:haven': '当前停靠', 'port:agri_surface': '青禾不收配件，本段不去', 'port:mine_surface': '石脊不收配件，本段不去', 'route:info': '本段不展开', 'svc:risk': '本段不展开',
           'act:stop': '停靠中不可用', 'act:leave': '本段不离座', **{k: '本段只看航行' for k in ('svc:orders', 'svc:market', 'svc:upgrades', 'svc:crew', 'svc:ledger')}},
   redirect={'gone': 'departed-relay', 'goneM': 'departed-meadow'})
st('tr-helm-meadow', 'tr-helm-meadow', '启明港 · 航行 · 启航到麦穗站', '目的地已改为麦穗站。', primary='act:depart', implies=['bought', 'loaded'],
   on={'act:depart': 'departed-meadow', 'services': 'tr-route'}, refuse={'tab:F2': '本船带伤：F2 先到船坞，本段不回靠港页'}, redirect={'gone': 'departed-relay', 'goneM': 'departed-meadow'})
st('departed-relay', 'tr-departed', '已启航 · 前往远望站', '流程终点。', sets=['gone'], implies=['bought', 'loaded', 'gone'])
st('departed-meadow', 'tr-route-departed', '已启航 · 前往麦穗站', '流程终点。', sets=['goneM'], implies=['bought', 'loaded', 'goneM'])
# ---------------------------------------------------------------- 远望站：自营配件出售（E358-02 on the Sale358 originals）
# whole branch = sw-* (8 U at once), split branch = ss-* (4 U, then the other 4 U). After each sale the receipt first shows the cart busy
# (买入 / 卖出 both explain: 装卸进行中) and, once the cart is home, the returned receipt (sold out: 买入 primary, 卖出 disabled; 4 U left:
# 卖出 primary). F3 shows the unloading from 货位 4 and the cart returning; F3 已归位 at 远望站 has no original (text card).
SELL = {'trade:confirm': '确认卖出'}
GOODS = lambda img: {k: ('已选中' if k == 'good:0' else '本段只卖工程配件') for k in B['hot']['1080'][img] if k.startswith('good:')}
BUSY = '装卸进行中，请等待搬运完成。'
def busy(sid, img, why_img, title, note, nxt, f3, flag, implies):
    st(sid, img, title, note, sets=[flag], implies=implies, next=nxt, nextLine='卸货完成，搬运车归位', on={'tab:F3': f3},
       why={'trade:buy': [sid + '-why', BUSY], 'trade:sell': [sid + '-why', BUSY]},
       refuse=dict(NAVR(img, ()), **GOODS(img), **{'qty:-': '装卸中数量不可调', 'qty:+': '装卸中数量不可调'},
                   **({'trade:disc': '本段保持展开'} if 'trade:disc' in B['hot']['1080'][img] else {})))
    st(sid + '-why', why_img, title + '（原因）', '只显示当前原因。', implies=implies, next=nxt, nextLine='卸货完成，搬运车归位', expire=sid, on={'tab:F3': f3},
       why={'trade:buy': [sid + '-why', BUSY], 'trade:sell': [sid + '-why', BUSY]}, refuse=dict(S[sid]['refuse']))
st('sv-arrive', 'sw-arrive', '远望站 · 交易 · 持货 8 U', '持货 8 U，成本 597；比较港口：启明港 约 467 / 约 −130，远望站 669 / +72，麦穗站 约 894 / 约 +297。',
   primary='trade:sell', on={'trade:sell': 'sv-quote-all'}, redirect={'soldAll8': 's8-idle', 'soldAll': 'p-all', 'soldPart': 'p-idle'},
   refuse=dict(NAVR('sw-arrive', ()), **GOODS('sw-arrive'), **{'trade:buy': '本段先卖配件', 'qty:-': '先按卖出看报价，再在报价里调数量', 'qty:+': '先按卖出看报价，再在报价里调数量',
               'trade:disc': '本段保持展开'}))
st('sv-quote-all', 'sw-quote-all', '远望站 · 卖出报价 · 8 U（清仓）', '应收 669，本批成本 597，预计收益 72；比较港口只列另两港。', primary='trade:confirm', esc='sv-arrive', labels=SELL,
   on={'trade:confirm': 's8-sold', 'trade:cancel': 'sv-arrive', 'qty:-': 'sv-quote-part'}, redirect={'soldAll8': 's8-idle', 'soldAll': 'p-all', 'soldPart': 'p-idle'},
   refuse=dict(NAVR('sw-quote-all', ()), **GOODS('sw-quote-all'), **{'qty:+': '已是全部持货 8 U', 'trade:disc': '本段保持展开'}))
st('sv-quote-part', 'ss-quote-part', '远望站 · 卖出报价 · 4 U（部分）', '应收 348，分摊成本 298 = floor(597 × 4 / 8)，剩余持货成本 299，预计收益 50。本段「−」直接到 4 U。',
   primary='trade:confirm', esc='sv-arrive', labels=SELL, on={'trade:confirm': 'p-sold', 'trade:cancel': 'sv-arrive', 'qty:+': 'sv-quote-all'},
   redirect={'soldAll8': 's8-idle', 'soldAll': 'p-all', 'soldPart': 'p-idle'},
   refuse=dict(NAVR('ss-quote-part', ()), **GOODS('ss-quote-part'), **{'qty:-': '本段按 4 U', 'trade:disc': '本段保持展开'}))
W8 = ['soldAll8']
busy('s8-sold', 'd-sw-sold', 'sw-sold-first', '远望站 · 已成交 8 U · 卸货中', '实收 669，余额 4943；搬运车卸货时买入、卖出都只给原因。', 's8-idle', 's8-unloading', 'soldAll8', W8)
for sid, img, why, nxt, T, title in (('s8-unloading', 'd-sw-unloading', 'sw-unloading-first', 's8-returning', '还要卸 8 U。', '卸货中（货位 4）'),
                                    ('s8-returning', 'sw-returning-first', 'd-sw-returning-why', 's8-done', '搬运车归位后可启航。', '搬运车归位中')):
    st(sid, img, '远望站 · 作业 · ' + title, '「下一时刻」推进卸货。', implies=W8, why={'act:depart': [sid + '-why', T]}, next=nxt, on={'tab:F2': 's8-sold'})
    st(sid + '-why', why, '远望站 · 作业 · %s（按 C 的原因）' % title, '只显示当前原因。', implies=W8, why={'act:depart': [sid + '-why', T]}, expire=sid, next=nxt, on={'tab:F2': 's8-sold'})
S['s8-done'] = {'kind': 'text', 'title': '远望站 · 作业 · 已归位', 'cardTitle': '搬运车已归位', 'implies': W8,
                'cardLines': ['收货区 8 U，货舱 0 / 24 U；启航 C 可用。', '远望站作业页的已归位画面没有原图。'], 'cardActions': [['回靠港 F2', 's8-idle']], 'note': '文字卡。'}
IDLE = {'trade:buy': '本段去委托 2 比较下一单', 'trade:sell': '持货 0 U，没有可卖的', 'qty:-': '持货 0 U', 'qty:+': '持货 0 U'}
st('s8-idle', 'sw-idle-first', '远望站 · 已成交 8 U · 已归位', '归位后买入恢复为主按钮，卖出停用；下一步：委托 2。', implies=W8, redirect={'soldAll': 'p-all'},
   on={'nav:委托': 'rl-orders', 'nav:账本': 's8-ledger', 'tab:F3': 's8-done'}, refuse=dict(NAVR('sw-idle-first', ('nav:委托', 'nav:账本')), **GOODS('sw-idle-first'), **IDLE))
LREF = {'ledger:bill': 'BR-003 结算单见 MAIN356', 'ledger:profit': '售货损益的流水在右侧历史流水', 'nav:账本': '已在账本'}
for pre, imp, idle, led in (('s8', W8, 's8-idle', 'sw'), ('p', ['soldPart', 'soldAll'], 'p-all', 'ss')):
    for sid, img, other in (('%s-ledger' % pre, '%s-ledger' % led, '%s-history' % pre), ('%s-history' % pre, '%s-history' % led, '%s-ledger' % pre)):
        st(sid, img, '远望站 · 本期账本' + ('（历史流水）' if 'history' in sid else ''), '委托净收 0，售货损益 72，维修 0，已实现 72；期间净变动 72，余额 4943，在船成本 0（E358-01）。',
           implies=imp, redirect={'soldAll': 'p-ledger'} if pre == 's8' and 'ledger' in sid else {},
           on={'ledger:hist': other, 'nav:交易': idle, 'nav:委托': 'rl-orders'}, refuse=dict(NAVR(img, ('nav:交易', 'nav:委托', 'nav:账本')), **LREF))
WP = ['soldPart']
busy('p-sold', 'd-ss-sold', 'ss-sold-first', '远望站 · 已成交 4 U · 卸货中', '实收 348，余额 4622，剩余持货成本 299。', 'p-idle', 'p-unloading', 'soldPart', WP)
st('p-unloading', 'd-ss-unloading', '远望站 · 作业 · 卸货中（4 U）', '「下一时刻」推进卸货。', implies=WP, why={'act:depart': ['p-unloading-why', '还要卸 4 U。']}, next='p-returning', on={'tab:F2': 'p-sold'})
st('p-unloading-why', 'ss-unloading-first', '远望站 · 作业 · 卸货中（按 C 的原因）', '只显示当前原因。', implies=WP, why={'act:depart': ['p-unloading-why', '还要卸 4 U。']},
   expire='p-unloading', next='p-returning', on={'tab:F2': 'p-sold'})
st('p-returning', 'ss-returning-first', '远望站 · 作业 · 搬运车归位中（4 U）', '回到靠港页，「下一时刻」= 归位。', implies=WP, on={'tab:F2': 'p-sold'}, refuse={'act:depart': '搬运车归位后可启航。'})
st('p-idle', 'ss-idle-first', '远望站 · 已成交 4 U · 已归位', '剩 4 U；卖出恢复为主按钮。', primary='trade:sell', implies=WP, redirect={'soldAll': 'p-all'}, on={'trade:sell': 'p-quote-rest'},
   refuse=dict(NAVR('ss-idle-first', ()), **GOODS('ss-idle-first'), **{'trade:buy': '本段卖剩下的 4 U', 'qty:-': '本段卖剩下的 4 U', 'qty:+': '本段卖剩下的 4 U', 'trade:disc': '本段保持收起',
               'tab:F3': '作业页已归位画面没有原图'}))
st('p-quote-rest', 'ss-quote-rest', '远望站 · 卖出报价 · 剩下 4 U', '应收 321，本批成本 299，预计收益 22。', primary='trade:confirm', esc='p-idle', labels=SELL, implies=WP,
   redirect={'soldAll': 'p-all'}, on={'trade:confirm': 'p-rest-sold', 'trade:cancel': 'p-idle'},
   refuse=dict(NAVR('ss-quote-rest', ()), **GOODS('ss-quote-rest'), **{'qty:-': '本段按剩下的 4 U', 'qty:+': '已是全部持货 4 U', 'trade:disc': '本段保持收起'}))
WA = ['soldPart', 'soldAll']
busy('p-rest-sold', 'd-ss-rest', 'ss-sold-rest', '远望站 · 已成交剩下 4 U · 卸货中', '实收 321，余额 4943；两笔共 669，与一次清仓相同。', 'p-all', 'p-rest-returning', 'soldAll', WA)
st('p-rest-returning', 'ss-returning-rest', '远望站 · 作业 · 搬运车归位中（剩下 4 U）', '回到靠港页，「下一时刻」= 归位。', implies=WA, on={'tab:F2': 'p-rest-sold'}, refuse={'act:depart': '搬运车归位后可启航。'})
st('p-all', 'ss-sold-all', '远望站 · 已成交剩下 4 U · 已归位', '售罄归位：买入为主，卖出停用；下一步：委托 2。', implies=WA, on={'nav:委托': 'rl-orders', 'nav:账本': 'p-ledger'},
   refuse=dict(NAVR('ss-sold-all', ('nav:委托', 'nav:账本')), **GOODS('ss-sold-all'), **IDLE, **{'tab:F3': '作业页已归位画面没有原图'}))
# ---------------------------------------------------------------- 远望站：比较下一份委托 → 接单 → 装货 → 启航
OTHER = '本段接边境补给；其他委托的详情页没有原图'
st('rl-orders', 'rl-orders', '远望站 · 委托 · 本港五单', '默认选中边境补给；去向、货量与储运按代码，报酬、净收入上限与航线风险等级留空。', primary='act:accept',
   redirect={'accR': 'rl-taken'}, on={'act:accept': 'rl-taken', 'nav:交易': 's8-idle', 'nav:账本': 's8-ledger'},
   refuse=dict(NAVR('rl-orders', ('nav:交易', 'nav:账本', 'nav:委托')), **{'nav:委托': '已在委托', 'order:relief': '已选中', 'tab:local': '已在本港委托', 'tab:away': '本段只看本港委托'},
               **{k: OTHER for k in ('order:bulk', 'order:medical', 'order:cold_bulk', 'order:greenhouse')}))
st('rl-taken', 'rl-taken', '远望站 · 本趟委托 · 边境补给 · 已接单', '接取只提交一次；一键装货。', primary='act:load', sets=['accR'], implies=['accR'], redirect={'loadR': 'rl-loading'},
   on={'act:load': 'rl-loading'}, refuse=NAVR('rl-taken', (), '本段先装货'))
st('rl-loading', 'd-r-nx-loading', '远望站 · 作业 · 装货中（12 U）', '货位 1 / 2 装 8 + 4 U；「下一时刻」= 装完。', sets=['loadR'], implies=['accR', 'loadR'],
   why={'act:depart': ['rl-loading-why', '还要装 12 U。']}, next='rl-ready', redirect={'depR': 'rl-departed'})
st('rl-loading-why', 'r-nx-loading-why', '远望站 · 作业 · 装货中（按 C 的原因）', '只显示当前原因。', implies=['accR', 'loadR'], why={'act:depart': ['rl-loading-why', '还要装 12 U。']},
   expire='rl-loading', next='rl-ready', redirect={'depR': 'rl-departed'})
st('rl-ready', 'r-nx-ready', '远望站 · 作业 · 已归位', '启航只一次（去启明港）。', primary='act:depart', implies=['accR', 'loadR'], on={'act:depart': 'rl-departed'}, redirect={'depR': 'rl-departed'})
S['rl-departed'] = {'kind': 'text', 'title': '已启航 · 边境补给 → 启明港', 'cardTitle': '已启航 · 边境补给 12 U → 启明港', 'sets': ['depR'], 'implies': ['accR', 'loadR', 'depR'],
                    'cardLines': ['从远望站出发的航行画面没有原图。', '流程终点。'], 'note': '文字卡。'}
LABELS = dict(L1, **{'trade:disc': '比较港口', 'act:depart': '启航', 'services': '航线与船务', 'tab:F1': '航行 F1', 'tab:F2': '靠港 F2', 'tab:F3': '作业 F3', 'trade:buy': '买入',
                     'trade:sell': '卖出', 'trade:confirm': '确认买入', 'trade:cancel': '取消报价', 'qty:-': '减少数量', 'qty:+': '增加数量', 'yard:quote': '查看报价', 'hist': '历史流水',
                     'port:haven': '启明港', 'port:relay': '远望站', 'port:meadow': '麦穗站', 'port:agri_surface': '青禾地表港', 'port:mine_surface': '石脊矿港', 'route:info': '航程说明',
                     'svc:risk': '冷链风险', 'act:stop': '制动', 'act:leave': '离座', 'svc:orders': '委托', 'svc:market': '贸易', 'svc:upgrades': '升级', 'svc:crew': '船员', 'svc:ledger': '账本',
                     'ledger:bill': 'BR-003 结算单', 'ledger:hist': '历史流水', 'ledger:profit': '售货损益', 'good:0': '工程配件', 'good:1': '净水', 'good:2': '食品', 'good:3': '药品',
                     'good:4': '矿料', 'order:relief': '边境补给', 'order:bulk': '工程物资', 'order:medical': '医疗专送', 'order:cold_bulk': '整批冷链', 'order:greenhouse': '温室循环泵补给',
                     'act:accept': '接取委托', 'act:load': '一键装货'})
IMG = {}
for sid, s_ in S.items():
    if s_.get('img'): IMG[s_['img']] = {t: 'player/%s-%s.png' % (s_['img'], t) for t in TIERS}
HOT = {t: {k: B['hot'][t][k] for k in IMG} for t in TIERS}
for sid, s_ in S.items():
    if s_.get('img'):
        for a in list(s_.get('on', {})) + list(s_.get('refuse', {})) + list(s_.get('why', {})):
            for t in TIERS: assert a in HOT[t][s_['img']], (sid, a, t)
        if s_.get('primary'): assert s_['primary'] in s_.get('on', {}) or s_['primary'] in s_.get('why', {}), sid
    tg = list(s_.get('on', {}).values()) + [s_.get('esc'), s_.get('next'), s_.get('expire')] + [w[0] for w in s_.get('why', {}).values()]
    tg += [a[1] for a in s_.get('cardActions', [])] + list(s_.get('redirect', {}).values())
    for t_ in tg: assert t_ is None or t_ in S, (sid, t_)
# every listed original is used by some state, except hv-save-failed (no state here asks for a failed delivery), the relief run's own
# copy of the 边境补给 list page (r-nx-orders-b: the meadow_return run's nx-orders-b is the same page and state) and the split branch's
# arrival / 8 U quote (ss-arrive, ss-quote-all: the same pages as the whole branch's, which the sample shows once)
used = {s_['img'] for s_ in S.values() if s_.get('img')}; unused = sorted({k.rsplit('-', 1)[0] for k in B['images'] if 'native' in B['images'][k]} - used)
assert unused == ['hv-save-failed', 'r-nx-orders-b', 'ss-arrive', 'ss-quote-all'], unused
tpl = open(os.path.join(SRC, 'mg.template.html'), encoding='utf-8').read()
ENTRIES = (('next-order.html', 'ledger', '麦穗续单到启明港自营交易（原图合并版）'), ('haven-next.html', 'hv-arrive', '启明港交付到下一趟（原图合并版）'),
           ('trade-trip.html', 'hv-trade', '启明港自营采购到启航（原图合并版）'), ('sale-trip.html', 'sv-arrive', '远望站出售与本期账本（原图合并版）'),
           ('relay-next.html', 's8-sold', '远望站清仓归位到接单装货'))
for name, start, title in ENTRIES:
    D = {'start': start, 'states': S, 'img': IMG, 'hot': HOT, 'labels': LABELS}
    open(os.path.join(W, name), 'w', encoding='utf-8').write(tpl.replace('/*@TITLE@*/', title).replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
json.dump({'states': S, 'img': IMG, 'hot': HOT, 'labels': LABELS, 'starts': {n: s_ for n, s_, _ in ENTRIES}},
          open(os.path.join(W, 'data', 'merge-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('MG_HTML_OK states', len(S), 'images', len(IMG))
