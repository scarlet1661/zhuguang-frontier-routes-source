// ART-UI-12 motion stage (Claude): the frozen P0 page (read only) over the MAIN386 white-lamp frames. Loads staging-p0/session.html in card
// mode, opens the P0 preset of the same moment (limited = 46.70 s, entered = 47.72 s) and swaps only the background image for the
// pane-removed Review386 base written by u12m_occlusion386.py. Player images, no annotation.
// Usage: node u12m_evidence386.js <playwright-core dir> <edge exe> <P0 session.html> <bases386 dir> <out dir>
const [pw, edge, html, bases, out] = process.argv.slice(2);
const {chromium} = require(pw); const fs = require('fs'), path = require('path');
(async () => {
  const b = await chromium.launch({executablePath: edge, headless: true}); const done = [], errs = [];
  for (const tier of [720, 1080]) {
    const p = await b.newPage({viewport: {width: tier === 1080 ? 1920 : 1280, height: tier}, deviceScaleFactor: 1}); p.on('pageerror', e => errs.push(String(e)));
    await p.goto('file:///' + html.replace(/\\/g, '/') + '?card=1&r=' + tier); await p.evaluate(() => document.fonts.ready);
    for (const [sid, base] of [['limited', 'near'], ['entered', 'arrived']]) {
      await p.evaluate(s => U12API.go(s), sid);
      const src = 'file:///' + path.join(bases, `${base}-${tier}.png`).replace(/\\/g, '/');
      await p.evaluate(s => new Promise(r => { const i = document.querySelector('#card img.base'); i.onload = i.onerror = r; i.src = s; }), src);
      const f = path.join(out, `p0-over-review386-${sid}-${tier}.png`); fs.mkdirSync(out, {recursive: true}); await p.locator('#card').screenshot({path: f}); done.push(path.basename(f));
    }
    await p.close();
  }
  await b.close(); console.log('U12M_EVIDENCE386', done.length, 'pageErrors', errs.length, done.join(' '));
})().catch(e => { console.error(e); process.exit(1); });
