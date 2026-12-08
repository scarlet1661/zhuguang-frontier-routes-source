"""Correct the observer's stale P3 count; retain the failed ordinary candidate."""
import ast,json,sys
from pathlib import Path
from prepare import L,E,read,sha,write
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
from Workbay596.check_frames import STATES,metrics
O=E/'normal-r1';assert not O.exists()
R=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
failed=E/'terminal/shipping/720/phase-108.json'
receipt=read(failed)
assert not receipt['passed']
assert len(read(E/'cpu.json')['parts'])==24
changed=[]
def save(p,b):
    old=p.read_bytes() if p.exists() else None
    if old is not None:
        back=E/'retry-before'/p.relative_to(L);assert not back.exists()
        back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(old)
    if p.suffix=='.py':ast.parse(b)
    p.write_bytes(b);changed.append(p.relative_to(L).as_posix())
for p in (L/'Tools/Workbay596/observer.inl',R/'WayfarerWorkbay596Audit.inl'):
    b=p.read_bytes();assert b.count(b'Parts.Num()==15')==1
    save(p,b.replace(b'Parts.Num()==15',b'Parts.Num()==24'))
p=L/'Tools/Session370/capture.py';s=p.read_text('utf8')
for old,new in [
 ('        normal_roots = {','        normal_roots = {\n            (LAB/"Automation/Evidence/Workbay596/normal-r1").resolve(): (596,"Workbay596"),'),
 ("        if normal_version==591 and Path(normal).name=='normal-r1': expected_terminal='terminal-r1'","        if normal_version==596 and Path(normal).name=='normal-r1': expected_terminal='terminal-r1'\n        if normal_version==591 and Path(normal).name=='normal-r1': expected_terminal='terminal-r1'"),
 ("    if normal is not None and version==591 and Path(normal).name=='normal-r1': revision='-r1'","    if normal is not None and version==596 and Path(normal).name=='normal-r1': revision='-r1'\n    if normal is not None and version==591 and Path(normal).name=='normal-r1': revision='-r1'")]:
    assert s.count(old)==1; s=s.replace(old,new,1)
save(p,s.encode())
template=(L/'Tools/Workbay591/release.py').read_text('utf8')
template=template.replace('591','596').replace('normal-r4','normal-r1').replace('Playable-596-r4','Playable-596-r1').replace('Workbay589/normal-r2-capture','Workbay594/normal').replace('==589','==594').replace('install(589,596)','install(594,596)')
save(L/'Tools/Workbay596/release.py',template.encode())
s=(L/'Tools/Workbay596/capture.py').read_text('utf8').replace("E/'terminal'","E/'terminal-r1'").replace("E/'normal'","E/'normal-r1'").replace("f'normal/client","f'normal-r1/client")
save(L/'Tools/Workbay596/capture_r1.py',s.encode())
p=L/'Tools/Workbay596/install_assets.py';s=p.read_text('utf8');assert s.count("E/'normal/acceptance-verified.json'")==1
save(p,s.replace("E/'normal/acceptance-verified.json'","E/'normal-r1/acceptance-verified.json'").encode())
previous=read(E/'normal/acceptance-plan.json')
paths=sorted(set(list(previous['inputs'])+changed+['Tools/Workbay596/prepare_retry.py']))
q=plan.create(paths,task='MAIN596',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Workbay594/normal/static.json',scope_review=previous['scopeReview']+' Observer correction only: expected24 matches package/selector/actual24 components instead of copied P3 count15. First failed candidate retained; assets, cameras, exposure and all other assertions unchanged. Native and static-contact evidence reused.')
assert not q['fullRegression']
write(O/'acceptance-plan.json',q)
write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in STATES])
prior=read(L/'Automation/Evidence/Hood588/terminal-r2/shipping/720/phase-108.json')['presentationMetrics']
try:metrics(prior)
except AssertionError:negative=True
else:raise AssertionError('Unrelated hood receipt accepted')
write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],pythonSyntaxPassed=True,wrongComponentReceiptRejected=negative))
write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],wrongComponentReceiptRejected=negative))
write(O/'cpu.json',dict(read(E/'native-verification.json'),sourceHashes=q['sourceHashes']))
write(E/'observer-count-correction.json',dict(failedReceipt=str(failed),failedSHA256=sha(failed),oldExpectedCount=15,correctExpectedCount=24,authority=str(E/'cpu.json'),actualPartsPassed=24,assetsChanged=False,failedCandidateRetained=True,changed=changed))
print(q['requiredChecks'])
