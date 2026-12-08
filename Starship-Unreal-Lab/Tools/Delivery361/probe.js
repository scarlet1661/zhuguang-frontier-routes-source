// Independent keyboard/revisit probes, using only headless page-local input.
const [PW, EDGE, PACKAGE, OUT] = process.argv.slice(2);
const {chromium} = require(PW);
const fs = require('fs');
const path = require('path');
const {pathToFileURL} = require('url');
(async () => {
  const browser = await chromium.launch({executablePath: EDGE, headless: true,
    args: ['--disable-gpu', '--disable-gpu-compositing']});
  const rows = [];
  try {
    for (const height of [720, 1080]) {
      const page = await browser.newPage({viewport: {width:height*16/9,height},deviceScaleFactor:1});
      const errors = [];
      page.on('pageerror', e => errors.push(String(e)));
      await page.goto(pathToFileURL(path.join(PACKAGE, 'session.html')).href + `?r=${height}&card=1&step=b4-arrive`);
      await page.waitForFunction(() => window.__ready);
      const state = () => page.evaluate(() => __state());
      const deliveries = s => s.log.filter(x => x === '交付并卸货').length;
      await page.locator('#card .cact').focus();
      await page.keyboard.down('Enter');
      for (let i=0;i<16;i++) await page.keyboard.down('Enter');
      await page.keyboard.up('Enter');
      const afterHold = await state();
      await page.keyboard.press('c');
      const afterBlockedC = await state();
      // The author explicitly uses a timeline action here; this is not a simulation of unloading.
      await page.evaluate(() => __next());
      const done = await state();
      await page.keyboard.press('F2');
      const afterF2 = await state();
      if (afterF2.step === 'b4-done') await page.locator('#card .cact').click();
      await page.waitForFunction(() => __state().step === 'b4-yard');
      for (let i=0;i<3;i++) {
        await page.locator('[data-a="nav:账本"]').click();
        await page.keyboard.press('F3');
        await page.locator('#card .cact').click();
      }
      const revisited = await state();
      const checks = {
        focusedHeldEnterCommitsOnce: afterHold.step === 'b4-unloading' && deliveries(afterHold) === 1,
        busyCDoesNotDepartOrCommit: afterBlockedC.step === afterHold.step && afterBlockedC.ops === afterHold.ops,
        timelineKeepsSettlementOnce: done.step === 'b4-done' && deliveries(done) === 1,
        yardLedgerF3RevisitNoExtraSettlement: revisited.step === 'b4-yard' && deliveries(revisited) === 1,
        noPageErrors: errors.length === 0,
      };
      rows.push({height,checks,afterHold,afterBlockedC,done,afterF2,revisited,errors,
        observations:{doneF2KeySupported:afterF2.step === 'b4-yard',
          busyCProvidesReason:afterBlockedC.log.length>afterHold.log.length}});
      await page.close();
    }
    fs.writeFileSync(OUT,JSON.stringify({passed:rows.every(r=>Object.values(r.checks).every(Boolean)),
      gpuDisabled:true,osInput:false,checks:rows.reduce((n,r)=>n+Object.keys(r.checks).length,0),rows},null,2));
    console.log(JSON.stringify(rows.map(r=>({height:r.height,checks:r.checks,observations:r.observations}))));
    if (!rows.every(r=>Object.values(r.checks).every(Boolean))) process.exitCode=1;
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
