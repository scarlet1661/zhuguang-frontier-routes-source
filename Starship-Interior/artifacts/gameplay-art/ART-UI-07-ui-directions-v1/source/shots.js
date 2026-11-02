// ART-UI-07 (Claude): screenshots of every direction x moment x step at real 1080p and 720p pixels (headless Edge, page chrome hidden),
// plus a click-through check of the sell and ledger flows. Usage: node shots.js <playwright-core dir> <edge exe> <sample html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const STEPS = { arrive: ['cockpit', 'external'], sell: ['browse', 'quote', 'compare', 'failed', 'done'], ledger: ['default', 'parts', 'cash', 'routes'] };
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true }); const base = pathToFileURL(HTML).href; const errors = [];
  for (const r of [1080, 720]) {
    const w = r === 1080 ? 1920 : 1280, h = r === 1080 ? 1080 : 720; fs.mkdirSync(path.join(OUT, String(r)), { recursive: true });
    const page = await browser.newPage({ viewport: { width: w, height: h } }); page.on('pageerror', e => errors.push(String(e)));
    for (const p of ['A', 'B', 'C']) for (const [m, ss] of Object.entries(STEPS)) for (const s of ss) {
      await page.goto(`${base}?p=${p}&m=${m}&s=${s}&r=${r}&fit=0&ui=0`); await page.waitForLoadState('load'); await page.evaluate(() => document.fonts.ready);
      await page.waitForTimeout(m === 'arrive' && s === 'external' ? 800 : 150);
      await page.screenshot({ path: path.join(OUT, String(r), `${p}-${m}-${s}.png`), clip: { x: 0, y: 0, width: w, height: h } });
    }
    await page.close();
  }
  // click-through: the same flow by clicks inside the stage, per direction
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } }); page.on('pageerror', e => errors.push(String(e))); const flow = {};
  for (const p of ['A', 'B', 'C']) {
    await page.goto(`${base}?p=${p}&m=sell&r=1080&fit=0&ui=0`); const seen = [];
    const txt = async () => (await page.textContent('#layer')).replace(/\s+/g, ' ');
    const click = async a => { await page.click(`#layer [data-act="${a}"]`); seen.push([a, (await txt()).slice(0, 0)]); };
    await click('sell'); const q = await txt(); await click('compare'); const c = await txt(); await click('cancel'); const back = await txt();
    await click('sell'); await click('confirm'); const fail = await txt(); await click('requote'); await click('confirm'); const done = await txt();
    await page.goto(`${base}?p=${p}&m=ledger&r=1080&fit=0&ui=0`); const led = await txt(); await click('cash'); const cash = await txt(); await click('routes'); const routes = await txt();
    flow[p] = { quoteShows274and52: /274/.test(q) && /−52/.test(q), compareShows348and780: /348/.test(c) && /780/.test(c), cancelBackToBrowse: !/应收/.test(back),
      failKeepsBalance: /保存失败，交易未成交/.test(fail) && /2388/.test(fail) && /重新报价/.test(fail), doneUpdatesBalance: /2662/.test(done) && /已成交/.test(done),
      ledgerHeadline2908: /2908/.test(led) && !/246/.test(led.replace('246 CR', '').replace('少了 246', '').replace('相差 246', '')) , cashShows246: /246/.test(cash) && /2662/.test(cash),
      routesSeparate: /2982/.test(routes) && /3414/.test(routes) && /不相加/.test(routes) };
  }
  fs.writeFileSync(path.join(OUT, 'flow-check.json'), JSON.stringify({ flow, pageErrors: errors }, null, 1), 'utf8');
  console.log(JSON.stringify({ flow, pageErrors: errors }));
  await browser.close();
})();
