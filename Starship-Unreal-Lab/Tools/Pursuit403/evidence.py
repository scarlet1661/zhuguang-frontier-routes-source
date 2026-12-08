"""Prepare/verify bounded MAIN403 evidence, without starting GPU work."""
import ast,sys,tempfile
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Pursuit403';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow import plan
from Pursuit403 import capture

def prepare():
    base='Automation/Evidence/Tools402/normal/static.json';old=read(LAB/base)['sourceHashes'];now=plan.source_hashes()
    paths=[str(plan.SOURCE/n) for n in sorted(set(old)|set(now)) if old.get(n)!=now.get(n)]
    paths+=['Config/DefaultGame.ini','Tools/Session370/capture.py','Tools/UI298/release.py']
    paths += [p.relative_to(LAB).as_posix() for p in (LAB/'Tools/Pursuit403').iterdir() if p.suffix in ('.py','.inl')]
    review='New precision haven-relay contracts use persisted physical pursuit, save envelope 22, C/X and hold, real zone and one-shot projectile. Legacy orders retain their rule; no art/repair/price changes. Complete native core plus one cross-process freight per resolution; three representative images each. Ordinary config enabled only in candidate and uninstalled project until accepted.'
    p=plan.create(paths,task='MAIN403',publish=True,impacts=['transaction','navigation'],surfaces=1,baseline=base,scope_review=review)
    write(OUT/'acceptance-plan.json',p)
    write(OUT/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for names in capture.SHOTS.values() for n in names])
    print(p['requiredChecks'])

def verify():
    capture.configure();core=capture.core;p=read(OUT/'acceptance-plan.json');pin=read(E/'native-current.json');run=Path(pin['folder'])
    assert pin['sources']==sources() and pin['hostRestored']
    a,b=read(run/'journey.json'),read(run/'reopen.json');assert a['passed'] and b['passed']
    assert read(run/'save-core.json')['passed']
    for phase in ('journey','reopen','save-core'):
        r=read(run/(phase+'-safety.json'));assert r['exitCode']==0 and r['windows']==r['endpoints']==0
    old=read(Path(read(LAB/'Automation/Evidence/Recovery401/native-current.json')['folder'])/'core.json');now=read(run/'core.json')
    def failures(r):return [x['name'] for x in r['checks'] if not x.get('pass',x.get('passed',False))]
    assert all(v['passed'] or failures(v)==failures(old[k]) for k,v in now.items())
    names={x['name']:x['passed'] for x in a['checks']}
    required=['contradictory pursuit and navigation positions are rejected','failed dual-ship checkpoint changes neither disk money damage nor committed encounter',
        'C retries the checkpoint without resetting progress','delivery settles once and survives reload',
        'legacy signed order retains old rules when candidate switch is on','version promotion retains an older synthetic campaign']
    assert all(names[n] for n in required)
    write(E/'cpu.json',dict(passed=True,sourceHashes=p['sourceHashes'],native=str(run),nativeHashes={n:sha(run/n) for n in ('journey.json','reopen.json','save-core.json','core.json')},
        recoveryAndPersistence=True,fullHighRiskJourney=True,oldFormatProtected=True,existingCoreFailureSetUnchanged=True))
    for path in p['paths']:
        if path.endswith('.py'):ast.parse((LAB/path).read_text('utf-8-sig'))
    with tempfile.TemporaryDirectory(prefix='receipt403-',dir=E) as tmp:
        t=Path(tmp);assert not core.accepted(t,'hash',720)
        r=dict(passed=True,sha256='wrong',height=720,phases=[122,123],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
        write(t/'status.json',r);assert not core.accepted(t,'hash',720)
        r.update(sha256='hash',height=1080);write(t/'status.json',r);assert not core.accepted(t,'hash',720)
        r.update(height=720,pid=123);write(t/'status.json',r);assert not core.accepted(t,'hash',720)
        r['pid']=None;write(t/'status.json',r);write(t/'originals.json',{'extra.png':'x'})
        try:core.accepted(t,'hash',720)
        except AssertionError:pass
        else:raise AssertionError('unplanned screenshot accepted')
    write(E/'workflow-tests.json',dict(passed=True,sourceHashes=p['sourceHashes'],inputHashes=p['inputs'],receiptRejects=True,captureBudget=True,syntax=True))
    print('Native storage/campaign and receipt checks passed.')

if __name__=='__main__':
    {'prepare':prepare,'verify':verify}[sys.argv[1]]()
