"""Read-only P2 identity and snapshot-to-display review; no author build or render."""
import json, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2]
ROOT=LAB.parent
ART=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-UI-16-module-manufacturing-v1'
E=LAB/'Automation/Evidence/Manufacturing447'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/Workflow')]
from Session370.capture import read,write,sha
import handoff

p=ART/'staging-p2';h=sha(p/'SHA256SUMS.txt');assert h.startswith('9f90e8e2')
entries=handoff.verify(p,h);assert len(entries)+1==19
handoff.record(p,h)
mapping=read(p/'field-mapping.json')
snapshots={}
for name,row in mapping['snapshots'].items():
    f=ROOT/row['file'];assert sha(f)==row['sha256'];snapshots[name]=read(f)
# One independent probe per structural branch; author browser evidence is reused.
js=r'''
const fs=require('fs'),assert=require('assert');
const {adapt}=require(process.argv[1]);const V=JSON.parse(fs.readFileSync(0,'utf8'));
let checks=[];const ok=(n,b)=>{assert(b,n);checks.push(n)};
for(const [name,v] of Object.entries(V)){
 const before=JSON.stringify(v),a=adapt(v);ok(name+' source untouched',JSON.stringify(v)===before);
 if(!v.owned)ok(name+' action and guard passthrough',a.primary.action===v.action&&a.primary.caption===v.caption&&a.primary.enabled===v.canAct);
}
let fail=V['start-failed'];ok('failure inline and unlimited',adapt(fail).cause===fail.feedback&&Array.from({length:8},()=>JSON.stringify(adapt(fail))).every(x=>x===JSON.stringify(adapt(fail))));
let empty=adapt({phase:'browse'});ok('absent amounts omitted',empty.rows.length===0&&empty.midRows.length===0&&!empty.primary);
let x=adapt({...V.quote,fee:211,afterCredits:7341,inputUnits:7});ok('no author fee or balance rules',x.rows.some(r=>r[1]==='211 CR')&&x.rows.some(r=>r[1]==='7341 CR')&&x.rows.some(r=>r[1]==='7 U'));
ok('owned outlet only',adapt(V.owned).primary.action==='module:profile'&&!adapt(V.owned).secondary);
// This is the documented engineering M6 delta, not an undisclosed author failure.
ok('M6 hardcoded term independently reproduced',adapt({...V.browse,arrivals:3}).note.includes('两段'));
console.log(JSON.stringify({passed:true,checks}));
'''
node=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe'
r=subprocess.run([str(node),'-e',js,str(p/'panel-adapter.js')],input=json.dumps(snapshots),text=True,encoding='utf8',capture_output=True,creationflags=0x08000000)
assert r.returncode==0,r.stderr
result=json.loads(r.stdout)
write(E/'author-p2.json',dict(package=str(p),packageSha256sums=h,files=19,passed=True,independent=result,
    snapshots=mapping['snapshots'],reusedAuthorCheck=dict(path=str(p/'manufacturing-check.json'),sha256=sha(p/'manufacturing-check.json'),count=54),
    images=[dict(path=str(q),sha256=sha(q)) for q in sorted((p/'frames').rglob('*.png'))],
    scope='CPU adapter and frozen delivery; no Unreal/GPU claim',installed=False,unrealVerified=False,gpuVerified=False))
print(json.dumps(dict(sha256sums=h,files=19,independentChecks=len(result['checks']),images=[str(q) for q in (p/'frames').rglob('*.png')]),ensure_ascii=False))
