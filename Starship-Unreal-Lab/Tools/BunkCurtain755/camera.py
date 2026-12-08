"""Two repeatable player-height photographs against the MAIN754 desktop content."""
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/K01BunkCurtainStudy/strap-a"
BASE = LAB / "Automation/Evidence/RobotDispatch754/normal/static.json"
OWNER = "WayfarerRuntime/Private/WayfarerAssets382Audit.inl"
SEED = LAB / "Automation/Evidence/Circuit16/normal/shipping/720/crew-seed.json"
SHOTS = ["aisle.png", "bedside.png"]
sys.path.insert(0, str(LAB/"Tools/Exterior748"))
from prepare import game, observe_stop_request, reserve
from beacon_distance671 import build


def observer():
    saved = game.read(BASE)["sourceHashes"]
    fallback = game.read(LAB/"Automation/Evidence/InterfaceCopy747r2/normal/acceptance-plan.json")["options"]["baseline_sources"]
    roots = LAB/"Plugins/WayfarerRuntime/Source"
    pins = {n: LAB/fallback[n] for n,h in saved.items() if game.digest(roots/n) != h}
    assert all(game.digest(p) == saved[n] for n,p in pins.items())
    src = pins.get(OWNER, roots/OWNER).read_text("utf-8")
    start = src.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
    end = src.index('\n    if(!ActionsDone)', src.index('if(++Step==2)',start))
    block = src[start:end]
    changes = {
        "FVector(-200,30,166):FVector(-780,0,168)": "FVector(0,15,160):FVector(180,-17,158)",
        "FRotator(-2.7261769,-176.0995062,0):(FVector(-952,0,140)-Eye).Rotation()":
            "FRotator(-2.395573,-1.997880,0):(FVector(318,-177,149)-Eye).Rotation()",
        'Name=Step==0?TEXT("aisle.png"):TEXT("service.png");':
            '''Name=Step==0?TEXT("aisle.png"):TEXT("bedside.png");
            Map Counts=Make({});
            for(TActorIterator<AActor> It(R.GetWorld());It;++It){
                if(!It->ActorHasTag(TEXT("part_00160"))&&!It->ActorHasTag(TEXT("part_00161")))continue;
                auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());
                if(!C||!C->IsVisible()||C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision||!C->GetStaticMesh()||!C->GetStaticMesh()->GetRenderData())continue;
                const FString Id=It->ActorHasTag(TEXT("part_00160"))?TEXT("part_00160"):TEXT("part_00161");
                Counts->SetNumberField(Id,C->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles());
            }''',
        '{"labels",Count()}': '{"labels",Count()},{"curtain",Counts}',
    }
    for old,new in changes.items():
        assert block.count(old)==1,old
        block=block.replace(old,new)
    review=OUT/"observer-source"/Path(OWNER).name
    review.parent.mkdir(exist_ok=True,parents=True)
    review.write_bytes((src[:start]+block+src[end:]).encode("utf8"))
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
    assert state in ("before","after","fit","drape","drape-r2","mid-tie","upper-fall") and height in (720,1080)
    observe_stop_request()
    build_info=game.read(OUT/"observer/build.json")
    binary=OUT/"observer"/build_info["binary"]
    assert game.digest(binary)==build_info["sha256"]
    revision=state not in ("before","after")
    sample=OUT/state if revision else OUT
    folder=sample/"shipping"/("after" if revision else state)/str(height)
    bundle=sample/"bundle" if state!="before" else None
    if not (folder/"captures.json").exists():
        game.guard.idle(game.host)
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=bundle,height=height,seed=SEED,
                     base_version=754,base_content_only=state=="before",fixed_step=True,expected_images=SHOTS)
    receipt=game.read(folder/"captures.json")
    assert receipt["clientSha256"]==build_info["sha256"]
    assert all(game.digest(folder/name)==sha for name,sha in receipt["images"].items())
    assert [r["file"] for r in receipt["samples"]]==SHOTS
    if state=="before":
        counts={"part_00160":1152,"part_00161":224}
    else:
        counts={part:s["triangles"] for part,s in game.read(sample/"geometry.json")["assets"].items()}
        before=game.read(OUT/"shipping/before"/str(height)/"captures.json")
        for a,b in zip(before["samples"],receipt["samples"]):
            assert {k:v for k,v in a.items() if k!="curtain"}=={k:v for k,v in b.items() if k!="curtain"}
    assert all(r["curtain"]==counts and r["labels"]==104 for r in receipt["samples"]),receipt["samples"]
    safety=game.read(folder/"client-safety.json")
    assert safety["exitCode"]==safety["windows"]==safety["endpoints"]==0
    print(state,height,counts,flush=True)


if __name__=="__main__":
    if sys.argv[1]=="build":
        print(observer(),flush=True)
    else:
        for h in (720,1080):
            photos(sys.argv[1],h)
