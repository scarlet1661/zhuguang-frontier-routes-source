"""Stage only the C-02 changes on the current desktop baseline and run the isolated player path."""
import sys
import os
import shutil
from datetime import datetime
from pathlib import Path

LAB=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(LAB/'Tools/UI298'),str(LAB/'Tools/RockStation613'),str(LAB/'Tools')]
import release
from candidate_review import game,observe_stop_request
from beacon_distance671 import build
from Workflow.resource_budget import reserve

OUT=LAB/'Automation/Evidence/PumpCore737'
SOURCE=LAB/'Plugins/WayfarerRuntime/Source'
BASE=OUT.parent/'ServiceHeader731/normal'
CHANGED={'WayfarerCabinPresentation.cpp','WayfarerCabinPresentation.h','WayfarerInterface226.cpp',
         'WayfarerAssets382Audit.inl','WayfarerPackageAudit.cpp','WayfarerPumpCore737Audit.inl','WayfarerPumpCorePresentation.cpp'}

def archive(path):
    assert path.resolve().parent in (OUT.resolve(),(LAB/'Builds').resolve()) and not path.is_symlink()
    new=path.with_name(path.name+'-prior-'+datetime.now().strftime('%H%M%S'))
    assert new.resolve().parent==path.resolve().parent and not new.exists()
    path.rename(new)

def compile_client():
    folder=OUT/'shipping-build'
    if (folder/'shipping-safety.json').exists():
        archive(folder)
    former=game.read(BASE/'static.json')['sourceHashes']
    references=game.read(OUT.parent/'RobotDispatch729/normal/acceptance-plan.json')['options']['baseline_sources']
    pins={}
    for key,old in former.items():
        if Path(key).name not in CHANGED and game.digest(SOURCE/key)!=old:
            path=LAB/references[key]
            assert game.digest(path)==old,key
            pins[key]=path
    with reserve('build'):
        build(OUT/'shipping-build',731,isolated_sources=pins)
    now=game.read(OUT/'shipping-build/build.json')['sourceHashes']
    assert {Path(k).name for k in now if now[k]!=former.get(k)}==CHANGED

def photograph(height,restore=False):
    binary=OUT/'shipping-build/WayfarerCandidate-Win64-Shipping.exe'
    assert game.digest(binary)==game.read(OUT/'shipping-build/build.json')['sha256']
    seed=(OUT/'720/repaired.json' if restore else OUT.parent/'Cold466/native/20261111-195253-483612/specialist-configured.json')
    dest=OUT/('reload' if restore else str(height))
    if (dest/'client-safety.json').exists() and not (dest/'captures.json').exists():
        from datetime import datetime
        dest.rename(dest.with_name(dest.name+'-attempt-'+datetime.now().strftime('%H%M%S')))
    if not (dest/'captures.json').exists():
        game.capture('PumpCore737Restore' if restore else 'PumpCore737',folder=dest,
                     height=height,seed=seed,base_content_only=True,base_version=737,fixed_step=True)

def stage():
    """Independent ordinary build. Link unchanged program files; never link player data."""
    from Workflow import plan,acceptance
    normal=OUT/'normal'
    normal.mkdir(exist_ok=True)
    program=LAB/'Builds/Wayfarer-Playable-737/Windows'
    old=game.read(BASE/'static.json')
    record=game.read(OUT/'shipping-build/build.json')
    assert record['hostRestored'] and record['baseContent']==731
    binary=OUT/'shipping-build'/record['binary']
    assert game.digest(binary)==record['sha256']
    if (normal/'static.json').exists() and game.read(normal/'static.json')['hashes'][game.exe.as_posix()]!=record['sha256']:
        previous=game.read(normal/'static.json')
        assert set(previous['hashes'])=={p.relative_to(program).as_posix() for p in program.rglob('*') if p.is_file()}
        assert not (normal/'installed.json').exists()
        release.playable.idle()
        archive(program.parent)
        archive(normal)
        normal.mkdir()
    assert game.read(OUT/'import.json')==game.read(OUT/'reopen.json')
    meshes=game.read(OUT/'reopen.json')
    paths=[]
    for part in meshes.values():
        asset=Path('Content',part['path'][6:]+'.uasset')
        original=LAB/'Automation/Work/Release382Assets'/asset
        assert original.is_file()
        paths.append(original)
    paths+=[SOURCE/n for n in record['sourceHashes'] if Path(n).name in CHANGED]
    paths+=[LAB/'Config/DefaultGame.ini',Path(__file__),LAB/'Tools/PumpCore737/assets.py',LAB/'Tools/PumpCore737/model.py',
            Path(game.__file__),Path(release.playable.__file__)]
    pins=game.read(OUT.parent/'RobotDispatch729/normal/acceptance-plan.json')['options']['baseline_sources']
    pins={k:v for k,v in pins.items() if k in record['sourceHashes'] and game.digest(SOURCE/k)!=record['sourceHashes'][k]}
    scope=plan.create(paths,task='MAIN737',publish=True,baseline=BASE/'static.json',baseline_sources=pins,surfaces=3,
          scope_review='Kestrel cold-cargo physical service. New sink, sleeve, shelf carrier and keyframes consume the committed repair state. Pump purchase, save schema, collision, flight, and existing panel actions keep their current owners.')
    assert scope['sourceHashes']==record['sourceHashes']
    game.write(normal/'acceptance-plan.json',scope)
    states=['rack-stock','locker-terminal','rack-issued','pump-ready','pump-withdraw','pump-insert','pump-locked']
    game.write(normal/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in states]+[dict(height=720,state='reopened')])
    lock=acceptance.freeze(normal,737)
    guide='开始游玩.txt'
    guide_bytes=(Path(old['root'])/guide).read_bytes()
    assert guide_bytes.count(b'MAIN731')==1
    (normal/guide).write_bytes(guide_bytes.replace(b'MAIN731',b'MAIN737'))
    sources={n:(Path(old['root'])/n,sha) for n,sha in old['hashes'].items()}
    sources[guide]=(normal/guide,game.digest(normal/guide))
    sources[game.exe.as_posix()]=(binary,record['sha256'])
    bundle=game.read(OUT/'bundle/files.json')
    assert set(bundle)=={'PumpCore737_24_P'+s for s in ('.pak','.ucas','.utoc')}
    sources.update({'WayfarerCandidate/Content/Paks/'+n:(OUT/'bundle'/n,sha) for n,sha in bundle.items()})
    for n,(src,sha) in sources.items():
        target=program/n
        assert not {'playerdata','saved','userdir'}.intersection(x.lower() for x in Path(n).parts)
        if not target.exists():
            target.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,target)
        assert game.digest(target)==sha,n
    game.write(normal/'static.json',dict(old,root=str(program),version=737,exe=str(program/game.exe),launcher=str(program/'逐光.exe'),
              hashes={n:v[1] for n,v in sources.items()},sourceHashes=record['sourceHashes']))
    game.write(normal/'plan.json',dict(version=737,testOnly=False,hostRestored=True,normalExecutableSHA=record['sha256'],acceptancePlanSHA256=lock['planSHA256']))

if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='build':compile_client()
    elif sys.argv[1]=='stage':stage()
    elif sys.argv[1]=='reload':photograph(720,True)
    else:photograph(int(sys.argv[1]))
