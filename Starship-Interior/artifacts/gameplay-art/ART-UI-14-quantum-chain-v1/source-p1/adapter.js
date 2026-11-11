// ART-UI-14 quantum chain staging-p1 (Claude, MAIN440): the read-only presentation adapter.
// One pure function: explicit inputs in, display values out. It has no clock, plans no route, checks no clearance, writes no save and decides nothing
// about safety. Whatever is missing or unknown in the input is hidden in the output.
//   input.snapshot   WFTransitPresentation::FSnapshot fields: Phase, QuantumPhase, Control, BlockReason, PhaseProgress, HasTransit, Valid, Suspended,
//                    ShowQuantum, Animate, AllowCues, QuantumLegIndex, QuantumLegCount, QuantumLegProgress, QuantumLegRemainingSeconds
//   input.ui         what the installed WFUI225 snapshot already has: origin, destination, destinationType, segment ('depart' | 'quantum' | 'approach' | ''),
//                    eta (seconds, or -1), progress (0..1)
//   input.preview    WFRoutePreview::Query of the selected destination while docked: { valid, quantumLegs }
//   input.planned    not a released contract; null hides: { preQuantumPhase: 'align' | 'ready' | null, handoffAllowed: true | false | null }
(function (root) {
  const MODE = { docked: '停靠', orbital_depart: '离港爬升', quantum_charge: '量子充能', quantum_cruise: '量子航行', quantum_exit: '量子退出', orbital_approach: '轨道进近', local_approach_ready: '当地进近',
    braking: '制动', manual: '手动待命', rejoin: '返回航路', paused: '暂停', terminal_hold: '终端暂缓', save_failed: '保存暂停', data_error: '数据异常' };
  const QUANTUM = p => p === 'charge' || p === 'cruise' || p === 'exit';
  const clamp01 = v => Math.max(0, Math.min(1, +v || 0)), smooth = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
  // at most `max` boxes: completed legs and far legs fold; the current, the next and the last always stay
  function fold(items, cur, max, doneWord, laterWord, keepLast) {
    if (items.length <= max) return items.map(x => Object.assign({}, x));
    const out = [], c = Math.max(0, cur), last = items.length - 1, keep = new Set([c, Math.min(last, c + 1)]); if (keepLast) keep.add(last);
    let i = 0;
    while (i < items.length) {
      if (keep.has(i)) { out.push(Object.assign({}, items[i])); i++; continue; }
      let j = i; while (j < items.length && !keep.has(j)) j++;
      const n = j - i, before = i < c, legs = items.slice(i, j).filter(g => g.kind === 'quantum').length || n;
      out.push(n === 1 ? Object.assign({}, items[i]) : { label: (before ? doneWord : laterWord).replace('N', legs), state: before ? 'done' : 'next', fold: true, count: legs }); i = j;
    }
    return out;
  }
  function adapt(input) {
    const S = input.snapshot || {}, U = input.ui || {}, P = input.preview || null, PL = input.planned || {};
    const docked = !S.HasTransit, valid = S.Valid !== false, phase = S.Phase || 'inactive', effect = S.QuantumPhase || phase;
    // ---- drive state: from Phase and the block reason only
    let modeId = docked ? 'docked' : !valid ? 'data_error' : phase === 'charge' ? 'quantum_charge' : phase === 'cruise' ? 'quantum_cruise' : phase === 'exit' ? 'quantum_exit' : phase === 'orbital_arrive' ? 'orbital_approach' : phase;
    if (!docked && S.Suspended) modeId = S.BlockReason === 'panel' || S.BlockReason === 'report' ? 'terminal_hold' : 'paused';
    if (S.BlockReason === 'save_failed') modeId = 'save_failed';
    const live = !docked && valid && !S.Suspended && S.BlockReason !== 'save_failed', auto = live && S.Control === 'navigation', braking = live && phase === 'braking', manual = live && phase === 'manual';
    // ---- numbers: only what the input holds, only while navigation runs
    const eta = auto && U.eta >= 0 && phase !== 'local_approach_ready' ? Math.ceil(U.eta) : -1;
    // ---- legs: Count 0 or Index -1 hide; an old flight is never forced into a chain
    const count = S.QuantumLegCount > 0 ? S.QuantumLegCount : 0, index = count && S.QuantumLegIndex >= 0 && S.QuantumLegIndex < count ? S.QuantumLegIndex : -1, known = count > 0;
    const planned = docked && P && P.valid && P.quantumLegs > 0 ? P.quantumLegs : 0, n = known ? count : planned;
    const seg = U.segment || '', where = docked ? -1 : seg === 'depart' ? 0 : seg === 'approach' ? (n || 1) + 1 : seg === 'quantum' ? 1 + (index >= 0 ? index : 0) : -1;
    const legLabel = (i, m) => m > 1 ? '量子 ' + (i + 1) : '量子', st = (i, w) => w < 0 ? 'next' : i < w ? 'done' : i === w ? 'current' : 'next';
    const full = docked && !planned ? null : [{ label: '离港', kind: 'leave' }].concat(Array.from({ length: n || 1 }, (_, i) => ({ label: legLabel(i, n || 1), kind: 'quantum' })), [{ label: '进近', kind: 'approach' }]).map((g, i) => Object.assign(g, { state: st(i, where) }));
    if (full && where === 0 && PL.preQuantumPhase) full[0].label += PL.preQuantumPhase === 'align' ? ' · 对准' : ' · 就绪';
    const strip = docked || !full ? null : fold(full, where, 5, '已过 N 段', '其后 N 段', true);
    // ---- route overview for the flight page: ports at both ends, legs between; unknown chain = the two ports only
    const mid = n ? fold(Array.from({ length: n }, (_, i) => ({ label: legLabel(i, n), kind: 'quantum', state: st(i + 1, where) })), where - 1, 4, '已完成 N 段', '其后 N 段', false) : [];
    const overview = { known: n > 0, auto: n > 1, nodes: [{ label: U.origin || '', kind: 'port', state: docked ? 'current' : 'done' }].concat(mid, [{ label: U.destination || '', kind: 'port', state: where === (n || 1) + 1 || phase === 'local_approach_ready' ? 'current' : 'next' }]) };
    // ---- quantum layer: from QuantumPhase (falls back to Phase) and ShowQuantum; the drive state does not switch it off
    const show = !!S.ShowQuantum && valid && QUANTUM(effect), p = clamp01(S.PhaseProgress), lp = clamp01(S.QuantumLegProgress);
    const q = { phase: show ? effect : '', show, animate: show && !!S.Animate, ring: 0, motes: 0, sheath: 0, streaks: 0 };
    if (show) {
      if (effect === 'charge') { q.ring = Math.pow(p, 1.5); q.motes = smooth(.1, .9, p); q.sheath = .35 * p; }
      else if (effect === 'exit') { q.sheath = (1 - p) * (1 - p); q.streaks = 1 - p; }
      else { q.sheath = 1; q.streaks = 1; if (known && count > 1 && index >= 0) { const d = Math.min(index > 0 ? lp : 9, index < count - 1 ? 1 - lp : 9); q.streaks = .4 + .6 * smooth(0, .04, d); } }
    }
    // ---- actions: existing C and X only; X in quantum needs the engineering input
    const inQuantum = QUANTUM(effect) && !!S.ShowQuantum;
    const c = docked ? (P && P.valid ? { caption: '启航', enabled: true } : null) : S.BlockReason === 'save_failed' ? { caption: '重试保存', enabled: true } : (manual || braking) ? { caption: '导航接管', enabled: true } : null;
    const x = auto ? { caption: '制动', enabled: !inQuantum || PL.handoffAllowed === true } : null;
    return { docked, modeId, mode: MODE[modeId] || MODE.manual, auto, braking, manual, eta, progress: eta >= 0 ? clamp01(U.progress) : -1, destination: U.destination || '', destinationType: U.destinationType || '',
      legs: { known, count, index, progress: index >= 0 ? lp : -1 }, strip, overview, quantum: q, allowCues: !!S.AllowCues, alert: S.BlockReason === 'save_failed' ? { text: '保存失败 · 航行已暂停', key: 'C', caption: '重试保存' } : null, actions: { c, x } };
  }
  root.adaptQuantumChain = adapt; root.adaptQuantumChainModes = MODE;
  if (typeof module !== 'undefined') module.exports = { adapt, MODE };
})(typeof window !== 'undefined' ? window : globalThis);
