// ART-UI-09-RISK-CHAIN (Claude): checks and frames of the 签约风险 → 遇敌脱离 → 交货账本 chain on the MAIN317 Shipping run.
//   keyframes/<r>/ every state (card 1080p / 720p, normal motion, still); reduced/<r>/ the same in reduced motion; chain-check.json.
//   One whole trip is driven by real input (mouse on the rows and the 脱离 hot area, Enter, Tab, C); the page states are read the way
//   玩家界面文案必读 asks; the flight frames are the frozen frames themselves; nothing paid shows before delivery and once after.
// Usage: node chain_shots.js <playwright-core dir> <edge exe> <risk-chain-sample.html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, extra = '', card = true) {
    const p = await browser.newPage({ viewport: card ? { width: r === 1080 ? 1920 : 1280, height: r === 1080 ? 1080 : 720 } : { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}${card ? '&card=1' : ''}${extra}`); await p.waitForFunction(() => window.__ready); await p.evaluate(() => document.fonts.ready); return p;
  }
  const S = p => p.evaluate(() => __state()); const ev = (p, f) => p.evaluate(f);
  const click = (p, sel) => p.locator('#card ' + sel).first().click(); const blur = p => p.evaluate(() => document.activeElement && document.activeElement.blur());
  const imgDone = p => p.evaluate(() => { const i = document.querySelector('#card .shot'); return !i || (i.complete && i.naturalWidth === 1280); });
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 700) : '')); };
  const D = await (async () => { const p = await open(1080, '', false); const d = await p.evaluate(() => D); await p.close(); return d; })();
  const fmt = n => (n < 0 ? '−' : '') + Math.abs(n).toLocaleString('en-US'); const L = D.ledger, R = L.receipt, PQ = D.precision;
  const toPrecision = async p => { await click(p, '[data-o="precision"]'); };
  const toFlight = async p => { await toPrecision(p); await blur(p); await p.keyboard.press('Enter'); await blur(p); await p.keyboard.press('Enter'); };
  const goFrame = async (p, id) => { await toFlight(p); const order = D.flight.map(f => f.id);
    for (let i = 0; order[i] !== id; i++) { if (order[i] === 'c04-e1-spotted') await click(p, '[data-hot="escape"]'); else if (order[i] === 'c07-e4-await-c') await p.keyboard.press('c'); else await ev(p, () => __next()); } };
  const toLedger = async p => { await goFrame(p, 'c08-e5-resumed'); await ev(p, () => __next()); };
  const STATES = [
    ['c01-offer-precision', async p => { await toPrecision(p); }],
    ['c02-accepted', async p => { await toPrecision(p); await blur(p); await p.keyboard.press('Enter'); }],
    ...D.flight.map(f => [f.id, async p => { await goFrame(p, f.id); }]),
    ['c09-arrived', async p => { await toLedger(p); }],
    ['c10-delivered', async p => { await toLedger(p); await ev(p, () => __deliver()); }],
    ['c11-bill-history', async p => { await toLedger(p); await ev(p, () => __deliver()); await click(p, '[data-fold="bill"]'); await click(p, '[data-fold="hist"]'); }]];
  const B = (...l) => l.map(x => Array.isArray(x) ? x : [x, true]);
  const OFFER = ['航线\n启明港 → 远望站', '货物价值高', '截击概率\n100%', '储运\n常温', '报酬\n' + fmt(PQ.gross) + ' CR', '含风险津贴\n' + fmt(PQ.premium) + ' CR', '服务费\n−70 CR'];
  const AFTER = ['最近结算', '委托净收\n' + fmt(R.net) + ' CR', '当前余额\n' + fmt(L.after.credits) + ' CR'];
  const EXPECT = {
    'c01-offer-precision': { b: B('接取委托'), has: OFFER, not: ['已接单', '净收入上限', '货量\n8 U'] },
    'c02-accepted': { b: B('一键装货'), has: [...OFFER, '已接单'], not: ['接取委托'] },
    'c09-arrived': { b: [], has: ['本期账本', '委托净收\n0 CR', '当前余额\n' + fmt(L.before.credits) + ' CR'], not: [R.id, fmt(R.net), fmt(PQ.premium), '最近结算'] },
    'c10-delivered': { b: [], has: [...AFTER, '展开' + R.id + ' 结算单'], not: ['本期账本', '津贴'] },
    'c11-bill-history': { b: [], has: [...AFTER, '报酬\n' + fmt(R.gross) + ' CR', '含风险津贴\n' + fmt(PQ.premium) + ' CR', R.id + ' · 运输\n+' + fmt(R.net) + ' CR'], not: ['本期账本', '实收'] } };
  const NOTE_WORDS = ['建议', '样板', '现装', 'WFSecurity', 'MAIN31', '重绘', '对比', '推出', 'SHA', '契约', '模拟', '交付完成', '只结算一次'];
  const count = (s, x) => s.split(x).length - 1;
  const BOX = {};
  const boxes = p => p.evaluate(() => { const c = document.getElementById('card'), cr = c.getBoundingClientRect();
    return [...c.querySelectorAll('*')].map(el => { const r = el.getBoundingClientRect(); return [r.left - cr.left, r.top - cr.top, r.width, r.height].map(v => Math.round(v * 100) / 100); }); });
  for (const r of [1080, 720]) for (const [mode, dir] of [['0', 'keyframes'], ['1', 'reduced']]) { mk(path.join(OUT, dir, String(r)));
    for (const [name, go] of STATES) { const p = await open(r, `&reduced=${mode}`); await go(p); await blur(p); await p.mouse.move(0, 0); const s = await S(p);
      if (mode === '0') await p.waitForTimeout(s.settledIn + 300);
      await p.waitForFunction(() => { const i = document.querySelector('#card .shot'); return !i || (i.complete && i.naturalWidth > 0); });
      const left = await p.evaluate(() => document.getAnimations().filter(a => a.playState === 'running').length);
      check(`${mode === '1' ? 'reducedNoMotion' : 'motionStops'}:${r}:${name}`, left === 0 && (mode === '0' || s.settledIn === 0));
      await p.locator('#card').screenshot({ path: path.join(OUT, dir, String(r), name + '.png') });
      const b = await boxes(p); if (mode === '0') BOX[r + name] = b; else check(`reducedLayoutEqualsKeyframe:${r}:${name}`, JSON.stringify(b) === JSON.stringify(BOX[r + name]));
      if (mode === '1') { const flight = D.flight.find(f => f.id === name);
        if (flight) { // a flight frame: the frozen frame itself, nothing else on the card but the two hot areas of the decision
          const ok = s.stage === 'flight' && s.img === flight.file && s.card.trim() === '' && JSON.stringify(s.hots) === JSON.stringify(name === 'c04-e1-spotted' ? ['escape', 'defend'] : []) && await imgDone(p);
          check(`flightFrame:${r}:${name}`, ok, { img: s.img, hots: s.hots, text: s.card.slice(0, 40) }); }
        else { const X = EXPECT[name];
          const btns = JSON.stringify(s.buttons.map(x => [x.t, x.en])) === JSON.stringify(X.b), has = X.has.every(t => s.card.includes(t)), not = X.not.every(t => !s.card.includes(t));
          const once = count(s.card, fmt(PQ.premium) + ' CR') <= 1 && count(s.card, R.id + ' · 运输') <= 1 && (!['c01-offer-precision', 'c02-accepted'].includes(name) || count(s.card, fmt(PQ.net)) === 1);
          const clean = NOTE_WORDS.every(w => !s.card.includes(w)) && !(await p.evaluate(() => !!document.querySelector('#card .toast')));
          check(`playerImage:${r}:${name}`, btns && has && not && once && clean,
            { btns: btns || s.buttons, has: has || X.has.filter(t => !s.card.includes(t)), not: not || X.not.filter(t => s.card.includes(t)), once, clean: clean || NOTE_WORDS.filter(w => s.card.includes(w)) }); } }
      await p.close(); } }
  // the list at 启明港 is the run's offer frame: same rows, nets and marks (prep asserted the transcription); takeable rows only, 4 folded
  { const p = await open(720, '&reduced=1'); const s = await S(p); const mine = D.offers.filter(o => o.selectable);
    const ok = s.rows.length === mine.length && mine.every((o, i) => s.rows[i].id === o.id && s.rows[i].grade === o.quote.grade && s.rows[i].net === fmt(o.quote.net)) && s.card.includes('其他港口的委托（4）');
    check('offerListMatchesRun', ok, s.rows); await p.close(); }
  for (const r of [1080, 720]) {
    // the whole trip by input: mouse, Enter, the 脱离 hot area, C; time and delivery from the tool bar
    { const p = await open(r, '&reduced=1'); const seen = [];
      const at = async () => { const s = await S(p); seen.push(s.stage === 'flight' ? s.frame : s.stage + (s.delivered ? ':paid' : '')); return s; };
      await click(p, '[data-o="precision"]'); await blur(p); await p.keyboard.press('Enter'); let s = await at(); const signed = s.taken === 'precision';
      await blur(p); await p.keyboard.press('Enter'); s = await at(); const flying = s.frame === 'c03-approach';
      await p.keyboard.press('c'); s = await at(); const cWhileCruising = s.frame === 'c03-approach';
      await ev(p, () => __next()); s = await at();
      await p.keyboard.press('c'); const cInEncounter = (await S(p)).frame === 'c04-e1-spotted';
      const box = await p.locator('#card [data-hot="escape"]').boundingBox(); const h = D.hot.escape, k = r / 720;
      const placed = Math.abs(box.x - h[0] * k) < 1.5 && Math.abs(box.y - h[1] * k) < 1.5 && Math.abs(box.width - (h[2] - h[0]) * k) < 1.5;
      await p.mouse.click(box.x + box.width / 2, box.y + box.height / 2); s = await at(); const escaped = s.frame === 'c05-e2-escaping';
      await ev(p, () => __reopen()); s = await at(); const reopened = s.frame === 'c05-e2-escaping';
      await ev(p, () => __next()); await ev(p, () => __next()); s = await at(); const awaitC = s.frame === 'c07-e4-await-c';
      await p.keyboard.press('c'); s = await at(); const resumed = s.frame === 'c08-e5-resumed';
      await ev(p, () => __next()); s = await at(); const arrived = s.stage === 'ledger' && !s.delivered && s.card.includes('当前余额\n' + fmt(L.before.credits) + ' CR');
      await ev(p, () => __deliver()); await ev(p, () => __deliver()); s = await at(); const paid = s.delivered && s.refused === 1 && s.card.includes('当前余额\n' + fmt(L.after.credits) + ' CR');
      check(`wholeTripByInput:${r}`, signed && flying && cWhileCruising && cInEncounter && placed && escaped && reopened && awaitC && resumed && arrived && paid,
        { signed, flying, cWhileCruising, cInEncounter, placed, escaped, reopened, awaitC, resumed, arrived, paid, seen }); await p.close(); }
    // the decision frame from the keyboard: Tab reaches 脱离 first, Enter presses it
    { const p = await open(r, '&reduced=1'); await goFrame(p, 'c04-e1-spotted'); await blur(p); await p.keyboard.press('Tab'); let s = await S(p); const focus = s.focus === '[data-hot="escape"]';
      await p.keyboard.press('Enter'); s = await S(p); check(`escapeByKeyboard:${r}`, focus && s.frame === 'c05-e2-escaping', { focus, frame: s.frame }); await p.close(); }
    // only this run's order goes on into the flight; 自卫 is not part of the first interception
    { const p = await open(r, '&reduced=1'); await click(p, '[data-o="relief"]'); await blur(p); await p.keyboard.press('Enter'); let s = await S(p); const other = s.taken === null && s.stage === 'orders';
      await click(p, '[data-o="greenhouse"]'); s = await S(p); const ownRoute = s.route === 'meadow' && s.routeText.replace(/\s+/g, ' ').includes('启明港 → 麦穗站') && s.rows[0].net === fmt(D.offers[0].routes.meadow.net);
      await click(p, '[data-o="precision"]'); s = await S(p); const back = s.route === 'relay';
      await goFrame(p, 'c04-e1-spotted'); await click(p, '[data-hot="defend"]'); s = await S(p); const defend = s.frame === 'c04-e1-spotted';
      check(`chainKeepsToTheRun:${r}`, other && ownRoute && back && defend, { other, ownRoute, back, defend }); await p.close(); }
    // the ledger after the trip: folds by keyboard, Esc folds, a reopened save is the same page
    { const p = await open(r, '&reduced=1'); await toLedger(p); await ev(p, () => __deliver()); const a = await S(p);
      await blur(p); await p.keyboard.press('Tab'); await p.keyboard.press('Enter'); let s = await S(p); const bill = s.bill && s.billRows.length === 3 && s.billRows[1] === '含风险津贴 ' + fmt(PQ.premium) + ' CR';
      await p.keyboard.press('Escape'); s = await S(p); const folded = !s.bill; await ev(p, () => __reopen()); s = await S(p);
      check(`ledgerAfterTrip:${r}`, bill && folded && s.card === a.card, { bill, folded, same: s.card === a.card }); await p.close(); }
    // text fits; 720p floor (page states)
    { const p = await open(r, '&reduced=1'); let ok = true, min = 99; const bad = [];
      for (const [name, go] of STATES) { if (D.flight.some(f => f.id === name)) continue; await ev(p, () => __set({ reset: true })); await go(p);
        const m = await p.evaluate(() => { const c = document.getElementById('card'); const spill = []; let mn = 99;
          for (const el of c.querySelectorAll('.row,.o,.o>*,.act,.msg,.why,.head,.route,.more,.fold,.nav .it,.tabs span')) if (el.scrollWidth > el.clientWidth + 1) spill.push(el.className + ':' + el.textContent.slice(0, 16));
          for (const pn of c.querySelectorAll('.panel')) if (pn.scrollHeight > pn.clientHeight + 1) spill.push('overflow:' + pn.className);
          for (const el of c.querySelectorAll('*')) if ([...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) mn = Math.min(mn, parseFloat(getComputedStyle(el).fontSize));
          return { spill, mn }; });
        if (m.spill.length) { ok = false; bad.push([name, m.spill]); } min = Math.min(min, m.mn); }
      check(`textFits:${r}`, ok, bad); if (r === 720) check('fontFloor720', min >= 11.99, { min }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'chain-check.json'), JSON.stringify(res, null, 1));
  console.log('CHAIN_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
