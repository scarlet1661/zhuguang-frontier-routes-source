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
 const data=JSON.parse(fs.readFileSync(path.join(here,process.argv[2]+'.json'),'utf8'));
 const page=await browser.newPage({viewport:{width:1676,height:200},acceptDownloads:false,offline:true});
 const html=`<!doctype html><meta charset=utf-8><style>*{box-sizing:border-box}body{margin:0;color:#e5efee;background:#111a21;font:22px 'Microsoft YaHei UI';padding:22px 28px}
 header{display:flex;justify-content:space-between;align-items:center;color:#b2c5c1;margin-bottom:12px}b{letter-spacing:.05em;color:white;font-size:27px}main{display:grid;grid-template-columns:1fr 1fr;gap:20px}figure{margin:0;position:relative}figure img{display:block;width:800px}figure aside{position:absolute;outline:2px solid #f5ac67;outline-offset:3px;border-radius:9px}footer{padding:6px 0 16px;color:#e4e7e5}span{color:#eeb97c;margin-right:14px;font-size:20px}</style>
 <header><b></b><div></div></header><article></article>`;
 await page.setContent(html);
 await page.evaluate(async doc=>{
   document.querySelector('b').innerText=doc.heading;
   document.querySelector('header div').innerText=doc.kind;
   for(const [before,after,summary,bounds] of doc.rows){
      const row=document.createElement('main');document.querySelector('article').append(row);
      for(const [i,file] of [before,after].entries()){
        let f=document.createElement('figure');row.append(f);
        let im=new Image();im.src=file;f.append(im);await im.decode();
        if(bounds&&bounds.length)for(const [x,y,w,h] of (Array.isArray(bounds[0][0])?bounds[i]:bounds)){
          let tip=document.createElement('aside');tip.style.cssText='left:'+x+'%;top:'+y+'%;width:'+w+'%;height:'+h+'%';f.append(tip);
        }
      }
      const caption=document.createElement('footer'),id=document.createElement('span');
      id.textContent=String(document.querySelectorAll('main').length).padStart(2,'0');caption.append(id,summary);
      document.querySelector('article').append(caption);
   }
   await document.fonts.ready;
 },{...data,rows:data.rows.map(([a,b,...rest])=>[a,b].map(s=>'data:image/png;base64,'+fs.readFileSync(path.join(here,s+'.png')).toString('base64')).concat(rest))});
 await page.screenshot({path:path.join(here,process.argv[2]+'.jpg'),fullPage:true,type:'jpeg',quality:94});
 }finally{if(browser)await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
