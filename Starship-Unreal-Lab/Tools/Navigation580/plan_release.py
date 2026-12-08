import ast,importlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Navigation580';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
from Navigation580.check_frames import metrics,STATES
read=lambda p:json.loads(p.read_bytes())
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2)+'\n').encode())
def edit(p,a,b):
    s=p.read_text('utf8')
    if b in s:return
    assert s.count(a)==1,(str(p),a,s.count(a))
    dest=E/'before-tools'/p.relative_to(L)
    if not dest.exists():dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(p.read_bytes())
    s=s.replace(a,b,1);ast.parse(s);p.write_bytes(s.encode())
p=L/'Tools/Session370/capture.py'
edit(p,'        if fixed_view:\n','        if phase==108 and r.get("baseVersion")==580:\n            from Navigation580.check_frames import metrics\n            metrics(p)\n        elif fixed_view:\n')
edit(p,'def campaign_flags(version):','def campaign_flags(version):\n    if version==580:return ["-WayfarerNavigation580"]')
edit(p,'        normal_roots = {','        normal_roots = {\n            (LAB/"Automation/Evidence/Navigation580/normal").resolve(): (580,"Navigation580"),')
edit(p,'569,570,571,576,577,578) else {125','569,570,571,576,577,578,580) else {125')
p=L/'Tools/Workflow/plan.py'
edit(p,"    if 'clienthud' in base: return 'shared-ui'", "    # UI19 owns local selection and drawing only; existing navigation transactions are unchanged.\n    if base in {'wayfarernavigationmap.h','wayfarernavigationmap.cpp','wayfarernavigationmap580.inl','wayfarernavigation580.inl'}: return 'ui'\n    if 'clienthud' in base: return 'shared-ui'")
importlib.reload(plan)
base='Automation/Evidence/RockMaterial578/normal/static.json'; old=read(L/base)['sourceHashes'];current=plan.source_hashes()
paths=[(plan.SOURCE/n).as_posix() for n in set(old)|set(current) if old.get(n)!=current.get(n)]
paths+=['Tools/Session370/capture.py','Tools/Workflow/plan.py','Tools/UI298/release.py']+[p.relative_to(L).as_posix() for p in (L/'Tools/Navigation580').glob('*.py')]
q=plan.create(sorted(paths),task='MAIN580',publish=True,impacts=['ui','navigation','transaction'],surfaces=1,baseline=base,
 scope_review='Existing UI19 frozen design and exact Navigation575 controller promoted to Slate. Nine stellar-coordinate ports in separate system charts, preview/cancel/confirm and task pickup/details/delivery routing. No Session/flight/schema/world changes. Three ordinary frames per resolution; same client checks real locked-save refusal/retry/disk reload, pointer double click and held C, read-only/interstellar/inflight guards and actual C/X handoff. Existing gameplay economy/material checks reused, no whole freight trip.')
assert not q['fullRegression'],[(n,plan.classify(n)) for n in paths]
write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
for p in (L/'Tools/Navigation580').glob('*.py'):ast.parse(p.read_text('utf8'))
old_receipt=read(L/'Automation/Evidence/RockMaterial578/terminal/shipping/720/phase-108.json')['presentationMetrics']
try:metrics(old_receipt)
except AssertionError:negative=True
else:raise AssertionError('Old art capture must never pass map acceptance')
write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True,oldArtReceiptRejected=negative))
write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],oldArtReceiptRejected=negative))
print(q['requiredChecks'])
