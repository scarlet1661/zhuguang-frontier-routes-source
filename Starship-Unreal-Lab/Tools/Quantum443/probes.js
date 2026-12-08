// Retest only the six preserved MAIN442 counterexamples, against the discovered P2 identity.
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const lab=path.resolve(__dirname,'../..'),out=path.join(lab,'Automation/Evidence/Quantum443');
const pkg=path.join(lab,'../Starship-Interior/artifacts/gameplay-art/ART-UI-14-quantum-chain-v1/staging-p2');
const digest=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const h=digest(path.join(pkg,'SHA256SUMS.txt'));
if(h!=='7a50fad5305e20f5faf8b1eeb3ec37c820a6d01b1d7142b9437075b59c6b2475')throw Error('P2 identity changed');
const old=JSON.parse(fs.readFileSync(path.join(lab,'Automation/Evidence/Quantum442/adapter-probes.json'),'utf8'));
const {adapt}=require(path.join(pkg,'adapter.js'));
const checks={local_depart:o=>!o.docked&&o.modeId==='depart',unknown_chain:o=>o.strip===null&&o.overview.nodes.length===2,
  invalid_index:o=>!o.strip?.some(x=>x.kind==='quantum'&&x.state==='current'),null_eta:o=>o.eta===-1,
  braking:o=>o.braking&&o.mode==='制动'&&o.quantum.show&&o.quantum.animate&&o.eta===-1,
  paused:o=>!o.allowCues&&!o.quantum.animate&&o.eta===-1};
const rows=old.rows.map(r=>{const output=adapt(r.input);return {id:r.id,input:r.input,expected:r.expected,passed:checks[r.id](output),output};});
fs.mkdirSync(out,{recursive:true});
fs.writeFileSync(path.join(out,'adapter-probes.json'),JSON.stringify({packageSha256sums:h,priorEvidence:'Quantum442/adapter-probes.json',passed:rows.every(r=>r.passed),rows},null,2));
console.log(JSON.stringify(rows.map(r=>({id:r.id,passed:r.passed}))));
if(!rows.every(r=>r.passed))process.exitCode=1;
const spatial=path.join(lab,'../Starship-Interior/artifacts/gameplay-art/ART-UI-15-destination-overview-v1/staging-p0');
const sh=digest(path.join(spatial,'SHA256SUMS.txt'));
if(sh!=='41f608d954ae60f4a12f1b9955c02af3814de84e6b3021ee2b8198042ecf25c3')throw Error('UI15 identity changed');
const D=JSON.parse(fs.readFileSync(path.join(spatial,'overview.json'),'utf8'));
const spatialAdapter=require(path.join(spatial,'overview-adapter.js'));
// Direct evaluation of the eight installed Locations expressions, not a copied route algorithm.
const m=Math.sqrt(.2*.2+.9*.9+.3*.3),position={haven:[42e9,1201200000,-9007500000],relay:[49e9,6e9,4e9],
  meadow:[42007800000,1200900000,-8999000000],agri_surface:[42e9,1206001000,-9e9],
  mine_surface:[55e9+.2/m*1801000,-2.8e9+.9/m*1801000,18e9+.3/m*1801000],
  outer_hub:[80e9,4e9,32e9],belt_mine:[80.22e9,4.12e9,32.18e9],silent_relay:[79.84e9,3.85e9,32.31e9]};
const geometry=D.places.map(p=>({id:p.id,maxErrorMetres:Math.max(...p.position.map((v,i)=>Math.abs(v-position[p.id][i])))}));
const cases2=[
 ['docked-local',{docked:true,dock:'haven',destination:'meadow'}, {valid:true,straightMetres:11540363},a=>a.from==='haven'&&a.to==='meadow'&&!a.readOnly&&a.local.region===0],
 ['transit-id',{docked:false,hasTransit:true,origin:'haven',destination:'outer_hub'},null,a=>a.from==='haven'&&a.to==='outer_hub'&&a.readOnly&&a.readout===null],
 ['unknown-origin',{docked:false,hasTransit:true,origin:'不存在',destination:'outer_hub'},null,a=>a.from===null&&a.to==='outer_hub'&&a.legend.from===null],
 ['local-not-stellar',{docked:false,hasTransit:false,origin:'haven',destination:'meadow'},null,a=>a.from===null&&a.readOnly&&a.readout===null],
 ['no-data',{},null,a=>!a.shown],
];
const spatialRows=cases2.map(([id,ui,preview,check])=>{const output=spatialAdapter.adapt({data:D,ui,preview});return{id,input:{ui,preview},passed:check(output),output};});
const report={packageSha256sums:sh,scope:'Installed coordinate expressions and five distinct ID/visibility boundaries; no repeated 112 author combinations or browser run.',geometry,rows:spatialRows};
report.passed=geometry.length===8&&geometry.every(r=>r.maxErrorMetres<1e-5)&&spatialRows.every(r=>r.passed);
fs.writeFileSync(path.join(out,'spatial-probes.json'),JSON.stringify(report,null,2));
console.log(JSON.stringify({spatialPassed:report.passed,maxPositionError:Math.max(...geometry.map(r=>r.maxErrorMetres)),cases:spatialRows.map(r=>({id:r.id,passed:r.passed}))}));
if(!report.passed)process.exitCode=1;
