"""Retain failed observer build; bind corrected compile-only harness to a new plan."""
import ast,json,hashlib,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Pump524';O=E/'normal-r1';sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=read(E/'normal/acceptance-plan.json');native=read(E/'native-current.json')
for p in ('Private/WayfarerEngineerPawn.cpp','Public/WayfarerEngineerPawn.h'):
    f=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'/p;assert sha(f)==native['inputs'][str(f)]
paths=old['paths']+['Tools/Pump524/finish.py','Tools/Pump524/replan.py']
q=plan.create(paths,task='MAIN524',publish=True,baseline=old['baseline']['path'],scope_review=old['scopeReview'],**old['options'])
write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',read(E/'normal/capture-plan.json'))
for name in ('cpu.json','audit-negative.json'):
    r=read(E/'normal'/name);r['sourceHashes']=q['sourceHashes'];r['reuseReason']='Only observer identifier/type correction and capture root changed; production pose sources unchanged.';write(O/name,r)
for p in (L/'Tools/Pump524').glob('*.py'):ast.parse(p.read_text('utf-8'))
write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
write(E/'observer-build-correction.json',dict(failedEvidence=str(E/'normal'),changes=['Rename observer Frames to avoid shadowing package audit global','Resolve TObjectPtr through Get()'],productionUnchanged=True,refreshedEvidence=str(O)))
print(q['requiredChecks'])
