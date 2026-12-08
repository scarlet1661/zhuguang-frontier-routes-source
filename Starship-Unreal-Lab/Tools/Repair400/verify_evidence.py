"""Link raw native assertions and reject incomplete ordinary-client evidence."""
import sys,tempfile
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Repair400';sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Repair400 import capture
capture.configure();core=capture.core
p=read(E/'normal/acceptance-plan.json');pin=read(E/'native-current.json');run=Path(pin['folder'])
assert pin['sources']==core.sources()
journey,reopen=read(run/'journey.json'),read(run/'reopen.json')
assert journey['passed'] and reopen['passed'] and journey['finalState']==reopen['finalState']
for phase in ('journey','reopen'):
 safety=read(run/(phase+'-safety.json'))
 assert safety['exitCode']==0 and safety['windows']==safety['endpoints']==0
required=['failed installation retains stock, credit, hull, ledger and disk without a write loop',
 'one kit consumed and half of lost output recovered; breach remains','completed repair is not stackable',
 'new damage on unquoted side invalidates preview','cabinet change invalidates preview',
 'fan fault is permanent-tool reset, not a consumable job']
checks={x['name']:x['passed'] for x in journey['checks']}
assert all(checks[n] for n in required)
write(E/'cpu.json',dict(passed=True,sourceHashes=p['sourceHashes'],native=str(run),nativeHashes={n:sha(run/n) for n in ('journey.json','reopen.json','core.json')},
 recoveryAndPersistence=True,capabilityBoundaries=True,quoteInvalidation=True,existingCoreFailureSetUnchanged=all(v for n,v in checks.items() if n.startswith('core baseline '))))
with tempfile.TemporaryDirectory(prefix='receipt400-',dir=E) as tmp:
 t=Path(tmp);assert core.accepted(t,'hash',720) is False
 s=dict(passed=True,sha256='wrong',height=720,phases=[118],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
 write(t/'status.json',s);assert core.accepted(t,'hash',720) is False
 s.update(sha256='hash',height=1080);write(t/'status.json',s);assert core.accepted(t,'hash',720) is False
 s.update(height=720,pid=123);write(t/'status.json',s);assert core.accepted(t,'hash',720) is False
 s['pid']=None;write(t/'status.json',s);write(t/'originals.json',{'unplanned.png':'x'})
 try:core.accepted(t,'hash',720)
 except AssertionError:pass
 else:raise AssertionError('unplanned screenshot accepted')
write(E/'workflow-tests.json',dict(passed=True,sourceHashes=p['sourceHashes'],inputHashes=p['inputs'],receiptRejects=True,captureBudget=len(read(E/'normal/capture-plan.json'))==10,syntax=True))
print('Native evidence pinned; incomplete/wrong identity/live/unplanned client receipts rejected.')
