// ART-UI-16 module manufacturing staging-p2 (Claude): pure display adapter over the engineering panel snapshot.
// Input: ONE object as FWayfarerManufacturingPanel::Read returns it (Tools/Manufacturing446/WayfarerManufacturingPanel.cpp):
//   owned, active, quoted, canAct, parts, feedback, phase, reason, action, caption, and by phase
//   inputUnits, fee, arrivals, afterCredits (browse / quote) or job, remaining, factoryCost (working / ready).
// Output: what the page draws. The adapter holds no state and no rule. It never computes a term, a fee, a balance, a remaining count or a retry
// count: every number it prints is a number of the snapshot, every caption and reason is the snapshot's string, and a field that is absent
// gives no row. The fixed words below are the literals of the engineering page (Tools/Manufacturing446/WayfarerManufacturing446.inl).
(function (root) {
  const has = (v, k) => v != null && Object.prototype.hasOwnProperty.call(v, k) && v[k] !== null && v[k] !== undefined, int = (v, k) => has(v, k) && Number.isInteger(v[k]), str = (v, k) => has(v, k) && typeof v[k] === 'string' ? v[k] : '';
  const CR = n => n + ' CR';                                               // CR298: "%d CR"
  function adapt(view) {
    const V = view || {}, phase = str(V, 'phase'), out = { phase, heading: '冷链组件', state: '', midRows: [], rows: [], note: '', cause: '', primary: null, secondary: null, job: int(V, 'job') ? V.job : null };
    if (V.owned === true) { out.state = '已拥有'; out.primary = { action: 'module:profile', caption: '查看船舶专长', enabled: true }; return out; }
    if (V.active === true) { out.state = phase === 'ready' ? '已完工' : int(V, 'remaining') ? '还需完成 ' + V.remaining + ' 段航程' : ''; }
    else {
      if (int(V, 'parts')) out.midRows.push(['自营工程配件', V.parts + ' U']);
      if (int(V, 'inputUnits')) out.rows.push(['自备配件', V.inputUnits + ' U']);
      if (int(V, 'fee')) out.rows.push(['制造费', CR(V.fee)]);
      out.note = '完成两段航程后，回启明港空舱安装。';
      if (V.quoted === true && int(V, 'afterCredits')) out.rows.push(['付款后余额', CR(V.afterCredits)]);
    }
    // one cause beside the action: the feedback of the last refused action, else the guard / rule reason; the engineering page leaves out the
    // sentence 组件制造中。 while working, because the state line already says it
    const cause = str(V, 'feedback') || str(V, 'reason'); out.cause = phase === 'working' && cause === '组件制造中。' ? '' : cause;
    if (str(V, 'action') && str(V, 'caption')) out.primary = { action: V.action, caption: V.caption, enabled: V.canAct === true };
    if (V.quoted === true) out.secondary = { action: 'module:cancel', caption: '取消报价', enabled: true };
    return out;
  }
  root.adaptManufacturingPanel = adapt; if (typeof module !== 'undefined') module.exports = { adapt };
})(typeof window !== 'undefined' ? window : globalThis);
