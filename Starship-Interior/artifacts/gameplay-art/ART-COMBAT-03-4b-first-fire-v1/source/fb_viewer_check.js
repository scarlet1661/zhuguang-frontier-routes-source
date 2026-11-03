// ART-COMBAT-03 (Claude): drives fb-sample.html at 720p and 1080p with real input - both branch buttons, every time step, the arrow keys -
// and checks that each step shows its own unannotated player image at full size, that steps a branch does not have are disabled, and
// that the page raises no error. Writes fb-viewer-check.json.
// Usage: node fb_viewer_check.js <playwright-core dir> <edge exe> <fb-sample.html> <out json>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const { pathToFileURL } = require('url');
const base = pathToFileURL(HTML).href; const errors = []; const run = {};
const check = (k, v, info) => { run[k] = !!v; if (!v) errors.push('check failed: ' + k + (info ? ' ' + JSON.stringify(info).slice(0, 400) : '')); };
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  for (const r of [720, 1080]) {
    const p = await browser.newPage({ viewport: { width: r === 1080 ? 1960 : 1320, height: r === 1080 ? 1220 : 860 }, deviceScaleFactor: 1 });
    p.on('pageerror', e => errors.push(String(e))); p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await p.goto(`${base}?r=${r}`);
    const D = await p.evaluate(() => DATA); const seen = {};
    const shot = async () => { await p.waitForFunction(() => { const i = document.getElementById('shot'); return i.complete && i.naturalWidth > 0; });
      return p.evaluate(() => { const i = document.getElementById('shot'); return { src: i.getAttribute('src'), w: i.naturalWidth, h: i.naturalHeight }; }); };
    for (const b of ['A', 'B']) {
      await p.locator(`[data-branch="${b}"]`).click();
      for (const t of D.times) {
        const btn = p.locator('#steps button', { hasText: t.toFixed(1) + ' s' }); const key = D.branches[b][String(t)];
        const disabled = await btn.isDisabled(); check(`${r} ${b} ${t} enabled iff rendered`, disabled === !key, { disabled, key });
        if (!key) continue;
        await btn.click(); const s = await shot(); seen[`${b}${t}`] = s.src;
        check(`${r} ${b} ${t} shows ${key}`, s.src === `player/${key}-${r}.png` && s.w === (r === 1080 ? 1920 : 1280) && s.h === (r === 1080 ? 1080 : 720), s);
      }
      // arrow keys walk the same steps back to the first
      const keys = D.times.filter(t => D.branches[b][String(t)]);
      for (let i = keys.length - 1; i > 0; i--) await p.keyboard.press('ArrowLeft');
      const s0 = await shot(); check(`${r} ${b} arrow keys reach the first step`, s0.src === `player/${D.branches[b][String(keys[0])]}-${r}.png`, s0);
    }
    // switching branch keeps the time when the other branch has it
    await p.locator('[data-branch="B"]').click(); await p.locator('#steps button', { hasText: '16.8 s' }).click(); await p.locator('[data-branch="A"]').click();
    const s1 = await shot(); check(`${r} switch at 16.8 s keeps the time`, s1.src === `player/A1-${r}.png`, s1);
    await p.locator('[data-branch="B"]').click(); await p.locator('#steps button', { hasText: '33.3 s' }).click(); await p.locator('[data-branch="A"]').click();
    const s2 = await shot(); check(`${r} switch at 33.3 s falls back to the nearest A step`, s2.src === `player/A2-${r}.png`, s2);
    await p.close();
  }
  await browser.close();
  check('no page errors', errors.filter(e => !e.startsWith('check failed')).length === 0, errors);
  const res = { checks: Object.keys(run).length, passed: Object.values(run).every(Boolean), run, errors };
  fs.writeFileSync(OUT, JSON.stringify(res, null, 1)); console.log('FB_VIEWER', res.checks, res.passed, errors.slice(0, 5));
})().catch(e => { console.error(e); process.exit(1); });
