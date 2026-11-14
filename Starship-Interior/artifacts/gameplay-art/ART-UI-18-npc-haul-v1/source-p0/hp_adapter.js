// ART-UI-18 NPC haul source-p0 (Claude, MAIN507): stateless adapter from one native FWayfarerShipyardPanel::Read frame to the F2 船坞 > 船队 card.
// No rule, no money computation, no progress: every number is a panel field; every fixed word a located literal of the current engineering source
// (haul-p0.json words) except the one listed new label 船况. The selected ship is page state (FleetSelection463); the panel guard / feedback are shown
// once, right above the actions they concern. Missing panel fields stay explicit gaps (never inferred from messages).
// items: [label, value] rows and {line} text lines, in display order.
const cr = n => n + ' CR';                                                         // CR298: "%d CR"
const ROUTE = '启明港 → 远望站 → 启明港';
function condition(ship) {                                                         // installed yard words (Workbench298 Yard341), fields only
  const d = ship && ship.condition && ship.condition.ship_drive; if (!d || !d.port_drive || !d.starboard_drive) return null;
  const sides = [['左', d.port_drive], ['右', d.starboard_drive]].filter(([, s]) => s.capacity < 1 || s.breached || s.patched);
  if (!sides.length) return [['船况', '推进系统完好']];
  return sides.map(([n, s]) => [n + '推进机组', (s.patched ? '临修后可用推力' : '可用推力') + ' ' + Math.round(s.capacity * 100) + '%']);
}
function adaptHaul(frame, names, ui) {
  const P = frame.panel || {}, fleet = P.fleet || {}, ships = fleet.ships || {}, H = P.haul || {}, Q = P.quote || null, gaps = [], items = [], buttons = [];
  const ids = Object.keys(ships).sort(), vessel = id => (names.vessels || {})[(ships[id] || {}).model] || id;
  const sel = ui.selected && ships[ui.selected] ? ui.selected : (H.target && ships[H.target] ? H.target : ids.find(i => i !== fleet.active) || fleet.active);
  const assigned = id => !!H.active && H.target === id, active = sel === fleet.active, ready = H.phase === 'ready';
  const list = ids.map(id => ({ id, text: vessel(id) + (id === fleet.active ? '  当前驾驶' : assigned(id) ? (ready ? '  待结算' : '  代运中') : ''), selected: id === sel }));
  const ship = ships[sel] || {}; let status = '';
  const cause = P.reason || P.feedback || '';                                       // Read.reason first, then Read.feedback: one line above the actions
  const dockName = (names.places || {})[active ? frame.dock : ship.port] || null;
  if (P.quoted && Q) {
    if (Q.action === 'haul_dispatch') {
      items.push({ line: ROUTE }, ['派遣费', cr(H.fee)], ['预计净收入', cr(H.net)], ['付款后余额', cr(Q.afterCredits)], { line: '完成 2 段航程后返港；期间不能驾驶这艘船。' });
      buttons.push({ action: 'shipyard:confirm', caption: P.feedback ? '重试' : '确认派遣', enabled: !!P.canConfirm, primary: true });
    } else if (Q.action === 'haul_collect') {
      items.push(['本次实收', cr(H.payout)]); buttons.push({ action: 'shipyard:confirm', caption: P.feedback ? '重试' : '确认结算', enabled: !!P.canConfirm, primary: true });
    } else gaps.push('quote.action ' + Q.action + ' is not a haul action');
    buttons.push({ action: 'shipyard:cancel', caption: '取消', enabled: true, primary: false });
  } else if (active) {
    if (dockName) items.push(['停靠', dockName]); status = '当前驾驶';
  } else if (assigned(sel)) {
    status = ready ? '已返港，待结算' : H.phase === 'returning' ? '返航中' : '运输中';
    if (ready && dockName) items.push(['停靠', dockName]);
    items.push({ line: ROUTE });
    if (!ready) items.push(['返港还需', H.remaining + ' 段航程']);
    else { items.push(['返港报酬', cr(H.payout)]); buttons.push({ action: 'fleet:haul-collect', caption: '结算代运', enabled: !P.reason, primary: true }); gaps.push('collect: HaulQuote ok / message is not in the panel (engineering reads Session.HaulQuote)'); }
  } else {
    if (dockName) items.push(['停靠', dockName]);
    const c = condition(ship); if (c) items.push(...c); else gaps.push('ship condition');
    const L = H.latest || {};
    if (L.target === sel && L.delta !== undefined) items.push(['上趟代运实收', cr(L.delta)]);
    else items.push({ line: ROUTE }, ['委托货运', H.units + ' U']);
    buttons.push({ action: 'fleet:haul', caption: '查看代运报价', enabled: !P.reason, primary: true }, { action: 'fleet:quote', caption: '换船', enabled: !P.reason, primary: false });
    gaps.push('dispatch / switch: HaulQuote / VesselQuote ok and message are not in the panel (engineering reads the session directly)');
  }
  return { heading: vessel(sel), selected: sel, list, status, items, cause, buttons, gaps, dock: (names.places || {})[frame.dock] || null };
}
if (typeof module !== 'undefined') module.exports = { adaptHaul };
