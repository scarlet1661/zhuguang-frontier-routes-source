// Independent input checks for MAIN364; headless CPU browser, no OS input.
const [PW,EDGE,PKG,OUT]=process.argv.slice(2);
const {chromium}=require(PW),fs=require('fs'),path=require('path');
const {pathToFileURL}=require('url');
(async()=>{
 const browser=await chromium.launch({executablePath:EDGE,headless:true,args:['--disable-gpu','--disable-gpu-compositing']});
 const checks=[],errors=[];fs.mkdirSync(OUT,{recursive:true});
 const read=p=>p.evaluate(()=>__state());
 const ready=p=>p.waitForFunction(()=>window.__ready&&(document.querySelector('#card .tcard')||[...document.querySelectorAll('#card img')].every(i=>i.complete&&i.naturalWidth)));
 const check=(name,passed,detail,blocking=true)=>checks.push({name,passed:!!passed,blocking,detail});
 const hold=async(p,key)=>{await p.keyboard.down(key);for(let n=0;n<8;n++)await p.keyboard.down(key);await p.keyboard.up(key);await ready(p);return read(p);};
 try{
  for(const h of [720,1080]){
   const open=async (step,card=true)=>{const p=await browser.newPage({viewport:{width:h*16/9,height:h},deviceScaleFactor:1});p.on('pageerror',e=>errors.push(String(e)));p.on('requestfailed',q=>errors.push(q.url()));await p.goto(pathToFileURL(path.resolve(PKG,'session.html')).href+`?r=${h}&card=${card?1:0}&step=${step}`);await ready(p);return p;};
   {
    const p=await open('p-supply');await p.evaluate(()=>__failOnce());await p.locator('[data-a="act:buy"]').focus();
    const a=await hold(p,'Enter');check(`${h}:focused-purchase-failure`,a.step==='p-retry'&&!a.fl.bought&&a.ops===1,a);
    await p.locator('[data-a="act:buy"]').focus();const b=await hold(p,'Enter');check(`${h}:focused-purchase-retry`,b.step==='p-equipped'&&b.fl.bought&&b.ops===2,b);
    await p.evaluate(()=>__reopen());await p.keyboard.press('Enter');await ready(p);await p.keyboard.press('Escape');await ready(p);const c=await read(p);
    check(`${h}:purchase-after-reopen-and-return`,c.step==='p-equipped'&&c.fl.bought&&c.log.filter(l=>l==='购买 1 件').length===1,c);await p.close();
   }
   {
    const p=await open('t-self');const b=p.locator('.cact').first();await b.dblclick();await ready(p);const a=await read(p);
    check(`${h}:double-click-isolate-not-bypass`,a.step==='t-self2'&&!a.fl.installed&&a.ops===1,a);
    await p.locator('.cact').focus();const c=await hold(p,'Enter');check(`${h}:focused-bypass-once`,c.step==='p-patched'&&c.fl.installed&&c.ops===2,c);await p.close();
   }
   {
    const p=await open('c-console');await p.locator('[data-a="dev:1"]').dblclick();await ready(p);const a=await read(p);
    check(`${h}:double-click-takeover-not-install`,a.step==='c-taken'&&a.fl.takenover&&!a.fl.cinstalled&&a.ops===1,a);
    const b=await hold(p,'1');check(`${h}:takeover-install-once`,b.step==='c-patched'&&b.fl.cinstalled&&b.ops===2,b);await p.close();
   }
   {
    const p=await open('t-arrive');await p.locator('.cact').focus();const a=await hold(p,'Enter');
    check(`${h}:focused-delivery-once`,a.step==='t-unload'&&a.fl.paid&&a.ops===1,a);
    const b=await hold(p,'5');check(`${h}:unload-ledger-advertised-digit`,b.step==='l-settled'&&b.fl.paid&&b.ops===2,b);
    if(b.step==='t-unload')await p.locator('.cact').click();await ready(p);await p.evaluate(()=>__reopen());const c=await read(p);
    check(`${h}:ledger-click-and-reopen-no-repay`,c.step==='l-settled'&&c.fl.paid&&c.log.filter(l=>l==='交付并卸货').length===1,c);await p.close();
   }
   {
    const p=await open('t-crew-depart',false);await p.evaluate(()=>__next());await ready(p);
    await p.evaluate(()=>__failOnce());await p.locator('.cact').focus();const a=await hold(p,'Enter');
    check(`${h}:crew-focused-delivery-failure`,a.step==='t-crew-fail'&&!a.fl.cpaid&&a.at==='c5'&&a.ops===1,a);
    await p.evaluate(()=>__reopen());await ready(p);let b=await read(p);
    check(`${h}:crew-failure-reopen`,b.step==='t-crew-arrive'&&!b.fl.cpaid&&b.at==='c5'&&b.src.includes('示意'),b);
    const beforeRetry=b.ops;await p.locator('.cact').focus();b=await hold(p,'Enter');
    check(`${h}:crew-focused-retry-once`,b.step==='t-crew-unload'&&b.fl.cpaid&&!b.fl.paid&&b.at==='c6'&&b.ops===beforeRetry+1,b);
    const c=await hold(p,'5');check(`${h}:crew-unload-digit5`,c.step==='c-ledger'&&c.at==='c6'&&c.ops===beforeRetry+2,c);
    await p.locator('[data-a="hist"]').click();await ready(p);let d=await read(p);
    check(`${h}:crew-history`,d.step==='c-history'&&d.at==='c6',d);
    await p.evaluate(()=>__reopen());await ready(p);d=await hold(p,'Enter');
    check(`${h}:crew-reopen-no-extra-settlement`,d.step==='c-ledger'&&d.at==='c6'&&d.src.includes('示意')&&d.log.filter(l=>l==='交付并卸货').length===1&&!d.fl.paid,d);await p.close();
   }
  }
 }finally{await browser.close();}
 const result={task:'MAIN366',passed:checks.every(c=>c.passed)&&!errors.length,blockingPassed:checks.filter(c=>c.blocking).every(c=>c.passed)&&!errors.length,checks,errors,cpuOnly:true,gpuDisabled:true,osInput:false};
 fs.writeFileSync(path.join(OUT,'independent.json'),JSON.stringify(result,null,2));console.log(JSON.stringify({checks:checks.length,passed:result.passed,blockingPassed:result.blockingPassed,findings:checks.filter(c=>!c.passed)}));if(!result.blockingPassed)process.exitCode=1;
})().catch(e=>{console.error(e);process.exitCode=1;});
