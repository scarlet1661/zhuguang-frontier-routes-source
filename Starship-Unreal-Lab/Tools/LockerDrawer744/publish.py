"""Validate the photographed normal binary, adopt the private assets, and update the desktop."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
from client import BASE, CAPTURE_ROOT, LAB, NORMAL, OUT, SHOTS, T, acceptance, game, observe_stop_request, read, sha, write
from revision import DISPLAY, KEY, VERSION, WORKTOP


def verify():
    scope=read(NORMAL/'acceptance-plan.json')
    identity=read(NORMAL/'plan.json')['normalExecutableSHA']
    rebuilt=read(OUT/'shipping-build/build.json')
    assert rebuilt['sha256']==identity and rebuilt['sourceHashes']==scope['sourceHashes']
    if DISPLAY:
        frozen=read(CAPTURE_ROOT/'static.json')
        assert frozen['hashes']==read(NORMAL/'static.json')['hashes'] and frozen['sourceHashes']==scope['sourceHashes']
        old,new=read(BASE/'static.json')['hashes'],read(NORMAL/'static.json')['hashes']
        assert old.keys()==new.keys()
        assert {n for n in new if new[n]!=old[n]}=={'开始游玩.txt',game.exe.as_posix()}
        full_native=read(OUT/'native-746/result.json')
        assert full_native['passed'] and full_native['sourceHashes']==scope['sourceHashes']
    else:
        native=read(OUT/'native-assets.json')
        assert read(OUT/'import.json')==read(OUT/'reopen.json') and len(native)==(2 if WORKTOP else 15)
        assert all(sha(OUT/'native'/n)==d for n,d in native.items())
        files=read(OUT/'bundle/files.json')
        assert all(sha(OUT/'bundle'/n)==d for n,d in files.items())
    photos=[]
    for h in (720,1080):
        dest=CAPTURE_ROOT/'shipping'/str(h)
        cap,phase,safety=[read(dest/n) for n in ('captures.json','phase-110.json','client-safety.json')]
        assert safety['exitCode']==safety['windows']==safety['endpoints']==0
        assert not cap['testOnly'] and cap['clientSha256']==identity
        assert phase['passed'] and phase['actualPackagedClient']
        assert not any(phase[n] for n in ('nativeWindow','osInput','personalSaveAccessed'))
        m=phase['presentationMetrics']
        assert m['normalEntry'] and all(x['pass'] for x in phase['checks'])
        names={x['name'] for x in phase['checks']}
        if WORKTOP:
            assert 'Original shelf actor carries the full-size worktop and front display drawer' in names
            assert 'Loaded core rests on the centre of the closed worktop' in names
        expected_checks=('Only the visible glass accepts aim; the closed display reads real stock',
                      'Opening or repeating E during travel does not take a core',
                      'Extended display and its moving target offer the real issue action',
                      'Refused save leaves stock untouched and displays retry on the glass',
                      'Successful retry issues once and updates both the actual readout and physical stock',
                      'Repeated input retracts the drawer and reloading preserves exactly one issued core',
                      'Start ordinary refrigerated voyage') if DISPLAY else ('Opening the loaded drawer costs nothing and does not issue stock',
                      'Take stock through the production C-02 issuance action',
                      'Walking away retracts the empty drawer','Start ordinary refrigerated voyage')
        for check in expected_checks:
            assert check in names,check
        assert [row['file'] for row in m['samples']]==[n+'.png' for n in SHOTS]
        assert [row['rackVisible'] for row in m['samples']]==[True,True,False]
        state=m['currentState']
        assert state['voyage']['plan']=='pump' and state['voyage']['event']=='pump' and state['spare']
        assert sum(1 for row in state['economy']['ledger'] if row['kind']=='pump_issue')==1
        assert sha(dest/'crew-seed.json')==sha(BASE/'shipping'/str(h)/'crew-seed.json')
        receipt=NORMAL/f'client{h}.json'
        write(receipt,dict(passed=True,normalEntry=True,flightHandoff=True,transactionRecovery=DISPLAY,sha256=identity,testOnly=False,
            resolution=[h*16//9,h],osInput=False,nativeWindows=0,personalSaveAccessed=False,
            pid=None,output=str(dest),observed=sorted(names),phaseSHA256=sha(dest/'phase-110.json')))
        for state_name in SHOTS:
            path=dest/(state_name+'.png')
            assert sha(path)==cap['images'][path.name]
            photos.append(dict(height=h,state=state_name,path=str(path),sha256=sha(path),sourceReceipt=str(receipt)))
    tests=['test_acceptance.Routing.test_real_build_install_and_zip_call_gate_before_work',
           'test_acceptance.ReleaseGate.test_old_client','test_acceptance.ReleaseGate.test_failed_assertion']
    r=subprocess.run([sys.executable,'-B','-m','unittest','-v',*tests],cwd=T/'Workflow',check=True,
                     capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    (NORMAL/'workflow-tests.log').write_bytes(r.stdout+r.stderr)
    write(NORMAL/'workflow.json',dict(passed=True,inputHashes=scope['inputs'],tests=tests,log=sha(NORMAL/'workflow-tests.log')))
    write(NORMAL/'audit-negative.json',dict(passed=True,sourceHashes=scope['sourceHashes'],
          rejectedStaleBinaryAndFailedCheck=True,tests=tests[1:],log=sha(NORMAL/'workflow-tests.log')))
    if DISPLAY:
        dest=CAPTURE_ROOT/'reload'
        reload=read(dest/'phase-110.json')
        cap=read(dest/'captures.json')
        safety=read(dest/'client-safety.json')
        assert cap['clientSha256']==identity and not cap['testOnly']
        assert safety['exitCode']==safety['windows']==safety['endpoints']==0
        assert reload['actualPackagedClient'] and reload['passed'] and all(c['pass'] for c in reload['checks'])
        assert not any(reload[n] for n in ('nativeWindow','osInput','personalSaveAccessed'))
        m=reload['presentationMetrics']
        assert m['normalEntry'] and any(c['name'].startswith('New ordinary process reads the issued display') for c in reload['checks'])
        prior=CAPTURE_ROOT/'shipping/720'
        state=read(prior/'phase-110.json')['presentationMetrics']['currentState']
        for n in ('credits','contract_terms','loaded','secured','economy','spare'):
            assert m['currentState'][n]==state[n],n
        assert read(dest/'resume-input.json')['sha256']==sha(prior/'campaign-unreal.json')
        write(NORMAL/'cross-process.json',dict(passed=True,normalEntry=True,crossProcessFreight=True,sha256=identity,
            testOnly=False,phaseSHA256=sha(dest/'phase-110.json'),saveSHA256=sha(prior/'campaign-unreal.json'),
            resolution=[1280,720],pid=None,osInput=False,nativeWindows=0,personalSaveAccessed=False,output=str(dest)))
        write(NORMAL/'visual-review.json',dict(passed=True,sha256=identity,images=photos,
              views=['closed inventory','ready to issue','issued with empty saddle'],reusedContentVersion=745))
    else:
        write(NORMAL/'native.json',dict(passed=True,sourceHashes=scope['sourceHashes'],nativeAssets=native,
              nativeReopen=sha(OUT/'reopen.json'),lods=read(OUT/'reopen.json'),cooked=files))
        write(NORMAL/'visual-review.json',dict(passed=True,sha256=identity,images=photos,
            model=read(OUT/'geometry.json')['sourceSha256'],views=['stock at rest','drawn with native core','drawn empty with drain visible']))
    route={'workflow-tests':('workflow','passed'),'audit-negative':('audit-negative','rejectedStaleBinaryAndFailedCheck'),
           'focused-native':('native','passed'),'normal-entry':('client720','normalEntry'),
           'affected-client-720':('client720','passed'),'affected-client-1080':('client1080','passed'),
           'flight-handoff':('client720','flightHandoff'),'transaction-recovery':('client720','transactionRecovery'),
           'cross-process-freight':('cross-process','crossProcessFreight')}
    checks={}
    for name in scope['requiredChecks']:
        if name=='full-native' and DISPLAY:
            receipt,claim=OUT/'native-746/result.json','passed'
        else:
            file,claim=route[name]
            receipt=NORMAL/(file+'.json')
        checks[name]=dict(receipt=str(receipt),sha256=sha(receipt),assertions=['/'+claim])
    write(NORMAL/'acceptance.json',dict(checks=checks,planSHA256=sha(NORMAL/'acceptance-plan.json'),
                                       visualReview=str(NORMAL/'visual-review.json')))
    write(NORMAL/'acceptance-verified.json',acceptance.verify(NORMAL,VERSION))


def install():
    # All editor assets are additive. Never replace an existing, different package.
    assets={} if DISPLAY else read(OUT/'native-assets.json')
    acceptance.verify(NORMAL,VERSION)
    prior=read(BASE.parent/'desktop-installation.json')
    assert all(sha(Path(row['path']))==row['sha256'] for row in prior['links'])
    for rel,digest in assets.items():
        dest=LAB/rel
        assert dest.resolve().is_relative_to((LAB/'Content/Wayfarer/PumpCore737'/KEY).resolve())
        assert sha(OUT/'native'/rel)==digest and (not dest.exists() or sha(dest)==digest),rel
    for rel,digest in assets.items():
        dest=LAB/rel
        if not dest.exists():
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as target,(OUT/'native'/rel).open('rb') as source:
                shutil.copyfileobj(source,target)
        assert sha(dest)==digest
    if not (NORMAL/'installed.json').exists():
        subprocess.run([sys.executable,'-B',str(T/'Workflow/planned_release.py'),'install','--version',str(VERSION),
            '--evidence',str(NORMAL),'--previous-receipt',str(BASE/'installed.json')],check=True,
            creationflags=subprocess.CREATE_NO_WINDOW)
    done=read(NORMAL/'installed.json')
    assert done['installed'] and done['version']==VERSION and not done['personalSaveAccessed']
    for key,ref in [('target',NORMAL),('rollback',BASE)]:
        assert all(sha(Path(done[key])/name)==digest for name,digest in read(ref/'static.json')['hashes'].items())
    exe=Path(done['target'])/game.exe
    assert exe==Path(prior['executable']) and sha(exe)==read(NORMAL/'plan.json')['normalExecutableSHA']
    assert all(sha(Path(row['path']))==row['sha256'] for row in prior['links'])
    write(OUT/'desktop-installation.json',dict(version=VERSION,task=f'MAIN{VERSION}',links=prior['links'],
          executable=str(exe),executableSha256=sha(exe),desktopChanged=True,personalSaveAccessed=False,
          shortcutRewritten=False,programReceipt=str(NORMAL/'installed.json'),rollback=done['rollback']))
    subprocess.run([sys.executable,'-B',str(T/'Workflow/versions.py')],check=True,creationflags=subprocess.CREATE_NO_WINDOW)


if __name__=='__main__':
    observe_stop_request()
    for action in sys.argv[1:]:
        {'verify':verify,'install':install}[action]()
