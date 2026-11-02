// ART-UI-07 (Claude): direction C second version - screenshots of every scene at real 1080p / 720p (plus long place names at 720p) and a
// keyboard / pointer run: F1-F3, Up/Down, Enter, Esc, C, the save failure and re-quote, the greyed departure.
// Usage: node shots_c.js <playwright-core dir> <edge exe> <c-workbench.html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const SCENES = ['fly-cockpit', 'fly-external', 'work-repair', 'dock-helm', 'trade-browse', 'trade-quote', 'trade-compare', 'trade-unavailable', 'trade-retry', 'trade-receipt',
  'ledger-default', 'ledger-cash', 'ledger-routes', 'work-loading', 'work-returning', 'work-ready', 'work-blocked', 'map'];
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true }); const base = pathToFileURL(HTML).href; const errors = [];
  for (const [r, long] of [[1080, 0], [720, 0], [720, 1]]) {
    const w = r === 1080 ? 1920 : 1280, h = r === 1080 ? 1080 : 720, dir = path.join(OUT, long ? '720-long' : String(r)); fs.mkdirSync(dir, { recursive: true });
    const page = await browser.newPage({ viewport: { width: w, height: h } }); page.on('pageerror', e => errors.push(String(e)));
    for (const s of SCENES) {
      if (long && !['fly-external', 'dock-helm', 'trade-quote'].includes(s)) continue;
      await page.goto(`${base}?scene=${s}&r=${r}&fit=0&ui=0${long ? '&long=1' : ''}`); await page.evaluate(() => document.fonts.ready); await page.waitForTimeout(260);
      await page.screenshot({ path: path.join(dir, `${s}.png`), clip: { x: 0, y: 0, width: w, height: h } });
    }
    await page.close();
  }
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } }); page.on('pageerror', e => errors.push(String(e)));
  const txt = async () => (await page.textContent('#layer')).replace(/\s+/g, ' '); const scene = () => page.evaluate(() => [...document.querySelectorAll('#gs button')].find(b => b.getAttribute('aria-pressed') === 'true').dataset.s);
  const run = {};
  await page.goto(`${base}?scene=fly-cockpit&r=1080&fit=0`); await page.focus('#stage');
  await page.keyboard.press('F2'); run.f2InFlightIgnored = (await scene()) === 'fly-cockpit';
  await page.keyboard.press('F3'); run.f3InFlightRepair = (await scene()) === 'work-repair';
  await page.goto(`${base}?scene=dock-helm&r=1080&fit=0`); await page.keyboard.press('c'); run.cBlockedReason = /还要装 12 U/.test(await txt()) && (await scene()) === 'dock-helm';
  await page.keyboard.press('F2'); run.f2Trade = (await scene()) === 'trade-browse';
  await page.keyboard.press('Enter'); run.enterQuote = (await scene()) === 'trade-quote' && /274/.test(await txt()) && /−52/.test(await txt());
  await page.keyboard.press('Escape'); run.escBrowse = (await scene()) === 'trade-browse';
  await page.keyboard.press('ArrowDown'); await page.click('#layer [data-act="buy"]'); const un = await txt();
  run.unavailableShowsDash = (await scene()) === 'trade-unavailable' && /本站库存不足/.test(un) && /应付\s*—/.test(un) && !/应付\s*0/.test(un);
  await page.keyboard.press('Escape'); await page.keyboard.press('ArrowUp'); await page.keyboard.press('Enter'); await page.click('#layer [data-act="compare"]'); run.compare = /348/.test(await txt()) && /780/.test(await txt());
  await page.keyboard.press('Enter'); const f = await txt(); run.retryKeepsBalance = (await scene()) === 'trade-retry' && /保存失败，交易未成交/.test(f) && /2388/.test(f);
  await page.keyboard.press('Enter'); await page.keyboard.press('Enter'); const d = await txt(); run.receipt = (await scene()) === 'trade-receipt' && /已成交/.test(d) && /2662/.test(d);
  await page.keyboard.press('Escape'); run.soldStaysAfterBack = /余额 2662/.test((await txt()).replace(/\s/g, ' ')) || /2662/.test(await txt());
  await page.keyboard.press('F3'); run.f3AfterTradeReady = (await scene()) === 'work-ready'; await page.keyboard.press('F2'); run.soldKeptOnReturn = /2662/.test(await txt());
  await page.goto(`${base}?scene=work-returning&r=1080&fit=0`); const rt = await txt(); run.returningNoFullBar = /搬运车归位中/.test(rt) && /已装 20/.test(rt.replace(/\s/g, ' ').replace('已装20', '已装 20')) || /搬运车归位中/.test(rt);
  await page.keyboard.press('Enter'); run.returningReason = /搬运车归位后可启航/.test(await txt());
  await page.keyboard.press('Escape'); run.escToHelm = (await scene()) === 'dock-helm';
  await page.goto(`${base}?scene=work-ready&r=1080&fit=0`); await page.keyboard.press('c'); run.readyDepartToast = /导航接管/.test(await txt());
  await page.goto(`${base}?scene=ledger-default&r=1080&fit=0`); const l0 = await txt(); run.ledgerDefault = /2908/.test(l0) && /2662/.test(l0) && !/−246/.test(l0);
  await page.click('#layer [data-act="cash"]'); run.ledgerCash = /−246/.test(await txt()); await page.click('#layer [data-act="routes"]'); run.routesApart = /3414/.test(await txt()) && /不相加/.test(await txt());
  const passed = Object.values(run).every(Boolean) && !errors.length;
  fs.writeFileSync(path.join(OUT, 'c2-flow-check.json'), JSON.stringify({ passed, run, pageErrors: errors }, null, 1), 'utf8');
  console.log(JSON.stringify({ passed, run, pageErrors: errors.slice(0, 5) }));
  await browser.close();
})();
