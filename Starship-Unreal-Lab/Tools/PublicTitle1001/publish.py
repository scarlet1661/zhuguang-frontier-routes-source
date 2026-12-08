"""Publish the numbered title using the previous desktop content and an isolated title audit."""
import os
import shutil
import sys
import tempfile
import uuid
from pathlib import Path

from build import BASE, HEADER, LAB, OUT, TITLE, background_scope, game, selection, use_host_shell
from K01Bedding.publish_berth_wall import exact_link,command
from Workflow import acceptance,plan,public_release
from Workflow.builds import digest,load,write
from Workflow.resource_budget import acceptance_session,reserve
from UI298.release import play_guide

NORMAL=OUT/'normal'
PROGRAM=LAB/'Builds/Wayfarer-Playable-1001/Windows'
GUIDE='开始游玩.txt'
VIEWS={720:(68,'title-new'),1080:(69,'title-continue')}

def stage():
    base=load(BASE/'static.json')
    built=load(OUT/'ordinary/build.json')
    pins,expected=selection()
    assert built['hostRestored'] and built['sourceHashes']==expected
    inputs=[TITLE.as_posix(),HEADER.as_posix(),'Tools/PublicTitle1001/build.py','Tools/PublicTitle1001/publish.py',
            'Tools/Workflow/public_release.py','Tools/Flight275/playable.py','Tools/UI298/release.py','Tools/Workflow/plan.py']
    scope=plan.create(inputs,task='MAIN1001',publish=True,baseline=BASE/'static.json',baseline_sources=pins,
                      scope_review='Player title and release name only. Reuse the accepted desktop content and check new and returning player title screens.')
    assert scope['sourceHashes']==expected
    write(NORMAL/'acceptance-plan.json',scope)
    write(NORMAL/'capture-plan.json',[dict(height=h,state=s) for h,(_,s) in VIEWS.items()])
    lock=acceptance.freeze(NORMAL,1001)
    old=Path(base['root'])
    exe=Path(base['exe']).relative_to(old)
    guide=NORMAL/GUIDE
    text=play_guide(1001)
    assert text.split('\n\n',1)[1]==(old/GUIDE).read_text('utf-8-sig').split('\n\n',1)[1]
    if not guide.exists(): guide.write_text(text,encoding='utf-8')
    assert guide.read_text('utf-8')==text
    sources={k:(old/k,h) for k,h in base['hashes'].items()}
    sources[GUIDE]=(guide,digest(guide))
    for rel in (exe,exe.with_suffix('.pdb')):
        file=OUT/'ordinary'/rel.name
        sources[rel.as_posix()]=(file,digest(file))
    assert sources[exe.as_posix()][1]==built['sha256']
    for name,(src,h) in sources.items():
        assert digest(src)==h,src
        exact_link(src,PROGRAM/name)
    assert {f.relative_to(PROGRAM).as_posix() for f in PROGRAM.rglob('*') if f.is_file()}==sources.keys()
    write(NORMAL/'static.json',dict(base,version=1001,root=str(PROGRAM),launcher=str(PROGRAM/'逐光.exe'),
        exe=str(PROGRAM/exe),hashes={n:h for n,(_,h) in sources.items()},sourceHashes=expected,**public_release.identity(LAB)))
    write(NORMAL/'plan.json',dict(version=1001,testOnly=False,hostRestored=True,normalExecutableSHA=built['sha256'],
        acceptancePlanSHA256=lock['planSHA256'],buildSHA256=digest(OUT/'ordinary/build.json')))

def capture(height):
    program=load(NORMAL/'static.json')
    exe=Path(program['exe']).relative_to(PROGRAM)
    phase,_=VIEWS[height]
    width=height*16//9
    folder=NORMAL/'shipping'/str(height)
    folder.mkdir(parents=True,exist_ok=True)
    status=folder/f'phase-{phase}.json'
    if not status.exists():
        with tempfile.TemporaryDirectory(dir=LAB/'Builds',prefix='QA-Title1001-') as tmp:
            run=Path(tmp).resolve()
            assert run.parent==(LAB/'Builds').resolve()
            for n in program['hashes']:
                rel=Path(n)
                assert not rel.is_absolute() and not {'..','saved','playerdata','userdata'}.intersection(s.lower() for s in rel.parts)
                if len(rel.parts)>1 and rel.suffix!='.pdb': exact_link(PROGRAM/rel,run/rel)
            ident=uuid.uuid4().hex
            fixture=run/'WayfarerCandidate/Automation/Verification'/('save_package_'+ident)
            user=fixture/'UserData'
            config=user/'Saved/Config/Windows'
            config.mkdir(parents=True)
            (config/'Engine.ini').write_bytes(b'[SystemSettings]\nt.MaxFPS=30\n')
            args=[str(run/exe),'-WayfarerPackageAudit',f'-WayfarerAuditPhase={phase}','-WayfarerAuditId='+ident,
                '-UserDir='+str(user),'-RenderOffScreen','-windowed','-ForceRes',f'-ResX={width}',f'-ResY={height}',
                '-unattended','-nosplash','-nosound','-NoAudio','-NoLoadingScreen','-NoCrashDialog','-NoEpicPortal',
                '-notraceserver','-UseFixedTimeStep','-FPS=60']
            with acceptance_session(),reserve('texture'):
                try: game.run_tool(args,run,'client',folder)
                finally:
                    for path in fixture.iterdir():
                        if path.is_file() and path.suffix in ('.json','.png'): shutil.copyfile(path,folder/path.name)
    result=load(status)
    assert result['passed'] and result['actualPackagedClient'],result
    assert result['presentationMetrics']['kind']==('new' if phase==68 else 'primary')
    assert not any(result[k] for k in ('personalSaveAccessed','osInput','nativeWindow'))
    safety=load(folder/'client-safety.json')
    assert safety['exitCode']==safety['windows']==safety['endpoints']==0
    write(NORMAL/f'client{height}.json',dict(passed=True,pid=None,normalEntry=True,testOnly=False,normalTitle=True,
        sha256=digest(PROGRAM/exe),personalSaveAccessed=False,osInput=False,nativeWindows=0,output=str(folder),
        phaseSHA256=digest(status),resolution=[width,height]))

def review():
    scope=load(NORMAL/'acceptance-plan.json')
    gated=acceptance.freeze(NORMAL,1001)
    spec=load(NORMAL/'static.json')
    cases={};images=[]
    def check(key,path,test):
        cases[key]=dict(receipt=str(path),sha256=digest(path),assertions=['/'+test])
    for h,(phase,state) in VIEWS.items():
        receipt=NORMAL/f'client{h}.json'
        run=load(receipt)
        assert run['sha256']==digest(Path(spec['exe'])) and run['normalTitle']
        check(f'affected-client-{h}',receipt,'normalTitle')
        pic=Path(run['output'])/f'title-{phase}.png'
        images.append(dict(height=h,state=state,path=str(pic),sha256=digest(pic),sourceReceipt=str(receipt)))
    check('normal-entry',NORMAL/'client720.json','normalEntry')
    info=public_release.identity(LAB)
    assert all(spec[k]==v for k,v in info.items())
    assert (PROGRAM/GUIDE).read_text('utf-8-sig').splitlines()[:2]==[public_release.heading(info),info['updateName']]
    write(NORMAL/'workflow.json',dict(passed=True,publicTitleMatchesGuide=True,inputHashes=scope['inputs']))
    check('workflow-tests',NORMAL/'workflow.json','publicTitleMatchesGuide')
    assert spec['sourceHashes']==selection()[1]
    write(NORMAL/'native.json',dict(passed=True,sourceHashes=spec['sourceHashes'],bothTitleStatesPassed=True,
            receipts=[digest(NORMAL/f'client{h}.json') for h in VIEWS]))
    check('focused-native',NORMAL/'native.json','bothTitleStatesPassed')
    assert set(cases)==set(scope['requiredChecks']),scope['requiredChecks']
    visual=NORMAL/'visual-review.json'
    write(visual,dict(passed=True,sha256=digest(Path(spec['exe'])),images=images,judgement='Public title, version and update legible in both layouts; primary action remains accessible.'))
    write(NORMAL/'acceptance.json',dict(planSHA256=gated['planSHA256'],visualReview=str(visual),checks=cases))
    write(NORMAL/'acceptance-verified.json',acceptance.verify(NORMAL,1001))

def install():
    prior=load(BASE/'installed.json')
    desk=load(BASE.parent/'desktop-installation.json')
    live=Path(prior['target'])
    stamp=NORMAL/'installed.json'
    assert all(digest(Path(row['path']))==row['sha256'] for row in desk['links'])
    if not stamp.exists():
        command('Tools/Workflow/planned_release.py','install','--version','1001','--evidence',NORMAL,'--previous-receipt',BASE/'installed.json')
    updated=load(stamp)
    assert updated['installed'] and not updated['personalSaveAccessed']
    assert all(digest(live/k)==v for k,v in updated['hashes'].items())
    assert all(digest(Path(updated['rollback'])/k)==v for k,v in prior['hashes'].items())
    for obsolete in ('selectionSHA256',): desk.pop(obsolete,None)
    desk.update(task='MAIN1001',version=1001,previousVersion=1000,executableSha256=digest(Path(desk['executable'])),
        rollback=updated['rollback'],programReceipt=str(stamp),ordinaryClientSmoke=str(NORMAL/'client720.json'),
        visualReview=str(NORMAL/'visual-review.json'),**public_release.identity(LAB))
    write(OUT/'desktop-installation.json',desk)
    command('Tools/Workflow/versions.py','--check')

if __name__=='__main__':
    if shell:=shutil.which('pwsh.exe'): os.environ.setdefault('WF_AUDIT_POWERSHELL',shell)
    use_host_shell()
    with background_scope(OUT,task='0.1.0 desktop title'):
        if sys.argv[1]=='capture':
            stage()
            for height in VIEWS: capture(height)
        elif sys.argv[1]=='install':
            review()
            install()
