# ART-UI-11 MAIN359 (Claude): one continuous session, one entry (session.html), one money table. The five MAIN357 r2 entries become
# chapters of the same session: 麦穗续单 → 启明港交付卸货 → 自营采购装货 → 远望站出售卸货归位 → 远望站选单装货启航. Side branches that
# ended without originals are closed with a reason (麦穗 边境补给 accept, 启明港 精密仪器 accept, 去麦穗站出售), so each kind of page appears
# once on the through-line; the two 远望站 sales (8 U at once / 4 + 4 U) both lead on to 委托. Amounts live only in MONEY (receipts
# MAIN355-359); a state names its row with "at". The 远望站 委托 / 工程物资对照 / 接单未保存 / 已接单 / 装货 / 归位 / 启航 states are the
# MAIN359 originals (o9_build.py, o9_states.py); the r2 composites and the 麦穗 relief frames no longer stand in.
# MAIN360 (2026-11-05): chapter six, BR-004 边境补给 12 U 到启明港 → 交付（保存失败 → 重试）→ 8 + 4 U 卸货（离架 / 入库 / 归位）→ 船坞 → 账本, as
# text cards on the CPU-measured Delivery360 values (b4_states360.py; no Shipping capture yet, old captures keep their numbers). Every frame is
# a file of the frozen staging-main359 package, referenced by path (../staging-main359/player/...); this package ships no frame.
# MAIN361: b4_states361.py adds the C reasons by DepartureCause on every unloading card (shown on the card, N361-02), the F2 entry kept with
# its button (N361-01), 展开 / 收起BR-004 结算单 and 退出重进 ("reopen"); each card names its pending capture stem (Delivery361).
# MAIN362: chapter six, s8-done and hv-settled are the Delivery362 Shipping originals (o362_build.py, b4_states362.py; they ship here, every
# older frame stays a staging-main359 file by path); digits are the F2 nav rows (N362-01).
# Usage: python ss_html.py <source dir> <work dir> <ART-UI-11 dir>
import sys, os, json, re, hashlib
SRC, W, K = sys.argv[1:4]
P9 = os.path.join(K, 'staging-main359')
B = json.load(open(os.path.join(P9, 'data', 'merge.json'), encoding='utf-8'))
for f_ in (os.path.join(P9, 'data', 'relay-next.json'), os.path.join(P9, 'data', 'o9.json'), os.path.join(W, 'data', 'o362.json')):
    X = json.load(open(f_, encoding='utf-8'))
    for t_ in ('720', '1080'): B['hot'][t_].update(X['hot'][t_])
    B['images'].update(X['images'])
LOCAL = {k.rsplit('-', 1)[0] for k in X['images']}                                                        # MAIN362: the Delivery362 originals ship in this package
O362 = X
GAME = K.split(os.sep + 'Starship-Interior')[0]                                                           # the 游戏 root
VP = os.path.join(GAME, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Delivery360', 'native-values-for-claude.json')
V = json.load(open(VP, encoding='utf-8')); VSHA = hashlib.sha256(open(VP, 'rb').read()).hexdigest()
REV360 = os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-11-session-main360-review.json')
assert json.load(open(REV360, encoding='utf-8'))['nativeGameplay']['valuesSha256'] == VSHA, 'native values changed since the MAIN360 receipt'
FROZEN9 = {l[66:] for l in open(os.path.join(P9, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines()}
L1 = json.load(open(os.path.join(K, 'staging-main356r1', 'data', 'next-order-states.json'), encoding='utf-8'))['labels']
TIERS = ('720', '1080')
def NAVR(img, allowed, text='本段不走这一页'):
    return {k: text for k in B['hot']['1080'][img] if k.startswith('nav:') and k not in allowed}
# ---------------------------------------------------------------- the money table (receipts only; blank = waiting for originals)
MONEY_ROWS = [['port', '港口'], ['credits', '余额'], ['cargo', '货物'], ['deal', '委托 / 本笔']]
P8, P9, P10 = '麦穗站 · 第 8 周期 · 已停靠', '启明港 · 第 9 周期 · 已停靠', '远望站 · 第 10 周期 · 已停靠'
MONEY = {
    'meadow': {'port': P8, 'credits': '3961 CR', 'cargo': '空舱', 'deal': '本港五单：合作社收成回运 8 U / 上限 910 CR，边境补给 12 U / 1130 CR 等'},
    'meadow-acc': {'port': P8, 'credits': '3961 CR', 'cargo': '待装 8 U', 'deal': '合作社收成回运 8 U → 启明港 · 净收入上限 910 CR'},
    'meadow-load': {'port': P8, 'credits': '3961 CR', 'cargo': '合作社收成 8 U（货位 1）', 'deal': '合作社收成回运 8 U → 启明港 · 净收入上限 910 CR'},
    'trip1': {'port': '航行 → 启明港', 'credits': '3961 CR', 'cargo': '合作社收成 8 U', 'deal': '合作社收成回运'},
    'haven-arr': {'port': P9, 'credits': '3961 CR', 'cargo': '合作社收成 8 U，待交付', 'deal': '交付并卸货：先保存结算，再卸货'},
    'haven-set': {'port': P9, 'credits': '4871 CR', 'cargo': '卸货中（交付即结算）', 'deal': 'BR-003 实收 910 CR（报酬 980 − 服务费 70）'},
    'haven-ret': {'port': P9, 'credits': '4871 CR', 'cargo': '已入库 8 U，搬运车归位中', 'deal': 'BR-003 实收 910 CR；归位不再入账'},
    'haven-done': {'port': P9, 'credits': '4871 CR', 'cargo': '空舱（已入库 8 U）', 'deal': '最近结算 910 / −402 / 0 / +508 · +508 / 4871 / 0'},
    'haven-q': {'port': P9, 'credits': '4871 CR', 'cargo': '空舱', 'deal': '买入报价 8 U 工程配件：应付 597 CR，交易后 4274 CR，余舱 16 U'},
    'haven-bought': {'port': P9, 'credits': '4274 CR', 'cargo': '工程配件 8 U，成本 597 CR（装进货位 4 中）', 'deal': '买入 8 U · 597 CR'},
    'haven-loaded': {'port': P9, 'credits': '4274 CR', 'cargo': '工程配件 8 U（货位 4）· 余舱 16 U',
                     'deal': '比较：启明港 约 467 / 约 −130 · 远望站 约 669 / 约 +72 · 麦穗站 约 894 / 约 +297；菜单量子 远望站 34 秒 · 麦穗站 28 秒'},
    'trip2': {'port': '航行 → 远望站', 'credits': '4274 CR', 'cargo': '工程配件 8 U', 'deal': '—'},
    'relay-arr': {'port': P10, 'credits': '4274 CR', 'cargo': '工程配件 8 U，成本 597 CR', 'deal': '比较：启明港 约 467 / 约 −130 · 远望站 669 / +72 · 麦穗站 约 894 / 约 +297'},
    'relay-q8': {'port': P10, 'credits': '4274 CR', 'cargo': '工程配件 8 U', 'deal': '卖出报价 8 U：应收 669，本批成本 597，预计 +72'},
    'relay-q4': {'port': P10, 'credits': '4274 CR', 'cargo': '工程配件 8 U', 'deal': '卖出报价 4 U：应收 348，分摊成本 298，剩余 299，预计 +50'},
    'relay-8-busy': {'port': P10, 'credits': '4943 CR', 'cargo': '持货 0 U；货位 4 卸货中', 'deal': '成交 8 U · 实收 669 · +72'},
    'relay-8-ret': {'port': P10, 'credits': '4943 CR', 'cargo': '持货 0 U；已入库 8 U，搬运车归位中', 'deal': '成交 8 U · 实收 669 · +72'},
    'relay-8': {'port': P10, 'credits': '4943 CR', 'cargo': '空舱', 'deal': '成交 8 U · 实收 669 · +72'},
    'relay-4-busy': {'port': P10, 'credits': '4622 CR', 'cargo': '持货 4 U（剩余成本 299）；货位 4 卸 4 U 中', 'deal': '成交 4 U · 实收 348 · +50'},
    'relay-4-ret': {'port': P10, 'credits': '4622 CR', 'cargo': '持货 4 U；已入库 4 U，搬运车归位中', 'deal': '成交 4 U · 实收 348 · +50'},
    'relay-4': {'port': P10, 'credits': '4622 CR', 'cargo': '持货 4 U（剩余成本 299）', 'deal': '剩 4 U 比较：启明港 约 242 / 约 −57 · 远望站 321 / +22 · 麦穗站 约 465 / 约 +166'},
    'relay-qr': {'port': P10, 'credits': '4622 CR', 'cargo': '持货 4 U', 'deal': '卖出报价 4 U：应收 321，本批成本 299，预计 +22'},
    'relay-r-busy': {'port': P10, 'credits': '4943 CR', 'cargo': '持货 0 U；货位 4 卸 4 U 中', 'deal': '成交 4 U · 实收 321 · +22（两笔共 669）'},
    'relay-r-ret': {'port': P10, 'credits': '4943 CR', 'cargo': '持货 0 U；已入库 4 U，搬运车归位中', 'deal': '成交 4 U · 实收 321 · +22（两笔共 669）'},
    'relay-r': {'port': P10, 'credits': '4943 CR', 'cargo': '空舱', 'deal': '两笔共 669 · +72'},
    'relay-ledger': {'port': P10, 'credits': '4943 CR', 'cargo': '空舱', 'deal': '本期账本 0 / 72 / 0 / 72 · 72 / 4943 / 0'},
    'relay-orders': {'port': P10, 'credits': '4943 CR', 'cargo': '空舱',
                     'deal': '前四单去启明港：边境补给 12 U / 上限 1130 · 工程物资 20 U / 1630 · Ⅱ 医疗专送 4 U / 965 · 整批冷链 12 U / 1830；'
                             'Ⅱ 温室循环泵补给 8 U / 1195 去麦穗站，地区补给需求已满足，不可接'},
    'relay-fail': {'port': P10, 'credits': '4943 CR', 'cargo': '空舱', 'deal': '接单未保存，委托未生效（余额、货物不变）'},
    'relay-acc': {'port': P10, 'credits': '4943 CR', 'cargo': '待装 12 U', 'deal': '边境补给 12 U → 启明港 · 报酬 1200 · 服务费 −70 · 净收入上限 1130 CR'},
    'relay-load': {'port': P10, 'credits': '4943 CR', 'cargo': '边境补给 12 U（货位 1 / 2：8 + 4 U）', 'deal': '边境补给 12 U → 启明港 · 净收入上限 1130 CR'},
    'trip3': {'port': '航行 → 启明港（自动离站）', 'credits': '4943 CR', 'cargo': '边境补给 12 U', 'deal': '边境补给 · 实收等启明港交付的原生回执'},
}
S = {}
def st(sid, img, title, note, at, **kw):
    assert at in MONEY, (sid, at)
    d = {'img': img, 'title': title, 'note': note, 'at': at, 'native': 'native' in B['images'].get('%s-1080.png' % img, {})}; d.update(kw); S[sid] = d
def card(sid, title, ctitle, lines, at, **kw):
    assert at in MONEY, (sid, at)
    S[sid] = dict({'kind': 'text', 'title': title, 'cardTitle': ctitle, 'cardLines': lines, 'note': '文字卡：这一状态没有原图。', 'at': at}, **kw)
# ================================================================ ① 麦穗续单
st('ledger', 'lg-m', '麦穗站 · 账本', '清仓后的账本；去委托 2。', 'meadow', on={'nav:委托': 'orders-a'},
   refuse=dict(NAVR('lg-m', ('nav:委托',)), hist='本段不展开', brs='本段不展开', sp='本段不展开'))
ORDREF = {k: '本段比较前两单' for k in B['hot']['1080']['nx-orders-a'] if k.startswith('order:') and k not in ('order:meadow_return', 'order:relief')}
TABS_LOCAL = lambda img: {k: '本段只看本港委托' for k in ('tab:local', 'tab:away') if k in B['hot']['1080'][img]}
st('orders-a', 'nx-orders-a', '麦穗站 · 委托 · 合作社收成回运', '默认选中第一单；接取只提交一次。', 'meadow', primary='act:accept', redirect={'accA': 'taken-a'},
   on={'act:accept': 'taken-a', 'order:relief': 'orders-b', 'nav:账本': 'ledger'},
   refuse=dict(ORDREF, **NAVR('nx-orders-a', ('nav:账本', 'nav:委托')), **TABS_LOCAL('nx-orders-a'), **{'order:meadow_return': '已选中'}))
st('orders-b', 'nx-orders-b', '麦穗站 · 委托 · 边境补给（对照）', '对照另一单；本会话接合作社收成回运。', 'meadow', redirect={'accA': 'taken-a'},
   on={'order:meadow_return': 'orders-a', 'nav:账本': 'ledger'},
   refuse=dict(ORDREF, **NAVR('nx-orders-b', ('nav:账本', 'nav:委托')), **TABS_LOCAL('nx-orders-b'),
               **{'order:relief': '已选中', 'act:accept': '本会话接合作社收成回运：点上一行'}))
st('taken-a', 'nx-taken', '麦穗站 · 本趟委托 · 已接单', '一键装货。', 'meadow-acc', primary='act:load', sets=['accA'], implies=['accA'], redirect={'loadA': 'loading-a'},
   on={'act:load': 'loading-a'}, refuse=NAVR('nx-taken', ()))
st('loading-a', 'd-nx-loading', '麦穗站 · 作业 · 装货中', '「下一时刻」= 装完归位。', 'meadow-acc', sets=['loadA'], implies=['accA', 'loadA'], why={'act:depart': ['loading-a-why', '还要装 8 U。']},
   next='ready-a', redirect={'depA': 'departed-a'})
st('loading-a-why', 'nx-loading-why', '麦穗站 · 作业 · 装货中（按 C 的原因）', '只显示当前原因。', 'meadow-acc', implies=['accA', 'loadA'], why={'act:depart': ['loading-a-why', '还要装 8 U。']},
   expire='loading-a', next='ready-a', redirect={'depA': 'departed-a'})
st('ready-a', 'nx-ready', '麦穗站 · 作业 · 已归位', '启航只一次。', 'meadow-load', primary='act:depart', implies=['accA', 'loadA'], on={'act:depart': 'departed-a'}, redirect={'depA': 'departed-a'})
st('departed-a', 'nx-departed', '已启航 · 前往启明港', '「下一时刻」= 抵达启明港。', 'trip1', sets=['depA'], implies=['accA', 'loadA', 'depA'], next='hv-arrive', nextLine='抵达启明港')
# ================================================================ ② 启明港交付卸货
st('hv-arrive', 'hv-arrive', '启明港 · 已停靠', '交付并卸货只提交一次。', 'haven-arr', primary='act:deliver', on={'act:deliver': 'hv-unloading'}, redirect={'delivered': 'hv-unloaded'})
for sid, img, why, nxt, T, title, at in (('hv-unloading', 'd-hv-unloading', 'hv-unloading-why', 'hv-in-transit', '还要卸 8 U。', '卸货开始', 'haven-set'),
                                        ('hv-in-transit', 'd-hv-in-transit', 'hv-in-transit', 'hv-returning', '还要卸 8 U。', '载货入库', 'haven-set'),
                                        ('hv-returning', 'd-hv-returning', 'hv-returning-why', 'hv-unloaded', '搬运车归位后可启航。', '搬运车归位中', 'haven-ret')):
    st(sid, img, '启明港 · ' + title, '「下一时刻」推进卸货。', at, sets=['delivered'], implies=['delivered'], why={'act:depart': [sid + '-why', T]}, next=nxt)
    st(sid + '-why', why, '启明港 · %s（按 C 的原因）' % title, '只显示当前原因。', at, implies=['delivered'], why={'act:depart': [sid + '-why', T]}, expire=sid, next=nxt)
st('hv-unloaded', 'hv-unloaded', '启明港 · 已归位', '查看新订单直达委托（E357-01）；F2 带伤先到船坞。', 'haven-done', primary='act:next', implies=['delivered'],
   on={'act:next': 'hv-orders', 'tab:F2': 'hv-yard'}, refuse={'act:depart': '本会话先看新订单'})
st('hv-work', 'hv-work-before-next', '启明港 · 作业 · 已归位', '查看新订单仍直达委托。', 'haven-done', primary='act:next', implies=['delivered'],
   on={'act:next': 'hv-orders', 'tab:F2': 'hv-yard'}, refuse={'act:depart': '本会话先看新订单'})
YNAV = {'nav:账本': 'hv-ledger', 'nav:委托': 'hv-settled', 'nav:交易': 'hv-trade'}
st('hv-yard', 'hv-f2-yard', '启明港 · 船坞（F2 带伤默认）', '普通 F2 仍先到船坞。', 'haven-done', implies=['delivered'], on=dict(YNAV, **{'tab:F3': 'hv-work'}),
   refuse=dict(NAVR('hv-f2-yard', tuple(YNAV) + ('nav:船坞',)), **{'nav:船坞': '已在船坞', 'yard:quote': '船坞报价不在本会话'}))
for sid, img, other in (('hv-ledger', 'hv-ledger', 'hv-history'), ('hv-history', 'hv-history', 'hv-ledger')):
    st(sid, img, '启明港 · 账本 · 最近结算' + ('（历史流水）' if sid == 'hv-history' else ''), '回到交易 1 做自营采购。', 'haven-done', implies=['delivered'],
       on={'hist': other, 'tab:F3': 'hv-work', 'nav:委托': 'hv-settled', 'nav:船坞': 'hv-yard', 'nav:交易': 'hv-trade'},
       refuse=dict(NAVR(img, ('nav:委托', 'nav:船坞', 'nav:交易', 'nav:账本')), **{'nav:账本': '已在账本', 'sp': '售货损益见历史流水', 'brs': '本会话不展开结算单'}))
st('hv-settled', 'hv-settled', '启明港 · 委托 · 本趟委托（已结算）', '查看新订单直达委托。', 'haven-done', implies=['delivered'], primary='act:next',      # MAIN362 original
   on={'act:next': 'hv-orders', 'nav:账本': 'hv-ledger', 'nav:船坞': 'hv-yard', 'nav:交易': 'hv-trade', 'tab:F3': 'hv-work'},
   refuse=dict(NAVR('hv-settled', ('nav:账本', 'nav:船坞', 'nav:交易', 'nav:委托')), **{'nav:委托': '已在委托'}))
OREF = {k: '本会话按列表比较货量与报酬上限' for k in B['hot']['1080']['hv-next-orders'] if k.startswith('order:') and k != 'order:precision'}
st('hv-orders', 'hv-next-orders', '启明港 · 委托 · 本港八单', '比较委托与自营交易；本会话去交易 1 做自营采购。', 'haven-done', sets=['nexted'], implies=['delivered', 'nexted'],
   on={'nav:交易': 'hv-trade'}, refuse=dict(OREF, **NAVR('hv-next-orders', ('nav:交易',)), **{'order:precision': '已选中', 'act:accept': '本会话在启明港改做自营交易：交易 1'},
   **TABS_LOCAL('hv-next-orders')))
# ================================================================ ③ 自营采购装货、选港启航
GOODS_B = lambda img: {k: '本会话只买工程配件' for k in B['hot']['1080'][img] if k.startswith('good:') and k != 'good:0'}
st('hv-trade', 'hv-trade', '启明港 · 交易 · 工程配件', '持货 0 U；买入看报价。', 'haven-done', primary='trade:buy', on={'trade:buy': 'hv-trade-buy', 'nav:委托': 'hv-orders'}, redirect={'bought': 'tr-bought'},
   refuse=dict(NAVR('hv-trade', ('nav:委托',)), **{'trade:sell': '持货 0 U，没有可卖的', 'qty:-': '本会话按 8 U', 'qty:+': '本会话按 8 U', 'good:0': '已选中'}, **GOODS_B('hv-trade')))
st('hv-trade-buy', 'hv-trade-buy', '启明港 · 买入报价 · 8 U', '确认买入只提交一次。', 'haven-q', primary='trade:confirm', esc='hv-trade', labels={'trade:confirm': '确认买入'},
   on={'trade:confirm': 'tr-bought', 'trade:cancel': 'hv-trade'}, redirect={'bought': 'tr-bought'},
   refuse=dict(NAVR('hv-trade-buy', ()), **{'qty:-': '本会话按 8 U', 'qty:+': '本会话按 8 U'}, **{k: '本会话只买工程配件' for k in B['hot']['1080']['hv-trade-buy'] if k.startswith('good:')}))
TOAST = '装卸进行中，请等待搬运完成。'; BREF = {'qty:-': '装卸中数量不可调', 'qty:+': '装卸中数量不可调'}
for sid, img, disc, why, extra in (('tr-bought', 'hv-trade-done', 'tr-compare', 'tr-bought-why', {}), ('tr-bought-why', 'd-hv-trade-done-why', 'tr-compare', 'tr-bought-why', {'expire': 'tr-bought'}),
                                  ('tr-compare', 'd-tr-compare', 'tr-bought', 'tr-compare-why', {}), ('tr-compare-why', 'tr-compare', 'tr-bought', 'tr-compare-why', {'expire': 'tr-compare'})):
    st(sid, img, '启明港 · 已成交 · 装货中' + ('（比较港口）' if 'compare' in sid else '') + ('（原因）' if 'why' in sid else ''), '装货中买入、卖出只给原因；F3 看装货，F1 看驾驶。', 'haven-bought',
       sets=['bought'], implies=['bought'], on={'trade:disc': disc, 'tab:F1': 'tr-helm-wait', 'tab:F3': 'parts-loading'},
       why={'trade:buy': [why, TOAST], 'trade:sell': [why, TOAST]}, refuse=dict(BREF, **NAVR(img, ()), **{k: '本会话只看工程配件' for k in B['hot']['1080'][img] if k.startswith('good:')}), **extra)
st('parts-loading', 'hv-parts-loading', '启明港 · 作业 · 装货中（货位 4）', '「下一时刻」= 装完归位。', 'haven-bought', implies=['bought'], next='parts-ready', on={'tab:F1': 'tr-helm-wait'},
   refuse={'act:depart': '还要装 8 U。'})
st('parts-ready', 'hv-parts-ready', '启明港 · 作业 · 已归位', '启航只一次（默认去远望站）。', 'haven-loaded', primary='act:depart', implies=['bought', 'loaded'],
   on={'act:depart': 'departed-relay', 'tab:F1': 'tr-helm'}, redirect={'gone': 'departed-relay'})
HREF = {'tab:F2': '本船带伤：F2 先到船坞，本会话不回靠港页'}
st('tr-helm-wait', 'tr-helm-wait', '启明港 · 航行 · 待启航', '「下一时刻」= 装完。', 'haven-bought', implies=['bought'], why={'act:depart': ['tr-helm-wait-why', '还要装 8 U。']}, next='tr-helm',
   nextLine='装货完成', on={'tab:F3': 'parts-loading'}, refuse=dict(HREF, **{'services': '装卸中不能改航线'}))
st('tr-helm-wait-why', 'tr-helm-wait-why', '启明港 · 航行 · 待启航（原因）', '只显示当前原因。', 'haven-bought', implies=['bought'], why={'act:depart': ['tr-helm-wait-why', '还要装 8 U。']},
   expire='tr-helm-wait', next='tr-helm', on={'tab:F3': 'parts-loading'}, refuse=dict(HREF, **{'services': '装卸中不能改航线'}))
st('tr-helm', 'tr-helm', '启明港 · 航行 · 启航到远望站', '直接启航即去远望站；航线与船务可比较别的港口。', 'haven-loaded', primary='act:depart', implies=['bought', 'loaded'],
   on={'act:depart': 'departed-relay', 'services': 'tr-route', 'tab:F3': 'parts-ready'}, refuse=dict(HREF), redirect={'gone': 'departed-relay'})
st('tr-route', 'tr-route', '航线与船务 · 航行', '可改选麦穗站看看；本会话去远望站出售。', 'haven-loaded', esc='tr-helm', implies=['bought', 'loaded'],
   on={'port:meadow': 'tr-helm-meadow', 'port:relay': 'tr-helm', 'act:depart': 'departed-relay'},
   refuse={'port:haven': '当前停靠', 'port:agri_surface': '青禾不收配件，本会话不去', 'port:mine_surface': '石脊不收配件，本会话不去', 'route:info': '本会话不展开', 'svc:risk': '本会话不展开',
           'act:stop': '停靠中不可用', 'act:leave': '本会话不离座', **{k: '本会话只看航行' for k in ('svc:orders', 'svc:market', 'svc:upgrades', 'svc:crew', 'svc:ledger')}},
   redirect={'gone': 'departed-relay'})
st('tr-helm-meadow', 'tr-helm-meadow', '启明港 · 航行 · 目的地改为麦穗站', '麦穗站出售的到港画面没有原图；回航线与船务改回远望站。', 'haven-loaded', implies=['bought', 'loaded'],
   on={'services': 'tr-route'}, refuse=dict(HREF, **{'act:depart': '本会话去远望站出售：航线与船务里改回远望站'}), redirect={'gone': 'departed-relay'})
st('departed-relay', 'tr-departed', '已启航 · 前往远望站', '「下一时刻」= 抵达远望站。', 'trip2', sets=['gone'], implies=['bought', 'loaded', 'gone'], next='sv-arrive', nextLine='抵达远望站')
# ================================================================ ④ 远望站出售 → 卸货归位（E358-02 Sale358 originals; whole = sw-*, split = ss-*）
SELL = {'trade:confirm': '确认卖出'}
GOODS = lambda img: {k: ('已选中' if k == 'good:0' else '本会话只卖工程配件') for k in B['hot']['1080'][img] if k.startswith('good:')}
def busy(sid, img, why_img, title, at, nxt, f3, flag, implies):
    st(sid, img, title, '成交即记账；搬运车卸货时买入、卖出只给原因。「下一时刻」= 卸完归位。', at, sets=[flag], implies=implies, next=nxt, nextLine='卸货完成，搬运车归位', on={'tab:F3': f3},
       why={'trade:buy': [sid + '-why', TOAST], 'trade:sell': [sid + '-why', TOAST]},
       refuse=dict(NAVR(img, ()), **GOODS(img), **{'qty:-': '装卸中数量不可调', 'qty:+': '装卸中数量不可调'},
                   **({'trade:disc': '本会话保持展开'} if 'trade:disc' in B['hot']['1080'][img] else {})))
    st(sid + '-why', why_img, title + '（原因）', '只显示当前原因。', at, implies=implies, next=nxt, nextLine='卸货完成，搬运车归位', expire=sid, on={'tab:F3': f3},
       why={'trade:buy': [sid + '-why', TOAST], 'trade:sell': [sid + '-why', TOAST]}, refuse=dict(S[sid]['refuse']))
SOLD = {'soldAll8': 's8-idle', 'soldAll': 'p-all', 'soldPart': 'p-idle'}
st('sv-arrive', 'sw-arrive', '远望站 · 交易 · 持货 8 U', '先比较三港，再决定在这里卖多少。', 'relay-arr', primary='trade:sell', on={'trade:sell': 'sv-quote-all'}, redirect=dict(SOLD),
   refuse=dict(NAVR('sw-arrive', ()), **GOODS('sw-arrive'), **{'trade:buy': '本会话先卖配件', 'qty:-': '先按卖出看报价，再在报价里调数量', 'qty:+': '先按卖出看报价，再在报价里调数量',
               'trade:disc': '本会话保持展开'}))
st('sv-quote-all', 'sw-quote-all', '远望站 · 卖出报价 · 8 U（清仓）', '默认数量 = 全部持货；「−」改为部分出售。', 'relay-q8', primary='trade:confirm', esc='sv-arrive', labels=SELL,
   on={'trade:confirm': 's8-sold', 'trade:cancel': 'sv-arrive', 'qty:-': 'sv-quote-part'}, redirect=dict(SOLD),
   refuse=dict(NAVR('sw-quote-all', ()), **GOODS('sw-quote-all'), **{'qty:+': '已是全部持货 8 U', 'trade:disc': '本会话保持展开'}))
st('sv-quote-part', 'ss-quote-part', '远望站 · 卖出报价 · 4 U（部分）', '本会话「−」直接到 4 U；「+」回到清仓。', 'relay-q4', primary='trade:confirm', esc='sv-arrive', labels=SELL,
   on={'trade:confirm': 'p-sold', 'trade:cancel': 'sv-arrive', 'qty:+': 'sv-quote-all'}, redirect=dict(SOLD),
   refuse=dict(NAVR('ss-quote-part', ()), **GOODS('ss-quote-part'), **{'qty:-': '本会话按 4 U', 'trade:disc': '本会话保持展开'}))
W8 = ['soldAll8']
busy('s8-sold', 'd-sw-sold', 'sw-sold-first', '远望站 · 已成交 8 U · 卸货中', 'relay-8-busy', 's8-idle', 's8-unloading', 'soldAll8', W8)
for sid, img, why, nxt, T, title, at in (('s8-unloading', 'd-sw-unloading', 'sw-unloading-first', 's8-returning', '还要卸 8 U。', '卸货中（货位 4）', 'relay-8-busy'),
                                        ('s8-returning', 'sw-returning-first', 'd-sw-returning-why', 's8-done', '搬运车归位后可启航。', '搬运车归位中', 'relay-8-ret')):
    st(sid, img, '远望站 · 作业 · ' + title, '「下一时刻」推进卸货。', at, implies=W8, why={'act:depart': [sid + '-why', T]}, next=nxt, on={'tab:F2': 's8-sold'})
    st(sid + '-why', why, '远望站 · 作业 · %s（按 C 的原因）' % title, '只显示当前原因。', at, implies=W8, why={'act:depart': [sid + '-why', T]}, expire=sid, next=nxt, on={'tab:F2': 's8-sold'})
st('s8-done', 'relay-empty-ready', '远望站 · 作业 · 已归位', '货舱已空；靠港 F2，再到委托 2。', 'relay-8', implies=W8, on={'tab:F2': 's8-idle'})   # MAIN362 original
IDLE = {'trade:buy': '本会话去委托 2 比较下一单', 'trade:sell': '持货 0 U，没有可卖的', 'qty:-': '持货 0 U', 'qty:+': '持货 0 U'}
st('s8-idle', 'sw-idle-first', '远望站 · 已成交 8 U · 已归位', '售罄归位：买入为主，卖出停用。下一步：委托 2。', 'relay-8', implies=W8, redirect={'soldAll': 'p-all'},
   on={'nav:委托': 'rl-orders', 'nav:账本': 's8-ledger', 'tab:F3': 's8-done'}, refuse=dict(NAVR('sw-idle-first', ('nav:委托', 'nav:账本')), **GOODS('sw-idle-first'), **IDLE))
LREF = {'ledger:bill': 'BR-003 结算单见启明港', 'ledger:profit': '售货损益的流水在右侧历史流水', 'nav:账本': '已在账本'}
for pre, imp, idle, led in (('s8', W8, 's8-idle', 'sw'), ('p', ['soldPart', 'soldAll'], 'p-all', 'ss')):
    for sid, img, other in (('%s-ledger' % pre, '%s-ledger' % led, '%s-history' % pre), ('%s-history' % pre, '%s-history' % led, '%s-ledger' % pre)):
        st(sid, img, '远望站 · 本期账本' + ('（历史流水）' if 'history' in sid else ''), '本期账本（E358-01）。', 'relay-ledger', implies=imp,
           redirect={'soldAll': 'p-ledger'} if pre == 's8' and 'ledger' in sid else {},
           on={'ledger:hist': other, 'nav:交易': idle, 'nav:委托': 'rl-orders'}, refuse=dict(NAVR(img, ('nav:交易', 'nav:委托', 'nav:账本')), **LREF))
WP = ['soldPart']
busy('p-sold', 'd-ss-sold', 'ss-sold-first', '远望站 · 已成交 4 U · 卸货中', 'relay-4-busy', 'p-idle', 'p-unloading', 'soldPart', WP)
st('p-unloading', 'd-ss-unloading', '远望站 · 作业 · 卸货中（4 U）', '「下一时刻」推进卸货。', 'relay-4-busy', implies=WP, why={'act:depart': ['p-unloading-why', '还要卸 4 U。']}, next='p-returning',
   on={'tab:F2': 'p-sold'})
st('p-unloading-why', 'ss-unloading-first', '远望站 · 作业 · 卸货中（按 C 的原因）', '只显示当前原因。', 'relay-4-busy', implies=WP, why={'act:depart': ['p-unloading-why', '还要卸 4 U。']},
   expire='p-unloading', next='p-returning', on={'tab:F2': 'p-sold'})
st('p-returning', 'ss-returning-first', '远望站 · 作业 · 搬运车归位中（4 U）', '回靠港页，「下一时刻」= 归位。', 'relay-4-ret', implies=WP, on={'tab:F2': 'p-sold'}, refuse={'act:depart': '搬运车归位后可启航。'})
st('p-idle', 'ss-idle-first', '远望站 · 已成交 4 U · 已归位', '剩 4 U：卖出恢复为主按钮。', 'relay-4', primary='trade:sell', implies=WP, redirect={'soldAll': 'p-all'}, on={'trade:sell': 'p-quote-rest'},
   refuse=dict(NAVR('ss-idle-first', ()), **GOODS('ss-idle-first'), **{'trade:buy': '本会话卖剩下的 4 U', 'qty:-': '本会话卖剩下的 4 U', 'qty:+': '本会话卖剩下的 4 U', 'trade:disc': '本会话保持收起',
               'tab:F3': '作业页已归位画面没有原图'}))
st('p-quote-rest', 'ss-quote-rest', '远望站 · 卖出报价 · 剩下 4 U', '确认卖出只提交一次。', 'relay-qr', primary='trade:confirm', esc='p-idle', labels=SELL, implies=WP,
   redirect={'soldAll': 'p-all'}, on={'trade:confirm': 'p-rest-sold', 'trade:cancel': 'p-idle'},
   refuse=dict(NAVR('ss-quote-rest', ()), **GOODS('ss-quote-rest'), **{'qty:-': '本会话按剩下的 4 U', 'qty:+': '已是全部持货 4 U', 'trade:disc': '本会话保持收起'}))
WA = ['soldPart', 'soldAll']
busy('p-rest-sold', 'd-ss-rest', 'ss-sold-rest', '远望站 · 已成交剩下 4 U · 卸货中', 'relay-r-busy', 'p-all', 'p-rest-returning', 'soldAll', WA)
st('p-rest-returning', 'ss-returning-rest', '远望站 · 作业 · 搬运车归位中（剩下 4 U）', '回靠港页，「下一时刻」= 归位。', 'relay-r-ret', implies=WA, on={'tab:F2': 'p-rest-sold'},
   refuse={'act:depart': '搬运车归位后可启航。'})
st('p-all', 'ss-sold-all', '远望站 · 已成交剩下 4 U · 已归位', '售罄归位：买入为主，卖出停用。下一步：委托 2。', 'relay-r', implies=WA, on={'nav:委托': 'rl-orders', 'nav:账本': 'p-ledger'},
   refuse=dict(NAVR('ss-sold-all', ('nav:委托', 'nav:账本')), **GOODS('ss-sold-all'), **IDLE, **{'tab:F3': '作业页已归位画面没有原图'}))
# ================================================================ ⑤ 远望站选单 → 接单 → 装货 → 启航
GREEN = '去向麦穗站；地区补给需求已满足，不可接取'
exec(open(os.path.join(SRC, 'o9_states.py'), encoding='utf-8').read())                                      # the MAIN359 originals (defines the rl-* states)
# ================================================================ ⑥ BR-004 到启明港 → 交付（保存失败 → 重试）→ 8 + 4 U 卸货 → 归位 → 船坞 → 账本 (MAIN360)
_card = card
def card(*a, **k):                                                                                          # chapter-six cards say where their text comes from
    k.setdefault('note', '文字卡：画面待 Shipping 原图；文字与数值为 CPU 实测（Delivery360）。'); return _card(*a, **k)
exec(open(os.path.join(SRC, 'b4_states362.py'), encoding='utf-8').read())
card = _card
LABELS = dict(L1, **{'trade:disc': '比较港口', 'act:depart': '启航', 'services': '航线与船务', 'tab:F1': '航行 F1', 'tab:F2': '靠港 F2', 'tab:F3': '作业 F3', 'trade:buy': '买入',
                     'trade:sell': '卖出', 'trade:confirm': '确认', 'trade:cancel': '取消报价', 'qty:-': '减少数量', 'qty:+': '增加数量', 'yard:quote': '查看报价', 'hist': '历史流水',
                     'port:haven': '启明港', 'port:relay': '远望站', 'port:meadow': '麦穗站', 'port:agri_surface': '青禾地表港', 'port:mine_surface': '石脊矿港', 'route:info': '航程说明',
                     'svc:risk': '冷链风险', 'act:stop': '制动', 'act:leave': '离座', 'svc:orders': '委托', 'svc:market': '贸易', 'svc:upgrades': '升级', 'svc:crew': '船员', 'svc:ledger': '账本',
                     'ledger:bill': 'BR-003 结算单', 'ledger:hist': '历史流水', 'ledger:profit': '售货损益', 'good:0': '工程配件', 'good:1': '净水', 'good:2': '食品', 'good:3': '药品',
                     'good:4': '矿料', 'order:relief': '边境补给', 'order:bulk': '工程物资', 'order:medical': '医疗专送', 'order:cold_bulk': '整批冷链', 'order:greenhouse': '温室循环泵补给',
                     'act:accept': '接取委托', 'act:load': '一键装货'})
CHAPTERS = [['麦穗续单', 'ledger'], ['启明港交付', 'hv-arrive'], ['自营采购', 'hv-trade'], ['远望出售', 'sv-arrive'], ['远望续单', 's8-sold'], ['BR-004 到启明港', 'b4-arrive']]
# chapter of each state = the chapter whose start reaches it first along the through-line order
ORDER = list(S); CH_AT = {c[1]: c[0] for c in CHAPTERS}; chapter_of = {}; cur = CHAPTERS[0][0]
for sid in ORDER: cur = CH_AT.get(sid, cur); chapter_of[sid] = cur
IMG = {}
for sid, s_ in S.items():
    if s_.get('img'):
        im_ = s_['img']; IMG[im_] = {t: ('player/%s-%s.png' if im_ in LOCAL else '../staging-main359/player/%s-%s.png') % (im_, t) for t in TIERS}
        for t in TIERS: assert im_ in LOCAL or 'player/%s-%s.png' % (im_, t) in FROZEN9, (sid, im_, t)      # reused frames are files of the frozen 359 package
HOT = {t: {k: B['hot'][t][k] for k in IMG} for t in TIERS}
for sid, s_ in S.items():
    if s_.get('img'):
        for a in list(s_.get('on', {})) + list(s_.get('refuse', {})) + list(s_.get('why', {})):
            for t in TIERS: assert a in HOT[t][s_['img']], (sid, a, t)
        if s_.get('primary'): assert s_['primary'] in s_.get('on', {}) or s_['primary'] in s_.get('why', {}), sid
    tg = list(s_.get('on', {}).values()) + [s_.get('esc'), s_.get('next'), s_.get('expire')] + [w[0] for w in s_.get('why', {}).values()]
    ACTS = set(s_.get('on', {})) | set(s_.get('refuse', {})) | set(s_.get('why', {}))                   # a card button may name an action of its state
    tg += [a[1] for a in s_.get('cardActions', []) if a[1] not in ACTS] + list(s_.get('redirect', {}).values()) + list(s_.get('fails', {}).values()) + [s_.get('reopen')]
    for t_ in tg: assert t_ is None or t_ in S, (sid, t_)
    for a in s_.get('fails', {}): assert a in s_.get('on', {}), (sid, a)
    if s_.get('kind') == 'text' and s_.get('primary'): assert s_['primary'] in s_.get('on', {}), sid
# every state is reachable from the session start by on / next / why / card actions (no orphan pages)
seen, todo = set(), ['ledger']
while todo:
    x = todo.pop();
    if x in seen: continue
    seen.add(x); s_ = S[x]
    todo += list(s_.get('on', {}).values()) + [s_[k] for k in ('next', 'esc', 'expire') if s_.get(k)] + [w[0] for w in s_.get('why', {}).values()]
    todo += [a[1] for a in s_.get('cardActions', []) if a[1] in S] + list(s_.get('fails', {}).values()) + ([s_['reopen']] if s_.get('reopen') else [])
    todo += list(s_.get('redirect', {}).values())                                                          # e.g. 账本 after 退出重进 (MAIN362)
orphans = sorted(set(S) - seen); assert not orphans, orphans
# amounts appear only in MONEY: state titles / notes / card lines carry no CR amount; the two 账本 cards (measured=True) show the ledger itself,
# and every amount on them is a value of the native file
for sid, s_ in S.items():
    for t_ in [s_['title'], s_['note']] + s_.get('cardLines', []):
        t2 = re.sub(r'E\d{3}-\d{2}|BR-\d{3}|Delivery\d{3}|MAIN\d{3}', '', t_)                              # ids, not amounts
        if s_.get('measured'): assert all(m in NUMS_V for m in re.findall(r'(\d+)\s*CR', t2)), (sid, t_)
        else: assert not re.search(r'\d+\s*CR|\d{3,}', t2), (sid, t_)
used = {s_['img'] for s_ in S.values() if s_.get('img')}; natives = {k.rsplit('-', 1)[0] for k in B['images'] if 'native' in B['images'][k]}
unused = sorted(natives - used)
tpl = open(os.path.join(SRC, 'ss.template.html'), encoding='utf-8').read()
D = {'start': 'ledger', 'states': S, 'img': IMG, 'hot': HOT, 'labels': LABELS, 'money': MONEY, 'moneyRows': MONEY_ROWS, 'chapters': CHAPTERS, 'chapterOf': chapter_of}
open(os.path.join(W, 'session.html'), 'w', encoding='utf-8').write(tpl.replace('/*@TITLE@*/', '逐光 · 一次连续经营（原图会话）').replace('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)))
for k_, v_ in O362['replacementMap'].items():                                                             # Codex's map, state by state
    assert S[k_]['img'] in (v_, {'dv-unloading-why': 'd-dv-unloading', 'dv-in-transit': 'd-dv-in-transit', 'dv-returning-why': 'd-dv-returning'}.get(v_)), (k_, S[k_]['img'], v_)
    assert v_ in {s_['img'] for s_ in S.values() if s_.get('img')}, (k_, v_)                                # the mapped original itself is shown (as the state or its C frame)
json.dump(dict(D, unusedOriginals=unused, native360={'path': os.path.relpath(VP, GAME).replace('\\', '/'), 'sha256': VSHA, 'cpuOnly': V['cpuOnly'], 'gpuVerified': V['gpuVerified']},
               originals362=dict(O362['originalsList'], byState=ORIG362, replacementMap=O362['replacementMap'])), open(os.path.join(W, 'data', 'session-states.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('SS_HTML_OK states', len(S), 'images', len(IMG), 'money rows', len(MONEY), 'unused originals', unused)
