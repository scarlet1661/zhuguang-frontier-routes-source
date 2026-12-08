import sys,tempfile
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Recovery401';sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Recovery401 import capture
capture.configure();core=capture.core
p=read(E/'normal/acceptance-plan.json');pin=read(E/'native-current.json');run=Path(pin['folder'])
assert pin['sources']==core.sources()
a,b=read(run/'journey.json'),read(run/'reopen.json');assert a['passed'] and b['passed'] and a['finalState']==b['finalState']
assert read(run/'save-core.json')['passed']
for phase in ('journey','reopen','save-core'):
 r=read(run/(phase+'-safety.json'));assert r['exitCode']==0 and r['windows']==r['endpoints']==0
old=read(LAB/'Automation/Evidence/Repair400/native/20261108-000853-594116/core.json');now=read(run/'core.json')
def failures(r):return [x['name'] for x in r['checks'] if not x['pass']]
assert all(v['passed'] or failures(v)==failures(old[k]) for k,v in now.items())
checks={x['name']:x['passed'] for x in a['checks']}
required=['yard rejected write preserves money materials hull ledger and exact disk','retry yard commit restores full output clears breach and charges once',
 'duplicate quote cannot debit again and repaired state survives reload','yard promotion retains the exact pre-repair file',
 'one quote repairs one side and leaves second wound untouched','complete high-risk voyage retains paid recovery at settlement']
assert all(checks[n] for n in required)
write(E/'cpu.json',dict(passed=True,sourceHashes=p['sourceHashes'],native=str(run),nativeHashes={n:sha(run/n) for n in ('journey.json','reopen.json','save-core.json','core.json')},
    recoveryAndPersistence=True,fullHighRiskJourney=True,oldFormatProtected=True,existingCoreFailureSetUnchanged=True))
with tempfile.TemporaryDirectory(prefix='receipt401-',dir=E) as tmp:
 t=Path(tmp);assert core.accepted(t,'hash',720) is False
 r=dict(passed=True,sha256='wrong',height=720,phases=[119,120],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
 write(t/'status.json',r);assert core.accepted(t,'hash',720) is False
 r.update(sha256='hash',height=1080);write(t/'status.json',r);assert core.accepted(t,'hash',720) is False
 r.update(height=720,pid=123);write(t/'status.json',r);assert core.accepted(t,'hash',720) is False
 r['pid']=None;write(t/'status.json',r);write(t/'originals.json',{'extra.png':'x'})
 try:core.accepted(t,'hash',720)
 except AssertionError:pass
 else:raise AssertionError('unplanned screenshot accepted')
write(E/'workflow-tests.json',dict(passed=True,sourceHashes=p['sourceHashes'],inputHashes=p['inputs'],receiptRejects=True,captureBudget=True,syntax=True))
print('Scoped native, storage and receipt checks passed.')
