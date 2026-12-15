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
 await page.goto(pathToFileURL(path.join(p,'地面港.html')).href);
 await page.waitForSelector('canvas[data-render],#status:has-text("装配未完成")');
 if(!await page.locator('canvas[data-render]').count())throw Error((await page.locator('#status').textContent()).slice(0,250));
 const mark=process.argv[2]||'land';
 assert.ok(/^[a-z0-9_-]+$/i.test(mark));
 await page.keyboard.press("h");
 for(const port of ['agri','mine']){
   if(port==='mine'&&process.argv[3]==='overcast')continue;
   await page.keyboard.press('h');await page.locator('#'+port).click();await page.keyboard.press('h')
   for(const name of process.argv.slice(3)){
     assert.ok(['overcast','glide','valley','low','person','mill','slope','above','goods','shadow','compare'].includes(name));
     await page.keyboard.press("h");await page.locator('#'+name).click();await page.keyboard.press("h");
     await page.waitForTimeout(280);
     await page.screenshot({path:path.join(here,mark+'-'+port+'-'+name+'.png')});
   }
 }
 const old=await page.locator('canvas').getAttribute('data-render');
 await page.reload();await page.waitForSelector("canvas[data-render='"+old+"']");
 console.log(old,'restored');
 assert.equal(errors.length,0)
 }finally{if(browser)await browser.close()}
}
main().catch(e=>{console.error(e.message.slice(0,450));process.exitCode=1});
