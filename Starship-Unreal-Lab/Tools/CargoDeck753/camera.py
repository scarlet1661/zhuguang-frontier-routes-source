"""Photograph the test deck through the Shipping renderer, using release 752 content."""
import os
from pathlib import Path
import shutil
import sys
import tempfile
import uuid

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/K01CargoDeckStudy/sample"
BASE = LAB / "Automation/Evidence/NoseCowl752/normal"
OWNER = "WayfarerRuntime/Private/WayfarerAssets382Audit.inl"
sys.path.insert(0, str(LAB / "Tools/Exterior748"))
from prepare import game, observe_stop_request, reserve
from beacon_distance671 import build

SHOTS = ("cargo-entry", "sill-down", "deck-walk")


def observer():
    saved = game.read(BASE / "static.json")["sourceHashes"]
    fallback = game.read(LAB / "Automation/Evidence/InterfaceCopy747r2/normal/acceptance-plan.json")["options"]["baseline_sources"]
    roots = LAB / "Plugins/WayfarerRuntime/Source"
    pins = {n: LAB / fallback[n] for n, h in saved.items() if game.digest(roots/n) != h}
    assert all(game.digest(p) == saved[n] for n, p in pins.items())
    source = (roots/OWNER).read_text("utf-8")
    start = source.index('    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))')
    stop = source.index('\n    if(!ActionsDone)', source.index('if(++Step==2)', start))
    block = source[start:stop]
    def change(old, new):
        nonlocal block
        assert block.count(old) == 1, old
        block = block.replace(old, new)
    change("const FVector Eye=Step==0?FVector(-200,30,166):FVector(-780,0,168);",
           "const FVector Eyes[]={FVector(222,-24,160),FVector(-604,46,166),FVector(-220,44,160)}; const FVector Eye=Eyes[Step];")
    change("const FRotator Angle=Step==0?FRotator(-2.7261769,-176.0995062,0):(FVector(-952,0,140)-Eye).Rotation();",
           "const FRotator Angles[]={FRotator(-2.438480,176.744979,0),FRotator(-57.971701,-153.183653,0),(FVector(-425,0,1.72)-Eye).Rotation()}; const FRotator Angle=Angles[Step];")
    change('Name=Step==0?TEXT("aisle.png"):TEXT("service.png");',
           'const TCHAR* Files[]={TEXT("cargo-entry.png"),TEXT("sill-down.png"),TEXT("deck-walk.png")}; Name=Files[Step];')
    change('{"labels",Count()}', '{"labels",Count()},{"deck",DeckCounts}')
    anchor = '            Images.Add('
    change(anchor, '''            Map DeckCounts=Make({});
            for(TActorIterator<AActor> It(R.GetWorld());It;++It){
                auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());
                if(!C||!C->GetStaticMesh()||!C->GetStaticMesh()->GetRenderData())continue;
                for(const FName Tag:It->Tags){
                    const FString Id=Tag.ToString();
                    if(Id==TEXT("part_00755")||Id==TEXT("part_02297")||Id==TEXT("part_02313")||Id==TEXT("part_01965")||
                      (Id>=TEXT("part_01942")&&Id<=TEXT("part_01951")&&Id.Len()==10)){
                        DeckCounts->SetNumberField(Id,C->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles());
                    }
                }
            }
''' + anchor)
    change("if(++Step==2)", "if(++Step==3)")
    version = OUT / "observer-source" / Path(OWNER).name
    version.parent.mkdir(parents=True, exist_ok=True)
    version.write_bytes((source[:start]+block+source[stop:]).encode("utf-8"))
    pins[OWNER] = version
    current = dict(saved, **{OWNER:game.digest(version)})
    folder = OUT / "observer"
    if not (folder/"build.json").exists():
        observe_stop_request()
        game.guard.guard.require_no_authorization(game.guard.guard.processes(),OUT/"build-authorization.json",0)
        with reserve("build"):
            build(folder,752,isolated_sources=pins)
    record = game.read(folder/"build.json")
    assert record["hostRestored"] and record["sourceHashes"] == current
    binary = folder/record["binary"]
    assert game.digest(binary) == record["sha256"]
    return binary


def capture(variant, height):
    assert variant in ("before","after","ribs-r2") and height in (720,1080)
    observe_stop_request()
    if variant == "ribs-r2":
        observer_record = game.read(OUT/"observer/build.json")
        binary = OUT/"observer"/observer_record["binary"]
        reference = game.read(OUT/"shipping/after"/str(height)/"captures.json")
        assert game.digest(binary) == observer_record["sha256"] == reference["observerSHA256"]
    else:
        binary = observer()
    stock = game.read(BASE/"static.json")
    assert stock["passed"] and stock["version"] == 752 and not stock["testOnly"]
    folder = OUT/"shipping"/variant/str(height)
    seed = LAB/"Automation/Evidence/Circuit16/normal/shipping/720/crew-seed.json"
    layers = [OUT/"bundle"] if variant != "before" else []
    if variant == "ribs-r2":
        revision = OUT.parent/"ribs-r2"
        layers.append(revision/"bundle")
        folder = revision/"shipping"/str(height)
    additions = {}
    sources = {}
    for layer in layers:
        layer_hashes = game.read(layer/"files.json")
        assert additions.keys().isdisjoint(layer_hashes)
        additions.update(layer_hashes)
        sources.update({name:layer/name for name in layer_hashes})
    if (folder/"captures.json").exists():
        receipt=game.read(folder/"captures.json")
        assert receipt["bundle"]==additions and receipt["observerSHA256"]==game.digest(binary)
        assert all(game.digest(folder/n)==sha for n,sha in receipt["images"].items())
        return
    folder.mkdir(parents=True,exist_ok=True)
    game.guard.idle(game.host)
    with tempfile.TemporaryDirectory(prefix="K01-Deck753-",dir=LAB/"Builds") as tmp:
        root=Path(tmp)
        for name,sha in stock["hashes"].items():
            rel=Path(name)
            assert not rel.is_absolute() and not {"saved","playerdata","userdata",".."} & {p.lower() for p in rel.parts}
            src=Path(stock["root"])/rel
            assert game.digest(src)==sha,name
            dest=root/rel
            dest.parent.mkdir(parents=True,exist_ok=True)
            os.link(binary if rel==game.exe else src,dest)
        for name,sha in additions.items():
            src=sources[name]
            assert Path(name).name==name and game.digest(src)==sha
            os.link(src,root/"WayfarerCandidate/Content/Paks"/name)
        tag=uuid.uuid4().hex
        fixture=root/"WayfarerCandidate/Automation/Verification"/("save_package_"+tag)
        userdir=fixture/"UserData"
        config=userdir/"Saved/Config/Windows"
        config.mkdir(parents=True)
        (config/"Engine.ini").write_bytes(b"[SystemSettings]\nt.MaxFPS=30\n")
        shutil.copyfile(seed,fixture/"crew-seed.json")
        args=[str(root/game.exe),"-WayfarerPackageAudit","-WayfarerAuditPhase=110","-WayfarerAuditId="+tag,
              "-WayfarerDistribution725","-UserDir="+str(userdir),"-RenderOffScreen","-windowed","-ForceRes",
              f"-ResX={height*16//9}",f"-ResY={height}","-UseFixedTimeStep","-FPS=60","-unattended","-nosplash",
              "-nosound","-NoAudio","-NoLoadingScreen","-NoCrashDialog","-NoEpicPortal","-notraceserver"]
        label="client" if not (folder/"client-safety.json").exists() else "client-"+tag[:6]
        try:
            game.run_tool(args,root,label,folder)
        finally:
            for f in fixture.iterdir():
                if f.is_file() and f.suffix in (".png",".json"):
                    shutil.copy2(f,folder/f.name)
    phase=game.read(folder/"phase-110.json")
    assert phase["passed"] and phase["actualPackagedClient"] and all(k["pass"] for k in phase["checks"])
    assert not any(phase[k] for k in ("personalSaveAccessed","nativeWindow","osInput"))
    metrics=phase["presentationMetrics"]
    assert metrics["normalSessionUnchanged"] and metrics["passed"]
    rows=metrics["samples"]
    assert [r["file"] for r in rows]==[s+".png" for s in SHOTS] and all(r["labels"]==104 for r in rows)
    safety=game.read(folder/(label+"-safety.json"))
    assert safety["exitCode"]==safety["windows"]==safety["endpoints"]==0
    images={r["file"]:game.digest(folder/r["file"]) for r in rows}
    if variant in ("after","ribs-r2"):
        reference_variant = "after" if variant=="ribs-r2" else "before"
        before=game.read(OUT/"shipping"/reference_variant/str(height)/"captures.json")
        assert before["observerSHA256"]==game.digest(binary) and before["seedSHA256"]==game.digest(seed)
        spec=game.read(OUT/"geometry.json")["assets"]
        if variant=="ribs-r2":
            changes=game.read(revision/"geometry.json")["assets"]
            assert set(changes)=={"part_02313"}
            spec.update(changes)
        for old,new in zip(before["samples"],rows,strict=True):
            assert {k:v for k,v in old.items() if k!="deck"}=={k:v for k,v in new.items() if k!="deck"}
            assert new["deck"]["part_01965"]==old["deck"]["part_01965"]
            assert all(new["deck"][part]==data["triangles"] for part,data in spec.items())
            if variant=="ribs-r2":
                assert {p for p in new["deck"] if old["deck"][p]!=new["deck"][p]}==set(changes)
    game.write(folder/"captures.json",dict(shipping=True,cameraOnlyObserver=True,desktopInstalled=False,
               observerSHA256=game.digest(binary),baselineContentVersion=752,seedSHA256=game.digest(seed),bundle=additions,
               samples=rows,images=images,safety=safety,phaseSHA256=game.digest(folder/"phase-110.json")))
    print(variant,height,"Shipping captures",list(images),flush=True)


if __name__=="__main__":
    if sys.argv[1]=="build":
        print(observer(),flush=True)
    else:
        capture(sys.argv[1],int(sys.argv[2]))
