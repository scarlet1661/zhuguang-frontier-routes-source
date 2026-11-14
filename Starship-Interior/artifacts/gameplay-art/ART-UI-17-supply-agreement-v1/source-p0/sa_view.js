// ART-UI-17 supply agreement source-p0 (Claude, MAIN504): display model of the three-batch supply agreement on the existing F2 委托 page.
// A layout / state PROPOSAL, not a rule: it computes no price, quantity, route or reward. Every value comes from `fields` as given; a null field
// hides its row. The batch count 3 is the contract's design constant. Phases are the six states of the contract plus 'arrived' (docked at the
// destination, before the delivery write) and 'delivered' (a batch settled, the next one not taken - the player may do any other business).
// Fixed words are installed literals (WayfarerWorkbench298.inl / WayfarerView.cpp / ClientHUD / Session) except the few listed in NEW_COPY.
const BATCHES = 3;
const NEW_COPY = ['长期供货', '批次', '第 ', ' 批', '路线', '接本批', '查看下一批', '履约奖励 · 三批完成后', '已结算履约奖励', '已交付', '三批已完成'];   // '第 ' + k + ' / 3' + ' 批' = 第 k / 3 批
const cr = n => n + ' CR';                                                     // CR298: "%d CR", no thousands separator
const known = v => v !== null && v !== undefined && v !== '';
function viewSupply(s) {
  const f = s.fields || {}, k = s.batch, net = (f.net || [])[k - 1], settled = s.phase === 'delivered' || s.phase === 'completed';
  const active = ['accepted', 'transit', 'arrived'].includes(s.phase), gaps = [];
  // completed shows the result only (its status line says the batch count once; quantity / route no longer decide anything)
  const done = s.phase === 'completed', rows = done ? [] : [['批次', '第 ' + k + ' / ' + BATCHES + ' 批']];
  if (!done) { if (known(f.units)) rows.push(['货量', f.units + ' U']); else gaps.push('units'); }
  if (!done) { if (known(f.origin) && known(f.destination)) rows.push(['路线', f.origin + ' → ' + f.destination]); else gaps.push('route'); }
  if (known(net)) rows.push([settled ? '已结算净收入' : '净收入上限', cr(net)]); else gaps.push('batchNet');
  // the completion reward is never shown as paid before the third batch is settled
  if (known(f.reward)) rows.push([s.phase === 'completed' ? '已结算履约奖励' : '履约奖励 · 三批完成后', cr(f.reward)]); else gaps.push('reward');
  const status = { accepted: '已接单', transit: '货物仍在船上，未交付', delivered: '已交付', completed: '三批已完成' }[s.phase] || '';
  let primary = null, cause = '';
  if (s.phase === 'terms') { primary = { action: 'supply:accept', caption: s.failed.accept ? '重试接单' : '接本批', enabled: true }; if (s.failed.accept) cause = '接单未保存，委托未生效。'; }
  else if (s.phase === 'accepted') primary = { action: 'act:load', caption: '一键装货', enabled: true };
  else if (s.phase === 'transit') { primary = { action: 'act:deliver', caption: '卸货并结算', enabled: false }; cause = '停靠后在驾驶或站点服务界面操作。'; }
  else if (s.phase === 'arrived') { primary = { action: 'act:deliver', caption: s.failed.deliver ? '重试交付' : '卸货并结算', enabled: true }; if (s.failed.deliver) cause = '交付保存失败，货物和余额未变。'; }
  else if (s.phase === 'delivered') primary = { action: 'supply:next-batch', caption: '查看下一批', enabled: true };
  else if (s.phase === 'completed') primary = { action: 'act:next', caption: '查看新订单', enabled: true };
  const name = known(f.name) ? f.name : '长期供货';
  // the list row is the selected selector: batch, quantity and income are said once, in the detail (MAIN295 rule; UI-16 lesson)
  return { midTitle: active ? '本趟委托' : '委托', tabs: !active, listRow: [name, ''], heading: name, status, rows, cause, primary, gaps };
}
if (typeof module !== 'undefined') module.exports = { viewSupply, NEW_COPY, BATCHES };
