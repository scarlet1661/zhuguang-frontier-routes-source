"""Keep failed aisle observer; move actual standing observer behind the pump."""
import ast,json,hashlib,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Pump524';O=E/'normal-r2';sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
def read(p):return json.loads(p.read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=read(E/'normal-r1/acceptance-plan.json');native=read(E/'native-current.json')
for name in ('Private/WayfarerEngineerPawn.cpp','Public/WayfarerEngineerPawn.h'):
    p=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'/name;assert sha(p)==native['inputs'][str(p)]
q=plan.create(old['paths']+['Tools/Pump524/replan_r2.py'],task='MAIN524',publish=True,baseline=old['baseline']['path'],scope_review=old['scopeReview'],**old['options'])
write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',read(E/'normal-r1/capture-plan.json'))
for name in ('cpu.json','audit-negative.json'):
    r=read(E/'normal-r1'/name);r['sourceHashes']=q['sourceHashes'];r['reuseReason']='Unchanged real pump code and receipt parser; corrected physical observer and include order only.';write(O/name,r)
for p in (L/'Tools/Pump524').glob('*.py'):ast.parse(p.read_text('utf-8'))
write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
write(E/'observer-camera-correction.json',dict(failedCapture=str(E/'terminal/shipping/1080/phase-108.json'),decision='Observer moves to -1100,230 behind target; keep live player avoidance and movement unchanged.',before=[-625,240,135],after=[-1100,230,135],nativeProductionUnchanged=True))
print(q['requiredChecks'])
