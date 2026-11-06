// ART-UI-12 (Claude): player images and DOM geometry of the clickable sample. Headless Edge via playwright-core, card mode (no review
// chrome), viewport = the tier. For every preset state: a #card screenshot (unannotated player image) and every visible HUD element's
// rect, font size and overflow (text wider than its box). Writes <out>/<tier>/<state>.png and <out>/shots.json.
// Usage: node u12_shots.js <playwright-core dir> <edge exe> <session.html> <out dir>
const [pw, edge, html, out] = process.argv.slice(2);
const {chromium} = require(pw); const fs = require('fs'), path = require('path');
(async () => {
  const b = await chromium.launch({executablePath: edge, headless: true});
  const res = {shots: [], rects: {}, errors: []};
  for (const tier of [720, 1080]) {
    const p = await b.newPage({viewport: {width: tier === 1080 ? 1920 : 1280, height: tier}, deviceScaleFactor: 1});
    p.on('pageerror', e => res.errors.push(String(e)));
    await p.goto('file:///' + html.replace(/\\/g, '/') + '?card=1&r=' + tier); await p.evaluate(() => document.fonts.ready);
    const ids = await p.evaluate(() => D.groups.flatMap(g => g.states));
    for (const sid of ids) {
      await p.evaluate(s => U12API.go(s), sid);
      await p.evaluate(() => Promise.all([...document.images].map(i => i.complete ? 1 : new Promise(r => { i.onload = i.onerror = r; }))));
      const f = path.join(out, String(tier), sid + '.png'); fs.mkdirSync(path.dirname(f), {recursive: true});
      await p.locator('#card').screenshot({path: f});
      res.rects[tier + '/' + sid] = await p.evaluate(() => { const c = document.getElementById('card').getBoundingClientRect();
        return [...document.querySelectorAll('#card .plate, #card .btn, #card .t, #card .chip')].map(e => { const r = e.getBoundingClientRect();
          return {cls: e.className, text: e.textContent, cmd: e.dataset.cmd || '', style: e.dataset.style || '', x0: +(r.left - c.left).toFixed(1), y0: +(r.top - c.top).toFixed(1), x1: +(r.right - c.left).toFixed(1),
                  y1: +(r.bottom - c.top).toFixed(1), fontPx: parseFloat(getComputedStyle(e).fontSize) || null, overflow: e.scrollWidth > e.clientWidth + 1 && e.clientWidth > 0}; }); });
      res.base = res.base || {}; res.base[tier + '/' + sid] = await p.evaluate(() => ({base: U12STATE.base, label: U12STATE.baseLabel}));
      res.shots.push(path.relative(out, f).replace(/\\/g, '/'));
    }
    await p.close();
  }
  fs.writeFileSync(path.join(out, 'shots.json'), JSON.stringify(res, null, 1));
  console.log('U12_SHOTS', res.shots.length, 'pageErrors', res.errors.length, res.errors.slice(0, 3).join(' | '));
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
