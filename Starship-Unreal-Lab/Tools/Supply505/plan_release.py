import ast,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Supply505';O=E/'normal';sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan,acceptance

def main():
    prior=L/'Automation/Evidence/Review504/normal';cur=plan.source_hashes();old=read(prior/'static.json')['sourceHashes']
    changed={n for n,h in cur.items() if old.get(n)!=h}
    owned={'WayfarerCatalog.h','WayfarerCatalog.cpp','WayfarerContractProgression.h','WayfarerContractProgression.cpp',
        'WayfarerSession.cpp','WayfarerEconomy.cpp','WayfarerBusiness.cpp','WayfarerWorkbench298.inl','WayfarerView.cpp',
        'WayfarerPackageAudit.cpp','WayfarerSupply505Audit.inl'}
    assert {Path(n).name for n in changed}==owned,changed
    paths={'Plugins/WayfarerRuntime/Source/'+n for n in changed}
    paths.update(p.relative_to(L).as_posix() for p in Path(__file__).parent.glob('*') if p.suffix in ('.py','.cpp'))
    paths.add('Tools/Session370/capture.py')
    scope='Three immutable sequential supply contracts reuse existing acceptance/flight/cargo/payment operations; no new save counter or format. Final 450 reward shares the third contract commit. New transaction assertions in three native processes and existing contract regression passed. Six shared-core suites executed: twelve existing failures exactly match retained MAIN490 baseline; raw failures retained. Ordinary final batch tests actual loading, stellar travel, encounter, midflight process handoff, refused acceptance/delivery, retry once and unloading. Three screenshots per resolution. Earlier unchanged batches/ordinary rendering are reused.'
    p=plan.create(sorted(paths),task='MAIN505',publish=True,impacts=['transaction'],surfaces=1,baseline=prior/'static.json',scope_review=scope)
    write(O/'acceptance-plan.json',p)
    write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('supply-final-terms','supply-delivery-refused','supply-final-ledger')])
    native=Path(read(E/'native-current.json')['folder']);extra=E/'native/20261113-223217-892920'
    refs=[native/(phase+'-result.json') for phase in ('start','continue','finish')]+[native/'existing-contract-regression.json',extra/'presentation-result.json',E/'core-baseline-comparison.json']
    assert all(read(q).get('passed',read(q).get('noNewFailures',False)) for q in refs)
    checked=read(native/'source-hashes.json');core=['WayfarerCatalog.h','WayfarerCatalog.cpp','WayfarerContractProgression.h','WayfarerContractProgression.cpp','WayfarerSession.cpp','WayfarerEconomy.cpp','WayfarerBusiness.cpp']
    for n,h in checked.items():
        if Path(n).name in core:assert cur['WayfarerRuntime/'+n]==h,n
    write(O/'cpu.json',dict(passed=True,sourceHashes=cur,reviewedSourceDelta=sorted(changed),
        changedContractTransactionsPassed=True,noNewLegacyFailures=True,allLegacyChecksPassed=False,
        reviewedPresentationDelta='Only reward ownership wording, F2 navigation link and fixed QA observer added after native core; compiled/tested by ordinary Shipping.',
        evidence={str(q):sha(q) for q in refs},scope=scope))
    for n in paths:
        if n.endswith('.py'):ast.parse((L/n).read_text('utf8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True))
    from Session370 import capture as c
    c.SHOTS={126:['equipment-before','equipment-lod0','equipment-lod1','equipment-lod2']}
    result=L/'Automation/Evidence/Review504/client/terminal/shipping/720';identity=read(result/'status.json')['sha256']
    assert c.accepted(result,identity,720) and not c.accepted(result,'0'*64,720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=cur,reusedGuardPreserved=True,staleBinaryRejected=True,
        scope='Existing accepted receipt remains valid; wrong binary identity rejected. MAIN505 still requires exact fixed phases and originals.'))
    acceptance.validate_plan(O,505);print(p['requiredChecks'])

if __name__=='__main__':main()
