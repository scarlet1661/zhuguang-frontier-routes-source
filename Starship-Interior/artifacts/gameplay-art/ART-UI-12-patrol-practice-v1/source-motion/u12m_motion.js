// ART-UI-12 motion layer (Claude). Injected after the frozen P0 page script (staging-p0/session.html, read only): same state model,
// same layout, same commands. Real state (status text, drive readout, buttons, amber, chips, pause / result pages) changes on the frame of
// the event exactly as in P0. Only two decorations are added, both paint-only (pointer-events none, no transform, no layout change):
//   stage  - a band behind the status line, colour of that line, opacity 0.20 -> 0, 180 ms ease-out cubic, when the running status line
//            changes because of a drill event;
//   ready  - a one-shot white lift over the control that has just become the amber repair action, opacity 0.32 -> 0, 160 ms ease-out
//            cubic (a 2 SU inner outline was tried first: under 1.5 px at 720p, no visible benefit, removed).
// Rules: a cue starts only on a drill event while running (not on first load, restart, tier switch, overlay, resume, pause, result or a
// view toggle); a repeat of the same cue continues from its current value (never queued, never restarted from full); any other redraw ends
// it at its final state; pause ends every cue and resume replays nothing; input is never blocked; reduced motion draws no decoration.
(() => {
  const DUR = {stage: 180, ready: 160}, REPAIR = new Set(['practice:balance', 'patch:dispatch', 'patch:authorize', 'patch:bypass', 'patch:take', 'practice:patch']);
  const FAM = {'practice:balance': 'trim', 'practice:fullthrust': 'trim'}, fam = c => c ? (FAM[c] || c) : null;
  const M = {tracks: {stage: {left: 0, start: 1, rect: null, color: null}, ready: {left: 0, start: 1, rect: null}}, last: null, cause: null, cmd: null,
             reduced: Q.get('reduced') === '1', capture: Q.get('capture') === '1', raf: 0, prev: 0, starts: []};
  const prog = k => 1 - (1 - M.tracks[k].start) * M.tracks[k].left / DUR[k];
  const fade = p => Math.pow(1 - Math.min(1, Math.max(0, p)), 3);
  function snap() {
    const st = stageText(), a = actions(), vb = viewButtons(); amber(a, vb); let slot = null;
    for (const k of ['trim', 'step', 'take', 'exit']) if (a[k] && a[k].style === 'confirm') slot = k;
    return {stage: st ? st.s : '', color: st ? st.c : 'var(--text)', amber: slot ? a[slot].cmd : null, slot, running: F.result === 'Pursuing' && !F.paused, paused: F.paused};
  }
  function end(k) { M.tracks[k].left = 0; }
  function start(k, extra) {
    if (M.reduced) return; const t = M.tracks[k];
    t.start = t.left > 0 ? prog(k) : 0; t.left = DUR[k]; Object.assign(t, extra); M.starts.push({cue: k, at: performance.now(), from: +t.start.toFixed(3), ops: OPS});
    loop();
  }
  function paint() {                       // (re)create the decorations on the freshly drawn card at their current progress
    document.querySelectorAll('#card .mdeco').forEach(e => e.remove());
    if (LEAVE) return;
    const G = layout(), st = G.st, L = D.L;
    const t1 = M.tracks.stage, t2 = M.tracks.ready;
    if (t1.left > 0) {
      const b = el('div', 'mdeco mband', {x: st.x + L.pad - 8, y: st.y + L.status.stageY - 2, w: st.w - 2 * L.pad + 16, h: lh(P.stage) / S + 3});
      Object.assign(b.style, {position: 'absolute', background: t1.color, pointerEvents: 'none', opacity: (0.20 * fade(prog('stage'))).toFixed(4)});
      const plate = card.querySelector('.plate'); if (plate) plate.after(b);
    }
    if (t2.left > 0 && t2.slot) {          // one-shot lift of the whole amber control (paint over it, inside its own rect)
      const r = G.slots[t2.slot], o = el('div', 'mdeco mlift', r);
      Object.assign(o.style, {position: 'absolute', background: '#ffffff', pointerEvents: 'none', opacity: (0.32 * fade(prog('ready'))).toFixed(4)});
    }
  }
  function advance(ms) {
    let any = false;
    for (const k in M.tracks) { const t = M.tracks[k]; if (t.left > 0) { t.left = Math.max(0, t.left - ms); any = any || t.left > 0; } }
    const b = card.querySelector('.mband'), o = card.querySelector('.mlift');
    if (b) { if (M.tracks.stage.left > 0) b.style.opacity = (0.20 * fade(prog('stage'))).toFixed(4); else b.remove(); }
    if (o) { if (M.tracks.ready.left > 0) o.style.opacity = (0.32 * fade(prog('ready'))).toFixed(4); else o.remove(); }
    return any;
  }
  function loop() {                        // runs only while a cue is active: no idle animation
    if (M.capture || M.raf) return; M.prev = performance.now();
    const tick = now => { const dt = now - M.prev; M.prev = now; if (advance(dt)) M.raf = requestAnimationFrame(tick); else M.raf = 0; };
    M.raf = requestAnimationFrame(tick);
  }
  function after() {
    const cause = M.cause || 'rebuild', s = snap();
    const load = cause === 'load' || (cause === 'event' && M.cmd === 'practice:patch') || !M.last;   // a restart is a first load
    if (LEAVE || load || cause === 'rebuild' || !s.running) {
      end('stage'); end('ready');
      if (load || (cause === 'event' && !s.paused)) M.last = s;      // paused: keep the pre-pause snapshot so resume replays nothing
      paint(); return;
    }
    const stageCue = s.stage !== M.last.stage, readyCue = !!s.amber && s.amber !== M.last.amber && REPAIR.has(s.amber) && fam(s.amber) !== fam(M.cmd);
    if (stageCue) start('stage', {color: s.color}); else end('stage');
    if (readyCue) start('ready', {slot: s.slot}); else end('ready');
    M.last = s; paint();
  }
  // ---- wrap the P0 entry points (the P0 functions themselves are untouched) ----
  const _draw = draw; draw = function () { _draw(); after(); };
  const _run = run; run = function (cmd) { const c0 = M.cause, m0 = M.cmd; M.cause = 'event'; M.cmd = cmd;
    try { _run(cmd); } finally { M.cause = c0; M.cmd = m0; } };
  const _go = go; go = function (sid) { const c0 = M.cause; M.cause = 'load'; try { _go(sid); } finally { M.cause = c0; } };
  const asEvent = id => { const b = document.getElementById(id), h = b.onclick; b.onclick = e => { const c0 = M.cause; M.cause = 'event'; M.cmd = null; try { h(e); } finally { M.cause = c0; } }; };
  ['bNext', 'bBlocked', 'bNoKit', 'bBlur'].forEach(asEvent);
  const _set = U12API.set, _next = U12API.next;
  Object.assign(U12API, {go, run, set: f => { const c0 = M.cause; M.cause = 'load'; try { _set(f); } finally { M.cause = c0; } },
    next: () => { const c0 = M.cause; M.cause = 'event'; M.cmd = null; try { return _next(); } finally { M.cause = c0; } }});
  // review chrome: reduced-motion switch (mirrors the installed 减少动态效果 setting) and a cue log
  const grp = document.createElement('div'); grp.className = 'grp';
  grp.innerHTML = '<b>动效增量</b><button id="bReduce"></button><span class="src" id="mlog"></span>';
  document.querySelector('.chrome').appendChild(grp);
  const rb = document.getElementById('bReduce'), sync = () => { rb.textContent = '减少动态效果　' + (M.reduced ? '开' : '关'); rb.className = M.reduced ? 'on' : ''; };
  rb.onclick = () => { M.reduced = !M.reduced; end('stage'); end('ready'); paint(); sync(); }; sync();
  window.U12M = {M, step: ms => advance(ms), state: () => ({stage: {left: M.tracks.stage.left, p: M.tracks.stage.left > 0 ? prog('stage') : 1},
    ready: {left: M.tracks.ready.left, p: M.tracks.ready.left > 0 ? prog('ready') : 1, slot: M.tracks.ready.slot}, starts: M.starts.slice(), reduced: M.reduced}),
    setReduced: v => { M.reduced = !!v; end('stage'); end('ready'); paint(); sync(); }};
  M.cause = 'load'; draw(); M.cause = null;   // first load: final state only
})();
