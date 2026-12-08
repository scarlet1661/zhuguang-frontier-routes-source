// ART-UI-11 · 麦穗清仓后接下一单 (Claude): drives next-order.html at 720p and 1080p.
//   every state: frame (incl. staging-main353 natives by path) loads at the tier size; hot areas where the builds put them, inside, apart;
//   flow: 账本 → 委托 → other offers / 异地机会 explain what waits for the capture → held Enter takes the order once → Esc to 账本 →
//   委托 is still the taken order and Enter does not take it again;
//   交易 → 委托 also reaches the page.
// Usage: node nx_shots.js <playwright-core dir> <edge exe> <next-order.html> <out dir> <next-order-states.json>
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
  const n = (s, line) => s.log.filter(l => l === line).length;
  const shots = {};
  for (const r of [720, 1080]) { fs.mkdirSync(path.join(OUT, String(r)), { recursive: true }); const W = r === 1080 ? 1920 : 1280;
    for (const [id, st] of Object.entries(D.states)) {
      const p = await open(r, `&step=${id}`); const s = await S(p); const want = st.kind === 'text' ? null : D.img[st.img][String(r)];
      const nat = await p.evaluate(() => { const i = document.querySelector('#card img'); return i ? [i.naturalWidth, i.naturalHeight] : null; });
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      const placed = st.kind === 'text' || (rects.length === Object.keys(st.on || {}).length + Object.keys(st.refuse || {}).length && rects.every(([a, x0, y0, x1, y1]) => { const b = D.hot[String(r)][st.img][a]; return b && b[0] === x0 && b[1] === y0 && b[2] === x1 && b[3] === y1; }));
      const inside = rects.every(([, x0, y0, x1, y1]) => x0 >= 0 && y0 >= 0 && x1 <= W && y1 <= r); const apart = rects.every((a, i) => rects.every((b, j) => j <= i || !overlap(a, b)));
      const sized = st.kind === 'text' || (nat && nat[0] === W && nat[1] === r);
      check(`state:${r}:${id}`, s.img === want && placed && inside && apart && sized, { img: s.img, want, rects: rects.length, nat, overlap: !apart });
      const file = path.join(OUT, String(r), id + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${id}`] = { img: want, file: `${r}/${id}.png` }; await p.close(); }
    { const p = await open(r); let s = await S(p); const f = {};
      f.start = s.step === 'ledger' && s.img.includes('staging-main353/player/lg-m');
      s = await click(p, 'nav:委托'); f.orders = s.step === 'orders' && s.img.includes('nx-orders');
      s = await click(p, 'order:relief'); f.wait = s.step === 'orders' && s.log[0].includes('待同档订单实拍'); s = await click(p, 'tab:away'); f.away = s.step === 'orders' && s.log[0].includes('异地机会');
      const ops0 = s.ops; s = await hold(p); f.take = s.step === 'accepted' && s.sold && n(s, '接取委托') === 1 && s.ops === ops0 + 1;
      s = await key(p, 'Escape'); f.back = s.step === 'ledger'; s = await click(p, 'nav:委托'); f.stay = s.step === 'accepted' && n(s, '接取委托') === 1;
      s = await key(p, 'Enter'); f.noTwice = s.step === 'accepted' && n(s, '接取委托') === 1;
      check(`flow:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    { const p = await open(r); let s = await click(p, 'nav:交易'); const a = s.step === 'sold' && s.img.includes('staging-main353/player/mw-sold'); s = await click(p, 'nav:委托');
      check(`fromTrade:${r}`, a && s.step === 'orders', { s }); await p.close(); }
    { const p = await open(r, '&step=orders'); await p.keyboard.press('Tab'); const f = await p.evaluate(() => document.activeElement && document.activeElement.dataset.a);
      check(`tabReachesHot:${r}`, !!f, { f }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'nx-shots.json'), JSON.stringify(res, null, 1));
  console.log('NX_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
