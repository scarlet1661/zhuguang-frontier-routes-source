"""Isolated K-01 cargo lift without the folding rails on its three open edges."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from K01LiftDeck961 import client as prev

game, art = prev.game, prev.art
out = prev.out.parent / here.name
obs = out / "observer"
base = Path(game.read(prev.out / "selected-assets.json")["directory"])
before = Path(game.read(prev.out / "captures.json")["folder"]) / "original"
host = prev.prior.last
stage_builder = host.prior.mast.previous.prior.builder


def build():
    obs.mkdir(parents=True, exist_ok=True)
    pinned = game.read(prev.obs / "build.json")["sourceHashes"]
    normal = game.read(art.NORMAL / "acceptance-plan.json")["options"]["baseline_sources"]
    dirs = [prev.obs, *sorted(out.parent.glob("K01*/observer"), reverse=True)]
    sources = {}
    for key, sha in pinned.items():
        paths = [art.LAB / "Plugins/WayfarerRuntime/Source" / key]
        if key in normal:
            paths.append(art.LAB / normal[key])
        paths.extend(d / Path(key).name for d in dirs if d != obs)
        sources[key] = next(p for p in paths if p.is_file() and game.digest(p) == sha)

    def edit(name, changes):
        key = prev.priv + name
        content = sources[key].read_text("utf8")
        for a,b in changes:
            content = prev.replace(content, a, b)
        dst = obs / name
        dst.write_bytes(content.encode())
        sources[key] = dst

    bindings = game.read(art.LAB / "SourceData/runtime-bindings.json")
    pivots = {g["id"] for g in bindings["motion"]["freight"]["guards"]}
    nodes = [n["id"] for n in bindings["nodes"] if n["source"] in pivots]
    rows = [a for a in bindings["actors"] if a["node"] in nodes]
    assert len(nodes)==3 and [sum(a["kind"]==k for a in rows) for k in ("visual","collision")]==[9,9]
    assert all(n["parent"] not in nodes or n["id"] not in {a["node"] for a in bindings["actors"]}
               for n in bindings["nodes"] if n["id"] not in nodes)
    game.write(out / "removed.json", rows)
    condition = " || ".join('Node==TEXT("'+node+'")' for node in nodes)
    mount = "        Actor->GetRootComponent()->SetMobility(EComponentMobility::Movable);"
    empty_motion = next(line for line in sources[prev.priv+"WayfarerMechanisms.cpp"].read_text("utf8").splitlines(True)
                        if 'for(auto V:A(Freight,TEXT("guards")))' in line)
    edit("WayfarerMechanisms.cpp", [(mount, "        // Omit the baked folding guards and their contact proxies.\n"
        "        if("+condition+"){ if(!Actor->Destroy())return false; continue; }\n"+mount),
        (empty_motion, ""), ('Height(T(Freight,TEXT("entryGate")),.12f+.60f*Entry*GF);', '')])
    tags = ",".join('TEXT("'+a["actor"]+'")' for a in rows)
    mark = "            const auto& PP=View->FinalPostProcessSettings;"
    check = """            {
                const TSet<FName> RemovedRailTags={TAGS};
                int32 FeetSeen=0;
                for(TActorIterator<AActor> A(R.GetWorld()); A; ++A){
                    for(const auto& Tag : A->Tags)if(RemovedRailTags.Contains(Tag)){
                        Need(false,TEXT("removed rail or contact still present"));return Result(false);
                    }
                    if(A->ActorHasTag(TEXT("part_00534")) || A->ActorHasTag(TEXT("part_00540"))){
                        auto* Mesh=A->FindComponentByClass<UStaticMeshComponent>();
                        if(Mesh && Mesh->GetStaticMesh() && Mesh->IsVisible())++FeetSeen;
                    }
                }
                if(!Need(FeetSeen==2,TEXT("three deck rails and proxies absent; both lifting saddles present")))return Result(false);
            }
""".replace("TAGS",tags)
    edit("WayfarerAssets382Audit.inl", [(mark, check+mark)])
    expected = {k:game.digest(p) for k,p in sources.items()}
    if not (obs/"build.json").exists() or game.read(obs/"build.json")["sourceHashes"] != expected:
        with art.exterior.reserve("build"):
            game.guard.idle(host.H)
            host.observer.builder.build(obs,809,isolated_sources=sources)
    assert game.read(obs/"build.json")["sourceHashes"] == expected


def run():
    build()
    row = dict(game.read(out/"model/manifest.json")["parts"][prev.deck])
    row["fbx"] = str(out/"model"/row["fbx"])
    dest = stage_builder.stage(prior=base,out=out,here=here,packages=[row["asset"]],
        native_script=host.out/"native_import.py",extra_recipe={"rows":{prev.deck:row}},
        layer="z"*137+"LiftDeck962_126_P")
    b=game.read(obs/"build.json")
    art.prepare_playable(obs/b["binary"],output=out,build_name="K01-LiftDeck962-"+dest.name,
        release_manifest=art.NORMAL/"static.json",overlay=dest/"mounted",
        shipping_symbols=host.prior.mast.previous.prior.views.old.previous.symbols)
    info=game.read(out/"playable.json")
    launcher=Path(info["workingDirectory"])/"逐光.exe"
    if not launcher.exists():
        shutil.copy2(game.read(prev.out/"playable.json")["launcher"],launcher)
    game.write(out/"playable.json",dict(info,launcher=str(launcher),installedOnDesktop=False))
    cam=game.read(before/"capture_summary.json")
    shots=out/"shipping"/dest.name/b["sha256"][:12]/"original"
    phase=shots/"phase-110.json"
    if not phase.exists() or not game.read(phase)["passed"]:
        subprocess.run([sys.executable,"-X","utf8",str(prev.prior.out/"capture.py"),"capture","--obs",str(obs),
            "--mount",str(dest/"mounted"),"--eye",*map(str,cam["localEye"]),"--aim",*map(str,cam["localAim"]),
            "--fov",str(cam["fov"]),"--height","720","--poses","0.89:raising.png+1:load-rise.png",
            "--out",str(shots)],check=True)
    p=game.read(phase)
    assert p["passed"] and p["actualPackagedClient"] and not p["personalSaveAccessed"]
    assert p["presentationMetrics"]["normalSessionUnchanged"]
    old={s["file"]:s for s in game.read(before/"phase-110.json")["presentationMetrics"]["samples"]}
    for s in p["presentationMetrics"]["samples"]:
        ref=old[s["file"]]
        for k in ("camera","rotation","fov","exposure","extension","vpWidth","vpHeight"):
            assert s[k]==ref[k],k
        assert s["parts"]["part_00494"]["location"]==ref["parts"]["part_00494"]["location"]
        assert s["parts"]["part_00494"]["triangles"]==row["triangles"]
    for name in ("normal loaded trip finished and rover returned","normal unloading returned freight to dock",
                 "three deck rails and proxies absent; both lifting saddles present"):
        assert any(c["pass"] and c["name"]==name for c in p["checks"]),name
    game.write(out/"captures.json",dict(after=str(shots),before=str(before),binary=b["sha256"],desktop=False))


if __name__ == "__main__":
    if pwsh:=shutil.which("pwsh.exe"):
        os.environ.setdefault("WF_AUDIT_POWERSHELL",pwsh)
    art.use_host_shell()
    with art.background_scope(out,task="K01 flush freight deck Shipping inspection"):
        run()
