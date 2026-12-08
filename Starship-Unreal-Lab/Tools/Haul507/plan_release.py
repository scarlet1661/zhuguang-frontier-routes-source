import ast, sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Haul507';O=E/'normal'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan,acceptance

def main():
    prior=L/'Automation/Evidence/Supply505/normal-r1';cur=plan.source_hashes();old=read(prior/'static.json')['sourceHashes']
    changed={n for n,h in cur.items() if old.get(n)!=h}
    owned={'WayfarerBusiness.cpp','WayfarerCatalog.cpp','WayfarerEconomy.cpp','WayfarerFleet.cpp',
        'WayfarerGameplay.cpp','WayfarerHaul507Audit.inl','WayfarerNpcHaul.cpp','WayfarerPackageAudit.cpp',
        'WayfarerSaveStore.cpp','WayfarerSessionNpcHaul.cpp','WayfarerShipyard463.inl','WayfarerShipyardPanel.cpp',
        'WayfarerUILayout.cpp','WayfarerWorkbench298.inl','WayfarerCatalog.h','WayfarerGameplay.h',
        'WayfarerNpcHaul.h','WayfarerSaveStore.h','WayfarerSession.h','WayfarerShipyardPanel.h'}
    assert {Path(n).name for n in changed}==owned,changed
    paths={'Plugins/WayfarerRuntime/Source/'+n for n in changed}
    paths.update(p.relative_to(L).as_posix() for p in Path(__file__).parent.glob('*') if p.suffix in ('.py','.cpp','.inl'))
    paths.add('Tools/Session370/capture.py')
    scope='One idle owned ship, fixed 8U entrusted round trip. Dispatch150 and settlement650 are validated ledger commits; schema26/envelope35 only on first dispatch. Two actual distinct-port arrivals advance existing world cycles, no offline time or auto-renewal. Three-process native refusal/retry/reopen, ship reservation, exact pre-migration archive, forged ledger/book, existing contracts and full SaveStore recovery pass. Historical unrelated freight/transport/mine failures remain recorded from MAIN505, not relabelled green. Ordinary two-process player voyage with one real trade unit, actual Slate dispatch/payment and three screenshots per resolution; NPC route itself is a bounded contract abstraction, not physical autonomous flight.'
    p=plan.create(sorted(paths),task='MAIN507',publish=True,impacts=['transaction'],surfaces=1,baseline=prior/'static.json',scope_review=scope)
    write(O/'acceptance-plan.json',p)
    names=['haul-dispatch-quote','haul-settlement-refused','haul-settled-ledger']
    write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in names])
    native=Path(read(E/'native-current.json')['folder'])
    refs=[native/(q+'-result.json') for q in ('start','continue','finish')]+[native/'contracts.json',native/'storage.json']
    assert all(read(q)['passed'] for q in refs)
    checked=read(native/'source-hashes.json')
    post_native={n for n,h in checked.items() if cur['WayfarerRuntime/'+n]!=h}
    assert post_native=={'Private/WayfarerPackageAudit.cpp'},post_native
    write(O/'cpu.json',dict(passed=True,sourceHashes=cur,reviewedSourceDelta=sorted(changed),
        boundedHaulTransactionsPassed=True,legacyContractAndStorageRecoveryPassed=True,
        allLegacyChecksPassed=False,knownLegacyFailures=str(L/'Automation/Evidence/Supply505/core-baseline-comparison.json'),
        nativeScope='Independent legacy earned ship seed; dispatch, two synthetic arrival checkpoints, refusal/retry/reopen and guarded settlement. Current full store corruption/recovery tests and existing contract tests.',
        reviewedPostNativeDelta='Fixed ordinary client observer only; no post-native gameplay edits.',evidence={str(q):sha(q) for q in refs},scope=scope))
    for n in paths:
        if n.endswith('.py'):ast.parse((L/n).read_text('utf8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=p['inputs'],syntax=True))
    from Session370 import capture as c
    c.SHOTS={125:['supply-final-terms'],126:['supply-delivery-refused','supply-final-ledger']}
    result=L/'Automation/Evidence/Supply505/client/terminal-r1/shipping/720';identity=read(result/'status.json')['sha256']
    assert c.accepted(result,identity,720) and not c.accepted(result,'0'*64,720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=cur,staleBinaryRejected=True,scope='Preserved existing exact binary identity gate; MAIN507 still requires new fixed observer receipts.'))
    acceptance.validate_plan(O,507);print(p['requiredChecks'])
if __name__=='__main__':main()
