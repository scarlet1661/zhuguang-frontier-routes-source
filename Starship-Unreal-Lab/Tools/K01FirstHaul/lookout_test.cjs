// Browser integration test only. One ephemeral headless context, no user profile.
const {chromium}=require(process.env.ZG_PLAYWRIGHT||'playwright');
const path=require('path'),fs=require('fs'),{pathToFileURL}=require('url');
const lab=path.resolve(__dirname,'../..'),p=path.join(lab,'Builds','美术台');
const here=path.join(lab,'Automation','Evidence','K01FirstHaul','lookout');
const assert=require('node:assert/strict');
async function main(){
 let browser;
 try{
 const opt={headless:true,args:['--no-first-run','--disable-background-networking','--disable-sync','--no-default-browser-check','--disable-extensions','--no-proxy-server','--disable-component-update','--use-angle=swiftshader','--enable-unsafe-swiftshader']};
 if(process.platform==='win32')opt.executablePath=path.join(process.env['ProgramFiles(x86)'],'Microsoft/Edge/Application/msedge.exe');
 browser=await chromium.launch(opt);
 const page=await browser.newPage({viewport:{width:1536,height:864},acceptDownloads:false,offline:true});
 const errors=[];
 page.on('pageerror',e=>{errors.push(e.message);console.log(String(e).slice(0,260))});
 page.on('console',m=>{if(m.type()==='error'){errors.push(m.text());console.log(m.text().slice(0,340))}});
 page.setDefaultTimeout(30000);
 await page.goto(pathToFileURL(path.join(p,'远望站.html')).href);
 await page.waitForSelector('canvas[data-render],#status:has-text("装配未完成")');
 if(!await page.locator('canvas[data-render]').count())throw Error((await page.locator('#status').textContent()).slice(0,250));
 const stem=process.argv[2]||'trial';
 assert.ok(/^[a-z0-9_-]+$/i.test(stem));
 const get=async n=>{await page.waitForTimeout(300);await page.screenshot({path:path.join(here,stem+'-'+n+'.png')});console.log(n,await page.locator('#readout').innerText())};
 const mode=async n=>{await page.locator('[data-c="'+n+'"]').click();await page.waitForSelector('canvas[data-view="'+n+'"]')};
 if(process.argv[3]==='datum'){
  await page.setViewportSize({width:1108,height:1032});
  await mode('axis');await page.keyboard.press('h');await get('axis');assert.deepEqual(errors,[]);return
 }
 if(['mount','wing'].includes(process.argv[3])){
  const shoulder=process.argv[3]==='wing';
  for(const [name,x,sign] of shoulder?[['cheek',-153,1],['depot',153,-1]]:[['bracket',-60,1],['pipe',-116,-1]]) {
   await page.evaluate(([x,sign,shoulder])=>window.addEventListener('pagehide',()=>localStorage.setItem('ZG.YW.viewer',JSON.stringify({view:'jamb',paint:true,elapsed:0,oblique:false,playRate:1,...(shoulder?{target:[x,10,-45],camera:[x-sign*56,19,-129],paint:sign<0}:{target:[x,8.3,-51.8],camera:[x-sign*5.3,5.7,-59.7]})})),{once:true}),[x,sign,shoulder]);
   await page.reload();await page.waitForSelector('canvas[data-view="jamb"]');await get(name)
  }
  assert.deepEqual(errors,[]);return
 }
 if(process.argv[3]==='detail'){
   for(const a of process.argv.slice(4)){
    await page.selectOption('#detail',a);await page.waitForSelector('canvas[data-view="'+a+'"]');await get(a)
   }assert.deepEqual(errors,[]);return
 }
 if(process.argv[3]==='web'){
    await mode('jetty');await get('dock');
    await mode('register');await page.locator('#scrub').fill('0');await get('uniform');
    await mode('seat');await page.locator('#scrub').fill('11.5');await get('close');
    assert.deepEqual(errors,[]);return
 }
 if(process.argv[3]==='transfer'){
  for(const [view,u] of [['scale',8],['smallload',4]]){
   await mode(view);assert.equal(+await page.locator('#scrub').getAttribute('max'),5);
   for(const t of [.2,2.2,4.9]){await page.locator('#scrub').fill(String(t));await get(view+Math.round(10*t));assert((await page.locator('#readout').textContent()).includes('台面 '+(t<1?u:0)+' U'))}
  }
  assert.deepEqual(errors,[]);return
 }
 if(process.argv[3]==='desk'){
    await mode('scale');await get('scale');assert.deepEqual(errors,[]);return
 }
 if(process.argv[3]==='hoist'){
   await mode('freight');assert.equal(+await page.locator('#scrub').getAttribute('max'),256);
   for(const t of [0,8,12.75,18,32,56,67,118]){await page.locator('#scrub').fill(String(t));await get('lift'+t)}
   assert.deepEqual(errors,[]);return
 }
 if(process.argv[3]==='landing'){for(const name of ['steps','walk','hall','landing','scale','freight']){await mode(name);await get(name)}assert.deepEqual(errors,[]);return}
 if(process.argv[3]!=='refresh'){
 await mode('scale');await get('scale');await mode('orbit');
 await get('front');await mode('axis');await get('axis');await mode('plan');await get('plan');
 await mode('back');await page.locator('#clay').click();await page.waitForSelector('[data-paint=clay]');await get('aft');
 await page.locator('#paint').click();
 if(process.argv[3]==='short'){
  await mode('seat');await page.locator('#scrub').fill('0.12');await get('far');
  await page.locator('#scrub').fill('2.62');await get('pilot');
  await page.locator('#scrub').fill('5.4');await get('sweep');
  assert.deepEqual(errors,[]);return
 }
 await mode('jetty');await get('dock');
 await mode('register');await page.locator('#scrub').fill('0');await get('uniform');
 const max=Number(await page.locator('#scrub').getAttribute('max'));
 await page.locator('#scrub').fill((max/2).toFixed(2));await get('travel');
 assert.match(await page.locator('#readout').innerText(),/7\.1 m/);
 await page.locator('#scrub').fill(max.toFixed(2));await get('open');
 assert.match(await page.locator('#readout').innerText(),/14\.2 m/);
 await mode('seat');await page.locator('#scrub').fill('0.12');await get('far');
 await page.locator('#scrub').fill('2.62');await get('pilot');
 await page.locator('#scrub').fill('11.5');await get('close');
 await page.locator('#play').click();await page.waitForTimeout(1050);await page.locator('#play').click();
 assert.ok(Number(await page.locator('#scrub').inputValue())>11.5);
 }
 await mode('orbit');await page.mouse.move(730,425);await page.mouse.down();await page.mouse.move(831,480,{steps:7});await page.mouse.up();
 await page.waitForTimeout(470);
 const saved=await page.evaluate(()=>JSON.parse(localStorage.getItem('ZG.YW.viewer')));
 const feed=JSON.parse(fs.readFileSync(path.join(p,'version.js'),'utf8').trim().slice('window.onEdition('.length,-2));
 // Model the next version.js until reverted. Otherwise its regular 2500 ms
 // poll can restore the old digest before a slow software frame is painted.
 await page.evaluate(async v=>{
   const publish=window.onEdition;
   window.onEdition=d=>publish({...d,assembly:'swap-preview'});
   window.resumeEdition=()=>{window.onEdition=publish;return publish(v)};
   await window.onEdition(v);
 },feed);
 await page.waitForSelector('canvas[data-render="swap-preview"]');
 await page.evaluate(()=>window.resumeEdition());
 await page.waitForSelector('canvas[data-render="'+feed.assembly+'"]');
 await page.reload();await page.waitForSelector('canvas[data-render]');
 const next=await page.evaluate(()=>JSON.parse(localStorage.getItem('ZG.YW.viewer')));
 assert.deepEqual(saved.camera,next.camera);assert.equal(saved.elapsed,next.elapsed);assert.deepEqual(errors,[]);
 console.log('Read-only local 3D OK');
 }finally{if(browser)await browser.close()}
}
main().catch(e=>{console.error(e.message.slice(0,450));process.exitCode=1});
