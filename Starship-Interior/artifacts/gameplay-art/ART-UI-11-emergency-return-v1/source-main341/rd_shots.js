// ART-UI-11 MAIN341 · 带伤再出航 r1 (Claude): drives redepart-sample.html at 720p and 1080p.
//   every case x drawn row: card = frame, 4 hot areas where the build put them, all inside the card and apart (boundary evidence);
//   E341-01/02 by data: 柜 0 手 1 -> locker + 已领用, no 缺件 line; Ⅱ / candidate off -> damage row only;
//   mouse: case switch keeps or resets the row, an undrawn row is refused with a line; keys: Tab order, Enter accepts once (held too).
// Usage: node rd_shots.js <playwright-core dir> <edge exe> <redepart-sample.html> <out dir> <redepart-states.json>
const [PW, EDGE, HTML, OUT, JSONF] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const D = JSON.parse(fs.readFileSync(JSONF, 'utf8'));
const overlap = (a, b) => a[1] < b[3] && b[1] < a[3] && a[2] < b[4] && b[2] < a[4];
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, extra = '') {
    const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}&card=1${extra}`); await p.waitForFunction(() => window.__ready); await loaded(p); return p;
  }
  const loaded = p => p.waitForFunction(() => { const i = document.querySelector('#card img'); return i && i.complete && i.naturalWidth > 0; });
  const S = p => p.evaluate(() => __state());
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 600) : '')); };
  const click = async (p, a) => { const b = await p.locator(`#card .hot[data-a="${a}"]`).boundingBox(); await p.mouse.click(b.x + b.width / 2, b.y + b.height / 2); await loaded(p); return S(p); };
  const shots = {};
  for (const r of [720, 1080]) { fs.mkdirSync(path.join(OUT, String(r)), { recursive: true }); const W = r === 1080 ? 1920 : 1280;
    for (const [cs, c] of Object.entries(D.cases)) for (const [sel, f] of Object.entries(c.frames)) {
      const p = await open(r, `&case=${cs}&sel=${sel}`); const s = await S(p);
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      const placed = rects.length === 4 && rects.every(([a, x0, y0, x1, y1]) => { const b = D.hot[String(r)][f][a]; return b && b[0] === x0 && b[1] === y0 && b[2] === x1 && b[3] === y1; });
      const inside = rects.every(([, x0, y0, x1, y1]) => x0 >= 0 && y0 >= 0 && x1 <= W && y1 <= r);
      const apart = rects.every((a, i) => rects.every((b, j) => j <= i || !overlap(a, b)));
      const box = await p.locator('#card').boundingBox();
      check(`state:${r}:${cs}:${sel}`, s.img === D.paths[f][String(r)] && placed && inside && apart && Math.round(box.width) === W && Math.round(box.height) === r, { img: s.img, placed, inside, apart });
      const file = path.join(OUT, String(r), f + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${f}`] = { img: s.img, file: `${r}/${f}.png` }; await p.close(); }
    check(`e341:${r}`, D.frames['rd-hand'].hitLines && D.frames['rd-hand'].hand && !D.frames['rd-hand'].hint && D.frames['rd-tier2'].extraLines && !D.frames['rd-tier2'].hitLines &&
      D.frames['rd-candidate-off'].extraLines && !D.frames['rd-candidate-off'].hitLines && D.frames['rd-damaged'].hint && !D.frames['rd-repaired'].extraLines);
    { const p = await open(r); let s = await click(p, 'pick-low'); const a1 = s.frame === 'rd-damaged-low';
      await p.evaluate(() => __case('hand')); await loaded(p); s = await S(p); const a2 = s.frame === 'rd-hand' && s.sel === 'food';
      s = await click(p, 'pick-low'); const a3 = s.frame === 'rd-hand' && s.log[0].startsWith('本例只画了');
      await p.evaluate(() => __case('tier2')); await loaded(p); s = await S(p); const a4 = s.frame === 'rd-tier2' && s.sel === 'relief';
      await p.evaluate(() => __case('candoff')); await loaded(p); s = await S(p); const a5 = s.frame === 'rd-candidate-off';
      s = await click(p, 'accept'); s = await click(p, 'accept'); const a6 = s.accepted === '青禾至石脊食品直运' && s.log[0].includes('不再重复');
      check(`casesByMouse:${r}`, a1 && a2 && a3 && a4 && a5 && a6, { a1, a2, a3, a4, a5, a6 }); await p.close(); }
    { const p = await open(r, '&case=hand'); const order = [];
      for (let i = 0; i < 4; i++) { await p.keyboard.press('Tab'); order.push((await S(p)).focus); }
      await p.evaluate(() => document.activeElement.blur()); await p.keyboard.down('Enter'); for (let i = 0; i < 10; i++) { await p.keyboard.down('Enter'); await p.waitForTimeout(20); }
      await p.keyboard.up('Enter'); const s = await S(p);
      check(`casesByKeys:${r}`, order.join() === 'pick-food,pick-low,pick-relief,accept' && s.accepted === '青禾至石脊食品直运' && s.log.filter(l => l.startsWith('接取委托')).length === 1, { order, log: s.log }); await p.close(); }
    { const all = Object.values(D.paths).flatMap(v => Object.values(v)); check(`framePaths:${r}`, all.every(x => fs.existsSync(path.join(path.dirname(HTML), x)))); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'rd-shots.json'), JSON.stringify(res, null, 1));
  console.log('RD_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
