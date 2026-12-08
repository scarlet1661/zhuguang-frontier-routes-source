// ART-UI-11 MAIN357 r1 · 远望站出售自营配件 (Claude): drives sale-trip.html at 720p and 1080p.
//   every state: frame at the tier size, hot areas where the build put them, inside, apart;
//   part: 交易 -> Enter -> quote 8 U -> - -> quote 4 U -> + back to 8 U -> - -> held Enter sells 4 U once -> receipt (4 U left) -> 卖出 ->
//     quote the rest -> held Enter sells once -> sold out -> 账本 5 -> ledger; Enter / back to 交易 never sells again;
//   all at once: quote 8 U -> Enter sells once -> sold out -> 账本 -> ledger (one sale row);
//   Esc on a quote goes back to the page; double clicks on 确认卖出 sell once; keyboard: Tab reaches a hot area.
// Usage: node sv_shots.js <playwright-core dir> <edge exe> <html> <out dir> <states json>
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
  const n = (s, line) => s.log.filter(l => l === line).length;
  const shots = {};
  for (const r of [720, 1080]) { fs.mkdirSync(path.join(OUT, String(r)), { recursive: true }); const W = r === 1080 ? 1920 : 1280;
    for (const [id, st] of Object.entries(D.states)) {
      const p = await open(r, `&step=${id}`); const s = await S(p); const want = D.img[st.img][String(r)];
      const nat = await p.evaluate(() => { const i = document.querySelector('#card img'); return i ? [i.naturalWidth, i.naturalHeight] : null; });
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      const nk = Object.keys(st.on || {}).length + Object.keys(st.refuse || {}).length + Object.keys(st.why || {}).length;
      const placed = rects.length === nk && rects.every(([a, x0, y0, x1, y1]) => { const b = D.hot[String(r)][st.img][a]; return b && b[0] === x0 && b[1] === y0 && b[2] === x1 && b[3] === y1; });
      const inside = rects.every(([, x0, y0, x1, y1]) => x0 >= 0 && y0 >= 0 && x1 <= W && y1 <= r); const apart = rects.every((a, i) => rects.every((b, j) => j <= i || !overlap(a, b)));
      const sized = nat && nat[0] === W && nat[1] === r;
      check(`state:${r}:${id}`, s.step === id && s.img === want && placed && inside && apart && sized, { step: s.step, img: s.img, want, rects: rects.length, nk, nat, overlap: !apart });
      const file = path.join(OUT, String(r), id + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${id}`] = { img: want, file: `${r}/${id}.png` }; await p.close(); }
    { const p = await open(r); let s = await S(p); const f = {}; f.start = s.step === 'sv-arrive';
      s = await click(p, 'trade:buy'); f.buyRefused = s.step === 'sv-arrive' && s.log[0].startsWith('买入：');
      s = await key(p, 'Enter'); f.quoteAll = s.step === 'sv-quote-all'; s = await key(p, 'Escape'); f.esc = s.step === 'sv-arrive';
      s = await click(p, 'trade:sell'); s = await click(p, 'qty:-'); f.part = s.step === 'sv-quote-part'; s = await click(p, 'qty:+'); f.backToAll = s.step === 'sv-quote-all';
      s = await click(p, 'qty:-'); s = await hold(p); f.soldPart = s.step === 'sv-sold-part' && n(s, '确认卖出') === 1 && s.fl.soldPart;
      s = await key(p, 'Enter'); f.rest = s.step === 'sv-quote-rest'; s = await hold(p); f.soldAll = s.step === 'sv-sold-all' && n(s, '确认卖出') === 2 && s.fl.soldAll;
      s = await key(p, 'Enter'); f.noBuy = s.step === 'sv-sold-all' && n(s, '确认卖出') === 2;
      s = await click(p, 'nav:账本'); f.ledger = s.step === 'sv-ledger' && s.img.includes('sv-ledger-'); s = await click(p, 'ledger:profit'); f.profitNote = s.log[0].startsWith('售货损益：');
      s = await click(p, 'nav:交易'); f.back = s.step === 'sv-sold-all'; s = await key(p, 'Enter'); f.once = n(s, '确认卖出') === 2;
      check(`part:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    { const p = await open(r); let s = await key(p, 'Enter'); const f = {}; s = await hold(p); f.sold = s.step === 'sv-sold-all8' && n(s, '确认卖出') === 1;
      s = await click(p, 'nav:账本'); f.ledger = s.step === 'sv-ledger8'; s = await click(p, 'nav:交易'); s = await key(p, 'Enter'); f.once = s.step === 'sv-sold-all8' && n(s, '确认卖出') === 1;
      check(`all:${r}`, Object.values(f).every(Boolean), { f, s }); await p.close(); }
    { const f = {}; let p = await open(r, '&step=sv-quote-all'); let s = await dbl(p, 'trade:confirm'); f.all = s.step === 'sv-sold-all8' && n(s, '确认卖出') === 1; await p.close();
      p = await open(r, '&step=sv-quote-part'); s = await dbl(p, 'trade:confirm'); f.part = s.step === 'sv-sold-part' && n(s, '确认卖出') === 1; await p.close();
      p = await open(r, '&step=sv-quote-rest'); s = await dbl(p, 'trade:confirm'); f.rest = s.step === 'sv-sold-all' && n(s, '确认卖出') === 1; await p.close();
      check(`doubleClick:${r}`, Object.values(f).every(Boolean), f); }
    { const p = await open(r, '&step=sv-quote-part'); await p.keyboard.press('Tab'); const a = await p.evaluate(() => document.activeElement && document.activeElement.dataset.a);
      check(`keyboard:${r}`, !!a, { a }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'sv-shots.json'), JSON.stringify(res, null, 1));
  console.log('SV_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
