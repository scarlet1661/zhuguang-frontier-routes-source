"""Record the production eye and two cockpit approaches in a saved-berth Shipping client."""
from pathlib import Path
import sys

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/"Automation/Evidence/K01PilotSeatStudy/open-frame-b"
BASE=LAB/"Automation/Evidence/RobotDispatch754/normal/static.json"
OLD_AISLE=LAB/"Automation/Evidence/K01BunkCurtainStudy/strap-a/upper-fall/shipping/after"
OWNER="WayfarerRuntime/Private/WayfarerAssets382Audit.inl"
SEED=LAB/"Automation/Evidence/Circuit16/normal/shipping/720/crew-seed.json"
sys.path.insert(0,str(LAB/"Tools/Exterior748"))
from prepare import game,observe_stop_request,reserve
from beacon_distance671 import build


def observer():
    saved=game.read(BASE)["sourceHashes"]
    fallback=game.read(LAB/"Automation/Evidence/InterfaceCopy747r2/normal/acceptance-plan.json")["options"]["baseline_sources"]
    root=LAB/"Plugins/WayfarerRuntime/Source"
    pins={n:LAB/fallback[n] for n,h in saved.items() if game.digest(root/n)!=h}
    assert all(game.digest(p)==saved[n] for n,p in pins.items())
    source=pins.get(OWNER,root/OWNER).read_text("utf8")
    start=source.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
    end=source.index('\n    if(!ActionsDone)',source.index("if(++Step==2)",start))
    block=source[start:end]
    a=block.index("        const FVector Eye=")
    b=block.index("        if(++Warm<90)",a)
    block=block[:a]+'''        const auto Ship=R.Ship->GetActorTransform();
        FVector Eye; FRotator Angle;
        if(Step<2){
            Eye=Step==0?FVector(0,15,160):FVector(507,-99,163);
            Angle=Step==0?FRotator(-2.395573,-1.997880,0):(FVector(701,0,108)-Eye).Rotation();
            Pilot.Camera->bUsePawnControlRotation=false;
            Pilot.Camera->SetWorldLocationAndRotation(Ship.TransformPosition(Eye),Ship.TransformRotation(Angle.Quaternion()));
            Pilot.Camera->SetFieldOfView(76);
        }else{
            if(!Pilot.Seated){
                Pilot.Camera->SetRelativeTransform(Pilot.GetClass()->GetDefaultObject<AWayfarerCharacter>()->Camera->GetRelativeTransform());
                Pilot.Camera->bUsePawnControlRotation=Pilot.GetClass()->GetDefaultObject<AWayfarerCharacter>()->Camera->bUsePawnControlRotation;
                Pilot.SetActorLocation(Ship.TransformPosition(FVector(590,0,92)),false,nullptr,ETeleportType::TeleportPhysics);
                Pilot.ToggleSeat();
                if(!Need(Pilot.Seated,TEXT("enter the K01 pilot seat through the normal seat action")))return Result(false);
                R.RefreshInput();
            }
            Eye=Ship.InverseTransformPosition(Pilot.Camera->GetComponentLocation());
            Angle=(Ship.GetRotation().Inverse()*Pilot.GetControlRotation().Quaternion()).Rotator();
            if(!Need(Eye.Equals(FVector(725,0,187),.1),TEXT("authored K01 pilot eye")))return Result(false);
        }
'''+block[b:]
    mark='            Name=Step==0?TEXT("aisle.png"):TEXT("service.png");'
    assert block.count(mark)==1
    block=block.replace(mark,'''            Map Chair=Make({});
            for(TActorIterator<AActor> It(R.GetWorld());It;++It){
                const bool Shell=It->ActorHasTag(TEXT("part_00064"));
                if(!Shell&&!It->ActorHasTag(TEXT("part_00069")))continue;
                auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());
                if(!C||!C->IsVisible()||!C->GetStaticMesh()||!C->GetStaticMesh()->GetRenderData())continue;
                Chair->SetNumberField(Shell?TEXT("part_00064"):TEXT("part_00069"),C->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles());
            }
            if(!Need(Chair->HasField(TEXT("part_00064"))&&Chair->HasField(TEXT("part_00069")),TEXT("both chair display meshes present")))return Result(false);
            if(Step==0 && Chair->GetNumberField(TEXT("part_00064"))==448){++Step;Warm=0;return {};}
            const TCHAR* Photos[]={TEXT("aisle.png"),TEXT("rear-quarter.png"),TEXT("pilot-eye.png")};
            Name=Photos[Step];''')
    block=block.replace('{"labels",Count()}','{"labels",Count()},{"seated",Pilot.Seated},{"chair",Chair}')
    block=block.replace("if(++Step==2)","if(++Step==3)")
    review=OUT/"observer-source"/Path(OWNER).name
    review.parent.mkdir(parents=True,exist_ok=True)
    review.write_bytes((source[:start]+block+source[end:]).encode("utf8"))
    pins[OWNER]=review
    current=dict(saved,**{OWNER:game.digest(review)})
    folder=OUT/"observer"
    if not (folder/"build.json").is_file():
        observe_stop_request()
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/"build-authorization.json",0)
        with reserve("build"):
            build(folder,754,isolated_sources=pins)
    record=game.read(folder/"build.json")
    assert record["hostRestored"] and record["sourceHashes"]==current
    binary=folder/record["binary"]
    assert game.digest(binary)==record["sha256"]
    return binary


def photos(state,height):
    assert state in ("before","after") and height in (720,1080)
    observe_stop_request()
    previous=game.read(OLD_AISLE/str(height)/"captures.json")
    assert game.digest(OLD_AISLE/str(height)/"aisle.png")==previous["images"]["aisle.png"]
    record=game.read(OUT/"observer/build.json")
    binary=OUT/"observer"/record["binary"]
    assert game.digest(binary)==record["sha256"]
    folder=OUT/"shipping"/state/str(height)
    shots=["rear-quarter.png","pilot-eye.png"]
    if state=="after":
        shots.insert(0,"aisle.png")
    if not (folder/"captures.json").exists():
        game.guard.idle(game.host)
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=OUT/"bundle" if state=="after" else None,
                     base_content_only=state=="before",height=height,seed=SEED,base_version=755,fixed_step=True,expected_images=shots)
    receipt=game.read(folder/"captures.json")
    assert receipt["clientSha256"]==record["sha256"]
    assert list(s["file"] for s in receipt["samples"])==shots
    assert all(game.digest(folder/n)==h for n,h in receipt["images"].items())
    expected={"part_00064":448,"part_00069":224} if state=="before" else {p:r["triangles"] for p,r in game.read(OUT/"geometry.json")["assets"].items()}
    assert all(s["chair"]==expected and s["seated"]==(s["file"]=="pilot-eye.png") for s in receipt["samples"]),receipt
    assert all(s["labels"]==104 for s in receipt["samples"])
    if state=="after":
        base=game.read(OUT/"shipping/before"/str(height)/"captures.json")["samples"]
        for old,new in zip(base,receipt["samples"][1:]):
            assert all(old[k]==new[k] for k in ("file","cameraLocal","rotation","fov","seated","labels"))
    guard=game.read(folder/"client-safety.json")
    assert guard["exitCode"]==guard["windows"]==guard["endpoints"]==0
    print(state,height,expected,flush=True)


if __name__=="__main__":
    if sys.argv[1]=="build":
        print(observer(),flush=True)
    else:
        for height in (720,1080):
            photos(sys.argv[1],height)
