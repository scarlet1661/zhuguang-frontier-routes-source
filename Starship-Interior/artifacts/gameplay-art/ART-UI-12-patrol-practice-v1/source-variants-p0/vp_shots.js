// ART-UI-12 remaining variants (Claude): the planned player design images only (D.images, both tiers, neutral CPU plate, card mode) and
// the DOM geometry of every preset (no image for the rest: they are covered by checks). Headless Edge via playwright-core, GPU off.
// Writes <out>/<tier>/<state>.png and <out>/shots.json (rects in SU).
// Usage: node vp_shots.js <playwright-core dir> <edge exe> <variants.html> <out dir>
const [pw, edge, html, out] = process.argv.slice(2);
const {chromium} = require(pw); const fs = require('fs'), path = require('path');
(async () => {
  const b = await chromium.launch({executablePath: edge, headless: true, args: ['--disable-gpu']});
  const res = {shots: [], rects: {}, errors: []};
  for (const tier of [720, 1080]) {
    const p = await b.newPage({viewport: {width: tier === 1080 ? 1920 : 1280, height: tier}, deviceScaleFactor: 1});
    p.on('pageerror', e => res.errors.push(String(e))); p.on('requestfailed', r => res.errors.push('requestfailed ' + r.url()));
    await p.goto('file:///' + html.replace(/\\/g, '/') + '?card=1&r=' + tier); await p.evaluate(() => document.fonts.ready);
    const ids = await p.evaluate(() => D.groups.flatMap(g => g.states)), images = await p.evaluate(() => D.images);
    for (const sid of ids) {
      await p.evaluate(s => VPAPI.go(s), sid);
      res.rects[tier + '/' + sid] = await p.evaluate(sc => { const c = document.getElementById('card').getBoundingClientRect();
        return [...document.querySelectorAll('#card .plate, #card .btn, #card .t')].map(e => { const r = e.getBoundingClientRect();
          return {cls: e.className, text: e.children.length ? [...e.children].map(s => s.textContent).join('　') : e.textContent, cmd: e.dataset.cmd || '', style: e.dataset.style || '',
                  x0: +((r.left - c.left) / sc).toFixed(1), y0: +((r.top - c.top) / sc).toFixed(1), x1: +((r.right - c.left) / sc).toFixed(1), y1: +((r.bottom - c.top) / sc).toFixed(1),
                  fontPx: parseFloat(getComputedStyle(e).fontSize) || null, overflow: e.scrollWidth > e.clientWidth + 1 && e.clientWidth > 0}; }); }, tier === 1080 ? 1 : 0.666);
      if (!images.includes(sid)) continue;
      const f = path.join(out, String(tier), sid + '.png'); fs.mkdirSync(path.dirname(f), {recursive: true});
      await p.locator('#card').screenshot({path: f}); res.shots.push(path.relative(out, f).replace(/\\/g, '/'));
    }
    await p.close();
  }
  fs.writeFileSync(path.join(out, 'shots.json'), JSON.stringify(res, null, 1));
  console.log('VP_SHOTS', res.shots.length, 'presets', Object.keys(res.rects).length, 'pageErrors', res.errors.length, res.errors.slice(0, 3).join(' | '));
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
