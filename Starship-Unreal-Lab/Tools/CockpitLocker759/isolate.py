"""Isolated native import and two matched photographs against MAIN758 content."""
import os
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/K01CockpitSideCabinetStudy/paddle-a"
B2 = LAB / "Automation/Evidence/K01PilotSeatStudy/open-frame-b2/shoulder-fit"
EV = LAB / "Automation/Evidence"
OWNER = "WayfarerRuntime/Private/WayfarerAssets382Audit.inl"
SEED = EV / "Circuit16/normal/shipping/720/crew-seed.json"
sys.path.insert(0,str(LAB/"Tools/Exterior748"))
import prepare as exterior
from beacon_distance671 import build
sys.path.insert(0,str(LAB/"Tools"))
from CargoDeck753.prepare import stage_meshes

game = exterior.game
def observer():
    snapshot = game.read(EV/"PilotSeat758/normal/static.json")
    saved = snapshot["sourceHashes"]
    assert saved == game.read(EV/"RobotDispatch754/normal/static.json")["sourceHashes"]
    fallback = game.read(EV/"InterfaceCopy747r2/normal/acceptance-plan.json")["options"]["baseline_sources"]
    root = LAB/"Plugins/WayfarerRuntime/Source"
    pins = {n:LAB/fallback[n] for n,h in saved.items() if game.digest(root/n)!=h}
    assert all(game.digest(p)==saved[n] for n,p in pins.items())
    source = pins.get(OWNER,root/OWNER).read_text("utf8")
    start = source.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
    end = source.index('\n    if(!ActionsDone)',source.index("if(++Step==2)",start))
    block = source[start:end]
    a = block.index("        const FVector Eye=")
    b = block.index("        const auto Ship=",a)
    block=block[:a]+'''        const FVector Eye = Step==0 ? FVector(507,-99,163) : FVector(642,75,149);
        const FVector Aim = Step==0 ? FVector(701,0,108) : FVector(689,171,66);
        const FRotator Angle = (Aim-Eye).Rotation();
'''+block[b:]
    mark = '            Name=Step==0?TEXT("aisle.png"):TEXT("service.png");'
    assert block.count(mark)==1
    block=block.replace(mark,'''            Map Parts=Make({});
            const TCHAR* Ids[]={TEXT("part_02273"),TEXT("part_01213"),TEXT("part_02272"),TEXT("part_02275"),TEXT("part_01214"),TEXT("part_00064"),TEXT("part_00069")};
            for(TActorIterator<AActor> It(R.GetWorld());It;++It){
                for(const TCHAR* Id:Ids){
                    if(!It->ActorHasTag(FName(Id)))continue;
                    auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());
                    if(C&&C->IsVisible()&&C->GetStaticMesh()&&C->GetStaticMesh()->GetRenderData())
                        Parts->SetNumberField(Id,C->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles());
                }
            }
            if(!Need(Parts->Values.Num()==7,TEXT("target pair, two adjoining doors and approved pilot seat present")))return Result(false);
            if(Step==0 && Parts->GetNumberField(TEXT("part_02273"))==44){++Step;Warm=0;return {};}
            Name=Step==0?TEXT("rear-quarter.png"):TEXT("locker-oblique.png");''')
    block=block.replace('{"labels",Count()}','{"labels",Count()},{"seated",Pilot.Seated},{"lockerParts",Parts}')
    review=OUT/"observer-source"/Path(OWNER).name
    review.parent.mkdir(parents=True,exist_ok=True)
    review.write_bytes((source[:start]+block+source[end:]).encode("utf8"))
    pins[OWNER]=review
    folder=OUT/"observer"
    if not (folder/"build.json").is_file():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/"build-authorization.json",0)
        with exterior.reserve("build"):
            build(folder,754,isolated_sources=pins)
    receipt=game.read(folder/"build.json")
    assert receipt["hostRestored"] and receipt["sourceHashes"]==dict(saved,**{OWNER:game.digest(review)})
    binary=folder/receipt["binary"]
    assert game.digest(binary)==receipt["sha256"]
    return binary

def overlay(state, output):
    stock = game.read(EV/"BunkCurtain755/normal/static.json")["hashes"]
    live = game.read(EV/"PilotSeat758/normal/static.json")["hashes"]
    def inner(hashes):
        return {k.replace("\\","/"):v for k,v in hashes.items() if "/" in k.replace("\\","/")}
    old, current = inner(stock), inner(live)
    assert all(current[k]==v for k,v in old.items())
    extra={Path(k).name:v for k,v in current.items() if k not in old}
    seat=B2/"one-package/bundle"
    assert extra==game.read(seat/"files.json"),extra
    if state=="before":
        return seat
    combined=output/"review-bundle"
    combined.mkdir(exist_ok=True)
    totals={}
    for folder in (seat,output/"bundle"):
        for name,digest in game.read(folder/"files.json").items():
            assert Path(name).name==name and name not in totals and game.digest(folder/name)==digest
            dst=combined/name
            if not dst.exists():
                os.link(folder/name,dst)
            assert game.digest(dst)==digest
            totals[name]=digest
    game.write(combined/"files.json",totals)
    return combined

def photos(state, output=OUT):
    assert state in ("before","after")
    exterior.observe_stop_request()
    binary=observer()
    base=B2/"shipping/after/720"
    reference=game.read(base/"captures.json")
    assert game.digest(base/"rear-quarter.png")==reference["images"]["rear-quarter.png"]
    original=next(s for s in reference["samples"] if s["file"]=="rear-quarter.png")
    expected=["locker-oblique.png"] if state=="before" else ["rear-quarter.png","locker-oblique.png"]
    folder=output/"shipping"/state/"720"
    overlay_dir=overlay(state,output)
    if not (folder/"captures.json").is_file():
        game.guard.idle(game.host)
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=overlay_dir,
                     height=720,seed=SEED,base_version=755,fixed_step=True,expected_images=expected)
    receipt=game.read(folder/"captures.json")
    assert receipt["clientSha256"]==game.digest(binary)
    assert [s["file"] for s in receipt["samples"]]==expected
    assert all(game.digest(folder/n)==h for n,h in receipt["images"].items())
    geometry=game.read(output/"geometry.json")["assets"]
    counts={k:v["sourceTriangles" if state=="before" else "triangles"] for k,v in geometry.items()}
    counts.update(original["chair"])
    for sample in receipt["samples"]:
        assert not sample["seated"] and sample["labels"]==original["labels"]
        assert all(sample["lockerParts"][p]==n for p,n in counts.items()),sample
    if state=="after":
        stock=game.read(OUT/"shipping/before/720/captures.json")["samples"][0]
        for a,b in zip([original,stock],receipt["samples"]):
            assert all(a[k]==b[k] for k in ("file","cameraLocal","rotation","fov","labels","seated")),(a,b)
        assert all(stock["lockerParts"][p]==receipt["samples"][1]["lockerParts"][p] for p in ("part_02272","part_02275","part_01214"))
    safety=game.read(folder/"client-safety.json")
    assert safety["windows"]==safety["endpoints"]==safety["exitCode"]==0
    print(state,expected,counts,flush=True)

if __name__=="__main__":
    command=sys.argv[1]
    if command=="observer":
        print(observer(),flush=True)
    elif command=="native":
        stage_meshes(OUT,"K01CockpitLocker759Cook","zzzzzzzzzzzK01CockpitLockerA_759_P")
    elif command=="paint-after":
        photos("after",OUT/"paint-match")
    elif command in ("before","after"):
        photos(command)
    else:
        raise ValueError(command)
