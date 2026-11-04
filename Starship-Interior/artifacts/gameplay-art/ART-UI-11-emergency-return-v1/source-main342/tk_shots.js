// ART-UI-11 MAIN342 · 派轮机员抢修 → 隔离后接手 (Claude): drives takeover-sample.html at 720p and 1080p.
//   every state: the card shows its frame / screen / reference; hot areas where the build put them, inside the card and apart;
//   A take over after isolation: 5 operations, the kit reserved at authorisation, consumed once when the bypass completes;
//   B the completion save fails, 重试保存: consumed once; C fails, quit and reload: back at 正在接通旁路 with the same reserved kit, consumed once;
//   D no takeover: the engineer finishes, 2 operations, consumed once; held Enter acts once; Tab order on the first frame.
// Usage: node tk_shots.js <playwright-core dir> <edge exe> <takeover-sample.html> <out dir> <takeover-states.json>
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
      const p = await open(r, `&step=${id}`); const s = await S(p);
      const want = st.kind === 'text' ? null : st.kind === 'dev' ? D.dev[st.key] : st.kind === 'ref' ? D.refs[st.ref][String(r)] : D.paths[st.frame][String(r)];
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      let placed = true;
      if (st.kind === 'f3') placed = rects.length === Object.keys(st.on).length && rects.every(([a, x0, y0, x1, y1]) => { const b = D.hot[String(r)][st.frame][a]; return b && b[0] === x0 && b[1] === y0 && b[2] === x1 && b[3] === y1; });
      if (st.kind === 'dev') placed = rects.length === (st.on1 ? 1 : 0) && rects.every(([, x0, y0, x1, y1]) => { const b = D.devAct[st.key], ox = (W - 1024) / 2, oy = (r - 512) / 2; return x0 === ox + b[0] && y0 === oy + b[1] && x1 === ox + b[2] && y1 === oy + b[3]; });
      const inside = rects.every(([, x0, y0, x1, y1]) => x0 >= 0 && y0 >= 0 && x1 <= W && y1 <= r); const apart = rects.every((a, i) => rects.every((b, j) => j <= i || !overlap(a, b)));
      check(`state:${r}:${id}`, s.img === want && placed && inside && apart, { img: s.img, want, placed, rects });
      const file = path.join(OUT, String(r), id + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${id}`] = { img: want, kind: st.kind, file: `${r}/${id}.png` }; await p.close(); }
    // A · take over after isolation, by mouse and keys
    { const p = await open(r); let s = await click(p, 'dispatch'); const a1 = s.step === 'ref-arrive' && s.inv.reserved === false;
      s = await next(p); const a2 = s.step === 'tk-auth'; s = await click(p, 'authorize');
      const a3 = s.step === 'ref-isolate' && s.inv.reserved && s.inv.cabinet === 1 && s.inv.installed === 0 && s.actor === 'engineer' && s.saved === 'reserve';
      s = await next(p); const a4 = s.step === 'tk-robot'; s = await key(p, 'Enter'); const a5 = s.step === 'tk-robot' && s.ops === 2;    // no primary while the robot works
      s = await click(p, 'takeover'); const a6 = s.step === 'dv-takeover'; s = await key(p, '1'); const a7 = s.step === 'ref-stowed' && s.actor === 'player' && s.saved === 'takeover' && s.inv.reserved;
      s = await next(p); s = await key(p, '1'); const a8 = s.step === 'dv-bypass' && s.inv.installed === 0;
      s = await next(p); const a9 = s.step === 'dv-done' && s.inv.installed === 1 && s.inv.cabinet === 0 && !s.inv.reserved && s.ledger.length === 1 && s.ops === 5;
      s = await key(p, 'Escape'); const a10 = s.step === 'ref-patched' && s.ledger.length === 1;
      check(`pathTakeover:${r}`, a1 && a2 && a3 && a4 && a5 && a6 && a7 && a8 && a9 && a10, { a1, a2, a3, a4, a5, a6, a7, a8, a9, a10, s }); await p.close(); }
    // B · the completion save fails once, 重试保存 at the console
    { const p = await open(r); for (const a of ['dispatch']) await click(p, a); await next(p); await click(p, 'authorize'); await next(p); await click(p, 'takeover'); await key(p, '1'); await next(p);
      await p.evaluate(() => __fail()); let s = await key(p, '1'); s = await next(p); const b1 = s.step === 'dv-savefail' && s.inv.installed === 0 && s.inv.reserved && s.ledger.length === 0;
      s = await key(p, '1'); const b2 = s.step === 'dv-done' && s.inv.installed === 1 && s.ledger.length === 1 && s.ops === 6;
      check(`pathSaveFailRetry:${r}`, b1 && b2, { b1, b2, s }); await p.close(); }
    // C · the save fails, quit and reload: the same reserved kit, the job is yours, continue at 正在接通旁路
    { const p = await open(r); await click(p, 'dispatch'); await next(p); await click(p, 'authorize'); await next(p); await click(p, 'takeover'); await key(p, '1'); await next(p);
      await p.evaluate(() => __fail()); await key(p, '1'); let s = await next(p); const c0 = s.step === 'dv-savefail';
      await p.evaluate(() => __reload()); await loaded(p); s = await S(p); const c1 = s.step === 'tk-reload' && s.inv.reserved && s.inv.cabinet === 1 && s.inv.installed === 0 && s.actor === 'player' && s.saved === 'bypass';
      s = await key(p, 'Enter'); const c2 = s.step === 'dv-bypass'; s = await next(p); const c3 = s.step === 'dv-done' && s.inv.installed === 1 && s.ledger.length === 1;
      check(`pathSaveFailReload:${r}`, c0 && c1 && c2 && c3, { c0, c1, c2, c3, s }); await p.close(); }
    // D · no takeover: the engineer finishes; 2 operations
    { const p = await open(r); await click(p, 'dispatch'); await next(p); await click(p, 'authorize'); await next(p); let s = await next(p); s = await next(p);
      const d1 = s.step === 'ref-patched' && s.inv.installed === 1 && s.ledger.length === 1 && s.ops === 2;
      check(`pathEngineerFinishes:${r}`, d1, { s }); await p.close(); }
    // E · keys: held Enter dispatches once; Tab order on the first frame; Esc back from the self card
    { const p = await open(r); const order = []; for (let i = 0; i < 2; i++) { await p.keyboard.press('Tab'); order.push((await S(p)).focus); }
      await p.evaluate(() => document.activeElement.blur()); await p.keyboard.down('Enter'); for (let i = 0; i < 8; i++) { await p.keyboard.down('Enter'); await p.waitForTimeout(20); } await p.keyboard.up('Enter');
      let s = await S(p); const e1 = s.step === 'ref-arrive' && s.ops === 1;
      const q = await open(r); let t = await click(q, 'self'); const e2 = t.step === 'card-self'; t = await key(q, 'Escape'); const e3 = t.step === 'tk-choose';
      check(`keys:${r}`, order.join() === 'dispatch,self' && e1 && e2 && e3, { order, e1, e2, e3 }); await p.close(); await q.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'tk-shots.json'), JSON.stringify(res, null, 1));
  console.log('TK_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
