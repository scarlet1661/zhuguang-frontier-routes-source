// Exercise the frozen author sample using Chromium input events and an isolated profile.
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const [pw, edge, sample, report, scope] = process.argv.slice(2);
const {chromium} = require(path.resolve(pw));

async function run() {
  const browser = await chromium.launch({executablePath:edge, headless:true,
    args:['--disable-gpu', '--disable-background-networking']});
  const results = [];
  try {
    for (const height of [720, 1080]) {
      const page = await browser.newPage({viewport:{width:height*16/9, height}});
      const url = pathToFileURL(path.resolve(sample)).href + '?r=' + height;
      const open = async (card=true) => {
        await page.goto(url + (card?'&card=1':''));
        await page.waitForFunction(() => window.__ready && document.querySelector('#card img').naturalWidth);
      };
      const observed = () => page.evaluate(() => {
        const {step,nav,contract,hots,focus} = window.__state();
        return {step,nav,contract,hots,focus};
      });
      const check = async (name,step,nav, extra = () => true) => {
        const s = await observed();
        results.push({height,name,expected:{step,nav},observed:s,passed:s.step===step && s.nav===nav && extra(s)});
      };
      const key = k => page.keyboard.press(k);
      const click = id => page.locator('#card [data-a="'+id+'"]').click();
      if (scope==='missing-price') {
        for (const source of ['own','port']) for (const input of ['click','Enter']) {
          await page.goto(url+'&step=k3-yard');
          await page.waitForFunction(()=>window.__ready);
          await page.locator('#bNext').click();
          if(source==='port') await click('yswitch');
          await page.locator('#bFail[aria-pressed="true"]').click();
          const button=page.locator('#card [data-a="yconfirm"]');
          const before=await page.evaluate(()=>window.__state());
          if(await button.isEnabled()) {
            if(input==='click') await button.click();
            else { await button.focus(); await key('Enter'); }
          }
          const after=await page.evaluate(()=>window.__state());
          results.push({height,source,input,before:before.yard,after:after.yard,
            from:before.step,to:after.step,expected:'missing quote keeps offer open and writes nothing',
            passed:after.step===before.step && JSON.stringify(before.yard)===JSON.stringify(after.yard)});
        }
        await page.close();
        continue;
      }
      await open(false);
      await key('c'); await check('default offer', 'k2-contract','石脊矿港');
      await click('near'); await key('c');
      await check('divert, keep signed destination','k3-near','远望站',s=>s.contract==='石脊矿港');
      await key('x'); await check('manual keeps diversion','k4-manual','远望站');
      await key('c'); await check('resume without reopening offer','k5-resumed','远望站');
      await page.locator('#bNext').click();
      await check('sample arrives without unloading','k6-docked','石脊矿港',s=>s.hots.join()==='depart');
      await key('c'); await check('depart for signed destination','k7-contract','石脊矿港');
      await open(); await key('c'); await key('c');
      await check('two distinct presses keep contract','k7-contract','石脊矿港');
      await open();
      await page.keyboard.down('c'); await page.keyboard.down('c'); await page.keyboard.up('c');
      await check('one held C must keep chooser open','k2-contract','石脊矿港');
      await open(); await key('c'); await key('Tab'); await key('Tab'); await key('Enter');
      await check('keyboard selection retains focus on yard','k2-yard','石脊矿港',s=>s.focus==='yard');
      await key('Tab');
      await check('tab advances from selected yard to next row','k2-yard','石脊矿港',s=>s.focus==='contract');
      await key('c'); await check('yard selection navigates to haven','k3-yard','启明港');
      if ((await observed()).hots.includes('brake')) {
        await key('x');
        await check('yard manual keeps haven and signed port','k4-yard','启明港',s=>s.contract==='石脊矿港');
        await key('c');
        await check('yard resumed navigation keeps haven','k5-yard','启明港',s=>s.contract==='石脊矿港');
      }
      if(scope==='yard') {
        for(const source of ['own','port']) {
          await page.goto(url+'&step=k3-yard');
          await page.waitForFunction(()=>window.__ready);
          await page.locator('#bNext').click();
          if(source==='port')await click('yswitch');
          const readYard=()=>page.evaluate(()=>window.__state().yard);
          const before=await readYard();
          await click('yconfirm');
          const failed=await readYard();
          await check('failed '+source+' quote leaves inventory and books intact','y-fail-'+source,'石脊矿港',
            s=>s.hots.includes('yretry') && failed.kits===before.kits && !failed.charges && !failed.ledger);
          await click('yretry');
          const done=await readYard();
          await key('Enter');await key('Enter');
          const replay=await readYard();
          await check('retry '+source+' posts a single entry','y-done-'+source,'石脊矿港',
            ()=>done.ledger===1 && done.charges===1 && done.kits===before.kits-(source==='own'?1:0) &&
              replay.writes===done.writes && replay.ledger===1 && replay.kits===done.kits);
        }
      }
      await page.close();
    }
  } finally { await browser.close(); }
  fs.mkdirSync(path.dirname(report),{recursive:true});
  fs.writeFileSync(report, JSON.stringify({sample:fs.realpathSync(sample), results},null,2));
  for (const row of results.filter(x=>!x.passed)) {
    console.log(row.height, row.name || (row.source+' '+row.input), row.observed || (row.from+' -> '+row.to));
  }
  if(results.some(x=>!x.passed)) process.exitCode = 1;
}
run().catch(e=>{console.error(e);process.exitCode=2});
