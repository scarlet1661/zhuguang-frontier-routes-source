"""Isolated native import and two matched photographs against MAIN758 content."""
import os
from pathlib import Path
import sys

LAB = Path(__file__).resolve().parents[2]
from scope import OUT, FRONTS, PRESERVE, POSES, part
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
    begin=block.index("        const FVector Eye=")
    finish=block.index("        const auto Ship=",begin)
    def vectors(index):
        return ",".join("FVector("+",".join(str(x) for x in s[index])+")" for s in POSES)
    names=",".join('TEXT("'+s[0]+'.png")' for s in POSES)
    poses=("        const FVector Eyes[]={"+vectors(1)+"};\n        const FVector Aims[]={"+vectors(2)+"};\n"
           "        const TCHAR* Names[]={"+names+"};\n        const FVector Eye=Eyes[Step];\n"
           "        const FRotator Angle=(Aims[Step]-Eye).Rotation();\n")
    block=block[:begin]+poses+block[finish:]
    ids=[part(i) for f in FRONTS for i in (f.panel,f.handle)]+[part(i) for i in PRESERVE]
    cpp=','.join('TEXT("'+i+'")' for i in ids)
    mark='            Name=Step==0?TEXT("aisle.png"):TEXT("service.png");'
    assert block.count(mark)==1
    block=block.replace(mark,'''            Map Parts=Make({}),Shown=Make({});
            const TCHAR* Ids[]={'''+cpp+'''};
            for(TActorIterator<AActor> It(R.GetWorld());It;++It){
                for(const TCHAR* Id:Ids){
                    if(!It->ActorHasTag(FName(Id)))continue;
                    auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());
                    if(!C||!C->GetStaticMesh()||!C->GetStaticMesh()->GetRenderData())continue;
                    Parts->SetNumberField(Id,C->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles());
                    Shown->SetBoolField(Id,C->IsVisible()&&!It->IsHidden());
                }
            }
            Name=Names[Step];''')
    block=block.replace('{"labels",Count()}','{"labels",Count()},{"seated",Pilot.Seated},{"lockerParts",Parts},{"visible",Shown}')
    block=block.replace("if(++Step==2)","if(++Step=="+str(len(POSES))+")")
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

def photos(state,height):
    exterior.observe_stop_request()
    binary=observer()
    folder=OUT/"shipping"/state/str(height)
    expected=[r[0]+".png" for r in POSES]
    contents=overlay(state,OUT)
    if not (folder/"captures.json").is_file():
        game.guard.idle(game.host)
        game.capture("Distribution725",binary=binary,folder=folder,bundle_dir=contents,
                     height=height,seed=SEED,base_version=755,fixed_step=True,expected_images=expected)
    receipt=game.read(folder/"captures.json")
    assert receipt["clientSha256"]==game.digest(binary) and set(receipt["images"])==set(expected)
    assert all(game.digest(folder/n)==h for n,h in receipt["images"].items())
    geometry=game.read(OUT/"geometry.json")["assets"]
    key="sourceTriangles" if state=="before" else "triangles"
    for sample in receipt["samples"]:
        mismatches={n:(sample["lockerParts"].get(n),v[key],sample["visible"].get(n)) for n,v in geometry.items()
                    if sample["lockerParts"].get(n)!=v[key] or not sample["visible"].get(n)}
        assert not mismatches,mismatches
    safe=game.read(folder/"client-safety.json")
    assert safe["exitCode"]==safe["windows"]==safe["endpoints"]==0
    print(state,height,len(receipt["samples"]),"poses, 22 mounted and visible fronts/hardware",flush=True)

def normal_entry():
    folder=OUT/"normal/shipping/720"
    contents=overlay("after",OUT)
    if not (folder/"captures.json").is_file():
        exterior.observe_stop_request()
        game.guard.idle(game.host)
        game.capture("Distribution725",folder=folder,bundle_dir=contents,height=720,seed=SEED,
                     base_version=755,fixed_step=True,expected_images=["aisle.png","service.png"])
    capture=game.read(folder/"captures.json")
    exe=game.read(EV/"PilotSeat758/normal/static.json")["hashes"][game.exe.as_posix()]
    phase=game.read(folder/"phase-110.json")
    assert capture["clientSha256"]==exe and phase["passed"] and phase["presentationMetrics"]["normalEntry"]
    game.write(folder/"program-content.json",dict(executable=exe,seedSHA256=game.digest(SEED),
        cookedFiles=game.read((OUT/"bundle/files.json")),mountedOverlay=game.read(contents/"files.json"),
        phaseSHA256=game.digest(folder/"phase-110.json"),clientSHA256=game.digest(folder/"captures.json")))
    print("normal entry",exe,flush=True)

if __name__=="__main__":
    command=sys.argv[1]
    if command=="observer":print(observer(),flush=True)
    elif command=="normal":normal_entry()
    elif command in ("before","after"):photos(command,int(sys.argv[2]))
    else:raise ValueError(command)

