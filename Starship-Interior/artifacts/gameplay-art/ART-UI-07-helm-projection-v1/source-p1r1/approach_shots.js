// P1r1: the clip strings the real instants together (keys acting on them); reduced end states on the real instants; checks add the
// closing-speed trend, the chase plate covering the installed one, and the installed notice removed where it showed.
// ART-UI-07-HELM-PROJECTION P1 (Claude, MAIN302 / MAIN303): manual approach corrections on the same 启明 -> 远望 approach, seat and chase,
// at real 1080p and 720p: "off the centreline -> turned back" and "too fast -> X -> C", the keyframes being the MAIN303 native frames
// themselves. The reduced-motion end states, one keyboard-interrupted clip on the sample's manual clock (from the native start), and the
// checks: all nine native frames read back field by field, the installed dynamics reproduce the overspeed flight, the stop point holds
// while braking, C reads TravelCaption and hides once navigating, the readings on the instrument and the plate and never on the HUD,
// P0's native frames and the MAIN302 fixes still holding, reduced motion, 720p = 1080p.
// Usage: node approach_shots.js <playwright-core dir> <edge exe> <approach-sample.html> <out dir> <ART-UI-07-helm-projection-main301.json>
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
    p.tw = () => p.evaluate(() => __state().TW); p.fl = () => p.evaluate(() => ({ ...__fl() }));
    p.until = async (fn, arg, ms = 16, max = 4000) => { for (let i = 0; i < max; i++) { if (await p.evaluate(fn, arg)) return; await p.step(ms); } throw new Error('condition never met: ' + fn); };
    p.toD = d => p.until(d => __fl().d <= d + .4, d);
    p.scene = async s => { await p.evaluate(s => __scene(s), s); await p.step(16); };
    p.view = async v => { if ((await p.fl()).view !== v) { await p.keyboard.press('v'); await p.step(300); } };
    p.al = (k, on) => p.evaluate(([k, on]) => { const b = document.querySelector(`[data-al="${k}"]`); if (!!__fl()[k] !== on) b.click(); }, [k, on]);
    p.hold = async (key, ms) => { await p.keyboard.down(key); await p.step(ms); await p.keyboard.up(key); };
    p.s = () => p.evaluate(() => { const r = __snap(), F = __fl(); return { d: F.d, v: F.v, T: F.T, x: F.x, z: F.z, psi: F.psi, ModeId: r.ModeId, Auto: r.Auto, AdviceId: r.AdviceId, Brake: r.Approach.BrakeMetres,
      Right: r.Guide.Right, X: r.Approach.BerthOffset.X, Caption: r.TravelCaption, AlertId: r.AlertId, Readout: r.Readout, Exterior: r.Exterior, DynamicVisible: r.DynamicVisible, Distance: r.Distance,
      NextId: r.NextId, Speed: r.Speed, canLeave: /可离座/.test(document.querySelector('#wrap').textContent) }; });
    p.ui = () => p.evaluate(() => { const b = document.querySelector('[data-k="brake"]');
      return { parts: [...document.querySelectorAll('#wrap > div > *')].map(e => e.className.split(' ')[0]), alert: !!document.querySelector('#wrap [data-alert]'),
        plate: [...document.querySelectorAll('#wrap .plate .s')].map(s => s.textContent.replace(/\s+/g, '')),
        speedWarn: !!document.querySelector('.ins .v.big.warnv, .plate .s .v.warnv [data-c="spd"]'), adv: [...document.querySelectorAll('.adv')].map(e => e.textContent),
        brakeLine: b ? b.getAttribute('stroke') : null, offWarn: !!document.querySelector('.ins .sub.warnt, .plate .v.warnv [data-c="off"]'),
        align: !!document.querySelector('.ins .ret path[stroke="#ffb547"]'), trend: [...document.querySelectorAll('[data-trend]')].map(e => e.dataset.trend),
        plateRect: (() => { const pl = document.querySelector('#wrap .plate'), st = document.getElementById('stage'); if (!pl) return null;
          const a = pl.getBoundingClientRect(), s = st.getBoundingClientRect(), k = s.width / 1920; return [(a.left - s.left) / k, (a.top - s.top) / k, (a.right - s.left) / k, (a.bottom - s.top) / k]; })() }; });
    p.proj = () => p.evaluate(() => [0, 1, 2].map(i => __proj(i)));
    return p;
  }
  // ---------- keyframes: two corrections on the same approach, seat then chase, both sizes ----------
  const KF = {}, ST = {}, UI = {}, PJ = {}, CLIPKEYS = [];
  // the review frames are the MAIN303 native frames themselves (same instant as the native reading): N303 index -> keyframe name
  const FRAMES = [[1, 'a1', 'off-axis'], [2, 'a2', 'corrected'], [3, 'a3', 'c-resumed'], [5, 'b1', 'brake-advised'], [6, 'b2', 'x-pressed'], [7, 'b3', 'slowing'], [8, 'b4', 'c-resumed']];
  const BK = {};
  async function scenes(p, r, view, dir) {
    const shot = async n => { await p.screenshot({ path: path.join(dir, n + '.png') }); KF[r][n] = await p.txt(); ST[r][n] = await p.s(); UI[r][n] = await p.ui(); PJ[r][n] = await p.proj();
      (BK[r] = BK[r] || {})[n] = await p.evaluate(() => __bgKey()); };
    await p.view(view);
    for (const [i, a, b] of FRAMES) { await p.evaluate(i => __frame(i), i); await shot(`${a}-${view}-${b}`); }
  }
  for (const r of [1080, 720]) {
    KF[r] = {}; ST[r] = {}; UI[r] = {}; PJ[r] = {}; const dir = mk(path.join(OUT, 'keyframes', String(r))); const p = await open(r);
    await scenes(p, r, 'seat', dir); await scenes(p, r, 'chase', dir); await p.close();
    // reduced motion: 16 ms after each event the final state is already there - on the real instants, held still (flight time frozen):
    // X on the brake-advised frame, C on the slowing frame, V, then a collision alert
    const ev = async (q, take) => { await q.evaluate(() => { __frame(5); __set({ freeze: true }); }); await q.keyboard.press('x'); await q.step(16); await take('r01-x-braking');
      await q.evaluate(() => { __frame(7); __set({ freeze: true }); }); await q.keyboard.press('c'); await q.step(16); await take('r02-c-takeover');
      await q.keyboard.press('v'); await q.step(16); await take('r03-v-chase'); await q.step(300);
      await q.al('stop', true); await q.step(16); await take('r04-collision'); };
    const rd = mk(path.join(OUT, 'reduced', String(r))); const q = await open(r, '&reduced=1'); await ev(q, n => q.screenshot({ path: path.join(rd, n + '.png') })); await q.close();
    if (r === 1080) { const nd = mk(path.join(OUT, 'normal16')); const n = await open(r); await ev(n, k => n.screenshot({ path: path.join(nd, k + '.png') })); await n.close(); }
  }
  // ---------- clip: the real instants strung together, the keys acting on them (40 ms frames).
  // Over-speed: the brake-advised instant; X (the brake-edge frame); 0.6 s of the installed braking over that frame, the numbers running;
  // the slowing instant fades in; V to the chase; C (the resumed frame); V back. Off the centreline: the off-axis instant; D held 0.6 s
  // over it; the corrected instant fades in (1.2 -> 3.2 s is not sampled; said on screen); C; P, P. ----------
  { const dir = mk(path.join(OUT, 'clips', '06-approach-correction')); const p = await open(1080); const keys = []; let i = 0;
    const snap = async () => { await p.screenshot({ path: path.join(dir, `f${String(i).padStart(3, '0')}.png`) }); i++; await p.step(40); };
    const hold = async n => { for (let k = 0; k < n; k++) await snap(); };
    const key = async (how, k) => { await p.keyboard[how](k); keys.push([i, how + ' ' + k]); };
    const set = o => p.evaluate(o => __set(o), o);
    await p.evaluate(() => { __frame(5); __set({ freeze: true }); }); await hold(20);
    await key('press', 'x'); await hold(4);
    await set({ freeze: false, hold: true, note: 'X 后 0.6 s：读数按现装制动走，底图停在按 X 当帧' }); await hold(15);
    await p.evaluate(() => { __frameSoft(7); __set({ freeze: true, hold: false, note: '' }); }); await hold(12);
    await key('press', 'v'); await hold(12);
    await key('press', 'c'); await hold(16);
    await key('press', 'v'); await hold(8);
    await p.evaluate(() => { __frameSoft(1); __set({ freeze: true }); }); await hold(16);
    await key('down', 'd'); await set({ freeze: false, hold: true, note: '实测 1.2 s → 3.2 s 之间未取样，底图停在 1.2 s' }); await hold(15); await key('up', 'd');
    await p.evaluate(() => { __frameSoft(2); __set({ freeze: true, hold: false, note: '' }); }); await hold(14);
    await key('press', 'c'); await hold(14);
    await key('press', 'p'); await hold(8); await key('press', 'p'); await hold(6);
    fs.writeFileSync(path.join(dir, 'keys.json'), JSON.stringify(keys)); CLIPKEYS.push(...keys); await p.close(); }
  // ---------- checks ----------
  const run = {}, notes = {}; const K = KF[1080], S = ST[1080], U = UI[1080], P = PJ[1080];
  const near = (a, b, t) => Math.abs(a - b) <= t;
  notes.clipKeys = CLIPKEYS;
  // every MAIN303 native frame, loaded into the sample, reads back as the native reading: mode, navigator, distance, speed, offset,
  // bearing, advice, braking estimate, readout (the offset's sign is the pilot's side: sample x = -native X on this approach)
  let p = await open(1080); const n303 = await p.evaluate(() => __n303), d303 = [];
  for (let i = 0; i < n303.length; i++) { await p.evaluate(i => __frame(i), i); const s = await p.s(), f = n303[i], A = f.mode === 'manual' || f.mode === 'braking';
    const cmp = { modeId: [s.ModeId, f.mode], auto: [s.Auto, f.auto], distance: [near(s.d, f.distanceM, .01), true], speed: [s.v, f.speedMps], right: [near(s.Right, f.rightDeg, 1e-6), true],
      offsetX: [A ? near(-s.X, f.berthOffsetM[0], 1e-6) : true, true], advice: [s.AdviceId, f.adviceId], brake: [near(s.Brake, f.brakeM, .01), true], readout: [s.Readout, f.readout], alert: [s.AlertId, f.alertId] };
    for (const [k, [a, b]] of Object.entries(cmp)) if (a !== b) d303.push(`${f.case}/${f.event}.${k}: sample ${JSON.stringify(a)}, native ${JSON.stringify(b)}`); }
  run.main303FramesMatch = !d303.length && n303.length === 9; notes.main303 = { frames: n303.length, fieldsPerFrame: 10, diffs: d303 };
  // the installed manual dynamics reproduce the overspeed flight: from the shared start, W from the first frame until the brake advice,
  // X there, C 0.6 s later at the speed it has (native: advice at 3.56 s, 145.4 m, 77.6 m/s; 0.6 s later 102.6 m, 65.6 m/s)
  await p.scene('native'); await p.keyboard.down('w'); let t = 0; while ((await p.s()).AdviceId !== 'brake' && t < 8000) { await p.step(20); t += 20; }
  const adv = await p.s(); await p.keyboard.up('w'); await p.keyboard.press('x'); const edge = await p.s(); await p.step(600); const slow = await p.s(); await p.keyboard.press('c'); const res = await p.s();
  run.dynamicsReproduceOverspeed = near(t / 1000, 3.56, .2) && near(adv.d, 145.4, 4) && near(adv.v, 77.6, 2) && edge.ModeId === 'braking' && edge.v === adv.v
    && near(adv.v - slow.v, 12, .05) && near(slow.d, 102.6, 5) && res.Auto && res.v === slow.v && res.ModeId === 'arrive';
  notes.replay = { adviceAt: t / 1000, advice: { d: adv.d, v: adv.v }, slowing: { d: slow.d, v: slow.v }, resumed: { v: res.v } };
  // Stop(): after X the stop point (distance - v^2/40) does not move while the ship brakes at 20 m/s2 (native 145.4 - 150.5 and 102.6 - 107.6)
  run.stopPointHoldsWhileBraking = edge.T === 0 && near(edge.d - edge.Brake, slow.d - slow.Brake, .6) && near(n303[5].distanceM - n303[5].brakeM, n303[7].distanceM - n303[7].brakeM, .2);
  notes.stopPoint = { sample: [edge.d - edge.Brake, slow.d - slow.Brake], native: [n303[5].distanceM - n303[5].brakeM, n303[7].distanceM - n303[7].brakeM] };
  await p.close();
  // every review frame stands on the real client frame of its instant (Helm303/r2), at its own size, and C reads that frame's actual TravelCaption
  p = await open(1080); const REALM = await p.evaluate(() => __real); await p.close(); const realOk = [], capOk = [];
  for (const r of [1080, 720]) for (const [i, a, b] of FRAMES) for (const v of ['seat', 'chase']) { const k = `${a}-${v}-${b}`, f = n303[i], m = REALM[`${f.case}-${f.event}-${v}`][String(r)];
    realOk.push(BK[r][k] === `real-${f.case}-${f.event}-${v}@${r}`); capOk.push(ST[r][k].Caption === m.travelCaption); }
  run.realClientFramesAsBackdrops = realOk.length === 28 && realOk.every(Boolean); run.travelCaptionAsClient = capOk.every(Boolean);
  // X and C on a real instant step to the native frame where the flight did the same; time passing leaves the instant
  p = await open(1080); await p.evaluate(() => __frame(5)); await p.keyboard.press('x'); const kx = await p.evaluate(() => __bgKey());
  await p.evaluate(() => __frame(7)); await p.keyboard.press('c'); const kc = await p.evaluate(() => __bgKey()); await p.step(40); const kt = await p.evaluate(() => __bgKey());
  run.realFramesStepWithXAndC = kx === 'real-overspeed-brake_edge-seat@1080' && kc === 'real-overspeed-resumed-seat@1080' && kt === 'seat@1080'; await p.close();
  // P1r1: the closing-speed trend on the instrument and the plate - rising before X (and while turning back under W), falling after it
  run.trendShowsTheChange = ['seat', 'chase'].every(v => { const t = n => UI[1080][Object.keys(UI[1080]).find(k => k.startsWith(`${n}-${v}`))].trend;
    return t('b1').includes('up') && t('b3').includes('down') && t('b4').includes('down') && t('a2').includes('up'); }) && near(ST[1080]['b3-seat-slowing'].v - 77.6, -12, .05);
  // the chase plate covers the installed plate (578,920 - 1342,1041) at both sizes, so nothing of it shows and nothing under it was repainted
  run.plateCoversInstalledPlate = [1080, 720].every(r => Object.keys(UI[r]).filter(k => k.includes('-chase-')).every(k => { const q = UI[r][k].plateRect;
    return q && q[0] <= 578 && q[1] <= 920 && q[2] >= 1342 && q[3] >= 1041; }));
  // the installed notice "制动中 J 日志" was found and removed exactly where the client showed it
  const noticed = Object.entries(REALM).flatMap(([k, m]) => Object.entries(m).filter(([, x]) => x.notice).map(([r]) => k + '@' + r)).sort();
  run.installedNoticeRemoved = JSON.stringify(noticed) === JSON.stringify(['overspeed-brake_edge-chase@1080', 'overspeed-brake_edge-chase@720', 'overspeed-brake_edge-seat@1080',
    'overspeed-brake_edge-seat@720', 'overspeed-slowing-seat@1080', 'overspeed-slowing-seat@720']); notes.noticePatched = noticed;
  // off the centreline (|BerthOffset.X| >= 6) on the instrument and the plate; back on it (< 6) teal; the hollow align mark only while off
  run.offsetShownThenCleared = ['seat', 'chase'].every(v => U[`a1-${v}-off-axis`].offWarn && !U[`a2-${v}-corrected`].offWarn) && U['a1-seat-off-axis'].align && !U['a2-seat-corrected'].align;
  // free flight (the layered window): 远望站 sits 30 deg right of the nose on the off-axis pose, about 3 deg left on the corrected one
  run.freeFlightWindowFollowsBearing = P['a1-seat-off-axis'][0].x > 1400 && near(P['a2-seat-corrected'][0].x, 916, 3);
  notes.window = { offAxis: P['a1-seat-off-axis'], corrected: P['a2-seat-corrected'] };
  // the brake advice in amber on the instrument (speed, braking line, advice) and the plate, never on the HUD; after C it is gone
  run.brakeAdviceOnInstrumentAndPlate = ['b1', 'b2', 'b3'].every(b => ['seat', 'chase'].every(v => { const k = Object.keys(U).find(n => n.startsWith(`${b}-${v}`));
    return U[k].adv.includes('减速 · 快到引导点') && U[k].speedWarn; })) && ['b1', 'b2', 'b3'].every(b => U[Object.keys(U).find(n => n.startsWith(`${b}-seat`))].brakeLine === '#ffb547')
    && !U['b4-seat-c-resumed'].adv.length && !U['b4-seat-c-resumed'].speedWarn && U['b4-seat-c-resumed'].brakeLine === null;
  // C reads this frame's TravelCaption (自动停靠 by hand near 远望) and is hidden once the navigator has the ship
  run.cKeycapFromTravelCaption = ['a1-seat-off-axis', 'a2-seat-corrected', 'b1-seat-brake-advised', 'b2-seat-x-pressed', 'b3-seat-slowing'].every(k => S[k].Caption === '自动停靠' && /C\s*自动停靠/.test(K[k]))
    && ['a3-seat-c-resumed', 'b4-seat-c-resumed'].every(k => S[k].Caption === '导航接管中' && !/C\s*(自动停靠|导航接管)/.test(K[k]));
  run.hudOnlyForAlerts = Object.keys(U).every(k => !U[k].alert && U[k].parts.every(c => ['ins', 'plate', 'holdnote', 'alertpos'].includes(c)));
  run.plateKeepsExteriorReadout = ['a1-chase-off-axis', 'b1-chase-brake-advised', 'b4-chase-c-resumed'].every(k => { const e = S[k].Exterior.split('\n'), pl = U[k].plate;
    return pl[0].startsWith('目的地' + e[0].split('  ·  ')[0]) && pl[1].startsWith('模式' + e[0].split('  ·  ')[1]) && pl[2].startsWith(('航速' + e[1].split('  ·  ')[0]).replace(/\s/g, '')); })
    && U['b4-chase-c-resumed'].plate.length === 4 && U['a1-chase-off-axis'].plate.length === 5;
  p = await open(1080);
  // helm input takes the ship back from the navigator (Tick: Cruise = Docking = false); W opens the throttle at 60 m/s per second
  await p.scene('approach'); await p.step(300); await p.keyboard.down('a'); await p.step(16); const h = await p.s(); await p.keyboard.up('a');
  await p.keyboard.down('w'); await p.step(500); await p.keyboard.up('w'); const w = await p.s();
  run.helmInputTakesOver = !h.Auto && h.ModeId !== 'arrive' && near(w.T, 30, 1.5) && w.ModeId === 'manual';
  // C in manual hands the ship to the navigator; repeated C keeps it (E302-01)
  await p.keyboard.press('c'); const c1 = await p.s(); await p.keyboard.press('c'); const c2 = await p.s(); run.repeatedCKeepsNavigating = c1.Auto && c2.Auto && c1.T === 0 && c2.v === c1.v;
  await p.close();
  // P0's native frames still hold on the navigator approach
  p = await open(1080); await p.toD(296); const got = {};
  const grab = () => p.evaluate(() => { const r = __snap(); return { modeId: r.ModeId, mode: r.Mode, auto: r.Auto, docked: r.Docked, dynamicVisible: r.DynamicVisible, segment: r.Segment,
    destination: r.Destination, distance: r.Distance, eta: r.Eta, speedMps: Math.round(r.Speed), bearingValid: r.Guide.Valid, adviceId: r.AdviceId, readout: r.Readout, exterior: r.Exterior }; });
  got.autoApproach = await grab(); await p.keyboard.press('x'); got.brakeEdge = await grab(); await p.step(600); got.manualAfter600ms = await grab();
  await p.keyboard.press('c'); got.navigatorResumed = await grab(); await p.keyboard.press('p'); got.paused = await grab(); await p.close();
  const diffs = []; let compared = 0;
  for (const f of NATIVE) for (const k of Object.keys(got[f.frame])) if (k in f) { compared++; if (JSON.stringify(f[k]) !== JSON.stringify(got[f.frame][k])) diffs.push(`${f.frame}.${k}: native ${JSON.stringify(f[k])}, sample ${JSON.stringify(got[f.frame][k])}`); }
  run.nativeFramesMatch = !diffs.length && compared >= 60; notes.native = { fieldsCompared: compared, diffs };
  // MAIN302 fixes still hold: a collision stops at once and restarts from 0; a failed save holds and a good retry restarts from 0
  p = await open(1080); await p.toD(296); const pre = await p.s(); await p.al('stop', true); const cs = await p.s(); await p.step(300); const cs3 = await p.s(); await p.keyboard.press('c'); const cr = await p.s();
  await p.step(1000); const pre3 = await p.s(); await p.al('save', true); const sv = await p.s(); await p.step(300); const sv3 = await p.s(); await p.keyboard.press('c'); const so = await p.s(); await p.close();
  run.e302StillHolds = cs.Speed === 0 && !cs.Auto && cs.d === pre.d && cs3.d === pre.d && !cs.canLeave && cr.Auto && cr.Speed === 0 && cr.AlertId === ''
    && sv.Speed === 0 && !sv.Auto && sv.Readout === '—' && sv3.d === pre3.d && so.Auto && so.Speed === 0 && so.AlertId === '';
  // reduced motion: nothing tweens; the final state is there on the next frame
  p = await open(1080, '&reduced=1'); await p.scene('fast'); await p.keyboard.press('x'); await p.step(16); const r1 = (await p.tw()).length === 0 && /制动/.test(await p.txt('#wrap .ins'));
  await p.keyboard.press('v'); await p.step(16); const r2 = (await p.tw()).length === 0 && !!(await p.$('#wrap .plate'));
  await p.al('stop', true); await p.step(16); run.reducedInstant = r1 && r2 && (await p.tw()).length === 0 && !!(await p.$('[data-alert]')); await p.close();
  // input from the first frame
  p = await open(1080, '&scene=fast'); await p.keyboard.press('x'); const f0 = await p.fl(); run.inputFirstFrame = f0.T === 0 && f0.mode === 'manual'; await p.close();
  run.noCargoOrCreditsOnHelm = Object.keys(K).every(k => !/货舱/.test(K[k]) && !/\bCR\b/.test(K[k]));
  run.sameStateAt720 = Object.keys(K).every(k => K[k] === KF[720][k]);
  const passed = Object.values(run).every(Boolean) && !errors.length;
  fs.writeFileSync(path.join(OUT, 'approach-check.json'), JSON.stringify({ passed, checks: Object.keys(run).length, run, notes, states: S, pageErrors: errors, keyframes: Object.keys(K) }, null, 1), 'utf8');
  console.log(JSON.stringify({ passed, checks: Object.keys(run).length, failed: Object.entries(run).filter(([, v]) => !v).map(([k]) => k), diffs, pageErrors: errors.slice(0, 5) }));
  await browser.close();
})();
