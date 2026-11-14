// ART-UI-18 NPC haul source-p1-r1 (Claude, MAIN508 attempt 2; from source-p1): reads the contract's planned panel.fleetOffers path. From p1: stateless adapter from one native FWayfarerShipyardPanel::Read frame to the F2
// 船坞 > 船队 card. No rule, no money computation, no progress: every number is a panel field; every fixed word a located literal of the current
// engineering source (haul-p1.json words) except the listed new label 船况.
// MAIN508: 本次应收 before / during a refused settlement, 上趟代运实收 only after success; a button is enabled ONLY by its own executable field
// (haul-p1.json actionFields) - a missing field disables it and is reported, an empty shared reason is never taken as permission; confirm keeps
// 派遣费 / 返港报酬 / 预计净收入 / 付款后余额; browse keeps 预计净收入; 换船 stays the fleet primary; transit hides money; the shared guard shows once.
// items: [label, value] rows and {line, big} text lines, in the engineering display order (WayfarerShipyard463.inl).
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
  const ship = ships[sel] || {};
  const cause = P.reason || P.feedback || '';                                       // one shared line above the actions, never repeated per action
  const dockName = (names.places || {})[active ? frame.dock : ship.port] || null;
  // r1 (contract main508 plannedActionOfferInterface): an unquoted action is enabled ONLY by panel.fleetOffers[shipId].<dispatch|collect|switch>.ok === true
  // and no common guard (panel.reason); its own message sits right above that button; an absent offer disables the action and is listed as a tooling gap
  const field = (action) => {
    if (action === 'shipyard:confirm') return { enabled: !!P.canConfirm };
    if (action === 'shipyard:cancel') return { enabled: true };
    const key = { 'fleet:haul': 'dispatch', 'fleet:quote': 'switch', 'fleet:haul-collect': 'collect' }[action];
    const offer = ((P.fleetOffers || {})[sel] || {})[key];
    if (!offer || typeof offer.ok !== 'boolean') { gaps.push(action + ': panel.fleetOffers["' + sel + '"].' + key + ' absent (planned interface, not installed) - disabled'); return { enabled: false }; }
    return { enabled: offer.ok === true && !P.reason, note: !P.reason && offer.ok !== true && offer.message ? offer.message : '' };
  };
  const btn = (action, caption, primary) => buttons.push(Object.assign({ action, caption, primary }, field(action)));
  if (!assigned(sel) || ready) { if (dockName) items.push(['停靠', dockName]); }
  if (active) items.push({ line: '当前驾驶', big: true });
  else if (assigned(sel)) {
    items.push({ line: ROUTE, big: true }, { line: ready ? '已返港，待结算' : H.phase === 'returning' ? '返航中' : '运输中', big: true });
    if (!ready) items.push(['返港还需', H.remaining + ' 段航程']);                 // transit: money hidden (MAIN508 allows)
    else if (!P.quoted) { items.push(['返港报酬', cr(H.payout)]); btn('fleet:haul-collect', '结算代运', true); }
  } else if (!P.quoted) {
    const c = condition(ship); if (c) items.push(...c); else gaps.push('ship condition');
    const L = H.latest || {};
    if (L.target === sel && L.delta !== undefined) items.push(['上趟代运实收', cr(L.delta)]);   // only after a committed settlement
    items.push({ line: ROUTE, big: true }, ['委托货运', H.units + ' U'], ['预计净收入', cr(H.net)]);
    btn('fleet:quote', '换船', true); btn('fleet:haul', '查看代运报价', false);
  }
  if (P.quoted && Q) {
    if (Q.action === 'haul_dispatch') {
      items.push({ line: ROUTE, big: true }, ['派遣费', cr(H.fee)], ['返港报酬', cr(H.payout)], ['预计净收入', cr(H.net)], ['付款后余额', cr(Q.afterCredits)], { line: '完成 2 段航程后返港；期间不能驾驶这艘船。' });
      btn('shipyard:confirm', P.feedback ? '重试' : '确认派遣', true);
    } else if (Q.action === 'haul_collect') {
      items.push(['本次应收', cr(H.payout)]);                                       // not received yet: 本次应收, also while the write is refused
      btn('shipyard:confirm', P.feedback ? '重试' : '确认结算', true);
    } else gaps.push('quote.action ' + Q.action + ' is not a haul action');
    btn('shipyard:cancel', '取消', false);
  }
  return { heading: vessel(sel), selected: sel, list, items, cause, buttons, gaps, dock: (names.places || {})[frame.dock] || null };
}
if (typeof module !== 'undefined') module.exports = { adaptHaul };
