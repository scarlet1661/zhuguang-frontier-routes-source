// P0r1 (MAIN302): adds the E302-01..03 evidence at both sizes (trigger frame, 300 ms later, recovery frame, a failing retry) and their
// assertions; the save and collision keyframes clear by C as installed. Otherwise as P0.
// ART-UI-07-HELM-PROJECTION (Claude): MAIN301 keyframes at real 1080p and 720p (same states, seat and chase), the reduced-motion end
// states, one keyboard-interrupted clip on the sample's manual clock, and the checks: the five native frames field by field, one owner
// per view, the HUD only for alerts, the chase plate under ExteriorReadout's conditions, held states, quiet pause / terminal / load,
// motion only on events and restarted from where it is, reduced motion, input from the first frame, 720p = 1080p, near and far references.
// Usage: node projection_shots.js <playwright-core dir> <edge exe> <projection-sample.html> <out dir> <ART-UI-07-helm-projection-main301.json>
const [PW, EDGE, HTML, OUT, CONTRACT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
const NATIVE = JSON.parse(fs.readFileSync(CONTRACT, 'utf8')).nativeProjection.frames;
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, extra = '') {
    const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r === 1080 ? 1080 : 720 } }); p.on('pageerror', e => errors.push(String(e)));
    await p.goto(`${base}?clock=manual&r=${r}&fit=0&ui=0${extra}`); await p.evaluate(() => document.fonts.ready); await p.focus('#stage');
    p.step = ms => p.evaluate(ms => __step(ms), ms); p.txt = async (sel = '#layer') => (await p.textContent(sel)).replace(/\s+/g, ' ').trim();
    p.tw = () => p.evaluate(() => __state().TW); p.fl = () => p.evaluate(() => { const F = __fl(); return { ...F }; });
    p.toD = async d => { for (let i = 0; i < 3000; i++) { if (await p.evaluate(d => __fl().d <= d + .4, d)) return; await p.step(16); } throw new Error('never reached ' + d); };
    p.al = (k, on) => p.evaluate(([k, on]) => { const b = document.querySelector(`[data-al="${k}"]`); if (!!__fl()[k] !== on) b.click(); }, [k, on]);
    p.btn = id => p.evaluate(id => document.getElementById(id).click(), id);
    p.view = async v => { if ((await p.fl()).view !== v) { await p.keyboard.press('v'); await p.step(300); } };
    p.owner = () => p.evaluate(() => ({ ins: !!document.querySelector('#wrap .ins'), plate: !!document.querySelector('#wrap .plate'), alert: !!document.querySelector('#wrap [data-alert]'),
      parts: [...document.querySelectorAll('#wrap > div > *')].map(e => e.className.split(' ')[0]) }));
    p.snap = () => p.evaluate(() => { const r = __snap(); return { ModeId: r.ModeId, Mode: r.Mode, Destination: r.Destination, Distance: r.Distance, Eta: r.Eta, DynamicVisible: r.DynamicVisible, Readout: r.Readout, Exterior: r.Exterior, AlertId: r.AlertId }; });
    p.ticks = () => p.evaluate(() => [...document.querySelectorAll('.ins .ladder line[stroke="#7fb8bc"]')].map(l => +l.getAttribute('x1')));
    // MAIN302: the projection on this frame plus the model behind it (distance and speed unrounded)
    p.s302 = () => p.evaluate(() => { const r = __snap(), F = __fl(); return { d: F.d, v: F.v, ModeId: r.ModeId, Auto: r.Auto, Speed: r.Speed, DynamicVisible: r.DynamicVisible, Readout: r.Readout,
      Distance: r.Distance, AlertId: r.AlertId, NextId: r.NextId, Exterior: r.Exterior, canLeave: /可离座/.test(document.querySelector('#wrap').textContent) }; });
    return p;
  }
  // ---------- keyframes: the same approach in the seat, then outside; the HUD claimed only by alerts ----------
  const KF = {}, OWN = {}, SN = {}, PL = {};
  for (const r of [1080, 720]) {
    const dir = mk(path.join(OUT, 'keyframes', String(r))); KF[r] = {}; OWN[r] = {}; SN[r] = {}; PL[r] = {};
    const p = await open(r); const shot = async n => { await p.screenshot({ path: path.join(dir, n + '.png') }); KF[r][n] = await p.txt(); OWN[r][n] = await p.owner(); SN[r][n] = await p.snap();
      PL[r][n] = await p.evaluate(() => [...document.querySelectorAll('#wrap .plate .s')].map(s => s.textContent.replace(/\s+/g, ' ').trim())); };
    const states = async v => {
      await p.toD(296); await shot(`${v[0]}-auto`);
      await p.keyboard.press('x'); await p.step(300); await shot(`${v[1]}-braking`);
      await p.step(300); await shot(`${v[2]}-idle`);                                                  // 600 ms after X: the native manualAfter600ms
      await p.keyboard.press('c'); await p.step(1500); await shot(`${v[3]}-resumed`);
      await p.keyboard.press('p'); await p.step(50); await shot(`${v[4]}-paused`); await p.keyboard.press('p'); };
    await states(['p01-seat', 'p02-seat', 'p03-seat', 'p04-seat', 'p05-seat']);
    await p.keyboard.press('t'); await p.step(50); await shot('p06-seat-terminal'); await p.keyboard.press('t');
    await p.view('chase'); await p.btn('bAgain'); await states(['p07-chase', 'p08-chase', 'p09-chase', 'p10-chase', 'p11-chase']);
    // a failed save and a collision are events that C clears (retry / restart the navigator), as installed
    await p.view('seat'); await p.al('save', true); await p.step(300); await shot('p12-seat-save-failed'); await p.keyboard.press('c');
    await p.view('chase'); await p.al('stop', true); await p.step(300); await shot('p13-chase-collision-stop'); await p.keyboard.press('c');
    await p.view('seat'); await p.btn('bAgain'); await p.toD(130); await shot('p14-seat-near');          // 远望站 drawn 296/130 = 2.3x; the ticks still run
    await p.close();
    // reduced motion: 16 ms after each event the final state is already there
    const rd = mk(path.join(OUT, 'reduced', String(r))); const q = await open(r, '&reduced=1'); await q.toD(296);
    const rs = async n => q.screenshot({ path: path.join(rd, n + '.png') });
    await q.keyboard.press('x'); await q.step(16); await rs('r01-x-braking'); await q.step(600);
    await q.keyboard.press('c'); await q.step(16); await rs('r02-c-resumed');
    await q.keyboard.press('v'); await q.step(16); await rs('r03-v-chase');
    await q.al('save', true); await q.step(16); await rs('r04-save-failed'); await q.close();
    if (r === 1080) {                                                       // the same four moments without reduced motion, for the comparison sheet
      const nd = mk(path.join(OUT, 'normal16')); const n = await open(r); await n.toD(296); const ns = async k => n.screenshot({ path: path.join(nd, k + '.png') });
      await n.keyboard.press('x'); await n.step(16); await ns('r01-x-braking'); await n.step(600);
      await n.keyboard.press('c'); await n.step(16); await ns('r02-c-resumed');
      await n.keyboard.press('v'); await n.step(16); await ns('r03-v-chase'); await n.step(300);
      await n.al('save', true); await n.step(16); await ns('r04-save-failed'); await n.close(); }
  }
  // ---------- MAIN302 E302-01..03 at both sizes: the trigger frame, 300 ms later and the recovery frame, in the chase view (its plate
  // shows mode, speed and distance); a retry that fails again is checked too ----------
  const EV = {};
  for (const r of [1080, 720]) {
    const dir = mk(path.join(OUT, 'fixes', String(r))); const p = await open(r); EV[r] = {};
    const cap = async n => { await p.screenshot({ path: path.join(dir, n + '.png') }); EV[r][n] = await p.s302(); };
    await p.view('chase'); await p.toD(296); EV[r].pre01 = await p.s302();
    await p.keyboard.press('c'); await cap('e01a-c-while-navigating');
    await p.step(100); await p.keyboard.press('c'); await p.step(100); await p.keyboard.press('c'); await p.step(100); await cap('e01b-three-c-300ms');
    await p.keyboard.press('x'); await p.step(150); EV[r].preX = await p.s302(); await p.keyboard.press('c'); await cap('e01c-c-x-c-frame');
    await p.step(300); await cap('e01d-c-x-c-300ms');
    await p.step(1000); EV[r].pre02 = await p.s302(); await p.al('stop', true); await cap('e02a-collision-frame');
    await p.step(300); await cap('e02b-collision-300ms');
    await p.keyboard.press('c'); await cap('e02c-resume-frame'); await p.step(300); await cap('e02d-resume-300ms');
    await p.step(1000); EV[r].pre03 = await p.s302(); await p.al('save', true); await cap('e03a-save-failed-frame'); await p.step(300); await cap('e03b-save-failed-300ms');
    await p.al('failRetry', true); await p.keyboard.press('c'); await cap('e03c-retry-fails-frame'); await p.step(300); await cap('e03d-retry-fails-300ms');
    await p.al('failRetry', false); await p.keyboard.press('c'); await cap('e03e-retry-ok-frame'); await p.step(300); await cap('e03f-retry-ok-300ms');
    await p.close();
  }
  // ---------- clip: X, C while still braking, X to rest, C, V and V again within 80 ms, P, P (40 ms frames) ----------
  { const dir = mk(path.join(OUT, 'clips', '05-helm-projection')); const p = await open(1080); await p.toD(300);
    const plan = { 10: 'x', 18: 'c', 40: 'x', 70: 'c', 95: 'v', 97: 'v', 115: 'p', 130: 'p' }, keys = [];
    for (let i = 0; i < 150; i++) { if (plan[i]) { await p.keyboard.press(plan[i]); keys.push([i, plan[i]]); } await p.screenshot({ path: path.join(dir, `f${String(i).padStart(3, '0')}.png`) }); await p.step(40); }
    fs.writeFileSync(path.join(dir, 'keys.json'), JSON.stringify(keys)); await p.close(); }
  // ---------- checks ----------
  const run = {}, notes = {}; const K = KF[1080], O = OWN[1080], S = SN[1080];
  const seatK = Object.keys(K).filter(k => /seat/.test(k)), chaseK = Object.keys(K).filter(k => /chase/.test(k)), alertK = ['p12-seat-save-failed', 'p13-chase-collision-stop'];
  let p = await open(1080);
  // the five native frames of ART-UI-07-helm-projection-main301.json, field by field
  await p.toD(296); const got = {};
  const grab = () => p.evaluate(() => { const r = __snap(); return { modeId: r.ModeId, mode: r.Mode, auto: r.Auto, docked: r.Docked, dynamicVisible: r.DynamicVisible, segment: r.Segment,
    destination: r.Destination, distance: r.Distance, eta: r.Eta, speedMps: Math.round(r.Speed), bearingValid: r.Guide.Valid, adviceId: r.AdviceId, readout: r.Readout, exterior: r.Exterior }; });
  got.autoApproach = await grab(); await p.keyboard.press('x'); got.brakeEdge = await grab(); await p.step(600); got.manualAfter600ms = await grab();
  await p.keyboard.press('c'); got.navigatorResumed = await grab(); await p.keyboard.press('p'); got.paused = await grab(); await p.close();
  const diffs = []; let compared = 0;
  for (const f of NATIVE) for (const k of Object.keys(got[f.frame])) if (k in f) { compared++; if (JSON.stringify(f[k]) !== JSON.stringify(got[f.frame][k])) diffs.push(`${f.frame}.${k}: native ${JSON.stringify(f[k])}, sample ${JSON.stringify(got[f.frame][k])}`); }
  run.nativeFramesMatch = !diffs.length && compared >= 60; notes.native = { framesCompared: NATIVE.length, fieldsCompared: compared, diffs, sample: got };
  // one owner: the seat's instrument or the chase plate, never both; nothing else on the HUD but an alert
  run.seatInstrumentOwnsReadouts = seatK.every(k => O[k].ins && !O[k].plate) && ['p01-seat-auto', 'p03-seat-idle'].every(k => /航速/.test(K[k]) && /距港/.test(K[k]) && /进近引导/.test(K[k]));
  run.chasePlateOwnsReadouts = chaseK.every(k => O[k].plate && !O[k].ins);
  run.hudOnlyForAlerts = Object.keys(K).every(k => O[k].alert === alertK.includes(k) && O[k].parts.every(c => ['ins', 'plate', 'holdnote', 'alertpos'].includes(c)));
  run.alertsAsRead = /保存失败 · 航行已暂停/.test(K['p12-seat-save-failed']) && /保存暂停/.test(K['p12-seat-save-failed']) && /防撞停车/.test(K['p13-chase-collision-stop']);
  // the chase plate is ExteriorReadout: destination · mode, the readout, and the distance only when Eta < 0, DynamicVisible and Distance
  const ns = s => s.replace(/\s/g, '');
  run.chaseFollowsExteriorReadout = chaseK.every(k => { const s = S[k], pl = PL[1080][k].map(ns), show = s.Eta < 0 && s.DynamicVisible && !!s.Distance;
    const ext = s.Exterior.split('\n'), head = ext[0].split('  ·  '), tail = ext[1].split('  ·  ');
    return pl.length === (show ? 4 : 3) && pl[0].startsWith('目的地' + head[0]) && pl[1].startsWith('模式' + head[1]) && pl[2] === ns('航速' + tail[0]) && (!show || pl[3] === ns(tail[1])); });
  // held: every dynamic readout —, places kept, no ship marker, no ticks, no guide dot
  p = await open(1080); await p.toD(296); await p.keyboard.press('p'); await p.step(16);
  const heldSeat = await p.evaluate(() => ({ t: document.querySelector('#wrap .ins').textContent.replace(/\s+/g, ' '), ship: !!document.querySelector('[data-k="ship"]'),
    ticks: document.querySelectorAll('.ins .ladder line[stroke="#7fb8bc"]').length, dot: !!document.querySelector('.ins .ret circle[fill="#ffb547"]') }));
  run.heldShowsDash = /远望站/.test(heldSeat.t) && /航速\s*—/.test(heldSeat.t) && /距港\s*—/.test(heldSeat.t) && !heldSeat.ship && !heldSeat.ticks && !heldSeat.dot
    && /航速\s*—/.test(K['p11-chase-paused']) && PL[1080]['p11-chase-paused'].length === 3 && /终端暂缓/.test(K['p06-seat-terminal']) && /航速\s*—/.test(K['p06-seat-terminal']);
  // pause, terminal and load show the state as it is: no tween on the way in or out, and C / X do nothing while held
  run.pauseQuiet = (await p.tw()).length === 0; await p.keyboard.press('x'); await p.keyboard.press('c'); const heldMode = (await p.fl()).mode;
  await p.keyboard.press('p'); await p.step(16); run.pauseQuiet = run.pauseQuiet && (await p.tw()).length === 0;
  run.flightKeysHeldWhilePaused = heldMode === 'auto';
  await p.keyboard.press('t'); await p.step(16); const tIn = (await p.tw()).length; await p.keyboard.press('t'); await p.step(16); run.terminalQuiet = tIn === 0 && (await p.tw()).length === 0;
  await p.keyboard.press('x'); await p.step(48); await p.btn('bLoad'); const afterLoad = await p.tw(); await p.step(32); run.loadQuiet = afterLoad.length === 0 && (await p.tw()).length === 0; await p.close();
  // motion only on events: the readouts follow the projection every frame without a tween; the mode word ticks on its change
  p = await open(1080); await p.toD(296); await p.step(300); const seen = new Set();
  for (let i = 0; i < 30; i++) { (await p.tw()).forEach(k => seen.add(k)); await p.step(33); }
  const idleTw = [...seen]; await p.keyboard.press('x'); seen.clear(); for (let i = 0; i < 20; i++) { (await p.tw()).forEach(k => seen.add(k)); await p.step(33); }
  run.onlyModeTicks = idleTw.length === 0 && seen.size === 1 && seen.has('n-mode');
  // at rest, C then X 48 ms later: the second mode tick starts from the opacity the first shows (about .88), not from .45
  await p.step(300); await p.keyboard.press('c'); await p.step(48); await p.keyboard.press('x');
  const tw = await p.evaluate(() => __tw('n-mode')); run.interruptRestartsFromCurrent = !!tw && tw.props.o[0] > .6 && tw.props.o[0] < .97; notes.interrupt = tw && tw.props;
  // V and V again within 80 ms: the owner switch and the backdrop fade restart from where they are; the last press wins
  await p.step(300); await p.keyboard.press('v'); await p.step(64); await p.keyboard.press('v');
  const bt = await p.evaluate(() => ({ bench: __tw('bench'), bg: __tw('bgfade'), view: __fl().view }));
  run.viewSwitchInterrupt = bt.view === 'seat' && !!bt.bench && bt.bench.props.tx[0] > 0 && bt.bench.props.tx[0] < 12 && !!bt.bg && bt.bg.props.o[0] > 0; notes.viewSwitch = bt;
  // Read()'s alert order: a failed save over a stop, a stop over the ramp
  run.alertPriority = await p.evaluate(() => { const F = __fl(), set = o => { Object.assign(F, { save: false, stop: false, ramp: false }, o); return __snap().AlertId; };
    const r = [set({ save: true, stop: true, ramp: true }) === 'save_failed', set({ stop: true, ramp: true }) === 'collision_local', set({ ramp: true }) === 'ramp', set({}) === '']; return r.every(Boolean); });
  await p.close();
  // near and far references: the 5 m ticks run while the ship moves and stop with it; 远望站 is drawn 296/d; stars never move
  p = await open(1080); await p.toD(296); const d0 = (await p.fl()).d, w0 = await p.evaluate(() => __world()), t0 = await p.ticks(); await p.step(250); const t1 = await p.ticks(), w1 = await p.evaluate(() => __world());
  await p.keyboard.press('x'); await p.step(800); const t2 = await p.ticks(), w2 = await p.evaluate(() => __world()); await p.step(1000); const t3 = await p.ticks(), w3 = await p.evaluate(() => __world());
  const d3 = (await p.fl()).d; await p.keyboard.press('p'); await p.step(1000); const w4 = await p.evaluate(() => __world()); await p.keyboard.press('p');
  run.nearTicksMoveAndStop = t0.length > 6 && JSON.stringify(t0) !== JSON.stringify(t1) && JSON.stringify(t2) === JSON.stringify(t3);
  run.farPerspective = Math.abs(w0 - 296 / d0) < 1e-6 && w1 > w0 && w3 === w2 && w4 === w3 && Math.abs(w3 - 296 / d3) < 1e-6;
  notes.references = { distance: d0, world: w0, after250ms: w1, atRest: w3, restDistance: d3, ticksShown: t0.length };
  run.starsFixed = await p.evaluate(() => [...document.querySelectorAll('.bg > img')].every(i => !i.style.transform) && document.querySelectorAll('[data-world]').length === 1); await p.close();
  // reduced motion: nothing tweens; the final state is there on the next frame
  p = await open(1080, '&reduced=1'); await p.toD(296); await p.keyboard.press('x'); await p.step(16); const r1 = (await p.tw()).length === 0 && /制动/.test(await p.txt('#wrap .ins'));
  await p.keyboard.press('v'); await p.step(16); const r2 = (await p.tw()).length === 0 && !!(await p.$('#wrap .plate'));
  await p.al('save', true); await p.step(16); run.reducedInstant = r1 && r2 && (await p.tw()).length === 0 && !!(await p.$('[data-alert]')); await p.close();
  // input from the first frame: keys before any frame has advanced
  p = await open(1080); await p.keyboard.press('x'); await p.keyboard.press('v'); const f0 = await p.fl(); run.inputFirstFrame = f0.mode === 'manual' && f0.view === 'chase';
  // the workbenches stay: three tabs, F2 greyed in flight, F3 answers, F1 is the helm; the berth plate still gates departure
  await p.keyboard.press('F2'); const dockOff = await p.evaluate(() => U.bench === 'helm' && document.querySelector('[data-tab="dock"]').classList.contains('off'));
  await p.keyboard.press('F3'); const f3 = /作业台/.test(await p.txt('#over')); await p.keyboard.press('F1');
  run.workbenchNavKept = (await p.evaluate(() => document.querySelectorAll('.sw .tab').length)) === 3 && dockOff && f3;
  await p.evaluate(() => { __fl().d = 1; __fl().mode = 'docking'; }); await p.step(3000); await p.keyboard.press('c'); await p.step(16);
  run.dockedGateKept = /停靠/.test(await p.txt()) && /先卸货/.test(await p.txt()) && /已到目的地，请先卸货结算/.test(await p.txt()); await p.close();
  // MAIN302: E302-01 repeated C keeps the navigator, speed and position; C/X/C hands back and resumes from the speed it has
  const near = (a, b, t = .02) => Math.abs(a - b) <= t, f302 = {};
  for (const r of [1080, 720]) { const E = EV[r], fail = [];
    const ok = (id, c) => { if (!c) fail.push(id); };
    ok('01a', E['e01a-c-while-navigating'].ModeId === 'arrive' && E['e01a-c-while-navigating'].Auto && E['e01a-c-while-navigating'].Speed === E.pre01.Speed && E['e01a-c-while-navigating'].d === E.pre01.d);
    ok('01b', E['e01b-three-c-300ms'].Auto && E['e01b-three-c-300ms'].Speed === 12 && near(E.pre01.d - E['e01b-three-c-300ms'].d, 3.6, .1));
    ok('01c', E['e01c-c-x-c-frame'].Auto && E['e01c-c-x-c-frame'].ModeId === 'arrive' && E['e01c-c-x-c-frame'].Speed === E.preX.Speed && E.preX.Speed < 12 && E.preX.ModeId === 'braking');
    ok('01d', E['e01d-c-x-c-300ms'].Auto && E['e01d-c-x-c-300ms'].Speed > E.preX.Speed);
    // E302-02 a collision stops on its frame at the safe pose, out of navigation, no 可离座; still 300 ms later; C restarts from 0
    const c = E['e02a-collision-frame'], c3 = E['e02b-collision-300ms'], cr = E['e02c-resume-frame'], cr3 = E['e02d-resume-300ms'];
    ok('02a', c.Speed === 0 && !c.Auto && c.ModeId === 'idle' && c.d === E.pre02.d && c.Distance === E.pre02.Distance && c.AlertId === 'collision_local' && !c.canLeave && c.Readout === '0 m/s');
    ok('02b', c3.d === E.pre02.d && c3.Speed === 0 && !c3.Auto && c3.AlertId === 'collision_local' && !c3.canLeave);
    ok('02c', cr.Auto && cr.Speed === 0 && cr.ModeId === 'arrive' && cr.AlertId === '' && cr.d === E.pre02.d);
    ok('02d', cr3.Auto && near(cr3.Speed, 1.2, .07) && cr3.d < E.pre02.d);
    // E302-03 a failed save zeroes speed and leaves navigation on its frame, holds position; a failing retry keeps the alert; a good one restarts from 0
    const s = E['e03a-save-failed-frame'], s3 = E['e03b-save-failed-300ms'], sf = E['e03c-retry-fails-frame'], sf3 = E['e03d-retry-fails-300ms'], so = E['e03e-retry-ok-frame'], so3 = E['e03f-retry-ok-300ms'];
    ok('03a', s.Speed === 0 && !s.Auto && !s.DynamicVisible && s.Readout === '—' && s.ModeId === 'save_failed' && s.AlertId === 'save_failed' && s.d === E.pre03.d && s.Exterior === '远望站  ·  保存暂停\n—');
    ok('03b', s3.d === E.pre03.d && s3.Speed === 0 && s3.AlertId === 'save_failed');
    ok('03c', sf.AlertId === 'save_failed' && sf.Speed === 0 && !sf.Auto && sf.d === E.pre03.d && sf3.d === E.pre03.d && sf3.AlertId === 'save_failed');
    ok('03d', so.Auto && so.Speed === 0 && so.ModeId === 'arrive' && so.AlertId === '' && so.DynamicVisible && so.d === E.pre03.d && so3.Auto && near(so3.Speed, 1.2, .07) && so3.d < E.pre03.d);
    f302[r] = fail; }
  run.e302_01_repeatedCKeepsNavigating = !f302[1080].some(x => x.startsWith('01')) && !f302[720].some(x => x.startsWith('01'));
  run.e302_02_collisionStopsAndRestartsFromZero = !f302[1080].some(x => x.startsWith('02')) && !f302[720].some(x => x.startsWith('02'));
  run.e302_03_saveFailureHoldsAndRetries = !f302[1080].some(x => x.startsWith('03')) && !f302[720].some(x => x.startsWith('03'));
  run.e302_sameStateAt720 = Object.keys(EV[1080]).every(k => JSON.stringify(EV[1080][k]) === JSON.stringify(EV[720][k]));
  notes.e302 = { failed: f302, frames: EV[1080] };
  run.noCargoOrCreditsOnHelm = Object.keys(K).every(k => !/货舱/.test(K[k]) && !/\bCR\b/.test(K[k]));
  run.sameStateAt720 = Object.keys(K).every(k => K[k] === KF[720][k]);
  const passed = Object.values(run).every(Boolean) && !errors.length;
  fs.writeFileSync(path.join(OUT, 'projection-check.json'), JSON.stringify({ passed, checks: Object.keys(run).length, run, notes, pageErrors: errors, keyframes: Object.keys(K) }, null, 1), 'utf8');
  console.log(JSON.stringify({ passed, checks: Object.keys(run).length, failed: Object.entries(run).filter(([, v]) => !v).map(([k]) => k), diffs, pageErrors: errors.slice(0, 5) }));
  await browser.close();
})();
