"""Reuse unchanged economy/route proof; publish only after the station client walk."""
import ast,sys,tempfile
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Station434';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow import plan

def prepare():
    native=read(E/'native-current.json');folder=Path(native['folder']);now=sources()
    assert native['passed'] and native['hostRestored']
    changed={n for n in set(now)|set(native['sources']) if now.get(n)!=native['sources'].get(n)}
    assert changed<= {'Private/WayfarerPackageAudit.cpp','Private/WayfarerStation434Audit.inl'},changed
    receipts={}
    for phase in ('walk','reopen'):
        r=read(folder/(phase+'.json'));s=read(folder/(phase+'-safety.json'))
        assert r['passed'] and all(x['passed'] for x in r['checks']) and s['exitCode']==s['windows']==s['endpoints']==0
        for path in (folder/(phase+'.json'),folder/(phase+'-safety.json')):receipts[str(path)]=sha(path)
    baseline='Automation/Evidence/Sun431/normal-r1/static.json'
    current=plan.source_hashes();previous=read(LAB/baseline)['sourceHashes']
    paths=[str(plan.SOURCE/n) for n,h in current.items() if previous.get(n)!=h]
    paths += [p.relative_to(LAB).as_posix() for p in Path(__file__).parent.iterdir() if p.suffix in ('.py','.inl','.ps1')]
    paths += ['Tools/UI298/release.py','Tools/Session370/capture.py','Automation/Evidence/Station434/assets/assembly.json','Automation/Evidence/Station434/assets/reload.json']
    scope='First useful Beichen station. Reuse MAIN431 regional navigation/market/save milestone; delta verified by actual complete-map character capsule walking out and back, aim/reach, existing services, refusal/retry and separate process reopen. Ordinary client repeats the new player path with three images per resolution and carries purchased cargo through a navigation handoff and separate process. Private accepted gray geometry/window only; author material/detail candidates not installed. No persistence schema or prices changed.'
    p=plan.create(paths,task='MAIN434',publish=True,impacts=['core','navigation','transaction','visual'],surfaces=2,baseline=baseline,scope_review=scope)
    write(OUT/'acceptance-plan.json',p)
    write(OUT/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('station-entry','station-services','station-return')])
    write(E/'cpu.json',dict(passed=True,sourceHashes=current,receipts=receipts,scope=scope,stationWalk=True,transactionRecovery=True,crossProcessReopen=True,
        finalStateFieldClarification='Legacy harness finalState is unused; actual station state is metrics.persistedAshore / restoredState.',gpuVerified=False,installed=False))
    for path in paths:
        if path.endswith('.py'):ast.parse((LAB/path).read_text('utf-8-sig'))
    from Session370 import capture as runner
    from Station434.capture import SHOTS
    runner.SHOTS=SHOTS
    assert runner.campaign_flags(434)==['-WayfarerStation434']
    with tempfile.TemporaryDirectory(prefix='receipt-',dir=E) as tmp:
        target=Path(tmp);assert not runner.accepted(target,'new',720)
        r=dict(passed=True,sha256='old',height=720,phases=[125,126],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
        write(target/'status.json',r);assert not runner.accepted(target,'new',720)
        r.update(sha256='new',pid=123);write(target/'status.json',r);assert not runner.accepted(target,'new',720)
    write(E/'audit-negative.json',dict(passed=True,sourceHashes=current,staleMissingRunningRejected=True))
    assets=read(E/'assets/reload.json');host=LAB/'Automation/Work/Exterior427Assets'
    assert all(sha(host/n)==h for n,h in assets['assets'].items())
    write(E/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True,assetIdentity=True,captureCount=6))
    print('MAIN434 ordinary candidate scope ready; native gameplay reused, GPU acceptance pending.')

def accept():
    p=read(OUT/'acceptance-plan.json');checks={}
    for name,kind in p['requiredChecks'].items():
        target=E/('workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json');flags=['/passed']
        if kind=='client':
            target=OUT/f'station{720 if name.endswith("720") else 1080}.json';flags+=['/stationWalking']
            values={'normal-entry':'normalEntry','transaction-recovery':'transactionRecovery','flight-handoff':'flightHandoff','cross-process-freight':'crossProcessFreight'}
            if name in values:flags+=['/'+values[name]]
        checks[name]=dict(receipt=str(target),sha256=sha(target),assertions=flags)
    write(OUT/'acceptance.json',dict(planSHA256=sha(OUT/'acceptance-plan.json'),checks=checks,visualReview=str(OUT/'visual-review.json')))

if __name__=='__main__':{'prepare':prepare,'accept':accept}[sys.argv[1]]()
