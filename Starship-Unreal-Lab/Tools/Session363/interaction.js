// Independent player-facing checks; CPU-only browser, no OS input or game launch.
const [PW, EDGE, PKG, OUT] = process.argv.slice(2);
const {chromium} = require(PW), fs = require('fs'), path = require('path');
const {pathToFileURL} = require('url');
(async () => {
 const browser = await chromium.launch({executablePath:EDGE,headless:true,args:['--disable-gpu','--disable-gpu-compositing']});
 const checks=[], faults=[];fs.mkdirSync(OUT,{recursive:true});
 const record=(name,pass,detail)=>checks.push({name,passed:!!pass,detail});
 const ready=async p=>{await p.waitForFunction(()=>window.__ready);await p.locator('#card img').evaluate(i=>i.complete&&i.naturalWidth>0 || new Promise((ok,no)=>{i.onload=ok;i.onerror=no;}));};
 const state=p=>p.evaluate(()=>__state());
 const hold=async(p,key)=>{await p.keyboard.down(key);for(let i=0;i<7;i++)await p.keyboard.down(key);await p.keyboard.up(key);await ready(p);};
 try {
  for(const h of [720,1080]) {
   const open=async step=>{const p=await browser.newPage({viewport:{width:h*16/9,height:h},deviceScaleFactor:1});p.on('pageerror',e=>faults.push(String(e)));p.on('requestfailed',q=>faults.push(q.url()));await p.goto(pathToFileURL(path.join(PKG,'session.html')).href+`?r=${h}&card=1&step=${step}`);await ready(p);return p;};
   {
    const p=await open('b4-yard');await hold(p,'5');const s=await state(p);
    record(`${h}:N362-01`,s.step==='b4-ledger'&&s.ops===1&&s.img===`player/dv-ledger-${h}.png`,s);
    await p.keyboard.press('7');const t=await state(p);record(`${h}:yard-return`,t.step==='b4-yard'&&t.ops===2,t);await p.close();
   }
   {
    const p=await open('b4-done');await p.keyboard.press('5');const a=await state(p);await hold(p,'F2');const b=await state(p);
    record(`${h}:F2-only-once`,a.step==='b4-done'&&a.ops===0&&b.step==='b4-yard'&&b.ops===1,{a,b});await p.close();
   }
   for(const [step,img,plain] of [
    ['b4-unloading','dv-unloading-why','d-dv-unloading'],
    ['b4-offbay','dv-in-transit','d-dv-in-transit'],
    ['b4-returning','dv-returning-why','d-dv-returning']]) {
    const p=await open(step);const before=await state(p);await hold(p,'c');const during=await state(p);
    if(step==='b4-returning')await p.screenshot({path:path.join(OUT,`returning-${h}.png`)});
    await p.waitForTimeout(2800);await ready(p);const after=await state(p);
    record(`${h}:${step}-visible-expiring`,during.img===`player/${img}-${h}.png`&&after.img===`player/${plain}-${h}.png`&&during.ops===before.ops&&after.ops===before.ops&&!await p.locator('#side').isVisible(),{before,during,after});
    await p.close();
   }
   {
    const p=await open('b4-first');const before=await state(p);await hold(p,'c');const line=await p.locator('#card .ctoast').innerText();const during=await state(p);
    await p.screenshot({path:path.join(OUT,`first-received-${h}.png`)});await p.waitForTimeout(2800);const after=await state(p);
    record(`${h}:first-rule-reason`,line==='还要卸 4 U。'&&(await p.locator('#card .ctoast').count())===0&&before.ops===during.ops&&before.ops===after.ops&&after.step==='b4-first',{line,ops:after.ops,source:'Rules-based browser presentation, not a new Shipping keypress'});await p.close();
   }
  }
 } finally {await browser.close();}
 const result={task:'MAIN363',passed:checks.every(x=>x.passed)&&faults.length===0,checks,faults,cpuOnly:true,osInput:false,gpuDisabled:true};
 fs.writeFileSync(path.join(OUT,'independent.json'),JSON.stringify(result,null,2));
 console.log(JSON.stringify({passed:result.passed,checks:checks.length,faults}));if(!result.passed)process.exitCode=1;
})().catch(e=>{console.error(e);process.exitCode=1;});
