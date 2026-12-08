// ART-UI-11 MAIN348 · 加工单受理 → 外港 → 领取 → 出售 (Claude): drives parts-flow-sample.html at 720p and 1080p.
//   every state: the card shows its frame; hot areas where the build put them, inside the card and apart;
//   flow: 受理 (no action) → 航程 → 外港 (no action) → 航程 → 可领 → held Enter collects once → 已领取 → 出售 → 取消报价 = keep card → Esc →
//   Enter = 确认卖出 → 已成交; Tab reaches the hot areas.
// Usage: node pf_shots.js <playwright-core dir> <edge exe> <parts-flow-sample.html> <out dir> <parts-flow-states.json>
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
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 700) : '')); };
  const click = async (p, a) => { const b = await p.locator(`#card .hot[data-a="${a}"]`).boundingBox(); await p.mouse.click(b.x + b.width / 2, b.y + b.height / 2); await loaded(p); return S(p); };
  const key = async (p, k) => { await p.keyboard.press(k); await loaded(p); return S(p); };
  const next = async p => { await p.evaluate(() => __next()); await loaded(p); return S(p); };
  const shots = {};
  for (const r of [720, 1080]) { fs.mkdirSync(path.join(OUT, String(r)), { recursive: true }); const W = r === 1080 ? 1920 : 1280;
    for (const [id, st] of Object.entries(D.states)) {
      const p = await open(r, `&step=${id}`); const s = await S(p); const want = st.kind === 'text' ? null : D.img[st.img][String(r)];
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      const placed = st.kind === 'text' || (rects.length === Object.keys(st.on || {}).length + Object.keys(st.refuse || {}).length && rects.every(([a, x0, y0, x1, y1]) => { const b = D.hot[String(r)][st.img][a]; return b && b[0] === x0 && b[1] === y0 && b[2] === x1 && b[3] === y1; }));
      const inside = rects.every(([, x0, y0, x1, y1]) => x0 >= 0 && y0 >= 0 && x1 <= W && y1 <= r); const apart = rects.every((a, i) => rects.every((b, j) => j <= i || !overlap(a, b)));
      check(`state:${r}:${id}`, s.img === want && placed && inside && apart, { img: s.img, want, rects: rects.length });
      const file = path.join(OUT, String(r), id + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${id}`] = { img: want, file: `${r}/${id}.png` }; await p.close(); }
    { const p = await open(r); let s = await S(p); const f1 = s.step === 'accepted' && s.hots.length === 0;
      s = await key(p, 'Enter'); const f2 = s.step === 'accepted' && s.ops === 0;
      s = await next(p); const f3 = s.step === 'leg1'; s = await next(p); const f4 = s.step === 'away' && s.hots.length === 0;
      s = await next(p); s = await next(p); const f5 = s.step === 'ready' && s.hots.includes('领取成品');
      await p.keyboard.down('Enter'); for (let i = 0; i < 8; i++) { await p.keyboard.down('Enter'); await p.waitForTimeout(20); } await p.keyboard.up('Enter'); await loaded(p);
      s = await S(p); const f6 = s.step === 'collected' && s.ops === 1;
      s = await next(p); const f7 = s.step === 'sell' && s.img.includes('pf-sell');
      s = await click(p, 'disc:收起比较港口 · 4 U'); const f8 = s.step === 'sell' && s.log[0].includes('表已展开');
      s = await click(p, '取消报价'); const f9 = s.step === 'keep'; s = await key(p, 'Escape'); const f10 = s.step === 'sell';
      s = await key(p, 'Enter'); const f11 = s.step === 'sold' && s.ops === 3;
      check(`flow:${r}`, f1 && f2 && f3 && f4 && f5 && f6 && f7 && f8 && f9 && f10 && f11, { f1, f2, f3, f4, f5, f6, f7, f8, f9, f10, f11, s });
      // E349-01 (MAIN349 receipt): after 成交, Esc shows the trade page as the hold now is (0 U, no 确认卖出); Enter or a held Enter adds nothing
      s = await key(p, 'Escape'); const g1 = s.step === 'sell-done' && s.hots.length === 0 && s.sold;
      await p.keyboard.press('Enter'); await p.keyboard.down('Enter'); for (let i = 0; i < 6; i++) { await p.keyboard.down('Enter'); await p.waitForTimeout(20); } await p.keyboard.up('Enter'); await loaded(p);
      s = await S(p); const g2 = s.step === 'sell-done' && s.ops === 3 && s.log.filter(l => l === '确认卖出 4 U').length === 1;
      check(`E349-01:sell:${r}`, g1 && g2, { g1, g2, s }); await p.close(); }
    { const p = await open(r, '&step=ready'); let s = await key(p, 'Enter'); const h1 = s.step === 'collected' && s.ops === 1;
      s = await key(p, 'Escape'); const h2 = s.step === 'factory-done' && s.hots.length === 0;
      await p.keyboard.press('Enter'); await p.keyboard.down('Enter'); for (let i = 0; i < 6; i++) { await p.keyboard.down('Enter'); await p.waitForTimeout(20); } await p.keyboard.up('Enter'); await loaded(p);
      s = await S(p); const h3 = s.step === 'factory-done' && s.ops === 1 && s.log.filter(l => l === '领取成品').length === 1;
      s = await next(p); const h4 = s.step === 'sell' && s.hots.includes('确认卖出 4 U');
      check(`E349-01:collect:${r}`, h1 && h2 && h3 && h4, { h1, h2, h3, h4, s }); await p.close(); }
    { const p = await open(r, '&step=sell'); let s = await click(p, '取消报价'); const k1 = s.step === 'keep' && s.ops === 1;
      s = await key(p, 'Escape'); const k2 = s.step === 'sell' && s.hots.includes('确认卖出 4 U') && !s.sold;
      s = await key(p, 'Enter'); const k3 = s.step === 'sold' && s.ops === 2;
      check(`E349-01:cancelStillWorks:${r}`, k1 && k2 && k3, { k1, k2, k3, s }); await p.close(); }
    { const p = await open(r, '&step=sell'); await p.keyboard.press('Tab'); const f = await p.evaluate(() => document.activeElement && document.activeElement.dataset.a);
      check(`tabReachesHot:${r}`, !!f, { f }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'pf-shots.json'), JSON.stringify(res, null, 1));
  console.log('PF_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
