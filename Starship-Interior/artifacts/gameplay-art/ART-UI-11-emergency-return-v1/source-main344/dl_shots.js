// ART-UI-11 MAIN344 · 石脊交付收尾 (Claude): drives delivery-sample.html at 720p and 1080p.
//   every state: the card shows its frame (new or the accepted staging-main339r1 one); hot areas inside the card;
//   A 带伤直接交付: 落坪 → 卸货中 → 卸完 → 账本 → 历史流水 (text card) → Esc; reconciliation = measured 0 / +1617 / 1617, no kit, no install;
//   B 经启明临修后交付: 落坪 → 卸货中 → 卸完 → 账本 → 展开 / 收起历史流水; reconciliation = 1010, kit −91, install 0, contract and final blank.
// Usage: node dl_shots.js <playwright-core dir> <edge exe> <delivery-sample.html> <out dir> <delivery-states.json>
const [PW, EDGE, HTML, OUT, JSONF] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const D = JSON.parse(fs.readFileSync(JSONF, 'utf8'));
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
  const next = async p => { await p.evaluate(() => __next()); await loaded(p); return S(p); };
  const shots = {};
  for (const r of [720, 1080]) { fs.mkdirSync(path.join(OUT, String(r)), { recursive: true }); const W = r === 1080 ? 1920 : 1280;
    for (const [id, st] of Object.entries(D.states)) {
      const p = await open(r, `&step=${id}`); const s = await S(p); const want = st.kind === 'text' ? null : D.img[st.img][String(r)];
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      const placed = st.kind === 'text' || (rects.length === Object.keys(st.on || {}).length && rects.every(([a, x0, y0, x1, y1]) => { const b = D.hot[String(r)][st.img][a]; return b && b[0] === x0 && b[1] === y0 && b[2] === x1 && b[3] === y1; }));
      const inside = rects.every(([, x0, y0, x1, y1]) => x0 >= 0 && y0 >= 0 && x1 <= W && y1 <= r);
      check(`state:${r}:${id}`, s.img === want && placed && inside, { img: s.img, want, rects });
      const file = path.join(OUT, String(r), id + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${id}`] = { img: want, file: `${r}/${id}.png` }; await p.close(); }
    { const p = await open(r); let s = await next(p); s = await next(p); s = await next(p); const a1 = s.step === 'a-ledger' && s.img.includes('rs-reload-ledger');
      s = await click(p, 'history'); const a2 = s.step === 'a-history'; await p.keyboard.press('Escape'); await loaded(p); s = await S(p); const a3 = s.step === 'a-ledger';
      const R = s.recon; const a4 = R.opening === 0 && R.kit === 0 && R.freight === 1617 && R.final === 1617 && R.install === '无';
      check(`trackDirect:${r}`, a1 && a2 && a3 && a4, { a1, a2, a3, a4, s }); await p.close(); }
    { const p = await open(r); await p.evaluate(() => __track('b')); await loaded(p); let s = await next(p); const b1 = s.img.includes('dl-unload-start');
      s = await next(p); const b2 = s.img.includes('dl-unload-done'); s = await next(p); const b3 = s.step === 'b-ledger';
      s = await click(p, 'history'); const b4 = s.step === 'b-history'; s = await click(p, 'history'); const b5 = s.step === 'b-ledger';
      const R = s.recon; const b6 = R.opening === 1010 && R.kit === -91 && R.install.startsWith('0 CR') && R.freight === null && R.final === null;
      check(`trackPatched:${r}`, b1 && b2 && b3 && b4 && b5 && b6, { b1, b2, b3, b4, b5, b6, s }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'dl-shots.json'), JSON.stringify(res, null, 1));
  console.log('DL_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
