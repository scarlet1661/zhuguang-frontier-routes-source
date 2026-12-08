# ART-UI-11 MAIN362 (Claude): chapter six on the BR-004 Shipping originals (o362_build.py; Delivery362 replacementMap), exec'd by ss_html.py.
# The measured facts and money rows are the MAIN361 ones, executed unchanged from b4_states361.py (every text / value asserted against
# Delivery360/native-values-for-claude.json). C reasons: the native toast frames (dv-unloading-why, dv-in-transit, dv-returning-why) are the
# "why" states; 首车入库 has no such capture, so its reason (DepartureCause: 还要卸 4 U。) shows in the sample reason box (toastRefuse).
# Beyond the map, three originals of the same run close the loops: dv-work-settled (F3 again), dv-contract-settled (委托 2 · 本趟委托 已结算),
# dv-next-orders (查看新订单); dv-reopened-ledger is the ledger after 退出重进.
_p = open(os.path.join(SRC, 'b4_states361.py'), encoding='utf-8').read(); exec(_p[:_p.index('\nD4 = ')])
MONEY.update({'haven4-next': {'port': P11, 'credits': CA, 'cargo': '空舱', 'deal': '本港委托：下一单待选'}})
D4 = ['accR', 'loadR', 'depR']; DV = D4 + ['delivered4']; DR = DV + ['reopened']
def F2NAV(img, allowed, text='本会话去账本 5'): return NAVR(img, allowed, text)
st('b4-arrive', 'dv-arrive', '启明港 · 已停靠 · BR-004', '交付并卸货只提交一次。', 'haven4-arr', implies=D4, primary='act:deliver', on={'act:deliver': 'b4-unloading'},
   fails={'act:deliver': 'b4-save-failed'}, redirect={'delivered4': 'b4-done'})
st('b4-save-failed', 'dv-deliver-failed', '启明港 · 交付保存失败', '货物与余额未变；重试交付只提交一次。', 'haven4-fail', implies=D4, primary='act:deliver',
   labels={'act:deliver': '重试交付'}, on={'act:deliver': 'b4-unloading'}, redirect={'delivered4': 'b4-done'}, reopen='b4-arrive')
for sid, img, why, nxt, title, at, line, cause in (
        ('b4-unloading', 'd-dv-unloading', 'dv-unloading-why', 'b4-offbay', '卸货开始', 'haven4-unl', '货位 1 离架', CAUSE(U['unload-start'])),
        ('b4-offbay', 'd-dv-in-transit', 'dv-in-transit', 'b4-first', '离架未入库', 'haven4-off', '首车入库', CAUSE(U['left-bay-before-warehouse'])),
        ('b4-returning', 'd-dv-returning', 'dv-returning-why', 'b4-done', '最后归位', 'haven4-ret', '搬运车归位', CAUSE(U['warehouse-received-returning']))):
    extra = {'sets': ['delivered4']} if sid == 'b4-unloading' else {}
    st(sid, img, '启明港 · 作业 · ' + title, '「下一时刻」推进卸货。', at, implies=DV, why={'act:depart': [sid + '-why', cause]}, next=nxt, nextLine=line, **extra)
    st(sid + '-why', why, '启明港 · 作业 · %s（按 C）' % title, '只显示当前原因。', at, implies=DV, why={'act:depart': [sid + '-why', cause]}, expire=sid, next=nxt, nextLine=line)
st('b4-first', 'dv-first-received', '启明港 · 作业 · 首车入库', '按 C 的原因按同一规则得出，本帧未按 C。', 'haven4-first', implies=DV, next='b4-returning', nextLine='第二车入库',
   refuse={'act:depart': CAUSE(U['first-eight-received-four-pending'])}, toastRefuse=['act:depart'])
WORKON = {'act:next': 'b4-next-orders', 'tab:F2': 'b4-yard'}
st('b4-done', 'dv-unloaded', '启明港 · 作业 · 已归位', '归位不新增账目。', 'haven4-done', implies=DV, primary='act:next', on=dict(WORKON), reopen='b4-reopened')
st('b4-work', 'dv-work-settled', '启明港 · 作业 · 已归位（回到作业页）', '查看新订单或靠港 F2。', 'haven4-done', implies=DV, primary='act:next', on=dict(WORKON),
   redirect={'reopened': 'b4-reopened'}, reopen='b4-reopened')
F2ON = {'nav:账本': 'b4-ledger', 'nav:委托': 'b4-contract', 'nav:船坞': 'b4-yard', 'tab:F3': 'b4-work'}
def f2(img, here, extra_on=None, extra_refuse=None):
    on = {k: v for k, v in F2ON.items() if k != here}; on.update(extra_on or {})
    ref = dict(F2NAV(img, tuple(on) + (here,)), **{here: '已在这一页'}); ref.update(extra_refuse or {}); return on, ref
on_, ref_ = f2('dv-f2-yard', 'nav:船坞', extra_refuse={'yard:quote': '船坞报价不在本会话'})
st('b4-yard', 'dv-f2-yard', '启明港 · 靠港 F2 · 船坞', '带伤普通 F2 先到船坞，再点账本 5。', 'haven4-done', implies=DV, on=on_, refuse=ref_, reopen='b4-reopened')
on_, ref_ = f2('dv-contract-settled', 'nav:委托', extra_on={'act:next': 'b4-next-orders'})
st('b4-contract', 'dv-contract-settled', '启明港 · 委托 · 本趟委托（已结算）', 'BR-004 已结算。', 'haven4-done', implies=DV, primary='act:next', on=on_, refuse=ref_, reopen='b4-reopened')
on_, ref_ = f2('dv-ledger', 'nav:账本', extra_on={'brs': 'b4-bill', 'hist': 'b4-history'}, extra_refuse={'sp': '售货损益的流水在历史流水'})
st('b4-ledger', 'dv-ledger', '启明港 · 账本 · 最近结算', '最近结算（本页金额为原图）。', 'haven4-ledger', implies=DV, on=on_, refuse=ref_, redirect={'reopened': 'b4-reopened-ledger'},
   reopen='b4-reopened', labels={'brs': '展开BR-004 结算单', 'hist': '展开历史流水'})
on_, ref_ = f2('dv-receipt', 'nav:账本', extra_on={'brs': 'b4-ledger'}, extra_refuse={'sp': '售货损益的流水在历史流水', 'hist': '先收起BR-004 结算单'})
st('b4-bill', 'dv-receipt', '启明港 · 账本 · BR-004 结算单', '报酬与服务费；为 0 的扣项不列。', 'haven4-ledger', implies=DV, on=on_, refuse=ref_, reopen='b4-reopened',
   labels={'brs': '收起BR-004 结算单'})
on_, ref_ = f2('dv-history', 'nav:账本', extra_on={'hist': 'b4-ledger'}, extra_refuse={'sp': '售货损益的流水在历史流水', 'brs': '先收起历史流水'})
st('b4-history', 'dv-history', '启明港 · 账本 · 历史流水', 'BR-004 · 运输 在最上面。', 'haven4-ledger', implies=DV, on=on_, refuse=ref_, reopen='b4-reopened',
   labels={'hist': '收起历史流水'})
on_, ref_ = f2('dv-next-orders', 'nav:委托', extra_refuse=dict({k: '本会话到账本为止' for k in B['hot']['1080']['dv-next-orders'] if k.startswith('order:') or k == 'act:accept'},
                                                               **{'tab:local': '已在本港委托', 'tab:away': '本会话只看本港委托'}))
st('b4-next-orders', 'dv-next-orders', '启明港 · 委托 · 下一单', '本港委托（下一单）。', 'haven4-next', implies=DV, on=on_, refuse=ref_, reopen='b4-reopened')
st('b4-reopened', 'dv-reopened', '启明港 · 退出重进 · 作业页', '已载入；BR-004 不再结算。', 'haven4-reopen', sets=['reopened'], implies=DR, primary='act:next', on=dict(WORKON))
on_, ref_ = f2('dv-reopened-ledger', 'nav:账本', extra_on={'brs': 'b4-bill', 'hist': 'b4-history'}, extra_refuse={'sp': '售货损益的流水在历史流水'})
st('b4-reopened-ledger', 'dv-reopened-ledger', '启明港 · 退出重进 · 账本', '重进后账本不变。', 'haven4-ledger', implies=DR, on=on_, refuse=ref_,
   labels={'brs': '展开BR-004 结算单', 'hist': '展开历史流水'})
NUMS_V = {str(v_) for v_ in list(LG.values()) + [R['net'], R['gross'], R['service'], V['afterCredits']]}
ORIG362 = {k: S[k]['img'] for k in S if k.startswith('b4-') or k in ('s8-done', 'hv-settled')}
