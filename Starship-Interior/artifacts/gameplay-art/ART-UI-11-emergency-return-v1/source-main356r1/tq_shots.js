// ART-UI-11 MAIN356 r1 · 启明港结算后的下一趟经营（委托或自营交易） (Claude): drives next-order.html (whole chain) or haven-next.html (short) at 720p and 1080p.
//   every state: frame (frozen frames by path included) at the tier size, hot areas where the builds put them, inside, apart; text cards
//   show their actions;
//   whole chain: the 麦穗 part as MAIN355 (compare, accept once, load once, C only explains, depart once), then 启明港;
//   启明港 part: held Enter delivers once -> C while unloading shows only 「还要卸 8 U。」 -> 下一时刻 -> 已归位 (no notice) ->
//     F2 lands on 船坞 (card, E356-01) -> 账本 5 -> ledger -> F3 -> 查看新订单 -> 船坞 card -> 委托 2 -> 精密仪器转运 -> 石脊矿场备件补给 ->
//     held Enter accepts once -> 委托 page stays 已接单 -> Enter loads once -> end; the F2 path via 委托 -> 本趟委托 (已结算) -> 查看新订单 too;
//   自营交易: list -> 交易 1 (工程配件, 8 U) -> 卖出 refused -> held Enter opens the quote once -> Esc back -> 买入 -> 取消报价 back ->
//     held Enter confirms once -> 成交 card; Enter / Esc do not buy again; 委托 2 from the trade page goes back to the list;
//   double clicks: 交付并卸货, 接取委托 (no load), 查看新订单, 确认买入; keyboard: Tab reaches a hot area / a card action.
// Usage: node tq_shots.js <playwright-core dir> <edge exe> <html> <out dir> <states json>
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
  const cact = async (p, label) => { await p.locator('#card .cact', { hasText: label }).first().click(); await loaded(p); return S(p); };
  const key = async (p, k) => { await p.keyboard.press(k); await loaded(p); return S(p); };
  const hold = async (p, k = 'Enter') => { await p.keyboard.down(k); for (let i = 0; i < 8; i++) { await p.keyboard.down(k); await p.waitForTimeout(20); } await p.keyboard.up(k); await loaded(p); return S(p); };
  const nxt = async p => { await p.evaluate(() => __next()); await loaded(p); return S(p); };
  const exp = async p => { await p.evaluate(() => __expire()); await loaded(p); return S(p); };
  const n = (s, line) => s.log.filter(l => l === line).length;
  const shots = {};
  async function haven(p, f) {                                        // from hv-arrive to the end of the 启明港 flow (counts relative to the entry)
    const a0 = n(await S(p), '接取委托');
    let s = await hold(p); f.deliver = s.step === 'hv-unloading' && s.delivered && n(s, '交付并卸货') === 1;
    s = await key(p, 'c'); s = await key(p, 'c'); f.why = s.step === 'hv-unloading-why' && s.log[0] === '启航：还要卸 8 U。' && s.log.filter(l => l.startsWith('启航：还要卸')).length === 1;
    s = await exp(p); f.clears = s.step === 'hv-unloading'; s = await nxt(p); f.unloaded = s.step === 'hv-unloaded' && s.img.includes('hv-unloaded');
    s = await key(p, 'F2'); f.yard = s.step === 'hv-yard' && s.acts.includes('账本 5');
    s = await key(p, '5'); f.ledger = s.step === 'hv-ledger' && s.img.includes('hv-ledger');
    s = await click(p, 'sp'); f.spNote = s.log[0].startsWith('售货损益：−402');
    s = await key(p, 'F3'); f.back = s.step === 'hv-unloaded';
    s = await hold(p); f.next = s.step === 'hv-yard-next' && n(s, '查看新订单') === 1 && s.nexted;
    s = await cact(p, '委托 2'); f.list = s.step === 'hv-orders-a' && s.img.includes('hv-orders-a');
    s = await click(p, 'order:relief'); f.wait = s.step === 'hv-orders-a' && s.log[0].startsWith('边境补给：货量');
    s = await click(p, 'order:mine_supply'); f.compare = s.step === 'hv-orders-b';
    s = await hold(p); f.accept = s.step === 'hv-taken-b' && n(s, '接取委托') === a0 + 1 && s.fl.accepted && s.fl.c === 'b';
    s = await key(p, 'F3'); s = await key(p, 'Escape'); f.stay = s.step === 'hv-taken-b' && n(s, '接取委托') === a0 + 1;
    s = await key(p, 'Enter'); f.load = s.step === 'hv-loading' && n(s, '一键装货') >= 1;
    s = await key(p, 'Enter'); f.end = s.step === 'hv-loading' && n(s, '交付并卸货') === 1 && n(s, '查看新订单') === 1 && n(s, '接取委托') === a0 + 1;
    return s;
  }
  for (const r of [720, 1080]) { fs.mkdirSync(path.join(OUT, String(r)), { recursive: true }); const W = r === 1080 ? 1920 : 1280;
    for (const [id, st] of Object.entries(D.states)) {
      const p = await open(r, `&step=${id}`); const s = await S(p); const want = st.kind === 'text' ? null : D.img[st.img][String(r)];
      const nat = await p.evaluate(() => { const i = document.querySelector('#card img'); return i ? [i.naturalWidth, i.naturalHeight] : null; });
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      const nk = Object.keys(st.on || {}).length + Object.keys(st.refuse || {}).length + Object.keys(st.why || {}).length;
      const placed = st.kind === 'text' ? JSON.stringify(s.acts) === JSON.stringify((st.cardActions || []).map(a => a[0])) :
        (rects.length === nk && rects.every(([a, x0, y0, x1, y1]) => { const b = D.hot[String(r)][st.img][a]; return b && b[0] === x0 && b[1] === y0 && b[2] === x1 && b[3] === y1; }));
      const inside = rects.every(([, x0, y0, x1, y1]) => x0 >= 0 && y0 >= 0 && x1 <= W && y1 <= r); const apart = rects.every((a, i) => rects.every((b, j) => j <= i || !overlap(a, b)));
      const sized = st.kind === 'text' || (nat && nat[0] === W && nat[1] === r);
      check(`state:${r}:${id}`, s.step === id && s.img === want && placed && inside && apart && sized, { step: s.step, img: s.img, want, rects: rects.length, nk, acts: s.acts, nat, overlap: !apart });
      const file = path.join(OUT, String(r), id + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${id}`] = { img: want, file: `${r}/${id}.png` }; await p.close(); }
    if (D.start === 'ledger') {                                       // whole chain: the 麦穗 part, then 启明港
      const p = await open(r); let s = await S(p); const f = {};
      s = await click(p, 'nav:委托'); s = await click(p, 'order:relief'); s = await click(p, 'order:meadow_return'); f.compare = s.step === 'orders-a';
      s = await hold(p); f.acceptMeadow = s.step === 'taken-a' && n(s, '接取委托') === 1;
      s = await key(p, 'Enter'); f.load = s.step === 'loading' && n(s, '一键装货') === 1;
      s = await key(p, 'c'); f.why = s.step === 'loading-why' && s.log[0] === '启航：还要装 __ U。'; s = await nxt(p); f.ready = s.step === 'ready';
      s = await hold(p, 'c'); f.depart = s.step === 'departed-a' && n(s, '启航') === 1; s = await nxt(p); f.arrive = s.step === 'hv-arrive';
      const g = {}; s = await haven(p, g); Object.assign(f, g);
      f.once = n(s, '接取委托') === 2 && n(s, '启航') === 1;                  // 麦穗 accept + 启明港 accept, one each
      check(`chain:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close();
    } else {
      const p = await open(r); let s = await S(p); const f = {}; f.start = s.step === 'hv-arrive' && !s.delivered;
      s = await haven(p, f); check(`short:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close();
    }
    { const p = await open(r, '&step=hv-unloaded'); let s = await key(p, 'F2'); const f = {}; f.yard = s.step === 'hv-yard';
      s = await cact(p, '委托 2'); f.settled = s.step === 'hv-settled' && s.acts[0] === '查看新订单'; s = await cact(p, '查看新订单'); f.list = s.step === 'hv-orders-a' && s.nexted;
      s = await click(p, 'nav:账本'); f.note = s.step === 'hv-orders-a';
      s = await click(p, 'nav:交易'); f.trade = s.step === 'hv-trade' && s.img.includes('hv-trade-'); s = await click(p, 'nav:委托'); f.backToList = s.step === 'hv-orders-a';
      check(`f2path:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    { const p = await open(r, '&step=hv-orders-a'); let s = await click(p, 'nav:交易'); const f = {};      // 自营交易: page -> quote -> back -> quote -> confirm once
      f.page = s.step === 'hv-trade'; s = await click(p, 'trade:sell'); f.sellRefused = s.step === 'hv-trade' && s.log[0].startsWith('卖出：持货 0 U');
      s = await hold(p); f.quote = s.step === 'hv-trade-buy' && s.img.includes('hv-trade-buy'); s = await key(p, 'Escape'); f.esc = s.step === 'hv-trade';
      s = await click(p, 'trade:buy'); s = await click(p, 'trade:cancel'); f.cancel = s.step === 'hv-trade'; s = await key(p, 'Enter');
      s = await hold(p); f.confirm = s.step === 'hv-trade-done' && s.fl.bought && n(s, '确认买入') === 1;
      s = await key(p, 'Enter'); s = await key(p, 'Escape'); f.once = s.step === 'hv-trade-done' && n(s, '确认买入') === 1;
      check(`trade:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    { const p = await open(r, '&step=hv-trade-buy'); const s = await dbl(p, 'trade:confirm'); check(`tradeDouble:${r}`, s.step === 'hv-trade-done' && n(s, '确认买入') === 1, { s }); await p.close(); }
    { const f = {}; let p = await open(r, '&step=hv-arrive'); let s = await dbl(p, 'act:deliver'); f.deliver = s.step === 'hv-unloading' && n(s, '交付并卸货') === 1; await p.close();
      p = await open(r, '&step=hv-orders-b'); s = await dbl(p, 'act:accept'); f.accept = s.step === 'hv-taken-b' && n(s, '一键装货') === 0; await p.close();
      p = await open(r, '&step=hv-unloaded'); s = await dbl(p, 'act:next'); f.next = s.step === 'hv-yard-next' && n(s, '查看新订单') === 1; await p.close();
      check(`doubleClick:${r}`, Object.values(f).every(Boolean), f); }
    { const p = await open(r, '&step=hv-orders-a'); await p.keyboard.press('Tab'); const a = await p.evaluate(() => document.activeElement && document.activeElement.dataset.a);
      const q = await open(r, '&step=hv-yard'); await q.keyboard.press('Tab'); const t = await q.evaluate(() => document.activeElement && document.activeElement.textContent);
      check(`keyboard:${r}`, !!a && t === '账本 5', { a, t }); await p.close(); await q.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'tq-shots.json'), JSON.stringify(res, null, 1));
  console.log('HN_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
