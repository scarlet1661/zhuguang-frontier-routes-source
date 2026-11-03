// ART-COMBAT-04 (Claude): drives rf-sample.html at 720p and 1080p in both views with real input - the 「规避」 hot area on the card at the
// aim cue, the C key, 「下一刻」, 「重来」, the arrow and R keys - and checks each step shows its own unannotated player image at full size,
// that the hot area exists only at the aim cue and sits on the card's 「规避」 button, and that the page raises no error.
// Usage: node rf_viewer_check.js <playwright-core dir> <edge exe> <rf-sample.html> <out json>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const run = {};
const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 400) : '')); };
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  for (const r of [720, 1080]) for (const view of ['seat', 'chase']) {
    const p = await browser.newPage({ viewport: { width: r === 1080 ? 1960 : 1320, height: r === 1080 ? 1240 : 880 }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}&view=${view}`);
    const D = await p.evaluate(() => DATA);
    const shot = async () => { await p.waitForFunction(() => { const i = document.getElementById('shot'); return i.complete && i.naturalWidth > 0; });
      return p.evaluate(() => ({ ...window.__state, w: document.getElementById('shot').naturalWidth, h: document.getElementById('shot').naturalHeight,
        hot: !document.getElementById('evade').hidden })); };
    const is = (s, key) => s.src === `player/${view}-${key}-${r}.png` && s.w === (r === 1080 ? 1920 : 1280) && s.h === (r === 1080 ? 1080 : 720);
    let s = await shot(); check(`${r} ${view} opens on K1 with the hot area`, is(s, 'K1') && s.hot, s);
    // the hot area covers the card's 「规避」 button (1080 frame coordinates scaled to the shown image)
    const geo = await p.evaluate(() => { const i = document.getElementById('shot').getBoundingClientRect(), h = document.getElementById('evade').getBoundingClientRect();
      const k = i.width / 1920; return [(h.left - i.left) / k, (h.top - i.top) / k, (h.right - i.left) / k, (h.bottom - i.top) / k]; });
    check(`${r} ${view} hot area on the 「规避」 button`, geo.every((v, j) => Math.abs(v - D.evadeBox[j]) <= 2), geo);
    await p.locator('#evade').click(); s = await shot(); check(`${r} ${view} click 「规避」 -> D2`, is(s, 'D2') && !s.hot, s);
    await p.locator('#next').click(); s = await shot(); check(`${r} ${view} 下一刻 -> D3`, is(s, 'D3'), s);
    check(`${r} ${view} no step after D3`, await p.locator('#next').isDisabled());
    await p.locator('#restart').click(); s = await shot(); check(`${r} ${view} 重来 -> K1`, is(s, 'K1') && s.hot, s);
    await p.locator('#next').click(); s = await shot(); check(`${r} ${view} 下一刻 without evading -> H2`, is(s, 'H2') && !s.hot, s);
    await p.keyboard.press('c'); s = await shot(); check(`${r} ${view} C after the shot does nothing`, is(s, 'H2'), s);
    await p.keyboard.press('ArrowRight'); s = await shot(); check(`${r} ${view} arrow -> H3`, is(s, 'H3'), s);
    await p.keyboard.press('r'); s = await shot(); check(`${r} ${view} R -> K1`, is(s, 'K1'), s);
    await p.keyboard.press('c'); s = await shot(); check(`${r} ${view} C at the aim cue -> D2`, is(s, 'D2'), s);
    const other = view === 'seat' ? 'chase' : 'seat'; await p.locator(`[data-view="${other}"]`).click();
    s = await p.evaluate(() => window.__state); check(`${r} ${view} switching view keeps the moment`, s.src === `player/${other}-D2-${r}.png`, s);
    await p.close();
  }
  await browser.close();
  check('no page errors', errors.filter(e => !e.startsWith('check failed')).length === 0, errors);
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean), run, errors };
  fs.writeFileSync(OUT, JSON.stringify(res, null, 1)); console.log('RF_VIEWER', res.checks, res.passed, errors.slice(0, 5));
})().catch(e => { console.error(e); process.exit(1); });
