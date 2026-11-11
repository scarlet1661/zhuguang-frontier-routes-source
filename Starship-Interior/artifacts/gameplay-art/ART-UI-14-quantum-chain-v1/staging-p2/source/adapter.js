// ART-UI-14 quantum chain staging-p2 (Claude, MAIN442 repairs E442-01 / 02 / 03): the read-only presentation adapter.
// One pure function: explicit inputs in, display values out. It has no clock, plans no route, checks no clearance, writes no save and decides nothing
// about safety. Whatever is missing or unknown in the input is hidden in the output; a missing input never becomes a command.
//   input.snapshot   WFTransitPresentation::FSnapshot: Phase, QuantumPhase, Control, BlockReason, PhaseProgress, HasTransit, Valid, Suspended, ShowQuantum,
//                    Animate, AllowCues, QuantumLegIndex, QuantumLegCount, QuantumLegProgress. HasTransit only says a stellar transfer exists.
//   input.ui         WFUI225::FSnapshot bits: docked (Docked), modeId (ModeId), mode (Mode, the installed word), origin, destination, destinationType,
//                    segment ('depart' | 'quantum' | 'approach' | ''), eta (seconds; shown only when a finite number >= 0), progress (0..1),
//                    travelCaption (TravelCaption), showBrake (ShowBrake()), canStop (no single installed field yet: missing = not offered as enabled)
//   input.preview    WFRoutePreview::Query of the selected destination while docked: { valid, quantumLegs }
(function (root) {
  const MODE = { docked: '停靠', orbital_depart: '离港爬升', quantum_charge: '量子充能', quantum_cruise: '量子航行', quantum_exit: '量子退出', orbital_approach: '轨道进近', local_approach_ready: '当地进近',
    braking: '制动', manual: '手动待命', rejoin: '返回航路', paused: '暂停', terminal_hold: '终端暂缓', save_failed: '保存暂停', data_error: '数据异常' };
  const QUANTUM = p => p === 'charge' || p === 'cruise' || p === 'exit';
  const num = v => typeof v === 'number' && isFinite(v), clamp01 = v => num(v) ? Math.max(0, Math.min(1, v)) : 0, smooth = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
  // at most `max` boxes: completed legs and far legs fold; the current and the next always stay, and the last one where asked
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
    const S = input.snapshot || {}, U = input.ui || {}, P = input.preview || null;
    // ---- docking comes from the installed UI snapshot only; unknown is not docked and offers nothing
    const docked = U.docked === true, transit = S.HasTransit === true, valid = S.Valid !== false, phase = S.Phase || 'inactive', effect = S.QuantumPhase || phase;
    // ---- drive state: a stellar transfer is read from Phase; local flight keeps the installed ModeId and its installed word
    let modeId = docked ? 'docked' : !valid ? 'data_error' : transit ? (phase === 'charge' ? 'quantum_charge' : phase === 'cruise' ? 'quantum_cruise' : phase === 'exit' ? 'quantum_exit' : phase === 'orbital_arrive' ? 'orbital_approach' : phase) : (U.modeId || '');
    if (!docked && S.Suspended) modeId = S.BlockReason === 'panel' || S.BlockReason === 'report' ? 'terminal_hold' : 'paused';
    if (S.BlockReason === 'save_failed') modeId = 'save_failed';
    const local = !docked && !transit && valid && modeId === (U.modeId || '');
    const mode = local ? (typeof U.mode === 'string' ? U.mode : '') : (MODE[modeId] || (typeof U.mode === 'string' ? U.mode : ''));
    const live = !docked && valid && !S.Suspended && S.BlockReason !== 'save_failed', auto = live && transit && S.Control === 'navigation', braking = live && transit && phase === 'braking', manual = live && transit && phase === 'manual';
    // ---- numbers: a countdown only from a finite number >= 0, only while navigation runs the transfer
    const eta = auto && num(U.eta) && U.eta >= 0 && phase !== 'local_approach_ready' ? Math.ceil(U.eta) : -1;
    // ---- legs: Count 0 = unknown chain (nothing between the ports); Index -1 = no current leg
    const count = transit && num(S.QuantumLegCount) && S.QuantumLegCount > 0 ? Math.floor(S.QuantumLegCount) : 0, index = count && num(S.QuantumLegIndex) && S.QuantumLegIndex >= 0 && S.QuantumLegIndex < count ? Math.floor(S.QuantumLegIndex) : -1;
    const planned = docked && P && P.valid === true && num(P.quantumLegs) && P.quantumLegs > 0 ? Math.floor(P.quantumLegs) : 0, n = count || planned, seg = transit ? (U.segment || '') : '';
    const legLabel = (i, m) => m > 1 ? '量子 ' + (i + 1) : '量子';
    const leaveState = !transit ? 'next' : seg === 'depart' ? 'current' : seg === 'quantum' || seg === 'approach' ? 'done' : 'next', approachState = transit && seg === 'approach' ? 'current' : 'next';
    const legState = i => !transit ? 'next' : seg === 'approach' ? 'done' : seg === 'quantum' && index >= 0 ? (i < index ? 'done' : i === index ? 'current' : 'next') : 'next';
    const legs = Array.from({ length: n }, (_, i) => ({ label: legLabel(i, n), kind: 'quantum', state: legState(i) }));
    const full = [{ label: '离港', kind: 'leave', state: leaveState }].concat(legs, [{ label: '进近', kind: 'approach', state: approachState }]), cur = full.findIndex(g => g.state === 'current');
    const strip = transit && count > 0 ? fold(full, cur, 5, '已过 N 段', '其后 N 段', true) : null;
    // ---- route overview: ports at both ends, known legs between; unknown chain = the two ports only
    const mid = n ? fold(legs, legs.findIndex(g => g.state === 'current'), 4, '已完成 N 段', '其后 N 段', false) : [];
    const overview = { known: n > 0, nodes: [{ label: U.origin || '', kind: 'port', state: docked ? 'current' : transit && seg ? 'done' : 'next' }].concat(mid, [{ label: U.destination || '', kind: 'port', state: transit && (seg === 'approach' || phase === 'local_approach_ready') ? 'current' : 'next' }]) };
    // ---- quantum layer: from QuantumPhase (falls back to Phase) and ShowQuantum; the drive state does not switch it off
    const show = S.ShowQuantum === true && valid && QUANTUM(effect), p = clamp01(S.PhaseProgress), lp = clamp01(S.QuantumLegProgress);
    const q = { phase: show ? effect : '', show, animate: show && S.Animate === true, ring: 0, motes: 0, sheath: 0, streaks: 0 };
    if (show) {
      if (effect === 'charge') { q.ring = Math.pow(p, 1.5); q.motes = smooth(.1, .9, p); q.sheath = .35 * p; }
      else if (effect === 'exit') { q.sheath = (1 - p) * (1 - p); q.streaks = 1 - p; }
      else { q.sheath = 1; q.streaks = 1; if (count > 1 && index >= 0 && num(S.QuantumLegProgress)) { const d = Math.min(index > 0 ? lp : 9, index < count - 1 ? 1 - lp : 9); q.streaks = .4 + .6 * smooth(0, .04, d); } }
    }
    // ---- actions: the existing C and X; whether X shows and works is the engineering guard's answer, not the quantum phase's
    const c = S.BlockReason === 'save_failed' ? { caption: '重试保存', enabled: true } : S.Suspended ? null : docked ? (P && P.valid === true ? { caption: '启航', enabled: true } : null) : (manual || braking) ? { caption: '导航接管', enabled: true }
      : !transit && !auto && typeof U.travelCaption === 'string' && U.travelCaption ? { caption: U.travelCaption, enabled: U.travelEnabled === true } : null;
    const x = live && U.showBrake === true ? { caption: '制动', enabled: U.canStop === true } : null;
    return { docked, modeId, mode, auto, braking, manual, eta, progress: eta >= 0 ? clamp01(U.progress) : -1, destination: U.destination || '', destinationType: U.destinationType || '',
      legs: { known: count > 0, count, index, progress: index >= 0 && num(S.QuantumLegProgress) ? lp : -1 }, strip, overview, quantum: q, allowCues: S.AllowCues === true,
      alert: S.BlockReason === 'save_failed' ? { text: '保存失败 · 航行已暂停', key: 'C', caption: '重试保存' } : null, actions: { c, x } };
  }
  root.adaptQuantumChain = adapt; root.adaptQuantumChainModes = MODE;
  if (typeof module !== 'undefined') module.exports = { adapt, MODE };
})(typeof window !== 'undefined' ? window : globalThis);
