// ART-UI-07 (Claude): MAIN298 order segment on the C4 draft - screenshots of every scene at real 1080p, a 720p set (all MAIN298 states
// included), long place names at 720p, the unloading timeline, and a keyboard / pointer run: the MAIN298 checks (one order in three
// states, hatched buttons never take it, amounts and hold right-aligned, 720p shows the same state as 1080p, no pane overflows) plus
// the earlier flows with accept and act:load as two steps.
// Usage: node shots_c.js <playwright-core dir> <edge exe> <c-workbench.html> <out dir>
const [PW, EDGE, HTML, OUT] = process.argv.slice(2);
const { chromium } = require(PW); const fs = require('fs'); const path = require('path'); const { pathToFileURL } = require('url');
const SCENES = ['fly-cockpit', 'fly-external', 'fly-fault', 'fly-bypass', 'dock-helm',
  'trade-browse', 'trade-quote', 'trade-compare', 'trade-qty', 'trade-qty1', 'trade-unavailable', 'trade-retry', 'trade-receipt', 'trade-water', 'trade-food', 'trade-medicine', 'trade-busy',
  'order-browse', 'order-ready', 'order-upgraded', 'order-cold', 'order-taken', 'upgrade-browse', 'upgrade-done', 'upgrade-locked',
  'crew-browse', 'crew-hired', 'crew-parts', 'ledger-default', 'ledger-cash', 'ledger-routes',
  'work-idle', 'work-loadstart', 'work-loading', 'work-returning', 'work-ready', 'work-blocked', 'work-repair',
  'repair-fault', 'repair-isolate', 'repair-spare', 'repair-retest', 'repair-done', 'repair-bypass', 'repair-crew',
  'unload-approach', 'unload-carry', 'unload-final', 'unload-done', 'unload-blocked', 'helm-relay', 'map'];
const M298 = ['order-browse', 'order-ready', 'order-taken', 'work-loadstart'];
const AT720 = ['order-browse', 'order-ready', 'order-taken', 'work-loadstart', 'trade-qty', 'trade-medicine', 'upgrade-browse', 'crew-parts', 'repair-isolate', 'repair-spare', 'work-loading', 'trade-retry', 'fly-fault',
  'unload-approach', 'unload-carry', 'unload-final', 'unload-blocked'];
const LONG = ['fly-external', 'dock-helm', 'trade-quote', 'order-ready', 'repair-fault', 'helm-relay', 'unload-carry'];
// unloading timeline frames: per job the empty run to fetch, the loaded run into storage, the empty return (seconds, WayfarerCargo.cpp)
const UJ = .55 + 7.8 / 1.7 + .65 + 12.9 + .55 + 2.7 / 1.7, TL = [];
for (let k = 0; k < 3; k++) TL.push(k * UJ + 2.15, k * UJ + .55 + 7.8 / 1.7 + .65 + 8.5, k * UJ + .55 + 7.8 / 1.7 + .65 + 12.9 + .95);
TL.push(3 * UJ + 1);
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true }); const base = pathToFileURL(HTML).href; const errors = [];
  for (const [r, long, list] of [[1080, 0, SCENES], [720, 0, AT720], [720, 1, LONG]]) {
    const w = r === 1080 ? 1920 : 1280, h = r === 1080 ? 1080 : 720, dir = path.join(OUT, long ? '720-long' : String(r)); fs.mkdirSync(dir, { recursive: true });
    const page = await browser.newPage({ viewport: { width: w, height: h } }); page.on('pageerror', e => errors.push(String(e)));
    for (const s of list) {
      await page.goto(`${base}?scene=${s}&r=${r}&fit=0&ui=0${long ? '&long=1' : ''}`); await page.evaluate(() => document.fonts.ready); await page.waitForTimeout(260);
      await page.screenshot({ path: path.join(dir, `${s}.png`), clip: { x: 0, y: 0, width: w, height: h } });
    }
    await page.close();
  }
  {
    const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } }); page.on('pageerror', e => errors.push(String(e)));
    const dir = path.join(OUT, 'timeline'); fs.mkdirSync(dir, { recursive: true }); const frames = [];
    for (const [i, t] of TL.entries()) {
      await page.goto(`${base}?scene=unload-approach&r=1080&fit=0&ui=0&ut=${t.toFixed(3)}`); await page.evaluate(() => document.fonts.ready); await page.waitForTimeout(200);
      const f = await page.evaluate(() => { const c = job(); return { t: st.ut, sub: c.sub, ph: c.ph, left: c.left, recv: c.recv, onboard: c.onboard, departReady: !!document.querySelector('#layer .b.pri[data-act="depart"]') }; });
      frames.push({ file: `t${i}.png`, ...f }); await page.screenshot({ path: path.join(dir, `t${i}.png`) });
    }
    fs.writeFileSync(path.join(OUT, 'timeline.json'), JSON.stringify(frames, null, 1), 'utf8'); await page.close();
  }
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } }); page.on('pageerror', e => errors.push(String(e)));
  const txt = async () => (await page.textContent('#layer')).replace(/\s+/g, ' ');
  const scene = () => page.evaluate(() => st.scene);
  const open = async s => { await page.goto(`${base}?scene=${s}&r=1080&fit=0`); await page.focus('#stage'); };
  const key = async (...k) => { for (const x of k) await page.keyboard.press(x); };
  const f3Badge = () => page.evaluate(() => !!document.querySelector('.sw .tab[data-bench="work"] .badge'));
  const run = {}; let t;
  // helm in flight
  await open('fly-cockpit'); await key('F2'); run.f2InFlightIgnored = (await scene()) === 'fly-cockpit';
  await key('F3'); run.f3InFlightRepair = (await scene()) === 'work-repair';
  // the order is 4 U short; recovery 1: sell the parts (the first confirm fails to save), then take the order and start loading
  await open('order-browse'); t = await txt();
  run.orderShort = /还缺 4 U 货位，请出售自营货物或扩容/.test(t) && /余舱还缺\s*4\s*U/.test(t) && /1630/.test(t);
  await key('Enter'); run.orderShortEnterDoesNothing = (await scene()) === 'order-browse';
  await page.click('#layer [data-act="gosell"]'); t = await txt(); run.goSellQuote = (await scene()) === 'trade-quote' && /274/.test(t) && /−52/.test(t);
  await key('Enter'); t = await txt(); run.retryKeepsBalance = (await scene()) === 'trade-retry' && /保存失败，交易未成交/.test(t) && /2388/.test(t);
  await key('Enter', 'Enter'); t = await txt(); run.receipt = (await scene()) === 'trade-receipt' && /已成交：卖出 4 U，收入 274 CR/.test(t) && /2662/.test(t) && /返回委托/.test(t);
  await key('Escape'); t = await txt(); run.orderNowFits = (await scene()) === 'order-browse' && /接单后余舱\s*0\s*U/.test(t) && !/还缺/.test(t) && await page.evaluate(() => st.osel === 0);
  await key('Enter'); t = await txt();
  run.orderTaken = (await scene()) === 'order-taken' && /委托已接取，可一键装货/.test(t) && /本单预计净收入/.test(t) && /委托预留后余舱\s*0\s*U/.test(t) && !(await f3Badge());
  // taken, not loaded: the 20 U are reserved, so buying is refused and refits are locked; then 一键装货 switches to the work bench
  await key('c'); run.takenDepartReason = /委托已接取，可一键装货/.test(await txt());
  await key('1', 'ArrowDown', 'ArrowDown', 'Enter'); run.reservedBlocksBuying = /货位不足，整单委托已预留空间/.test(await txt());
  await key('3'); run.upgradeLocked = /请先完成当前委托/.test(await txt());
  await key('2', 'Enter'); t = await txt(); run.loadSwitchesToCargo = (await scene()) === 'work-loadstart' && /还要装\s*20\s*U/.test(t) && /待装货位/.test(t) && await f3Badge();
  await key('F2', '1', 'Enter'); t = await txt(); run.tradeClosedWhileLoading = (await scene()) === 'trade-browse' && /装卸进行中，请等待搬运完成/.test(t);
  await key('F1'); await key('c'); t = await txt(); run.helmBlockedReason = (await scene()) === 'dock-helm' && /还要装 20 U/.test(t);
  await key('F3'); t = await txt(); run.f3Loading = (await scene()) === 'work-loadstart' && /待装货位/.test(t);
  await key('Escape'); run.escToHelm = (await scene()) === 'dock-helm';
  // MAIN298: hatched buttons never take the order, neither by click, Enter nor a direct call; the taken order locks the others
  await open('order-browse'); const before = await page.evaluate(() => JSON.stringify([st.accepted, st.loaded, st.scene, st.bal]));
  await page.click('#layer .b.dis[data-act="none"]', { force: true }); await key('Enter');
  run.m298HatchedNoBypass = before === await page.evaluate(() => JSON.stringify([st.accepted, st.loaded, st.scene, st.bal])) && await page.evaluate(() => !document.querySelector('#layer [data-enter]'));
  run.m298GuardInCode = await page.evaluate(() => { act('accept'); act('load'); return !st.accepted && !st.loaded; });
  await open('order-taken'); await key('ArrowDown'); t = await txt();
  run.m298OthersLocked = /请先完成当前委托/.test(t) && await page.evaluate(() => document.querySelectorAll('#layer .tbl tr.mute').length === 4);
  await page.click('#layer .b.dis[data-act="none"]', { force: true }); await key('Enter');
  run.m298LockedNoBypass = await page.evaluate(() => st.accepted && !st.loaded && st.osel === 1 && st.scene === 'order-browse');
  // amounts and hold figures share one right edge: the right pane's values, and each number column of the list (text extents, not boxes)
  await open('order-ready');
  run.m298RightAligned = await page.evaluate(() => {
    const ext = e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect().right; }, flat = a => a.length > 1 && Math.max(...a) - Math.min(...a) <= 1.5;
    const panes = document.querySelectorAll('#layer .pane'), right = panes[panes.length - 1], vs = [...right.querySelectorAll('.kv .v')];
    const col = c => [...document.querySelectorAll(`#layer .tbl tr td:nth-child(${c})`)].map(ext);
    return flat(vs.map(ext)) && flat(col(3)) && flat(col(4)) && vs.every(e => getComputedStyle(e).textAlign === 'right'); });
  // 720p shows the same state as 1080p (same text, scaled layout) and no pane overflows in the MAIN298 states
  { let same = true, fits = true; const p720 = await browser.newPage({ viewport: { width: 1280, height: 720 } });
    for (const s of M298) { await page.goto(`${base}?scene=${s}&r=1080&fit=0&ui=0`); await p720.goto(`${base}?scene=${s}&r=720&fit=0&ui=0`);
      same = same && (await page.textContent('#layer')) === (await p720.textContent('#layer'));
      fits = fits && await p720.evaluate(() => [...document.querySelectorAll('#layer .pane')].every(p => p.scrollHeight <= p.clientHeight + 1 && p.scrollWidth <= p.clientWidth + 1)); }
    run.m298SameStateAt720 = same; run.m298NoOverflow = fits; await p720.close(); }
  // MAIN299: 卖配件 / 扩容 only open quotes; their way back returns to the same order with nothing sold or installed
  await open('order-browse'); await page.click('#layer [data-act="gosell"]'); const q1 = /返回委托/.test(await txt());
  await key('Escape'); t = await txt();
  run.m299SellQuoteReturns = q1 && (await scene()) === 'order-browse' && /余舱还缺\s*4\s*U/.test(t) && await page.evaluate(() => st.osel === 0 && st.held.parts === 4 && st.bal === 2388);
  await page.click('#layer [data-act="goup"]'); const q2 = /返回委托/.test(await txt()); await key('Escape'); t = await txt();
  run.m299RefitQuoteReturns = q2 && (await scene()) === 'order-browse' && /余舱还缺\s*4\s*U/.test(t) && await page.evaluate(() => st.lv.hold === 0 && st.bal === 2388);
  // recovery 2: refit the hold instead of selling
  await open('order-browse'); await page.click('#layer [data-act="goup"]'); t = await txt();
  run.goUpgrade = (await scene()) === 'upgrade-browse' && /24 → 28/.test(t) && /900/.test(t) && /1488/.test(t);
  await key('Enter'); t = await txt(); run.upgradeInstalled = (await scene()) === 'upgrade-done' && /已安装：货舱扩容 1 \/ 2，余额 1488 CR/.test(t);
  await key('2'); t = await txt(); run.orderFitsAfterRefit = /接单后余舱\s*0\s*U/.test(t) && /8\s*\/ 28 U/.test(t);
  // sell quantity: parts per unit 70 / 69 / 68 / 67, the lot cost 326 split by units
  await open('trade-browse'); await key('Enter', 'ArrowLeft', 'ArrowLeft'); t = await txt();
  run.qty2 = /139/.test(t) && /163/.test(t) && /−24/.test(t) && /剩余 163 CR 留给另外 2 U/.test(t);
  await key('ArrowLeft'); t = await txt(); run.qty1 = /70/.test(t) && /81/.test(t) && /−11/.test(t) && /剩余 245 CR 留给另外 3 U/.test(t);
  await key('ArrowLeft'); run.qtyFloor1 = /确认卖出 1 U/.test(await txt());
  await page.click('#layer [data-act="compare"]'); t = await txt(); run.compareByQty = /直达后预计 · 1 U/.test(t) && /约\s*90/.test(t) && /\+9/.test(t) && /约\s*195/.test(t) && /\+114/.test(t) && /计入温室补给 1 U/.test(t) && !/348/.test(t);
  await key('ArrowRight', 'ArrowRight', 'ArrowRight'); t = await txt(); run.compareFull = /348/.test(t) && /780/.test(t);
  // buying: medicine 4 U = 184 + 187 + 191 + 194, water 4 U = 39 + 39 + 40 + 40, food not captured, ore out of stock
  await open('trade-browse'); await key('ArrowDown', 'ArrowDown', 'ArrowDown', 'ArrowDown', 'Enter'); t = await txt();
  run.buyMedicine = (await scene()) === 'trade-quote' && /756/.test(t) && /冷链/.test(t) && /1632/.test(t);
  await key('Enter'); t = await txt(); run.buyMedicineReceipt = /已成交：买入 4 U，支付 756 CR/.test(t) && /12\s*\/ 24 U/.test(t);
  await key('Escape', 'ArrowUp', 'ArrowUp', 'Enter'); t = await txt(); run.buyWater = (await scene()) === 'trade-quote' && /158/.test(t) && /交易后余舱/.test(t);
  await key('Escape', 'ArrowDown', 'Enter'); t = await txt(); run.buyFood = (await scene()) === 'trade-quote' && /249/.test(t) && !/未取样/.test(t);
  await open('trade-browse'); await key('ArrowDown'); await page.click('#layer [data-act="buy"]'); t = await txt();
  run.oreUnavailable = (await scene()) === 'trade-unavailable' && /本站库存不足/.test(t) && /应付\s*—/.test(t);
  // hold full after loading: buying is refused with the installed reason
  await open('work-ready'); await key('F2'); await key('ArrowDown', 'ArrowDown', 'Enter'); run.holdFull = /货位不足，整单委托已预留空间/.test(await txt());
  // crew
  await open('crew-browse'); await key('Enter'); t = await txt(); run.crewHired = /轮机员已签约 · 每航程80 CR，当前待命/.test(t);
  await key('Enter'); t = await txt(); run.crewParts = /材料授权已更新/.test(t) && /已授权/.test(t) && /≤ 120/.test(t);
  await page.click('#layer [data-act="takeover"]'); run.crewTakeover = /维修由你接管/.test(await txt());
  // pump fault in flight: diagnose -> isolate -> take a spare -> replace -> retest
  await open('fly-fault'); run.faultBadge = await f3Badge() && /冷却泵故障/.test(await txt());
  await key('F3'); run.f3ToFault = (await scene()) === 'repair-fault';
  await key('Enter'); run.diag = /泵芯卡滞，请先隔离回路/.test(await txt());
  await key('Enter'); run.isolate = /回路已隔离，可更换泵芯/.test(await txt());
  await page.click('#layer [data-act="needspare"]'); run.needSpare = /需先领泵芯/.test(await txt());
  await key('Enter', 'Enter'); run.replaced = /泵芯已更换/.test(await txt());
  await key('Enter'); run.fixed = /冷却已恢复/.test(await txt()) && !(await f3Badge());
  await key('Escape'); run.fixedHelmClear = (await scene()) === 'fly-external' && !/冷却泵故障/.test(await txt());
  await open('repair-isolate'); await page.click('#layer [data-act="bypass"]'); t = await txt(); run.bypass = /推进限速 100 m\/s/.test(t) && /推进上限/.test(t);
  await key('F1'); run.bypassChip = /旁路保冷 · 推进上限 100 m\/s/.test(await txt());
  // cargo states kept from the second version
  await open('work-returning'); await key('Enter'); run.returningReason = /搬运车归位后可启航/.test(await txt());
  await open('work-ready'); await key('c'); run.readyDepartToast = /导航接管/.test(await txt());
  await open('trade-receipt'); await key('F3'); run.f3AfterTradeIdle = (await scene()) === 'work-idle' && /本次装卸/.test(await txt());
  await open('ledger-default'); t = await txt(); run.ledgerDefault = /2908/.test(t) && /2662/.test(t) && !/−246/.test(t);
  await page.click('#layer [data-act="cash"]'); run.ledgerCash = /−246/.test(await txt()); await page.click('#layer [data-act="routes"]'); run.routesApart = /3414/.test(await txt()) && /不相加/.test(await txt());
  // unloading at 远望站: the empty run to fetch -> the loaded run into storage -> the final empty return; remaining units drop when a load is stored
  await open('unload-approach'); t = await txt();
  run.unloadFetch = /空车取货/.test(t) && /还要卸\s*20\s*U/.test(t) && /待卸货位\s*3/.test(t) && await f3Badge() && await page.evaluate(() => job().target === 0 && !job().carry);
  await key('c'); run.unloadFetchReason = /还要卸 20 U/.test(await txt());
  await open('unload-carry'); t = await txt();
  run.unloadStore = /载货入库/.test(t) && /还要卸\s*12\s*U/.test(t) && /待卸货位\s*2/.test(t) && await page.evaluate(() => job().carry && job().recv === 8 && job().bays[1] === 0);
  await key('Enter'); run.unloadStoreReason = /还要卸 12 U/.test(await txt());
  await open('unload-final'); t = await txt();
  run.unloadFinal = /搬运车归位中/.test(t) && /已入库\s*20\s*U/.test(t) && await page.evaluate(() => job().ph === 'returning' && job().left === 0 && !!document.querySelector('.sw .tab[data-bench="work"] .badge svg.ico'));
  await key('c'); run.unloadFinalReason = /搬运车归位后可启航/.test(await txt());
  await key('F1'); t = await txt(); run.unloadHelm = (await scene()) === 'helm-relay' && /远望站/.test(t) && !/可以启航/.test(t);
  await key('F3'); run.unloadF3Back = (await scene()) === 'unload-final';
  await open('unload-blocked'); t = await txt(); run.unloadBlocked = /请离开货梯和搬运通道/.test(t) && /等待通道/.test(t);
  await open('unload-done'); t = await txt(); run.unloadDone = /已完成/.test(t) && !(await f3Badge()) && await page.evaluate(() => !!document.querySelector('#layer .b.pri[data-act="depart"]'));
  await key('c'); run.unloadDepart = /导航接管/.test(await txt());
  await open('unload-carry'); await key('F2'); run.unloadDockAway = /样板只做了启明港的靠港台/.test(await txt());
  // the whole queue: remaining 20 -> 12 -> 4 -> 0, each drop exactly when a load reaches storage; only the last return is final; departure only after it
  run.unloadQueue = await page.evaluate(() => {
    const seq = []; let ok = true, prev = null;
    for (let x = 0; x <= UEND + 1; x += 0.05) { const c = unloadState(x);
      if (!prev || c.left !== prev.left) seq.push(c.left);
      if (prev && c.left < prev.left && !(c.sub === 'return' && prev.sub === 'carry')) ok = false;
      if ((c.ph === 'returning' && c.k !== 2) || (c.ph === 'ready' && x < UEND)) ok = false;
      prev = c; }
    return ok && JSON.stringify(seq) === '[20,12,4,0]'; });
  // the slider scrubs the same queue
  await open('unload-approach'); await page.evaluate(() => { const s = document.getElementById('ut'); s.value = '55'; s.dispatchEvent(new Event('input')); });
  t = await txt(); run.sliderScrubs = (await scene()) === 'unload-live' && /还要卸\s*4\s*U/.test(t) && /载货入库/.test(t);
  // the reason stays 2.6 s and then clears by itself
  await open('dock-helm'); await key('c'); const t0 = /还要装 12 U/.test(await txt()); await page.waitForTimeout(2000); const t1 = /还要装 12 U/.test(await txt()); await page.waitForTimeout(900);
  run.reasonHolds26s = t0 && t1 && !/还要装 12 U/.test(await txt());
  run.stampsShown = await page.evaluate(() => !!document.querySelector('.fx'));
  const passed = Object.values(run).every(Boolean) && !errors.length;
  fs.writeFileSync(path.join(OUT, 'm298-flow-check.json'), JSON.stringify({ passed, checks: Object.keys(run).length, run, pageErrors: errors }, null, 1), 'utf8');
  console.log(JSON.stringify({ passed, checks: Object.keys(run).length, failed: Object.entries(run).filter(([, v]) => !v).map(([k]) => k), pageErrors: errors.slice(0, 5) }));
  await browser.close();
})();
