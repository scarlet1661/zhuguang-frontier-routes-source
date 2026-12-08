// Verify feedback in the player-facing card, not only __state().log.
const [PW,EDGE,PKG,OUT]=process.argv.slice(2);
const {chromium}=require(PW),fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
(async()=>{
 const browser=await chromium.launch({executablePath:EDGE,headless:true,args:['--disable-gpu','--disable-gpu-compositing']});
 const rows=[];
 try {
  for(const h of [720,1080]) {
   for(const step of ['b4-unloading','b4-offbay','b4-first','b4-returning','b4-done','b4-yard']) {
    const p=await browser.newPage({viewport:{width:h*16/9,height:h},deviceScaleFactor:1});
    await p.goto(pathToFileURL(path.join(PKG,'session.html')).href+`?r=${h}&card=1&step=${step}`);
    await p.waitForFunction(()=>window.__ready);
    const before=await p.locator('#card').innerText();
    const stateBefore=await p.evaluate(()=>__state());
    const key=step==='b4-done'?'F2':step==='b4-yard'?'5':'c';
    if(step==='b4-returning')await p.screenshot({path:path.join(OUT,`returning-${h}-before.png`)});
    await p.keyboard.press(key);
    const after=await p.locator('#card').innerText();
    const stateAfter=await p.evaluate(()=>__state());
    const feedback=await p.locator('.ctoast').allTextContents();
    if(step==='b4-returning')await p.screenshot({path:path.join(OUT,`returning-${h}-after.png`)});
    let expired=null; if(key==='c'){await p.waitForTimeout(2750);expired=(await p.locator('.ctoast').count())===0;}


    rows.push({height:h,step,key,before,after,stateBefore,stateAfter,feedback,expired,playerCardChanged:before!==after,
      sidePanelVisible:await p.locator('#side').isVisible()});
    await p.close();
   }
  }
  fs.writeFileSync(path.join(OUT,'visible-feedback.json'),JSON.stringify({cpuOnly:true,osInput:false,gpuDisabled:true,rows},null,2));
  console.log(JSON.stringify(rows.map(r=>({height:r.height,step:r.step,key:r.key,cardChanged:r.playerCardChanged,after:r.stateAfter.step,log:r.stateAfter.log}))));
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
