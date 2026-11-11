// ART-UI-16 module manufacturing staging-p0 (Claude, MAIN445): AUTHOR STAND-IN for the isolated engineering candidate.
// A line-by-line port of Tools/Manufacturing445/candidate (WayfarerManufacturing.cpp, WayfarerSessionManufacturing.cpp, the profile quote of
// WayfarerShipProfile.cpp, the summary of WayfarerBusiness.cpp) so the sample can be clicked. It is NOT the game and decides nothing for it:
// the page draws only what quote() / status() and the action results return. Every message below is asserted to exist in the candidate source.
// State D: { credits, stage, dock, lastPort, cycle, industry, processingJob, hold:{parts:{units,cost}, other:{units,cost}}, holdLevel,
//            manufacturing:{next_id, job}, ledger:[], schema }
(function (root) {
  const INPUT = 4, FEE = 150, CYCLES = 2, SCHEMA = 18, PORT = 'haven';
  const reject = m => ({ ok: false, message: m }), clone = o => JSON.parse(JSON.stringify(o)), same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  const units = D => D.hold.parts.units + D.hold.other.units, occupied = D => D.manufacturing.job !== null, open = D => D.stage === 'available' || D.stage === 'settled';
  const ownedCold = D => D.ledger.some(r => (r.kind === 'ship_fit' && r.purchase) || r.kind === 'module_fit');
  const current = D => { let p = 'freight'; for (const r of D.ledger) if (r.kind === 'ship_fit' || r.kind === 'module_fit') p = r.to; return p; };
  const capacity = (D, profile) => 24 + 4 * D.holdLevel - ((profile || current(D)) === 'cold_chain' ? 4 : 0);
  // ---- WFManufacturing
  function startEntry(D) { const P = D.manufacturing, parts = D.hold.parts;
    if (P.next_id < 1 || occupied(D) || D.processingJob || ownedCold(D) || !D.industry || D.lastPort !== PORT || parts.units < INPUT) return null;
    const cost = Math.floor(parts.cost * INPUT / parts.units);
    return { kind: 'module_start', rules: 1, id: P.next_id, recipe: 'cold_chain_v1', port: PORT, cycle: D.cycle, ready_cycle: D.cycle + CYCLES, input_units: INPUT, input_cost: cost, fee: FEE, delta: -FEE }; }
  function fitEntry(D, id) { const J = D.manufacturing.job;
    if (!J || J.id !== id || ownedCold(D) || D.lastPort !== PORT || D.cycle < J.ready_cycle || units(D) !== 0) return null;
    return { kind: 'module_fit', rules: 1, id, recipe: 'cold_chain_v1', port: PORT, cycle: D.cycle, from: current(D), to: 'cold_chain', cost: J.input_cost + J.fee, delta: 0 }; }
  function replay(D, entry) { const start = entry.kind === 'module_start', expected = start ? startEntry(D) : fitEntry(D, entry.id); if (!expected || !same(expected, entry)) return false;
    if (start) { D.hold.parts.units -= INPUT; D.hold.parts.cost -= entry.input_cost; D.manufacturing.next_id += 1; D.manufacturing.job = clone(entry); } else D.manufacturing.job = null;
    D.ledger.push(clone(entry)); return true; }
  function quoteRules(D) {
    if (D.dock !== PORT) return reject('请到启明港制造。');
    if (!open(D)) return reject('请先完成当前委托。');
    if (ownedCold(D)) return reject('已拥有冷链组件。');
    if (!D.industry) return reject('完成矿场补给后开放制造。');
    if (occupied(D)) return reject('已有制造工单。');
    if (D.processingJob) return reject('请先领取加工成品。');
    if (D.hold.parts.units < INPUT) return reject('需要自备 4 U 工程配件。');
    if (D.credits < FEE) return reject('制造费不足，需要 150 CR。');
    const event = startEntry(D); if (!event) return reject('暂时无法制造。');
    return { ok: true, event, price: FEE, revision: D.ledger.length }; }
  function status(D) { const J = D.manufacturing.job; if (!J) return { active: false };
    const remaining = Math.max(0, J.ready_cycle - D.cycle); let reason = '';
    if (D.dock !== PORT) reason = '请回启明港安装。'; else if (remaining) reason = '组件制造中。'; else if (!open(D)) reason = '请先完成当前委托。'; else if (units(D) !== 0) reason = '请先清空货舱。'; else if (!fitEntry(D, J.id)) reason = '暂时无法安装，组件保留。';
    return { active: true, id: J.id, recipe: 'cold_chain_v1', port: PORT, remaining, ready: remaining === 0, cost: J.input_cost + J.fee, canInstall: reason === '', reason }; }
  // ---- FWayfarerSession: readOnly and the write are the session's; `write(candidate)` returns false when the save is refused
  const quote = (D, readOnly) => readOnly ? reject('存档已保护。') : quoteRules(D);
  function startManufacturing(D, Q, readOnly, write) {
    if (readOnly) return { ok: false, message: '存档已保护，操作未生效。' };
    const cur = quote(D, false); if (!cur.ok) return { ok: false, message: cur.message };
    if (!Q || !same(Q, cur)) return { ok: false, message: '制造报价已变化，请重新查看。' };
    const N = clone(D); if (!replay(N, cur.event)) return { ok: false, message: '制造未受理，物料保留。' };
    N.credits += cur.event.delta; N.schema = Math.max(SCHEMA, N.schema);
    return write(N) ? { ok: true, message: '冷链组件已开始制造。', data: N } : { ok: false, message: '保存失败，本次操作未生效。', writeFailed: true }; }
  function installManufacturedModule(D, id, readOnly, write) {
    if (readOnly) return { ok: false, message: '存档已保护，操作未生效。' };
    const st = status(D); if (!st.active || st.id !== id) return { ok: false, message: '制造工单已变化，请重新查看。' };
    if (!st.canInstall) return { ok: false, message: st.reason };
    const N = clone(D), event = fitEntry(N, id); if (!event || !replay(N, event)) return { ok: false, message: '安装未完成，组件保留。' };
    return write(N) ? { ok: true, message: '冷链配置已安装。', data: N } : { ok: false, message: '保存失败，本次操作未生效。', writeFailed: true }; }
  // ---- WFShipProfile::Quote (the existing 升级 > 专长 entry; with the candidate's one new line for an active module job)
  function profileEntry(D, profile) { if (profile === current(D)) return null; const purchase = profile === 'cold_chain' && !ownedCold(D); if (purchase && occupied(D)) return null;
    const qty = purchase ? 4 : 0, fee = purchase ? 300 : 0, parts = D.hold.parts; if (units(D) !== qty || parts.units < qty) return null;
    return { kind: 'ship_fit', rules: 1, port: PORT, from: current(D), to: profile, purchase, qty, cost: qty ? Math.floor(parts.cost * qty / parts.units) : 0, fee, delta: -fee }; }
  function profileQuote(D, profile) {
    if (profile === current(D)) return reject('当前配置。');
    if (D.dock !== PORT) return reject('请到启明港改装。');
    if (!open(D)) return reject('请先完成当前委托。');
    if (profile === 'cold_chain' && !ownedCold(D) && occupied(D)) return reject('已有冷链组件制造工单。');
    if (profile === 'cold_chain' && !ownedCold(D) && D.hold.parts.units < 4) return reject('需要自备 4 U 工程配件。');
    const event = profileEntry(D, profile); if (!event) return reject('请先清空其余货物。');
    if (D.credits < event.fee) return reject('余额不足，需要 300 CR。');
    return { ok: true, key: 'profile_' + (profile === 'freight' ? 'freight' : 'cold_chain'), price: event.fee, port: PORT, event, revision: D.ledger.length, capacity: capacity(D, profile) }; }
  function profileApply(D, Q, readOnly, write) { if (readOnly) return { ok: false, message: '存档已保护，操作未生效。' }; const cur = profileQuote(D, Q.event.to); if (!cur.ok || !same(cur, Q)) return { ok: false, message: cur.ok ? '报价已变化，请重新查看。' : cur.message };
    const N = clone(D); if (Q.event.qty) { N.hold.parts.units -= Q.event.qty; N.hold.parts.cost -= Q.event.cost; } N.credits += Q.event.delta; N.ledger.push(clone(Q.event));
    return write(N) ? { ok: true, message: '', data: N } : { ok: false, message: '保存失败，本次操作未生效。', writeFailed: true }; }
  // ---- WFBusiness::Summary, the three numbers the ledger page shows
  function summary(D) { const J = D.manufacturing.job; let investment = 0;
    for (const r of D.ledger) { if (r.kind === 'upgrade') investment -= r.delta; else if (r.kind === 'ship_fit') investment += r.cost - r.delta; else if (r.kind === 'module_fit') investment += r.cost; }
    return { credits: D.credits, inventoryCost: D.hold.parts.cost + D.hold.other.cost, manufacturingCost: J ? J.input_cost + J.fee : 0, investment }; }
  const api = { INPUT, FEE, CYCLES, SCHEMA, quote, status, startManufacturing, installManufacturedModule, profileQuote, profileApply, summary, ownedCold, current, capacity, units, occupied, clone, same };
  root.WFCandidate = api; if (typeof module !== 'undefined') module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
