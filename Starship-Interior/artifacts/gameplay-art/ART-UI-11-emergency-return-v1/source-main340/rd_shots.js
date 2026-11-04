// ART-UI-11 MAIN340 · 带伤再出航 (Claude): drives redepart-sample.html at 720p and 1080p with real input and screenshots every card.
//   every state (受损 / 临修 / 彻修 x 食品直运 / 青禾收成运输): card = frame, hot areas where the build put them;
//   rows by mouse and by Tab + Enter (focus stays), the state switch keeps the selection, Enter accepts once (press edge), no new block.
// Usage: node rd_shots.js <playwright-core dir> <edge exe> <redepart-sample.html> <out dir> <sample-states.json>
const [PW, EDGE, HTML, OUT, JSONF] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const D = JSON.parse(fs.readFileSync(JSONF, 'utf8'));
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
  const key = async (p, k) => { await p.keyboard.press(k); await loaded(p); return S(p); };
  const shots = {};
  for (const r of [720, 1080]) { fs.mkdirSync(path.join(OUT, String(r)), { recursive: true });
    for (const ship of ['damaged', 'patched', 'repaired']) for (const sel of ['food', 'low']) {
      const p = await open(r, `&ship=${ship}&sel=${sel}`); const s = await S(p); const f = 'rd-' + ship + (sel === 'low' ? '-low' : '');
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      const placed = rects.length === 3 && rects.every(([a, x0, y0, x1, y1]) => { const b = D.hot[String(r)][f][a]; return b && b[0] === x0 && b[1] === y0 && b[2] === x1 && b[3] === y1; });
      check(`state:${r}:${f}`, s.img === D.paths[f][String(r)] && s.frame === f && placed, { img: s.img, placed });
      const file = path.join(OUT, String(r), f + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${f}`] = { img: s.img, file: `${r}/${f}.png` }; await p.close(); }
    // the decision by mouse: 受损 + 食品直运 (extra lines) -> Ⅰ row (none) -> back; the state switch keeps the row; accept once
    { const p = await open(r); let s = await S(p); const a0 = s.frame === 'rd-damaged' && D.frames['rd-damaged'].extraLines;
      s = await click(p, 'pick-low'); const a1 = s.frame === 'rd-damaged-low' && !D.frames['rd-damaged-low'].extraLines;
      s = await click(p, 'pick-food'); const a2 = s.frame === 'rd-damaged';
      await p.evaluate(() => document.querySelector('#gs button[data-s="patched"]').click()); await loaded(p); s = await S(p); const a3 = s.frame === 'rd-patched' && D.frames['rd-patched'].extraLines;
      await p.evaluate(() => document.querySelector('#gs button[data-s="repaired"]').click()); await loaded(p); s = await S(p); const a4 = s.frame === 'rd-repaired' && !D.frames['rd-repaired'].extraLines;
      s = await click(p, 'accept'); const a5 = s.accepted === '青禾至石脊食品直运'; s = await click(p, 'accept'); const a6 = s.accepted === '青禾至石脊食品直运' && s.log[0].includes('不再重复');
      check(`decisionByMouse:${r}`, a0 && a1 && a2 && a3 && a4 && a5 && a6, { a0, a1, a2, a3, a4, a5, a6 }); await p.close(); }
    // by keys: Tab reaches the rows and the action in order; Enter on a focused row selects it and focus stays; Enter (no focus) accepts once
    { const p = await open(r, '&ship=patched'); const order = [];
      for (let i = 0; i < 3; i++) { await p.keyboard.press('Tab'); order.push((await S(p)).focus); }
      await p.keyboard.press('Shift+Tab'); let s = await key(p, 'Enter'); const lowByKey = s.frame === 'rd-patched-low' && s.focus === 'pick-low';
      await p.evaluate(() => document.activeElement.blur()); await p.keyboard.down('Enter'); for (let i = 0; i < 10; i++) { await p.keyboard.down('Enter'); await p.waitForTimeout(20); }
      await p.keyboard.up('Enter'); s = await S(p); const once = s.accepted === '青禾收成运输' && s.log.filter(l => l.startsWith('接取委托')).length === 1;
      check(`decisionByKeys:${r}`, order.join() === 'pick-food,pick-low,accept' && lowByKey && once, { order, lowByKey, once, log: s.log }); await p.close(); }
    { const all = Object.values(D.paths).flatMap(v => Object.values(v));
      check(`framePaths:${r}`, all.every(x => fs.existsSync(path.join(path.dirname(HTML), x)))); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'rd-shots.json'), JSON.stringify(res, null, 1));
  console.log('RD_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
