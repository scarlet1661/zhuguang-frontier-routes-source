// ART-UI-11 MAIN347 · 启明港卸矿与下一笔生意 (Claude): drives next-business-sample.html at 720p and 1080p.
//   every state: the card shows its frame; hot areas where the builds put them, inside the card and apart;
//   flow: 抵达 → 账本 → 委托加工 (自营 0 U) → 确认加工 refused with the one reason → Enter = 买入矿料 → 交易 4 U → held Enter buys once →
//   已成交 → 委托加工 (自营 4 U) → 确认加工 → 加工中; 委托 opens its card and Esc returns; Tab reaches the hot areas.
// Usage: node qm_shots.js <playwright-core dir> <edge exe> <next-business-sample.html> <out dir> <next-business-states.json>
const [PW, EDGE, HTML, OUT, JSONF] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const D = JSON.parse(fs.readFileSync(JSONF, 'utf8'));
const overlap = (a, b) => a[1] < b[3] && b[1] < a[3] && a[2] < b[4] && b[2] < a[4];
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const loaded = p => p.waitForFunction(() => { if (document.querySelector('#card .tcard')) return true; const i = document.querySelector('#card img'); return i && i.complete && i.naturalWidth > 0; });
  async function open(r, extra = '') {
    const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}&card=1${extra}`); await p.waitForFunction(() => window.__ready); await loaded(p); return p;
  }
  const S = p => p.evaluate(() => __state());
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 700) : '')); };
  const click = async (p, a) => { const b = await p.locator(`#card .hot[data-a="${a}"]`).boundingBox(); await p.mouse.click(b.x + b.width / 2, b.y + b.height / 2); await loaded(p); return S(p); };
  const key = async (p, k) => { await p.keyboard.press(k); await loaded(p); return S(p); };
  const next = async p => { await p.evaluate(() => __next()); await loaded(p); return S(p); };
  const shots = {};
  for (const r of [720, 1080]) { fs.mkdirSync(path.join(OUT, String(r)), { recursive: true }); const W = r === 1080 ? 1920 : 1280;
    for (const [id, st] of Object.entries(D.states)) {
      const p = await open(r, `&step=${id}`); const s = await S(p); const want = st.kind === 'text' ? null : D.img[st.img][String(r)];
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      const placed = st.kind === 'text' || (rects.length === Object.keys(st.on || {}).length + Object.keys(st.refuse || {}).length && rects.every(([a, x0, y0, x1, y1]) => { const b = D.hot[String(r)][st.img][a]; return b && b[0] === x0 && b[1] === y0 && b[2] === x1 && b[3] === y1; }));
      const inside = rects.every(([, x0, y0, x1, y1]) => x0 >= 0 && y0 >= 0 && x1 <= W && y1 <= r); const apart = rects.every((a, i) => rects.every((b, j) => j <= i || !overlap(a, b)));
      check(`state:${r}:${id}`, s.img === want && placed && inside && apart, { img: s.img, want, rects: rects.length });
      const file = path.join(OUT, String(r), id + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${id}`] = { img: want, file: `${r}/${id}.png` }; await p.close(); }
    { const p = await open(r); let s = await S(p); const f1 = s.step === 'arrive' && !s.img;
      s = await next(p); const f2 = s.step === 'ledger' && s.img.includes('qm-ledger');
      s = await click(p, 'nav:委托加工'); const f3 = s.step === 'factory-none' && s.own === 0;
      s = await click(p, '确认加工'); const f4 = s.step === 'factory-none' && s.log[0].includes('需要自带 4 U 矿料') && s.ops === 1;
      s = await key(p, 'Enter'); const f5 = s.step === 'trade-buy' && s.img.includes('qm-trade-buy');
      await p.keyboard.down('Enter'); for (let i = 0; i < 8; i++) { await p.keyboard.down('Enter'); await p.waitForTimeout(20); } await p.keyboard.up('Enter'); await loaded(p);
      s = await S(p); const f6 = s.step === 'bought' && s.own === 4 && s.ops === 3;
      s = await next(p); const f7 = s.step === 'factory-quote' && s.own === 4;
      s = await click(p, 'nav:委托'); const f8 = s.step === 'orders'; s = await key(p, 'Escape'); const f9 = s.step === 'factory-quote';
      s = await key(p, 'Enter'); const f10 = s.step === 'started' && s.job && s.own === 0 && s.ops === 5;
      check(`flow:${r}`, f1 && f2 && f3 && f4 && f5 && f6 && f7 && f8 && f9 && f10, { f1, f2, f3, f4, f5, f6, f7, f8, f9, f10, s });
      // E348-01 (MAIN348 receipt): after the job, Esc returns to 加工中 with own 0 and the job kept; Enter again neither accepts nor counts;
      // a purchase and a job stay committed across page switches.
      s = await key(p, 'Escape'); const e1 = s.step === 'processing' && s.own === 0 && s.job && s.ops === 5 && s.img.includes('ore-processing');
      s = await key(p, 'Enter'); await p.keyboard.down('Enter'); for (let i = 0; i < 6; i++) { await p.keyboard.down('Enter'); await p.waitForTimeout(20); } await p.keyboard.up('Enter'); await loaded(p);
      s = await S(p); const e2 = s.step === 'processing' && s.ops === 5 && s.log.filter(l => l === '确认加工').length === 1;
      s = await click(p, 'nav:交易'); const e3 = s.step === 'trade-held' && s.own === 0; s = await key(p, 'Escape'); const e4 = s.step === 'processing';
      s = await click(p, 'nav:账本'); s = await click(p, 'nav:委托加工'); const e5 = s.step === 'processing' && s.own === 0 && s.job;
      s = await click(p, 'nav:交易'); const e6 = s.step === 'trade-held';
      check(`E348-01:${r}`, e1 && e2 && e3 && e4 && e5 && e6, { e1, e2, e3, e4, e5, e6, s }); await p.close(); }
    { const p = await open(r, '&step=trade-buy'); let s = await click(p, 'qty:+'); const t1 = s.step === 'trade-buy' && s.log[0].includes('4 U');
      s = await click(p, '取消报价'); const t2 = s.step === 'factory-none';
      check(`tradeCancel:${r}`, t1 && t2, { t1, t2, s }); await p.close(); }
    { const p = await open(r, '&step=factory-none'); await p.keyboard.press('Tab'); const f = await p.evaluate(() => document.activeElement && document.activeElement.dataset.a);
      check(`tabReachesHot:${r}`, !!f, { f }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'qm-shots.json'), JSON.stringify(res, null, 1));
  console.log('QM_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
