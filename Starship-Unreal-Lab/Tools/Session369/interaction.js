// Independent probes of first hire, permission separation and failed re-hire.
const [PW,EDGE,PKG,OUT]=process.argv.slice(2);
const {chromium}=require(PW),fs=require('fs'),path=require('path');
const {pathToFileURL}=require('url');
(async()=>{
 const browser=await chromium.launch({executablePath:EDGE,headless:true,args:['--disable-gpu','--disable-gpu-compositing']});
 const checks=[],errors=[];fs.mkdirSync(OUT,{recursive:true});
 const ready=p=>p.waitForFunction(()=>window.__ready&&(document.querySelector('#card .tcard')||[...document.querySelectorAll('#card img')].every(i=>i.complete&&i.naturalWidth)));
 const read=p=>p.evaluate(()=>__state());
 const check=(name,passed,detail)=>checks.push({name,passed:!!passed,detail});
 const hold=async(p,key)=>{await p.keyboard.down(key);for(let n=0;n<8;n++)await p.keyboard.down(key);await p.keyboard.up(key);await ready(p);return read(p);};
 const click=async(p,id)=>{await p.locator(`[data-t="${id}"]`).click();await ready(p);return read(p);};
 try{
  for(const h of [720,1080]){
   const open=async step=>{const p=await browser.newPage({viewport:{width:h*16/9,height:h},deviceScaleFactor:1});p.on('pageerror',e=>errors.push(String(e)));p.on('requestfailed',q=>errors.push(q.url()));await p.goto(pathToFileURL(path.resolve(PKG,'session.html')).href+`?r=${h}&card=1&step=${step}`);await ready(p);return p;};
   {
    const p=await open('t-c-crew');await p.locator('.cact').focus();await p.evaluate(()=>__failOnce());
    const a=await hold(p,'Enter');check(`${h}:focused-hire-failure`,a.step==='t-c-crew-fc'&&!a.fl.hired&&a.at==='c1'&&a.ops===1,a);
    await p.screenshot({path:path.join(OUT,`hire-failed-${h}.png`)});
    await p.locator('.cact').focus();const b=await hold(p,'Enter');check(`${h}:focused-hire-retry`,b.step==='t-c-crew-s0'&&b.fl.hired&&b.ops===2&&b.at==='c1',b);
    await p.evaluate(()=>__reopen());await ready(p);const before=await read(p);await p.locator('[data-t="act:assist"]').focus();const c=await hold(p,'Enter');
    check(`${h}:duty-switch-once`,c.step==='t-c-crew-a0'&&c.ops===before.ops+1&&c.at==='c1'&&!c.fl.authorized,c);
    await click(p,'act:parts');const d=await read(p);check(`${h}:pump-permission-not-drive-kit`,d.step==='t-c-crew-a1'&&d.at==='c1'&&!d.fl.authorized&&!d.fl.cinstalled&&!d.fl.cpaid,d);
    await p.screenshot({path:path.join(OUT,`crew-authorized-${h}.png`)});
    await click(p,'act:standby');await click(p,'act:noparts');const e=await read(p);check(`${h}:duty-revoke-no-charge`,e.step==='t-c-crew-s0'&&e.at==='c1',e);
    await click(p,'act:dismiss');const f=await read(p);check(`${h}:dismiss-employment-flag`,f.step==='t-c-crew'&&!f.fl.hired&&f.at==='c1',f);
    await p.evaluate(()=>__failOnce());const g=await click(p,'act:hire');
    check(`${h}:failed-rehire-remains-unemployed`,g.step==='t-c-crew-fc'&&!g.fl.hired&&g.at==='c1',g);
    await p.evaluate(()=>__reopen());await ready(p);const j=await read(p);check(`${h}:failed-rehire-reopen-unemployed`,j.step==='t-c-crew'&&!j.fl.hired&&j.at==='c1',j);
    await p.close();
   }
   {
    const p=await open('t-c-crew');await p.locator('.cact').dblclick();await ready(p);const a=await read(p);
    check(`${h}:hire-doubleclick-does-not-authorize`,a.step==='t-c-crew-s0'&&a.ops===1&&!a.fl.authorized&&a.log.filter(l=>l==='雇佣轮机员').length===1,a);
    await hold(p,'F3');const b=await read(p);check(`${h}:switch-work-does-not-send`,b.step==='c-equipped'&&!b.fl.authorized&&b.at==='c1',b);await p.close();
   }
   {
    const p=await open('t-c-supply');await p.evaluate(()=>__failOnce());await p.locator('.cact').focus();const a=await hold(p,'Enter');
    check(`${h}:supply-fail-no-charge`,a.step==='t-c-supply-fail'&&a.at==='c0'&&!a.fl.cbought,a);
    await p.locator('.cact').focus();const b=await hold(p,'Enter');check(`${h}:supply-retry-once`,b.step==='t-c-bought'&&b.at==='c1'&&b.fl.cbought&&b.log.filter(l=>l==='购买 1 件').length===1,b);await p.close();
   }
   // Independent continuity: use already-focused buttons, not only page-level
   // Enter. Inspect durable flags before/after failure and navigation.
   for(const layer of ['commit','checkpoint']){
    const p=await open('t-c-crew');await click(p,'act:hire');await hold(p,'F3');
    const arm=()=>p.evaluate(l=>l==='commit'?__failOnce():__failCheckpoint(),layer);
    const focusHold=async id=>{await p.locator(`[data-a="${id}"], [data-t="${id}"]`).focus();return hold(p,'Enter');};
    const hot=async id=>{await p.locator(`[data-a="${id}"]`).click();await ready(p);return read(p);};
    const equalFlags=(a,b)=>JSON.stringify(a.fl)===JSON.stringify(b.fl);
    let before=await read(p);await arm();let s=await focusHold('act:dispatch');
    check(`${h}:${layer}:focused-dispatch-failure`,equalFlags(before,s)&&!s.fl.requested&&s.at===before.at,s);
    await hold(p,'F2');await hold(p,'F3');await p.evaluate(()=>__reopen());s=await read(p);
    check(`${h}:${layer}:failure-navigation-reopen-no-dispatch`,s.step==='c-equipped'&&!s.fl.requested,s);
    await p.locator('[data-a="act:dispatch"]').dblclick();await ready(p);s=await read(p);
    check(`${h}:${layer}:dispatch-retry-once`,s.fl.requested&&!s.fl.authorized&&s.log.filter(x=>x==='派轮机员修右推进').length===1,s);
    before=s;await arm();s=await focusHold('act:cancel');
    check(`${h}:${layer}:focused-cancel-failure`,equalFlags(before,s)&&s.fl.requested&&s.at===before.at,s);
    await p.evaluate(()=>__reopen());s=await read(p);
    check(`${h}:${layer}:cancel-failure-reopen-keeps-request`,s.step==='c-arrived'&&s.fl.requested,s);
    s=await hot('act:cancel');check(`${h}:${layer}:cancel-retry-once`,!s.fl.requested&&s.log.filter(x=>x==='撤回派工').length===1,s);
    await hot('act:dispatch');before=await read(p);await arm();s=await focusHold('act:authorize');
    check(`${h}:${layer}:focused-authorize-failure`,equalFlags(before,s)&&!s.fl.authorized&&s.fl.requested&&s.at===before.at,s);
    await p.evaluate(()=>__reopen());s=await read(p);
    check(`${h}:${layer}:authorize-failure-reopen-no-job`,!s.fl.authorized&&s.fl.requested&&s.step==='c-arrived',s);
    await p.locator('[data-a="act:authorize"]').dblclick();await ready(p);s=await read(p);
    check(`${h}:${layer}:authorize-retry-once`,s.fl.authorized&&!s.fl.requested&&s.log.filter(x=>x==='授权使用抢修包').length===1,s);
    before=s;await p.evaluate(()=>__failWorker());await p.evaluate(()=>__next());await ready(p);s=await read(p);
    check(`${h}:${layer}:worker-failure-keeps-reservation`,s.step==='c-bypass-wfail'&&equalFlags(before,s)&&!s.fl.cinstalled&&s.at==='c2',s);
    await p.screenshot({path:path.join(OUT,`worker-failed-${layer}-${h}.png`)});
    s=await focusHold('act:crewretry');check(`${h}:${layer}:worker-retry-once`,s.step==='c-patched'&&s.fl.cinstalled&&s.log.filter(x=>x==='重试保存').length===1,s);
    await p.close();
   }
  }
 }finally{await browser.close();}
 const result={task:'MAIN369',passed:checks.every(c=>c.passed)&&!errors.length,checks,errors,gpuDisabled:true,osInput:false};
 fs.writeFileSync(path.join(OUT,'independent.json'),JSON.stringify(result,null,2));console.log(JSON.stringify({checks:checks.length,passed:result.passed,findings:checks.filter(c=>!c.passed)}));if(!result.passed)process.exitCode=1;
})().catch(e=>{console.error(e);process.exitCode=1;});
