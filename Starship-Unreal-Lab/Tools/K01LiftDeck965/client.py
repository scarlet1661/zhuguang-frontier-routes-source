"""Record K-01 stow at 30 fps from real 60 Hz mechanism updates."""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01LiftDeck964 import client as prev

art,game=prev.art,prev.game
out=prev.out.parent/here.name
obs=out/"observer"
replace=prev.prior.old.prev.replace

def build():
    pins=game.read(prev.obs/"build.json")["sourceHashes"]
    normal=game.read(art.NORMAL/"acceptance-plan.json")["options"]["baseline_sources"]
    older=[prev.obs,*sorted(out.parent.glob("K01*/observer"),reverse=True)]
    sources={}
    for key,digest in pins.items():
        paths=[art.LAB/"Plugins/WayfarerRuntime/Source"/key]
        if key in normal:paths.append(art.LAB/normal[key])
        paths.extend(d/Path(key).name for d in older if d!=obs)
        sources[key]=next(p for p in paths if p.is_file() and game.digest(p)==digest)
    obs.mkdir(parents=True,exist_ok=True)

    def edit(file,changes):
        key=prev.prior.old.prev.priv+file
        data=sources[key].read_text("utf8")
        for old,new in changes:data=replace(data,old,new)
        sources[key]=obs/file
        sources[key].write_bytes(data.encode())

    edit("WayfarerMechanisms.cpp",[
        ("Extension=FMath::FInterpConstantTo(Extension,Docked?1.f:0.f,Dt,1.f/3.1f);Pose();",
         """if(Docked){
        Extension=FMath::FInterpConstantTo(Extension,1.f,Dt,1.f/3.1f);
    }else{
        // The drawer is home at .10. Give the two overlapping covers a separate
        // closing stroke, preserving the slide timing and the authored hinge paths.
        const float DrawerTravel=FMath::Min(FMath::Max(Extension-.10f,0.f),Dt/3.1f);
        const float CoverTime=FMath::Max(0.f,Dt-DrawerTravel*3.1f);
        Extension=FMath::Max(0.f,Extension-DrawerTravel-CoverTime*(.10f/1.2f));
    }
    Pose();""")])
    sweep_anchor="R.Ship->SetDocked(false);\n    for(int J=0;J<1242;++J)"
    audit_text=sources[prev.prior.old.prev.priv+"WayfarerAssets382Audit.inl"].read_text("utf8")
    assert audit_text.count(sweep_anchor)==2
    audit_changes=[
        ("        const auto Ship=R.Ship->GetActorTransform();\n        const bool Seated=false;",
         """        static bool StowMovie=false;
        if(!StowMovie && AccessPoses.Num()==2 && AccessPoses.Last().File==TEXT("stow-sequence.png")){
            StowMovie=true;AccessPoses.Pop();
            for(int32 I=0;I<=120;++I){
                const double Seconds=I/30.;
                const double Expected=Seconds<=2.79?1.-Seconds/3.1:FMath::Max(0.,.1-(Seconds-2.79)/12.);
                AccessPoses.Add({float(Expected),FString::Printf(TEXT("tick-%03d.png"),I)});
            }
        }
        const auto Ship=R.Ship->GetActorTransform();
        const bool Seated=false;"""),
        ("            if (FMath::Abs(CurExt - Target) > .004f) {",
         """            if(StowMovie && Step>0){
                if(Step==1)R.Ship->SetDocked(false);
                else for(int Substep=0;Substep<2;++Substep)R.Ship->Advance(1.f/60.f);
            }else if (FMath::Abs(CurExt - Target) > .004f) {"""),
        ("if(++Warm<(Step==0?80:6))", "if(++Warm<(Step==0?80:(StowMovie?2:6)))"),
        ("            const auto& PP=View->FinalPostProcessSettings;",
         (here/"parts.inl").read_text("utf8")+"\n            const auto& PP=View->FinalPostProcessSettings;")]
    audit_text=audit_text.replace(sweep_anchor,sweep_anchor.replace("1242","1600"))
    for old,new in audit_changes:audit_text=replace(audit_text,old,new)
    audit_key=prev.prior.old.prev.priv+"WayfarerAssets382Audit.inl"
    sources[audit_key]=obs/Path(audit_key).name
    sources[audit_key].write_bytes(audit_text.encode())
    expected={k:game.digest(p) for k,p in sources.items()}
    if not (obs/"build.json").is_file() or game.read(obs/"build.json")["sourceHashes"]!=expected:
        with art.exterior.reserve("build"):
            game.guard.idle(prev.prior.old.host.H)
            prev.prior.old.host.observer.builder.build(obs,809,isolated_sources=sources)
    return game.read(obs/"build.json")


def run(view):
    b=build()
    dest=out/"shipping"/b["sha256"][:12]/view
    if (dest/"capture_summary.json").is_file():return
    # Keep the UE command line short. The observer expands this named shot into
    # 121 frames. The independent caller still verifies each filename and pose.
    recorder=out/"capture.py"
    source=(prev.out.parent/"K01LiftDeck960/capture.py").read_text("utf8")
    recorder.write_text(replace(source,'f"-WayfarerAccessPoses={poses_arg}"','"-WayfarerAccessPoses=1:wide-23000.png+0:stow-sequence.png"'),"utf8")
    poses=[dict(extension=1,file="wide-23000.png")]
    for i in range(121):
        t=i/30
        extension=1-t/3.1 if t<=2.79 else max(0.,.1-(t-2.79)/12)
        poses.append(dict(extension=extension,file=f"tick-{i:03d}.png"))
    eye,aim,fov=((480,920,-111),(0,486,-55),65) if view=="belly" else ((265,744,-149),(0,350,-62),60)
    cfg=out/(view+"-plan.json")
    game.write(cfg,dict(eye=eye,aim=aim,fov=fov,height=720,poses=poses))
    subprocess.run([sys.executable,"-X","utf8",str(recorder),"capture","--obs",str(obs),
                    "--mount",str(prev.mount),"--config",str(cfg),"--out",str(dest)],check=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("view",choices=("belly","hatch"))
    if shell:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    view=ap.parse_args().view
    with art.background_scope(out,task="K01 empty stow and overlapping belly covers"):
        run(view)
