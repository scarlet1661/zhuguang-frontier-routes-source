// ART-UI-17 supply agreement source-p1 (Claude, MAIN505): stateless adapter from one native frame (snapshots-for-claude.json / initial-offers.json)
// to the F2 委托 card. It computes no money, no progress and no rule: every number is a field of the frame, every fixed word a literal of the current
// engineering source (located in supply-p1.json words) or of the MAIN505 copy (contractOnly). Page-side flag `ui.failedAccept` stands for the existing
// FailedAcceptOrder == OrderPreview state after a refused write (the snapshot itself is unchanged by a refusal - native check).
const cr = n => n + ' CR';                                                         // CR298: "%d CR"
function adaptSupply(frame, names, ui) {
  const o = frame.offer || {}, s = o.supply || {}, inv = o.invoice || {}, gaps = [], has = v => v !== undefined && v !== null;
  const agreement = Object.keys(s).length > 0, done = !!s.rewardPaid, available = frame.stage === 'available', active = !!o.active;
  if (agreement && s.total !== 3) gaps.push('supply.total is not 3: the engineering row text fixes 3');
  const con = (names.contracts || {})[o.id] || {};
  const origin = has(frame.originName) ? frame.originName : (names.places || {})[con.origin];
  const dest = has(frame.destinationName) ? frame.destinationName : (names.places || {})[o.destination];
  const rows = [];
  if (!done) {
    if (agreement) rows.push(['供货批次', '第 ' + s.batch + ' / 3 批']);
    if (has(o.units)) rows.push(['货量', o.units + ' U']); else gaps.push('offer.units');
    if (origin && dest) rows.push(['路线', origin + ' → ' + dest]); else gaps.push('route names');
    if (has(inv.net)) rows.push([o.settled ? '已结算净收入' : '本批净收入上限', cr(inv.net)]); else gaps.push('offer.invoice.net');
    if (agreement && s.batch === 3) { if (has(inv.completion_bonus)) rows.push(['其中履约奖励', cr(inv.completion_bonus)]); else gaps.push('offer.invoice.completion_bonus'); }
    else if (agreement) rows.push(['完成三批奖励', cr(s.completionReward)]);
  } else {
    const L = frame.business && frame.business.latest;                              // the committed receipt of batch 3 (ledger), never the offer preview
    if (L && L.order === o.id && has(L.net) && has(L.completion_bonus)) rows.push(['本批实收', cr(L.net)], ['其中履约奖励', cr(L.completion_bonus)]);
    else gaps.push('business.latest of the final batch');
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
  } else if ((frame.stage === 'settled' || o.settled) && frame.canNext) primary = { action: 'act:next', caption: '查看新订单', enabled: true };
  return { midTitle: available ? '委托' : '本趟委托', tabs: available, listRow: [o.name || '', ''], heading: o.name || '', status, rows, cause, primary, gaps, dock: (names.places || {})[frame.dock] || null };
}
if (typeof module !== 'undefined') module.exports = { adaptSupply };
