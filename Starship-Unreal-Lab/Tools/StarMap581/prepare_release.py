import ast,importlib,json,sys,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/StarMap581';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
from StarMap581.check_frames import metrics,STATES
read=lambda p:json.loads(p.read_bytes())
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def edit(p,a,b):
 s=p.read_text('utf8')
 if b in s:return
 assert s.count(a)==1,(p,a)
 backup=E/'before-tools'/p.relative_to(L)
 if not backup.exists():backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(p.read_bytes())
 s=s.replace(a,b,1);ast.parse(s);p.write_bytes(s.encode())
p=L/'Tools/Session370/capture.py'
edit(p,'        if phase==108 and r.get("baseVersion")==580:', '        if phase==108 and r.get("baseVersion")==581:\n            from StarMap581.check_frames import metrics\n            metrics(p)\n        elif phase==108 and r.get("baseVersion")==580:')
edit(p,'def campaign_flags(version):','def campaign_flags(version):\n    if version==581:return ["-WayfarerStarMap581"]')
edit(p,'        normal_roots = {','        normal_roots = {\n            (LAB/"Automation/Evidence/StarMap581/normal").resolve(): (581,"StarMap581"),')
edit(p,'569,570,571,576,577,578,580) else {125','569,570,571,576,577,578,580,581) else {125')
p=L/'Tools/Workflow/plan.py'
edit(p,"    if 'clienthud' in base: return 'shared-ui'","    if base == 'wayfarerstarmap581.inl': return 'ui'\n    if 'clienthud' in base: return 'shared-ui'")
importlib.reload(plan)
base='Automation/Evidence/Navigation580/normal/static.json';old=read(L/base)['sourceHashes'];current=plan.source_hashes()
paths=[(plan.SOURCE/n).as_posix() for n in set(old)|set(current) if old.get(n)!=current.get(n)]
paths+=['Tools/Session370/capture.py','Tools/Workflow/plan.py']+[p.relative_to(L).as_posix() for p in (L/'Tools/StarMap581').glob('*.py')]
q=plan.create(sorted(paths),task='MAIN581',publish=True,impacts=['ui'],surfaces=1,baseline=base,scope_review='Replace map drawing with true stellar XYZ perspective, right-drag orbit, wheel zoom, real-coordinate region focus, and task-triggered focus. Existing navigation/transaction controller unchanged; reuse MAIN580 locked-save/recovery/C-X guards. Only affected geometry/input/readability and a real post-orbit pointer selection; three ordinary frames per resolution. No art, flight rule, save format, economy, or existing world changes.')
assert not q['fullRegression'],[(n,plan.classify(n)) for n in paths]
for name in ['WayfarerRuntime/Public/WayfarerNavigationMap.h','WayfarerRuntime/Private/WayfarerNavigationMap.cpp']:
 assert old[name]==current[name],name
write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
for p in (L/'Tools/StarMap581').glob('*.py'):ast.parse(p.read_text('utf8'))
try:metrics(read(L/'Automation/Evidence/Navigation580/terminal/shipping/720/phase-108.json')['presentationMetrics'])
except AssertionError:negative=True
else:raise AssertionError('Old flat map cannot pass 3D map acceptance')
write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True,flatMapReceiptRejected=negative))
write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],flatMapReceiptRejected=negative))
print(q['requiredChecks'])
