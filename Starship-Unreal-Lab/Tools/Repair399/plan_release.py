"""Freeze actual changes and limited inventory/freight captures before building."""
import ast,json,sys,tempfile
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Repair399';sys.path.insert(0,str(LAB/'Tools'))
from Workflow import plan,acceptance
from Repair399 import capture
from Session370.capture import write,sha,read
base=LAB/'Automation/Evidence/Review396/normal/static.json'
old=read(base)['sourceHashes'];current=plan.source_hashes()
paths=[(plan.SOURCE/n).as_posix() for n in sorted(set(old)|set(current)) if old.get(n)!=current.get(n)]
paths += [p.relative_to(LAB).as_posix() for p in (LAB/'Tools/Repair399').iterdir() if p.suffix in ('.py','.inl')]
paths += ['Tools/Session370/capture.py','Tools/Drive336/verify.py']
p=plan.create(paths,task='MAIN399',publish=True,surfaces=3,baseline=base,
    scope_review='Persistent one-piece coolant pump procurement, ledger replay and envelope v20; legacy ongoing voyages preserved. Actual player/engineer consumption and failure rollback. No author assets, physical mechanism, navigation rule or yard pricing changes. Core/save regression plus one ordinary cross-process freight flow and two resolutions of affected supply/device views.')
write(E/'normal/acceptance-plan.json',p)
shots=[dict(height=h,state=s) for h in (720,1080) for names in capture.SHOTS.values() for s in names]
shots += [dict(height=1080,state=f'freight-{n}') for n in range(4)]
write(E/'normal/capture-plan.json',shots)
assert p['fullRegression'] and len(shots)==12
for n in paths:
    if n.endswith('.py'):ast.parse((LAB/n).read_text('utf-8-sig'),filename=n)
capture.configure();core=capture.core
with tempfile.TemporaryDirectory(prefix='receipt399-',dir=E) as tmp:
    t=Path(tmp);assert core.accepted(t,'hash',720) is False
    status=dict(passed=True,sha256='wrong',height=720,phases=[116,117],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
    write(t/'status.json',status);assert core.accepted(t,'hash',720) is False
    status['sha256']='hash';status['height']=1080;write(t/'status.json',status);assert core.accepted(t,'hash',720) is False
    status['height']=720;status['pid']=123;write(t/'status.json',status);assert core.accepted(t,'hash',720) is False
    status['pid']=None;write(t/'status.json',status);write(t/'originals.json',{'unplanned.png':'x'})
    try:core.accepted(t,'hash',720)
    except AssertionError:pass
    else:raise AssertionError('unplanned original was accepted')
acceptance.validate_plan(E/'normal',399)
write(E/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],sourceHashes=p['sourceHashes'],receiptRejects=True,captureBudget=True,syntax=True))
pin=read(E/'native-current.json');run=Path(pin['folder']);assert pin['sources']==core.sources()
for f in ('journey.json','reopen.json','save-core.json'):assert read(run/f)['passed']
write(E/'cpu.json',dict(passed=True,sourceHashes=p['sourceHashes'],native=str(run),purchaseRecovery=True,legacyCompatibility=True,inventoryReplay=True,storageCore=True,existingCoreFailureSetUnchanged=True))
print(json.dumps(dict(checks=p['requiredChecks'],captures=len(shots)),ensure_ascii=False))
