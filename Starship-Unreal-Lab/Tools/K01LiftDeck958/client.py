"""Build the real K-01 stop and deck contact into the private Shipping client. Keep the camera recipe."""
import os
import shutil
import sys
import subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01LiftDeck956 import client as prior
from K01HullSkin941 import observer
from Build516.benchmark import H

game,art=prior.game,prior.art
out=prior.out.parent/here.name
baseline=out.parent/"K01LiftDeck957"
base=Path(game.read(baseline/"selected-assets.json")["directory"])
access=art.LAB.parent/"交付包/Antigravity-逐光美术/红隼登船梯换机位免重编"
obs=out/"observer"

def replace(s,old,new):
    if s.count(old)!=1:raise ValueError(old)
    return s.replace(old,new)

def build():
    obs.mkdir(parents=True,exist_ok=True)
    hashes=game.read(access/"observer/build.json")["sourceHashes"]
    normal=game.read(art.NORMAL/"acceptance-plan.json")["options"]["baseline_sources"]
    sources={}
    for k,h in hashes.items():
        search=[art.LAB/"Plugins/WayfarerRuntime/Source"/k]
        if k in normal:search.append(art.LAB/normal[k])
        search.extend(d/Path(k).name for d in [access/"observer",*sorted(prior.out.parent.glob("K01*/observer"),reverse=True)] if d!=obs)
        sources[k]=next(p for p in search if p.is_file() and game.digest(p)==h)
    header=here/"K01LiftDeck958.h"
    shutil.copy2(header,obs/header.name)
    sources["WayfarerRuntime/Private/"+header.name]=obs/header.name
    def edit(name,transforms):
        key=next(k for k in sources if k.endswith("/"+name))
        s=sources[key].read_text(encoding="utf-8")
        for a,b in transforms:s=replace(s,a,b)
        p=obs/name;p.write_bytes(s.encode("utf-8"));sources[key]=p
    edit("WayfarerMechanisms.cpp",[
        ('#include "WayfarerMechanisms.h"','#include "WayfarerMechanisms.h"\n#include "K01LiftDeck958.h"'),
        ('Height(T(Freight,TEXT("platform")),FMath::Lerp(-.54f,Lift,Lower))',
         'Height(T(Freight,TEXT("platform")),FMath::Max(K01LiftDeck::GroundStopCm / 100.f, FMath::Lerp(-.54f + .085f*(1.f-Reach),Lift,Lower)))'),
        ('if(C){bool Blocks=O->GetBoolField(TEXT("blocksPawn"));', '''if(C && S(O,TEXT("actor"))==TEXT("contact_0063")){
                auto* DeckActor=Actors.FindRef(TEXT("part_00494"));
                auto* Surface=DeckActor ? DeckActor->FindComponentByClass<UStaticMeshComponent>() : nullptr;
                if(!Surface || !Surface->GetStaticMesh()) return false;
                DeckActor->SetActorEnableCollision(true);
                Surface->SetCollisionObjectType(C->GetCollisionObjectType());
                Surface->SetCollisionResponseToChannels(C->GetCollisionResponseToChannels());
                C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                C=Surface;
            }
            if(C){bool Blocks=O->GetBoolField(TEXT("blocksPawn"));''')])
    edit("WayfarerCargoPresentation.cpp",[
        ('#include "WayfarerCargoPresentation.h"','#include "WayfarerCargoPresentation.h"\n#include "K01LiftDeck958.h"'),
        ('Rover->SetRelativeTransform(FTransform(Tilt,At));', '''if(Ship && Model.RoverVisible && WheelCentres.Num()==4){
        // Fit the rigid wheelbase across the tongue, also on the empty return trip.
        double Rise[4], Mean=0., YH=0., YY=0.;
        for(int32 I=0;I<4;++I){
            Rise[I]=K01LiftDeck::CargoOffsetCm(At+WheelCentres[I],Model.LiftHeight*100.);
            Mean+=Rise[I]*.25;
        }
        double YMean=0.;for(const FVector& P:WheelCentres)YMean+=P.Y*.25;
        for(int32 I=0;I<4;++I){double Y=WheelCentres[I].Y-YMean;YH+=Y*(Rise[I]-Mean);YY+=Y*Y;}
        double Grade=YY>0. ? YH/YY : 0.;
        Tilt=FQuat::FindBetweenNormals(FVector::UpVector,FVector(0.,-Grade,1.).GetSafeNormal());
        At.Z+=Mean-Grade*YMean;
    }
    Rover->SetRelativeTransform(FTransform(Tilt,At));'''),
        ('if(Interior){const auto Local=Tilt.UnrotateVector(Unity(Model.ToolTarget)-At);',
         '''if(Interior || Ship){auto Target=Unity(Model.ToolTarget);
        if(Ship)Target.Z+=K01LiftDeck::CargoOffsetCm(Target,Model.LiftHeight*100.);
        const auto Local=Tilt.UnrotateVector(Target-At);'''),
        ('if(Interior)Tool->SetRelativeRotation(Tilt.Inverse());','if(Interior || Ship)Tool->SetRelativeRotation(Tilt.Inverse());'),
        ('Carrier->SetRelativeLocation(Unity(Model.CarrierPosition));','auto CargoAt=Unity(Model.CarrierPosition); if(Ship)CargoAt.Z+=K01LiftDeck::CargoOffsetCm(CargoAt,Model.LiftHeight*100.); Carrier->SetRelativeLocation(CargoAt);')])
    edit("WayfarerAssets382Audit.inl",[
        ('for(int Id:{281,409,429,413,433,461,470}){','''if(Ext>.9999f && It->ActorHasTag(TEXT("part_00494"))){
                    if(!Need(M->GetCollisionEnabled()!=ECollisionEnabled::NoCollision && M->GetCollisionResponseToChannel(ECC_Pawn)==ECR_Block,TEXT("cargo deck carries pawn contact")))return Result(false);
                    const auto Deck=M->GetComponentTransform();
                    for(float Y : {0.f,55.f,77.f}){
                        FHitResult Hit;
                        const bool HitDeck=M->LineTraceComponent(Hit,Deck.TransformPosition(FVector(0,Y,25)),Deck.TransformPosition(FVector(0,Y,-25)),FCollisionQueryParams(SCENE_QUERY_STAT(Deck958),false));
                        const double Expected = Y<26.f ? .96 : 1.-9.8*FMath::Clamp((Y-26.)/48.,0.,1.);
                        if(!Need(HitDeck && FMath::Abs(Deck.InverseTransformPosition(Hit.ImpactPoint).Z-Expected)<.08,TEXT("deck tongue contacts follow visual surface")))return Result(false);
                    }
                }
                for(int Id:{281,409,429,413,433,461,470,494}){''')])
    check={k:game.digest(p) for k,p in sources.items()}
    if not (obs/"build.json").exists() or game.read(obs/"build.json")["sourceHashes"]!=check:
        with art.exterior.reserve("build"):
            game.guard.idle(H)
            observer.builder.build(obs,809,isolated_sources=sources)
    assert game.read(obs/"build.json")["sourceHashes"]==check

def stage():
    folder=out/"model"
    rows={k:dict(v,fbx=str(folder/v["fbx"])) for k,v in game.read(folder/"manifest.json")["parts"].items()}
    importer=prior.mast.previous.prior.HERE/"native.py"
    src=importer.read_text(encoding="utf-8")
    src=replace(src,'        mesh.set_editor_property("allow_cpu_access",True)','''        if name=="batch_002_part_00494":
            mesh.get_editor_property("body_setup").set_editor_property("collision_trace_flag",ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        mesh.set_editor_property("allow_cpu_access",True)''')
    src=replace(src,'    sections={};errors=', '''    if name=="batch_002_part_00494":
        assert mesh.get_editor_property("body_setup").get_editor_property("collision_trace_flag")==ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    sections={};errors=''')
    native=out/"native_import.py";native.write_bytes(src.encode())
    return prior.mast.previous.prior.builder.stage(prior=base,out=out,here=here,
        packages=[r["asset"] for r in rows.values()],native_script=native,extra_recipe={"rows":rows},layer="z"*133+"LiftDeck958_122_P")

def run():
    build()
    dest=stage()
    old=game.read(baseline/"playable.json")
    art.prepare_playable(obs/game.read(obs/"build.json")["binary"],output=out,build_name="K01-LiftDeck958-"+dest.name,
        release_manifest=art.NORMAL/"static.json",overlay=dest/"mounted",shipping_symbols=prior.mast.previous.prior.views.old.previous.symbols)
    info=game.read(out/"playable.json");launcher=Path(info["workingDirectory"])/"逐光.exe"
    if not launcher.exists():shutil.copy2(old["launcher"],launcher)
    game.write(out/"playable.json",dict(info,launcher=str(launcher),installedOnDesktop=False))
    capture(dest)

def capture(dest):
    info=game.read(out/"playable.json")
    ref=game.read(baseline/"shipping"/base.name/"720/capture_summary.json")
    shot=out/"shipping"/dest.name/info["binarySha256"][:12]/"720"
    if not (shot/"phase-110.json").exists():
        runner=out/"capture_eight.py"
        code=(access/"access953_review.py").read_text("utf8")
        names=sorted(set(ref["samples"][0]["parts"])|{"part_00494"})
        runner.write_bytes(replace(code,'len(s["parts"]) == 7','set(s["parts"]) == set('+repr(names)+')').encode())
        subprocess.run([sys.executable,"-X","utf8",str(runner),"capture","--obs",str(obs),"--mount",str(dest/"mounted"),
            "--eye",*map(str,ref["localEye"]),"--aim",*map(str,ref["localAim"]),"--fov",str(ref["fov"]),"--height","720",
            "--poses","0.89:raising.png+0:stowed.png+1:deployed.png","--out",str(shot)],check=True)
    phase=game.read(shot/"phase-110.json")
    assert phase["passed"] and phase["actualPackagedClient"] and not any(phase[k] for k in ("personalSaveAccessed","osInput","nativeWindow"))
    assert phase["presentationMetrics"]["normalSessionUnchanged"]
    assert sum(c["pass"] and c["name"]=="deck tongue contacts follow visual surface" for c in phase["checks"])==3
    assert game.digest(shot/"crew-seed.json")==ref["seedSha256"]
    assert game.digest(obs/game.read(obs/"build.json")["binary"])==info["binarySha256"]
    samples=phase["presentationMetrics"]["samples"]
    for a,b in zip(samples,ref["samples"],strict=True):
        for k in ("camera","rotation","fov","exposure","extension","file"):assert a[k]==b[k],k
        assert set(a["parts"])==set(b["parts"])|{"part_00494"}
        assert all(a["parts"][k]==v for k,v in b["parts"].items())
        assert (shot/a["file"]).stat().st_size>1024
        assert a["parts"]["part_00494"]["triangles"]==game.read(out/"model/manifest.json")["parts"]["batch_002_part_00494"]["triangles"]
    game.write(out/"review-capture.json",{"folder":str(shot),"baseline":str(baseline/"shipping"/base.name/"720"),
        "binary":info["binarySha256"],"images":{s["file"]:game.digest(shot/s["file"]) for s in samples}})
if __name__=="__main__":
    if pwsh:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",pwsh)
    art.use_host_shell()
    if "index" in sys.argv:capture(Path(game.read(out/"selected-assets.json")["directory"]))
    else:
        with art.background_scope(out,task="K-01 solid freight deck Shipping review"):run()
