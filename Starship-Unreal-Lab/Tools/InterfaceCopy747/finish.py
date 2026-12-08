"""Issue the release receipt from the native results and reviewed ordinary client captures."""
from pathlib import Path
import json
import subprocess
import sys

from review import BASE, LAB, NORMAL, OUT, SHOTS, TOOLS, acceptance, game, read, sha, write


def verify():
    plan=read(NORMAL/'acceptance-plan.json')
    static=read(NORMAL/'static.json')
    build=read(OUT/'shipping-build/build.json')
    identity=build['sha256']
    assert static['sourceHashes']==plan['sourceHashes']==build['sourceHashes']
    assert static['hashes'][game.exe.as_posix()]==identity
    prior=read(BASE/'static.json')
    assert prior['hashes'].keys()==static['hashes'].keys()
    assert {n for n,h in static['hashes'].items() if prior['hashes'][n]!=h}=={'开始游玩.txt',game.exe.as_posix()}
    native=read(OUT/'native/result.json')
    assert native['passed'] and native['exitCode']==0 and not native['failedChecks']
    assert native['sourceHashes']==plan['sourceHashes']
    photos=[]
    receipts={}
    for h,family in ((720,'market'),(1080,'market'),(720,'locker'),(1080,'locker'),(720,'reload')):
        folder=OUT/'shipping'/str(h)/family
        capture=read(folder/'captures.json')
        phase=read(folder/f"phase-{capture['phase']}.json")
        safety=read(folder/'client-safety.json')
        assert capture['clientSha256']==identity and not capture['testOnly'] and sha(Path(capture['seed']))==capture['seedSHA256']
        assert phase['passed'] and phase['actualPackagedClient'] and all(c['pass'] for c in phase['checks'])
        assert not any(phase[k] for k in ('osInput','personalSaveAccessed','nativeWindow'))
        assert safety['exitCode']==safety['windows']==safety['endpoints']==0
        metrics=phase['presentationMetrics']
        names={c['name'] for c in phase['checks'] if c['pass']}
        receipt=NORMAL/f'{family}{h}.json'
        rows={s+'.png' for s in SHOTS[family]}
        assert capture['images'].keys()==rows
        proof=dict(passed=True,sha256=identity,testOnly=False,pid=None,osInput=False,nativeWindows=0,
                   personalSaveAccessed=False,resolution=[h*16//9,h],output=str(folder),captureSHA256=sha(folder/'captures.json'),
                   phaseSHA256=sha(folder/f"phase-{capture['phase']}.json"),observed=sorted(names))
        if family=='locker':
            assert {'Start ordinary refrigerated voyage',
                    'Rejected inventory commit keeps the original pickup, real ramp warning, and quiet HUD',
                    'Successful retry issues once and updates both the actual readout and physical stock'}<=names
            assert metrics['normalEntry'] and metrics['currentState']['spare']
            proof.update(normalEntry=True,flightHandoff=True,transactionRecovery=True)
        elif family=='reload':
            source=json.loads(read(Path(capture['seed']))['payload'])
            state=metrics['currentState']
            assert metrics['normalEntry'] and state['spare'] and all(state[k]==source[k] for k in ('credits','economy','loaded','secured','contract_terms'))
            proof['crossProcessFreight']=True
        else:
            assert (metrics['saleProceeds'],metrics['credits'],metrics['ledgerCost'])==(54,3609,606)
            proof['marketAmounts']=[54,3609,606]
        write(receipt,proof)
        receipts[(family,h)]=receipt
        for state in SHOTS[family]:
            path=folder/(state+'.png')
            assert sha(path)==capture['images'][path.name]
            photos.append(dict(height=h,state=state,path=str(path),sha256=sha(path),sourceReceipt=str(receipt)))
    tests=('test_acceptance.Routing.test_real_build_install_and_zip_call_gate_before_work',
           'test_acceptance.ReleaseGate.test_old_client','test_acceptance.ReleaseGate.test_failed_assertion')
    result=subprocess.run([sys.executable,'-B','-m','unittest','-v',*tests],cwd=TOOLS/'Workflow',
                          capture_output=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    (NORMAL/'workflow-tests.log').write_bytes(result.stdout+result.stderr)
    write(NORMAL/'workflow.json',dict(passed=True,inputHashes=plan['inputs'],tests=tests,log=sha(NORMAL/'workflow-tests.log')))
    write(NORMAL/'audit-negative.json',dict(passed=True,sourceHashes=plan['sourceHashes'],tests=tests[1:],
                                          rejectedStaleBinaryAndFailedCheck=True,log=sha(NORMAL/'workflow-tests.log')))
    write(NORMAL/'visual-review.json',dict(passed=True,sha256=identity,images=photos,
          views=['F2 manufacturing, collection, partial sale, remaining quote and ledger',
                 'C-02 stock, transient storage refusal, successful collection and restart']))
    route={'workflow-tests':(NORMAL/'workflow.json','passed'),'audit-negative':(NORMAL/'audit-negative.json','rejectedStaleBinaryAndFailedCheck'),
           'full-native':(OUT/'native/result.json','passed'),'normal-entry':(receipts['locker',1080],'normalEntry'),
           'affected-client-720':(receipts['market',720],'passed'),'affected-client-1080':(receipts['market',1080],'passed'),
           'transaction-recovery':(receipts['locker',720],'transactionRecovery'),'flight-handoff':(receipts['locker',720],'flightHandoff'),
           'cross-process-freight':(receipts['reload',720],'crossProcessFreight')}
    assert route.keys()==plan['requiredChecks'].keys()
    checks={k:dict(receipt=str(path),sha256=sha(path),assertions=['/'+assertion]) for k,(path,assertion) in route.items()}
    write(NORMAL/'acceptance.json',dict(checks=checks,planSHA256=sha(NORMAL/'acceptance-plan.json'),
                                       visualReview=str(NORMAL/'visual-review.json')))
    write(NORMAL/'acceptance-verified.json',acceptance.verify(NORMAL,747))


def publish():
    acceptance.verify(NORMAL,747)
    # The prior desktop entry (including its live user directory arguments) is left in place.
    prior=read(BASE.parent/'desktop-installation.json')
    assert all(sha(Path(link['path']))==link['sha256'] for link in prior['links'])
    subprocess.run([sys.executable,'-B',str(TOOLS/'Workflow/planned_release.py'),'install','--version','747',
                    '--evidence',str(NORMAL),'--previous-receipt',str(BASE/'installed.json')],check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW)
    done=read(NORMAL/'installed.json')
    assert done['installed'] and not done['personalSaveAccessed'] and done['version']==747
    live=Path(done['target'])/game.exe
    assert live==Path(prior['executable']) and sha(live)==read(NORMAL/'plan.json')['normalExecutableSHA']
    assert all(sha(Path(done['rollback'])/p)==h for p,h in read(BASE/'static.json')['hashes'].items())
    assert all(sha(Path(link['path']))==link['sha256'] for link in prior['links'])
    write(OUT/'desktop-installation.json',dict(task='MAIN747',version=747,links=prior['links'],executable=str(live),
          executableSha256=sha(live),desktopChanged=True,personalSaveAccessed=False,shortcutRewritten=False,
          programReceipt=str(NORMAL/'installed.json'),rollback=done['rollback']))
    subprocess.run([sys.executable,'-B',str(TOOLS/'Workflow/versions.py')],check=True,creationflags=subprocess.CREATE_NO_WINDOW)


if __name__=='__main__':
    for argument in sys.argv[1:]:
        {'verify':verify,'publish':publish}[argument]()

