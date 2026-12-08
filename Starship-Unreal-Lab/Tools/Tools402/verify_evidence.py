"""Reuse unchanged asset evidence, test receipt rejection, assemble scoped evidence."""
import ast,sys,tempfile
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Tools402';sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Tools402 import release_capture
release_capture.configure();core=release_capture.core
p=read(E/'normal/acceptance-plan.json')
assets=read(E/'native-assets.json')
assert assets==read(E/'asset-install.json')['files'] and all(sha(LAB/n)==h for n,h in assets.items())
assert read(E/'native/reload.json')['passed'] and read(E/'geometry.json')['passed']
assert read(E/'inputs.json')['packageSha']=='3792ce2f5cb632fa2d7e2a702c37209929b114ae2d39f44a1660d0e32a9e4232'
write(E/'cpu.json',dict(passed=True,sourceHashes=p['sourceHashes'],nativeImportReopen=True,cornerGeometry=True,
    unchangedAssetDependencies=True,files=assets,renderOrGameplayClaim=False,
    receipts={n:sha(E/n) for n in ('native/reload.json','geometry.json','asset-install.json','inputs.json')}))
for n in p['paths']:
 if n.endswith('.py'):ast.parse((LAB/n).read_text('utf-8-sig'),filename=n)
with tempfile.TemporaryDirectory(prefix='receipt402-',dir=E) as tmp:
 t=Path(tmp);assert not core.accepted(t,'hash',720)
 r=dict(passed=True,sha256='wrong',height=720,phases=[121],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
 write(t/'status.json',r);assert not core.accepted(t,'hash',720)
 r.update(sha256='hash',height=1080);write(t/'status.json',r);assert not core.accepted(t,'hash',720)
 r.update(height=720,pid=123);write(t/'status.json',r);assert not core.accepted(t,'hash',720)
 r['pid']=None;write(t/'status.json',r);write(t/'originals.json',{'extra.png':'x'})
 try:core.accepted(t,'hash',720)
 except AssertionError:pass
 else:raise AssertionError('unplanned screenshot accepted')
write(E/'workflow-tests.json',dict(passed=True,sourceHashes=p['sourceHashes'],inputHashes=p['inputs'],
    receiptRejects=True,syntax=True,captureBudget=len(read(E/'normal/capture-plan.json'))==6))
if (E/'normal/visual-review.json').is_file():
 refs={
  'workflow-tests':('workflow-tests.json',['/receiptRejects','/syntax','/captureBudget']),
  'audit-negative':('workflow-tests.json',['/receiptRejects']),
  'focused-native':('cpu.json',['/nativeImportReopen','/cornerGeometry','/unchangedAssetDependencies']),
  'affected-client-720':('normal/tools720.json',['/placementPassed','/robotReturned','/noSaveWrites']),
  'affected-client-1080':('normal/tools1080.json',['/placementPassed','/robotReturned','/noSaveWrites']),
  'normal-entry':('normal/tools1080.json',['/normalEntry']),
  'flight-handoff':('normal/tools1080.json',['/flightHandoff'])}
 assert set(refs)==set(p['requiredChecks'])
 write(E/'normal/acceptance.json',dict(planSHA256=sha(E/'normal/acceptance-plan.json'),
  checks={k:dict(receipt=str(E/n),sha256=sha(E/n),assertions=a) for k,(n,a) in refs.items()},
  visualReview=str(E/'normal/visual-review.json')))
print('Unchanged native assets and receipt rejection verified.')
