import ast,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Tools402';sys.path.insert(0,str(LAB/'Tools'))
from Workflow import plan,acceptance
from Tools402 import release_capture
from Session370.capture import read,write
base=LAB/'Automation/Evidence/Recovery401/normal/static.json'
old=read(base)['sourceHashes'];now=plan.source_hashes()
paths=[(plan.SOURCE/n).as_posix() for n in sorted(set(old)|set(now)) if old.get(n)!=now.get(n)]
paths += [p.relative_to(LAB).as_posix() for p in (LAB/'Tools/Tools402').iterdir() if p.suffix in ('.py','.inl')]
paths += ['Tools/Session370/capture.py','Tools/UI298/release.py',*['Automation/Work/Tools402Assets/'+n for n in read(E/'native-assets.json')]]
p=plan.create(paths,task='MAIN402',publish=True,surfaces=1,baseline=base,impacts=['visual','navigation'],
 scope_review='Permanent service-tool presentation: four meshes and one local Pawn-only box reserving body/lid motion. No user save, price, transaction, UI, flight logic or original asset modification. Ship/camera/interaction channels remain ignored. Reuse MAIN401 completed high-risk voyage and paid repair; current client checks actual capsule sweeps, closed/open lid transition, physical robot route to station and return, normal entry, narrow in-memory local-navigation handoff/berth regression and three views per resolution. Isolated native import/reopen and per-corner geometry are unchanged accepted dependencies. Nine assets stage from isolated host; production Content installation only after normal candidate acceptance. No unrelated cargo/UI reruns.')
write(E/'normal/acceptance-plan.json',p)
shots=[dict(height=h,state=s) for h in (720,1080) for names in release_capture.SHOTS.values() for s in names]
write(E/'normal/capture-plan.json',shots)
for n in paths:
 if n.endswith('.py'):ast.parse((LAB/n).read_text('utf-8-sig'),filename=n)
assert not p['fullRegression'] and len(shots)==6
acceptance.validate_plan(E/'normal',402)
print(dict(checks=p['requiredChecks'],captures=len(shots),paths=len(paths)))
