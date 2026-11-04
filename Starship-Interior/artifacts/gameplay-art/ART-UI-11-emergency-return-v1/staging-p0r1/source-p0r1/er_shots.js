// ART-UI-11 · 带伤紧急返港 (Claude): drives emergency-sample.html at 720p and 1080p with real input and screenshots every card.
//   shots/<r>/<state>.png  the card alone (compared with the player frames by er_check.py); er-shots.json.
//   ① C after the escape opens 去向 with the delivery destination selected (C twice = the installed resume); the player picks the
//      nearest safe port 远望站, which has no shipyard; C -> navigation to 远望站, delivery destination unchanged.
//   ② X hands back manual, C hands navigation back: still 远望站, no second 去向 question.
//   ③ time -> docked at 远望站: contract and cargo still there; 启航 C -> navigation to the contract destination.
//   Mouse on every drawn control; Tab + Enter reach the hot areas; C / X do nothing where the state has no such action.
// Usage: node er_shots.js <playwright-core dir> <edge exe> <emergency-sample.html> <out dir> <sample-states.json>
const [PW, EDGE, HTML, OUT, JSONF] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
const D = JSON.parse(fs.readFileSync(JSONF, 'utf8'));
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, extra = '') {
    const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}&card=1${extra}`); await p.waitForFunction(() => window.__ready); await loaded(p); return p;
  }
  const loaded = p => p.waitForFunction(() => { const i = document.querySelector('#card img'); return i && i.complete && i.naturalWidth > 0; });
  const S = p => p.evaluate(() => __state());
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 700) : '')); };
  const click = async (p, a) => { const b = await p.locator(`#card .hot[data-a="${a}"]`).boundingBox(); await p.mouse.click(b.x + b.width / 2, b.y + b.height / 2); await loaded(p); return S(p); };
  const key = async (p, k) => { await p.keyboard.press(k); await loaded(p); return S(p); };
  const shots = {};
  for (const r of [720, 1080]) { mk(path.join(OUT, String(r)));
    for (const id of Object.keys(D.states)) { const st = D.states[id]; const p = await open(r, `&step=${id}`); const s = await S(p);
      const want = st.ref ? st.ref[String(r)] : D.paths[st.frame][String(r)];
      const rects = await p.$$eval('#card .hot', bs => bs.map(b => [b.dataset.a, b.offsetLeft, b.offsetTop, b.offsetLeft + b.offsetWidth, b.offsetTop + b.offsetHeight]));
      const ref = st.ref ? D.refHot[String(r)] : D.hot[String(r)][st.frame];
      const placed = rects.every(([a, x0, y0, x1, y1]) => { const b = ref[a]; return b && Math.abs(b[0] - x0) < 1 && Math.abs(b[1] - y0) < 1 && Math.abs(b[2] - x1) < 1 && Math.abs(b[3] - y1) < 1; });
      const nodes = await p.evaluate(() => document.querySelectorAll('#card *').length);
      check(`state:${r}:${id}`, s.img === want && s.card.trim() === '' && JSON.stringify(s.hots) === JSON.stringify(st.hot) && placed && nodes === 1 + st.hot.length, { img: s.img, want, hots: s.hots, placed, nodes });
      const file = path.join(OUT, String(r), id + '.png'); await p.locator('#card').screenshot({ path: file }); shots[`${r}/${id}`] = { img: s.img, file: path.relative(OUT, file).replace(/\\/g, '/') }; await p.close(); }
    // ① ② ③ by keys
    { const p = await open(r); const seen = []; let s = await S(p); seen.push(s.step);
      const startNav = s.nav === '石脊矿港';
      s = await key(p, 'x'); const xIgnored = s.step === 'k1-await';
      s = await key(p, 'c'); seen.push(s.step); const asked = s.step === 'k2-contract' && s.nav === '石脊矿港' && s.hots.join() === 'near,yard,contract,confirm';
      await p.keyboard.press('Tab'); s = await S(p); const tabNear = s.focus === 'near'; s = await key(p, 'Enter'); seen.push(s.step); const picked = s.step === 'k2-near';
      s = await key(p, 'c'); seen.push(s.step); const one = tabNear && picked && s.step === 'k3-near' && s.nav === '远望站' && s.contract === '石脊矿港';
      s = await key(p, 'c'); const cIgnored = s.step === 'k3-near';
      s = await key(p, 'x'); seen.push(s.step); const manual = s.step === 'k4-manual' && s.nav === '远望站';
      s = await key(p, 'c'); seen.push(s.step); const two = s.step === 'k5-resumed' && s.nav === '远望站' && s.img.includes('k3-near') && !seen.slice(4).some(x => x.startsWith('k2'));
      await p.evaluate(() => __act('next')); await loaded(p); s = await S(p); seen.push(s.step); const docked = s.step === 'k6-docked' && s.nav === '石脊矿港' && s.hots.join() === 'depart';
      s = await key(p, 'c'); seen.push(s.step); const three = s.step === 'k7-contract' && s.nav === '石脊矿港';
      check(`chainByKeys:${r}`, startNav && xIgnored && asked && one && cIgnored && manual && two && docked && three, { startNav, xIgnored, asked, one, cIgnored, manual, two, docked, three, seen }); await p.close(); }
    // C twice keeps the installed meaning of C after an escape: the original route to the delivery destination, never a diversion
    { const p = await open(r); await key(p, 'c'); const s = await key(p, 'c');
      check(`doubleCKeepsRoute:${r}`, s.step === 'k7-contract' && s.nav === '石脊矿港', { step: s.step, nav: s.nav }); await p.close(); }
    // the same by mouse on the drawn controls, with the near row clicked explicitly
    { const p = await open(r); let s = await click(p, 'travel'); const a1 = s.step === 'k2-contract';
      s = await click(p, 'yard'); const a2 = s.step === 'k2-yard'; s = await click(p, 'near'); const a3 = s.step === 'k2-near';
      s = await click(p, 'confirm'); const a4 = s.step === 'k3-near' && s.nav === '远望站';
      s = await click(p, 'brake'); const a5 = s.step === 'k4-manual'; s = await click(p, 'takeover'); const a6 = s.step === 'k5-resumed' && s.nav === '远望站';
      await p.evaluate(() => __act('next')); await loaded(p); s = await click(p, 'depart'); const a7 = s.step === 'k7-contract' && s.nav === '石脊矿港';
      check(`chainByMouse:${r}`, a1 && a2 && a3 && a4 && a5 && a6 && a7, { a1, a2, a3, a4, a5, a6, a7 }); await p.close(); }
    // the other two choices; p0r1: the shipyard branch is also interrupted by hand and taken back, keeping 启明港
    { const p = await open(r, '&step=k2-near'); let s = await click(p, 'yard'); s = await key(p, 'c'); const yard = s.step === 'k3-yard' && s.nav === '启明港';
      s = await click(p, 'brake'); const yManual = s.step === 'k4-yard' && s.nav === '启明港' && s.img.includes('k4-manual-yard');
      s = await key(p, 'c'); const yBack = s.step === 'k5-yard' && s.nav === '启明港' && s.img.includes('k3-yard');
      s = await key(p, 'x'); s = await click(p, 'takeover'); const yAgain = s.step === 'k5-yard' && s.nav === '启明港';
      await p.close(); const p2 = await open(r, '&step=k2-near'); s = await click(p2, 'contract'); s = await click(p2, 'confirm'); const cont = s.step === 'k7-contract' && s.nav === '石脊矿港';
      check(`otherChoices:${r}`, yard && yManual && yBack && yAgain && cont, { yard, yManual, yBack, yAgain, cont }); await p2.close(); }
    // reused frames really come from staging-p0 and own frames from player/ (what the package ships)
    { const own = Object.values(D.paths).flatMap(v => Object.values(v)).filter(x => x.startsWith('player/'));
      const reused = Object.values(D.paths).flatMap(v => Object.values(v)).filter(x => x.startsWith('../staging-p0/player/'));
      check(`framePaths:${r}`, own.length + reused.length === Object.keys(D.paths).length * 2 && own.every(x => fs.existsSync(path.join(path.dirname(HTML), x))) && reused.every(x => fs.existsSync(path.join(path.dirname(HTML), x))), { own, reused }); }
    // Tab reaches the rows and the primary in order; Enter on a row selects it
    { const p = await open(r, '&step=k2-near'); const order = [];
      for (let i = 0; i < 4; i++) { await p.keyboard.press('Tab'); order.push((await S(p)).focus); }
      await p.keyboard.press('Shift+Tab'); await p.keyboard.press('Shift+Tab'); await p.keyboard.press('Enter'); await loaded(p); const s = await S(p);
      check(`tabOrder:${r}`, order.join() === 'near,yard,contract,confirm' && s.step === 'k2-yard', { order, step: s.step }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run, shots };
  fs.writeFileSync(path.join(OUT, 'er-shots.json'), JSON.stringify(res, null, 1));
  console.log('ER_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
