// ART-UI-11 MAIN345 · 石脊结清与下一单 (Claude): drives settle-next-sample.html at 720p and 1080p.
//   every state: the card shows its frame; hot areas where the builds put them, inside the card and apart;
//   A 直达: 卸货中 → 退出 / 重进 → 账本 (本趟净赚 1617, 期末 2627) → 本趟流水 card → Esc → 委托 card;
//   B 补件: 卸货中 → 退出 / 重进 → 账本 (1526, 2536) → 展开 / 收起本趟流水 → 委托 → 查看新订单 → 边境补给 (default) → 医疗专送 → 矿料外运 →
//     a refused row gives its reason → 接取委托 → 已接单 → 一键装货; held Enter accepts once; Tab reaches the rows and the action.
// Usage: node nx_shots.js <playwright-core dir> <edge exe> <settle-next-sample.html> <out dir> <settle-next-states.json>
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
    { const p = await open(r); let s = await next(p); s = await next(p); const a1 = s.step === 'a-ledger' && s.recon.net === 1617 && s.recon.closing === 2627 && s.recon.opening === 1010;
      s = await click(p, 'flow'); const a2 = s.step === 'a-flow'; s = await key(p, 'Escape'); s = await click(p, 'nav-orders'); const a3 = s.step === 'a-settled';
      check(`routeDirect:${r}`, a1 && a2 && a3, { a1, a2, a3, s }); await p.close(); }
    { const p = await open(r); await p.evaluate(() => __route('b')); await loaded(p); let s = await next(p); s = await next(p);
      const b1 = s.step === 'b-ledger' && s.recon.net === 1526 && s.recon.closing === 2536 && s.recon.kit === -91 && s.recon.freight === 1617;
      s = await click(p, 'flow'); const b2 = s.step === 'b-ledger-open'; s = await click(p, 'flow'); const b3 = s.step === 'b-ledger';
      s = await click(p, 'nav-orders'); s = await next(p); const b4 = s.step === 'b-relief' && s.img.includes('nx-relief');
      s = await click(p, 'row:medical'); const b5 = s.step === 'b-medical'; s = await click(p, 'row:mine_ore'); const b6 = s.step === 'b-ore';
      s = await click(p, 'row:precision'); const b7 = s.step === 'b-ore' && s.log[0].includes('请到启明港接取');
      s = await click(p, 'row:mine_food'); const b8 = s.step === 'b-ore' && s.log[0].includes('请到青禾地表港接取');
      await p.keyboard.down('Enter'); for (let i = 0; i < 8; i++) { await p.keyboard.down('Enter'); await p.waitForTimeout(20); } await p.keyboard.up('Enter'); await loaded(p);
      s = await S(p); const b9 = s.step === 'b-accepted' && s.accepted === '石脊矿料外运' && !s.loading;
      s = await click(p, 'row:relief'); const b10 = s.step === 'b-accepted' && s.log[0].includes('请先完成当前委托');
      s = await key(p, 'Enter'); const b11 = s.step === 'card-load' && s.loading;
      check(`routePatchedNextOrder:${r}`, b1 && b2 && b3 && b4 && b5 && b6 && b7 && b8 && b9 && b10 && b11, { b1, b2, b3, b4, b5, b6, b7, b8, b9, b10, b11, s }); await p.close(); }
    { const p = await open(r, '&step=b-relief'); let s = await click(p, 'accept'); const c1 = s.step === 'card-accept-other' && s.accepted === '边境补给';
      s = await key(p, 'Escape'); const c2 = s.step === 'b-relief';
      check(`acceptOther:${r}`, c1 && c2, { c1, c2, s }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'nx-shots.json'), JSON.stringify(res, null, 1));
  console.log('NX_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
