// ART-UI-04-FIRST-INTERCEPTION p0r2 (Claude): checks and screenshots of the p0r2 sample, 720p and 1080p.
//   shots/<r>/<state>.png the card of every state; pr2-check.json. The chain is driven by real input (mouse on the hot areas, Tab,
//   Enter, C); the hot areas sit on the installed buttons; the card shows nothing but the frame (no notes, no text).
// Usage: node pr2_shots.js <playwright-core dir> <edge exe> <interception-sample.html> <out dir> <p0r2.json>
const [PW, EDGE, HTML, OUT, JSONF] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const mk = d => (fs.mkdirSync(d, { recursive: true }), d);
const P = JSON.parse(fs.readFileSync(JSONF, 'utf8'));
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(r, extra = '') {
    const p = await browser.newPage({ viewport: { width: r === 1080 ? 1920 : 1280, height: r }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}&card=1${extra}`); await p.waitForFunction(() => window.__ready); await loaded(p); return p;
  }
  const loaded = p => p.waitForFunction(() => { const i = document.querySelector('#card img'); return i && i.complete && i.naturalWidth > 0; });
  const S = p => p.evaluate(() => __state()); const act = (p, a) => p.evaluate(a => __act(a), a);
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 600) : '')); };
  const ORDER = ['e1-contact', 'e2-escaping', 'e2b-reopened', 'e4-clear', 'e5-resumed'];
  for (const r of [720, 1080]) { const T = P.tiers[String(r)]; mk(path.join(OUT, String(r)));
    // every state: the frame of this tier, the card is the frame alone, hot areas only where the installed button is
    for (const id of ORDER) { const p = await open(r, `&step=${id}`); const s = await S(p);
      const hot = id === 'e1-contact' ? ['escape'] : id === 'e4-clear' ? ['travel'] : [];
      const box = hot.length ? await p.locator('#card .hot').boundingBox() : null;
      const placed = !box || (Math.abs(box.x - T.hot[0]) < 1 && Math.abs(box.y - T.hot[1]) < 1 && Math.abs(box.width - (T.hot[2] - T.hot[0])) < 1 && Math.abs(box.height - (T.hot[3] - T.hot[1])) < 1);
      const notes = await p.evaluate(() => document.querySelectorAll('#card *').length);
      check(`state:${r}:${id}`, s.img === T.frames[id].file && s.card.trim() === '' && JSON.stringify(s.hots) === JSON.stringify(hot) && placed && notes === 1 + hot.length,
        { img: s.img, hots: s.hots, placed, notes });
      await p.locator('#card').screenshot({ path: path.join(OUT, String(r), id + '.png') }); await p.close(); }
    // the whole chain by input
    { const p = await open(r); const seen = []; const at = async () => { const s = await S(p); seen.push(s.step); return s; };
      let s = await at(); const waits = !s.next && !s.reopen;                                       // the decision waits for the player
      await p.keyboard.press('c'); s = await at(); const cBlocked1 = s.step === 'e1-contact';
      await p.keyboard.press('Tab'); s = await S(p); const tab = s.focus === 'escape'; await p.keyboard.press('Enter'); s = await at(); const escaped = s.step === 'e2-escaping';
      await p.keyboard.press('c'); s = await at(); const cBlocked2 = s.step === 'e2-escaping';
      await act(p, 'reopen'); await loaded(p); s = await at(); const reopened = s.step === 'e2b-reopened' && s.next;
      await p.keyboard.press('c'); s = await at(); const cBlocked3 = s.step === 'e2b-reopened';
      await act(p, 'next'); await loaded(p); s = await at(); const clear = s.step === 'e4-clear' && !s.next && !s.reopen;
      await act(p, 'reopen'); s = await at(); const noReopenAfter = s.step === 'e4-clear';
      await p.keyboard.press('c'); await loaded(p); s = await at(); const resumed = s.step === 'e5-resumed' && !s.next;
      check(`chainByInput:${r}`, waits && cBlocked1 && tab && escaped && cBlocked2 && reopened && cBlocked3 && clear && noReopenAfter && resumed,
        { waits, cBlocked1, tab, escaped, cBlocked2, reopened, cBlocked3, clear, noReopenAfter, resumed, seen }); await p.close(); }
    // the mouse on the installed buttons: 脱离, then 导航接管 C on the box
    { const p = await open(r); const b1 = await p.locator('#card .hot').boundingBox(); await p.mouse.click(b1.x + b1.width / 2, b1.y + b1.height / 2); let s = await S(p);
      const e2 = s.step === 'e2-escaping'; await act(p, 'next'); await loaded(p);
      const b2 = await p.locator('#card .hot').boundingBox(); await p.mouse.click(b2.x + b2.width / 2, b2.y + b2.height / 2); s = await S(p);
      check(`mouseOnInstalledButtons:${r}`, e2 && s.step === 'e5-resumed', { e2, step: s.step }); await p.close(); }
  }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'pr2-check.json'), JSON.stringify(res, null, 1));
  console.log('PR2_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
