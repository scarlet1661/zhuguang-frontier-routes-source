// ART-UI-04-FIRST-INTERCEPTION (Claude, MAIN316): screenshots and checks of the first-interception sample (720p).
//   shots/<state>.png is the card as the page shows it (compose_interception.py proves it equals frames/<state>.png pixel for pixel);
//   ip-check.json: the chain moves only by the click on 脱离, simulated time and the installed C; only the decision state has click
//   targets and they sit on the dock's two buttons; C does nothing before the encounter has ended; the card carries no text.
// Usage: node ip_shots.js <playwright-core dir> <edge exe> <interception-sample.html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; fs.mkdirSync(OUT, { recursive: true });
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  async function open(extra = '') {
    const p = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    p.on('requestfailed', q => errors.push('request failed ' + q.url()));
    await p.goto(`${base}?card=1${extra}`); await p.waitForFunction(() => window.__ready);
    await p.evaluate(() => Promise.all([...document.images].map(i => i.decode()))); return p;
  }
  const S = p => p.evaluate(() => __state());
  const run = {}; const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 500) : '')); };
  const D = await (async () => { const p = await open(); const d = await p.evaluate(() => D); await p.close(); return d; })();
  for (const s of D.states) { const p = await open('&step=' + s.id); const st = await S(p);
    await p.locator('#card').screenshot({ path: path.join(OUT, s.id + '.png') });
    const hotOk = s.id === 'e1-spotted' ? JSON.stringify(st.hots) === '["escape","defend"]' : st.hots.length === 0;
    check(`playerImage:${s.id}`, st.img === s.file && st.card.trim() === '' && hotOk, st); await p.close(); }
  // the chain, by the ways the game allows
  { const p = await open(); const seen = [(await S(p)).step];
    await p.keyboard.press('c'); const cEarly = (await S(p)).step === 'e1-spotted';
    await p.click('#card .hot[data-a="defend"]'); let s = await S(p); const defendStays = s.step === 'e1-spotted' && s.log[0].includes('encounter:defend');
    await p.click('#card .hot[data-a="escape"]'); seen.push((await S(p)).step);
    await p.keyboard.press('c'); const cDuring = (await S(p)).step === 'e2-escaping';
    await p.click('#bNext').catch(() => {}); await p.evaluate(() => __act('next')); seen.push((await S(p)).step);
    await p.evaluate(() => __act('next')); seen.push((await S(p)).step); s = await S(p); const noMoreTime = !s.next;
    await p.keyboard.press('c'); seen.push((await S(p)).step);
    check('chain', JSON.stringify(seen) === JSON.stringify(D.states.map(x => x.id)) && cEarly && defendStays && cDuring && noMoreTime, { seen, cEarly, defendStays, cDuring, noMoreTime }); await p.close(); }
  // the decision's click targets sit on the dock's buttons (720p boxes from ip_prep.py)
  { const p = await open(); const e1 = D.states[0];
    const boxes = await p.evaluate(() => [...document.querySelectorAll('#card .hot')].map(b => { const r = b.getBoundingClientRect(), c = document.getElementById('card').getBoundingClientRect(); return [r.left - c.left, r.top - c.top, r.right - c.left, r.bottom - c.top]; }));
    const want = [e1.boxes720.hot_escape, e1.boxes720.hot_defend];
    check('hotspotsOnDock', boxes.length === 2 && boxes.every((b, i) => b.every((v, j) => Math.abs(v - want[i][j]) < 1)), { boxes, want });
    // keyboard reach without a new key: Tab focuses the two buttons, Enter presses the focused one
    await p.keyboard.press('Tab'); await p.keyboard.press('Enter'); const s = await S(p);
    check('tabEnterReachesDock', s.step === 'e2-escaping', s); await p.close(); }
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean) && errors.length === 0, pageErrors: errors, run };
  fs.writeFileSync(path.join(OUT, 'ip-check.json'), JSON.stringify(res, null, 1));
  console.log('IP_SHOTS checks', res.checks, 'passed', res.passed); if (errors.length) console.log(errors.join('\n'));
  await browser.close();
})();
