// ART-UI-07-HELM (Claude): helm keyframes at real 1080p and 720p (same states), one short clip on the sample's manual clock, and the
// checks: no hold count or credits on the helm, one owner at a time, ETA only on stellar legs, the guide only by hand, actions only while
// they act, alerts in both views and in Read()'s priority, departure gates, motion only on events, reduced motion, 720p = 1080p.
// Usage: node helm_shots.js <playwright-core dir> <edge exe> <helm-sample.html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, extra = '') {
    const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r === 1080 ? 1080 : 720 } }); p.on('pageerror', e => errors.push(String(e)));
    await p.goto(`${base}?clock=manual&r=${r}&fit=0&ui=0${extra}`); await p.evaluate(() => document.fonts.ready); await p.focus('#stage');
    p.step = ms => p.evaluate(ms => __step(ms), ms); p.txt = async () => (await p.textContent('#layer')).replace(/\s+/g, ' ');
    p.until = async (type, max = 60000) => { for (let t = 0; t < max; t += 16) { if ((await p.evaluate(() => __state().LOG)).includes(type)) return true; await p.step(16); } return false; };
    p.al = (k, on) => p.evaluate(([k, on]) => { const b = document.querySelector(`[data-al="${k}"]`); if (__fl()[k] !== on) b.click(); }, [k, on]);
    p.view = v => p.evaluate(v => { if (__fl().view !== v) document.getElementById('bView').click(); }, v);
    p.owner = () => p.evaluate(() => ({ scr: !!document.querySelector('#wrap .scr'), plate: !!document.querySelector('#wrap .plate') }));
    return p;
  }
  const KF = {}, OWN = {};
  for (const r of [1080, 720]) {
    const dir = mk(path.join(OUT, 'keyframes', String(r))); KF[r] = {}; OWN[r] = {};
    const p = await open(r); const shot = async n => { await p.screenshot({ path: path.join(dir, n + '.png') }); KF[r][n] = await p.txt(); OWN[r][n] = await p.owner(); };
    await p.keyboard.press('F2'); await p.keyboard.press('Enter'); await p.keyboard.press('Enter'); await p.until('trade.saved'); await p.keyboard.press('F1'); await p.step(300); await shot('h01-berth-cargo');
    await p.keyboard.press('c'); await p.step(100); await shot('h02-berth-reason');
    await p.until('depart.available'); await p.step(600); await shot('h03-berth-ready');
    await p.keyboard.press('c'); await p.step(2000); await shot('h04-depart-seat');
    await p.evaluate(() => __jump(1)); await p.step(300); await shot('h05-climb-seat');
    await p.evaluate(() => __jump(3)); await p.step(300); await shot('h06-quantum-seat');
    await p.keyboard.press('v'); await p.step(300); await shot('h07-quantum-outside');
    await p.evaluate(() => __jump(5)); await p.step(300); await shot('h08-orbital-outside');
    await p.evaluate(() => __jump(6)); await p.step(300); await shot('h09-arrive-outside');
    await p.keyboard.press('c'); await p.step(300); await shot('h10-manual-guide');
    await p.keyboard.press('x'); await p.step(600); await shot('h11-braking');
    await p.keyboard.press('c'); await p.step(1500); await shot('h12-autodock');
    await p.evaluate(() => __jump('relay')); await p.step(200); await p.keyboard.press('c'); await p.step(100); await shot('h13-relay-deliver');
    await p.evaluate(() => __jump(3)); await p.view('cockpit'); await p.al('save', true); await p.step(300); await shot('h14-save-failed-seat');
    await p.view('external'); await p.step(300); await shot('h15-save-failed-outside');
    await p.al('save', false); await p.al('stop', true); await p.al('cold', true); await p.step(300); await shot('h16-stop-over-cold');
    await p.al('stop', false); await p.al('cold', false); await p.evaluate(() => __jump(0)); await p.view('external'); await p.al('ramp', true); await p.step(300); await shot('h17-ramp');
    await p.al('ramp', false); await p.al('bypass', true); await p.evaluate(() => __jump(6)); await p.step(300); await shot('h18-bypass-limit');
    await p.close();
  }
  // ---------- clip: a mode change, an owner switch, an alert in and out ----------
  { const dir = mk(path.join(OUT, 'clips', '04-helm-modes')); const p = await open(1080);
    await p.evaluate(() => { __jump(2); __fl().t = 5 - .6; }); await p.step(16);
    const plan = { 35: async () => p.keyboard.press('v'), 60: async () => p.al('save', true), 85: async () => p.keyboard.press('c') };
    for (let i = 0; i < 105; i++) { if (plan[i]) await plan[i](); await p.screenshot({ path: path.join(dir, `f${String(i).padStart(3, '0')}.png`) }); await p.step(40); }
    await p.close(); }
  // ---------- checks ----------
  const run = {}; const K = KF[1080], O = OWN[1080];
  const flightKeys = Object.keys(K).filter(k => !/berth|relay/.test(k)), auto = ['h04-depart-seat', 'h05-climb-seat', 'h06-quantum-seat', 'h07-quantum-outside', 'h08-orbital-outside', 'h09-arrive-outside', 'h12-autodock'];
  run.helmHasNoHoldOrCredits = Object.keys(K).every(k => !/货舱/.test(K[k]) && !/\bCR\b/.test(K[k]));
  run.oneOwnerAtATime = flightKeys.every(k => O[k].scr !== O[k].plate) && O['h06-quantum-seat'].scr && O['h07-quantum-outside'].plate;
  run.etaOnlyOnStellarLegs = ['h05-climb-seat', 'h06-quantum-seat', 'h07-quantum-outside', 'h08-orbital-outside'].every(k => /至进近点\s*约\s*\d+\s*秒/.test(K[k])) && ['h04-depart-seat', 'h09-arrive-outside'].every(k => !/至进近点/.test(K[k]) && /距离/.test(K[k]));
  run.guideOnlyByHand = ['h10-manual-guide', 'h11-braking'].every(k => /引导点/.test(K[k]) && /右 12° · 下 3°/.test(K[k])) && auto.every(k => !/引导点/.test(K[k]));
  run.canLeaveOnlyOnAuto = auto.every(k => /可离座/.test(K[k])) && !/可离座/.test(K['h10-manual-guide']) && !/可离座/.test(K['h01-berth-cargo']);
  run.actionsOnlyWhileTheyAct = auto.every(k => !/导航接管|自动停靠 ·|重试保存/.test(K[k].replace('自动停靠 可离座', ''))) && /自动停靠/.test(K['h10-manual-guide']) && /X\s*制动/.test(K['h10-manual-guide']) && !/X\s*制动/.test(K['h11-braking']);
  run.speedScales = /km\/s/.test(K['h06-quantum-seat']) && /m\/s/.test(K['h09-arrive-outside']);
  run.alertInBothViews = ['h14-save-failed-seat', 'h15-save-failed-outside'].every(k => /保存失败 · 航行已暂停/.test(K[k]) && /保存暂停/.test(K[k]) && /重试保存/.test(K[k]));
  run.stopOutranksCold = /防撞停车/.test(K['h16-stop-over-cold']) && !/冷却故障/.test(K['h16-stop-over-cold']);
  run.rampAlert = /舷梯收拢中 · 推进锁定/.test(K['h17-ramp']);
  run.limitShown = /上限 100 m\/s/.test(K['h18-bypass-limit']);
  run.berthGateCargo = /还要卸 4 U/.test(K['h02-berth-reason']) && /可以启航/.test(K['h03-berth-ready']) && !/可以启航/.test(K['h01-berth-cargo']);
  run.berthGateDeliver = /已到目的地，请先卸货结算/.test(K['h13-relay-deliver']) && /先卸货/.test(K['h13-relay-deliver']);
  run.sameStateAt720 = Object.keys(K).every(k => K[k] === KF[720][k]);
  let p = await open(1080);
  run.alertPriorityMatchesRead = await p.evaluate(() => { const F = __fl(), out = []; __jump(3);
    const set = o => { Object.assign(F, { save: false, stop: false, cold: false, ramp: false }, o); return __snap().AlertId; };
    out.push(set({ save: true, cold: true }) === 'save_failed', set({ cold: true }) === 'cold_fault', set({ stop: true, cold: true }) === 'collision_local', set({ ramp: true, cold: true }) === 'ramp', set({ save: true, stop: true }) === 'save_failed');
    set({}); return out.every(Boolean); });
  // input from the first frame: two keys, no frame between them
  await p.evaluate(() => __jump(3)); await p.keyboard.press('v'); await p.keyboard.press('c'); run.inputFirstFrame = await p.evaluate(() => __fl().view === 'external' && __fl().manual);
  await p.keyboard.press('c'); await p.close();
  // motion happens on events only: speed, ETA and distance change every frame without any tween; the mode word ticks when the mode changes
  p = await open(1080); await p.evaluate(() => { __jump(2); __fl().t = 5 - .6; }); await p.step(300);   // let the berth -> seat switch finish first
  const keys = new Set(); for (let i = 0; i < 90; i++) { (await p.evaluate(() => __state().TW)).forEach(k => keys.add(k)); await p.step(33); }
  run.onlyModeTicks = keys.has('n-mode') && [...keys].every(k => k === 'n-mode');
  await p.al('save', true); await p.step(16); const fading = (await p.evaluate(() => __state().TW)).includes('alert'); await p.step(2000);
  run.alertFadesOnceThenHolds = fading && (await p.evaluate(() => __state().TW)).length === 0 && /保存失败/.test(await p.txt());
  await p.keyboard.press('c'); await p.step(16); run.alertClearsAtOnce = !(await p.$('[data-alert]'));
  const log = await p.evaluate(() => __state().LOG); run.flightEvents = ['flight.mode', 'flight.alert', 'flight.retry_save'].every(t => log.includes(t)); await p.close();
  // the cargo job uses the measured fetch time of bay 4 (MAIN300): grab ends 7.459 + .651 s after the job starts
  p = await open(1080); await p.keyboard.press('F2'); await p.keyboard.press('Enter'); await p.keyboard.press('Enter'); await p.until('cargo.started');
  const t0 = await p.evaluate(() => __state().gameT); await p.until('cargo.gripped'); const t1 = await p.evaluate(() => __state().gameT);
  run.fetchUsesMeasuredTime = Math.abs(t1 - t0 - 8.11) < .05; await p.close();
  // reduced motion: owner switch and alert arrive at once
  p = await open(1080, '&reduced=1'); await p.evaluate(() => __jump(3)); await p.keyboard.press('v'); await p.al('save', true); await p.step(16);
  run.reducedInstant = (await p.evaluate(() => __state().TW)).length === 0 && /保存失败/.test(await p.txt()); await p.close();
  const passed = Object.values(run).every(Boolean) && !errors.length;
  fs.writeFileSync(path.join(OUT, 'helm-check.json'), JSON.stringify({ passed, checks: Object.keys(run).length, run, pageErrors: errors, keyframes: Object.keys(K) }, null, 1), 'utf8');
  console.log(JSON.stringify({ passed, checks: Object.keys(run).length, failed: Object.entries(run).filter(([, v]) => !v).map(([k]) => k), pageErrors: errors.slice(0, 5) }));
  await browser.close();
})();
