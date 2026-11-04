// ART-UI-11 MAIN343 · 缺件返港 → 港口补给 → 再出航 (Claude): drives return-supply-sample.html at 720p and 1080p.
//   every state: the card shows its capture / new frame; hot areas inside the card and apart;
//   A return for a kit: 返回航行台, 选启明港, C, arrive, (yard preview: 查看报价, 改用自备件, 取消 - no money moves), F3 → 查看港口补给 → 购买 (−91 CR once),
//     离座检修 → patch (kit consumed once) → F2 → 续运: navigation back to the signed 石脊矿港, delivery never changes;
//   B keep the delivery port: C on the default row goes to 石脊矿港 with no kit and no charge; C held fires once;
//   C keys: held Enter on the supply page buys once; 确认彻修 is refused with its reason; Esc cancels the quote.
// Usage: node rt_shots.js <playwright-core dir> <edge exe> <return-supply-sample.html> <out dir> <return-supply-states.json>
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
      const placed = st.kind === 'text' || (rects.length === Object.keys(st.on || {}).length && rects.every(([a, x0, y0, x1, y1]) => { const b = D.hot[String(r)][st.img][a]; return b && b[0] === x0 && b[1] === y0 && b[2] === x1 && b[3] === y1; }));
      const inside = rects.every(([, x0, y0, x1, y1]) => x0 >= 0 && y0 >= 0 && x1 <= W && y1 <= r); const apart = rects.every((a, i) => rects.every((b, j) => j <= i || !overlap(a, b)));
      check(`state:${r}:${id}`, s.img === want && placed && inside && apart, { img: s.img, want, placed, rects });
      const file = path.join(OUT, String(r), id + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${id}`] = { img: want, file: `${r}/${id}.png` }; await p.close(); }
    // A · return for a kit, with the yard preview on the way
    { const p = await open(r); let s = await click(p, 'helm'); const a1 = s.step === 'rt-choice' && s.nav === 'mine_surface';
      s = await click(p, 'haven'); const a2 = s.step === 'rt-choice-haven'; s = await key(p, 'c'); const a3 = s.step === 'return-resumed' && s.nav === 'haven';
      s = await next(p); const a4 = s.step === 'yard-inspect'; s = await key(p, 'Enter'); const a5 = s.step === 'yard-quote';
      s = await click(p, 'yardConfirm'); const a6 = s.step === 'yard-quote' && s.log[0].includes('待定') && s.credits === 1010;
      s = await click(p, 'own'); s = await key(p, 'Escape'); const a7 = s.step === 'yard-inspect' && s.credits === 1010 && s.cabinet === 0;
      s = await click(p, 'f3'); const a8 = s.step === 'rt-f3-nokit'; s = await key(p, 'Enter'); const a9 = s.step === 'rt-supply';
      s = await click(p, 'buy'); const a10 = s.step === 'drive-equipped' && s.credits === 919 && s.cabinet === 1 && s.ledger.length === 1 && s.ledger[0].delta === -91 && s.log[0] === '抢修包入柜 · −91 CR';
      s = await key(p, 'Enter'); const a11 = s.step === 'card-patch'; s = await next(p); const a12 = s.step === 'drive-patched' && s.cabinet === 0 && s.installed === 1 && s.credits === 919;
      s = await click(p, 'f2'); s = await key(p, 'Enter'); const a13 = s.step === 'card-depart' && s.nav === 'mine_surface' && s.credits === 919 && s.ledger.length === 1;
      const a14 = s.ops === 13;     // 返回航行台, 启明港, C, 查看报价, 改用自备件, F3, 查看港口补给, 购买, 离座检修, 2 at the console, F2, 续运 (refused click and Esc not counted)
      check(`pathReturnForKit:${r}`, a1 && a2 && a3 && a4 && a5 && a6 && a7 && a8 && a9 && a10 && a11 && a12 && a13 && a14, { a1, a2, a3, a4, a5, a6, a7, a8, a9, a10, a11, a12, a13, a14, s }); await p.close(); }
    // B · keep the signed port: C on the default row; held C acts once
    { const p = await open(r); await click(p, 'helm'); await p.keyboard.down('c'); for (let i = 0; i < 6; i++) { await p.keyboard.down('c'); await p.waitForTimeout(20); } await p.keyboard.up('c'); await loaded(p);
      let s = await S(p); const b1 = s.step === 'card-deliver' && s.nav === 'mine_surface' && s.credits === 1010 && s.cabinet === 0 && s.ops === 2;
      s = await key(p, 'Escape'); const b2 = s.step === 'rt-choice';
      check(`pathKeepDelivery:${r}`, b1 && b2, { b1, b2, s }); await p.close(); }
    // D · the purchase does not save: the error line, nothing charged; the same button retries and charges once
    { const p = await open(r, '&step=rt-supply'); await p.evaluate(() => __fail()); let s = await click(p, 'buy');
      const d1 = s.step === 'rt-supply-fail' && s.credits === 1010 && s.cabinet === 0 && s.ledger.length === 0 && s.log[0].startsWith('保存失败');
      s = await key(p, 'Enter'); const d2 = s.step === 'drive-equipped' && s.credits === 919 && s.cabinet === 1 && s.ledger.length === 1 && s.ops === 2;
      check(`buySaveFailRetry:${r}`, d1 && d2, { d1, d2, s }); await p.close(); }
    // C · held Enter on the supply page buys once
    { const p = await open(r, '&step=rt-supply'); await p.keyboard.down('Enter'); for (let i = 0; i < 8; i++) { await p.keyboard.down('Enter'); await p.waitForTimeout(20); } await p.keyboard.up('Enter'); await loaded(p);
      const s = await S(p); check(`heldEnterBuysOnce:${r}`, s.credits === 919 && s.cabinet === 1 && s.ledger.length === 1, { s }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'rt-shots.json'), JSON.stringify(res, null, 1));
  console.log('RT_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
