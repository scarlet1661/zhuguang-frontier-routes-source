"""Review the selected symmetric door skins on the MAIN973 isolated ship."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01LiftDeck965 import client as movie
from K01HullSkin948.client import stage

game, art = movie.game, movie.art
ev = movie.out.parent
out = ev / here.name
obs = out / "observer"
base = Path(game.read(ev / "K01Rail973/selected-assets.json")["directory"])


def observer():
    pins = game.read(movie.obs / "build.json")["sourceHashes"]
    normal = game.read(art.NORMAL / "acceptance-plan.json")["options"]["baseline_sources"]
    sources = {}
    donors = [movie.obs, *sorted(ev.glob("K01*/observer"), reverse=True)]
    for key, digest in pins.items():
        options = [art.LAB / "Plugins/WayfarerRuntime/Source" / key]
        if key in normal:
            options.append(art.LAB / normal[key])
        options.extend(d / Path(key).name for d in donors if d != obs)
        sources[key] = next(p for p in options if p.is_file() and game.digest(p) == digest)
    key = next(k for k in pins if k.endswith("/WayfarerAssets382Audit.inl"))
    cpp = sources[key].read_text("utf8")
    anchor = '        static TOptional<FWayfarerCargo> FrozenTrip;'
    cpp = movie.replace(cpp, anchor, '''        const bool LeafReview=RequestedFrame.StartsWith(TEXT("leaf-"));
        if(LeafReview && !Warm && !Pending){
            R.Ship->SetDoor(1,false);
            for(int I=0;I<35;++I) R.Ship->Advance(1.f/60.f);
            if(RequestedFrame==TEXT("leaf-opening.png")){
                R.Ship->SetDoor(1,true);
                R.Ship->Advance(1.f/60.f); R.Ship->Advance(1.f/120.f);
            }
        }
''' + anchor)
    # The deck load test addresses a different mechanism and remains available to its own shots.
    cpp = movie.replace(cpp, 'if(!WideReview && Ext>.9999f', 'if(!LeafReview && !WideReview && Ext>.9999f')
    anchor = '            const auto& PP=View->FinalPostProcessSettings;'
    cpp = movie.replace(cpp, anchor, '''            if(LeafReview){
                double X0=0,X1=0; int LeafCount=0; Map LeafParts=Make({});
                for(TActorIterator<AActor> It(R.GetWorld());It;++It){
                    auto* M=Cast<UStaticMeshComponent>(It->GetRootComponent());
                    if(!M||!M->GetStaticMesh()||!M->GetStaticMesh()->GetRenderData())continue;
                    for(int Id:{1090,1102,1095,1096,1097,1106,1107,1108}){
                        FString Tag=FString::Printf(TEXT("part_%05d"),Id);
                        if(!It->ActorHasTag(FName(*Tag)))continue;
                        const FVector Pos=Ship.InverseTransformPosition(M->GetComponentLocation());
                        if(Id==1090)X0=Pos.X;
                        if(Id==1102)X1=Pos.X;
                        LeafParts->SetObjectField(Tag,Make({{"x",Pos.X},{"y",Pos.Y},{"z",Pos.Z},
                            {"asset",M->GetStaticMesh()->GetPathName()},
                            {"triangles",int(M->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles())}}));
                        ++LeafCount;
                    }
                }
                double Gap=FMath::Abs(X1-X0)-90.;
                if(!Need(LeafCount==8 && FMath::Abs(Gap-(Name==TEXT("leaf-opening.png")?9.025:0.))<.08,
                    TEXT("boarding leaf centres and measured native opening")))return Result(false);
                Metrics.Add(V(Make({{"frame",Name},{"clearGapCm",Gap},{"doorParts",LeafParts}})).Data);
            }
''' + anchor)
    obs.mkdir(parents=True, exist_ok=True)
    src = obs / Path(key).name
    src.write_bytes(cpp.encode())
    sources[key] = src
    expected = {k: game.digest(p) for k, p in sources.items()}
    if not (obs / "build.json").is_file() or game.read(obs / "build.json")["sourceHashes"] != expected:
        host = movie.prev.prior.old.host
        with art.exterior.reserve("build"):
            game.guard.idle(host.H)
            host.observer.builder.build(obs, 809, isolated_sources=sources)


def bake():
    rows = game.read(out / "model/manifest.json")["parts"]
    for key, row in rows.items():
        assert row["asset"] == "/Game/Wayfarer/Meshes/" + key
        row["fbx"] = str(out / "model" / row["fbx"])
    mounted = game.read(base / "mounted/files.json")
    donors = []
    for path in ev.glob("K01*/assets/*/bundle/files.json"):
        for name, digest in game.read(path).items():
            if name.endswith(".ucas") and mounted.get(name) == digest:
                donors.append((len(name)-len(name.lstrip("z")), path.parents[1]))
                break
    return stage(prior=base,out=out,here=here,layer="z"*147+"DoorLeaf974_136_P",
                 ancestors=tuple(p for _,p in sorted(donors,reverse=True)),
                 packages=[r["asset"] for r in rows.values()],extra_recipe={"rows":rows},
                 native_script=ev/"K01LiftDeck958/native_import.py")


def capture(dest, height, view):
    belly = view == "belly"
    shots = out / "shipping" / dest.name / view / str(height)
    if (shots / "capture_summary.json").is_file():
        return
    plan = game.read(ev / "K01Rail973" / f"plan-{height}.json") if belly else dict(
        eye=[162,718,85], aim=[0,345,136], fov=49, height=height)
    if view=="overview":
        plan.update(eye=[26,735,184],aim=[0,343,137],fov=73)
    plan["poses"] = ([dict(extension=.12,file="prime.png")] if belly else
                     [dict(extension=1.,file=f"leaf-{s}.png") for s in ("closed","opening")])
    cfg = out / f"{view}-{height}.json"
    game.write(cfg, plan)
    subprocess.run([sys.executable,"-X","utf8",str(ev/"K01LiftDeck960/capture.py"),"capture",
                    "--obs",str(movie.obs if belly else obs),"--mount",str(dest/"mounted"),
                    "--config",str(cfg),"--out",str(shots)],check=True)

if __name__ == "__main__":
    if shell := shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL", shell)
    art.use_host_shell()
    with art.background_scope(out, task="Folded boarding door skins, closed and first travel"):
        action=sys.argv[1]
        if action=="observer":
            observer()
        elif action=="stage":
            bake()
        elif action=="review":
            observer()
            candidate = Path(game.read(out/"selected-assets.json")["directory"])
            for size in (720,1080):
                capture(candidate,size,"belly")
                for version in (base,candidate):
                    capture(version,size,"entry")
        elif action=="capture":
            dest=base if sys.argv[2]=="before" else Path(game.read(out/"selected-assets.json")["directory"])
            capture(dest,int(sys.argv[3]),sys.argv[4])
        elif action=="overview":
            for version in (base,Path(game.read(out/"selected-assets.json")["directory"])):
                capture(version,720,"overview")
        else:
            raise ValueError(action)
