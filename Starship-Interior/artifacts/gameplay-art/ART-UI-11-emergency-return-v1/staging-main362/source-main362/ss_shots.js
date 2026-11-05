// ART-UI-11 MAIN359 · one continuous session (Claude): drives session.html at 720p / 1080p.
//   every state: frame at the tier size, hot areas where the build put them, inside, apart; cards show their actions; the side panel's
//     money rows are the state's row of the one money table (non-card pass);
//   through-line in one page: 麦穗 账本 -> 委托 -> 对照 (accept explains) -> held Enter accepts once -> 装货 (C explains) -> held C departs once ->
//     启明港 -> held Enter delivers once -> 卸货 x3 -> 查看新订单 (E357-01) -> accept explains -> 交易 -> held Enter buys once -> F3 装货 -> F1 ->
//     航线与船务 -> 麦穗站 (depart explains) -> 远望站 -> held C departs once -> 远望站 -> held Enter sells once -> busy (buy explains) -> 归位 ->
//     委托 -> greenhouse explains (去向麦穗站, 需求已满足) -> held Enter accepts once -> 装货 (C explains) -> held C departs once; each commit once;
//   split sale via the chapter jump; E359-02 接单未保存 -> 重试接单 (once, double click included); F2 船坞 path; chapter buttons; double clicks
//   commit once; Tab reaches a hot area / a card action.
//   MAIN360: the through-line goes on in text cards on the Delivery360 values: BR-004 到启明港 -> 交付并卸货 once (double click included; the
//   写盘失败一次 switch gives 交付保存失败 -> 重试交付 once) -> 卸货 -> 离架 -> 首车入库 -> 全数入库 -> 已归位 (启航 C reasons) -> F2 船坞 -> 账本 5
//   (measured values) -> 历史流水; every frame loads from ../staging-main359/player.
//   MAIN361: C on every unloading card shows its DepartureCause on the card (还要卸 12 / 12 / 4 U。, 搬运车归位后可启航。; one toast, gone after
//   2.6 s or the next state); F2 (held) on 已归位 = its button, once; 展开 / 收起BR-004 结算单 (报酬 / 服务费, no 实收 line); 退出重进 after the
//   settlement reloads settled (ledger unchanged, nothing paid again), after a failed save reloads to 到港 (4943, deliver once).
//   MAIN362: N362-01 digits = F2 nav rows on cards and frames (5 账本, 7 船坞; held once; no nav on the work page). Chapter six, s8-done and
//   hv-settled run on the Delivery362 originals: C on 卸货 / 离架 / 最后归位 = the native toast frame, on 首车入库 = the rule reason in the sample box;
//   结算单, 历史流水, 委托 2 -> 查看新订单, F3; 退出重进 -> F2 -> 5 = the reopened ledger; the frame of each state is the mapped original.
// Usage: node ss_shots.js <playwright-core dir> <edge exe> <work or package dir> <out dir>
const [PW, EDGE, DIR, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const D = JSON.parse(fs.readFileSync(path.join(DIR, 'data', 'session-states.json'), 'utf8')); const errors = [];
const overlap = (a, b) => a[1] < b[3] && b[1] < a[3] && a[2] < b[4] && b[2] < a[4];
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const loaded = p => p.waitForFunction(() => { if (document.querySelector('#card .tcard')) return true; const i = document.querySelector('#card img'); return i && i.complete && i.naturalWidth > 0; });
  async function open(r, extra = '', card = true) {
    const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r + (card ? 0 : 400) }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    p.on('requestfailed', q => errors.push('request failed: ' + q.url()));
    await p.goto(`${pathToFileURL(path.join(DIR, 'session.html')).href}?r=${r}${card ? '&card=1' : ''}${extra}`); await p.waitForFunction(() => window.__ready); await loaded(p); return p;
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
  const jump = async (p, label) => { await p.evaluate(l => __jump(l), label); await loaded(p); return S(p); };
  const n = (s, line) => s.log.filter(l => l === line).length;
  const cr = (p, s) => D.money[s.at].credits;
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
      check(`state:${r}:${id}`, s.step === id && s.img === want && placed && inside && apart && sized, { step: s.step, img: s.img, want, rects: rects.length, nk, nat, overlap: !apart });
      await p.close(); }
    if (r === 1080) { const p = await open(r, '', false); const bad = [];
      for (const [id, st] of Object.entries(D.states)) { await p.evaluate(i => { history.replaceState(null, '', '?r=1080&step=' + i); }, id);
        await p.reload(); await p.waitForFunction(() => window.__ready); await loaded(p); const s = await S(p); const m = D.money[st.at];
        const want = D.moneyRows.map(([k, l]) => [l, m[k] || '—']); const got = s.money.slice(0, want.length);
        if (JSON.stringify(got) !== JSON.stringify(want)) bad.push(id); }
      check('money:oneTable', bad.length === 0, bad); await p.close(); }
    // ---- the through-line, one page, no jumps
    { const p = await open(r); let s = await S(p); const f = {}; f.start = s.step === 'ledger' && cr(p, s) === '3961 CR';
      s = await click(p, 'nav:委托'); s = await click(p, 'order:relief'); f.compare = s.step === 'orders-b'; s = await click(p, 'act:accept'); f.oneOrder = s.step === 'orders-b' && s.log[0].startsWith('接取委托：');
      s = await click(p, 'order:meadow_return'); s = await hold(p); f.accept = s.step === 'taken-a' && n(s, '接取委托') === 1; s = await key(p, 'Enter'); f.load = s.step === 'loading-a';
      s = await key(p, 'c'); s = await key(p, 'c'); f.why = s.step === 'loading-a-why' && n(s, '启航：还要装 8 U。') === 1; s = await exp(p); s = await nxt(p); f.ready = s.step === 'ready-a';
      s = await hold(p, 'c'); f.depart1 = s.step === 'departed-a' && n(s, '启航') === 1; s = await nxt(p); f.haven = s.step === 'hv-arrive';
      s = await hold(p); f.deliver = s.step === 'hv-unloading' && n(s, '交付并卸货') === 1 && cr(p, s) === '4871 CR'; s = await nxt(p); s = await nxt(p);
      s = await key(p, 'c'); f.why3 = s.step === 'hv-returning-why' && s.log[0] === '启航：搬运车归位后可启航。'; s = await nxt(p); f.unloaded = s.step === 'hv-unloaded';
      s = await key(p, 'Enter'); f.e357 = s.step === 'hv-orders'; s = await click(p, 'act:accept'); f.tradeInstead = s.step === 'hv-orders' && s.log[0] === '接取委托：本会话在启明港改做自营交易：交易 1';
      s = await click(p, 'nav:交易'); s = await key(p, 'Enter'); f.quote = s.step === 'hv-trade-buy'; s = await hold(p); f.buy = s.step === 'tr-bought' && n(s, '确认买入') === 1 && cr(p, s) === '4274 CR';
      s = await key(p, 'F3'); f.loading = s.step === 'parts-loading'; s = await nxt(p); s = await key(p, 'F1'); f.helm = s.step === 'tr-helm';
      s = await click(p, 'services'); s = await click(p, 'port:meadow'); f.meadow = s.step === 'tr-helm-meadow'; s = await key(p, 'c'); f.meadowExplains = s.step === 'tr-helm-meadow' && s.log[0].startsWith('启航：本会话去远望站');
      s = await click(p, 'services'); s = await click(p, 'port:relay'); s = await hold(p, 'c'); f.depart2 = s.step === 'departed-relay' && n(s, '启航') === 2;
      s = await nxt(p); f.relay = s.step === 'sv-arrive' && cr(p, s) === '4274 CR'; s = await key(p, 'Enter'); s = await hold(p); f.sell = s.step === 's8-sold' && n(s, '确认卖出') === 1 && cr(p, s) === '4943 CR';
      s = await click(p, 'trade:buy'); f.busy = s.step === 's8-sold-why' && s.log[0] === '买入：装卸进行中，请等待搬运完成。'; s = await exp(p); s = await nxt(p); f.idle = s.step === 's8-idle';
      s = await click(p, 'nav:委托'); f.orders = s.step === 'rl-orders' && s.img.includes('rn-orders-default'); s = await click(p, 'order:greenhouse'); f.green = s.log[0].includes('去向麦穗站') && s.log[0].includes('需求已满足');
      s = await click(p, 'order:bulk'); f.bulk = s.step === 'rl-orders-bulk'; s = await click(p, 'act:accept'); f.bulkExplains = s.step === 'rl-orders-bulk' && s.log[0].startsWith('接取委托：本会话接边境补给');
      s = await click(p, 'order:relief'); s = await hold(p); f.accept2 = s.step === 'rl-taken' && n(s, '接取委托') === 2 && s.img.includes('rn-taken'); s = await key(p, 'Enter'); f.load2 = s.step === 'rl-loading';
      s = await key(p, 'c'); f.why2 = s.step === 'rl-loading-why' && s.log[0] === '启航：还要装 12 U。' && s.img.includes('rn-loading-why'); s = await exp(p); s = await nxt(p); f.returning2 = s.step === 'rl-returning';
      s = await key(p, 'c'); f.why4 = s.step === 'rl-returning-why' && s.log[0] === '启航：搬运车归位后可启航。'; s = await exp(p); s = await nxt(p); f.ready2 = s.step === 'rl-ready';
      s = await hold(p, 'c'); f.depart3 = s.step === 'rl-departed' && n(s, '启航') === 3 && s.img.includes('rn-departed'); s = await key(p, 'c'); s = await key(p, 'Enter');
      // MAIN362 on the Delivery362 originals: BR-004 到启明港 -> held Enter delivers once -> 卸货 / 离架 / 最后归位 (C = the native toast frame) ->
      //   首车入库 (C = the rule reason in the sample box) -> 已归位 -> held F2 船坞 -> 5 账本 -> 结算单 -> 历史流水 -> 2 委托 -> 查看新订单 -> F3 ->
      //   退出重进 -> F2 -> 5 = the ledger after reopening -> 结算单; nothing is paid again
      const im = (s, n) => s.img === 'player/' + n + '-' + r + '.png';
      s = await nxt(p); f.b4arrive = s.step === 'b4-arrive' && im(s, 'dv-arrive') && cr(p, s) === '4943 CR';
      s = await hold(p); f.b4deliver = s.step === 'b4-unloading' && im(s, 'd-dv-unloading') && s.fl.delivered4 && n(s, '交付并卸货') === 2 && cr(p, s) === '6073 CR';
      s = await key(p, 'c'); f.b4c1 = s.step === 'b4-unloading-why' && im(s, 'dv-unloading-why') && s.log[0] === '启航：还要卸 12 U。'; s = await exp(p); f.b4c1clear = s.step === 'b4-unloading';
      s = await nxt(p); f.b4off = s.step === 'b4-offbay' && im(s, 'd-dv-in-transit') && D.money[s.at].cargo.includes('待卸仍 12 U');
      s = await key(p, 'c'); f.b4c2 = s.step === 'b4-offbay-why' && im(s, 'dv-in-transit'); s = await exp(p);
      s = await nxt(p); f.b4first = s.step === 'b4-first' && im(s, 'dv-first-received'); s = await key(p, 'c'); f.b4c4 = s.toastShown === '还要卸 4 U。' && s.step === 'b4-first';
      s = await key(p, 'c'); f.b4c4once = (await p.$$('#card .ctoast')).length === 1 && n(s, '启航：还要卸 4 U。') === 1;
      await p.waitForTimeout(2700); s = await S(p); f.toastExpires = s.toastShown === null && s.step === 'b4-first';
      s = await nxt(p); f.b4ret = s.step === 'b4-returning' && im(s, 'd-dv-returning'); s = await key(p, 'c'); f.b4c3 = s.step === 'b4-returning-why' && im(s, 'dv-returning-why') && s.log[0] === '启航：搬运车归位后可启航。';
      s = await exp(p); s = await nxt(p); f.b4done = s.step === 'b4-done' && im(s, 'dv-unloaded');
      await p.keyboard.down('F2'); await p.keyboard.down('F2'); await p.keyboard.up('F2'); await loaded(p); s = await S(p); f.b4yard = s.step === 'b4-yard' && im(s, 'dv-f2-yard') && n(s, '靠港 F2') === 1;
      s = await key(p, '5'); f.b4ledger = s.step === 'b4-ledger' && im(s, 'dv-ledger') && cr(p, s) === '6073 CR';
      s = await click(p, 'brs'); f.b4bill = s.step === 'b4-bill' && im(s, 'dv-receipt') && s.log[0] === '展开BR-004 结算单'; s = await click(p, 'brs'); f.b4billBack = s.step === 'b4-ledger';
      s = await click(p, 'hist'); f.b4hist = s.step === 'b4-history' && im(s, 'dv-history'); s = await click(p, 'hist'); f.b4back = s.step === 'b4-ledger';
      s = await key(p, '2'); f.b4contract = s.step === 'b4-contract' && im(s, 'dv-contract-settled'); s = await key(p, 'Enter'); f.b4next = s.step === 'b4-next-orders' && im(s, 'dv-next-orders');
      s = await key(p, 'F3'); f.b4work = s.step === 'b4-work' && im(s, 'dv-work-settled');
      s = await p.evaluate(() => { __reopen(); return __state(); }); f.reopen = s.step === 'b4-reopened' && im(s, 'dv-reopened') && s.fl.reopened && cr(p, s) === '6073 CR';
      s = await key(p, 'F2'); s = await key(p, '5'); f.reopenLedger = s.step === 'b4-reopened-ledger' && im(s, 'dv-reopened-ledger') && n(s, '交付并卸货') === 2 && n(s, '重试交付') === 0;
      s = await click(p, 'brs'); f.reopenBill = s.step === 'b4-bill'; s = await key(p, 'F3'); f.reopenWork = s.step === 'b4-reopened';
      f.reused = (await p.evaluate(() => D.img['rn-departed']['1080'])).startsWith('../staging-main359/player/');
      f.once = n(s, '启航') === 3 && n(s, '接取委托') === 2 && n(s, '交付并卸货') === 2 && n(s, '确认买入') === 1 && n(s, '确认卖出') === 1;
      check(`session:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    // ---- 4 + 4 U via the chapter jump
    { const p = await open(r); let s = await jump(p, '远望出售'); const f = {}; f.jump = s.step === 'sv-arrive' && s.ops === 0;
      s = await key(p, 'Enter'); s = await click(p, 'qty:-'); f.part = s.step === 'sv-quote-part'; s = await hold(p); f.sold = s.step === 'p-sold' && n(s, '确认卖出') === 1 && cr(p, s) === '4622 CR';
      s = await key(p, 'F3'); s = await key(p, 'c'); f.why = s.step === 'p-unloading-why' && s.log[0] === '启航：还要卸 4 U。'; s = await nxt(p); f.ret = s.step === 'p-returning';
      s = await key(p, 'F2'); s = await nxt(p); f.idle = s.step === 'p-idle'; s = await key(p, 'Enter'); s = await hold(p); f.rest = s.step === 'p-rest-sold' && n(s, '确认卖出') === 2 && cr(p, s) === '4943 CR';
      s = await nxt(p); f.all = s.step === 'p-all'; s = await click(p, 'nav:账本'); f.ledger = s.step === 'p-ledger'; s = await click(p, 'nav:委托'); f.orders = s.step === 'rl-orders';
      s = await click(p, 'nav:交易'); f.redirect = s.step === 'p-all';
      check(`split:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    // ---- E359-02: 接单写盘失败一次 -> 接单未保存 (no order, no loading) -> 重试接单 commits once, the failure notice is gone
    { const p = await open(r); let s = await jump(p, '远望续单'); const f = {}; s = await nxt(p); s = await click(p, 'nav:委托');
      await p.evaluate(() => __failOnce()); s = await hold(p); f.failed = s.step === 'rl-accept-failed' && s.img.includes('rn-accept-failed') && !s.fl.accR && n(s, '接取委托') === 0 && s.log[0] === '接取委托：未保存';
      f.armedOnce = !(await p.evaluate(() => __failArmed())); f.label = await p.evaluate(() => document.querySelector('#card .hot[data-a="act:accept"]').getAttribute('aria-label')) === '重试接单';
      s = await click(p, 'nav:交易'); f.stay = s.step === 'rl-accept-failed' && s.log[0] === '交易：先重试接单';
      s = await key(p, 'Enter'); f.retry = s.step === 'rl-taken' && s.fl.accR && n(s, '重试接单') === 1 && s.img.includes('rn-taken'); s = await key(p, 'Enter'); f.load = s.step === 'rl-loading';
      check(`acceptFailed:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close();
      const q = await open(r, '&step=rl-accept-failed'); const t = await dbl(q, 'act:accept'); check(`retryDouble:${r}`, t.step === 'rl-taken' && n(t, '重试接单') === 1 && n(t, '一键装货') === 0, t); await q.close(); }
    // ---- MAIN360: 写盘失败一次 -> 交付保存失败 (no delivery, 4943) -> 重试交付 commits once -> 卸货
    { const p = await open(r); let s = await jump(p, 'BR-004 到启明港'); const f = {}; await p.evaluate(() => __failOnce());
      s = await hold(p); f.failed = s.step === 'b4-save-failed' && !s.fl.delivered4 && n(s, '交付并卸货') === 0 && s.log[0] === '交付并卸货：未保存' && cr(p, s) === '4943 CR';
      f.label = s.img.includes('dv-deliver-failed') && await p.evaluate(() => document.querySelector('#card .hot[data-a="act:deliver"]').getAttribute('aria-label')) === '重试交付';
      s = await p.evaluate(() => { __reopen(); return __state(); }); f.reopenUnsaved = s.step === 'b4-arrive' && !s.fl.delivered4 && cr(p, s) === '4943 CR';   // the failed save reloads to before it
      s = await key(p, 'Enter'); f.deliverAfterReopen = s.step === 'b4-unloading' && s.fl.delivered4 && n(s, '交付并卸货') === 1 && cr(p, s) === '6073 CR';
      check(`deliveryReopen:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    { const p = await open(r); let s = await jump(p, 'BR-004 到启明港'); const f = {}; await p.evaluate(() => __failOnce());
      s = await hold(p); f.failed = s.step === 'b4-save-failed' && n(s, '交付并卸货') === 0; s = await key(p, 'Enter');
      f.retry = s.step === 'b4-unloading' && s.fl.delivered4 && n(s, '重试交付') === 1 && cr(p, s) === '6073 CR';
      check(`deliveryFailed:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close();
      const q = await open(r, '&step=b4-save-failed'); const t = await dbl(q, 'act:deliver'); check(`deliveryRetryDouble:${r}`, t.step === 'b4-unloading' && n(t, '重试交付') === 1, t); await q.close(); }
    // ---- 启明港 F2 path
    { const p = await open(r); let s = await jump(p, '启明港交付'); const f = {}; s = await key(p, 'Enter'); s = await nxt(p); s = await nxt(p); s = await nxt(p); f.unloaded = s.step === 'hv-unloaded';
      s = await key(p, 'F2'); f.yard = s.step === 'hv-yard'; s = await click(p, 'nav:账本'); s = await click(p, 'hist'); f.hist = s.step === 'hv-history'; s = await click(p, 'nav:委托'); f.card = s.step === 'hv-settled';
      f.settledOriginal = s.img.includes('player/hv-settled-'); s = await key(p, 'Enter'); f.orders = s.step === 'hv-orders'; check(`f2path:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    // ---- chapter buttons (chrome) reset the session at their start
    { const p = await open(r, '', false); const f = {};
      for (const [label, id] of D.chapters) { await p.locator('#gc button', { hasText: label }).click(); await loaded(p); const s = await S(p);
        const pressed = await p.$$eval('#gc button[aria-pressed=true]', bs => bs.map(b => b.textContent)); f[label] = s.step === id && s.ops === 0 && JSON.stringify(pressed) === JSON.stringify([label]); }
      check(`chapters:${r}`, Object.values(f).every(Boolean), f); await p.close(); }
    { const f = {}; const one = async (step, a, want, line) => { const p = await open(r, `&step=${step}`); const s = await dbl(p, a); await p.close(); return s.step === want && n(s, line) === 1; };
      f.accept = await one('orders-a', 'act:accept', 'taken-a', '接取委托'); f.deliver = await one('hv-arrive', 'act:deliver', 'hv-unloading', '交付并卸货');
      f.buy = await one('hv-trade-buy', 'trade:confirm', 'tr-bought', '确认买入'); f.depart = await one('tr-helm', 'act:depart', 'departed-relay', '启航');
      f.sell = await one('sv-quote-all', 'trade:confirm', 's8-sold', '确认卖出'); f.accept2 = await one('rl-orders', 'act:accept', 'rl-taken', '接取委托');
      f.load2 = await one('rl-taken', 'act:load', 'rl-loading', '一键装货');
      f.deliver4 = await one('b4-arrive', 'act:deliver', 'b4-unloading', '交付并卸货');
      check(`doubleClick:${r}`, Object.values(f).every(Boolean), f); }
    { const p = await open(r, '&step=tr-route'); await p.keyboard.press('Tab'); const a = await p.evaluate(() => document.activeElement && document.activeElement.dataset.a);
      const q = await open(r, '&step=s8-done'); await q.keyboard.press('Tab'); const t = await q.evaluate(() => document.activeElement && document.activeElement.getAttribute('aria-label'));
      check(`keyboard:${r}`, !!a && t === '靠港 F2', { a, t }); await p.close(); await q.close(); }
    // ---- MAIN362 N362-01: digits are the F2 nav rows - the same entry as the button (card) or hot area (frame); held, once
    { const f = {}; let p = await open(r, '&step=b4-yard'); await p.keyboard.down('5'); await p.keyboard.down('5'); await p.keyboard.up('5'); await loaded(p); let s = await S(p);
      f.yard5 = s.step === 'b4-ledger' && n(s, '账本') + n(s, '账本 5') === 1; s = await key(p, '7'); f.ledger7 = s.step === 'b4-yard'; await p.close();
      p = await open(r, '&step=hv-yard'); s = await key(p, '5'); f.frame5 = s.step === 'hv-ledger'; s = await key(p, '7'); f.frame7 = s.step === 'hv-yard'; await p.close();
      p = await open(r, '&step=b4-done'); s = await key(p, '5'); f.noNavOnWork = s.step === 'b4-done'; await p.close();
      check(`digits:${r}`, Object.values(f).every(Boolean), f); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'ss-shots.json'), JSON.stringify(res, null, 1));
  console.log('SS_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
