# ART-UI-11 MAIN359 (Claude): the 远望站 next-order states on the Orders359 originals; exec'd by ss_html.py (uses st, NAVR, GREEN, B).
# 委托 (default 边境补给) ↔ 工程物资 (对照) → 接取 (once; with the session's 接单写盘失败一次 switch on, the press goes to 接单未保存 first:
# no order, no loading; 重试接单 commits once and the failure notice is gone on the next page) → 一键装货 → 装货中 → 搬运车归位中 → 已归位 →
# 启航 (once) → F1 自动离站 → 启明港. Rows 3-5 (医疗专送, 整批冷链, 温室循环泵补给) have no detail original: their press explains.
LISTNAV = ('nav:交易', 'nav:账本', 'nav:委托')
def list_refuse(img, selected):
    r_ = dict(NAVR(img, LISTNAV), **{'nav:委托': '已在委托', 'tab:local': '已在本港委托', 'tab:away': '本会话只看本港委托', 'order:greenhouse': GREEN,
                                    'order:medical': '本会话比较前两单', 'order:cold_bulk': '本会话比较前两单'})
    r_['order:' + selected] = '已选中'; return r_
st('rl-orders', 'rn-orders-default', '远望站 · 委托 · 本港五单（默认边境补给）', '比较前两单；接取只提交一次。', 'relay-orders', primary='act:accept',
   redirect={'accR': 'rl-taken'}, on={'act:accept': 'rl-taken', 'order:bulk': 'rl-orders-bulk', 'nav:交易': 's8-idle', 'nav:账本': 's8-ledger'},
   fails={'act:accept': 'rl-accept-failed'}, refuse=list_refuse('rn-orders-default', 'relief'))
st('rl-orders-bulk', 'rn-orders-bulk', '远望站 · 委托 · 工程物资（对照）', '对照另一单；本会话接边境补给。', 'relay-orders', redirect={'accR': 'rl-taken'},
   on={'order:relief': 'rl-orders', 'nav:交易': 's8-idle', 'nav:账本': 's8-ledger'},
   refuse=dict(list_refuse('rn-orders-bulk', 'bulk'), **{'act:accept': '本会话接边境补给：点第一行'}))
FAILREF = dict(list_refuse('rn-accept-failed', 'relief'), **{k: '先重试接单' for k in ('nav:交易', 'nav:账本', 'order:bulk')})
st('rl-accept-failed', 'rn-accept-failed', '远望站 · 委托 · 接单未保存', '写盘失败：委托未生效，不装货；重试接单只提交一次，成功后提示消失。', 'relay-fail', primary='act:accept',
   labels={'act:accept': '重试接单'}, redirect={'accR': 'rl-taken'}, on={'act:accept': 'rl-taken'}, refuse=FAILREF)
st('rl-taken', 'rn-taken', '远望站 · 本趟委托 · 边境补给 · 已接单', '一键装货。', 'relay-acc', primary='act:load', sets=['accR'], implies=['accR'], redirect={'loadR': 'rl-loading'},
   on={'act:load': 'rl-loading'}, refuse=NAVR('rn-taken', (), '本会话先装货'))
for sid, img, why, nxt, T, title, at in (('rl-loading', 'd-rn-loading', 'rn-loading-why', 'rl-returning', '还要装 12 U。', '装货中（12 U）', 'relay-acc'),
                                        ('rl-returning', 'd-rn-returning', 'rn-returning', 'rl-ready', '搬运车归位后可启航。', '搬运车归位中', 'relay-load')):
    extra = {'sets': ['loadR']} if sid == 'rl-loading' else {}
    st(sid, img, '远望站 · 作业 · ' + title, '「下一时刻」推进装货。', at, implies=['accR', 'loadR'], why={'act:depart': [sid + '-why', T]}, next=nxt, redirect={'depR': 'rl-departed'}, **extra)
    st(sid + '-why', why, '远望站 · 作业 · %s（按 C 的原因）' % title, '只显示当前原因。', at, implies=['accR', 'loadR'], why={'act:depart': [sid + '-why', T]}, expire=sid, next=nxt,
       redirect={'depR': 'rl-departed'})
st('rl-ready', 'rn-ready', '远望站 · 作业 · 已归位', '启航只一次（去启明港）。', 'relay-load', primary='act:depart', implies=['accR', 'loadR'], on={'act:depart': 'rl-departed'},
   redirect={'depR': 'rl-departed'})
st('rl-departed', 'rn-departed', '已启航 · 自动离站 → 启明港', '「下一时刻」= 抵达启明港（BR-004）。', 'trip3', sets=['depR'], implies=['accR', 'loadR', 'depR'],
   next='b4-arrive', nextLine='抵达启明港')                                                              # r1: the BR-004 chapter follows
