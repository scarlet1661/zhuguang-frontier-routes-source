"""Freeze the actual source delta and the nine representative shots per resolution."""
import ast,json,sys,tempfile
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];sys.path.insert(0,str(LAB/'Tools'))
from Workflow import plan,acceptance
from Review396 import capture
from prepare import E,write,sha
base=LAB/'Automation/Evidence/Review393/normal/static.json'
old=json.loads(base.read_bytes())['sourceHashes'];current=plan.source_hashes()
paths=[(plan.SOURCE/n).as_posix() for n in sorted(set(old)|set(current)) if old.get(n)!=current.get(n)]
paths += [p.relative_to(LAB).as_posix() for p in (LAB/'Tools/Review396').iterdir() if p.suffix in ('.py','.inl')]
paths += ['Tools/Session370/capture.py','Tools/Workflow/gpu_queue.py']
scope='Seven remaining exercise HUD bindings only; shared snapshot extends explicit profiles. No assets/config, navigation physics, transactions or save format changed. Patch untouched. Existing shield/limp/light templates retained. Fixed phase115 and focused test host cover commands/normal entry without unrelated full freight or flight replays.'
p=plan.create(paths,task='MAIN396',publish=True,surfaces=4,baseline=base,scope_review=scope)
write(E/'normal/acceptance-plan.json',p)
shots=[dict(height=h,state=s) for h in (720,1080) for s in capture.SHOTS[115]]
write(E/'normal/capture-plan.json',shots)
assert not p['fullRegression'] and p['captureBudget']=={'720':12,'1080':12}
assert not set(p['requiredChecks']) & {'cross-process-freight','flight-handoff','transaction-recovery'}
assert len(shots)==18 and len(set((r['height'],r['state']) for r in shots))==18
for n in paths:
 if n.endswith('.py'):ast.parse((LAB/n).read_text('utf-8-sig'),filename=n)
# Actual receipt parser: incomplete, stale-client, wrong-resolution and extra-image declarations fail.
capture.configure();core=capture.core
with tempfile.TemporaryDirectory(prefix='receipt396-',dir=E) as tmp:
 t=Path(tmp);assert core.accepted(t,'hash',720) is False
 status=dict(passed=True,sha256='wrong',height=720,phases=[115],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
 write(t/'status.json',status);assert core.accepted(t,'hash',720) is False
 status['sha256']='hash';status['height']=1080;write(t/'status.json',status);assert core.accepted(t,'hash',720) is False
 status['height']=720;status['pid']=123;write(t/'status.json',status);assert core.accepted(t,'hash',720) is False
 status['pid']=None;write(t/'status.json',status);write(t/'originals.json',{'unplanned.png':'x'})
 try:core.accepted(t,'hash',720)
 except AssertionError:pass
 else:raise AssertionError('unexpected image not rejected')
acceptance.validate_plan(E/'normal',396)
write(E/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],scopedPlan=True,receiptRejects=True,captureBudget=True,syntax=True))
print(json.dumps(dict(required=p['requiredChecks'],sourceDelta=p['sourceDelta'],captures=len(shots)),ensure_ascii=False))
