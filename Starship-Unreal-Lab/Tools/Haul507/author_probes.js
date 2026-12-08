// Independent, read-only adapter probes; all modified inputs remain synthetic.
const fs=require('fs'),path=require('path'),assert=require('assert');
const root=path.resolve(__dirname,'../../..'),lab=path.join(root,'Starship-Unreal-Lab');
const art=path.join(root,'Starship-Interior/artifacts/gameplay-art');
const s=path.join(art,'ART-UI-17-supply-agreement-v1/staging-p2'),h=path.join(art,'ART-UI-18-npc-haul-v1/staging-p0');
const read=p=>JSON.parse(fs.readFileSync(p,'utf8').replace(/^\uFEFF/,''));
const sd=read(path.join(s,'supply-p2.json')),hd=read(path.join(h,'haul-p0.json'));
const {adaptSupply}=require(path.join(s,'sa_adapter.js')),{adaptHaul}=require(path.join(h,'hp_adapter.js'));
const first=Object.values(sd.frames).find(f=>f.stage==='available'&&f.offer.supply.batch===1);
assert(first);const a=adaptSupply(first,sd.names,{});
assert(a.rows.some(r=>r[0]==='航线风险'&&r[1]==='Ⅲ 高危'));
assert(a.list.row[0].includes('Ⅲ')&&a.list.row[1].includes('1685'));
const risk=structuredClone(first);risk.offer.driveAtRisk=true;risk.offer.selectable=true;
assert(adaptSupply(risk,sd.names,{}).rows.some(r=>r.line==='推进舱可能中弹，临修只能恢复部分推力。'));
const done=Object.values(sd.frames).find(f=>f.offer.supply.rewardPaid&&f.business?.latest?.order===f.offer.id);assert(done);
assert(adaptSupply(done,sd.names,{}).rows.some(r=>r[0]==='本批实收'&&r[1]==='2135 CR'));
const later=structuredClone(done);later.business.latest={id:'BR-005',order:'belt_supply',net:1685};
const lc=adaptSupply(later,sd.names,{});assert(lc.status==='三批已完成'&&lc.rows.length===0&&lc.gaps.length);
const refused=adaptHaul(hd.frames['collect-refused'],hd.names,{});
const prematureReceipt=refused.items.some(r=>r[0]==='本次实收');assert(prematureReceipt);
const unknown=structuredClone(hd.frames.idle);unknown.panel.reason='';unknown.panel.credits=0;
const missingOfferEnables=adaptHaul(unknown,hd.names,{}).buttons.some(b=>b.action==='fleet:haul'&&b.enabled);assert(missingOfferEnables);
const current=adaptHaul(hd.frames.idle,hd.names,{selected:hd.frames.idle.panel.fleet.active});
assert(!current.buttons.some(b=>b.action.startsWith('fleet:haul')));
const out=path.join(lab,'Automation/Evidence/Haul507/author-probes.json');
fs.writeFileSync(out,JSON.stringify({task:'MAIN508',readOnlyPackages:true,
 ui17:{riskAndComparisonRestored:true,conditionalDriveWarning:true,matchedReceiptOnly:true,unrelatedLatestHidesAmounts:true},
 ui18:{currentShipNotDispatchable:true,prematureReceiptReproduced:prematureReceipt,missingOfferEnablesReproduced:missingOfferEnables},
 scope:'Targeted adapter inputs only. No browser, engine, save writes or claims of author GPU acceptance.'},null,2));
console.log('UI17 corrections confirmed; UI18 E508-01/02 reproduced.');
