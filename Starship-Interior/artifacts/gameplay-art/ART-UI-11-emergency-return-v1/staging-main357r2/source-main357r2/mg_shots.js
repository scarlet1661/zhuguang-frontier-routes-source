// ART-UI-11 MAIN357 r2 · the merged chain on the originals (Claude): drives next-order.html, haven-next.html and trade-trip.html at 720p / 1080p.
//   every state (one entry): frame at the tier size, hot areas where the build put them, inside, apart; cards show their actions;
//   chain: 麦穗 ledger -> 委托 -> compare -> held Enter accepts once -> 装货 -> C explains once -> 归位 -> held C departs once -> 启明港 -> held Enter
//     delivers once -> 卸货 / 载货入库 / 归位中 (C explains each) -> 已归位 -> 查看新订单 opens 委托 directly (E357-01) -> 交易 -> quote -> Esc ->
//     held Enter buys once -> receipt (Enter explains) -> 比较港口 -> F3 装货 -> 已归位 -> F1 -> 航线与船务 -> Esc -> 麦穗站 -> held C departs once;
//   F2 path: 已归位 -> F2 opens 船坞 -> 账本 5 -> 历史流水 -> F3 -> 查看新订单 -> 委托 -> 接取 (card); 船坞 -> 委托 2 -> 本趟委托 card -> 查看新订单;
//   边境补给 branch: accept -> 装货 (还要装 12 U。) -> 启航; trade entry: receipt -> F1 待启航 (C explains) -> 下一时刻 -> 启航 once;
//   double clicks on 接取 / 交付 / 确认买入 / 启航 commit once; keyboard: Tab reaches a hot area / a card action.
//   MAIN358 (sale-trip.html, relay-next.html): whole sale -> busy receipt (买入 explains) -> F3 卸货 / 归位中 (C explains) -> card -> returned
//     receipt (卖出 off) -> 本期账本 -> 历史流水 -> 委托; split 4 + 4 U with the F3 detour and the redirect; 远望站 委托 -> other rows explain ->
//     held Enter accepts once -> 装货 (还要装 12 U。) -> held C departs once; double clicks on 确认卖出 / 接取 / 一键装货 commit once.
// Usage: node mg_shots.js <playwright-core dir> <edge exe> <work or package dir> <out dir>
const [PW, EDGE, DIR, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const D = JSON.parse(fs.readFileSync(path.join(DIR, 'data', 'merge-states.json'), 'utf8')); const errors = [];
const overlap = (a, b) => a[1] < b[3] && b[1] < a[3] && a[2] < b[4] && b[2] < a[4];
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const loaded = p => p.waitForFunction(() => { if (document.querySelector('#card .tcard')) return true; const i = document.querySelector('#card img'); return i && i.complete && i.naturalWidth > 0; });
  async function open(entry, r, extra = '') {
    const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    p.on('requestfailed', q => errors.push('request failed: ' + q.url()));
    await p.goto(`${pathToFileURL(path.join(DIR, entry)).href}?r=${r}&card=1${extra}`); await p.waitForFunction(() => window.__ready); await loaded(p); return p;
  }
  const S = p => p.evaluate(() => __state());
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 900) : '')); };
  const pt = async (p, a) => { const b = await p.locator(`#card .hot[data-a="${a}"]`).boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2]; };
  const click = async (p, a) => { const [x, y] = await pt(p, a); await p.mouse.click(x, y); await loaded(p); return S(p); };
  const dbl = async (p, a) => { const [x, y] = await pt(p, a); await p.mouse.dblclick(x, y); await p.waitForTimeout(60); await loaded(p); return S(p); };
  const cact = async (p, label) => { await p.locator('#card .cact', { hasText: label }).first().click(); await loaded(p); return S(p); };
  const key = async (p, k) => { await p.keyboard.press(k); await loaded(p); return S(p); };
  const hold = async (p, k = 'Enter') => { await p.keyboard.down(k); for (let i = 0; i < 8; i++) { await p.keyboard.down(k); await p.waitForTimeout(20); } await p.keyboard.up(k); await loaded(p); return S(p); };
  const nxt = async p => { await p.evaluate(() => __next()); await loaded(p); return S(p); };
  const exp = async p => { await p.evaluate(() => __expire()); await loaded(p); return S(p); };
  const n = (s, line) => s.log.filter(l => l === line).length;
  for (const r of [720, 1080]) { fs.mkdirSync(path.join(OUT, String(r)), { recursive: true }); const W = r === 1080 ? 1920 : 1280;
    for (const [id, st] of Object.entries(D.states)) {
      const p = await open('next-order.html', r, `&step=${id}`); const s = await S(p); const want = st.kind === 'text' ? null : D.img[st.img][String(r)];
      const nat = await p.evaluate(() => { const i = document.querySelector('#card img'); return i ? [i.naturalWidth, i.naturalHeight] : null; });
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      const nk = Object.keys(st.on || {}).length + Object.keys(st.refuse || {}).length + Object.keys(st.why || {}).length;
      const placed = st.kind === 'text' ? JSON.stringify(s.acts) === JSON.stringify((st.cardActions || []).map(a => a[0])) :
        (rects.length === nk && rects.every(([a, x0, y0, x1, y1]) => { const b = D.hot[String(r)][st.img][a]; return b && b[0] === x0 && b[1] === y0 && b[2] === x1 && b[3] === y1; }));
      const inside = rects.every(([, x0, y0, x1, y1]) => x0 >= 0 && y0 >= 0 && x1 <= W && y1 <= r); const apart = rects.every((a, i) => rects.every((b, j) => j <= i || !overlap(a, b)));
      const sized = st.kind === 'text' || (nat && nat[0] === W && nat[1] === r);
      check(`state:${r}:${id}`, s.step === id && s.img === want && placed && inside && apart && sized, { step: s.step, img: s.img, want, rects: rects.length, nk, nat, overlap: !apart });
      await p.close(); }
    { const p = await open('next-order.html', r); let s = await S(p); const f = {}; f.start = s.step === 'ledger';
      s = await click(p, 'nav:委托'); s = await click(p, 'order:relief'); f.b = s.step === 'orders-b'; s = await click(p, 'order:meadow_return'); f.a = s.step === 'orders-a';
      s = await hold(p); f.accept = s.step === 'taken-a' && n(s, '接取委托') === 1; s = await key(p, 'Enter'); f.load = s.step === 'loading-a';
      s = await key(p, 'c'); s = await key(p, 'c'); f.why = s.step === 'loading-a-why' && n(s, '启航：还要装 8 U。') === 1; s = await exp(p); f.clears = s.step === 'loading-a';
      s = await nxt(p); f.ready = s.step === 'ready-a'; s = await hold(p, 'c'); f.depart = s.step === 'departed-a' && n(s, '启航') === 1; s = await nxt(p); f.arrive = s.step === 'hv-arrive';
      s = await hold(p); f.deliver = s.step === 'hv-unloading' && n(s, '交付并卸货') === 1;
      s = await key(p, 'c'); f.why1 = s.step === 'hv-unloading-why'; s = await nxt(p); f.transit = s.step === 'hv-in-transit'; s = await key(p, 'c'); f.why2 = s.step === 'hv-in-transit-why';
      s = await nxt(p); f.returning = s.step === 'hv-returning'; s = await key(p, 'c'); f.why3 = s.step === 'hv-returning-why' && s.log[0] === '启航：搬运车归位后可启航。';
      s = await nxt(p); f.unloaded = s.step === 'hv-unloaded'; s = await key(p, 'Enter'); f.e357 = s.step === 'hv-orders' && s.fl.nexted && n(s, '查看新订单') === 1;
      s = await click(p, 'nav:交易'); f.trade = s.step === 'hv-trade'; s = await key(p, 'Enter'); s = await key(p, 'Escape'); f.esc = s.step === 'hv-trade';
      s = await key(p, 'Enter'); s = await hold(p); f.buy = s.step === 'tr-bought' && n(s, '确认买入') === 1;
      s = await key(p, 'Enter'); f.explain = s.step === 'tr-bought-why' && s.log[0] === '买入：装卸进行中，请等待搬运完成。'; s = await exp(p); s = await click(p, 'trade:disc'); f.compare = s.step === 'tr-compare';
      s = await key(p, 'F3'); f.loading = s.step === 'parts-loading'; s = await nxt(p); f.loaded = s.step === 'parts-ready'; s = await key(p, 'F1'); f.helm = s.step === 'tr-helm';
      s = await click(p, 'services'); f.route = s.step === 'tr-route'; s = await key(p, 'Escape'); f.routeEsc = s.step === 'tr-helm'; s = await click(p, 'services');
      s = await click(p, 'port:meadow'); f.meadow = s.step === 'tr-helm-meadow'; s = await hold(p, 'c'); f.gone = s.step === 'departed-meadow' && n(s, '启航') === 2;
      s = await key(p, 'c'); s = await key(p, 'Enter'); f.once = s.step === 'departed-meadow' && n(s, '启航') === 2 && n(s, '确认买入') === 1 && n(s, '交付并卸货') === 1 && n(s, '接取委托') === 1;
      check(`chain:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    { const p = await open('haven-next.html', r); let s = await S(p); const f = {}; f.start = s.step === 'hv-arrive';
      s = await key(p, 'Enter'); s = await nxt(p); s = await nxt(p); s = await nxt(p); f.unloaded = s.step === 'hv-unloaded';
      s = await key(p, 'F2'); f.yard = s.step === 'hv-yard' && s.img.includes('hv-f2-yard'); s = await click(p, 'nav:账本'); f.ledger = s.step === 'hv-ledger';
      s = await click(p, 'hist'); f.history = s.step === 'hv-history'; s = await click(p, 'hist'); s = await key(p, 'F3'); f.work = s.step === 'hv-work';
      s = await key(p, 'Enter'); f.orders = s.step === 'hv-orders'; s = await click(p, 'act:accept'); f.taken = s.step === 'hv-taken';
      check(`f2path:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close();
      const q = await open('haven-next.html', r, '&step=hv-yard'); let t = await click(q, 'nav:委托'); const g = {}; g.settled = t.step === 'hv-settled';
      t = await cact(q, '查看新订单'); g.orders = t.step === 'hv-orders'; check(`settled:${r}`, Object.values(g).every(Boolean), { g, t }); await q.close(); }
    { const p = await open('next-order.html', r, '&step=orders-b'); let s = await hold(p); const f = {}; f.taken = s.step === 'taken-b' && n(s, '接取委托') === 1;
      s = await key(p, 'Enter'); f.load = s.step === 'loading-b'; s = await key(p, 'c'); f.why = s.step === 'loading-b-why' && s.log[0] === '启航：还要装 12 U。';
      s = await nxt(p); s = await key(p, 'c'); f.gone = s.step === 'departed-b' && n(s, '启航') === 1; check(`relief:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    { const p = await open('trade-trip.html', r); let s = await key(p, 'Enter'); s = await key(p, 'Enter'); const f = {}; f.bought = s.step === 'tr-bought';
      s = await key(p, 'F1'); f.wait = s.step === 'tr-helm-wait'; s = await key(p, 'c'); f.why = s.step === 'tr-helm-wait-why' && s.log[0] === '启航：还要装 8 U。';
      s = await nxt(p); f.helm = s.step === 'tr-helm'; s = await key(p, 'c'); f.gone = s.step === 'departed-relay' && n(s, '启航') === 1; s = await key(p, 'c'); f.once = n(s, '启航') === 1;
      check(`trade:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    { const f = {}; let p = await open('next-order.html', r, '&step=orders-a'); let s = await dbl(p, 'act:accept'); f.accept = s.step === 'taken-a' && n(s, '接取委托') === 1; await p.close();
      p = await open('next-order.html', r, '&step=hv-arrive'); s = await dbl(p, 'act:deliver'); f.deliver = s.step === 'hv-unloading' && n(s, '交付并卸货') === 1; await p.close();
      p = await open('next-order.html', r, '&step=hv-trade-buy'); s = await dbl(p, 'trade:confirm'); f.buy = s.step === 'tr-bought' && n(s, '确认买入') === 1; await p.close();
      p = await open('next-order.html', r, '&step=tr-helm'); s = await dbl(p, 'act:depart'); f.depart = s.step === 'departed-relay' && n(s, '启航') === 1; await p.close();
      check(`doubleClick:${r}`, Object.values(f).every(Boolean), f); }
    { const p = await open('next-order.html', r, '&step=tr-route'); await p.keyboard.press('Tab'); const a = await p.evaluate(() => document.activeElement && document.activeElement.dataset.a);
      const q = await open('next-order.html', r, '&step=hv-settled'); await q.keyboard.press('Tab'); const t = await q.evaluate(() => document.activeElement && document.activeElement.textContent);
      check(`keyboard:${r}`, !!a && t === '查看新订单', { a, t }); await p.close(); await q.close(); }
    // ---- MAIN358: 远望站 sale, whole branch (E358-02 busy vs returned receipt, F3 unloading, 本期账本 E358-01)
    { const p = await open('sale-trip.html', r); let s = await S(p); const f = {}; f.start = s.step === 'sv-arrive';
      s = await key(p, 'Enter'); f.quote = s.step === 'sv-quote-all';
      f.label = await p.evaluate(() => document.querySelector('#card .hot[data-a="trade:confirm"]').getAttribute('aria-label')) === '确认卖出';
      s = await hold(p); f.sold = s.step === 's8-sold' && n(s, '确认卖出') === 1 && s.fl.soldAll8; s = await key(p, 'Enter'); f.noPrimary = s.step === 's8-sold';
      s = await click(p, 'trade:buy'); f.busy = s.step === 's8-sold-why' && s.log[0] === '买入：装卸进行中，请等待搬运完成。' && s.img.includes('sw-sold-first'); s = await exp(p); f.clears = s.step === 's8-sold';
      s = await key(p, 'F3'); f.unloading = s.step === 's8-unloading'; s = await key(p, 'c'); f.why1 = s.step === 's8-unloading-why' && s.log[0] === '启航：还要卸 8 U。';
      s = await nxt(p); f.returning = s.step === 's8-returning' && s.img.includes('sw-returning-first'); s = await key(p, 'c'); f.why2 = s.step === 's8-returning-why' && s.log[0] === '启航：搬运车归位后可启航。';
      s = await nxt(p); f.done = s.step === 's8-done'; s = await cact(p, '回靠港 F2'); f.idle = s.step === 's8-idle' && s.img.includes('sw-idle-first');
      s = await key(p, 'Enter'); f.idleNoPrimary = s.step === 's8-idle'; s = await click(p, 'trade:sell'); f.sellOff = s.step === 's8-idle' && s.log[0] === '卖出：持货 0 U，没有可卖的';
      s = await click(p, 'nav:账本'); f.ledger = s.step === 's8-ledger' && s.img.includes('sw-ledger'); s = await click(p, 'ledger:hist'); f.hist = s.step === 's8-history';
      s = await click(p, 'ledger:hist'); s = await click(p, 'nav:交易'); f.back = s.step === 's8-idle'; s = await click(p, 'nav:委托'); f.orders = s.step === 'rl-orders';
      check(`saleWhole:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    // ---- split branch: 4 U, F3 detour, the rest, sold out, 账本, 委托
    { const p = await open('sale-trip.html', r); let s = await key(p, 'Enter'); const f = {}; s = await click(p, 'qty:-'); f.part = s.step === 'sv-quote-part';
      s = await click(p, 'qty:+'); f.all = s.step === 'sv-quote-all'; s = await click(p, 'qty:-'); s = await hold(p); f.sold = s.step === 'p-sold' && n(s, '确认卖出') === 1;
      s = await key(p, 'F3'); f.unloading = s.step === 'p-unloading'; s = await key(p, 'c'); f.why = s.step === 'p-unloading-why' && s.log[0] === '启航：还要卸 4 U。';
      s = await nxt(p); f.returning = s.step === 'p-returning'; s = await key(p, 'c'); f.refuse = s.step === 'p-returning' && s.log[0] === '启航：搬运车归位后可启航。';
      s = await key(p, 'F2'); f.f2 = s.step === 'p-sold'; s = await nxt(p); f.idle = s.step === 'p-idle' && s.img.includes('ss-idle-first');
      s = await key(p, 'Enter'); f.rest = s.step === 'p-quote-rest'; s = await key(p, 'Escape'); f.esc = s.step === 'p-idle'; s = await key(p, 'Enter');
      s = await hold(p); f.restSold = s.step === 'p-rest-sold' && n(s, '确认卖出') === 2; s = await click(p, 'trade:sell'); f.busy = s.step === 'p-rest-sold-why' && s.log[0] === '卖出：装卸进行中，请等待搬运完成。';
      s = await exp(p); s = await key(p, 'F3'); f.f3 = s.step === 'p-rest-returning'; s = await key(p, 'F2'); s = await nxt(p); f.all8 = s.step === 'p-all' && s.img.includes('ss-sold-all');
      s = await click(p, 'nav:账本'); f.ledger = s.step === 'p-ledger' && s.img.includes('ss-ledger'); s = await click(p, 'nav:委托'); f.orders = s.step === 'rl-orders';
      s = await click(p, 'nav:交易'); f.redirect = s.step === 'p-all';
      check(`saleSplit:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    // ---- 远望站: 清仓卸货 -> 归位 -> 委托 -> 接单 -> 装货 -> 启航
    { const p = await open('relay-next.html', r); let s = await S(p); const f = {}; f.start = s.step === 's8-sold' && s.img.includes('d-sw-sold');
      s = await nxt(p); f.idle = s.step === 's8-idle'; s = await click(p, 'nav:委托'); f.orders = s.step === 'rl-orders' && s.img.includes('rl-orders');
      s = await click(p, 'order:bulk'); f.other = s.step === 'rl-orders' && s.log[0] === '工程物资：本段接边境补给；其他委托的详情页没有原图';
      s = await hold(p); f.accept = s.step === 'rl-taken' && n(s, '接取委托') === 1; s = await key(p, 'Enter'); f.load = s.step === 'rl-loading' && s.img.includes('d-r-nx-loading');
      s = await key(p, 'c'); s = await key(p, 'c'); f.why = s.step === 'rl-loading-why' && n(s, '启航：还要装 12 U。') === 1; s = await exp(p); f.clears = s.step === 'rl-loading';
      s = await nxt(p); f.ready = s.step === 'rl-ready'; s = await hold(p, 'c'); f.gone = s.step === 'rl-departed' && n(s, '启航') === 1 && s.fl.depR;
      s = await key(p, 'c'); s = await key(p, 'Enter'); f.once = n(s, '启航') === 1 && n(s, '接取委托') === 1;
      check(`relayNext:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    { const f = {}; let p = await open('sale-trip.html', r, '&step=sv-quote-all'); let s = await dbl(p, 'trade:confirm'); f.sell = s.step === 's8-sold' && n(s, '确认卖出') === 1; await p.close();
      p = await open('relay-next.html', r, '&step=rl-orders'); s = await dbl(p, 'act:accept'); f.accept = s.step === 'rl-taken' && n(s, '接取委托') === 1; await p.close();
      p = await open('relay-next.html', r, '&step=rl-taken'); s = await dbl(p, 'act:load'); f.load = s.step === 'rl-loading' && n(s, '一键装货') === 1; await p.close();
      p = await open('next-order.html', r, '&step=hv-trade-buy');
      f.buyLabel = await p.evaluate(() => document.querySelector('#card .hot[data-a="trade:confirm"]').getAttribute('aria-label')) === '确认买入'; await p.close();
      check(`doubleClick358:${r}`, Object.values(f).every(Boolean), f); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'mg-shots.json'), JSON.stringify(res, null, 1));
  console.log('MG_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
