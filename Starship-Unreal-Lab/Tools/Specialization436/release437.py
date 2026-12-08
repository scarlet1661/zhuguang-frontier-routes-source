"""One scoped release, reuse completed native economy/save evidence by exact core hashes."""
import ast,sys,tempfile
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Specialization437';OUT=E/'normal-r1'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha,sources
from Workflow import plan
from Specialization436.capture437 import SHOTS
def prepare():
    n=read(E/'native-current.json');folder=Path(n['folder']);journey=Path(n['journeyFolder']);now=sources()
    assert n['passed'] and n['hostRestored']
    changed={p for p in set(now)|set(n['sources']) if now.get(p)!=n['sources'].get(p)}
    allowed={'Private/WayfarerPackageAudit.cpp','Private/WayfarerSpecialization437Audit.inl','Private/WayfarerWorkbench298.inl'}
    assert changed<=allowed,changed
    receipts={}
    for base,phase in ((journey,'journey'),(journey,'reopen'),(folder,'save-core')):
        r=read(base/(phase+'.json'));s=read(base/(phase+'-safety.json'))
        assert r['passed'] and s['exitCode']==s['windows']==s['endpoints']==0
        for p in (base/(phase+'.json'),base/(phase+'-safety.json')):receipts[str(p)]=sha(p)
    c=read(folder/'core-comparison.json');assert all(v['passed'] or v['failures']==v['baselineFailures'] for v in c.values())
    receipts[str(folder/'core-comparison.json')]=sha(folder/'core-comparison.json')
    baseline='Automation/Evidence/Relay435/normal-r2/static.json'
    current=plan.source_hashes();previous=read(LAB/baseline)['sourceHashes']
    paths=[str(plan.SOURCE/n) for n,h in current.items() if previous.get(n)!=h]
    paths += [p.relative_to(LAB).as_posix() for p in Path(__file__).parent.iterdir() if p.suffix in ('.py','.inl')]
    paths+=['Tools/Session370/capture.py','Docs/ArtContracts/ART-UI-13-ship-specialization-main437.json','Docs/ArtContracts/ART-UI-13-specialization-main437-review.json']
    scope='K01 freight/cold specialization: first assembly consumes four earned parts plus 300 credits, keeps module ownership and original upgrades, reduces capacity by four units and halves fault warming. Schema17/envelope26 opt-in migration with exact previous backup, atomic ledger replay and free empty-hold switching at haven. Native actual cold freight and independent reopen plus core baseline comparison reused unchanged. Post-native UI only clears redundant success Message; audit routing is isolated. Three ordinary-client frames per resolution, actual refusal/retry/material unloading, free switch, cold contract loading, handoff/pause, flight reopen and delivery in separate processes. No new mesh, collision, routes or unrelated UI review.'
    p=plan.create(paths,task='MAIN437',publish=True,impacts=['core','transaction','visual'],surfaces=1,baseline=baseline,scope_review=scope)
    write(OUT/'acceptance-plan.json',p);write(OUT/'capture-plan.json',[dict(height=h,state=name) for h in (720,1080) for names in SHOTS.values() for name in names])
    write(E/'cpu.json',dict(passed=True,sourceHashes=current,receipts=receipts,scope=scope,transactionRecovery=True,crossProcessReopen=True,
        noNewSharedCoreFailures=True,existingCoreFailures=c,nativeSourceDelta=sorted(changed),gpuVerified=False,installed=False))
    for path in paths:
        if path.endswith('.py'):ast.parse((LAB/path).read_text('utf-8-sig'))
    from Session370 import capture as runner
    runner.SHOTS=SHOTS;assert runner.campaign_flags(437)==['-WayfarerSpecialization437']
    with tempfile.TemporaryDirectory(prefix='receipt-',dir=E) as temp:
        target=Path(temp);assert not runner.accepted(target,'new',720)
        r=dict(passed=True,sha256='old',height=720,phases=list(SHOTS),pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False)
        write(target/'status.json',r);assert not runner.accepted(target,'new',720)
        r.update(sha256='new',pid=123);write(target/'status.json',r);assert not runner.accepted(target,'new',720)
    write(E/'audit-negative.json',dict(passed=True,sourceHashes=current,staleMissingRunningRejected=True))
    write(E/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True,captureCount=6))
    print('MAIN437 scoped candidate prepared; no installed changes.')
def accept():
    p=read(OUT/'acceptance-plan.json');checks={}
    for name,kind in p['requiredChecks'].items():
        target=E/('workflow-tests.json' if name=='workflow-tests' else 'audit-negative.json' if name=='audit-negative' else 'cpu.json');flags=['/passed']
        if kind=='client':
            target=OUT/f'profile{720 if name.endswith("720") else 1080}.json';flags+=['/profileRetained']
            values={'normal-entry':'normalEntry','transaction-recovery':'transactionRecovery','flight-handoff':'flightHandoff','cross-process-freight':'crossProcessFreight'}
            if name in values:flags+=['/'+values[name]]
        checks[name]=dict(receipt=str(target),sha256=sha(target),assertions=flags)
    write(OUT/'acceptance.json',dict(planSHA256=sha(OUT/'acceptance-plan.json'),checks=checks,visualReview=str(OUT/'visual-review.json')))
if __name__=='__main__':{'prepare':prepare,'accept':accept}[sys.argv[1]]()
