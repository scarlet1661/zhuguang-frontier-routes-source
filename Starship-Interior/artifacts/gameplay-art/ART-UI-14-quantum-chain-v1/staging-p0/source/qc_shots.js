// ART-UI-14 quantum chain staging-p0 (Claude, MAIN438): state and input checks, and the six player images (three per resolution, card only, no notes).
// The page runs with ?manual=1: time only moves through __run(seconds, step), so every check is deterministic.
// Usage: node qc_shots.js <playwright-core dir> <edge exe> <quantum-sample.html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true, args: ['--allow-file-access-from-files'] });
  async function open(r, route, extra = '') {
    const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r === 1080 ? 1080 : 720 }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}&card=1&manual=1&reduced=0&route=${route}${extra}`); await p.waitForFunction(() => window.__ready && window.__tex() === 3); return p;
  }
  const S = p => p.evaluate(() => __state()); const key = (p, k) => p.evaluate(k => __key(k), k); const run = (p, s, st = 0.05) => p.evaluate(([s, st]) => __run(s, st), [s, st]); const set = (p, o) => p.evaluate(o => __set(o), o);
  const res = {}; const check = (k, v, info) => { res[k] = !!v; if (!v) errors.push('check failed: ' + k + (info !== undefined ? ' ' + JSON.stringify(info).slice(0, 700) : '')); };
  const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b); const segs = s => s.ui.segs && s.ui.segs.map(g => g.label + ':' + g.state); const cues = s => s.delivered.map(d => d.cue);
  for (const r of [1080, 720]) {
    const t = 'r' + r + ' '; let p = await open(r, 'chain2'), s = await S(p);
    check(t + 'docked: 停靠, no leg strip, nothing moving, HUD without alert', s.ui.docked && s.ui.mode === '停靠' && s.ui.segs === null && !s.ui.alert && !s.snapshot.ShowQuantum && s.snapshot.Phase === 'inactive', s.ui);
    await key(p, 'c'); await run(p, 3); s = await S(p);
    check(t + 'C once: navigation owns the whole route; leaving the berth = 离港爬升 with 离港 · 对准 current', s.ui.mode === '离港爬升' && s.ui.auto && eq(segs(s), ['离港 · 对准:current', '量子 1:next', '量子 2:next', '进近:next']) && s.snapshot.planned.preQuantumPhase === 'align' && !s.snapshot.ShowQuantum, segs(s));
    await run(p, 2.5); s = await S(p); check(t + 'alignment turns to 就绪 before the jump', s.snapshot.planned.preQuantumPhase === 'ready' && segs(s)[0] === '离港 · 就绪:current', segs(s));
    await run(p, 1); s = await S(p); check(t + 'short charge: 量子充能, quantum layer on, first quantum box current, ChargeStarted once', s.snapshot.Phase === 'charge' && s.ui.mode === '量子充能' && s.snapshot.ShowQuantum && s.peak > 0 && eq(cues(s), ['ChargeStarted']) && eq(segs(s), ['离港:done', '量子 1:current', '量子 2:next', '进近:next']), [s.snapshot.Phase, cues(s), segs(s)]);
    await run(p, 1.6); s = await S(p); check(t + 'quantum begins less than 10 s after leaving (sample clock 6 + 1.5 s) and without a second press', s.snapshot.Phase === 'cruise' && s.snapshot.ShowQuantum && s.snapshot.Animate && s.t < 10 && eq(cues(s), ['ChargeStarted', 'CruiseStarted']) && s.ui.mode === '量子航行' && eq(segs(s), ['离港:done', '量子 1:current', '量子 2:next', '进近:next']), [s.t, cues(s), segs(s)]);
    check(t + 'countdown and whole-route bar come from the planned field; one place only', s.ui.eta > 0 && s.ui.eta === Math.ceil(s.total - s.t) && s.ui.progress > 0, [s.ui.eta, s.total, s.t]);
    await set(p, { view: 'external' }); let e = await S(p); check(t + 'chase view: same mode, countdown and leg states as the seat; switching the view delivers no cue', e.snapshot.View === 'external' && e.ui.mode === s.ui.mode && e.ui.eta === s.ui.eta && eq(segs(e), segs(s)) && eq(cues(e), cues(s)) && e.shots.length <= s.shots.length, [segs(e), cues(e)]);
    await set(p, { view: 'cockpit' }); await run(p, 14.5); s = await S(p);
    check(t + 'second leg starts by itself: no key, no confirmation, no extra one-shot', s.snapshot.Phase === 'cruise' && s.snapshot.planned.activeLegIndex === 1 && eq(segs(s), ['离港:done', '量子 1:done', '量子 2:current', '进近:next']) && eq(cues(s), ['ChargeStarted', 'CruiseStarted']), [s.snapshot.planned, cues(s)]);
    await run(p, 11.5); s = await S(p); check(t + 'exit: 量子退出, ExitStarted delivered once', s.snapshot.Phase === 'exit' && s.ui.mode === '量子退出' && eq(cues(s), ['ChargeStarted', 'CruiseStarted', 'ExitStarted']), [s.snapshot.Phase, cues(s)]);
    await run(p, 4); s = await S(p); check(t + 'arrival segment: 轨道进近, quantum layer off, ExitCompleted once', s.snapshot.Phase === 'orbital_arrive' && !s.snapshot.ShowQuantum && s.ui.mode === '轨道进近' && eq(cues(s), ['ChargeStarted', 'CruiseStarted', 'ExitStarted', 'ExitCompleted']) && eq(segs(s), ['离港:done', '量子 1:done', '量子 2:done', '进近:current']), [s.snapshot.Phase, cues(s)]);
    await run(p, 8); s = await S(p); check(t + 'end: 当地进近, navigation stops, no countdown, nothing replays', s.snapshot.Phase === 'local_approach_ready' && !s.running && s.ui.mode === '当地进近' && s.ui.eta === -1 && cues(s).length === 4 && s.shots.length === 0, [s.snapshot.Phase, s.ui]);
    await p.close();
    // ---- direct route: three segments, never split for show
    p = await open(r, 'direct'); await key(p, 'c'); await run(p, 9); s = await S(p); check(t + 'direct: installed three legs 离港 / 量子 / 进近, no numbering', eq(segs(s), ['离港:done', '量子:current', '进近:next']) && s.snapshot.planned.routeLegs.length === 1, segs(s));
    // ---- pause / terminal: frozen, nothing replays, C and X do nothing
    const before = await S(p), c0 = await p.evaluate(() => __clock()); await key(p, 'p'); await key(p, 'c'); await key(p, 'x'); await run(p, 5); s = await S(p); const c1 = await p.evaluate(() => __clock());
    check(t + 'pause: mode 暂停, countdown hidden, time and streaks frozen, C / X ignored', s.ui.mode === '暂停' && s.ui.eta === -1 && s.t === before.t && c1 === c0 && s.snapshot.Suspended && s.snapshot.ShowQuantum && !s.snapshot.Animate && !s.snapshot.AllowCues && s.running, [s.ui.mode, s.t, before.t, c0, c1]);
    await key(p, 'p'); await run(p, 1); s = await S(p); check(t + 'resume from pause: continues, no cue', s.t > before.t && eq(cues(s), cues(before)) && s.ui.mode === '量子航行', [cues(s)]);
    await key(p, 't'); await run(p, 2); let h = await S(p); check(t + 'terminal: 终端暂缓, frozen, countdown hidden', h.ui.mode === '终端暂缓' && h.t === s.t && h.ui.eta === -1, h.ui); await key(p, 't');
    // ---- hand back to manual and take over again
    await key(p, 'x'); s = await S(p); check(t + 'X in quantum with the engineering input "allowed": manual, quantum layer off, Interrupted once', !s.running && s.snapshot.Phase === 'manual' && s.snapshot.Control === 'manual' && !s.snapshot.ShowQuantum && cues(s).slice(-1)[0] === 'Interrupted' && s.ui.mode === '手动待命' && s.ui.canTake, [s.snapshot, cues(s)]);
    const n = cues(s).length, tm = s.t; await run(p, 3); await key(p, 'x'); s = await S(p); check(t + 'manual: the route clock does not advance, X again does nothing', s.t === tm && cues(s).length === n, [s.t, tm]);
    await key(p, 'c'); await run(p, 1); s = await S(p); check(t + 'C takes over again: 量子航行 continues silently (no entry effect replayed)', s.running && s.snapshot.Phase === 'cruise' && s.snapshot.ShowQuantum && cues(s).length === n && s.t > tm, [s.snapshot.Phase, cues(s)]);
    await set(p, { handoff: false }); await key(p, 'x'); s = await S(p); check(t + 'engineering input "not allowed": X is ignored in quantum', s.running && s.snapshot.Phase === 'cruise' && cues(s).length === n, s.snapshot.Phase);
    // ---- save failure, retry, load
    await set(p, { handoff: true, failNext: true }); await run(p, 20); s = await S(p);
    check(t + 'failed save at the next boundary: 保存暂停, alert with C 重试保存, quantum layer off, clock stopped', s.saveFailed && s.ui.mode === '保存暂停' && s.ui.alert && s.ui.alert.text === '保存失败 · 航行已暂停' && s.ui.alert.caption === '重试保存' && !s.snapshot.ShowQuantum && !s.snapshot.AllowCues && s.snapshot.BlockReason === 'save_failed', [s.ui, s.snapshot.BlockReason]);
    const tf = s.t, nf = cues(s).length, sv = s.saves; await run(p, 4); await key(p, 'x'); s = await S(p); check(t + 'while the save has failed nothing advances and X does nothing', s.t === tf && s.saveFailed && cues(s).length === nf, s.t);
    await key(p, 'c'); await run(p, 0.5); s = await S(p); check(t + 'C retries the save: one more save, the route continues, no cue replayed for the phase already entered', !s.saveFailed && s.saves === sv + 1 && s.t > tf && !s.ui.alert, [s.saves, sv, cues(s)]);
    await p.close(); p = await open(r, 'chain2'); await key(p, 'c'); await run(p, 12); s = await S(p); const nl = cues(s).length, ep = s.epoch; await p.evaluate(() => __load()); await run(p, 1); let l = await S(p);
    check(t + 'load: new epoch, state of the last save, nothing replayed (no burst, no cue)', l.epoch === ep + 1 && l.t <= s.t + 1.01 && l.snapshot.Phase === 'cruise' && cues(l).length === nl && l.shots.length === 0, [l.epoch, l.t, cues(l)]);
    // ---- looking around and leaving the seat
    for (const yaw of [-1, 1]) { await set(p, { yaw }); l = await S(p); check(t + 'head turned ' + (yaw < 0 ? 'left' : 'right') + ': quantum layer still drawn (anchored to the ship, not to the view centre)', l.snapshot.ShowQuantum && l.peak > 0.02 && l.snapshot.View === 'cockpit', l.peak); }
    await set(p, { yaw: 0, view: 'interior' }); l = await S(p); check(t + 'out of the seat at a cabin window: quantum still shown; no instrument figures, HUD only for alerts', l.snapshot.View === 'interior' && l.snapshot.ShowQuantum && l.peak > 0.02 && !l.ui.alert, [l.snapshot.View, l.peak]);
    check(t + 'no white-out: the strongest streak is far from full white', l.peak <= 0.5, l.peak); await set(p, { view: 'cockpit' });
    // ---- reduced motion: same end state and hit areas
    await set(p, { expand: true }); const a = await S(p); await key(p, 'm'); const cb = await p.evaluate(() => __clock()); await run(p, 2); const b = await S(p); const ca = await p.evaluate(() => __clock());
    check(t + 'reduced motion: streak scroll stops, no one-shot animation, same legs, mode and hit areas', b.reduced && ca === cb && b.shots.length === 0 && eq(segs(a), segs(b)) && a.ui.mode === b.ui.mode && eq(a.hits, b.hits) && b.snapshot.ShowQuantum, [ca, cb, b.hits]);
    await p.close();
    // ---- unknown planned fields
    p = await open(r, 'unknown'); await key(p, 'c'); await run(p, 10); s = await S(p);
    check(t + 'unknown fields: no countdown, no whole-route bar, installed three legs, no leg numbering', s.ui.eta === -1 && s.snapshot.planned.routeLegs === null && s.snapshot.planned.routeRemainingSeconds === null && eq(segs(s), ['离港:done', '量子:current', '进近:next']), [s.ui.eta, segs(s)]);
    await key(p, 'x'); s = await S(p); check(t + 'unknown hand-over state: X is ignored in quantum', s.running && s.snapshot.planned.handoffAllowed === null && s.snapshot.Phase === 'cruise', s.snapshot.planned); await p.close();
    // ---- the three player images
    const dir = mk(path.join(OUT, 'frames', String(r)));
    const FR = [['k01-seat-departure-align', 'chain2', async p => { await key(p, 'c'); await run(p, 3); }], ['k02-seat-chain-auto-continue', 'chain2', async p => { await key(p, 'c'); await run(p, 21.9); }],
      ['k03-chase-exit-approach', 'chain2', async p => { await key(p, 'c'); await run(p, 35.4); await set(p, { view: 'external' }); }]];
    for (const [nm, route, go] of FR) { p = await open(r, route); await go(p); s = await S(p); check(t + 'frame ' + nm + ': card only, no alert, expected phase', !s.ui.alert && s.snapshot.HasTransit, s.snapshot.Phase); await p.screenshot({ path: path.join(dir, nm + '.png') }); await p.close(); }
  }
  await browser.close(); const n = Object.keys(res).length, ok = Object.values(res).filter(Boolean).length;
  fs.writeFileSync(path.join(OUT, 'quantum-check.json'), JSON.stringify({ task: 'ART-UI-14 quantum chain staging-p0 (MAIN438)', passed: ok, total: n, errors, method: 'headless Edge, page clock driven by __run(seconds, 0.05); state read from __state()', checks: res }, null, 1));
  console.log('QC_SHOTS', ok + '/' + n, errors.length ? 'ERRORS\n' + errors.slice(0, 14).join('\n') : 'ok'); process.exit(errors.length ? 1 : 0);
})();
