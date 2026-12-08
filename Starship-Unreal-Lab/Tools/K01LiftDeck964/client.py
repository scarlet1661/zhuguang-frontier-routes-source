"""Isolated K-01 empty stow and full-platform freight acceptance."""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01LiftDeck963 import client as prior

game, art = prior.game, prior.art
out = prior.out.parent / here.name
obs = out / "observer"
mount = Path(game.read(prior.out/"captures.json")["overlay"]) / "mounted"


def build():
    pins = game.read(prior.obs/"build.json")["sourceHashes"]
    normal = game.read(art.NORMAL/"acceptance-plan.json")["options"]["baseline_sources"]
    dirs = [prior.obs, *sorted(out.parent.glob("K01*/observer"), reverse=True)]
    sources = {}
    for key, digest in pins.items():
        paths = [art.LAB/"Plugins/WayfarerRuntime/Source"/key]
        if key in normal:
            paths.append(art.LAB/normal[key])
        paths.extend(d/Path(key).name for d in dirs if d != obs)
        sources[key] = next(p for p in paths if p.is_file() and game.digest(p) == digest)
    obs.mkdir(parents=True, exist_ok=True)

    def edit(name, changes):
        key = prior.old.prev.priv + name
        content = sources[key].read_text("utf8")
        for old, new in changes:
            content = prior.old.prev.replace(content, old, new)
        sources[key] = obs/name
        sources[key].write_bytes(content.encode())

    edit("WayfarerMechanisms.cpp", [
        ("const double DemandCm=100.*", """// Lower the empty pin castings before pulling them under the folded guides.
    const double UnderGuideDropCm=7.*(1.-Smooth(.69f,.76f,P));
    const double DemandCm=-UnderGuideDropCm+100.*"""),
        ('    BayGear::Install(this,Nodes,Actors);', '''    // Widen about the cargo centreline. The leaf origin is at the left end,
    // while the guide frame origin is centred. Preserve both longitudinal hinges.
    constexpr double GateWidthFactor=1.04;
    for(const TCHAR* GateKey:{TEXT("gate"),TEXT("gateFrame")}){
        auto* Assembly=Resolve(S(Freight,GateKey));
        if(!Assembly)return false;
        auto At=Assembly->GetRelativeLocation();At.X*=GateWidthFactor;
        auto Scale=Assembly->GetRelativeScale3D();Scale.X*=GateWidthFactor;
        Assembly->SetRelativeLocation(At);Assembly->SetRelativeScale3D(Scale);
    }
    BayGear::Install(this,Nodes,Actors);''')])
    # Construct the gauge from real pallet and case geometry. Only this acceptance
    # scene uses it; ordinary cargo profiles and the rover retain their dimensions.
    edit("WayfarerCargoPresentation.cpp", [
        ("Text->RegisterComponent();return Root;", "Text->RegisterComponent();\n"+
         (here/"test-freight.inl").read_text("utf8")+"\n    return Root;")])
    old_sweep = (prior.here/"sweep.inl").read_text("utf8")
    sweep = old_sweep.replace('TEXT("load-rise.png")','TEXT("parked.png")')
    sweep = sweep.replace("115.21","135.1").replace("1.35,-7.73","-2.,-8.0").replace("20.65,11.42","21.,12.1")
    sweep = sweep.replace("if(!Region[0].Intersect(Box) && !Region[1].Intersect(Box))continue;",'''const bool StowObstacle=C->GetOwner()->ActorHasTag(TEXT("contact_0131")) ||
                C->GetOwner()->ActorHasTag(TEXT("part_00735")) ||
                (C->GetOwner()->Tags.Num() && C->GetOwner()->Tags.ContainsByPredicate([](FName Id){
                    const auto Label=Id.ToString();int32 Number=FCString::Atoi(*Label.Right(5));
                    return (Label.StartsWith(TEXT("part_")) && ((Number>=547 && Number<=575) || (Number>=690 && Number<=719))) ||
                           (Label.StartsWith(TEXT("contact_")) && (Id==TEXT("contact_0125") || Id==TEXT("contact_0127") || Id==TEXT("contact_0129")));
                }));
            if(!Region[0].Intersect(Box) && !Region[1].Intersect(Box) &&
               !(StowObstacle && Pose>=-1 && Pose<=1))continue;''')
    edit("WayfarerAssets382Audit.inl", [
        ("        if(RequestedFrame.StartsWith", (here/"trip.inl").read_text("utf8")+
         "\n        if(RequestedFrame.StartsWith"),
        ('if(Ext>.9999f && It->ActorHasTag(TEXT("part_00494")))',
         'if(!WideReview && Ext>.9999f && It->ActorHasTag(TEXT("part_00494")))'),
        ("        if(++Warm<80) return {};", "        if(++Warm<(Step==0?80:6)) return {};"),
        ("        if(++Step==AccessPoses.Num())", sweep+"\n        if(++Step==AccessPoses.Num())")])
    expected = {k:game.digest(f) for k,f in sources.items()}
    if not (obs/"build.json").is_file() or game.read(obs/"build.json")["sourceHashes"] != expected:
        with art.exterior.reserve("build"):
            game.guard.idle(prior.old.host.H)
            prior.old.host.observer.builder.build(obs,809,isolated_sources=sources)
    return game.read(obs/"build.json")


load_ms = [4900,5200,5500,5800,6100,6350,6550,6700,6800,6900,7000,7100,7200,7300,7400,7550,7750,8000,8600,10950,23000]
stow_ext = [1,.97,.94,.915,.89,.87,.85,.83,.81,.79,.77,.75,.73,.71,.69,.67,.65,.63,.61,.59,.57,.53,.45,.33,.17,0]


def capture(b, camera, eye, aim, fov, poses):
    dest = out/"shipping"/b["sha256"][:12]/camera
    if not (dest/"capture_summary.json").is_file():
        subprocess.run([sys.executable,"-X","utf8",str(prior.old.prev.prior.out/"capture.py"),"capture",
            "--obs",str(obs),"--mount",str(mount),"--eye",*map(str,eye),"--aim",*map(str,aim),
            "--fov",str(fov),"--height","720","--poses","+".join(f"{n}:{s}" for n,s in poses),
            "--out",str(dest)],check=True)
    return dest


def run(only):
    b=build()
    load=[(1,f"wide-{ms}.png") for ms in load_ms]
    stow=[(x,f"stow-{i:02}.png") for i,x in enumerate(stow_ext[:-1])] + [(0,"parked.png")]
    if only in ("both","exterior"):
        capture(b,"exterior",(455,1060,50),(20,590,-8),69,load+stow)
    if only in ("both","door"):
        capture(b,"door",(50,341,101),(0,567,69),76,[(1,f"wide-{ms}.png") for ms in load_ms[4:18]])
    if only=="belly":
        capture(b,"belly",(480,920,-111),(0,486,-55),65,[(1,"wide-23000.png")]+stow)
    if only=="hold":
        capture(b,"hold",(-465,15,147),(-571,-188,92),80,
                [(1,f"wide-{ms}.png") for ms in (8600,9300,9700,10300,10950,23000)])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--view",choices=["both","exterior","door","belly","hold"],default="both")
    if shell:=shutil.which("pwsh.exe"):os.environ.setdefault("WF_AUDIT_POWERSHELL",shell)
    art.use_host_shell()
    with art.background_scope(out,task="K01 wide load passage and empty platform stow"):
        run(p.parse_args().view)
