// ART-UI-09-RISK-LEDGER (Claude): checks and frames of the 脱离后交货账本 sample on the MAIN317 Shipping run's save.
//   keyframes/<r>/ the key states (card 1080p / 720p, normal motion, still); reduced/<r>/ the same states in reduced motion;
//   ledger-check.json. Read the way 玩家界面文案必读 asks: nothing paid shows before delivery; after it the premium is shown once, inside
//   报酬 on the folded bill; the history has one BR-007 row; a second delivery and a reopened save change nothing; no notes on the card.
// Usage: node lg_shots.js <playwright-core dir> <edge exe> <risk-ledger-sample.html> <out dir>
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
  const S = p => p.evaluate(() => __state()); const key = (p, k) => p.evaluate(k => __key(k), k); const set = (p, o) => p.evaluate(o => __set(o), o);
  const deliver = p => p.evaluate(() => __deliver()); const reopen = p => p.evaluate(() => __reopen()); const click = (p, sel) => p.locator('#card ' + sel).first().click();
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 700) : '')); };
  const D = await (async () => { const p = await open(1080, '', false); const d = await p.evaluate(() => D); await p.close(); return d; })();
  const fmt = n => (n < 0 ? '−' : '') + Math.abs(n).toLocaleString('en-US');
  const R = D.receipt, P = D.security.premium;
  // the save as the Shipping run recorded it: one draw, nothing paid until delivery, once at delivery
  check('saveMatchesShippingRun', D.frames.reopened.balance === D.before.credits && D.frames.delivered.balance === D.after.credits && D.after.credits - D.before.credits === R.net &&
    R.gross === D.contract.base + P && R.net === R.gross - R.service - R.parts - R.loss && D.after.history.filter(h => h.caption.startsWith(R.id)).length === 1 && D.roll < D.security.chance,
    { frames: D.frames, receipt: R });
  const STATES = [
    ['d0-arrived', async p => {}],
    ['d1-delivered', async p => { await deliver(p); }],
    ['d2-bill-history', async p => { await deliver(p); await click(p, '[data-fold="bill"]'); await click(p, '[data-fold="hist"]'); }],
    ['d3-reopened', async p => { await deliver(p); await click(p, '[data-fold="bill"]'); await reopen(p); }]];
  const BILL = ['报酬 ' + fmt(R.gross) + ' CR', '含风险津贴 ' + fmt(P) + ' CR', '服务费 −' + fmt(R.service) + ' CR'];
  const HIST_AFTER = [R.id + ' · 运输 +' + fmt(R.net) + ' CR', '抵达 远望站 +0 CR'];
  const AFTER = ['最近结算', '委托净收\n' + fmt(R.net) + ' CR', '已实现\n' + fmt(R.net) + ' CR', '期间净变动\n' + fmt(R.net) + ' CR', '当前余额\n' + fmt(D.after.credits) + ' CR', '当前在船成本\n0 CR'];
  const EXPECT = {
    'd0-arrived': { folds: ['hist'], has: ['本期账本', '委托净收\n0 CR', '已实现\n0 CR', '期间净变动\n0 CR', '当前余额\n' + fmt(D.before.credits) + ' CR', '展开历史流水'],
      not: ['最近结算', fmt(R.net), fmt(D.after.credits), fmt(P), R.id, '结算单', '报酬', '津贴'], bill: [], hist: [] },
    'd1-delivered': { folds: ['bill', 'hist'], has: [...AFTER, '展开' + R.id + ' 结算单', '展开历史流水'], not: ['本期账本', fmt(D.before.credits), '报酬', '津贴', '实收'], bill: [], hist: [] },
    'd2-bill-history': { folds: ['bill', 'hist'], has: [...AFTER, '收起' + R.id + ' 结算单', '收起历史流水'], not: ['本期账本', '实收', '燃料', '泵芯', '货损\n'], bill: BILL, hist: HIST_AFTER },
    'd3-reopened': { folds: ['bill', 'hist'], has: [...AFTER, '展开' + R.id + ' 结算单'], not: ['报酬', '津贴'], bill: [], hist: [] } };
  const NOTE_WORDS = ['建议', '样板', '现装', 'Premium', 'security', 'MAIN31', '重绘', '对比', '推出', 'SHA', '契约', '只结算一次', '交付完成', '模拟'];
  const count = (s, x) => s.split(x).length - 1;
  const TEXT = {}, BOX = {};
  const boxes = p => p.evaluate(() => { const c = document.getElementById('card'), cr = c.getBoundingClientRect();
    return [...c.querySelectorAll('.panel *,.tabs *')].map(el => { const r = el.getBoundingClientRect(); return [r.left - cr.left, r.top - cr.top, r.width, r.height].map(v => Math.round(v * 100) / 100); }); });
  for (const r of [1080, 720]) for (const [mode, dir] of [['0', 'keyframes'], ['1', 'reduced']]) { mk(path.join(OUT, dir, String(r)));
    for (const [name, go] of STATES) { const p = await open(r, `&reduced=${mode}`); await go(p); await p.evaluate(() => document.activeElement && document.activeElement.blur());
      await p.mouse.move(0, 0); const s = await S(p);
      if (mode === '0') await p.waitForTimeout(s.settledIn + 300);
      const left = await p.evaluate(() => document.getAnimations().filter(a => a.playState === 'running').length);
      check(`${mode === '1' ? 'reducedNoMotion' : 'motionStops'}:${r}:${name}`, left === 0 && (mode === '0' || s.settledIn === 0));
      await p.locator('#card').screenshot({ path: path.join(OUT, dir, String(r), name + '.png') });
      const b = await boxes(p); if (mode === '0') BOX[r + name] = b; else check(`reducedLayoutEqualsKeyframe:${r}:${name}`, JSON.stringify(b) === JSON.stringify(BOX[r + name]));
      if (mode === '1') { const X = EXPECT[name]; TEXT[r + name] = s.card;
        const folds = JSON.stringify(s.folds.map(f => f.k)) === JSON.stringify(X.folds) && s.cardButtons === X.folds.length;
        const has = X.has.every(t => s.card.includes(t)), not = X.not.every(t => !s.card.includes(t));
        const bill = JSON.stringify(s.billRows) === JSON.stringify(X.bill), hist = JSON.stringify(s.histRows) === JSON.stringify(X.hist);
        // the premium appears once (inside 报酬), and the bill's settlement once in the history
        const once = count(s.card, fmt(P) + ' CR') === (X.bill.length ? 1 : 0) && count(s.card, R.id + ' · 运输') === (X.hist.length ? 1 : 0);
        const clean = NOTE_WORDS.every(w => !s.card.includes(w)) && !(await p.evaluate(() => !!document.querySelector('#card .toast')));
        check(`playerImage:${r}:${name}`, folds && has && not && bill && hist && once && clean,
          { folds: folds || [s.folds, s.cardButtons], has: has || X.has.filter(t => !s.card.includes(t)), not: not || X.not.filter(t => s.card.includes(t)), bill: bill || s.billRows, hist: hist || s.histRows, once, clean: clean || NOTE_WORDS.filter(w => s.card.includes(w)) }); }
      await p.close(); } }
  for (const r of [1080, 720]) {
    check(`reopenedEqualsDelivered:${r}`, TEXT[r + 'd3-reopened'] === TEXT[r + 'd1-delivered']);
    // one delivery settles once; the next is refused and the page, the balance and the history stay as they were
    { const p = await open(r, '&reduced=1'); await deliver(p); await click(p, '[data-fold="hist"]'); const a = await S(p); await deliver(p); await deliver(p); const b = await S(p);
      const ok = a.delivered && !a.deliverEnabled && b.refused === 2 && b.card === a.card && b.histRows.filter(h => h.startsWith(R.id)).length === 1 && b.card.includes('当前余额\n' + fmt(D.after.credits) + ' CR');
      check(`deliverSettlesOnce:${r}`, ok, { a: a.histRows, b: [b.refused, b.histRows] }); await p.close(); }
    // save and exit, then load: before delivery nothing appears; after it the same 最近结算 with the sections folded
    { const p = await open(r, '&reduced=1'); const a = await S(p); await reopen(p); await reopen(p); const b = await S(p);
      await deliver(p); await click(p, '[data-fold="bill"]'); await click(p, '[data-fold="hist"]'); const c = await S(p); await reopen(p); const d = await S(p);
      const ok = b.card === a.card && !b.delivered && c.billRows.length === 3 && d.delivered && !d.bill && !d.hist && d.card === TEXT[r + 'd1-delivered'] && d.reopens === 3;
      check(`reopenChangesNothing:${r}`, ok, { b: b.card === a.card, d: [d.bill, d.hist, d.card === TEXT[r + 'd1-delivered']] }); await p.close(); }
    // keyboard: Tab reaches the bill, then the history; Enter opens the focused one and focus stays; Esc folds both
    { const p = await open(r, '&reduced=1&delivered=1'); await p.keyboard.press('Tab'); let s = await S(p); const first = s.focus === 'bill';
      await p.keyboard.press('Enter'); s = await S(p); const billOpen = s.bill && s.focus === 'bill' && s.billRows.length === 3;
      await p.keyboard.press('Tab'); await p.keyboard.press('Enter'); s = await S(p); const histOpen = s.hist && s.focus === 'hist';
      await p.keyboard.press('Escape'); s = await S(p); const folded = !s.bill && !s.hist;
      check(`keyboard:${r}`, first && billOpen && histOpen && folded, { first, billOpen, histOpen, folded }); await p.close(); }
    // text fits; 720p floor
    { const p = await open(r, '&reduced=1'); let ok = true, min = 99; const bad = [];
      for (const [name, go] of STATES) { await set(p, { reset: true }); await go(p);
        const m = await p.evaluate(() => { const c = document.getElementById('card'); const spill = []; let mn = 99;
          for (const el of c.querySelectorAll('.row,.fold,.nav .it,.tabs span')) if (el.scrollWidth > el.clientWidth + 1) spill.push(el.className + ':' + el.textContent.slice(0, 16));
          for (const pn of c.querySelectorAll('.panel')) if (pn.scrollHeight > pn.clientHeight + 1) spill.push('overflow:' + pn.className);
          for (const el of c.querySelectorAll('*')) if ([...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) mn = Math.min(mn, parseFloat(getComputedStyle(el).fontSize));
          return { spill, mn }; });
        if (m.spill.length) { ok = false; bad.push([name, m.spill]); } min = Math.min(min, m.mn); }
      check(`textFits:${r}`, ok, bad); if (r === 720) check('fontFloor720', min >= 11.99, { min }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'ledger-check.json'), JSON.stringify(res, null, 1));
  console.log('LG_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
