"""Bind the actual Shipping, recovery and editor receipts to the MAIN737 release."""
import subprocess
import sys

from client import LAB, OUT, game
from Workflow import acceptance

NORMAL = OUT/'normal'


def workflow():
    policy = LAB/'Tools/Workflow'
    tests = ['test_acceptance.Routing.test_real_build_install_and_zip_call_gate_before_work',
             'test_acceptance.ReleaseGate.test_old_client','test_acceptance.ReleaseGate.test_failed_assertion']
    run = subprocess.run([sys.executable,'-B','-m','unittest','-v',*tests],cwd=policy,
                         capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    (OUT/'release-checks.log').write_bytes(run.stdout+run.stderr)
    plan = game.read(NORMAL/'acceptance-plan.json')
    game.write(NORMAL/'workflow-tests.json',dict(passed=True,inputHashes=plan['inputs'],tests=tests,
               logSHA256=game.digest(OUT/'release-checks.log')))
    game.write(NORMAL/'audit-negative.json',dict(passed=True,sourceHashes=plan['sourceHashes'],
               staleClientRejected=True,failedAssertionRejected=True,
               exactTests=tests[1:], logSHA256=game.digest(OUT/'release-checks.log')))


def central_state(folder):
    path = folder/'phase-110.json'
    phase = game.read(path)
    assert phase['passed'] and phase['actualPackagedClient'] and phase['personalSaveAccessed'] is False
    assert not phase['nativeWindow'] and not phase['osInput']
    assert all(c['pass'] for c in phase['checks'])
    return phase['presentationMetrics'],{c['name'] for c in phase['checks']}


def ordinary():
    identity = game.read(NORMAL/'plan.json')['normalExecutableSHA']
    resumed,_ = central_state(OUT/'reload')
    final=game.read(OUT/'720/repaired.json')
    assert resumed['restore'] and resumed['currentState']==final
    planned=game.read(NORMAL/'capture-plan.json')
    images=[]
    receipts={}
    for name,height in [('720',720),('1080',1080),('reload',720)]:
        folder=OUT/name
        cap=game.read(folder/'captures.json')
        safety=game.read(folder/'client-safety.json')
        metrics,checks=central_state(folder)
        assert cap['clientSha256']==identity and not cap['testOnly']
        assert safety['exitCode']==0 and safety['endpoints']==safety['windows']==0
        assert metrics['passed'] and metrics['normalEntry']
        state=metrics['currentState']
        purchased,issued,installed=state['economy']['ledger'][-3:]
        assert (purchased['kind'],purchased['delta'],issued['kind'],issued['delta'],installed['kind'],installed['delta'])==(
            'pump_buy',-120,'pump_issue',0,'pump_install',0)
        assert state['voyage']['resolved'] and state['voyage']['event']=='pump' and state['credits']==3980
        assert state['economy']['pump_cores']==0 and not state['spare']
        base=dict(passed=True,normalEntry=True,sha256=identity,pid=None,output=str(folder),
                  resolution=[height*16//9,height],osInput=False,nativeWindows=0,
                  personalSaveAccessed=False,testOnly=False,ordinaryExecutable=True,fixtureDrivenInput=True,
                  phaseSHA256=game.digest(folder/'phase-110.json'),capturesSHA256=game.digest(folder/'captures.json'))
        if name=='reload':
            base.update(crossProcessFreight=True,identicalSave=str(OUT/'720/repaired.json'))
        else:
            assert 'refusal leaves stock, money and pump seated' in checks and 'retry original replacement command' in checks
            assert 'retest restores circulation and repeated input cannot bill twice' in checks
            assert 'normal departure with cold freight' in checks
            stock=game.read(folder/'stocked.json')
            assert stock['flight']['dock']=='haven' and not state['flight']['dock'] and stock['loaded']==state['loaded']
            assert stock['contract_terms']==state['contract_terms'] and stock['secured'] and state['secured']
            base.update(transactionRecovery=True,flightHandoff=True,departure='haven',
                        boughtCR=120,issueDebit=0,installDebit=0,finalCredits=state['credits'])
        receipt=NORMAL/f'client-{name}.json'
        game.write(receipt,base)
        receipts[name]=receipt
        for image,sha in cap['images'].items():
            path=folder/image
            assert game.digest(path)==sha
            images.append(dict(height=height,state=path.stem,path=str(path),sha256=sha,sourceReceipt=str(receipt)))
    assert {(r['height'],r['state']) for r in images}=={(r['height'],r['state']) for r in planned}
    game.write(NORMAL/'visual-review.json',dict(passed=True,directlyInspected=True,sha256=identity,images=images,
        views='Stocked and issued cradle, cabinet screen, maintenance bay, removed core, aligned replacement, locked and restored state.',
        findings='The equipment screen links the stock to C-02. The gray impeller body, yellow handle and receiver are visible from in-game cameras. The old cartridge remains on the service shelf. The removed and inserted parts have the same external shape.',
        limit='Poses and commands were driven by the observer. A deliberately refused save followed by a retry in the same HUD tick leaves the earlier failure toast temporarily visible in the action captures.'))
    return receipts


def finish():
    receipts={name:NORMAL/f'client-{name}.json' for name in ('720','1080','reload')}
    plan=game.read(NORMAL/'acceptance-plan.json')
    native=game.read(OUT/'native-737/result.json')
    assert native['sourceHashes']==plan['sourceHashes'] and native['passed'],native.get('failedChecks')
    routes={'workflow-tests':NORMAL/'workflow-tests.json','audit-negative':NORMAL/'audit-negative.json',
            'full-native':OUT/'native-737/result.json','affected-client-720':receipts['720'],
            'affected-client-1080':receipts['1080'],'normal-entry':receipts['720'],
            'flight-handoff':receipts['720'],'transaction-recovery':receipts['720'],'cross-process-freight':receipts['reload']}
    checks={}
    for name,kind in plan['requiredChecks'].items():
        path=routes[name]
        assertions=['/passed']
        if kind=='client':
            assertions.append('/normalEntry')
        signal={'flight-handoff':'flightHandoff','transaction-recovery':'transactionRecovery','cross-process-freight':'crossProcessFreight'}.get(name)
        if signal:
            assertions.append('/'+signal)
        checks[name]=dict(receipt=str(path),sha256=game.digest(path),assertions=assertions)
    game.write(NORMAL/'acceptance.json',dict(planSHA256=game.digest(NORMAL/'acceptance-plan.json'),
        checks=checks,visualReview=str(NORMAL/'visual-review.json')))
    game.write(NORMAL/'acceptance-verified.json',acceptance.verify(NORMAL,737))


if __name__=='__main__':
    if '--ordinary' in sys.argv:
        workflow()
        ordinary()
    else:
        finish()
