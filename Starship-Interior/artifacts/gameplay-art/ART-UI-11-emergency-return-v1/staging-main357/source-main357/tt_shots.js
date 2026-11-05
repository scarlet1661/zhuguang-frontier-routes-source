// ART-UI-11 MAIN357 · 启明港自营采购 → 装货 → 选择出售地 → 启航 (Claude): drives trade-trip.html at 720p and 1080p.
//   every state: frame (staging-main356r1 frames by path included) at the tier size, hot areas where the build put them, inside, apart;
//   text cards show their actions;
//   flow: 交易 -> Enter -> 报价 -> held Enter buys once -> 已成交 (买入 / 卖出 / Enter only explain 「装卸进行中，请等待搬运完成。」, the toast
//     clears) -> 展开比较港口 -> F1 -> C explains 「还要装 8 U。」 once (no stacking) -> 下一时刻 -> 启航 to 远望站 or 航线与船务 -> 麦穗站 -> held C
//     departs once; Enter / C after departing change nothing; Esc leaves the route card and the quote;
//   double clicks: 确认买入 buys once, 启航 departs once; keyboard: Tab reaches a hot area / a card action.
// Usage: node tt_shots.js <playwright-core dir> <edge exe> <html> <out dir> <states json>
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
  const LOAD = '装卸进行中，请等待搬运完成。';
  const shots = {};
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
    { const p = await open(r); let s = await S(p); const f = {}; f.start = s.step === 'hv-trade' && !s.fl.bought;
      s = await click(p, 'trade:sell'); f.sellRefused = s.step === 'hv-trade' && s.log[0].startsWith('卖出：持货 0 U');
      s = await key(p, 'Enter'); f.quote = s.step === 'hv-trade-buy'; s = await key(p, 'Escape'); f.esc = s.step === 'hv-trade';
      s = await key(p, 'Enter'); s = await hold(p); f.bought = s.step === 'tr-bought' && s.fl.bought && n(s, '确认买入') === 1 && s.img.includes('tr-bought-');
      s = await key(p, 'Enter'); f.enterExplains = s.step === 'tr-bought-why' && s.log[0] === '买入：' + LOAD;
      s = await click(p, 'trade:sell'); s = await click(p, 'trade:sell'); f.noStack = s.step === 'tr-bought-why' && n(s, '卖出：' + LOAD) === 1;
      s = await exp(p); f.clears = s.step === 'tr-bought';
      s = await click(p, 'qty:+'); f.qty = s.step === 'tr-bought' && s.log[0].startsWith('增加数量：装货中');
      s = await click(p, 'trade:disc'); f.compare = s.step === 'tr-compare' && s.img.includes('tr-compare-');
      s = await click(p, 'trade:disc'); f.collapse = s.step === 'tr-bought'; s = await click(p, 'trade:disc');
      s = await key(p, 'F1'); f.helmWait = s.step === 'tr-helm-wait';
      s = await key(p, 'c'); s = await key(p, 'c'); f.why = s.step === 'tr-helm-wait-why' && s.log[0] === '启航：还要装 8 U。' && n(s, '启航：还要装 8 U。') === 1;
      s = await click(p, 'services'); f.routeLocked = s.step === 'tr-helm-wait-why' && s.log[0].startsWith('航线与船务：装卸中不能改航线');
      s = await nxt(p); f.loaded = s.step === 'tr-helm' && s.img.includes('tr-helm-');
      s = await click(p, 'services'); f.route = s.step === 'tr-route' && JSON.stringify(s.acts) === JSON.stringify(['远望站', '麦穗站']);
      s = await key(p, 'Escape'); f.routeEsc = s.step === 'tr-helm'; s = await click(p, 'services');
      s = await cact(p, '麦穗站'); f.meadow = s.step === 'tr-helm-meadow' && s.img.includes('tr-helm-meadow-');
      s = await hold(p, 'c'); f.depart = s.step === 'tr-departed-meadow' && s.fl.departedMeadow && n(s, '启航') === 1;
      s = await key(p, 'c'); s = await key(p, 'Enter'); f.once = s.step === 'tr-departed-meadow' && n(s, '启航') === 1 && n(s, '确认买入') === 1;
      check(`trip:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    { const p = await open(r, '&step=tr-helm'); let s = await key(p, 'c'); const f = {}; f.relay = s.step === 'tr-departed-relay' && s.fl.departedRelay && n(s, '启航') === 1;
      s = await key(p, 'c'); f.once = n(s, '启航') === 1; check(`relay:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    { const f = {}; let p = await open(r, '&step=hv-trade-buy'); let s = await dbl(p, 'trade:confirm'); f.buy = s.step === 'tr-bought' && n(s, '确认买入') === 1; await p.close();
      p = await open(r, '&step=tr-helm'); s = await dbl(p, 'act:depart'); f.depart = s.step === 'tr-departed-relay' && n(s, '启航') === 1; await p.close();
      p = await open(r, '&step=tr-helm-wait'); s = await dbl(p, 'act:depart'); f.wait = s.step === 'tr-helm-wait-why' && n(s, '启航：还要装 8 U。') === 1; await p.close();
      check(`doubleClick:${r}`, Object.values(f).every(Boolean), f); }
    { const p = await open(r, '&step=tr-compare'); await p.keyboard.press('Tab'); const a = await p.evaluate(() => document.activeElement && document.activeElement.dataset.a);
      const q = await open(r, '&step=tr-route'); await q.keyboard.press('Tab'); const t = await q.evaluate(() => document.activeElement && document.activeElement.textContent);
      check(`keyboard:${r}`, !!a && t === '远望站', { a, t }); await p.close(); await q.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'tt-shots.json'), JSON.stringify(res, null, 1));
  console.log('TT_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
