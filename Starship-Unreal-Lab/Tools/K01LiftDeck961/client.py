"""Mount the selected B front trim and drive the seals on the existing MAIN960 dock bridge."""
import os
import shutil
import subprocess
import sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01LiftDeck960 import client as prior
game,art=prior.game,prior.art
out=prior.out.parent/here.name
obs=out/"observer"
base=Path(game.read(prior.out/"selected-assets.json")["directory"])
deck=prior.deck
priv=prior.priv
old=game.read(prior.out/"review-capture.json")
oldshot=Path(old["folder"])
replace=prior.last.replace

def build():
    obs.mkdir(parents=True,exist_ok=True)
    pinned=game.read(prior.obs/"build.json")["sourceHashes"]
    normal=game.read(art.NORMAL/"acceptance-plan.json")["options"]["baseline_sources"]
    dirs=[prior.obs,prior.last.obs,prior.last.access/"observer",*sorted(out.parent.glob("K01*/observer"),reverse=True)]
    sources={}
    for k,h in pinned.items():
        files=[art.LAB/"Plugins/WayfarerRuntime/Source"/k]
        if k in normal:files.append(art.LAB/normal[k])
        files.extend(d/Path(k).name for d in dirs if d!=obs)
        sources[k]=next(p for p in files if p.is_file() and game.digest(p)==h)
    header=here/"K01Wipers961.h"
    shutil.copy2(header,obs/header.name);sources[priv+header.name]=obs/header.name
    def edit(name,changes):
        text=sources[priv+name].read_text("utf8")
        for a,b in changes:text=replace(text,a,b)
        dst=obs/name;dst.write_bytes(text.encode());sources[priv+name]=dst
    # Relieve the hidden hinge-side edge against the upper clamp when the sled lifts.
    # The pin, toe, cargo-bearing level, and travel retain their MAIN960 coordinates.
    edit("K01Bridge960.h",[
        ("double W0,double W1){","double W0,double W1,double HeelTopRelief=0.,double HeelBottomRelief=0.){"),
        ("{X0+W0,Y0,Z},{X1-W0,Y0,Z}","{X0+W0,Y0+HeelTopRelief,Z},{X1-W0,Y0+HeelTopRelief,Z}"),
        ("{X0+W0,Y0,Z-D0},{X1-W0,Y0,Z-D0}","{X0+W0,Y0+HeelBottomRelief,Z-D0},{X1-W0,Y0+HeelBottomRelief,Z-D0}"),
        ("P[5],P[4]},-FVector::RightVector);","P[5],P[4]},FVector(0.,-1.,(HeelTopRelief-HeelBottomRelief)/D0));"),
        ("56.,2.25,.21,0.,0.,2.2);","56.,2.25,.21,0.,0.,2.2,.07,.82);")])
    edit("WayfarerMechanisms.cpp",[
        ('#include "K01Bridge960.h"','#include "K01Bridge960.h"\n#include "K01Wipers961.h"'),
        ('    BayGear::Install(this,Nodes,Actors);','    FreightWipers::Install(this,Nodes,CastChecked<UStaticMeshComponent>(Actors[TEXT("part_00494")]->GetRootComponent()));\n    BayGear::Install(this,Nodes,Actors);'),
        ('    FreightBridge::Pose(Nodes,DemandCm);','    FreightBridge::Pose(Nodes,DemandCm);\n    FreightWipers::Pose(Nodes,K01LiftDeck::Deployment(DemandCm),Nodes[FreightBridge::SledId]->GetRelativeLocation().Y);')])
    edit("WayfarerPackageAudit.cpp",[('#include "WayfarerPackageAudit.h"','#include "WayfarerPackageAudit.h"\n#include "ProceduralMeshComponent.h"')])
    edit("WayfarerAssets382Audit.inl",[
        ('        const float Ext=R.Ship->GetExtension();','''        if(RequestedFrame==TEXT("seal-closed.png"))R.Ship->SetLift(-1.331f,0.f);
        if(RequestedFrame==TEXT("wiping.png"))R.Ship->SetLift(-1.47f,0.f);
        if(RequestedFrame==TEXT("ground.png"))R.Ship->SetLift(-1.635f,0.f);
        const float Ext=R.Ship->GetExtension();'''),
        ('                    const auto DeckOrigin=',(here/"sweep.inl").read_text("utf8")+'\n                    const auto DeckOrigin='),
        ('}else if(!Need(Deck.InverseTransformPosition(Ship.TransformPosition(Tip)).Y<81.', '}else if(Name!=TEXT("wiping.png") && !Need(Deck.InverseTransformPosition(Ship.TransformPosition(Tip)).Y<81.')])
    expected={k:game.digest(v) for k,v in sources.items()}
    if not (obs/"build.json").exists() or game.read(obs/"build.json")["sourceHashes"]!=expected:
        with art.exterior.reserve("build"):
            game.guard.idle(prior.last.H);prior.last.observer.builder.build(obs,809,isolated_sources=sources)
    assert game.read(obs/"build.json")["sourceHashes"]==expected

def stage():
    row=dict(game.read(out/"model/manifest.json")["parts"][deck]);row["fbx"]=str(out/"model"/row["fbx"])
    return prior.last.prior.mast.previous.prior.builder.stage(prior=base,out=out,here=here,
        packages=[row["asset"]],native_script=prior.last.out/"native_import.py",extra_recipe={"rows":{deck:row}},
        layer="z"*136+"LiftDeck961_125_P")

def run():
    build();dest=stage()
    b=game.read(obs/"build.json")
    art.prepare_playable(obs/b["binary"],output=out,build_name="K01-LiftDeck961-"+dest.name,
        release_manifest=art.NORMAL/"static.json",overlay=dest/"mounted",shipping_symbols=prior.last.prior.mast.previous.prior.views.old.previous.symbols)
    info=game.read(out/"playable.json");launcher=Path(info["workingDirectory"])/"逐光.exe"
    if not launcher.exists():shutil.copy2(game.read(prior.out/"playable.json")["launcher"],launcher)
    game.write(out/"playable.json",dict(info,launcher=str(launcher),installedOnDesktop=False))
    cam=game.read(oldshot/"capture_summary.json")
    gamedir=out/"shipping"/dest.name/b["sha256"][:12]
    for name,eye,aim,fov,poses in [
        ("original",cam["localEye"],cam["localAim"],cam["fov"],"0.89:raising.png+1:ground.png+1:load-closed.png+1:load-rise.png"),
        ("mouth",[-102,930,-116],[0,724,-157],58,"1:seal-closed.png+1:wiping.png+1:ground.png")]:
        destview=gamedir/name
        phase_file=destview/"phase-110.json"
        if not phase_file.is_file() or not game.read(phase_file)["passed"]:
            subprocess.run([sys.executable,"-X","utf8",str(prior.out/"capture.py"),"capture","--obs",str(obs),
                            "--mount",str(dest/"mounted"),"--eye",*map(str,eye),"--aim",*map(str,aim),"--fov",str(fov),
                            "--height","720","--poses",poses,"--out",str(destview)],check=True)
        p=game.read(phase_file);pm=p["presentationMetrics"]
        assert p["passed"] and p["actualPackagedClient"] and pm["normalSessionUnchanged"] and not p["personalSaveAccessed"]
        if name=="original":
            for s in pm["samples"]:
                base_frame=next(a for a in old["frames"] if a["file"]==s["file"])
                for key in ("camera","rotation","fov","exposure","extension","vpWidth","vpHeight"):
                    assert s[key]==base_frame[key],key
                assert s["parts"][deck[-10:]]["location"]==base_frame["parts"][deck[-10:]]["location"]
            assert any(c["pass"] and c["name"]=="normal unloading returned freight to dock" for c in p["checks"])
    game.write(out/"captures.json",dict(folder=str(gamedir),before=str(oldshot),binary=b["sha256"],desktop=False))

if __name__=="__main__":
    if pwsh:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",pwsh)
    art.use_host_shell()
    with art.background_scope(out,task="K01 front wiper and guide shoe Shipping inspection"):
        run()

