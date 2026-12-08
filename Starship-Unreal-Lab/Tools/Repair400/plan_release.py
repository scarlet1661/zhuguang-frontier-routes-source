"""One scoped release plan; core capability consumers require one freight regression."""
import ast,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Repair400';sys.path.insert(0,str(LAB/'Tools'))
from Workflow import plan,acceptance
from Repair400 import capture
from Session370.capture import write,read
base=LAB/'Automation/Evidence/Repair399/normal/static.json'
old=read(base)['sourceHashes'];current=plan.source_hashes()
paths=[(plan.SOURCE/n).as_posix() for n in sorted(set(old)|set(current)) if old.get(n)!=current.get(n)]
paths += [p.relative_to(LAB).as_posix() for p in (LAB/'Tools/Repair400').iterdir() if p.suffix in ('.py','.inl')]
paths += ['Tools/Session370/capture.py','Tools/Drive336/verify.py']
p=plan.create(paths,task='MAIN400',publish=True,surfaces=3,baseline=base,
 scope_review='Unify underlying repair capability used by existing drive command guards and yard inspection; retain exact guards, fees and saves. Add immutable session-only single-side yard preview invalidated by damage/material/port changes. No new tariff or commit command. F3 uses short yard recovery label. Core consumer change requires current native field repair/failure/reopen and core baseline, plus one ordinary freight journey; GPU only three affected views per resolution. No author asset installation.')
write(E/'normal/acceptance-plan.json',p)
shots=[dict(height=h,state=s) for h in (720,1080) for names in capture.SHOTS.values() for s in names]
shots += [dict(height=1080,state=f'freight-{n}') for n in range(4)]
write(E/'normal/capture-plan.json',shots)
assert p['fullRegression'] and len(shots)==10
for n in paths:
 if n.endswith('.py'):ast.parse((LAB/n).read_text('utf-8-sig'),filename=n)
acceptance.validate_plan(E/'normal',400)
print(dict(checks=p['requiredChecks'],captures=len(shots),paths=len(paths)))
