import ast,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Recovery401';sys.path.insert(0,str(LAB/'Tools'))
from Workflow import plan,acceptance
from Recovery401 import capture
from Session370.capture import read,write
base=LAB/'Automation/Evidence/Repair400/normal/static.json'
old=read(base)['sourceHashes'];current=plan.source_hashes()
paths=[(plan.SOURCE/n).as_posix() for n in sorted(set(old)|set(current)) if old.get(n)!=current.get(n)]
paths += [p.relative_to(LAB).as_posix() for p in (LAB/'Tools/Recovery401').iterdir() if p.suffix in ('.py','.inl')]
paths += ['Tools/Session370/capture.py','Tools/Drive336/verify.py']
p=plan.create(paths,task='MAIN401',publish=True,surfaces=3,baseline=base,impacts=['transaction','navigation'],
 scope_review='Enable one-sided paid yard repair: fixed 80 CR labour, owned kit or current local port part price. Atomic durable update; envelope21 preserves old save. Replay adds yard_repair and maintenance accounting. Existing high-risk encounter and navigation rules unchanged. One real signed high-risk freight journey, damage/diversion/repair/reopen/continued delivery in normal client covers full client freight and recovery; no additional unrelated freight or practice recapture. 3 yard states and 1 settled ledger per resolution; full native core/storage baseline required for persistence change.')
write(E/'normal/acceptance-plan.json',p)
shots=[dict(height=h,state=s) for h in (720,1080) for names in capture.SHOTS.values() for s in names]
write(E/'normal/capture-plan.json',shots)
for n in paths:
 if n.endswith('.py'):ast.parse((LAB/n).read_text('utf-8-sig'),filename=n)
assert len(shots)==8
acceptance.validate_plan(E/'normal',401)
print(dict(checks=p['requiredChecks'],captures=len(shots),paths=len(paths)))
