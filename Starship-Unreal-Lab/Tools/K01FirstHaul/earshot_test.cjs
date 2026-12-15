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
 await page.goto(pathToFileURL(path.join(p,'麦穗站.html')).href);
 await page.waitForSelector('canvas[data-render],#status:has-text("装配未完成")');
 if(!await page.locator('canvas[data-render]').count())throw Error((await page.locator('#status').textContent()).slice(0,250));
 let option="plain";const stem=process.argv[2]||'trial';
 assert.ok(/^[a-z0-9_-]+$/i.test(stem));
 const get=async n=>{await page.waitForTimeout(300);await page.screenshot({path:path.join(here,stem+'-'+option+'-'+n+'.png')});console.log(n,await page.locator('#readout').innerText())};
 const mode=async n=>{const btn=page.locator('[data-c="'+n+'"]');if(await btn.count())await btn.click();else await page.locator('#detail').selectOption(n);await page.waitForSelector('canvas[data-view="'+n+'"]')};
 if(process.argv[3]==='datum'){
  await page.setViewportSize({width:1108,height:1032});
  await mode('axis');await page.keyboard.press('h');await get('axis');assert.deepEqual(errors,[]);return
 }
 const steps=process.argv.slice(3);let clean=false;
 for(const n of steps.length?steps:['hide','plain','orbit','back','jetty','seat4','fan','orbit','back','jetty','seat4']){
  if(['fan','picked','plain','fit'].includes(n)){option=n;await page.locator('#recipe').selectOption(n);continue}
  if(n==='clay'||n==='paint'){await page.locator('#'+n).click();continue}
  if(n==='hide'){clean=!clean;continue}
  const [_,name,t]=n.match(/^([a-z]+)([\d.]*)$/);
  await mode(name);
  if(t)await page.locator('#scrub').evaluate((e,v)=>{e.value=v;e.dispatchEvent(new Event('input'))},t);
  await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r()))));
  if(clean)await page.keyboard.press("h");
  await get(n)
  if(clean)await page.keyboard.press("h");
 }
 assert.equal(errors.length,0)
 }finally{if(browser)await browser.close()}
}
main().catch(e=>{console.error(e.message.slice(0,450));process.exitCode=1});
