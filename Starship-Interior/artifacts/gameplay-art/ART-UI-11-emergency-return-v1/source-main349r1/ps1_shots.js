// ART-UI-11 MAIN349 r1 · 先卖一部分配件 (Claude): drives partial-sale-sample.html at 720p and 1080p.
//   every state: the card shows its frame; hot areas where the build put them, inside the card and apart;
//   flow: quote 1 U → 取消报价 → Esc → quote → held Enter sells 1 U once → 成交页 (3 U) → Enter → 3 U quote → 取消报价 → 继续持有 →
//         Enter → 3 U quote → Esc → 成交页 → 账本 → 去向 → Esc → 成交页 → Enter → held Enter sells the 3 U once → 已全部卖出;
//   committed once: Esc / Enter / held Enter after each sale never adds a second 1 U or 3 U sale, and nothing reaches the 1 U quote again.
// Usage: node ps1_shots.js <playwright-core dir> <edge exe> <partial-sale-sample.html> <out dir> <partial-sale-states.json>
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
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 900) : '')); };
  const click = async (p, a) => { const b = await p.locator(`#card .hot[data-a="${a}"]`).boundingBox(); await p.mouse.click(b.x + b.width / 2, b.y + b.height / 2); await loaded(p); return S(p); };
  const key = async (p, k) => { await p.keyboard.press(k); await loaded(p); return S(p); };
  const hold = async p => { await p.keyboard.down('Enter'); for (let i = 0; i < 8; i++) { await p.keyboard.down('Enter'); await p.waitForTimeout(20); } await p.keyboard.up('Enter'); await loaded(p); return S(p); };
  const next = async p => { await p.evaluate(() => __next()); await loaded(p); return S(p); };
  const n = (s, line) => s.log.filter(l => l === line).length;
  const shots = {};
  for (const r of [720, 1080]) { fs.mkdirSync(path.join(OUT, String(r)), { recursive: true }); const W = r === 1080 ? 1920 : 1280;
    for (const [id, st] of Object.entries(D.states)) {
      const p = await open(r, `&step=${id}`); const s = await S(p); const want = st.kind === 'text' ? null : D.img[st.img][String(r)];
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      const placed = st.kind === 'text' || (rects.length === Object.keys(st.on || {}).length + Object.keys(st.refuse || {}).length && rects.every(([a, x0, y0, x1, y1]) => { const b = D.hot[String(r)][st.img][a]; return b && b[0] === x0 && b[1] === y0 && b[2] === x1 && b[3] === y1; }));
      const inside = rects.every(([, x0, y0, x1, y1]) => x0 >= 0 && y0 >= 0 && x1 <= W && y1 <= r); const apart = rects.every((a, i) => rects.every((b, j) => j <= i || !overlap(a, b)));
      check(`state:${r}:${id}`, s.img === want && placed && inside && apart, { img: s.img, want, rects: rects.length });
      const file = path.join(OUT, String(r), id + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${id}`] = { img: want, file: `${r}/${id}.png` }; await p.close(); }
    { const p = await open(r); let s = await S(p); const f = {};
      f.q = s.step === 'quote' && s.hots.includes('确认卖出 1 U') && !s.sold;
      s = await click(p, '取消报价'); f.cancel = s.step === 'cancelled' && !s.sold && s.ops === 1; s = await key(p, 'Escape'); f.back = s.step === 'quote';
      s = await click(p, 'qty:+'); f.refuse = s.step === 'quote' && s.log[0].includes('重新报价');
      s = await hold(p); f.sold1 = s.step === 'sold' && s.sold && n(s, '确认卖出 1 U') === 1 && s.ops === 2;
      s = await key(p, 'Escape'); f.noBack = s.step === 'sold' && n(s, '确认卖出 1 U') === 1;
      s = await hold(p); f.rest = s.step === 'rest' && s.ops === 3 && n(s, '确认卖出 1 U') === 1;
      s = await click(p, '取消报价'); f.kept = s.step === 'kept' && !s.soldAll; s = await key(p, 'Enter'); f.requote = s.step === 'rest';
      s = await key(p, 'Escape'); f.escRest = s.step === 'sold' && !s.soldAll && n(s, '确认卖出 3 U') === 0;
      s = await click(p, 'nav:账本'); f.ledger = s.step === 'ledger'; s = await next(p); f.hold = s.step === 'hold'; s = await key(p, 'Escape'); f.back2 = s.step === 'sold';
      check(`flow:${r}`, Object.values(f).every(Boolean), { f, s });
      const g = {}; s = await key(p, 'Enter'); g.rest = s.step === 'rest'; const ops0 = s.ops;
      s = await hold(p); g.all = s.step === 'all-sold' && s.soldAll && n(s, '确认卖出 3 U') === 1 && s.ops === ops0 + 1;
      s = await key(p, 'Escape'); s = await key(p, 'Enter'); s = await hold(p);
      g.stay = s.step === 'all-sold' && n(s, '确认卖出 3 U') === 1 && n(s, '确认卖出 1 U') === 1 && s.ops === ops0 + 1;
      check(`committedOnce:${r}`, Object.values(g).every(Boolean), { g, s }); await p.close(); }
    { const p = await open(r, '&step=sold'); let s = await S(p); s = await key(p, 'Enter'); s = await key(p, 'Escape'); s = await key(p, 'Enter'); s = await key(p, 'Escape');
      check(`receiptReview:${r}`, s.step === 'sold' && !s.soldAll && n(s, '确认卖出 3 U') === 0 && !s.hots.includes('确认卖出 1 U'), { s }); await p.close(); }
    { const p = await open(r, '&step=sold'); await p.keyboard.press('Tab'); const f = await p.evaluate(() => document.activeElement && document.activeElement.dataset.a);
      check(`tabReachesHot:${r}`, !!f, { f }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'ps-shots.json'), JSON.stringify(res, null, 1));
  console.log('PS1_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
