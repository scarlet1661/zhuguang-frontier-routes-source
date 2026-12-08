"""Publish Gemini 47's C-03 hull contacts with photographed K-01 doors and deck covers."""
import os
import sys
from pathlib import Path

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools/K01Bedding'))
from publish_berth_wall import command,exact_link
from Workflow import acceptance,k01_backlog821 as art,plan
from Workflow.builds import digest,load,safe,write

EV=LAB/'Automation/Evidence'
OUT=EV/'VesselSwitch821'
NORMAL=OUT/'normal'
BASE=EV/'K01GalleyDining820/normal'
PROGRAM=LAB/'Builds/Wayfarer-Playable-821/Windows'
GUIDE='开始游玩.txt'
STATES=('c03-fleet','c03-exterior','c03-cockpit','c03-cabinet','c03-deck')
TOOLS=['Tools/VesselSwitch821/'+n for n in ('publish.py','cabin_selection.py','candidate.py','verify.py','contact.inl')]
TOOLS+=['Tools/Workflow/'+n+'.py' for n in ('plan','acceptance','k01_backlog821')]
TOOLS+=['Tools/Flight275/playable.py','Tools/RockStation613/playable_study.py']


def stage():
    prior=load(BASE/'installed.json')
    base=load(BASE/'static.json')
    assert prior['installed'] and base['version']==prior['version']==820 and base['hashes']==prior['hashes']
    binary=load(OUT/'ordinary/build.json')
    assert binary['hostRestored'] and binary['sourceHashes']=={**base['sourceHashes'],art.OWNER:art.NEW}
    source_exe=OUT/'ordinary'/binary['binary']
    assert digest(source_exe)==binary['sha256']==art.EXE
    old=Path(base['root'])
    exe=Path(base['exe']).relative_to(old).as_posix()
    additions=art.release_files(LAB)
    assert not additions.keys() & base['hashes'].keys()
    NORMAL.mkdir(exist_ok=True,parents=True)
    guide=(old/GUIDE).read_bytes()
    assert guide.count(b'MAIN820')==1 and digest(old/GUIDE)==base['hashes'][GUIDE]
    guide_path=NORMAL/GUIDE
    expected=guide.replace(b'MAIN820',b'MAIN821')
    if not guide_path.exists():
        guide_path.write_bytes(expected)
    assert guide_path.read_bytes()==expected
    files={n:(old/n,h) for n,h in base['hashes'].items()}
    files.update(additions)
    files[GUIDE]=(guide_path,digest(guide_path))
    files[exe]=(source_exe,art.EXE)
    for n,(source,h) in files.items():
        assert digest(source)==h,source
        exact_link(source,safe(PROGRAM/n,LAB))
    assert {p.relative_to(PROGRAM).as_posix() for p in PROGRAM.rglob('*') if p.is_file()}==files.keys()
    write(NORMAL/'static.json',dict(base,version=821,root=str(PROGRAM),exe=str(PROGRAM/exe),
        launcher=str(PROGRAM/'逐光.exe'),hashes={n:h for n,(_,h) in files.items()},sourceHashes=binary['sourceHashes']))


def prepare():
    proof=load(OUT/'observer/physics.json')
    assert all(proof[k] is True for k in ('passed','closedDoorBlocked','openDoorClear','innerSkinHit','outerSkinHit'))
    # Promote only the reviewed ordinary implementation. Preserve the exact previous
    # source in evidence separately from the executable rollback installed by the desktop updater.
    owner=LAB/plan.SOURCE/art.OWNER
    candidate=OUT/'patch-input'/plan.SOURCE/art.OWNER
    assert digest(candidate)==art.NEW and digest(owner) in (art.OLD,art.NEW)
    archive=OUT/'previous-source'/art.OWNER
    if digest(owner)==art.OLD:
        archive.parent.mkdir(exist_ok=True,parents=True)
        if not archive.exists():
            archive.write_bytes(owner.read_bytes())
        assert digest(archive)==art.OLD
        tmp=owner.with_suffix('.tmp821')
        with tmp.open('xb') as f:
            f.write(candidate.read_bytes())
        os.replace(tmp,owner)
    assert digest(archive)==art.OLD and digest(owner)==art.NEW
    scope=plan.create([art.SELECTION,(plan.SOURCE/art.OWNER).as_posix(),*TOOLS],task='MAIN821',
        publish=True,baseline=BASE/'static.json',baseline_sources=load(BASE/'acceptance-plan.json')['options']['baseline_sources'],
        scope_review='One C-03 collision registration change and five already photographed K-01 cabin packages. Exercise the normal Snow Owl and compare the actual hull contacts. Preserve all MAIN820 cabin and door finishes.')
    assert scope['sourceHashes']==load(NORMAL/'static.json')['sourceHashes']
    assert scope['configHashes']==load(BASE/'acceptance-plan.json')['configHashes']
    write(NORMAL/'acceptance-plan.json',scope)
    write(NORMAL/'capture-plan.json',[dict(height=720,state=name) for name in STATES])
    lock=acceptance.freeze(NORMAL,821)
    write(NORMAL/'plan.json',dict(version=821,testOnly=False,hostRestored=True,normalExecutableSHA=art.EXE,
          acceptancePlanSHA256=lock['planSHA256'],previousBuildSHA256=digest(BASE/'static.json'),
          selectionSHA256=art.SELECTION_SHA,ordinaryBuildSHA256=digest(OUT/'ordinary/build.json')))


def review():
    scope=load(NORMAL/'acceptance-plan.json')
    lock=acceptance.freeze(NORMAL,821)
    cases={}
    def check(name,path,*assertions):
        cases[name]=dict(receipt=str(path),sha256=digest(path),assertions=list(assertions))
    entry=NORMAL/'client720.json'
    run=load(entry)
    assert run['normalEntry'] and run['sha256']==art.EXE and run['testOnly'] is False
    check('normal-entry',entry,'/normalEntry')
    check('affected-client-720',entry,'/normalEntry')
    phys=load(OUT/'observer/physics.json')
    assertions=('closedDoorBlocked','openDoorClear','innerSkinHit','outerSkinHit','normalSessionUnchanged')
    assert all(phys[k] is True for k in ('passed',*assertions))
    art_files=art.release_files(LAB)
    assert all(load(NORMAL/'static.json')['hashes'][n]==h for n,(_,h) in art_files.items())
    native=NORMAL/'native.json'
    write(native,dict(passed=True,sourceHashes=scope['sourceHashes'],physicsSHA256=digest(OUT/'observer/physics.json'),
        artSelectionSHA256=art.SELECTION_SHA,**{k:phys[k] for k in assertions}))
    check('focused-native',native,*['/'+s for s in assertions])
    try:
        plan.create([*scope['paths'],plan.DINING_SELECTION_820],task='MAIN821',publish=True,
              baseline=scope['baseline']['path'],scope_review=scope['scopeReview'],**scope['options'])
    except ValueError as err:
        if 'MAIN821 requires' not in str(err): raise
    else:
        raise ValueError('Foreign cabin release selection was accepted')
    workflow=NORMAL/'workflow.json'
    write(workflow,dict(passed=True,inputHashes=scope['inputs'],rejectedForeignContent=True))
    check('workflow-tests',workflow,'/rejectedForeignContent')
    assert cases.keys()==scope['requiredChecks'].keys()
    folder=Path(run['output'])
    originals=load(folder/'captures.json')['images']
    images=[dict(height=720,state=Path(n).stem,path=str(folder/n),sha256=h,sourceReceipt=str(entry)) for n,h in originals.items()]
    assert {r['state'] for r in images}==set(STATES)
    visual=NORMAL/'visual-review.json'
    write(visual,dict(passed=True,sha256=art.EXE,images=images,artEvidence=art.SELECTION,
        judgement='The ordinary Snow Owl exercises the changed vessel setup. Earlier K-01 door and cargo floor before/after frames remain pinned in the shipped selection.'))
    write(NORMAL/'acceptance.json',dict(planSHA256=lock['planSHA256'],visualReview=str(visual),checks=cases))
    command('Tools/Workflow/planned_release.py','check','--version','821','--evidence',NORMAL)


def install():
    assert not (LAB/'Automation/stop-shipping-acceptance').exists()
    base=load(BASE/'installed.json'); desktop=load(BASE.parent/'desktop-installation.json')
    live=Path(base['target']); spec=load(NORMAL/'static.json')
    stamp=NORMAL/'installed.json'; current=load(stamp) if stamp.exists() else base
    prefix='WayfarerCandidate/Content/Paks/'
    assert {p.relative_to(live).as_posix() for p in (live/prefix).iterdir() if p.is_file()}=={n for n in current['hashes'] if n.startswith(prefix)}
    assert all(digest(Path(row['path']))==row['sha256'] for row in desktop['links'])
    if not stamp.exists():
        command('Tools/Workflow/planned_release.py','install','--version','821','--evidence',NORMAL,'--previous-receipt',BASE/'installed.json')
    receipt=load(stamp)
    assert receipt['installed'] and receipt['version']==821 and not receipt['personalSaveAccessed'] and receipt['hashes']==spec['hashes']
    rollback=Path(receipt['rollback'])
    assert all(digest(rollback/n)==h for n,h in base['hashes'].items())
    assert all(digest(live/n)==h for n,h in spec['hashes'].items() if h!=base['hashes'].get(n))
    assert all(digest(Path(row['path']))==row['sha256'] for row in desktop['links'])
    write(OUT/'desktop-installation.json',dict(desktop,task='MAIN821',version=821,previousVersion=820,
        executableSha256=art.EXE,rollback=str(rollback),programReceipt=str(stamp),visualReview=str(NORMAL/'visual-review.json'),
        selectionSHA256=art.SELECTION_SHA,ordinaryClientSmoke=str(NORMAL/'client720.json')))
    command('Tools/Workflow/versions.py')


if __name__=='__main__':
    {'stage':stage,'prepare':prepare,'review':review,'install':install}[sys.argv[1]]()
