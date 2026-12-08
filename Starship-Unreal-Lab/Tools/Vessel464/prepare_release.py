"""Freeze a scoped ordinary release from already accepted candidate composition."""
import ast,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Vessel464';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow import plan
from Vessel464.capture import SHOTS
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
assert not (O/'acceptance-lock.json').exists(),'Preserve frozen release inputs'
r=read(E/'review.json');assert r['nativeIncrementPassed']
for name,h in r['sourceHashes'].items():assert sha(S/name.removeprefix('candidate/'))==h,name
p=S/'Private/WayfarerPackageAudit.cpp';raw=p.read_text('utf-8-sig')
assert 'Vessel464(' not in raw
backup=E/'production-before'/p.relative_to(L);backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes())
raw=raw.replace('#include "WayfarerManufacturing.h"','#include "WayfarerManufacturing.h"\n#include "WayfarerVesselBinding.h"',1)
raw=raw.replace('#include "WayfarerManufacturing448Audit.inl"','#include "WayfarerManufacturing448Audit.inl"\n#include "WayfarerVessel464Audit.inl"',1)
old='&&!FParse::Param(Cmd,TEXT("WayfarerManufacturing448"))'
assert raw.count(old)==2
raw=raw.replace(old,old+'&&!FParse::Param(Cmd,TEXT("WayfarerVessel464"))')
anchor='    if((Phase==125||Phase==126||Phase==127)&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerManufacturing448")))'
assert raw.count(anchor)==1
raw=raw.replace(anchor,'    if((Phase==125||Phase==126||Phase==127)&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerVessel464"))){if(auto Result=Vessel464(R,*Person)){PresentationMetrics=Result;Check(TEXT("C03 ordinary fleet cabinet map and cargo flight"),B(Result,"passed"));Finish(R);}return;}\n'+anchor,1)
p.write_bytes(raw.encode())
(S/'Private/WayfarerVessel464Audit.inl').write_bytes((T/'shipping.inl').read_bytes())
baseline='Automation/Evidence/Manufacturing448/normal-r2/static.json'
current=plan.source_hashes();old=read(L/baseline)['sourceHashes']
paths=[str(plan.SOURCE/k) for k in current if old.get(k)!=current[k]]
a=read(E/'ordinary-assets.json');paths += [x['target'] for x in [*a['meshes'],a['bindings']]]
paths += [p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file() and p.suffix in ('.py','.inl')]
paths += ['Tools/UI298/release.py','Tools/Session370/capture.py']
scope='C03 assembled ordinary client with exact accepted MAIN459-464 source and 39 native assets. Reuse accepted migration/core/build/fleet/gear/cargo/robot/services evidence; 12 pre-existing core failures remain disclosed. Current addition is fixed audit plumbing, not changed transactions. Six images per resolution: fleet, exterior, cockpit, cabinet, deck, surface landing. One stocked independent earned C03 fixture: actual Slate switch refuse/retry, cabinet issue/return, water cargo, navigation/pause and two fresh-process reopens. Do not repeat per-mesh or old UI regression. Shipping visual acceptance precedes desktop publication.'
pl=plan.create(paths,task='MAIN464',publish=True,impacts=['core','transaction','navigation','visual'],surfaces=3,baseline=baseline,scope_review=scope)
write(O/'acceptance-plan.json',pl);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for names in SHOTS.values() for n in names])
refs={}
for number in (459,460,461,462,463,464):
 f=L/f'Automation/Evidence/Vessel{number}/review.json';assert f.is_file();refs[str(f)]=sha(f)
write(O/'cpu.json',dict(passed=True,sourceHashes=current,reusedReviews=refs,knownPriorCoreFailures=12,
 candidateInputs=r['sourceHashes'],newProductLogicSinceAcceptedCandidate=False,auditOnlyChanges=['WayfarerPackageAudit.cpp','WayfarerVessel464Audit.inl'],scope=scope))
from Session370 import capture as runner
runner.SHOTS=SHOTS;assert runner.campaign_flags(464)==['-WayfarerVessel464']
with tempfile.TemporaryDirectory(prefix='receipt-',dir=E) as tmp:
 target=Path(tmp);assert not runner.accepted(target,'new',720)
 stub=dict(passed=True,sha256='old',height=720,phases=list(SHOTS),pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
 write(target/'status.json',stub);assert not runner.accepted(target,'new',720)
 stub.update(sha256='new',pid=123);write(target/'status.json',stub);assert not runner.accepted(target,'new',720)
write(O/'audit-negative.json',dict(passed=True,sourceHashes=current,missingStaleRunningRejected=True))
for path in paths:
 if path.endswith('.py'):ast.parse((L/path).read_text('utf-8-sig'))
write(O/'workflow-tests.json',dict(passed=True,inputHashes=pl['inputs'],syntax=True,captureCount=12))
print({'plannedCaptures':12,'sourceDelta':len(pl['sourceDelta']),'checks':pl['requiredChecks']})
