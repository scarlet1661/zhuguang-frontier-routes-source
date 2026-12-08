"""Build and fly the rear drift candidate against the published MAIN718 inputs."""
from pathlib import Path
import os
import sys

if __name__=='__main__' and sys.argv[1:]==['build']:
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'UI298'))
    import release

from candidate_review import game, observe_stop_request
from Workflow.resource_budget import reserve

out=game.lab/'Automation/Evidence/DriftCut719'
base=game.lab/'Automation/Evidence/Mechanisms718/normal-r1'
key='WayfarerRuntime/Private/WayfarerOuterArt.cpp'


def sources():
    expected=game.read(base/'static.json')['sourceHashes']
    pinned=Path(game.read(base.parents[1]/'Mechanisms717/source-and-package-audit.json')['sourceRoot'])
    overrides={}
    for name,wanted in expected.items():
        current=game.lab/'Plugins/WayfarerRuntime/Source'/name
        if game.digest(current)!=wanted:
            assert game.digest(pinned/name)==wanted,name
            overrides[name]=pinned/name
    original=overrides.get(key,game.lab/'Plugins/WayfarerRuntime/Source'/key)
    text=original.read_text('utf8')
    changes=[
        ('        FVector Position,X,Y,Z;', '''        const bool DriftCut=P.Id==TEXT("belt_mine/drift717");
        if(DriftCut && (P.Site!=TEXT("belt_mine") || P.Lod!=1 || Path!=TEXT("/Game/Inspection717/SM_MineDriftCut717")))return false;
        FVector Position,X,Y,Z;'''),
        ('(!BinLadder && !Path.StartsWith','(!BinLadder && !DriftCut && !Path.StartsWith'),
        ('P.VisualOnly=PadSupport||NorthWall','P.VisualOnly=DriftCut||PadSupport||NorthWall'),
        ('        ServiceLamp({10000', '''        if(OuterArt.ContainsByPredicate([](const auto& C){return C && C->ComponentTags.Contains(TEXT("belt_mine/drift717"));}))
            ServiceLamp({-18000,-11200,7800},{-25200,-8200,2000},9000,25000,24,48,{1.f,.85f,.68f});
        ServiceLamp({10000''')]
    for old,new in changes:
        assert text.count(old)==1,old
        text=text.replace(old,new)
    staged=out/'source/WayfarerOuterArt.cpp'
    staged.parent.mkdir(exist_ok=True)
    staged.write_bytes(text.encode('utf8'))
    overrides[key]=staged
    return overrides,expected|{key:game.digest(staged)}


def compile_candidate():
    from beacon_distance671 import build
    overrides,expected=sources()
    if not (out/'build/build.json').exists():
        with reserve('build'):
            build(out/'build',718,isolated_sources=overrides)
    assert game.read(out/'build/build.json')['sourceHashes']==expected


def capture(h):
    build=game.read(out/'build/build.json')
    binary=out/'build'/build['binary']
    assert build['hostRestored'] and game.digest(binary)==build['sha256']
    overlay=out/'overlay'
    overlay.mkdir(exist_ok=True)
    hashes={}
    for src,wanted in game.read(out/'bundle/files.json').items():
        file=overlay/('DriftCut719_6_P'+Path(src).suffix)
        assert game.digest(out/'bundle'/src)==wanted
        if not file.exists():os.link(out/'bundle'/src,file)
        assert game.digest(file)==wanted
        hashes[file.name]=wanted
    game.write(overlay/'files.json',hashes)
    game.capture('Cavern615',binary=binary,folder=out/'shipping'/str(h),
                 bundle_dir=overlay,height=h,base_version=718,fixed_step=True)


if __name__=='__main__':
    observe_stop_request()
    if sys.argv[1]=='build':compile_candidate()
    else:capture(int(sys.argv[1]))
