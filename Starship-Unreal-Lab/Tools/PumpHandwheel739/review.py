"""Isolated ordinary client with a B handwheel mount and same-camera photography."""
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
OUT = LAB/'Automation/Evidence/PumpHandwheel739'
BASE = OUT.parent/'PumpCore738r3/normal'
PREVIOUS = OUT.parent/'PumpCasing739r1'
sys.path[:0] = [str(LAB/'Tools/UI298'),str(LAB/'Tools/RockStation613'),str(LAB/'Tools')]
import release  # Load the Shipping packager before the editor guard's module of the same name.
from candidate_review import game, observe_stop_request
from beacon_distance671 import build
from Workflow.resource_budget import reserve


def build_observer():
    hashes = game.read(BASE/'static.json')['sourceHashes'].copy()
    refs = game.read(OUT.parent/'RobotDispatch729/normal/acceptance-plan.json')['options']['baseline_sources']
    sources = LAB/'Plugins/WayfarerRuntime/Source'
    pins = {}
    for name,checksum in hashes.items():
        if game.digest(sources/name)!=checksum:
            ref = LAB/refs[name]
            assert game.digest(ref)==checksum, name
            pins[name]=ref
    staging = OUT/'observer-inputs'
    staging.mkdir(exist_ok=True)
    def edit(name, edits):
        key = 'WayfarerRuntime/Private/'+name
        content = pins.get(key,sources/key).read_text(encoding='utf8')
        for old,new in edits:
            assert content.count(old)==1,(name,old[:60])
            content=content.replace(old,new)
        path = staging/name
        path.write_bytes(content.encode('utf8'))
        pins[key]=path
        hashes[key]=game.digest(path)
    # Both the presentation module and original photo observer include this header.
    end = 'namespace WFPump592 {'
    edit('WayfarerPump592.h',[(end,(HERE/'handwheel.h').read_text('utf8')+'\n'+end)])
    init='WFPump592::Configure(GetWorld());'
    edit('WayfarerCabinPresentation.cpp',[(init,init+'''
    if (!WFHandwheelB::Set(WFHandwheelB::Find(GetWorld()),true))
        UE_LOG(LogTemp,Warning,TEXT("Private K01 B wheel did not bind"));''')])
    static='const bool Restore=FParse::Param'
    normal='if(Step==0){Shot(TEXT("rack-stock.png")'
    service='Shot(TEXT("pump-ready.png"),BayEye,BayTarget,Frame>48);'
    edit('WayfarerPumpCore737Audit.inl',[
        (static,'''static WFHandwheelB::FMount WheelMount;
    static FQuat WheelNormal;static FTransform GlandNormal;static double WheelAngle=0.;
    '''+static),
        (normal,'''if(Step==0 && Frame==1){
        WheelMount=WFHandwheelB::Find(R.GetWorld());
        if(!Need(WheelMount.Web && WheelMount.Gland && WheelMount.Rim && WheelMount.Pipe &&
           WheelMount.Rim->GetAttachParent() && WheelMount.Web->GetStaticMesh() &&
           WheelMount.Web->GetStaticMesh()->GetName()==TEXT("SM_K01_C02_HandwheelB") &&
           WheelMount.Gland->GetAttachParent()==WheelMount.Pipe,TEXT("B wheel installed at ordinary cabin initialization")))return FinishCoreReview(false);
        WheelNormal=WheelMount.Rim->GetAttachParent()->GetRelativeRotation().Quaternion();
        GlandNormal=WheelMount.Gland->GetRelativeTransform();
    }
    '''+normal),
        (service,(HERE/'angle.inl').read_text('utf8')+'\n        '+service)])
    dest=OUT/'observer'
    if not (dest/'build.json').exists():
        with reserve('build'):
            build(dest,738,isolated_sources=pins)
    receipt=game.read(dest/'build.json')
    assert receipt['sourceHashes']==hashes and receipt['hostRestored']
    assert game.digest(dest/receipt['binary'])==receipt['sha256']
    return dest/receipt['binary']


def combined():
    result = {}
    target = OUT/'combined'
    target.mkdir(exist_ok=True)
    for source in (PREVIOUS/'combined',OUT/'bundle'):
        for name,checksum in game.read(source/'files.json').items():
            assert name not in result and name==Path(name).name and game.digest(source/name)==checksum
            if not (target/name).exists():
                os.link(source/name,target/name)
            assert game.digest(target/name)==checksum
            result[name]=checksum
    game.write(target/'files.json',result)
    return target


def shoot(height):
    binary=build_observer()
    folder=OUT/str(height)
    if not (folder/'captures.json').exists():
        game.capture('PumpCore737',binary=binary,folder=folder,bundle_dir=combined(),height=height,
                     seed=BASE/'shipping'/str(height)/'crew-seed.json',base_version=738,fixed_step=True)


if __name__=='__main__':
    observe_stop_request()
    arg=sys.argv[1]
    if arg=='build':
        build_observer()
    elif arg in ('720','1080'):
        shoot(int(arg))
    else:
        raise SystemExit('Use build, 720 or 1080')
