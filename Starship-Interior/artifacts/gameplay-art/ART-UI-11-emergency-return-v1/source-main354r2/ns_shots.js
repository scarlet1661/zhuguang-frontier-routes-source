// ART-UI-11 MAIN354 r1 · 麦穗清仓后接下一单 (Claude): drives next-order.html at 720p and 1080p.
//   every state: frame (incl. staging-main353 / staging-main354 frames by path) loads at the tier size; hot areas where the builds put them,
//   inside the frame, apart;
//   flow A: 账本 → 委托 (合作社收成回运) → 边境补给 → back to 合作社收成回运 → held Enter accepts once → Enter loads once → C while loading
//           only gives the reason → 下一时刻 → held Enter departs once → Enter does nothing more;
//   flow B: 委托 → 边境补给 → click 接取委托 → 账本 → 委托 is still the taken order → 一键装货 → 下一时刻 → C departs (card B);
//   keyboard: Tab reaches a hot area.
// Usage: node ns_shots.js <playwright-core dir> <edge exe> <next-order.html> <out dir> <next-order-states.json>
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
  const hold = async (p, k = 'Enter') => { await p.keyboard.down(k); for (let i = 0; i < 8; i++) { await p.keyboard.down(k); await p.waitForTimeout(20); } await p.keyboard.up(k); await loaded(p); return S(p); };
  const nxt = async p => { await p.evaluate(() => __next()); await loaded(p); return S(p); };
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
      check(`state:${r}:${id}`, s.step === id && s.img === want && placed && inside && apart && sized, { step: s.step, img: s.img, want, rects: rects.length, nat, overlap: !apart });
      const file = path.join(OUT, String(r), id + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${id}`] = { img: want, file: `${r}/${id}.png` }; await p.close(); }
    { const p = await open(r); let s = await S(p); const f = {};
      f.start = s.step === 'ledger' && s.img.includes('staging-main353/player/lg-m');
      s = await click(p, 'nav:委托'); f.ordersA = s.step === 'orders-a' && s.img.includes('staging-main354/player/nx-orders');
      s = await click(p, 'order:relief'); f.ordersB = s.step === 'orders-b' && s.img.includes('nx-orders-b');
      s = await click(p, 'order:meadow_return'); f.backA = s.step === 'orders-a';
      s = await click(p, 'order:bulk'); f.wait = s.step === 'orders-a' && s.log[0].includes('待同档订单实拍');
      s = await hold(p); f.accept = s.step === 'taken-a' && s.chosen === 'a' && n(s, '接取委托') === 1 && !s.loaded;
      s = await key(p, 'Enter'); f.load = s.step === 'loading' && s.loaded && n(s, '一键装货') === 1 && n(s, '接取委托') === 1;
      s = await key(p, 'c'); f.blocked = s.step === 'loading' && s.log[0].startsWith('启航：还要装') && !s.departed;
      s = await key(p, 'Enter'); f.noPrimary = s.step === 'loading';
      s = await nxt(p); f.ready = s.step === 'ready' && s.img.includes('nx-ready');
      s = await hold(p); f.depart = s.step === 'departed-a' && s.departed && n(s, '启航') === 1;
      s = await key(p, 'Enter'); s = await key(p, 'c'); f.once = s.step === 'departed-a' && n(s, '启航') === 1 && n(s, '一键装货') === 1 && n(s, '接取委托') === 1;
      check(`flowA:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    { const p = await open(r); let s = await click(p, 'nav:委托'); const f = {};
      s = await click(p, 'order:relief'); s = await click(p, 'act:accept'); f.accept = s.step === 'taken-b' && s.chosen === 'b';
      s = await click(p, 'nav:账本'); f.ledger = s.step === 'ledger'; s = await click(p, 'nav:委托'); f.stay = s.step === 'taken-b' && n(s, '接取委托') === 1;
      s = await click(p, 'act:load'); f.load = s.step === 'loading'; s = await nxt(p); s = await key(p, 'c'); f.depart = s.step === 'departed-b' && n(s, '启航') === 1;
      check(`flowB:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    { const p = await open(r, '&step=orders-b'); await p.keyboard.press('Tab'); const f = await p.evaluate(() => document.activeElement && document.activeElement.dataset.a);
      check(`tabReachesHot:${r}`, !!f, { f }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'ns-shots.json'), JSON.stringify(res, null, 1));
  console.log('NS_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
