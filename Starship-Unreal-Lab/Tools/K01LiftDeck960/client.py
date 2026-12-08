"""Build the isolated deck and dock bridge; capture a real transfer with the existing camera."""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01LiftDeck959 import client as previous
last=previous.last
game,art=last.game,last.art
out=last.out.parent/here.name
obs=out/"observer"
baseline=Path(game.read(previous.out/"selected-assets.json")["directory"])
deck=previous.deck
priv="WayfarerRuntime/Private/"


def build():
    obs.mkdir(parents=True,exist_ok=True)
    hashes=game.read(last.obs/"build.json")["sourceHashes"]
    normal=game.read(art.NORMAL/"acceptance-plan.json")["options"]["baseline_sources"]
    dirs=[last.obs,last.access/"observer",*sorted(last.out.parent.glob("K01*/observer"),reverse=True)]
    sources={}
    for k,h in hashes.items():
        choices=[art.LAB/"Plugins/WayfarerRuntime/Source"/k]
        if k in normal:choices.append(art.LAB/normal[k])
        choices.extend(p/Path(k).name for p in dirs if p!=obs)
        sources[k]=next(p for p in choices if p.is_file() and game.digest(p)==h)
    for file in ("K01LiftDeck960.h","K01Bridge960.inl"):
        name=Path(file).with_suffix(".h").name
        shutil.copy2(here/file,obs/name)
        sources[priv+name]=obs/name
    def edit(name,changes):
        k=priv+name
        src=sources[k].read_text(encoding="utf-8")
        for a,b in changes:src=last.replace(src,a,b)
        target=obs/name;target.write_bytes(src.encode());sources[k]=target
    edit("WayfarerMechanisms.cpp",[
        ('#include "K01LiftDeck958.h"','#include "K01LiftDeck960.h"'),
        ('namespace BayGear','#include "K01Bridge960.h"\nnamespace BayGear'),
        ('    BayGear::Install(this,Nodes,Actors);','    FreightBridge::Install(this,Nodes,CastChecked<UStaticMeshComponent>(Actors[TEXT("part_00494")]->GetRootComponent()));\n    BayGear::Install(this,Nodes,Actors);'),
        ('Height(T(Freight,TEXT("platform")),FMath::Max(K01LiftDeck::GroundStopCm / 100.f, FMath::Lerp(-.54f + .085f*(1.f-Reach),Lift,Lower)));',
         '''const double DemandCm=100.*FMath::Lerp(-.54f + .085f*(1.f-Reach),Lift,Lower);
    Height(T(Freight,TEXT("platform")),K01LiftDeck::HeightCm(DemandCm)/100.);
    FreightBridge::Pose(Nodes,DemandCm);
    ''')])
    edit("WayfarerCargoPresentation.cpp",[
        ('#include "K01LiftDeck958.h"','#include "K01LiftDeck960.h"'),
        ('// Fit the rigid wheelbase across the tongue, also on the empty return trip.','// Each axle samples the separate dock bridge, then the level deck.')])
    edit("WayfarerAssets382Audit.inl",[
        ('        const float Ext=R.Ship->GetExtension();', (here/"capture_step.inl").read_text("utf8")+'\n        const float Ext=R.Ship->GetExtension();'),
        ('const double Expected = Y<26.f ? .96 : 1.-9.8*FMath::Clamp((Y-26.)/48.,0.,1.);','const double Expected=1.;'),
        ('deck tongue contacts follow visual surface','level deck contacts follow visual surface'),
        ('        if(++Step==AccessPoses.Num())', (here/"finish_trip.inl").read_text("utf8")+'\n        if(++Step==AccessPoses.Num())'),
        ('                    for(float Y : {0.f,55.f,77.f}){',(here/"check_contact.inl").read_text("utf8")+'\n                    for(float Y : {0.f,55.f,77.f}){')])
    expected={k:game.digest(p) for k,p in sources.items()}
    if not (obs/"build.json").exists() or game.read(obs/"build.json")["sourceHashes"]!=expected:
        with art.exterior.reserve("build"):
            game.guard.idle(last.H)
            last.observer.builder.build(obs,809,isolated_sources=sources)
    assert game.read(obs/"build.json")["sourceHashes"]==expected


def stage():
    row=dict(game.read(out/"model/manifest.json")["parts"][deck])
    row["fbx"]=str(out/"model"/row["fbx"])
    return last.prior.mast.previous.prior.builder.stage(prior=baseline,out=out,here=here,
        packages=[row["asset"]],native_script=last.out/"native_import.py",extra_recipe={"rows":{deck:row}},
        layer="z"*135+"LiftDeck960_124_P")


def capture(dest):
    binary=obs/game.read(obs/"build.json")["binary"]
    art.prepare_playable(binary,output=out,build_name="K01-LiftDeck960-"+dest.name,
        release_manifest=art.NORMAL/"static.json",overlay=dest/"mounted",
        shipping_symbols=last.prior.mast.previous.prior.views.old.previous.symbols)
    info=game.read(out/"playable.json");launcher=Path(info["workingDirectory"])/"逐光.exe"
    if not launcher.exists():shutil.copy2(game.read(previous.out/"playable.json")["launcher"],launcher)
    game.write(out/"playable.json",dict(info,launcher=str(launcher),installedOnDesktop=False))
    before=game.read(previous.out/"review-capture.json")
    camera=game.read(Path(previous.prior_shots["baseline"])/"capture_summary.json")
    old=game.read(Path(before["after"]).parent/"phase-110.json")["presentationMetrics"]["samples"][0]
    shot=out/"shipping"/dest.name/info["binarySha256"][:12]/"720"
    runner=out/"capture.py"
    src=(previous.out/"capture.py").read_text("utf8")
    runner.write_bytes(src.encode())
    if not (shot/"phase-110.json").exists():
        subprocess.run([sys.executable,"-X","utf8",str(runner),"capture","--obs",str(obs),"--mount",str(dest/"mounted"),
            "--eye",*map(str,camera["localEye"]),"--aim",*map(str,camera["localAim"]),"--fov",str(camera["fov"]),
            "--height","720","--poses","0.89:raising.png+1:ground.png+1:load-park.png+1:load-closed.png+1:load-rise.png",
            "--out",str(shot)],check=True)
    phase=game.read(shot/"phase-110.json")
    assert phase["passed"] and phase["actualPackagedClient"] and phase["presentationMetrics"]["normalSessionUnchanged"]
    assert not any(phase[k] for k in ("nativeWindow","osInput","personalSaveAccessed"))
    frames=phase["presentationMetrics"]["samples"]
    passed={v["name"] for v in phase["checks"] if v["pass"]}
    assert {"normal loaded trip finished and rover returned","normal unloading returned freight to dock"}<=passed
    for f in frames:
        assert all(f[k]==old[k] for k in ("camera","rotation","fov","exposure","vpWidth","vpHeight"))
        assert (shot/f["file"]).stat().st_size>1024
    assert frames[0]["parts"][ "part_00494"]["location"]==old["parts"]["part_00494"]["location"]
    game.write(out/"review-capture.json",dict(baseline=before["after"],folder=str(shot),frames=frames,
        contacts=phase["presentationMetrics"]["checks382"],actualPackagedClient=True,
        testCargoFixture=True,installedOnDesktop=False))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",nargs="?",default="all")
    action=parser.parse_args().action
    if pwsh:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",pwsh)
    art.use_host_shell()
    with art.background_scope(out,task="K-01 level freight deck and retractable dock bridge"):
        if action in ("all","build"):build()
        if action in ("all","stage"):dest=stage()
        if action in ("all","capture"):capture(Path(game.read(out/"selected-assets.json")["directory"]))

