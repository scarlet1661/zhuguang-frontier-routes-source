// ART-UI-11 MAIN354 r2 · 麦穗接单 → 启明港结算 (Claude): drives next-order.html at 720p and 1080p.
//   every state: frame (incl. frozen frames by path) loads at the tier size; hot areas where the builds put them, inside, apart;
//   flow A: 账本 → 委托 → 边境补给 → 合作社收成回运 → held Enter accepts once → 账本 → 委托 is still 已接单 → Enter loads once →
//           C shows only 「还要装 __ U。」 on the frame (toast frame), again C re-arms (no stacking), the toast clears after 2.6 s and when the cargo
//           is in → held C departs once → 下一时刻 → 启明港 → held Enter delivers once → C while unloading shows only 「还要卸 __ U。」 →
//           下一时刻 → 已归位 → 启航 does not leave (out of scope) → held Enter 查看新订单 once → nothing re-triggers;
//   flow B: 边境补给 → 接取 → 一键装货 → 下一时刻 → C departs (card B, the chain stops: 去向 unknown);
//   double clicks: 接取委托 stays on 已接单, 一键装货 gives no refusal, 交付并卸货 delivers once, 查看新订单 once;
//   keyboard: Tab reaches a hot area; a focused 接取委托 + held Enter accepts once.
// Usage: node nr_shots.js <playwright-core dir> <edge exe> <next-order.html> <out dir> <next-order-states.json>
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
  const pt = async (p, a) => { const b = await p.locator(`#card .hot[data-a="${a}"]`).boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2]; };
  const click = async (p, a) => { const [x, y] = await pt(p, a); await p.mouse.click(x, y); await loaded(p); return S(p); };
  const dbl = async (p, a) => { const [x, y] = await pt(p, a); await p.mouse.dblclick(x, y); await p.waitForTimeout(60); await loaded(p); return S(p); };
  const key = async (p, k) => { await p.keyboard.press(k); await loaded(p); return S(p); };
  const hold = async (p, k = 'Enter') => { await p.keyboard.down(k); for (let i = 0; i < 8; i++) { await p.keyboard.down(k); await p.waitForTimeout(20); } await p.keyboard.up(k); await loaded(p); return S(p); };
  const nxt = async p => { await p.evaluate(() => __next()); await loaded(p); return S(p); };
  const exp = async p => { await p.evaluate(() => __expire()); await loaded(p); return S(p); };
  const n = (s, line) => s.log.filter(l => l === line).length;
  const shots = {};
  for (const r of [720, 1080]) { fs.mkdirSync(path.join(OUT, String(r)), { recursive: true }); const W = r === 1080 ? 1920 : 1280;
    for (const [id, st] of Object.entries(D.states)) {
      const p = await open(r, `&step=${id}`); const s = await S(p); const want = st.kind === 'text' ? null : D.img[st.img][String(r)];
      const nat = await p.evaluate(() => { const i = document.querySelector('#card img'); return i ? [i.naturalWidth, i.naturalHeight] : null; });
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      const nk = Object.keys(st.on || {}).length + Object.keys(st.refuse || {}).length + Object.keys(st.why || {}).length;
      const placed = st.kind === 'text' || (rects.length === nk && rects.every(([a, x0, y0, x1, y1]) => { const b = D.hot[String(r)][st.img][a]; return b && b[0] === x0 && b[1] === y0 && b[2] === x1 && b[3] === y1; }));
      const inside = rects.every(([, x0, y0, x1, y1]) => x0 >= 0 && y0 >= 0 && x1 <= W && y1 <= r); const apart = rects.every((a, i) => rects.every((b, j) => j <= i || !overlap(a, b)));
      const sized = st.kind === 'text' || (nat && nat[0] === W && nat[1] === r);
      check(`state:${r}:${id}`, s.step === id && s.img === want && placed && inside && apart && sized, { step: s.step, img: s.img, want, rects: rects.length, nat, overlap: !apart });
      const file = path.join(OUT, String(r), id + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${id}`] = { img: want, file: `${r}/${id}.png` }; await p.close(); }
    if (D.start === 'hv-arrive') {                                                          // the short MAIN355 entry
      const p = await open(r); let s = await S(p); const f = {};
      f.start = s.step === 'hv-arrive' && s.chosen === 'a' && s.departed && !s.delivered;
      s = await dbl(p, 'act:deliver'); f.deliver = s.step === 'hv-unloading' && n(s, '交付并卸货') === 1;
      s = await key(p, 'c'); s = await key(p, 'c'); f.why = s.step === 'hv-unloading-why' && s.log.filter(l => l.startsWith('启航：')).length === 1;
      s = await exp(p); f.clears = s.step === 'hv-unloading'; s = await nxt(p); f.unloaded = s.step === 'hv-unloaded';
      s = await click(p, 'tab:F2'); f.ledger = s.step === 'hv-ledger'; s = await click(p, 'tab:F3'); f.back = s.step === 'hv-unloaded';
      s = await hold(p); s = await key(p, 'Enter'); f.next = s.step === 'next-offers' && n(s, '查看新订单') === 1 && n(s, '交付并卸货') === 1;
      await p.evaluate(() => document.getElementById('bReset').click()); s = await S(p); f.reset = s.step === 'hv-arrive' && !s.delivered && s.departed;
      check(`short:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); continue;
    }
    { const p = await open(r); let s = await S(p); const f = {};
      s = await click(p, 'nav:委托'); s = await click(p, 'order:relief'); s = await click(p, 'order:meadow_return'); f.compare = s.step === 'orders-a';
      s = await hold(p); f.accept = s.step === 'taken-a' && n(s, '接取委托') === 1 && !s.loaded;
      s = await click(p, 'nav:账本'); s = await click(p, 'nav:委托'); f.stillTaken = s.step === 'taken-a' && n(s, '接取委托') === 1;
      s = await key(p, 'Enter'); f.load = s.step === 'loading' && n(s, '一键装货') === 1; const ops0 = s.ops;
      s = await key(p, 'c'); f.why = s.step === 'loading-why' && s.img.includes('nx-loading-why') && s.log[0] === '启航：还要装 __ U。' && s.timer && !s.departed;
      s = await key(p, 'c'); s = await click(p, 'act:depart'); f.noStack = s.step === 'loading-why' && s.log.filter(l => l.startsWith('启航：')).length === 1 && s.ops === ops0;
      s = await key(p, 'Enter'); s = await key(p, 'Escape'); f.whyInert = s.step === 'loading-why' && !s.departed;
      s = await exp(p); f.clears = s.step === 'loading' && s.img.includes('nx-loading-');
      s = await key(p, 'c'); s = await nxt(p); f.causeChanged = s.step === 'ready' && !s.timer;
      s = await hold(p, 'c'); f.depart = s.step === 'departed-a' && n(s, '启航') === 1;
      s = await nxt(p); f.arrive = s.step === 'hv-arrive' && s.img.includes('hv-arrive');
      s = await hold(p); f.deliver = s.step === 'hv-unloading' && s.delivered && n(s, '交付并卸货') === 1;
      s = await key(p, 'c'); f.whyUnl = s.step === 'hv-unloading-why' && s.log[0] === '启航：还要卸 8 U。';
      s = await nxt(p); f.unloaded = s.step === 'hv-unloaded' && !s.timer;
      s = await key(p, 'c'); f.noLeave = s.step === 'hv-unloaded' && !s.log[0].startsWith('启航：还要');
      s = await key(p, 'F2'); f.ledger = s.step === 'hv-ledger' && s.img.includes('hv-ledger');
      s = await click(p, 'sp'); f.spNote = s.step === 'hv-ledger' && s.log[0].startsWith('售货损益：');
      s = await key(p, 'Enter'); f.ledgerNoPrimary = s.step === 'hv-ledger';
      s = await key(p, 'F3'); f.back = s.step === 'hv-unloaded';
      s = await hold(p); f.next = s.step === 'next-offers' && n(s, '查看新订单') === 1;
      s = await key(p, 'Enter'); s = await key(p, 'c'); s = await key(p, 'Escape');
      f.once = s.step === 'next-offers' && ['接取委托', '一键装货', '启航', '交付并卸货', '查看新订单'].every(l => n(s, l) === 1);
      check(`flowA:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    { const p = await open(r); let s = await click(p, 'nav:委托'); const f = {};
      s = await click(p, 'order:relief'); s = await click(p, 'act:accept'); f.accept = s.step === 'taken-b';
      s = await click(p, 'act:load'); s = await nxt(p); s = await key(p, 'c'); f.depart = s.step === 'departed-b' && n(s, '启航') === 1;
      s = await nxt(p); f.stops = s.step === 'departed-b';
      check(`flowB:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    { const f = {}; let p = await open(r, '&step=orders-a'); let s = await dbl(p, 'act:accept'); f.dblAccept = s.step === 'taken-a' && n(s, '一键装货') === 0 && n(s, '接取委托') === 1; await p.close();
      p = await open(r, '&step=taken-a'); s = await dbl(p, 'act:load'); f.dblLoad = s.step === 'loading' && !s.log.some(l => l.startsWith('启航')); await p.close();
      p = await open(r, '&step=hv-arrive'); s = await dbl(p, 'act:deliver'); f.dblDeliver = s.step === 'hv-unloading' && n(s, '交付并卸货') === 1 && !s.log.some(l => l.startsWith('启航')); await p.close();
      p = await open(r, '&step=hv-unloaded'); s = await dbl(p, 'act:next'); f.dblNext = s.step === 'next-offers' && n(s, '查看新订单') === 1; await p.close();
      p = await open(r, '&step=ready'); s = await dbl(p, 'act:depart'); f.dblDepart = s.step === 'departed-a' && n(s, '启航') === 1; await p.close();
      check(`doubleClick:${r}`, Object.values(f).every(Boolean), f); }
    { const p = await open(r, '&step=orders-b'); await p.keyboard.press('Tab'); let a = await p.evaluate(() => document.activeElement && document.activeElement.dataset.a); const reach = !!a;
      for (let i = 0; i < 12 && a !== 'act:accept'; i++) { await p.keyboard.press('Tab'); a = await p.evaluate(() => document.activeElement.dataset.a); }
      const s = await hold(p); check(`keyboard:${r}`, reach && s.step === 'taken-b' && n(s, '接取委托') === 1 && n(s, '一键装货') === 0, { a, s }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'nr-shots.json'), JSON.stringify(res, null, 1));
  console.log('NR_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
