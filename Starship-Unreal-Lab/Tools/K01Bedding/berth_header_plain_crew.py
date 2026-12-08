"""Mount crew management on K-01's physical life-support screen in an isolated Shipping build."""
from pathlib import Path
import sys

from upper_locker_camera import observe, game, RELEASE
from service_wall_client import STUDY
from service_wall_b3_client import background_scope
from galley_upper_client import use_host_shell

OUT = STUDY / "berth-header-plain-a"
TARGET = OUT / "interaction"
FLIGHT_SEED = STUDY.parent / "Session373/shipping/720/crew-seed.json"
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
        auto StandAndLook=[&](FVector Feet,FVector Face){
            Pilot.SetActorLocation(Feet+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
            G.Feet=FVector3f(Feet.Y,Feet.Z,Feet.X)*.01f;
            const FVector Eye=Pilot.Camera->GetComponentLocation();
            const FRotator Facing=(Face-Eye).Rotation();
            Pilot.Camera->SetWorldRotation(Facing);
            PC->SetControlRotation(Facing);
        };
        if(Step==0){
            if(!Need(G.Flight.State.Dock.IsEmpty(),TEXT("normal client loaded in-flight test fixture")))return Result(false);
            StandAndLook(FVector(305,-128,0),FVector(310,-265.72,176.76));
            if(++Warm<15)return {};
            FVector Face,Normal;
            if(!Need(!R.InteractionPoint(TEXT("crew"),Face,Normal)&&R.InteractionTarget()!=TEXT("crew"),TEXT("berth has no crew hotspot")))return Result(false);
            R.Interact();
            if(!Need(G.Panel.IsEmpty(),TEXT("interact at old screen opens no panel")))return Result(false);
            ++Step;Warm=0;return {};
        }
        if(Step==1){
            FVector Face,Normal;
            if(!Need(R.InteractionPoint(TEXT("life"),Face,Normal),TEXT("existing life screen installed")))return Result(false);
            StandAndLook(FVector(300,150,0),Face);
            if(++Warm<15)return {};
            const FString Id=R.InteractionTarget();
            if(!Need(Id==TEXT("life"),*(TEXT("real ray reaches life screen: ")+Id+TEXT(" at ")+Face.ToString())))return Result(false);
            R.Interact();
            if(!Need(G.Panel==TEXT("life"),TEXT("normal E opens life screen in flight")))return Result(false);
            ++Step;Warm=0;return {};
        }
        if(Step==2){
            if(++Warm<15)return {};
            const auto Actions=WFView::Actions(G,G.Panel);
            const int32 Key=Actions.Find(TEXT("crew"))+1;
            if(!Need(Key>0&&Key<=5,TEXT("crew has a normal terminal key")))return Result(false);
            if(!Need(R.Cabin->Text(TEXT("terminal_life")).Contains(TEXT("船员管理")),TEXT("crew link is visible on the physical life screen")))return Result(false);
            if(!Pending){
                Name=TEXT("life-with-crew.png");
                Images.Add(V(Make({{"file",Name},{"opened",G.Panel},{"crewKey",Key}})).Data);
                ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);
                Pending=true;return {};
            }
            if(IFileManager::Get().FileSize(*ShotPath)<=1024)return {};
            Pending=false;
            R.Execute(FString::Printf(TEXT("screen:%d"),Key));
            if(!Need(G.Panel==TEXT("crew")&&G.EngineerCommandAllowed(TEXT("assist"))&&!G.EngineerCommandAllowed(TEXT("dismiss")),TEXT("existing crew commands keep in-flight availability")))return Result(false);
            const bool WasReadOnly=G.Session.ReadOnly;G.Session.ReadOnly=true;
            const bool Protected=!G.EngineerCommandAllowed(TEXT("assist"));G.Session.ReadOnly=WasReadOnly;
            if(!Need(Protected,TEXT("read-only still protects crew writes")))return Result(false);
            ++Step;Warm=0;return {};
        }
        if(!Pending){
            if(++Warm<15)return {};
            Name=TEXT("crew-from-life.png");
            Images.Add(V(Make({{"file",Name},{"opened",G.Panel},{"source",FString(TEXT("life"))},{"inFlight",G.Flight.State.Dock.IsEmpty()}})).Data);
            ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);
            Pending=true;return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024)return {};
        if(!Need(HUD->ClickAuditButton(TEXT("crew_back"))&&G.Panel==TEXT("life"),TEXT("Slate button returns to the life terminal")))return Result(false);
        R.Interact();
        if(!Need(G.Panel.IsEmpty(),TEXT("normal E leaves terminal")))return Result(false);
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
                assert data.count(before.encode()) == 1, (name,before)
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
        ('    if(Id==TEXT("crew")){Point=FVector(230,-177.72,176.76);Normal=FVector(0,1,0);return true;}', '')])
    stage("WayfarerRuntime/Private/WayfarerGameplay.cpp", [
        ('{TEXT("crew"),FVector3f(-1.3,0,2.3)}','{TEXT("crew"),FVector3f(1.5,0,3)}'),
        ('if(!StationInRange(Station.Key))continue;', 'if((!VesselAboardArea.IsSet()&&Station.Key==TEXT("crew"))||!StationInRange(Station.Key))continue;')])
    stage("WayfarerRuntime/Private/WayfarerView.cpp", [
        ('if(Id==TEXT("kit_issue"))return', 'if(Id==TEXT("crew"))return Station(Id);\n    if(Id==TEXT("kit_issue"))return'),
        ('G.Session.Allowed(Id))Result.Add(Id);return Result;', 'G.Session.Allowed(Id))Result.Add(Id);\n    if(At==TEXT("life")&&!G.VesselAboardArea.IsSet())Result.Add(TEXT("crew"));\n    return Result;')])
    stage("WayfarerRuntime/Private/WayfarerInterface226.cpp", [
        (' FAction A;A.Id=Actions[J];A.Key=J+1;', ' if(Actions[J]==TEXT("crew"))continue;\n FAction A;A.Id=Actions[J];A.Key=J+1;'),
        (' return R;', ' const int32 CrewIndex=Actions.Find(TEXT("crew"));\n if(CrewIndex!=INDEX_NONE){FAction Link;Link.Id=TEXT("crew");Link.Name=WFView::Station(Link.Id);Link.Key=CrewIndex+1;Link.Enabled=!G.Blocked();R.Actions.Add(Link);}\n return R;')])
    stage("WayfarerRuntime/Private/WayfarerGameRuntime.cpp", [
        ('N0<5)Game->Act(Actions[N0],Game->Panel);', 'N0<5){const FString& Action=Actions[N0];if(Action==TEXT("crew"))Game->OpenPanel(Action);else Game->Act(Action,Game->Panel);}'),
        ('else if(Command.StartsWith(TEXT("crew:")))', 'else if(Command==TEXT("crew_back")){if(Game->Panel==TEXT("crew")&&!Game->VesselAboardArea.IsSet())Game->OpenPanel(TEXT("life"));}else if(Command.StartsWith(TEXT("crew:")))')])
    stage("WayfarerRuntime/Private/WayfarerClientHUD.cpp", [
        ('if(Panel==TEXT("crew")){CrewPanel(Body);}', 'if(Panel==TEXT("crew")){if(!G.VesselAboardArea.IsSet())Cmd(Body,TEXT("返回生命保障"),TEXT("crew_back"));CrewPanel(Body);}')])
    stage(observe.OWNER)
    folder=TARGET/"observer"
    expected=dict(hashes, **{name:game.digest(path) for name,path in pins.items()})
    if not (folder/"build.json").exists() or game.read(folder/"build.json")["sourceHashes"]!=expected:
        observe.exterior.observe_stop_request()
        with observe.exterior.reserve("build"):
            game.guard.idle(game.host)
            observe.build(folder,754,isolated_sources=pins)
    report=game.read(folder/"build.json")
    assert report["hostRestored"] and report["sourceHashes"]==expected
    binary=folder/report["binary"]
    assert game.digest(binary)==report["sha256"]
    return binary


def capture(binary):
    def check(receipt):
        assert receipt["passed"] and receipt["normalEntry"] and receipt["normalSessionUnchanged"]
        life,sample = receipt["samples"]
        assert life["opened"]=="life" and 1<=life["crewKey"]<=5
        assert sample["opened"]=="crew" and sample["source"]=="life" and sample["inFlight"]
    game.capture("Distribution725",binary=binary,folder=TARGET/"shipping",bundle_dir=OUT/"mounted",
                 height=720,seed=FLIGHT_SEED,base_version=786,fixed_step=True,expected_images=["life-with-crew.png","crew-from-life.png"],
                 distribution_check=check)
    receipt(binary)


def receipt(binary):
    shipping=TARGET/"shipping"
    result=game.read(shipping/"phase-110.json")
    metrics=result["presentationMetrics"]
    assert result["passed"] and metrics["normalSessionUnchanged"] and metrics["passed"]
    game.write(TARGET/"receipt.json",{
        "result":"passed","scope":"isolated K-01 Shipping, on foot in local flight",
        "initialCampaign":"Session373/shipping/720/crew-seed.json, unchanged accepted local flight and wage escrow",
        "initialFixture":game.digest(shipping/"crew-seed.json"),"sourceFixture":game.digest(FLIGHT_SEED),
        "binary":game.digest(binary),"mountedFiles":game.digest(OUT/"mounted/files.json"),
        "images":game.read(shipping/"captures.json")["images"],"samples":metrics["samples"],
        "normalSessionUnchanged":metrics["normalSessionUnchanged"],
        **{key:result[key] for key in ("personalSaveAccessed","nativeWindow","osInput")},
        "evidence":"shipping/phase-110.json","desktopInstalled":False})


if __name__ == "__main__":
    use_host_shell()
    with background_scope(TARGET,task="isolated K01 life-terminal and berth interaction"):
        binary=build()
        if sys.argv[1:] == ["capture"]:
            capture(binary)
        elif sys.argv[1:] == ["receipt"]:
            receipt(binary)
