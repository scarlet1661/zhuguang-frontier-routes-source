"""Bind unchanged tested transactions and new scene presentation to one ordinary release."""
import ast,sys,tempfile
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Relay435';OUT=E/'normal-r2'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow import plan
def prepare():
    n=read(E/'native-current.json');folder=Path(n['folder']);journey=Path(n['journeyFolder']);now=sources()
    assert n['passed'] and n['hostRestored']
    changed={p for p in set(now)|set(n['sources']) if now.get(p)!=n['sources'].get(p)}
    allowed={'Public/WayfarerWorld.h','Private/WayfarerOuterArt.cpp','Private/WayfarerGameRuntime.cpp','Private/WayfarerWorldStellar.cpp',
        'Private/WayfarerPackageAudit.cpp','Private/WayfarerRelay435Audit.inl','Private/WayfarerWorkbench298.inl'}
    assert changed<=allowed,changed
    receipts={}
    for base,phase in ((journey,'journey'),(journey,'reopen'),(folder,'save-core')):
        r=read(base/(phase+'.json'));s=read(base/(phase+'-safety.json'))
        assert r['passed'] and s['exitCode']==s['windows']==s['endpoints']==0
        for p in (base/(phase+'.json'),base/(phase+'-safety.json')):receipts[str(p)]=sha(p)
    c=read(folder/'core-comparison.json');assert all(v['passed'] or v['failures']==v['baselineFailures'] for v in c.values())
    receipts[str(folder/'core-comparison.json')]=sha(folder/'core-comparison.json')
    assets=read(E/'assets/reload.json');assert assets['passed'] and assets['triangles']==180 and assets['originalBoundsMaxDifferenceCm']==0
    assert all(sha(LAB/'Automation/Work/Exterior427Assets'/p)==h for p,h in assets['assets'].items())
    for p in ('author-check.json','assets/create.json','assets/reload.json','assets/inputs.json'):receipts[str(E/p)]=sha(E/p)
    baseline='Automation/Evidence/Station434/normal/static.json'
    current=plan.source_hashes();previous=read(LAB/baseline)['sourceHashes']
    paths=[str(plan.SOURCE/n) for n,h in current.items() if previous.get(n)!=h]
    paths += [p.relative_to(LAB).as_posix() for p in Path(__file__).parent.iterdir() if p.suffix in ('.py','.inl','.ps1')]
    paths+=['Tools/UI298/release.py','Tools/Session370/capture.py','Automation/Evidence/Relay435/assets/reload.json','Automation/Evidence/Relay435/assets/inputs.json']
    scope='Persistent relay restoration: earned recovery, existing factory or purchase supplies, four owned parts installed atomically, actual next-port arrival activates one array and delivered-stock depot. Native transaction/schema/ledger journeys and independent reopen reused by exact core hashes. Post-native delta is visual-only world configuration/context visibility, one audit path, and clearing a stale page error; no transaction change. Original collider retained and restored visual is NoCollision. Ordinary client verifies real Slate refusal/retry, cargo, navigation/pause/reopen, new supply delivery and persistent visual/inventory in three processes. Five shots per resolution; no unrelated UI/art retesting. Shared native baseline has known legacy failures unchanged, not claimed all-green.'
    p=plan.create(paths,task='MAIN435',publish=True,impacts=['core','navigation','transaction','visual'],surfaces=2,baseline=baseline,scope_review=scope)
    write(OUT/'acceptance-plan.json',p)
    from Relay435.capture import SHOTS
    write(OUT/'capture-plan.json',[dict(height=h,state=name) for h in (720,1080) for names in SHOTS.values() for name in names])
    write(E/'cpu.json',dict(passed=True,sourceHashes=current,receipts=receipts,scope=scope,
        transactionRecovery=True,crossProcessReopen=True,noNewSharedCoreFailures=True,existingCoreFailures=c,
        nativeSourceDelta=sorted(changed),visualRuntimePending=True,gpuVerified=False,installed=False))
    for path in paths:
        if path.endswith('.py'):ast.parse((LAB/path).read_text('utf-8-sig'))
    from Session370 import capture as runner
    runner.SHOTS=SHOTS;assert runner.campaign_flags(435)==['-WayfarerRelay435']
    with tempfile.TemporaryDirectory(prefix='receipt-',dir=E) as temp:
        target=Path(temp);assert not runner.accepted(target,'new',720)
        r=dict(passed=True,sha256='old',height=720,phases=list(SHOTS),pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
        write(target/'status.json',r);assert not runner.accepted(target,'new',720)
        r.update(sha256='new',pid=123);write(target/'status.json',r);assert not runner.accepted(target,'new',720)
    write(E/'audit-negative.json',dict(passed=True,sourceHashes=current,staleMissingRunningRejected=True))
    write(E/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True,assetIdentity=True,captureCount=10))
    print('MAIN435 normal release scope prepared; no GPU or installed changes.')
def accept():
    p=read(OUT/'acceptance-plan.json');checks={}
    for name,kind in p['requiredChecks'].items():
        target=E/('workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json');flags=['/passed']
        if kind=='client':
            target=OUT/f'relay{720 if name.endswith("720") else 1080}.json';flags+=['/persistentFacility']
            values={'normal-entry':'normalEntry','transaction-recovery':'transactionRecovery','flight-handoff':'flightHandoff','cross-process-freight':'crossProcessFreight'}
            if name in values:flags+=['/'+values[name]]
        checks[name]=dict(receipt=str(target),sha256=sha(target),assertions=flags)
    write(OUT/'acceptance.json',dict(planSHA256=sha(OUT/'acceptance-plan.json'),checks=checks,visualReview=str(OUT/'visual-review.json')))
if __name__=='__main__':{'prepare':prepare,'accept':accept}[sys.argv[1]]()
