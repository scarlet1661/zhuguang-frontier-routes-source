// ART-UI-17 supply agreement source-p2 (Claude, MAIN506; from p1): stateless adapter from one native frame to the F2 委托 card. It computes no money,
// progress or rule: every number is a frame field, every fixed word a located literal of the current engineering source or of the MAIN505 copy.
// P2 closes MAIN506: E506-01 / D1 risk + storage + destination before acceptance (WFSecurity::Grade / Reason ported word for word, threshold asserted
// against the source), D6 the order list keeps tier / units / net, D7 destination only (no full route), D2 reward directly below the batch net, D3 / D5
// completion 三批已完成 + 本批实收 / 其中履约奖励 only from the MATCHING committed receipt, otherwise the money is hidden (gap). `ui.failedAccept` is the
// existing page state FailedAcceptOrder == OrderPreview after a refused write (UI state, not a snapshot field).
const cr = n => n + ' CR';                                                         // CR298: "%d CR"
const grade = r => !r || !r.tier ? null : r.tier === 3 ? 'Ⅲ 高危' : r.tier === 2 ? 'Ⅱ 警戒' : 'Ⅰ 常规';                      // WFSecurity::Grade
const reason = r => { const v = (r.declared || 0) >= 2500; return r.exposure === 2 ? (v ? '无人区，高值货物' : '航线经过无人区') : r.exposure === 1 ? (v ? '巡逻稀疏，高值货物' : '沿线巡逻稀疏') : (v ? '货物价值高' : '沿线有巡逻'); };   // WFSecurity::Reason
function adaptSupply(frame, names, ui) {
  const o = frame.offer || {}, s = o.supply || {}, inv = o.invoice || {}, risk = o.security || {}, gaps = [], has = v => v !== undefined && v !== null;
  const agreement = Object.keys(s).length > 0, done = !!s.rewardPaid, available = frame.stage === 'available', active = !!o.active;
  if (agreement && s.total !== 3) gaps.push('supply.total is not 3: the engineering row text fixes 3');
  const dest = has(frame.destinationName) ? frame.destinationName : (names.places || {})[o.destination];
  const rows = [];                                                                  // [label, value] or {line}
  if (!done) {
    if (dest) rows.push(['去向', dest]); else gaps.push('destination name');
    if (agreement) rows.push(['供货批次', '第 ' + s.batch + ' / 3 批']);
    if (has(o.units)) rows.push(['货量', o.units + ' U']); else gaps.push('offer.units');
    if (has(o.cold)) rows.push(['储运', o.cold ? '冷藏' : '常温']);
    if (available && grade(risk)) {                                                // material risk before acceptance only (MAIN506 riskMapping)
      rows.push(['航线风险', grade(risk)]);
      if (o.driveAtRisk && o.selectable) rows.push({ line: '推进舱可能中弹，临修只能恢复部分推力。' });
      if (risk.premium > 0) rows.push({ line: reason(risk) + '，报酬含 ' + risk.premium + ' CR 风险津贴。' });
    }
    if (has(inv.net)) rows.push([o.settled ? '已结算净收入' : '本批净收入上限', cr(inv.net)]); else gaps.push('offer.invoice.net');
    if (agreement && s.batch === 3) { if (has(inv.completion_bonus)) rows.push(['其中履约奖励', cr(inv.completion_bonus)]); else gaps.push('offer.invoice.completion_bonus'); }
    else if (agreement) rows.push(['完成三批奖励', cr(s.completionReward)]);
  } else {
    const L = frame.business && frame.business.latest;                              // only the committed receipt of THIS final batch
    if (L && L.order === o.id && has(L.net) && has(L.completion_bonus)) rows.push(['本批实收', cr(L.net)], ['其中履约奖励', cr(L.completion_bonus)]);
    else gaps.push('matching final receipt: business.latest is ' + (L ? (L.id || '?') + ' / ' + (L.order || '?') : 'absent') + ', not ' + o.id + ' - money hidden');
  }
  const status = done ? '三批已完成' : active ? '已接单' : '';
  let primary = null, cause = '';
  if (available && !done) {
    primary = { action: 'act:accept', caption: ui.failedAccept ? '重试接单' : '接取委托', enabled: !!o.acceptable && frame.canAccept !== false };
    if (ui.failedAccept) cause = '接单未保存，委托未生效。'; else if (!o.acceptable && o.acceptReason) cause = o.acceptReason;
  } else if (active) {
    if (frame.canLoad) primary = { action: 'act:load', caption: '一键装货', enabled: true };
    else if (frame.canDeliver) primary = { action: 'order:delivery', caption: '查看交付   F1', enabled: true };   // the payment itself is only F1 helm:deliver
    else primary = { action: 'order:work', caption: '看装货   F3', enabled: true };
  } else if (!done && (frame.stage === 'settled' || o.settled) && frame.canNext) primary = { action: 'act:next', caption: '查看新订单', enabled: true };
  else if (done && frame.stage === 'settled' && frame.canNext) primary = { action: 'act:next', caption: '查看新订单', enabled: true };
  // order list (D6): browsing lists the row with tier / units / net like every other order; otherwise the installed name line
  const tierMark = risk.tier === 3 ? 'Ⅲ　' : risk.tier === 2 ? 'Ⅱ　' : '';
  const list = available ? { header: ['可选委托', '货量 / 上限 CR'], row: [tierMark + (o.name || ''), o.units + ' U     ' + inv.net] } : { line: o.name || '' };
  return { midTitle: available ? '委托' : '本趟委托', tabs: available, list, heading: o.name || '', status, rows, cause, primary, gaps, dock: (names.places || {})[frame.dock] || null };
}
if (typeof module !== 'undefined') module.exports = { adaptSupply };
