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
 await page.goto(pathToFileURL(path.join(p,'红隼.html')).href);
 await page.waitForSelector('canvas[data-render],#status:has-text("装配未完成")');
 if(!await page.locator('canvas[data-render]').count())throw Error(await page.locator('#status').textContent());
 const [stamp,names,...views]=process.argv.slice(2);
 for(const k of names.split('+'))for(const code of views){
    const [q,mode='paint',step='0']=code.split('.');
    const save=path.join(here,stamp+'-'+k+'-'+code+'.png');
    await page.evaluate(async ([k,q,mode,step])=>{document.body.classList.add('bare');await window.drydock(k,q,mode==='clay',mode==='sunset',+step)},[k,q,mode,step]);
    await page.waitForSelector('canvas[data-render^="'+k+'-'+q+'-"]');
    await page.screenshot({path:save});console.log(path.basename(save))
 }
 const old=await page.locator('canvas').getAttribute('data-render');
 await page.reload();await page.waitForSelector("canvas[data-render='"+old+"']");
 console.log(old,'restored');
 assert.equal(errors.length,0)
 }finally{if(browser)await browser.close()}
}
main().catch(e=>{console.error(e.message.slice(0,450));process.exitCode=1});
