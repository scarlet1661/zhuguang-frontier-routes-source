// Focused independent boundary probes; never writes the frozen author package.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const lab=path.resolve(__dirname,'../..');
const pkg=path.join(lab,'../Starship-Interior/artifacts/gameplay-art/ART-UI-14-quantum-chain-v1/staging-p1');
const {adapt}=require(path.join(pkg,'adapter.js'));
const base={snapshot:{HasTransit:true,Valid:true,Phase:'cruise',QuantumPhase:'cruise',Control:'navigation',ShowQuantum:true,Animate:true,AllowCues:true,QuantumLegCount:2,QuantumLegIndex:0},ui:{docked:false,modeId:'quantum_cruise',origin:'启明港',destination:'远望站',segment:'quantum',eta:20},planned:{handoffAllowed:true}};
const cases=[
 ['local_depart', {snapshot:{HasTransit:false,Phase:'inactive',QuantumPhase:'inactive',Control:'manual',ShowQuantum:false,QuantumLegCount:0,QuantumLegIndex:-1},ui:{modeId:'depart',segment:'depart'},preview:{valid:true,quantumLegs:2}}, o=>!o.docked&&o.modeId!=='docked','UI.Docked=false must not become docked; HasTransit only means stellar transfer'],
 ['unknown_chain',{snapshot:{QuantumLegCount:0,QuantumLegIndex:-1}},o=>o.strip===null&&o.overview.nodes.length===2,'unknown chain: two endpoints, no invented quantum leg'],
 ['invalid_index',{snapshot:{QuantumLegCount:2,QuantumLegIndex:-1}},o=>!o.strip?.some(x=>x.kind==='quantum'&&x.state==='current'),'Index -1 must not mark quantum 1 as current'],
 ['null_eta',{ui:{eta:null}},o=>o.eta===-1,'unknown eta must hide, not display zero'],
 ['braking',{snapshot:{Phase:'braking',Control:'braking'}},o=>o.braking&&o.mode==='制动'&&o.quantum.show&&o.quantum.animate&&o.eta===-1,'braking retains continuous quantum, hides ETA'],
 ['paused',{snapshot:{Suspended:true,BlockReason:'paused',Animate:false,AllowCues:false}},o=>!o.allowCues&&!o.quantum.animate&&o.eta===-1,'paused: frozen effect, no ETA or cue'],
];
const rows=cases.map(([id,changes,check,expected])=>{const input={...base,...changes,snapshot:{...base.snapshot,...changes.snapshot},ui:{...base.ui,...changes.ui}};const output=adapt(input);return{id,input,expected,passed:check(output),output};});
const out=path.join(lab,'Automation/Evidence/Quantum442');fs.mkdirSync(out,{recursive:true});
fs.writeFileSync(path.join(out,'adapter-probes.json'),JSON.stringify({scope:'independent CPU boundary probes, not engine/GPU acceptance',packageSha256sums:crypto.createHash('sha256').update(fs.readFileSync(path.join(pkg,'SHA256SUMS.txt'))).digest('hex'),rows},null,2));
console.log(JSON.stringify(rows.map(r=>({id:r.id,passed:r.passed,docked:r.output.docked,mode:r.output.mode,eta:r.output.eta,strip:r.output.strip})),null,2));
