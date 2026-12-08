"""Stage, exercise and promote the cumulative reviewed desktop program without a player profile."""
import os
import shutil
import sys
import tempfile
import uuid
from pathlib import Path

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from Workflow import acceptance,exterior1000 as art,plan
from Workflow.builds import digest,load,write
from Workflow.resource_budget import acceptance_session,reserve
from VesselSwitch821.candidate import game,background_scope,use_host_shell
from publish_berth_wall import exact_link,command

OUT=LAB/art.OUT
BASE=LAB/art.BASE
NORMAL=OUT/'normal'
PROGRAM=LAB/'Builds/Wayfarer-Playable-1000/Windows'
BINARY=OUT/'ordinary-combined'
GUIDE='开始游玩.txt'
FRAMING=LAB/art.EV/'Framing569/terminal-r1/shipping/720/crew-seed.json'
FLEET=LAB/art.EV/'Vessel464/terminal-r3/shipping/720/crew-seed.json'
VIEWS={720:('approach-before','approach-after','berth-before','berth-after'),
       1080:('c03-fleet','c03-exterior','c03-cockpit','c03-cabinet','c03-deck')}
TOOLS=['Tools/K01Release1000/publish.py','Tools/Workflow/exterior1000.py','Tools/Workflow/plan.py',
       'Tools/Workflow/acceptance.py','Tools/Flight275/playable.py','Tools/RockStation613/beacon_distance671.py']

def stage():
    base=load(BASE/'static.json')
    assert base['passed'] and base['version']==826 and base['hashes']==load(BASE/'installed.json')['hashes']
    compiled=load(BINARY/'build.json')
    selected=load(LAB/art.SELECTION)
    assert compiled['hostRestored'] and compiled['sourceHashes']==selected['sourceHashes']
    inputs=[path for key,path in selected['sourcePaths'].items() if base['sourceHashes'].get(key)!=selected['sourceHashes'][key]]
    scope=plan.create([art.SELECTION,*sorted(inputs),*TOOLS],task='MAIN1000',publish=True,baseline=BASE/'static.json',
          surfaces=2,scope_review='Cumulative inspected K-01 exterior, moving gear, cargo and maneuvering effects, reviewed assembly reuse and stable switch PSOs. Check the ordinary K-01 journey and C-03 fleet/cargo session on isolated profiles.')
    assert scope['configHashes']==load(BASE/'acceptance-plan.json')['configHashes']
    write(NORMAL/'acceptance-plan.json',scope)
    write(NORMAL/'capture-plan.json',[dict(height=h,state=s) for h,states in VIEWS.items() for s in states])
    lock=acceptance.freeze(NORMAL,1000)
    old=Path(base['root'])
    exe=Path(base['exe']).relative_to(old)
    guide=(old/GUIDE).read_bytes()
    assert guide.count(b'MAIN826')==1 and digest(old/GUIDE)==base['hashes'][GUIDE]
    path=NORMAL/GUIDE
    if not path.exists():
        path.write_bytes(guide.replace(b'MAIN826',b'MAIN1000'))
    assert path.read_bytes()==guide.replace(b'MAIN826',b'MAIN1000')
    files={n:(old/n,h) for n,h in base['hashes'].items()}
    files.update(art.release_files(LAB))
    files[GUIDE]=(path,digest(path))
    assert digest(BINARY/exe.name)==compiled['sha256']
    for rel in (exe,exe.with_suffix('.pdb')):
        files[rel.as_posix()]=(BINARY/rel.name,digest(BINARY/rel.name))
    for name,(src,h) in files.items():
        assert digest(src)==h,src
        exact_link(src,PROGRAM/name)
    assert {p.relative_to(PROGRAM).as_posix() for p in PROGRAM.rglob('*') if p.is_file()}==files.keys()
    write(NORMAL/'static.json',dict(base,version=1000,root=str(PROGRAM),launcher=str(PROGRAM/'逐光.exe'),
          exe=str(PROGRAM/exe),hashes={n:h for n,(_,h) in files.items()},sourceHashes=compiled['sourceHashes']))
    write(NORMAL/'plan.json',dict(version=1000,testOnly=False,hostRestored=True,normalExecutableSHA=compiled['sha256'],
          acceptancePlanSHA256=lock['planSHA256'],selectionSHA256=digest(LAB/art.SELECTION),buildSHA256=digest(BINARY/'build.json')))

def capture(height):
    spec=load(NORMAL/'static.json')
    assert spec['version']==1000 and spec['testOnly'] is False
    exe=Path(spec['exe']).relative_to(PROGRAM)
    branch,phase,seed=('Framing569',108,FRAMING) if height==720 else ('Vessel464',125,FLEET)
    folder=NORMAL/'shipping'/str(height)
    folder.mkdir(parents=True,exist_ok=True)
    status=folder/f'phase-{phase}.json'
    width=1280 if height==720 else 1920
    if not status.exists():
        with tempfile.TemporaryDirectory(dir=LAB/'Builds',prefix='QA1000-') as tmp:
            run=Path(tmp).resolve()
            assert run.parent==(LAB/'Builds').resolve() and run!=PROGRAM
            for name,h in spec['hashes'].items():
                rel=Path(name)
                assert not rel.is_absolute() and not {'..','saved','playerdata','userdata'}.intersection(s.casefold() for s in rel.parts)
                if len(rel.parts)==1 or rel.suffix=='.pdb':
                    continue
                exact_link(PROGRAM/rel,run/rel)
            assert digest(run/exe)==spec['hashes'][exe.as_posix()] and digest(run/art.PSO)==art.PSO_SHA
            ident=uuid.uuid4().hex
            fixture=run/'WayfarerCandidate/Automation/Verification'/('save_package_'+ident)
            user=fixture/'UserData'
            config=user/'Saved/Config/Windows'
            config.mkdir(parents=True)
            (config/'Engine.ini').write_bytes(b'[SystemSettings]\nt.MaxFPS=30\n')
            shutil.copyfile(seed,fixture/'crew-seed.json')
            args=[str(run/exe),'-WayfarerPackageAudit','-Wayfarer'+branch,'-WayfarerAuditPhase='+str(phase),
                  '-WayfarerAuditId='+ident,'-UserDir='+str(user),'-RenderOffScreen','-windowed','-ForceRes',
                  '-ResX='+str(width),'-ResY='+str(height),'-unattended','-nosplash','-nosound','-NoAudio',
                  '-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal','-notraceserver','-UseFixedTimeStep','-FPS=60']
            try:
                with acceptance_session(),reserve('texture'):
                    game.run_tool(args,run,'client',folder)
            finally:
                for f in fixture.iterdir():
                    if f.is_file() and f.suffix in ('.json','.png'):
                        shutil.copyfile(f,folder/f.name)
    result=load(status)
    m=result['presentationMetrics']
    assert result['actualPackagedClient'] and result['passed'] and m['passed'] and m['normalEntry'],m
    assert not any(result[k] for k in ('personalSaveAccessed','osInput','nativeWindow'))
    safety=load(folder/'client-safety.json')
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0
    samples=m['samples']
    assert [s['file'] for s in samples]==[s+'.png' for s in VIEWS[height]]
    if height==720:
        assert m['arrived'] and m['inputChecks']['handoffExecuted'] and all(s['shipInFrame'] and s['cameraClear'] for s in samples)
    else:
        assert m['flightHandoff'] and m['transactionRecovery']
    write(NORMAL/f'client{height}.json',dict(passed=True,pid=None,normalEntry=True,testOnly=False,
          sha256=spec['hashes'][exe.as_posix()],normalFlight=m.get('arrived',False),flightHandoff=True,
          transactionRecovery=m.get('transactionRecovery',False),personalSaveAccessed=False,osInput=False,nativeWindows=0,
          output=str(folder),resolution=[width,height],phaseSHA=digest(status),seedSHA256=digest(seed)))

def review():
    scope=load(NORMAL/'acceptance-plan.json')
    lock=acceptance.freeze(NORMAL,1000)
    spec=load(NORMAL/'static.json')
    exe=digest(Path(spec['exe']))
    cases={}
    def check(name,path,*tests):
        cases[name]=dict(receipt=str(path),sha256=digest(path),assertions=['/'+v for v in tests])
    images=[]
    for h,states in VIEWS.items():
        path=NORMAL/f'client{h}.json'
        run=load(path)
        assert run['passed'] and run['sha256']==exe
        check(f'affected-client-{h}',path,'normalEntry')
        for s in states:
            img=Path(run['output'])/(s+'.png')
            images.append(dict(height=h,state=s,path=str(img),sha256=digest(img),sourceReceipt=str(path)))
    check('normal-entry',NORMAL/'client720.json','normalEntry')
    check('flight-handoff',NORMAL/'client720.json','normalFlight','flightHandoff')
    check('transaction-recovery',NORMAL/'client1080.json','transactionRecovery')
    # The negative case catches inadvertently accepting a package other than the photographed mount.
    try:
        art.release_files(LAB,expected='0'*64)
    except AssertionError:
        pass
    else:
        raise ValueError('Unreviewed bundle accepted')
    workflow=NORMAL/'workflow.json'
    write(workflow,dict(passed=True,rejectedOtherBundle=True,inputHashes=scope['inputs']))
    check('workflow-tests',workflow,'rejectedOtherBundle')
    after=LAB/art.EV/'K01PlainOuterFrame998/shipping/b0133de24184'
    for height,folder in ((1080,after),(720,after/'720')):
        proof=load(folder/'capture_summary.json')
        assert proof['height']==height and proof['mountFilesSha256']==art.BUNDLE and load(folder/'phase-110.json')['passed']
    additions=art.release_files(LAB)
    assert all(digest(PROGRAM/name)==h for name,(_,h) in additions.items())
    native=NORMAL/'native.json'
    write(native,dict(passed=True,sourceHashes=spec['sourceHashes'],mountedSelectionMatches=True,
          nativeFraming=digest(NORMAL/'shipping/720/phase-108.json'),nativeFleet=digest(NORMAL/'shipping/1080/phase-125.json')))
    check('focused-native',native,'mountedSelectionMatches')
    assert set(cases)==set(scope['requiredChecks']),scope['requiredChecks']
    visual=NORMAL/'visual-review.json'
    write(visual,dict(passed=True,sha256=exe,images=images,originalExteriorEvidence=str(after),
          judgement='Ordinary K-01 approach and berth plus the ordinary fleet/cargo sequence. The previously photographed final shoulder/frame selection is mounted verbatim.'))
    write(NORMAL/'acceptance.json',dict(planSHA256=lock['planSHA256'],visualReview=str(visual),checks=cases))
    write(NORMAL/'acceptance-verified.json',acceptance.verify(NORMAL,1000))

def install():
    assert not (LAB/'Automation/stop-shipping-acceptance').exists()
    prior=load(BASE/'installed.json')
    desktop=load(BASE.parent/'desktop-installation.json')
    spec=load(NORMAL/'static.json')
    assert all(digest(Path(r['path']))==r['sha256'] for r in desktop['links'])
    live=Path(prior['target'])
    stamp=NORMAL/'installed.json'
    current=load(stamp) if stamp.exists() else prior
    prefix='WayfarerCandidate/Content/Paks/'
    assert {p.name for p in (live/prefix).iterdir() if p.is_file()}=={Path(k).name for k in current['hashes'] if k.startswith(prefix)}
    if not stamp.exists():
        command('Tools/Workflow/planned_release.py','install','--version','1000','--evidence',NORMAL,'--previous-receipt',BASE/'installed.json')
    result=load(stamp)
    assert result['installed'] and result['hashes']==spec['hashes'] and result['personalSaveAccessed'] is False
    assert all(digest(Path(result['rollback'])/k)==v for k,v in prior['hashes'].items())
    assert all(digest(live/k)==v for k,v in result['hashes'].items() if prior['hashes'].get(k)!=v)
    assert all(digest(Path(r['path']))==r['sha256'] for r in desktop['links'])
    write(OUT/'desktop-installation.json',dict(desktop,task='MAIN1000',version=1000,previousVersion=826,
          executableSha256=digest(Path(spec['exe'])),rollback=result['rollback'],programReceipt=str(stamp),
          ordinaryClientSmoke=str(NORMAL/'client720.json'),visualReview=str(NORMAL/'visual-review.json'),
          selectionSHA256=digest(LAB/art.SELECTION)))
    command('Tools/Workflow/versions.py','--check')

if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'):
        os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    with background_scope(OUT,task='MAIN1000 ordinary desktop release'):
        {'stage':stage,'720':lambda:capture(720),'1080':lambda:capture(1080),'review':review,'install':install}[sys.argv[1]]()
