// ART-UI-11 MAIN341 · F3 推进舱抢修 (Claude): drives f3repair-sample.html at 720p and 1080p.
//   every state: card = its frame / reference / text card; hot areas where the build put them, inside the card and apart;
//   paths and operation counts against the installed drill: trim 1 + dispatch 1 + authorise 1 (the bypass is the next drill step);
//   dispatch 1 + authorise 1 without trim; take 1; 查看备件柜 counts nothing and Esc returns; no kit: dispatch refused with the reason,
//   trim is the primary; Enter = primary on the press edge only; Tab order over the four buttons.
// Usage: node f3_shots.js <playwright-core dir> <edge exe> <f3repair-sample.html> <out dir> <f3repair-states.json>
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
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 600) : '')); };
  const click = async (p, a) => { const b = await p.locator(`#card .hot[data-a="${a}"]`).boundingBox(); await p.mouse.click(b.x + b.width / 2, b.y + b.height / 2); await loaded(p); return S(p); };
  const key = async (p, k) => { await p.keyboard.press(k); await loaded(p); return S(p); };
  const shots = {};
  for (const r of [720, 1080]) { fs.mkdirSync(path.join(OUT, String(r)), { recursive: true }); const W = r === 1080 ? 1920 : 1280;
    for (const [id, st] of Object.entries(D.states)) {
      const p = await open(r, `&step=${id}`); const s = await S(p);
      const want = st.text ? null : st.ref ? st.ref[String(r)] : D.paths[st.frame][String(r)];
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      const placed = rects.length === st.hot.length && rects.every(([a, x0, y0, x1, y1]) => { const b = D.hot[String(r)][st.frame][a]; return b && b[0] === x0 && b[1] === y0 && b[2] === x1 && b[3] === y1; });
      const inside = rects.every(([, x0, y0, x1, y1]) => x0 >= 0 && y0 >= 0 && x1 <= W && y1 <= r); const apart = rects.every((a, i) => rects.every((b, j) => j <= i || !overlap(a, b)));
      check(`state:${r}:${id}`, s.img === want && placed && inside && apart, { img: s.img, want, placed });
      const file = path.join(OUT, String(r), id + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${id}`] = { img: want, file: `${r}/${id}.png` }; await p.close(); }
    // A · by mouse: trim, dispatch, authorise -> bypass reference -> limited; 3 operations, one kit
    { const p = await open(r); let s = await click(p, 'trim'); const a1 = s.step === 'f3-trim';
      s = await click(p, 'locker'); const a2 = s.step === 'ref-locker-one' && s.ops === 1; s = await key(p, 'Escape'); const a3 = s.step === 'f3-trim' && s.ops === 1;
      s = await click(p, 'dispatch'); const a4 = s.step === 'f3-auth'; s = await click(p, 'authorize'); const a5 = s.step === 'ref-bypass' && s.ops === 3 && s.kitUsed === 1;
      await p.evaluate(() => document.getElementById('bNext').click()); await loaded(p); s = await S(p); const a6 = s.step === 'ref-limited' && s.ops === 3;
      check(`pathTrimDispatchAuthorise:${r}`, a1 && a2 && a3 && a4 && a5 && a6, { a1, a2, a3, a4, a5, a6, s }); await p.close(); }
    // B · by keys: Enter = primary (dispatch), Enter = primary (authorise); held Enter acts once per press
    { const p = await open(r); await p.keyboard.down('Enter'); for (let i = 0; i < 8; i++) { await p.keyboard.down('Enter'); await p.waitForTimeout(20); } await p.keyboard.up('Enter');
      let s = await S(p); const b1 = s.step === 'f3-auth-untrim' && s.ops === 1; s = await key(p, 'Enter'); const b2 = s.step === 'ref-bypass' && s.ops === 2 && s.kitUsed === 1;
      check(`pathByKeys:${r}`, b1 && b2, { b1, b2, s }); await p.close(); }
    // C · take the console (1 operation), Esc back; Tab order on the hit frame
    { const p = await open(r); const order = []; for (let i = 0; i < 4; i++) { await p.keyboard.press('Tab'); order.push((await S(p)).focus); }
      let s = await click(p, 'take'); const c1 = s.step === 'card-take' && s.ops === 1; s = await key(p, 'Escape'); const c2 = s.step === 'f3-hit';
      check(`pathTake:${r}`, order.join() === 'dispatch,trim,take,locker' && c1 && c2, { order, c1, c2 }); await p.close(); }
    // D · no kit: dispatch refused with the reason, Enter trims, the empty locker reference
    { const p = await open(r, '&step=f3-nokit'); let s = await click(p, 'dispatch'); const d1 = s.step === 'f3-nokit' && s.ops === 0 && s.log[0].includes('柜内和手中都没有抢修包');
      const focusedEnter = await (async () => { await p.keyboard.press('Enter'); return (await S(p)).step === 'f3-nokit'; })();   // a focused (refused) button keeps Enter
      await p.evaluate(() => document.activeElement.blur()); s = await key(p, 'Enter'); const d2 = focusedEnter && s.step === 'f3-nokit-trim' && s.ops === 1; s = await click(p, 'locker'); const d3 = s.step === 'ref-locker-empty';
      s = await key(p, 'Escape'); const d4 = s.step === 'f3-nokit-trim' && s.kitUsed === 0;
      check(`pathNoKit:${r}`, d1 && d2 && d3 && d4, { d1, d2, d3, d4 }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'f3-shots.json'), JSON.stringify(res, null, 1));
  console.log('F3_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
