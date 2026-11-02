// ART-UI-07-MOTION (Claude): keyframes at real 1080p and 720p (same states), three short clips (frame-exact on the sample's manual clock),
// and the behaviour checks: event order, counts that change only on their event, interruption, failure without success, one-shot
// emphases, reopening, reduced motion, input from the first frame.
// Usage: node motion_shots.js <playwright-core dir> <edge exe> <motion-sample.html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = [];
const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, extra = '') {
    const w = r === 1080 ? 1920 : 1280, h = r === 1080 ? 1080 : 720; const p = await browser.newPage({ viewport: { width: w, height: h } });
    p.on('pageerror', e => errors.push(String(e)));
    await p.goto(`${base}?clock=manual&r=${r}&fit=0&ui=0${extra}`); await p.evaluate(() => document.fonts.ready); await p.focus('#stage');
    await p.evaluate(() => { window.__ins = { rsweep: 0, usweep: 0 }; new MutationObserver(ms => { for (const m of ms) for (const n of m.addedNodes) if (n.nodeType === 1) {
      if (n.matches('[data-k="rsweep"]') || n.querySelector('[data-k="rsweep"]')) __ins.rsweep++; if (n.matches('[data-k^="usweep"]') || n.querySelector('[data-k^="usweep"]')) __ins.usweep++; } })
      .observe(document.getElementById('stage'), { subtree: true, childList: true }); });
    p.step = ms => p.evaluate(ms => __step(ms), ms);
    p.st = () => p.evaluate(() => { const s = __state(); return { bench: s.U.bench, phase: s.U.phase, ph: s.G.ph, bays: [...s.G.bays], recv: s.G.recv, can: s.G.canDepart, jobs: s.G.jobs.length, bal: s.G.bal, tw: s.TW, log: s.LOG }; });
    p.until = async (type, max = 40000) => { for (let t = 0; t < max; t += 16) { if ((await p.evaluate(() => __state().LOG)).includes(type)) return true; await p.step(16); } return false; };
    p.txt = async () => (await p.textContent('#layer')).replace(/\s+/g, ' ');
    return p;
  }
  // ---------- keyframes: the same sequence at both resolutions ----------
  const KF = {};
  for (const r of [1080, 720]) {
    const dir = mk(path.join(OUT, 'keyframes', String(r))); const texts = {}; KF[r] = texts;
    const shot = async (p, name) => { await p.screenshot({ path: path.join(dir, name + '.png') }); texts[name] = await p.txt(); };
    let p = await open(r, '&fail=1');
    await p.keyboard.press('Enter'); await p.step(400); await shot(p, 'k01-quote');
    await p.keyboard.press('ArrowLeft'); await p.keyboard.press('ArrowLeft'); await p.step(300); await shot(p, 'k02-qty-change');
    await p.keyboard.press('ArrowRight'); await p.keyboard.press('ArrowRight'); await p.step(300);
    await p.keyboard.press('Enter'); await p.step(120); await shot(p, 'k03-saving');
    await p.step(400); await shot(p, 'k04-save-failed');
    await p.keyboard.press('Enter'); await p.step(200); await p.keyboard.press('Enter'); await p.until('trade.saved'); await p.step(150); await shot(p, 'k05-receipt-emphasis');
    await p.step(900); await shot(p, 'k06-receipt');
    await p.keyboard.press('F3'); await p.step(400); await shot(p, 'k07-fetch');
    await p.until('cargo.gripped'); await p.step(200); await shot(p, 'k08-gripped');
    await p.until('cargo.received'); await p.step(150); await shot(p, 'k09-stored');
    await p.step(900); await shot(p, 'k10-final-return');
    await p.until('depart.available'); await p.step(150); await shot(p, 'k11-unlock-emphasis');
    await p.step(800); await shot(p, 'k12-unlocked');
    await p.keyboard.press('F1'); await p.step(400); await shot(p, 'k13-helm-unlocked'); await p.close();
    p = await open(r);
    await p.keyboard.press('Enter'); await p.keyboard.press('Enter'); await p.until('trade.saved'); await p.keyboard.press('F3');
    await p.until('cargo.gripped'); await p.step(3000); await p.evaluate(() => document.getElementById('bBlock').click()); await p.step(1500); await shot(p, 'k14-blocked');
    await p.keyboard.press('c'); await p.step(100); await shot(p, 'k15-blocked-reason'); await p.close();
    p = await open(r, '&reduced=1'); await p.keyboard.press('Enter'); await p.step(16); await shot(p, 'k16-reduced-quote'); await p.close();
  }
  // ---------- clips: one screenshot per 40 ms of the sample clock ----------
  async function clip(name, extra, pre, plan, seconds) {
    const dir = mk(path.join(OUT, 'clips', name)); const p = await open(1080, extra); if (pre) await pre(p);
    const n = Math.round(seconds * 25), at = Object.fromEntries(plan.map(([t, k]) => [Math.round(t * 25), k]));
    for (let i = 0; i < n; i++) { if (at[i]) for (const k of [].concat(at[i])) await p.keyboard.press(k); await p.screenshot({ path: path.join(dir, `f${String(i).padStart(3, '0')}.png`) }); await p.step(40); }
    const log = (await p.st()).log; await p.close(); return { name, frames: n, seconds, log };
  }
  const clips = [];
  clips.push(await clip('01-bench-switch', '', null, [[.2, 'F3'], [.3, 'F1'], [.8, 'F2'], [1.4, 'F3'], [1.46, 'F2'], [2.0, 'F1']], 2.8));
  clips.push(await clip('02-deal-and-failure', '&fail=1', null, [[.2, 'Enter'], [.8, 'ArrowLeft'], [1.0, 'ArrowLeft'], [1.4, 'ArrowRight'], [1.55, 'ArrowRight'], [1.9, 'Enter'], [2.9, 'Enter'], [3.1, 'Enter']], 4.3));
  clips.push(await clip('03-store-and-unlock', '', async p => {
    await p.keyboard.press('Enter'); await p.keyboard.press('Enter'); await p.until('trade.saved'); await p.keyboard.press('F3'); await p.until('cargo.gripped');
    for (let t = 0; t < 20000; t += 16) { if (await p.evaluate(() => __state().G.clock >= 12.45)) break; await p.step(16); } }, [], 3.8));
  fs.writeFileSync(path.join(OUT, 'clips', 'clips.json'), JSON.stringify(clips, null, 1), 'utf8');
  // ---------- checks ----------
  const run = {}; let p, s;
  p = await open(1080);
  await p.keyboard.press('F3'); await p.keyboard.press('F2'); await p.keyboard.press('Enter'); s = await p.st();
  run.inputFirstFrame = s.bench === 'dock' && s.phase === 'quote';                       // three keys, no frame in between
  await p.keyboard.press('Escape'); await p.keyboard.press('F3'); await p.step(64); const mid = await p.evaluate(() => { const st = getComputedStyle(document.getElementById('wrap')); return { o: +st.opacity, t: st.transform }; });
  await p.keyboard.press('F1'); const tw = await p.evaluate(() => __tw('bench'));
  run.switchStartsFromCurrent = !!tw && Math.abs(tw.props.o[0] - mid.o) < .02 && tw.props.o[0] > .82 && tw.props.o[0] < 1 && tw.props.tx[0] > 0 && tw.props.tx[0] < 12 && tw.dur === 150;
  await p.keyboard.press('F2'); await p.keyboard.press('F3'); await p.keyboard.press('F2'); await p.step(200); s = await p.st();
  run.rapidSwitchLastWins = s.bench === 'dock' && !s.tw.includes('bench');
  await p.keyboard.press('Enter'); await p.step(40); const expanding = (await p.st()).tw.includes('quote'); await p.keyboard.press('Escape'); s = await p.st();
  run.cancelInterruptsExpand = expanding && s.phase === 'browse' && !s.tw.includes('quote') && !(await p.$('[data-k="quote"]'));
  await p.keyboard.press('Enter'); await p.step(300);
  const before = await p.evaluate(() => ({ name: document.querySelector('.pane:last-child h3').textContent, right: document.querySelector('[data-n="total"]').closest('.v').getBoundingClientRect().right }));
  await p.keyboard.press('ArrowLeft'); await p.step(16); const ticking = (await p.st()).tw.includes('n-total'); await p.step(300);
  const after = await p.evaluate(() => ({ name: document.querySelector('.pane:last-child h3').textContent, right: document.querySelector('[data-n="total"]').closest('.v').getBoundingClientRect().right, total: document.querySelector('[data-n="total"]').textContent, qty: document.querySelector('[data-n="qty"]').textContent }));
  run.qtyUpdatesInPlace = ticking && before.name === after.name && Math.abs(before.right - after.right) < 1 && after.total === '207' && after.qty === '3';
  await p.keyboard.press('ArrowRight'); await p.keyboard.press('Enter'); await p.until('trade.saved'); await p.step(16);
  s = await p.st(); run.receiptOnSavedOnly = s.phase === 'receipt' && s.bal === 2662 && s.log.join() === 'trade.saving,trade.saved,cargo.started,depart.unavailable';
  await p.keyboard.press('F3');
  // the bay count drops on cargo.gripped, the pending count on cargo.received - checked frame by frame
  let prevBay = null, gripOk = false; for (let t = 0; t < 20000; t += 16) { const r = await p.evaluate(() => ({ log: __state().LOG, bay: document.querySelector('[data-n="bay4"]').textContent }));
    if (r.log.includes('cargo.gripped')) { gripOk = prevBay === '8 / 8 U' && r.bay === '4 / 8 U'; break; } prevBay = r.bay; await p.step(16); }
  run.bayDropsOnGrip = gripOk;
  let prevLeft = null, recvOk = false; for (let t = 0; t < 20000; t += 16) { const r = await p.evaluate(() => ({ log: __state().LOG, left: document.querySelector('[data-n="pending"]')?.textContent, stored: document.querySelector('[data-n="stored"]')?.textContent, recv: document.querySelector('[data-n="recv"]').textContent }));
    if (r.log.includes('cargo.received')) { recvOk = prevLeft === '4' && !r.left && r.stored === '4' && r.recv === '4 U'; break; } prevLeft = r.left; await p.step(16); }
  run.pendingDropsOnStore = recvOk;
  s = await p.st(); run.departWaitsForHome = !s.can && s.ph === 'return';
  await p.until('depart.available'); s = await p.st();
  run.eventOrder = s.log.join() === 'trade.saving,trade.saved,cargo.started,depart.unavailable,cargo.gripped,cargo.received,cargo.idle,depart.available';
  await p.step(600); const ins = await p.evaluate(() => __ins); run.emphasesOnce = ins.rsweep === 1 && ins.usweep === 1;
  await p.step(1500); run.noResidentMotion = (await p.st()).tw.length === 0;
  await p.keyboard.press('c'); run.departToast = /导航接管/.test(await p.txt());
  await p.evaluate(() => document.getElementById('bReopen').click()); await p.step(400); s = await p.st();
  run.reopenShowsStateOnly = s.tw.length === 0 && (await p.evaluate(() => __ins)).usweep === 1 && !(await p.$('.sweep'));
  await p.close();
  // failure: no success emphasis, no balance change, no cargo job
  p = await open(1080, '&fail=1'); await p.keyboard.press('Enter'); await p.keyboard.press('Enter'); await p.until('trade.failed'); await p.step(600); s = await p.st();
  run.failureNeverSucceeds = s.phase === 'retry' && s.bal === 2388 && s.jobs === 0 && !s.log.includes('trade.saved') && !/已成交/.test(await p.txt()) && (await p.evaluate(() => __ins)).rsweep === 0 && /保存失败，交易未成交/.test(await p.txt());
  await p.keyboard.press('Enter'); await p.keyboard.press('Enter'); await p.until('trade.saved'); run.retryThenSucceeds = (await p.st()).bal === 2662; await p.close();
  // blocked: nothing advances, nothing is guessed - the pose, the load and the counts hold until the path clears
  p = await open(1080); await p.keyboard.press('Enter'); await p.keyboard.press('Enter'); await p.until('trade.saved'); await p.keyboard.press('F3'); await p.step(1500);
  await p.evaluate(() => document.getElementById('bBlock').click()); await p.step(100);
  const pose = async () => p.evaluate(() => ({ g: document.querySelector('[data-k="rover"]').getAttribute('transform'), bay: document.querySelector('[data-n="bay4"]').textContent, left: document.querySelector('[data-n="pending"]').textContent, crate: !!document.querySelector('[data-k="crate"]') }));
  const b0 = await pose(); await p.step(60000); const b1 = await pose(); s = await p.st();
  run.blockedHoldsDuringFetch = JSON.stringify(b0) === JSON.stringify(b1) && b1.bay === '8 / 8 U' && s.ph === 'approach' && s.log.includes('cargo.blocked') && !s.log.includes('cargo.gripped');
  await p.evaluate(() => document.getElementById('bBlock').click()); await p.until('cargo.gripped'); await p.step(4000);
  await p.evaluate(() => document.getElementById('bBlock').click()); await p.step(100); const c0 = await pose(); await p.step(8000); const c1 = await pose();
  run.blockedKeepsLoad = JSON.stringify(c0) === JSON.stringify(c1) && c1.crate && c1.bay === '4 / 8 U' && c1.left === '4';
  await p.keyboard.press('c'); run.blockedReason = /请离开货梯和搬运通道/.test(await p.txt()); await p.close();
  // reduced motion: same states, no tween, no emphasis
  p = await open(1080, '&reduced=1'); await p.keyboard.press('F3'); let rtw = (await p.st()).tw.length; await p.keyboard.press('F2'); await p.keyboard.press('Enter'); rtw += (await p.st()).tw.length;
  await p.keyboard.press('Enter'); await p.until('trade.saved'); await p.keyboard.press('F3'); await p.until('depart.available'); await p.step(100); s = await p.st();
  run.reducedInstant = rtw === 0 && s.tw.length === 0 && s.can && (await p.evaluate(() => __ins)).rsweep === 0 && (await p.evaluate(() => __ins)).usweep === 0; await p.close();
  // 720p shows the same state as 1080p at every keyframe
  run.sameStateAt720 = Object.keys(KF[1080]).every(k => KF[1080][k] === KF[720][k]);
  const passed = Object.values(run).every(Boolean) && !errors.length;
  fs.writeFileSync(path.join(OUT, 'motion-check.json'), JSON.stringify({ passed, checks: Object.keys(run).length, run, pageErrors: errors, keyframes: Object.keys(KF[1080]) }, null, 1), 'utf8');
  console.log(JSON.stringify({ passed, checks: Object.keys(run).length, failed: Object.entries(run).filter(([, v]) => !v).map(([k]) => k), pageErrors: errors.slice(0, 5) }));
  await browser.close();
})();
