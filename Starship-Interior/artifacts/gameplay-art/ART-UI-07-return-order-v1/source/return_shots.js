// ART-UI-07-RETURN-ORDER (Claude, MAIN309): from the return-order sample -
//   keyframes/<r>/   the 14 states, outlines on, normal motion, after the outlines settle (card: the picture 1:1 + the side panel)
//   reduced/<r>/     the same 14 states reached by input in reduced-motion mode, taken 16 ms after the input
//   clip/            the run's own inputs played on the 720p card, one picture per step (steps.json) for compose_return.py
//   return-check.json  the checks; overlay.json every shot's outlines and markers (the pixel check masks only those)
// Usage: node return_shots.js <playwright-core dir> <edge exe> <return-sample.html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const crypto = require('crypto'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
const sha = b => crypto.createHash('sha256').update(b).digest('hex');
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, extra = '', card = true) {
    const p = await browser.newPage({ viewport: card ? { width: r === 1080 ? 2600 : 1760, height: r === 1080 ? 1100 : 740 } : { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}${card ? '&card=1' : ''}${extra}`); await p.waitForFunction(() => window.__ready); await p.evaluate(() => document.fonts.ready); return p;
  }
  const S = p => p.evaluate(() => __state());
  const D = await (async () => { const p = await open(1080, '', false); const d = await p.evaluate(() => __data()); const frames = await p.evaluate(() => D); await p.close(); return { ...d, D: frames }; })();
  const ORDER = D.order, FR = D.D.frames, LAY = D.D.layout;
  const OV = {}; const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 600) : '')); };
  const card = async (p, file) => { const s = await S(p); await p.locator('#card').screenshot({ path: file });
    OV[path.relative(OUT, file).replace(/\\/g, '/')] = { e: s.e, tier: s.tier, calls: s.calls }; return fs.readFileSync(file); };
  // ---------- the embedded pictures are the client PNGs, byte for byte ----------
  { const p = await open(1080, '', false); let ok = true;
    for (const t of ['720', '1080']) for (const e of ORDER) { const u = await p.evaluate(([t, e]) => __img(t, e), [t, e]);
      ok = ok && u.startsWith('data:image/png;base64,') && sha(Buffer.from(u.split(',')[1], 'base64')) === FR[e].res[t].sha256; }
    check('imagesByteIdentical', ok); await p.close(); }
  // ---------- keyframes: every state, normal motion, settled ----------
  const KEY = {};
  for (const r of [1080, 720]) { const dir = mk(path.join(OUT, 'keyframes', String(r))); const p = await open(r, '&reduced=0');
    for (const [i, e] of ORDER.entries()) { await p.evaluate(e => __set({ e }), e); KEY[r + e] = await card(p, path.join(dir, `k${String(i + 1).padStart(2, '0')}-${e}.png`)); }
    await p.close(); }
  // ---------- the run's own inputs, from the start; reduced motion, 16 ms after each input ----------
  // the harness order: wait, wait, 查看新订单 (save refused), Enter (retry), 工程物资, 接取委托, reopen, 一键装货 (save refused), Enter (retry),
  // wait, C, 交付并卸货, wait
  // ... then (MAIN310, cards until Departure310 is on screen) wait for the last cart, wait for it to park, C (save refused), Enter
  // (retry), F3 in flight, wait (flight to 启明), 交付并卸货, wait
  const SEQ = D.D.harnessStepsNow;
  const INPUTS = [['wait'], ['wait'], ['Enter'], ['Enter'], ['row2'], ['Enter'], ['O'], ['Enter'], ['Enter'], ['wait'], ['wait'], ['C'], ['Enter'], ['F3'], ['wait'], ['Enter'], ['wait']];
  const doInput = async (p, [k]) => { if (k === 'wait') await p.evaluate(() => __key(' ')); else if (k === 'row2') await p.evaluate(() => __press('row2'));
    else if (k === 'O') await p.evaluate(() => __key('o')); else if (k === 'C') await p.evaluate(() => __key('c')); else if (k === 'F3') await p.evaluate(() => __key('F3'));
    else await p.evaluate(() => __key('Enter')); };
  let reducedSame = true, reducedStill = true; const visited = {};
  for (const r of [1080, 720]) { const dir = mk(path.join(OUT, 'reduced', String(r))); const p = await open(r, '&reduced=1'); visited[r] = [(await S(p)).e];
    let b = await card(p, path.join(dir, `r01-unloading.png`)); reducedSame = reducedSame && b.equals(KEY[r + 'unloading']);
    for (const inp of INPUTS) { await doInput(p, inp); await p.waitForTimeout(16); const s = await S(p); visited[r].push(s.e);
      const still = await p.evaluate(() => document.getAnimations().length === 0); reducedStill = reducedStill && still && s.settledIn === 0;
      if (s.pending) continue;      // no picture of the MAIN310 steps yet: no end state to deliver
      b = await card(p, path.join(dir, `r${String(ORDER.indexOf(s.e) + 1).padStart(2, '0')}-${s.e}.png`)); reducedSame = reducedSame && b.equals(KEY[r + s.e]); }
    await p.close(); }
  check('runOrderByInputs', SEQ.length === 18 && [1080, 720].every(r => JSON.stringify(visited[r]) === JSON.stringify(SEQ)), visited);
  check('reducedNoMotion', reducedStill);
  check('reducedEndStatesEqualKeyframes', reducedSame);
  // ---------- normal motion: a fade and two pulses, then the same still picture ----------
  { const p = await open(1080, '&reduced=0&e=parked'); await p.evaluate(() => __key('Enter')); const a = await p.evaluate(() => document.getAnimations().length);
    const s = await S(p); await p.waitForTimeout(s.settledIn + 200); const left = await p.evaluate(() => document.getAnimations().filter(a => a.playState === 'running').length);
    const b = await card(p, path.join(mk(path.join(OUT, 'tmp')), 'settled.png')); check('normalMotionSettlesToKeyframe', a > 0 && left === 0 && b.equals(KEY['1080refresh-failed']), { a, left });
    await p.close(); fs.rmSync(path.join(OUT, 'tmp'), { recursive: true }); delete OV['tmp/settled.png']; }
  // ---------- interaction checks (720p and 1080p pages, normal layout) ----------
  for (const r of [1080, 720]) { const p = await open(r, '&reduced=1', false); const W = r === 1080 ? 1920 : 1280, H = r === 1080 ? 1080 : 720;
    const at = async e => { await p.evaluate(e => __set({ e, cmp: false, read: true }), e); };
    // grey buttons do nothing (the run pressed 查看新订单 while the cart returned, and C while loading)
    let ok = true;
    for (const [e, ids] of [['unloading', ['next', 'depart']], ['final-return', ['next', 'depart']], ['loading', ['depart']], ['paid', ['next', 'depart']]]) {
      await at(e); for (const id of ids) { const b = (await S(p)).buttons.find(b => b.id === id); await p.evaluate(id => __press(id), id); const s = await S(p);
        ok = ok && b.state === 'disabled' && s.e === e && s.log[0].includes('不响应'); } }
    check(`greyButtonsRefused${r}`, ok);
    // Enter = the amber button, nothing when none is lit; C = 启航 only where it can be pressed
    ok = true;
    for (const e of ORDER) { await at(e); const s0 = await S(p); const prim = s0.buttons.find(b => b.state === 'primary'); await p.evaluate(() => __key('Enter')); const s1 = await S(p);
      if (!prim) ok = ok && s1.e === e; else { await at(e); await p.evaluate(id => __press(id), prim.id); const s2 = await S(p); ok = ok && s1.e === s2.e; } }
    await at('loading'); await p.evaluate(() => __key('c')); ok = ok && (await S(p)).e === 'loading';
    await at('ready'); await p.evaluate(() => __key('c')); ok = ok && (await S(p)).e === 'depart-failed';
    check(`enterIsTheLitButton${r}`, ok);
    // MAIN310 steps: cards with the installed rule, no picture; the three moments last cart aboard / cart parked / departed
    ok = true; const why = [];
    for (const e of ['last-return', 'depart-failed', 'departed', 'work-in-flight']) { await at(e); const s = await S(p);
      const txt = await p.textContent('.pic:last-child .stage'); const good = s.pending && !s.img && s.hot.length === 0 && s.calls.length === 0 && txt.includes('待实拍') && /\.(inl|cpp):\d+/.test(txt);
      if (!good) why.push(e); ok = ok && good; }
    await at('last-return'); await p.evaluate(() => __key('c')); let s0 = await S(p); ok = ok && s0.e === 'last-return' && s0.log[0].includes('搬运车归位后可启航') && s0.moment.startsWith('④');
    await p.evaluate(() => __key(' ')); s0 = await S(p); ok = ok && s0.e === 'ready' && s0.moment.startsWith('⑤') && s0.buttons[0].state === 'primary';
    await p.evaluate(() => __key('c')); s0 = await S(p); ok = ok && s0.e === 'depart-failed' && s0.buttons[0].label === '重试启航 C' && s0.buttons[0].state === 'primary' && s0.moment.startsWith('③');
    await p.evaluate(() => __key('Enter')); s0 = await S(p); ok = ok && s0.e === 'departed' && s0.moment.startsWith('⑥');
    await p.evaluate(() => __key('F3')); ok = ok && (await S(p)).e === 'work-in-flight'; await p.evaluate(() => __key('F1')); ok = ok && (await S(p)).e === 'departed';
    await p.evaluate(() => __key(' ')); ok = ok && (await S(p)).e === 'arrived';
    check(`main310StepsAsRuleCards${r}`, ok, why);
    // a failed save keeps the page and puts the retry on the same button; the hold does not change
    const ch = D.D.changes[String(r)], L = LAY[String(r)], hit = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
    await at('parked'); const nb = (await S(p)).buttons.find(b => b.id === 'next'); await p.evaluate(() => __key('Enter')); let s = await S(p);
    const rb = s.buttons.find(b => b.id === 'next');
    ok = s.e === 'refresh-failed' && rb.label === '重试刷新订单' && JSON.stringify(rb.rect) === JSON.stringify(nb.rect) && !ch['parked>refresh-failed'].page &&
      !ch['parked>refresh-failed'].boxes.some(b => hit(b, L.hold) || hit(b, L.intake) || hit(b, L.retpt));
    await at('reopened'); const lb = (await S(p)).buttons[0]; await p.evaluate(() => __key('Enter')); s = await S(p);
    ok = ok && s.e === 'load-failed' && s.buttons[0].label === '重试装货' && JSON.stringify(s.buttons[0].rect) === JSON.stringify(lb.rect) && !ch['reopened>load-failed'].page &&
      ch['reopened>load-failed'].boxes.every(b => hit(b, L.rowB) || b[1] < 120 * r / 1080);
    await p.evaluate(() => __key('Enter')); ok = ok && (await S(p)).e === 'loading';
    check(`retryInPlace${r}`, ok);
    // the failure switches: both off goes straight on, and no failure picture is shown
    await p.evaluate(() => __set({ e: 'parked', fail: { fr: false, fl: false } })); await p.evaluate(() => __key('Enter')); let e1 = (await S(p)).e;
    await p.evaluate(() => __set({ e: 'accepted' })); await p.evaluate(() => __key('Enter')); let e2 = (await S(p)).e;
    await p.evaluate(() => __set({ e: 'reopened' })); await p.evaluate(() => __key('Enter')); let e3 = (await S(p)).e;
    await p.evaluate(() => __set({ e: 'ready', fail: { fd: false } })); await p.evaluate(() => __key('c')); let e4 = (await S(p)).e;
    await p.evaluate(() => __set({ fail: { fr: true, fl: true, fd: true } }));
    check(`failureSwitches${r}`, e1 === 'orders' && e2 === 'loading' && e3 === 'loading' && e4 === 'departed', [e1, e2, e3, e4]);
    // branches this run did not take have no picture: the state stays, the log says so
    ok = true;
    for (const [e, id] of [['parked', 'depart'], ['refresh-failed', 'depart'], ['orders', 'accept'], ['complete', 'next'], ['complete', 'depart']]) {
      await at(e); await p.evaluate(id => __press(id), id); s = await S(p); ok = ok && s.e === e && s.log[0].includes('无实拍'); }
    await at('preview'); await p.evaluate(() => __key('o')); ok = ok && (await S(p)).e === 'preview';      // reopen is offered only after 接取委托
    check(`unrecordedBranchesStay${r}`, ok);
    // hot zones sit exactly on the buttons found in the picture (and the 工程物资 row)
    ok = true;
    for (const e of ORDER) { await at(e); s = await S(p); const want = s.buttons.map(b => ({ id: b.id, r: b.rect })); if (e === 'orders') want.push({ id: 'row2', r: L.listRows[1] });
      ok = ok && s.hot.length === want.length && want.every((w, i) => { const h = s.hot[i]; return h.id === w.id && Math.abs(h.x * W - w.r[0]) < .6 && Math.abs(h.y * H - w.r[1]) < .6 &&
        Math.abs(h.w * W - (w.r[2] - w.r[0])) < .6 && Math.abs(h.h * H - (w.r[3] - w.r[1])) < .6; }); }
    check(`hotZonesOnButtons${r}`, ok);
    // a real click on the hot zone works like the key
    await at('orders'); await p.locator('.hot[data-id="row2"]').click(); const c1 = (await S(p)).e; await p.locator('.hot[data-id="accept"]').click(); const c2 = (await S(p)).e;
    check(`mouseClicks${r}`, c1 === 'preview' && c2 === 'accepted', [c1, c2]);
    // the three moments carry their label, nothing else does; the side panel shows the picture's own record
    ok = true; const M = { 'final-return': '①', 'accepted': '②', 'reopened': '②', 'refresh-failed': '③', 'load-failed': '③', 'ready': '⑤' };
    for (const e of ORDER) { await at(e); s = await S(p); const f = FR[e];
      ok = ok && (M[e] ? s.moment.startsWith(M[e]) : s.moment === '') && s.side.includes(f.contract) && s.side.includes(f.balance.toLocaleString('en-US') + ' CR') &&
        s.side.includes(f.onBoard + ' / 24 U') && s.side.includes(f.cargoBusy ? '忙' : '空闲') && s.side.includes(f.received + ' U') && s.side.includes(f.stage) &&
        s.buttons.every(b => s.side.includes(b.label)); }
    check(`momentsAndRecords${r}`, ok);
    // outlines claimed as a change sit on a measured change (same page only)
    const PREV = { 'final-return': 'unloading', 'parked': 'final-return', 'refresh-failed': 'parked', 'preview': 'orders', 'accepted': 'preview', 'reopened': 'accepted',
      'load-failed': 'reopened', 'ready': 'loading', 'complete': 'paid' };
    ok = true; const bad = [];
    for (const [e, pv] of Object.entries(PREV)) { await at(e); s = await S(p); const c = ch[pv + '>' + e];
      for (const k of s.calls.filter(k => k.k === 'chg' || k.k === 're')) if (!c.boxes.some(b => hit(b, k.box))) { ok = false; bad.push([e, k.n, k.t]); } }
    check(`changeOutlinesOnMeasuredChanges${r}`, ok, bad);
    // tier, outlines and compare keep the state
    await p.evaluate(() => __set({ e: 'parked' })); await p.evaluate(() => __key('Enter')); const before = await S(p);
    await p.evaluate(t => __set({ tier: t }), r === 1080 ? 720 : 1080); const other = await S(p); await p.evaluate(t => __set({ tier: t }), r);
    await p.evaluate(() => __key('h')); const noRead = await S(p); const nOut = await p.evaluate(() => document.querySelectorAll('.pic:last-child svg rect').length); await p.evaluate(() => __key('h'));
    await p.evaluate(() => __key('b')); const cmpPics = await p.evaluate(() => [...document.querySelectorAll('.stage')].map(s => s.dataset.e)); await p.evaluate(() => __key('b'));
    check(`togglesKeepState${r}`, other.e === before.e && JSON.stringify(other.hist) === JSON.stringify(before.hist) && noRead.e === before.e && noRead.calls.length === 0 && nOut === 0 &&
      JSON.stringify(cmpPics) === JSON.stringify(['parked', 'refresh-failed']), { other: other.e, cmpPics });
    // back and from the start
    await p.evaluate(() => __key('Backspace')); const bk = (await S(p)).e; await p.evaluate(() => __key('r')); const rs = await S(p);
    check(`backAndReset${r}`, bk === 'parked' && rs.e === 'unloading' && rs.hist.length === 0, [bk, rs.e]);
    await p.close(); }
  // the page says which MAIN310 steps this round has no picture of
  { const p = await open(1080, '', false); const foot = await p.textContent('#foot'); check('main310StepsListedAsMissing', D.D.notRecorded.length === 4 && ['最后一车回程时按启航', '启航写盘失败', '离港后作业台', '途中 F3'].every(w => foot.includes(w))); await p.close(); }
  // ---------- the clip: the run's inputs on the 720p card, plus the grey presses the run made ----------
  { const dir = mk(path.join(OUT, 'clip')); const p = await open(720, '&reduced=1'); const steps = [];
    const STEPS = [['start'], ['click', 'next'], ['wait'], ['click', 'next'], ['key', 'c'], ['wait'], ['key', 'Enter'], ['key', 'Enter'], ['click', 'row2'], ['key', 'Enter'],
      ['key', 'o'], ['key', 'Enter'], ['key', 'Enter'], ['key', 'c'], ['wait'], ['key', 'c'], ['wait'], ['key', 'c'], ['key', 'Enter'], ['key', 'F3'], ['wait'], ['key', 'Enter'], ['wait']];
    for (const [i, [k, a]] of STEPS.entries()) {
      if (k === 'click') await p.locator(`.hot[data-id="${a}"]`).click(); else if (k === 'key') await p.evaluate(a => __key(a), a); else if (k === 'wait') await p.evaluate(() => __key(' '));
      const s = await S(p); const f = path.join(dir, `s${String(i).padStart(2, '0')}.png`); await card(p, f);
      steps.push({ file: path.basename(f), input: k === 'start' ? '' : k === 'wait' ? '空格 等待' : k === 'click' ? '点击' : a.length > 1 ? a : a.toUpperCase(), e: s.e, pending: s.pending, log: k === 'start' ? '' : s.log[0] }); }
    fs.writeFileSync(path.join(dir, 'steps.json'), JSON.stringify(steps, null, 1)); await p.close();
    check('clipFollowsRun', steps.map(s => s.e).filter((e, i, a) => e !== a[i - 1]).join() === SEQ.join(), steps.map(s => s.e)); }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'return-check.json'), JSON.stringify(res, null, 1)); fs.writeFileSync(path.join(OUT, 'overlay.json'), JSON.stringify(OV));
  console.log('RETURN_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
