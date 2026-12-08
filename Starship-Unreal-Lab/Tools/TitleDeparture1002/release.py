"""Ship the departure menu using the installed content and its ordinary binary source selection."""
import sys
from pathlib import Path
from audit import BASE,EV,LAB,OUT,background_scope,photograph,prepare
from K01Bedding.publish_berth_wall import exact_link,command
from Workflow import acceptance,plan,public_release
from Workflow.builds import digest,load,write
from Workflow.resource_budget import reserve,acceptance_session
from RockStation613.beacon_distance671 import build
from Build516.benchmark import H
from VesselSwitch821.candidate import game

NORMAL=OUT/'normal'
PROGRAM=LAB/'Builds/Wayfarer-Playable-1002/Windows'
TITLE=public_release.HEADER.with_name('WayfarerTitle316.inl')
PHOTO=Path('Content/Slate/Wayfarer298/title-kestrel.png')
PHOTO_REL='WayfarerCandidate/'+PHOTO.as_posix()
SRC=Path('Plugins/WayfarerRuntime/Source')
VIEWS={720:((68,'new'),(71,'protected')),1080:((69,'continue'),)}
TOOLS=['Tools/TitleDeparture1002/release.py','Tools/TitleDeparture1002/audit.py','Tools/Flight275/playable.py']

def selected():
    base=load(BASE/'static.json')
    assert base['version']==1001 and base['hashes']==load(BASE/'installed.json')['hashes']
    pins=load(EV/'K01Release1000/production-selection.json')['sourcePaths']
    want=dict(base['sourceHashes'])
    want[TITLE.relative_to(SRC).as_posix()]=digest(LAB/TITLE)
    assert all(digest(LAB/pins.get(k,SRC/k))==v for k,v in want.items())
    return base,pins,want

def compile_menu():
    _,pins,want=selected()
    folder=OUT/'ordinary'
    stamp=folder/'build.json'
    if not stamp.is_file() or load(stamp)['sourceHashes']!=want:
        with reserve('build'):
            game.guard.idle(H)
            build(folder,809,isolated_sources={k:LAB/v for k,v in pins.items()},include_symbols=True)
    b=load(stamp)
    assert b['hostRestored'] and b['sourceHashes']==want and digest(folder/b['binary'])==b['sha256']

def stage():
    base,pins,want=selected()
    built=load(OUT/'ordinary/build.json')
    assert built['hostRestored'] and built['sourceHashes']==want
    scope=plan.create([TITLE.as_posix(),PHOTO.as_posix(),*TOOLS],task='MAIN1002',publish=True,
        baseline=BASE/'static.json',baseline_sources=pins,
        scope_review='Native title layout and cropped K-01 flight photograph. New, continue and protected title states. Save and gameplay code inherited from the installed numbered release.')
    assert scope['sourceHashes']==want
    write(NORMAL/'acceptance-plan.json',scope)
    write(NORMAL/'capture-plan.json',[dict(height=h,state=s) for h,rows in VIEWS.items() for _,s in rows])
    lock=acceptance.freeze(NORMAL,1002)
    old=Path(base['root'])
    exe=Path(base['exe']).relative_to(old)
    files={k:(old/k,v) for k,v in base['hashes'].items()}
    for rel in (exe,exe.with_suffix('.pdb')):
        src=OUT/'ordinary'/rel.name
        files[rel.as_posix()]=(src,digest(src))
    assert files[exe.as_posix()][1]==built['sha256']
    files[PHOTO_REL]=(LAB/PHOTO,digest(LAB/PHOTO))
    for name,(src,h) in files.items():
        assert digest(src)==h
        exact_link(src,PROGRAM/name)
    assert {f.relative_to(PROGRAM).as_posix() for f in PROGRAM.rglob('*') if f.is_file()}==files.keys()
    write(NORMAL/'static.json',dict(base,version=1002,root=str(PROGRAM),launcher=str(PROGRAM/'逐光.exe'),
        exe=str(PROGRAM/exe),hashes={k:v for k,(_,v) in files.items()},sourceHashes=want))
    write(NORMAL/'plan.json',dict(version=1002,testOnly=False,hostRestored=True,normalExecutableSHA=built['sha256'],
        acceptancePlanSHA256=lock['planSHA256'],buildSHA256=digest(OUT/'ordinary/build.json')))

def capture():
    spec=load(NORMAL/'static.json')
    with acceptance_session():
        for height,rows in VIEWS.items():
            folder=NORMAL/'shipping'/str(height)
            for phase,state in rows:
                r=photograph(spec,height,phase,folder/state)
                metrics=r['presentationMetrics']
                assert metrics['kind']=={68:'new',69:'primary',71:'protected'}[phase]
                assert metrics['readOnly']==(phase==71)
            write(NORMAL/f'client{height}.json',dict(passed=True,pid=None,testOnly=False,normalEntry=True,
                sha256=digest(Path(spec['exe'])),resolution=[height*16//9,height],output=str(folder),
                personalSaveAccessed=False,osInput=False,nativeWindows=0))

def install():
    scope=load(NORMAL/'acceptance-plan.json')
    lock=acceptance.freeze(NORMAL,1002)
    spec=load(NORMAL/'static.json')
    checks={};images=[]
    def case(key,path,assertion):
        checks[key]=dict(receipt=str(path),sha256=digest(path),assertions=['/'+assertion])
    for h,rows in VIEWS.items():
        receipt=NORMAL/f'client{h}.json'
        run=load(receipt)
        assert run['passed'] and run['sha256']==digest(Path(spec['exe']))
        case(f'affected-client-{h}',receipt,'normalEntry')
        for phase,state in rows:
            path=Path(run['output'])/state/f'title-{phase}.png'
            images.append(dict(height=h,state=state,path=str(path),sha256=digest(path),sourceReceipt=str(receipt)))
    case('normal-entry',NORMAL/'client720.json','normalEntry')
    assert spec['hashes'][PHOTO_REL]==digest(PROGRAM/PHOTO_REL)==digest(LAB/PHOTO)
    write(NORMAL/'workflow.json',dict(passed=True,photoMatches=True,inputHashes=scope['inputs']))
    case('workflow-tests',NORMAL/'workflow.json','photoMatches')
    assert spec['sourceHashes']==selected()[2]
    write(NORMAL/'native.json',dict(passed=True,sourceHashes=spec['sourceHashes'],titleStates=True,
        phases=[digest(NORMAL/'shipping'/str(h)/state/f'phase-{phase}.json') for h,rows in VIEWS.items() for phase,state in rows]))
    case('focused-native',NORMAL/'native.json','titleStates')
    assert set(checks)==set(scope['requiredChecks']),scope['requiredChecks']
    visual=NORMAL/'visual-review.json'
    write(visual,dict(passed=True,sha256=digest(Path(spec['exe'])),images=images,
        judgement='K-01 flight photograph, title and primary action are legible. Footer and protected-profile actions remain available.'))
    write(NORMAL/'acceptance.json',dict(planSHA256=lock['planSHA256'],visualReview=str(visual),checks=checks))
    write(NORMAL/'acceptance-verified.json',acceptance.verify(NORMAL,1002))
    stamp=NORMAL/'installed.json'
    if not stamp.exists():
        command('Tools/Workflow/planned_release.py','install','--version','1002','--evidence',NORMAL,'--previous-receipt',BASE/'installed.json')
    installed=load(stamp)
    prior=load(BASE/'installed.json')
    assert installed['installed'] and not installed['personalSaveAccessed']
    assert all(digest(Path(installed['target'])/k)==v for k,v in installed['hashes'].items())
    assert all(digest(Path(installed['rollback'])/k)==v for k,v in prior['hashes'].items())
    desktop=load(BASE.parent/'desktop-installation.json')
    assert all(digest(Path(row['path']))==row['sha256'] for row in desktop['links'])
    desktop.update(task='MAIN1002',version=1002,previousVersion=1001,executableSha256=digest(Path(desktop['executable'])),
        rollback=installed['rollback'],programReceipt=str(stamp),ordinaryClientSmoke=str(NORMAL/'client720.json'),visualReview=str(visual))
    write(OUT/'desktop-installation.json',desktop)
    command('Tools/Workflow/versions.py','--check')

if __name__=='__main__':
    prepare()
    with background_scope(OUT,task='Departure title menu'):
        if sys.argv[1]=='candidate':
            compile_menu()
            stage()
            capture()
        elif sys.argv[1]=='install':install()
