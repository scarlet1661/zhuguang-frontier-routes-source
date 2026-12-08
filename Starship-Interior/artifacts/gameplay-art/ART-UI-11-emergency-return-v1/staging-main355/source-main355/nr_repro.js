// ART-UI-11 MAIN355 (Claude): return-path repro on a next-order.html (read only). Run on staging-main354r1/next-order.html to see the 4 findings
// (R1, R5, R5b, R11). Usage: node nr_repro.js <playwright-core dir> <edge exe> <next-order.html>
// Repro of return paths after accept / load / depart on a frozen next-order.html (read only).
const [PW,EDGE,HTML]=process.argv.slice(2);const {chromium}=require(PW);const {pathToFileURL}=require('url');
(async()=>{const b=await chromium.launch({executablePath:EDGE,headless:true});const R={};
const open=async(step)=>{const p=await b.newPage({viewport:{width:1280,height:720}});await p.goto(pathToFileURL(HTML).href+'?r=720&card=1'+(step?'&step='+step:''));await p.waitForFunction(()=>window.__ready);await p.waitForTimeout(80);return p;};
const S=p=>p.evaluate(()=>__state());const n=(s,l)=>s.log.filter(x=>x===l).length;
const box=async(p,a)=>{const bb=await p.locator(`#card .hot[data-a="${a}"]`).boundingBox();return [bb.x+bb.width/2,bb.y+bb.height/2];};
const click=async(p,a)=>{const [x,y]=await box(p,a);await p.mouse.click(x,y);await p.waitForTimeout(60);return S(p);};
const dbl=async(p,a)=>{const [x,y]=await box(p,a);await p.mouse.dblclick(x,y);await p.waitForTimeout(80);return S(p);};
const key=async(p,k)=>{await p.keyboard.press(k);await p.waitForTimeout(60);return S(p);};
const hold=async(p,k)=>{await p.keyboard.down(k);for(let i=0;i<8;i++){await p.keyboard.down(k);await p.waitForTimeout(15);}await p.keyboard.up(k);await p.waitForTimeout(60);return S(p);};
let p,s;
p=await open('orders-a');s=await dbl(p,'act:accept');R['R1 dblclick 接取委托 stays on 已接单 (no 一键装货)']={ok:s.step==='taken-a'&&n(s,'一键装货')===0,step:s.step,log:s.log};await p.close();
p=await open('orders-a');s=await click(p,'act:accept');s=await click(p,'nav:账本');s=await click(p,'nav:委托');s=await key(p,'Escape');
R['R3 accept -> 账本 -> 委托 -> Esc: still 已接单, accept once']={ok:s.step==='taken-a'&&n(s,'接取委托')===1,step:s.step};
s=await hold(p,'Enter');R['R4 held Enter on 已接单 loads once']={ok:s.step==='loading'&&n(s,'一键装货')===1,step:s.step};
s=await key(p,'c');s=await key(p,'c');s=await click(p,'act:depart');
const toast=await p.evaluate(()=>{const t=document.querySelector('#card .toast');return t?t.textContent:null;});
R['R5 C / 启航 while loading: reason is exactly 还要装 __ U。']={ok:s.log[0]==='启航：还要装 __ U。',line:s.log[0]};
R['R5b reason not stacked (one current line shown on the frame)']={ok:toast==='还要装 __ U。',toast,stacked:s.log.filter(l=>l.startsWith('启航：')).length};
s=await key(p,'Enter');s=await key(p,'Escape');R['R6 Enter / Esc while loading change nothing']={ok:s.step==='loading'&&!s.departed,step:s.step};
await p.evaluate(()=>__next());await p.waitForTimeout(60);s=await S(p);const toast2=await p.evaluate(()=>{const t=document.querySelector('#card .toast');return t?t.textContent:null;});
R['R7 after 装完 the old reason is gone']={ok:s.step==='ready'&&!toast2,toast2};
s=await hold(p,'c');R['R8 held C departs once']={ok:s.step==='departed-a'&&n(s,'启航')===1,step:s.step};
s=await key(p,'Enter');s=await key(p,'c');s=await key(p,'Escape');R['R9 after 启航 nothing re-triggers']={ok:s.step==='departed-a'&&n(s,'启航')===1&&n(s,'一键装货')===1&&n(s,'接取委托')===1};
const back=await p.evaluate(()=>document.getElementById('bBack').disabled);R['R10 卡外返回 disabled after 启航']={ok:back};await p.close();
p=await open('taken-a');s=await dbl(p,'act:load');R['R11 dblclick 一键装货: loading, no refusal from the second click']={ok:s.step==='loading'&&!s.log.some(l=>l.startsWith('启航')),log:s.log};await p.close();
p=await open('ready');s=await dbl(p,'act:depart');R['R12 dblclick 启航 departs once']={ok:s.step==='departed-a'&&n(s,'启航')===1};await p.close();
p=await open('orders-b');await p.keyboard.press('Tab');let f=await p.evaluate(()=>document.activeElement.dataset.a);for(let i=0;i<10&&f!=='act:accept';i++){await p.keyboard.press('Tab');f=await p.evaluate(()=>document.activeElement.dataset.a);}
s=await hold(p,'Enter');R['R13 focused 接取委托 + held Enter: accept once, no load']={ok:s.step==='taken-b'&&n(s,'接取委托')===1&&n(s,'一键装货')===0,step:s.step,log:s.log};await p.close();
p=await open('orders-a');s=await click(p,'act:accept');await p.evaluate(()=>document.querySelector('#gr button[data-r="1080"]').click());await p.waitForTimeout(60);s=await S(p);R['R14 tier switch keeps 已接单']={ok:s.step==='taken-a'&&s.tier===1080};await p.close();
for(const [k,v] of Object.entries(R))console.log(v.ok?'PASS':'FAIL',k,v.ok?'':JSON.stringify(v));
await b.close();})();


