// ART-UI-16 module manufacturing staging-p0 (Claude, MAIN445): the read-only view of the 组件制造 section.
// One pure function. It reads what the engine returned and decides nothing about the rules: a refused quote shows quote.message, a job shows
// status.reason, a result shows result.message. It computes no condition of its own; the only arithmetic is credits - price and
// ready_cycle - cycle, both from the quote it was given. One primary action per state; the reason sits directly above it.
//   input.dock        Session.Dock()
//   input.quote       Session.ManufacturingQuote() of this rebuild (candidate)             { ok, message | event, price, revision }
//   input.status      WFManufacturing::Status(Session.Data()) (candidate)                  { active, id, remaining, ready, cost, canInstall, reason }
//   input.ownedCold   WFShipProfile::OwnedCold(economy)
//   input.credits     Session.Data().credits
//   input.guard       { remote: RemoteServices(), busy: Cargo.Busy(), readOnly: Session.ReadOnly }   (the existing action guard)
//   input.recipe      { input, fee, cycles }: WFManufacturing::Input / Fee / Cycles (candidate constants), for browsing before a quote
//   input.ui          { armed: the quote the player opened or null, retry: 'start' | 'install' | '' after a refused write }
(function (root) {
  const CR = n => (n < 0 ? '−' : '') + Math.abs(n).toLocaleString('en-US') + ' CR';
  function view(input) {
    const Q = input.quote || { ok: false, message: '' }, S = input.status || { active: false }, G = input.guard || {}, U = input.ui || {}, R = input.recipe;
    const free = G.remote === true && G.busy !== true && G.readOnly !== true;
    // the wording of the existing guard reasons: ClientHUD (busy, not in a service view) and the session (protected save)
    const guardReason = G.busy === true ? '等待装卸完成。' : G.remote !== true ? '停靠后在驾驶或站点服务界面操作。' : G.readOnly === true ? '存档已保护。' : '';
    const out = { shown: true, title: '冷链组件', state: '', rows: [], reason: '', primary: null, secondary: null, phase: '' };
    if (S.active === true) {
      out.phase = S.ready ? 'ready' : 'making'; out.state = S.ready ? '已完工' : '制造中 · 还需完成 ' + S.remaining + ' 段航程';
      // as the installed processing panel: the reason is shown when finished or away; while making at 启明港 the state line already says it
      out.reason = S.reason ? ((S.ready || input.dock !== 'haven') ? S.reason : '') : guardReason;
      out.primary = { id: 'install', label: U.retry === 'install' ? '重试安装' : '安装冷链组件', enabled: S.canInstall === true && free };
      return out;
    }
    if (input.ownedCold === true) {
      if (input.dock !== 'haven') return { shown: false };
      out.phase = 'owned'; out.state = '已拥有'; out.primary = { id: 'goto-profile', label: '前往配置切换', enabled: true }; return out;
    }
    if (input.dock !== 'haven') return { shown: false };
    if (U.armed && U.armed.ok === true) {
      const E = U.armed.event; out.phase = 'quoted';
      out.rows = [['自备配件', E.input_units + ' U'], ['制造费', CR(E.fee)], ['工期', (E.ready_cycle - E.cycle) + ' 段航程'], ['付款后余额', CR(input.credits - U.armed.price)]];
      out.reason = guardReason; out.primary = { id: 'confirm', label: U.retry === 'start' ? '重试制造' : '确认制造', enabled: free }; out.secondary = { id: 'cancel', label: '取消报价', enabled: true }; return out;
    }
    out.phase = 'browse'; out.rows = [['自备配件', R.input + ' U'], ['制造费', CR(R.fee)], ['工期', R.cycles + ' 段航程 · 启明港安装']];
    out.reason = Q.ok === true ? guardReason : (Q.message || ''); out.primary = { id: 'quote', label: '查看制造报价', enabled: Q.ok === true && free }; return out;
  }
  root.viewManufacturing = view; if (typeof module !== 'undefined') module.exports = { view, CR };
})(typeof window !== 'undefined' ? window : globalThis);
