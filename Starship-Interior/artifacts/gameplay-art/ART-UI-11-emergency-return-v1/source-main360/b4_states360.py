# ART-UI-11 MAIN360 (Claude): chapter six, BR-004 边境补给 12 U 到启明港 → 交付（保存失败 → 重试）→ 8 + 4 U 卸货（离架 / 入库 / 归位）→ F2 船坞 →
# 账本, on the CPU-measured values and on-screen texts of Delivery360/native-values-for-claude.json (V; exec'd by ss_html.py with st, card,
# MONEY, V). No Shipping capture exists yet and old captures keep their numbers, so every state is a text card in few words; card buttons
# reuse the session controls (commit once, the 写盘失败一次 switch, 启航 C reasons). Amounts come only from V.
R, LG = V['receipt'], V['ledger']['valuesCR']; SN = {s_['name']: s_ for s_ in V['states']}
def has(state, *texts): return all(t_ in SN[state]['texts'] for t_ in texts)
# ---- the measured facts these cards repeat (any change in the file stops the build)
assert V['contract'] == {'id': 'BR-004', 'name': '边境补给', 'from': 'relay', 'to': 'haven', 'units': 12, 'departureCycle': 10, 'arrivalCycle': 11}
assert (R['gross'], R['service'], R['net'], V['beforeCredits'], V['afterCredits']) == (1200, 70, 1130, 4943, 6073) and V['passed'] and V['cpuOnly'] and not V['gpuVerified']
assert has('arrived', '停靠', '启明港', '货舱', '12 / 24 U', '交付并卸货', '已停靠 · 可卸货结算') and SN['arrived']['credits'] == 4943
assert has('delivery-save-failed', '重试交付', '保存失败 · 航行暂停', '交付保存失败，货物和余额未变。') and SN['delivery-save-failed']['credits'] == 4943 and SN['delivery-save-failed']['bayUnits'] == [8, 4, 0, 0, 0]
U = {k: SN[k] for k in ('unload-start', 'left-bay-before-warehouse', 'first-eight-received-four-pending', 'warehouse-received-returning', 'unload-complete')}
assert [(u['bayUnits'][:2], u['pendingUnits'], u['received'], u['busy']) for u in U.values()] == [([8, 4], 12, 0, True), ([0, 4], 12, 0, True), ([0, 4], 4, 8, True), ([0, 0], 0, 12, True), ([0, 0], 0, 12, False)]
assert all(u['credits'] == 6073 for u in U.values())
assert has('unload-start', '本次卸货', '空车取货', '还要卸 12 U  ·  2 个货位', '货位 1     8 U', '货位 2     4 U', '在船   12 / 24 U', '结算 +1130 CR · 卸货中')
assert SN['unload-departure-blocked']['refusal'] == '还要卸 12 U。' and SN['left-bay-before-warehouse']['refusal'] == '还要卸 12 U。'
assert has('left-bay-before-warehouse', '载货入库', '还要卸 12 U  ·  2 个货位', '在船   4 / 24 U')
assert has('first-eight-received-four-pending', '空车返回', '还要卸 4 U  ·  1 个货位', '在船   4 / 24 U')
assert has('warehouse-received-returning', '搬运车归位中', '已入库 12 U', '在船   0 / 24 U') and SN['warehouse-received-returning']['refusal'] == '搬运车归位后可启航。'
assert has('unload-complete', '装卸', '已归位', '已入库 12 U', '交付完成 · +1130 CR')
assert has('f2-default-yard', '船况检测', '右推进机组', '临修后可用推力 83%', '右推进舱装甲', '破口') and SN['f2-default-yard']['dockSection'] == 'yard'
assert has('ledger', '最近结算', '展开BR-004 结算单', '展开历史流水') and LG == {'委托净收': 1130, '售货损益': 72, '维修支出': 0, '已实现': 1202, '期间净变动': 1202, '当前余额': 6073, '当前在船成本': 0}
assert has('ledger-history', 'BR-004 · 运输', '+1130 CR', '抵达 启明港', '收起历史流水')
# ---- the money rows of this chapter (from V only)
P11 = '启明港 · 第 %d 周期 · 已停靠' % V['contract']['arrivalCycle']; CB, CA = '%d CR' % V['beforeCredits'], '%d CR' % V['afterCredits']
NET = 'BR-004 实收 %d CR（报酬 %d − 服务费 %d）' % (R['net'], R['gross'], R['service'])
MONEY.update({
    'haven4-arr': {'port': P11, 'credits': CB, 'cargo': '边境补给 12 U（货位 1 / 2：8 + 4 U）', 'deal': 'BR-004 · 交付并卸货'},
    'haven4-fail': {'port': P11, 'credits': CB, 'cargo': '边境补给 12 U（货位 1 / 2：8 + 4 U）', 'deal': '交付保存失败：货物、余额与账本不变'},
    'haven4-unl': {'port': P11, 'credits': CA, 'cargo': '在船 12 U · 待卸 12 U', 'deal': NET},
    'haven4-off': {'port': P11, 'credits': CA, 'cargo': '货位 1 已离架：在船 4 U · 待卸仍 12 U', 'deal': NET},
    'haven4-first': {'port': P11, 'credits': CA, 'cargo': '首车入库 8 U：在船 4 U · 待卸 4 U', 'deal': NET},
    'haven4-ret': {'port': P11, 'credits': CA, 'cargo': '入库 12 U · 待卸 0 · 搬运车归位中', 'deal': NET},
    'haven4-done': {'port': P11, 'credits': CA, 'cargo': '空舱（已入库 12 U）', 'deal': NET + '；归位不新增账目'},
    'haven4-ledger': {'port': P11, 'credits': CA, 'cargo': '空舱', 'deal': '最近结算：BR-003 结算后至 BR-004'},
})
D4 = ['accR', 'loadR', 'depR']; DV = D4 + ['delivered4']
C_ = lambda why: {'refuse': {'act:depart': why}, 'cardActions': [['启航 C', 'act:depart']]}
card('b4-arrive', '启明港 · 已停靠 · BR-004', '已停靠 · 可卸货结算', ['停靠 启明港 · 货舱 12 / 24 U'], 'haven4-arr', implies=D4, primary='act:deliver',
     cardActions=[['交付并卸货', 'act:deliver']], on={'act:deliver': 'b4-unloading'}, fails={'act:deliver': 'b4-save-failed'}, redirect={'delivered4': 'b4-done'})
card('b4-save-failed', '启明港 · 交付保存失败 · BR-004', '保存失败 · 航行暂停', ['交付保存失败，货物和余额未变。'], 'haven4-fail', implies=D4, primary='act:deliver',
     labels={'act:deliver': '重试交付'}, cardActions=[['重试交付', 'act:deliver']], on={'act:deliver': 'b4-unloading'}, redirect={'delivered4': 'b4-done'})
card('b4-unloading', '启明港 · 卸货 · 开始', '本次卸货 · 空车取货', ['还要卸 12 U · 2 个货位', '● 货位 1　8 U　　○ 货位 2　4 U'], 'haven4-unl', sets=['delivered4'], implies=DV,
     next='b4-offbay', nextLine='货位 1 离架', **C_('还要卸 12 U。'))
card('b4-offbay', '启明港 · 卸货 · 离架未入库', '本次卸货 · 载货入库', ['还要卸 12 U · 2 个货位', '在船 4 / 24 U'], 'haven4-off', implies=DV, next='b4-first', nextLine='首车入库',
     **C_('还要卸 12 U。'))
card('b4-first', '启明港 · 卸货 · 首车入库', '本次卸货 · 空车返回', ['还要卸 4 U · 1 个货位', '在船 4 / 24 U'], 'haven4-first', implies=DV, next='b4-returning', nextLine='第二车入库')
card('b4-returning', '启明港 · 卸货 · 全数入库', '本次卸货 · 搬运车归位中', ['已入库 12 U', '在船 0 / 24 U'], 'haven4-ret', implies=DV, next='b4-done', nextLine='搬运车归位',
     **C_('搬运车归位后可启航。'))
card('b4-done', '启明港 · 作业 · 已归位', '装卸 · 已归位', ['已入库 12 U · 在船 0 / 24 U'], 'haven4-done', implies=DV, cardActions=[['靠港 F2', 'tab:F2']], on={'tab:F2': 'b4-yard'},
     refuse={'act:depart': '本会话先看账本'})
card('b4-yard', '启明港 · 靠港 F2 · 船坞', '船况检测', ['右推进机组 · 临修后可用推力 83%', '右推进舱装甲 · 破口'], 'haven4-done', implies=DV, cardActions=[['账本 5', 'nav:账本']],
     on={'nav:账本': 'b4-ledger', 'tab:F3': 'b4-done'})
LEDGER = ['委托净收 %d CR · 售货损益 %d CR · 维修支出 %d CR · 已实现 %d CR' % (LG['委托净收'], LG['售货损益'], LG['维修支出'], LG['已实现']),
          '期间净变动 %d CR · 当前余额 %d CR · 当前在船成本 %d CR' % (LG['期间净变动'], LG['当前余额'], LG['当前在船成本'])]
card('b4-ledger', '启明港 · 账本 · 最近结算', '最近结算', LEDGER, 'haven4-ledger', implies=DV, measured=True, cardActions=[['展开历史流水', 'hist']],
     on={'hist': 'b4-history', 'nav:船坞': 'b4-yard', 'tab:F3': 'b4-done'})
card('b4-history', '启明港 · 账本 · 历史流水', '最近结算 · 历史流水', ['BR-004 · 运输　+%d CR' % R['net'], '抵达 启明港'], 'haven4-ledger', implies=DV, measured=True,
     cardActions=[['收起历史流水', 'hist']], on={'hist': 'b4-ledger', 'nav:船坞': 'b4-yard', 'tab:F3': 'b4-done'})
NUMS_V = {str(v_) for v_ in list(LG.values()) + [R['net'], V['afterCredits']]}
