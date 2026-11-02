// ART-UI-07-BERTH-HANDOFF (Claude, MAIN305): keyframes at 1080p and 720p, the reduced-motion end states, one keyboard-driven clip and the
// checks for 手动停稳 -> C 自动停靠 -> 交付 -> 第一车入库, one BR-002 run (Berth305/r2), seat view throughout as the run was captured.
// The keyframes are played live from the run's first instant (the navigator's approach) with the keys the native audit pressed:
// X to rest 292 m out, C to the auto-align and the berth, the helm delivery refused once and retried, the first carrier's grip and store,
// F2 browsed while unloading (trade, orders, refits), F1, and the queue home.
// Usage: node berth_shots.js <playwright-core dir> <edge exe> <berth-sample.html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, extra = '') {
    const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r === 1080 ? 1080 : 720 } }); p.on('pageerror', e => errors.push(String(e)));
    await p.goto(`${base}?clock=manual&r=${r}&fit=0&ui=0${extra}`); await p.evaluate(() => document.fonts.ready); await p.focus('#stage');
    p.step = ms => p.evaluate(ms => __step(ms), ms); p.txt = async (sel = '#layer') => (await p.textContent(sel)).replace(/\s+/g, ' ').trim();
    p.tw = () => p.evaluate(() => __state().TW);
    p.until = async (fn, arg, ms = 16, max = 8000) => { for (let i = 0; i < max; i++) { if (await p.evaluate(fn, arg)) return i; await p.step(ms); } throw new Error('condition never met: ' + fn); };
    p.s = () => p.evaluate(() => { const r = __snap(), F = __fl(), B = __B(); return { d: F.d, v: F.v, T: F.T, docked: F.docked, save: F.save, mode: F.mode, ModeId: r.ModeId, Auto: r.Auto,
      AdviceId: r.AdviceId, Caption: r.TravelCaption, AlertId: r.AlertId, Alert: r.Alert, notice: __notice(), bench: __state().U.bench, bg: __bgKey(), real: __realFor(),
      bal: B.bal, settled: B.settled, failed: B.failed, ph: B.ph, recv: B.recv, onboard: B.bays.reduce((a, b) => a + b, 0), busy: B.jobs.length > 0,
      pending: B.jobs.reduce((a, j, i) => a + (i === 0 && B.ph === 'return' ? 0 : j.units), 0), rover: B.rover }; });
    p.ui = () => p.evaluate(() => { const st = document.getElementById('stage'), s = st.getBoundingClientRect(), k = s.width / 1920;
      const f2 = document.querySelector('[data-tab="dock"]'), cta = document.querySelector('[data-k="cta"]');
      return { f2Off: f2.classList.contains('off'), f2Key: !!f2.querySelector('kbd'), f2Opacity: +getComputedStyle(f2).opacity, alert: document.querySelector('#wrap [data-alert]')?.textContent.trim() || null,
        cta: cta ? { text: cta.textContent.trim(), pri: cta.classList.contains('pri'), kbd: !!cta.querySelector('kbd') } : null, keys: [...document.querySelectorAll('#wrap [data-key]')].map(e => e.dataset.key),
        rover: !!document.querySelector('[data-k="rover"]'), recvArea: !!document.querySelector('[data-k="recv"]'), word: document.querySelector('[data-k="word"]')?.textContent || null,
        buttons: [...document.querySelectorAll('#wrap .b')].map(b => ({ act: b.dataset.act, dis: b.classList.contains('dis'), pri: b.classList.contains('pri'), kbd: !!b.querySelector('kbd'), glyph: b.querySelector('[data-glyph]')?.dataset.glyph || null, text: b.textContent.trim() })),
        dline: document.querySelector('[data-k="dline"]')?.textContent.trim() || null,
        crLines: [...document.querySelectorAll('#over .ntc .cr, #wrap [data-k="dline"] .cr')].map(e => e.getClientRects().length),
        ntcHeight: (document.querySelector('#over .ntc')?.getBoundingClientRect().height || 0) / k, stamp: document.querySelector('#over .fx')?.textContent || '',
        bayText: [...document.querySelectorAll('[data-n^="bay"]')].map(e => e.textContent), onboard: document.querySelector('[data-n="onboard"]')?.textContent || null,
        pending: document.querySelector('[data-n="pending"]')?.textContent || null, page: document.querySelector('.nav .it.on')?.textContent.trim() || null,
        failLines: (document.getElementById('layer').textContent.match(/失败/g) || []).length }; });
    return p;
  }
  const KF = {}, ST = {}, UI = {}, CLIPKEYS = [];
  // the run, played live from its first instant; each keyframe after the key the native audit pressed (BerthHandoff305)
  async function seq(p, r, dir) {
    const shot = async n => { await p.screenshot({ path: path.join(dir, n + '.png') }); KF[r][n] = await p.txt(); ST[r][n] = await p.s(); UI[r][n] = await p.ui(); };
    await p.evaluate(() => __restart()); await shot('k01-approach');
    await p.keyboard.press('x'); await p.until(() => __fl().v === 0); await p.step(120); await shot('k02-stopped');
    const f2 = await p.s(); await p.keyboard.press('F2'); await p.step(50); ST[r].f2WhileStopped = { before: f2.bench, after: (await p.s()).bench };
    await p.keyboard.press('c'); await p.until(() => __fl().mode === 'docking'); await shot('k03-auto-align');
    await p.until(() => __fl().docked); await p.step(400); await shot('k04-berthed');
    await p.evaluate(() => __save({ next: true })); await p.keyboard.press('Enter'); await p.step(200); await shot('k05-delivery-refused');
    await p.keyboard.press('Enter'); await p.step(600); await shot('k06-delivered-fetch');
    await p.until(() => __B().ph === 'haul'); await p.step(200); await shot('k07-first-carry');
    await p.until(() => __B().recv === 8); await p.step(200); await shot('k08-first-received');
    await p.keyboard.press('F2'); await p.step(200); await shot('k09-f2-trade-unloading');
    const before = await p.s(); await p.keyboard.press('Enter'); await p.step(100); ST[r].enterOnHatched = { before, after: await p.s() };
    await p.keyboard.press('2'); await p.step(120); await shot('k10-f2-orders-unloading');
    await p.keyboard.press('3'); await p.step(120); await shot('k11-f2-refit-unloading');
    await p.keyboard.press('F1'); await p.step(200); await shot('k12-f1-unloading');
    await p.keyboard.press('F3'); await p.until(() => __B().ph === 'idle'); await p.step(200); await shot('k13-parked');
  }
  // the reduced-motion end states: 16 ms after each event the final state is there; the same with normal motion (1080p) for the sheet
  async function events(q, take) {
    await q.evaluate(() => __frame('stopped')); await q.keyboard.press('c'); await q.until(() => __fl().docked); await take('r01-docked');
    await q.evaluate(() => __save({ next: true })); await q.keyboard.press('Enter'); await q.step(16); await take('r02-delivery-refused');
    await q.keyboard.press('Enter'); await q.step(16); await take('r03-delivery-accepted');
    await q.until(() => __B().ph === 'haul'); await take('r04-first-grip');
    await q.until(() => __B().recv === 8); await take('r05-first-store'); }
  const RED = {};
  for (const r of [1080, 720]) {
    KF[r] = {}; ST[r] = {}; UI[r] = {}; const dir = mk(path.join(OUT, 'keyframes', String(r))); const p = await open(r); await seq(p, r, dir); await p.close();
    const rd = mk(path.join(OUT, 'reduced', String(r))); const q = await open(r, '&reduced=1'); RED[r] = {};
    await events(q, async n => { await q.screenshot({ path: path.join(rd, n + '.png') }); RED[r][n] = { tw: await q.tw(), ui: await q.ui() }; }); await q.close();
    if (r === 1080) { const nd = mk(path.join(OUT, 'normal16')); const n = await open(r); await events(n, k => n.screenshot({ path: path.join(nd, k + '.png') })); await n.close(); }
  }
  // ---------- the clip (1080p, 40 ms frames): the approach -> X, braking to rest -> F2 (nothing) -> C, the navigator and the auto-align ->
  // the berth -> Enter with the write refused -> Enter again -> the work bench, the carrier -> the first grip -> the first store -> F2,
  // Enter on the hatched action -> F3. Long stretches run at x4, marked on the stage. ----------
  { const dir = mk(path.join(OUT, 'clips', '07-berth-handoff')); const p = await open(1080); const keys = []; let i = 0;
    const snap = async () => { await p.screenshot({ path: path.join(dir, `f${String(i).padStart(3, '0')}.png`) }); i++; await p.step(40); };
    const hold = async n => { for (let k = 0; k < n; k++) await snap(); };
    const key = async (how, k) => { await p.keyboard[how](k); keys.push([i, how + ' ' + k]); };
    const rate = s => p.evaluate(s => __speed(s), s);
    const holdUntil = async (fn, max = 500) => { for (let k = 0; k < max && !(await p.evaluate(fn)); k++) await snap(); };
    await p.evaluate(() => { __restart(); __set({ freeze: true }); }); await hold(16);
    await p.evaluate(() => __set({ freeze: false })); await key('press', 'x'); await holdUntil(() => __fl().v === 0); await hold(16);
    await key('press', 'F2'); await hold(10);
    await key('press', 'c'); await rate(4); await holdUntil(() => __fl().mode === 'docking'); await rate(1); await hold(16);
    await rate(4); await holdUntil(() => __fl().docked); await rate(1); await hold(30);
    await p.evaluate(() => { __save({ next: true }); __note('样板：这次交付写盘失败'); }); await hold(6); await key('press', 'Enter'); await hold(34);
    await key('press', 'Enter'); await hold(22);
    await rate(4); await holdUntil(() => __B().ph === 'haul'); await rate(1); await hold(18);
    await rate(4); await holdUntil(() => __B().recv === 8); await rate(1); await hold(18);
    await key('press', 'F2'); await hold(12); await key('press', 'Enter'); await hold(10); await key('press', '2'); await hold(10); await key('press', 'F3'); await hold(12);
    fs.writeFileSync(path.join(dir, 'keys.json'), JSON.stringify(keys)); CLIPKEYS.push(...keys); await p.close(); }
  // ---------- checks ----------
  const run = {}, notes = {}; const K = KF[1080], S = ST[1080], U = UI[1080]; const near = (a, b, t) => Math.abs(a - b) <= t;
  notes.clipKeys = CLIPKEYS;
  // every one of the run's ten instants, loaded into the sample, reads back as the run recorded it
  let p = await open(1080); const N = await p.evaluate(() => __n305), C4 = await p.evaluate(() => __c4), d305 = [];
  for (const [e, f] of Object.entries(N)) { await p.evaluate(e => __frame(e), e); const s = await p.s(), u = await p.ui();
    const cmp = { dock: [s.docked ? 'relay' : '', f.dock], speed: [near(s.v, f.speedMps, 1e-6), true], docking: [s.mode === 'docking', f.docking], saveFailed: [s.save, f.saveFailed],
      credits: [s.bal, f.credits], stage: [s.settled ? 'settled' : 'rendezvous', f.stage], cargoBusy: [s.busy, f.cargoBusy], onBoard: [s.onboard, f.cargoOnBoard], pending: [s.pending, f.pending],
      received: [s.recv, f.received], deliveryButton: [!!u.cta, f.deliveryButton] };
    for (const [k, [a, b]] of Object.entries(cmp)) if (a !== b) d305.push(`${e}.${k}: sample ${JSON.stringify(a)}, run ${JSON.stringify(b)}`); }
  run.run305InstantsMatch = !d305.length && Object.keys(N).length === 10; notes.run305 = { instants: Object.keys(N), fieldsPerInstant: 11, diffs: d305 };
  // the installed texts of each instant are on the sample's screen where the sample draws that control (sample keyframes, played live)
  const TEXTS = { 'k02-stopped': ['自动停靠', '制动中'], 'k03-auto-align': ['自动停靠', '已抵达 · 自动对位'], 'k04-berthed': ['停靠', '远望站', '货舱', '交付并卸货', '已停靠 · 可卸货结算'],
    'k05-delivery-refused': ['重试交付', '交付保存失败，货物和余额未变。', '保存暂停'], 'k06-delivered-fetch': ['本次卸货', '空车取货', '还要卸', '货位 1', '查看新订单', '启航', '结算 +1630 CR · 卸货中'],
    'k07-first-carry': ['载货入库', '还要卸'], 'k08-first-received': ['空车返回', '还要卸'], 'k09-f2-trade-unloading': ['远望站', '交易', '委托', '升级', '船员', '账本', '委托加工', '矿料', '余额'],
    'k13-parked': ['已归位', '已入库', '查看新订单', '启航'] };
  const tmiss = []; for (const [k, ts] of Object.entries(TEXTS)) for (const t of ts) if (!K[k].includes(t)) tmiss.push(`${k}: ${t}`);
  run.installedTextsShown = !tmiss.length; notes.textMisses = tmiss;
  // C from the 292 m stop: the navigator slows below 1 m/s inside 132 m (the run: 0.5986 m/s at the auto-align frame) and docks
  await p.evaluate(() => __frame('stopped')); await p.keyboard.press('c'); let t0 = 0, alignAt = null;
  while (!(await p.evaluate(() => __fl().docked)) && t0 < 30000) { await p.step(16); t0 += 16; if (alignAt === null && (await p.evaluate(() => __fl().mode)) === 'docking') alignAt = { t: t0 / 1000, ...(await p.evaluate(() => ({ d: __fl().d, v: __fl().v }))) }; }
  run.navigatorAutoAlignsAndDocks = alignAt && alignAt.d < 132 && alignAt.v < 1 && t0 < 30000; notes.navigator = { autoAlign: alignAt, dockedAfterC: t0 / 1000, runAutoAlignSpeed: N.docking.speedMps }; await p.close();
  // backdrops: each helm instant stands on the run's own client frame at its own size; the benches on the berthed frame, dimmed
  const BGW = { k01: 'real-approach', k02: 'real-stopped', k03: 'real-docking', k04: 'real-berthed', k05: 'real-write-failed', k12: 'real-berthed' };
  const bgOk = []; for (const r of [1080, 720]) for (const k of Object.keys(UI[r])) { const want = BGW[k.slice(0, 3)] ? `${BGW[k.slice(0, 3)]}@${r}` : `real-berthed@${r}|dim`; bgOk.push([k, r, ST[r][k].bg === want]); }
  run.backdropsAsCaptured = bgOk.length === 26 && bgOk.every(x => x[2]); notes.backdropMisses = bgOk.filter(x => !x[2]);
  // 1) stopped is not docked: 0 m/s, 待命, 292 m, C reads 自动停靠 (the only key), F2 dark with no key, pressed it does nothing, no delivery
  const k2 = S['k02-stopped'], u2 = U['k02-stopped'];
  run.stoppedIsNotDocked = k2.v === 0 && k2.ModeId === 'idle' && k2.Caption === '自动停靠' && !k2.docked && near(k2.d, 292, .6) && u2.f2Off && !u2.f2Key && JSON.stringify(u2.keys) === '["C"]'
    && !u2.cta && S.f2WhileStopped.before === 'helm' && S.f2WhileStopped.after === 'helm';
  // the navigator's own stop: below 1 m/s it auto-aligns (自动停靠, 自动停靠中, no C key); still no port, no delivery
  const k3 = S['k03-auto-align'], u3 = U['k03-auto-align'];
  run.autoAlignIsNotDocked = k3.ModeId === 'docking' && k3.Caption === '自动停靠中' && k3.v < 1 && k3.d < 132 && !k3.docked && u3.f2Off && !u3.keys.includes('C') && !u3.cta && k3.notice === '已抵达 · 自动对位';
  // 2) the dock confirmed: F2 lit with its key, the installed notice, the docked plate with 交付并卸货 on Enter
  const k4 = S['k04-berthed'], u4 = U['k04-berthed'];
  run.dockConfirmedOpensDelivery = k4.docked && k4.ModeId === 'docked' && !u4.f2Off && u4.f2Key && k4.notice === '已停靠 · 可卸货结算' && u4.cta && u4.cta.text.startsWith('交付并卸货') && u4.cta.pri && u4.cta.kbd;
  // the refused write stays on the helm: 758 CR, 24 U, no carrier, one failure line, 重试交付 in the same place; a failing retry stays,
  // a good retry delivers and the work bench takes over
  const k5 = S['k05-delivery-refused'], u5 = U['k05-delivery-refused'];
  p = await open(1080); await p.evaluate(() => { __frame('berthed'); __save({ next: true, always: true }); }); await p.keyboard.press('Enter'); await p.step(30); await p.keyboard.press('Enter'); await p.step(30);
  const rf = await p.s(); await p.evaluate(() => __save({ always: false })); await p.keyboard.press('Enter'); await p.step(30); const rk = await p.s(); await p.close();
  run.refusedDeliveryStaysOnHelm = k5.bench === 'helm' && k5.save && k5.failed && k5.bal === 758 && k5.onboard === 24 && !k5.rover && !k5.settled && k5.notice === null && u5.failLines === 1
    && u5.alert === '交付保存失败，货物和余额未变。' && u5.cta && u5.cta.text.startsWith('重试交付') && u5.cta.kbd
    && rf.bench === 'helm' && rf.failed && rf.bal === 758 && rk.settled && rk.bench === 'work' && rk.bal === 2388 && !rk.save;
  // 3) the carrier: only after the delivery is written - the receipt and the notice, +1630 CR, the work bench, the carrier setting off empty
  const k6 = S['k06-delivered-fetch'], u6 = U['k06-delivered-fetch'];
  run.carrierOnlyAfterDelivery = !U['k04-berthed'].rover && !u5.rover && k6.bench === 'work' && u6.rover && u6.recvArea && k6.bal === 2388 && k6.settled && k6.ph === 'fetch' && u6.onboard === '24'
    && u6.pending === '20' && u6.word === '空车取货' && k6.notice === '结算 +1630 CR · 卸货中' && /结算已保存/.test(u6.dline || '');
  // the first carrier: leaving bay 1 the hold is 16 U with 20 still to unload; stored, 12 to go (two frames, as in the run)
  const u7 = U['k07-first-carry'], u8 = U['k08-first-received'];
  run.firstCarryThenStore = u7.bayText[0] === '0 / 8 U' && u7.onboard === '16' && u7.pending === '20' && u7.word === '载货入库' && u8.pending === '12' && S['k08-first-received'].recv === 8 && u8.word === '空车返回';
  // the queue follows the run's measured edges (settlement305): phase, pending, aboard and received at all 13 samples, within one 8 ms step
  p = await open(1080); await p.evaluate(() => __frame('berthed')); await p.keyboard.press('Enter');
  await p.evaluate(() => { for (let i = 0; i < 9000 && __B().ph !== 'idle'; i++) __step(8); }); const phases = await p.evaluate(() => __B().phases); await p.close();
  const ps = C4.phaseSamples, qd = []; if (phases.length !== ps.length) qd.push(`samples ${phases.length} vs ${ps.length}`);
  ps.forEach((s, i) => { const g = phases[i]; if (!g) return; if (!near(g[0], s.s, .009) || g[1] !== s.phase || g[2] !== s.remaining || g[3] !== s.onBoard || g[4] !== s.received) qd.push(`#${i}: sample ${JSON.stringify(g)}, run ${JSON.stringify([s.s, s.phase, s.remaining, s.onBoard, s.received])}`); });
  run.queueMatchesRun = !qd.length; notes.queue = { phases, diffs: qd };
  // F2 while unloading: browsable (trade -> orders -> refits), each action in place, hatched, the job glyph, no key; Enter does nothing
  const hatch = k => { const b = U[k].buttons.find(x => ['sell', 'buy', 'accept', 'refit'].includes(x.act)); return b && b.dis && !b.kbd && b.glyph === 'ring'; };
  const eh = S.enterOnHatched;
  run.f2BrowsableActionsHatched = hatch('k09-f2-trade-unloading') && hatch('k10-f2-orders-unloading') && hatch('k11-f2-refit-unloading')
    && ['交易1', '委托2', '升级3'].every((t, i) => U[['k09-f2-trade-unloading', 'k10-f2-orders-unloading', 'k11-f2-refit-unloading'][i]].page.replace(/\s/g, '') === t)
    && eh.before.bal === eh.after.bal && eh.after.bench === 'dock';
  // the queue home: 已归位, 已入库 20 U, the carrier gone, 4 U own ore left aboard
  const k13 = S['k13-parked'], u13 = U['k13-parked'];
  run.queueHome = k13.ph === 'idle' && !u13.rover && k13.recv === 20 && u13.onboard === '4' && u13.word === '已归位';
  run.keysOnlyWhereTheyAct = [1080, 720].every(r => Object.values(UI[r]).every(u => u.buttons.every(b => !(b.dis && b.kbd)) && !(u.f2Off && u.f2Key)));
  run.amountAndCrOneLine720 = ['k06-delivered-fetch', 'k07-first-carry'].every(k => UI[720][k].crLines.length >= 1 && UI[720][k].crLines.every(n => n === 1)) && UI[720]['k06-delivered-fetch'].ntcHeight < 60;
  run.oneRunLabelled = Object.values(U).every(u => /Berth305 同一趟 BR-002/.test(u.stamp));
  p = await open(1080); await p.evaluate(() => __frame('stopped')); await p.keyboard.press('c'); const n1 = (await p.s()).notice; await p.keyboard.press('p'); await p.step(50); const n2 = (await p.s()).notice;
  await p.keyboard.press('p'); await p.step(50); const n3 = (await p.s()).notice; await p.close();
  run.noticeHiddenWhilePaused = n1 === '已启航 · 到站自动停靠' && n2 === null && n3 === n1;               // C from the stop: StartJourney's notice
  run.reducedInstant = [1080, 720].every(r => Object.values(RED[r]).every(x => x.tw.length === 0)) && RED[1080]['r01-docked'].ui.f2Opacity === 1 && RED[1080]['r03-delivery-accepted'].ui.rover
    && RED[1080]['r02-delivery-refused'].ui.rover === false && RED[1080]['r02-delivery-refused'].ui.cta.text.startsWith('重试交付');
  run.inputFirstFrame = await (async () => { const q = await open(1080); await q.keyboard.press('x'); const f = await q.evaluate(() => ({ T: __fl().T, mode: __fl().mode })); await q.close(); return f.T === 0 && f.mode === 'manual'; })();
  run.sameStateAt720 = Object.keys(K).every(k => K[k] === KF[720][k]);
  const passed = Object.values(run).every(Boolean) && !errors.length;
  fs.writeFileSync(path.join(OUT, 'berth-check.json'), JSON.stringify({ passed, checks: Object.keys(run).length, run, notes, states: S, pageErrors: errors, keyframes: Object.keys(K) }, null, 1), 'utf8');
  console.log(JSON.stringify({ passed, checks: Object.keys(run).length, failed: Object.entries(run).filter(([, v]) => !v).map(([k]) => k), d305, qd, tmiss, navigator: notes.navigator, bgMiss: notes.backdropMisses, pageErrors: errors.slice(0, 5) }));
  await browser.close();
})();
