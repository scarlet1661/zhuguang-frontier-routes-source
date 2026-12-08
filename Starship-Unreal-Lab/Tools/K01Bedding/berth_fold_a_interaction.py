"""Relocate the K-01 log hotspot in the isolated client and exercise the normal interact action."""
from pathlib import Path
import sys

from upper_locker_camera import observe, game, RELEASE
from service_wall_client import SEED, STUDY
from service_wall_b3_client import background_scope
from galley_upper_client import use_host_shell

OUT = STUDY / "berth-shelf-fold-a"
TARGET = OUT / "terminal"
ACTION = r'''
    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))){
        if(!ActionsDone){
            if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("entered isolated berth")))return Result(false);
            if(Pilot.Seated)Pilot.ToggleSeat();
            Pilot.SetExternal(false); G.SetPresentationView(false,false);
            Pilot.SetActorTickEnabled(false);
            R.RefreshInput(); Loaded=Clone(G.Session.Data());
            ActionsDone=true; return {};
        }
        if(!Pending){
            const FVector Feet(305,-128,0), Face(310,-265.72,176.76);
            Pilot.SetActorLocation(Feet+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
            G.Feet=FVector3f(Feet.Y,Feet.Z,Feet.X)*.01f;
            const FVector Eye=Pilot.Camera->GetComponentLocation();
            FVector Hotspot,Normal;
            if(!Need(R.InteractionPoint(TEXT("crew"),Hotspot,Normal)&&Hotspot.Equals(Face,.1),TEXT("log hotspot on relocated glass")))return Result(false);
            const FRotator Facing=(Face-Eye).Rotation();
            Pilot.Camera->SetWorldRotation(Facing);
            PC->SetControlRotation(Facing);
            if(++Warm<15)return {};
            const FString Id=R.InteractionTarget();
            if(!Need(Id==TEXT("crew"),TEXT("log selected through actual visibility and reach")))return Result(false);
            R.Interact();
            if(!Need(G.Panel==TEXT("crew"),TEXT("normal interact opens duty log")))return Result(false);
            Name=TEXT("log-open.png");
            Images.Add(V(Make({{"file",Name},{"eye",Eye.ToString()},{"hotspot",Hotspot.ToString()},
                               {"target",Id},{"opened",G.Panel}})).Data);
            ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);
            Pending=true;return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024)return {};
        R.Interact();
        if(!Need(G.Panel.IsEmpty(),TEXT("normal interact closes log")))return Result(false);
        auto M=Result(true);Set(M,"normalEntry",true);Set(M,"syntheticCargoLayout",false);return M;
    }
'''


def build():
    root = observe.LAB / "Plugins/WayfarerRuntime/Source"
    hashes = game.read(RELEASE/"static.json")["sourceHashes"]
    fallback = game.read(RELEASE/"acceptance-plan.json")["options"].get("baseline_sources", {})
    pins = {}
    for name, sha in hashes.items():
        if game.digest(root/name) != sha:
            source = (observe.LAB/fallback[name] if name in fallback else
                      STUDY/"living-service-wall-b/b3-long-sweep/oblique-camera/source-pins"/name)
            assert game.digest(source) == sha
            pins[name] = source
    def stage(name, edits=None):
        data = pins.get(name, root/name).read_bytes()
        if edits:
            for before, after in edits:
                assert data.count(before.encode()) == 1, name
                data = data.replace(before.encode(), after.encode())
        else:
            start = data.index(b'    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
            end = data.index(b'    if(!ActionsDone)',data.index(b'if(++Step==2)',start))
            data = data[:start]+ACTION.strip('\n').encode()+b'\n'+data[end:]
        dest = TARGET/"source"/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        pins[name] = dest
    stage("WayfarerRuntime/Private/WayfarerInteraction.cpp", [
        ('Point=FVector(230,-177.72,176.76)', 'Point=FVector(310,-265.72,176.76)')])
    stage("WayfarerRuntime/Private/WayfarerGameplay.cpp", [
        ('{TEXT("crew"),FVector3f(-1.3,0,2.3)}', '{TEXT("crew"),FVector3f(-1.3,0,3.1)}')])
    stage(observe.OWNER)
    folder=TARGET/"observer"
    if not (folder/"build.json").exists():
        observe.exterior.observe_stop_request()
        with observe.exterior.reserve("build"):
            game.guard.idle(game.host)
            observe.build(folder,754,isolated_sources=pins)
    report=game.read(folder/"build.json")
    assert report["hostRestored"] and report["sourceHashes"] == dict(hashes, **{name:game.digest(path) for name,path in pins.items()})
    binary=folder/report["binary"]
    assert game.digest(binary)==report["sha256"]
    return binary


def capture(binary):
    def check(receipt):
        assert receipt["passed"] and receipt["normalEntry"] and receipt["normalSessionUnchanged"]
        sample, = receipt["samples"]
        assert sample["opened"] == sample["target"] == "crew"
    game.capture("Distribution725",binary=binary,folder=TARGET/"shipping",bundle_dir=OUT/"mounted-r2",
                 height=720,seed=SEED,base_version=786,fixed_step=True,expected_images=["log-open.png"],
                 distribution_check=check)


if __name__ == "__main__":
    use_host_shell()
    with background_scope(TARGET,task="isolated folded shelf log"):
        binary=build()
        if sys.argv[1:] == ["capture"]:
            capture(binary)
