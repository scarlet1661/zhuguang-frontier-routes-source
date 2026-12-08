// ART-UI-12 legacy panes (Claude): unannotated player design images and DOM geometry of the candidate. Headless Edge via playwright-core
// with the GPU off (software raster; no load on Codex's Shipping GPU gate), card mode, viewport = tier, 16:9 only. One image per state per
// tier (3 drills x running / paused / result); a state with no same-version original is named <state>-derived.png. Every visible HUD element
// is recorded in SU (px / scale) with its font px and overflow flag. Writes <out>/<tier>/<file>.png and <out>/shots.json.
// Usage: node lp_shots.js <playwright-core dir> <edge exe> <legacy.html> <out dir>
const [pw, edge, html, out] = process.argv.slice(2);
const {chromium} = require(pw); const fs = require('fs'), path = require('path');
(async () => {
  const b = await chromium.launch({executablePath: edge, headless: true, args: ['--disable-gpu']});
  const res = {shots: [], rects: {}, base: {}, errors: []};
  for (const tier of [720, 1080]) {
    const p = await b.newPage({viewport: {width: tier === 1080 ? 1920 : 1280, height: tier}, deviceScaleFactor: 1});
    p.on('pageerror', e => res.errors.push(String(e))); p.on('requestfailed', r => res.errors.push('requestfailed ' + r.url()));
    await p.goto('file:///' + html.replace(/\\/g, '/') + '?card=1&r=' + tier); await p.evaluate(() => document.fonts.ready);
    const ids = await p.evaluate(() => D.groups.flatMap(g => g.states));
    for (const sid of ids) {
      await p.evaluate(s => LPAPI.go(s), sid);
      await p.evaluate(() => Promise.all([...document.images].map(i => i.complete && i.naturalWidth ? 1 : new Promise((ok, no) => { i.onload = ok; i.onerror = () => no('image ' + i.src); }))));
      const derived = await p.evaluate(s => !Object.keys(D.state[s].record).length, sid);
      const f = path.join(out, String(tier), sid + (derived ? '-derived' : '') + '.png'); fs.mkdirSync(path.dirname(f), {recursive: true});
      await p.locator('#card').screenshot({path: f});
      res.rects[tier + '/' + sid] = await p.evaluate(sc => { const c = document.getElementById('card').getBoundingClientRect();
        return [...document.querySelectorAll('#card .plate, #card .btn, #card .t, #card .mask')].map(e => { const r = e.getBoundingClientRect();
          return {cls: e.className, text: e.className === 'mask' ? '' : e.children.length ? [...e.children].map(s => s.textContent).join('　') : e.textContent, cmd: e.dataset.cmd || '', style: e.dataset.style || '',
                  x0: +((r.left - c.left) / sc).toFixed(1), y0: +((r.top - c.top) / sc).toFixed(1), x1: +((r.right - c.left) / sc).toFixed(1), y1: +((r.bottom - c.top) / sc).toFixed(1),
                  fontPx: parseFloat(getComputedStyle(e).fontSize) || null, overflow: e.scrollWidth > e.clientWidth + 1 && e.clientWidth > 0}; }); }, tier === 1080 ? 1 : 0.666);
      res.base[tier + '/' + sid] = await p.evaluate(() => ({base: LPSTATE.base, label: document.getElementById('srclabel').textContent}));
      res.shots.push(path.relative(out, f).replace(/\\/g, '/'));
    }
    await p.close();
  }
  fs.writeFileSync(path.join(out, 'shots.json'), JSON.stringify(res, null, 1));
  console.log('LP_SHOTS', res.shots.length, 'pageErrors', res.errors.length, res.errors.slice(0, 3).join(' | '));
  await b.close();
})().catch(e => { console.error(e); process.exit(1); });
