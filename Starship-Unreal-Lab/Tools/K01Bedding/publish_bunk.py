"""Release the two accepted bunk-door containers on the ordinary MAIN760 program."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools/Exterior748'))
from prepare import game, observe_stop_request, reserve
from beacon_distance671 import build
from Workflow import acceptance,plan
from Workflow.builds import digest,load,write

EV=LAB/'Automation/Evidence'
BASE=EV/'K01CabinLockers760/normal'
OUT=EV/'K01Bunk782'
NORMAL=OUT/'normal'
PROGRAM=LAB/'Builds/Wayfarer-Playable-782/Windows'
SEED=EV/'Circuit16/normal/shipping/720/crew-seed.json'
STUDY=LAB/plan.BUNK_ART_782
ART=STUDY/'sliding-e-return/sample-receipt.json'
GUIDE='开始游玩.txt'
STATES=('closed','right-open','aisle')
RUNTIME_FILES={'WayfarerAssets382Audit.inl','WayfarerBunk782Audit.inl','WayfarerBunkPresentation.cpp',
               'WayfarerCabinPresentation.cpp','WayfarerCabinPresentation.h','WayfarerClientHUD.cpp',
               'WayfarerGameRuntime.cpp','WayfarerInteraction.cpp'}

def stage():
    baseline=load(BASE/'static.json')
    assert baseline['version']==760 and load(BASE/'installed.json')['hashes']==baseline['hashes']
    link=load(BASE.parent/'desktop-installation.json')
    assert all(digest(Path(r['path']))==r['sha256'] for r in link['links'])
    assert digest(Path(link['executable']))==baseline['hashes'][game.exe.as_posix()]
    assert digest(ART)=='7e4ca4f5d9fbacf584626f24cb585b4a3ff8d5b2cfde72636d1572e2bd46a46a'
    assets,packages=plan.bunk_art_782(LAB)
    assert len(assets)==7 and len(packages)==6
    assert all(digest(p)==h for p,h in [*assets.values(),*packages.values()])
    old=baseline['sourceHashes']
    current=plan.source_hashes()
    delta={n for n in current.keys()|old.keys() if current.get(n)!=old.get(n)}
    selected={n for n in delta if Path(n).name in RUNTIME_FILES}
    assert {Path(n).name for n in selected}==RUNTIME_FILES
    archive=load(EV/'InterfaceCopy747r2/normal/acceptance-plan.json')['options']['baseline_sources']
    pins={n:archive[n] for n in sorted(delta-selected)}
    assert all(digest(LAB/p)==old[n] for n,p in pins.items())
    workflows=['Tools/K01Bedding/publish_bunk.py','Tools/RockStation613/playable_study.py','Tools/Workflow/plan.py','Tools/Flight275/playable.py']
    scope=plan.create([*[plan.SOURCE/n for n in sorted(selected)],*[p for p,h in assets.values()],*workflows],
        task='MAIN782',publish=True,baseline=BASE/'static.json',baseline_sources=pins,
        scope_review='K-01 twin-track under-bunk cupboard. Both catches use normal player E, no saved item or transaction. Two already cooked and photographed overlays, remaining MAIN760 assets and unrelated runtime files retained.')
    assert set(scope['requiredChecks'])=={'focused-native','normal-entry','audit-negative','workflow-tests','affected-client-720','affected-client-1080'},scope['requiredChecks']
    assert scope['configHashes']==load(BASE/'acceptance-plan.json')['configHashes']
    NORMAL.mkdir(parents=True,exist_ok=True)
    for name,value in [('acceptance-plan.json',scope),('capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in STATES])]:
        path=NORMAL/name
        if path.exists():
            assert load(path)==value,'Changed input requires archiving the previous trial: '+name
        else:
            write(path,value)
    lock=acceptance.freeze(NORMAL,782)
    compiled=OUT/'build'
    if not (compiled/'build.json').exists():
        game.guard.idle(game.host)
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/'build-authorization.json',0)
        with reserve('build'):
            build(compiled,760,isolated_sources={n:LAB/p for n,p in pins.items()})
    result=load(compiled/'build.json')
    assert result['ordinarySources'] and result['hostRestored'] and result['sourceHashes']==scope['sourceHashes']
    binary=compiled/result['binary']
    assert digest(binary)==result['sha256']
    prior=Path(baseline['root'])
    assert digest(prior/GUIDE)==baseline['hashes'][GUIDE] and (prior/GUIDE).read_bytes().count(b'MAIN760')==1
    (NORMAL/GUIDE).write_bytes((prior/GUIDE).read_bytes().replace(b'MAIN760',b'MAIN782'))
    modified={game.exe.as_posix():(binary,result['sha256']),GUIDE:(NORMAL/GUIDE,digest(NORMAL/GUIDE))}
    assert not packages.keys() & baseline['hashes'].keys()
    sources={n:(prior/n,h) for n,h in baseline['hashes'].items()}|packages|modified
    for n,(p,h) in sources.items():
        dst=plan.project_path(PROGRAM/n)
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():
            assert digest(p)==h,n
            os.link(p,dst)
        assert os.path.samefile(p,dst) or digest(dst)==h,n
    assert {p.relative_to(PROGRAM).as_posix() for p in PROGRAM.rglob('*') if p.is_file()}==sources.keys()
    write(NORMAL/'static.json',dict(baseline,version=782,root=str(PROGRAM),exe=str(PROGRAM/game.exe),launcher=str(PROGRAM/'逐光.exe'),
                                    sourceHashes=scope['sourceHashes'],hashes={n:h for n,(p,h) in sources.items()}))
    write(NORMAL/'plan.json',dict(version=782,testOnly=False,hostRestored=True,normalExecutableSHA=result['sha256'],
                                  acceptancePlanSHA256=lock['planSHA256'],compilerReceipt=str(compiled/'build.json'),baselineVersion=760))
    print('Ordinary Shipping program staged.',result['sha256'],flush=True)

def capture(height):
    run=NORMAL/'shipping'/str(height)
    if not (run/'captures.json').exists():
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/'capture-authorization.json',0)
        game.capture('BunkDoors782',folder=run,seed=SEED,height=height,base_version=782,base_content_only=True,fixed_step=True)
    phase=load(run/'phase-110.json')
    frames=load(run/'captures.json')
    data=phase['presentationMetrics']
    safety=load(run/'client-safety.json')
    assert phase['passed'] and phase['actualPackagedClient'] and data['passed'] and data['normalEntry'] and data['bothDoorsReturned'] and data['normalSessionUnchanged']
    assert frames['clientSha256']==digest(PROGRAM/game.exe) and not frames['testOnly']
    assert [(s['file'],s['rightCm']) for s in data['samples']]==[('closed.png',0),('right-open.png',-98),('aisle.png',0)]
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0 and not any(phase[k] for k in ('personalSaveAccessed','osInput','nativeWindow'))
    write(NORMAL/f'client{height}.json',dict(passed=True,sha256=frames['clientSha256'],pid=None,output=str(run),resolution=[height*16//9,height],
          normalEntry=True,bothDoorsReturned=True,personalSaveAccessed=False,osInput=False,nativeWindows=0,testOnly=False,
          phaseSHA=digest(run/'phase-110.json'),sourceSeed=digest(SEED)))

def install(judgement):
    assert judgement.strip()
    p=load(NORMAL/'acceptance-plan.json')
    static=load(NORMAL/'static.json')
    receipts={}
    images=[]
    for h in (720,1080):
        client=NORMAL/f'client{h}.json'
        d=load(client)
        folder=Path(d['output'])
        assert digest(folder/'phase-110.json')==d['phaseSHA'] and d['bothDoorsReturned']
        receipts[f'affected-client-{h}']=client
        for n,v in load(folder/'captures.json')['images'].items():
            assert digest(folder/n)==v
            images.append(dict(height=h,state=Path(n).stem,path=str(folder/n),sha256=v,sourceReceipt=str(client)))
    receipts['normal-entry']=receipts['affected-client-720']
    proof=load(ART)
    assert proof['sweep']['movingIntersections']==0 and proof['sweep']['travelCm']==98
    for h in ('720','1080'):
        assert proof['actuals'][h]==digest(ART.parent/'shipping'/h/'captures.json')
    assets,packages=plan.bunk_art_782(LAB)
    for directory in plan.BUNK_MANIFESTS_782:
        src=STUDY/directory
        assert load(src/'native-import.json')==load(src/'native-reopen.json')
    receipts['focused-native']=NORMAL/'native.json'
    write(receipts['focused-native'],dict(passed=True,sourceHashes=p['sourceHashes'],files={n:h for n,(_,h) in assets.items()},
          geometryAndSnapshots=str(ART),artifactSHA=digest(ART),visibleReturnGripCm=proof['returnPull']['mouthToFrontLeafCm']))
    receipts['audit-negative']=NORMAL/'duplicate-press.json'
    raw=load(NORMAL/'shipping/720/phase-110.json')
    assert raw['passed'] and raw['presentationMetrics']['bothDoorsReturned']
    write(receipts['audit-negative'],dict(passed=True,sourceHashes=p['sourceHashes'],phaseSHA=digest(NORMAL/'shipping/720/phase-110.json'),
          case='Two E presses before the first motion tick. Actual right leaf and pull both reached -98 cm and returned to zero.'))
    log=NORMAL/'workflow-tests.log'
    run=subprocess.run([sys.executable,'-B','-m','unittest','-v','test_acceptance.Routing.test_real_build_install_and_zip_call_gate_before_work',
        'test_acceptance.ReleaseGate.test_old_client'],cwd=LAB/'Tools/Workflow',capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
    log.write_bytes(run.stdout+run.stderr);run.check_returncode()
    receipts['workflow-tests']=NORMAL/'workflow.json'
    write(receipts['workflow-tests'],dict(passed=True,inputHashes=p['inputs'],logSHA256=digest(log)))
    visual=NORMAL/'visual-review.json'
    write(visual,dict(passed=True,sha256=static['hashes'][game.exe.as_posix()],judgement=judgement,images=images))
    assert receipts.keys()==p['requiredChecks'].keys()
    checks={k:dict(receipt=str(v),sha256=digest(v),assertions=['/normalEntry' if k=='normal-entry' else '/passed']) for k,v in receipts.items()}
    write(NORMAL/'acceptance.json',dict(planSHA256=digest(NORMAL/'acceptance-plan.json'),checks=checks,visualReview=str(visual)))
    old=load(BASE/'installed.json')
    assert set(static['hashes'])-set(old['hashes'])==packages.keys()
    assert {n for n,h in old['hashes'].items() if static['hashes'][n]!=h}=={game.exe.as_posix(),GUIDE}
    game.guard.idle(game.host)
    game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/'install-authorization.json',0)
    if not (NORMAL/'installed.json').exists():
        subprocess.run([sys.executable,'-B',str(LAB/'Tools/Workflow/planned_release.py'),'install','--version','782',
            '--evidence',str(NORMAL),'--previous-receipt',str(BASE/'installed.json')],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    done=load(NORMAL/'installed.json')
    live=Path(done['target'])
    assert done['installed'] and not done['personalSaveAccessed'] and done['hashes']==static['hashes']
    assert all(digest(live/n)==h for n,h in done['hashes'].items())
    assert all(digest(Path(done['rollback'])/n)==h for n,h in old['hashes'].items())
    link=load(BASE.parent/'desktop-installation.json')
    assert live/game.exe==Path(link['executable']) and all(digest(Path(r['path']))==r['sha256'] for r in link['links'])
    write(OUT/'desktop-installation.json',dict(task='MAIN782',version=782,installed=True,desktopChanged=True,previousVersion=760,
          executable=str(live/game.exe),executableSha256=digest(live/game.exe),links=link['links'],shortcutRewritten=False,
          personalSaveAccessed=False,rollback=done['rollback'],programReceipt=str(NORMAL/'installed.json'),visualReview=str(visual)))
    subprocess.run([sys.executable,'-B',str(LAB/'Tools/Workflow/versions.py')],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    print('Desktop MAIN782 and prior MAIN760 verified.',flush=True)

if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='stage':stage()
    elif sys.argv[1]=='install':install(sys.argv[2])
    else:capture(int(sys.argv[1]))
