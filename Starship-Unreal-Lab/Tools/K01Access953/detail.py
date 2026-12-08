"""First-person-height inspection of the deployed hinge and its swept retraction."""
import os
import shutil
from pathlib import Path

from client import HERE,game,art,e,out,base,model
from K01HullSkin941 import observer as previous
from K01HullSkin942 import client as wide

folder=out/"observer"
names=["boarding-joint.png","turning.png","stowed.png","redeployed.png"]


def build():
    folder.mkdir(parents=True,exist_ok=True)
    source_group=e/"K01HullSkin941/observer"
    hashes=game.read(source_group/"build.json")["sourceHashes"].copy()
    normal=game.read(art.NORMAL/"acceptance-plan.json")["options"]["baseline_sources"]
    pins={}
    archives=[source_group,*sorted(e.glob("K01*/observer"),reverse=True)]
    for name,h in hashes.items():
        candidates=[art.LAB/"Plugins/WayfarerRuntime/Source"/name]
        if name in normal:candidates.append(art.LAB/normal[name])
        candidates.extend(d/Path(name).name for d in archives)
        pins[name]=next(p for p in candidates if p.is_file() and game.digest(p)==h)
    key=next(k for k in hashes if k.endswith("/WayfarerAssets382Audit.inl"))
    original=pins[key].read_text("utf-8")
    begin=original.index('    if (FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))) {')
    end=original.index('if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725")))',begin)
    detail=(HERE.parent/"K01Access850/detail.inl").read_text("utf-8")
    a=detail.index("        const FVector EyeSeat")
    b=detail.index("        PC->PlayerCameraManager",a)
    pose="""
        const auto Ship=R.Ship->GetActorTransform();
        const bool Seated=false;
        const float Target=Step==1?.32f:Step==2?0.f:1.f;
        if(!Warm&&!Pending&&Step>0){
            R.Ship->SetDocked(Step==3);
            for(int F=0;F<230&&FMath::Abs(R.Ship->GetExtension()-Target)>.004f;F++)
                R.Ship->Advance(1.f/60.f);
        }
        const float Ext=R.Ship->GetExtension();
        if(!Need(FMath::IsNearlyEqual(Ext,Target,.005f),TEXT("boarding stroke pose")))return Result(false);
        const float Fov=52.f;
        const FVector Eye=Ship.TransformPosition(FVector(310,653,-2));
        const FRotator Angle=(Ship.TransformPosition(FVector(96,495,3))-Eye).Rotation();
        Pilot.Camera->bUsePawnControlRotation=false;
        Pilot.Camera->SetWorldLocationAndRotation(Eye,Angle); Pilot.Camera->SetFieldOfView(Fov);
"""
    detail=detail[:a]+pose+detail[b:]
    detail=detail.replace('TEXT("stair-deployed.png"),TEXT("stair-half.png"),TEXT("stair-stowed.png"),TEXT("windshield-close.png"),TEXT("pilot-eye.png")',
                          ','.join('TEXT("'+n+'")' for n in names))
    detail=detail.replace('281,294,301,308,315,322,375,382,389,396,403,335,342,355,362,416,423,436,443','281,409,429,413,433,461,470')
    detail=detail.replace('if(++Step==5)','if(++Step==4)')
    file=folder/Path(key).name; file.write_bytes((original[:begin]+detail+original[end:]).encode())
    hashes[key]=game.digest(file); pins[key]=file
    record=folder/"build.json"
    if not record.exists() or game.read(record)["sourceHashes"]!=hashes:
        with art.exterior.reserve("build"):
            game.guard.idle(game.host)
            previous.builder.build(folder,809,isolated_sources=pins)
    assert game.read(record)["sourceHashes"]==hashes and game.read(record)["hostRestored"]


def shoot(case,height=1080):
    mount=base if case=="before" else Path(game.read(out/"selected-assets.json")["directory"])
    result=out/"detail"/case/mount.name
    if height!=1080:result=result/str(height)
    buildinfo=game.read(folder/"build.json")
    binary=folder/buildinfo["binary"]
    rows=game.read(model/"manifest.json")["parts"]
    baseline_parts=game.read(e/"K01HullSkin947"/"selected-assets.json")
    stock_landing=game.read(Path(baseline_parts["directory"])/"reopen.json")["meshes"]["/Game/Wayfarer/Meshes/batch_002_part_00281"][0]
    def check(metrics):
        samples=metrics["samples"]
        assert metrics["passed"] and metrics["normalEntry"] and [s["file"] for s in samples]==names
        for s,t in zip(samples,(1,.32,0,1)):
            assert abs(s["extension"]-t)<.005 and s["vpHeight"]==height
            assert len(s["parts"])==7
            for k,p in s["parts"].items():
                row=rows.get("batch_002_"+k)
                if row is None:
                    assert k in ("part_00461","part_00470") and p["triangles"]==12 and p["collision"]==0
                    continue
                assert p["triangles"]==(row["triangles"] if case=="after" else (stock_landing if k=="part_00281" else 12))
                assert p["collision"]==0 and p["mesh"].split(".")[0]==row["asset"]
    if not (result/"phase-110.json").exists():
        os.environ[art.BASE_ONLY]="0"
        game.capture("Distribution725",binary=binary,folder=result,bundle_dir=mount/"mounted",
                     seed=art.SEED,base_version=821,height=height,fixed_step=True,expected_images=names,
                     distribution_check=check,shipping_symbols=wide.previous.symbols)
    phase=game.read(result/"phase-110.json")
    assert phase["actualPackagedClient"] and not phase["personalSaveAccessed"] and not phase["nativeWindow"]
    check(phase["presentationMetrics"])
    assert phase["passed"] and phase["presentationMetrics"]["normalSessionUnchanged"] and not phase["osInput"]
    # The raw baseline survived a post-capture assertion about the old landing.
    # Index those real frames after checking the installed MAIN947 mesh receipt.
    game.write(result/"verified.json",dict(mount=game.digest(mount/"mounted/files.json"),
        images={n:game.digest(result/n) for n in names},
        samples=phase["presentationMetrics"]["samples"]))


if __name__=="__main__":
    if shell:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    import sys
    with art.background_scope(out,task="Capture K-01 boarding clevis at player eye height"):
        if "build" in sys.argv:build()
        for case in sys.argv[1:]:
            if case in ("before","after"):shoot(case)
            elif case=="720":shoot("after",720)
