// ART-UI-11 MAIN353 · 首趟加工清仓复盘 (Claude): drives ledger-review.html at 720p and 1080p.
//   every state: frame (incl. the staging-main352 natives by path) loads at the tier size; hot areas where the builds put them, inside, apart;
//   review: 麦穗 账本 → 展开历史流水 → 收起 → BR-002 refused → 交易 → 账本; ending switch keeps the page (账本 ↔ 账本, 流水 ↔ 流水, 成交 ↔ 成交);
//   replay: 从到港开始 → 报价 → 取消 → 报价 → held Enter sells once → Esc / Enter / held Enter add nothing → 账本; the same for 远望.
// Usage: node lg_shots.js <playwright-core dir> <edge exe> <ledger-review.html> <out dir> <ledger-states.json>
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
    p.on('requestfailed', q => errors.push('request failed: ' + q.url()));
    await p.goto(`${base}?r=${r}&card=1${extra}`); await p.waitForFunction(() => window.__ready); await loaded(p); return p;
  }
  const S = p => p.evaluate(() => __state());
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 900) : '')); };
  const click = async (p, a) => { const b = await p.locator(`#card .hot[data-a="${a}"]`).boundingBox(); await p.mouse.click(b.x + b.width / 2, b.y + b.height / 2); await loaded(p); return S(p); };
  const key = async (p, k) => { await p.keyboard.press(k); await loaded(p); return S(p); };
  const hold = async p => { await p.keyboard.down('Enter'); for (let i = 0; i < 8; i++) { await p.keyboard.down('Enter'); await p.waitForTimeout(20); } await p.keyboard.up('Enter'); await loaded(p); return S(p); };
  const next = async p => { await p.evaluate(() => __next()); await loaded(p); return S(p); };
  const ending = async (p, e) => { await p.evaluate(x => __ending(x), e); await loaded(p); return S(p); };
  const restart = async p => { await p.evaluate(() => __restart()); await loaded(p); return S(p); };
  const n = (s, line) => s.log.filter(l => l === line).length;
  const shots = {};
  for (const r of [720, 1080]) { fs.mkdirSync(path.join(OUT, String(r)), { recursive: true }); const W = r === 1080 ? 1920 : 1280;
    for (const [id, st] of Object.entries(D.states)) {
      const p = await open(r, `&step=${id}`); const s = await S(p); const want = D.img[st.img][String(r)];
      const nat = await p.evaluate(() => { const i = document.querySelector('#card img'); return i ? [i.naturalWidth, i.naturalHeight] : null; });
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      const placed = rects.length === Object.keys(st.on || {}).length + Object.keys(st.refuse || {}).length && rects.every(([a, x0, y0, x1, y1]) => { const b = D.hot[String(r)][st.img][a]; return b && b[0] === x0 && b[1] === y0 && b[2] === x1 && b[3] === y1; });
      const inside = rects.every(([, x0, y0, x1, y1]) => x0 >= 0 && y0 >= 0 && x1 <= W && y1 <= r); const apart = rects.every((a, i) => rects.every((b, j) => j <= i || !overlap(a, b)));
      check(`state:${r}:${id}`, s.img === want && placed && inside && apart && nat && nat[0] === W && nat[1] === r, { img: s.img, want, rects: rects.length, nat });
      const file = path.join(OUT, String(r), id + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${id}`] = { img: want, file: `${r}/${id}.png` }; await p.close(); }
    { const p = await open(r); let s = await S(p); const f = {};
      f.start = s.step === 'm-ledger' && s.img.includes('lg-m-');
      s = await click(p, 'hist'); f.open = s.step === 'm-hist' && s.img.includes('lg-m-hist'); s = await click(p, 'hist'); f.close = s.step === 'm-ledger';
      s = await click(p, 'brs'); f.brs = s.step === 'm-ledger' && s.log[0].includes('BR-002');
      s = await click(p, 'nav:交易'); f.trade = s.step === 'm-sold' && s.img.includes('mw-sold'); s = await click(p, 'nav:账本'); f.back = s.step === 'm-ledger';
      s = await click(p, 'sp'); f.sp = s.step === 'm-hist'; s = await click(p, 'sp'); f.spOpen = s.step === 'm-hist' && s.log[0].includes('已展开'); s = await click(p, 'hist'); f.sp2 = s.step === 'm-ledger';
      s = await ending(p, 'r'); f.swLedger = s.step === 'r-ledger' && s.img.includes('lg-r-'); s = await click(p, 'hist'); f.rOpen = s.step === 'r-hist';
      s = await ending(p, 'm'); f.swHist = s.step === 'm-hist'; s = await ending(p, 'r'); s = await click(p, 'nav:交易'); f.rTrade = s.step === 'r-sold' && s.img.includes('staging-main352/player/rv-sold');
      check(`review:${r}`, Object.values(f).every(Boolean), { f, s });
      const g = {}; s = await ending(p, 'm'); s = await restart(p); g.arrive = s.step === 'm-arrive' && !s.soldM && s.img.includes('mw-arrive');
      s = await key(p, 'Enter'); g.quote = s.step === 'm-quote'; s = await click(p, '取消报价'); g.cancel = s.step === 'm-arrive';
      s = await key(p, 'Enter'); const ops0 = s.ops; s = await hold(p); g.sold = s.step === 'm-sold' && s.soldM && n(s, '确认卖出 3 U') === 1 && s.ops === ops0 + 1;
      s = await key(p, 'Escape'); s = await key(p, 'Enter'); s = await hold(p); g.stay = s.step === 'm-sold' && n(s, '确认卖出 3 U') === 1;
      s = await next(p); g.ledger = s.step === 'm-ledger';
      s = await ending(p, 'r'); s = await restart(p); g.rArrive = s.step === 'r-arrive' && s.img.includes('staging-main352/player/rv-arrive');
      s = await key(p, 'Enter'); s = await hold(p); g.rSold = s.step === 'r-sold' && s.soldR && n(s, '确认卖出 3 U') === 2;
      s = await key(p, 'Escape'); s = await key(p, 'Enter'); g.rStay = s.step === 'r-sold' && n(s, '确认卖出 3 U') === 2; s = await next(p); g.rLedger = s.step === 'r-ledger';
      check(`replay:${r}`, Object.values(g).every(Boolean), { g, s }); await p.close(); }
    { const p = await open(r); await p.keyboard.press('Tab'); const f = await p.evaluate(() => document.activeElement && document.activeElement.dataset.a);
      check(`tabReachesHot:${r}`, !!f, { f }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'lg-shots.json'), JSON.stringify(res, null, 1));
  console.log('LG_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
