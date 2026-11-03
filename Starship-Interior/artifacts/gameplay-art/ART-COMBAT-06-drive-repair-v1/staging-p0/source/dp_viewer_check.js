// ART-COMBAT-06 (Claude): drives dp-sample.html at 720p and 1080p in both views with real input - the 「配平推力」 hot area on the card at
// the hit, the B key, 「下一刻」, 「重来」, the arrow and R keys - and checks each step shows its own unannotated player image at full size,
// that the hot area exists only at the hit and sits on the card's 「配平推力」 button, that the pod view is offered only where a pod frame
// exists, and that the page raises no error.
// Usage: node dp_viewer_check.js <playwright-core dir> <edge exe> <dp-sample.html> <out json>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const run = {};
const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 400) : '')); };
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  for (const r of [720, 1080]) for (const view of ['seat', 'pod']) {
    const p = await browser.newPage({ viewport: { width: r === 1080 ? 1960 : 1320, height: r === 1080 ? 1240 : 880 }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}&view=${view}`);
    const D = await p.evaluate(() => DATA);
    const shot = async () => { await p.waitForFunction(() => { const i = document.getElementById('shot'); return i.complete && i.naturalWidth > 0; });
      return p.evaluate(() => ({ ...window.__state, w: document.getElementById('shot').naturalWidth, h: document.getElementById('shot').naturalHeight,
        hot: !document.getElementById('trim').hidden })); };
    const is = (s, key, v) => s.src === `player/${v || view}-${key}-${r}.png` && s.w === (r === 1080 ? 1920 : 1280) && s.h === (r === 1080 ? 1080 : 720);
    let s = await shot(); check(`${r} ${view} opens on F1 with the hot area`, is(s, 'F1') && s.hot, s);
    const geo = await p.evaluate(() => { const i = document.getElementById('shot').getBoundingClientRect(), h = document.getElementById('trim').getBoundingClientRect();
      const k = i.width / 1920; return [(h.left - i.left) / k, (h.top - i.top) / k, (h.right - i.left) / k, (h.bottom - i.top) / k]; });
    check(`${r} ${view} hot area on 「配平推力」`, geo.every((v, j) => Math.abs(v - D.trimBox[j]) <= 2), geo);
    await p.locator('#trim').click(); s = await shot(); check(`${r} ${view} click 「配平推力」 -> F2 (isolated)`, is(s, 'F2') && !s.hot, s);
    await p.locator('#next').click(); s = await shot(); check(`${r} ${view} 下一刻 -> F3 (limited)`, is(s, 'F3'), s);
    await p.locator('#next').click(); s = await shot(); check(`${r} ${view} 下一刻 -> F4 seat (rendezvous; no pod frame)`, is(s, 'F4', 'seat'), s);
    check(`${r} ${view} no step after F4`, await p.locator('#next').isDisabled());
    check(`${r} ${view} pod view disabled at F4`, await p.locator('[data-view="pod"]').isDisabled());
    await p.locator('#restart').click(); s = await shot(); check(`${r} ${view} 重来 -> F1`, is(s, 'F1') && s.hot, s);
    await p.keyboard.press('ArrowRight'); s = await shot(); check(`${r} ${view} arrow without trimming -> F5 seat (missed)`, is(s, 'F5', 'seat') && !s.hot, s);
    await p.keyboard.press('b'); s = await shot(); check(`${r} ${view} B after the miss does nothing`, is(s, 'F5', 'seat'), s);
    await p.keyboard.press('r'); s = await shot(); check(`${r} ${view} R -> F1 in the chosen view`, is(s, 'F1'), s);
    await p.locator('[data-view="pod"]').click(); s = await shot(); check(`${r} ${view} pod view at the hit`, is(s, 'F1', 'pod'), s);
    await p.keyboard.press('b'); s = await shot(); check(`${r} ${view} B at the hit -> F2 keeps the view`, is(s, 'F2', 'pod'), s);
    await p.close();
  }
  await browser.close();
  check('no page errors', errors.filter(e => !e.startsWith('check failed')).length === 0, errors);
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean), run, errors };
  fs.writeFileSync(OUT, JSON.stringify(res, null, 1)); console.log('DP_VIEWER', res.checks, res.passed, errors.slice(0, 5));
})().catch(e => { console.error(e); process.exit(1); });
